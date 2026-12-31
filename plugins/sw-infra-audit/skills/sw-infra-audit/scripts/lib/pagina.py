"""A casca do relatório: menu, faixa com a resposta, "O que é", blocos e fonte.

Os dois modos saem das mesmas partes. Na rolagem o menu é um só; nas folhas cada parte leva o seu, e
`folhas.js` distribui os blocos em folhas A4.
"""
import os

from lib.frases import ESTADOS
from lib.html_comum import _e
from lib.termos import explicar

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "report-template")
ICONES = {"inicio": "panorama", "fazer": "corrigir", "sistemas": "aplicacoes", "maquinas": "no", "sites": "rede",
          "dados": "banco", "cair": "cluster", "invasao": "rota", "seguranca": "secret", "ferramentas": "metrica", "registro": "aceito"}
ICONE_DO_ESTADO = {"agir": "falhar", "atencao": "achado", "ok": "bom", "sem_medida": "ruim"}


def ic(nome, classe="ic"):
    return f'<svg class="{classe}" aria-hidden="true"><use href="#ic-{nome}"/></svg>'


def selo(estado):
    return (f'<span class="rl-selo rl-s-{estado}" title="{ESTADOS[estado]}">{ic(ICONE_DO_ESTADO[estado])}'
            f'<span class="rl-oculto">{ESTADOS[estado]}</span></span>')


def _menu(partes, data, atual):
    itens = "".join(
        f'<a href="#{p["id"]}"{" aria-current=true" if p["id"] == atual else ""}>{ic(ICONES[p["id"]])}'
        f'<span>{_e(p["nome"])}</span>{selo(p["estado"])}</a>' for p in partes)
    return f'<nav aria-label="Partes do relatório"><p><b>Auditoria</b><span>{_e(data)}</span></p>{itens}</nav>'


def _secao(p, menu):
    corpo = "".join(p["blocos"])
    termos = "".join(f"<div><dt>{_e(nome)}</dt><dd>{_e(texto)}</dd></div>"
                     for nome, texto in explicar(p["id"], corpo))
    return (f'<section class="pt" id="{p["id"]}">{menu}'
            f'<header class="pt-f rl-e-{p["estado"]}{" rl-inicio" if p["id"] == "inicio" else ""}">{p.get("anel", "")}<div><p class="pt-p">{_e(p["pergunta"])}</p>'
            f'<h2>{_e(p["resposta"])}</h2></div><div class="pt-a"><p class="pt-e">{selo(p["estado"])}'
            f'{ESTADOS[p["estado"]]}</p>{p["apoio"]}</div></header>'
            f'<dl class="pt-q">{termos}</dl><div class="pt-c">{corpo}</div>'
            f'<footer><span>{_e(p["fonte"])}</span><span class="pt-n"></span></footer></section>')


def _script(nome):
    with open(os.path.join(ASSETS, nome), encoding="utf-8") as f:
        return f"<script>{f.read()}</script>"


def corpo_da_pagina(partes, data, folhas):
    if folhas:
        secoes = "".join(_secao(p, _menu(partes, data, p["id"])) for p in partes)
        return f'<div id="origem">{secoes}</div><div id="folhas"></div>{_script("folhas.js")}'
    return (f'{_menu(partes, data, partes[0]["id"])}<main>{"".join(_secao(p, "") for p in partes)}</main>'
            f'{_script("menu.js")}')
