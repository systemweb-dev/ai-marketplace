# tests/test_acesso_no_cluster.py
"""O que o cluster mostra: poderes e portas dos serviços, e os containers soltos da máquina conectada."""
import json

import pytest

from lib import acesso_novo
from lib.coletores import docker

SERVICO = {"Spec": {"Name": "loja", "TaskTemplate": {"ContainerSpec": {
    "Image": "loja:1", "CapabilityAdd": ["CAP_SYS_ADMIN"], "Mounts": [{"Type": "bind", "Source": "/etc/localtime", "Target": "/x"}]}},
    "EndpointSpec": {"Ports": [{"PublishedPort": 8443, "TargetPort": 443, "Protocol": "tcp"},
                               {"PublishedPort": 53, "TargetPort": 53, "Protocol": "udp"}]}}}


def solto(nome, **host):
    return {"Name": f"/{nome}", "Config": {"Image": "x:1"}, "HostConfig": host, "Mounts": [], "State": {"Status": "running"}}


def ler(servicos=("loja",), inspecionados=("loja",), info=True, soltos=None):
    soltos = soltos or {"espiao": ("", solto("espiao", PidMode="host")), "loja.1": ("com.docker.swarm.service.name=loja", solto("loja.1", Privileged=True)),
                        "falso": ("com.docker.swarm.service.name=nada", solto("falso", Privileged=True))}

    def run(cmd, timeout):
        if cmd[:2] == ["docker", "info"]:
            return json.dumps({"Name": "no-1", "ServerVersion": "25", "Swarm": {"LocalNodeState": "active"}}) if info else None
        if cmd[:3] == ["docker", "service", "ls"]:
            return None if servicos is None else "\n".join(json.dumps({"Name": s, "Replicas": "1/1"}) for s in servicos)
        if cmd[:3] == ["docker", "service", "inspect"]:
            return json.dumps([SERVICO]) if cmd[-1] in inspecionados else None
        if cmd[:2] == ["docker", "ps"]:
            return "\n".join(json.dumps({"ID": n, "Names": n, "Labels": etiqueta, "Ports": ""}) for n, (etiqueta, _) in soltos.items())
        if cmd[:3] == ["docker", "container", "inspect"] and cmd[-1] in soltos:
            return json.dumps([soltos[cmd[-1]][1]]) if soltos[cmd[-1]][1] else None
        return ""
    return docker.assemble_report(run, timeout=5, context="c", generated_at="2026-12-31T00:00:00Z", connected_node=None)["acesso_novo"]


def poderes(lido, onde):
    return {i["nome"]: i["valor"] for i in lido["fontes"]["containers"][onde]["itens"].values()}


def test_servico_com_poder_porta_e_container_solto():
    lido = ler()

    assert poderes(lido, "servicos") == {"loja": "capacidade SYS_ADMIN"}
    assert [i["nome"] for i in lido["fontes"]["portas"]["servicos"]["itens"].values()] == ["porta 8443 (serviço loja)"]
    assert poderes(lido, "maquina no-1") == {"espiao": "vê os programas do servidor", "falso": "modo privilegiado"}
    assert acesso_novo.faltas(lido) == []


def test_servico_que_nao_responde_e_falta_e_nao_some():
    lido = ler(servicos=("loja", "mudo"))

    assert lido["fontes"]["containers"]["servicos"]["sem_ler"] == [acesso_novo.codigo("mudo")]
    assert lido["fontes"]["portas"]["servicos"]["lido"] == "parte" and acesso_novo.faltas(lido)


@pytest.mark.parametrize("caso", [{"inspecionados": ()}, {"servicos": None}], ids=["servico-mudo", "sem-lista"])
def test_container_de_servico_que_nao_foi_lido_nao_vira_solto(caso):
    lido = ler(soltos={"loja.1": ("com.docker.swarm.service.name=loja", solto("loja.1", Privileged=True))}, **caso)

    assert poderes(lido, "maquina no-1") == {} and acesso_novo.faltas(lido)


def test_container_solto_que_nao_responde_e_falta():
    lido = ler(soltos={"espiao": ("", None)})

    assert lido["fontes"]["containers"]["maquina no-1"]["sem_ler"] == [acesso_novo.codigo("espiao")]


def test_sem_lista_de_servicos_nem_nome_da_maquina_e_dito():
    lido = ler(servicos=None, info=False)

    assert len(lido["faltas"]) == 2 and lido["fontes"] == {"portas": {}, "containers": {}}
