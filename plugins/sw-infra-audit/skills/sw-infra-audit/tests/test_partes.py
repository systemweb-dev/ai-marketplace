# tests/test_partes.py
"""O relatório por assunto: ordem das partes, cada fato uma vez, e nada do report.json some."""
import html as html_mod
import json
import re

import pytest

import build_report as br
from lib import report as report_mod
from tests.fixtures.relatorio_grande import relatorio_grande
from tests.fixtures.relatorio_host import relatorio_com_hosts


def pagina(report):
    return br.render_html_v3(report)


def parte(texto, ident):
    return re.search(rf'<section class="pt" id="{ident}">.*?</section>(?=<section class="pt"|</main>)', texto, re.S)[0]


def ids(texto):
    return re.findall(r'<section class="pt" id="(\w+)"', texto)


@pytest.fixture(scope="module")
def grande():
    return pagina(relatorio_com_hosts(relatorio_grande()))


def test_partes_na_ordem_do_menu(grande):
    esperada = ["inicio", "fazer", "sistemas", "maquinas", "sites", "dados", "cair", "seguranca", "registro"]

    assert ids(grande) == esperada
    assert re.findall(r'<a href="#(\w+)"', re.search(r"<nav.*?</nav>", grande, re.S)[0]) == esperada


def test_rodada_so_com_endpoint_tira_o_que_nao_existe_e_diz_por_que():
    site = {**report_mod.novo_alvo("site", "http", "https://site.exemplo.test"), "saude": "🟢", "fatos": {"codigo": 200}}

    texto = pagina({**report_mod.novo("2026-12-30T10:00:00Z"), "alvos": [site]})

    assert ids(texto) == ["inicio", "fazer", "sistemas", "sites", "registro"]
    assert "Máquinas: nenhum servidor nem cluster nesta rodada" in parte(texto, "registro")


def test_toda_recomendacao_e_todo_risco_aceito_aparecem(grande):
    r, texto = relatorio_com_hosts(relatorio_grande()), html_mod.unescape(grande)

    for rec in r["recomendacoes"]:
        assert rec["titulo"] in texto and rec["comando"] in texto
    assert parte(grande, "registro").count("Decisão registrada pelo dono") == len(r["aceites"])


def test_cada_problema_e_explicado_uma_vez_e_o_link_chega_nele(grande):
    explicados = re.findall(r'<article class="rl-problema[^"]*" id="regra-([^"]+)"', grande)

    assert explicados and len(explicados) == len(set(explicados))
    assert set(re.findall(r'href="#([^"]+)"', grande.split("</symbol>")[-1])) <= set(re.findall(r'id="([^"]+)"', grande))
    assert 'id="regra-disco_quase_cheio"' in parte(grande, "maquinas")
    assert 'id="regra-backup_atrasado"' in parte(grande, "dados")


def test_como_fazer_da_ia_e_como_conferir_ficam_no_problema():
    r = relatorio_grande()
    r["recomendacoes"] = [{"regra": "fila_sem_consumidor", "titulo": "Ligar o consumidor", "porque": "a fila cresce",
                           "comando": "docker service scale loja_fila=2", "conferir": "a fila volta a zero", "impacto": "alto"}]

    texto = pagina(r)

    assert "docker service scale loja_fila=2" in parte(texto, "dados") and "a fila volta a zero" in parte(texto, "dados")
    assert "docker service scale loja_fila=2" not in parte(texto, "fazer")


def test_resumo_do_que_fazer_nao_diz_que_o_urgente_pode_esperar(grande):
    assert "podem esperar" not in parte(grande, "inicio")


def test_quadro_de_sistemas_tem_a_cor_do_estado(grande):
    assert re.search(r'class="rl-tl rl-t-sistemas rl-e-agir"', grande)


@pytest.mark.parametrize("folhas", [False, True])
def test_segredo_nos_campos_novos_nao_chega_ao_html_nem_a_pagina_do_pdf(folhas):
    senha = "s3nh4" + "-plantada"
    r = relatorio_grande()
    r["recomendacoes"] = [{"titulo": "x", "porque": "y", "conferir": f"DB_PASSWORD={senha}"}]
    grafana = report_mod.novo_alvo("grafana", "ferramenta", "https://grafana.exemplo.test")
    r["alvos"].append(grafana)
    r["ferramentas"] = [{"alvo": "grafana", "resumo": "x", "observacoes": [
        {"titulo": "t", "porque": "p", "leitura": 1, "ajuste": f"API_TOKEN={senha}", "conferir": f"DB_PASSWORD={senha}"}]}]
    trilha = {"grafana": {"motivo": None, "leituras": [{"n": 1, "caminho": "/api/alerts", "motivo": None}]}}

    texto = br._pagina(*br._montar(r, trilha), folhas=folhas)

    assert "O que ajustar" in texto and "Como conferir" in texto and senha not in texto


PLANTADO = "<img src=x onerror=alert(1)>"


def rodada_com_marcacao():
    """Marcação em todo campo que a IA escreve: com problema à vista, sem regra, e na ferramenta."""
    campos = {c: PLANTADO for c in ("titulo", "porque", "comando", "impacto", "esforco", "conferir", "alvo")}
    r = relatorio_grande()
    r["recomendacoes"] = [{**campos, "urgencia": "agora"}, {**campos, "regra": "fila_sem_consumidor"}]
    achado = next(a for alvo in r["alvos"] for a in alvo["achados"] if a["severidade"] == "high")
    achado.update(objeto=PLANTADO, detalhe=PLANTADO, como_resolver={
        c: PLANTADO for c in ("por_que_importa", "como_resolver", "como_confirmar")})
    r["alvos"].append(report_mod.novo_alvo("grafana", "ferramenta", "https://grafana.exemplo.test"))
    r["ferramentas"] = [{"alvo": "grafana", "resumo": PLANTADO, "observacoes": [
        {c: PLANTADO for c in ("titulo", "porque", "ajuste", "conferir")} | {"leitura": 1}]}]
    return r, {"grafana": {"motivo": None, "leituras": [{"n": 1, "caminho": f"/api/{PLANTADO}", "motivo": None}]}}


@pytest.mark.parametrize("folhas", [False, True])
def test_marcacao_escrita_pela_ia_sai_como_texto_no_html_e_na_pagina_do_pdf(folhas):
    texto = br._pagina(*br._montar(*rodada_com_marcacao()), folhas=folhas)

    assert "<img" not in texto and texto.count("&lt;img") >= 15


def test_recomendacao_de_problema_so_em_contagem_fica_inteira_no_cartao(grande):
    r = relatorio_grande()
    r["recomendacoes"] = [{"regra": "OPS_NO_LIMITS", "titulo": "Limitar", "porque": "protege o nó", "comando": "docker service update x"}]

    fazer = parte(pagina(r), "fazer")

    assert "protege o nó" in fazer and "docker service update x" in fazer


@pytest.mark.parametrize("folhas", [False, True])
def test_pagina_nao_busca_nada_na_rede(folhas):
    texto = br._pagina(*br._montar(relatorio_grande(), {}), folhas=folhas)

    assert re.findall(r'(?:src|href)="https?:[^"]*"|url\(["\']?https?:', texto) == []


def test_urgencia_invalida_sai_com_codigo_2_e_sem_relatorio(tmp_path):
    r = relatorio_grande()
    r["recomendacoes"][0]["urgencia"] = "ontem"
    (tmp_path / "report.json").write_text(json.dumps(r), encoding="utf-8")

    assert br.main(["--dir", str(tmp_path), "--formato", "html"]) == 2
    assert not (tmp_path / "relatorio.html").exists()


@pytest.mark.parametrize("campo", ["ajuste", "conferir"])
def test_campo_invalido_da_ferramenta_diz_qual_observacao_sem_repetir_o_conteudo(campo):
    observacao = {"titulo": "t", "porque": "p", "leitura": 1}
    r = {"ferramentas": [{"alvo": "grafana", "observacoes": [observacao, {**observacao, campo: ["conteudo-x"]}]}],
         "alvos": [report_mod.novo_alvo("grafana", "ferramenta", "https://grafana.exemplo.test")]}

    with pytest.raises(ValueError, match=f"`{campo}` da observação 2 de 'grafana'") as erro:
        br._conferir_ferramentas(r, {"grafana": {"motivo": None, "leituras": [{"n": 1, "motivo": None}]}})

    assert "conteudo-x" not in str(erro.value)


def test_nota_parcial_se_declara():
    r = relatorio_grande()
    r["nota_geral"] = {"valor": 79, "faixa": "atencao", "parcial": True, "online": 57, "base": 57, "teto": 79, "parcelas": {}}

    assert "Nota parcial" in parte(pagina(r), "inicio")
