# Plano de implementação — sw-study-buddy formatos novos de figura

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** seis tipos novos no `data-figura` (sequencia, ciclo, linha-do-tempo, pilha, comparacao, arvore), todos
na vertical, no estilo A e com largura até 400.

**Arquitetura:** módulo novo `scripts/formatos.py` com um renderizador por tipo, montado com as peças do
`figura.py` (`_no`, `_cartao`, `_seta`, `_texto`, `_svg`, `PAPEIS`). Dois helpers novos, `_caber` e `_encaixar`,
cortam o texto para o cartão caber na largura que sobra. `figura._figura` junta `formatos.RENDER` aos tipos dela
(import dentro da função, como já faz com `cena`, porque `formatos` importa `figura`).

**Stack:** Python 3 stdlib, pytest.

Caminhos relativos à skill de trabalho `~/.claude/skills/sw-study-buddy/`.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Nenhuma figura nova passa de 400 de largura | `_confere` (Task 1, step 1), chamado com dados no máximo em cada task de tipo |
| Nenhum texto sai do cartão | `_confere` mede cada linha de cada cartão contra a borda dele |

A suposição de maior risco é a sequência com 4 atores caber legível em 560: ela é a Task 1, que termina numa foto.

---

### Task 1: Base do módulo e a sequência entre atores (o risco)

**Arquivos:**
- Criar: `scripts/formatos.py`
- Alterar: `scripts/figura.py:253-265` (`_figura` junta os tipos de `formatos`)
- Teste: `tests/test_formatos.py`

**Depende de:** nada

**Contrato que esta task publica:** `formatos.LARGURA = 560`; `formatos._caber(linha, fonte, livre, avisos) -> str`;
`formatos._encaixar(no, w, avisos) -> dict`; `formatos.RENDER: dict[str, callable]`; nos testes, `_fig(spec) ->
(svg, avisos)` e `_confere(svg)`.

- [x] **Step 1: escrever os testes que falham**

```python
# tests/test_formatos.py
import html
import json
import re

import pytest

import figura

COR_LITERAL = re.compile(r"#[0-9a-fA-F]{3,6}\b|rgb\(\d")
LONGO = "Autenticação do usuário com token"


def _fig(spec):
    marcador = f"<figure data-figura='{html.escape(json.dumps(spec, ensure_ascii=False), quote=True)}'></figure>"
    return figura.expandir(marcador)


def _confere(svg):
    """Até 560 de largura, sem cor literal, cartões sem sobrepor, texto dentro do cartão e da figura."""
    assert "fig-erro" not in svg, svg
    largura = float(re.search(r'viewBox="0 0 ([\d.]+)', svg).group(1))
    assert largura <= 560 and not COR_LITERAL.search(svg)
    rects = [tuple(map(float, r)) for r in re.findall(
        r'<g class="fig-no"[^>]*><rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"', svg)]
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            assert not (a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]), (a, b)
    for pedaco in svg.split('<g class="fig-no"')[1:]:
        x, w = map(float, re.search(r'<rect x="([\d.]+)" y="[\d.]+" width="([\d.]+)"', pedaco).groups())
        cartao = pedaco[:pedaco.index("</text></g>")]
        for fonte, spans in re.findall(r'font-size="(\d+)"[^>]*>(.*?)</text>', cartao + "</text>"):
            for tx, linha in re.findall(r'<tspan x="([\d.]+)"[^>]*>(.*?)</tspan>', spans):
                assert float(tx) + figura._medida(html.unescape(linha)) * int(fonte) <= x + w - 4, linha
    for ancora, fonte, spans in re.findall(r'text-anchor="(\w+)" fill="[^"]*" font-size="(\d+)"[^>]*>(.*?)</text>', svg):
        for tx, linha in re.findall(r'<tspan x="([\d.-]+)"[^>]*>(.*?)</tspan>', spans):
            medida = figura._medida(html.unescape(linha)) * int(fonte)
            inicio = float(tx) - {"start": 0, "middle": medida / 2, "end": medida}[ancora]
            assert inicio >= 0 and inicio + medida <= largura, linha


def _erro(spec):
    saida, avisos = _fig(spec)
    assert "fig-erro" in saida
    return avisos[0]


SEQUENCIA = {"tipo": "sequencia", "legenda": "Login",
             "atores": ["Navegador do usuário", {"rotulo": "Servidor de aplicação", "papel": "processo"},
                        "Cache Redis", {"rotulo": "Banco de dados", "papel": "dado"}],
             "mensagens": [{"de": 0, "para": 1, "rotulo": "POST /login com senha"},
                           {"de": 1, "para": 2, "rotulo": "busca sessão antiga"},
                           {"de": 2, "para": 1, "rotulo": "não achou", "volta": True},
                           {"de": 1, "para": 3, "rotulo": "SELECT usuário por email"},
                           {"de": 3, "para": 1, "rotulo": "linha do usuário", "volta": True},
                           {"de": 1, "para": 2, "rotulo": "grava sessão nova"},
                           {"de": 1, "para": 0, "rotulo": "200 com cookie de sessão", "volta": True},
                           {"de": 0, "para": 3, "rotulo": "atravessa tudo"}]}


def test_sequencia_com_4_atores_e_8_mensagens_cabe():
    # Act
    svg, avisos = _fig(SEQUENCIA)
    # Assert
    _confere(svg)
    assert svg.count('class="fig-seta"') == 8 and svg.count('stroke-dasharray="6 5"') == 3
    assert svg.count('class="fig-ator"') == 4 and ">1. POST" in svg
    assert any(a.startswith("texto longo cortado com …") for a in avisos)


@pytest.mark.parametrize("mudanca, motivo", [
    ({"atores": ["a", "b", "c", "d", "e"]}, "sequencia aceita de 2 a 4 atores"),
    ({"mensagens": [{"de": 0, "para": 7, "rotulo": "x"}]}, "mensagem 1: de e para são posições de 0 a 3 em atores"),
    ({"mensagens": [{"de": 1, "para": 1, "rotulo": "x"}]}, "mensagem 1: de e para são o mesmo ator"),
    ({"mensagens": ["x"]}, 'cada mensagem é um objeto com "de", "para" e "rotulo"'),
])
def test_sequencia_recusa_entrada_errada(mudanca, motivo):
    # Act / Assert
    assert _erro(dict(SEQUENCIA, **mudanca)) == motivo


def test_tipo_desconhecido_lista_os_tipos_novos():
    # Act / Assert
    assert "sequencia" in _erro({"tipo": "foguete"})
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_formatos.py`
Esperado: FALHAM os 6 com `fig-erro` de "tipo desconhecido: sequencia" (e o último porque a lista não traz `sequencia`).

- [x] **Step 3: escrever `scripts/formatos.py` com a sequência**

```python
#!/usr/bin/env python3
"""Formatos de figura além de fluxo, memória e camadas, todos na vertical e com até 560 de largura.

Usam as peças do figura.py: o cartão, a seta, o texto e as cores de papel. Texto que não cabe corta com … e avisa.
"""
import math

from figura import FONTE, FONTE_SUB, PAD, PAPEIS, _altura, _cartao, _limite, _medida, _miolo, _no, _seta, _svg, _texto

LARGURA = 560


def _caber(linha, fonte, livre, avisos):
    """A linha cortada com … até caber em `livre` px."""
    if _medida(linha) * fonte <= livre:
        return linha
    original = linha
    while linha and _medida(linha + "…") * fonte > livre:
        linha = linha[:-1]
    avisos.append(f"texto longo cortado com … em {original}: encurte o texto")
    return linha.rstrip() + "…"


def _encaixar(no, w, avisos):
    """O nó com rótulo e sub cortados para caberem num cartão de largura w."""
    livre = w - (62 if no["icone"] else 18) - 16
    sub = _caber(no["sub"], FONTE_SUB, livre, avisos) if no["sub"] else ""
    return dict(no, linhas=[_caber(l, FONTE, livre, avisos) for l in no["linhas"]], sub=sub)


def _sequencia(spec, avisos):
    atores, mensagens = spec["atores"], spec["mensagens"]
    _limite(atores, 2, 4, "sequencia aceita de 2 a 4 atores")
    _limite(mensagens, 1, 8, "sequencia aceita de 1 a 8 mensagens")
    nos = [_no(a, avisos) for a in atores]
    col = min((LARGURA - 2 * PAD) / len(nos), 200)
    xs = [PAD + col * i + col / 2 for i in range(len(nos))]
    topo, passo = PAD + 40, 46
    fim = topo + 48 + passo * (len(mensagens) - 1)
    corpo = []
    for x, no in zip(xs, nos):
        nome = _caber(no["rotulo"], 13, col - 28, avisos)
        corpo.append(f'<line class="fig-vida" x1="{x:g}" y1="{topo:g}" x2="{x:g}" y2="{fim:g}" stroke="var(--line)" '
                     f'stroke-width="2" stroke-dasharray="4 5"/>')
        corpo.append(f'<g class="fig-ator"><rect x="{x - col / 2 + 6:g}" y="{PAD}" width="{col - 12:g}" height="40" '
                     f'rx="12" fill="color-mix(in oklab,{no["cor"]},transparent 86%)" stroke="{no["cor"]}"/>'
                     + _texto(x, PAD + 25, [nome], 13, "var(--ink)", 800, ancora="middle") + "</g>")
    for i, m in enumerate(mensagens):
        if not isinstance(m, dict):
            raise ValueError('cada mensagem é um objeto com "de", "para" e "rotulo"')
        de, para = m["de"], m["para"]
        if not all(isinstance(v, int) and 0 <= v < len(nos) for v in (de, para)):
            raise ValueError(f"mensagem {i + 1}: de e para são posições de 0 a {len(nos) - 1} em atores")
        if de == para:
            raise ValueError(f"mensagem {i + 1}: de e para são o mesmo ator")
        y, lado = topo + 30 + passo * i, 1 if para > de else -1
        seta = _seta(f"M{xs[de] + 4 * lado:g} {y + 10:g}H{xs[para] - 6 * lado:g}",
                     "var(--muted)" if m.get("volta") else "var(--r-in)")
        corpo.append(seta.replace("<path ", '<path stroke-dasharray="6 5" ', 1) if m.get("volta") else seta)
        rotulo = _caber(f"{i + 1}. {m['rotulo']}", FONTE_SUB, abs(xs[para] - xs[de]) - 16, avisos)
        corpo.append(_texto((xs[de] + xs[para]) / 2, y, [rotulo], FONTE_SUB, "var(--ink)", 600, ancora="middle"))
    return _svg(col * len(nos) + 2 * PAD, fim + PAD, "".join(corpo), spec.get("legenda", ""))


RENDER = {"sequencia": _sequencia}
```

Em `scripts/figura.py`, dentro de `_figura`, troque:

```python
    tipo = spec.get("tipo")
    if not isinstance(tipo, str) or tipo not in RENDER:
        raise ValueError(f"tipo desconhecido: {tipo} (use {', '.join(RENDER)})")
```

por:

```python
    import formatos  # aqui dentro: formatos importa as peças daqui

    tipos = {**RENDER, **formatos.RENDER}
    tipo = spec.get("tipo")
    if not isinstance(tipo, str) or tipo not in tipos:
        raise ValueError(f"tipo desconhecido: {tipo} (use {', '.join(tipos)})")
```

e, na linha do `svg = RENDER[tipo](spec, avisos)…`, `RENDER[tipo]` por `tipos[tipo]`.

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_formatos.py tests/test_figura.py`
Esperado: PASSAM todos.

- [x] **Step 5: foto da sequência no celular (a suposição do spec)**

```bash
S=<scratchpad>/fig; T=$S/tema; cd ~/.claude/skills/sw-study-buddy/scripts
python3 - "$T" <<'EOF'
import html, json, sys
from pathlib import Path
sys.path.insert(0, "../tests")
from test_formatos import SEQUENCIA
m = f"<figure data-figura='{html.escape(json.dumps(SEQUENCIA, ensure_ascii=False), quote=True)}'></figure>"
Path(sys.argv[1], "topicos", "01.html").write_text("<h3>Sequência</h3>" + m, encoding="utf-8")
EOF
python3 -c "import build_study_page as b; b.build('$T')"
$(which google-chrome chromium | head -1) --headless=new --no-sandbox --hide-scrollbars --window-size=390,1300 \
  --screenshot=$S/seq.png file://$T/topico-1.html
```

Deu certo se: na foto, os 4 nomes e os 8 rótulos se leem sem encostar. Se a letra ficar ilegível, o plano muda: o
limite cai para 3 atores (registre em "Ajustes durante a execução").

---

### Task 2: Ciclo em pista

**Arquivos:**
- Alterar: `scripts/formatos.py` (acrescentar `_ciclo` e registrar)
- Teste: `tests/test_formatos.py`

**Depende de:** Task 1

- [x] **Step 1: escrever os testes que falham** (ao fim de `tests/test_formatos.py`)

```python
@pytest.mark.parametrize("n", [3, 4, 5, 6])
def test_ciclo_fecha_a_volta_e_cabe(n):
    # Arrange
    itens = [{"rotulo": f"{LONGO} {i}", "sub": "uma linha menor embaixo", "icone": "relogio"} for i in range(n)]
    # Act
    svg, _ = _fig({"tipo": "ciclo", "centro": "event loop do Node", "itens": itens})
    # Assert
    _confere(svg)
    assert svg.count('class="fig-seta"') == n and svg.count('class="fig-no"') == n


def test_ciclo_recusa_menos_de_3():
    # Act / Assert
    assert _erro({"tipo": "ciclo", "itens": ["a", "b"]}) == "ciclo aceita de 3 a 6 itens"
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_formatos.py -k ciclo`
Esperado: FALHAM os 5 com "tipo desconhecido: ciclo".

- [x] **Step 3: acrescentar o `_ciclo` antes do `RENDER` e registrar**

```python
def _ciclo(spec, avisos):
    _limite(spec["itens"], 3, 6, "ciclo aceita de 3 a 6 itens")
    nos = [_no(i, avisos) for i in spec["itens"]]
    centro = str(spec.get("centro") or "")
    vao_x = min(max(64, math.ceil(_medida(centro) * 13) + 24), 160) if centro else 64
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
            d = f"M{xa - 4:g} {ya + h / 2:g}H{xb + w + 4:g}" if xa > xb else f"M{xa + w + 4:g} {ya + h / 2:g}H{xb - 4:g}"
        else:  # com número ímpar, o último da esquerda sobe pelo vão vazio e vira para o primeiro
            d = f"M{xa + w / 2:g} {ya - 4:g}V{yb + h / 2:g}H{xb - 4:g}"
        corpo.append(_seta(d))
    corpo += [_cartao(x, yy, w, h, no, no["rotulo"] == spec.get("destaque")) for (x, yy), no in zip(pos, nos)]
    if centro:
        rotulo = _caber(centro, 13, vao_x - 16, avisos)
        meio = PAD + (k * (h + vao_y) - vao_y) / 2
        corpo.append(_texto(PAD + w + vao_x / 2, meio + 5, [rotulo], 13, "var(--muted)", 800, ancora="middle"))
    return _svg(2 * w + vao_x + 2 * PAD, y(k - 1) + h + PAD, "".join(corpo), spec.get("legenda", ""))
```

Registro: `RENDER = {"sequencia": _sequencia, "ciclo": _ciclo}`.

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_formatos.py`
Esperado: PASSAM todos.

---

### Task 3: Linha do tempo e pilha/fila

**Arquivos:**
- Alterar: `scripts/formatos.py` (acrescentar `_linha_do_tempo`, `_pilha` e registrar)
- Teste: `tests/test_formatos.py`

**Depende de:** Task 2

- [x] **Step 1: escrever os testes que falham**

```python
def test_linha_do_tempo_com_8_marcos_cabe_e_corta_a_data_longa():
    # Arrange
    itens = [{"quando": "Dezembro de 2026" if i == 0 else str(2009 + i), "rotulo": f"{LONGO} {i}",
              "sub": "o que mudou nesta versão do runtime", "icone": "servidor", "papel": "processo"} for i in range(8)]
    # Act
    svg, avisos = _fig({"tipo": "linha-do-tempo", "itens": itens})
    # Assert
    _confere(svg)
    assert svg.count('class="fig-quando"') == 8 and ">2010</tspan>" in svg and ">Dezembro de…</tspan>" in svg
    assert "texto longo cortado com … em Dezembro de 2026: encurte o texto" in avisos


def test_linha_do_tempo_exige_quando():
    # Act / Assert
    assert _erro({"tipo": "linha-do-tempo", "itens": ["a", "b"]}) == \
        'cada item da linha do tempo é um objeto com "quando" e "rotulo"'


@pytest.mark.parametrize("modo, marcas", [("pilha", (">push</tspan>", ">pop</tspan>")),
                                          ("fila", (">sai</tspan>", ">entra</tspan>"))])
def test_pilha_e_fila_com_7_itens_cabem_e_marcam_as_pontas(modo, marcas):
    # Arrange
    itens = [{"rotulo": f"{LONGO} {i}", "sub": "quadro da chamada", "icone": "fila"} for i in range(7)]
    # Act
    svg, _ = _fig({"tipo": "pilha", "modo": modo, "itens": itens})
    # Assert
    _confere(svg)
    assert all(m in svg for m in marcas) and svg.count('class="fig-no"') == 7


@pytest.mark.parametrize("spec, motivo", [
    ({"tipo": "pilha", "modo": "monte", "itens": ["a"]}, 'modo da pilha é "pilha" ou "fila"'),
    ({"tipo": "pilha", "itens": list("abcdefgh")}, "pilha aceita de 1 a 7 itens"),
])
def test_pilha_recusa_entrada_errada(spec, motivo):
    # Act / Assert
    assert _erro(spec) == motivo
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_formatos.py -k "linha or pilha"`
Esperado: FALHAM os 6 com "tipo desconhecido".

- [x] **Step 3: acrescentar os dois renderizadores e registrar**

```python
QUANDO_MAX = 10


def _linha_do_tempo(spec, avisos):
    itens = spec["itens"]
    _limite(itens, 2, 8, "linha-do-tempo aceita de 2 a 8 itens")
    if not all(isinstance(i, dict) and "quando" in i for i in itens):
        raise ValueError('cada item da linha do tempo é um objeto com "quando" e "rotulo"')
    quando = [_caber(str(i["quando"]), FONTE_SUB, QUANDO_MAX * 0.8 * FONTE_SUB, avisos) for i in itens]
    nos = [_no(i, avisos) for i in itens]
    larg_p = max(math.ceil(_medida(q) * FONTE_SUB) for q in quando) + 20
    trilho = PAD + larg_p + 14
    x = trilho + 16
    w = min(max(map(_miolo, nos)), LARGURA - PAD - x)
    nos = [_encaixar(n, w, avisos) for n in nos]
    h, vao = _altura(nos), 14
    ys = [PAD + i * (h + vao) for i in range(len(nos))]
    corpo = [f'<line x1="{trilho:g}" y1="{ys[0] + h / 2:g}" x2="{trilho:g}" y2="{ys[-1] + h / 2:g}" '
             f'stroke="var(--line)" stroke-width="2"/>']
    for q, no, y in zip(quando, nos, ys):
        meio = y + h / 2
        corpo.append(f'<g class="fig-quando"><rect x="{PAD}" y="{meio - 12:g}" width="{larg_p:g}" height="24" rx="12" '
                     f'fill="color-mix(in oklab,{no["cor"]},transparent 84%)"/>'
                     + _texto(PAD + 10, meio + 4, [q], FONTE_SUB, no["cor"], 800) + "</g>")
        corpo.append(f'<circle cx="{trilho:g}" cy="{meio:g}" r="6" fill="var(--surface)" stroke="{no["cor"]}" '
                     f'stroke-width="3"/>')
        corpo.append(_cartao(x, y, w, h, no, no["rotulo"] == spec.get("destaque")))
    return _svg(x + w + PAD, ys[-1] + h + PAD, "".join(corpo), spec.get("legenda", ""))


def _pilha(spec, avisos):
    modo = spec.get("modo", "pilha")
    if modo not in ("pilha", "fila"):
        raise ValueError('modo da pilha é "pilha" ou "fila"')
    _limite(spec["itens"], 1, 7, "pilha aceita de 1 a 7 itens")
    nos = [_no(i, avisos) for i in spec["itens"]]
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
        corpo = [f'<path class="fig-recipiente" d="M{x - 8:g} {topo - 6:g}V{fundo:g}M{x + w + 8:g} {topo - 6:g}V{fundo:g}" '
                 f'fill="none" stroke="var(--line)" stroke-width="2.5"/>',
                 _seta(f"M{meio:g} {topo - 10:g}V{PAD:g}"),
                 _texto(meio + 10, PAD + 16, ["sai"], 11, "var(--muted)", 700),
                 _seta(f"M{meio:g} {fundo + 40:g}V{fundo + 4:g}", "var(--r-in)"),
                 _texto(meio + 10, fundo + 30, ["entra"], 11, "var(--r-in)", 700)]
        altura = fundo + 44 + PAD
    corpo += [_cartao(x, y, w, h, no, no["rotulo"] == spec.get("destaque")) for y, no in zip(ys, nos)]
    return _svg(x + w + 10 + PAD, altura, "".join(corpo), spec.get("legenda", ""))
```

Registro: `RENDER = {"sequencia": _sequencia, "ciclo": _ciclo, "linha-do-tempo": _linha_do_tempo, "pilha": _pilha}`.

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_formatos.py`
Esperado: PASSAM todos.

---

### Task 4: Comparação e árvore

**Arquivos:**
- Alterar: `scripts/formatos.py` (acrescentar `_comparacao`, `_arvore` e registrar)
- Teste: `tests/test_formatos.py`

**Depende de:** Task 3

- [x] **Step 1: escrever os testes que falham**

```python
def _coluna(titulo, papel):
    return {"titulo": titulo, "papel": papel,
            "itens": [{"rotulo": f"{LONGO} {i}", "sub": "detalhe que explica", "icone": "codigo"} for i in range(6)]}


def test_comparacao_de_2_colunas_cheias_cabe():
    # Act
    svg, _ = _fig({"tipo": "comparacao", "colunas": [_coluna("Callback", "entrada"), _coluna("Async/await com try", "saida")]})
    # Assert
    _confere(svg)
    assert svg.count('class="fig-no"') == 12 and svg.count('class="fig-seta"') == 1


def test_antes_e_depois_tem_seta_entre_as_colunas():
    # Act
    svg, avisos = _fig({"tipo": "comparacao", "colunas": [{"titulo": "Antes", "papel": "entrada", "itens": ["callback"]},
                                                          {"titulo": "Depois", "papel": "saida", "itens": ["await"]}]})
    # Assert
    _confere(svg)
    assert avisos == [] and svg.count('class="fig-seta"') == 1 and ">ANTES</tspan>" in svg


@pytest.mark.parametrize("colunas, motivo", [
    ([_coluna("a", "")] * 3, "comparacao aceita 2 colunas (para 3 ou mais, use o bloco de comparação lado a lado)"),
    ([{"itens": ["x"]}, _coluna("b", "")], 'cada coluna é um objeto com "titulo" e "itens"'),
    ([{"titulo": "a", "itens": []}, _coluna("b", "")], "cada coluna da comparacao aceita de 1 a 6 itens"),
])
def test_comparacao_recusa_entrada_errada(colunas, motivo):
    # Act / Assert
    assert _erro({"tipo": "comparacao", "colunas": colunas}) == motivo


def _ramo(nome, filhos):
    return {"rotulo": f"{nome} {LONGO}", "sub": "pasta do projeto", "icone": "arquivo", "filhos": filhos}


ARVORE = _ramo("raiz", [_ramo("a", [_ramo("a1", [f"folha {LONGO} {i}" for i in range(3)]), "a2"]),
                       _ramo("b", ["b1", "b2", "b3"]), "c"])


def test_arvore_de_3_niveis_e_12_nos_cabe_com_galhos():
    # Act
    svg, _ = _fig({"tipo": "arvore", "raiz": ARVORE})
    # Assert
    _confere(svg)
    assert svg.count('class="fig-no"') == 12 and svg.count('class="fig-galho"') == 11


@pytest.mark.parametrize("raiz, motivo", [
    ({"rotulo": "r", "filhos": [{"rotulo": "1", "filhos": [{"rotulo": "2", "filhos": [{"rotulo": "3", "filhos": ["4"]}]}]}]},
     "arvore aceita até 3 níveis abaixo da raiz"),
    ({"rotulo": "r", "filhos": [str(i) for i in range(12)]}, "arvore aceita até 12 nós"),
    ({"rotulo": "r", "filhos": "x"}, '"filhos" precisa ser uma lista'),
])
def test_arvore_recusa_entrada_errada(raiz, motivo):
    # Act / Assert
    assert _erro({"tipo": "arvore", "raiz": raiz}) == motivo


def test_duas_figuras_novas_na_mesma_pagina_tem_ids_unicos():
    # Arrange
    um = f"<figure data-figura='{json.dumps(SEQUENCIA, ensure_ascii=False)}'></figure>"
    # Act
    saida, _ = figura.expandir(um + um)
    # Assert
    ids = re.findall(r' id="([^"]+)"', saida)
    assert len(ids) == len(set(ids)) == 6
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_formatos.py -k "comparacao or antes or arvore"`
Esperado: FALHAM os 8 com "tipo desconhecido".

- [x] **Step 3: acrescentar os dois renderizadores e registrar**

```python
def _comparacao(spec, avisos):
    colunas = spec["colunas"]
    _limite(colunas, 2, 2, "comparacao aceita 2 colunas (para 3 ou mais, use o bloco de comparação lado a lado)")
    if not all(isinstance(c, dict) and "titulo" in c for c in colunas):
        raise ValueError('cada coluna é um objeto com "titulo" e "itens"')
    for c in colunas:
        _limite(c["itens"], 1, 6, "cada coluna da comparacao aceita de 1 a 6 itens")
    n, vao = 2, 44  # o vão leva a seta de antes → depois
    grupos = [[_no(i, avisos, c.get("papel", "")) for i in c["itens"]] for c in colunas]
    w = min(max(120, max(_miolo(no) for g in grupos for no in g)), (LARGURA - 2 * PAD - vao * (n - 1)) / n)
    grupos = [[_encaixar(no, w, avisos) for no in g] for g in grupos]
    h, topo = _altura([no for g in grupos for no in g]), PAD + 30
    corpo = []
    for j, (c, g) in enumerate(zip(colunas, grupos)):
        x, cor = PAD + j * (w + vao), PAPEIS.get(c.get("papel"), "var(--accent)")
        corpo.append(_texto(x, PAD + 12, [_caber(str(c["titulo"]).upper(), FONTE_SUB, w, avisos)], FONTE_SUB, cor, 800)
                     + f'<rect x="{x:g}" y="{PAD + 20}" width="{w:g}" height="3" rx="1.5" fill="{cor}"/>')
        corpo += [_cartao(x, topo + i * (h + 10), w, h, no, no["rotulo"] == spec.get("destaque"))
                  for i, no in enumerate(g)]
    base = topo + max(map(len, grupos)) * (h + 10) - 10
    corpo.append(_seta(f"M{PAD + w + 8:g} {(topo + base) / 2:g}H{PAD + w + vao - 8:g}"))
    return _svg(2 * PAD + n * w + vao * (n - 1), base + PAD, "".join(corpo), spec.get("legenda", ""))


RECUO = 28


def _arvore(spec, avisos):
    nos = []  # (nó, nível, índice do pai), na ordem em que aparecem de cima para baixo

    def descer(item, nivel, pai):
        if nivel > 3:
            raise ValueError("arvore aceita até 3 níveis abaixo da raiz")
        filhos = item.get("filhos", []) if isinstance(item, dict) else []
        if not isinstance(filhos, list):
            raise ValueError('"filhos" precisa ser uma lista')
        nos.append((_no(item, avisos), nivel, pai))
        if len(nos) > 12:
            raise ValueError("arvore aceita até 12 nós")
        eu = len(nos) - 1
        for f in filhos:
            descer(f, nivel + 1, eu)

    descer(spec["raiz"], 0, None)
    h = _altura([no for no, _, _ in nos])
    ys = [PAD + i * (h + 8) for i in range(len(nos))]
    galhos, cartoes, direita = [], [], 0
    for i, (no, nivel, pai) in enumerate(nos):
        x = PAD + nivel * RECUO
        w = min(_miolo(no), LARGURA - PAD - x)
        if pai is not None:  # desce rente ao pai, à esquerda dos irmãos, e vira para o filho
            xp = PAD + nos[pai][1] * RECUO + 14
            galhos.append(f'<path class="fig-galho" d="M{xp:g} {ys[pai] + h:g}V{ys[i] + h / 2:g}H{x:g}" fill="none" '
                          f'stroke="var(--line)" stroke-width="2"/>')
        cartoes.append(_cartao(x, ys[i], w, h, _encaixar(no, w, avisos), no["rotulo"] == spec.get("destaque")))
        direita = max(direita, x + w)
    return _svg(direita + PAD, ys[-1] + h + PAD, "".join(galhos + cartoes), spec.get("legenda", ""))
```

Registro final: `RENDER = {"sequencia": _sequencia, "ciclo": _ciclo, "linha-do-tempo": _linha_do_tempo, "pilha": _pilha,
"comparacao": _comparacao, "arvore": _arvore}`.

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_formatos.py tests/test_figura.py`
Esperado: PASSAM todos.

---

### Task 5: Ensinar os formatos (SKILL.md e blocos.md)

**Arquivos:**
- Alterar: `SKILL.md:143-148` (parágrafo "Figura quando ajuda."), `references/blocos.md:156-186` (seção "Figura")
- Teste: `tests/test_skill_md.py:26-32`

**Depende de:** Task 4

- [x] **Step 1: escrever o teste que falha** — em `tests/test_skill_md.py`, troque a tupla do
  `test_blocos_tem_um_exemplo_valido_de_cada_tipo` e acrescente a checagem da SKILL:

```python
def test_blocos_tem_um_exemplo_valido_de_cada_tipo():
    # Act
    _, avisos = figura.expandir(BLOCOS)
    # Assert
    for tipo in ("fluxo", "memoria", "camadas", "sequencia", "ciclo", "linha-do-tempo", "pilha", "comparacao", "arvore"):
        assert f'"tipo":"{tipo}"' in BLOCOS, tipo
        assert f"`{tipo}`" in SKILL, tipo
    assert avisos == []
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_skill_md.py -k cada_tipo`
Esperado: FALHA em `sequencia`.

- [x] **Step 3: reescrever o começo do parágrafo da SKILL.md** (linhas 143-145, até `…'></figure>`.):

```markdown
   **Figura quando ajuda.** Escolha o tipo pela pergunta que o conceito responde: em que ordem (`fluxo`), quem
   conversa com quem (`sequencia`), o que se repete (`ciclo`), quando cada coisa veio (`linha-do-tempo`), o que
   entra e sai primeiro (`pilha`, com `modo` pilha ou fila), como um difere do outro ou o antes e o depois
   (`comparacao`), o que fica dentro do quê (`arvore` para hierarquia, `camadas` para empilhamento) e o que aponta
   para quê (`memoria`). Ponha a figura no fragmento em vez de mais um parágrafo:
   `<figure data-figura='{"tipo":"fluxo","legenda":"…","nos":[…]}'></figure>`.
```

- [x] **Step 4: trocar o título da seção no `references/blocos.md`** para `## Figura (fluxo, memória, camadas e
  os formatos novos)` e acrescentar, depois do exemplo de "Camadas", estes exemplos (cada um passa pela validação do
  teste):

````markdown
Sequência entre atores (2 a 3 atores, 1 a 8 mensagens; `de` e `para` são a posição do ator, a partir de 0;
`volta` desenha a resposta tracejada):
```html
<figure data-figura='{"tipo":"sequencia","legenda":"Login com sessão","atores":[{"rotulo":"Navegador","papel":"entrada"},{"rotulo":"API","papel":"processo"},{"rotulo":"Banco","papel":"dado"}],"mensagens":[{"de":0,"para":1,"rotulo":"POST /login"},{"de":1,"para":2,"rotulo":"busca usuário"},{"de":2,"para":1,"rotulo":"linha","volta":true},{"de":1,"para":0,"rotulo":"cookie","volta":true}]}'></figure>
```

Ciclo (3 a 6 itens no sentido horário; `centro` opcional, curto):
```html
<figure data-figura='{"tipo":"ciclo","legenda":"Fases do event loop","centro":"event loop","itens":[{"rotulo":"timers","icone":"relogio"},{"rotulo":"I/O","icone":"arquivo"},{"rotulo":"check","icone":"ok"},{"rotulo":"close","icone":"lixo"}]}'></figure>
```

Linha do tempo (2 a 8 marcos; `quando` até 10 caracteres):
```html
<figure data-figura='{"tipo":"linha-do-tempo","legenda":"Como o JavaScript ganhou async","itens":[{"quando":"2009","rotulo":"Callbacks","papel":"entrada"},{"quando":"2015","rotulo":"Promise","sub":"ES2015","papel":"processo"},{"quando":"2017","rotulo":"async/await","sub":"ES2017","papel":"saida"}]}'></figure>
```

Pilha ou fila (1 a 7 itens; o primeiro é o topo na pilha e a frente na fila):
```html
<figure data-figura='{"tipo":"pilha","modo":"pilha","legenda":"Pilha de chamadas","itens":[{"rotulo":"log()","icone":"codigo"},{"rotulo":"soma()","icone":"codigo"},{"rotulo":"main()","icone":"codigo"}]}'></figure>
```

Comparação (2 colunas, 1 a 6 itens cada, com a seta de antes → depois; para 3 ou mais, o bloco "Comparação lado-a-lado"):
```html
<figure data-figura='{"tipo":"comparacao","legenda":"Antes e depois do await","colunas":[{"titulo":"Antes","papel":"entrada","itens":["then encadeado","erro no catch"]},{"titulo":"Depois","papel":"saida","itens":["await em linha","try/catch comum"]}]}'></figure>
```

Árvore (até 3 níveis abaixo da raiz e 12 nós; `filhos` em qualquer item):
```html
<figure data-figura='{"tipo":"arvore","legenda":"Pastas do projeto","raiz":{"rotulo":"src/","icone":"arquivo","filhos":[{"rotulo":"app/","filhos":["main.py","rotas.py"]},{"rotulo":"tests/","filhos":["test_rotas.py"]}]}}'></figure>
```
````

- [x] **Step 5: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_skill_md.py`
Esperado: PASSAM todos.

---

### Task 6: Conferir vendo (todos os formatos no claro e no escuro)

**Arquivos:**
- Criar: `<scratchpad>/fig/tema/topicos/01.html` (descartável)
- Teste: nenhum novo

**Depende de:** Task 5

- [x] **Step 1: página com os exemplos do blocos.md e fotos**

```bash
S=<scratchpad>/fig; T=$S/tema; cd ~/.claude/skills/sw-study-buddy/scripts
python3 - "$T" <<'EOF'
import re, sys
from pathlib import Path
blocos = Path("../references/blocos.md").read_text(encoding="utf-8")
figs = re.findall(r"<figure data-figura='.*?'></figure>", blocos)
Path(sys.argv[1], "topicos", "01.html").write_text("".join(f"<h3>{i}</h3>{f}" for i, f in enumerate(figs)), encoding="utf-8")
EOF
python3 -c "import build_study_page as b; b.build('$T')"
C=$(which google-chrome chromium | head -1)
$C --headless=new --no-sandbox --hide-scrollbars --window-size=390,6000 --screenshot=$S/formatos-claro.png file://$T/topico-1.html
sed 's/<html lang="pt-BR">/<html lang="pt-BR" data-theme="dark">/' $T/topico-1.html > $T/escuro.html
$C --headless=new --no-sandbox --hide-scrollbars --window-size=390,6000 --screenshot=$S/formatos-escuro.png file://$T/escuro.html
```

Esperado: o build não imprime aviso; nas fotos, cada formato lê sem sobreposição e as setas ficam nos vãos. O que
sair torto corrige o renderizador (com teste) e entra em "Ajustes durante a execução".

- [x] **Step 2: testes da área**

Rode: `python3 -m pytest -q tests/test_formatos.py tests/test_figura.py tests/test_skill_md.py tests/test_build.py tests/test_ficha.py`
Esperado: PASSAM todos.

## Ajustes durante a execução
- **2026-12-18** — base da revisão final: snapshot da skill em `<scratchpad>/sb-base`.
- **2026-12-19** — Task 1: a foto derrubou a suposição (sequência em 560 → letra de ~6 px no celular). Com o dono: `LARGURA = 400`, sequência até 3 atores com rótulo na linha inteira, comparação só com 2 colunas, `_encaixar` tira o ícone quando sobram menos de 110 px de texto; Tasks 4 e 5 ajustadas. Helper `_erro` dos testes pega o último aviso (os de corte vêm antes do erro). Foto nova: legível.
- **2026-12-19** — Tasks 2 a 4 como no plano. Task 5: o exemplo de comparação cortava "then encadeado" porque `_encaixar` só cortava a linha; agora `_quebrar` refaz as 2 linhas pela largura do cartão antes de cortar (teste novo), e a árvore encaixa os nós antes de calcular a altura. Task 6: fotos claro/escuro dos 6 formatos conferidas.
- **2026-12-19** — code review (9 achados, todos corrigidos com teste): ícone só sai quando, com ele, o texto seria cortado (e avisa); os formatos novos montam o nó com `_no(..., cortar=False)` e só `_encaixar` corta e avisa, uma vez por item e citando o texto inteiro; campos simples (`rotulo` da mensagem, `centro`, `quando`, `titulo` e `papel` da coluna) e itens `None`/bool recusados com o nome do campo; listas exigidas onde o formato é lista; `de`/`para` só `int` de verdade; vão do `centro` até 104 (~10 caracteres); ator avisa que `sub` e ícone não aparecem; `_confere` mede também o nome do ator e a pílula de data. Suíte 168 verdes; fotos refeitas.
