#!/usr/bin/env python3
"""
Regera as páginas de um tema com a casca atual: os tópicos e o painel (build_study_page) e cada ficha
no mesmo arquivo, com a data original. Uso: python3 regerar.py --dir <tema>
"""
import argparse
import html
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build_ficha  # noqa: E402
import build_study_page  # noqa: E402

ABRE = re.compile(r'<div class="top">')
DIV = re.compile(r"<(/?)div\b[^>]*>", re.I)
MARCA = re.compile(r'class="(?:c-)?marca"[^>]*>.*?<b>(.*?)</b>', re.S)
COR = re.compile(r"--accent-base:\s*(#[0-9a-fA-F]{6})")


def extrair_top(page):
    """Miolo de <div class="top">…</div>, contando as divs aninhadas; None se não houver."""
    m = ABRE.search(page)
    if not m:
        return None
    nivel = 1
    for t in DIV.finditer(page, m.end()):
        nivel += -1 if t.group(1) else 1
        if nivel == 0:
            return re.sub(r'<h3 id="sec-\d+"', "<h3", page[m.end():t.start()])
    return None


def regerar(d):
    """Reescreve cada ficha no mesmo arquivo, com a data original, e refaz tópicos e painel; devolve as puladas."""
    pulados = []
    for kind, sub in build_ficha.SUBDIR.items():
        pasta = os.path.join(d, sub)
        if not os.path.isdir(pasta):
            continue
        for fn in sorted(os.listdir(pasta)):
            if not fn.endswith(".html") or fn.endswith(".src.html"):
                continue
            out = os.path.join(pasta, fn)
            with open(out, encoding="utf-8") as f:
                page = f.read()
            src = out[:-len(".html")] + ".src.html"
            if kind == "glossario":
                tem_json = os.path.isfile(os.path.join(d, "glossario.json"))
                conteudo = build_ficha._glossario(d) if tem_json else None
            elif os.path.isfile(src):
                with open(src, encoding="utf-8") as f:
                    conteudo = f.read()
            else:
                conteudo = extrair_top(page)
            if conteudo is None:
                pulados.append(out)
                continue
            st = os.stat(out)
            marca, cor = MARCA.search(page), COR.search(page)  # a ficha avulsa guarda o nome e a cor só na página
            tema = html.unescape(marca.group(1)) if marca else ""
            accent = cor.group(1) if cor else build_ficha.casca.COR_PADRAO
            build_ficha.build(kind, build_ficha.ler_meta(page, out)["titulo"], conteudo, d, tema, accent, fn)
            os.utime(out, (st.st_atime, st.st_mtime))
    if build_ficha.casca.tema_de(d):
        build_study_page.build(d)
    return pulados


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="diretório do tema (ou de fichas avulsas)")
    for p in regerar(os.path.expanduser(ap.parse_args().dir)):
        print("pulada (sem .src.html, sem <div class=\"top\"> ou glossário sem glossario.json):", p)
