# Plano de implementação — sw-study-buddy ilustração livre com checagem

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** o agente desenha uma cena SVG livre com o kit do estilo A, e o build só a põe na página depois de o
Chrome sem janela provar que não há texto sobreposto, fora da caixa, fora da borda ou pequeno demais.

**Arquitetura:** `scripts/cena.py` novo, com `checar_svg` (Chrome headless, cache por hash) e `expandir` (injeta
ícones e peças, numera ids, legenda, chama a checagem). `figura.expandir` chama `cena.expandir` primeiro. Kit de CSS
no `theme.BLOCKS`.

**Stack:** Python 3 stdlib, pytest, Chrome headless já instalado (`google-chrome`/`chromium`).

Caminhos relativos à skill de trabalho `~/.claude/skills/sw-study-buddy/`.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Cena com qualquer um dos 4 defeitos não entra na página | Task 1, step 1 (gabaritos com Chrome real) e Task 2, step 1 (`test_cena_reprovada_vira_aviso`) |
| Cena sem mudança não abre o Chrome de novo | Task 1, step 1 (`test_checagem_guarda_o_resultado_por_hash`) |

---

### Task 1: Checagem no Chrome (o risco: medir texto de verdade)

**Arquivos:**
- Criar: `scripts/cena.py`
- Teste: `tests/test_cena.py`

**Depende de:** nada

**Contrato que esta task publica:** `cena.checar_svg(svg: str) -> list[str] | None` (lista de motivos; `[]` passou;
`None` = sem checagem: sem Chrome ou o Chrome não respondeu). `cena.CACHE: Path`.

A suposição mais arriscada do spec é o `getBBox` dar a caixa real do texto no headless. Esta task a testa com
gabaritos: se a boa reprovar ou uma ruim passar, o plano para aqui e a checagem muda de técnica.

- [x] **Step 1: escrever os testes que falham**

```python
# tests/test_cena.py
import shutil

import pytest

import cena

COM_CHROME = pytest.mark.skipif(cena.CHROME is None, reason="sem Chrome na máquina")
BOA = ('<svg viewBox="0 0 300 120" xmlns="http://www.w3.org/2000/svg">'
       '<rect x="10" y="10" width="200" height="50"/><text x="20" y="40" font-size="15">dentro da caixa</text>'
       '<text x="20" y="100" font-size="15">outra linha</text></svg>')
RUINS = {
    "sobrepõe": ('<svg viewBox="0 0 300 120" xmlns="http://www.w3.org/2000/svg"><text x="20" y="40" font-size="15">'
                 'primeiro texto</text><text x="60" y="44" font-size="15">segundo texto</text></svg>'),
    "passa da caixa": ('<svg viewBox="0 0 300 120" xmlns="http://www.w3.org/2000/svg"><rect x="10" y="10" width="80" '
                       'height="50"/><text x="20" y="40" font-size="15">texto comprido demais</text></svg>'),
    "fora da figura": ('<svg viewBox="0 0 300 120" xmlns="http://www.w3.org/2000/svg">'
                       '<text x="200" y="40" font-size="15">sai pela direita</text></svg>'),
    "letra pequena": ('<svg viewBox="0 0 900 120" xmlns="http://www.w3.org/2000/svg">'
                      '<text x="20" y="40" font-size="12">miúdo no celular</text></svg>'),
}


@COM_CHROME
def test_cena_boa_passa():
    # Act / Assert
    assert cena.checar_svg(BOA) == []


@COM_CHROME
@pytest.mark.parametrize("defeito", RUINS)
def test_cada_defeito_reprova_com_o_motivo(defeito):
    # Act
    motivos = cena.checar_svg(RUINS[defeito])
    # Assert
    assert motivos and any(defeito in m for m in motivos), motivos


def test_checagem_guarda_o_resultado_por_hash(tmp_path, monkeypatch):
    # Arrange
    chamadas = []
    monkeypatch.setattr(cena, "CACHE", tmp_path)
    monkeypatch.setattr(cena, "CHROME", "chrome-falso")
    monkeypatch.setattr(cena, "_rodar_chrome", lambda pagina: chamadas.append(1) or ["x: sobrepõe"])
    # Act
    primeiro, segundo = cena.checar_svg(BOA), cena.checar_svg(BOA)
    # Assert
    assert primeiro == segundo == ["x: sobrepõe"] and len(chamadas) == 1


def test_sem_chrome_nao_ha_checagem(monkeypatch, tmp_path):
    # Arrange
    monkeypatch.setattr(cena, "CACHE", tmp_path)
    monkeypatch.setattr(cena, "CHROME", None)
    # Act / Assert
    assert cena.checar_svg(BOA) is None
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_cena.py`
Esperado: FALHA com `ModuleNotFoundError: No module named 'cena'`.

- [x] **Step 3: escrever `scripts/cena.py` com a checagem**

```python
#!/usr/bin/env python3
"""Cena livre: SVG desenhado pelo agente com o kit do estilo A, conferido no Chrome sem janela antes de entrar.

A checagem recusa texto sobre texto, texto que passa da caixa onde começa, elemento fora do viewBox e letra menor
que 9 px com a figura em 340 px (a largura de um celular).
"""
import hashlib
import html
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import theme

CHROME = next((c for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)), None)
CACHE = Path(tempfile.gettempdir()) / "sw-study-buddy-cenas"
CELULAR = 340
MENOR_LETRA = 9

# Roda na página: mede cada elemento em coordenadas do viewBox e grava os motivos em body[data-checagem].
MEDIR = """
const svg=document.querySelector('svg'),vb=svg.viewBox.baseVal,raiz=svg.getScreenCTM().inverse(),saida=[];
const caixa=el=>{const b=el.getBBox(),m=raiz.multiply(el.getScreenCTM());
  const ps=[[b.x,b.y],[b.x+b.width,b.y],[b.x,b.y+b.height],[b.x+b.width,b.y+b.height]].map(([x,y])=>
    new DOMPoint(x,y).matrixTransform(m));
  const xs=ps.map(p=>p.x),ys=ps.map(p=>p.y);
  return {x:Math.min(...xs),y:Math.min(...ys),X:Math.max(...xs),Y:Math.max(...ys)};};
const nome=el=>el.tagName==='text'?`"${el.textContent.trim().slice(0,24)}"`:`<${el.tagName}>`;
const fora=el=>el.closest('defs,symbol,marker,clipPath,mask');
const tudo=[...svg.querySelectorAll('rect,circle,ellipse,path,line,polygon,polyline,text,use,image')].filter(e=>!fora(e));
const textos=tudo.filter(e=>e.tagName==='text'),retas=tudo.filter(e=>e.tagName==='rect').map(r=>[r,caixa(r)]);
const T=textos.map(t=>[t,caixa(t)]);
for(let i=0;i<T.length;i++)for(let j=i+1;j<T.length;j++){const a=T[i][1],b=T[j][1];
  if(Math.min(a.X,b.X)-Math.max(a.x,b.x)>1&&Math.min(a.Y,b.Y)-Math.max(a.y,b.y)>1)
    saida.push(`${nome(T[i][0])} e ${nome(T[j][0])}: sobrepõe (${Math.round(a.x)},${Math.round(a.y)})`);}
for(const [t,c] of T){const px=c.x+1,py=(c.y+c.Y)/2;
  const dono=retas.filter(([,r])=>r.x<=px&&px<=r.X&&r.y<=py&&py<=r.Y).sort(([,p],[,q])=>(p.X-p.x)*(p.Y-p.y)-(q.X-q.x)*(q.Y-q.y))[0];
  if(dono){const r=dono[1];if(c.X>r.X+1||c.Y>r.Y+1||c.y<r.y-1)
    saida.push(`${nome(t)}: passa da caixa em (${Math.round(r.X)},${Math.round(r.y)})`);}
  const letra=parseFloat(getComputedStyle(t).fontSize)*%(celular)s/vb.width;
  if(letra<%(menor)s)saida.push(`${nome(t)}: letra pequena no celular (${letra.toFixed(1)} px)`);}
for(const el of tudo){const c=caixa(el);
  if(c.x<vb.x-1||c.y<vb.y-1||c.X>vb.x+vb.width+1||c.Y>vb.y+vb.height+1)
    saida.push(`${nome(el)}: fora da figura (${Math.round(c.X)},${Math.round(c.Y)})`);}
document.body.dataset.checagem=JSON.stringify(saida);
""" % {"celular": CELULAR, "menor": MENOR_LETRA}


def _pagina(svg):
    estilo = theme.TOKENS.replace("%%ACCENT%%", "#2f6bf0") + theme.BLOCKS
    fontes = ";".join(f"document.fonts.load('{p} {t}px \"Plus Jakarta Sans\"')" for p, t in
                      ((800, 15), (700, 11), (500, 12), (800, 11)))
    return (f'<!doctype html><meta charset="utf-8">{theme.FONTS}<style>{estilo}</style><body>'
            f'<figure class="fig fig-cena">{svg}</figure><script>Promise.allSettled([{fontes}])'
            f'.then(()=>{{{MEDIR}}});</script></body>')


def _rodar_chrome(pagina):
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(pagina)
    try:
        r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--window-size=800,900",
                            "--virtual-time-budget=15000", "--dump-dom", f"file://{f.name}"],
                           capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        return None
    finally:
        Path(f.name).unlink(missing_ok=True)
    achado = __import__("re").search(r'data-checagem="([^"]*)"', r.stdout)
    return json.loads(html.unescape(achado.group(1))) if achado else None


def checar_svg(svg):
    """Motivos de recusa da cena ([] = passou); None quando não deu para checar (sem Chrome ou sem resposta)."""
    if CHROME is None:
        return None
    guardado = CACHE / (hashlib.sha256(svg.encode("utf-8")).hexdigest()[:20] + ".json")
    if guardado.exists():
        return json.loads(guardado.read_text(encoding="utf-8"))
    motivos = _rodar_chrome(_pagina(svg))
    if motivos is not None:
        CACHE.mkdir(parents=True, exist_ok=True)
        guardado.write_text(json.dumps(motivos, ensure_ascii=False), encoding="utf-8")
    return motivos
```

Troque o `__import__("re")` por um `import re` no topo ao escrever (aqui só para o bloco caber num lugar).

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_cena.py`
Esperado: PASSAM os 7 (sem Chrome, os 5 de gabarito são pulados). Se a boa reprovar ou uma ruim passar: pare, é a
suposição do spec derrubada; registre o que o Chrome mediu em "Ajustes durante a execução".

---

### Task 2: Montar a cena (kit, ids, legenda, recusa)

**Arquivos:**
- Alterar: `scripts/cena.py` (acrescentar `expandir` e o kit de peças)
- Teste: `tests/test_cena.py`

**Depende de:** Task 1

**Contrato que esta task publica:** `cena.expandir(texto: str, avisos: list, checar=None) -> str`.

- [x] **Step 1: escrever os testes que falham** (acrescente ao `tests/test_cena.py`)

```python
import re

CENA = ('<figure data-cena data-legenda="Garçom &amp; cozinha"><svg viewBox="0 0 300 120">'
        '<marker id="minha"><path d="M0 0"/></marker>'
        '<use href="#ic-caixa" x="10" y="10" width="22" height="22" style="color:var(--r-dado)"/>'
        '<path d="M40 20H90" class="seta" marker-end="url(#ponta)"/>'
        '<path d="M40 40H90" marker-end="url(#minha)"/><text x="20" y="80" class="rotulo">ok</text></svg></figure>')


def _passa(svg):
    return []


def test_cena_injeta_so_o_kit_usado_e_poe_a_legenda():
    # Act
    avisos = []
    saida = cena.expandir(CENA, avisos, checar=_passa)
    # Assert
    assert avisos == [] and saida.startswith('<figure class="fig fig-cena"><svg')
    assert 'id="ic-caixa-c' in saida and "ic-carta" not in saida
    assert '<marker id="ponta-c' in saida and "ponta-in" not in saida
    assert 'role="img" aria-label="Garçom &amp; cozinha"' in saida and "<figcaption>Garçom &amp; cozinha</figcaption>" in saida
    assert 'width="300"' in saida


def test_ids_e_referencias_sao_unicos_entre_cenas():
    # Act
    saida = cena.expandir(CENA + CENA, [], checar=_passa)
    # Assert
    ids = re.findall(r' id="([^"]+)"', saida)
    assert len(ids) == len(set(ids)) == 6
    for svg in re.findall(r"<svg.*?</svg>", saida):
        assert set(re.findall(r'(?:url\(#|href="#)([^)"]+)', svg)) <= set(re.findall(r' id="([^"]+)"', svg))


def test_cena_reprovada_vira_aviso_e_nao_entra():
    # Act
    avisos = []
    saida = cena.expandir(CENA, avisos, checar=lambda svg: ['"ok": passa da caixa em (90,10)'])
    # Assert
    assert saida == '<div class="fig-erro">cena inválida: &quot;ok&quot;: passa da caixa em (90,10)</div>'
    assert avisos == ['cena inválida: "ok": passa da caixa em (90,10)']


def test_sem_checagem_a_cena_entra_com_aviso():
    # Act
    avisos = []
    saida = cena.expandir(CENA, avisos, checar=lambda svg: None)
    # Assert
    assert saida.startswith('<figure class="fig fig-cena">') and avisos == ["cena sem checagem (Chrome não encontrado)"]


def test_cor_literal_e_referencia_sem_definicao_avisam():
    # Arrange
    texto = ('<figure data-cena><svg viewBox="0 0 100 50"><rect x="1" y="1" width="9" height="9" fill="#ff0000"/>'
             '<use href="#ic-foguete" x="1" y="1"/></svg></figure>')
    # Act
    avisos = []
    cena.expandir(texto, avisos, checar=_passa)
    # Assert
    assert avisos == ["cor literal na cena (#ff0000): use as cores de papel, var(--r-in) e afins",
                      "referência sem definição na cena: #ic-foguete"]


def test_marcador_sem_viewbox_vira_erro():
    # Act
    avisos = []
    saida = cena.expandir('<figure data-cena><svg><text>x</text></svg></figure>', avisos, checar=_passa)
    # Assert
    assert saida.startswith('<div class="fig-erro">cena inválida: ') and avisos == ["cena inválida: o <svg> precisa de viewBox"]
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_cena.py`
Esperado: FALHAM os 6 novos com `AttributeError: module 'cena' has no attribute 'expandir'`.

- [x] **Step 3: acrescentar o `expandir` ao `scripts/cena.py`**

No topo, junto dos imports: `import itertools`, `import re` e `import figura`. Depois de `checar_svg`:

```python
MARCADOR = re.compile(r'<figure\s+data-cena(?:\s+data-legenda="([^"]*)")?\s*>\s*(<svg\b.*?</svg>)\s*</figure>', re.S)
PECAS = {
    "ponta": '<marker id="ponta" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
             'orient="auto"><path d="M0 0 10 5 0 10z" fill="var(--muted)"/></marker>',
    "ponta-in": '<marker id="ponta-in" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
                'orient="auto"><path d="M0 0 10 5 0 10z" fill="var(--r-in)"/></marker>',
    "sombra": '<filter id="sombra" x="-20%" y="-20%" width="140%" height="160%"><feDropShadow dx="0" dy="3" '
              'stdDeviation="4" style="flood-color:rgb(var(--shadow));flood-opacity:var(--fig-sombra,.14)"/></filter>',
}
REFERENCIA = re.compile(r'(?:href="#|url\(#)([\w-]+)')
COR_LITERAL = re.compile(r"(?<![\w-])#[0-9a-fA-F]{3,6}\b|rgb\(\d")
_SEQ = itertools.count(1)


def _kit(svg, avisos):
    """<defs> com só os ícones e peças que a cena referencia; avisa referência que ninguém define."""
    proprios = set(re.findall(r'\sid="([\w-]+)"', svg))
    pedidos = set(REFERENCIA.findall(svg)) - proprios
    defs = [f'<symbol id="ic-{n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round">{d}</symbol>'
            for n, d in figura.ICONES.items() if f"ic-{n}" in pedidos]
    defs += [d for n, d in PECAS.items() if n in pedidos]
    conhecidos = {f"ic-{n}" for n in figura.ICONES} | set(PECAS)
    avisos += [f"referência sem definição na cena: #{r}" for r in sorted(pedidos - conhecidos)]
    return f"<defs>{''.join(defs)}</defs>" if defs else ""


def _numerar(svg, n):
    for i in sorted(set(re.findall(r'\sid="([\w-]+)"', svg)), key=len, reverse=True):
        svg = re.sub(rf'(id="|href="#|url\(#){re.escape(i)}(?=[")])', rf"\g<1>{i}-c{n}", svg)
    return svg


def _cena(legenda, svg, avisos, checar):
    abre = re.match(r"<svg\b[^>]*>", svg).group(0)
    vb = re.search(r'viewBox="\s*[-\d.]+[\s,]+[-\d.]+[\s,]+([\d.]+)[\s,]+[\d.]+\s*"', abre)
    if not vb:
        raise ValueError("o <svg> precisa de viewBox")
    sem_refs = REFERENCIA.sub("", svg)
    cor = COR_LITERAL.search(sem_refs)
    if cor:
        avisos.append(f"cor literal na cena ({cor.group(0)}): use as cores de papel, var(--r-in) e afins")
    texto = html.unescape(legenda or "")
    attrs = ' role="img"' + (f' aria-label="{html.escape(texto)}"' if texto else "")
    attrs += "" if " width=" in abre else f' width="{vb.group(1)}"'
    attrs += "" if "xmlns=" in abre else ' xmlns="http://www.w3.org/2000/svg"'
    svg = abre[:-1] + attrs + ">" + _kit(svg, avisos) + svg[len(abre):]
    svg = _numerar(svg, next(_SEQ))
    motivos = checar(svg)
    if motivos is None:
        avisos.append("cena sem checagem (Chrome não encontrado)")
    elif motivos:
        raise ValueError("; ".join(motivos))
    cap = f"<figcaption>{html.escape(texto)}</figcaption>" if texto else ""
    return f'<figure class="fig fig-cena">{svg}{cap}</figure>'


def expandir(texto, avisos, checar=None):
    checar = checar or checar_svg

    def troca(m):
        try:
            return _cena(m.group(1), m.group(2), avisos, checar)
        except ValueError as e:
            avisos.append(f"cena inválida: {e}")
            return f'<div class="fig-erro">cena inválida: {html.escape(str(e))}</div>'

    return MARCADOR.sub(troca, texto)
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_cena.py`
Esperado: PASSAM todos.

---

### Task 3: Ligar ao build e o kit de CSS

**Arquivos:**
- Alterar: `scripts/figura.py:275-288` (`expandir`), `scripts/theme.py:171-174` (depois de `.fig-erro`)
- Teste: `tests/test_figura.py`, `tests/test_build.py`

**Depende de:** Task 2

- [x] **Step 1: escrever os testes que falham**

Ao fim de `tests/test_figura.py`:

```python
def test_figura_expande_cena_e_tema_tem_o_kit(monkeypatch):
    # Arrange
    import cena
    import theme
    monkeypatch.setattr(cena, "checar_svg", lambda svg: [])
    # Act
    saida, avisos = figura.expandir('<figure data-cena><svg viewBox="0 0 10 10"><text class="rotulo">a</text></svg></figure>')
    # Assert
    assert avisos == [] and saida.startswith('<figure class="fig fig-cena"><svg')
    for classe in (".rotulo", ".sub", ".nota", ".titulo-zona", ".mono", ".zona", ".cartao", ".seta"):
        assert f".fig-cena {classe}{{" in theme.BLOCKS, classe
```

Ao fim de `tests/test_build.py`:

```python
def test_topico_com_cena_sai_com_a_ilustracao(tema, monkeypatch):
    # Arrange
    import cena
    monkeypatch.setattr(cena, "checar_svg", lambda svg: [])
    (tema / "topicos").mkdir()
    (tema / "topicos" / "01.html").write_text(
        '<figure data-cena data-legenda="x"><svg viewBox="0 0 10 10"><text>a</text></svg></figure>', encoding="utf-8")
    # Act
    build_study_page.build(str(tema))
    # Assert
    p = (tema / "topico-1.html").read_text(encoding="utf-8")
    assert '<figure class="fig fig-cena"><svg' in p and "data-cena" not in p
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_figura.py tests/test_build.py -k "cena"`
Esperado: FALHAM os 2 (`data-cena` não é expandido; classes do kit ausentes).

- [x] **Step 3: chamar a cena no `figura.expandir` e escrever o kit**

Em `scripts/figura.py`, no início de `expandir`, depois de `avisos = []`:

```python
    import cena  # aqui dentro: cena importa figura (os ícones)

    texto = cena.expandir(texto, avisos)
```

Em `scripts/theme.py`, depois da linha do `.fig-erro{…}`:

```
  .fig-cena svg{font-family:var(--display);}
  .fig-cena .rotulo{font-size:15px;font-weight:800;fill:var(--ink);}
  .fig-cena .sub{font-size:12px;font-weight:500;fill:var(--ink-soft);}
  .fig-cena .nota{font-size:11px;font-weight:700;fill:var(--cor,var(--ink-soft));}
  .fig-cena .titulo-zona{font-size:11px;font-weight:800;letter-spacing:.06em;fill:var(--cor,var(--accent));}
  .fig-cena .mono{font-family:var(--code);font-size:12px;font-weight:700;fill:var(--ink);}
  .fig-cena .zona{fill:var(--surface);stroke:color-mix(in oklab,var(--cor,var(--accent)),transparent 55%);stroke-width:1.5;rx:16px;}
  .fig-cena .cartao{fill:var(--surface);stroke:var(--line);stroke-width:1;rx:14px;}
  .fig-cena .seta{fill:none;stroke:var(--muted);stroke-width:2;}
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_figura.py tests/test_build.py tests/test_cena.py`
Esperado: PASSAM todos.

---

### Task 4: Regra e exemplo (SKILL.md e blocos.md)

**Arquivos:**
- Alterar: `SKILL.md:143-148` (parágrafo "Figura quando ajuda."), `references/blocos.md:120` (seção nova antes de "## Figura")
- Teste: `tests/test_skill_md.py`

**Depende de:** Task 3

- [x] **Step 1: escrever o teste que falha** (ao fim de `tests/test_skill_md.py`)

```python
def test_skill_e_blocos_ensinam_a_cena(monkeypatch):
    # Arrange
    import cena
    monkeypatch.setattr(cena, "checar_svg", lambda svg: [])
    # Act
    _, avisos = figura.expandir(BLOCOS)
    # Assert
    assert "**Cena quando há metáfora.**" in SKILL and "no máximo uma por tópico" in SKILL
    assert "<figure data-cena" in BLOCOS and avisos == []
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_skill_md.py -k cena`
Esperado: FALHA em `**Cena quando há metáfora.**`.

- [x] **Step 3: acrescentar à SKILL.md, logo depois do parágrafo "Figura quando ajuda."**

```markdown
   **Cena quando há metáfora.** Se o conceito fica claro como uma coisa do mundo (o event loop como restaurante, a
   fila como balcão, o cache como geladeira), desenhe uma cena: `<figure data-cena data-legenda="…"><svg
   viewBox="…">…</svg></figure>`, com as classes e os ícones do kit em `references/blocos.md` ("Cena"). No máximo uma
   por tópico, dentro do limite de uma figura por seção. O build confere no Chrome e recusa texto sobreposto, fora
   da caixa, fora da borda ou pequeno no celular: leia o motivo no terminal, corrija e rode de novo.
```

- [x] **Step 4: acrescentar ao `references/blocos.md`, antes de "## Figura (fluxo, memória, camadas)"**

````markdown
## Cena (ilustração livre)

SVG desenhado por você, no estilo das figuras, quando há uma metáfora boa. Regras do kit:
- `viewBox` obrigatório, largura até ~360 (no celular a letra de 11 não pode cair abaixo de 9 px);
- cores só por papel: `var(--r-in)`, `var(--r-proc)`, `var(--r-out)`, `var(--r-dado)`; em zona, título e nota,
  passe a cor por `style="--cor:var(--r-in)"`;
- classes: `rotulo` (15, negrito), `sub` (12), `nota` (11, na `--cor`), `titulo-zona` (11, caixa alta, na
  `--cor`), `mono` (código), `zona` (área com borda da `--cor`), `cartao`, `seta`;
- ícones da figura por `<use href="#ic-<nome>" x y width="22" height="22" style="color:var(--r-in)"/>`; pontas
  `marker-end="url(#ponta)"` ou `url(#ponta-in)`; sombra `filter="url(#sombra)"`. O build injeta só o que você usar;
- todo texto dentro da caixa onde começa, sem encostar em outro texto.

```html
<figure data-cena data-legenda="Event loop: garçom, cozinha e balcão"><svg viewBox="0 0 350 300">
  <rect x="10" y="10" width="150" height="170" class="zona" style="--cor:var(--r-in)" filter="url(#sombra)"/>
  <text x="22" y="32" class="titulo-zona" style="--cor:var(--r-in)">PILHA · O GARÇOM</text>
  <rect x="28" y="50" width="114" height="30" rx="8" class="cartao"/><text x="85" y="70" text-anchor="middle" class="mono">log()</text>
  <rect x="28" y="88" width="114" height="30" rx="8" class="cartao"/><text x="85" y="108" text-anchor="middle" class="mono">main()</text>
  <text x="22" y="168" class="sub">1 coisa por vez</text>
  <rect x="180" y="10" width="160" height="170" class="zona" style="--cor:var(--r-dado)" filter="url(#sombra)"/>
  <text x="192" y="32" class="titulo-zona" style="--cor:var(--r-dado)">COZINHA · LIBUV</text>
  <use href="#ic-relogio" x="192" y="50" width="22" height="22" style="color:var(--r-dado)"/>
  <text x="220" y="66" class="mono">setTimeout</text>
  <use href="#ic-nuvem" x="192" y="90" width="22" height="22" style="color:var(--r-dado)"/>
  <text x="220" y="106" class="mono">fetch()</text>
  <path d="M152 70H176" class="seta" marker-end="url(#ponta)"/>
  <rect x="10" y="210" width="330" height="80" class="zona" style="--cor:var(--r-out)" filter="url(#sombra)"/>
  <text x="22" y="232" class="titulo-zona" style="--cor:var(--r-out)">BALCÃO · FILA DE CALLBACKS</text>
  <text x="22" y="270" class="mono">cb timer → cb fetch</text>
  <path d="M260 182V206" class="seta" marker-end="url(#ponta)"/>
</svg></figure>
```
````

- [x] **Step 5: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_skill_md.py`
Esperado: PASSAM todos.

---

### Task 5: Conferir vendo (cena real no Chrome e foto)

**Arquivos:**
- Criar: `<scratchpad>/fig/tema/topicos/01.html` (descartável)
- Teste: nenhum novo

**Depende de:** Task 4

- [x] **Step 1: o exemplo do blocos.md passa na checagem de verdade e sai na foto**

```bash
S=<scratchpad>/fig; T=$S/tema; cd ~/.claude/skills/sw-study-buddy/scripts
python3 - "$T" <<'EOF'
import re, sys
from pathlib import Path
blocos = Path("../references/blocos.md").read_text(encoding="utf-8")
cena = re.search(r"<figure data-cena.*?</figure>", blocos, re.S).group(0)
Path(sys.argv[1], "topicos", "01.html").write_text("<h3>Cena</h3>" + cena, encoding="utf-8")
EOF
python3 -c "import build_study_page as b; b.build('$T')"
grep -c "fig-cena" $T/topico-1.html
C=$(which google-chrome chromium | head -1)
$C --headless=new --no-sandbox --hide-scrollbars --window-size=390,1200 --screenshot=$S/cena-claro.png file://$T/topico-1.html
sed 's/<html lang="pt-BR">/<html lang="pt-BR" data-theme="dark">/' $T/topico-1.html > $T/escuro.html
$C --headless=new --no-sandbox --hide-scrollbars --window-size=390,1200 --screenshot=$S/cena-escuro.png file://$T/escuro.html
```

Esperado: o build não imprime aviso; a página tem a cena; nas duas fotos os ícones têm a cor do papel e nada se
sobrepõe. Se a checagem reprovar o exemplo, corrija o exemplo (não a checagem) e registre.

- [x] **Step 2: testes da área**

Rode: `python3 -m pytest -q tests/test_cena.py tests/test_figura.py tests/test_skill_md.py tests/test_build.py tests/test_ficha.py tests/test_regerar.py`
Esperado: PASSAM todos.

## Ajustes durante a execução
- **2026-12-18** — base da revisão final: snapshot da skill em `<scratchpad>/sb-base`.
- **2026-12-18** — Task 1: as promessas de fonte no `_pagina` iam separadas por `;` (erro de sintaxe no JS, o Chrome não gravava resultado); trocado por `,`. O gabarito "fora da figura" passava porque, sem o kit de CSS (Task 3), a fonte caía na Times, que é estreita; texto alongado para sair da figura em qualquer fonte. Com isso, os 5 gabaritos se comportam como o esperado: a suposição do `getBBox` vale.
- **2026-12-18** — Task 4: "No máximo uma" com maiúscula não batia com o teste; frase reescrita. Task 5: o exemplo do blocos.md passou na checagem real sem aviso; fotos claro/escuro conferidas. Suíte 106 verdes.
- **2026-12-18** — code review (11 achados, todos corrigidos com teste): marcador lido por atributo em qualquer ordem e aspas, sem atravessar outra `<figure>`, e marcador sem fechamento avisa; corpo da cena só com o `<svg>`; o hash do resultado guardado cobre a página de checagem inteira; a checagem roda antes de numerar os ids; letra medida com a escala real e sem supor ampliação (300 px úteis); falha do Chrome reprova a cena com "checagem falhou" em vez de passar como "sem Chrome"; resultado guardado em `~/.cache/sw-study-buddy/cenas`, com escrita atômica, arquivo ilegível refeito e medida sem a fonte do tema não guardada; folga de 3 px na vertical para linhas do kit a 14 px; `circle`, `ellipse` e `polygon` contam como caixa; escondido e conteúdo de `pattern` não são medidos; ids e referências com aspas simples e qualquer caractere; abertura do `<svg>` lida por atributo; `--no-sandbox` só como root. Suíte 121 verdes.
