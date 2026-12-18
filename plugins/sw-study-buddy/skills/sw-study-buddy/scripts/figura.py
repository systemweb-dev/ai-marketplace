#!/usr/bin/env python3
"""Troca o marcador <figure data-figura='{json}'></figure> do fragmento pelo SVG da figura.

Tipos: fluxo (caixas em linha com setas; largo demais empilha na vertical), memoria (variáveis apontando para valores) e
camadas (faixas empilhadas). Cores só por tokens do tema, para seguir claro e escuro.
"""
import html
import json
import math
import re

MARCADOR = re.compile(r"<figure\s+data-figura='([^']*)'\s*>\s*</figure>")
FONTE = 15
CHAR_W = 0.62  # largura média do caractere em em, medida na Task 1 do plano
MAX_CHARS = 18  # acima disto o rótulo quebra em 2 linhas
PAD = 16
ALTURA = 64
VAO = 56
LARGURA_MAX = 560  # acima disto o fluxo vira vertical: no celular o texto encolheria até sumir


def _linhas(texto):
    linhas, atual = [], ""
    for p in str(texto).split():
        if atual and not linhas and len(atual) + 1 + len(p) > MAX_CHARS:
            linhas.append(atual)
            atual = p
        else:
            atual = f"{atual} {p}".strip()
    return linhas + [atual]


def _largura(linhas):
    return math.ceil(max(len(l) for l in linhas) * CHAR_W * FONTE) + 2 * PAD


def _caixa(x, y, w, h, linhas, destaque=False):
    fill, borda, peso = ("var(--accent-wash)", "var(--accent)", 700) if destaque else ("var(--tint)", "var(--line)", 600)
    topo = y + h / 2 - (len(linhas) - 1) * 10 + 5
    spans = "".join(f'<tspan x="{x + w / 2:g}" dy="{0 if i == 0 else 20}">{html.escape(l)}</tspan>'
                    for i, l in enumerate(linhas))
    return (f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="12" fill="{fill}" stroke="{borda}" '
            f'stroke-width="1.5"/><text y="{topo:g}" text-anchor="middle" fill="var(--ink)" font-size="{FONTE}" '
            f'font-weight="{peso}" font-family="Plus Jakarta Sans,system-ui,sans-serif">{spans}</text>')


def _seta(x1, y1, x2, y2):
    a = math.atan2(y2 - y1, x2 - x1)
    pontas = [(x2, y2), (x2 - 10 * math.cos(a - 0.45), y2 - 10 * math.sin(a - 0.45)),
              (x2 - 10 * math.cos(a + 0.45), y2 - 10 * math.sin(a + 0.45))]
    pts = " ".join(f"{px:.1f},{py:.1f}" for px, py in pontas)
    return (f'<line x1="{x1:g}" y1="{y1:g}" x2="{x2:g}" y2="{y2:g}" stroke="var(--muted)" stroke-width="2"/>'
            f'<polygon points="{pts}" fill="var(--muted)"/>')


def _svg(largura, altura, corpo, legenda):
    rotulo = f' aria-label="{html.escape(legenda)}"' if legenda else ""
    return (f'<svg viewBox="0 0 {largura:g} {altura:g}" width="{largura:g}" role="img"{rotulo} '
            f'xmlns="http://www.w3.org/2000/svg">{corpo}</svg>')


def _limite(itens, minimo, maximo, msg):
    if not isinstance(itens, (list, dict)) or not minimo <= len(itens) <= maximo:
        raise ValueError(msg)


def _fluxo(spec):
    nos = spec["nos"]
    _limite(nos, 2, 6, "fluxo aceita de 2 a 6 nós")
    caixas = [(_linhas(n), n == spec.get("destaque")) for n in nos]
    h = ALTURA + (20 if any(len(l) > 1 for l, _ in caixas) else 0)
    larguras = [_largura(l) for l, _ in caixas]
    legenda = spec.get("legenda", "")
    total = sum(larguras) + VAO * (len(nos) - 1) + 2 * PAD
    corpo = []
    if total <= LARGURA_MAX:
        x = PAD
        for (linhas, destaque), w in zip(caixas, larguras):
            if x > PAD:
                corpo.append(_seta(x - VAO + 4, PAD + h / 2, x - 4, PAD + h / 2))
            corpo.append(_caixa(x, PAD, w, h, linhas, destaque))
            x += w + VAO
        return _svg(total, h + 2 * PAD, "".join(corpo), legenda)
    w, vao = max(larguras), 40
    for i, (linhas, destaque) in enumerate(caixas):
        y = PAD + i * (h + vao)
        if i:
            corpo.append(_seta(PAD + w / 2, y - vao + 4, PAD + w / 2, y - 4))
        corpo.append(_caixa(PAD, y, w, h, linhas, destaque))
    return _svg(w + 2 * PAD, len(nos) * (h + vao) - vao + 2 * PAD, "".join(corpo), legenda)


def _memoria(spec):
    variaveis, valores = spec["variaveis"], spec["valores"]
    _limite(variaveis, 1, 6, "memoria aceita de 1 a 6 variáveis")
    _limite(valores, 1, 6, "memoria aceita de 1 a 6 valores")
    for nome, alvo in variaveis.items():
        if alvo not in valores:
            raise ValueError(f"{nome} aponta para {alvo}, que não está em valores")
    esq = {n: _linhas(n) for n in variaveis}
    dir_ = {v: _linhas(t) for v, t in valores.items()}
    we, wd = max(map(_largura, esq.values())), max(map(_largura, dir_.values()))
    xd = PAD + we + 3 * VAO
    passo = ALTURA + 24
    y_esq = {n: PAD + i * passo for i, n in enumerate(variaveis)}
    altura = max(len(variaveis), len(valores)) * passo - 24
    off = (altura - (len(valores) * passo - 24)) / 2
    y_dir = {v: PAD + off + i * passo for i, v in enumerate(valores)}
    corpo = [_seta(PAD + we + 4, y_esq[n] + ALTURA / 2, xd - 4, y_dir[a] + ALTURA / 2)
             for n, a in variaveis.items()]
    corpo += [_caixa(PAD, y_esq[n], we, ALTURA, esq[n]) for n in variaveis]
    corpo += [_caixa(xd, y_dir[v], wd, ALTURA, dir_[v]) for v in valores]
    return _svg(xd + wd + PAD, altura + 2 * PAD, "".join(corpo), spec.get("legenda", ""))


def _camadas(spec):
    faixas = spec["camadas"]
    _limite(faixas, 2, 7, "camadas aceita de 2 a 7 faixas")
    linhas = [_linhas(f) for f in faixas]
    w = max(360, max(map(_largura, linhas)))
    h = 52 + (20 if any(len(l) > 1 for l in linhas) else 0)
    corpo = "".join(_caixa(PAD, PAD + i * (h + 10), w, h, l, f == spec.get("destaque"))
                    for i, (f, l) in enumerate(zip(faixas, linhas)))
    return _svg(w + 2 * PAD, len(faixas) * (h + 10) - 10 + 2 * PAD, corpo, spec.get("legenda", ""))


RENDER = {"fluxo": _fluxo, "memoria": _memoria, "camadas": _camadas}


def _figura(bruto):
    try:
        spec = json.loads(html.unescape(bruto))
    except ValueError:
        raise ValueError("JSON inválido no data-figura")
    if not isinstance(spec, dict):
        raise ValueError("o data-figura precisa ser um objeto JSON {…}")
    tipo = spec.get("tipo")
    if not isinstance(tipo, str) or tipo not in RENDER:
        raise ValueError(f"tipo desconhecido: {tipo} (use {', '.join(RENDER)})")
    try:
        svg = RENDER[tipo](spec)
        legenda = spec.get("legenda")
        cap = f"<figcaption>{html.escape(legenda)}</figcaption>" if legenda else ""
    except KeyError as e:
        raise ValueError(f"falta o campo '{e.args[0]}'")
    except (TypeError, AttributeError):
        raise ValueError("campo com tipo errado: confira o formato em references/blocos.md")
    return f'<figure class="fig">{svg}{cap}</figure>'


def expandir(texto):
    avisos = []

    def troca(m):
        try:
            return _figura(m.group(1))
        except ValueError as e:
            avisos.append(str(e))
            return f'<div class="fig-erro">figura inválida: {html.escape(str(e))}</div>'

    saida = MARCADOR.sub(troca, texto)
    if "data-figura" in MARCADOR.sub("", texto):
        avisos.append("marcador fora do formato: use <figure data-figura='{…}'></figure>, com aspas simples e nada mais na tag")
    return saida, avisos
