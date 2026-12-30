# tests/test_estados_das_partes.py
"""A cor e a frase da parte nunca contradizem o bloco logo abaixo: medida ruim não sai verde, e o que
não foi medido não sai como "está bem"."""
import re

import pytest

import build_report as br
from lib import partes, report as report_mod
from tests.fixtures.relatorio_grande import relatorio_grande


def contexto(**campos):
    papeis = ("entrada", "urls", "fila", "banco", "cache", "busca", "falhas")
    dados = {**{p: {"motivo": "sem fonte"} for p in papeis}, **campos.pop("dados", {})}
    return {"dados": dados, "acoes": [], "alvos": [], "aceites": [], "certificados": [], "papeis": set(), "fonte": "x",
            "achados": [], "problemas": {p: [] for p in ("sites", "dados", "seguranca")}, "html": {"faixa_de_resposta": ""},
            "mediu_seguranca": True, "mediu_falhas": True, "clusters_mudos": [], "parcial": False, **campos}


def entrada(ok, erros):
    return {"entrada": {"itens": [{"nome": "site", "status": [{"chave": "200", "valor": ok}, {"chave": "500", "valor": erros}]}]}}


URLS = {"urls": {"geral": [{"nome": "a.test/x", "pct_5xx": 0, "p95_ms": 5}], "motivo": None}}
BANCO = {"nome": "pg", "uso": 40, "backup": 1, "backup_max": 2}


@pytest.mark.parametrize("dados, estado, frase", [
    (entrada(60, 40), "atencao", "60% dos acessos dão certo."),
    (entrada(1000, 1), "ok", "100% dos acessos dão certo."),
    (URLS, "ok", "1 URL medida."),
    ({"urls": {"geral": [{"nome": "a.test/x", "pct_5xx": 9, "p95_ms": 5}]}}, "atencao", "1 URL medida."),
    ({}, "sem_medida", "Os acessos não foram medidos.")])
def test_sites(monkeypatch, dados, estado, frase):
    monkeypatch.setattr(partes, "render_bloco", lambda papel, d: "")

    parte = partes._sites(contexto(dados=dados))

    assert (parte["estado"], parte["resposta"]) == (estado, frase)


@pytest.mark.parametrize("dados, estado, frase", [
    ({"banco": {"itens": [BANCO]}}, "ok", "1 serviço de dados medido."),
    ({"banco": {"itens": [{**BANCO, "uso": 95}]}}, "atencao", "1 medida fora do limite."),
    ({"banco": {"itens": [{**BANCO, "uso": 95, "backup": 9}]}}, "atencao", "2 medidas fora do limite."),
    ({"busca": {"itens": [{"nome": "q", "colecoes": [{"nome": "c", "status": "red"}]}]}}, "atencao", "1 medida fora do limite."),
    ({"busca": {"itens": [{"nome": "q", "colecoes": None}]}}, "sem_medida", "Filas e bancos não foram medidos."),
    ({"cache": {"itens": [{"nome": "r", "acerto": 90}]}}, "ok", "1 serviço de dados medido.")])
def test_filas_e_bancos(dados, estado, frase):
    parte = partes._dados(contexto(dados=dados))

    assert (parte["estado"], parte["resposta"]) == (estado, frase)


def test_parte_de_dados_sem_nenhum_bloco_diz_o_motivo():
    assert "Não medido" in "".join(partes._dados(contexto(papeis={"busca"}))["blocos"])


@pytest.mark.parametrize("monta, medida, estado, frase", [
    (partes._seguranca, "mediu_seguranca", "sem_medida", "A segurança não foi medida."),
    (partes._cair, "mediu_falhas", "sem_medida", "Os pontos de falha não foram medidos.")])
def test_sem_medida_nao_vira_esta_bem_e_tem_motivo(monta, medida, estado, frase):
    parte = monta(contexto(**{medida: False}))

    assert (parte["estado"], parte["resposta"]) == (estado, frase)
    assert "Não medido" in "".join(parte["blocos"])


def test_falhas_calculadas_e_vazias_nao_dizem_nao_medido():
    parte = partes._cair(contexto())

    assert parte["estado"] == "ok" and "Não medido" not in "".join(parte["blocos"])


def test_rodada_so_de_servidor_sem_problema_de_seguranca_diz_o_que_a_skill_confere():
    host = {**report_mod.novo_alvo("banco-01", "host", "ssh: banco-01"), "saude": "🟡", "achados": [
        {"regra": "disco_quase_cheio", "severidade": "high", "objeto": "banco-01", "alvo": "banco-01"}]}

    texto = br.render_html_v3({**report_mod.novo("2026-12-30T10:00:00Z"), "alvos": [host]})

    assert 'id="seguranca"' not in texto and "Segurança: fora de cluster, a skill só confere banco ou cache aberto para toda a rede, e nada foi apontado" in texto


def test_cluster_que_nao_respondeu_mostra_seguranca_como_nao_medida():
    r = relatorio_grande()
    r["alvos"] = [{**report_mod.novo_alvo("aurora", "docker", "context: aurora"), "saude": "⚪"}]

    texto = br.render_html_v3(r)

    assert re.search(r'id="seguranca"><header class="pt-f rl-e-sem_medida">.*?A segurança não foi medida', texto, re.S)


@pytest.mark.parametrize("monta, dados, numero, legenda", [
    (partes._sites, URLS, "1", "URL medida"),
    (partes._sites, {}, "—", "acessos não medidos"),
    (partes._dados, {"banco": {"itens": [BANCO]}}, "1", "serviço de dados medido"),
    (partes._dados, {}, "—", "não medido")])
def test_quadro_do_inicio_diz_o_mesmo_que_a_parte(monkeypatch, monta, dados, numero, legenda):
    monkeypatch.setattr(partes, "render_bloco", lambda papel, d: "")

    assert monta(contexto(dados=dados))["resumo"][1:3] == (numero, legenda)
