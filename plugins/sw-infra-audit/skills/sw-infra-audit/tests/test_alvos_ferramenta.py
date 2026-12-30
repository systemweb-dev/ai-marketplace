# tests/test_alvos_ferramenta.py
"""O bloco `tipo = "ferramenta"`: o que ele exige, o que recusa, e nunca repetir uma chave colada."""
import re

import pytest

from lib import alvos

BASE = {"nome": "grafana", "tipo": "ferramenta", "url": "https://grafana.exemplo.test/grafana",
        "olhar": "alertas disparando"}
COM_CHAVE = {**BASE, "chave_env": "GRAFANA_TOKEN", "chave_modo": "bearer"}


def ler(tmp_path, campos):
    linhas = [f"{k} = {v if isinstance(v, int) else chr(34) + v + chr(34)}" for k, v in campos.items()]
    caminho = tmp_path / "alvos.toml"
    caminho.write_text("[[alvo]]\n" + "\n".join(linhas) + "\n", encoding="utf-8")
    return alvos.ler(caminho)[0]


@pytest.mark.parametrize("campos", [
    BASE, COM_CHAVE, {**COM_CHAVE, "max_leituras": 80},
    {**COM_CHAVE, "chave_modo": "basic", "usuario": "leitor"},
    {**COM_CHAVE, "chave_modo": "cabecalho", "chave_cabecalho": "X-API-Key"}])
def test_bloco_valido_volta_como_foi_escrito(tmp_path, campos):
    assert ler(tmp_path, campos) == [{**campos, "componente": []}]


@pytest.mark.parametrize("campos, motivo", [
    ({k: v for k, v in BASE.items() if k != "olhar"}, "sem olhar"),
    ({**BASE, "url": "https://g.test/?org=1"}, "sem `?` nem `#`"),
    ({**BASE, "url": "https://g.test/#x"}, "sem `?` nem `#`"),
    ({**BASE, "chave_env": "GRAFANA_TOKEN"}, "chave_env e chave_modo"),
    ({**BASE, "chave_modo": "bearer"}, "chave_env e chave_modo"),
    ({**COM_CHAVE, "chave_modo": "oauth"}, "chave_modo precisa ser"),
    ({**COM_CHAVE, "chave_modo": "basic"}, "exige usuario"),
    ({**COM_CHAVE, "usuario": "leitor"}, "usuario só vale"),
    ({**COM_CHAVE, "chave_modo": "cabecalho"}, "exige chave_cabecalho"),
    ({**COM_CHAVE, "chave_cabecalho": "X-API-Key"}, "chave_cabecalho só vale"),
    ({**COM_CHAVE, "chave_modo": "cabecalho", "chave_cabecalho": "X: y"}, "letras, dígitos e hífen"),
    ({**COM_CHAVE, "chave_modo": "cabecalho", "chave_cabecalho": "hOsT"}, "letras, dígitos e hífen"),
    ({**BASE, "olhar": 7}, "olhar é um texto"),
    ({**BASE, "max_leituras": 0}, "inteiro de 1 a 500"),
    ({**BASE, "max_leituras": 501}, "inteiro de 1 a 500"),
    ({**BASE, "max_leituras": "50"}, "inteiro de 1 a 500")])
def test_bloco_errado_diz_o_que_arrumar(tmp_path, campos, motivo):
    with pytest.raises(alvos.AlvoInvalido, match=re.escape(motivo)):
        ler(tmp_path, campos)


def test_chave_colada_no_lugar_do_nome_nao_e_repetida(tmp_path):
    with pytest.raises(alvos.AlvoInvalido, match="chave_env precisa ser o NOME") as erro:
        ler(tmp_path, {**COM_CHAVE, "chave_env": "v4l0r-plantado-9f3"})

    assert "v4l0r" not in str(erro.value)


def test_ferramenta_nao_tem_componente(tmp_path):
    caminho = tmp_path / "alvos.toml"
    caminho.write_text('[[alvo]]\nnome = "g"\ntipo = "ferramenta"\nurl = "https://g.test"\nolhar = "x"\n'
                       '[[alvo.componente]]\nnome = "a"\n', encoding="utf-8")

    with pytest.raises(alvos.AlvoInvalido, match="não tem componente"):
        alvos.ler(caminho)
