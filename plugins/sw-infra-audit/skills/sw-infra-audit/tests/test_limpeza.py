# tests/test_limpeza.py
"""O que a IA lê de uma ferramenta: segredo comum some, dado útil fica, e 4 MB não travam."""
import json
import time

import pytest

from lib import limpeza

SEGREDO = "v4l0r-plantado-9f3"
JWT = "eyJ" + "hbGciOiJIUzI1NiJ9" + "." + "eyJzdWIiOiIxIn0" + "." + "c2lnbmF0dXJh"
PEM = "-----BEGIN RSA " + "PRIVATE KEY-----\nTUlJRXBB\nS0NBUUVB\n"
FIM_DO_PEM = "-----END RSA " + "PRIVATE KEY-----"


def limpo(corpo, ocultar=str):
    return limpeza.limpar(corpo, ocultar)


@pytest.mark.parametrize("nome", ["password", "db_password", "dbpassword", "clientSecret", "accessToken",
                                  "api_key", "apiKey", "APIKey", "apikey", "private-key", "Authorization",
                                  "set-cookie", "credentials", "db_pass", "password1", "api_keys", "secret_key"])
@pytest.mark.parametrize("valor", [SEGREDO, 48151623, [SEGREDO, "b"], {"interno": SEGREDO}])
def test_campo_com_nome_de_segredo_perde_o_valor_inteiro(nome, valor):
    saida = json.loads(limpo(json.dumps({nome: valor, "disco": 98})))

    assert saida == {nome: "***", "disco": 98}


@pytest.mark.parametrize("objeto", [
    {"key": "env", "value": "producao"}, {"monkey": "caesar"}, {"total_tokens": 812},
    {"a": "http://h:9090", "disco": 98, "dono": "x@y.z"}, {"tokenValido": True, "password": None},
    {"secret_scanning": {"status": "enabled"}, "secret_type": "chave de API"}, {"pass": 12, "bypass": 1},
    {"titulo": "erro ao autenticar", "url": "https://exemplo.test/d/abc?from=now-6h"}])
def test_dado_util_nao_e_apagado(objeto):
    assert json.loads(limpo(json.dumps(objeto))) == objeto


@pytest.mark.parametrize("par", [{"name": "DB_PASSWORD", "value": SEGREDO}, {"key": "apiKey", "value": SEGREDO},
                                 {"Name": "TOKEN", "Value": SEGREDO},
                                 {"name": "Banco", "key": "DB_PASSWORD", "value": SEGREDO}])
def test_par_nome_e_valor_segue_a_regra_do_nome(par):
    assert SEGREDO not in limpo(json.dumps([par])) and "***" in limpo(json.dumps([par]))


@pytest.mark.parametrize("linha", [
    f"password: {SEGREDO}", f"password: frase com espaco {SEGREDO}", f"DB_PASSWORD={SEGREDO}",
    "token" + f" = '{SEGREDO}'", "https://exemplo.test/x?api_key" + f"={SEGREDO}&pagina=2",
    f"SECRET_KEY={SEGREDO}", f"secretKey: {SEGREDO}", f"DB_PASS={SEGREDO}", f"cliente --password {SEGREDO} -h x",
    f"leitor:{SEGREDO}@tcp(banco.test:3306)/x", "https://hooks.slack.com/services" + f"/T0/B0/{SEGREDO}",
    "chave eyJrIjoi" + SEGREDO.replace("-", "") * 2, "remoto glc_" + SEGREDO.replace("-", ""),
    f"Authorization: Digest usuario {SEGREDO}", f"enviado Bearer {SEGREDO}", f"sessao {JWT}",
    "remoto ghp_" + SEGREDO.replace("-", ""), "remoto github_pat_" + SEGREDO.replace("-", ""),
    "remoto glsa_" + SEGREDO.replace("-", ""), "remoto AKIA" + "ABCDEFGHIJKLMNOP",
    f"postgres://leitor:{SEGREDO}@banco.test:5432/x", f"amqp://leitor:p@/{SEGREDO}@fila.test"])
def test_segredo_em_texto_some(linha):
    for corpo in (linha, json.dumps({"linha": linha}), f"antes\n{linha}\ndepois"):
        saida = limpo(corpo)
        assert "***" in saida
        for proibido in (SEGREDO, SEGREDO.replace("-", ""), JWT, "ABCDEFGHIJKLMNOP"):
            assert proibido not in saida


@pytest.mark.parametrize("nome", ["password", "token", "api_key", "Cookie"])
@pytest.mark.parametrize("camadas", [1, 2])
def test_json_escapado_dentro_da_linha_de_log(nome, camadas):
    """Loki: `body="{\\"password\\":\\"x\\"}"`. A linha não é JSON, e as aspas vêm com barra."""
    corpo = json.dumps({nome: f'a"b,c {SEGREDO}', "fim": 1})
    for _ in range(camadas):
        corpo = json.dumps(corpo)

    for linha in (f"level=error body={corpo}", json.dumps({"values": [["1", f"level=error body={corpo}"]]})):
        saida = limpo(linha)
        assert SEGREDO not in saida and "***" in saida and "level=error" in saida


def test_valor_com_virgula_ou_aspa_some_inteiro_e_o_campo_seguinte_fica():
    assert limpo(f"password: ab,{SEGREDO}, disco: 98") == "password: ***, disco: 98"
    assert limpo('x {"password": "ab\\"' + SEGREDO + '", "disco": 98}') == 'x {"password": ***, "disco": 98}'
    assert limpo('body="{\\"token\\":\\"' + SEGREDO + '\\",\\"disco\\":98}"') == 'body="{\\"token\\":***,\\"disco\\":98}"'


@pytest.mark.parametrize("fim", [FIM_DO_PEM, ""])
def test_chave_privada_some_mesmo_sem_o_fim(fim):
    for corpo in (PEM + fim, json.dumps({"conteudo": PEM + fim})):
        assert "TUlJRXBB" not in limpo(corpo) and "S0NBUUVB" not in limpo(corpo)


def test_json_dentro_de_texto_dentro_de_json():
    """Linha de log do Loki: um JSON guardado como texto."""
    linha = json.dumps({"msg": "ok", "password": f"a,b {SEGREDO}"})

    saida = json.loads(limpo(json.dumps({"values": [["1", linha]]})))

    assert json.loads(saida["values"][0][1]) == {"msg": "ok", "password": "***"}


def test_um_json_por_linha_continua_json():
    corpo = "\n".join(["inicio", json.dumps({"token": SEGREDO, "n": 1}), json.dumps({"n": 2}), f"senha={SEGREDO}"])

    linhas = limpo(corpo).split("\n")

    assert linhas[0] == "inicio" and linhas[3] == "senha=***"
    assert [json.loads(x) for x in linhas[1:3]] == [{"token": "***", "n": 1}, {"n": 2}]


def test_ocultar_vale_para_texto_valor_e_nome_de_campo():
    def ocultar(texto):
        return texto.replace("propria", "***")

    assert "propria" not in limpo(json.dumps({"propria": ["x propria y"]}), ocultar)
    assert "propria" not in limpo("eco: propria", ocultar)
    assert json.loads(limpo('{"eco": 48151623, "n": 7}', lambda t: t.replace("48151623", "***"))) == {
        "eco": "***", "n": 7}


def test_caractere_de_controle_nao_chega_ao_terminal_nem_esconde_segredo():
    saida = limpo(f"\x1b[31mpass\x00word={SEGREDO}\r\u2028\x9b fim")

    assert SEGREDO not in saida and not set(saida) & set("\x1b\x00\r\u2028\x9b")
    assert not set(limpo(json.dumps({"a": "x\u2028\x9by"}))) & set("\u2028\x9b")


def test_caractere_invisivel_nao_esconde_texto_do_dono():
    assert limpo("a\u200bb\u202ec\U000e0041d\ufeffe") == "abcde"


QUATRO_MB = 4 * 1024 * 1024


@pytest.mark.parametrize("corpo", [
    json.dumps([{"name": f"painel {i}", "estado": "ok", "token": "x", "valor": i} for i in range(62000)]),
    "a" * QUATRO_MB, "eyJ" + "a-eyJ" * (QUATRO_MB // 5), "://a:" * (QUATRO_MB // 5),
    ("token" + "=") * (QUATRO_MB // 6), ("token" + ": a,") * (QUATRO_MB // 9),
    ("token" + '=\\"') * (QUATRO_MB // 8), "password " * (QUATRO_MB // 9), "[" * QUATRO_MB, "{\n" * (QUATRO_MB // 2),
    ("-----BEGIN " + "PRIVATE KEY-----") * (QUATRO_MB // 27)],
    ids=["json", "linha-unica", "jwt", "url", "token", "token-virgula", "token-escapado", "palavra", "aninhado", "linhas", "pem"])
def test_quatro_mb_em_menos_de_cinco_segundos(corpo):
    inicio = time.process_time()

    limpeza.limpar(corpo, str)

    assert time.process_time() - inicio < 5
