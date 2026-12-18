# Plano de implementação — figuras ilustrativas na sw-study-buddy

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** o marcador `<figure data-figura='{…}'>` no fragmento vira um SVG de fluxo, memória ou camadas no build.

**Arquitetura:** `scripts/figura.py` (stdlib) expõe `expandir(html) -> (html, avisos)`; `build_study_page.py` e
`build_ficha.py` chamam antes de montar a página. CSS `.fig` no `theme.py`; regra de quando usar no SKILL.md e
exemplos no `blocos.md`.

**Stack:** Python 3 stdlib, pytest (`tests/`, `conftest.py` põe `scripts/` no path). Trabalho em
`~/.claude/skills/sw-study-buddy` (abaixo, `SB`); publica com `make sync SKILL=sw-study-buddy BUMP=minor`.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| `figura.py` só importa stdlib | Task 2, step 5 (`grep import`) |
| Página sem marcador sai idêntica | Task 5, teste `test_sem_marcador_nada_muda` |
| Nenhuma cor literal no SVG | Task 2, teste `test_fluxo_sem_cor_literal` e Tasks 3-4 com o mesmo assert |

Suposição mais arriscada: a largura por contagem de caracteres. Ela vira a Task 1 (spike).

---

### Task 1: Spike — largura real do caractere na fonte do tema

**Arquivos:**
- Criar: `<scratchpad>/spike-largura.html` (descartável, fora do repo)

**Depende de:** nada

Produto: o valor de `CHAR_W` (largura média de um caractere em `em`, peso 700). Deu certo se a maior razão
medida entre os rótulos de teste for ≤ 0,66; aí `CHAR_W = maior razão + 0,02`. Se der mais, `CHAR_W` sobe e a
quebra passa a 14 caracteres por linha (Task 2, `MAX_CHARS`).

- [x] **Step 1: escrever a página de medida**

```html
<!doctype html><html><head>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@600;700&display=block" rel="stylesheet">
</head><body><svg id="s" width="900" height="400"></svg><script>
document.fonts.ready.then(() => {
  const rotulos = ["Request", "Middleware", "Controller", "Resposta", "WWWWWWWWWW", "Banco de dados",
                   "Autenticação JWT", "obj1", "{nome: 'Ana'}", "Service Layer"];
  const s = document.getElementById("s"), r = [];
  for (const t of rotulos) {
    const e = document.createElementNS("http://www.w3.org/2000/svg", "text");
    e.setAttribute("font-family", "Plus Jakarta Sans"); e.setAttribute("font-size", "15");
    e.setAttribute("font-weight", "700"); e.textContent = t; s.appendChild(e);
    r.push(t + "=" + (e.getComputedTextLength() / t.length / 15).toFixed(3));
  }
  document.body.setAttribute("data-r", r.join(" | "));
});
</script></body></html>
```

- [x] **Step 2: medir no Chrome headless (sem janela)**

Rode: `google-chrome --headless=new --virtual-time-budget=8000 --dump-dom file://<scratchpad>/spike-largura.html | grep -o 'data-r="[^"]*"'`
Esperado: uma razão por rótulo; anote a maior (o `WWWW…` é o pior caso, não entra na média) em "Ajustes
durante a execução" e use-a para o `CHAR_W` da Task 2.

### Task 2: `figura.py` com o tipo fluxo e o `expandir`

**Arquivos:**
- Criar: `SB/scripts/figura.py`
- Teste: `SB/tests/test_figura.py`

**Depende de:** Task 1

**Contrato que esta task publica:** `expandir(texto: str) -> tuple[str, list[str]]`; `RENDER: dict[str, callable]`
(tipo → função `spec -> svg`); helpers `_caixa`, `_seta`, `_linhas`, `_largura`, `_svg`.

- [x] **Step 1: escrever os testes que falham**

```python
# tests/test_figura.py
import re

import figura

FLUXO = """<p>antes</p><figure data-figura='{"tipo":"fluxo","legenda":"Request até a resposta",
"nos":["Request","Middleware","Controller","Resposta"],"destaque":"Middleware"}'></figure><p>depois</p>"""


def _caixas(svg):
    return re.findall(r'<rect x="([\d.]+)" y="[\d.]+" width="([\d.]+)" height="[\d.]+" rx="12" fill="([^"]+)"', svg)


def test_fluxo_vira_figura_com_rotulos_legenda_e_setas():
    # Act
    saida, avisos = figura.expandir(FLUXO)
    # Assert
    assert avisos == []
    assert saida.startswith("<p>antes</p><figure class=\"fig\"><svg") and saida.endswith("<p>depois</p>")
    for r in ("Request", "Middleware", "Controller", "Resposta"):
        assert f">{r}</tspan>" in saida
    assert "<figcaption>Request até a resposta</figcaption>" in saida
    assert saida.count("<polygon") == 3


def test_destaque_muda_so_o_no_destacado():
    # Act
    saida, _ = figura.expandir(FLUXO)
    # Assert
    fills = [f for _, _, f in _caixas(saida)]
    assert fills == ["var(--tint)", "var(--accent-wash)", "var(--tint)", "var(--tint)"]


def test_rotulo_longo_quebra_em_duas_linhas_e_cabe_na_caixa():
    # Arrange
    texto = ("<figure data-figura='{\"tipo\":\"fluxo\",\"nos\":[\"Autenticação com token JWT\",\"OK\"]}'></figure>")
    # Act
    saida, _ = figura.expandir(texto)
    # Assert
    assert ">Autenticação com</tspan>" in saida and ">token JWT</tspan>" in saida
    _, largura, _ = _caixas(saida)[0]
    assert float(largura) >= len("Autenticação com") * figura.CHAR_W * figura.FONTE + 2 * figura.PAD


def test_caixas_nao_se_sobrepoem():
    # Act
    saida, _ = figura.expandir(FLUXO)
    # Assert
    caixas = [(float(x), float(w)) for x, w, _ in _caixas(saida)]
    for (x1, w1), (x2, _) in zip(caixas, caixas[1:]):
        assert x1 + w1 < x2


def test_fluxo_sem_cor_literal():
    # Act
    saida, _ = figura.expandir(FLUXO)
    # Assert
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b|rgb\(", saida)


def test_apostrofo_escapado_no_rotulo_funciona():
    # Arrange
    texto = "<figure data-figura='{\"tipo\":\"fluxo\",\"nos\":[\"it&#39;s\",\"ok\"]}'></figure>"
    # Act
    saida, avisos = figura.expandir(texto)
    # Assert
    assert avisos == [] and ">it&#x27;s</tspan>" in saida


def test_marcador_invalido_vira_aviso_na_pagina_e_na_lista():
    # Arrange
    casos = {
        "<figure data-figura='{quebrado'></figure>": "JSON inválido",
        "<figure data-figura='{\"tipo\":\"pizza\"}'></figure>": "tipo desconhecido: pizza",
        "<figure data-figura='{\"tipo\":\"fluxo\"}'></figure>": "falta o campo 'nos'",
        "<figure data-figura='{\"tipo\":\"fluxo\",\"nos\":[\"a\",\"b\",\"c\",\"d\",\"e\",\"f\",\"g\"]}'></figure>": "fluxo aceita de 2 a 6 nós",
    }
    for marcador, motivo in casos.items():
        # Act
        saida, avisos = figura.expandir(marcador)
        # Assert
        assert saida.startswith('<div class="fig-erro">figura inválida: ') and motivo in saida, motivo
        assert len(avisos) == 1 and motivo in avisos[0]


def test_texto_sem_marcador_volta_igual():
    # Arrange
    texto = "<h3>Dono</h3><figure><img src='x.png'></figure>"
    # Act / Assert
    assert figura.expandir(texto) == (texto, [])
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-study-buddy && python3 -m pytest -q tests/test_figura.py`
Esperado: FALHA com `ModuleNotFoundError: No module named 'figura'`

- [x] **Step 3: escrever o mínimo que faz passar**

```python
#!/usr/bin/env python3
"""Troca o marcador <figure data-figura='{json}'></figure> do fragmento pelo SVG da figura.

Tipos: fluxo (caixas em linha com setas), memoria (variáveis apontando para valores) e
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
    x, corpo, anterior = PAD, [], None
    for linhas, destaque in caixas:
        w = _largura(linhas)
        if anterior is not None:
            corpo.append(_seta(anterior + 4, PAD + h / 2, x - 4, PAD + h / 2))
        corpo.append(_caixa(x, PAD, w, h, linhas, destaque))
        anterior, x = x + w, x + w + VAO
    return _svg(x - VAO + PAD, h + 2 * PAD, "".join(corpo), spec.get("legenda", ""))


RENDER = {"fluxo": _fluxo}


def _figura(bruto):
    try:
        spec = json.loads(html.unescape(bruto))
    except ValueError:
        raise ValueError("JSON inválido no data-figura")
    if spec.get("tipo") not in RENDER:
        raise ValueError(f"tipo desconhecido: {spec.get('tipo')} (use {', '.join(RENDER)})")
    try:
        svg = RENDER[spec["tipo"]](spec)
    except KeyError as e:
        raise ValueError(f"falta o campo '{e.args[0]}'")
    legenda = spec.get("legenda")
    cap = f"<figcaption>{html.escape(legenda)}</figcaption>" if legenda else ""
    return f'<figure class="fig">{svg}{cap}</figure>'


def expandir(texto):
    avisos = []

    def troca(m):
        try:
            return _figura(m.group(1))
        except ValueError as e:
            avisos.append(str(e))
            return f'<div class="fig-erro">figura inválida: {html.escape(str(e))}</div>'

    return MARCADOR.sub(troca, texto), avisos
```

Ajuste `CHAR_W` ao valor medido na Task 1.

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-study-buddy && python3 -m pytest -q tests/test_figura.py`
Esperado: `8 passed`

- [x] **Step 5: conferir que só usa stdlib**

Rode: `grep -n "^import\|^from" ~/.claude/skills/sw-study-buddy/scripts/figura.py`
Esperado: só `html`, `json`, `math`, `re`.

### Task 3: tipo memória

**Arquivos:**
- Alterar: `SB/scripts/figura.py` (nova função `_memoria` e entrada no `RENDER`)
- Teste: `SB/tests/test_figura.py`

**Depende de:** Task 2

- [x] **Step 1: escrever os testes que falham**

```python
MEMORIA = ("<figure data-figura='{\"tipo\":\"memoria\",\"legenda\":\"a e b apontam pro mesmo objeto\","
           "\"variaveis\":{\"a\":\"obj1\",\"b\":\"obj1\",\"c\":\"obj2\"},"
           "\"valores\":{\"obj1\":\"{nome: &#39;Ana&#39;}\",\"obj2\":\"42\"}}'></figure>")


def test_memoria_liga_cada_variavel_ao_seu_valor():
    # Act
    saida, avisos = figura.expandir(MEMORIA)
    # Assert
    assert avisos == []
    for r in (">a</tspan>", ">b</tspan>", ">c</tspan>", ">42</tspan>", ">{nome: &#x27;Ana&#x27;}</tspan>"):
        assert r in saida
    assert saida.count("<polygon") == 3
    assert "<figcaption>a e b apontam pro mesmo objeto</figcaption>" in saida
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b|rgb\(", saida)


def test_memoria_com_variavel_apontando_para_valor_que_nao_existe_avisa():
    # Arrange
    texto = "<figure data-figura='{\"tipo\":\"memoria\",\"variaveis\":{\"a\":\"x\"},\"valores\":{\"y\":\"1\"}}'></figure>"
    # Act
    saida, avisos = figura.expandir(texto)
    # Assert
    assert "a aponta para x, que não está em valores" in avisos[0] and "fig-erro" in saida
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-study-buddy && python3 -m pytest -q tests/test_figura.py -k memoria`
Esperado: FALHA com `tipo desconhecido: memoria`

- [x] **Step 3: escrever o mínimo que faz passar**

Em `figura.py`, antes de `RENDER`:

```python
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
```

e troque `RENDER = {"fluxo": _fluxo}` por `RENDER = {"fluxo": _fluxo, "memoria": _memoria}`.

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-study-buddy && python3 -m pytest -q tests/test_figura.py`
Esperado: `10 passed`

### Task 4: tipo camadas

**Arquivos:**
- Alterar: `SB/scripts/figura.py` (nova função `_camadas` e entrada no `RENDER`)
- Teste: `SB/tests/test_figura.py`

**Depende de:** Task 3

- [x] **Step 1: escrever os testes que falham**

```python
CAMADAS = ("<figure data-figura='{\"tipo\":\"camadas\",\"legenda\":\"Camadas da API\","
           "\"camadas\":[\"Rota\",\"Controller\",\"Service\",\"Model\",\"Banco\"],\"destaque\":\"Service\"}'></figure>")


def test_camadas_empilha_de_cima_para_baixo_com_a_mesma_largura():
    # Act
    saida, avisos = figura.expandir(CAMADAS)
    # Assert
    assert avisos == []
    ys = [float(y) for y in re.findall(r'<rect x="[\d.]+" y="([\d.]+)"', saida)]
    assert ys == sorted(ys) and len(ys) == 5
    assert len({w for _, w, _ in _caixas(saida)}) == 1
    assert [f for _, _, f in _caixas(saida)].index("var(--accent-wash)") == 2
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b|rgb\(", saida)


def test_camadas_com_uma_so_avisa():
    # Act
    _, avisos = figura.expandir("<figure data-figura='{\"tipo\":\"camadas\",\"camadas\":[\"so\"]}'></figure>")
    # Assert
    assert avisos == ["camadas aceita de 2 a 7 faixas"]
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-study-buddy && python3 -m pytest -q tests/test_figura.py -k camadas`
Esperado: FALHA com `tipo desconhecido: camadas`

- [x] **Step 3: escrever o mínimo que faz passar**

```python
def _camadas(spec):
    faixas = spec["camadas"]
    _limite(faixas, 2, 7, "camadas aceita de 2 a 7 faixas")
    linhas = [_linhas(f) for f in faixas]
    w = max(360, max(map(_largura, linhas)))
    h = 52 + (20 if any(len(l) > 1 for l in linhas) else 0)
    corpo = "".join(_caixa(PAD, PAD + i * (h + 10), w, h, l, f == spec.get("destaque"))
                    for i, (f, l) in enumerate(zip(faixas, linhas)))
    return _svg(w + 2 * PAD, len(faixas) * (h + 10) - 10 + 2 * PAD, corpo, spec.get("legenda", ""))
```

e `RENDER = {"fluxo": _fluxo, "memoria": _memoria, "camadas": _camadas}`.

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-study-buddy && python3 -m pytest -q tests/test_figura.py`
Esperado: `12 passed`

### Task 5: builds expandem o marcador

**Arquivos:**
- Alterar: `SB/scripts/build_study_page.py:126-137` (loop dos tópicos)
- Alterar: `SB/scripts/build_ficha.py:167-170` (início de `build`)
- Teste: `SB/tests/test_build.py`, `SB/tests/test_ficha.py`

**Depende de:** Task 2

- [x] **Step 1: escrever os testes que falham**

Em `tests/test_build.py`:

```python
FIG = "<figure data-figura='{\"tipo\":\"fluxo\",\"nos\":[\"A\",\"B\"]}'></figure>"


def test_topico_com_marcador_sai_com_a_figura(tema):
    # Arrange
    (tema / "topicos").mkdir()
    (tema / "topicos" / "01.html").write_text(f"<p>x</p>{FIG}", encoding="utf-8")
    # Act
    build_study_page.build(str(tema))
    # Assert
    p = (tema / "topico-1.html").read_text(encoding="utf-8")
    assert '<figure class="fig"><svg' in p and "data-figura" not in p


def test_sem_marcador_nada_muda(tema):
    # Arrange
    _dois_topicos(tema)
    # Act
    build_study_page.build(str(tema))
    # Assert
    assert "<h3>Dono</h3><p>texto</p>" in (tema / "topico-1.html").read_text(encoding="utf-8")
```

Em `tests/test_ficha.py`:

```python
def test_ficha_com_marcador_sai_com_a_figura_e_aviso_no_stderr(tmp_path, capsys):
    # Arrange
    frag = "<h3>A</h3><figure data-figura='{\"tipo\":\"fluxo\",\"nos\":[\"A\",\"B\"]}'></figure>" \
           "<figure data-figura='{\"tipo\":\"pizza\"}'></figure>"
    # Act
    build_ficha.build("explicar", "Fluxo", frag, str(tmp_path), "", "#2f6bf0")
    # Assert
    p = _ler(tmp_path, "explicacoes", "fluxo.html")
    assert '<figure class="fig"><svg' in p and "figura inválida: tipo desconhecido: pizza" in p
    assert "figura: tipo desconhecido: pizza" in capsys.readouterr().err
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-study-buddy && python3 -m pytest -q tests/test_build.py tests/test_ficha.py -k "marcador"`
Esperado: FALHA nos dois testes de marcador (`data-figura` ainda na página); `test_sem_marcador_nada_muda` já passa.

- [x] **Step 3: ligar o `expandir` nos dois builds**

Em `build_study_page.py`, junto de `import theme  # noqa: E402`: `import figura  # noqa: E402` (`sys` já é importado).
No loop, troque `frag = frags[s]` por:

```python
        frag, avisos = figura.expandir(frags[s])
        for a in avisos:
            print(f"figura: {a} (tópico {s:02d})", file=sys.stderr)
        rt = painel.tempo_leitura(frags[s])
```

e apague a linha `rt = painel.tempo_leitura(frag)` logo abaixo (o tempo de leitura conta o fonte, não o SVG).

Em `build_ficha.py`, `import figura  # noqa: E402` junto de `import theme` e, como primeira linha de `build`:

```python
    content, avisos = figura.expandir(content)
    for a in avisos:
        print(f"figura: {a}", file=sys.stderr)
```

- [x] **Step 4: rodar os testes da área**

Rode: `cd ~/.claude/skills/sw-study-buddy && python3 -m pytest -q tests/test_build.py tests/test_ficha.py tests/test_regerar.py tests/test_figura.py`
Esperado: tudo passa.

### Task 6: CSS da figura

**Arquivos:**
- Alterar: `SB/scripts/theme.py:167-168` (depois do `.map`)
- Teste: `SB/tests/test_figura.py`

**Depende de:** nada

- [x] **Step 1: escrever o teste que falha**

```python
import theme


def test_tema_tem_estilo_da_figura_e_do_aviso():
    # Assert
    assert ".fig{" in theme.BLOCKS and ".fig figcaption{" in theme.BLOCKS and ".fig-erro{" in theme.BLOCKS
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-study-buddy && python3 -m pytest -q tests/test_figura.py -k tema`
Esperado: FALHA no assert (o CSS dos blocos mora na constante `BLOCKS`).

- [x] **Step 3: acrescentar o CSS depois da linha `.map svg{…}`**

```css
  .fig{margin:24px 0;padding:20px;border:1px solid var(--line);border-radius:20px;background:var(--surface);overflow-x:auto;}
  .fig svg{display:block;margin:0 auto;max-width:100%;height:auto;}
  .fig figcaption{margin-top:12px;text-align:center;font:600 14px/1.4 var(--display);color:var(--ink-soft);}
  .fig-erro{margin:24px 0;padding:14px 18px;border:1px dashed var(--line);border-radius:14px;color:var(--ink-soft);font:500 14px/1.4 var(--display);}
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-study-buddy && python3 -m pytest -q tests/test_figura.py`
Esperado: `13 passed`

### Task 7: regra no SKILL.md, exemplos no blocos.md e CHANGELOG

**Arquivos:**
- Alterar: `SB/SKILL.md:141` (passo 4 do Aprender) e `SB/SKILL.md:244-249` (passo 2 do Explicar)
- Alterar: `SB/references/blocos.md` (seção nova antes de "## Blocos dos modos de retenção")
- Alterar: `CHANGELOG.md` (repo, em "## [Não publicado]" → "### Alterado")
- Teste: `SB/tests/test_skill_md.py` (novo)

**Depende de:** Task 4

- [x] **Step 1: escrever o teste que falha**

```python
"""O que a SKILL.md e o blocos.md prometem sobre figuras."""
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SKILL = " ".join((RAIZ / "SKILL.md").read_text(encoding="utf-8").split())
BLOCOS = (RAIZ / "references" / "blocos.md").read_text(encoding="utf-8")


def test_skill_diz_quando_usar_figura_e_o_limite():
    for trecho in ("**Figura quando ajuda**", "no máximo 2 por página", "nunca como enfeite"):
        assert trecho in SKILL


def test_blocos_tem_um_exemplo_valido_de_cada_tipo():
    import figura
    for tipo in ("fluxo", "memoria", "camadas"):
        assert f'"tipo":"{tipo}"' in BLOCOS
    _, avisos = figura.expandir(BLOCOS)
    assert avisos == []
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-study-buddy && python3 -m pytest -q tests/test_skill_md.py`
Esperado: FALHA (trecho ausente)

- [x] **Step 3: escrever a regra no SKILL.md**

Depois do passo 4 do Aprender (linha 141), um parágrafo novo:

```markdown
**Figura quando ajuda.** Se explicar o conceito pede "primeiro… depois…" (fluxo), "aponta para…"
(memória) ou "fica dentro de…" (camadas), ponha uma figura no fragmento em vez de mais um parágrafo:
`<figure data-figura='{"tipo":"fluxo","legenda":"…","nos":[…]}'></figure>`. O build troca pelo SVG com as
cores do tema. No máximo 2 por página, e nunca como enfeite: definição simples ou repetição do código não
ganham figura. Os três tipos e os campos estão em `references/blocos.md` ("Figura"). O build avisa no
terminal se a figura for inválida: corrija e rode de novo.
```

No passo 2 do Explicar, ao fim da frase dos blocos: `…(conceito-chave, codeblock, comparação, callout e, quando ajuda, figura — ver "Figura quando ajuda").`

- [x] **Step 4: escrever a seção no blocos.md**

````markdown
## Figura (fluxo, memória, camadas)

Marcador no fragmento; o build troca pelo SVG. JSON em aspas simples no atributo (apóstrofo no texto vira `&#39;`).
Rótulos curtos (até ~18 caracteres por linha; mais que isso quebra em 2). `legenda` é opcional e vira o
`<figcaption>`; `destaque` pinta um nó com a cor do tema.

Fluxo (2 a 6 nós, em ordem):
```html
<figure data-figura='{"tipo":"fluxo","legenda":"Request até a resposta","nos":["Request","Middleware","Controller","Resposta"],"destaque":"Middleware"}'></figure>
```

Memória (1 a 6 variáveis apontando para 1 a 6 valores; duas no mesmo valor mostram o compartilhamento):
```html
<figure data-figura='{"tipo":"memoria","legenda":"a e b apontam pro mesmo objeto","variaveis":{"a":"obj1","b":"obj1"},"valores":{"obj1":"{nome: &#39;Ana&#39;}"}}'></figure>
```

Camadas (2 a 7, de cima para baixo):
```html
<figure data-figura='{"tipo":"camadas","legenda":"Camadas da API","camadas":["Rota","Controller","Service","Model","Banco"],"destaque":"Service"}'></figure>
```
````

- [x] **Step 5: CHANGELOG**

Em `CHANGELOG.md`, primeira linha de "### Alterado" sob "## [Não publicado]":

```markdown
- sw-study-buddy 0.5.0: figuras nos tópicos e nas fichas. Um marcador `<figure data-figura='{…}'>` no fragmento vira SVG no build (`scripts/figura.py`), em três tipos: fluxo, memória e camadas, com as cores do tema no claro e no escuro. A skill só põe figura quando o conceito tem ordem, referência ou estrutura, no máximo 2 por página.
```

- [x] **Step 6: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-study-buddy && python3 -m pytest -q tests/test_skill_md.py`
Esperado: `2 passed`

### Task 8: prova visual no Chrome headless

**Arquivos:**
- Criar: `<scratchpad>/fig-tema/` (tema de teste descartável, fora do repo)

**Depende de:** Tasks 5, 6, 7

- [x] **Step 1: montar um tema com os três tipos e rótulos de 4 a 40 caracteres**

```bash
T=<scratchpad>/fig-tema; mkdir -p $T/topicos
cat > $T/meta.json <<'EOF'
{"title":"Teste de figuras","level":"Iniciante","accent":"#2f6bf0",
 "modules":[{"n":1,"title":"Base","topics":[{"title":"Figuras","status":"current"}]}]}
EOF
cat > $T/topicos/01.html <<'EOF'
<h3>Fluxo</h3>
<figure data-figura='{"tipo":"fluxo","legenda":"Request até a resposta","nos":["Req","Middleware de autenticação com token","Controller","Resposta HTTP 200"],"destaque":"Controller"}'></figure>
<h3>Memória</h3>
<figure data-figura='{"tipo":"memoria","legenda":"a e b no mesmo objeto","variaveis":{"a":"o1","b":"o1","contador":"o2"},"valores":{"o1":"{nome: &#39;Ana&#39;, idade: 30}","o2":"42"}}'></figure>
<h3>Camadas</h3>
<figure data-figura='{"tipo":"camadas","camadas":["Rota","Controller","Service de pedidos e pagamentos","Model","Banco"],"destaque":"Model"}'></figure>
EOF
python3 ~/.claude/skills/sw-study-buddy/scripts/build_study_page.py --dir $T
```

- [x] **Step 2: fotografar claro, escuro e mobile sem janela**

```bash
T=<scratchpad>/fig-tema
google-chrome --headless=new --virtual-time-budget=6000 --window-size=1280,1800 --screenshot=$T/claro.png file://$T/topico-1.html
sed 's/<html/<html data-theme="dark"/' $T/topico-1.html > $T/escuro.html
google-chrome --headless=new --virtual-time-budget=6000 --window-size=1280,1800 --screenshot=$T/escuro.png file://$T/escuro.html
google-chrome --headless=new --virtual-time-budget=6000 --window-size=390,1800 --screenshot=$T/mobile.png file://$T/topico-1.html
```

Abra as 3 fotos (Read) e confira: nenhum texto saindo da caixa, setas ligando as caixas certas, contraste ok no
escuro, figura legível no mobile. Achou texto vazando: suba `CHAR_W` em 0,02 e repita. Registre o resultado em
"Ajustes durante a execução". Apague a pasta ao terminar.

- [x] **Step 3: validar a suposição "só quando ajuda"**

Despache um subagente (`Agent`, general-purpose) com o SKILL.md atualizado e dois pedidos de tópico: "explique o
ciclo de uma request num middleware PHP" e "explique o que é uma constante em Go". Deu certo se ele põe figura só
no primeiro. Se puser no segundo, endureça a frase "nunca como enfeite" com um exemplo de não-uso.

---

## Ajustes durante a execução
- **2026-12-18** — Base da revisão final: 389c8c4f3313bddef964411fea5f9263d2d82ff0 (repo); cópia da skill antes da execução em scratchpad/sb-base (diff com `diff -ru`).
- **2026-12-18** — Task 1 (spike): razão largura/caractere 0,45-0,52 em rótulos comuns, 0,67 em maiúsculas; o headless não carregou a Plus Jakarta (mediu na fonte reserva). Mantido CHAR_W = 0.62; a Task 8 confere com foto.
- **2026-12-18** — Task 2: o teste de marcador inválido comparava o motivo sem escapar (o HTML escapa a aspa); passou a usar `html.escape(motivo)`.
- **2026-12-18** — Task 8: na foto de 390px, o fluxo de 4 caixas (~900px) encolhia até o texto ficar ilegível. Decisão do dono: fluxo que passa de `LARGURA_MAX = 560` empilha na vertical. Teste `test_fluxo_largo_empilha_na_vertical_para_caber_no_celular`; o de sobreposição passou a usar um fluxo curto. Fotos claro/escuro/mobile conferidas depois do ajuste.
- **2026-12-18** — Task 8, step 3: subagente com a regra pôs 1 figura (fluxo) no tópico de middleware e nenhuma no de constante em Go, citando "nunca como enfeite". Suposição validada.
- **2026-12-18** — Juiz: docstring do fluxo, teste byte a byte (build com e sem `expandir`) e AAA no test_skill_md. Code review: JSON com tipo errado e marcador fora do formato viram aviso (2 testes novos); texto da restrição ajustado no spec. Suíte final: 79 verdes.
