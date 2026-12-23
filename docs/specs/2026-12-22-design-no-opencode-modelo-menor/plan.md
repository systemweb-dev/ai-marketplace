# Plano de implementação — Design no opencode (modelo menor)

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.
>
> **Não começar antes de a fatia 1 (`2026-12-22-janela-de-incomodos-com-doses`) estar `concluido`.** Esta fatia
> usa a janela, a tabela `TECNICAS` e o pedido `corrigir` que a fatia 1 entrega. Ao começar, ofereça branch
> `feat/design-no-opencode` (o repositório `/var/www/ai-marketplace` está em `master`).

**Objetivo:** o Inkling-2-Mini, pelo opencode, cria o mockup e melhora o design dele com técnicas de verdade, com
um fiscal que prova cada "pronto".

**Arquitetura:** um roteiro curto (`references/modelo-menor.md`) dentro da skill de mockup, com dois scripts novos
só com stdlib: `print.py` (foto) e `fiscal.py` (prova). O fiscal roda o harness no Chrome headless num modo próprio
(`?fiscal=`), igual ao `?checar=1`, e mede a parte contra o critério `fiscal` da tabela `TECNICAS`, a fonte única.
O opencode ganha o agente `design` e o comando `/design`, que só apontam para os arquivos da skill.

**Stack:** Python 3 stdlib + `unittest` rodado pelo `pytest`, JS puro dentro de `assets/harness.html`, Chrome headless
(`google-chrome`), opencode v2.6 (`~/.config/opencode`).

**Onde se trabalha:** `SK=~/.claude/skills/sw-frontend-mockup-preview` (a cópia local, onde a fatia 1 também foi
feita). Os testes rodam de dentro dela: `cd $SK && python3 -m pytest -q tests/<arquivo>`. A publicação no
repositório é a Task 9 (`make sync`).

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| `agente-design.md` ≤ 8 KB e `modelo-menor.md` ≤ 16 KB | Task 6, `test_modelo_menor.py::test_cabem_no_orcamento` |
| Nenhuma técnica em `agente-design.md` fora de `TECNICAS` | Task 6, `test_modelo_menor.py::test_tecnicas_do_agente_batem_com_a_tela` |
| `fiscal.py` e `print.py` só com stdlib | Task 6, `test_modelo_menor.py::test_scripts_novos_so_usam_stdlib` |

**Risco primeiro:** a Task 1 é um spike das 4 suposições do spec. A de maior risco é o PNG chegar como imagem ao
Inkling no meio de uma sessão: se não chegar, o `/design` com print vira plano B (Task 6 muda o texto do roteiro).

---

### Task 1: Spike — o Inkling dá conta do roteiro curto e enxerga o print? (descartável)

**Arquivos:**
- Criar: `/tmp/spike-design/` (descartável, fora do repositório)
- Alterar temporariamente: `~/.config/opencode/opencode.jsonc` (backup antes, restaurado no fim)

**Depende de:** nada

**Produto:** 4 respostas gravadas em "Ajustes durante a execução", no fim deste plano. Nenhum código daqui vira
produção.

- [ ] **Step 1: montar a imagem conhecida**

```bash
S=/tmp/spike-design; mkdir -p $S
cat > $S/conhecida.html <<'EOF'
<!doctype html><html><body style="margin:0;background:#fff;font:700 96px sans-serif">
<div style="padding:80px;color:#c00">PEDIDO 4821</div><div style="padding:0 80px;color:#06c">ATRASADO</div>
</body></html>
EOF
google-chrome --headless=new --disable-gpu --no-sandbox --hide-scrollbars --window-size=1280,600 \
  --screenshot=$S/conhecida.png "file://$S/conhecida.html"
ls -l $S/conhecida.png
```

Esperado: o PNG existe e tem mais de 10 KB.

- [ ] **Step 2: o PNG chega como imagem? (3 rotas)**

```bash
S=/tmp/spike-design; cd $S
# rota A: anexo na linha de comando
time opencode run -m vllm/inkling-2-mini#medium -f $S/conhecida.png "Que número e que palavra aparecem nesta imagem? Responda só os dois."
# rota B: a ferramenta de leitura no meio da sessão (é como o agente vai ler o print)
time opencode run --auto -m vllm/inkling-2-mini#medium "Leia o arquivo $S/conhecida.png com a sua ferramenta de leitura de arquivos e diga o número e a palavra que aparecem nele. Responda só os dois."
```

Deu certo se a rota B responde `4821` e `ATRASADO`. Grave em Ajustes qual rota funcionou e o tempo de cada.
**Se só a A funcionar:** o print não chega no meio da sessão. O plano muda assim: na Task 6, o passo "Diagnóstico
pelo print" do `modelo-menor.md` troca pelo plano B (sugerir pelos achados do `detectar.py` e pelas medidas do
`fiscal.py`), e a Task 7 tira a linha do print do comando. **Se nenhuma funcionar:** idem, e anote a mensagem de erro.

- [ ] **Step 3: `system` com `{file:}` funciona no agente?**

```bash
cp ~/.config/opencode/opencode.jsonc ~/.config/opencode/opencode.jsonc.bak-spike
printf 'Você responde toda mensagem só com a palavra ABACAXI.\n' > /tmp/spike-design/prompt.md
```

Com o Edit, dentro de `"agents": {` em `~/.config/opencode/opencode.jsonc`, logo depois do bloco `"revisao": {…}`
(troque o `}` que fecha `revisao` por `},` e acrescente):

```jsonc
    "design-spike": {
      "description": "spike, apagar",
      "mode": "all",
      "model": "vllm/inkling-2-mini#medium",
      "system": "{file:/tmp/spike-design/prompt.md}"
    }
```

```bash
opencode debug agents 2>&1 | grep -A12 design-spike | head -20
opencode run --agent design-spike "Qual a capital da França?"
```

Deu certo se a resposta é `ABACAXI`. Se o `debug agents` mostrar o texto literal `{file:…}` ou a resposta for
`Paris`: grave em Ajustes "system inline". Na Task 7, o `system` do agente recebe o conteúdo do
`agente-design.md` colado (e o teste da Task 6 continua comparando o arquivo da skill, que segue sendo a fonte).

- [ ] **Step 4: o Inkling cria um mockup no formato do harness com um roteiro curto, e quanto demora**

Escreva o rascunho do roteiro (é o esqueleto do `modelo-menor.md` da Task 6, sem o polimento):

```bash
S=/tmp/spike-design; SK=~/.claude/skills/sw-frontend-mockup-preview
cat > $S/roteiro.md <<EOF
# Criar um mockup (roteiro curto)
1. Copie $SK/assets/harness.html para $S/mock/index.html.
2. Dentro do index.html, troque as <section class="variation"> de exemplo por 3 variações de uma tela de lista de
   pedidos de uma loja de roupas. Cada <section> leva data-title e data-desc. Só a primeira tem a classe is-active.
3. Cada variação muda UM eixo: hierarquia, topologia ou densidade. Mesma paleta e mesmas fontes nas 3.
4. Dados críveis: nomes brasileiros, valores em R\$, datas de dezembro de 2026. Nada de "Jane Doe" ou emoji.
5. Rode: python3 $SK/scripts/detectar.py $S/mock/index.html  — corrija toda linha "falha" e rode de novo.
6. Rode: python3 $SK/scripts/checar.py $S/mock/index.html  — corrija todo "clique morto" e rode de novo.
7. Diga "pronto" e a lista do que o detector e o checar disseram na última rodada.
EOF
cd $S && time opencode run --auto --agent revisao "Siga exatamente o roteiro em $S/roteiro.md."
python3 $SK/scripts/detectar.py $S/mock/index.html; echo "detectar=$?"
python3 $SK/scripts/checar.py $S/mock/index.html; echo "checar=$?"
grep -c 'class="variation' $S/mock/index.html
```

Deu certo se: `index.html` tem 3 `section.variation`, `detectar=0`, `checar=0` e o tempo total fica abaixo de 15 min.
Grave o tempo e as 3 saídas em Ajustes. **Se o detector ou o checar reprovarem depois do "pronto":** o roteiro
precisa de passos mais curtos. Na Task 6, cada passo do `modelo-menor.md` ganha um comando e o "deu certo se"
dele, e o spike é repetido com o texto novo. **Se o tempo passar de 15 min:** a Task 7 usa `#medium` no agente e
deixa `#xhigh` só para o diagnóstico (o comando `/design` passa `--variant xhigh` só nessa hora).

- [ ] **Step 5: medir uma volta de melhoria**

```bash
S=/tmp/spike-design; SK=~/.claude/skills/sw-frontend-mockup-preview
cp $S/mock/index.html $S/mock/antes.html
cd $S && time opencode run --auto --agent revisao "No $S/mock/index.html, na primeira <section class=\"variation\">, aplique a técnica 'Grid de 8px e proximidade' no primeiro card de pedido: 1. Troque espaços e tamanhos desta parte por múltiplos de 8 px. 2. Alinhe as bordas esquerdas dos itens na mesma linha vertical. 3. Deixe itens do mesmo assunto a 8 px e grupos diferentes a 24 px. Não mexa em mais nada. Diga pronto."
diff <(tr '>' '\n' < $S/mock/antes.html) <(tr '>' '\n' < $S/mock/index.html) | head -40
```

Grave o tempo de uma volta. A suposição "uma volta com 0,99 cabe em ~2 min" vale se o tempo for ≤ 3 min.

- [ ] **Step 6: limpar**

```bash
mv ~/.config/opencode/opencode.jsonc.bak-spike ~/.config/opencode/opencode.jsonc
opencode debug agents 2>&1 | grep -c design-spike
```

Esperado: `0`. A pasta `/tmp/spike-design` fica até o fim da Task 9, como referência (é temporária).

- [ ] **Step 7: decidir**

Escreva em "Ajustes durante a execução" uma linha por suposição (vale / caiu → o que muda) e aplique as mudanças
nas Tasks 6 e 7 deste plano antes de seguir.

---

### Task 2: Critério `fiscal` em cada técnica da tabela `TECNICAS`

**Arquivos:**
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/assets/harness.html:1128-1175` (a `const TECNICAS`)
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_fiscal.py` (novo)

**Depende de:** Task 1

**Contrato que esta task publica:** cada item de `TECNICAS` tem `fiscal: {regra, ...}`, com `regra` em
`minimo · tom · sombra · tipo · tabular · multiplo · tokens · transicao · mudou`. Parâmetros: `valor` (minimo,
tipo, multiplo), `min`/`max` em ms (transicao).

| Técnica (`id`) | `fiscal` | O que prova |
|---|---|---|
| respiro | `{regra: 'minimo', valor: 16}` | padding da parte ≥ 16 px nos 4 lados |
| tom | `{regra: 'tom'}` | sem borda e com fundo diferente do que está em volta |
| sombra | `{regra: 'sombra'}` | `box-shadow` diferente de `none` |
| tipo | `{regra: 'tipo', valor: 1.5}` | maior texto ÷ menor ≥ 1,5 e o maior com peso ≥ 600 |
| tabular | `{regra: 'tabular'}` | cada texto com dígito usa `tabular-nums` |
| grid | `{regra: 'multiplo', valor: 8}` | padding, margin vertical e gap múltiplos de 8 |
| destilar | `{regra: 'mudou'}` | a parte mudou (o resto é aviso) |
| hierarquia | `{regra: 'mudou'}` | idem |
| cor | `{regra: 'tokens'}` | toda cor da parte é o valor de um token (`--…`) no tema ativo |
| assinatura | `{regra: 'mudou'}` | idem |
| movimento | `{regra: 'transicao', min: 150, max: 200}` | clicáveis com transição de 150 a 200 ms, dentro de `@media (prefers-reduced-motion: no-preference)` |

- [ ] **Step 1: escrever o teste que falha**

```python
"""O fiscal: o critério de cada técnica na tabela TECNICAS, o modo ?fiscal= do harness e o scripts/fiscal.py."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_harness_tela import CASCA  # noqa: E402

REGRAS = {"minimo", "tom", "sombra", "tipo", "tabular", "multiplo", "tokens", "transicao", "mudou"}


def tecnicas():
    bloco = CASCA[CASCA.index("const TECNICAS = ["):CASCA.index("];", CASCA.index("const TECNICAS = ["))]
    return re.findall(r"\{ id: '([a-z]+)', fiscal: \{regra: '([a-z]+)'", bloco), bloco.count("{ id: '")


class CriterioNaTabela(unittest.TestCase):
    def test_toda_tecnica_tem_um_criterio_que_o_fiscal_conhece(self):
        com_criterio, total = tecnicas()

        self.assertEqual(total, 11)
        self.assertEqual(len(com_criterio), 11)
        self.assertEqual({r for _, r in com_criterio} - REGRAS, set())

    def test_so_tres_tecnicas_ficam_no_a_parte_mudou(self):
        com_criterio, _ = tecnicas()

        self.assertEqual(sorted(t for t, r in com_criterio if r == "mudou"), ["assinatura", "destilar", "hierarquia"])
```

- [ ] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-frontend-mockup-preview && python3 -m pytest -q tests/test_fiscal.py`
Esperado: FALHA em `assertEqual(len(com_criterio), 11)` com `0 != 11`.

- [ ] **Step 3: acrescentar o campo**

```bash
cd ~/.claude/skills/sw-frontend-mockup-preview && python3 - <<'EOF'
from pathlib import Path
p = Path("assets/harness.html"); s = p.read_text(encoding="utf-8")
criterio = {
    "respiro": "{regra: 'minimo', valor: 16}", "tom": "{regra: 'tom'}", "sombra": "{regra: 'sombra'}",
    "tipo": "{regra: 'tipo', valor: 1.5}", "tabular": "{regra: 'tabular'}", "grid": "{regra: 'multiplo', valor: 8}",
    "destilar": "{regra: 'mudou'}", "hierarquia": "{regra: 'mudou'}", "cor": "{regra: 'tokens'}",
    "assinatura": "{regra: 'mudou'}", "movimento": "{regra: 'transicao', min: 150, max: 200}",
}
for tid, f in criterio.items():
    antigo = "{ id: '%s'," % tid
    assert s.count(antigo) == 1, tid
    s = s.replace(antigo, "{ id: '%s', fiscal: %s," % (tid, f))
p.write_text(s, encoding="utf-8")
EOF
```

- [ ] **Step 4: rodar e confirmar que passa (e que a tela segue de pé)**

Rode: `cd ~/.claude/skills/sw-frontend-mockup-preview && python3 -m pytest -q tests/test_fiscal.py tests/test_harness_tela.py`
Esperado: PASSA (os testes da tela também, porque o campo novo não é lido por ninguém ainda).

---

### Task 3: Modo `?fiscal=` no harness e `scripts/fiscal.py`

**Arquivos:**
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/assets/harness.html` (função nova antes do comentário
  `// ---- modo de checagem (?checar=1)`, perto da linha 1774; e a linha `if (p.has('checar')) checarVariacoes();`,
  perto da 1937)
- Criar: `~/.claude/skills/sw-frontend-mockup-preview/scripts/fiscal.py`
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_fiscal.py`

**Depende de:** Task 2

**Contrato que esta task publica:**
`python3 scripts/fiscal.py <index.html|pasta> --tecnica <id> --seletor '<seletor>' [--v N] [--antes <arquivo>]`.
O `--seletor` é o do pedido (`esperar.py` já manda, relativo à `<section>`). Saída **0** = aprovado (imprime
`fiscal: aprovado …` e os avisos) · **2** = reprovado (uma linha por falta) · **1** = não rodou (sem Chrome,
seletor que não acha nada, harness antigo). A técnica `mudou` sem `--antes` reprova pedindo o `--antes`. Com
`--antes`, toda técnica reprova se a parte não mudou.

- [ ] **Step 1: escrever os testes que falham** (acrescente ao `tests/test_fiscal.py`)

```python
import subprocess
import tempfile

from test_harness_tela import CHROME, RAIZ, pagina, secao  # noqa: E402

FISCAL = RAIZ / "scripts" / "fiscal.py"


def mockup(corpo, estilo=""):
    pasta = Path(tempfile.mkdtemp())
    (pasta / "index.html").write_text(pagina(secao(1, corpo, ativa=True), estilo=estilo), encoding="utf-8")
    return pasta


def fiscal(pasta, tecnica, seletor, *extra):
    r = subprocess.run([sys.executable, str(FISCAL), str(pasta / "index.html"), "--tecnica", tecnica,
                        "--seletor", seletor, *extra], capture_output=True, text=True, timeout=120)
    return r.returncode, r.stdout + r.stderr


@unittest.skipUnless(CHROME, "sem Chrome na máquina")
class Fiscal(unittest.TestCase):
    def test_grid_aprova_espacos_multiplos_de_8(self):
        pasta = mockup('<div class="card" style="display:flex;padding:16px 24px;gap:8px"><p style="margin:0">a</p></div>')

        codigo, saida = fiscal(pasta, "grid", ".card")

        self.assertEqual(codigo, 0, saida)
        self.assertIn("fiscal: aprovado", saida)

    def test_grid_reprova_e_diz_qual_espaco_saiu_do_grid(self):
        pasta = mockup('<div class="card" style="padding:13px 16px"><p style="margin:0">a</p></div>')

        codigo, saida = fiscal(pasta, "grid", ".card")

        self.assertEqual(codigo, 2, saida)
        self.assertIn("padding-top 13px", saida)

    def test_movimento_aprova_transicao_na_faixa_com_guarda(self):
        estilo = ("@media (prefers-reduced-motion: no-preference) {"
                  " .card button { transition: background-color 180ms ease-out; } }")
        pasta = mockup('<div class="card"><button>Ver pedido</button></div>', estilo=estilo)

        codigo, saida = fiscal(pasta, "movimento", ".card")

        self.assertEqual(codigo, 0, saida)

    def test_movimento_reprova_clicavel_sem_transicao(self):
        pasta = mockup('<div class="card"><button>Ver pedido</button></div>')

        codigo, saida = fiscal(pasta, "movimento", ".card")

        self.assertEqual(codigo, 2, saida)
        self.assertIn("transição de 0 ms", saida)

    def test_movimento_reprova_transicao_sem_a_guarda_no_preference(self):
        pasta = mockup('<div class="card"><button>Ver pedido</button></div>',
                       estilo=".card button { transition: background-color 180ms ease-out; }")

        codigo, saida = fiscal(pasta, "movimento", ".card")

        self.assertEqual(codigo, 2, saida)
        self.assertIn("prefers-reduced-motion", saida)

    def test_cor_aprova_quando_so_usa_tokens(self):
        pasta = mockup('<div class="card"><p>Pedido 4821</p></div>',
                       estilo=".card { background: var(--bg-card); } .card p { color: var(--text-primary); margin: 0; }")

        codigo, saida = fiscal(pasta, "cor", ".card")

        self.assertEqual(codigo, 0, saida)

    def test_cor_reprova_cor_inventada(self):
        pasta = mockup('<div class="card"><p style="color:#ff00aa">Pedido 4821</p></div>')

        codigo, saida = fiscal(pasta, "cor", ".card")

        self.assertEqual(codigo, 2, saida)
        self.assertIn("fora dos tokens", saida)

    def test_mudanca_so_no_css_conta_como_mudou(self):
        pasta = mockup('<div class="card"><p>a</p></div>', estilo=".card { padding: 16px; }")
        antes = mockup('<div class="card"><p>a</p></div>', estilo=".card { padding: 12px; }") / "index.html"

        codigo, saida = fiscal(pasta, "assinatura", ".card", "--antes", str(antes))

        self.assertEqual(codigo, 0, saida)

    def test_tecnica_de_olho_sem_antes_pede_a_copia(self):
        pasta = mockup('<div class="card"><p>a</p></div>')

        codigo, saida = fiscal(pasta, "assinatura", ".card")

        self.assertEqual(codigo, 2, saida)
        self.assertIn("--antes", saida)

    def test_reprova_quando_a_parte_nao_mudou(self):
        pasta = mockup('<div class="card"><p>a</p></div>')
        (pasta / "antes.html").write_text((pasta / "index.html").read_text(encoding="utf-8"), encoding="utf-8")

        codigo, saida = fiscal(pasta, "assinatura", ".card", "--antes", str(pasta / "antes.html"))

        self.assertEqual(codigo, 2, saida)
        self.assertIn("a parte não mudou", saida)

    def test_aprova_com_aviso_quando_a_parte_de_olho_mudou(self):
        pasta = mockup('<div class="card"><p>a</p></div>')
        antes = mockup('<div class="card"><p>outro</p></div>') / "index.html"

        codigo, saida = fiscal(pasta, "assinatura", ".card", "--antes", str(antes))

        self.assertEqual(codigo, 0, saida)
        self.assertIn("confira no olho", saida)

    def test_seletor_que_nao_acha_nada_nao_roda(self):
        pasta = mockup('<div class="card"><p>a</p></div>')

        codigo, saida = fiscal(pasta, "grid", ".nao-existe")

        self.assertEqual(codigo, 1, saida)
        self.assertIn("não achou a parte", saida)
```

- [ ] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-frontend-mockup-preview && python3 -m pytest -q tests/test_fiscal.py -k Fiscal`
Esperado: FALHA nos 12 com `No such file or directory` / `can't open file '…/scripts/fiscal.py'`.

- [ ] **Step 3: o modo `?fiscal=` no harness**

Antes de colar, confira que `TECNICAS` e `checarVariacoes` estão no mesmo escopo (a mesma função que envolve o
script): `grep -n "^  const TECNICAS\|^  async function checarVariacoes" assets/harness.html` mostra os dois com 2
espaços de recuo. E que nenhum nome novo já existe nesse escopo (um repetido derruba o harness inteiro com
`SyntaxError`): `grep -nE "\b(pxDe|nomeDe|visiveisEm|comTextoProprio|LADOS|regrasDaFolha|MEDIDAS|ASSINATURA|assinaturaDe|fiscalizar)\b" assets/harness.html`
não pode achar nada. Cole antes de `  // ---- modo de checagem (?checar=1)`:

```js
  // ---- modo fiscal (?fiscal=<técnica>&sel=<seletor>): mede a parte contra o critério `fiscal` da técnica. O
  // scripts/fiscal.py lê o resultado em body[data-fiscal]. Fora desse modo, nada disto roda.
  const pxDe = v => parseFloat(v) || 0;
  const nomeDe = n => n.localName + (n.classList[0] ? '.' + n.classList[0] : '');
  const visiveisEm = alvo => [alvo, ...alvo.querySelectorAll('*')].filter(n => n.getClientRects().length);
  const comTextoProprio = alvo => visiveisEm(alvo)
    .filter(n => [...n.childNodes].some(c => c.nodeType === 3 && c.textContent.trim()));
  const LADOS = ['top', 'right', 'bottom', 'left'];
  // "a parte mudou" vale para mudança no HTML e no CSS: a assinatura junta o HTML e os estilos calculados
  const ASSINATURA = ['display', 'flex-direction', 'grid-template-columns', 'padding', 'margin', 'gap', 'color',
    'background-color', 'border', 'border-radius', 'box-shadow', 'font-size', 'font-weight', 'opacity', 'transition'];
  const assinaturaDe = alvo => alvo.outerHTML + '\n' + visiveisEm(alvo)
    .map(n => { const cs = getComputedStyle(n); return ASSINATURA.map(p => cs.getPropertyValue(p)).join('|'); }).join('\n');
  // folha de outra origem (Google Fonts) não deixa ler as regras: pula
  const regrasDaFolha = folha => { try { return [...folha.cssRules]; } catch (e) { return []; } };
  const MEDIDAS = {
    minimo: (alvo, f) => {
      const cs = getComputedStyle(alvo);
      return {falhas: LADOS.map(l => 'padding-' + l).filter(p => pxDe(cs.getPropertyValue(p)) < f.valor)
        .map(p => `${nomeDe(alvo)} ${p} ${cs.getPropertyValue(p)} (mínimo ${f.valor}px)`)};
    },
    tom: alvo => {
      const cs = getComputedStyle(alvo);
      let pai = alvo.parentElement;   // o fundo de verdade em volta: o primeiro ancestral que não é transparente
      while (pai && getComputedStyle(pai).backgroundColor === 'rgba(0, 0, 0, 0)') pai = pai.parentElement;
      const fundoPai = pai ? getComputedStyle(pai).backgroundColor : 'rgb(255, 255, 255)';
      const falhas = [];
      if (LADOS.some(l => pxDe(cs.getPropertyValue(`border-${l}-width`)) > 0)) falhas.push(`${nomeDe(alvo)} ainda tem borda`);
      if (cs.backgroundColor === fundoPai || cs.backgroundColor === 'rgba(0, 0, 0, 0)')
        falhas.push(`${nomeDe(alvo)} tem o mesmo fundo do que está em volta`);
      return {falhas};
    },
    sombra: alvo => ({falhas: getComputedStyle(alvo).boxShadow === 'none' ? [`${nomeDe(alvo)} sem sombra`] : []}),
    tipo: (alvo, f) => {
      const textos = comTextoProprio(alvo), tam = n => pxDe(getComputedStyle(n).fontSize);
      if (textos.length < 2) return {falhas: ['a parte tem menos de 2 textos para contrastar']};
      const maior = textos.reduce((a, b) => tam(b) > tam(a) ? b : a);
      const menor = textos.reduce((a, b) => tam(b) < tam(a) ? b : a);
      const peso = Number(getComputedStyle(maior).fontWeight), falhas = [];
      if (tam(maior) / tam(menor) < f.valor) falhas.push(`maior texto ${tam(maior)}px e menor ${tam(menor)}px: razão abaixo de ${f.valor}`);
      if (peso < 600) falhas.push(`${nomeDe(maior)} com peso ${peso} (mínimo 600)`);
      return {falhas};
    },
    tabular: alvo => ({falhas: comTextoProprio(alvo).filter(n => /\d/.test(n.textContent))
      .filter(n => !getComputedStyle(n).fontVariantNumeric.includes('tabular-nums'))
      .map(n => `${nomeDe(n)} "${n.textContent.trim().slice(0, 20)}" sem tabular-nums`).slice(0, 8)}),
    multiplo: (alvo, f) => ({falhas: visiveisEm(alvo).flatMap(n => {
      const cs = getComputedStyle(n);
      return [...LADOS.map(l => 'padding-' + l), 'margin-top', 'margin-bottom', 'row-gap', 'column-gap']
        .filter(p => pxDe(cs.getPropertyValue(p)) % f.valor !== 0)
        .map(p => `${nomeDe(n)} ${p} ${cs.getPropertyValue(p)}`);
    }).slice(0, 8)}),
    tokens: alvo => {
      const sonda = document.createElement('i'), cores = new Set(['rgba(0, 0, 0, 0)']);
      alvo.appendChild(sonda);   // dentro da parte: o data-theme fica na moldura do canvas, não no <body>
      for (const folha of document.styleSheets) for (const regra of regrasDaFolha(folha)) {
        if (!regra.style) continue;   // os tokens moram em [data-theme="light"] e [data-theme="dark"], não em :root
        for (const prop of regra.style) if (prop.startsWith('--')) {   // a sonda resolve no tema ativo
          sonda.style.color = `var(${prop})`;
          cores.add(getComputedStyle(sonda).color);
        }
      }
      sonda.remove();
      const falhas = visiveisEm(alvo).flatMap(n => {
        const cs = getComputedStyle(n);
        return ['color', 'background-color', 'border-top-color']
          .filter(p => !(p === 'border-top-color' && pxDe(cs.borderTopWidth) === 0))
          .filter(p => !cores.has(cs.getPropertyValue(p)))
          .map(p => `${nomeDe(n)} ${p} ${cs.getPropertyValue(p)} fora dos tokens`);
      });
      return {falhas: [...new Set(falhas)].slice(0, 8)};
    },
    transicao: (alvo, f) => {
      const CLIC = 'a, button, [role=button]';
      const clicaveis = [...(alvo.matches(CLIC) ? [alvo] : []), ...alvo.querySelectorAll(CLIC)];
      const ms = v => Math.max(...v.split(',').map(s => parseFloat(s) * (s.trim().endsWith('ms') ? 1 : 1000)));
      const falhas = clicaveis.map(n => [n, ms(getComputedStyle(n).transitionDuration)])
        .filter(([, d]) => d < f.min || d > f.max)
        .map(([n, d]) => `${nomeDe(n)} transição de ${d} ms (faixa ${f.min}–${f.max})`);
      if (!clicaveis.length) falhas.push('a parte não tem item clicável para animar');
      const casa = (n, sel) => { try { return n.matches(sel); } catch (e) { return false; } };
      const guardada = [...document.styleSheets].some(folha => regrasDaFolha(folha).some(r =>
        /prefers-reduced-motion:\s*no-preference/.test(r.conditionText || '')   // o harness já tem o `reduce` dele em `*`
        && [...r.cssRules].some(d => clicaveis.some(n => casa(n, d.selectorText)))));
      if (clicaveis.length && !guardada) falhas.push('a transição não está dentro de @media (prefers-reduced-motion: no-preference)');
      return {falhas: falhas.slice(0, 8)};
    },
    mudou: () => ({falhas: [], avisos: ['aviso: o fiscal só prova que a parte mudou; confira no olho se a técnica ficou boa']}),
  };
  function fiscalizar(id, sel) {
    const t = TECNICAS.find(x => x.id === id);
    const secao = document.querySelector('section.variation.is-active');
    const alvo = t && secao && sel ? secao.querySelector(sel) : null;
    const r = !t ? {erro: 'técnica desconhecida: ' + id}
      : !alvo ? {erro: 'o seletor não achou a parte: ' + sel}
      : Object.assign({regra: t.fiscal.regra, assinatura: assinaturaDe(alvo), avisos: []}, MEDIDAS[t.fiscal.regra](alvo, t.fiscal));
    document.body.dataset.fiscal = JSON.stringify(r);
  }
```

E troque a linha `  if (p.has('checar')) checarVariacoes();` por:

```js
  if (p.has('checar')) checarVariacoes();
  if (p.has('fiscal')) fiscalizar(p.get('fiscal'), p.get('sel'));
```

- [ ] **Step 4: o `scripts/fiscal.py`**

```python
#!/usr/bin/env python3
"""Fiscal: prova que a técnica foi mesmo aplicada na parte do mockup.

Abre o index.html no Chrome headless com ?fiscal=<técnica>&sel=<seletor>. O harness mede a parte contra o critério
`fiscal` da tabela TECNICAS e grava o resultado em body[data-fiscal]; este script lê o --dump-dom. Com --antes
(a cópia de antes da mudança, normalmente .mockup/antes.html), toda técnica reprova se a parte não mudou.

Saída 0 = aprovado (avisos não reprovam) · 2 = reprovado · 1 = não conseguiu rodar.
"""
import argparse
import html
import json
import re
import subprocess
import sys
from urllib.parse import quote

from checar import CHROME, url_de


def medir(url, tecnica, seletor, v):
    r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
                        "--window-size=1280,900", "--virtual-time-budget=5000", "--dump-dom",
                        f"{url}?limpo=1&v={v}&fiscal={quote(tecnica)}&sel={quote(seletor)}"],
                       capture_output=True, text=True, timeout=60)
    m = re.search(r'data-fiscal="([^"]*)"', r.stdout)
    if not m:
        raise RuntimeError("o harness não gravou o fiscal (o index.html é de um harness antigo, ou não existe)")
    return json.loads(html.unescape(m.group(1)))


def main(argv):
    ap = argparse.ArgumentParser(description="Prova que a técnica foi aplicada na parte do mockup.")
    ap.add_argument("alvo", help="o index.html ou a pasta do mockup")
    ap.add_argument("--tecnica", required=True, help="o id da técnica na tabela TECNICAS (ex.: grid)")
    ap.add_argument("--seletor", required=True, help="o seletor do pedido, relativo à <section> da variação")
    ap.add_argument("--v", type=int, default=1, help="a variação, contando de 1")
    ap.add_argument("--antes", help="a cópia de antes da mudança (.mockup/antes.html)")
    a = ap.parse_args(argv)
    if not CHROME:
        print("fiscal: sem Chrome ou Chromium na máquina; a técnica ficou sem prova", file=sys.stderr)
        return 1
    try:
        depois = medir(url_de(a.alvo), a.tecnica, a.seletor, a.v)
        antes = medir(url_de(a.antes), a.tecnica, a.seletor, a.v) if a.antes else None
    except (RuntimeError, subprocess.TimeoutExpired, json.JSONDecodeError) as e:
        print(f"fiscal: {e}", file=sys.stderr)
        return 1
    if "erro" in depois:
        print(f"fiscal: {depois['erro']}", file=sys.stderr)
        return 1
    falhas = depois["falhas"]
    if antes is not None and antes.get("assinatura") == depois["assinatura"]:
        falhas = ["a parte não mudou"] + falhas
    elif antes is None and depois["regra"] == "mudou":
        falhas = ["esta técnica só se prova comparando: rode de novo com --antes .mockup/antes.html"]
    linhas = falhas or [f"fiscal: aprovado ({a.tecnica} em {a.seletor})"]
    print("\n".join(linhas + depois["avisos"]))
    return 2 if falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

- [ ] **Step 5: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-frontend-mockup-preview && python3 -m pytest -q tests/test_fiscal.py tests/test_checar.py tests/test_harness_tela.py`
Esperado: PASSA. Se `test_movimento_aprova…` falhar com "não está dentro de @media", confira que o `pagina(…, estilo=)`
põe o CSS antes de `</style>` do harness (ele põe: `test_harness_tela.py:35`) e que o seletor `.card button` casa.

---

### Task 4: `scripts/print.py` — a foto da variação

**Arquivos:**
- Criar: `~/.claude/skills/sw-frontend-mockup-preview/scripts/print.py`
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_print.py`

**Depende de:** nada (pode rodar em paralelo com a Task 3)

**Contrato que esta task publica:** `python3 scripts/print.py <index.html|pasta> [--v N]` grava
`<pasta>/.mockup/print-v<N>-desk.png` e `…-mobile.png` e imprime os dois caminhos, um por linha. Saída 1 = sem Chrome
ou foto não gerada.

- [ ] **Step 1: escrever o teste que falha**

```python
"""A foto da variação: scripts/print.py grava desktop e mobile em .mockup/ e imprime os caminhos."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_harness_tela import CHROME, RAIZ, pagina, secao  # noqa: E402


@unittest.skipUnless(CHROME, "sem Chrome na máquina")
class Print(unittest.TestCase):
    def test_grava_desktop_e_mobile_e_imprime_os_caminhos(self):
        pasta = Path(tempfile.mkdtemp())
        (pasta / "index.html").write_text(pagina(secao(1, "<h2>Pedidos</h2>", ativa=True)), encoding="utf-8")

        r = subprocess.run([sys.executable, str(RAIZ / "scripts" / "print.py"), str(pasta)],
                           capture_output=True, text=True, timeout=120)

        esperados = [str(pasta / ".mockup" / "print-v1-desk.png"), str(pasta / ".mockup" / "print-v1-mobile.png")]
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.split(), esperados)
        for png in esperados:
            self.assertEqual(Path(png).read_bytes()[:8], b"\x89PNG\r\n\x1a\n")
```

- [ ] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-frontend-mockup-preview && python3 -m pytest -q tests/test_print.py`
Esperado: FALHA com `returncode 2` e `can't open file '…/scripts/print.py'`.

- [ ] **Step 3: escrever o script**

```python
#!/usr/bin/env python3
"""Foto da variação do mockup, no desktop (1280 px) e na moldura mobile (390 px), para o agente olhar.

Mesmo comando das fotos do passe de polimento (references/passe-de-polimento.md). Grava em <pasta>/.mockup/ e
imprime o caminho de cada PNG. Saída 1 = sem Chrome, ou a foto não saiu.
"""
import argparse
import subprocess
import sys
from pathlib import Path

from checar import CHROME, url_de


def main(argv):
    ap = argparse.ArgumentParser(description="Foto da variação do mockup (desktop e mobile).")
    ap.add_argument("alvo", help="o index.html ou a pasta do mockup")
    ap.add_argument("--v", type=int, default=1, help="a variação, contando de 1")
    a = ap.parse_args(argv)
    if not CHROME:
        print("print: sem Chrome ou Chromium na máquina; sem foto", file=sys.stderr)
        return 1
    try:
        url = url_de(a.alvo)
    except RuntimeError as e:
        print(f"print: {e}", file=sys.stderr)
        return 1
    pasta = Path(a.alvo).resolve()
    pasta = (pasta if pasta.is_dir() else pasta.parent) / ".mockup"
    pasta.mkdir(exist_ok=True)
    fotos = []
    for nome, extra in (("desk", ""), ("mobile", "&vw=mobile")):
        png = pasta / f"print-v{a.v}-{nome}.png"
        png.unlink(missing_ok=True)
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
                        "--window-size=1280,900", "--virtual-time-budget=1500", f"--screenshot={png}",
                        f"{url}?limpo=1&v={a.v}{extra}"], capture_output=True, timeout=60)
        if not png.exists():
            print(f"print: a foto {png.name} não saiu", file=sys.stderr)
            return 1
        fotos.append(str(png))
    print("\n".join(fotos))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

- [ ] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-frontend-mockup-preview && python3 -m pytest -q tests/test_print.py`
Esperado: PASSA.

---

### Task 5: `serve.py` grava a URL em `.mockup/url`

**Arquivos:**
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/scripts/serve.py:518-521` (logo depois de criar o `httpd`)
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_serve_url.py`

**Depende de:** nada (paralela às Tasks 3 e 4)

**Contrato que esta task publica:** com o `serve.py` no ar, `<pasta>/.mockup/url` contém `http://localhost:<porta>/`
e uma quebra de linha. O `/design` acha o mockup aberto com `ls -t /tmp/mockup-preview/*/.mockup/url`.

- [ ] **Step 1: escrever o teste que falha**

```python
"""O serve.py deixa a URL em .mockup/url, para o /design de outra sessão achar o mockup aberto."""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


class UrlGravada(unittest.TestCase):
    def test_grava_a_mesma_url_que_imprime(self):
        pasta = Path(tempfile.mkdtemp())
        proc = subprocess.Popen([sys.executable, str(RAIZ / "scripts" / "serve.py"), str(pasta), "--port", "18911"],
                                stdout=subprocess.PIPE, text=True)
        try:
            linha = proc.stdout.readline().strip()

            self.assertTrue(linha.startswith("MOCKUP_PREVIEW_URL="), linha)
            self.assertEqual((pasta / ".mockup" / "url").read_text(), linha.split("=", 1)[1] + "\n")
        finally:
            proc.terminate()
            proc.wait(timeout=10)
```

- [ ] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-frontend-mockup-preview && python3 -m pytest -q tests/test_serve_url.py`
Esperado: FALHA com `FileNotFoundError: … .mockup/url`.

- [ ] **Step 3: gravar a URL**

Em `scripts/serve.py`, troque:

```python
    # Machine-readable line so the launcher can grep the actual URL/PID reliably.
    print(f"MOCKUP_PREVIEW_URL=http://localhost:{port}/")
```

por:

```python
    url = f"http://localhost:{port}/"
    # o /design de outra sessão acha o mockup aberto por este arquivo
    (root / PASTA_FEEDBACK).mkdir(exist_ok=True)
    (root / PASTA_FEEDBACK / "url").write_text(url + "\n", encoding="utf-8")
    # Machine-readable line so the launcher can grep the actual URL/PID reliably.
    print(f"MOCKUP_PREVIEW_URL={url}")
```

- [ ] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-frontend-mockup-preview && python3 -m pytest -q tests/test_serve_url.py tests/test_serve_feedback.py tests/test_serve_detector.py`
Esperado: PASSA.

---

### Task 6: O roteiro curto e o prompt do agente

**Arquivos:**
- Criar: `~/.claude/skills/sw-frontend-mockup-preview/references/modelo-menor.md`
- Criar: `~/.claude/skills/sw-frontend-mockup-preview/references/agente-design.md`
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/SKILL.md` (primeiro item de "## Notas")
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_modelo_menor.py`

**Depende de:** Tasks 1, 3, 4 e 5 (o texto cita os scripts e segue o que o spike decidiu)

- [ ] **Step 1: escrever o teste que falha**

```python
"""O modo curto para modelo menor: cabe no orçamento, só cita o que existe e fala as mesmas técnicas da tela."""
import ast
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_harness_tela import CASCA, RAIZ  # noqa: E402

ROTEIRO = RAIZ / "references" / "modelo-menor.md"
AGENTE = RAIZ / "references" / "agente-design.md"


def nomes_da_tela():
    bloco = CASCA[CASCA.index("const TECNICAS = ["):CASCA.index("];", CASCA.index("const TECNICAS = ["))]
    return set(re.findall(r"nome: '([^']+)'", bloco))


class ModeloMenor(unittest.TestCase):
    def test_cabem_no_orcamento(self):
        self.assertLessEqual(len(ROTEIRO.read_bytes()), 16 * 1024)
        self.assertLessEqual(len(AGENTE.read_bytes()), 8 * 1024)

    def test_so_cita_scripts_e_references_que_existem(self):
        texto = ROTEIRO.read_text(encoding="utf-8") + AGENTE.read_text(encoding="utf-8")

        citados = set(re.findall(r"(?:scripts|references)/[a-z0-9_-]+\.(?:py|md)", texto))

        self.assertEqual([c for c in sorted(citados) if not (RAIZ / c).exists()], [])

    def test_tecnicas_do_agente_batem_com_a_tela(self):
        listadas = set(re.findall(r"^- \*\*(.+?)\*\*", AGENTE.read_text(encoding="utf-8"), re.M))

        self.assertEqual(listadas, nomes_da_tela())

    def test_scripts_novos_so_usam_stdlib(self):
        locais = {p.stem for p in (RAIZ / "scripts").glob("*.py")}
        for nome in ("fiscal.py", "print.py"):
            arvore = ast.parse((RAIZ / "scripts" / nome).read_text(encoding="utf-8"))
            modulos = {a.name.split(".")[0] for n in ast.walk(arvore) if isinstance(n, ast.Import) for a in n.names}
            modulos |= {n.module.split(".")[0] for n in ast.walk(arvore) if isinstance(n, ast.ImportFrom)}

            self.assertEqual(modulos - sys.stdlib_module_names - locais, set(), nome)
```

- [ ] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-frontend-mockup-preview && python3 -m pytest -q tests/test_modelo_menor.py`
Esperado: FALHA em `test_cabem_no_orcamento` com `FileNotFoundError: … references/modelo-menor.md` (os outros também,
pelo mesmo motivo, menos o de stdlib).

- [ ] **Step 3: escrever o `references/agente-design.md`**

Os nomes em negrito são os `nome:` da tabela `TECNICAS`, exatamente (o teste compara).

```markdown
# Agente de design

Você é um designer de produto sênior. Seu trabalho é deixar a tela do mockup bonita, clara e com cara de produto
de verdade, nunca de modelo pronto feito por IA. Você trabalha só no mockup (`/tmp/mockup-preview/<slug>/index.html`);
código do projeto só depois que o dono disser "aprova" ou "leva para o código".

Siga `references/modelo-menor.md` passo a passo. Não abra outra reference da skill, a não ser a que o roteiro mandar.

## As 11 técnicas (os nomes que você usa com o dono)

- **Respiro**: mais espaço em volta e entre os itens.
- **Elevação por tom**: troca o contorno por um fundo um pouco diferente.
- **Sombra direcional**: sombra suave embaixo, luz vindo de cima.
- **Contraste tipográfico**: títulos mais pesados e maiores, bem diferentes do texto.
- **Números tabulares**: algarismos com a mesma largura, alinhados em coluna.
- **Grid de 8px e proximidade**: medidas em múltiplos de 8; o que é do mesmo assunto fica perto.
- **Destilar**: tira o que repete ou não ajuda a decidir.
- **Hierarquia visual**: um elemento comanda e o resto recua.
- **Regra 60-30-10**: uma cor domina, outra apoia, o acento aparece pouco.
- **Elemento-assinatura**: um detalhe marcante que só esta tela tem.
- **Movimento deliberado**: transições curtas no hover, no foco e na entrada.

As 5 primeiras a própria tela aplica, com dose Leve, Média ou Forte. Se o problema que você achou é uma delas,
**não aplique**: diga ao dono "clique na parte, abra Editar e escolha <incômodo>". As outras 6 são suas.

## Nunca faça (o que denuncia tela feita por IA)

- Texto em gradiente, preto puro (#000), borda colorida só de um lado do card, emoji no lugar de ícone.
- Dados de mentira genéricos ("Jane Doe", "Lorem ipsum", "Produto 1"); use nomes, valores e datas do Brasil.
- Travessão (—) em texto de interface; rótulo numerado de seção ("01 —").
- Card dentro de card dentro de card; borda e sombra juntas no mesmo bloco; moldura grossa de enfeite.
- Os 3 visuais de sempre: creme + serifa + terracota; layout de jornal com fios finos; slate + azul + Inter.
- Cor que não seja um token (`var(--…)`) do harness.

## Como você trabalha

1. Olha a foto (`scripts/print.py`) antes de opinar. Fala o problema com o nome da técnica.
2. Muda só a parte pedida, só dentro do seletor dela.
3. Diz "pronto" só depois de rodar `scripts/fiscal.py` e ele aprovar. Reprovou: corrige pela lista dele.
   Reprovou 2 vezes: para, deixa como está e mostra ao dono o que o fiscal acusa.
4. Responde ao dono em até 5 linhas, em português, sem jargão sem explicação.
```

- [ ] **Step 4: escrever o `references/modelo-menor.md`**

Se a Task 1 derrubou a rota do print, troque o passo M2 pelo texto do bloco "Plano B" abaixo dele e apague o bloco.

```markdown
# Modo curto (modelo menor)

Roteiro fixo para o agente `design` do opencode. Faça um passo de cada vez, na ordem. Cada passo diz quando deu
certo. `<skill>` = `~/.claude/skills/sw-frontend-mockup-preview`. `<pasta>` = `/tmp/mockup-preview/<slug>`.

## Achar o mockup aberto (sempre primeiro)

    for f in $(ls -t /tmp/mockup-preview/*/.mockup/url 2>/dev/null); do curl -s -o /dev/null -m 2 -w "%{http_code} $f\n" "$(cat $f)"; done

- Nenhuma linha com `200`: não há mockup aberto. Vá para **Criar**.
- Uma linha com `200`: é ele. `<pasta>` = a pasta antes de `/.mockup/url`. Vá para **Melhorar**.
- Mais de uma: pergunte ao dono qual (mostre o nome de cada pasta).

## Criar

**C1. Tokens do projeto.** Procure o CSS global (`src/style.css`, `src/assets/*.css`, `app.css`, `main.css`,
`tailwind.config.*`). Copie, com os valores exatos, as cores de fundo, superfície, texto, borda e acento, os espaços,
os raios e as fontes, do tema claro do projeto (`:root`) e do tema escuro (`[data-theme="dark"]` ou `.dark`). Sem nada disso no projeto:
escolha uma paleta de 5 cores e um par de fontes a partir de algo real do assunto da tela (a etiqueta, o recibo, a
vitrine), nunca slate + azul + Inter. Deu certo se: você tem a lista de tokens com valores.

**C2. Trava de identidade.** Escreva UMA frase com: cor de superfície e acento (valores), fontes, arranjo (empilhado,
lado a lado, grade), cantos e sombras, tom do texto. Toda variação segue essa frase.

**C3. Montar.** `mkdir -p <pasta> && cp <skill>/assets/harness.html <pasta>/index.html`. Cole os tokens nos dois blocos que já
existem no harness, `[data-theme="light"]` e `[data-theme="dark"]`, trocando os valores de exemplo (não crie `:root`). Troque as `<section class="variation">` de exemplo por 3, cada uma com `data-title` e
`data-desc`, só a primeira com `is-active`. Cada variação muda UM eixo: hierarquia, arranjo ou densidade.
Dados do Brasil, críveis, com estados variados (vazio, atrasado, pago). Todo botão leva a algum lugar
(`data-ir`, `data-abre` com `data-gaveta`/`data-modal`).

**C4. Detector.** `python3 <skill>/scripts/detectar.py <pasta>/index.html`. Corrija cada linha de falha e rode de
novo. Deu certo se: sai 0.

**C5. Cliques.** `python3 <skill>/scripts/checar.py <pasta>/index.html`. Corrija cada "clique morto" e cada estouro.
Deu certo se: sai 0.

**C6. Servir.** `nohup python3 <skill>/scripts/serve.py <pasta> > <pasta>/.mockup-serve.log 2>&1 &` e, depois de 2 s,
`cat <pasta>/.mockup/url`. Entregue a URL ao dono e diga: "clique numa parte e use Editar; ou chame /design de novo
que eu olho a tela". Vá para **M1**.

## Melhorar

**M1. Ouvir a tela.** `python3 <skill>/scripts/esperar.py <url> --prazo 90` (dê 120 s de timeout ao comando).
- `[]`: rode de novo. `{"parar": true}`: pare e avise. Saída 2: o preview caiu, volte ao C6.
- Pedido `corrigir`: tem `tecnica`, `passos` e `seletor`. Vá para **M3** com eles.
- Pedido `redesenhar`, `texto`, `remover`, `refazer`: siga `references/editor-da-tela.md` e marque feito.
- Chamado pelo `/design` sem pedido na tela: vá para **M2**.

**M2. Diagnóstico pelo print.** `python3 <skill>/scripts/print.py <pasta> --v <variação ativa>`. Leia os 2 PNG com a
ferramenta de leitura. Diga ao dono 3 problemas, cada um com: a parte (o seletor), o que incomoda e o nome da técnica
que resolve. Se a técnica é uma das 5 da tela (Respiro, Elevação por tom, Sombra direcional, Contraste tipográfico,
Números tabulares), diga "clique na parte, abra Editar e escolha <incômodo>" e não aplique. Para as outras, pergunte
qual aplicar e vá para **M3**.

> **Plano B (só se o spike mostrou que o print não chega):** rode `python3 <skill>/scripts/detectar.py
> <pasta>/index.html` e, para cada parte grande da variação ativa, `python3 <skill>/scripts/fiscal.py <pasta>
> --tecnica grid --seletor <s>` e `--tecnica cor`. Monte os 3 problemas pelas linhas que eles devolverem.

**M3. Aplicar.** Se não veio do Aplicar da tela (pedido do M2), guarde a cópia: `cp <pasta>/index.html
<pasta>/.mockup/antes.html` (o Desfazer da tela passa a valer para ela). Mude só dentro do `seletor`, seguindo os
`passos` da técnica. Se a técnica não tem o que mudar ali (a parte já cumpre), não invente: diga "nada para mudar
aqui", sugira outra técnica para essa parte e volte ao M1. Não mexa em outra parte, nem no bloco `<style data-hz-correcoes>`, nem em atributo `data-hz`.

**M4. Fiscal.** `python3 <skill>/scripts/fiscal.py <pasta> --tecnica <id> --seletor '<seletor>' --v <variação>
--antes <pasta>/.mockup/antes.html`. Os `id`: respiro, tom, sombra, tipo, tabular, grid, destilar, hierarquia, cor,
assinatura, movimento.
- Sai 0: diga "pronto" e o que mudou em 1 linha; avisos vão junto. Pedido da tela: marque feito
  (`curl -s -X POST -H 'Content-Type: application/json' <url>__comentarios/feito -d '{"id":<id>}'`).
- Sai 2: corrija pela lista e rode de novo. Na 2ª reprovação: pare, deixe como está e mostre ao dono a lista do
  fiscal ("o Desfazer da tela volta ao que era").
- Sai 1 com "sem Chrome": avise "ficou sem prova automática" e siga, como no `checar.py`.
- Sai 1 por outro motivo (seletor que não acha a parte, harness antigo): corrija o seletor e rode de novo; não diga
  "pronto" antes.

Depois do M4, rode de novo o `detectar.py` (C4). Volte ao **M1**.

## Levar ao código

Só quando o dono disser "aprova" ou "leva para o código". Siga o passo 7 da `SKILL.md` e, antes, a seção "Antes de
levar ao código" de `references/editor-da-tela.md`.
```

- [ ] **Step 5: citar no `SKILL.md` sem passar das 320 linhas**

O `SKILL.md` já está no limite do `test_skill_md` (320 quebras de linha). Junte as 2 linhas do primeiro item de
"## Notas" numa só e use a linha que sobra para o item novo:

```bash
cd ~/.claude/skills/sw-frontend-mockup-preview && python3 - <<'PY'
from pathlib import Path
p = Path("SKILL.md"); s = p.read_text(encoding="utf-8")
antigo = ("- Mantenha o ciclo leve: o valor está na velocidade de ver→ajustar→ver. Não\n"
          "  burocratize o mockup.\n")
novo = ("- Mantenha o ciclo leve: o valor está na velocidade de ver→ajustar→ver. Não burocratize o mockup.\n"
        "- **Agente menor (opencode, Inkling):** o roteiro curto é `references/modelo-menor.md` e o prompt fixo do agente "
        "`design` é `references/agente-design.md`. Mudou uma técnica na tela? Mude também no `agente-design.md`.\n")
assert s.count(antigo) == 1
p.write_text(s.replace(antigo, novo), encoding="utf-8")
PY
grep -c "" SKILL.md
```

Esperado: `320`.

- [ ] **Step 6: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-frontend-mockup-preview && python3 -m pytest -q tests/test_modelo_menor.py tests/test_skill_md.py`
Esperado: PASSA (o `test_skill_md` confere as 320 linhas e que as references citadas existem).

---

### Task 7: O agente `design` e o comando `/design` no opencode

**Arquivos:**
- Alterar: `~/.config/opencode/opencode.jsonc:10-23` (bloco `"agents"`)
- Criar: `~/.config/opencode/commands/design.md`

**Depende de:** Task 6 (e o que a Task 1 decidiu sobre `{file:}` e sobre `#xhigh`)

Sem suíte: a verificação é rodar o opencode e conferir a saída.

- [ ] **Step 1: backup**

```bash
cp ~/.config/opencode/opencode.jsonc ~/.config/opencode/opencode.jsonc.bak-design-$(date +%F)
```

- [ ] **Step 2: o agente**

Com o Edit, troque o `}` que fecha `"revisao"` por `},` e acrescente depois dele:

```jsonc
    "design": {
      "description": "Designer de produto: cria e melhora o mockup (skill sw-frontend-mockup-preview, modo curto)",
      "mode": "all",
      "model": "vllm/inkling-2-mini#xhigh",
      "system": "{file:~/.claude/skills/sw-frontend-mockup-preview/references/agente-design.md}",
      "color": "#d9468f"
    }
```

Se a Task 1 mostrou que `{file:}` não funciona: o valor de `"system"` vira o conteúdo do `agente-design.md` numa string
só (quebras de linha como `\n`). Se a Task 1 mostrou que `#xhigh` passa de 15 min: troque por `#medium`.

- [ ] **Step 3: o comando**

```bash
mkdir -p ~/.config/opencode/commands
cat > ~/.config/opencode/commands/design.md <<'EOF'
---
description: Cria o mockup ou melhora o design do mockup aberto (agente design)
agent: design
---
Leia `~/.claude/skills/sw-frontend-mockup-preview/references/modelo-menor.md` e siga a partir de "Achar o mockup
aberto". Não leia o SKILL.md nem outras references, a não ser a que o roteiro mandar.

Pedido do dono: $ARGUMENTS
EOF
```

- [ ] **Step 4: verificar**

```bash
opencode debug agents 2>&1 | grep -A8 '"design"\|^design' | head -20
opencode debug config 2>&1 | grep -c '"design"'
```

Esperado: o agente `design` aparece com o modelo `vllm/inkling-2-mini#xhigh` (ou o que a Task 1 decidiu) e o
texto do prompt começa com "# Agente de design".

---

### Task 8: Página de exemplos (antes e depois das 11 técnicas)

**Arquivos:**
- Criar: `/var/www/ai-marketplace/docs/specs/2026-12-22-design-no-opencode-modelo-menor/referencias/exemplos/index.html`
- Criar: `…/referencias/exemplos/<id>-antes.png` e `<id>-depois.png` (22 fotos)

**Depende de:** Task 7

Sem suíte: o produto é para o dono ver; a verificação é o fiscal aprovar cada "depois" e o dono olhar.

- [ ] **Step 1: a tela de amostra, pelo próprio agente**

```bash
mkdir -p /tmp/mockup-preview && cd /tmp
time opencode run --auto --agent design "/design Crie o mockup de uma tela de lista de pedidos de uma loja de roupas, slug exemplos-tecnicas. Só 1 variação."
ls /tmp/mockup-preview/exemplos-tecnicas/index.html
```

Esperado: o arquivo existe e o `detectar.py` e o `checar.py` saem 0 (o roteiro roda os dois). Se o comando não for
reconhecido pelo `run`, rode o texto do `design.md` direto com `--agent design`.

- [ ] **Step 2: um antes e depois por técnica**

Para cada `id` em `respiro tom sombra tipo tabular grid destilar hierarquia cor assinatura movimento`:

```bash
P=/tmp/mockup-preview/exemplos-tecnicas; SK=~/.claude/skills/sw-frontend-mockup-preview
D=/var/www/ai-marketplace/docs/specs/2026-12-22-design-no-opencode-modelo-menor/referencias/exemplos
mkdir -p $D; ID=grid; SEL='.pedido:first-of-type'   # o seletor de um card que precisa da técnica
cp $P/index.html $P/.mockup/base.html                 # cada técnica parte da mesma base
python3 $SK/scripts/print.py $P && cp $P/.mockup/print-v1-desk.png $D/$ID-antes.png
opencode run --auto --agent design "No mockup $P, aplique a técnica $ID no seletor '$SEL', seguindo o passo M3 e M4 do roteiro."
python3 $SK/scripts/fiscal.py $P --tecnica $ID --seletor "$SEL" --antes $P/.mockup/antes.html; echo "fiscal=$?"
python3 $SK/scripts/print.py $P && cp $P/.mockup/print-v1-desk.png $D/$ID-depois.png
cp $P/.mockup/base.html $P/index.html
```

As 5 da tela (respiro, tom, sombra, tipo, tabular) entram pelo motor da janela, não pelo agente, e **quem clica é o
dono** (a skill proíbe Playwright): peça via `AskUserQuestion`, uma técnica por vez, "abra <URL>, clique em <parte>,
Editar → <incômodo> → Forte → Aplicar, e me avise" (opções: Feito / Pular esta), e tire as fotos antes e depois com o
`print.py` do mesmo jeito. Esperado em toda técnica: `fiscal=0`. Técnica que reprovar 2 vezes entra na página
assim mesmo, marcada "reprovada pelo fiscal", com a lista dele (é informação para o dono).

- [ ] **Step 3: a página**

```bash
D=/var/www/ai-marketplace/docs/specs/2026-12-22-design-no-opencode-modelo-menor/referencias/exemplos
python3 - "$D" <<'EOF'
import sys
from pathlib import Path
d = Path(sys.argv[1])
nomes = [("respiro", "Respiro", "tela"), ("tom", "Elevação por tom", "tela"), ("sombra", "Sombra direcional", "tela"),
         ("tipo", "Contraste tipográfico", "tela"), ("tabular", "Números tabulares", "tela"),
         ("grid", "Grid de 8px e proximidade", "agente"), ("destilar", "Destilar", "agente"),
         ("hierarquia", "Hierarquia visual", "agente"), ("cor", "Regra 60-30-10", "agente"),
         ("assinatura", "Elemento-assinatura", "agente"), ("movimento", "Movimento deliberado", "agente")]
blocos = "".join(
    f'<section><h2>{n} <small>{quem}</small></h2><div class="par">'
    f'<figure><img src="{i}-antes.png" alt="{n}, antes"><figcaption>Antes</figcaption></figure>'
    f'<figure><img src="{i}-depois.png" alt="{n}, depois"><figcaption>Depois</figcaption></figure></div></section>'
    for i, n, quem in nomes)
(d / "index.html").write_text(f"""<!doctype html><html lang="pt-BR"><meta charset="utf-8">
<title>As 11 técnicas, antes e depois</title>
<style>body{{font:16px/1.5 system-ui;margin:32px;background:#f4f4f2;color:#1d1d1b}}
section{{margin:0 0 48px}}h2 small{{font-weight:400;color:#6b6b66;margin-left:8px}}
.par{{display:grid;grid-template-columns:1fr 1fr;gap:16px}}img{{width:100%;border-radius:8px}}
figcaption{{color:#6b6b66}}</style>
<h1>As 11 técnicas, antes e depois</h1>
<p>"tela" = aplicada pela janela Editar, com dose Forte. "agente" = aplicada pelo agente design e aprovada pelo fiscal.</p>
{blocos}</html>""", encoding="utf-8")
EOF
ls $D | wc -l
```

Esperado: `23` (22 fotos + `index.html`). Mande ao dono o link
`file:///var/www/ai-marketplace/docs/specs/2026-12-22-design-no-opencode-modelo-menor/referencias/exemplos/index.html`.

---

### Task 9: Ponta a ponta com o dono, publicação e suíte completa

**Arquivos:**
- Alterar: `/var/www/ai-marketplace/plugins/sw-frontend-mockup-preview/` (via `make sync`)

**Depende de:** Task 8

- [ ] **Step 1: o critério de sucesso do spec, num projeto do dono**

Num projeto do dono (pergunte qual via `AskUserQuestion`), pelo opencode: `/design <tela>` cria o mockup; o dono
melhora 1 parte pela janela (uma das 6 do agente) e 1 pelo `/design` com print. Confira:

```bash
P=/tmp/mockup-preview/<slug>; SK=~/.claude/skills/sw-frontend-mockup-preview
python3 $SK/scripts/detectar.py $P/index.html; echo "detectar=$?"
python3 $SK/scripts/checar.py $P/index.html; echo "checar=$?"
```

Esperado: as duas melhorias terminaram com `fiscal.py` saindo 0 (está na conversa do opencode), `detectar=0`,
`checar=0`, e o dono aprova a página de exemplos (Task 8) via `AskUserQuestion`.

- [ ] **Step 2: suíte completa da skill**

Rode: `cd ~/.claude/skills/sw-frontend-mockup-preview && python3 -m pytest -q tests/`
Esperado: PASSA, sem falha.

- [ ] **Step 3: publicar no repositório**

```bash
cd /var/www/ai-marketplace && make sync-dry SKILL=sw-frontend-mockup-preview
```

Confira que a lista traz `scripts/fiscal.py`, `scripts/print.py`, `references/modelo-menor.md`,
`references/agente-design.md`, os 4 testes novos, `assets/harness.html` e `scripts/serve.py`, e nada fora disso
além do que a fatia 1 já publicou. Então:

```bash
cd /var/www/ai-marketplace && make sync SKILL=sw-frontend-mockup-preview BUMP=minor
```

Esperado: a versão do plugin sobe um minor. Sem commit: o commit é do checkpoint, com o "sim" do dono.

- [ ] **Step 4: limpar o spike**

```bash
ls /tmp/spike-design && rm -rv /tmp/spike-design/conhecida.html /tmp/spike-design/conhecida.png /tmp/spike-design/prompt.md /tmp/spike-design/roteiro.md
```

A pasta `mock/` do spike fica até o dono dizer que não precisa.

## Ajustes durante a execução

- **2026-12-23** — (planejamento) o fiscal identifica a parte pelo `seletor` do pedido (o mesmo que a janela já
  manda via `esperar.py`), não pelo `data-parte`: o `data-parte` só existe nas versões do `redesenhar`. A cópia de
  antes é a `.mockup/antes.html` que o `serve.py` já grava no Aplicar `[visto: scripts/serve.py:351]`; no `/design`
  com print, o roteiro faz a cópia (passo M3).
