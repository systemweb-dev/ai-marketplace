# tests/test_nada_some.py
"""Cada texto do relatório 0.24.0 continua no novo. Os retratos em `fixtures/golden/` foram gravados
antes da troca e NÃO se regravam: são o único registro do que o relatório antigo dizia."""
import html
import re
from pathlib import Path

import pytest

import build_report as br
from tests.fixtures.relatorio_docker import relatorio_docker
from tests.fixtures.relatorio_grande import relatorio_grande
from tests.fixtures.relatorio_host import relatorio_com_hosts

GOLDEN = Path(__file__).parent / "fixtures" / "golden"
# texto que saiu: motivo. O que não estiver aqui e sumir é conteúdo perdido.
SAIU = {
    r"Saúde por sistema|Detalhes técnicos|por tipo de sistema|Problemas|cada um explicado uma vez|Problemas e o que fazer"
    r"|riscos aceitos e o que falta declarar|Outras recomendações|Recomendações e mais \d+ nas próximas páginas\.":
        "título de seção antiga: as partes novas têm outros nomes",
    r"Nota geral.*|Crítico|Quase tudo no ar, com pontos que pedem atenção\.|Há falha grave que exige ação agora\.":
        "veredito: virou a frase grande; nota parcial e limite estão em \"Por que esta nota\"",
    r"Fonte da regra|alvo aurora|2 medidos|Conexões:": "rótulo sem dado: a regra, o alvo e a medida continuam",
    r"Fonte das medidas: .*": "foi para o rodapé de cada parte",
    r"Prioridade \d · esforço \w+": "a ordem virou coluna de urgência; o esforço continua",
    r"perguntas · um motivo só|\S+ · app\.disponibilidade_7d": "a pergunta é dita uma vez, com os nomes embaixo",
    r"4 problemas nos servidores|ver todos os passos|banco-01 · \w+": "índice e cartões repetidos dos servidores",
    r"\d+ ocorrências?\. .+|1 ocorrência\.": "resumo do problema na capa: a parte do assunto conta os casos e explica o motivo com as palavras da ficha",
    r"Serviços: .*": "a frase ganhou \"Nota parcial\" no meio",
    r"Pontos únicos de falha|Serviços web|URLs mais acessadas|nenhum ponto de falha calculado|nenhum proxy mediu URLs.*"
    r"|nenhuma fila respondeu nesta rodada": "título e motivo do bloco que, em rodada de servidor, não se aplica: o Registro diz a parte e o porquê",
}


def trechos(texto):
    """Os pedaços de texto entre marcações, sem espaço repetido."""
    texto = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", texto, flags=re.S)
    return {" ".join(html.unescape(t).split()) for t in re.split(r"<[^>]+>", texto)} - {""}


@pytest.mark.parametrize("nome, montar", [
    ("grande", relatorio_grande), ("docker", relatorio_docker), ("host", relatorio_com_hosts)])
def test_texto_do_relatorio_antigo_continua_no_novo(nome, montar):
    antigo = trechos((GOLDEN / f"relatorio_{nome}.body.html").read_text(encoding="utf-8"))
    novo = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", br.render_html_v3(montar()))).split())

    assert sorted(t for t in antigo if t not in novo and not any(re.fullmatch(p, t) for p in SAIU)) == []


def test_problema_sem_ficha_ainda_diz_por_que_importa():
    r = relatorio_docker()
    for achado in (a for alvo in r["alvos"] for a in alvo["achados"]):
        achado["como_resolver"] = {}

    assert "o Swarm só sabe se o processo existe" in br.render_html_v3(r)
