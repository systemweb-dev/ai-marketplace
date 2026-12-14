#!/usr/bin/env python3
"""
Casca comum do Study Buddy: a barra lateral de todas as páginas (painel, tópico e fichas).

barra(tema, ativo, lado, raiz) devolve o <aside> da barra; com ativo=None sai a casca enxuta da dúvida
avulsa. tema_de(d) lê o retrato do tema no meta.json. O visual mora em casca.css e casca.js.
"""
import html
import json
import os
import re

AQUI = os.path.dirname(os.path.abspath(__file__))
COR_PADRAO = "#2f6bf0"
MENU = [("painel", "Painel"), ("trilha", "Trilha"), ("revisoes", "Revisões"), ("provas", "Provas"),
        ("diario", "Diário"), ("glossario", "Glossário"), ("material", "Material")]
ICO = {
    "painel": '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V21h14V9.5"/><path d="M10 21v-6h4v6"/>',
    "trilha": '<circle cx="6" cy="19" r="2.5"/><circle cx="18" cy="5" r="2.5"/><path d="M8.5 19H17a3.5 3.5 0 0 0 0-7H7a3.5 3.5 0 0 1 0-7h8.5"/>',
    "revisoes": '<path d="M3 12a9 9 0 0 1 15.5-6.2L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-15.5 6.2L3 16"/><path d="M3 21v-5h5"/>',
    "provas": '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="m9 12 2 2 4-4"/><path d="M9 3v2h6V3"/>',
    "diario": '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 21V5"/><path d="M8 8h7M8 12h5"/>',
    "glossario": '<path d="M4 20 9 4h2l5 16"/><path d="M6.5 13h7"/><path d="M17 8h4M19 6v4"/>',
    "material": '<path d="M4 4h6l2 2h8v13a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1z"/><path d="M8 12h8M8 16h5"/>',
    "tema": '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>',
    "fogo": '<path d="M12 3c1 3 5 5 5 10a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 0-3-1-6 1-9z"/>',
}

with open(os.path.join(AQUI, "casca.css"), encoding="utf-8") as _f:
    CSS = _f.read()
with open(os.path.join(AQUI, "casca.js"), encoding="utf-8") as _f:
    JS = "<script>" + _f.read() + "</script>"


def _ico(k):
    return ('<svg class="ico" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" '
            f'stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{ICO[k]}</svg>')


def _n(v):
    return v if isinstance(v, int) and not isinstance(v, bool) else 0


def cor(v):
    return v if re.fullmatch(r"#[0-9a-fA-F]{3,8}", str(v or "")) else COR_PADRAO


def tema_de(d):
    """Retrato do tema para a barra; None sem meta.json legível (é dúvida avulsa)."""
    try:
        with open(os.path.join(d, "meta.json"), encoding="utf-8") as f:
            meta = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(meta, dict):
        return None
    tops = [t for m in meta.get("modules", []) for t in m.get("topics", [])]
    streak = meta.get("streak") or {}
    return {"titulo": str(meta.get("title") or "Estudo"), "nivel": str(meta.get("level") or ""),
            "accent": cor(meta.get("accent")),
            "feitos": sum(1 for t in tops if t.get("status") == "done"), "total": len(tops),
            "streak": _n(streak.get("count")), "xp": _n(meta.get("xp")),
            "dues": [str(r.get("due")) for r in meta.get("reviews", []) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(r.get("due") or ""))]}


def copiar(itens):
    """Botões que copiam um pedido pro chat; o sbcopy vem do theme.JS."""
    return "".join(
        f'<button onclick="sbcopy(this,{html.escape(json.dumps(pedido, ensure_ascii=False))})">'
        f'{html.escape(rotulo)}<small>copiar pro chat</small></button>'
        for rotulo, pedido in itens)


def barra(tema, ativo, lado, raiz):
    sub = f'<small>{html.escape(tema["nivel"])}</small>' if tema.get("nivel") else ""
    partes = [f'<div class="c-marca"><span class="c-logo">sb</span><div><b>{html.escape(tema["titulo"])}</b>{sub}</div></div>']
    if ativo:
        itens = []
        for k, rotulo in MENU:
            conta = ""
            if k == "trilha":
                conta = f'<em>{tema["feitos"]}/{tema["total"]}</em>'
            elif k == "revisoes":
                conta = f'<em class="c-venc" data-venc="{html.escape(json.dumps(tema["dues"]))}" hidden></em>'
            atual = ' aria-current="page"' if k == ativo else ""
            itens.append(f'<a class="c-m" href="{raiz}estudo.html#{k}" data-ir="{k}"{atual}>{_ico(k)}<span>{rotulo}</span>{conta}</a>')
        partes.append(f'<nav class="c-menu" aria-label="Seções do tema">{"".join(itens)}</nav>')
    if lado:
        partes.append(f'<div class="c-lado">{lado}</div>')
    pe = ""
    if ativo:
        dias = tema["streak"]
        pe = f'<span class="c-fogo">{_ico("fogo")}{dias} dia{"" if dias == 1 else "s"} · {tema["xp"]} XP</span>'
    pe += (f'<button class="c-tema" type="button" data-tema>{_ico("tema")}'
           '<span class="c-l-escuro">Tema escuro</span><span class="c-l-claro">Tema claro</span></button>')
    partes.append(f'<div class="c-pe">{pe}</div>')
    return f'<aside class="casca{"" if ativo else " enxuta"}">{"".join(partes)}</aside>'
