# tests/test_credencial_ferramenta.py
"""A chave de uma ferramenta: três formas de cabeçalho, presa ao servidor dela, e sem forma
nenhuma dela no texto que a IA lê."""
import base64
import http.server
import json
import threading
import time
from urllib.parse import quote

import pytest

from lib import credencial, http_get, limpeza
from test_keys import VALOR, gravar

NOME = "GRAFANA_TOKEN"


@pytest.fixture
def servidor():
    """Servidor local que guarda os cabeçalhos recebidos."""
    recebidos = []

    class Mao(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            recebidos.append(self.headers)
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"{}")

        def log_message(self, *_):
            pass

    s = http.server.HTTPServer(("127.0.0.1", 0), Mao)
    threading.Thread(target=s.serve_forever, args=(0.01,), daemon=True).start()
    yield f"http://127.0.0.1:{s.server_port}", recebidos
    s.shutdown()
    s.server_close()


def alvo(url="https://grafana.exemplo.test", **campos):
    return {"nome": "grafana", "tipo": "ferramenta", "url": url, "chave_env": NOME, "chave_modo": "bearer",
            **campos}


@pytest.mark.parametrize("campos, cabecalho, esperado", [
    ({}, "Authorization", f"Bearer {VALOR}"),
    ({"chave_modo": "cabecalho", "chave_cabecalho": "X-API-Key"}, "X-API-Key", VALOR),
    ({"chave_modo": "basic", "usuario": "leitor"}, "Authorization",
     "Basic " + base64.b64encode(f"leitor:{VALOR}".encode()).decode())])
def test_cada_modo_manda_o_seu_cabecalho(servidor, keys_env, campos, cabecalho, esperado):
    url, recebidos = servidor
    gravar(keys_env, f"{NOME}={VALOR}\n")

    cred = credencial.de_ferramenta(alvo(url, **campos))
    status, _ = http_get.get_autenticado(url + "/api", [http_get.destino(url)], cred, alvo="grafana")

    assert status == 200 and recebidos[0][cabecalho] == esperado


def test_chave_nao_vai_para_outro_servidor(servidor, keys_env):
    url, recebidos = servidor
    gravar(keys_env, f"{NOME}={VALOR}\n")

    cred = credencial.de_ferramenta(alvo("https://grafana.exemplo.test"))
    http_get.get_autenticado(url + "/api", [http_get.destino(url)], cred, alvo="grafana")

    assert VALOR not in str(recebidos[0])


def test_sem_chave_env_a_leitura_e_anonima():
    assert credencial.de_ferramenta({"nome": "g", "tipo": "ferramenta", "url": "https://g.test"}) is None


@pytest.mark.parametrize("no_ambiente", [None, ""])
def test_chave_ausente_ou_vazia_e_dita_pelo_nome(monkeypatch, no_ambiente):
    monkeypatch.delenv(NOME, raising=False)
    if no_ambiente is not None:
        monkeypatch.setenv(NOME, no_ambiente)

    with pytest.raises(credencial.CredencialFaltando, match=NOME):
        credencial.de_ferramenta(alvo())
    assert credencial.situacao([NOME]) == {NOME: "faltando"}


def test_chave_que_nao_cabe_num_cabecalho_e_recusada_sem_ser_citada(keys_env):
    gravar(keys_env, f"{NOME}={VALOR}ção\n")

    with pytest.raises(credencial.CredencialRecusada) as erro:
        credencial.de_ferramenta(alvo())

    assert VALOR not in str(erro.value)


def test_chave_com_espaco_na_ponta_e_recusada(keys_env):
    """O servidor tira o espaço e aceita a chave, e aí `ocultar` procuraria outra coisa."""
    gravar(keys_env, f"{NOME}={VALOR} \n")

    with pytest.raises(credencial.CredencialRecusada, match="espaço"):
        credencial.de_ferramenta(alvo())


def test_ocultar_nao_deixa_a_limpeza_lenta(keys_env):
    gravar(keys_env, f"{NOME}={VALOR}\n")
    cred = credencial.de_ferramenta(alvo())
    corpo = json.dumps([7] * (4 * 1024 * 1024 // 3))
    inicio = time.process_time()

    limpeza.limpar(corpo, cred.ocultar)

    assert time.process_time() - inicio < 5


def test_ocultar_tira_todas_as_formas_da_chave(keys_env):
    chave = VALOR + '/"+x'
    gravar(keys_env, f"{NOME}={chave}\n")
    cred = credencial.de_ferramenta(alvo(chave_modo="basic", usuario="leitor"))
    formas = [chave, base64.b64encode(chave.encode()).decode(), base64.b64encode(f"leitor:{chave}".encode()).decode(),
              quote(chave, safe=""), quote(chave), json.dumps(chave)[1:-1]]

    saida = cred.ocultar(" | ".join(formas))

    assert saida == " | ".join(["***"] * 6) and chave not in repr(cred)
