# tests/test_configurar_keys.py
"""`configurar.py keys` diz onde está cada chave que os alvos pedem, sem mostrar valor nenhum."""
import os
import stat

import configurar
from test_keys import VALOR, gravar

ALVOS = ('[[alvo]]\nnome = "banco-01"\ntipo = "host"\nssh_destino = "root@10.0.0.10"\n'
         '[[alvo.componente]]\nnome = "mariadb"\npapel = "banco"\nproduto = "mariadb"\n'
         'origem = "unidade:mariadb.service"\nleitura = "senha"\nusuario = "leitor"\n'
         'senha_env = "BANCO_01_MARIADB_PASSWORD"\n'
         '[[alvo]]\nnome = "banco-02"\ntipo = "host"\nssh_destino = "root@10.0.0.11"\n'
         '[[alvo.componente]]\nnome = "mariadb"\npapel = "banco"\nproduto = "mariadb"\n'
         'origem = "unidade:mariadb.service"\nleitura = "senha"\nusuario = "leitor"\n'
         'senha_env = "BANCO_02_MARIADB_PASSWORD"\n')


def alvos(tmp_path, texto=ALVOS):
    caminho = tmp_path / "alvos.toml"
    caminho.write_text(texto, encoding="utf-8")
    caminho.chmod(0o600)
    return caminho


def keys_cmd(tmp_path, *extra, texto=ALVOS):
    return configurar.main(["keys", *extra, "--infra", str(alvos(tmp_path, texto))])


def test_lista_a_situacao_de_cada_chave_sem_valor(tmp_path, keys_env, monkeypatch, capsys):
    gravar(keys_env, f"BANCO_01_MARIADB_PASSWORD={VALOR}\nSOBRANDO=x\nTOKEN_COLADO_SEM_NOME====\n")
    monkeypatch.setenv("BANCO_01_MARIADB_PASSWORD", "tambem-no-ambiente")   # o arquivo vence
    monkeypatch.setenv("BANCO_02_MARIADB_PASSWORD", "do-ambiente")

    codigo = keys_cmd(tmp_path)

    saida = capsys.readouterr().out
    assert codigo == 0
    assert "BANCO_01_MARIADB_PASSWORD: no arquivo" in saida
    assert "BANCO_02_MARIADB_PASSWORD: no ambiente" in saida
    assert "2 nome(s) no arquivo que nenhum componente cita" in saida
    assert "SOBRANDO" not in saida and "TOKEN_COLADO" not in saida   # pode ser chave colada sem NOME=
    assert VALOR not in saida and "do-ambiente" not in saida


def test_sem_criar_nao_cria_nada_e_diz_o_que_falta(tmp_path, keys_env, monkeypatch, capsys):
    monkeypatch.delenv("BANCO_01_MARIADB_PASSWORD", raising=False)
    monkeypatch.delenv("BANCO_02_MARIADB_PASSWORD", raising=False)

    codigo = keys_cmd(tmp_path)

    saida = capsys.readouterr().out
    assert codigo == 0 and not keys_env.exists()
    assert "BANCO_01_MARIADB_PASSWORD: faltando" in saida and "keys --criar" in saida


def test_criar_gera_o_arquivo_fechado_com_os_nomes_que_faltam(tmp_path, keys_env, monkeypatch,
                                                              capsys):
    monkeypatch.delenv("BANCO_01_MARIADB_PASSWORD", raising=False)
    monkeypatch.setenv("BANCO_02_MARIADB_PASSWORD", "do-ambiente")

    codigo = keys_cmd(tmp_path, "--criar")

    texto = keys_env.read_text(encoding="utf-8")
    assert codigo == 0 and stat.S_IMODE(os.stat(keys_env).st_mode) == 0o600
    assert "BANCO_01_MARIADB_PASSWORD=\n" in texto and "BANCO_02" not in texto
    assert "BANCO_01_MARIADB_PASSWORD: faltando" in capsys.readouterr().out


def test_criar_duas_vezes_nao_repete_linha(tmp_path, keys_env, monkeypatch):
    monkeypatch.delenv("BANCO_01_MARIADB_PASSWORD", raising=False)
    monkeypatch.delenv("BANCO_02_MARIADB_PASSWORD", raising=False)
    keys_cmd(tmp_path, "--criar")
    antes = keys_env.read_bytes()

    assert keys_cmd(tmp_path, "--criar") == 0 and keys_env.read_bytes() == antes


def test_arquivo_recusado_sai_com_erro_e_o_motivo(tmp_path, keys_env, capsys):
    gravar(keys_env, f"BANCO_01_MARIADB_PASSWORD={VALOR}\n", 0o644)

    codigo = keys_cmd(tmp_path, "--criar")

    tela = capsys.readouterr()
    assert codigo == 2 and "chmod 600" in tela.err and VALOR not in tela.out + tela.err


def test_arquivo_de_alvos_ausente_e_dito(tmp_path, capsys):
    codigo = configurar.main(["keys", "--infra", str(tmp_path / "nao-existe.toml")])

    assert codigo == 0 and "não encontrei" in capsys.readouterr().out


def test_alvos_sem_chave_nenhuma(tmp_path, capsys):
    sem = '[[alvo]]\nnome = "site"\ntipo = "http"\nurl = "https://exemplo.test"\n'

    assert keys_cmd(tmp_path, texto=sem) == 0
    assert "nenhum componente declara senha_env" in capsys.readouterr().out


FORA_DO_PADRAO = ALVOS.replace('senha_env = "BANCO_02_MARIADB_PASSWORD"', 'senha_env = "S3nh4-colada!"')


def test_nome_fora_do_padrao_nao_trava_os_outros_nem_aparece_na_tela(tmp_path, keys_env,
                                                                    monkeypatch, capsys):
    monkeypatch.delenv("BANCO_01_MARIADB_PASSWORD", raising=False)

    codigo = keys_cmd(tmp_path, "--criar", texto=FORA_DO_PADRAO)

    tela = capsys.readouterr()
    assert codigo == 0 and "BANCO_01_MARIADB_PASSWORD=\n" in keys_env.read_text(encoding="utf-8")
    assert "1 senha_env fora do padrão" in tela.out
    assert "S3nh4" not in tela.out + tela.err and "S3nh4" not in keys_env.read_text(encoding="utf-8")


def test_senha_env_que_nao_e_texto_e_contado_como_fora_do_padrao(tmp_path, capsys):
    torto = ALVOS.replace('senha_env = "BANCO_02_MARIADB_PASSWORD"', 'senha_env = ["X"]')

    assert keys_cmd(tmp_path, texto=torto) == 0
    assert "1 senha_env fora do padrão" in capsys.readouterr().out


def test_criar_confirma_o_que_fez(tmp_path, keys_env, monkeypatch, capsys):
    monkeypatch.delenv("BANCO_01_MARIADB_PASSWORD", raising=False)
    monkeypatch.delenv("BANCO_02_MARIADB_PASSWORD", raising=False)

    keys_cmd(tmp_path, "--criar")

    assert "~/.config/sw-infra-audit/keys.env pronto (permissão 600): 2 nome(s) acrescentado(s)" \
        in capsys.readouterr().out


def test_criar_sem_arquivo_de_alvos_nao_cria_o_keys_env(tmp_path, keys_env):
    codigo = configurar.main(["keys", "--criar", "--infra", str(tmp_path / "nao-existe.toml")])

    assert codigo == 0 and not keys_env.exists()


def test_arquivo_que_o_sistema_nao_deixa_gravar_vira_frase_sem_o_caminho_real(tmp_path, keys_env,
                                                                             monkeypatch, capsys):
    monkeypatch.delenv("BANCO_01_MARIADB_PASSWORD", raising=False)
    gravar(keys_env, "OUTRA=x\n", 0o400)

    codigo = keys_cmd(tmp_path, "--criar")

    erro = capsys.readouterr().err
    assert codigo == 2 and "não consegui gravar em ~/.config/sw-infra-audit/keys.env" in erro
    assert str(tmp_path) not in erro and "Traceback" not in erro
