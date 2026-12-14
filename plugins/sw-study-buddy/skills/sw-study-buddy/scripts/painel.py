#!/usr/bin/env python3
"""
Painel do tema do Study Buddy: o estudo.html, porta de entrada de cada tema.

dados(d, dia) lê meta.json, glossario.json e topicos/*.html e devolve o dicionário que o painel
mostra; render(dados, accent) devolve o HTML. Quem chama é o build_study_page.py.
"""
import html
import json
import os
import re

import build_ficha
import casca
import theme

AQUI = os.path.dirname(os.path.abspath(__file__))
FONTE = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800'
         '&display=swap" rel="stylesheet">')
PAGINA = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%%TITULO%% · Study Buddy</title>
%%FONTE%%
%%TEMA_INIT%%
<style>%%TOKENS%%
%%CASCA_CSS%%
%%CSS%%</style>
</head><body>
<div class="c-app">%%BARRA%%<div class="app app-bento c-miolo" id="app"></div></div>
<script type="application/json" id="dados">%%DADOS%%</script>
<script>%%JS%%</script>
%%CASCA_JS%%
</body></html>
"""


def _arquivo(nome):
    with open(os.path.join(AQUI, "painel", nome), encoding="utf-8") as f:
        return f.read()


def render(d, accent):
    cor = casca.cor(accent)
    blob = json.dumps({k: v for k, v in d.items() if k != "casca"}, ensure_ascii=False).replace("<", "\\u003c")
    trocas = {"%%TITULO%%": html.escape(d["tema"]["titulo"]), "%%FONTE%%": FONTE,
              "%%TEMA_INIT%%": theme.THEME_INIT, "%%TOKENS%%": theme.TOKENS.replace("%%ACCENT%%", cor),
              "%%CSS%%": _arquivo("painel.css"), "%%DADOS%%": blob, "%%JS%%": _arquivo("painel.js"),
              "%%CASCA_CSS%%": casca.CSS, "%%CASCA_JS%%": casca.JS,
              "%%BARRA%%": casca.barra(d["casca"], "painel", "", "")}
    # uma passada só: o texto de um marcador trocado nunca é relido como outro marcador
    return re.sub(r"%%[A-Z_]+%%", lambda m: trocas.get(m.group(0), m.group(0)), PAGINA)


TAG = re.compile(r"<[^>]+>")


def tempo_leitura(frag):
    return max(1, round(len(TAG.sub(" ", frag).split()) / 180))


def _texto(s):
    return html.unescape(TAG.sub("", str(s))).strip()


ESTADOS = ("done", "current", "pending")


def _int(v, padrao=0):
    """Número do meta.json; o que não for número vira o padrão (o JS monta HTML com ele)."""
    if isinstance(v, bool):
        return padrao
    try:
        return int(v)
    except (TypeError, ValueError):
        return padrao


def _data(v):
    s = str(v or "")
    return s if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s) else ""


def _ler_json(caminho, padrao):
    if not os.path.isfile(caminho):
        return padrao
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def material(d):
    """Fichas do tema (pastas do build_ficha.SUBDIR), da mais nova para a mais antiga; ignora o .src.html."""
    itens = []
    for kind, sub in build_ficha.SUBDIR.items():
        pasta = os.path.join(d, sub)
        if not os.path.isdir(pasta):
            continue
        for fn in sorted(os.listdir(pasta)):
            if not fn.endswith(".html") or fn.endswith(".src.html"):
                continue
            caminho = os.path.join(pasta, fn)
            with open(caminho, encoding="utf-8") as f:
                info = build_ficha.ler_meta(f.read(), caminho)
            itens.append({"tipo": kind, "rotulo": build_ficha.KIND_LABEL[kind], "titulo": str(info.get("titulo", "")),
                          "data": _data(info.get("criado")), "href": f"{sub}/{fn}"})
    return sorted(itens, key=lambda x: x["data"], reverse=True)


def dados(d, dia):
    meta = _ler_json(os.path.join(d, "meta.json"), {})
    hoje = dia.isoformat()
    frags = {}
    topdir = os.path.join(d, "topicos")
    if os.path.isdir(topdir):
        for fn in os.listdir(topdir):
            if fn.endswith(".html") and fn.split(".")[0].isdigit():
                with open(os.path.join(topdir, fn), encoding="utf-8") as f:
                    frags[int(fn.split(".")[0])] = f.read()

    modulos, seq, atual = [], 0, None
    for mi, m in enumerate(meta.get("modules", []), 1):
        tops = []
        for t in m.get("topics", []):
            seq += 1
            frag = frags.get(seq)
            estado = t.get("status") if t.get("status") in ESTADOS else "pending"
            if estado == "current" and atual is None:
                atual = seq
            tops.append({
                "s": seq, "titulo": t.get("title", ""), "estado": estado,
                "min": tempo_leitura(frag) if frag else None,
                "secoes": [_texto(h) for h in re.findall(r"<h3[^>]*>(.*?)</h3>", frag or "", re.S)],
                "apostila": frag is not None,
            })
        modulos.append({"n": _int(m.get("n"), mi), "titulo": m.get("title", ""), "topicos": tops})

    streak = meta.get("streak", {})
    ultimo = _data(streak.get("last")) or None
    log = meta.get("log")
    if log is None:
        log = [{"dia": ultimo, "xp": 0, "eventos": [], "nota": ""}] if ultimo else []
    log = [{"dia": _data(e.get("dia")), "xp": _int(e.get("xp")), "eventos": [str(x) for x in e.get("eventos", [])],
            "nota": str(e.get("nota") or "")} for e in log if isinstance(e, dict) and _data(e.get("dia"))]

    return {
        "tema": {"titulo": meta.get("title", "Estudo"), "nivel": meta.get("level", ""),
                 "base": meta.get("known", "")},
        "hoje": hoje,
        "modulos": modulos,
        "atual": atual,
        "revisoes": [{"conceito": r.get("concept", ""), "topico": _int(r.get("topic")), "due": _data(r.get("due")),
                      "vencida": bool(_data(r.get("due"))) and _data(r.get("due")) <= hoje,
                      "pergunta": r.get("pergunta", ""), "resposta": r.get("resposta", "")}
                     for r in meta.get("reviews", [])],
        "fracos": [{"conceito": f.get("concept", ""), "topico": _int(f.get("topic")), "falhas": _int(f.get("fails"), 1)}
                   for f in meta.get("fracos", [])],
        "provas": [{"modulo": _int(e.get("module")), "data": _data(e.get("date")), "nota": _int(e.get("score")),
                    "total": _int(e.get("total")), "erros": [str(x) for x in e.get("missed", [])]}
                   for e in meta.get("exams", [])],
        "streak": {"count": _int(streak.get("count")), "best": _int(streak.get("best")), "last": ultimo},
        "xp": _int(meta.get("xp")),
        "log": log,
        "glossario": [{"termo": _texto(g.get("termo", "")), "def": _texto(g.get("def", "")), "topico": _int(g.get("topico"), None)}
                      for g in _ler_json(os.path.join(d, "glossario.json"), [])],
        "material": material(d),
        "casca": casca.tema_de(d),
    }
