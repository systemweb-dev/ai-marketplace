"""Tabela do conteúdo: cada célula ganha o nome da sua coluna (data-label), para virar bloco no celular, e a tabela
vai num cartão (<div class="tab">). O visual mora no theme.BLOCKS."""
import html
import re

TABELA = re.compile(r"<table\b.*?</table>", re.S | re.I)
TH = re.compile(r"<th\b[^>]*>(.*?)</th>", re.S | re.I)
TR = re.compile(r"<tr\b[^>]*>.*?</tr>", re.S | re.I)
TD = re.compile(r"<td\b", re.I)


def _rotular(tabela):
    cabeca = re.search(r"<thead\b.*?</thead>", tabela, re.S | re.I)
    if cabeca:
        nomes = [html.escape(" ".join(html.unescape(re.sub(r"<[^>]+>", "", th)).split()))
                 for th in TH.findall(cabeca.group(0))]

        def linha(m):
            celulas = iter(nomes)
            return TD.sub(lambda _: f'<td data-label="{next(celulas, "")}"', m.group(0))

        fim = cabeca.end()
        tabela = tabela[:fim] + TR.sub(linha, tabela[fim:])
    return f'<div class="tab">{tabela}</div>'


def rotular(texto):
    return TABELA.sub(lambda m: _rotular(m.group(0)), texto)
