# tests/test_configurar_ferramenta.py
"""`configurar.py ferramenta`: grava o bloco, prepara a linha da chave e nunca pede nem mostra o valor."""
from pathlib import Path

import pytest

import configurar
from lib import alvos

EXISTENTE = '# meus alvos\n[[alvo]]\nnome = "site"\ntipo = "http"\nurl = "https://site.exemplo.test"\n'


@pytest.fixture
def infra(tmp_path):
    caminho = tmp_path / "alvos.toml"
    caminho.write_text(EXISTENTE, encoding="utf-8")
    caminho.chmod(0o600)
    return caminho


def rodar(infra, *args, nome="grafana", url="https://grafana.exemplo.test"):
    return configurar.main(["ferramenta", "--infra", str(infra), "--projeto", str(infra.parent / "config.toml"),
                            "--nome", nome, "--url", url, "--olhar", 'alertas "disparando" e erros', *args])


@pytest.mark.parametrize("args, campos", [
    ([], {}),
    (["--modo", "bearer"], {"chave_env": "GRAFANA_TOKEN", "chave_modo": "bearer"}),
    (["--modo", "cabecalho", "--cabecalho", "X-API-Key"],
     {"chave_env": "GRAFANA_API_KEY", "chave_modo": "cabecalho", "chave_cabecalho": "X-API-Key"}),
    (["--modo", "basic", "--usuario", "leitor", "--max-leituras", "80"],
     {"chave_env": "GRAFANA_PASSWORD", "chave_modo": "basic", "usuario": "leitor", "max_leituras": 80}),
    (["--modo", "bearer", "--chave-env", "OUTRA"], {"chave_env": "OUTRA", "chave_modo": "bearer"})])
def test_grava_o_bloco_e_a_linha_da_chave(infra, keys_env, args, campos):
    assert rodar(infra, *args) == 0

    assert infra.read_text(encoding="utf-8").startswith(EXISTENTE)
    assert alvos.ler(infra)[0][1] == {"nome": "grafana", "tipo": "ferramenta", "url": "https://grafana.exemplo.test",
                                      "olhar": 'alertas "disparando" e erros', **campos, "componente": []}
    assert (infra.parent / "alvos.toml.bak").read_text(encoding="utf-8") == EXISTENTE
    if campos:
        assert f"\n{campos['chave_env']}=\n" in keys_env.read_text(encoding="utf-8")
    else:
        assert not keys_env.exists()


@pytest.mark.parametrize("args, motivo", [
    (["--modo", "basic"], "exige usuario"),
    (["--chave-env", "OUTRA"], "só valem juntos"),
    (["--max-leituras", "900"], "inteiro de 1 a 500")])
def test_pedido_invalido_deixa_o_arquivo_como_estava(infra, keys_env, capsys, args, motivo):
    assert rodar(infra, *args) == 2

    assert infra.read_text(encoding="utf-8") == EXISTENTE and not keys_env.exists()
    assert motivo in capsys.readouterr().err


def test_nome_repetido_e_recusado(infra, capsys):
    assert rodar(infra, nome="SITE") == 2

    assert infra.read_text(encoding="utf-8") == EXISTENTE and "duas vezes" in capsys.readouterr().err


def test_chave_colada_no_lugar_do_nome_nao_vai_a_tela_nem_a_arquivo(infra, capsys):
    assert rodar(infra, "--modo", "bearer", "--chave-env", "v4l0r-plantado-9f3") == 2

    tela = capsys.readouterr()
    assert "v4l0r" not in tela.out + tela.err
    assert not any("v4l0r" in a.read_text(encoding="utf-8") for a in infra.parent.iterdir() if a.is_file())


@pytest.mark.parametrize("campo, valor", [
    ("--url", "v4l0r-plantado-9f3"), ("--url", "https://g.test:v4l0r-plantado-9f3"),
    ("--url", "https://v4l0r-plantado-9f3@g.test"), ("--nome", "v4l0r/plantado"),
    ("--modo", "v4l0r-plantado-9f3"), ("--max-leituras", "v4l0r-plantado-9f3"),
    ("--cabecalho", "v4l0r-plantado-9f3"), ("", "v4l0r-plantado-9f3"), ("", "--c=v4l0r-plantado-9f3")])
def test_chave_colada_em_qualquer_campo_nao_e_repetida(infra, capsys, campo, valor):
    args = {"--nome": "grafana", "--url": "https://grafana.exemplo.test", "--olhar": "x", "--modo": "cabecalho",
            "--cabecalho": "X-API-Key", "--infra": str(infra), "--projeto": str(infra.parent / "config.toml")}
    if campo:
        args[campo] = valor

    try:
        codigo = configurar.main(["ferramenta", *(x for par in args.items() for x in par), *([] if campo else [valor])])
    except SystemExit as erro:            # o argparse sai por exceção
        codigo = erro.code

    tela = capsys.readouterr()
    assert codigo == 2 and "v4l0r" not in tela.out + tela.err
    assert infra.read_text(encoding="utf-8") == EXISTENTE


def test_texto_que_nao_vira_utf8_nao_esvazia_o_arquivo(infra, capsys):
    codigo = configurar.main(["ferramenta", "--infra", str(infra), "--projeto", str(infra.parent / "config.toml"),
                              "--nome", "grafana", "--url", "https://g.test", "--olhar", "n\udce3o vistos"])

    assert codigo == 2 and infra.read_text(encoding="utf-8") == EXISTENTE
    assert "nada foi gravado" in capsys.readouterr().err


def test_disco_que_falha_no_meio_volta_ao_original(infra, monkeypatch, capsys):
    de_verdade, chamadas = Path.write_bytes, []

    def falha_na_primeira(caminho, dados):
        if caminho == infra and not chamadas:
            chamadas.append(1)
            de_verdade(caminho, dados[:5])
            raise OSError("disco cheio")
        return de_verdade(caminho, dados)
    monkeypatch.setattr(Path, "write_bytes", falha_na_primeira)

    assert rodar(infra) == 2

    assert infra.read_text(encoding="utf-8") == EXISTENTE and "desfeita" in capsys.readouterr().err


def test_sem_alvos_toml_manda_criar_o_primeiro(tmp_path, capsys):
    assert rodar(tmp_path / "alvos.toml") == 2

    assert "migrar" in capsys.readouterr().err


def test_chave_em_http_avisa_antes_do_primeiro_envio(infra, capsys):
    rodar(infra, "--modo", "bearer", url="http://grafana.interno:3000")
    com_chave = capsys.readouterr().out
    rodar(infra, nome="loki", url="http://loki.interno:3100")

    assert "sem criptografia" in com_chave and "sem criptografia" not in capsys.readouterr().out


def test_projeto_que_escolhe_alvos_e_avisado(infra, capsys):
    (infra.parent / "config.toml").write_text('alvos = ["site"]\n', encoding="utf-8")

    rodar(infra)

    assert 'acrescente "grafana"' in capsys.readouterr().out


def test_keys_lista_a_chave_da_ferramenta(infra, keys_env, capsys):
    rodar(infra, "--modo", "bearer")
    capsys.readouterr()

    assert configurar.main(["keys", "--infra", str(infra)]) == 0
    assert "GRAFANA_TOKEN: faltando" in capsys.readouterr().out
