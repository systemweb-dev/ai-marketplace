#!/usr/bin/env python3
"""Troca o marcador <figure data-figura='{json}'></figure> do fragmento pelo SVG da figura.

Tipos no estilo livro ilustrado: fluxo (cartões numerados na vertical), memoria (etiquetas apontando para valores) e
camadas (faixas empilhadas); cada item pode trazer sub, ícone, papel e nota. Cores só por tokens do tema, para seguir
claro e escuro.
"""
import html
import itertools
import json
import math
import re

MARCADOR = re.compile(r"<figure\s+data-figura='([^']*)'\s*>\s*</figure>")
FONTE = 15
FONTE_SUB = 12
FONTE_NOTA = 11
CHAR_W = 0.62  # largura média do caractere em em; conferida na Task 1 do plano de 2026-12-18
CHAR_W_MAIUSC = 0.8  # maiúscula é mais larga: sigla ("JWT CORS") vazaria com a média
MAX_CHARS = 18  # acima disto o rótulo quebra em 2 linhas
NOTA_CHARS = 16
ROTULO_MAX = 26  # por linha; acima disto corta com … para a figura caber no celular
SUB_MAX = 30
PAD = 16
PAPEIS = {"entrada": "var(--r-in)", "processo": "var(--r-proc)", "saida": "var(--r-out)", "dado": "var(--r-dado)"}
# Ícones de traço em 24x24, desenhados aqui para não depender de pacote.
ICONES = {
    "carta": '<rect x="2" y="4" width="20" height="16" rx="2"/><path d="m22 7-10 6L2 7"/>',
    "escudo": '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>',
    "codigo": '<path d="m16 18 6-6-6-6M8 6l-6 6 6 6"/>',
    "ok": '<circle cx="12" cy="12" r="10"/><path d="m8 12 3 3 5-6"/>',
    "erro": '<circle cx="12" cy="12" r="10"/><path d="m15 9-6 6M9 9l6 6"/>',
    "banco": '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
    "caixa": '<path d="M21 8 12 3 3 8v8l9 5 9-5z"/><path d="m3 8 9 5 9-5M12 13v8"/>',
    "etiqueta": '<path d="M12 2H2v10l9.3 9.3a1 1 0 0 0 1.4 0l8.6-8.6a1 1 0 0 0 0-1.4Z"/><circle cx="7" cy="7" r="1.5"/>',
    "usuario": '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-7 8-7s8 3 8 7"/>',
    "servidor": '<rect x="3" y="3" width="18" height="8" rx="2"/><rect x="3" y="13" width="18" height="8" rx="2"/><path d="M7 7h.01M7 17h.01"/>',
    "relogio": '<circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/>',
    "cadeado": '<rect x="4" y="11" width="16" height="10" rx="2"/><path d="M8 11V7a4 4 0 0 1 8 0v4"/>',
    "nuvem": '<path d="M7 18a5 5 0 1 1 1-9.9A6 6 0 0 1 19 10a4 4 0 0 1-1 8z"/>',
    "arquivo": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/>',
    "engrenagem": '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M2 12h3M19 12h3M4.9 4.9 7 7M17 17l2.1 2.1M4.9 19.1 7 17M17 7l2.1-2.1"/>',
    "fila": '<path d="M3 6h18M3 12h18M3 18h18"/>',
    "raio": '<path d="M13 2 3 14h9l-1 8 10-12h-9z"/>',
    "chave": '<circle cx="7.5" cy="15.5" r="4.5"/><path d="m10.7 12.3 9.3-9.3M17 6l3 3"/>',
    "olho": '<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    "lixo": '<path d="M3 6h18M8 6V4h8v2M6 6l1 15h10l1-15"/>',
}
# Sombra e pontas de seta; _figura numera os ids: com id repetido, esconder a 1ª figura apagaria as setas das outras.
_PONTA = ('<marker id="{id}" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
          '<path d="M0 0 10 5 0 10z" fill="{cor}"/></marker>')
PONTAS = {"var(--muted)": "fig-ponta", "var(--r-in)": "fig-ponta-in"}
DEFS = ('<defs><filter id="fig-sombra" x="-20%" y="-20%" width="140%" height="160%"><feDropShadow dx="0" dy="3" '
        'stdDeviation="4" style="flood-color:rgb(var(--shadow));flood-opacity:var(--fig-sombra,.14)"/></filter>'
        + "".join(_PONTA.format(id=i, cor=c) for c, i in PONTAS.items()) + "</defs>")
_SEQ = itertools.count(1)


def _linhas(texto, limite=MAX_CHARS):
    linhas, atual = [], ""
    for p in str(texto).split():
        if atual and not linhas and len(atual) + 1 + len(p) > limite:
            linhas.append(atual)
            atual = p
        else:
            atual = f"{atual} {p}".strip()
    return linhas + [atual]


def _cortar(linhas, maximo):
    return [l if len(l) <= maximo else l[:maximo - 1] + "…" for l in linhas]


def _medida(linha):
    return sum(CHAR_W_MAIUSC if c.isupper() else CHAR_W for c in linha)


def _largura(linhas, fonte=FONTE):
    return math.ceil(max(_medida(l) for l in linhas) * fonte)


def _texto(x, y, linhas, fonte, cor, peso, passo=None, ancora="start"):
    passo = passo or round(fonte * 1.3)
    spans = "".join(f'<tspan x="{x:g}" dy="{0 if i == 0 else passo}">{html.escape(l)}</tspan>'
                    for i, l in enumerate(linhas))
    return f'<text y="{y:g}" text-anchor="{ancora}" fill="{cor}" font-size="{fonte}" font-weight="{peso}">{spans}</text>'


def _icone(nome, x, y, cor, tam=22):
    return (f'<g class="fig-icone" transform="translate({x:g},{y:g}) scale({tam / 24:g})" fill="none" stroke="{cor}" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONES[nome]}</g>')


def _seta(d, cor="var(--muted)"):
    return (f'<path class="fig-seta" d="{d}" fill="none" stroke="{cor}" stroke-width="2" '
            f'marker-end="url(#{PONTAS[cor]})"/>')


PASSO = re.compile(r'<g data-passo="(\d+)" data-frase="([^"]*)">')


def _passo(n, frase, conteudo):
    """O que aparece no passo n do ▶; a frase de reserva vai junto e o _figura a recolhe."""
    return f'<g data-passo="{n}" data-frase="{html.escape(frase)}">{conteudo}</g>'


def _frase(no):
    return f'{no["rotulo"]} — {no["sub"]}' if no["sub"] else no["rotulo"]


def _passos(svg, pedidas, avisos):
    """O svg sem as frases de reserva e o atributo data-passos da figure ('' quando a figura não tem passo)."""
    reserva = {}
    for n, frase in PASSO.findall(svg):
        reserva.setdefault(int(n), html.unescape(frase))
    svg = PASSO.sub(r'<g data-passo="\1">', svg)
    if not reserva:
        return svg, ""
    frases = [reserva[n] for n in sorted(reserva)]
    if pedidas is not None:
        if not isinstance(pedidas, list) or not all(isinstance(p, str) for p in pedidas):
            avisos.append("passos precisa ser uma lista de textos: usei as frases automáticas")
        else:
            if len(pedidas) != len(frases):
                avisos.append(f"passos tem {len(pedidas)} e a figura tem {len(frases)} passos: o que falta usa a "
                              "frase automática e o que sobra fica de fora")
            frases = pedidas[:len(frases)] + frases[len(pedidas):]
    return svg, f" data-passos='{html.escape(json.dumps(frases, ensure_ascii=False))}'"


def _svg(largura, altura, corpo, legenda):
    rotulo = f' aria-label="{html.escape(legenda)}"' if legenda else ""
    return (f'<svg viewBox="0 0 {largura:g} {altura:g}" width="{largura:g}" role="img"{rotulo} '
            f'font-family="Plus Jakarta Sans,system-ui,sans-serif" xmlns="http://www.w3.org/2000/svg">{DEFS}{corpo}</svg>')


def _limite(itens, minimo, maximo, msg):
    if not isinstance(itens, (list, dict)) or not minimo <= len(itens) <= maximo:
        raise ValueError(msg)


def _no(item, avisos, papel_padrao="", com_nota=False, cortar=True):
    """Valor ou objeto {rotulo, sub, icone, papel, nota} -> dict normalizado; o que não serve só avisa.

    Com cortar=False, rótulo e sub ficam inteiros: quem chama mede o cartão e corta (formatos._encaixar).
    """
    if not isinstance(item, dict):
        item = {"rotulo": item}  # o formato antigo aceitava qualquer valor: 42 vira "42"
    if "rotulo" not in item or isinstance(item["rotulo"], (dict, list)):
        raise ValueError('cada item é um texto ou um objeto com "rotulo"')
    item = dict(item, rotulo=str(item["rotulo"]))
    for campo in ("sub", "nota"):
        if campo in item and not isinstance(item[campo], str):
            avisos.append(f"{campo} precisa ser texto: {item[campo]!r} em {item['rotulo']}")
            item[campo] = ""
    if item.get("nota") and not com_nota:
        avisos.append(f"nota só vale no fluxo: {item['rotulo']}")
    no = {k: str(item.get(k) or "") for k in ("rotulo", "sub", "icone", "papel", "nota")}
    if no["icone"] not in ICONES:
        if no["icone"]:
            avisos.append(f"ícone desconhecido: {no['icone']} (use {', '.join(ICONES)})")
        no["icone"] = ""
    no["papel"] = no["papel"] or papel_padrao
    if no["papel"] not in PAPEIS:
        if no["papel"]:
            avisos.append(f"papel desconhecido: {no['papel']} (use {', '.join(PAPEIS)})")
        no["papel"] = ""
    no["cor"] = PAPEIS.get(no["papel"], "var(--accent)")
    if not cortar:
        no["linhas"], no["nota_linhas"] = _linhas(no["rotulo"]), []
        return no
    no["linhas"] = _cortar(_linhas(no["rotulo"]), ROTULO_MAX)
    no["sub"] = _cortar([no["sub"]], SUB_MAX)[0]
    no["nota_linhas"] = _cortar(_linhas(no["nota"], NOTA_CHARS), NOTA_CHARS) if com_nota and no["nota"] else []
    if any(l.endswith("…") for l in no["linhas"] + [no["sub"]] + no["nota_linhas"]):
        avisos.append(f"texto longo cortado com … em {no['rotulo']}: encurte o rótulo, o sub ou a nota")
    return no


def _miolo(no):
    """Largura do cartão que cabe o rótulo e o sub do nó."""
    texto = max(_largura(no["linhas"]), _largura([no["sub"]], FONTE_SUB) if no["sub"] else 0)
    return (62 if no["icone"] else 18) + texto + 16


def _altura(nos):
    return 29 + 19 * max(len(n["linhas"]) for n in nos) + (16 if any(n["sub"] for n in nos) else 0)


def _cartao(x, y, w, h, no, destaque):
    cor = no["cor"]
    borda, espessura = (cor, 2.5) if destaque else ("var(--line)", 1)
    marca = ' data-destaque="1"' if destaque else ""
    partes = [f'<g class="fig-no" data-papel="{no["papel"]}"{marca}>'
              f'<rect x="{x:g}" y="{y:g}" width="{w:g}" height="{h:g}" rx="14" fill="var(--surface)" stroke="{borda}" '
              f'stroke-width="{espessura}" filter="url(#fig-sombra)"/>'
              f'<rect x="{x:g}" y="{y:g}" width="6" height="{h:g}" rx="3" fill="{cor}"/>']
    tx = x + 18
    if no["icone"]:
        partes.append(f'<circle cx="{x + 36:g}" cy="{y + h / 2:g}" r="17" fill="color-mix(in oklab,{cor},transparent 86%)"/>'
                      + _icone(no["icone"], x + 25, y + h / 2 - 11, cor))
        tx = x + 62
    alto = 19 * len(no["linhas"]) + (16 if no["sub"] else 0)
    ty = y + (h - alto) / 2 + 14
    partes.append(_texto(tx, ty, no["linhas"], FONTE, "var(--ink)", 800, 19))
    if no["sub"]:
        partes.append(_texto(tx, ty + 19 * len(no["linhas"]) - 2, [no["sub"]], FONTE_SUB, "var(--ink-soft)", 500))
    return "".join(partes) + "</g>"


def _fluxo(spec, avisos):
    _limite(spec["nos"], 2, 6, "fluxo aceita de 2 a 6 nós")
    nos = [_no(n, avisos, com_nota=True) for n in spec["nos"]]
    h, vao, cx = _altura(nos), 36, 48
    w = max(map(_miolo, nos))
    notas = [n["nota_linhas"] for n in nos]
    xn = cx + w + 26
    larg_nota = max((_largura(l, FONTE_NOTA) for l in notas if l), default=0)
    ys = [PAD + i * (h + vao) for i in range(len(nos))]
    corpo = [f'<line x1="22" y1="{ys[0] + h / 2:g}" x2="22" y2="{ys[-1] + h / 2:g}" stroke="var(--line)" '
             f'stroke-width="2" stroke-dasharray="4 5"/>']
    for i, (no, y, nota) in enumerate(zip(nos, ys, notas)):
        meio = y + h / 2
        partes = [_seta(f"M{cx + w / 2:g} {y - vao + 2:g}V{y - 4:g}")] if i else []
        partes.append(f'<circle cx="22" cy="{meio:g}" r="13" fill="{no["cor"]}"/>'
                      + _texto(22, meio + 5, [str(i + 1)], 13, "var(--surface)", 800, ancora="middle"))
        partes.append(_cartao(cx, y, w, h, no, no["rotulo"] == spec.get("destaque")))
        if nota:
            partes.append(f'<path d="M{cx + w + 4:g} {meio:g}h16" stroke="var(--muted)" stroke-dasharray="3 3"/>'
                          + _texto(xn, meio + 4 - 7 * (len(nota) - 1), nota, FONTE_NOTA, no["cor"], 700, 14))
        corpo.append(_passo(i + 1, _frase(no), "".join(partes)))
    largura = (xn + larg_nota if larg_nota else cx + w) + PAD
    return _svg(largura, ys[-1] + h + PAD, "".join(corpo), spec.get("legenda", ""))


def _memoria(spec, avisos):
    variaveis, valores = spec["variaveis"], spec["valores"]
    _limite(variaveis, 1, 6, "memoria aceita de 1 a 6 variáveis")
    _limite(valores, 1, 6, "memoria aceita de 1 a 6 valores")
    for nome, alvo in variaveis.items():
        if alvo not in valores:
            raise ValueError(f"{nome} aponta para {alvo}, que não está em valores")
    vals = {k: _no(v, avisos, "dado") for k, v in valores.items()}
    for v in vals.values():
        v["icone"] = v["icone"] or "caixa"
    refs = {k: list(variaveis.values()).count(k) for k in vals}
    larg_tag = max(_largura([n], 16) for n in variaveis) + 52
    hb = _altura(list(vals.values()))
    hs = {k: hb + (30 if refs[k] > 1 else 0) for k in vals}
    w_val = max(max(map(_miolo, vals.values())), _largura(["9 referências"], FONTE_NOTA) + 36)
    xv = PAD + larg_tag + 110
    alt_esq = 72 * len(variaveis) - 28
    alt_dir = sum(hs.values()) + 24 * (len(vals) - 1)
    altura = max(alt_esq, alt_dir)
    y_tag = {n: PAD + (altura - alt_esq) / 2 + 72 * i for i, n in enumerate(variaveis)}
    y_val, y = {}, PAD + (altura - alt_dir) / 2
    for k in vals:
        y_val[k], y = y, y + hs[k] + 24
    ordem = {n: i + 1 for i, n in enumerate(variaveis)}
    frase = {n: f"{n} aponta para {vals[alvo]['rotulo']}" for n, alvo in variaveis.items()}
    corpo = []
    for n, alvo in variaveis.items():
        x1, y1, x2, y2 = PAD + larg_tag + 2, y_tag[n] + 22, xv - 4, y_val[alvo] + hb / 2
        corpo.append(_passo(ordem[n], frase[n], _seta(f"M{x1:g} {y1:g}C{x1 + 60:g} {y1:g} {x2 - 60:g} {y2:g} {x2:g} {y2:g}",
                                                      "var(--r-in)")))
    for n, y in y_tag.items():
        corpo.append(_passo(ordem[n], frase[n], f'<g class="fig-var"><rect x="{PAD}" y="{y:g}" width="{larg_tag:g}" height="44" rx="22" '
                     f'fill="var(--surface)" stroke="var(--line)" filter="url(#fig-sombra)"/>'
                     + _icone("etiqueta", PAD + 12, y + 11, "var(--r-in)")
                     + _texto(PAD + 42, y + 28, [n], 16, "var(--ink)", 800) + "</g>"))
    for k, v in vals.items():
        corpo.append(_cartao(xv, y_val[k], w_val, hb, v, refs[k] > 1))
        if refs[k] > 1:
            selo = f"{refs[k]} referências"
            corpo.append(f'<g class="fig-selo"><rect x="{xv + 8:g}" y="{y_val[k] + hb + 6:g}" '
                         f'width="{_largura([selo], FONTE_NOTA) + 20:g}" height="22" rx="11" '
                         f'fill="color-mix(in oklab,{v["cor"]},transparent 84%)"/>'
                         + _texto(xv + 18, y_val[k] + hb + 21, [selo], FONTE_NOTA, v["cor"], 800) + "</g>")
    return _svg(xv + w_val + PAD, altura + 2 * PAD, "".join(corpo), spec.get("legenda", ""))


def _camadas(spec, avisos):
    _limite(spec["camadas"], 2, 7, "camadas aceita de 2 a 7 faixas")
    nos = [_no(c, avisos) for c in spec["camadas"]]
    w, h = max(360, max(map(_miolo, nos))), _altura(nos)
    corpo = "".join(_passo(i + 1, _frase(no), _cartao(PAD, PAD + i * (h + 10), w, h, no, no["rotulo"] == spec.get("destaque")))
                    for i, no in enumerate(nos))
    return _svg(w + 2 * PAD, len(nos) * (h + 10) - 10 + 2 * PAD, corpo, spec.get("legenda", ""))


RENDER = {"fluxo": _fluxo, "memoria": _memoria, "camadas": _camadas}


def _figura(bruto, avisos):
    try:
        spec = json.loads(html.unescape(bruto))
    except ValueError:
        raise ValueError("JSON inválido no data-figura")
    if not isinstance(spec, dict):
        raise ValueError("o data-figura precisa ser um objeto JSON {…}")
    import formatos  # aqui dentro: formatos importa as peças daqui

    tipos = {**RENDER, **formatos.RENDER}
    tipo = spec.get("tipo")
    if not isinstance(tipo, str) or tipo not in tipos:
        raise ValueError(f"tipo desconhecido: {tipo} (use {', '.join(tipos)})")
    try:
        n = next(_SEQ)
        svg = tipos[tipo](spec, avisos).replace("fig-sombra", f"fig-sombra-{n}").replace("fig-ponta", f"fig-ponta-{n}")
        svg, passos = _passos(svg, spec.get("passos"), avisos)
        legenda = spec.get("legenda")
        cap = f"<figcaption>{html.escape(legenda)}</figcaption>" if legenda else ""
    except KeyError as e:
        raise ValueError(f"falta o campo '{e.args[0]}'")
    except (TypeError, AttributeError):
        raise ValueError("campo com tipo errado: confira o formato em references/blocos.md")
    return f'<figure class="fig"{passos}>{svg}{cap}</figure>'


def expandir(texto):
    avisos = []
    import cena  # aqui dentro: cena importa figura (os ícones)

    texto = cena.expandir(texto, avisos)

    def troca(m):
        try:
            return _figura(m.group(1), avisos)
        except ValueError as e:
            avisos.append(str(e))
            return f'<div class="fig-erro">figura inválida: {html.escape(str(e))}</div>'

    saida = MARCADOR.sub(troca, texto)
    if "data-figura" in MARCADOR.sub("", texto):
        avisos.append("marcador fora do formato: use <figure data-figura='{…}'></figure>, com aspas simples e nada mais na tag")
    return saida, list(dict.fromkeys(avisos))
