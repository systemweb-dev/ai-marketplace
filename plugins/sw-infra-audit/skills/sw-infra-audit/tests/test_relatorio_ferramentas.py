# tests/test_relatorio_ferramentas.py
"""O bloco "Ferramentas citadas": o que a IA escreveu, amarrado às leituras que aconteceram mesmo."""
import json
import re

import pytest

import build_report
from lib import report as report_mod

SITE = {**report_mod.novo_alvo("site", "http", "https://site.exemplo.test"), "saude": "🟢",
        "fatos": {"codigo": 200}}
GRAFANA = report_mod.novo_alvo("grafana", "ferramenta", "https://grafana.exemplo.test")
LEITURAS = [{"n": 1, "caminho": "/api/alerts", "status": 200, "bytes": 90, "motivo": None},
            {"n": 2, "caminho": "/api/admin", "status": 403, "bytes": 0, "motivo": "sem permissão"}]


def gerar(pasta, alvos, ferramentas=None, trilha=None):
    report = {**report_mod.novo("2026-12-30T10:00:00Z"), "alvos": alvos}
    if ferramentas is not None:
        report["ferramentas"] = ferramentas
    pasta.mkdir(exist_ok=True)
    (pasta / "report.json").write_text(json.dumps(report), encoding="utf-8")
    if trilha is not None:
        (pasta / "ferramentas.json").write_text(json.dumps({"grafana": trilha}), encoding="utf-8")
    codigo = build_report.main(["--dir", str(pasta), "--formato", "html"])
    html = pasta / "relatorio.html"
    return codigo, html.read_text(encoding="utf-8") if html.exists() else ""


def bloco(html):
    achado = re.search(r'<section class="pt" id="ferramentas">.*?(?=<section class="pt")', html, re.S)
    return achado.group(0) if achado else ""


def observacao(n, **campos):
    return {"titulo": f"observação {n}", "porque": "o alerta está ativo", "leitura": 1, **campos}


def test_mostra_resumo_observacoes_e_de_onde_veio(tmp_path):
    codigo, html = gerar(tmp_path / "r", [SITE, GRAFANA],
                         [{"alvo": "grafana", "resumo": "2 alertas ativos", "observacoes": [observacao(1)]}],
                         {"leituras": LEITURAS, "motivo": None})

    parte = bloco(html)
    assert codigo == 0
    for trecho in ("2 alertas ativos", "observação 1", "o alerta está ativo", "leitura 1: /api/alerts", "2 leituras"):
        assert trecho in parte


def test_como_conferir_aparece_mesmo_sem_ajuste(tmp_path):
    _, html = gerar(tmp_path / "r", [SITE, GRAFANA],
                    [{"alvo": "grafana", "resumo": "x", "observacoes": [observacao(1, conferir="veja o painel de filas")]}],
                    {"leituras": LEITURAS, "motivo": None})

    assert "veja o painel de filas" in bloco(html) and "O que ajustar" not in bloco(html)


def test_so_as_oito_primeiras_observacoes(tmp_path):
    _, html = gerar(tmp_path / "r", [SITE, GRAFANA],
                    [{"alvo": "grafana", "resumo": "x", "observacoes": [observacao(n) for n in range(1, 11)]}],
                    {"leituras": LEITURAS, "motivo": None})

    parte = bloco(html)
    assert "observação 8" in parte and "observação 9" not in parte and "mais 2 no report.json" in parte


@pytest.mark.parametrize("trilha, motivo", [
    (None, "a ferramenta não foi lida nesta rodada"),
    ({"leituras": [], "motivo": "falta a chave GRAFANA_TOKEN"}, "falta a chave GRAFANA_TOKEN"),
    ({"leituras": LEITURAS[1:], "motivo": None}, "sem permissão")])
def test_sem_leitura_boa_diz_sem_dados_e_o_motivo(tmp_path, trilha, motivo):
    _, html = gerar(tmp_path / "r", [SITE, GRAFANA], trilha=trilha)

    assert "Não medido" in bloco(html) and motivo in bloco(html)


@pytest.mark.parametrize("ferramentas", [
    [{"alvo": "grafana", "resumo": "x", "observacoes": [observacao(1, leitura=7)]}],
    [{"alvo": "grafana", "resumo": "x", "observacoes": [observacao(1, leitura=2)]}],
    [{"alvo": "grafana", "resumo": "x", "observacoes": [{"titulo": "x", "porque": "y"}]}],
    [{"alvo": "grafana", "resumo": "x", "observacoes": [observacao(1, leitura=[1, 2])]}],
    [{"alvo": "grafana", "resumo": "x", "observacoes": [{"leitura": 1}]}],
    [{"alvo": "grafana", "resumo": "x", "observacoes": [observacao(1, porque=["a"])]}],
    [{"alvo": "grafana", "resumo": ["x"], "observacoes": []}],
    [{"alvo": "grafana", "resumo": "x", "observacoes": ["solta"]}], {"alvo": "grafana"}, ["grafana"],
    [{"alvo": "grafana", "resumo": "x"}, {"alvo": "grafana", "resumo": "y"}],
    [{"alvo": "site", "resumo": "x", "observacoes": []}]])
def test_observacao_sem_leitura_que_a_sustente_nao_gera_relatorio(tmp_path, capsys, ferramentas):
    codigo, html = gerar(tmp_path / "r", [SITE, GRAFANA], ferramentas, {"leituras": LEITURAS, "motivo": None})

    assert codigo == 2 and html == "" and "ferramentas" in capsys.readouterr().err


def test_trilha_corrompida_diz_qual_arquivo(tmp_path, capsys):
    (tmp_path / "r").mkdir()
    (tmp_path / "r" / "ferramentas.json").write_text('{"gr', encoding="utf-8")

    codigo, _ = gerar(tmp_path / "r", [SITE, GRAFANA])

    assert codigo == 2 and "ferramentas.json está corrompida" in capsys.readouterr().err


def test_texto_vindo_da_ferramenta_nao_vira_html_nem_vaza_senha(tmp_path):
    ruim = "<script>x</script> http://leitor:v4l0r-plantado@h.test"
    trilha = {"leituras": [{**LEITURAS[0], "caminho": "/<b>a"}], "motivo": None}

    _, html = gerar(tmp_path / "r", [SITE, GRAFANA],
                    [{"alvo": "grafana", "resumo": ruim, "observacoes": [observacao(1, titulo=ruim, porque=ruim)]}],
                    trilha)

    assert "<script>x" not in html and "v4l0r-plantado" not in html and "/<b>a" not in html


def _partes(html):
    corpo = html.split("<main", 1)[1].split("</main>", 1)[0]
    return dict(re.findall(r'<section class="pt" id="(\w+)">(.*?)(?=<section class="pt"|$)', corpo, re.S))


def test_ferramenta_so_acrescenta_a_parte_dela(tmp_path):
    """Os assuntos não mudam: só o Início (quadro novo) e o Registro (lista de alvos) falam dela."""
    sem = _partes(gerar(tmp_path / "sem", [SITE])[1])
    com = _partes(gerar(tmp_path / "com", [SITE, GRAFANA])[1])

    assert set(com) - set(sem) == {"ferramentas"} and "nenhuma ferramenta citada" in sem["registro"]
    assert {p for p in sem if sem[p] != com[p]} == {"inicio", "registro"}
