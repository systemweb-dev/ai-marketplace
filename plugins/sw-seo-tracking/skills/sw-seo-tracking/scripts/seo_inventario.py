#!/usr/bin/env python3
"""Lista os fatos de SEO de um projeto web: o que cada arquivo de página declara. Só leitura, saída em JSON."""
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inventario import PASTAS_FORA, linha_de  # noqa: E402

PAGINAS = (".html", ".htm", ".twig", ".php", ".erb", ".ejs", ".hbs", ".liquid", ".njk", ".vue", ".svelte", ".astro",
           ".jsx", ".tsx")
JSONLD = re.compile(r"""<script\b[^>]*type\s*=\s*["']application/ld\+json["'][^>]*>(.*?)</script>""", re.S | re.I)
MICRODATA = re.compile(r"""itemtype\s*=\s*["']https?://schema\.org/(\w+)["']""", re.I)
COM_FATO = ("html", "estende", "titles", "metas", "canonical", "hreflang", "og", "twitter", "h1", "imagens_sem_alt",
            "links_sem_href", "jsonld", "microdata")

ATRIBUTO = r"""([:@\w.-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|(\{[^}]*\}|[^\s"'>]+))"""
CHAVES = r"""\{(?:[^{}]|\{[^{}]*\})*\}"""
MARCA = r"""<%s(?=[\s>/])((?:"[^"]*"|'[^']*'|""" + CHAVES + r"""|<\?.*?\?>|[^>"'{]|\{)*)>"""
ASPAS = r""""[^"]*"|'[^']*'"""
SOLTO = re.compile(r"(?<![\w:.=-])([a-zA-Z][\w-]*)(?![\w:.-]*\s*=)")
DINAMICO = re.compile(r"\{\{|\{%|<\?|\$\{|<%")
JSON_ESCRITO = re.compile(r"\{\s*[\"}]|\[")
BLOCO_TITULO = re.compile(r"""\{%-?\s*block\s+(?:title|titulo|page_title)\s*-?%\}(.*?)\{%-?\s*endblock|"""
                          r"""@section\(\s*['"]title['"]\s*,\s*['"]([^'"]*)['"]""", re.S)
TAMANHO_MAXIMO = 2_000_000
ESPALHADO = re.compile(r"\{\.\.\.|<\?|\{%|\{\{|\bv-bind\s*=")
ESTENDE = re.compile(r"\{%-?\s*extends\b|@extends\s*\(")
TITULO = re.compile(r"<title(?=[\s>])[^>]*>(.*?)</title>", re.S | re.I)
FORA_DA_PAGINA = re.compile(r"<!--.*?-->|<svg(?=[\s>]).*?</svg>", re.S | re.I)
METAS = ("description", "robots", "googlebot", "viewport")


def marcas(texto, nome):
    for achado in re.finditer(MARCA % nome, texto, re.I):
        corpo = achado.group(1)
        atributos = {chave.lower().split(":")[-1] if chave.startswith((":", "v-bind:")) else chave.lower():
                     duplas or simples or solto for chave, duplas, simples, solto in re.findall(ATRIBUTO, corpo)}
        for nome_solto in SOLTO.findall(re.sub(ASPAS + "|" + CHAVES, "", corpo)):
            atributos.setdefault(nome_solto.lower(), "")
        yield linha_de(texto, achado.start()), atributos, bool(ESPALHADO.search(re.sub(ASPAS, "", corpo)))


def ler(caminho):
    """Texto do arquivo, ou None se passa do tamanho. UTF-8 com ou sem marca no começo; fora disso, latin-1."""
    try:
        with open(caminho, "rb") as arquivo:
            bruto = arquivo.read(TAMANHO_MAXIMO + 1)
    except OSError:
        return None
    if len(bruto) > TAMANHO_MAXIMO:
        return None
    try:
        return bruto.decode("utf-8-sig")
    except UnicodeDecodeError:
        return bruto.decode("latin-1")


def invisivel(atributos):
    ponto = atributos.get("width") in ("0", "1") and atributos.get("height") in ("0", "1")
    return ponto or "display:none" in atributos.get("style", "").replace(" ", "")


def itens(dado):
    nos = dado if isinstance(dado, list) else dado.get("@graph", [dado]) if isinstance(dado, dict) else []
    saida = []
    for no in nos:
        if isinstance(no, dict):
            tipos = no.get("@type")
            for tipo in [t for t in (tipos if isinstance(tipos, list) else [tipos]) if isinstance(t, str)]:
                saida.append({"tipo": tipo, "campos": sorted(campo for campo in no if not campo.startswith("@"))})
    return saida


def bloco(texto, achado):
    corpo, linha = achado.group(1).strip(), linha_de(texto, achado.start())
    if DINAMICO.search(corpo) or not JSON_ESCRITO.match(corpo):
        tipos = re.findall(r'"@type"\s*:\s*"(\w+)"', corpo)
        return {"linha": linha, "valido": None, "itens": [{"tipo": tipo, "campos": None} for tipo in tipos]}
    try:
        return {"linha": linha, "valido": True, "itens": itens(json.loads(corpo))}
    except ValueError:
        return {"linha": linha, "valido": False, "itens": []}


def fatos(texto):
    texto = FORA_DA_PAGINA.sub(lambda trecho: re.sub(r"[^\n]", " ", trecho.group(0)), texto)
    fato = {"html": False, "lang": None, "estende": bool(ESTENDE.search(texto)), "titles": [], "metas": {},
            "canonical": [], "hreflang": [], "og": {}, "twitter": {}, "h1": len(re.findall(r"<h1(?=[\s>])", texto, re.I)),
            "imagens_sem_alt": [], "links_sem_href": [], "jsonld": [], "microdata": []}
    for achado in TITULO.finditer(texto):
        fato["titles"].append({"linha": linha_de(texto, achado.start()), "valor": " ".join(achado.group(1).split())})
    dentro = [achado.span() for achado in TITULO.finditer(texto)]
    for achado in BLOCO_TITULO.finditer(texto):
        if not any(inicio <= achado.start() < fim for inicio, fim in dentro):
            valor = achado.group(1) if achado.group(1) is not None else achado.group(2)
            fato["titles"].append({"linha": linha_de(texto, achado.start()), "valor": " ".join(valor.split())})
    for linha, atributos, _ in marcas(texto, "html"):
        fato["html"], fato["lang"] = True, atributos.get("lang")
    for linha, atributos, _ in marcas(texto, "meta"):
        nome = (atributos.get("name") or atributos.get("property") or "").lower()
        marca = {"linha": linha, "valor": atributos.get("content", "")}
        if nome in METAS:
            fato["metas"].setdefault(nome, []).append(marca)
        elif nome.startswith("og:"):
            fato["og"][nome] = marca
        elif nome.startswith("twitter:"):
            fato["twitter"][nome] = marca
    for linha, atributos, _ in marcas(texto, "link"):
        rel = atributos.get("rel", "").lower()
        if rel == "canonical":
            fato["canonical"].append({"linha": linha, "valor": atributos.get("href", "")})
        elif rel == "alternate" and "hreflang" in atributos:
            fato["hreflang"].append({"linha": linha, "lang": atributos["hreflang"], "valor": atributos.get("href", "")})
    fato["imagens_sem_alt"] = [linha for linha, atributos, espalhado in marcas(texto, "img")
                               if "alt" not in atributos and not espalhado and not invisivel(atributos)]
    fato["links_sem_href"] = [linha for linha, atributos, espalhado in marcas(texto, "a")
                              if "href" not in atributos and not espalhado]
    fato["jsonld"] = [bloco(texto, achado) for achado in JSONLD.finditer(texto)]
    fato["microdata"] = [{"linha": linha_de(texto, achado.start()), "tipo": achado.group(1)}
                         for achado in MICRODATA.finditer(texto)]
    return fato


def robots(texto):
    grupos, sitemaps, abrindo = [], [], False
    for bruta in texto.split("\n"):
        campo, _, valor = bruta.split("#")[0].partition(":")
        campo, valor = campo.strip().lower(), valor.strip()
        if campo == "user-agent":
            if not abrindo:
                grupos.append({"agentes": [], "allow": [], "disallow": []})
            grupos[-1]["agentes"].append(valor)
        elif campo == "sitemap":
            sitemaps.append(valor)
        elif campo in ("allow", "disallow") and grupos and valor:
            grupos[-1][campo].append(valor)
        abrindo = campo == "user-agent" if campo else abrindo
    return {"grupos": grupos, "sitemaps": sitemaps}


def sitemap(texto):
    try:
        ET.fromstring(texto.encode("utf-8"))
    except ET.ParseError:
        return {"valido": False, "urls": []}
    return {"valido": True, "urls": re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", texto)}


def inventariar(raiz):
    inventario = {"arquivos": [], "robots": [], "sitemaps": [], "llms": [], "nao_lidos": []}
    for pasta, subpastas, nomes in os.walk(raiz):
        subpastas[:] = sorted(p for p in subpastas if p not in PASTAS_FORA and not p.startswith("."))
        for nome in sorted(nomes):
            caminho = os.path.join(pasta, nome)
            arquivo = os.path.relpath(caminho, raiz).replace(os.sep, "/")
            e_pagina = nome.endswith(PAGINAS) and ".min." not in nome
            e_sitemap = re.fullmatch(r"sitemap[\w-]*\.xml", nome)
            if not (e_pagina or e_sitemap or nome in ("robots.txt", "llms.txt")):
                continue
            texto = ler(caminho)
            if texto is None:
                inventario["nao_lidos"].append(arquivo)
                continue
            if nome == "robots.txt":
                inventario["robots"].append(dict(robots(texto), arquivo=arquivo))
            elif nome == "llms.txt":
                inventario["llms"].append({"arquivo": arquivo, "texto": texto})
            elif e_sitemap:
                inventario["sitemaps"].append(dict(sitemap(texto), arquivo=arquivo))
            else:
                fato = fatos(texto)
                if any(fato[chave] for chave in COM_FATO):
                    inventario["arquivos"].append(dict(fato, arquivo=arquivo))
    return inventario


def main():
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        print("uso: seo_inventario.py <raiz do projeto>", file=sys.stderr)
        return 2
    print(json.dumps(inventariar(sys.argv[1]), ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
