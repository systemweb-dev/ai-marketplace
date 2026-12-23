#!/usr/bin/env python3
"""Correções feitas pela tela do preview: carimbar o elemento, validar as regras e manter o bloco
<style data-hz-correcoes> no index.html. Funções puras; quem lê e grava arquivo é o serve.py."""
import re
from html.parser import HTMLParser


class Conflito(Exception):
    """O arquivo não bate com o que a tela viu: nada é gravado."""


class _Localizador(HTMLParser):
    """Acha a abertura da tag pedida dentro da N-ésima <section class="variation">."""

    def __init__(self, variacao, tag, ordem):
        super().__init__(convert_charrefs=True)
        self.variacao, self.tag, self.ordem = variacao, tag, ordem
        self.atual = 0          # variação em que estamos (0 = fora)
        self.fundo = 0          # <section> aninhadas dentro da variação
        self.molde = 0          # dentro de <template>: o navegador não conta
        self.total = 0
        self.achado = None      # (linha, coluna, atributos)

    def _abre(self, tag, attrs):
        classes = (dict(attrs).get("class") or "").split()
        if not self.fundo and tag == "section" and "variation" in classes:
            self.atual += 1
            self.fundo = 1
            if self.atual == self.variacao and self.ordem == 0:
                self.achado = (*self.getpos(), attrs)
            return
        if not self.fundo:
            return
        if tag == "section":
            self.fundo += 1
        if self.atual != self.variacao or self.molde or tag != self.tag:
            return
        self.total += 1
        if self.total == self.ordem:
            self.achado = (*self.getpos(), attrs)

    def handle_starttag(self, tag, attrs):
        self._abre(tag, attrs)
        if tag == "template" and self.fundo:
            self.molde += 1

    def handle_startendtag(self, tag, attrs):
        self._abre(tag, attrs)
        if tag == "section" and self.fundo > 1:
            self.fundo -= 1

    def handle_endtag(self, tag):
        if tag == "template" and self.molde:
            self.molde -= 1
        elif tag == "section" and self.fundo:
            self.fundo -= 1


def carimbar(html, variacao, tag, ordem, total, classes, carimbo):
    tag = tag.lower()
    localizador = _Localizador(variacao, tag, ordem)
    localizador.feed(html)
    if localizador.achado is None:
        raise Conflito("o elemento não está mais no arquivo")
    linha, coluna, attrs = localizador.achado
    attrs = dict(attrs)
    if ordem and localizador.total != total:
        raise Conflito(f"a tela viu {total} <{tag}> nesta variação e o arquivo tem {localizador.total}")
    if ordem and not set((attrs.get("class") or "").split()) <= set(classes):
        raise Conflito("as classes do elemento no arquivo não batem com as da tela")
    if attrs.get("data-hz"):
        return html, attrs["data-hz"]
    inicio = sum(len(x) + 1 for x in html.split("\n")[:linha - 1]) + coluna   # o parser conta só "\n"
    corte = inicio + 1 + len(tag)                     # logo depois de "<tag"
    return html[:corte] + f' data-hz="{carimbo}"' + html[corte:], carimbo


def carimbos(html):
    return set(re.findall(r'\sdata-hz="(h\d+)"', html))


PROPRIEDADES = {"padding", "margin", "gap", "border", "border-color", "border-width", "border-style",
                "border-radius", "background-color", "box-shadow", "font-size", "font-weight", "line-height",
                "letter-spacing", "font-variant-numeric"}
SUFIXOS = ("", " > *", " :is(h1, h2, h3, h4, h5, h6, [data-titulo])")
ABRE, FECHA = "<style data-hz-correcoes>\n", "</style>\n"
_BLOCO = re.compile(r"<style data-hz-correcoes>.*?</style>(?:\r?\n)?", re.S)   # tolera CRLF e </style> colado
_VALOR = re.compile(r"[A-Za-z0-9 .,%()#+\-/]{1,120}")      # sem { } < > ; nem *
_NOME = re.compile(r"[\w ()\-]{1,60}")
_TAG = re.compile(r"[a-z][a-z0-9]*")


def _inteiro(dados, nome, minimo):
    valor = dados.get(nome)
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < minimo:
        raise ValueError(f"'{nome}' precisa ser inteiro a partir de {minimo}")
    return valor


def validar(dados):
    """A correção pedida pela tela, só com o que é conhecido, ou ValueError com o motivo."""
    if not isinstance(dados, dict):
        raise ValueError("o corpo precisa ser um objeto JSON")
    tecnica, tag = dados.get("tecnica"), dados.get("tag")
    if not isinstance(tecnica, str) or not _NOME.fullmatch(tecnica):
        raise ValueError("'tecnica' inválida")
    if not isinstance(tag, str) or not _TAG.fullmatch(tag):
        raise ValueError("'tag' inválida")
    classes = dados.get("classes")
    if not isinstance(classes, list) or len(classes) > 30 or not all(isinstance(c, str) and len(c) <= 80 for c in classes):
        raise ValueError("'classes' precisa ser uma lista curta de textos")
    regras = dados.get("regras")
    if not isinstance(regras, list) or not 1 <= len(regras) <= len(SUFIXOS):
        raise ValueError("'regras' precisa ter de 1 a 3 itens")
    limpas = []
    for regra in regras:
        sufixo = regra.get("sufixo") if isinstance(regra, dict) else None
        declaracoes = regra.get("declaracoes") if isinstance(regra, dict) else None
        if sufixo not in SUFIXOS:
            raise ValueError("sufixo fora da lista")
        if not isinstance(declaracoes, dict) or not 1 <= len(declaracoes) <= 8:
            raise ValueError("'declaracoes' precisa ter de 1 a 8 propriedades")
        for propriedade, valor in declaracoes.items():
            if propriedade not in PROPRIEDADES:
                raise ValueError(f"propriedade '{propriedade}' fora da lista")
            if not isinstance(valor, str) or not _VALOR.fullmatch(valor):
                raise ValueError(f"valor de '{propriedade}' inválido")
        limpas.append({"sufixo": sufixo, "declaracoes": dict(declaracoes)})
    return {"variacao": _inteiro(dados, "variacao", 1), "titulo": str(dados.get("titulo") or "")[:200],
            "trecho": str(dados.get("trecho") or "")[:200], "tecnica": tecnica, "regras": limpas,
            "tela": {"tag": tag, "ordem": _inteiro(dados, "ordem", 0), "total": _inteiro(dados, "total", 0),
                     "classes": classes}}


def _bloco(lista):
    linhas = []
    for c in lista:
        if c.get("perdida"):
            continue
        linhas.append(f"/* c{c['id']} · {c['tecnica']} · variação {c['variacao']} */")
        for regra in c["regras"]:
            declaracoes = " ".join(f"{p}: {v} !important;" for p, v in regra["declaracoes"].items())
            linhas.append(f'[data-hz="{c["alvo"]}"]{regra["sufixo"]} {{ {declaracoes} }}')
    return ABRE + "\n".join(linhas) + "\n" + FECHA if linhas else ""


def reescrever_bloco(html, lista):
    """O index.html com o bloco refeito a partir da lista (sem bloco, se a lista não tiver regra viva)."""
    sem = _BLOCO.sub("", html)
    corte = sem.rfind("</body>")
    if corte < 0:
        return sem + _bloco(lista)
    return sem[:corte] + _bloco(lista) + sem[corte:]
