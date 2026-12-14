# Plano de implementação — sw-study-buddy: casca comum em todas as páginas

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** painel, tópico e as 7 fichas passam a usar a mesma barra lateral (variação 1 "Um menu só"), com a cor
do tema, e as fichas aparecem numa vista nova do painel, **Material**.

**Arquitetura:** um módulo novo, `scripts/casca.py` (mais `casca.css` e `casca.js`), monta a barra. Os três geradores
(`painel.py`, `build_study_page.py`, `build_ficha.py`) a chamam. O `painel.js` deixa de desenhar a barra e passa a
navegar pelo `location.hash`. Um `scripts/regerar.py` reescreve as páginas antigas de um tema com a casca nova.

**Stack:** Python 3 (stdlib), HTML, CSS e JS sem framework, pytest.

**Onde:** cada caminho deste plano é relativo a `~/.claude/skills/sw-study-buddy/` (a cópia local, que tem as
mudanças de 2026-12-13 ainda não publicadas). Rode os comandos de lá: `cd ~/.claude/skills/sw-study-buddy`. Só a
Task 8 mexe no repositório do marketplace.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Uma casca: `class="casca` só em `casca.py` | Task 7, Step 1 (grep nos 5 arquivos = 0) |
| Nada estoura em 320, 390, 768, 1280 e 1920 px | Task 7, Step 4 (`scrollWidth <= innerWidth` em todas as páginas) |
| Regerar não perde conteúdo (texto do `.top`, nome, mtime) | Task 6, Step 1 (teste) e Task 7, Step 6 (tema de teste) |

**Risco primeiro:** a suposição de maior risco do spec é extrair o conteúdo de `<div class="top">` com divs
aninhadas. A Task 1 resolve isso com código que fica (a função `extrair_top` do `regerar.py`). O risco médio
(hash abrindo a vista certa via `file://`) é conferido no navegador na Task 7.

---

### Task 1: extrair o conteúdo de uma ficha antiga (spike que fica)

**Arquivos:**
- Criar: `scripts/regerar.py`
- Teste: `tests/test_regerar.py`

**Depende de:** nada

**Contrato que esta task publica:** `regerar.extrair_top(page: str) -> str | None`. Devolve o miolo de
`<div class="top">…</div>`, contando as divs aninhadas e sem os `id="sec-N"` dos `<h3>`, ou `None` quando não há.

Deu certo se o fragmento sai idêntico ao que entrou, mesmo com divs aninhadas e `&lt;div&gt;` dentro de código.
Se falhar (alguma ficha real com `<div` em lugar que não é tag), o `regerar.py` passa a exigir o `.src.html` e só
lista as fichas sem ele: o resto do plano não muda.

- [x] **Step 1: escrever os testes que falham**

```python
# tests/test_regerar.py
import build_ficha
import regerar

FRAG = ('<h3>Ideia</h3><p>Um texto.</p><div class="callout"><div class="body"><p>Aninhada</p></div></div>'
        '<details class="flashcard"><summary>Pergunta?</summary><div class="body"><p>Resposta.</p></div></details>'
        '<h3>Código</h3><pre><code>&lt;div&gt; não é tag</code></pre>')


def test_extrai_o_conteudo_inteiro_mesmo_com_divs_aninhadas(tmp_path):
    # Arrange
    build_ficha.build("explicar", "O que é X?", FRAG, str(tmp_path), "", "#2f6bf0")
    page = (tmp_path / "explicacoes" / "o-que-e-x.html").read_text(encoding="utf-8")
    # Act
    conteudo = regerar.extrair_top(page)
    # Assert
    assert conteudo == FRAG


def test_pagina_sem_top_devolve_none():
    # Act / Assert
    assert regerar.extrair_top("<main><h1>X</h1><p>sem miolo</p></main>") is None


def test_top_sem_fechamento_devolve_none():
    # Act / Assert
    assert regerar.extrair_top('<div class="top"><div><p>cortado</p>') is None
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_regerar.py`
Esperado: FALHA com `ModuleNotFoundError: No module named 'regerar'`

- [x] **Step 3: escrever o mínimo que faz passar**

```python
#!/usr/bin/env python3
"""
Regera as páginas de um tema com a casca atual: os tópicos e o painel (build_study_page) e cada ficha
no mesmo arquivo, com a data original. Uso: python3 regerar.py --dir <tema>
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

ABRE = re.compile(r'<div class="top">')
DIV = re.compile(r"<(/?)div\b[^>]*>", re.I)


def extrair_top(page):
    """Miolo de <div class="top">…</div>, contando as divs aninhadas; None se não houver."""
    m = ABRE.search(page)
    if not m:
        return None
    nivel = 1
    for t in DIV.finditer(page, m.end()):
        nivel += -1 if t.group(1) else 1
        if nivel == 0:
            return re.sub(r'<h3 id="sec-\d+"', "<h3", page[m.end():t.start()])
    return None
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_regerar.py`
Esperado: `3 passed`

- [x] **Step 5: conferir em fichas reais, se houver**

Rode:
```bash
find ~/.claude/study-buddy -path '*/*/*.html' ! -name '*.src.html' ! -name 'estudo.html' ! -name 'topico-*.html' \
  | while read f; do python3 -c "import sys; sys.path.insert(0,'scripts'); import regerar; \
print('ok ' if regerar.extrair_top(open(sys.argv[1], encoding='utf-8').read()) is not None else 'SEM ', sys.argv[1])" "$f"; done
```
Esperado: toda linha começa com `ok`, ou nenhuma linha (o tema real ainda não tem fichas). Uma linha `SEM` cai na
saída descrita acima e vai para "Ajustes durante a execução".

---

### Task 2: a casca (`casca.py`, `casca.css`, `casca.js`)

**Arquivos:**
- Criar: `scripts/casca.py`
- Criar: `scripts/casca.css`
- Criar: `scripts/casca.js`
- Teste: `tests/test_casca.py`

**Depende de:** nada

**Contrato que esta task publica:**
- `casca.barra(tema: dict, ativo: str | None, lado: str, raiz: str) -> str`: o `<aside class="casca">`. Com
  `ativo=None` sai a casca enxuta (marca, `lado` e botão de tema, sem menu nem dias/XP); `tema` então só precisa de
  `titulo` e `nivel`.
- `casca.tema_de(d: str) -> dict | None`: lê `<d>/meta.json` e devolve `titulo`, `nivel`, `accent`, `feitos`,
  `total`, `streak`, `xp`, `dues`; `None` sem `meta.json` legível.
- `casca.cor(v) -> str`: a cor se for hex válido, senão `casca.COR_PADRAO`.
- `casca.copiar(itens: list[tuple[str, str]]) -> str`: botões que copiam o pedido pro chat (usam `sbcopy` do `theme.JS`).
- `casca.CSS` (texto do `casca.css`) e `casca.JS` (`<script>` com o `casca.js`).
- Classes da página: `.c-app` (grade barra + miolo) e `.c-miolo` (o conteúdo).

- [x] **Step 1: escrever os testes que falham**

```python
# tests/test_casca.py
import casca

TEMA = {"titulo": "Rust do zero", "nivel": "Iniciante", "accent": "#2f6bf0", "feitos": 1, "total": 3,
        "streak": 1, "xp": 10, "dues": ["2026-03-02"]}


def test_menu_tem_os_sete_itens_e_so_o_ativo_marcado():
    # Act
    barra = casca.barra(TEMA, "trilha", "", "")
    # Assert
    assert barra.count('class="c-m"') == 7
    assert barra.count('aria-current="page"') == 1
    assert 'data-ir="trilha" aria-current="page"' in barra


def test_links_do_menu_usam_a_raiz():
    # Act
    barra = casca.barra(TEMA, "material", "", "../")
    # Assert
    assert 'href="../estudo.html#material"' in barra and 'href="../estudo.html#painel"' in barra


def test_sem_ativo_sai_a_casca_enxuta():
    # Act
    barra = casca.barra({"titulo": "JavaScript", "nivel": "Explicação"}, None, "<p>índice</p>", "")
    # Assert
    assert '<aside class="casca enxuta">' in barra
    assert 'class="c-m"' not in barra and "XP" not in barra
    assert "<p>índice</p>" in barra and "data-tema" in barra and "JavaScript" in barra


def test_revisoes_levam_as_datas_para_o_js_contar():
    # Act
    barra = casca.barra(TEMA, "painel", "", "")
    # Assert
    assert 'data-venc="[&quot;2026-03-02&quot;]"' in barra
    assert "1 dia · 10 XP" in barra and "1/3" in barra


def test_titulo_do_tema_sai_escapado():
    # Act
    barra = casca.barra(dict(TEMA, titulo="<b>x</b>"), "painel", "", "")
    # Assert
    assert "&lt;b&gt;x&lt;/b&gt;" in barra and "<b>x</b>" not in barra


def test_tema_de_le_o_retrato_do_meta(tema):
    # Act
    t = casca.tema_de(str(tema))
    # Assert
    assert t == {"titulo": "Rust do zero", "nivel": "Iniciante", "accent": "#2f6bf0", "feitos": 1, "total": 3,
                 "streak": 1, "xp": 10, "dues": ["2026-03-02"]}


def test_tema_de_sem_meta_ou_quebrado_e_none(tmp_path):
    # Act / Assert
    assert casca.tema_de(str(tmp_path)) is None
    (tmp_path / "meta.json").write_text("{quebrado", encoding="utf-8")
    assert casca.tema_de(str(tmp_path)) is None


def test_cor_que_nao_e_hex_vira_a_padrao():
    # Act / Assert
    assert casca.cor("red;}body{") == casca.COR_PADRAO
    assert casca.cor("#6d5ce7") == "#6d5ce7"


def test_copiar_escapa_o_pedido():
    # Act
    botoes = casca.copiar([("Praticar", 'Me dá "exercícios" <já>')])
    # Assert
    assert botoes.count("<button") == 1
    assert "copiar pro chat" in botoes and "<já>" not in botoes
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_casca.py`
Esperado: FALHA com `ModuleNotFoundError: No module named 'casca'`

- [x] **Step 3: escrever `scripts/casca.py`**

```python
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
```

- [x] **Step 4: escrever `scripts/casca.js`**

```js
(() => {
  // revisões vencidas contadas pela data do navegador, como o painel faz
  const d = new Date();
  const hoje = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  document.querySelectorAll('.casca [data-venc]').forEach(el => {
    const n = JSON.parse(el.dataset.venc).filter(x => x <= hoje).length;
    el.textContent = n; el.hidden = !n;
  });
  document.addEventListener('click', ev => {
    if (!ev.target.closest('.casca [data-tema]')) return;
    const h = document.documentElement, escuro = h.dataset.theme !== 'dark';
    if (escuro) h.dataset.theme = 'dark'; else delete h.dataset.theme;
    try { localStorage.setItem('sb-theme', escuro ? 'dark' : 'light'); } catch (e) { /* sem localStorage */ }
  });
})();
```

- [x] **Step 5: escrever `scripts/casca.css`** (portado da variação 1 do mockup, com prefixo `c-` para não colidir com o painel)

```css
  .c-app { display: grid; grid-template-columns: 284px minmax(0, 1fr); min-height: 100vh;
    background: radial-gradient(900px 480px at 92% -10%, var(--accent-wash), transparent 56%), linear-gradient(180deg, var(--bg), var(--bg2)); }
  .c-miolo { min-width: 0; width: 100%; max-width: none; }
  .casca { position: sticky; top: 16px; align-self: start; display: flex; flex-direction: column; gap: 14px; margin: 16px 0 16px 16px;
    padding: 18px 12px; max-height: calc(100vh - 32px); overflow: auto; background: var(--surface); border: 1px solid var(--line);
    border-radius: 22px; box-shadow: 0 10px 30px rgba(var(--shadow), .07); font-family: var(--display); color: var(--ink); }
  .casca .ico { flex: none; }
  .casca .c-marca { display: flex; align-items: center; gap: 10px; min-width: 0; padding: 0 8px 6px; }
  .casca .c-marca div { min-width: 0; }
  .casca .c-marca b { display: block; font: 700 15px/1.25 var(--display); overflow-wrap: anywhere; }
  .casca .c-marca small { display: block; font: 500 12px/1.4 var(--display); color: var(--muted); }
  .casca .c-logo { width: 36px; height: 36px; border-radius: 11px; display: grid; place-items: center; flex: none;
    background: var(--accent-base); color: #fff; font: 800 13px var(--display); }
  .casca .c-menu { display: grid; gap: 2px; padding-bottom: 14px; border-bottom: 1px solid var(--line); }
  .casca .c-m { display: flex; align-items: center; gap: 10px; padding: 10px 12px; border-radius: 12px; font: 600 15px var(--display);
    color: var(--ink-soft); text-decoration: none; }
  .casca .c-m:hover { background: var(--tint); color: var(--ink); }
  .casca .c-m em { margin-left: auto; font: 600 11px var(--display); font-style: normal; color: var(--muted); }
  .casca .c-m .c-venc { color: #fff; background: var(--warn); border-radius: 99px; padding: 1px 7px; }
  .casca .c-m[aria-current="page"] { background: var(--accent-base); color: #fff; box-shadow: 0 8px 18px color-mix(in oklab, var(--accent-base), transparent 70%); }
  .casca .c-m[aria-current="page"] em:not(.c-venc) { color: rgba(255, 255, 255, .85); }
  .casca .c-parte { margin: 0 0 8px; padding: 0 12px; font: 700 11px/1.5 var(--display); text-transform: uppercase; letter-spacing: .07em; color: var(--muted); }
  .casca .c-lista { list-style: none; margin: 0; padding: 0; display: grid; gap: 2px; }
  .casca .c-ix { display: block; padding: 7px 12px; border-radius: 10px; color: var(--ink-soft); text-decoration: none; font-size: 14px; line-height: 1.4; }
  .casca .c-ix:hover { background: var(--tint); color: var(--ink); }
  .casca .c-ix.active { color: var(--accent-dk); background: var(--accent-wash); font-weight: 700; }
  .casca .c-tr { display: grid; grid-template-columns: 26px minmax(0, 1fr); gap: 8px; padding: 8px 12px; border-radius: 10px;
    color: var(--ink-soft); text-decoration: none; font-size: 14px; line-height: 1.4; }
  .casca .c-tr i { font: 700 12px/1.6 var(--display); font-style: normal; color: var(--muted); }
  .casca a.c-tr:hover { background: var(--tint); }
  .casca .c-tr.done i { color: var(--done); }
  .casca .c-tr.atual { background: var(--accent-wash); color: var(--ink); font-weight: 700; }
  .casca .c-tr.atual i { color: var(--accent-dk); }
  .casca .c-pe { margin-top: auto; display: grid; gap: 10px; padding: 12px 8px 0; border-top: 1px solid var(--line); }
  .casca.enxuta .c-pe { border-top: 0; padding-top: 0; }
  .casca .c-fogo { display: inline-flex; align-items: center; gap: 8px; font: 600 13px var(--display); color: var(--ink-soft); }
  .casca .c-fogo .ico { color: var(--warn); }
  .casca .c-tema { display: flex; align-items: center; gap: 8px; width: 100%; border: 1px solid var(--line); background: var(--surface);
    border-radius: 12px; padding: 9px 12px; cursor: pointer; font: 600 13px var(--display); color: var(--ink-soft); text-align: left; }
  .casca .c-tema:hover { border-color: var(--accent); color: var(--ink); }
  .casca .c-l-claro, html[data-theme="dark"] .casca .c-l-escuro { display: none; }
  html[data-theme="dark"] .casca .c-l-claro { display: inline; }
  .casca a:focus-visible, .casca button:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }

  /* botões de copiar pro chat (tópico e fichas) */
  .cta { margin: 48px 0 0; padding: 22px; border: 1px solid var(--line); border-radius: 20px; background: var(--surface); }
  .cta .lbl { font: 600 12px/1.4 var(--display); letter-spacing: .07em; text-transform: uppercase; color: var(--muted); margin-bottom: 12px; }
  .cta .row { display: flex; flex-wrap: wrap; gap: 10px; }
  .cta button { display: inline-flex; flex-direction: column; align-items: flex-start; gap: 2px; min-height: 44px; padding: 11px 18px; border-radius: 11px;
    cursor: pointer; font: 700 15px var(--display); color: var(--ink); background: var(--surface); border: 1px solid var(--line); transition: border-color .15s, background .15s; }
  .cta button:hover { border-color: var(--accent); }
  .cta button:first-child { background: var(--accent-base); border-color: transparent; color: #fff; }
  .cta button:first-child:hover { background: var(--accent-dk); }
  .cta button small { font: 500 11px var(--display); opacity: .75; }
  .cta button .copied { opacity: 1; font-weight: 700; }

  @media (max-width: 860px) {
    .c-app { grid-template-columns: minmax(0, 1fr); }
    .casca { position: static; max-height: none; margin: 12px; }
    .casca .c-menu { grid-template-columns: repeat(auto-fit, minmax(118px, 1fr)); }
  }
  @media (prefers-reduced-motion: reduce) { .casca *, .cta * { transition: none !important; } }
```

- [x] **Step 6: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_casca.py`
Esperado: `9 passed`

---

### Task 3: o painel usa a casca, navega pelo hash e ganha a vista Material

**Arquivos:**
- Alterar: `scripts/painel.py:1-50` (imports, `PAGINA`, `render`) e `scripts/painel.py:88-144` (`dados`)
- Alterar: `scripts/build_ficha.py:130-140` (constantes, mais `ler_meta`)
- Alterar: `scripts/painel/painel.js:22-30` (estado `S`), `:179-186` (nova `pMaterial`), `:207-300` (barra, navegação, eventos)
- Alterar: `scripts/painel/painel.css:122-393` (tira a barra antiga, adiciona `.mat`)
- Teste: `tests/test_painel.py`

**Depende de:** Task 2

**Contrato que esta task publica:**
- `painel.material(d: str) -> list[dict]` com `tipo`, `rotulo`, `titulo`, `data` (`AAAA-MM-DD`), `href`, da mais nova
  para a mais antiga; `painel.dados()` passa a ter as chaves `material` e `casca`.
- `build_ficha.ler_meta(page: str, caminho: str) -> dict` com `titulo` e `criado`.
- `build_ficha.META_RE`: a regex da `<meta name="sb-ficha">`.

- [x] **Step 1: escrever os testes que falham** (acrescentar ao fim de `tests/test_painel.py`; `import os` e
  `from datetime import datetime` no topo)

```python
def test_painel_vem_com_a_casca_e_painel_ativo(tema):
    # Act
    pagina = painel.render(painel.dados(str(tema), HOJE), "#2f6bf0")
    # Assert
    assert '<aside class="casca">' in pagina and 'class="c-app"' in pagina
    assert 'data-ir="painel" aria-current="page"' in pagina
    assert 'class="b-nav"' not in pagina


def test_material_lista_fichas_da_mais_nova_e_ignora_src(tema):
    # Arrange
    (tema / "explicacoes").mkdir()
    (tema / "explicacoes" / "x.html").write_text(
        '<meta name="sb-ficha" content="{&quot;titulo&quot;: &quot;O que é X?&quot;, &quot;criado&quot;: &quot;2026-03-04&quot;}"><h1>outro</h1>',
        encoding="utf-8")
    (tema / "explicacoes" / "x.src.html").write_text("<h3>fonte</h3>", encoding="utf-8")
    (tema / "praticas").mkdir()
    antiga = tema / "praticas" / "y.html"
    antiga.write_text("<h1>Treino &amp; prova</h1>", encoding="utf-8")
    ts = datetime(2026, 3, 1, 12).timestamp()
    os.utime(antiga, (ts, ts))
    # Act
    m = painel.dados(str(tema), HOJE)["material"]
    # Assert
    assert [(x["tipo"], x["rotulo"], x["titulo"], x["data"], x["href"]) for x in m] == [
        ("explicar", "Explicação", "O que é X?", "2026-03-04", "explicacoes/x.html"),
        ("praticar", "Prática", "Treino & prova", "2026-03-01", "praticas/y.html")]


def test_tema_sem_fichas_tem_material_vazio(tema):
    # Act / Assert
    assert painel.dados(str(tema), HOJE)["material"] == []


def test_js_navega_pelo_hash_e_tem_a_vista_material():
    # Arrange
    import os as _os
    js = open(_os.path.join(_os.path.dirname(painel.__file__), "painel", "painel.js"), encoding="utf-8").read()
    # Act / Assert
    assert "location.hash" in js and "history.replaceState" in js and "hashchange" in js
    assert "material: pMaterial" in js
    assert "b-nav" not in js and "data-tema" not in js
```

E troque, em `test_js_e_css_do_painel_estao_na_pagina`, a linha `assert ".b-grade" in pagina and ".b-nav" in pagina` por:

```python
    assert ".b-grade" in pagina and ".c-app" in pagina and ".casca" in pagina
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_painel.py`
Esperado: FALHA nos 5 testes acima (`KeyError: 'material'` e asserts de `casca`/`b-nav`)

- [x] **Step 3: `build_ficha.py` ganha `ler_meta`** (logo depois de `SUBDIR = {...}`; acrescente `from datetime import date`
  aos imports)

```python
META_RE = re.compile(r'<meta name="sb-ficha" content="([^"]*)">')


def ler_meta(page, caminho):
    """Título e data de criação de uma ficha gerada; a ficha antiga, sem a meta, usa o <h1> e a data do arquivo."""
    m = META_RE.search(page)
    if m:
        return json.loads(html.unescape(m.group(1)))
    h1 = re.search(r"<h1>(.*?)</h1>", page, re.S)
    titulo = html.unescape(re.sub(r"<[^>]+>", "", h1.group(1))).strip() if h1 else os.path.basename(caminho)
    return {"titulo": titulo, "criado": date.fromtimestamp(os.path.getmtime(caminho)).isoformat()}
```

- [x] **Step 4: `painel.py`: barra, Material e retrato do tema**

Imports: acrescente `import build_ficha` e `import casca` depois de `import theme`, e troque `COR_PADRAO = "#2f6bf0"`
por `COR_PADRAO = casca.COR_PADRAO`.

Troque o miolo de `PAGINA` (de `<style>%%TOKENS%%` até o fim) por:

```python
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
```

Em `render`, acrescente ao dicionário `trocas`:

```python
              "%%CASCA_CSS%%": casca.CSS, "%%CASCA_JS%%": casca.JS,
              "%%BARRA%%": casca.barra(d["casca"], "painel", "", ""),
```

Acrescente a função `material` antes de `dados`:

```python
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
```

No `return` de `dados`, acrescente as duas chaves depois de `"glossario": [...]`:

```python
        "material": material(d),
        "casca": casca.tema_de(d),
```

- [x] **Step 5: `painel.js`: tirar a barra, navegar pelo hash, vista Material**

1. No estado (linha 22), troque `glo: '' }` por `glo: '', mat: '', matTipo: 'todos' }`.
2. Depois de `pGlossario` (linha 186), acrescente:

```js
  function pMaterial() {
    const itens = D.material, tipos = [...new Set(itens.map(x => x.tipo))];
    const q = S.mat.trim().toLowerCase();
    const vis = itens.filter(x => (S.matTipo === 'todos' || x.tipo === S.matTipo) && (!q || x.titulo.toLowerCase().includes(q)));
    const chip = (id, rot) => `<button class="chip-f ${S.matTipo === id ? 'on' : ''}" data-mat-tipo="${esc(id)}">${esc(rot)}</button>`;
    return `<header class="pg-h"><span class="eyebrow">Material</span><h1>${itens.length} ficha${itens.length === 1 ? '' : 's'}</h1><p>Explicações, práticas, flashcards, resumos, mapas e provas deste tema, da mais nova para a mais antiga.</p></header>
    ${itens.length ? `<div class="filtros">${chip('todos', 'Todas')}${tipos.map(t => chip(t, itens.find(x => x.tipo === t).rotulo)).join('')}<label class="busca">${LUPA}<input type="search" data-mat placeholder="Buscar ficha" aria-label="Buscar ficha" value="${esc(S.mat)}"></label></div>` : ''}
    ${vis.length ? `<ul class="mat">${vis.map(x => `<li><a href="${esc(x.href)}"><span class="mat-tipo">${esc(x.rotulo)}</span><b>${esc(x.titulo)}</b><time>${esc(dataCurta(x.data))}</time></a></li>`).join('')}</ul>`
      : `<div class="vw-vazio"><b>0</b><span>${itens.length ? `Nenhuma ficha com "${esc(S.mat)}".` : 'As fichas entram aqui quando você pede uma explicação, uma prática ou uma prova.'}</span></div>`}`;
  }
```

3. Apague da linha `const ICO = {` (207) até a linha que termina em `<div class="toast" role="status" aria-live="polite"></div>`;`
   (228), o que leva junto `ICO`, `ico`, `ABAS` e `sub`, que só a barra usava, e ponha no lugar:

```js
  const APP = document.getElementById('app');
  APP.innerHTML = `${['painel', 'trilha', 'revisoes', 'provas', 'diario', 'glossario', 'material', 'topico'].map(p => `<main class="pane pg" data-pane="${p}" hidden></main>`).join('')}
    <div class="modal-slot"></div><div class="toast" role="status" aria-live="polite"></div>`;
```

4. Em `const PAG = {...}`, acrescente `material: pMaterial, ` antes de `topico: pTopico`.
5. Em `render(foco)`, troque a linha do `aria-current` e as 4 linhas `q('[data-conta=...` por:

```js
    const aba = S.vista === 'topico' ? 'trilha' : S.vista;
    document.querySelectorAll('.casca [data-ir]').forEach(b => b.setAttribute('aria-current', b.dataset.ir === aba ? 'page' : 'false'));
```

6. Troque `function ir(v) { S.vista = v; ...` por:

```js
  function ir(v) { S.vista = v; history.replaceState(null, '', '#' + v); q('.modal-slot').innerHTML = ''; render(); window.scrollTo({ top: 0 }); }
```

7. No listener de `input`, acrescente:

```js
    if (ev.target.matches('[data-mat]')) { S.mat = ev.target.value; render('[data-mat]'); }
```

8. No listener de `click` do `APP`, apague o bloco `if (el('[data-tema]')) { ... render(); return; }` (o tema agora é do
   `casca.js`) e acrescente, antes de `if (el('[data-virar]'))`:

```js
    if ((x = el('[data-mat-tipo]'))) { S.matTipo = x.dataset.matTipo; render(); return; }
```

9. Troque a linha `render();` que vem antes do bloco de live-reload por:

```js
  // o menu da casca mora fora do #app: no painel ele troca a vista por dentro e grava o hash
  document.addEventListener('click', ev => {
    const a = ev.target.closest('.casca a[data-ir]');
    if (a && PAG[a.dataset.ir]) { ev.preventDefault(); ir(a.dataset.ir); }
  });
  addEventListener('hashchange', () => { const v = location.hash.slice(1); if (PAG[v] && v !== 'topico' && v !== S.vista) ir(v); });
  const inicial = location.hash.slice(1);
  if (PAG[inicial] && inicial !== 'topico') S.vista = inicial;
  render();
```

Confira que nada mais usava o que saiu: `grep -nE "\bico\(|ABAS|\bsub\b|data-conta" scripts/painel/painel.js` não devolve linha.

- [x] **Step 6: `painel.css`: tirar a barra antiga e acrescentar o Material**

Rode este script (apaga só as regras da barra antiga e põe o painel em uma coluna, porque a grade agora é a `.c-app`):

```bash
python3 - <<'EOF'
import re
p = "scripts/painel/painel.css"
linhas = open(p, encoding="utf-8").read().split("\n")
velha = re.compile(r"^\s*(\.b-nav|\.b-marca|\.b-abas|\.b-aba|\.b-fogo|\.b-tema|nav \[data-ir\])")
saida, pulando = [], False
for l in linhas:
    if pulando or velha.match(l):
        pulando = "}" not in l  # regra em várias linhas: apaga até a linha que fecha a chave
        continue
    saida.append(l)
s = "\n".join(saida)
s = s.replace("  .app-bento { grid-template-columns: 250px minmax(0, 1fr); grid-template-rows: none; }",
              "  .app-bento { grid-template-columns: minmax(0, 1fr); grid-template-rows: none; min-height: 0; background: none; }")
s = s.replace("  .app-bento > .pane.pg { max-width: 1320px; }", "  .app-bento > .pane.pg { max-width: none; }")
s += """
  .mat { list-style: none; margin: 0; padding: 0; display: grid; gap: 8px; }
  .mat a { display: grid; grid-template-columns: 120px minmax(0, 1fr) auto; gap: 14px; align-items: center; padding: 14px 16px; border-radius: 14px;
    background: var(--surface); border: 1px solid var(--line); color: var(--ink); text-decoration: none; }
  .mat a:hover { border-color: var(--accent); }
  .mat b { font-weight: 700; line-height: 1.4; }
  .mat time { font-size: 13px; color: var(--muted); white-space: nowrap; }
  .mat-tipo { justify-self: start; font: 700 11px var(--display); text-transform: uppercase; letter-spacing: .05em; padding: 3px 9px; border-radius: 99px;
    background: var(--accent-wash); color: var(--accent-dk); }
  @media (max-width: 860px) { .mat a { grid-template-columns: minmax(0, 1fr) auto; } .mat-tipo { grid-column: 1 / -1; } }
"""
open(p, "w", encoding="utf-8").write(s)
EOF
grep -c "b-nav\|b-aba\|b-fogo\|b-tema" scripts/painel/painel.css
```

Esperado: `0`. Se a troca de `.app-bento { grid-template-columns: 250px ...` não acontecer (linha com outro texto),
`grep -n "250px" scripts/painel/painel.css` mostra a linha e ela é trocada à mão pelo mesmo valor.

- [x] **Step 7: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_painel.py tests/test_casca.py tests/test_build.py`
Esperado: todos passam (`test_build.py` continua verde: o `estudo.html` ainda é o painel)

---

### Task 4: a página do tópico usa a casca

**Arquivos:**
- Alterar: `scripts/build_study_page.py:41-249` (`ROOT_EXTRA`, `LAYOUT`, `BODY`, `APOSTILA_JS`, `PAGE`, `_chips`, `_nav`) e `:252-356` (`build`)
- Teste: `tests/test_build.py`

**Depende de:** Task 2, Task 3

- [x] **Step 1: escrever os testes que falham** (acrescentar a `tests/test_build.py`; `import json` no topo)

```python
def _dois_topicos(tema):
    (tema / "topicos").mkdir()
    (tema / "topicos" / "01.html").write_text("<h3>Dono</h3><p>texto</p>", encoding="utf-8")
    (tema / "topicos" / "02.html").write_text("<p>outro</p>", encoding="utf-8")


def test_topico_usa_a_casca_com_trilha_ativa_e_o_modulo_na_lateral(tema):
    # Arrange
    _dois_topicos(tema)
    # Act
    build_study_page.build(str(tema))
    # Assert
    p = (tema / "topico-2.html").read_text(encoding="utf-8")
    assert '<aside class="casca">' in p
    assert 'data-ir="trilha" aria-current="page"' in p and 'href="estudo.html#painel"' in p
    assert 'class="c-tr done" href="topico-1.html"' in p and 'class="c-tr current atual" href="topico-2.html"' in p
    assert "Módulo 01: Fundamentos" in p and "Módulo 02" not in p
    assert "copiar pro chat" in p and "reader__bar" not in p


def test_topico_usa_a_cor_do_tema(tema):
    # Arrange
    meta = json.loads((tema / "meta.json").read_text(encoding="utf-8"))
    meta["accent"] = "#6d5ce7"
    (tema / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    _dois_topicos(tema)
    # Act
    build_study_page.build(str(tema))
    # Assert
    assert "accent-base:#6d5ce7;" in (tema / "topico-1.html").read_text(encoding="utf-8")
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_build.py`
Esperado: FALHA em `test_topico_usa_a_casca...` (`<aside class="casca">` ausente). O teste da cor pode já passar
hoje (o `accent` do `meta.json` já é lido); ele fica como guarda.

- [x] **Step 3: trocar a casca do tópico**

1. Imports: acrescente `import casca  # noqa: E402` depois de `import painel`.
2. Apague `ROOT_EXTRA`, `APOSTILA_JS`, `_chips` e `_nav`, e troque `LAYOUT`, `BODY` e `PAGE` por:

```python
LAYOUT = r"""
  .read{padding:40px clamp(20px,4vw,64px) 96px;}
  .top{animation:rise .5s cubic-bezier(.22,1,.36,1) both;}

  .paginate{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:52px 0 0;}
  .pg{display:flex;flex-direction:column;gap:5px;padding:20px 22px;border:1px solid var(--line);border-radius:20px;text-decoration:none;
    background:var(--surface);transition:border-color .16s,transform .16s;}
  .pg.next{align-items:flex-end;text-align:right;}
  a.pg:hover{border-color:color-mix(in oklab,var(--accent),transparent 50%);transform:translateY(-2px);}
  .pg.next:not(.empty):not(.teaser){background:var(--accent-base);border-color:transparent;}
  .pg.next:not(.empty):not(.teaser) .dir,.pg.next:not(.empty):not(.teaser) .tt{color:#fff;}
  .pg .dir{font:600 12px/1.4 var(--display);letter-spacing:.07em;text-transform:uppercase;color:var(--accent-dk);}
  .pg .tt{font-family:var(--display);font-weight:700;font-size:17px;color:var(--ink);letter-spacing:-.01em;}
  .pg.empty{opacity:.45;pointer-events:none;} .pg.teaser{cursor:default;} .pg.teaser .tt{color:var(--muted);}
  @media(max-width:600px){.paginate{grid-template-columns:1fr;}.pg.next{align-items:flex-start;text-align:left;}}
"""

BODY = r"""
<div class="c-app">
  %%BARRA%%
  <main class="c-miolo">
    <article class="read">
      <section class="top">%%CONTENT%%</section>
      %%PAGINATE%%
      <div class="cta"><div class="lbl">Perguntar no chat</div><div class="row">%%CTA%%</div></div>
    </article>
  </main>
</div>
"""

PERGUNTAS = [("Me explica de outro jeito", "Não entendi um trecho deste tópico — me explica de outro jeito."),
             ("Me dá um exercício pra fixar", "Me dá um exercício pra fixar este tópico."),
             ("Roda um exemplo pra mim", "Roda um exemplo deste tópico pra mim e mostra a saída.")]

PAGE = (
    theme.head("%%PTITLE%% — %%TITLE%%")
    + "\n<style>" + theme.TOKENS + theme.BASE + theme.BLOCKS + casca.CSS + LAYOUT
    + "</style>\n</head>\n<body>\n" + BODY + theme.JS + "\n" + casca.JS + "\n</body>\n</html>"
)


def _lado(grupo, have, atual):
    """A trilha do módulo do tópico aberto, para a parte da página na barra."""
    itens = []
    for t in grupo["topics"]:
        s = t["seq"]
        cls = f'c-tr {t["status"]}' + (" atual" if s == atual else "")
        rot = f'<i>{s:02d}</i><span>{html.escape(t["title"])}</span>'
        itens.append(f'<li><a class="{cls}" href="topico-{s}.html">{rot}</a></li>' if s in have
                     else f'<li><span class="{cls}" title="ainda não escrito">{rot}</span></li>')
    return (f'<p class="c-parte">Módulo {int(grupo["n"]):02d}: {html.escape(grupo["title"])}</p>'
            f'<ol class="c-lista">{"".join(itens)}</ol>')
```

3. Em `build(d)`:
   - no laço dos módulos, guarde o índice do grupo em cada tópico: troque
     `gt.append({"seq": seq, "title": t.get("title", ""), "status": t.get("status", "pending"), "mod": m.get("title", "")})`
     por `gt.append({"seq": seq, "title": t.get("title", ""), "status": t.get("status", "pending"), "mod": m.get("title", ""), "grupo": len(groups)})`;
   - apague `done`, `pct`, `today`, `gloss_n`, o bloco de `gpath` e o `chips = _chips(...)`;
   - troque `accent = meta.get("accent", DEFAULT_ACCENT)` por `accent = casca.cor(meta.get("accent"))` e apague `DEFAULT_ACCENT`;
   - acrescente `tema = casca.tema_de(d)` logo depois de `accent`;
   - troque `base = {...}` por `base = {"%%TITLE%%": title_esc, "%%ACCENT%%": accent, "%%CTA%%": casca.copiar(PERGUNTAS)}`;
   - dentro do laço das páginas, troque as linhas `repl["%%CRUMBMOD%%"] = ...` e `repl["%%NAV%%"] = _nav(groups, have, s)` por:

```python
        repl["%%BARRA%%"] = casca.barra(tema, "trilha", _lado(groups[t["grupo"]], have, s), "")
```

4. Atualize a docstring do topo: troque `(sidebar compartilhada,` por `(casca comum de casca.py,` e a frase
   `-> viram chips na sidebar (xp, streak, "revisões" vencidas).` por `-> viram o retrato da barra (dias, XP, revisões vencidas).`

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_build.py tests/test_painel.py`
Esperado: todos passam

- [x] **Step 5: conferir que nada do layout antigo sobrou**

Rode: `grep -n "reader__bar\|askpop\|_chips\|_nav(\|collapsed\|ROOT_EXTRA\|APOSTILA_JS" scripts/build_study_page.py`
Esperado: nenhuma linha

---

### Task 5: as fichas usam a casca, a cor do tema e o layout por tipo

**Arquivos:**
- Alterar: `scripts/build_ficha.py:28-121` (`LAYOUT`, `BODY`, `JS`, `PAGE`), `:159-192` (`_cta`), `:194-206` (`_glossario`), `:208-268` (`build` e CLI)
- Teste: `tests/test_ficha.py`

**Depende de:** Task 2, Task 3

**Contrato que esta task publica:** `build_ficha.build(kind, title, content, d, tema, accent, nome=None)`. Com
`nome`, reescreve esse arquivo em vez do `<slug>.html` (é o que o `regerar.py` usa). Toda ficha grava
`<meta name="sb-ficha">` com `titulo` e `criado`; ao reescrever, `criado` fica o da ficha existente.

- [x] **Step 1: escrever os testes que falham**

```python
# tests/test_ficha.py
import json
import os
import subprocess
import sys

import build_ficha

FRAG = "<h3>Ideia</h3><p>Um texto.</p><h3>Código</h3><pre><code>x = 1</code></pre>"
SCRIPT = os.path.join(os.path.dirname(build_ficha.__file__), "build_ficha.py")


def _ler(d, sub, nome):
    return (d / sub / nome).read_text(encoding="utf-8")


def _accent(tema, cor):
    meta = json.loads((tema / "meta.json").read_text(encoding="utf-8"))
    meta["accent"] = cor
    (tema / "meta.json").write_text(json.dumps(meta), encoding="utf-8")


def test_ficha_do_tema_usa_cor_e_nome_do_tema_com_material_ativo(tema):
    # Arrange
    _accent(tema, "#6d5ce7")
    # Act
    build_ficha.build("explicar", "O que é X?", FRAG, str(tema), "", "#2f6bf0")
    # Assert
    p = _ler(tema, "explicacoes", "o-que-e-x.html")
    assert "accent-base:#6d5ce7;" in p
    assert '<aside class="casca">' in p and "Rust do zero" in p
    assert 'data-ir="material" aria-current="page"' in p and 'href="../estudo.html#trilha"' in p


def test_prova_marca_provas_no_menu(tema):
    # Act
    build_ficha.build("exame", "Prova do módulo 1", '<div class="exam-score"><b>8/10</b></div>', str(tema), "", "#2f6bf0")
    # Assert
    assert 'data-ir="provas" aria-current="page"' in _ler(tema, "exames", "prova-do-modulo-1.html")


def test_sem_meta_sai_a_casca_enxuta_com_tema_e_cor_do_pedido(tmp_path):
    # Act
    build_ficha.build("explicar", "O que é X?", FRAG, str(tmp_path), "JavaScript", "#e0a24a")
    # Assert
    p = _ler(tmp_path, "explicacoes", "o-que-e-x.html")
    assert '<aside class="casca enxuta">' in p and 'class="c-m"' not in p
    assert "JavaScript" in p and "accent-base:#e0a24a;" in p


def test_duas_secoes_viram_o_indice_da_lateral(tmp_path):
    # Act
    build_ficha.build("explicar", "O que é X?", FRAG, str(tmp_path), "", "#2f6bf0")
    # Assert
    p = _ler(tmp_path, "explicacoes", "o-que-e-x.html")
    assert "Nesta página" in p and 'class="c-ix" href="#sec-1"' in p and 'class="c-ix" href="#sec-2"' in p


def test_reescrever_mantem_a_data_de_criacao(tmp_path):
    # Arrange
    (tmp_path / "explicacoes").mkdir()
    out = tmp_path / "explicacoes" / "o-que-e-x.html"
    out.write_text('<meta name="sb-ficha" content="{&quot;titulo&quot;: &quot;velho&quot;, &quot;criado&quot;: &quot;2026-03-01&quot;}">',
                   encoding="utf-8")
    # Act
    build_ficha.build("explicar", "O que é X?", FRAG, str(tmp_path), "", "#2f6bf0")
    # Assert
    assert build_ficha.ler_meta(out.read_text(encoding="utf-8"), str(out)) == {"titulo": "O que é X?", "criado": "2026-03-01"}


def test_nome_reescreve_o_mesmo_arquivo(tmp_path):
    # Act
    build_ficha.build("explicar", "O que é X?", FRAG, str(tmp_path), "", "#2f6bf0", nome="nome-antigo.html")
    # Assert
    assert sorted(os.listdir(tmp_path / "explicacoes")) == ["nome-antigo.html"]


def test_glossario_ganha_busca(tema):
    # Arrange
    (tema / "glossario.json").write_text(json.dumps([{"termo": "Ownership", "def": "Quem é o dono.", "topico": 1}]),
                                         encoding="utf-8")
    # Act
    build_ficha.build("glossario", "Glossário", build_ficha._glossario(str(tema)), str(tema), "", "#2f6bf0")
    # Assert
    p = _ler(tema, "glossario", "glossario.html")
    assert "data-glo-busca" in p and "Ownership" in p


def test_cli_no_tema_regera_o_painel_com_a_ficha_no_material(tema, tmp_path):
    # Arrange
    frag = tmp_path / "frag.html"
    frag.write_text(FRAG, encoding="utf-8")
    # Act
    subprocess.run([sys.executable, SCRIPT, "--kind", "explicar", "--title", "O que é X?", "--content", str(frag),
                    "--dir", str(tema)], check=True, capture_output=True)
    # Assert
    assert "explicacoes/o-que-e-x.html" in (tema / "estudo.html").read_text(encoding="utf-8")
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_ficha.py`
Esperado: FALHA (`casca` ausente, `nome` inesperado, sem `data-glo-busca`, sem `estudo.html`)

- [x] **Step 3: trocar `LAYOUT`, `BODY`, `JS` e `PAGE`**

Acrescente `import casca  # noqa: E402` depois de `import theme`. Troque os quatro blocos por:

```python
LAYOUT = r"""
  main.wrap{padding:44px clamp(20px,4vw,64px) 96px;animation:rise .5s cubic-bezier(.2,.7,.2,1) both;}
  main.wrap h1{font:800 clamp(30px,4.2vw,38px)/1.12 var(--display);letter-spacing:-.025em;margin:8px 0 26px;}

  main[data-kind="flashcards"] .top{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:16px;align-items:start;}
  main[data-kind="flashcards"] .top>:not(details.flashcard){grid-column:1/-1;}
  main[data-kind="flashcards"] details.flashcard{margin:0;min-height:180px;border-radius:18px;transition:background .25s,color .25s;}
  main[data-kind="flashcards"] details.flashcard[open]{background:var(--accent-base);border-color:transparent;color:#fff;}
  main[data-kind="flashcards"] details.flashcard[open] *{color:inherit;}
  main[data-kind="flashcards"] details.flashcard[open] .body{border-color:rgba(255,255,255,.25);}

  main[data-kind="exame"] .exam-score b{display:grid;place-items:center;flex:none;width:104px;height:104px;border-radius:50%;
    background:#fff;color:var(--accent-base);font-size:34px;}

  .g-busca{display:block;margin:0 0 6px;}
  .g-busca input{width:100%;max-width:420px;padding:11px 14px;border:1px solid var(--line);border-radius:12px;background:var(--surface);
    color:var(--ink);font:15px var(--body);}
  .g-busca input:focus{outline:2px solid var(--accent);outline-offset:1px;}
  @media(prefers-reduced-motion:reduce){main.wrap,details.flashcard{animation:none;transition:none;}}
"""

BODY = r"""
<div class="c-app">
  %%BARRA%%
  <main class="wrap c-miolo" data-kind="%%KINDKEY%%">
    <span class="eyebrow">%%KIND%%</span>
    <h1>%%TITLE%%</h1>
    <div class="top">%%CONTENT%%</div>
    <div class="cta"><div class="lbl">Continuar no chat</div><div class="row">%%CTA%%</div></div>
  </main>
</div>
"""

JS = (
    "<script>{const _tl={};document.querySelectorAll('.casca a.c-ix').forEach(a=>{_tl[a.getAttribute('href').slice(1)]=a;});"
    "if('IntersectionObserver' in window){const o=new IntersectionObserver(es=>{es.forEach(e=>{if(e.isIntersecting){"
    "Object.values(_tl).forEach(a=>a.classList.remove('active'));const a=_tl[e.target.id];if(a)a.classList.add('active');}});},"
    "{rootMargin:'-20% 0px -70% 0px',threshold:0});document.querySelectorAll('.top h3[id]').forEach(s=>o.observe(s));}"
    "const _g=document.querySelector('[data-glo-busca]');if(_g)_g.addEventListener('input',()=>{const q=_g.value.toLowerCase();"
    "document.querySelectorAll('.glosslist li').forEach(li=>{li.hidden=!li.textContent.toLowerCase().includes(q);});});}</script>"
)

PAGE = (
    theme.head("%%TITLE%% — Study Buddy") + "\n%%SBMETA%%"
    + "\n<style>" + theme.TOKENS + theme.BASE + theme.BLOCKS + casca.CSS + LAYOUT
    + "</style>\n</head>\n<body>\n" + BODY + theme.JS + "\n" + casca.JS + "\n" + JS + "\n</body>\n</html>"
)
```

- [x] **Step 4: `_cta` usa `casca.copiar` e o glossário ganha busca**

No fim de `_cta`, troque o `return "".join(...)` (as 5 linhas) por:

```python
    return casca.copiar(ctas.get(kind, ctas["explicar"]))
```

e apague a linha `items = ctas.get(kind, ctas["explicar"])`. Em `_glossario`, troque o `return` por:

```python
    busca = '<label class="g-busca"><input type="search" data-glo-busca placeholder="Buscar termo" aria-label="Buscar termo"></label>'
    return busca + f'<ul class="glosslist">{"".join(items)}</ul>'
```

- [x] **Step 5: `build` com a casca, a cor do tema, a meta e o `nome`**

Troque a função `build` inteira por:

```python
def build(kind, title, content, d, tema, accent, nome=None):
    sub = os.path.join(d, SUBDIR[kind])
    os.makedirs(sub, exist_ok=True)
    content, secs = _sections(content)

    lado = ""
    if len(secs) >= 2:
        toc = "".join(f'<li><a class="c-ix" href="#{sid}">{html.escape(txt)}</a></li>' for sid, txt in secs)
        lado = f'<p class="c-parte">Nesta página</p><ol class="c-lista">{toc}</ol>'

    retrato = casca.tema_de(d)
    if retrato:
        cor = retrato["accent"]
        barra = casca.barra(retrato, "provas" if kind == "exame" else "material", lado, "../")
    else:
        cor = casca.cor(accent)
        barra = casca.barra({"titulo": tema or "Study Buddy", "nivel": KIND_LABEL[kind]}, None, lado, "../")

    out = os.path.join(sub, nome or ("glossario.html" if kind == "glossario" else _slug(title) + ".html"))
    if os.path.isfile(out):
        with open(out, encoding="utf-8") as f:
            criado = ler_meta(f.read(), out)["criado"]
    else:
        criado = date.today().isoformat()
    sbmeta = html.escape(json.dumps({"titulo": title, "criado": criado}, ensure_ascii=False))

    page = PAGE
    for k, v in {
        "%%SBMETA%%": f'<meta name="sb-ficha" content="{sbmeta}">',
        "%%TITLE%%": html.escape(title),
        "%%ACCENT%%": cor,
        "%%KINDKEY%%": kind,
        "%%KIND%%": KIND_LABEL.get(kind, kind),
        "%%BARRA%%": barra,
        "%%CONTENT%%": content,
        "%%CTA%%": _cta(kind, title),
    }.items():
        page = page.replace(k, v)

    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print(out)
```

Apague `DEFAULT_ACCENT = "#2f6bf0"` e, no `argparse`, troque `default=DEFAULT_ACCENT` por `default=casca.COR_PADRAO`.
No fim do bloco `if __name__ == "__main__":`, depois de `build(...)`, acrescente:

```python
    if os.path.isfile(os.path.join(d, "meta.json")):
        import build_study_page  # aqui, e não no topo: build_study_page importa painel, que importa este módulo
        build_study_page.build(d)
```

Atualize a docstring do topo: troque `(theme.py)` por `(theme.py) e a casca comum (casca.py)`, e acrescente a linha
`Com meta.json no --dir, a cor e o nome vêm do tema e o painel é regerado; sem ele, casca enxuta com --tema/--accent.`

- [x] **Step 6: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_ficha.py tests/test_regerar.py tests/test_painel.py`
Esperado: todos passam (o teste da Task 1 continua verde com o formato novo)

---

### Task 6: `regerar.py` reescreve as fichas e as páginas do tema

**Arquivos:**
- Completar: `scripts/regerar.py` (criado na Task 1)
- Teste: `tests/test_regerar.py`

**Depende de:** Task 1, Task 4, Task 5

**Contrato que esta task publica:** `regerar.regerar(d: str) -> list[str]` (as fichas puladas) e o CLI
`python3 scripts/regerar.py --dir <tema>`.

- [x] **Step 1: escrever os testes que falham** (acrescentar a `tests/test_regerar.py`; `import os`, `import re` e
  `from datetime import datetime` no topo)

```python
FRAG_IDS = ('<h3 id="sec-1">Ideia</h3><p>Um texto.</p><div class="callout"><div class="body"><p>Aninhada</p></div></div>'
            '<h3 id="sec-2">Código</h3><pre><code>x = 1</code></pre>')
TS = datetime(2026, 3, 1, 12).timestamp()


def _texto_top(page):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", regerar.extrair_top(page))).strip()


def _ficha_antiga(tema, nome, top=True):
    (tema / "explicacoes").mkdir(exist_ok=True)
    f = tema / "explicacoes" / nome
    miolo = f'<div class="top">{FRAG_IDS}</div>' if top else "<p>sem miolo</p>"
    f.write_text(f'<html><body><main class="wrap"><h1>O que é X?</h1>{miolo}</main></body></html>', encoding="utf-8")
    os.utime(f, (TS, TS))
    return f


def test_regerar_preserva_texto_nome_e_data(tema):
    # Arrange
    antiga = _ficha_antiga(tema, "nome-antigo.html")
    antes = _texto_top(antiga.read_text(encoding="utf-8"))
    # Act
    pulados = regerar.regerar(str(tema))
    # Assert
    depois = antiga.read_text(encoding="utf-8")
    assert pulados == []
    assert _texto_top(depois) == antes
    assert '<aside class="casca">' in depois and depois.count('id="sec-1"') == 1
    assert os.path.getmtime(antiga) == TS
    assert sorted(os.listdir(tema / "explicacoes")) == ["nome-antigo.html"]
    assert build_ficha.ler_meta(depois, str(antiga))["criado"] == "2026-03-01"


def test_regerar_prefere_o_src(tema):
    # Arrange
    antiga = _ficha_antiga(tema, "x.html")
    (tema / "explicacoes" / "x.src.html").write_text("<h3>Nova</h3><p>Do fonte.</p>", encoding="utf-8")
    # Act
    regerar.regerar(str(tema))
    # Assert
    assert _texto_top(antiga.read_text(encoding="utf-8")) == "Nova Do fonte."


def test_ficha_sem_top_nem_src_e_pulada_sem_mexer(tema):
    # Arrange
    sem = _ficha_antiga(tema, "sem.html", top=False)
    original = sem.read_bytes()
    # Act
    pulados = regerar.regerar(str(tema))
    # Assert
    assert pulados == [str(sem)] and sem.read_bytes() == original


def test_regerar_refaz_topicos_e_painel(tema):
    # Arrange
    (tema / "topicos").mkdir()
    (tema / "topicos" / "01.html").write_text("<p>texto</p>", encoding="utf-8")
    # Act
    regerar.regerar(str(tema))
    # Assert
    assert '<aside class="casca">' in (tema / "topico-1.html").read_text(encoding="utf-8")
    assert '<aside class="casca">' in (tema / "estudo.html").read_text(encoding="utf-8")
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_regerar.py`
Esperado: FALHA com `AttributeError: module 'regerar' has no attribute 'regerar'`

- [x] **Step 3: escrever o mínimo que faz passar** (acrescente `import argparse` aos imports, os dois imports abaixo
  logo depois do `sys.path.insert`, e o resto no fim do arquivo)

```python
import build_ficha  # noqa: E402
import build_study_page  # noqa: E402
```

```python
def regerar(d):
    """Reescreve cada ficha no mesmo arquivo, com a data original, e refaz tópicos e painel; devolve as puladas."""
    pulados = []
    for kind, sub in build_ficha.SUBDIR.items():
        pasta = os.path.join(d, sub)
        if not os.path.isdir(pasta):
            continue
        for fn in sorted(os.listdir(pasta)):
            if not fn.endswith(".html") or fn.endswith(".src.html"):
                continue
            out = os.path.join(pasta, fn)
            with open(out, encoding="utf-8") as f:
                page = f.read()
            src = out[:-len(".html")] + ".src.html"
            if kind == "glossario":
                conteudo = build_ficha._glossario(d)
            elif os.path.isfile(src):
                with open(src, encoding="utf-8") as f:
                    conteudo = f.read()
            else:
                conteudo = extrair_top(page)
            if conteudo is None:
                pulados.append(out)
                continue
            st = os.stat(out)
            build_ficha.build(kind, build_ficha.ler_meta(page, out)["titulo"], conteudo, d, "", build_ficha.casca.COR_PADRAO, fn)
            os.utime(out, (st.st_atime, st.st_mtime))
    if os.path.isfile(os.path.join(d, "meta.json")):
        build_study_page.build(d)
    return pulados


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="diretório do tema (ou de fichas avulsas)")
    for p in regerar(os.path.expanduser(ap.parse_args().dir)):
        print("pulada (sem .src.html nem <div class=\"top\">):", p)
```

Sem `meta.json` a ficha avulsa sai na cor padrão (`build_ficha` já importa `casca`), como diz o spec.

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_regerar.py tests/test_ficha.py`
Esperado: todos passam

---

### Task 7: SKILL.md, conferência no navegador e regerar o tema real

**Arquivos:**
- Alterar: `SKILL.md:190-196` (identidade visual e "Gerar/atualizar as páginas") e `SKILL.md:249` (ficha Explicar)
- Criar: `$SCRATCH/casca-teste/` (tema de teste descartável; `$SCRATCH` é o scratchpad da sessão, fora do repo)

**Depende de:** Task 3, Task 4, Task 5, Task 6

- [x] **Step 1: restrição "uma casca"**

Rode: `grep -c 'class="casca' scripts/painel.py scripts/painel/painel.js scripts/painel/painel.css scripts/build_study_page.py scripts/build_ficha.py`
Esperado: `0` nas cinco linhas

- [x] **Step 2: SKILL.md**

Rode:

```bash
python3 - <<'EOF'
p = "SKILL.md"
s = open(p, encoding="utf-8").read()
velho = "Mudou um estilo? Mude no `theme.py` e os três acompanham."
novo = ("Mudou um estilo? Mude no `theme.py` e os três acompanham. A **barra lateral** de todas as páginas (painel, tópico e "
        "fichas) é uma só, a de `scripts/casca.py` + `casca.css`: menu Painel, Trilha, Revisões, Provas, Diário, Glossário e "
        "**Material** (as fichas do tema), mais a parte de cada página (a trilha do módulo no tópico, o índice na ficha).")
assert s.count(velho) == 1
s = s.replace(velho, novo)
ancora = "- **Servir com live-reload:**"
extra = ("- **Páginas antigas:** depois de atualizar a skill, rode `python3 ~/.claude/skills/sw-study-buddy/scripts/regerar.py "
         "--dir ~/.claude/study-buddy/<tema>` uma vez: ele refaz tópicos e painel e reescreve cada ficha no mesmo arquivo, com "
         "a data original (conteúdo do `.src.html` quando existe). Ficha sem `.src.html` e sem miolo reconhecível é listada e "
         "fica como está.\n")
assert s.count(ancora) == 1
s = s.replace(ancora, extra + ancora)
velho2 = "Sirva e passe a URL na primeira vez. Mesma identidade visual + CTAs no rodapé."
novo2 = ("Sirva e passe a URL na primeira vez. Mesma identidade visual + CTAs no rodapé. Com `--dir` de um tema, a ficha "
         "usa a cor e o nome do `meta.json` (o `--tema`/`--accent` só valem para dúvida avulsa) e entra no **Material** do "
         "painel na hora.")
assert s.count(velho2) == 1
s = s.replace(velho2, novo2)
open(p, "w", encoding="utf-8").write(s)
EOF
```

Esperado: sem saída (os três `assert` passam)

- [x] **Step 3: montar o tema de teste** (descartável, no scratchpad)

```bash
T=$SCRATCH/casca-teste
rm -rf "$T" && cp -r ~/.claude/study-buddy/arquitetura-de-software "$T"
S=~/.claude/skills/sw-study-buddy/scripts
printf '%s' '<h3>Ideia</h3><p>Arquitetura são as decisões caras de mudar.</p><h3>Exemplo</h3><pre><code>class Pedido {}</code></pre>' > "$T/f1.html"
printf '%s' '<details class="flashcard"><summary>O que é acoplamento?</summary><div class="body"><p>Quanto um módulo depende do outro.</p></div></details><details class="flashcard"><summary>Coesão?</summary><div class="body"><p>Quanto as partes de um módulo andam juntas.</p></div></details>' > "$T/f2.html"
printf '%s' '<div class="exam-score"><b>8/10</b><span>acertos</span></div><ul class="exam-list"><li class="ok">Camadas<small>certo</small></li><li class="miss">Acoplamento<small>confundiu com coesão</small></li></ul>' > "$T/f3.html"
python3 $S/build_ficha.py --kind explicar --title "Arquitetura vs design" --content "$T/f1.html" --dir "$T"
python3 $S/build_ficha.py --kind flashcards --title "Módulo 1" --content "$T/f2.html" --dir "$T"
python3 $S/build_ficha.py --kind exame --title "Prova do módulo 1" --content "$T/f3.html" --dir "$T"
mkdir -p "$T/avulsa" && python3 $S/build_ficha.py --kind explicar --title "O que é closure?" --content "$T/f1.html" --dir "$T/avulsa" --tema "JavaScript"
(cd "$T" && python3 -m http.server 8799 --bind 127.0.0.1 >/dev/null 2>&1 & echo "PID $!")
```

Esperado: os caminhos das fichas impressos e um `PID` (anote para encerrar no Step 7)

- [x] **Step 4: nada estoura, de 320 a 1920 px, no claro e no escuro**

Com o Playwright, para cada largura `320, 390, 768, 1280, 1920` (altura proporcional à tela: 568, 844, 1024, 800,
1080) e cada página `estudo.html`, `estudo.html#material`, `topico-2.html`, `explicacoes/arquitetura-vs-design.html`,
`revisoes/modulo-1.html`, `exames/prova-do-modulo-1.html`, `avulsa/explicacoes/o-que-e-closure.html`, rode:

```js
() => ({ w: innerWidth, sw: document.documentElement.scrollWidth, ok: document.documentElement.scrollWidth <= innerWidth })
```

Esperado: `ok: true` em todas. Depois, screenshots de `topico-2.html` e `revisoes/modulo-1.html` em 1280 e 390, um
deles com `localStorage.setItem('sb-theme','dark')` + reload, para olhar a barra, a cor roxa do tema e os cartões.

- [x] **Step 5: o hash abre a vista certa, também via `file://`**

Abra `file://` + o caminho de `$SCRATCH/casca-teste/estudo.html` + `#material` e rode:

```js
() => ({ ativo: document.querySelector('.casca [aria-current="page"]').dataset.ir, h1: document.querySelector('.pane:not([hidden]) h1').textContent })
```

Esperado: `{ ativo: "material", h1: "3 fichas" }`. Clique em "Trilha" na barra: a URL passa a terminar em `#trilha`.
Abra a ficha de explicação e clique em "Material": volta ao `estudo.html#material`.

- [x] **Step 6: regerar no tema de teste preserva tudo**

```bash
T=$SCRATCH/casca-teste
python3 - "$T" <<'EOF'
import os, re, subprocess, sys
sys.path.insert(0, os.path.expanduser("~/.claude/skills/sw-study-buddy/scripts"))
import regerar
d = sys.argv[1]
fichas = [os.path.join(r, f) for r, _, fs in os.walk(d) for f in fs
          if f.endswith(".html") and not f.endswith(".src.html") and os.path.basename(r) in ("explicacoes", "revisoes", "exames")]
txt = lambda p: re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", regerar.extrair_top(open(p, encoding="utf-8").read())))
antes = {p: (txt(p), os.path.getmtime(p)) for p in fichas}
subprocess.run([sys.executable, os.path.expanduser("~/.claude/skills/sw-study-buddy/scripts/regerar.py"), "--dir", d], check=True, capture_output=True)
print(all(antes[p] == (txt(p), os.path.getmtime(p)) for p in fichas), len(fichas))
EOF
```

Esperado: `True 4` (as 3 do tema e a avulsa, que o `regerar` do tema não toca)

- [x] **Step 7: regerar o tema real** (com cópia de segurança antes)

```bash
cp -r ~/.claude/study-buddy $SCRATCH/backup-study-buddy
for t in ~/.claude/study-buddy/*/; do python3 ~/.claude/skills/sw-study-buddy/scripts/regerar.py --dir "$t"; done
kill <PID do Step 3>
```

Esperado: os caminhos de `estudo.html` e dos `topico-N.html` de cada tema impressos e nenhuma linha "pulada".

---

### Task 8: publicar (só com aprovação do dono)

**Arquivos:**
- Teste: `tests/` (a suíte completa, uma vez)
- No repositório do marketplace: `CHANGELOG.md` (e o que o `make sync` atualiza)

**Depende de:** Task 7

- [x] **Step 1: suíte completa da skill**

Rode: `cd ~/.claude/skills/sw-study-buddy && python3 -m pytest -q tests`
Esperado: todos passam

- [x] **Step 2: sync com bump minor**

Rode: `cd /var/www/ai-marketplace && make sync SKILL=sw-study-buddy BUMP=minor`
Esperado: versão `0.4.0` em `plugins/sw-study-buddy/.claude-plugin/plugin.json`

- [x] **Step 3: CHANGELOG** (sob `## [Não publicado]`)

```markdown
### sw-study-buddy 0.4.0

- Todas as páginas (painel, tópico e as 7 fichas) usam a mesma barra lateral, de `scripts/casca.py`: o menu do painel
  com o item novo **Material**, a parte de cada página (trilha do módulo ou índice) e o botão de tema.
- A ficha usa a cor e o nome do tema (`meta.json`); sem tema, sai a casca enxuta. Flashcards, prova e glossário ganham
  layout próprio (cartão que vira, nota em círculo, busca).
- Painel: vista **Material** com todas as fichas do tema e navegação pelo endereço (`estudo.html#material`).
- `scripts/regerar.py`: refaz as páginas antigas de um tema, cada ficha no mesmo arquivo e com a data original.
- Entram também os ajustes de 2026-12-13 que não tinham sido publicados (fonte Plus Jakarta Sans e blocos).
```

- [x] **Step 4: gate de segurança e busca de dados pessoais**

Rode: `git add -A plugins/sw-study-buddy CHANGELOG.md README.md .claude-plugin/marketplace.json docs/specs && make check && git diff --cached | grep -nE "/ho[m]e/|/tmp/cl[a]ude" | head`, e o mesmo `grep` com o nome de usuário e o e-mail do dono
Esperado: `make check` sem achado e os `grep` sem linhas

- [x] **Step 5: commit e push só com o "sim" do dono** (pergunta via `AskUserQuestion`, como nas versões anteriores)

## Ajustes durante a execução

- **2026-12-14** — Base da revisão final: 6394ddeb016401c563f615e3e1f9a45993879d16 (a skill local de antes foi copiada para o scratchpad em casca-antes).
- **2026-12-14** — Task 1, Step 5: o `find` também pegou os fragmentos `topicos/NN.html` (miolo sem casca, não são
  fichas), daí as linhas `SEM`. Nenhum tema real tem ficha ainda; o filtro certo é por pasta de ficha. Os 3 testes passam.
- **2026-12-14** — Task 7, Step 7: há dois temas reais (arquitetura e MariaDB); o regerar passa a rodar em todos, com
  cópia de segurança da pasta `study-buddy` inteira.
- **2026-12-14** — Task 3: o teste `assert "b-nav" not in pagina` casava com `sb-nav` (chave do localStorage do
  `theme.py`); virou `'class="b-nav"'`. O script do CSS trocou as duas linhas (250px e 1320px) e as chaves fecham (326/326).
- **2026-12-14** — Task 7, Step 4: no escuro o `--accent-dk` é lilás claro e o "8/10" ficava sem contraste no
  círculo branco da prova; virou `--accent-base`. As fotos apagadas eram a animação de entrada no meio (com 1 s, opacidade 1).
- **2026-12-14** — Task 7, Step 2 tinha ficado marcada sem ter sido feita: o `grep -c` antes do script saiu com código 1
  (contagem zero) e o `&&` impediu a edição do SKILL.md. Juiz e code review pegaram; o passo foi refeito.
- **2026-12-14** — Correções do juiz e do code review (todas aprovadas pelo dono):
  - `regerar.py` lê o nome e a cor da ficha avulsa da própria página (`.c-marca`/`.marca` e `--accent-base`);
    glossário sem `glossario.json` vira "pulada" em vez de encerrar o processo.
  - `build_ficha.py` e `regerar.py` só regeram o painel quando `casca.tema_de(d)` lê o `meta.json` (inválido não quebra).
  - `painel.js`: `Object.hasOwn(PAG, …)` no hash (`#constructor` deixava o painel em branco); o filtro da Trilha passa por `ir()`.
  - `painel.py` usa `casca.cor` e não grava o retrato da casca no JSON da página.
  - Limpeza: `@media` vazios e regras repetidas no `painel.css`; `.topline`, `.logo`, `setTheme` e `sb-nav` no `theme.py`.
  - Textos: "sidebar"/"chips" no SKILL.md, `references/` e docstrings; ajuda de `--dir`, `--tema` e `--accent`.
  - Testes novos: avulsa mantém nome e cor, glossário sem JSON, `meta.json` quebrado no CLI e cor inválida no tópico.
