# tests/test_ferramenta_fora_da_nota.py
"""Citar uma ferramenta não muda nota, contagem nem nome de sistema: ela só entra no inventário."""
import json

import collect
from lib import balanco, stacks
from lib.nota import nota_geral

SITE = '[[alvo]]\nnome = "site"\ntipo = "http"\nurl = "https://site.exemplo.test"\n'
FERRAMENTA = '\n[[alvo]]\nnome = "grafana"\ntipo = "ferramenta"\nurl = "https://grafana.exemplo.test"\nolhar = "x"\n'


def rodar(tmp_path, alvos):
    pasta = tmp_path / str(len(alvos))
    pasta.mkdir()
    (pasta / "alvos.toml").write_text(alvos, encoding="utf-8")
    codigo = collect.main(["--infra", str(pasta / "alvos.toml"), "--projeto", str(pasta / "config.toml"),
                           "--out", str(pasta / "saida"), "--at", "2026-12-30T10:00:00Z",
                           "--confirmar", "site", *(["grafana"] if "grafana" in alvos else [])],
                          coletores={"http": lambda alvo, contexto: {"saude": "🟢", "fatos": {"codigo": 200}}},
                          adaptadores=[])
    assert codigo == 0
    return json.loads((pasta / "saida" / "report.json").read_text(encoding="utf-8"))


def test_nota_igual_com_e_sem_ferramenta(tmp_path):
    sem, com = rodar(tmp_path, SITE), rodar(tmp_path, SITE + FERRAMENTA)

    assert sem["nota_geral"] is not None and com["nota_geral"] == sem["nota_geral"]


def test_ferramenta_nao_tira_o_verde_de_um_cluster_todo_medido():
    """Alvo sem serviço deixa a nota parcial, e nota parcial não fica verde: a ferramenta não é um deles."""
    servicos = [{"name": "loja_api", "replicas": "2/2", "ultimo_erro": None}]
    cluster = {"nome": "cluster", "tipo": "docker", "fatos": {"services": servicos}, "dimensoes": {
        "operacao": {"services_up": 1, "services_total": 1},
        "disponibilidade": {"ha_pct": 100},
        "seguranca": {"high": 0, "med": 0}, "higiene": {"pinned_pct": 100}}}
    ferramenta = {"nome": "grafana", "tipo": "ferramenta", "fatos": {}, "dimensoes": {}}

    sozinho = nota_geral([cluster], [])

    assert sozinho["faixa"] == "bom" and sozinho["parcial"] is False
    assert nota_geral([cluster, ferramenta], []) == sozinho


def test_ferramenta_entra_no_inventario_sem_lacuna_e_com_o_endereco(tmp_path):
    alvo = rodar(tmp_path, SITE + FERRAMENTA)["alvos"][1]

    assert (alvo["nome"], alvo["tipo"], alvo["onde"]) == ("grafana", "ferramenta", "https://grafana.exemplo.test")
    assert alvo["coletado"] is True and alvo["nao_coletado"] == []


def test_um_cluster_e_uma_ferramenta_nao_sao_varios_alvos():
    cluster = {"nome": "cluster", "tipo": "docker", "fatos": {}, "nao_coletado": []}
    ferramenta = {"nome": "grafana", "tipo": "ferramenta", "fatos": {}, "nao_coletado": []}

    assert not stacks.varios_alvos([cluster, ferramenta]) and stacks.varios_alvos([cluster, dict(cluster)])
    assert balanco.pontos([cluster, ferramenta], None) == balanco.pontos([cluster], None)
