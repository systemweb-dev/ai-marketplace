# Plano de implementação — sw-frontend-mockup-preview: destinos clicáveis e passe de polimento

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** o mockup sai com acabamento de produto, na tela inteira e com toda ação levando a um destino, e a
skill prova isso sem abrir janela antes de entregar a URL.

**Arquitetura:** o harness ganha um roteador por atributos (`data-ir`, `data-abre`, `data-fecha`), o `mkToast`, a
casca mais limpa (largura total, painel fechado, menu ⋯) e um modo `?checar=1` que clica em tudo e mede a
largura. O `scripts/checar.py` roda esse modo no Chrome headless em 3 larguras e imprime os problemas. A SKILL.md
troca "não capriche" pelo passe de polimento obrigatório e fica enxuta, com o detalhe movido para `references/`.

**Stack:** HTML/CSS/JS vanilla (harness), Python 3 da biblioteca padrão, `google-chrome --headless=new`, testes
com `unittest` (`python3 -m unittest discover -s tests`).

**Onde editar:** a cópia de trabalho é `~/.claude/skills/sw-frontend-mockup-preview/` (abaixo, `$SK`). Os caminhos
em "Arquivos" são os do plugin publicado neste repositório, com o mesmo caminho relativo; o `make sync` da Task 8
copia de `$SK` para cá. Nos comandos:

```bash
SK=~/.claude/skills/sw-frontend-mockup-preview
```

**Nenhum step abre janela de browser.** Tudo é `--headless=new`; nada de Playwright MCP.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| `checar.py` na página plantada: exatamente 2 falhas (1 morto + 1 estouro), saída 2 | Task 4, step 4 (`test_pagina_plantada_tem_exatamente_o_morto_e_o_estouro_como_falha`) |
| Harness sem parâmetros abre com `data-vw="full"` e o painel fechado | Task 5, step 4 (`test_abre_em_largura_total_com_o_painel_fechado`) |
| `wc -l SKILL.md` ≤ 300 | Task 7, step 6 (`test_skill_md_cabe_em_300_linhas`) |
| Suíte da skill inteira verde | Task 8, step 1 |

**Risco primeiro:** a suposição mais arriscada do spec é que o `--dump-dom` com `--virtual-time-budget` espera
um laço assíncrono de cliques terminar. Se for falsa, o `checar.py` inteiro muda de mecanismo; por isso a Task 1
é um spike.

---

### Task 1: Spike — o `--dump-dom` espera o laço de cliques? (descartável)

**Arquivos:**
- Criar: `$SPIKE/laco.html` (diretório temporário, fora do repo; o código do spike não vira produção)

**Depende de:** nada

**Deu certo se:** com `--virtual-time-budget=60000`, o JSON gravado pela página tem `n: 40` (os 40 cliques
contados), o tempo de parede é menor que 8 s, e a janela `--window-size=390,900` dá `largura: 390`.
**Se não:** (a) o laço não termina dentro do dump → pare e volte ao spec (a alternativa descartada era
Node + playwright-core, que instala ~10 MB e precisa de "sim" do dono); (b) a largura não dá 390 → na Task 4 o
`checar.py` passa `&vw=mobile` na janela de 390 (o harness mede contra a moldura, então o resultado continua certo);
(c) o servidor do `serve.py` trava o dump (step 4) → o `checar.py` aceita só arquivo, e a SKILL.md manda passar o
caminho do `index.html`.

- [x] **Step 1: escrever a página do spike**

```bash
SPIKE=$(mktemp -d)
cat > "$SPIKE/laco.html" <<'EOF'
<!doctype html><html><body><div id="caixa"></div><script>
const caixa = document.getElementById('caixa');
for (let i = 0; i < 40; i++) {
  const b = document.createElement('button');
  b.textContent = 'b' + i;
  b.onclick = () => { b.dataset.ok = '1'; };
  caixa.append(b);
}
(async () => {
  const espera = ms => new Promise(r => setTimeout(r, ms));
  let n = 0;
  for (const b of caixa.querySelectorAll('button')) { b.click(); await espera(80); if (b.dataset.ok) n++; }
  document.body.dataset.resultado = JSON.stringify({n, largura: innerWidth});
})();
</script></body></html>
EOF
echo "$SPIKE"
```

- [x] **Step 2: rodar com orçamento curto e longo, medindo o tempo de parede**

```bash
for budget in 3000 60000; do
  /usr/bin/time -f "budget=$budget parede=%es" google-chrome --headless=new --disable-gpu --no-sandbox \
    --hide-scrollbars --window-size=1280,900 --virtual-time-budget=$budget --dump-dom \
    "file://$SPIKE/laco.html" 2>&1 | grep -o 'data-resultado="[^"]*"\|budget=.*'
done
```

Esperado: com 3000, sem `data-resultado` ou com `n` < 40 (40 × 80 ms = 3,2 s virtuais); com 60000,
`data-resultado="{&quot;n&quot;:40,...}"` e `parede` de poucos segundos.

- [x] **Step 3: conferir a largura de 390 px**

```bash
google-chrome --headless=new --disable-gpu --no-sandbox --hide-scrollbars --window-size=390,900 \
  --virtual-time-budget=60000 --dump-dom "file://$SPIKE/laco.html" | grep -o '&quot;largura&quot;:[0-9]*'
```

Esperado: `&quot;largura&quot;:390`. Outro número = saída (b).

- [x] **Step 4: conferir que o servidor com live-reload (SSE aberto) não trava o dump**

```bash
cp "$SPIKE/laco.html" "$SPIKE/index.html"
python3 "$SK/scripts/serve.py" "$SPIKE" > "$SPIKE/serve.log" 2>&1 &
sleep 1; URL=$(grep -o 'MOCKUP_PREVIEW_URL=.*' "$SPIKE/serve.log" | cut -d= -f2)
timeout 60 google-chrome --headless=new --disable-gpu --no-sandbox --virtual-time-budget=60000 --dump-dom \
  "$URL" | grep -c 'data-resultado'
kill %1
```

Esperado: provavelmente `0`/timeout — o comentário de `Conversa.setUp` em `tests/test_harness_tela.py` diz que o SSE
do live-reload impede o tempo virtual de avançar. Isso é a saída (c), já prevista: a SKILL.md (Task 6) manda passar
o caminho do `index.html`. Se vier `1`, a URL do servidor também serve.

- [x] **Step 5: registrar a resposta**

Anote o resultado dos steps 2 a 4 em "Ajustes durante a execução" (fim deste arquivo): orçamento usado, tempo de
parede, largura real em 390 e se o servidor trava. Se alguma saída (a), (b) ou (c) valeu, ajuste as Tasks 4 e 6
antes de seguir.

```markdown
- **2026-12-14** — spike: budget 60000 → n=40 em <X> s; 390 → largura <Y>; serve.py <trava|não trava>.
```

---

### Task 2: Roteador do harness (`data-ir`, `data-abre`, `data-fecha`) e `mkToast`

**Arquivos:**
- Alterar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/assets/harness.html` (CSS antes de `/* harness:fim */`; o `#mk-toast` antes do `<script>` do harness; o JS antes de `// ---- atalhos ----`; o `Escape` no início do `keydown`)
- Teste: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/tests/test_harness_tela.py`

**Depende de:** Task 1

**Contrato que esta task publica:** `mkToast(texto: string)` (global) e `toastConta` (global, quantos toasts já
saíram); `fecharSobreposto(section)`; atributos `data-ir`/`data-tela`, `data-abre`/`data-gaveta`/`data-modal`,
`data-fecha`; classe `.mk-fundo`; elemento `#mk-toast`.

- [x] **Step 1: escrever os testes que falham** (no fim da classe `Tela` de `$SK/tests/test_harness_tela.py`, e a
  constante `ROTAS` logo depois de `TRES`)

```python
ROTAS = secao(1, """
  <nav><button data-ir="lista">Lista</button><button data-ir="detalhe">Detalhe</button>
       <button data-ir="relatorio">Relatório</button><button data-abre="filtros">Filtros</button></nav>
  <div data-tela="lista"><p>lista</p></div>
  <div data-tela="detalhe" hidden><p>detalhe</p></div>
  <aside data-gaveta="filtros" hidden><p>filtros</p><button data-fecha>Fechar</button></aside>""", ativa=True)
```

```python
    def test_roteador_data_ir_troca_a_tela_da_variacao(self):
        r = self.sondar(pagina(ROTAS), """
            document.querySelector('[data-ir="detalhe"]').click();
            const aberta = n => !document.querySelector('[data-tela="' + n + '"]').hidden;
            return {lista: aberta('lista'), detalhe: aberta('detalhe'),
                    atual: document.querySelector('[data-ir="detalhe"]').getAttribute('aria-current'),
                    antiga: document.querySelector('[data-ir="lista"]').getAttribute('aria-current')};""")

        self.assertEqual(r, {"lista": False, "detalhe": True, "atual": "page", "antiga": None})

    def test_roteador_destino_que_nao_existe_vira_toast_de_proxima_tela(self):
        r = self.sondar(pagina(ROTAS), """
            document.querySelector('[data-ir="relatorio"]').click();
            return {texto: $('mk-toast').textContent, visivel: !$('mk-toast').hidden, conta: toastConta};""")

        self.assertEqual(r, {"texto": "próxima tela: Relatório", "visivel": True, "conta": 1})

    def test_roteador_data_abre_abre_a_gaveta_e_esc_fecha(self):
        r = self.sondar(pagina(ROTAS), """
            const g = document.querySelector('[data-gaveta="filtros"]');
            document.querySelector('[data-abre="filtros"]').click();
            const aberta = !g.hidden && !!document.querySelector('.mk-fundo');
            document.body.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));
            return {aberta, fechada: g.hidden && !document.querySelector('.mk-fundo')};""")

        self.assertEqual(r, {"aberta": True, "fechada": True})

    def test_roteador_fundo_e_data_fecha_fecham_a_gaveta(self):
        r = self.sondar(pagina(ROTAS), """
            const g = document.querySelector('[data-gaveta="filtros"]');
            const abrir = () => document.querySelector('[data-abre="filtros"]').click();
            abrir(); document.querySelector('.mk-fundo').click(); const peloFundo = g.hidden;
            abrir(); g.querySelector('[data-fecha]').click(); const peloBotao = g.hidden;
            return {peloFundo, peloBotao, fundos: document.querySelectorAll('.mk-fundo').length};""")

        self.assertEqual(r, {"peloFundo": True, "peloBotao": True, "fundos": 0})
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd $SK && python3 -m unittest discover -s tests -k roteador`
Esperado: 4 FALHAS — a sonda responde `{"erro": "ReferenceError: toastConta is not defined"}` ou a tela não troca
(`detalhe: False`).

- [x] **Step 3: escrever o roteador**

CSS, logo antes da linha `  /* harness:fim */`:

```css
  /* roteador do mockup: o harness só posiciona; fundo, raio e sombra da gaveta e do modal são do mockup */
  section.variation { position: relative; }
  .mk-fundo { position: absolute; inset: 0; z-index: 40; background: rgb(0 0 0 / 0.35); }
  [data-gaveta] { position: absolute; top: 0; right: 0; bottom: 0; z-index: 41; width: min(420px, 100%); overflow: auto; }
  [data-modal] { position: absolute; top: 4rem; left: 50%; z-index: 41; width: min(560px, calc(100% - 2rem)); transform: translateX(-50%); }
  #mk-toast { position: fixed; left: 50%; bottom: 1.25rem; z-index: 80; transform: translateX(-50%);
    padding: 0.55rem 0.9rem; border-radius: 10px; background: var(--hz-ink); color: #fff;
    font: 600 13px/1.3 system-ui, -apple-system, 'Segoe UI', sans-serif; box-shadow: 0 8px 24px rgb(0 0 0 / 0.2); }
  #mk-toast[hidden] { display: none; }
```

HTML, na linha imediatamente antes do `<script>` que abre o script do harness (o último do arquivo):

```html
<div id="mk-toast" role="status" hidden></div>
```

JS, logo antes do comentário `  // ---- atalhos ----`:

```js
  // ---- roteador do mockup: data-ir troca a tela da variação, data-abre abre gaveta ou modal (1 nível).
  // Destino que não existe vira o toast "próxima tela: …"; o fundo, Esc e [data-fecha] fecham.
  let toastConta = 0, toastTimer = 0;
  function mkToast(texto) {
    const t = $('mk-toast');
    toastConta++;
    t.textContent = texto;
    t.hidden = false;
    clearTimeout(toastTimer);
    toastTimer = setTimeout(() => { t.hidden = true; }, 2600);
  }
  function fecharSobreposto(sec) {
    sec.querySelectorAll('[data-gaveta]:not([hidden]), [data-modal]:not([hidden])').forEach(x => { x.hidden = true; });
    sec.querySelectorAll('.mk-fundo').forEach(x => x.remove());
  }
  document.addEventListener('click', e => {
    const sec = e.target.closest('section.variation');
    if (!sec || document.body.hasAttribute('data-comentando')) return;
    if (e.target.closest('.mk-fundo, [data-fecha]')) { fecharSobreposto(sec); return; }
    const ir = e.target.closest('[data-ir]');
    const abre = e.target.closest('[data-abre]');
    const botao = ir || abre;
    if (!botao) return;
    const nome = CSS.escape(ir ? ir.dataset.ir : abre.dataset.abre);
    const alvo = sec.querySelector(ir ? '[data-tela="' + nome + '"]' : '[data-gaveta="' + nome + '"], [data-modal="' + nome + '"]');
    if (!alvo) { mkToast('próxima tela: ' + (botao.textContent.trim() || nome)); return; }
    fecharSobreposto(sec);
    if (ir) {
      sec.querySelectorAll('[data-tela]').forEach(t => { t.hidden = t !== alvo; });
      sec.querySelectorAll('[data-ir]').forEach(b => {
        if (b.dataset.ir === ir.dataset.ir) b.setAttribute('aria-current', 'page');
        else b.removeAttribute('aria-current');
      });
    } else {
      const fundo = document.createElement('div');
      fundo.className = 'mk-fundo';
      alvo.before(fundo);
      alvo.hidden = false;
    }
  });
```

No `keydown` (`document.addEventListener('keydown', e => {`), como primeira linha do corpo, antes da linha do
`Escape` do Comentar:

```js
    const sobreposto = e.key === 'Escape' && document.querySelector('section.variation [data-gaveta]:not([hidden]), section.variation [data-modal]:not([hidden])');
    if (sobreposto) { fecharSobreposto(sobreposto.closest('section.variation')); return; }
```

- [x] **Step 4: rodar e confirmar que passam, com os testes da tela**

Rode: `cd $SK && python3 -m unittest tests.test_harness_tela`
Esperado: todos PASSAM (os 4 novos e os que já existiam).

---

### Task 3: Modo `?checar=1` no harness e a leitura do resultado (`checar.medir`)

**Arquivos:**
- Alterar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/assets/harness.html` (função antes de `// ---- atalhos ----`; chamada no fim da inicialização; uma linha no comentário de parâmetros da URL, linha 42)
- Criar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/scripts/checar.py`
- Teste: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/tests/test_checar.py`

**Depende de:** Task 2 (usa `toastConta`, `fecharSobreposto`, `data-abre`)

**Contrato que esta task publica:** `body[data-checagem]` = JSON
`{largura, variacoes: [{n, titulo, mortos: [{texto, seletor}], naoAlcancados: [{texto, seletor}], estouros: [{seletor, ate, largura}], cobertura}]}`;
`checar.medir(url: str, largura: int) -> dict` (esse JSON); `checar.CHROME`.

- [x] **Step 1: escrever os testes que falham** (`$SK/tests/test_checar.py`)

```python
"""O passe de polimento: o modo ?checar=1 do harness e o scripts/checar.py.

Roda o harness de verdade no Chrome headless (sem janela). A página plantada tem um caso de cada: o que o
passe precisa acusar (botão morto, tabela que passa da tela) e o que ele não pode acusar (checkbox nativo,
aba já ativa, submit, botão escondido numa gaveta, botão marcado para ignorar).
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_harness_tela import CHROME, RAIZ, pagina, secao  # noqa: E402

sys.path.insert(0, str(RAIZ / "scripts"))
import checar  # noqa: E402

PLANTADA = pagina(secao(1, """
  <nav role="tablist"><button role="tab" aria-selected="true">Geral</button></nav>
  <button>Exportar</button>
  <button onclick="this.textContent = 'Salvo'">Salvar</button>
  <label><input type="checkbox"> Lembrar</label>
  <form><button type="submit">Enviar</button></form>
  <button data-checar="ignorar">Ajuda</button>
  <button data-abre="filtros">Filtros</button>
  <aside data-gaveta="filtros" hidden>
    <button onclick="this.classList.toggle('ligado')">Aplicar</button><button data-fecha>Fechar</button>
  </aside>
  <div class="tabela-larga" style="width: 1500px">tabela larga</div>""", ativa=True))

CHEIA = pagina(secao(1, """<header style="display: flex; justify-content: space-between">
  <b>Marca</b><b>Conta</b></header>""", ativa=True))

ESTREITA = pagina(secao(1, """<main style="max-width: 760px; margin: 0 auto">
  <h1>Relatório</h1><p style="text-align: right">fim</p></main>""", ativa=True))


def arquivo(html):
    pasta = Path(tempfile.mkdtemp())
    (pasta / "index.html").write_text(html, encoding="utf-8")
    return pasta / "index.html"


@unittest.skipUnless(CHROME, "sem Chrome na máquina")
class Modo(unittest.TestCase):
    """O que o harness grava em body[data-checagem]."""

    def test_classifica_cada_clique_da_pagina_plantada(self):
        v = checar.medir(arquivo(PLANTADA).as_uri(), 1280)["variacoes"][0]

        self.assertEqual([m["texto"] for m in v["mortos"]], ["Exportar"])
        self.assertEqual(v["naoAlcancados"], [])
        self.assertEqual([e["seletor"] for e in v["estouros"]], ["div.tabela-larga"])

    def test_largura_cheia_cobre_a_tela_e_coluna_estreita_nao(self):
        cheia = checar.medir(arquivo(CHEIA).as_uri(), 1920)["variacoes"][0]["cobertura"]
        estreita = checar.medir(arquivo(ESTREITA).as_uri(), 1920)["variacoes"][0]["cobertura"]

        self.assertGreaterEqual(cheia, 0.9)
        self.assertLess(estreita, 0.5)
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd $SK && python3 -m unittest tests.test_checar`
Esperado: ERRO `ModuleNotFoundError: No module named 'checar'`.

- [x] **Step 3: escrever `checar.medir`** (`$SK/scripts/checar.py`, primeira versão; a Task 4 completa)

```python
#!/usr/bin/env python3
"""Passe de polimento: prova que toda ação do mockup leva a algum lugar e que nada passa da tela.

Abre o index.html no Chrome headless (sem janela) em 390, 1280 e 1920 px com ?checar=1. O harness clica em
tudo dentro de cada variação, mede a largura e grava o resultado em body[data-checagem]; este script lê o
--dump-dom e imprime uma linha por problema.

Saída 0 = sem falha (avisos não reprovam) · 2 = clique morto ou estouro · 1 = não conseguiu rodar.
"""
import html
import json
import re
import shutil
import subprocess

CHROME = next((c for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)), None)


def medir(url, largura):
    """Roda o harness em ?checar=1 numa janela de `largura` px e devolve o JSON que ele gravou."""
    junta = "&" if "?" in url else "?"
    r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
                        f"--window-size={largura},900", "--virtual-time-budget=60000", "--dump-dom",
                        f"{url}{junta}checar=1"], capture_output=True, text=True, timeout=120)
    m = re.search(r'data-checagem="([^"]*)"', r.stdout)
    if not m:
        raise RuntimeError(f"o harness não gravou a checagem em {largura}px "
                           "(o index.html é de um harness antigo, ou a URL está fora do ar)")
    return json.loads(html.unescape(m.group(1)))
```

- [x] **Step 4: escrever o modo no harness**

JS, logo antes de `  // ---- atalhos ----` (depois do roteador da Task 2):

```js
  // ---- modo de checagem (?checar=1): clica em tudo de cada variação e mede a largura. O
  // scripts/checar.py lê o resultado em body[data-checagem]. Fora desse modo, nada disto roda.
  async function checarVariacoes() {
    const CLICAVEIS = 'a, button, [role=button], [role=tab], [data-ir], [data-abre], summary, input[type=checkbox], input[type=radio]';
    const espera = ms => new Promise(r => setTimeout(r, ms));
    const visivel = el => el.getClientRects().length > 0 && getComputedStyle(el).visibility !== 'hidden';
    const ignorado = el => el.disabled || el.closest('[data-checar="ignorar"]');
    const jaAtivo = el => el.getAttribute('aria-selected') === 'true' || el.getAttribute('aria-pressed') === 'true'
      || el.hasAttribute('aria-current') || el.checked === true;
    const desc = (el, sec) => ({
      texto: (el.textContent || el.getAttribute('aria-label') || el.value || '').trim().replace(/\s+/g, ' ').slice(0, 40),
      seletor: seletorDe(el, sec)});
    // o que sairia da página conta como vivo e não derruba o laço
    let interceptados = 0;
    window.alert = window.confirm = window.prompt = () => { interceptados++; return true; };
    window.open = () => { interceptados++; return null; };
    document.addEventListener('submit', e => { e.preventDefault(); interceptados++; }, true);
    document.addEventListener('click', e => {
      const a = e.target.closest('a[href]');
      if (a && (a.target === '_blank' || !a.getAttribute('href').startsWith('#'))) { e.preventDefault(); interceptados++; }
    }, true);
    document.body.dataset.limpo = '1';
    setVw(p.get('vw') === 'mobile' ? 'mobile' : 'full');   // mede contra a janela, salvo o recurso do 390 (Task 1, saída b)
    const resultado = [];
    for (let i = 0; i < variations.length; i++) {
      activate(i);
      await espera(50);
      const sec = variations[i], f = frame.getBoundingClientRect();
      // largura: estouro = passa da moldura sem rolagem própria; cobertura = faixa ocupada por texto e controles
      const estouros = [];
      for (const el of sec.querySelectorAll('*')) {
        if (!visivel(el)) continue;
        const r = el.getBoundingClientRect();
        if (r.right <= f.right + 1 || r.left >= f.right || estouros.some(x => x.el.contains(el))) continue;
        let rola = false;
        for (let p = el.parentElement; p && p !== sec.parentElement && !rola; p = p.parentElement) {
          rola = /auto|scroll/.test(getComputedStyle(p).overflowX);
        }
        if (!rola) estouros.push({el, ate: Math.round(r.right - f.left)});
      }
      let esq = Infinity, dir = -Infinity;
      const marca = r => { if (r.width > 0 && r.height > 0) { esq = Math.min(esq, r.left); dir = Math.max(dir, r.right); } };
      const textos = document.createTreeWalker(sec, NodeFilter.SHOW_TEXT);
      for (let t = textos.nextNode(); t; t = textos.nextNode()) {
        if (!t.data.trim()) continue;
        const faixa = document.createRange();
        faixa.selectNodeContents(t);
        Array.from(faixa.getClientRects()).forEach(marca);
      }
      sec.querySelectorAll('img, svg, video, canvas, input, select, textarea, button').forEach(el => { if (visivel(el)) marca(el.getBoundingClientRect()); });
      const cobertura = dir > esq ? Math.round((Math.min(dir, f.right) - Math.max(esq, f.left)) / f.width * 100) / 100 : 1;
      // cliques: rodadas até não sobrar clicável novo visível; o estado não volta ao inicial
      let mudou = 0;
      const obs = new MutationObserver(r => { mudou += r.length; });
      obs.observe(sec, {attributes: true, childList: true, subtree: true, characterData: true});
      const estado = () => Array.from(sec.querySelectorAll('input, select, textarea, details, dialog'),
        c => c.checked + '|' + c.value + '|' + c.open).join() + location.hash + '|' + toastConta + '|' + interceptados;
      const testados = new Set(), mortos = [];
      for (let rodada = 0; rodada < 25; rodada++) {
        const novos = Array.from(sec.querySelectorAll(CLICAVEIS))
          .filter(el => !testados.has(el) && !ignorado(el) && visivel(el))
          .sort((a, b) => a.hasAttribute('data-fecha') - b.hasAttribute('data-fecha'));   // fechar por último
        if (!novos.length) break;
        for (const el of novos) {
          if (!visivel(el)) continue;   // um clique anterior escondeu: fica para quando reaparecer
          testados.add(el);
          if (jaAtivo(el)) continue;
          const antes = estado();
          mudou = 0;
          el.click();
          await espera(80);
          mudou += obs.takeRecords().length;
          if (!mudou && estado() === antes) mortos.push(desc(el, sec));
        }
      }
      obs.disconnect();
      resultado.push({
        n: i + 1, titulo: sec.dataset.title || '', mortos, cobertura,
        naoAlcancados: Array.from(sec.querySelectorAll(CLICAVEIS)).filter(el => !testados.has(el) && !ignorado(el)).map(el => desc(el, sec)),
        estouros: estouros.map(x => ({seletor: seletorDe(x.el, sec), ate: x.ate, largura: Math.round(f.width)}))});
    }
    document.body.dataset.checagem = JSON.stringify({largura: innerWidth, variacoes: resultado});
  }
```

No fim da inicialização, logo depois da última linha `  depoisDeMudar();` (antes de `</script>`):

```js
  if (p.has('checar')) checarVariacoes();
```

No comentário de parâmetros da URL (linha 42, a que termina em `?painel=0, ?limpo=1`), acrescente ao fim:

```
, ?checar=1 (o passe de polimento: scripts/checar.py)
```

- [x] **Step 5: rodar e confirmar que passam**

Rode: `cd $SK && python3 -m unittest tests.test_checar tests.test_harness_tela`
Esperado: todos PASSAM. Se `mortos` vier com mais itens, o texto de cada um diz qual caso plantado o laço
classificou errado; corrija o critério, não o teste.

---

### Task 4: `checar.py` completo — 3 larguras, relatório e saída 0/2/1

**Arquivos:**
- Alterar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/scripts/checar.py`
- Teste: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/tests/test_checar.py`

**Depende de:** Task 3

**Contrato que esta task publica:** `python3 scripts/checar.py <index.html | pasta | URL>` → linhas
`v<n> · <título>: clique morto — "<texto>" (<seletor>)`, `v<n> · <título> · <L>px: passa da tela em <seletor> (<ate>px > <largura>px)`,
`aviso · …`; saída 0/2/1.

- [x] **Step 1: escrever os testes que falham** (no fim de `$SK/tests/test_checar.py`; o 4º teste veio do spike, saída c)

```python
@unittest.skipUnless(CHROME, "sem Chrome na máquina")
class Cli(unittest.TestCase):
    """O scripts/checar.py de ponta a ponta: 3 larguras, uma linha por problema, saída 0/2/1."""

    def rodar(self, alvo):
        return subprocess.run([sys.executable, str(RAIZ / "scripts" / "checar.py"), str(alvo)],
                              capture_output=True, text=True, timeout=300)

    def test_pagina_plantada_tem_exatamente_o_morto_e_o_estouro_como_falha(self):
        r = self.rodar(arquivo(PLANTADA))

        falhas = [linha for linha in r.stdout.splitlines() if not linha.startswith("aviso")]
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertEqual(len(falhas), 2, r.stdout)
        self.assertIn('v1 · V1: clique morto — "Exportar"', falhas[0])
        self.assertIn("v1 · V1 · 390px: passa da tela em div.tabela-larga", falhas[1])

    def test_conteudo_estreito_so_avisa_e_sai_zero(self):
        r = self.rodar(arquivo(ESTREITA))

        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertRegex(r.stdout, r"aviso · v1 · V1 · 1920px: conteúdo usa \d+% da largura \(mínimo 80%\)")

    def test_pagina_sem_o_harness_de_checagem_sai_um(self):
        r = self.rodar(arquivo("<!doctype html><p>sem harness</p>"))

        self.assertEqual(r.returncode, 1)
        self.assertIn("não gravou a checagem", r.stderr)

    def test_url_do_servidor_e_recusada_com_o_motivo(self):
        r = self.rodar("http://localhost:8765/")

        self.assertEqual(r.returncode, 1)
        self.assertIn("passe o caminho do index.html", r.stderr)
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd $SK && python3 -m unittest tests.test_checar -k Cli`
Esperado: 4 FALHAS — o script termina sem imprimir nada e com saída 0 (ainda não tem `main`).

- [x] **Step 3: completar o `checar.py`**

Troque o bloco de imports e acrescente, depois de `medir`, as funções e o `main`:

```python
import html
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LARGURAS = (390, 1280, 1920)
```

```python
def url_de(alvo):
    """O index.html ou a pasta do mockup. A URL do serve.py não serve: o live-reload (SSE aberto) trava o
    tempo virtual do Chrome headless e o dump nunca sai (spike da Task 1)."""
    if re.match(r"https?://", alvo):
        raise RuntimeError("passe o caminho do index.html, não a URL do serve.py (o live-reload trava a checagem)")
    caminho = Path(alvo).resolve()
    return (caminho / "index.html" if caminho.is_dir() else caminho).as_uri()


def relatorio(medidas):
    """[(largura, json)] -> (falhas, avisos): uma linha por problema, sem repetir o mesmo em outra largura."""
    falhas, avisos, nao_alcancado = {}, {}, {}
    for largura, r in medidas:
        for v in r["variacoes"]:
            nome = f"v{v['n']} · {v['titulo']}"
            for m in v["mortos"]:
                falhas.setdefault(("morto", nome, m["seletor"]),
                                  f'{nome}: clique morto — "{m["texto"]}" ({m["seletor"]})')
            for e in v["estouros"]:
                falhas.setdefault(("estouro", nome, e["seletor"]),
                                  f"{nome} · {largura}px: passa da tela em {e['seletor']} ({e['ate']}px > {e['largura']}px)")
            for n in v["naoAlcancados"]:
                nao_alcancado.setdefault((nome, n["seletor"]), [0, n["texto"]])[0] += 1
            if largura == LARGURAS[-1] and v["cobertura"] < 0.8:
                avisos[(nome, "largura")] = (f"aviso · {nome} · {largura}px: conteúdo usa "
                                             f"{round(v['cobertura'] * 100)}% da largura (mínimo 80%)")
    # não alcançado em uma largura e testado em outra (menu que só existe no mobile) não é aviso
    for (nome, seletor), (vezes, texto) in nao_alcancado.items():
        if vezes == len(medidas):
            avisos[(nome, seletor)] = f'aviso · {nome}: não alcançado — "{texto}" ({seletor})'
    return list(falhas.values()), list(avisos.values())


def main(argv):
    if len(argv) != 2:
        print("uso: checar.py <index.html | pasta do mockup | URL>", file=sys.stderr)
        return 1
    if not CHROME:
        print("checar: sem Chrome ou Chromium na máquina; o passe de polimento ficou sem prova automática",
              file=sys.stderr)
        return 1
    try:
        url = url_de(argv[1])
        with ThreadPoolExecutor() as pool:
            medidas = list(zip(LARGURAS, pool.map(lambda w: medir(url, w), LARGURAS)))
    except (RuntimeError, subprocess.TimeoutExpired, json.JSONDecodeError) as e:
        print(f"checar: {e}", file=sys.stderr)
        return 1
    falhas, avisos = relatorio(medidas)
    print("\n".join(falhas + avisos) or "checar: toda ação leva a algum lugar e nada passa da tela")
    return 2 if falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
```

O spike (Task 1, saída b) mostrou que a janela de 390 dá 500 px: troque em `medir` a linha da URL por:

```python
                        f"{url}{junta}checar=1" + ("&vw=mobile" if largura == LARGURAS[0] else "")],
```

- [x] **Step 4: rodar e confirmar que passam**

Rode: `cd $SK && chmod +x scripts/checar.py && python3 -m unittest tests.test_checar`
Esperado: 6 PASSAM.

---

### Task 5: Casca mais limpa — largura total, painel fechado e menu ⋯

**Arquivos:**
- Alterar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/assets/harness.html` (símbolo do ícone, toolbar, `.hz-stage`, CSS do menu, `setLivre`/`livreSw`, `salvarEstado`, `mostrarDetector`, `setPainel` inicial)
- Teste: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/tests/test_harness_tela.py`

**Depende de:** Task 2

**Contrato que esta task publica:** `#hz-mais` (botão), `#hz-menu` (lista), `#hz-ponto-mais` (ponto do detector);
ids `hz-comparar`, `hz-livre`, `hz-comentar`, `hz-detector-selo` agora dentro de `#hz-menu`.

- [x] **Step 1: escrever os testes que falham** (fim da classe `Tela`)

```python
    def test_abre_em_largura_total_com_o_painel_fechado(self):
        r = self.sondar(pagina(*TRES), "return {vw: stage.dataset.vw, painel: document.body.dataset.painel, url: location.search};")

        self.assertEqual(r, {"vw": "full", "painel": "fechado", "url": ""})

    def test_desligar_a_largura_livre_volta_para_total(self):
        r = self.sondar(pagina(*TRES), """
            livreSw.checked = false;
            livreSw.dispatchEvent(new Event('change'));
            return {vw: stage.dataset.vw, url: location.search};""", "?vw=livre&w=700")

        self.assertEqual(r, {"vw": "full", "url": ""})

    def test_menu_mais_guarda_os_quatro_controles_e_repete_o_detector(self):
        r = self.sondar(pagina(*TRES), """
            const menu = $('hz-menu');
            const dentro = ['hz-comparar', 'hz-livre', 'hz-comentar', 'hz-detector-selo'].map(id => menu.contains($(id)));
            const fechado = menu.hidden;
            $('hz-mais').click();
            const aberto = !menu.hidden;
            document.body.click();
            mostrarDetector({achados: [], variacoes: 3});
            return {dentro, fechado, aberto, fechaFora: menu.hidden, ponto: $('hz-ponto-mais').dataset.estado};""")

        self.assertEqual(r, {"dentro": [True, True, True, True], "fechado": True, "aberto": True,
                             "fechaFora": True, "ponto": "limpo"})
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd $SK && python3 -m unittest discover -s tests -k largura_total -k livre_volta -k menu_mais`
Esperado: 4 testes, 3 FALHAS (`vw: "desktop"`, `painel: "aberto"`, `menu` nulo); o 4º é o antigo
`test_largura_total_nao_tem_margem_nem_moldura`, que o `-k largura_total` também pega e que passa.

- [x] **Step 3: mudar a casca**

Símbolo do ícone, junto dos outros `<symbol>` (depois de `hz-i-comentar`):

```html
  <symbol id="hz-i-mais" viewBox="0 0 24 24"><circle cx="5" cy="12" r="1.7" fill="currentColor"/><circle cx="12" cy="12" r="1.7" fill="currentColor"/><circle cx="19" cy="12" r="1.7" fill="currentColor"/></symbol>
```

Troque o bloco inteiro `<div class="hz-toolbar"> … </div>` (do `<div class="hz-toolbar">` até o `</div>` antes de
`<div class="hz-main">`) por:

```html
<div class="hz-toolbar">
  <div class="hz-group hz-group--tabs" id="hz-tabs"><!-- variation tabs injected here when >1 --></div>

  <div class="hz-seg" role="group" aria-label="Largura da tela">
    <button class="hz-btn" data-vw="mobile"  title="Mobile (390px) · 1"><svg class="hz-ico"><use href="#hz-i-mobile"/></svg></button>
    <button class="hz-btn" data-vw="tablet"  title="Tablet (768px) · 2"><svg class="hz-ico"><use href="#hz-i-tablet"/></svg></button>
    <button class="hz-btn" data-vw="desktop" title="Desktop (1280px) · 3"><svg class="hz-ico"><use href="#hz-i-desktop"/></svg></button>
    <button class="hz-btn is-active" data-vw="full" title="Largura total, sem moldura · 4"><svg class="hz-ico"><use href="#hz-i-full"/></svg></button>
  </div>
  <button class="hz-btn" id="hz-theme" title="Alternar tema do canvas · T"><svg class="hz-ico"><use href="#hz-i-sol"/></svg></button>
  <span class="hz-sep"></span>
  <div class="hz-mais">
    <button class="hz-btn" id="hz-mais" title="Mais: comparar, largura livre, comentar, detector" aria-haspopup="menu" aria-expanded="false">
      <svg class="hz-ico"><use href="#hz-i-mais"/></svg><i class="hz-ponto" id="hz-ponto-mais"></i></button>
    <div class="hz-menu" id="hz-menu" hidden>
      <button class="hz-btn" id="hz-comparar" title="Comparar as variações lado a lado · C" aria-pressed="false">
        <svg class="hz-ico"><use href="#hz-i-comparar"/></svg><span class="hz-label-longa">Comparar</span></button>
      <label class="hz-switch" title="Largura livre: arraste a borda do canvas · L">
        <input type="checkbox" role="switch" id="hz-livre"><i></i><span class="hz-label-longa">Largura livre</span></label>
      <button class="hz-btn" id="hz-comentar" title="Comentar: clique num elemento e escreva o ajuste · K" aria-pressed="false">
        <svg class="hz-ico"><use href="#hz-i-comentar"/></svg><span class="hz-label-longa">Comentar</span></button>
      <button class="hz-btn hz-selo" id="hz-detector-selo" data-estado="carregando" title="Detector anti-slop"><i></i><span>Detector</span></button>
    </div>
  </div>
  <button class="hz-btn" id="hz-painel-botao" title="Mostrar ou esconder o painel · P" aria-pressed="false"><svg class="hz-ico"><use href="#hz-i-painel"/></svg></button>
</div>
```

No stage, troque `<div class="hz-stage" data-vw="desktop">` por:

```html
    <div class="hz-stage" data-vw="full">
```

CSS, logo antes do bloco `  body[data-limpo] .hz-toolbar, …`:

```css
  .hz-mais { position: relative; }
  .hz-mais > .hz-btn { position: relative; }
  .hz-mais > .hz-btn .hz-ponto { position: absolute; top: 5px; right: 5px; }
  .hz-menu { position: absolute; top: calc(100% + 6px); right: 0; z-index: 50; min-width: 210px; display: grid; gap: 2px;
    padding: 6px; background: var(--hz-surface); border: 1px solid var(--hz-line); border-radius: 10px;
    box-shadow: 0 12px 32px rgb(0 0 0 / 0.16); }
  .hz-menu[hidden] { display: none; }
  .hz-menu .hz-btn, .hz-menu .hz-switch { justify-content: flex-start; width: 100%; padding: 0.45rem 0.55rem; }
  .hz-menu .hz-label-longa { display: inline; }
```

JS do menu, logo depois de `painelBtn.addEventListener('click', …);`:

```js
  const maisBtn = $('hz-mais'), menu = $('hz-menu');
  function setMenu(aberto) { menu.hidden = !aberto; maisBtn.setAttribute('aria-expanded', String(aberto)); }
  maisBtn.addEventListener('click', e => { e.stopPropagation(); setMenu(menu.hidden); });
  menu.addEventListener('click', e => { if (e.target.closest('button')) setMenu(false); });
  document.addEventListener('click', e => { if (!menu.hidden && !e.target.closest('#hz-menu')) setMenu(false); });
```

Em `livreSw.addEventListener('change', …)`, troque `else setVw('desktop');` por:

```js
    else setVw('full');
```

Em `salvarEstado()`, troque `if (stage.dataset.vw !== 'desktop') q.set('vw', stage.dataset.vw);` por:

```js
    if (stage.dataset.vw !== 'full') q.set('vw', stage.dataset.vw);
```

Em `mostrarDetector`, troque a linha `selo.dataset.estado = $('hz-ponto-detector').dataset.estado = falhas ? …` por:

```js
    selo.dataset.estado = $('hz-ponto-detector').dataset.estado = $('hz-ponto-mais').dataset.estado = falhas ? 'falha' : (avisos ? 'aviso' : 'limpo');
```

Na inicialização, troque a linha do `setPainel(… painelSalvo !== '0');` por (painel fechado até o usuário abrir uma vez):

```js
  setPainel(p.get('painel') === '0' ? false : p.get('painel') === '1' ? true : painelSalvo === '1');
```

- [x] **Step 4: rodar e confirmar que passam, com os testes da área**

Rode: `cd $SK && python3 -m unittest tests.test_harness_tela tests.test_harness_knobs tests.test_checar`
Esperado: todos PASSAM. Se um teste antigo quebrar por depender do padrão `desktop` ou do painel aberto, ele passa
a informar `?vw=desktop` ou `?painel=1` explícito (registre em "Ajustes durante a execução").

---

### Task 6: SKILL.md — comportamento (vitrine, ações com destino, passe obrigatório)

**Arquivos:**
- Alterar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/SKILL.md` (linhas 44-47, 65-66, 203, 225-230, 359-372, 449-508, 661)

**Depende de:** Tasks 2-5

Teste: verificação por `grep` (texto de instrução não tem suíte; os steps dizem o que conferir).

- [x] **Step 1: trocar o "não capriche"** (linhas 44-47, o parágrafo "Princípio central: …") por:

```markdown
Princípio central: **o mockup é descartável no código, nunca no acabamento.** Ele não precisa seguir as
convenções do projeto (kebab-case e estilos inline são OK nele); só o código aplicado no passo final segue as
regras e passa pelo sw-code-review. Mas **o mockup é a vitrine**: toda variação, ousada ou contida, chega com
acabamento de produto SaaS polido, na tela inteira e com toda ação levando a algum lugar. O usuário não deveria
precisar pedir "deixa mais bonito" nem "deixa clicável": se pediu, o primeiro render falhou.
```

- [x] **Step 2: tirar a pergunta da auto-conferência e ajustar as menções**

Apague o item das linhas 65-66 (`- **Auto-conferência do render** (passo 5b) — oferecer conferir por screenshot antes`
e a linha seguinte). Na linha 203, troque `(e, se houver auto-conferência, captura os dois temas)` por
`(e o passe de polimento fotografa os dois temas)`. Na linha 298, troque `apareçam nos screenshots da auto-conferência`
por `apareçam nas fotos do passe de polimento`. Troque o item **Barra (uma linha)** (linhas 225-230) por:

```markdown
  - **Barra (uma linha):** abas das variações · larguras 📱 390 / tablet 768 / desktop 1280 / **largura total**
    (o padrão: sem margem nem moldura, de borda a borda) · tema · menu **⋯** com **Comparar** (cada coluna é um
    container próprio, então `@container` vale por coluna), **Largura livre** (arrasta a borda do canvas e mostra
    os px), **Comentar** e o selo do **Detector**; o ponto no ⋯ mostra o estado do detector · painel (abre fechado
    na primeira visita e lembra a escolha).
```

- [x] **Step 3: trocar "Interatividade" por "Ações e destinos"** (linhas 359-372, de `**Interatividade (adicione quando`
  até a linha `**canvas único com toggle de tema**, …`) por:

```markdown
**Ações e destinos (obrigatório).** Antes de escrever o markup, liste as ações de cada tela: todo botão, link,
item de menu, aba e linha clicável. Cada uma ganha um destino real, **1 nível**:

| A ação... | vira | marcação |
|---|---|---|
| leva a outra página (menu, "ver todos", "detalhe") | outra tela na mesma variação | `<button data-ir="pedidos">` + `<div data-tela="pedidos" hidden>` |
| abre filtro, edição ou detalhe lateral | gaveta | `<button data-abre="filtros">` + `<aside data-gaveta="filtros" hidden>` |
| pede confirmação ou formulário curto | modal | `<button data-abre="novo">` + `<div data-modal="novo" hidden>` |
| alterna conteúdo no lugar | aba, toggle, expandir | JS do próprio mockup |
| iria um nível além | aviso de próxima tela | `data-ir` sem `data-tela` correspondente: o toast mostra `próxima tela: <texto do botão>` |

O harness faz o roteamento: `data-ir` mostra a tela e marca o botão com `aria-current="page"`; `data-abre` abre a
gaveta ou o modal sobre um fundo; o fundo, `Esc` e qualquer `[data-fecha]` fecham. A primeira tela fica sem
`hidden`; as outras, as gavetas e os modais, com `hidden`. A aparência da gaveta e do modal (fundo, raio, sombra,
padding) é do mockup, com os tokens dele; o harness só posiciona. Para confirmar uma ação sem destino (salvo,
copiado, enviado), chame `mkToast('Pedido salvo')`.

Comportamento no lugar (toggle que alterna estado, delete que remove o card com fade, contador) é JS vanilla
inline, sempre com `querySelectorAll` + `closest()`: há **múltiplas instâncias** (vários cards, e o JS roda sobre
todas as variações, inclusive as abas inativas no DOM), e um seletor singular ligaria só uma. Botão que de
propósito não faz nada (o "Ajuda" do rodapé) leva `data-checar="ignorar"`, com parcimônia: o passe de polimento
(passo 5b) acusa todo o resto.
```

- [x] **Step 4: trocar o passo 5b inteiro** (da linha `### 5b. Auto-conferência do render (opcional …` até a linha
  antes de `### 6. Iterar`) por:

````markdown
### 5b. Passe de polimento (obrigatório, antes de entregar a URL)

O primeiro render é o que o usuário julga. Não entregue a URL sem este passe, e não pergunte se deve fazê-lo:

1. **Cliques e largura**, sem abrir janela:

   ```bash
   python3 <skill-dir>/scripts/checar.py /tmp/mockup-preview/<slug>/index.html
   ```

   Ele abre o mockup no Chrome headless em 390, 1280 e 1920 px, clica em tudo dentro de cada variação e mede a
   largura. Saída **0** = passou (avisos não reprovam); **2** = há clique morto ou conteúdo passando da tela;
   **1** = não conseguiu rodar.
   - **Clique morto:** dê destino ("Ações e destinos", passo 4) ou, se for de propósito, `data-checar="ignorar"`.
   - **Passa da tela:** o layout não reflui nessa largura; corrija com `@container`, `minmax`, `flex-wrap` ou
     rolagem própria (`overflow-x: auto`) no contêiner da tabela.
   - **Aviso de largura (1920 px):** o conteúdo usa menos de 80% da tela. O padrão é ocupar a tela; coluna
     estreita só no modo *ler*.
   - **Aviso de não alcançado:** o botão nunca ficou visível; confira se a tela dele tem caminho.
2. **Fotos**, também sem janela, de cada variação no desktop e no mobile (e no escuro, se o tema é **Ambos**):

   ```bash
   google-chrome --headless=new --disable-gpu --no-sandbox --hide-scrollbars \
     --window-size=1280,900 --virtual-time-budget=1500 \
     --screenshot=/tmp/mockup-preview/<slug>/v1-desk.png "file:///tmp/mockup-preview/<slug>/index.html?limpo=1&v=1"
   # mobile: --window-size=390,844 e "&vw=mobile"; escuro: "&theme=dark"; outra variação: "&v=2"
   ```

   Olhe cada foto com o olho de quem vai usar: hierarquia clara, ritmo de espaçamento, alinhamento, contraste,
   estados vazios e de erro, nenhum ícone faltando, nada cortado. Confira contra `references/piso-e-recusas.md`.
3. **Corrija tudo de uma vez e confira de novo uma vez** (o `checar.py` e as fotos das telas afetadas). Depois pare.
4. Entregue a URL com uma linha do que o passe conferiu (ex.: "3 variações, 41 cliques, 390 a 1920 px, sem falha").

Sem Chrome na máquina (`checar.py` sai 1), diga ao usuário que o passe ficou sem prova automática; não pule em
silêncio. Não use o Playwright MCP aqui: ele abre janela e atrapalha quem está usando a máquina. Apague as fotos
ao terminar.
````

- [x] **Step 5: atualizar o checklist** (linha 661, `- [ ] **Ofereceu a auto-conferência por screenshot** …`) por:

```markdown
- [ ] **Toda ação com destino** (tela, gaveta, modal, aba ou toast de próxima tela), 1 nível?
- [ ] **Passe de polimento** (passo 5b): `checar.py` saiu 0 e as fotos foram olhadas antes de entregar a URL?
```

- [x] **Step 6: verificar**

```bash
cd $SK
grep -c "caprichando" SKILL.md                                  # esperado: 0
grep -c "Auto-conferência\|auto-conferência" SKILL.md          # esperado: 0
grep -n "Playwright" SKILL.md                                   # esperado: só a linha "Não use o Playwright MCP aqui"
grep -c "checar.py" SKILL.md                                    # esperado: 2 ou mais
grep -n "data-ir\|data-abre\|mkToast" SKILL.md | head          # esperado: a tabela "Ações e destinos"
python3 -m unittest discover -s tests 2>&1 | tail -3            # nenhum teste lê a SKILL.md: continua verde
```

---

### Task 7: SKILL.md enxuta — detalhe movido para `references/` (≤ 300 linhas)

**Arquivos:**
- Alterar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/SKILL.md`
- Alterar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/token-extraction.md` (recebe "Projeto sem design system")
- Alterar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/animacoes.md` (recebe o guard e a nota de abas)
- Criar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/tela-do-preview.md`
- Criar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/primeiro-render.md`
- Criar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/direcao.md`
- Criar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/detector.md`
- Criar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/iterar.md`
- Criar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/aplicar-e-fidelidade.md`
- Criar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/perguntas.md`
- Criar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/passe-de-polimento.md`
- Teste: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/tests/test_skill_md.py`

**Depende de:** Task 6

**Regra desta task:** o texto é **movido**, não reescrito. Só as linhas-ponteiro que ficam no lugar são novas.

- [x] **Step 1: escrever o teste que falha** (`$SK/tests/test_skill_md.py`)

```python
"""A SKILL.md fica enxuta e não aponta para reference que não existe."""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SKILL = (RAIZ / "SKILL.md").read_text(encoding="utf-8")


class SkillMd(unittest.TestCase):
    def test_skill_md_cabe_em_300_linhas(self):
        self.assertLessEqual(SKILL.count("\n"), 300)

    def test_toda_reference_citada_existe(self):
        citadas = set(re.findall(r"references/[a-z0-9-]+\.md", SKILL))

        faltando = [c for c in sorted(citadas) if not (RAIZ / c).exists()]
        self.assertEqual(faltando, [])
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd $SK && python3 -m unittest tests.test_skill_md`
Esperado: FALHA em `test_skill_md_cabe_em_300_linhas` (cerca de 690 > 300); o outro passa.

- [x] **Step 3: criar o movedor (descartável, fora do repo)**

```bash
MOVER=$(mktemp -d)/mover.py
cat > "$MOVER" <<'EOF'
"""Move o trecho [início, fim) da SKILL.md para o fim de um reference e deixa o ponteiro no lugar."""
import sys
from pathlib import Path

skill, destino = Path(sys.argv[1]), Path(sys.argv[2])
inicio, fim, ponteiro = sys.argv[3], sys.argv[4], sys.argv[5]
texto = skill.read_text(encoding="utf-8")
a = texto.index(inicio)
b = texto.index(fim, a + len(inicio))
anterior = destino.read_text(encoding="utf-8").rstrip("\n") + "\n\n" if destino.exists() else ""
destino.write_text(anterior + texto[a:b].rstrip("\n") + "\n", encoding="utf-8")
skill.write_text(texto[:a] + (ponteiro + "\n\n" if ponteiro else "") + texto[b:], encoding="utf-8")
print(f"{destino.name}: +{texto[a:b].count(chr(10))} linhas; SKILL.md agora {skill.read_text().count(chr(10))}")
EOF
```

- [x] **Step 4: criar os cabeçalhos dos references novos**

```bash
cd $SK/references
printf '# A tela do preview\n\nO que a casca do harness oferece, para citar ao usuário, e os knobs. Lida no passo 4.\n\n' > tela-do-preview.md
printf '# O primeiro render\n\nO que separa um mockup com acabamento de produto de um rascunho. Leia antes de escrever o markup (passo 4).\n\n' > primeiro-render.md
printf '# Direção e identidade\n\nO detalhe dos passos 1b e 2b.\n\n' > direcao.md
printf '# O detector anti-slop\n\nComo ler e tratar a saída do `scripts/detectar.py` (passo 4b).\n\n' > detector.md
printf '# Iterar e registrar a direção\n\nComentários da tela, vocabulário de refino e o `DESIGN.md` (passos 6, 6b e 6c).\n\n' > iterar.md
printf '# Aplicar no código e verificar a fidelidade\n\nPassos 7 e 8. Leia antes de tocar em qualquer arquivo do projeto.\n\n' > aplicar-e-fidelidade.md
printf '# Perguntas ao usuário\n\nOs pontos de decisão da skill, todos via `AskUserQuestion`.\n\n' > perguntas.md
printf '# Passe de polimento: como tratar cada achado e tirar as fotos\n\nDetalhe do passo 5b.\n\n' > passe-de-polimento.md
```

- [x] **Step 5: mover, na ordem, medindo depois de cada linha** (cada chamada imprime o tamanho atual)

```bash
cd $SK
m() { python3 "$MOVER" SKILL.md "references/$1" "$2" "$3" "$4"; }
# 1º grupo (o que o spec lista)
m tela-do-preview.md "- **Não mexa na chrome do harness**" "**Responsivo de verdade (novo).**" \
  "- **Não mexa na casca do harness** (barra, painel, knobs, comentários e detector já vêm prontos). O que ela oferece, para citar ao usuário, as fontes e o estado na URL: \`references/tela-do-preview.md\`."
m tela-do-preview.md "**Knobs (ajuste ao vivo).**" "**Ações e destinos (obrigatório).**" \
  "**Knobs (ajuste ao vivo).** De 0 a 4 por variação, no eixo em que o usuário diria \"um pouco mais...\". Formato, quantos por tamanho e o \`?k=\`: \`references/tela-do-preview.md\`."
m detector.md "- **Falha**: conserte antes de servir." "### 5. Servir com live-reload" \
  "**Falha** se conserta antes de servir; **aviso** se decide pelo brief. Exceção justificada, o que ele olha e a saída 1: \`references/detector.md\`."
m iterar.md "**Vocabulário de refino.**" "### 6b." \
  "**Vocabulário de refino.** Quando o usuário não sabe para onde ir (\"melhora\", \"tá quase\"), ofereça via \`AskUserQuestion\` uma direção (mais ousado, mais calmo, enxugar, polir, tipografia, cor, layout, movimento, adaptar). O que cada uma mexe: \`references/iterar.md\`."
m iterar.md "Quando o projeto **não tinha** design system" "### 7. Aplicar" \
  "Sem design system, ou com nova direção, a variação escolhida define a identidade: ofereça via \`AskUserQuestion\` registrá-la no \`DESIGN.md\` do projeto. O formato: \`references/iterar.md\`."
m aplicar-e-fidelidade.md "**Confirme antes de tocar no projeto.**" "### 9. Encerrar" \
  "Só com um sim explícito via \`AskUserQuestion\` (aprovar no preview não é autorização). Antes de tocar no projeto, leia \`references/aplicar-e-fidelidade.md\`: regras do projeto, tokens no tema, interações no idioma do framework e a verificação de fidelidade (passo 8), que não se pula."
m aplicar-e-fidelidade.md "- [ ] **Confirmou via \`AskUserQuestion\`** que é pra aplicar" "**Em qualquer pergunta:**" \
  "A lista de antes de aplicar está em \`references/aplicar-e-fidelidade.md\`."
# 2º grupo (a simulação do revisor deu 387 linhas só com o 1º)
m primeiro-render.md "**Consistência com o app (princípio central).**" "**Antes de escrever o markup, leia" \
  "**Antes de escrever o markup, leia \`references/primeiro-render.md\`**: consistência com o app (ícones exatos, blocos reaproveitados, padrão de navegação), dimensionamento generoso, dados realistas, imagens, os defaults de IA a evitar e as variações que diferem de verdade. É ali que mora o nível do primeiro render."
m primeiro-render.md "**Variações que diferem de verdade.**" "**Knobs (ajuste ao vivo).**" ""
m direcao.md "**Refinando uma tela que já existe?**" "### 2. Extrair" \
  "Refinando uma tela que já existe, ou com o usuário pedindo para entender as escolhas: \`references/direcao.md\`."
m token-extraction.md "**Projeto sem design system.**" "Para detalhes e exemplos de extração" \
  "**Projeto sem design system:** os tokens do harness são de exemplo, nunca design; as variações entram em **nova direção** (passo 2b), cada uma com paleta e par de fontes próprios. Como declarar: \`references/token-extraction.md\`."
m direcao.md "**Dois modos de variação:**" "### 3. Perguntar" \
  "Dois modos: **mesma identidade** (padrão, ~90%) ou **nova direção** (\"refaz do zero\" ou sem design system). Na dúvida, mesma identidade. O detalhe: \`references/direcao.md\`."
m animacoes.md "**Animações (quando pedidas ou quando agregam):**" "### 4b." \
  "**Animações** (quando pedidas ou quando agregam): sempre com o guard de \`prefers-reduced-motion\`; durações, curvas e a nota sobre entrada × abas em \`references/animacoes.md\`."
m iterar.md "**Leia os comentários da tela a cada turno.**" "**Knobs antes de regenerar.**" \
  "**Leia os comentários da tela a cada turno** (\`/tmp/mockup-preview/<slug>/.mockup/comentarios.json\`), aplique cada um e diga em uma linha o que mudou. Formato e como resolver: \`references/iterar.md\`."
m tela-do-preview.md "O servidor também responde o detector" "### 5b." ""
m primeiro-render.md "**Ao montar/servir o mockup:**" "**Antes de aplicar no código (passo 7):**" \
  "**Ao montar e servir:** a lista está no fim de \`references/primeiro-render.md\`."
m iterar.md "Ajuda a renderizá-la com vários itens" "### 6c." ""
m direcao.md "- **Referências.** A leitura do pedido" "- Mantenha o ciclo leve" ""
# 3º grupo (a simulação com os grupos 1 e 2 deu 355; com este, ~300)
m perguntas.md "Vale para todos os pontos de decisão:" "**Única exceção:**" \
  "Vale para todo ponto de decisão (escopo, tokens, variações e tema, direção, vencedora, aplicar no código); a lista com exemplos: \`references/perguntas.md\`."
m direcao.md "| Modo | Sucesso é | Onde |" "Em *operar*, legibilidade" \
  "Modos: **convencer** (landing, preço), **operar** (painel, admin, formulário), **ler** (docs, artigo), **experimentar** (portfólio, vitrine). A tabela: \`references/direcao.md\`."
m token-extraction.md "- **CSS variables** —" "**Projeto sem design system:**" \
  "Procure, em ordem, CSS variables, Tailwind, SCSS e a fonte real; onde olhar em cada stack: \`references/token-extraction.md\`."
m tela-do-preview.md "O script **escolhe sozinho uma porta livre**" "### 5b." \
  "Ele escolhe uma porta livre e imprime \`MOCKUP_PREVIEW_URL=\` e \`MOCKUP_PREVIEW_PID=\`: leia a porta dessa saída (não assuma 8765) e guarde o PID para o passo 9. Detalhes: \`references/tela-do-preview.md\`."
m passe-de-polimento.md "   - **Clique morto:**" "2. **Fotos**" \
  "   Como tratar clique morto, estouro, aviso de largura e não alcançado: \`references/passe-de-polimento.md\`."
m passe-de-polimento.md "   \`\`\`bash
   google-chrome" "3. **Corrija tudo" \
  "   O comando das fotos e o que olhar nelas: \`references/passe-de-polimento.md\`."
m primeiro-render.md "**Antes de escrever o markup, leia \`references/piso-e-recusas.md\`.**" "**Knobs (ajuste ao vivo).**" \
  "Leia também \`references/piso-e-recusas.md\` (o que conferir no resultado e o que recusar)."
m primeiro-render.md "**Responsivo de verdade (novo).**" "**Antes de escrever o markup, leia \`references/primeiro-render.md\`" ""
wc -l SKILL.md
```

Esperado: cada linha imprime o reference e o tamanho da SKILL.md caindo; o `wc -l` final ≤ 300 (a simulação deu
~298 contando um ponteiro de 1 linha por movimento). Se passar de 300 por poucas linhas, mova a seção
`## As skills irmãs (arsenal)` (até `## Workflow`) para `aplicar-e-fidelidade.md` com o ponteiro "Depois de aprovar,
ofereça a \`sw-frontend-component-kit\` (ver \`references/aplicar-e-fidelidade.md\`)."; se nem assim couber, pare e
pergunte ao dono (step que falha). Os movimentos do 3º grupo tiram do passo 5b o detalhe, mas o comando do
`checar.py`, as saídas 0/2/1 e "corrija tudo de uma vez" ficam na SKILL.md.

- [x] **Step 6: rodar os testes e conferir as âncoras**

```bash
cd $SK
python3 -m unittest tests.test_skill_md                        # esperado: 2 PASSAM
grep -n "abaixo\|acima" SKILL.md                                # cada "ver X abaixo" ainda aponta para algo que ficou; senão troque pelo reference
grep -c "^#" references/primeiro-render.md references/direcao.md  # cada reference tem título e conteúdo
```

Leia a SKILL.md de ponta a ponta uma vez: o fluxo 1 → 9 tem que fazer sentido sem abrir reference nenhum, e cada
ponteiro diz **quando** ler o arquivo.

---

### Task 8: Suíte completa, publicação no repo e CHANGELOG (sem commit)

**Arquivos:**
- Alterar: `CHANGELOG.md`
- Alterar: `plugins/sw-frontend-mockup-preview/.claude-plugin/plugin.json` (versão, pelo `make sync`)

**Depende de:** Task 7

- [x] **Step 1: suíte inteira da skill**

Rode: `cd $SK && python3 -m unittest discover -s tests 2>&1 | tail -4`
Esperado: `OK` com 166 testes: os 151 de antes e 15 novos (4 do roteador, 3 da casca, 6 do `test_checar` e 2 do
`test_skill_md`). Registre o número real em "Ajustes durante a execução".

- [x] **Step 2: publicar no repo com bump minor**

```bash
cd /var/www/ai-marketplace
make sync SKILL=sw-frontend-mockup-preview BUMP=minor
grep -n '"version"' plugins/sw-frontend-mockup-preview/.claude-plugin/plugin.json   # esperado: "0.9.0"
```

- [x] **Step 3: CHANGELOG** (em `## [Não publicado]`, no formato das entradas vizinhas)

```markdown
- **sw-frontend-mockup-preview 0.9.0** — o mockup sai pronto para ser julgado: a skill não manda mais "não
  caprichar", lista as ações de cada tela e dá destino a cada uma (tela, gaveta, modal ou aba, 1 nível; além disso,
  toast "próxima tela"), com um roteador por atributos no harness (`data-ir`, `data-abre`, `data-fecha`,
  `mkToast`). O passo 5b virou o passe de polimento obrigatório: o novo `scripts/checar.py` clica em tudo em 390,
  1280 e 1920 px no Chrome headless, sem janela, e acusa clique morto e conteúdo passando da tela (saída 0/2/1).
  O preview abre na largura total com o painel fechado, e Comparar, Largura livre, Comentar e Detector foram para
  o menu ⋯. A SKILL.md caiu para menos de 300 linhas; o detalhe foi para `references/`.
```

- [x] **Step 4: gate de segurança e dados pessoais**

```bash
cd /var/www/ai-marketplace
grep -rnE --exclude=plan.md "/home/|/Users/|$USER" plugins/sw-frontend-mockup-preview docs/specs/2026-12-14-sw-frontend-mockup-preview-destinos-clicaveis-e-passe-de-polimento CHANGELOG.md || echo "limpo"
git add -A plugins/sw-frontend-mockup-preview CHANGELOG.md README.md .claude-plugin/marketplace.json docs/specs && make check
```

Esperado: `limpo` e o `make check` sem achado. O commit fica para o checkpoint, com o "sim" do dono.

---

### Task 9: Testar a skill usando-a de verdade

**Arquivos:**
- Criar: `/tmp/mockup-preview/<slug>/index.html` (fora do repo; é o mockup da rodada)

**Depende de:** Task 8

Teste: a própria rodada é o teste; o que ela descobrir vai para "Ajustes durante a execução".

- [x] **Step 1: escolher a tela com o dono**

`AskUserQuestion` (3 variações e tema Ambos já são o padrão do dono): **Painel de pedidos de uma loja** /
**CRM: lista e detalhe de cliente** / **Configurações de conta e equipe**, com "Other" para outra tela.

- [x] **Step 2: rodar a skill do começo, lendo a SKILL.md nova** (invocar `sw-frontend-mockup-preview` e seguir o
  fluxo sem atalho: leitura do pedido, ações e destinos, detector, serve, passe de polimento)

```bash
python3 $SK/scripts/detectar.py /tmp/mockup-preview/<slug>/index.html; echo "detector=$?"
python3 $SK/scripts/checar.py /tmp/mockup-preview/<slug>/index.html; echo "checar=$?"
```

Esperado: `detector=0` e `checar=0` antes de entregar a URL; se a primeira rodada do `checar` deu 2, a correção e a
segunda rodada ficam registradas.

- [x] **Step 3: mandar as fotos ao dono** (ele confere pelo celular) com `SendUserFile`: as fotos de desktop e mobile
  de cada variação geradas no passe, e a URL do preview.

```bash
ls /tmp/mockup-preview/<slug>/*.png
```

- [x] **Step 4: registrar o que a rodada mostrou** sobre as suposições do spec (quantos "não alcançados", se os 80%
  de 1920 px acusaram algo que não devia, quanto tempo o `checar.py` levou):

```markdown
- **2026-12-14** — rodada real (<tela>): checar <tempo> s, <n> cliques, <n> não alcançados, cobertura 1920 <x>%; <o que mudou na skill, se mudou>.
```

Se a rodada mostrar defeito na skill, ele vira ajuste no plano (nova task), não remendo fora do escopo.

---

## Ajustes durante a execução

- **2026-12-14** — Base da revisão final: e90f8fd40d8fde18e05dd3357bbf0487fe185fd3 (o trabalho é em ~/.claude/skills e chega ao repo pelo make sync da Task 8).
- **2026-12-14** — spike: budget 3000 → sem resultado; budget 60000 → n=40 em 0,3 s de parede. Janela 390 → innerWidth 500 (saída b: o `checar.py` passa `&vw=mobile` em 390, e o harness mede contra a moldura). serve.py → dump não sai em 30 s (saída c: o `checar.py` recusa URL http com o motivo; teste novo na Task 4).
- **2026-12-14** — Task 3: a variável do laço de rolagem virou `pai` (sombreava o `p` da URL). Task 3 já nasceu com o `&vw=mobile` em 390 (resultado do spike). Página plantada: 2 falhas, saída 2, 1,7 s nas 3 larguras.
- **2026-12-15** — Task 6: o 5b ganhou duas frases do spike: passar o caminho do arquivo ao `checar.py` (não a URL do `serve.py`) e, na foto mobile, `&vw=mobile` (a janela mínima do headless é 500 px). Foto da barra nova conferida no headless: abas · larguras · tema · ⋯ (ponto do detector) · painel.
- **2026-12-15** — Task 7: os 3 grupos de movimentos levaram a SKILL.md a 300 linhas; a limpeza das emendas (passo 2 com o ponteiro repetido, 6c sem linha em branco, checklist de aplicar em 2 linhas, um "ver abaixo" que apontava para trecho movido) fechou em 295. O `passe-de-polimento.md` perdeu o recuo de lista herdado e ganhou dois subtítulos.
- **2026-12-15** — Task 8: suíte completa 166 testes OK em 121 s; versão 0.9.0; `make check` limpo.
- **2026-12-15** — Task 9, rodada real (painel de pedidos de loja, 3 variações, tema Ambos): detector 0 na primeira. O 1º `checar` saiu 2 (9 cliques mortos) e com quase toda a 1ª tela "não alcançada"; nada era defeito do mockup além de um: eram 3 defeitos da skill, cada um com teste que falhou antes:
  (1) `display` do mockup (`.gaveta{display:flex}`) vencia o `hidden` do roteador → regra `:is([data-tela],[data-gaveta],[data-modal])[hidden]{display:none !important}`;
  (2) o laço marcava como testado o botão já ativo (`aria-current`, aba selecionada) e nunca voltava à 1ª tela → ativo não é testado nem "não alcançado", volta a ser candidato quando deixa de ser o atual; checkbox marcado deixa de contar como ativo (só rádio);
  (3) o que um clique revelava (gaveta, modal, linhas que um filtro escondeu) era fechado pelo clique seguinte antes de ser testado → o clique que revela encerra a rodada e a seguinte começa pelo revelado; dentro do grupo: resto, abas, fechar, trocar de tela; um `[data-fecha]` vale pelos irmãos do mesmo sobreposto; teto 400 rodadas e `--virtual-time-budget` 180000.
  As fotos mostraram o 4º defeito da skill: "largura total" mantinha 28 px de padding na moldura (não era de borda a borda) → padding 0 em largura total, documentado em `tela-do-preview.md`. No mockup, as fotos pediram 5 ajustes (cabeçalho da V2 quebrando, 4ª coluna cortada, status cortado na V3, placeholder cortado, rodapé da lateral fora da dobra).
  Final: detector 0, checar 0 em 1,2 s de parede (0 mortos, 0 não alcançados, 0 estouros), cobertura 390/1280/1920 = 0,89/0,92–0,97/0,93–0,94. Testes novos: 2 em `test_checar.py`, 1 em `test_harness_tela.py` e 1 asserção nova na largura total.
- **2026-12-15** — juiz final: ok; 3 detalhes corrigidos (contagem de testes neste log, item "Fotos" do 5b numa frase só, pastas temporárias dos testes apagadas ao fim). Fora do plano, com o sim do dono: a seção "Setup opcional por máquina" do README trocou o Playwright pelo Chrome headless.
- **2026-12-15** — code review final (contexto vazio): 0 críticos, 3 médios e 2 baixos, todos corrigidos com o sim do dono, cada um com teste que falhou antes: link de enfeite (`javascript:`, `href` vazio) agora é clique morto; gaveta e modal abrem na faixa visível da variação rolada (`--mk-topo`/`--mk-alto`; a gaveta passou a `overflow: hidden auto`, então conteúdo largo dentro dela conta como estouro); a largura é medida de novo a cada clique que muda algo (outras telas, gavetas, modais); o `checar.py` termina com "(N cliques testados)" sempre que passa; o erro do detector também marca os pontos do ⋯ e do painel. O mockup real continuou passando: 218 cliques em 1,5 s.
- **2026-12-15** — 2ª rodada real, a pedido do dono (configurações de uma clínica: equipe, perfil, plano, notificações; 3 variações): o `checar` passou, mas os avisos mostraram mais 2 casos do laço, corrigidos com teste que falhou antes: (1) o que está numa gaveta ou modal aberto vem antes da página embaixo (o rádio que deixava de ser o marcado encerrava a rodada e a próxima linha reabria a gaveta antes de "Pronto" e "Remover"); (2) `data-ir` sem tela é botão comum, não troca de tela. Final: 275 cliques, 0 avisos; as fotos pediram 2 ajustes no mockup (tabela da V3 larga demais, busca da V3 no mobile). O painel de pedidos continuou passando (218 cliques).
- **2026-12-15** — o dono, usando a skill no OpenCode, sentiu que ela perdeu a ousadia e voltou a ter cara de IA. Causa: o enxugamento da Task 7 levou para `references/primeiro-render.md` o "fuja do visual genérico de IA" (os 4 defaults, o referente concreto, o teste do olhar semicerrado), e o princípio novo dizia "acabamento de produto SaaS polido", que puxa para template; o passe só conferia clique e largura. Correção, com o sim do dono: bloco curto e obrigatório na SKILL.md (referente concreto, os 4 defaults, testes "tampe o logo" e "eu produziria isto para qualquer pedido?"), princípio "polido não é genérico", item de cara nas fotos do passe. O limite da SKILL.md subiu de 300 para 320 linhas (fica em 305), desviando da restrição do spec.
- **2026-12-15** — teste com o dono (landing e painel de redes de um app de várzea, 6 variações). O dono apontou "bordas de IA": regra genérica nova `moldura-de-enfeite` (aviso) no detector, com teste, e a recusa no `piso-e-recusas.md` e no bloco anti-IA da SKILL.md (borda de 2px ou mais em volta de bloco; botão, campo e foco ficam fora). Achados do teste ainda sem correção: (1) `borda-lateral-colorida` acusa seta e divisor desenhados com borda; (2) o `checar.py` explode em mockup que redesenha listas (identidade por elemento) e diz "harness antigo" quando o tempo acaba.
- **2026-12-15** — pedido do dono: perguntas para leigo em design e fluxo com estados. Entraram em `references/perguntas.md` seis modelos de `AskUserQuestion` em palavras de quem vê a tela (o que incomoda, com que cara, quanto mudar, quem usa e onde, misturar variações, quais estados do fluxo), a tradução de cada resposta para a direção técnica em `references/iterar.md`, e na SKILL.md a regra "pedido vago não se adivinha, pergunta-se". Fluxo: cada estado é um `data-tela` com `data-nome`, e o harness ganhou **Ir para a tela** no painel Ajustes (teste novo em `test_harness_tela.py`); o roteador passou a usar a mesma função `mostrarTela`. SKILL.md em 317 linhas.
- **2026-12-15** — teste do dono: no painel, os botões de opção (Ir para a tela e knobs de passos) dividiam a largura igual e quebravam o nome em duas linhas. Agora cada um tem a largura do texto, sem quebra, e o grupo passa para a linha de baixo; teste novo mede a altura de cada botão com o painel aberto.
- **2026-12-15** — o dono pediu um design melhor para o painel e o fizemos com a própria skill (3 variações: Ficha corrida, Inspetor, Fichário; escolheu o Inspetor, miniaturas esquemáticas). Aplicado no harness: abas com ícone e contador, "Variação N de M" no topo, telas do fluxo em grade de miniaturas (`data-tom` pinta erro/sucesso), knobs em linhas, Seguir com esta fixo no rodapé, acento âmbar. Ids mantidos; testes de telas atualizados e um novo para o `data-tom`.
