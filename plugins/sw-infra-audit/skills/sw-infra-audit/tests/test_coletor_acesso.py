# tests/test_coletor_acesso.py
"""A leitura do que dá poder sobre o servidor: o que não foi lido aparece como falta, com o motivo."""
import json

import pytest

from apoio_host import Falha, Parcial, runner_falso
from lib import acesso_novo
from lib.coletores import acesso_host
from lib.orcamento import Prazo

IMPRESSAO = "SHA256:" + "b" * 43
RAIZ, OUTRO = "/root/.ssh/authorized_keys", "/root/.ssh/authorized_keys2"
ID = "c" * 64
SAIDAS = {
    "maquina": "no-1\n", "contas": "root:x:0:0:root:/root:/bin/bash\n",
    "ssh_config": "authorizedkeysfile .ssh/authorized_keys .ssh/authorized_keys2\n",
    f"chaves_linhas:{RAIZ} {OUTRO}": Parcial(f"{RAIZ}:1\n", f"grep: {OUTRO}: No such file or directory\n"),
    f"chaves_impressoes:{RAIZ}": f"256 {IMPRESSAO} ana@casa (ED25519)\n",
    "tarefas_cron": Parcial("a" * 64 + "  /etc/cron.d/limpa\n", "find: '/etc/anacrontab': No such file or directory\n"),
    "tarefas_systemd": "", "portas": 'LISTEN 0 128 0.0.0.0:22 0.0.0.0:* users:(("sshd",pid=1,fd=3))\n',
    "containers_soltos": f"{ID}\tproxy\t0.0.0.0:80->80/tcp\t\"\"\n",
    f"containers_poderes:{ID}": f'{ID}\tfalse\t\tnull\t[{{"Type":"bind","Source":"/var/run/docker.sock"}}]\n',
}
CONTEXTO = {"timeout": 20}


def ler(monkeypatch, alvo=(), chamadas=None, **trocas):
    trocas = {{"linhas": f"chaves_linhas:{RAIZ} {OUTRO}", "impressoes": f"chaves_impressoes:{RAIZ}",
               "inspect": f"containers_poderes:{ID}"}.get(k, k): v for k, v in trocas.items()}
    monkeypatch.setattr("lib.runner.run_ssh", runner_falso({**SAIDAS, **trocas}, chamadas=chamadas))
    return acesso_host.ler({"ssh_destino": "root@srv", **dict(alvo)}, CONTEXTO)


def estados(lido, fonte):
    return {e["lido"] for e in lido["fontes"][fonte].values()}


def test_servidor_lido_por_inteiro(monkeypatch):
    chamadas = []
    lido = ler(monkeypatch, chamadas=chamadas)

    assert acesso_novo.faltas(lido) == [] and lido["maquina"] == "no-1" and lido["contas"] == ["root"]
    assert lido["fontes"]["chaves"]["root"]["itens"] == {IMPRESSAO: {"nome": "ana@casa", "valor": ""}}
    assert [i["valor"] for i in lido["fontes"]["containers"]["containers"]["itens"].values()] == ["controla o Docker"]
    assert [i["nome"] for i in lido["fontes"]["portas"]["containers"]["itens"].values()] == ["porta 80 (container proxy)"]
    assert len(chamadas) == 10                                 # cada conexão custa segundos


@pytest.mark.parametrize("linhas, impressoes, estado, com_chave", [
    (f"{RAIZ}:0\n{OUTRO}:0\n", None, "sim", False),                                              # vazio ou só comentário
    (f"{RAIZ}:2\n{OUTRO}:0\n", f"256 {IMPRESSAO} ana (ED25519)\n", "parte", True),               # o ssh-keygen pulou uma linha
    (f"{RAIZ}:1\n{OUTRO}:0\n", Falha("não abri a sessão", 255), "parte", False),
    (Parcial(f"{OUTRO}:0\n", f"grep: {RAIZ}: Permission denied\n"), None, "parte", False),
    (Parcial("", f"grep: {RAIZ}: Permission denied\ngrep: {OUTRO}: Permission denied\n"), None, "nao", False),
    (Parcial("", "grep: coisa que ninguém conhece\n"), None, "nao", False), (Falha("tempo"), None, "nao", False),
], ids=["vazio", "linha-pulada", "formato", "um-negado", "negados", "erro-novo", "falhou"])
def test_arquivo_de_chaves(monkeypatch, linhas, impressoes, estado, com_chave):
    lido = ler(monkeypatch, linhas=linhas, impressoes=impressoes)

    assert estados(lido, "chaves") == {estado} and bool(lido["fontes"]["chaves"]["root"]["itens"]) is com_chave
    assert bool(acesso_novo.faltas(lido)) is (estado != "sim")


@pytest.mark.parametrize("trocas, fonte, texto", [
    ({"contas": Falha("x")}, "chaves", "chaves de acesso"), ({"maquina": Falha("x")}, "containers", "nome do servidor"), ({"tarefas_cron": Falha("x")}, "tarefas", "/etc/cron.d"),
    ({"tarefas_systemd": Parcial("", "find: '/etc/systemd/system': Permission denied\n")}, "tarefas", "root"),
    ({"portas": Falha("x")}, "portas", "as portas"), ({"containers_soltos": Falha("permission denied")}, "containers", "os containers"),
    ({"inspect": Falha("x")}, "containers", "não respondeu"),
    ({"portas": "LISTEN 0 1 *:40000 *:*\n"}, "portas", "que programa"),
    ({"containers_soltos": f"{ID}\tproxy\t\n"}, "containers", "não conhece"),
])
def test_cada_falha_vira_falta_com_motivo(monkeypatch, trocas, fonte, texto):
    assert any(texto in falta for falta in acesso_novo.faltas(ler(monkeypatch, **trocas)))


def test_servidor_sem_docker_foi_lido_e_nao_tem_container(monkeypatch):
    lido = ler(monkeypatch, containers_soltos=Falha("command not found", 127))

    assert estados(lido, "containers") == {"sim"} and acesso_novo.faltas(lido) == []


def test_acesso_restrito_diz_o_que_liberar(monkeypatch):
    lido = ler(monkeypatch, alvo={"acesso_restrito": True}, tarefas_cron=Falha("x"))

    assert any("libere" in falta for falta in acesso_novo.faltas(lido))
    recusado = ler(monkeypatch, alvo={"acesso_restrito": True}, tarefas_cron=Parcial("", "comando recusado\n"))
    assert any("libere" in falta for falta in acesso_novo.faltas(recusado))


def test_depois_do_prazo_nada_mais_e_pedido_e_tudo_vira_falta(monkeypatch):
    agora = [0]

    def relogio():
        agora[0] += 9
        return agora[0]

    monkeypatch.setattr(acesso_host, "Prazo", lambda segundos: Prazo(segundos, relogio))
    chamadas = []
    lido = ler(monkeypatch, chamadas=chamadas)

    assert len(chamadas) < 10 and any("60 segundos" in falta for falta in acesso_novo.faltas(lido))


def test_texto_de_estranho_nao_entra_no_resultado(monkeypatch):
    lido = ler(monkeypatch, maquina="MARCADOR <b>\n", contas="MARCADOR<b>:x:0:0:MARCADOR:/root:/bin/bash\n",
               impressoes=f"256 {IMPRESSAO} MARCADOR <b> (ED25519)\n", tarefas_cron="a" * 64 + "  /etc/cron.d/MARCADOR <b>\n",
               portas='LISTEN 0 1 *:99 *:* users:(("MARCADOR <b>",pid=1,fd=3))\n',
               containers_soltos=f"{ID}\tproxy\t\t\"MARCADOR <b>\"\n")

    assert "MARCADOR" not in json.dumps(lido) and len(lido["contas"]) == 1


def test_erro_inesperado_nao_leva_junto_o_resto_do_servidor(monkeypatch):
    from tests.test_coletor_logins import coletar
    monkeypatch.setattr(acesso_host, "ler", lambda *_: 1 / 0)
    fatos = coletar(monkeypatch)["fatos"]

    assert fatos["logins"]["lido"] is True and acesso_novo.faltas(fatos["acesso_novo"])


def test_porta_publicada_fica_so_com_o_container_com_ou_sem_root(monkeypatch):
    for programa in ('users:(("docker-proxy",pid=1,fd=3))', ""):
        lido = ler(monkeypatch, portas=f"LISTEN 0 1 0.0.0.0:80 0.0.0.0:* {programa}\n")

        assert lido["fontes"]["portas"]["servidor"]["itens"] == {} and acesso_novo.faltas(lido) == []
