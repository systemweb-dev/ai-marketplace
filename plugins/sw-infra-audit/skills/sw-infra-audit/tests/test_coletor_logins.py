# tests/test_coletor_logins.py
"""A leitura do registro de entradas: só vale com a entrada da própria auditoria."""
import json
from email.utils import formatdate

import pytest

import collect
from apoio_host import SAIDAS_PADRAO, Falha, runner_falso
from lib import adaptadores, logins
from lib.coletores import host
from lib.orcamento import Prazo

AGORA = 1_798_000_000
IP = "203.0.113.7"
SO_CHAVE = "passwordauthentication no\nkbdinteractiveauthentication no\nusepam yes\nauthenticationmethods any\n"
COM_SENHA = SO_CHAVE.replace("passwordauthentication no", "passwordauthentication yes")
SEM_NADA = "-- No entries --\n"


def linha(s, pid, texto):
    return f"{AGORA + s}.000000 banco-1 sshd[{pid}]: {texto}\n"


PROVA = linha(2, 900, "Accepted publickey for root from 198.51.100.4 port 1 ssh2: ED25519 SHA256:abc")
ERROS = "".join(linha(n - 600, n, f"Failed password for invalid user MARCADOR from {IP} port 1 ssh2") for n in range(1, 7))
ENTROU = linha(-500, 50, f"Accepted password for deploy from {IP} port 1 ssh2")


def coletar(monkeypatch, chamadas=None, alvo=(), **saidas):
    todas = {**SAIDAS_PADRAO, "ssh_hora": formatdate(AGORA).replace("-0000", "+0000"), "ssh_registro": PROVA, "ssh_config": SO_CHAVE,
             "ssh_cobertura": f"{AGORA - 800000}.0 banco-1 kernel: x\n", **saidas}
    monkeypatch.setattr("lib.runner.run_ssh", runner_falso(todas, chamadas=chamadas))
    alvo = {"nome": "banco-01", "tipo": "host", "ssh_destino": "root@banco-01", "componente": [], **dict(alvo)}
    contexto = {"timeout": 20, "http_timeout": 8, "orcamento": 120, "orcamento_urls": 120, "janela": "24h",
                "at": "2026-12-30T10:00:00Z"}
    return collect.coletar_alvo(alvo, host.coletar, contexto, adaptadores.todos())


def regras(registro):
    return [a["regra"] for a in registro["achados"] if a["regra"] in logins.REGRAS_PRODUZIDAS]


def test_servidor_calmo_lido_por_inteiro(monkeypatch):
    registro = coletar(monkeypatch)

    assert registro["fatos"]["logins"] == {
        "lido": True, "maquina": "banco-1", "tentativas": 0, "ultimo_erro": None, "aceita_senha": "nao", "desde": None,
        "sem_conferir": 0, "descartou": False}
    assert regras(registro) == []


def test_invasao_e_senha_aberta_viram_achado_sem_o_texto_do_atacante(monkeypatch):
    registro = coletar(monkeypatch, ssh_registro=ERROS + ENTROU + PROVA, ssh_config=COM_SENHA)

    assert regras(registro) == ["entrada_suspeita", "senha_sob_ataque"]
    assert registro["achados"][0]["quem"] == f"{IP}, com a conta deploy"
    assert "MARCADOR" not in json.dumps(registro)


ANTIGA = linha(-60, 900, "Accepted publickey for root from 198.51.100.4 port 1 ssh2: ED25519 SHA256:abc")


@pytest.mark.parametrize("saidas, motivo", [
    ({"ssh_registro": SEM_NADA}, "não apareceu"), ({"ssh_registro": ERROS + ANTIGA}, "não apareceu"),
    ({"ssh_registro": linha(2, 9, "texto de outra versão")}, "formato inesperado"),
    ({"ssh_registro": Falha("No journal files were found")}, "No journal files"), ({"ssh_hora": Falha("sem date")}, "sem date"),
], ids=["vazio", "entrada-antiga", "formato", "falha", "sem-hora"])
def test_sem_a_prova_nao_conta_como_lido(monkeypatch, saidas, motivo):
    registro = coletar(monkeypatch, **saidas)

    assert registro["fatos"]["logins"]["lido"] is False and motivo in registro["fatos"]["logins"]["motivo"]
    assert regras(registro) == []


def test_a_prova_vem_de_conexao_nova_e_pode_atrasar(monkeypatch):
    novas = []

    def registro_atrasado(nova):
        novas.append(nova)
        return PROVA if len(novas) == 2 else SEM_NADA

    registro = coletar(monkeypatch, ssh_registro=registro_atrasado)

    assert registro["fatos"]["logins"]["lido"] is True and novas == [True, True]


def test_acesso_restrito_diz_o_que_liberar(monkeypatch):
    registro = coletar(monkeypatch, alvo={"acesso_restrito": True}, ssh_registro=SEM_NADA)

    assert "libere nele" in registro["fatos"]["logins"]["motivo"]


def test_registro_curto_diz_desde_quando(monkeypatch):
    registro = coletar(monkeypatch, ssh_cobertura=SEM_NADA, ssh_inicio=f"{AGORA - 86400}.0 banco-1 kernel: x\n")

    assert registro["fatos"]["logins"]["desde"] == logins.carimbo(AGORA - 86400)


def test_teto_de_linhas_busca_as_entradas_cortadas(monkeypatch):
    monkeypatch.setattr(logins, "TETO", 7)
    chamadas = []

    registro = coletar(monkeypatch, chamadas, ssh_registro=ERROS + PROVA,
                       ssh_entradas=PROVA + linha(-9000, 5, f"Accepted password for root from {IP} port 1 ssh2"))

    assert "ssh_entradas" in chamadas
    assert registro["fatos"]["logins"]["desde"] == logins.carimbo(AGORA - 599)
    assert registro["fatos"]["logins"]["sem_conferir"] == 1


def test_teto_sem_as_entradas_cortadas_diz_que_nao_leu(monkeypatch):
    monkeypatch.setattr(logins, "TETO", 7)

    registro = coletar(monkeypatch, ssh_registro=ERROS + PROVA, ssh_entradas=Falha("sem --grep"))

    assert registro["fatos"]["logins"]["sem_conferir"] is None


def test_sem_saber_o_inicio_do_registro_vale_a_primeira_linha_do_ssh(monkeypatch):
    registro = coletar(monkeypatch, ssh_registro=ERROS + PROVA, ssh_cobertura=SEM_NADA, ssh_inicio=Falha("x"))

    assert registro["fatos"]["logins"]["desde"] == logins.carimbo(AGORA - 599)


def test_falta_de_permissao_diz_qual_grupo():
    aviso = ["Hint: You are currently not seeing messages from other users and the system."]

    assert "systemd-journal" in host._sem_prova({}, [], [], aviso)


def test_cobertura_que_falhou_nao_inventa_data_antiga(monkeypatch):
    registro = coletar(monkeypatch, ssh_cobertura=Falha("tempo esgotado"), ssh_inicio=f"{AGORA - 90 * 86400}.0 banco-1 kernel: x\n")

    assert registro["fatos"]["logins"]["desde"] is None


def test_registro_curto_avisa_da_entrada_sem_a_hora_anterior(monkeypatch):
    entrada = linha(-86300, 5, f"Accepted password for root from {IP} port 1 ssh2")
    registro = coletar(monkeypatch, ssh_registro=entrada + PROVA, ssh_cobertura=SEM_NADA,
                       ssh_inicio=f"{AGORA - 86400}.0 banco-1 kernel: x\n")

    assert registro["fatos"]["logins"]["sem_conferir"] == 1


def test_linhas_descartadas_pelo_servidor_sao_vistas(monkeypatch):
    aviso = f"{AGORA - 50}.000000 banco-1 systemd-journald[300]: Suppressed 812 messages from ssh.service\n"

    assert coletar(monkeypatch, ssh_registro=aviso + PROVA)["fatos"]["logins"]["descartou"] is True


def test_so_senha_errada_nao_e_formato_inesperado_e_guarda_a_maquina(monkeypatch):
    lido = coletar(monkeypatch, ssh_registro=ERROS)["fatos"]["logins"]

    assert "não apareceu" in lido["motivo"] and lido["maquina"] == "banco-1"


def test_sem_a_hora_do_servidor_nem_tenta_ler(monkeypatch):
    chamadas = []

    coletar(monkeypatch, chamadas, ssh_hora=Falha("sem date"))

    assert "ssh_registro" not in chamadas


def test_teto_e_o_mesmo_do_comando():
    from lib import catalogo_host

    assert f"--lines={logins.TETO} " in catalogo_host.carregar()["comandos"]["ssh_registro"] + " "


def test_todos_os_comandos_dividem_um_prazo(monkeypatch):
    relogio = iter(range(0, 10_000, 25))
    monkeypatch.setattr(host, "Prazo", lambda segundos: Prazo(segundos, agora=lambda: next(relogio)))
    chamadas = []

    registro = coletar(monkeypatch, chamadas)

    assert registro["fatos"]["logins"]["lido"] is False
    assert "passou de 60 segundos" in registro["fatos"]["logins"]["motivo"]
    assert len([c for c in chamadas if c.startswith("ssh_")]) <= 2
