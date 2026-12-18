# Plano de implementação — sw-study-buddy figuras com visual novo

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** os 3 tipos de figura (fluxo, memória, camadas) saem no estilo A, com ícone, número, cor por papel, nota e
selo de referências, e a regra passa a ser uma figura por seção.

**Arquitetura:** tudo em `scripts/figura.py`: `_no` normaliza texto ou objeto, `_cartao` desenha o cartão do estilo A,
cada renderizador recebe a lista de avisos. Quatro tokens de papel no `theme.py`. O build não muda.

**Stack:** Python 3 stdlib, pytest; Chrome headless só para conferir (spike e foto final).

Caminhos relativos à skill de trabalho `~/.claude/skills/sw-study-buddy/`.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Nenhum texto passa do `viewBox` | Task 1 (medida real da fonte) e Task 3, step 1 (`test_nota_longa_quebra_em_duas_linhas_e_cabe_no_desenho`) |
| Fragmento no formato antigo continua gerando figura | Task 3, step 1 (`test_fluxo_vira_figura_com_rotulos_legenda_e_setas`, formato só texto) |

---

### Task 1: Spike — a largura estimada serve nas fontes menores?

**Arquivos:**
- Criar: `<scratchpad>/fig/spike/medir.html` (descartável, fora do repo)
- Teste: nenhum; o produto é uma resposta

**Depende de:** nada

O risco: `CHAR_W = 0.62` foi medido para 15px peso 600 [visto: scripts/figura.py:14]. O estilo A usa rótulo 15px
peso 800, `sub` 12px peso 500 e `nota` 11px peso 700. Se a fonte real for mais larga que a estimativa, o texto vaza.

- [x] **Step 1: medir no Chrome headless**

```bash
S=<scratchpad>/fig/spike; mkdir -p $S
cat > $S/medir.html <<'EOF'
<!doctype html><link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800" rel="stylesheet">
<svg id="s" width="900" height="100" font-family="Plus Jakarta Sans,system-ui,sans-serif"></svg><pre id="o"></pre>
<script>
const casos=[[15,800,"Autenticação com"],[15,800,"Middleware"],[12,500,"chega do navegador"],[11,700,"sem token? volta"],[11,800,"2 referências"],[16,800,"usuarioAtual"]];
document.fonts.ready.then(()=>{const s=document.getElementById('s');let out=[];
for(const [f,w,t] of casos){const e=document.createElementNS('http://www.w3.org/2000/svg','text');e.setAttribute('font-size',f);e.setAttribute('font-weight',w);e.textContent=t;s.appendChild(e);
out.push(`${f} ${w} ${(e.getComputedTextLength()/(t.length*f)).toFixed(3)} ${t}`);}
document.getElementById('o').textContent=out.join('\n');});
</script>
EOF
C=$(which google-chrome chromium 2>/dev/null | head -1)
$C --headless=new --no-sandbox --virtual-time-budget=5000 --dump-dom file://$S/medir.html 2>/dev/null | sed -n '/<pre id="o">/,/<\/pre>/p'
```

Esperado: uma linha por caso com a razão largura/(caracteres × fonte).

- [x] **Step 2: decidir**

Deu certo se todas as razões ficarem ≤ 0.62. Se alguma passar (peso 800 costuma ser mais largo): crie a constante
`CHAR_W_NEGRITO` com o maior valor medido + 0.02 e use-a em `_largura` quando `peso >= 700`. Registre o número
medido em "Ajustes durante a execução". O código do spike não vira produção.

---

### Task 2: Tokens de papel no tema

**Arquivos:**
- Alterar: `scripts/theme.py:41` (bloco claro) e `scripts/theme.py:55` (bloco escuro)
- Teste: `tests/test_figura.py`

**Depende de:** nada

**Contrato que esta task publica:** `--r-in`, `--r-proc`, `--r-out`, `--r-dado` definidos em `theme.TOKENS`, no claro e no escuro.

- [x] **Step 1: escrever o teste que falha** (acrescente ao fim de `tests/test_figura.py`)

```python
def test_tema_tem_as_cores_de_papel_no_claro_e_no_escuro():
    # Arrange
    import theme
    # Assert
    for token in ("--r-in:", "--r-proc:", "--r-out:", "--r-dado:"):
        assert theme.TOKENS.count(token) == 2, token
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_figura.py -k cores_de_papel`
Esperado: FALHA com `assert 0 == 2` para `--r-in:`.

- [x] **Step 3: acrescentar os tokens**

Em `scripts/theme.py`, troque a linha 41

```
    --done:#2f9e7a;--code-bg:#0e1a30;--code-bg2:#13213c;--code-fg:#dde7f6;
```

por

```
    --done:#2f9e7a;--code-bg:#0e1a30;--code-bg2:#13213c;--code-fg:#dde7f6;
    --r-in:#2f6bf0;--r-proc:#7c4dff;--r-out:#24876a;--r-dado:#b8650f;
```

e a linha 55

```
    --done:#46c79a;--code-bg:#0a1120;--code-bg2:#0e1828;--code-fg:#dde7f6;
```

por

```
    --done:#46c79a;--code-bg:#0a1120;--code-bg2:#0e1828;--code-fg:#dde7f6;
    --r-in:#7aa2ff;--r-proc:#ad92ff;--r-out:#46c79a;--r-dado:#f0a65a;
```

(No claro, verde e laranja escurecidos para o número branco no círculo ter contraste.)

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_figura.py -k cores_de_papel`
Esperado: PASSA.

---

### Task 3: Testes do estilo A (vermelho)

**Arquivos:**
- Alterar: `tests/test_figura.py:11-58` (helper e testes de geometria do fluxo), `tests/test_figura.py:99-108`
  (memória), `tests/test_figura.py:124-133` (camadas), `tests/test_figura.py:150-158` (fluxo largo)
- Teste: `tests/test_figura.py`

**Depende de:** Task 2

Os testes antigos medem a geometria das caixas cinza (`rx="12"`, `<polygon`, fluxo horizontal); o estilo A muda essa
geometria por decisão. Eles saem e entram os que medem o novo comportamento observável. Os de erro, apóstrofo,
texto sem marcador e marcador fora do formato ficam como estão.

- [x] **Step 1: trocar os testes**

Substitua as linhas 11-58 (de `def _caixas` até o fim de `test_fluxo_sem_cor_literal`) por:

```python
FLUXO_NOVO = ("<figure data-figura='{\"tipo\":\"fluxo\",\"destaque\":\"Middleware\",\"nos\":["
              "{\"rotulo\":\"Request\",\"sub\":\"chega do navegador\",\"icone\":\"carta\",\"papel\":\"entrada\",\"nota\":\"GET /pedidos\"},"
              "{\"rotulo\":\"Middleware\",\"icone\":\"escudo\",\"papel\":\"processo\",\"nota\":\"sem token? volta 401 e para aqui\"},"
              "\"Controller\"]}'></figure>")
COR_LITERAL = re.compile(r"#[0-9a-fA-F]{3,6}\b|rgb\(\d")


def _cartoes(svg):
    """(papel, destacado, x, y, largura, altura) de cada cartão, na ordem."""
    return [(p, bool(d), float(x), float(y), float(w), float(h)) for p, d, x, y, w, h in re.findall(
        r'<g class="fig-no" data-papel="([a-z]*)"( data-destaque="1")?><rect x="([\d.]+)" y="([\d.]+)" '
        r'width="([\d.]+)" height="([\d.]+)"', svg)]


def test_fluxo_vira_figura_com_rotulos_legenda_e_setas():
    # Act
    saida, avisos = figura.expandir(FLUXO)
    # Assert
    assert avisos == []
    assert saida.startswith("<p>antes</p><figure class=\"fig\"><svg") and saida.endswith("<p>depois</p>")
    for r in ("Request", "Middleware", "Controller", "Resposta"):
        assert f">{r}</tspan>" in saida
    assert "<figcaption>Request até a resposta</figcaption>" in saida
    assert saida.count('class="fig-seta"') == 3


def test_no_em_objeto_traz_numero_icone_cor_do_papel_e_nota():
    # Act
    saida, avisos = figura.expandir(FLUXO_NOVO)
    # Assert
    assert avisos == []
    for n in ("1", "2", "3"):
        assert f">{n}</tspan>" in saida
    assert saida.count('class="fig-icone"') == 2
    assert [(p, d) for p, d, *_ in _cartoes(saida)] == [("entrada", False), ("processo", True), ("", False)]
    assert "var(--r-in)" in saida and "var(--r-proc)" in saida
    assert ">chega do navegador</tspan>" in saida and ">GET /pedidos</tspan>" in saida


def test_destaque_muda_so_o_no_destacado():
    # Act
    saida, _ = figura.expandir(FLUXO)
    # Assert
    assert [d for _, d, *_ in _cartoes(saida)] == [False, True, False, False]


def test_rotulo_longo_quebra_em_duas_linhas_e_cabe_no_cartao():
    # Arrange
    texto = "<figure data-figura='{\"tipo\":\"fluxo\",\"nos\":[\"Autenticação com token JWT\",\"OK\"]}'></figure>"
    # Act
    saida, _ = figura.expandir(texto)
    # Assert
    assert ">Autenticação com</tspan>" in saida and ">token JWT</tspan>" in saida
    _, _, _, _, largura, _ = _cartoes(saida)[0]
    assert largura >= len("Autenticação com") * figura.CHAR_W * figura.FONTE + 18


def test_nota_longa_quebra_em_duas_linhas_e_cabe_no_desenho():
    # Act
    saida, _ = figura.expandir(FLUXO_NOVO)
    # Assert
    x = float(re.search(r'<tspan x="([\d.]+)" dy="0">sem token\? volta</tspan>', saida).group(1))
    assert ">401 e para aqui</tspan>" in saida
    largura = float(re.search(r'viewBox="0 0 ([\d.]+)', saida).group(1))
    assert x + len("sem token? volta") * figura.CHAR_W * figura.FONTE_NOTA <= largura


def test_fluxo_empilha_cartoes_na_vertical_sem_sobrepor():
    # Act
    saida, _ = figura.expandir(FLUXO)
    # Assert
    cartoes = _cartoes(saida)
    assert len({x for _, _, x, *_ in cartoes}) == 1
    for (*_, y1, _, h1), (*_, y2, _, _) in zip(cartoes, cartoes[1:]):
        assert y1 + h1 < y2


def test_fluxo_sem_cor_literal():
    # Act
    saida, _ = figura.expandir(FLUXO_NOVO)
    # Assert
    assert not COR_LITERAL.search(saida)


def test_icone_ou_papel_desconhecido_avisa_e_a_figura_sai():
    # Arrange
    texto = ("<figure data-figura='{\"tipo\":\"fluxo\",\"nos\":[{\"rotulo\":\"A\",\"icone\":\"foguete\","
             "\"papel\":\"x\"},\"B\"]}'></figure>")
    # Act
    saida, avisos = figura.expandir(texto)
    # Assert
    assert saida.startswith('<figure class="fig"><svg') and "fig-icone" not in saida
    assert [a.split(" (")[0] for a in avisos] == ["ícone desconhecido: foguete", "papel desconhecido: x"]
```

Substitua `test_memoria_liga_cada_variavel_ao_seu_valor` (linhas 99-108) por:

```python
def test_memoria_liga_cada_variavel_ao_seu_valor():
    # Act
    saida, avisos = figura.expandir(MEMORIA)
    # Assert
    assert avisos == []
    for r in (">a</tspan>", ">b</tspan>", ">c</tspan>", ">42</tspan>", ">{nome: &#x27;Ana&#x27;}</tspan>"):
        assert r in saida
    assert saida.count('class="fig-seta"') == 3
    assert "<figcaption>a e b apontam pro mesmo objeto</figcaption>" in saida
    assert not COR_LITERAL.search(saida)


def test_memoria_poe_selo_so_no_valor_compartilhado():
    # Act
    saida, _ = figura.expandir(MEMORIA)
    # Assert
    assert saida.count('class="fig-selo"') == 1 and ">2 referências</tspan>" in saida
```

Substitua `test_camadas_empilha_de_cima_para_baixo_com_a_mesma_largura` (linhas 124-133) por:

```python
def test_camadas_empilha_de_cima_para_baixo_com_a_mesma_largura():
    # Act
    saida, avisos = figura.expandir(CAMADAS)
    # Assert
    assert avisos == []
    cartoes = _cartoes(saida)
    ys = [y for *_, y, _, _ in cartoes]
    assert ys == sorted(ys) and len(ys) == 5
    assert len({w for *_, w, _ in cartoes}) == 1
    assert [d for _, d, *_ in cartoes].index(True) == 2
    assert not COR_LITERAL.search(saida)
```

Apague `test_fluxo_largo_empilha_na_vertical_para_caber_no_celular` (linhas 150-158): o fluxo agora é sempre vertical
e `test_fluxo_empilha_cartoes_na_vertical_sem_sobrepor` cobre isso.

- [x] **Step 2: rodar e confirmar que falha pelo motivo certo**

Rode: `python3 -m pytest -q tests/test_figura.py`
Esperado: FALHAM os testes novos e os trocados (`fig-seta`, `fig-no`, `fig-selo`, `FONTE_NOTA` inexistentes); os de
erro, apóstrofo e marcador continuam passando.

---

### Task 4: `figura.py` no estilo A (verde)

**Arquivos:**
- Alterar: `scripts/figura.py:1-148` (constantes, helpers e os 3 renderizadores; `expandir` muda só a chamada)
- Teste: `tests/test_figura.py`

**Depende de:** Task 1 (valor de `CHAR_W`), Task 3

**Contrato que esta task publica:** `figura.ICONES: dict[str, str]`, `figura.PAPEIS: dict[str, str]`,
`figura.FONTE_NOTA`, renderizadores `(spec, avisos) -> svg`; nó aceita `str` ou
`{"rotulo", "sub", "icone", "papel", "nota"}`.

- [x] **Step 1: trocar constantes e helpers** (das linhas 13 a 59 de `scripts/figura.py`)

```python
MARCADOR = re.compile(r"<figure\s+data-figura='([^']*)'\s*>\s*</figure>")
FONTE = 15
FONTE_SUB = 12
FONTE_NOTA = 11
CHAR_W = 0.62  # largura média do caractere em em; conferida na Task 1 do plano de 2026-12-18
MAX_CHARS = 18  # acima disto o rótulo quebra em 2 linhas
NOTA_CHARS = 16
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
# Sombra e ponta de seta: ids repetidos em várias figuras da página apontam para a mesma definição.
DEFS = ('<defs><filter id="fig-sombra" x="-20%" y="-20%" width="140%" height="160%"><feDropShadow dx="0" dy="3" '
        'stdDeviation="4" style="flood-color:rgb(var(--shadow));flood-opacity:.14"/></filter>'
        '<marker id="fig-ponta" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto">'
        '<path d="M0 0 10 5 0 10z" fill="var(--muted)"/></marker></defs>')


def _linhas(texto, limite=MAX_CHARS):
    linhas, atual = [], ""
    for p in str(texto).split():
        if atual and not linhas and len(atual) + 1 + len(p) > limite:
            linhas.append(atual)
            atual = p
        else:
            atual = f"{atual} {p}".strip()
    return linhas + [atual]


def _largura(linhas, fonte=FONTE):
    return math.ceil(max(len(l) for l in linhas) * CHAR_W * fonte)


def _texto(x, y, linhas, fonte, cor, peso, passo=None, ancora="start"):
    passo = passo or round(fonte * 1.3)
    spans = "".join(f'<tspan x="{x:g}" dy="{0 if i == 0 else passo}">{html.escape(l)}</tspan>'
                    for i, l in enumerate(linhas))
    return f'<text y="{y:g}" text-anchor="{ancora}" fill="{cor}" font-size="{fonte}" font-weight="{peso}">{spans}</text>'


def _icone(nome, x, y, cor, tam=22):
    return (f'<g class="fig-icone" transform="translate({x:g},{y:g}) scale({tam / 24:g})" fill="none" stroke="{cor}" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">{ICONES[nome]}</g>')


def _seta(d, cor="var(--muted)"):
    return f'<path class="fig-seta" d="{d}" fill="none" stroke="{cor}" stroke-width="2" marker-end="url(#fig-ponta)"/>'


def _svg(largura, altura, corpo, legenda):
    rotulo = f' aria-label="{html.escape(legenda)}"' if legenda else ""
    return (f'<svg viewBox="0 0 {largura:g} {altura:g}" width="{largura:g}" role="img"{rotulo} '
            f'font-family="Plus Jakarta Sans,system-ui,sans-serif" xmlns="http://www.w3.org/2000/svg">{DEFS}{corpo}</svg>')


def _limite(itens, minimo, maximo, msg):
    if not isinstance(itens, (list, dict)) or not minimo <= len(itens) <= maximo:
        raise ValueError(msg)


def _no(item, avisos, papel_padrao=""):
    """Texto ou objeto {rotulo, sub, icone, papel, nota} -> dict normalizado; ícone ou papel desconhecido só avisa."""
    if isinstance(item, str):
        item = {"rotulo": item}
    if not isinstance(item, dict) or not isinstance(item.get("rotulo"), str):
        raise ValueError('cada item é um texto ou um objeto com "rotulo"')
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
    no["linhas"] = _linhas(no["rotulo"])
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
```

Se a Task 1 criou `CHAR_W_NEGRITO`, use-o em `_largura` para `FONTE` e `FONTE_NOTA` (pesos 800 e 700) e
registre o valor no comentário.

- [x] **Step 2: trocar os três renderizadores** (linhas 67-127)

```python
def _fluxo(spec, avisos):
    _limite(spec["nos"], 2, 6, "fluxo aceita de 2 a 6 nós")
    nos = [_no(n, avisos) for n in spec["nos"]]
    h, vao, cx = _altura(nos), 36, 48
    w = max(map(_miolo, nos))
    notas = [_linhas(n["nota"], NOTA_CHARS) if n["nota"] else [] for n in nos]
    xn = cx + w + 26
    larg_nota = max((_largura(l, FONTE_NOTA) for l in notas if l), default=0)
    ys = [PAD + i * (h + vao) for i in range(len(nos))]
    corpo = [f'<line x1="22" y1="{ys[0] + h / 2:g}" x2="22" y2="{ys[-1] + h / 2:g}" stroke="var(--line)" '
             f'stroke-width="2" stroke-dasharray="4 5"/>']
    for i, (no, y, nota) in enumerate(zip(nos, ys, notas)):
        meio = y + h / 2
        if i:
            corpo.append(_seta(f"M{cx + w / 2:g} {y - vao + 2:g}V{y - 4:g}"))
        corpo.append(f'<circle cx="22" cy="{meio:g}" r="13" fill="{no["cor"]}"/>'
                     + _texto(22, meio + 5, [str(i + 1)], 13, "var(--surface)", 800, ancora="middle"))
        corpo.append(_cartao(cx, y, w, h, no, no["rotulo"] == spec.get("destaque")))
        if nota:
            corpo.append(f'<path d="M{cx + w + 4:g} {meio:g}h16" stroke="var(--muted)" stroke-dasharray="3 3"/>'
                         + _texto(xn, meio + 4 - 7 * (len(nota) - 1), nota, FONTE_NOTA, no["cor"], 700, 14))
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
    corpo = []
    for n, alvo in variaveis.items():
        x1, y1, x2, y2 = PAD + larg_tag + 2, y_tag[n] + 22, xv - 4, y_val[alvo] + hb / 2
        corpo.append(_seta(f"M{x1:g} {y1:g}C{x1 + 60:g} {y1:g} {x2 - 60:g} {y2:g} {x2:g} {y2:g}", "var(--r-in)"))
    for n, y in y_tag.items():
        corpo.append(f'<g class="fig-var"><rect x="{PAD}" y="{y:g}" width="{larg_tag:g}" height="44" rx="22" '
                     f'fill="var(--surface)" stroke="var(--line)" filter="url(#fig-sombra)"/>'
                     + _icone("etiqueta", PAD + 12, y + 11, "var(--r-in)")
                     + _texto(PAD + 42, y + 28, [n], 16, "var(--ink)", 800) + "</g>")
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
    corpo = "".join(_cartao(PAD, PAD + i * (h + 10), w, h, no, no["rotulo"] == spec.get("destaque"))
                    for i, no in enumerate(nos))
    return _svg(w + 2 * PAD, len(nos) * (h + 10) - 10 + 2 * PAD, corpo, spec.get("legenda", ""))
```

- [x] **Step 3: passar os avisos ao renderizador** (`_figura` e `expandir`, linhas 130-163)

Em `_figura`, troque a assinatura e a chamada:

```python
def _figura(bruto, avisos):
```

```python
        svg = RENDER[tipo](spec, avisos)
```

Em `expandir`, troque `return _figura(m.group(1))` por `return _figura(m.group(1), avisos)`. Atualize a docstring do
topo do arquivo: "Tipos no estilo livro ilustrado: fluxo (cartões numerados na vertical), memoria (etiquetas
apontando para valores) e camadas (faixas empilhadas); cada item pode trazer sub, ícone, papel e nota."

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_figura.py tests/test_build.py tests/test_ficha.py`
Esperado: PASSAM todos.

---

### Task 5: Regra e exemplos (SKILL.md e blocos.md)

**Arquivos:**
- Alterar: `SKILL.md:143-148`, `references/blocos.md:120-139`
- Teste: `tests/test_skill_md.py:12-15`

**Depende de:** Task 4

- [x] **Step 1: escrever o teste que falha** (troque `test_skill_diz_quando_usar_figura_e_o_limite`)

```python
def test_skill_diz_quando_usar_figura_e_o_limite():
    # Assert
    for trecho in ("**Figura quando ajuda.**", "no máximo uma por seção", "nunca como enfeite", "`papel`"):
        assert trecho in SKILL
    assert "No máximo 2 por página" not in SKILL


def test_blocos_mostra_o_no_em_objeto_com_icone_e_papel():
    # Assert
    assert '"icone":"' in BLOCOS and '"papel":"' in BLOCOS
    for nome in figura.ICONES:
        assert nome in BLOCOS
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_skill_md.py`
Esperado: FALHA em "no máximo uma por seção" e em `"icone":"`.

- [x] **Step 3: reescrever o trecho da SKILL.md (linhas 143-148)**

```markdown
   **Figura quando ajuda.** Se explicar o conceito pede "primeiro… depois…" (fluxo), "aponta para…"
   (memória) ou "fica dentro de…" (camadas), ponha uma figura no fragmento em vez de mais um parágrafo:
   `<figure data-figura='{"tipo":"fluxo","legenda":"…","nos":[…]}'></figure>`. Cada item pode ser um texto ou um
   objeto com `sub`, `icone`, `papel` e `nota`: use-os, é o que faz a figura explicar sozinha. Uma por conceito que
   pede, no máximo uma por seção `<h3>`, e nunca como enfeite: definição simples ou repetição do código não ganham
   figura. Formato, ícones e papéis em `references/blocos.md` ("Figura"); figura inválida vira aviso no terminal.
```

- [x] **Step 4: reescrever a seção "Figura" do `references/blocos.md` (linhas 120-139)**

````markdown
## Figura (fluxo, memória, camadas)

Marcador no fragmento; o build troca pelo SVG no estilo livro ilustrado. JSON em aspas simples no atributo (apóstrofo
no texto vira `&#39;`). `legenda` é opcional e vira o `<figcaption>`; `destaque` (o `rotulo` de um item) ganha borda
grossa.

Cada item é um texto curto ou um objeto:
- `rotulo` (obrigatório, até ~18 caracteres por linha; mais quebra em 2);
- `sub`: uma linha menor embaixo ("chega do navegador");
- `icone`: carta, escudo, codigo, ok, erro, banco, caixa, etiqueta, usuario, servidor, relogio, cadeado, nuvem,
  arquivo, engrenagem, fila, raio, chave, olho, lixo;
- `papel`: entrada, processo, saida ou dado (a cor do item);
- `nota` (só no fluxo): o detalhe ao lado, em até 2 linhas ("sem token? 401").

Fluxo (2 a 6 passos, numerados, de cima para baixo):
```html
<figure data-figura='{"tipo":"fluxo","legenda":"Request até a resposta","destaque":"Middleware","nos":[{"rotulo":"Request","sub":"chega do navegador","icone":"carta","papel":"entrada","nota":"GET /pedidos"},{"rotulo":"Middleware","sub":"confere o login","icone":"escudo","papel":"processo","nota":"sem token? 401"},{"rotulo":"Controller","icone":"codigo","papel":"processo"},{"rotulo":"Resposta","sub":"volta em JSON","icone":"ok","papel":"saida"}]}'></figure>
```

Memória (1 a 6 variáveis apontando para 1 a 6 valores; o valor apontado por mais de uma ganha o selo "N referências"):
```html
<figure data-figura='{"tipo":"memoria","legenda":"a e b apontam pro mesmo objeto","variaveis":{"a":"obj1","b":"obj1"},"valores":{"obj1":"{nome: &#39;Ana&#39;}"}}'></figure>
```

Camadas (2 a 7, de cima para baixo):
```html
<figure data-figura='{"tipo":"camadas","legenda":"Camadas da API","destaque":"Service","camadas":[{"rotulo":"Rota","icone":"chave","papel":"entrada"},{"rotulo":"Controller","icone":"codigo","papel":"processo"},{"rotulo":"Service","sub":"regra de negócio","icone":"engrenagem","papel":"processo"},{"rotulo":"Model","icone":"arquivo","papel":"dado"},{"rotulo":"Banco","icone":"banco","papel":"dado"}]}'></figure>
```
````

- [x] **Step 5: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_skill_md.py`
Esperado: PASSA (inclusive `test_blocos_tem_um_exemplo_valido_de_cada_tipo`, que expande os exemplos sem aviso).

---

### Task 6: Conferir vendo (testes da área e foto)

**Arquivos:**
- Criar: `<scratchpad>/fig/tema/topicos/01.html` (descartável)
- Teste: nenhum novo

**Depende de:** Task 5

- [x] **Step 1: montar uma página com os exemplos do blocos.md e fotografar no claro e no escuro**

```bash
S=<scratchpad>/fig; T=$S/tema; cd ~/.claude/skills/sw-study-buddy/scripts
python3 - "$T" <<'EOF'
import re, sys
from pathlib import Path
blocos = Path("../references/blocos.md").read_text(encoding="utf-8")
figs = re.findall(r"<figure data-figura='[^']*'></figure>", blocos.split("## Figura")[1])
Path(sys.argv[1], "topicos", "01.html").write_text("<h3>Figuras</h3>" + "".join(figs), encoding="utf-8")
EOF
python3 -c "import build_study_page as b; b.build('$T')"
C=$(which google-chrome chromium | head -1)
$C --headless=new --no-sandbox --hide-scrollbars --window-size=390,2400 --screenshot=$S/claro.png file://$T/topico-1.html
sed 's/<html/<html data-theme="dark"/' $T/topico-1.html > $T/escuro.html
$C --headless=new --no-sandbox --hide-scrollbars --window-size=390,2400 --screenshot=$S/escuro.png file://$T/escuro.html
```

Esperado: nas duas fotos, nenhum texto passa do cartão ou da borda da figura, os números se leem no círculo e o
ícone tem contraste no escuro. Se algo vazar, ajuste a constante em `figura.py`, acrescente um teste que reproduz e
registre em "Ajustes durante a execução".

- [x] **Step 2: testes da área**

Rode: `python3 -m pytest -q tests/test_figura.py tests/test_skill_md.py tests/test_build.py tests/test_ficha.py tests/test_regerar.py`
Esperado: PASSAM todos.

## Ajustes durante a execução
- **2026-12-18** — base da revisão final: snapshot da skill em `<scratchpad>/sb-base` (a skill vive fora do git).
- **2026-12-18** — Task 1 (spike): com a Plus Jakarta Sans carregada, a razão largura/(caracteres × fonte) ficou entre 0.488 e 0.586 (15px/800, 12px/500, 11px/700 e 11px/800); `CHAR_W = 0.62` cobre, sem `CHAR_W_NEGRITO`. Risco que fica: rótulo só de maiúsculas largas ("MMWW" mede 0.96).
- **2026-12-18** — Task 6: fotos no claro e no escuro (390 px) sem texto vazando; no celular o fluxo com nota sai reduzido (~0,8×) porque a coluna da nota alarga o desenho. Suíte da skill: 84 passed in 0.14s.
- **2026-12-18** — code review (1 alto, 3 médios, 6 baixos), todos corrigidos com teste: item que não é texto (`42`, `null`) volta a valer como no formato antigo; ids de sombra e ponta numerados por figura (figura escondida não apaga mais as setas das outras); ponta da seta da mesma cor da linha; rótulo cortado com … acima de 26 caracteres por linha, sub acima de 30 e nota em 2 linhas de 16, com aviso (figura cabe em 560 de largura); maiúscula pesa 0.8 na largura; aviso repetido sai uma vez; `sub`/`nota` que não é texto e `nota` fora do fluxo avisam; sombra mais forte no escuro (`--fig-sombra`); verde e laranja do claro escurecidos para a nota ter contraste. Suíte 90 verdes; fotos claro/escuro conferidas.
