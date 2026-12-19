#!/usr/bin/env python3
"""Formatos de figura além de fluxo, memória e camadas, todos na vertical e com até 400 de largura.

Usam as peças do figura.py: o cartão, a seta, o texto e as cores de papel. Texto que não cabe corta com … e avisa.
"""
import math

from figura import (FONTE, FONTE_SUB, PAD, PAPEIS, _altura, _cartao, _frase, _medida, _miolo, _no, _passo, _seta, _svg,
                    _texto)

LARGURA = 400  # no celular sobram ~300 px: 12 px × 300/400 = 9 px, o mínimo da cena (fatia 2)
TEXTO_MIN_ICONE = 110  # com menos espaço para o texto, o ícone sai do cartão


def _lista(valor, minimo, maximo, msg):
    if not isinstance(valor, list) or not minimo <= len(valor) <= maximo:
        raise ValueError(msg)
    return valor


def _escrito(valor, campo):
    """Texto de um campo simples (número vale); None, bool, lista e objeto são recusados com o nome do campo."""
    if isinstance(valor, bool) or not isinstance(valor, (str, int, float)):
        raise ValueError(f"{campo} precisa ser texto")
    return str(valor)


def _item(item, avisos, papel=""):
    """Nó sem corte: o cartão é medido depois e _encaixar corta e avisa."""
    rotulo = item.get("rotulo") if isinstance(item, dict) else item
    if rotulo is None or isinstance(rotulo, (bool, dict, list)):
        raise ValueError('cada item é um texto ou um objeto com "rotulo"')
    return _no(item, avisos, papel, cortar=False)


def _caber(linha, fonte, livre, avisos, ref=None):
    """A linha cortada com … até caber em `livre` px; o aviso cita `ref` (o texto que o agente escreveu)."""
    if _medida(linha) * fonte <= livre:
        return linha
    while linha and _medida(linha + "…") * fonte > livre:
        linha = linha[:-1]
    avisos.append(f"texto longo cortado com … em {ref or linha}: encurte o texto")
    return linha.rstrip() + "…"


def _quebrar(texto, fonte, livre, avisos):
    """O texto em até 2 linhas que cabem em `livre` px; o que sobra vai para a 2ª e corta com …."""
    linhas = [""]
    for p in texto.split():
        junto = f"{linhas[-1]} {p}".strip()
        if _medida(junto) * fonte <= livre or not linhas[-1] or len(linhas) == 2:
            linhas[-1] = junto
        else:
            linhas.append(p)
    return [_caber(l, fonte, livre, avisos, texto) for l in linhas]


def _encaixar(no, w, avisos):
    """O nó com rótulo quebrado e sub cortado para caberem num cartão de largura w.

    O ícone só sai quando, com ele, o texto teria de ser cortado e, sem ele, cabe (ou sobraria pouco espaço).
    """
    def cabe(livre):
        sobra = []
        _quebrar(no["rotulo"], FONTE, livre, sobra)
        return not sobra and _medida(no["sub"]) * FONTE_SUB <= livre

    if no["icone"] and not cabe(w - 78) and (cabe(w - 34) or w - 78 < TEXTO_MIN_ICONE):
        avisos.append(f"ícone omitido em {no['rotulo']}: o cartão ficou estreito")
        no = dict(no, icone="")
    livre = w - (62 if no["icone"] else 18) - 16
    sub = _caber(no["sub"], FONTE_SUB, livre, avisos, no["sub"]) if no["sub"] else ""
    return dict(no, linhas=_quebrar(no["rotulo"], FONTE, livre, avisos), sub=sub)


def _sequencia(spec, avisos):
    atores = _lista(spec["atores"], 2, 3, "sequencia aceita de 2 a 3 atores")
    mensagens = _lista(spec["mensagens"], 1, 8, "sequencia aceita de 1 a 8 mensagens")
    nos = [_item(a, avisos) for a in atores]
    for no in nos:
        if no["sub"] or no["icone"]:
            avisos.append(f"sub e ícone não aparecem no ator: {no['rotulo']}")
    col = min((LARGURA - 2 * PAD) / len(nos), 160)
    largura = col * len(nos) + 2 * PAD
    xs = [PAD + col * i + col / 2 for i in range(len(nos))]
    topo, passo = PAD + 40, 46
    fim = topo + 48 + passo * (len(mensagens) - 1)
    corpo = []
    for x, no in zip(xs, nos):
        nome = _caber(no["rotulo"], 13, col - 28, avisos, no["rotulo"])
        corpo.append(f'<line class="fig-vida" x1="{x:g}" y1="{topo:g}" x2="{x:g}" y2="{fim:g}" stroke="var(--line)" '
                     f'stroke-width="2" stroke-dasharray="4 5"/>')
        corpo.append(f'<g class="fig-ator"><rect x="{x - col / 2 + 6:g}" y="{PAD}" width="{col - 12:g}" height="40" '
                     f'rx="12" fill="color-mix(in oklab,{no["cor"]},transparent 86%)" stroke="{no["cor"]}"/>'
                     + _texto(x, PAD + 25, [nome], 13, "var(--ink)", 800, ancora="middle") + "</g>")
    for i, m in enumerate(mensagens):
        if not isinstance(m, dict):
            raise ValueError('cada mensagem é um objeto com "de", "para" e "rotulo"')
        de, para = m["de"], m["para"]
        if not all(type(v) is int and 0 <= v < len(nos) for v in (de, para)):
            raise ValueError(f"mensagem {i + 1}: de e para são posições de 0 a {len(nos) - 1} em atores")
        if de == para:
            raise ValueError(f"mensagem {i + 1}: de e para são o mesmo ator")
        y, lado = topo + 30 + passo * i, 1 if para > de else -1
        seta = _seta(f"M{xs[de] + 4 * lado:g} {y + 10:g}H{xs[para] - 6 * lado:g}",
                     "var(--muted)" if m.get("volta") else "var(--r-in)")
        seta = seta.replace("<path ", '<path stroke-dasharray="6 5" ', 1) if m.get("volta") else seta
        # Cada mensagem tem a própria linha: o rótulo usa a largura toda, centrado na seta até onde der.
        texto = _escrito(m["rotulo"], f"o rotulo da mensagem {i + 1}")
        rotulo = _caber(f"{i + 1}. {texto}", FONTE_SUB, largura - 2 * PAD, avisos, texto)
        metade = _medida(rotulo) * FONTE_SUB / 2
        meio = min(max((xs[de] + xs[para]) / 2, PAD + metade), largura - PAD - metade)
        corpo.append(_passo(i + 1, texto, seta + _texto(meio, y, [rotulo], FONTE_SUB, "var(--ink)", 600, ancora="middle")))
    return _svg(largura, fim + PAD, "".join(corpo), spec.get("legenda", ""))


def _ciclo(spec, avisos):
    nos = [_item(i, avisos) for i in _lista(spec["itens"], 3, 6, "ciclo aceita de 3 a 6 itens")]
    centro = _escrito(spec["centro"], "centro") if spec.get("centro") is not None else ""
    # O centro é enfeite: o vão cresce até 104 (~10 caracteres) e o resto do texto corta, para não espremer os cartões.
    vao_x = min(max(64, math.ceil(_medida(centro) * 13) + 24), 104) if centro else 64
    w = min(max(map(_miolo, nos)), (LARGURA - 2 * PAD - vao_x) / 2)
    nos = [_encaixar(n, w, avisos) for n in nos]
    h, vao_y, k = _altura(nos), 36, math.ceil(len(nos) / 2)
    y = lambda linha: PAD + linha * (h + vao_y)
    xd = PAD + w + vao_x
    # A direita desce (itens 0..k-1) e a esquerda sobe (o resto, de baixo para cima): sentido horário.
    pos = [(xd, y(i)) for i in range(k)] + [(PAD, y(k - 1 - j)) for j in range(len(nos) - k)]
    corpo = []
    for i in range(len(nos)):
        (xa, ya), (xb, yb) = pos[i], pos[(i + 1) % len(nos)]
        if xa == xb and yb > ya:
            d = f"M{xa + w / 2:g} {ya + h + 4:g}V{yb - 4:g}"
        elif xa == xb:
            d = f"M{xa + w / 2:g} {ya - 4:g}V{yb + h + 4:g}"
        elif ya == yb:
            ida, volta = (xa - 4, xb + w + 4) if xa > xb else (xa + w + 4, xb - 4)
            d = f"M{ida:g} {ya + h / 2:g}H{volta:g}"
        else:  # com número ímpar, o último da esquerda sobe pelo vão vazio e vira para o primeiro
            d = f"M{xa + w / 2:g} {ya - 4:g}V{yb + h / 2:g}H{xb - 4:g}"
        corpo.append(_passo(i + 1, _frase(nos[i]), _seta(d)))
    corpo += [_passo(i + 1, _frase(no), _cartao(x, yy, w, h, no, no["rotulo"] == spec.get("destaque")))
              for i, ((x, yy), no) in enumerate(zip(pos, nos))]
    if centro:
        rotulo = _caber(centro, 13, vao_x - 16, avisos, centro)
        meio = PAD + (k * (h + vao_y) - vao_y) / 2
        corpo.append(_texto(PAD + w + vao_x / 2, meio + 5, [rotulo], 13, "var(--muted)", 800, ancora="middle"))
    return _svg(2 * w + vao_x + 2 * PAD, y(k - 1) + h + PAD, "".join(corpo), spec.get("legenda", ""))


QUANDO_MAX = 10


def _linha_do_tempo(spec, avisos):
    itens = _lista(spec["itens"], 2, 8, "linha-do-tempo aceita de 2 a 8 itens")
    if not all(isinstance(i, dict) and "quando" in i for i in itens):
        raise ValueError('cada item da linha do tempo é um objeto com "quando" e "rotulo"')
    quando = [_escrito(i["quando"], "quando") for i in itens]
    quando = [_caber(q, FONTE_SUB, QUANDO_MAX * 0.8 * FONTE_SUB, avisos, q) for q in quando]
    nos = [_item(i, avisos) for i in itens]
    larg_p = max(math.ceil(_medida(q) * FONTE_SUB) for q in quando) + 20
    trilho = PAD + larg_p + 14
    x = trilho + 16
    w = min(max(map(_miolo, nos)), LARGURA - PAD - x)
    nos = [_encaixar(n, w, avisos) for n in nos]
    h, vao = _altura(nos), 14
    ys = [PAD + i * (h + vao) for i in range(len(nos))]
    corpo = [f'<line x1="{trilho:g}" y1="{ys[0] + h / 2:g}" x2="{trilho:g}" y2="{ys[-1] + h / 2:g}" '
             f'stroke="var(--line)" stroke-width="2"/>']
    for i, (q, no, y) in enumerate(zip(quando, nos, ys)):
        meio = y + h / 2
        corpo.append(_passo(i + 1, _frase(no), f'<g class="fig-quando"><rect x="{PAD}" y="{meio - 12:g}" width="{larg_p:g}" height="24" rx="12" '
                     f'fill="color-mix(in oklab,{no["cor"]},transparent 84%)"/>'
                     + _texto(PAD + 10, meio + 4, [q], FONTE_SUB, no["cor"], 800) + "</g>"
                     + f'<circle cx="{trilho:g}" cy="{meio:g}" r="6" fill="var(--surface)" stroke="{no["cor"]}" '
                       f'stroke-width="3"/>'
                     + _cartao(x, y, w, h, no, no["rotulo"] == spec.get("destaque"))))
    return _svg(x + w + PAD, ys[-1] + h + PAD, "".join(corpo), spec.get("legenda", ""))


def _pilha(spec, avisos):
    modo = spec.get("modo", "pilha")
    if modo not in ("pilha", "fila"):
        raise ValueError('modo da pilha é "pilha" ou "fila"')
    nos = [_item(i, avisos) for i in _lista(spec["itens"], 1, 7, "pilha aceita de 1 a 7 itens")]
    w = min(max(220, max(map(_miolo, nos))), LARGURA - 2 * PAD - 20)
    nos = [_encaixar(n, w, avisos) for n in nos]
    h, x, topo = _altura(nos), PAD + 10, PAD + 44
    ys = [topo + i * (h + 6) for i in range(len(nos))]
    fundo, meio = ys[-1] + h + 8, x + w / 2
    if modo == "pilha":  # o primeiro item é o topo: entra e sai por cima
        corpo = [f'<path class="fig-recipiente" d="M{x - 8:g} {topo - 6:g}V{fundo:g}H{x + w + 8:g}V{topo - 6:g}" '
                 f'fill="none" stroke="var(--line)" stroke-width="2.5" stroke-linejoin="round"/>',
                 _seta(f"M{meio - 40:g} {PAD:g}V{topo - 10:g}", "var(--r-in)"),
                 _texto(meio - 48, PAD + 16, ["push"], 11, "var(--r-in)", 700, ancora="end"),
                 _seta(f"M{meio + 40:g} {topo - 10:g}V{PAD:g}"),
                 _texto(meio + 48, PAD + 16, ["pop"], 11, "var(--muted)", 700)]
        altura = fundo + PAD
    else:  # o primeiro item é a frente: sai por cima, entra por baixo
        corpo = [f'<path class="fig-recipiente" d="M{x - 8:g} {topo - 6:g}V{fundo:g}'
                 f'M{x + w + 8:g} {topo - 6:g}V{fundo:g}" '
                 f'fill="none" stroke="var(--line)" stroke-width="2.5"/>',
                 _seta(f"M{meio:g} {topo - 10:g}V{PAD:g}"),
                 _texto(meio + 10, PAD + 16, ["sai"], 11, "var(--muted)", 700),
                 _seta(f"M{meio:g} {fundo + 40:g}V{fundo + 4:g}", "var(--r-in)"),
                 _texto(meio + 10, fundo + 30, ["entra"], 11, "var(--r-in)", 700)]
        altura = fundo + 44 + PAD

    def ordem(i, no):  # pilha: o de baixo entrou primeiro; fila: a frente entrou primeiro
        return (len(nos) - i, f"push: {no['rotulo']}") if modo == "pilha" else (i + 1, f"entra: {no['rotulo']}")

    corpo += [_passo(*ordem(i, no), _cartao(x, y, w, h, no, no["rotulo"] == spec.get("destaque")))
              for i, (y, no) in enumerate(zip(ys, nos))]
    return _svg(x + w + 10 + PAD, altura, "".join(corpo), spec.get("legenda", ""))


def _comparacao(spec, avisos):
    colunas = _lista(spec["colunas"], 2, 2,
                     "comparacao aceita 2 colunas (para 3 ou mais, use o bloco de comparação lado a lado)")
    if not all(isinstance(c, dict) and "titulo" in c for c in colunas):
        raise ValueError('cada coluna é um objeto com "titulo" e "itens"')
    papeis = [_escrito(c.get("papel", ""), "papel da coluna") for c in colunas]
    vao = 44  # o vão leva a seta de antes → depois
    grupos = [[_item(i, avisos, p) for i in _lista(c["itens"], 1, 6, "cada coluna da comparacao aceita de 1 a 6 itens")]
              for c, p in zip(colunas, papeis)]
    w = min(max(120, max(_miolo(no) for g in grupos for no in g)), (LARGURA - 2 * PAD - vao) / 2)
    grupos = [[_encaixar(no, w, avisos) for no in g] for g in grupos]
    h, topo = _altura([no for g in grupos for no in g]), PAD + 30
    corpo, titulos = [], [_escrito(c["titulo"], "titulo da coluna") for c in colunas]
    for j, (titulo, p, g) in enumerate(zip(titulos, papeis, grupos)):
        x, cor = PAD + j * (w + vao), PAPEIS.get(p, "var(--accent)")
        coluna = (_texto(x, PAD + 12, [_caber(titulo.upper(), FONTE_SUB, w, avisos, titulo)], FONTE_SUB, cor, 800)
                  + f'<rect x="{x:g}" y="{PAD + 20}" width="{w:g}" height="3" rx="1.5" fill="{cor}"/>')
        coluna += "".join(_cartao(x, topo + i * (h + 10), w, h, no, no["rotulo"] == spec.get("destaque"))
                          for i, no in enumerate(g))
        corpo.append(_passo(j + 1, titulo, coluna))
    base = topo + max(map(len, grupos)) * (h + 10) - 10
    corpo.append(_passo(2, titulos[1], _seta(f"M{PAD + w + 8:g} {(topo + base) / 2:g}H{PAD + w + vao - 8:g}")))
    return _svg(2 * PAD + 2 * w + vao, base + PAD, "".join(corpo), spec.get("legenda", ""))


RECUO = 28


def _arvore(spec, avisos):
    nos = []  # (nó, nível, índice do pai), na ordem em que aparecem de cima para baixo

    def descer(item, nivel, pai):
        if nivel > 3:
            raise ValueError("arvore aceita até 3 níveis abaixo da raiz")
        filhos = item.get("filhos", []) if isinstance(item, dict) else []
        if not isinstance(filhos, list):
            raise ValueError('"filhos" precisa ser uma lista')
        nos.append((_item(item, avisos), nivel, pai))
        if len(nos) > 12:
            raise ValueError("arvore aceita até 12 nós")
        eu = len(nos) - 1
        for f in filhos:
            descer(f, nivel + 1, eu)

    descer(spec["raiz"], 0, None)
    larguras = [min(_miolo(no), LARGURA - PAD - PAD - nivel * RECUO) for no, nivel, _ in nos]
    nos = [(_encaixar(no, w, avisos), nivel, pai) for (no, nivel, pai), w in zip(nos, larguras)]
    h = _altura([no for no, _, _ in nos])
    ys = [PAD + i * (h + 8) for i in range(len(nos))]
    galhos, cartoes, direita = [], [], 0
    for i, ((no, nivel, pai), w) in enumerate(zip(nos, larguras)):
        x = PAD + nivel * RECUO
        if pai is not None:  # desce rente ao pai, à esquerda dos irmãos, e vira para o filho
            xp = PAD + nos[pai][1] * RECUO + 14
            galhos.append(_passo(i + 1, _frase(no), f'<path class="fig-galho" d="M{xp:g} {ys[pai] + h:g}V{ys[i] + h / 2:g}'
                                 f'H{x:g}" fill="none" stroke="var(--line)" stroke-width="2"/>'))
        cartoes.append(_passo(i + 1, _frase(no), _cartao(x, ys[i], w, h, no, no["rotulo"] == spec.get("destaque"))))
        direita = max(direita, x + w)
    return _svg(direita + PAD, ys[-1] + h + PAD, "".join(galhos + cartoes), spec.get("legenda", ""))


RENDER = {"sequencia": _sequencia, "ciclo": _ciclo, "linha-do-tempo": _linha_do_tempo, "pilha": _pilha,
          "comparacao": _comparacao, "arvore": _arvore}
