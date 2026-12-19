# Plano de implementação — figura passo a passo

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** toda figura de `data-figura` (e a cena marcada pelo agente) ganha "▶ passo a passo" com frase por passo,
e continua completa na impressão, no PDF e sem JS.

**Arquitetura:** cada renderizador embrulha um passo com `figura._passo(n, frase_de_reserva, svg)`, que escreve
`<g data-passo="n" data-frase="…">`. O `_figura` recolhe as frases, troca pelas do campo `passos` do agente quando
houver, apaga o `data-frase` e põe `data-passos='[…]'` na `<figure>`. O player é um `<script>` a mais em `theme.JS`, e o
CSS dele (esmaecer, barra e impressão) vai em `theme.BLOCKS`.

**Stack:** Python 3 stdlib, pytest, JS sem biblioteca, Chrome sem janela (só nos testes e nas fotos).

Diretório de trabalho: `~/.claude/skills/sw-study-buddy` (abaixo, `SB`). Testes: `cd SB && python3 -m pytest -q tests/…`.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Na impressão a figura sai completa e sem barra | Task 2, steps 1–4 (CSS de impressão) e step 6 (PDF com `--print-to-pdf`) |
| Cada tipo tem tantos passos quanto itens da sua regra | Tasks 1, 3 e 4, um teste por tipo em `tests/test_passos.py` |

Risco primeiro: a suposição de que a opacidade num `<g>` com sombra funciona nos dois temas é provada na Task 2. Ela
roda logo depois do mecanismo mínimo (Task 1, só o fluxo), antes de espalhar a marcação pelos outros oito tipos.

---

### Task 1: mecanismo de passos e o fluxo

**Arquivos:**
- Alterar: `SB/scripts/figura.py` (helpers novos perto de `_seta`; `_fluxo`; `_figura`)
- Alterar: `SB/tests/test_build.py:71`, `SB/tests/test_ficha.py:122`, `SB/tests/test_figura.py:102`
- Criar: `SB/tests/test_passos.py`

**Depende de:** nada

**Contrato que esta task publica:** `figura._passo(n: int, frase: str, conteudo: str) -> str`,
`figura._frase(no: dict) -> str` ("rótulo — sub" ou só o rótulo) e a `<figure class="fig" data-passos='[…]'>`.

- [x] **Step 1: escrever os testes que falham**

`SB/tests/test_passos.py`:

```python
import html
import json
import re
import xml.etree.ElementTree as ET

import figura

FLUXO = {"tipo": "fluxo", "nos": [{"rotulo": "Request", "sub": "chega na API"},
                                  {"rotulo": "Middleware", "nota": "confere o login"}, "Controller"]}


def _marcador(spec):
    return f"<figure data-figura='{html.escape(json.dumps(spec, ensure_ascii=False), quote=True)}'></figure>"


def _expande(spec):
    """(frases do data-passos ou None, {passo: [<g> do passo]}, avisos, html de saída)."""
    saida, avisos = figura.expandir(_marcador(spec))
    m = re.search(r"""<figure class="fig"(?: data-passos='([^']*)')?>""", saida)
    frases = json.loads(html.unescape(m.group(1))) if m.group(1) else None
    svg = ET.fromstring(re.search(r"<svg\b.*</svg>", saida, re.S).group(0))
    grupos = {}
    for g in svg.iter("g"):
        if "data-passo" in g.attrib:
            grupos.setdefault(int(g.attrib["data-passo"]), []).append(g)
    return frases, grupos, avisos, saida


def _texto(gs):
    return " ".join(t.strip() for g in gs for t in g.itertext() if t.strip())


def _setas(gs):
    return sum(1 for g in gs for e in g.iter() if "fig-seta" in e.attrib.get("class", ""))


def test_fluxo_tem_um_passo_por_no_com_a_seta_que_chega_nele():
    # Act
    frases, grupos, avisos, saida = _expande(FLUXO)
    # Assert
    assert frases == ["Request — chega na API", "Middleware", "Controller"] and avisos == []
    assert sorted(grupos) == [1, 2, 3] and "data-frase" not in saida
    assert "Request" in _texto(grupos[1]) and "chega na API" in _texto(grupos[1]) and _setas(grupos[1]) == 0
    assert "Middleware" in _texto(grupos[2]) and "confere o login" in _texto(grupos[2]) and _setas(grupos[2]) == 1
    assert "Request" not in _texto(grupos[2])


def test_passos_do_agente_trocam_a_reserva_e_o_que_falta_completa():
    # Act
    frases, _, avisos, _ = _expande(dict(FLUXO, passos=["a request's path chega"]))
    # Assert
    assert frases == ["a request's path chega", "Middleware", "Controller"]
    assert avisos == ["passos tem 1 e a figura tem 3 passos: o que falta usa a frase automática "
                      "e o que sobra fica de fora"]


def test_passos_a_mais_ficam_de_fora():
    # Act
    frases, _, _, _ = _expande(dict(FLUXO, passos=["a", "b", "c", "d"]))
    # Assert
    assert frases == ["a", "b", "c"]


def test_passos_que_nao_sao_lista_de_textos_avisam_e_usam_a_reserva():
    # Act
    frases, _, avisos, _ = _expande(dict(FLUXO, passos="a request chega"))
    # Assert
    assert frases == ["Request — chega na API", "Middleware", "Controller"]
    assert avisos == ["passos precisa ser uma lista de textos: usei as frases automáticas"]
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd SB && python3 -m pytest -q tests/test_passos.py`
Esperado: 4 FALHAS (`AttributeError: 'NoneType' object has no attribute 'group'` em `m.group(1)` não acontece, porque o
regex casa sem `data-passos`; falha em `frases == [...]` com `None`).

- [x] **Step 3: implementar o mínimo**

Em `SB/scripts/figura.py`, logo depois de `_seta`:

```python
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
```

Em `_fluxo`, o laço dos nós passa a montar um passo por nó:

```python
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
```

Em `_figura`, depois de montar o `svg`, e no `return`:

```python
        svg = tipos[tipo](spec, avisos).replace("fig-sombra", f"fig-sombra-{n}").replace("fig-ponta", f"fig-ponta-{n}")
        svg, passos = _passos(svg, spec.get("passos"), avisos)
        legenda = spec.get("legenda")
        ...
    return f'<figure class="fig"{passos}>{svg}{cap}</figure>'
```

Os três testes antigos que esperavam a `<figure>` sem atributo passam a aceitar o `data-passos`:

```python
# tests/test_build.py:71
    assert re.search(r'<figure class="fig"[^>]*><svg', p) and "data-figura" not in p
# tests/test_ficha.py:122
    assert re.search(r'<figure class="fig"[^>]*><svg', p) and "figura inválida: tipo desconhecido: pizza" in p
# tests/test_figura.py:102
    assert re.match(r'<figure class="fig"[^>]*><svg', saida) and "fig-icone" not in saida
```

(`import re` no topo de `test_build.py` e de `test_ficha.py`, se ainda não houver.)

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd SB && python3 -m pytest -q tests/test_passos.py tests/test_figura.py tests/test_formatos.py tests/test_build.py tests/test_ficha.py`
Esperado: todos PASSAM.

---

### Task 2: player na página (▶, ◀ n/N ▶ ✕, frase, impressão)

**Arquivos:**
- Alterar: `SB/scripts/theme.py` (`BLOCKS`, perto de `.fig figcaption`; `JS`, um `<script>` a mais no fim)
- Teste: `SB/tests/test_passos.py`

**Depende de:** Task 1

- [x] **Step 1: escrever os testes que falham**

Acrescentar a `SB/tests/test_passos.py`:

```python
import os
import subprocess
import tempfile
from pathlib import Path

import pytest

import cena
import theme

ROTEIRO = """<script>
const f=document.querySelector('.fig'),q=s=>f.querySelector(s);
const op=()=>[...f.querySelectorAll('[data-passo]')].map(g=>getComputedStyle(g).opacity);
const r={};q('.fp-ini').click();r.um=[op(),q('.fp-n').textContent,q('.fp-frase').textContent];
f.dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight'}));r.dois=[op(),q('.fp-n').textContent];
q('.fp-sair').click();r.fim=[op(),q('.fp-ini').hidden,q('.fp-frase').textContent];
document.body.dataset.r=JSON.stringify(r);</script>"""


def _no_chrome(corpo):
    estilo = theme.TOKENS.replace("%%ACCENT%%", "#2f6bf0") + theme.BLOCKS + "*{transition:none!important}"
    pagina = f'<!doctype html><meta charset="utf-8"><style>{estilo}</style><body>{corpo}{theme.JS}{ROTEIRO}</body>'
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(pagina)
    try:
        sandbox = [] if os.geteuid() else ["--no-sandbox"]
        r = subprocess.run([cena.CHROME, "--headless=new", "--disable-gpu", *sandbox, "--virtual-time-budget=3000",
                            "--dump-dom", f"file://{f.name}"], capture_output=True, text=True, timeout=30)
    finally:
        Path(f.name).unlink()
    return json.loads(html.unescape(re.search(r'data-r="([^"]*)"', r.stdout).group(1)))


def test_css_de_impressao_mostra_a_figura_inteira_sem_a_barra():
    # Assert
    assert "@media print{.fig-passos{display:none;}.fig .fp-futuro{opacity:1;}}" in theme.BLOCKS


@pytest.mark.skipif(not cena.CHROME, reason="sem Chrome na máquina")
def test_no_chrome_o_play_esmaece_o_futuro_avanca_e_o_x_mostra_tudo():
    # Arrange
    saida, _ = figura.expandir(_marcador(FLUXO))
    # Act
    r = _no_chrome(saida)
    # Assert
    assert r["um"] == [["1", "0.15", "0.15"], "1/3", "Request — chega na API"]
    assert r["dois"] == [["1", "1", "0.15"], "2/3"]
    assert r["fim"] == [["1", "1", "1"], True, ""]
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd SB && python3 -m pytest -q tests/test_passos.py -k "impressao or chrome"`
Esperado: 2 FALHAS (a regra de impressão ainda não existe; no Chrome, `q('.fp-ini')` é `null` e o `data-r` não aparece,
então `AttributeError` no `.group`).

- [x] **Step 3: implementar o mínimo**

Em `theme.BLOCKS`, depois da linha `.fig figcaption{…}`:

```css
  .fig [data-passo]{transition:opacity .25s;}
  .fig .fp-futuro{opacity:.15;}
  .fig .fp-atual{filter:drop-shadow(0 0 6px color-mix(in oklab,var(--accent),transparent 45%));}
  .fig-passos{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:8px;margin-top:12px;}
  .fig-passos button{font:700 14px/1 var(--display);color:var(--ink);background:var(--surface);border:1px solid var(--line);border-radius:999px;padding:8px 14px;cursor:pointer;}
  .fig-passos button:disabled{opacity:.4;cursor:default;}
  .fig-passos .fp-ctl:not([hidden]){display:inline-flex;align-items:center;gap:8px;}
  .fig-passos .fp-n{font:700 13px/1 var(--display);color:var(--muted);min-width:3ch;text-align:center;}
  .fig-passos .fp-frase{flex-basis:100%;margin:0;text-align:center;font:500 15px/1.45 var(--display);color:var(--ink);}
  .fig-passos .fp-frase:empty{display:none;}
  @media print{.fig-passos{display:none;}.fig .fp-futuro{opacity:1;}}
```

O `prefers-reduced-motion` já zera toda transição (`theme.py:72`), então a do passo herda isso sem regra nova.

Em `theme.JS`, um `<script>` a mais no fim da tupla:

```python
    "<script>document.querySelectorAll('.fig[data-passos]').forEach(f=>{let fr;try{fr=JSON.parse(f.dataset.passos)}catch(e){return}"
    "const n=fr.length,gs=[...f.querySelectorAll('[data-passo]')],b=document.createElement('div');b.className='fig-passos';"
    "b.innerHTML='<button type=\"button\" class=\"fp-ini\">\\u25b6 passo a passo</button><span class=\"fp-ctl\" hidden>"
    "<button type=\"button\" class=\"fp-ant\" aria-label=\"passo anterior\">\\u25c0</button><span class=\"fp-n\"></span>"
    "<button type=\"button\" class=\"fp-prox\" aria-label=\"pr\\u00f3ximo passo\">\\u25b6</button>"
    "<button type=\"button\" class=\"fp-sair\" aria-label=\"mostrar a figura inteira\">\\u2715</button></span>"
    "<p class=\"fp-frase\" aria-live=\"polite\"></p>';f.append(b);const q=s=>b.querySelector(s);let at=0;"
    "const vai=i=>{at=Math.max(1,Math.min(n,i));gs.forEach(g=>{const p=+g.dataset.passo;g.classList.toggle('fp-futuro',p>at);"
    "g.classList.toggle('fp-atual',p===at)});q('.fp-n').textContent=at+'/'+n;q('.fp-frase').textContent=fr[at-1];"
    "q('.fp-ini').hidden=true;q('.fp-ctl').hidden=false;q('.fp-ant').disabled=at===1;q('.fp-prox').disabled=at===n};"
    "const sai=()=>{at=0;gs.forEach(g=>g.classList.remove('fp-futuro','fp-atual'));q('.fp-frase').textContent='';"
    "q('.fp-ctl').hidden=true;q('.fp-ini').hidden=false};"
    "q('.fp-ini').onclick=()=>vai(1);q('.fp-ant').onclick=()=>vai(at-1);q('.fp-prox').onclick=()=>vai(at+1);q('.fp-sair').onclick=sai;"
    "f.tabIndex=0;f.addEventListener('keydown',e=>{if(!at)return;if(e.key==='ArrowRight')vai(at+1);"
    "else if(e.key==='ArrowLeft')vai(at-1);else if(e.key==='Escape')sai();else return;e.preventDefault()})});</script>"
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd SB && python3 -m pytest -q tests/test_passos.py tests/test_build.py tests/test_ficha.py`
Esperado: todos PASSAM.

- [x] **Step 5: fotos no claro e no escuro (valida a suposição de opacidade com sombra)**

Monte o tema de teste em `<scratchpad>/fig/tema/topicos/01.html` só com o fluxo do teste. Rode o build e tire a foto
com o passo 2 ativo, injetando `<script>document.querySelector('.fp-ini').click();document.querySelector('.fp-prox').click()</script>`
antes de `</body>`. Faça o mesmo com `data-theme="dark"`:

```bash
cd SB/scripts && python3 -c "import build_study_page as b; b.build('$T')"
google-chrome --headless=new --no-sandbox --hide-scrollbars --window-size=390,1100 --screenshot=$S/p-claro.png file://$T/topico-1.html
```

Deu certo se o passo 3 aparece apagado mas legível nos dois temas, o passo 2 aparece destacado e a frase aparece
embaixo. Se o escuro ficar forte demais, a saída é subir o esmaecimento para `.1` só em `[data-theme="dark"]`.

- [x] **Step 6: PDF mostra tudo**

```bash
google-chrome --headless=new --no-sandbox --print-to-pdf=$S/p.pdf file://$T/topico-1.html
pdftoppm -png -r 60 -f 1 -l 1 $S/p.pdf $S/p-pdf
```

Deu certo se a figura sai inteira e sem a barra.

---

### Task 3: memória e camadas

**Arquivos:**
- Alterar: `SB/scripts/figura.py` (`_memoria`, `_camadas`)
- Teste: `SB/tests/test_passos.py`

**Depende de:** Task 1

- [x] **Step 1: escrever os testes que falham**

```python
def test_memoria_tem_um_passo_por_variavel_e_os_valores_ficam_sempre():
    # Arrange
    spec = {"tipo": "memoria", "variaveis": {"a": "o1", "b": "o1"}, "valores": {"o1": "[1, 2]"}}
    # Act
    frases, grupos, _, _ = _expande(spec)
    # Assert
    assert frases == ["a aponta para [1, 2]", "b aponta para [1, 2]"]
    assert _texto(grupos[1]) == "a" and _setas(grupos[1]) == 1 and _texto(grupos[2]) == "b"
    assert all("[1, 2]" not in _texto(gs) for gs in grupos.values())


def test_camadas_tem_um_passo_por_faixa():
    # Act
    frases, grupos, _, _ = _expande({"tipo": "camadas", "camadas": [{"rotulo": "App", "sub": "seu código"}, "SO", "Hardware"]})
    # Assert
    assert frases == ["App — seu código", "SO", "Hardware"] and _texto(grupos[3]) == "Hardware"
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd SB && python3 -m pytest -q tests/test_passos.py -k "memoria or camadas"`
Esperado: 2 FALHAS (`frases` é `None`).

- [x] **Step 3: implementar o mínimo**

Em `_memoria`, antes dos laços:

```python
    ordem = {n: i + 1 for i, n in enumerate(variaveis)}
    frase = {n: f"{n} aponta para {vals[alvo]['rotulo']}" for n, alvo in variaveis.items()}
```

No laço das setas: `corpo.append(_passo(ordem[n], frase[n], _seta(…mesmo d…, "var(--r-in)")))`. No laço das etiquetas,
o `<g class="fig-var">…</g>` inteiro vai em `_passo(ordem[n], frase[n], …)`. Os valores ficam como estão.

Em `_camadas`:

```python
    corpo = "".join(_passo(i + 1, _frase(no), _cartao(PAD, PAD + i * (h + 10), w, h, no, no["rotulo"] == spec.get("destaque")))
                    for i, no in enumerate(nos))
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd SB && python3 -m pytest -q tests/test_passos.py tests/test_figura.py`
Esperado: todos PASSAM.

---

### Task 4: os seis formatos

**Arquivos:**
- Alterar: `SB/scripts/formatos.py` (import; `_sequencia`, `_ciclo`, `_linha_do_tempo`, `_pilha`, `_comparacao`, `_arvore`)
- Teste: `SB/tests/test_passos.py`

**Depende de:** Task 1

- [x] **Step 1: escrever os testes que falham**

```python
SEQ = {"tipo": "sequencia", "atores": ["Navegador", "API"],
       "mensagens": [{"de": 0, "para": 1, "rotulo": "POST /login"}, {"de": 1, "para": 0, "rotulo": "cookie", "volta": True}]}


def test_sequencia_tem_um_passo_por_mensagem_e_atores_sempre_visiveis():
    # Act
    frases, grupos, _, _ = _expande(SEQ)
    # Assert
    assert frases == ["POST /login", "cookie"]
    assert _texto(grupos[1]) == "1. POST /login" and _setas(grupos[1]) == 1
    assert all("Navegador" not in _texto(gs) for gs in grupos.values())


def test_ciclo_tem_cada_cartao_com_a_seta_que_sai_dele():
    # Act
    frases, grupos, _, _ = _expande({"tipo": "ciclo", "centro": "o loop", "itens": ["timers", "I/O", "check"]})
    # Assert
    assert frases == ["timers", "I/O", "check"]
    assert all(_setas(grupos[n]) == 1 for n in (1, 2, 3)) and _texto(grupos[2]) == "I/O"


def test_linha_do_tempo_poe_data_ponto_e_cartao_no_mesmo_passo():
    # Act
    frases, grupos, _, _ = _expande({"tipo": "linha-do-tempo", "itens": [{"quando": "2015", "rotulo": "Promise", "sub": "ES2015"},
                                                                          {"quando": "2017", "rotulo": "async"}]})
    # Assert
    assert frases == ["Promise — ES2015", "async"] and _texto(grupos[2]) == "2017 async"


def test_pilha_anda_na_ordem_em_que_os_itens_entraram():
    # Act
    pilha, gp, _, _ = _expande({"tipo": "pilha", "itens": ["log()", "soma()", "main()"]})
    fila, gf, _, _ = _expande({"tipo": "pilha", "modo": "fila", "itens": ["a", "b"]})
    # Assert
    assert pilha == ["push: main()", "push: soma()", "push: log()"] and _texto(gp[1]) == "main()"
    assert fila == ["entra: a", "entra: b"] and _texto(gf[1]) == "a"


def test_comparacao_tem_uma_coluna_por_passo_e_a_seta_vai_com_a_segunda():
    # Act
    frases, grupos, _, _ = _expande({"tipo": "comparacao", "colunas": [{"titulo": "Antes", "itens": ["then"]},
                                                                      {"titulo": "Depois", "itens": ["await"]}]})
    # Assert
    assert frases == ["Antes", "Depois"]
    assert _texto(grupos[1]) == "ANTES then" and _setas(grupos[1]) == 0 and _setas(grupos[2]) == 1


def test_arvore_tem_cada_no_com_o_seu_galho():
    # Act
    frases, grupos, _, _ = _expande({"tipo": "arvore", "raiz": {"rotulo": "src/", "filhos": ["main.py", "rotas.py"]}})
    # Assert
    assert frases == ["src/", "main.py", "rotas.py"]
    galhos = lambda gs: sum(1 for g in gs for e in g.iter() if "fig-galho" in e.attrib.get("class", ""))
    assert galhos(grupos[1]) == 0 and galhos(grupos[3]) == 1 and _texto(grupos[3]) == "rotas.py"
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd SB && python3 -m pytest -q tests/test_passos.py -k "sequencia or ciclo or linha or pilha or comparacao or arvore"`
Esperado: 6 FALHAS (`frases` é `None`).

- [x] **Step 3: implementar o mínimo**

Import: `from figura import FONTE, FONTE_SUB, PAD, PAPEIS, _altura, _cartao, _frase, _medida, _miolo, _no, _passo, _seta, _svg, _texto`.

`_sequencia`, no laço das mensagens, troca os dois `corpo.append` por um só:

```python
        seta = seta.replace("<path ", '<path stroke-dasharray="6 5" ', 1) if m.get("volta") else seta
        ...
        corpo.append(_passo(i + 1, texto, seta + _texto(meio, y, [rotulo], FONTE_SUB, "var(--ink)", 600, ancora="middle")))
```

`_ciclo`:

```python
        corpo.append(_passo(i + 1, _frase(nos[i]), _seta(d)))
    corpo += [_passo(i + 1, _frase(no), _cartao(x, yy, w, h, no, no["rotulo"] == spec.get("destaque")))
              for i, ((x, yy), no) in enumerate(zip(pos, nos))]
```

`_linha_do_tempo`: o laço vira `for i, (q, no, y) in enumerate(zip(quando, nos, ys))`, e a pílula, o ponto e o cartão
vão num `corpo.append(_passo(i + 1, _frase(no), pilula + ponto + cartao))` (as três strings de hoje, nesta ordem).

`_pilha`:

```python
    def ordem(i, no):  # pilha: o de baixo entrou primeiro; fila: a frente entrou primeiro
        return (len(nos) - i, f"push: {no['rotulo']}") if modo == "pilha" else (i + 1, f"entra: {no['rotulo']}")

    corpo += [_passo(*ordem(i, no), _cartao(x, y, w, h, no, no["rotulo"] == spec.get("destaque")))
              for i, (y, no) in enumerate(zip(ys, nos))]
```

`_comparacao`: o título com o fio e os cartões de cada coluna vão num `_passo(j + 1, titulo, …)`, e a seta entre as
colunas vai em `_passo(2, _escrito(colunas[1]["titulo"], "titulo da coluna"), _seta(…))`.

`_arvore`: o galho do nó `i` vai em `galhos.append(_passo(i + 1, _frase(no), '<path class="fig-galho" …/>'))`, e o
cartão em `cartoes.append(_passo(i + 1, _frase(no), _cartao(…)))`.

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd SB && python3 -m pytest -q tests/test_passos.py tests/test_formatos.py tests/test_skill_md.py`
Esperado: todos PASSAM (o `_confere` dos formatos segue valendo: o `<g data-passo>` não tem transform).

---

### Task 5: cena marcada pelo agente

**Arquivos:**
- Alterar: `SB/scripts/cena.py` (função nova antes de `_cena`; `return` de `_cena`)
- Teste: `SB/tests/test_passos.py`

**Depende de:** Task 2

- [x] **Step 1: escrever os testes que falham**

```python
def _cena(abre, marcas=("1", "2")):
    corpo = "".join(f'<g data-passo="{m}"><rect x="10" y="{10 + 40 * i}" width="200" height="30" class="cartao"/>'
                    f'<text x="20" y="{30 + 40 * i}" class="sub">item {i}</text></g>' for i, m in enumerate(marcas))
    avisos = []
    saida = cena.expandir(f'{abre}<svg viewBox="0 0 300 100">{corpo}</svg></figure>', avisos, checar=lambda svg: [])
    m = re.search(r"""<figure class="fig fig-cena"(?: data-passos='([^']*)')?>""", saida)
    return (json.loads(html.unescape(m.group(1))) if m.group(1) else None), avisos


def test_cena_marcada_ganha_o_passo_a_passo():
    # Act
    frases, avisos = _cena("""<figure data-cena data-passos='["chega","sai"]'>""")
    # Assert
    assert frases == ["chega", "sai"] and avisos == []


def test_cena_sem_marcacao_fica_parada_sem_aviso():
    # Act
    frases, avisos = _cena("<figure data-cena>", marcas=())
    # Assert
    assert frases is None and avisos == []


@pytest.mark.parametrize("abre, marcas, achei", [
    ("""<figure data-cena data-passos='["a","b"]'>""", ("1", "3"), "achei 2 passos e 2 frases"),
    ("<figure data-cena>", ("1", "2"), "achei 2 passos e 0 frases"),
    ("""<figure data-cena data-passos='["a"]'>""", ("1", "2"), "achei 2 passos e 1 frases"),
])
def test_cena_mal_marcada_avisa_e_fica_parada(abre, marcas, achei):
    # Act
    frases, avisos = _cena(abre, marcas)
    # Assert
    assert frases is None
    assert avisos == ["cena sem passo a passo: marque data-passo de 1 a N e ponha em data-passos uma frase por "
                      f"passo ({achei})"]
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd SB && python3 -m pytest -q tests/test_passos.py -k cena`
Esperado: FALHAM a marcada (`frases` é `None`) e as três mal marcadas (`avisos == []`); a sem marcação já passa.

- [x] **Step 3: implementar o mínimo**

Em `SB/scripts/cena.py`, antes de `_cena`:

```python
def _passos(svg, bruto, avisos):
    """data-passos da figure montada; '' quando a cena fica parada (sem marcação, ou marcação que não fecha)."""
    numeros = sorted({int(n) for n in re.findall(r"""\sdata-passo\s*=\s*["'](\d+)["']""", svg)})
    if not numeros and bruto is None:
        return ""
    try:
        frases = json.loads(html.unescape(bruto or ""))
    except ValueError:
        frases = None
    ok = (numeros and numeros == list(range(1, len(numeros) + 1)) and isinstance(frases, list)
          and len(frases) == len(numeros) and all(isinstance(f, str) for f in frases))
    if not ok:
        avisos.append("cena sem passo a passo: marque data-passo de 1 a N e ponha em data-passos uma frase por passo "
                      f"(achei {len(numeros)} passos e {len(frases) if isinstance(frases, list) else 0} frases)")
        return ""
    return f" data-passos='{html.escape(json.dumps(frases, ensure_ascii=False))}'"
```

No fim de `_cena`:

```python
    passos = _passos(svg, attrs_figura.get("data-passos"), avisos)
    cap = f"<figcaption>{html.escape(texto)}</figcaption>" if texto else ""
    return f'<figure class="fig fig-cena"{passos}>{svg}{cap}</figure>'
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd SB && python3 -m pytest -q tests/test_passos.py tests/test_cena.py`
Esperado: todos PASSAM.

---

### Task 6: ensinar o agente (SKILL.md e blocos.md)

**Arquivos:**
- Alterar: `SB/SKILL.md` (fim do parágrafo "Figura quando ajuda." e do "Cena quando há metáfora.")
- Alterar: `SB/references/blocos.md` (seção "Cena": exemplo; seção "Figura": parágrafo novo antes dos exemplos)
- Teste: `SB/tests/test_skill_md.py`

**Depende de:** Tasks 4 e 5

- [x] **Step 1: escrever o teste que falha**

```python
def test_skill_e_blocos_ensinam_o_passo_a_passo(monkeypatch):
    # Arrange
    import cena
    monkeypatch.setattr(cena, "checar_svg", lambda svg: [])
    # Act
    saida, avisos = figura.expandir(BLOCOS)
    # Assert
    assert '"passos":[' in BLOCOS and 'data-passo="1"' in BLOCOS and "▶ passo a passo" in SKILL
    assert re.search(r'<figure class="fig fig-cena" data-passos=', saida) and avisos == []
```

(`import re` no topo de `test_skill_md.py`, se ainda não houver.)

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd SB && python3 -m pytest -q tests/test_skill_md.py -k passo`
Esperado: FALHA em `'"passos":[' in BLOCOS`.

- [x] **Step 3: escrever o texto**

`SKILL.md`, no fim do parágrafo "Figura quando ajuda.":

```markdown
   Toda figura ganha **▶ passo a passo** na página: ponha em `"passos"` uma frase curta por passo (o que acontece
   ali, não o rótulo de novo); sem ela, a frase sai do rótulo e do `sub`.
```

No fim do parágrafo "Cena quando há metáfora.":

```markdown
   Para a cena andar no ▶, marque cada elemento com `data-passo="1"`, `"2"`… e ponha na figure
   `data-passos='["…","…"]'`, uma frase por passo; sem marcação ela fica parada.
```

`references/blocos.md`, seção "Figura", antes do primeiro exemplo:

```markdown
**Passo a passo.** Toda figura ganha "▶ passo a passo" na página: cada nó (fluxo, camadas, linha do tempo, ciclo,
árvore), mensagem (sequência), variável (memória), item na ordem em que entrou (pilha) ou coluna (comparação) é um
passo. `"passos":["…"]` dá a frase de cada um, na ordem; sem ela, a frase é o rótulo e o `sub`. Na impressão e no PDF,
a figura sai inteira.
```

No exemplo do `fluxo` da seção "Figura", acrescente
`"passos":["A request chega pela rota.","O middleware confere o login antes de tudo.","O controller responde."]`
(uma frase por nó do exemplo; ajuste a quantidade ao número de nós dele).

Na seção "Cena", acrescente à lista de regras:

```markdown
- passo a passo (opcional): `data-passo="1"`, `"2"`… em cada elemento e `data-passos='["…"]'` na figure, uma frase
  por passo, de 1 a N sem pular número;
```

E, no exemplo, ponha `data-passos='["O garçom (a pilha) atende uma chamada por vez.","O que demora vai para a cozinha e o garçom segue.","Pronto, o callback espera no balcão até a pilha esvaziar."]'`
na `<figure data-cena …>`, e `data-passo="1"` nas linhas da zona PILHA (rect da zona até "1 coisa por vez"),
`data-passo="2"` nas da COZINHA e na seta `M152 70H176`, e `data-passo="3"` nas do BALCÃO e na seta `M260 182V206`.

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd SB && python3 -m pytest -q tests/test_skill_md.py tests/test_passos.py`
Esperado: todos PASSAM.

## Ajustes durante a execução

- **2026-12-19** — base da revisão final: cópia da skill em `<scratchpad>/sb-base` (a skill vive fora do git). A ficha também carrega `theme.JS`, então ganha o ▶ (o spec falava só do tópico); mantido.
- **2026-12-19** — Task 1: o SVG tem `xmlns`, então o helper do teste procura `data-passo` em qualquer elemento (não só `g`); mais um teste antigo (`test_figura.py:30`) esperava a figure sem atributo. Task 2: o teste esperava o ▶ escondido depois do ✕; o certo é ele voltar (`hidden` falso). Fotos claro/escuro/PDF: passo atual destacado, futuro apagado e legível, PDF completo e sem barra — suposição validada.
- **2026-12-19** — Task 4: o import multilinha de `formatos.py` virou `from figura import (…)` em duas linhas. Task 6: o exemplo do fluxo em blocos.md ganhou 4 frases (o exemplo tem 4 nós).
- **2026-12-19** — code review (2 achados, corrigidos com teste): o ▶ e o ✕ somem ao clicar e o foco caía na página, sem as setas; agora o foco vai para o próximo controle (ou para a figura nas pontas, com o botão desativado) e volta ao ▶ no ✕, e o teste aperta a tecla onde o foco está. Teste novo confere o player e o CSS de impressão na página gerada. Suíte 189 verdes; fotos finais da cena e do ciclo no passo 2, claro e escuro.
