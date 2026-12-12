# Plano de implementação — sw-study-buddy: painel do tema

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** o `estudo.html` de cada tema deixa de redirecionar e vira o painel Bento aprovado.

**Arquitetura:** `scripts/painel.py` lê o tema (`meta.json`, `glossario.json`, `topicos/*.html`) e
monta um dicionário de dados; o mesmo módulo gera o HTML com esse dicionário como JSON embutido,
mais `scripts/painel/painel.css` e `scripts/painel/painel.js`, portados do mockup aprovado. O
`build_study_page.py` grava o painel no lugar do redirect. O `review.py` passa a gravar o histórico
do dia e o texto dos cartões.

**Stack:** Python 3 (stdlib), pytest 8, HTML/CSS/JS sem dependência; tokens de `scripts/theme.py`.

Todos os caminhos abaixo são relativos a `~/.claude/skills/sw-study-buddy/` (a skill local; o
repositório só recebe pelo `make sync` na Task 8). Testes: `python3 -m pytest -q tests/`.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Sem rede além da fonte | Task 4, `test_sem_recurso_externo_alem_da_fonte` |
| `estudo.html` de 50 tópicos < 150 KB | Task 4, `test_painel_de_50_topicos_cabe_no_limite` |
| `topico-N.html` igual antes e depois | Task 6, step 5 (comparação byte a byte com a cópia publicada) |
| Texto do `meta.json` escapado | Task 4, `test_texto_com_script_sai_escapado` |

Mockup aprovado (fonte do CSS e do JS da Task 5), fora do git:
`<scratchpad>/mockup-estudo/painel.css`,
`<scratchpad>/mockup-estudo/painel.js` e
`<scratchpad>/mockup-estudo/variacoes.html`. Se o scratchpad tiver
sumido, o layout está descrito na seção "Layout" do spec.

---

### Task 1: Spike — copiar pro chat em página aberta como arquivo

**Arquivos:**
- Criar: `<scratchpad>/spike-copiar/index.html` (descartável)

**Depende de:** nada

A suposição de maior risco do spec: `navigator.clipboard` pode falhar em `file://`. Deu certo se,
aberta como arquivo no Chromium, a página copia por um dos dois caminhos. Se nenhum funcionar, a
ação mostra o texto num campo selecionado com "Copie com Ctrl+C", e a Task 5 inclui esse terceiro
caminho.

- [x] **Step 1: criar a página do spike**

```html
<!DOCTYPE html><meta charset="utf-8">
<button id="b">copiar</button><p id="r"></p>
<script>
function copiar(t) {
  if (navigator.clipboard && window.isSecureContext)
    return navigator.clipboard.writeText(t).then(() => 'clipboard');
  const a = document.createElement('textarea'); a.value = t; document.body.appendChild(a); a.select();
  const ok = document.execCommand('copy'); a.remove();
  return Promise.resolve(ok ? 'execCommand' : 'falhou');
}
document.getElementById('b').onclick = () =>
  copiar('Painel: teste').then(m => r.textContent = m, e => r.textContent = 'erro ' + e);
</script>
```

- [x] **Step 2: abrir como `file://` no Playwright, clicar e ler o resultado**

Rode: navegar até `file://<scratchpad>/spike-copiar/index.html`, clicar em `#b`, ler `#r`.
Esperado: `clipboard` ou `execCommand`. Registre o resultado em "Ajustes durante a execução".

---

### Task 2: `review.py` grava o histórico do dia e o texto dos cartões

**Arquivos:**
- Alterar: `scripts/review.py:27-200`
- Criar: `tests/conftest.py`
- Teste: `tests/test_review.py`

**Depende de:** nada

**Contrato que esta task publica:** `review.hoje() -> date`;
`review.registrar(meta, dia: str, evento: str, xp: int = 0, nota: str | None = None)`;
`meta["log"] = [{"dia", "xp", "eventos": [str], "nota"}]`; revisões podem ter `pergunta` e `resposta`.

- [x] **Step 1: escrever o `conftest.py` e os testes que falham**

```python
# tests/conftest.py
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "scripts"))


@pytest.fixture
def tema(tmp_path):
    """Tema fictício: 2 módulos, 3 tópicos, o 1º feito e o 2º atual."""
    meta = {
        "title": "Rust do zero", "level": "Iniciante", "known": "Python", "accent": "#2f6bf0",
        "modules": [
            {"n": 1, "title": "Fundamentos", "topics": [
                {"title": "Ownership", "status": "done"},
                {"title": "Borrowing", "status": "current"}]},
            {"n": 2, "title": "Tipos", "topics": [{"title": "Enums", "status": "pending"}]},
        ],
        "reviews": [{"concept": "ownership", "topic": 1, "due": "2026-03-02", "interval": 1, "strength": 0}],
        "streak": {"count": 1, "best": 1, "last": "2026-03-01"},
        "xp": 10,
    }
    (tmp_path / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    return tmp_path
```

```python
# tests/test_review.py
import json
from datetime import date

import pytest

import review


def rodar(monkeypatch, tema, dia, *args):
    monkeypatch.setattr(review, "hoje", lambda: dia)
    monkeypatch.setattr("sys.argv", ["review.py", "--dir", str(tema), *args])
    review.main()
    return json.loads((tema / "meta.json").read_text(encoding="utf-8"))


def test_acao_de_estudo_grava_evento_e_xp_no_dia(monkeypatch, tema, capsys):
    # Arrange
    dia = date(2026, 3, 2)
    # Act
    meta = rodar(monkeypatch, tema, dia, "--action", "ok", "--concept", "ownership")
    # Assert
    assert meta["log"] == [{"dia": "2026-03-02", "xp": 5, "eventos": ["revisou ownership: acertou"], "nota": ""}]


def test_duas_acoes_no_mesmo_dia_somam_numa_entrada(monkeypatch, tema, capsys):
    # Arrange
    dia = date(2026, 3, 2)
    rodar(monkeypatch, tema, dia, "--action", "ok", "--concept", "ownership")
    # Act
    meta = rodar(monkeypatch, tema, dia, "--action", "activity", "--xp", "10", "--nota", "Tópico 02 concluído")
    # Assert
    assert len(meta["log"]) == 1
    assert meta["log"][0]["xp"] == 15
    assert meta["log"][0]["nota"] == "Tópico 02 concluído"


def test_dia_novo_abre_entrada_nova(monkeypatch, tema, capsys):
    # Arrange
    rodar(monkeypatch, tema, date(2026, 3, 2), "--action", "fail", "--concept", "ownership")
    # Act
    meta = rodar(monkeypatch, tema, date(2026, 3, 3), "--action", "exam", "--module", "1",
                 "--score", "4", "--total", "5", "--missed", "lifetimes")
    # Assert
    assert [e["dia"] for e in meta["log"]] == ["2026-03-02", "2026-03-03"]
    assert meta["log"][1]["eventos"] == ["prova do módulo 1: 4/5"]
    assert meta["log"][1]["xp"] == 10


def test_add_grava_pergunta_e_resposta(monkeypatch, tema, capsys):
    # Act
    meta = rodar(monkeypatch, tema, date(2026, 3, 2), "--action", "add", "--topic", "2",
                 "--concept", "borrowing", "--pergunta", "O que é?", "--resposta", "Um empréstimo.")
    # Assert
    r = next(x for x in meta["reviews"] if x["concept"] == "borrowing")
    assert (r["pergunta"], r["resposta"]) == ("O que é?", "Um empréstimo.")


def test_texto_ausente_preserva_e_texto_novo_substitui(monkeypatch, tema, capsys):
    # Arrange
    dia = date(2026, 3, 2)
    rodar(monkeypatch, tema, dia, "--action", "add", "--topic", "1", "--concept", "ownership",
          "--pergunta", "P1", "--resposta", "R1")
    # Act
    meta = rodar(monkeypatch, tema, dia, "--action", "fail", "--concept", "ownership", "--resposta", "R2")
    # Assert
    r = next(x for x in meta["reviews"] if x["concept"] == "ownership")
    assert (r["pergunta"], r["resposta"]) == ("P1", "R2")


def test_chamada_antiga_sem_argumentos_novos_continua_funcionando(monkeypatch, tema, capsys):
    # Act
    meta = rodar(monkeypatch, tema, date(2026, 3, 2), "--action", "activity", "--xp", "10")
    # Assert
    assert meta["xp"] == 20
    assert meta["log"][0] == {"dia": "2026-03-02", "xp": 10, "eventos": [], "nota": ""}
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `python3 -m pytest -q tests/test_review.py`
Esperado: FALHA com `AttributeError: module 'review' has no attribute 'hoje'` e, no add, `unrecognized arguments: --pergunta`.

- [x] **Step 3: implementar no `review.py`**

Logo depois de `add_fracos`:

```python
def hoje():
    return date.today()


def registrar(meta, dia, evento, xp=0, nota=None):
    """Uma entrada por dia em meta["log"]: eventos curtos, XP somado e a nota do dia."""
    log = meta.setdefault("log", [])
    e = next((x for x in log if x.get("dia") == dia), None)
    if e is None:
        e = {"dia": dia, "xp": 0, "eventos": [], "nota": ""}
        log.append(e)
    if evento:
        e["eventos"].append(evento)
    e["xp"] += xp
    if nota:
        e["nota"] = nota


def _textos(r, args):
    if args.pergunta:
        r["pergunta"] = args.pergunta
    if args.resposta:
        r["resposta"] = args.resposta
```

No `main()`: três argumentos novos depois de `--xp`, e `today = hoje()` no lugar de `date.today()`:

```python
    ap.add_argument("--nota", default="")
    ap.add_argument("--pergunta", default="")
    ap.add_argument("--resposta", default="")
```

Em cada ação, logo antes do `save(d, meta)`, uma chamada a `registrar` (e `_textos` no `add` e no `fail`):

```python
    # add (depois de criar/atualizar r; se criou, r = find_review(meta, args.concept))
    _textos(find_review(meta, args.concept), args)
    registrar(meta, today_s, f"agendou revisão: {args.concept}", 0, args.nota)
    # ok
    registrar(meta, today_s, f"revisou {args.concept}: acertou", 5, args.nota)
    # fail (depois do update/append da revisão)
    _textos(find_review(meta, args.concept), args)
    registrar(meta, today_s, f"revisou {args.concept}: errou", 0, args.nota)
    # done
    registrar(meta, today_s, f"superou o ponto fraco: {args.concept}", 0, args.nota)
    # exam
    registrar(meta, today_s, f"prova do módulo {args.module}: {args.score}/{args.total}", 10, args.nota)
    # activity
    registrar(meta, today_s, "", args.xp, args.nota)
```

E no docstring do topo, as duas linhas de uso novas:

```
  review.py --dir D --action add --topic 3 --concept "ownership" --pergunta "..." --resposta "..."
  review.py --dir D --action activity --xp 10 --nota "Tópico 03 concluído"
```

- [x] **Step 4: rodar e confirmar que passam**

Rode: `python3 -m pytest -q tests/test_review.py`
Esperado: `6 passed`

---

### Task 3: `painel.dados()` monta os dados do painel a partir do tema

**Arquivos:**
- Criar: `scripts/painel.py`
- Teste: `tests/test_painel.py`

**Depende de:** Task 2 (formato do `log` e dos textos)

**Contrato que esta task publica:** `painel.tempo_leitura(frag: str) -> int`;
`painel.dados(d: str, dia: date) -> dict` com as chaves `tema`, `hoje`, `modulos`
(`[{n, titulo, topicos: [{s, titulo, estado, min, secoes, apostila}]}]`), `atual`, `revisoes`
(`[{conceito, topico, due, vencida, pergunta, resposta}]`), `fracos`, `provas`, `streak`, `xp`,
`log`, `glossario` (`[{termo, def, topico}]`, `def` sem HTML).

- [x] **Step 1: escrever os testes que falham**

```python
# tests/test_painel.py
import json
from datetime import date

import painel

HOJE = date(2026, 3, 5)


def test_tema_parado_tem_atual_vencidas_e_feitos(tema):
    # Act
    d = painel.dados(str(tema), HOJE)
    # Assert
    topicos = [t for m in d["modulos"] for t in m["topicos"]]
    assert d["atual"] == 2
    assert [t["estado"] for t in topicos] == ["done", "current", "pending"]
    assert [r["vencida"] for r in d["revisoes"]] == [True]


def test_topico_sem_conteudo_nao_tem_apostila_nem_tempo(tema):
    # Act
    d = painel.dados(str(tema), HOJE)
    # Assert
    t3 = d["modulos"][1]["topicos"][0]
    assert (t3["apostila"], t3["min"], t3["secoes"]) == (False, None, [])


def test_topico_escrito_traz_tempo_e_subtitulos(tema):
    # Arrange
    (tema / "topicos").mkdir()
    (tema / "topicos" / "01.html").write_text(
        "<h3>Quem é o dono</h3><p>" + "palavra " * 400 + "</p><h3>Move &amp; cópia</h3>", encoding="utf-8")
    # Act
    t1 = painel.dados(str(tema), HOJE)["modulos"][0]["topicos"][0]
    # Assert
    assert t1["apostila"] is True
    assert t1["min"] == 2
    assert t1["secoes"] == ["Quem é o dono", "Move & cópia"]


def test_tema_antigo_sem_log_mostra_o_ultimo_dia(tema):
    # Act
    d = painel.dados(str(tema), HOJE)
    # Assert
    assert d["log"] == [{"dia": "2026-03-01", "xp": 0, "eventos": [], "nota": ""}]


def test_tema_vazio_nao_quebra(tmp_path):
    # Arrange
    (tmp_path / "meta.json").write_text(json.dumps({"title": "Go", "modules": []}), encoding="utf-8")
    # Act
    d = painel.dados(str(tmp_path), HOJE)
    # Assert
    assert (d["atual"], d["modulos"], d["log"], d["revisoes"]) == (None, [], [], [])


def test_glossario_entra_sem_html(tema):
    # Arrange
    (tema / "glossario.json").write_text(json.dumps(
        [{"termo": "Borrow", "def": "Empréstimo <b>temporário</b>", "topico": 2}]), encoding="utf-8")
    # Act
    g = painel.dados(str(tema), HOJE)["glossario"]
    # Assert
    assert g == [{"termo": "Borrow", "def": "Empréstimo temporário", "topico": 2}]
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `python3 -m pytest -q tests/test_painel.py`
Esperado: FALHA com `ModuleNotFoundError: No module named 'painel'`

- [x] **Step 3: escrever o `painel.py` (parte de dados)**

```python
#!/usr/bin/env python3
"""
Painel do tema do Study Buddy: o estudo.html, porta de entrada de cada tema.

dados(d, dia) lê meta.json, glossario.json e topicos/*.html e devolve o dicionário que o painel
mostra; render(dados) devolve o HTML. Quem chama é o build_study_page.py.
"""
import html
import json
import os
import re

TAG = re.compile(r"<[^>]+>")


def tempo_leitura(frag):
    return max(1, round(len(TAG.sub(" ", frag).split()) / 180))


def _texto(s):
    return html.unescape(TAG.sub("", str(s))).strip()


def _ler_json(caminho, padrao):
    if not os.path.isfile(caminho):
        return padrao
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def dados(d, dia):
    meta = _ler_json(os.path.join(d, "meta.json"), {})
    hoje = dia.isoformat()
    frags = {}
    topdir = os.path.join(d, "topicos")
    if os.path.isdir(topdir):
        for fn in os.listdir(topdir):
            if fn.endswith(".html") and fn.split(".")[0].isdigit():
                with open(os.path.join(topdir, fn), encoding="utf-8") as f:
                    frags[int(fn.split(".")[0])] = f.read()

    modulos, seq, atual = [], 0, None
    for mi, m in enumerate(meta.get("modules", []), 1):
        tops = []
        for t in m.get("topics", []):
            seq += 1
            frag = frags.get(seq)
            estado = t.get("status", "pending")
            if estado == "current" and atual is None:
                atual = seq
            tops.append({
                "s": seq, "titulo": t.get("title", ""), "estado": estado,
                "min": tempo_leitura(frag) if frag else None,
                "secoes": [_texto(h) for h in re.findall(r"<h3[^>]*>(.*?)</h3>", frag or "", re.S)],
                "apostila": frag is not None,
            })
        modulos.append({"n": m.get("n", mi), "titulo": m.get("title", ""), "topicos": tops})

    streak = meta.get("streak", {})
    log = meta.get("log")
    if log is None:
        log = [{"dia": streak["last"], "xp": 0, "eventos": [], "nota": ""}] if streak.get("last") else []

    return {
        "tema": {"titulo": meta.get("title", "Estudo"), "nivel": meta.get("level", ""),
                 "base": meta.get("known", "")},
        "hoje": hoje,
        "modulos": modulos,
        "atual": atual,
        "revisoes": [{"conceito": r.get("concept", ""), "topico": r.get("topic", 0), "due": r.get("due", ""),
                      "vencida": str(r.get("due", "")) <= hoje,
                      "pergunta": r.get("pergunta", ""), "resposta": r.get("resposta", "")}
                     for r in meta.get("reviews", [])],
        "fracos": [{"conceito": f.get("concept", ""), "topico": f.get("topic", 0), "falhas": f.get("fails", 1)}
                   for f in meta.get("fracos", [])],
        "provas": [{"modulo": e.get("module", 0), "data": e.get("date", ""), "nota": e.get("score", 0),
                    "total": e.get("total", 0), "erros": e.get("missed", [])} for e in meta.get("exams", [])],
        "streak": {"count": streak.get("count", 0), "best": streak.get("best", 0), "last": streak.get("last")},
        "xp": meta.get("xp", 0),
        "log": log,
        "glossario": [{"termo": _texto(g.get("termo", "")), "def": _texto(g.get("def", "")), "topico": g.get("topico")}
                      for g in _ler_json(os.path.join(d, "glossario.json"), [])],
    }
```

- [x] **Step 4: rodar e confirmar que passam**

Rode: `python3 -m pytest -q tests/test_painel.py`
Esperado: `6 passed`

---

### Task 4: `painel.render()` gera o HTML seguro e leve

**Arquivos:**
- Alterar: `scripts/painel.py`
- Criar: `scripts/painel/painel.css` e `scripts/painel/painel.js` (vazios nesta task; conteúdo na Task 5)
- Teste: `tests/test_painel.py`

**Depende de:** Task 3

**Contrato que esta task publica:** `painel.render(dados: dict, accent: str) -> str`. O JSON vai em
`<script type="application/json" id="dados">`, com `<` trocado por `<`.

- [x] **Step 1: escrever os testes que falham**

```python
# acrescentar em tests/test_painel.py
import re


def test_texto_com_script_sai_escapado(tema):
    # Arrange
    meta = json.loads((tema / "meta.json").read_text(encoding="utf-8"))
    meta["title"] = "</script><script>alert(1)</script>"
    (tema / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    # Act
    pagina = painel.render(painel.dados(str(tema), HOJE), "#2f6bf0")
    # Assert
    assert "<script>alert(1)" not in pagina
    assert pagina.count("</script>") == pagina.count("<script")


def test_cor_invalida_cai_no_padrao(tema):
    # Act
    pagina = painel.render(painel.dados(str(tema), HOJE), "red;}body{display:none")
    # Assert
    assert "display:none" not in pagina
    assert "--accent-base:#2f6bf0" in pagina


def test_sem_recurso_externo_alem_da_fonte(tema):
    # Act
    pagina = painel.render(painel.dados(str(tema), HOJE), "#2f6bf0")
    # Assert
    externos = re.findall(r'(?:src|href)="(https?://[^"]+)"', pagina)
    assert externos and all(u.startswith(("https://fonts.googleapis.com", "https://fonts.gstatic.com")) for u in externos)


def test_painel_de_50_topicos_cabe_no_limite(tmp_path):
    # Arrange
    mods = [{"n": m, "title": f"Módulo {m} com um título comprido de verdade",
             "topics": [{"title": f"Tópico {m}.{t}: um título longo como os reais costumam ser", "status": "pending"}
                        for t in range(10)]} for m in range(1, 6)]
    (tmp_path / "meta.json").write_text(json.dumps({"title": "T", "modules": mods}), encoding="utf-8")
    # Act
    pagina = painel.render(painel.dados(str(tmp_path), HOJE), "#2f6bf0")
    # Assert
    assert len(pagina.encode("utf-8")) < 150_000
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `python3 -m pytest -q tests/test_painel.py`
Esperado: FALHA com `AttributeError: module 'painel' has no attribute 'render'`

- [x] **Step 3: implementar `render` no `painel.py`**

```python
import theme

AQUI = os.path.dirname(os.path.abspath(__file__))
COR_PADRAO = "#2f6bf0"
FONTE = ('<link rel="preconnect" href="https://fonts.googleapis.com">'
         '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
         '<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800'
         '&display=swap" rel="stylesheet">')
PAGINA = """<!DOCTYPE html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%%TITULO%% · Study Buddy</title>
%%FONTE%%
%%TEMA_INIT%%
<style>%%TOKENS%%
%%CSS%%</style>
</head><body>
<div class="app app-bento" id="app"></div>
<script type="application/json" id="dados">%%DADOS%%</script>
<script>%%JS%%</script>
</body></html>
"""


def _arquivo(nome):
    with open(os.path.join(AQUI, "painel", nome), encoding="utf-8") as f:
        return f.read()


def render(d, accent):
    cor = accent if re.fullmatch(r"#[0-9a-fA-F]{3,8}", str(accent or "")) else COR_PADRAO
    blob = json.dumps(d, ensure_ascii=False).replace("<", "\\u003c")
    trocas = {"%%TITULO%%": html.escape(d["tema"]["titulo"]), "%%FONTE%%": FONTE,
              "%%TEMA_INIT%%": theme.THEME_INIT, "%%TOKENS%%": theme.TOKENS.replace("%%ACCENT%%", cor),
              "%%CSS%%": _arquivo("painel.css"), "%%DADOS%%": blob, "%%JS%%": _arquivo("painel.js")}
    pagina = PAGINA
    for k, v in trocas.items():
        pagina = pagina.replace(k, v)
    return pagina
```

Crie `scripts/painel/painel.css` e `scripts/painel/painel.js` vazios.

- [x] **Step 4: rodar e confirmar que passam**

Rode: `python3 -m pytest -q tests/test_painel.py`
Esperado: `10 passed`

---

### Task 5: CSS e JS do painel, portados do mockup aprovado

**Arquivos:**
- Alterar: `scripts/painel/painel.css`, `scripts/painel/painel.js`
- Teste: `tests/test_painel.py`

**Depende de:** Task 4 (lê `#dados`), Task 1 (caminho de cópia)

- [x] **Step 1: escrever o teste que falha**

```python
def test_js_e_css_do_painel_estao_na_pagina(tema):
    # Act
    pagina = painel.render(painel.dados(str(tema), HOJE), "#2f6bf0")
    # Assert
    assert "getElementById('dados')" in pagina
    assert ".b-grade" in pagina and ".b-nav" in pagina
    assert "'Plus Jakarta Sans'" in pagina
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_painel.py::test_js_e_css_do_painel_estao_na_pagina`
Esperado: FALHA no primeiro `assert`

- [x] **Step 3: portar o CSS**

Copie de `<scratchpad>/mockup-estudo/painel.css` só as regras usadas pelo Bento: o bloco comum (`.app`, `.btn`, `.lista`, `.dot`, `.vazio`, `.eyebrow`, `.logo`, `.td`, `.tn`), o bloco Bento (`.b-grade`, `.hero`, `.anel`, `.ring*`, `.mod-barras`, `.rev`, `.rev-cards`, `.fracos`, `.stats`, `.cal`, `.heat`, `.hd`, `.b-topo`), as visões comuns (`.vw-*`, `.cartas`/`.carta`, `.dia-lista`, `.vw-vazio`), o modal, o `.toast`, o bloco "menus ao lado" do Bento e o bloco "rodada 5" inteiro. Deixe de fora `.folha`, `.fita`, `.lombada`, `.divisorias`, `.cad*`, `.trilho`, `.est`, `.m-nav`, `.m-abas`, `.m-linha` e `.app-cad`. Troque `@container` por `@media` (a página não tem container) e acrescente no topo:

```css
:root { --warn:#b0701a; --display:'Plus Jakarta Sans',system-ui,sans-serif; --body:var(--display); --mono:var(--display); }
html[data-theme="dark"] { --warn:#e0a24a; }
*, *::before, *::after { box-sizing: border-box; }
body { margin: 0; background: var(--bg); color: var(--ink); font: 400 16px/1.55 var(--body); }
.app { container-type: normal; }
@media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation: none !important; transition: none !important; } }
```

- [x] **Step 4: portar o JS**

Parta de `<scratchpad>/mockup-estudo/painel.js` e da casca de
`variacoes.html` (o `nav.b-nav` com os 6 `data-ir` e os 7 `.pane`), que o JS passa a montar dentro
de `#app`. Mudanças:

```js
const D = JSON.parse(document.getElementById('dados').textContent);
const TEMA = D.tema.titulo;
const MODS = D.modulos.map(m => ({ n: m.n, title: m.titulo, topics: m.topicos.map(t => ({ s: t.s, t: t.titulo, st: t.estado, min: t.min, secoes: t.secoes, apostila: t.apostila })) }));
```

- estado: `S` é só de interface (`vista`, `topico`, `idx`, `virada`, `filtro`, `busca`, `glo`); os números vêm de `D` (`feitos` = tópicos `done`, `atual` = `D.atual`, `rev` = `D.revisoes.filter(r => r.vencida)`, `fracos`, `xp`, `streak`, `dias` = `new Set(D.log.map(e => e.dia))`, `HOJE = D.hoje`). Saem o `MutationObserver` do knob, os ganchos de URL `pg/tp/virar/prova` e os textos fixos (`CONCEITOS`, o diário de exemplo, a questão de exemplo).
- ações de dado viram `data-copiar`, com os textos da tabela do spec, trocando `<tema>` por `TEMA`: concluir (`Painel: concluí o tópico NN de TEMA`), começar (`Painel: quero começar o tópico NN de TEMA`), Acertei/Errei (`Painel: revisei "<conceito>" e acertei|errei`), Revisar com o tutor (`Painel: me revisa "<conceito>"`), Fazer a prova (`Painel: quero a prova do módulo N`), Pedir explicação (`Painel: me explica o tópico NN de TEMA`). No cartão de revisão, Acertei/Errei também avançam para o próximo cartão na tela.
- cartão: frente = `pergunta` ou o conceito; verso = `resposta` ou "Sem resposta guardada: revise com o tutor".
- Trilha: o 4º número é "Revisões na fila" (`D.revisoes.length`).
- Provas: cartão feito mostra `nota/total` e `erros`; liberada = todos os tópicos do módulo `done`.
- Diário: uma linha por item de `D.log` (mais recente primeiro): data, eventos, nota e `+xp`. Dia da grade mostra os eventos daquele dia.
- Tópico: subtítulos de `secoes`; "Abrir a apostila" (`href="topico-N.html"`) só com `apostila`; pendente mostra "ainda não escrito" e "Começar por este tópico".
- tema: botão no rodapé do menu alterna `document.documentElement.dataset.theme` e grava `localStorage['sb-theme']`, como a apostila.
- copiar: a função do spike (Task 1), com o resultado no `toast`.

- [x] **Step 5: rodar os testes da área**

Rode: `python3 -m pytest -q tests/`
Esperado: tudo passa

---

### Task 6: `build_study_page.py` grava o painel no `estudo.html`

**Arquivos:**
- Alterar: `scripts/build_study_page.py:1-20` (docstring), `:226-240` (`REDIRECT` e `_reading_time`), `:374-382` (gravação do `estudo.html`)
- Teste: `tests/test_build.py`

**Depende de:** Task 5

- [x] **Step 1: escrever o teste que falha**

```python
# tests/test_build.py
import build_study_page


def test_estudo_html_e_o_painel_mesmo_sem_conteudo(tema):
    # Act
    build_study_page.build(str(tema))
    # Assert
    pagina = (tema / "estudo.html").read_text(encoding="utf-8")
    assert 'id="dados"' in pagina
    assert "location.replace" not in pagina
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_build.py`
Esperado: FALHA (`id="dados"` ausente: o tema sem conteúdo gera a página "Ainda sem tópicos")

- [x] **Step 3: implementar**

Remova `REDIRECT` e `_reading_time`; importe o painel e use a mesma fórmula:

```python
import painel
...
        rt = painel.tempo_leitura(frag)
...
    estudo = os.path.join(d, "estudo.html")
    with open(estudo, "w", encoding="utf-8") as f:
        f.write(painel.render(painel.dados(d, date.today()), accent))
```

Na docstring: `<dir>/estudo.html        -> porta de entrada: o painel do tema`.

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/`
Esperado: tudo passa

- [x] **Step 5: apostila igual byte a byte**

Rode, com um tema fictício de 3 tópicos escritos em `$T` (copiado duas vezes):

```bash
P=/var/www/ai-marketplace/plugins/sw-study-buddy/skills/sw-study-buddy
python3 $P/scripts/build_study_page.py --dir $T/antes >/dev/null
python3 scripts/build_study_page.py --dir $T/depois >/dev/null
for f in $T/antes/topico-*.html; do cmp "$f" "$T/depois/$(basename $f)" && echo "igual $(basename $f)"; done
```

Esperado: `igual` para todos os `topico-N.html`.

---

### Task 7: `SKILL.md` e `retention.md`

**Arquivos:**
- Alterar: `SKILL.md:142` (passo 5), `SKILL.md:190-196` (páginas e servidor), `SKILL.md:262` (campos do `meta.json`)
- Alterar: `references/retention.md:14-20` (tabela de ações), `references/retention.md:83-95`

**Depende de:** Task 6

- [x] **Step 1: implementar + verificar**

No `SKILL.md`:
- passo 5: `review.py --action add ... --pergunta "<pergunta curta>" --resposta "<resposta em 1-2 frases>"` e `activity --xp 10 --nota "<o que foi visto>"`;
- linhas 194-195: o `estudo.html` é o **painel do tema** (continuar, trilha, revisões, provas, diário, glossário), e não mais um redirect; passe `http://127.0.0.1:8787/estudo.html`;
- linha 262: `log` entre os campos que só o `review.py` escreve;
- seção nova **"Pedidos vindos do painel"**, logo depois do bloco de páginas, com a tabela do spec (botão → texto `Painel: ...` → o que o tutor faz), com o texto abaixo.

```markdown
## Pedidos vindos do painel

Cada pedido que começa com `Painel:` veio de um botão do painel do tema (`estudo.html`). Faça o que
a tabela diz e termine sempre com `build_study_page.py`, para o painel mostrar o estado novo.

| Pedido | O que fazer |
|---|---|
| `Painel: concluí o tópico NN de <tema>` | `status` do tópico vira `done` e o próximo vira `current` no `meta.json`; `review.py --action add` com o conceito central, `--pergunta` e `--resposta`; `review.py --action activity --xp 10 --nota "Tópico NN concluído"` |
| `Painel: quero começar o tópico NN de <tema>` | o tópico vira `current` (o anterior `current` volta a `pending`); escreva `topicos/NN.html` |
| `Painel: revisei "<conceito>" e acertei` | `review.py --action ok --concept "<conceito>"` |
| `Painel: revisei "<conceito>" e errei` | `review.py --action fail --concept "<conceito>"`; explique o conceito de novo em 3-5 linhas |
| `Painel: me revisa "<conceito>"` | faça a pergunta no chat; conforme a resposta, `ok` ou `fail` |
| `Painel: quero a prova do módulo N` | aplique a prova do módulo; `review.py --action exam` com nota e erros |
| `Painel: me explica o tópico NN de <tema>` | modo Explicar sobre o tópico |
```

No `retention.md`: `--nota` em todas as ações, `--pergunta`/`--resposta` no `add` e no `fail` (texto novo substitui, ausente preserva) e o formato de `meta["log"]`.

Verifique: `grep -n "Painel:" SKILL.md | wc -l` → 6 ou mais; `grep -n "redireciona" SKILL.md` → nada.

---

### Task 8: conferência no navegador, suíte completa e sync

**Arquivos:**
- Alterar: `/var/www/ai-marketplace/CHANGELOG.md`
- Alterar: `/var/www/ai-marketplace/plugins/sw-study-buddy/` (pelo `make sync`)
- Teste: `tests/` (suíte completa)

**Depende de:** Task 7

- [x] **Step 1: gerar o painel de um tema fictício e de um tema vazio**

Rode: `python3 scripts/build_study_page.py --dir $T/depois` e o mesmo num tema só com `title`.

- [x] **Step 2: conferir no Playwright, como `file://`**

Desktop (1440×900) e celular (390×844), claro e escuro: as 7 páginas abrem pelo menu; filtros e busca da Trilha filtram; o cartão vira; Acertei avança e copia; tópico pendente mostra "ainda não escrito" sem link de apostila; o tema escuro persiste ao recarregar. Mande as fotos ao usuário.

- [x] **Step 3: suíte completa**

Rode: `python3 -m pytest -q tests/`
Esperado: tudo passa

- [ ] **Step 4: sync (com o ok do usuário no checkpoint)**

Rode: `cd /var/www/ai-marketplace && make sync SKILL=sw-study-buddy BUMP=minor`, entrada no `CHANGELOG.md` e `make check`.

## Ajustes durante a execução

- **2026-12-12** — Base da revisão final: 5efe68fca8bd6ecce776f261fd0bdafebe1324d2 (skill local copiada em scratchpad/painel/skill-antes).
- **2026-12-12** — Task 1 (spike): o Playwright bloqueia `file://`; no Chrome headless, sem clique de verdade, `navigator.clipboard` dá `NotAllowedError` e `execCommand` dá `false` (a página é contexto seguro). Sem clique real o teste não decide, então a Task 5 usa as três camadas: `clipboard` → `execCommand` → caixa com o texto selecionado e "Copie com Ctrl+C".
- **2026-12-12** — Task 5: o CSS foi montado do mockup com filtro por bloco (o filtro por linha quebrava regras de várias linhas); entrou um reset de `button`, as regras de celular do menu (o `@container` do mockup não vale fora do harness) e o botão de tema no rodapé do menu.
- **2026-12-12** — Task 6: `topico-1..3.html` de um tema fictício saíram byte a byte iguais aos da cópia publicada; `estudo.html` de 9 tópicos tem 62 KB.
- **2026-12-12** — Task 8: conferido em 11 larguras (320 a 1920 px) nas 7 páginas, sem transbordar nem cortar botão; as regras de largura do Bento passaram a contar o menu lateral (corte em 1200 px) e o menu do celular virou grade de 3 colunas. Tema novo e tema vazio conferidos.
- **2026-12-12** — Juiz e code review: 8 achados, todos corrigidos com teste (números do meta.json viram número, hoje ao abrir, recarga no build, troca de marcadores numa passada, Como funciona sempre, testes de pergunta/resposta, add/done no log e tema vazio). Suíte: 24 testes.
