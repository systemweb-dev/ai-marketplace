# tests/test_configurar_leitura_nome_sugerido.py
"""Sem --senha-env, o comando grava o nome no padrão ALVO_COMPONENTE_TIPO."""
import configurar
from lib import alvos

MOLDE = ('[[alvo]]\nnome = "{alvo}"\ntipo = "host"\nssh_destino = "root@10.0.0.10"\n'
         '[[alvo.componente]]\nnome = "mariadb"\npapel = "banco"\nproduto = "mariadb"\n'
         'origem = "unidade:mariadb.service"\n')


def gravar_leitura(tmp_path, alvo, *extra):
    caminho = tmp_path / "alvos.toml"
    caminho.write_text(MOLDE.format(alvo=alvo), encoding="utf-8")
    caminho.chmod(0o600)
    codigo = configurar.main(["leitura", "--alvo", alvo, "--componente", "mariadb", "--modo",
                              "senha", "--usuario", "leitor", *extra, "--infra", str(caminho)])
    return codigo, caminho


def test_sem_senha_env_grava_o_nome_no_padrao_e_avisa_onde_preencher(tmp_path, capsys):
    codigo, caminho = gravar_leitura(tmp_path, "banco-01")

    componente = alvos.ler(caminho)[0][0]["componente"][0]
    saida = capsys.readouterr().out
    assert codigo == 0 and componente["senha_env"] == "BANCO_01_MARIADB_PASSWORD"
    assert "BANCO_01_MARIADB_PASSWORD" in saida and "keys --criar" in saida


def test_nome_informado_continua_valendo(tmp_path):
    codigo, caminho = gravar_leitura(tmp_path, "banco-01", "--senha-env", "SENHA_BANCO_01")

    assert codigo == 0
    assert alvos.ler(caminho)[0][0]["componente"][0]["senha_env"] == "SENHA_BANCO_01"


def test_alvo_que_nao_vira_nome_valido_pede_o_senha_env(tmp_path, capsys):
    original = MOLDE.format(alvo="9banco")

    codigo, caminho = gravar_leitura(tmp_path, "9banco")

    assert codigo == 2 and caminho.read_text(encoding="utf-8") == original
    assert "informe um com --senha-env" in capsys.readouterr().err
