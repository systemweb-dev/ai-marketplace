# Plano de implementação — Janela do editor

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** dar ao preview da `sw-frontend-mockup-preview` uma janela de edição em que a pessoa clica numa parte e
escolhe Redesenhar (o agente devolve versões) ou Corrigir (a tela aplica a técnica em doses, sem o modelo).

**Arquitetura:** um módulo novo de funções puras, `scripts/correcoes.py`, carimba o elemento, valida as regras e
reescreve um bloco de estilo próprio no `index.html`; o `scripts/serve.py` ganha as rotas que o usam. A tela
(`assets/harness.html`) troca o balão pela janela, calcula as doses a partir do estilo computado e ganha a aba
Partes. O agente recebe os pedidos novos pela fila que já existe e segue `references/editor-da-tela.md`.

**Stack:** HTML, CSS e JavaScript puro num arquivo só; Python 3 stdlib (`html.parser`, `http.server`); testes em
`unittest`, os de tela em Chrome headless pela sonda de `tests/test_harness_tela.py`.

**Onde o código vive:** a skill local, em `~/.claude/skills/sw-frontend-mockup-preview/`, chamada de `$S` nos
comandos (`S=~/.claude/skills/sw-frontend-mockup-preview`). O repositório só recebe a cópia na Task 17.

**Testes:** unit do servidor e tela em headless, como o spec define; sem e2e com modelo. Em cada task rodam só os
testes da área; a suíte inteira (cerca de 160 s) roda uma vez, na Task 17.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| `SKILL.md` com 320 linhas, sem alteração | Task 17, step 1 (`wc -l` e `diff` com a cópia anterior) |
| Fora do bloco e do atributo `data-hz`, o `index.html` fica byte a byte igual | Task 3, teste `test_gravar_e_apagar_devolve_o_arquivo_original`; Task 1, teste com CRLF |
| Cada seletor do bloco começa por `[data-hz="…"]` e termina num sufixo da lista fechada | Task 3, teste `test_bloco_so_tem_seletor_de_carimbo` |
| Propriedade ou valor fora da lista: 400 | Task 4, teste `test_propriedade_fora_da_lista_e_recusada` |
| Fixture com as 5 correções na dose Forte passa no `scripts/checar.py` | Task 16, step 3 |
| Nenhum import fora da stdlib; nenhum arquivo novo em `assets/` | Task 17, step 2 |

**Ordem pelo risco:** a Task 1 é o spike do carimbo (se falhar, a gravação pela tela cai). A Task 2 prepara e a
Task 2b roda o spike do modelo local (se falhar, Redesenhar vira uma versão por vez). O spike das doses (Task 11)
precisa do motor pronto, por isso vem depois das Tasks 7 a 10.

---

### Task 1: Spike do carimbo (20 de 20)

**Arquivos:**
- Criar: `~/.claude/skills/sw-frontend-mockup-preview/scripts/correcoes.py`
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_correcoes.py`

**Depende de:** nada

**Contrato que esta task publica:** `correcoes.carimbar(html: str, variacao: int, tag: str, ordem: int, total: int,
classes: list[str], carimbo: str) -> tuple[str, str]` (devolve o HTML novo e o carimbo que ficou no elemento;
levanta `correcoes.Conflito`); `correcoes.carimbos(html: str) -> set[str]`. `variacao` e `ordem` são 1-based;
`ordem == 0` é a própria `<section>`.

**Critério do spike:** em 2 mockups reais, 20 elementos variados (cartão repetido, linha de tabela, SVG, botão
dentro de gaveta aberta, item criado por JS): o carimbo cai no elemento clicado ou é recusado. Carimbo no vizinho é
falha. **Se falhar:** pare e ofereça ao dono a saída do spec (as 5 técnicas viram pedido ao agente); as Tasks 3, 4,
5, 10 e 13 saem do plano.

- [x] **Step 1: escrever os testes que falham**

```python
"""Carimbo, validação e bloco de correções: funções puras, sem servidor."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import correcoes  # noqa: E402

PAGINA = """<html><body>
<section class="variation is-active" data-title="V1">
  <div class="card"><p>um</p></div>
  <div class="card destaque"><p>dois</p></div>
</section>
<section class="variation" data-title="V2">
  <template><div class="card">molde</div></template>
  <div class="card"><p>três</p></div>
  <img src="a.png"/>
  <div
     class="card"><p>quatro</p></div>
  <svg><linearGradient id="g"></linearGradient></svg>
</section>
</body></html>"""


class Carimbar(unittest.TestCase):
    def test_carimba_o_segundo_cartao_da_primeira_variacao(self):
        novo, carimbo = correcoes.carimbar(PAGINA, 1, "div", 2, 2, ["card", "destaque"], "h7")

        self.assertEqual(carimbo, "h7")
        self.assertIn('<div data-hz="h7" class="card destaque"><p>dois</p>', novo)
        self.assertEqual(novo.replace(' data-hz="h7"', ""), PAGINA)

    def test_conta_por_variacao_e_ignora_o_template(self):
        novo, _ = correcoes.carimbar(PAGINA, 2, "div", 1, 2, ["card"], "h8")

        self.assertIn('<div data-hz="h8" class="card"><p>três</p>', novo)
        self.assertNotIn('data-hz="h8" class="card">molde', novo)

    def test_atributo_em_varias_linhas_recebe_o_carimbo_logo_depois_da_tag(self):
        novo, _ = correcoes.carimbar(PAGINA, 2, "div", 2, 2, ["card"], "h9")

        self.assertIn('<div data-hz="h9"\n     class="card"><p>quatro</p>', novo)

    def test_tag_de_svg_e_comparada_em_minusculas(self):
        novo, _ = correcoes.carimbar(PAGINA, 2, "lineargradient", 1, 1, [], "h10")

        self.assertIn('<linearGradient data-hz="h10" id="g">', novo)

    def test_ordem_zero_carimba_a_propria_variacao(self):
        novo, _ = correcoes.carimbar(PAGINA, 2, "section", 0, 0, [], "h11")

        self.assertIn('<section data-hz="h11" class="variation" data-title="V2">', novo)

    def test_total_diferente_e_recusado(self):
        with self.assertRaises(correcoes.Conflito):
            correcoes.carimbar(PAGINA, 1, "div", 2, 3, ["card", "destaque"], "h7")

    def test_classe_do_arquivo_que_a_tela_nao_mandou_e_recusada(self):
        with self.assertRaises(correcoes.Conflito):
            correcoes.carimbar(PAGINA, 1, "div", 2, 2, ["card"], "h7")

    def test_classe_a_mais_na_tela_nao_impede(self):
        novo, _ = correcoes.carimbar(PAGINA, 1, "div", 1, 2, ["card", "is-active"], "h7")

        self.assertIn('<div data-hz="h7" class="card"><p>um</p>', novo)

    def test_elemento_ja_carimbado_reaproveita_o_carimbo(self):
        uma_vez, _ = correcoes.carimbar(PAGINA, 1, "div", 1, 2, ["card"], "h7")

        duas_vezes, carimbo = correcoes.carimbar(uma_vez, 1, "div", 1, 2, ["card"], "h99")

        self.assertEqual((carimbo, duas_vezes), ("h7", uma_vez))

    def test_crlf_fica_como_estava(self):
        pagina = PAGINA.replace("\n", "\r\n")

        novo, _ = correcoes.carimbar(pagina, 1, "div", 2, 2, ["card", "destaque"], "h7")

        self.assertEqual(novo.replace(' data-hz="h7"', ""), pagina)

    def test_lista_os_carimbos_que_estao_no_arquivo(self):
        novo, _ = correcoes.carimbar(PAGINA, 1, "div", 1, 2, ["card"], "h7")

        self.assertEqual(correcoes.carimbos(novo), {"h7"})


if __name__ == "__main__":
    unittest.main()
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd $S && python3 -m unittest tests.test_correcoes -v`
Esperado: FALHA com `ModuleNotFoundError: No module named 'correcoes'`

- [x] **Step 3: escrever o mínimo que faz passar**

```python
#!/usr/bin/env python3
"""Correções feitas pela tela do preview: carimbar o elemento, validar as regras e manter o bloco
<style data-hz-correcoes> no index.html. Funções puras; quem lê e grava arquivo é o serve.py."""
import re
from html.parser import HTMLParser


class Conflito(Exception):
    """O arquivo não bate com o que a tela viu: nada é gravado."""


class _Localizador(HTMLParser):
    """Acha a abertura da tag pedida dentro da N-ésima <section class="variation">."""

    def __init__(self, variacao, tag, ordem):
        super().__init__(convert_charrefs=True)
        self.variacao, self.tag, self.ordem = variacao, tag, ordem
        self.atual = 0          # variação em que estamos (0 = fora)
        self.fundo = 0          # <section> aninhadas dentro da variação
        self.molde = 0          # dentro de <template>: o navegador não conta
        self.total = 0
        self.achado = None      # (linha, coluna, atributos)

    def _abre(self, tag, attrs):
        classes = (dict(attrs).get("class") or "").split()
        if not self.fundo and tag == "section" and "variation" in classes:
            self.atual += 1
            self.fundo = 1
            if self.atual == self.variacao and self.ordem == 0:
                self.achado = (*self.getpos(), attrs)
            return
        if not self.fundo:
            return
        if tag == "section":
            self.fundo += 1
        if self.atual != self.variacao or self.molde or tag != self.tag:
            return
        self.total += 1
        if self.total == self.ordem:
            self.achado = (*self.getpos(), attrs)

    def handle_starttag(self, tag, attrs):
        self._abre(tag, attrs)
        if tag == "template" and self.fundo:
            self.molde += 1

    def handle_startendtag(self, tag, attrs):
        self._abre(tag, attrs)
        if tag == "section" and self.fundo > 1:
            self.fundo -= 1

    def handle_endtag(self, tag):
        if tag == "template" and self.molde:
            self.molde -= 1
        elif tag == "section" and self.fundo:
            self.fundo -= 1


def carimbar(html, variacao, tag, ordem, total, classes, carimbo):
    tag = tag.lower()
    localizador = _Localizador(variacao, tag, ordem)
    localizador.feed(html)
    if localizador.achado is None:
        raise Conflito("o elemento não está mais no arquivo")
    linha, coluna, attrs = localizador.achado
    attrs = dict(attrs)
    if ordem and localizador.total != total:
        raise Conflito(f"a tela viu {total} <{tag}> nesta variação e o arquivo tem {localizador.total}")
    if ordem and not set((attrs.get("class") or "").split()) <= set(classes):
        raise Conflito("as classes do elemento no arquivo não batem com as da tela")
    if attrs.get("data-hz"):
        return html, attrs["data-hz"]
    inicio = sum(len(x) + 1 for x in html.split("\n")[:linha - 1]) + coluna   # o parser conta só "\n"
    corte = inicio + 1 + len(tag)                     # logo depois de "<tag"
    return html[:corte] + f' data-hz="{carimbo}"' + html[corte:], carimbo


def carimbos(html):
    return set(re.findall(r'\sdata-hz="(h\d+)"', html))
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd $S && python3 -m unittest tests.test_correcoes -v`
Esperado: 11 testes, OK

- [x] **Step 5: rodar o spike em 2 mockups reais (código descartável, fora da skill)**

No scratchpad da sessão, copie o `index.html` de 2 mockups da pasta de previews da máquina (`/tmp/mockup-preview/`),
os dois de maior tamanho. Para cada um, com a sonda de `tests/test_harness_tela.py` (`com_sonda` e `resposta`), rode
no Chrome headless este JavaScript, que escolhe até 10 elementos variados da variação ativa e devolve o que a tela
mandaria:

```js
const sec = variations[ativa];
const gaveta = sec.querySelector('[data-abre]'); if (gaveta) gaveta.click();
const todos = [...sec.querySelectorAll('*')].filter(x => !x.classList.contains('mk-fundo'));   // o fundo da gaveta é da casca
const tipos = ['tr', 'li', 'svg', 'button', 'div', 'p', 'h2', 'span', 'a', 'td'];
const picados = tipos.map(t => { const l = todos.filter(x => x.localName.toLowerCase() === t);
  return l[Math.floor(l.length / 2)]; }).filter(Boolean);
return picados.map(n => { const tag = n.localName.toLowerCase();
  const iguais = todos.filter(x => x.localName.toLowerCase() === tag);
  return { tag, ordem: iguais.indexOf(n) + 1, total: iguais.length,
           classes: [...n.classList].filter(c => !c.startsWith('hz-') && !c.startsWith('mk-')),
           texto: (n.textContent || '').trim().slice(0, 40), variacao: ativa + 1 }; });
```

Para cada item devolvido: chame `correcoes.carimbar` na cópia; se levantar `Conflito`, conte como **recusa**; senão,
reabra a cópia carimbada com uma segunda sonda que devolve
`[...document.querySelectorAll('[data-hz]')].map(n => [n.dataset.hz, n.localName.toLowerCase(), (n.textContent||'').trim().slice(0,40)])`
e compare tag e texto com os do item. Igual = **acerto**; diferente = **falha**.

Esperado: 20 itens, zero falhas. Recusas contam como acerto; registre quantas e em quais tags.

- [x] **Step 6: registrar o resultado**

Escreva em "Ajustes durante a execução" deste plano: quantos acertos, quantas recusas e por quê. Apague as cópias
do scratchpad. Com falha, pare e leve ao dono a saída descrita no critério.

---

### Task 2: Pedidos novos e a instrução do agente

**Arquivos:**
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/scripts/serve.py:35-38` (campos e ações) e `:215-222` (`_comentar`)
- Criar: `~/.claude/skills/sw-frontend-mockup-preview/references/editor-da-tela.md`
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/references/iterar.md:57-63`
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_serve_feedback.py` e `tests/test_skill_md.py`

**Depende de:** nada

**Contrato que esta task publica:** `POST /__comentarios` aceita `acao: "corrigir"` (exige `tecnica` e `passos`) e
`acao: "redesenhar"` (exige `modo` em `disposicao|visual|tudo` e `versoes` em `1|3|5`). O agente recebe esses campos
no lote do `esperar.py`.

- [x] **Step 1: escrever os testes que falham**

Em `tests/test_serve_feedback.py`, dentro da classe `Comentarios`:

```python
    def test_redesenhar_guarda_modo_e_versoes(self):
        status, pedido = self.enviar("/__comentarios", dict(COMENTARIO, acao="redesenhar", texto="",
                                                            modo="disposicao", versoes=3))

        self.assertEqual(status, 200)
        self.assertEqual((pedido["acao"], pedido["modo"], pedido["versoes"]), ("redesenhar", "disposicao", 3))

    def test_redesenhar_com_quantidade_fora_de_1_3_5_e_recusado(self):
        status, corpo = self.enviar("/__comentarios", dict(COMENTARIO, acao="redesenhar", texto="",
                                                           modo="visual", versoes=4))

        self.assertEqual(status, 400)
        self.assertIn("versoes", corpo["erro"])

    def test_corrigir_leva_a_tecnica_e_os_passos_no_pedido(self):
        status, pedido = self.enviar("/__comentarios", dict(COMENTARIO, acao="corrigir", texto="",
                                                            tecnica="Hierarquia visual",
                                                            passos="1. Escolha o principal. 2. Recue o resto."))

        self.assertEqual(status, 200)
        self.assertEqual(pedido["tecnica"], "Hierarquia visual")
        self.assertIn("Recue o resto", pedido["passos"])

    def test_corrigir_sem_passos_e_recusado(self):
        status, _ = self.enviar("/__comentarios", dict(COMENTARIO, acao="corrigir", texto="",
                                                       tecnica="Hierarquia visual"))

        self.assertEqual(status, 400)
```

Em `tests/test_skill_md.py`, no fim da classe de testes:

```python
    def test_pedidos_do_editor_da_tela_tem_instrucao_propria(self):
        iterar = (RAIZ / "references" / "iterar.md").read_text(encoding="utf-8")
        editor = " ".join((RAIZ / "references" / "editor-da-tela.md").read_text(encoding="utf-8").split())

        self.assertIn("references/editor-da-tela.md", iterar)
        for trecho in ('data-parte="p<id>"', 'data-versao="1"', "hidden", "data-hz-correcoes",
                       "não copie `data-hz`", "só dentro do `seletor`"):
            self.assertIn(trecho, editor, trecho)
        self.assertNotIn("Por que importa:", editor)
        self.assertEqual(len(SKILL.splitlines()), 320)
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd $S && python3 -m unittest tests.test_serve_feedback.Comentarios tests.test_skill_md -v 2>&1 | tail -15`
Esperado: os 4 testes novos do servidor falham com 400 (`'acao' precisa ser…`) e o do `SKILL.md` falha com
`FileNotFoundError` em `editor-da-tela.md`.

- [x] **Step 3: aceitar os pedidos novos no servidor**

Em `scripts/serve.py`, troque as definições de campos e ações:

```python
CAMPOS_COMENTARIO = {"variacao": (int, None), "titulo": (str, 200), "seletor": (str, 500),
                     "trecho": (str, 200), "texto": (str, MAX_TEXTO), "vw": (str, 20),
                     "theme": (str, 10), "acao": (str, 10), "tecnica": (str, 60),
                     "passos": (str, MAX_TEXTO), "modo": (str, 10), "versoes": (int, None)}
ACOES = {"texto", "refazer", "remover", "corrigir", "redesenhar"}
MODOS = {"disposicao", "visual", "tudo"}
```

E, em `_comentar`, troque as três linhas de validação da ação por:

```python
            if novo["acao"] not in ACOES:
                raise Recusa(400, "'acao' precisa ser texto, refazer, remover, corrigir ou redesenhar")
            if novo["acao"] == "texto" and not novo.get("texto"):
                raise Recusa(400, "'texto' é obrigatório")
            if novo["acao"] == "corrigir" and not (novo.get("tecnica") and novo.get("passos")):
                raise Recusa(400, "'tecnica' e 'passos' são obrigatórios em corrigir")
            if novo["acao"] == "redesenhar" and (novo.get("modo") not in MODOS or novo.get("versoes") not in (1, 3, 5)):
                raise Recusa(400, "'modo' precisa ser disposicao, visual ou tudo, e 'versoes' 1, 3 ou 5")
```

- [x] **Step 4: escrever `references/editor-da-tela.md`**

```markdown
# Pedidos do editor da tela

A janela **Editar** do preview manda dois tipos de pedido além de `texto`, `refazer` e `remover`. Eles chegam no
mesmo lote do `scripts/esperar.py`. Faça só o que o pedido diz, só dentro do `seletor` dele.

## `corrigir`

O pedido traz `tecnica` (o nome) e `passos` (o que fazer). Aplique os passos só dentro do `seletor`. Não mude
outra parte da tela, mesmo que ela tenha o mesmo problema.

## `redesenhar`

O pedido traz `modo` e `versoes`.

| `modo` | O que muda | O que fica |
|---|---|---|
| `disposicao` | o arranjo dos elementos da parte | cores, fontes e textos |
| `visual` | cor, tipografia, superfície | o arranjo e os textos |
| `tudo` | os dois | os textos e a função da parte |

**Com `seletor` (uma parte):** não apague a original. Marque-a e escreva as novas logo depois dela, escondidas:

    <header class="topo" data-parte="p<id>" data-versao="1">…a original, sem mudar…</header>
    <header class="topo" data-parte="p<id>" data-versao="2" hidden>…</header>
    <header class="topo" data-parte="p<id>" data-versao="3" hidden>…</header>

- `<id>` é o `id` do pedido. `versoes: 3` pede 3 novas (versões 2, 3 e 4); `versoes: 1`, uma nova (versão 2).
- Cada versão tem de diferir das outras de verdade, na dimensão do `modo`.
- Não repita `id` nem `data-abre` entre as versões: use nomes próprios em cada uma.
- Elemento com `data-tela`, `data-gaveta` ou `data-modal` não recebe versões: redesenhe o conteúdo dele.

**Sem `seletor` (a tela toda):** acrescente novas `<section class="variation">`, uma por versão, com `data-title` e
`data-desc`. Não mexa nas variações que já existem.

## Em todo pedido

- Não apague o bloco `<style data-hz-correcoes>` nem os atributos `data-hz` que já existem: são correções que o
  usuário gravou pela tela.
- Em elemento novo, não copie `data-hz`.
- Depois de cada pedido, marque como feito, como em `references/iterar.md`.

## Antes de levar ao código (passo 7)

Leia `.mockup/partes.json` (`{"p7": 2}` = na parte `p7` fica a versão 2; parte ausente = versão 1). Remova do
`index.html` as versões não escolhidas e os atributos `data-parte`, `data-versao` e `hidden` da que ficou. As
regras do bloco `data-hz-correcoes` vão junto para o código, com os valores que estão lá.
```

- [x] **Step 5: apontar o arquivo em `references/iterar.md`**

Logo depois da linha que começa com `- **refazer:** troque aquela parte`, acrescente:

```markdown
- **corrigir** e **redesenhar** vêm da janela Editar: siga `references/editor-da-tela.md`.
```

- [x] **Step 6: rodar e confirmar que passam**

Rode: `cd $S && python3 -m unittest tests.test_serve_feedback tests.test_skill_md tests.test_sem_duplicacao 2>&1 | tail -4`
Esperado: OK

---

### Task 2b: Spike do modelo local (o dono roda)

**Arquivos:**
- Alterar: `docs/specs/2026-12-22-janela-de-incomodos-com-doses/plan.md` (só o registro do resultado)

**Depende de:** Task 2

**Critério do spike:** em 3 pedidos `redesenhar` com `versoes: 3` numa parte de um mockup do dono, atendidos pelo
modelo dele, pelo menos 2 terminam com a original intacta, as versões novas marcadas com `data-parte` e
`data-versao`, e nenhuma linha alterada fora da parte. **Se falhar:** `versoes` passa a valer só 1 na janela e o
texto de `editor-da-tela.md` é simplificado para uma versão por pedido; a Task 12 mantém a aba Partes.

- [ ] **Step 1: pedir ao dono o mockup e a parte**

Via `AskUserQuestion`: em qual mockup e em qual parte testar. Não invente a tela.

- [ ] **Step 2: o dono roda o pedido com o modelo dele**

Com o preview servido pelo `scripts/serve.py`, guarde uma cópia do `index.html`, grave o pedido e peça ao dono que
escreva "aplica" no chat do modelo dele:

```bash
curl -s -X POST -H 'Content-Type: application/json' "$URL"__comentarios \
  -d '{"acao":"redesenhar","variacao":1,"titulo":"teste","seletor":"<seletor da parte>","modo":"disposicao","versoes":3}'
```

- [ ] **Step 3: conferir o diff, três vezes**

Rode `diff` entre a cópia e o `index.html` depois de cada rodada. Passa a rodada em que o diff inteiro fica dentro do
elemento da parte e as marcas estão certas. Restaure a cópia entre as rodadas.

- [ ] **Step 4: registrar e encerrar**

Escreva o placar em "Ajustes durante a execução". Mate o `serve.py` que você subiu, pelo PID.

---

### Task 3: Validar as regras e manter o bloco de correções

**Arquivos:**
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/scripts/correcoes.py`
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_correcoes.py`

**Depende de:** Task 1

**Contrato que esta task publica:** `correcoes.validar(dados: dict) -> dict` (devolve
`{variacao, titulo, trecho, tecnica, dose, regras, tela: {tag, ordem, total, classes}}` ou levanta `ValueError`);
`correcoes.reescrever_bloco(html: str, lista: list[dict]) -> str`; `correcoes.SUFIXOS`. Cada item de `lista` tem
`id`, `variacao`, `tecnica`, `dose`, `alvo` (o carimbo), `regras` e `perdida`.

**Nota sobre o spec:** a lista fechada de sufixos tem três itens, não dois: vazio, ` > *` e
` :is(h1, h2, h3, h4, h5, h6, [data-titulo])`. O terceiro é o que permite ao Contraste tipográfico alcançar os
títulos sem seletor livre. Registre em "Ajustes durante a execução" e anote no spec ao terminar a task.

- [x] **Step 1: escrever os testes que falham**

Acrescente a `tests/test_correcoes.py`, antes do `if __name__`:

```python
PEDIDO = {"variacao": 1, "titulo": "V1", "trecho": "dois", "tecnica": "Respiro", "dose": "media",
          "tag": "div", "ordem": 2, "total": 2, "classes": ["card", "destaque"],
          "regras": [{"sufixo": "", "declaracoes": {"padding": "24px min(32px, 8vw)", "gap": "16px"}},
                     {"sufixo": " > *", "declaracoes": {"border-color": "transparent"}}]}


def correcao(numero=7, **troca):
    limpa = correcoes.validar(dict(PEDIDO, **troca))
    limpa.pop("tela")
    return {"id": numero, "alvo": f"h{numero}", "perdida": False, **limpa}


class Validar(unittest.TestCase):
    def test_pedido_valido_volta_limpo_com_os_dados_da_tela_separados(self):
        limpa = correcoes.validar(dict(PEDIDO, intruso="x"))

        self.assertEqual(limpa["tela"], {"tag": "div", "ordem": 2, "total": 2, "classes": ["card", "destaque"]})
        self.assertEqual(limpa["regras"][0]["declaracoes"]["gap"], "16px")
        self.assertNotIn("intruso", limpa)

    def test_propriedade_fora_da_lista_e_recusada(self):
        regras = [{"sufixo": "", "declaracoes": {"position": "fixed"}}]

        with self.assertRaisesRegex(ValueError, "position"):
            correcoes.validar(dict(PEDIDO, regras=regras))

    def test_valor_que_fecha_a_regra_e_recusado(self):
        for valor in ("1px; } body { display: none", "1px } x {", "red /* x", "url(<x>)"):
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                correcoes.validar(dict(PEDIDO, regras=[{"sufixo": "", "declaracoes": {"padding": valor}}]))

    def test_sufixo_livre_e_recusado(self):
        regras = [{"sufixo": " > div:nth-of-type(2)", "declaracoes": {"gap": "8px"}}]

        with self.assertRaisesRegex(ValueError, "sufixo"):
            correcoes.validar(dict(PEDIDO, regras=regras))

    def test_nome_de_tecnica_que_fecharia_o_comentario_e_recusado(self):
        with self.assertRaises(ValueError):
            correcoes.validar(dict(PEDIDO, tecnica="x */ body{display:none} /*"))

    def test_cor_relativa_e_sombra_com_barra_sao_aceitas(self):
        regras = [{"sufixo": "", "declaracoes": {
            "background-color": "color-mix(in srgb, currentColor 7%, transparent)",
            "box-shadow": "0 6px 18px rgb(0 0 0 / .12)"}}]

        self.assertEqual(len(correcoes.validar(dict(PEDIDO, regras=regras))["regras"]), 1)


class Bloco(unittest.TestCase):
    def test_bloco_so_tem_seletor_de_carimbo(self):
        html = correcoes.reescrever_bloco(PAGINA, [correcao()])

        css = html[html.index("<style data-hz-correcoes>"):html.index("</style>", html.index("data-hz-correcoes"))]
        seletores = [linha.split(" {")[0] for linha in css.splitlines() if "{" in linha]
        self.assertEqual(seletores, ['[data-hz="h7"]', '[data-hz="h7"] > *'])
        self.assertIn("padding: 24px min(32px, 8vw) !important;", css)
        self.assertIn("/* c7 · Respiro (média) · variação 1 */", css)

    def test_bloco_entra_antes_do_fim_do_body(self):
        html = correcoes.reescrever_bloco(PAGINA, [correcao()])

        self.assertTrue(html.endswith("</style>\n</body></html>"))

    def test_gravar_e_apagar_devolve_o_arquivo_original(self):
        com_bloco = correcoes.reescrever_bloco(PAGINA, [correcao()])

        self.assertEqual(correcoes.reescrever_bloco(com_bloco, []), PAGINA)

    def test_reescrever_troca_o_bloco_em_vez_de_empilhar(self):
        uma = correcoes.reescrever_bloco(PAGINA, [correcao(7)])

        duas = correcoes.reescrever_bloco(uma, [correcao(7), correcao(8, tecnica="Sombra direcional")])

        self.assertEqual(duas.count("<style data-hz-correcoes>"), 1)
        self.assertIn('[data-hz="h8"]', duas)

    def test_correcao_que_perdeu_o_alvo_sai_do_bloco(self):
        html = correcoes.reescrever_bloco(PAGINA, [dict(correcao(), perdida=True)])

        self.assertEqual(html, PAGINA)
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd $S && python3 -m unittest tests.test_correcoes 2>&1 | tail -6`
Esperado: FALHA com `AttributeError: module 'correcoes' has no attribute 'validar'`

- [x] **Step 3: escrever o mínimo que faz passar**

Acrescente a `scripts/correcoes.py`:

```python
PROPRIEDADES = {"padding", "margin", "gap", "border", "border-color", "border-width", "border-style",
                "border-radius", "background-color", "box-shadow", "font-size", "font-weight", "line-height",
                "letter-spacing", "font-variant-numeric"}
SUFIXOS = ("", " > *", " :is(h1, h2, h3, h4, h5, h6, [data-titulo])")
ROTULO_DA_DOSE = {"leve": "leve", "media": "média", "forte": "forte", "ligado": "ligado"}
ABRE, FECHA = "<style data-hz-correcoes>\n", "</style>\n"
_BLOCO = re.compile(re.escape(ABRE) + ".*?" + re.escape(FECHA), re.S)
_VALOR = re.compile(r"[A-Za-z0-9 .,%()#+\-/]{1,120}")      # sem { } < > ; nem *
_NOME = re.compile(r"[\w ()\-]{1,60}")
_TAG = re.compile(r"[a-z][a-z0-9]*")


def _inteiro(dados, nome, minimo):
    valor = dados.get(nome)
    if isinstance(valor, bool) or not isinstance(valor, int) or valor < minimo:
        raise ValueError(f"'{nome}' precisa ser inteiro a partir de {minimo}")
    return valor


def validar(dados):
    """A correção pedida pela tela, só com o que é conhecido, ou ValueError com o motivo."""
    if not isinstance(dados, dict):
        raise ValueError("o corpo precisa ser um objeto JSON")
    tecnica, dose, tag = dados.get("tecnica"), dados.get("dose"), dados.get("tag")
    if not isinstance(tecnica, str) or not _NOME.fullmatch(tecnica):
        raise ValueError("'tecnica' inválida")
    if dose not in ROTULO_DA_DOSE:
        raise ValueError("'dose' precisa ser leve, media, forte ou ligado")
    if not isinstance(tag, str) or not _TAG.fullmatch(tag):
        raise ValueError("'tag' inválida")
    classes = dados.get("classes")
    if not isinstance(classes, list) or len(classes) > 30 or not all(isinstance(c, str) and len(c) <= 80 for c in classes):
        raise ValueError("'classes' precisa ser uma lista curta de textos")
    regras = dados.get("regras")
    if not isinstance(regras, list) or not 1 <= len(regras) <= len(SUFIXOS):
        raise ValueError("'regras' precisa ter de 1 a 3 itens")
    limpas = []
    for regra in regras:
        sufixo = regra.get("sufixo") if isinstance(regra, dict) else None
        declaracoes = regra.get("declaracoes") if isinstance(regra, dict) else None
        if sufixo not in SUFIXOS:
            raise ValueError("sufixo fora da lista")
        if not isinstance(declaracoes, dict) or not 1 <= len(declaracoes) <= 8:
            raise ValueError("'declaracoes' precisa ter de 1 a 8 propriedades")
        for propriedade, valor in declaracoes.items():
            if propriedade not in PROPRIEDADES:
                raise ValueError(f"propriedade '{propriedade}' fora da lista")
            if not isinstance(valor, str) or not _VALOR.fullmatch(valor):
                raise ValueError(f"valor de '{propriedade}' inválido")
        limpas.append({"sufixo": sufixo, "declaracoes": dict(declaracoes)})
    return {"variacao": _inteiro(dados, "variacao", 1), "titulo": str(dados.get("titulo") or "")[:200],
            "trecho": str(dados.get("trecho") or "")[:200], "tecnica": tecnica, "dose": dose, "regras": limpas,
            "tela": {"tag": tag, "ordem": _inteiro(dados, "ordem", 0), "total": _inteiro(dados, "total", 0),
                     "classes": classes}}


def _bloco(lista):
    linhas = []
    for c in lista:
        if c.get("perdida"):
            continue
        linhas.append(f"/* c{c['id']} · {c['tecnica']} ({ROTULO_DA_DOSE[c['dose']]}) · variação {c['variacao']} */")
        for regra in c["regras"]:
            declaracoes = " ".join(f"{p}: {v} !important;" for p, v in regra["declaracoes"].items())
            linhas.append(f'[data-hz="{c["alvo"]}"]{regra["sufixo"]} {{ {declaracoes} }}')
    return ABRE + "\n".join(linhas) + "\n" + FECHA if linhas else ""


def reescrever_bloco(html, lista):
    """O index.html com o bloco refeito a partir da lista (sem bloco, se a lista não tiver regra viva)."""
    sem = _BLOCO.sub("", html, count=1)
    corte = sem.rfind("</body>")
    if corte < 0:
        return sem + _bloco(lista)
    return sem[:corte] + _bloco(lista) + sem[corte:]
```

- [x] **Step 4: rodar e confirmar que passam**

Rode: `cd $S && python3 -m unittest tests.test_correcoes 2>&1 | tail -4`
Esperado: 22 testes, OK

---

### Task 4: Rotas de correção no servidor

**Arquivos:**
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/scripts/serve.py:15-27` (import), `:113-130` (ajudantes do handler), `:155-185` (rotas)
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_serve_correcoes.py`

**Depende de:** Task 3

**Contrato que esta task publica:** `GET /__correcoes` → lista; `POST /__correcoes` (corpo = o `PEDIDO` da Task 3) →
a correção gravada, com `id` e `alvo`; `POST /__correcoes/apagar` `{id}` → `{"ok": true}`. Respostas de recusa: 400
(regra inválida) e 409 (carimbo recusado ou lote em andamento com agente ouvindo), sempre `{"erro": "…"}`.

- [x] **Step 1: escrever os testes que falham**

```python
"""As correções que a tela grava sozinha: carimbo no elemento e bloco de estilo no index.html."""
import json
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import serve  # noqa: E402

PAGINA = """<html><body>
<section class="variation is-active" data-title="V1">
  <div class="card"><p>um</p></div>
  <div class="card destaque"><p>dois</p></div>
</section>
</body></html>"""
PEDIDO = {"variacao": 1, "titulo": "V1", "trecho": "dois", "tecnica": "Respiro", "dose": "media",
          "tag": "div", "ordem": 2, "total": 2, "classes": ["card", "destaque"],
          "regras": [{"sufixo": "", "declaracoes": {"padding": "24px", "gap": "16px"}}]}
COMENTARIO = {"variacao": 1, "titulo": "V1", "seletor": "div.card", "texto": "maior"}


class Base(unittest.TestCase):
    def setUp(self):
        self.pasta = Path(tempfile.mkdtemp())
        self.indice = self.pasta / "index.html"
        self.indice.write_text(PAGINA, encoding="utf-8")
        self.servidor = serve.ThreadingServer(("127.0.0.1", 0), serve.make_handler(self.pasta))
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.servidor.server_address[1]}"

    def tearDown(self):
        self.servidor.shutdown()
        self.servidor.server_close()

    def enviar(self, caminho, dados):
        pedido = urllib.request.Request(self.base + caminho, data=json.dumps(dados).encode("utf-8"),
                                        method="POST", headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(pedido, timeout=5) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as erro:
            return erro.code, json.loads(erro.read() or b"{}")

    def ler(self, caminho):
        with urllib.request.urlopen(self.base + caminho, timeout=5) as r:
            return json.loads(r.read())

    def html(self):
        return self.indice.read_text(encoding="utf-8")


class Gravar(Base):
    def test_correcao_carimba_o_elemento_e_escreve_a_regra_no_mockup(self):
        status, gravada = self.enviar("/__correcoes", PEDIDO)

        self.assertEqual(status, 200)
        self.assertIn(f'<div data-hz="{gravada["alvo"]}" class="card destaque">', self.html())
        self.assertIn(f'[data-hz="{gravada["alvo"]}"] {{ padding: 24px !important; gap: 16px !important; }}', self.html())
        self.assertEqual([c["tecnica"] for c in self.ler("/__correcoes")], ["Respiro"])

    def test_propriedade_fora_da_lista_e_recusada(self):
        regras = [{"sufixo": "", "declaracoes": {"position": "fixed"}}]

        status, corpo = self.enviar("/__correcoes", dict(PEDIDO, regras=regras))

        self.assertEqual(status, 400)
        self.assertIn("position", corpo["erro"])
        self.assertEqual(self.html(), PAGINA)

    def test_elemento_que_nao_bate_com_o_arquivo_e_recusado_sem_gravar(self):
        status, _ = self.enviar("/__correcoes", dict(PEDIDO, total=5))

        self.assertEqual(status, 409)
        self.assertEqual(self.html(), PAGINA)
        self.assertEqual(self.ler("/__correcoes"), [])

    def test_apagar_tira_a_regra_e_deixa_so_o_carimbo(self):
        _, gravada = self.enviar("/__correcoes", PEDIDO)

        self.enviar("/__correcoes/apagar", {"id": gravada["id"]})

        self.assertEqual(self.html().replace(f' data-hz="{gravada["alvo"]}"', ""), PAGINA)
        self.assertEqual(self.ler("/__correcoes"), [])

    def test_mesma_tecnica_no_mesmo_elemento_troca_a_dose_em_vez_de_somar(self):
        self.enviar("/__correcoes", PEDIDO)

        self.enviar("/__correcoes", dict(PEDIDO, dose="forte"))

        self.assertEqual([c["dose"] for c in self.ler("/__correcoes")], ["forte"])
        self.assertEqual(self.html().count("/* c"), 1)

    def test_duas_tecnicas_no_mesmo_elemento_dividem_o_carimbo(self):
        _, uma = self.enviar("/__correcoes", PEDIDO)

        _, outra = self.enviar("/__correcoes", dict(PEDIDO, tecnica="Sombra direcional", regras=[
            {"sufixo": "", "declaracoes": {"box-shadow": "0 6px 18px rgb(0 0 0 / .12)"}}]))

        self.assertEqual(uma["alvo"], outra["alvo"])
        self.assertEqual(self.html().count(' data-hz="'), 1)        # o atributo; o seletor é [data-hz=


class ComLote(Base):
    def ouvir(self):
        resultado = {}

        def esperar():
            with urllib.request.urlopen(f"{self.base}/__esperar?prazo=5", timeout=10) as r:
                resultado["lote"] = json.loads(r.read())
        fio = threading.Thread(target=esperar)
        fio.start()
        for _ in range(100):
            if self.ler("/__ouvindo")["ouvindo"]:
                return fio, resultado
            time.sleep(0.05)
        self.fail("o esperar não abriu")

    def test_com_agente_aplicando_o_lote_a_tela_espera(self):
        self.enviar("/__comentarios", COMENTARIO)
        fio, _ = self.ouvir()
        self.enviar("/__aplicar", {})
        fio.join(5)

        status, corpo = self.enviar("/__correcoes", PEDIDO)

        self.assertEqual(status, 409)
        self.assertIn("aplicando", corpo["erro"])

    def test_lote_enviado_sem_ninguem_ouvindo_nao_trava_a_tela(self):
        self.enviar("/__comentarios", COMENTARIO)
        self.enviar("/__aplicar", {})

        status, _ = self.enviar("/__correcoes", PEDIDO)

        self.assertEqual(status, 200)


if __name__ == "__main__":
    unittest.main()
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd $S && python3 -m unittest tests.test_serve_correcoes 2>&1 | tail -6`
Esperado: FALHA; os POST respondem 404 (`rota desconhecida`) e o GET, 404.

- [x] **Step 3: importar o módulo e criar os ajudantes**

Em `scripts/serve.py`, depois da linha `from urllib.parse import parse_qs, urlsplit`:

```python
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import correcoes  # noqa: E402
```

Dentro de `make_handler`, logo depois da função `gravar_json`:

```python
    indice = Path(root) / "index.html"

    def ler_indice():
        with open(indice, encoding="utf-8", newline="") as f:      # newline="": CRLF fica como está
            return f.read()

    def gravar_indice(html):
        feedback.mkdir(exist_ok=True)
        temporario = feedback / "index.tmp"
        with open(temporario, "w", encoding="utf-8", newline="") as f:
            f.write(html)
        temporario.replace(indice)

    def lote_com_agente():
        return espera["entregue"] and any(c.get("estado") == "enviado" for c in ler_json("comentarios.json", []))
```

- [x] **Step 4: criar as rotas**

Em `do_GET`, antes do bloco de `/__comentarios`:

```python
            if self.path.split("?")[0] == "/__correcoes":
                self._json(200, ler_json("correcoes.json", []))
                return
```

Em `do_POST`, acrescente ao dicionário `rotas`:

```python
                     "/__correcoes": self._corrigir, "/__correcoes/apagar": self._apagar_correcao,
```

E os dois métodos, depois de `_apagar`:

```python
        def _corrigir(self, dados):
            try:
                nova = correcoes.validar(dados)
            except ValueError as erro:
                raise Recusa(400, str(erro))
            tela = nova.pop("tela")
            with cond:
                if lote_com_agente():
                    raise Recusa(409, "o agente está aplicando um lote; tente em seguida")
                estado = ler_json("estado.json", {"proximo_id": 1})
                numero = estado["proximo_id"]
                try:
                    html, carimbo = correcoes.carimbar(ler_indice(), nova["variacao"], tela["tag"], tela["ordem"],
                                                       tela["total"], tela["classes"], f"h{numero}")
                except (correcoes.Conflito, OSError) as erro:
                    raise Recusa(409, str(erro))
                nova = {"id": numero, **nova, "alvo": carimbo, "perdida": False,
                        "criado": datetime.now(timezone.utc).isoformat(timespec="seconds")}
                lista = [c for c in ler_json("correcoes.json", [])
                         if (c["alvo"], c["tecnica"]) != (carimbo, nova["tecnica"])] + [nova]
                gravar_json("correcoes.json", lista)
                gravar_json("estado.json", {"proximo_id": numero + 1})
                gravar_indice(correcoes.reescrever_bloco(html, lista))
            return nova

        def _apagar_correcao(self, dados):
            alvo = id_de(dados)
            with cond:
                if lote_com_agente():
                    raise Recusa(409, "o agente está aplicando um lote; tente em seguida")
                lista = [c for c in ler_json("correcoes.json", []) if c.get("id") != alvo]
                gravar_json("correcoes.json", lista)
                gravar_indice(correcoes.reescrever_bloco(ler_indice(), lista))
            return {"ok": True}
```

- [x] **Step 5: rodar e confirmar que passam**

Rode: `cd $S && python3 -m unittest tests.test_serve_correcoes tests.test_serve_feedback 2>&1 | tail -4`
Esperado: OK

---

### Task 5: Reconciliar e guardar a versão escolhida

**Arquivos:**
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/scripts/serve.py` (ajudante `reconciliar`, rotas `/__partes`, `_feito`, `_desfazer`, `do_GET`)
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_serve_correcoes.py`

**Depende de:** Task 4

**Contrato que esta task publica:** `GET /__correcoes` reconcilia antes de responder, e cada item traz
`perdida: bool`; `GET /__partes` → `{"p7": 2}`; `POST /__partes` `{parte: "p7", versao: 2}` → o mapa atualizado.

- [x] **Step 1: escrever os testes que falham**

Acrescente a `tests/test_serve_correcoes.py`, antes do `if __name__`:

```python
class Reconciliar(Base):
    def test_carimbo_apagado_pelo_agente_vira_perdeu_o_alvo_e_a_regra_sai(self):
        _, gravada = self.enviar("/__correcoes", PEDIDO)
        self.indice.write_text(self.html().replace(f' data-hz="{gravada["alvo"]}"', ""), encoding="utf-8")

        lista = self.ler("/__correcoes")

        self.assertEqual([c["perdida"] for c in lista], [True])
        self.assertEqual(self.html(), PAGINA)

    def test_consulta_sem_mudanca_nao_regrava_o_mockup(self):
        self.enviar("/__correcoes", PEDIDO)
        antes = self.indice.stat().st_mtime_ns

        self.ler("/__correcoes")

        self.assertEqual(self.indice.stat().st_mtime_ns, antes)

    def test_desfazer_o_lote_nao_deixa_regra_sem_alvo(self):
        self.enviar("/__comentarios", COMENTARIO)
        self.enviar("/__aplicar", {})                       # guarda o antes.html, ainda sem correção
        with urllib.request.urlopen(f"{self.base}/__esperar?prazo=1", timeout=5) as r:
            lote = json.loads(r.read())
        self.enviar("/__comentarios/feito", {"id": lote[0]["id"]})
        self.enviar("/__correcoes", PEDIDO)

        self.enviar("/__desfazer", {})

        self.assertEqual(self.html(), PAGINA)
        self.assertEqual([c["perdida"] for c in self.ler("/__correcoes")], [True])

    def test_feito_reconcilia_o_que_o_agente_mexeu(self):
        _, gravada = self.enviar("/__correcoes", PEDIDO)
        self.enviar("/__comentarios", COMENTARIO)
        self.enviar("/__aplicar", {})
        with urllib.request.urlopen(f"{self.base}/__esperar?prazo=1", timeout=5) as r:
            lote = json.loads(r.read())
        self.indice.write_text(PAGINA, encoding="utf-8")      # o agente reescreveu tudo e perdeu o carimbo

        self.enviar("/__comentarios/feito", {"id": lote[0]["id"]})

        gravado = json.loads((self.pasta / ".mockup" / "correcoes.json").read_text(encoding="utf-8"))
        self.assertEqual([c["perdida"] for c in gravado], [True])


class Partes(Base):
    COM_VERSOES = PAGINA.replace('<div class="card"><p>um</p></div>',
                                 '<div class="card" data-parte="p7" data-versao="1"><p>um</p></div>'
                                 '<div class="card" data-parte="p7" data-versao="2" hidden><p>novo</p></div>')

    def test_versao_escolhida_fica_gravada(self):
        self.indice.write_text(self.COM_VERSOES, encoding="utf-8")

        status, mapa = self.enviar("/__partes", {"parte": "p7", "versao": 2})

        self.assertEqual((status, mapa, self.ler("/__partes")), (200, {"p7": 2}, {"p7": 2}))

    def test_parte_ou_versao_invalida_e_recusada(self):
        for corpo in ({"parte": "../x", "versao": 2}, {"parte": "p7", "versao": 9}, {"parte": "p7"}):
            with self.subTest(corpo=corpo):
                self.assertEqual(self.enviar("/__partes", corpo)[0], 400)

    def test_escolha_de_parte_que_sumiu_do_mockup_e_esquecida(self):
        self.indice.write_text(self.COM_VERSOES, encoding="utf-8")
        self.enviar("/__partes", {"parte": "p7", "versao": 2})
        self.indice.write_text(PAGINA, encoding="utf-8")

        self.ler("/__correcoes")

        self.assertEqual(self.ler("/__partes"), {})
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd $S && python3 -m unittest tests.test_serve_correcoes.Reconciliar tests.test_serve_correcoes.Partes 2>&1 | tail -8`
Esperado: FALHA; `perdida` continua `False` e `/__partes` responde 404.

- [x] **Step 3: escrever o `reconciliar` e ligá-lo**

Dentro de `make_handler`, depois de `lote_com_agente`:

```python
    def reconciliar():
        """Chamado com a trava. Marca a correção cujo carimbo sumiu, refaz o bloco e esquece a escolha de
        parte que não existe mais. Só grava o que mudou, para não disparar live-reload à toa."""
        lista = ler_json("correcoes.json", [])
        try:
            html = ler_indice()
        except OSError:
            return lista
        presentes = correcoes.carimbos(html)
        marcadas = [dict(c, perdida=c["alvo"] not in presentes) for c in lista]
        if marcadas != lista:
            gravar_json("correcoes.json", marcadas)
        novo = correcoes.reescrever_bloco(html, marcadas)
        if novo != html:
            gravar_indice(novo)
        partes = ler_json("partes.json", {})
        vivas = {p: v for p, v in partes.items() if f'data-parte="{p}"' in html}
        if vivas != partes:
            gravar_json("partes.json", vivas)
        return marcadas
```

Em `do_GET`, troque o corpo do bloco de `/__correcoes` da Task 4 e acrescente o de `/__partes`:

```python
            if self.path.split("?")[0] == "/__correcoes":
                with _trava_arquivo:
                    lista = reconciliar()
                self._json(200, lista)
                return
            if self.path.split("?")[0] == "/__partes":
                self._json(200, ler_json("partes.json", {}))
                return
```

Em `_feito`, logo depois de `gravar_json("comentarios.json", lista)`, e em `_desfazer`, logo depois de
`antes.replace(Path(root) / "index.html")`, acrescente a mesma linha (as duas já estão dentro de `with cond`):

```python
                reconciliar()
```

Em `do_POST`, acrescente `"/__partes": self._escolher_parte,` ao dicionário `rotas`, e o método depois de
`_apagar_correcao`:

```python
        def _escolher_parte(self, dados):
            parte = dados.get("parte") if isinstance(dados, dict) else None
            versao = dados.get("versao") if isinstance(dados, dict) else None
            if not isinstance(parte, str) or not re.fullmatch(r"p\d{1,9}", parte):
                raise Recusa(400, "'parte' inválida")
            if isinstance(versao, bool) or not isinstance(versao, int) or not 1 <= versao <= 6:
                raise Recusa(400, "'versao' precisa ser de 1 a 6")
            with _trava_arquivo:
                partes = {**ler_json("partes.json", {}), parte: versao}
                gravar_json("partes.json", partes)
            return partes
```

Acrescente `import re` à lista de imports do topo de `scripts/serve.py`.

- [x] **Step 4: rodar e confirmar que passam**

Rode: `cd $S && python3 -m unittest tests.test_serve_correcoes tests.test_serve_feedback 2>&1 | tail -4`
Esperado: OK

---

### Task 6: O detector ignora o bloco de correções

**Arquivos:**
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/scripts/detectar.py:127-140` (`_blocos_de_estilo`)
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_detectar.py`

**Depende de:** nada

- [x] **Step 1: escrever o teste que falha**

Em `tests/test_detectar.py`, na mesma classe de `test_mockup_limpo_nao_acusa_nada`:

```python
    def test_bloco_de_correcoes_da_tela_nao_vira_achado(self):
        limpo = mockup('<div class="mock"><p>texto</p></div>')
        sombra = "[data-hz=\"h1\"] { box-shadow: 0 14px 36px rgb(0 0 0 / .18) !important; }\n"
        como_design = limpo.replace("</body>", "<style>\n" + sombra + "</style>\n</body>")
        como_correcao = limpo.replace("</body>", "<style data-hz-correcoes>\n" + sombra + "</style>\n</body>")

        linhas = lambda html: [bloco[0] for bloco in detectar._blocos_de_estilo(html)]

        self.assertEqual(len(linhas(como_design)), len(linhas(limpo)) + 1)
        self.assertEqual(linhas(como_correcao), linhas(limpo))
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd $S && python3 -m unittest tests.test_detectar -k bloco_de_correcoes -v 2>&1 | tail -5`
Esperado: FALHA na segunda asserção (o bloco de correções entra na lista).

- [x] **Step 3: pular o bloco**

Em `_blocos_de_estilo`, como primeira linha do `for casado in _ESTILO.finditer(html):`:

```python
        if "data-hz-correcoes" in casado.group(1):
            continue      # saída do motor de doses da tela, não escolha do desenho
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd $S && python3 -m unittest tests.test_detectar 2>&1 | tail -4`
Esperado: OK

---

### Task 7: A janela no lugar do balão, com o bloco Redesenhar

**Arquivos:**
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/assets/harness.html` (CSS perto de `:226-236` e `:379`; rótulo em `:432-433`; marcação do balão em `:530-537`; JS do clique e do `salvarComentario` em `:1100-1150`)
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_harness_tela.py`

**Depende de:** Task 2

**Contrato que esta task publica:** no JS da tela, `salvarComentario(acao = 'texto', extras = {})` (os `extras`
entram no corpo do pedido); `let versoes` (1, 3 ou 5; começa em 3); os contêineres `#hz-j-redesenhar`,
`#hz-j-corrigir`, `#hz-j-menu` e `#hz-j-cartao`. Os ids `hz-balao`, `hz-balao-alvo`, `hz-balao-texto`,
`hz-balao-salvar`, `hz-balao-cancelar` e `hz-balao-remover` continuam; `hz-balao-refazer` deixa de existir.

- [x] **Step 1: escrever os testes que falham**

Em `tests/test_harness_tela.py`, na classe `Conversa`, **troque** o teste
`test_refazer_no_balao_vira_pedido_na_fila` por estes dois:

```python
    def test_janela_abre_no_clique_com_o_bloco_redesenhar(self):
        r = self.sondar(pagina(secao(1, '<p class="alvo">card</p>', ativa=True)), """
            setComentando(true);
            variations[0].querySelector('.alvo').click();
            return {aberta: !$('hz-balao').hidden,
                    redesenhar: [...$('hz-j-redesenhar').children].map(b => b.textContent),
                    versoes: $('hz-j-versoes').querySelector('.is-active').textContent,
                    rotulo: $('hz-comentar').textContent.trim(),
                    refazer: !!$('hz-balao-refazer')};""")

        self.assertEqual(r, {"aberta": True, "refazer": False, "versoes": "3", "rotulo": "Editar",
                             "redesenhar": ["Mudar a disposição", "Mudar o visual", "Mudar os dois"]})

    def test_redesenhar_vira_pedido_na_fila_com_modo_e_quantidade(self):
        r = self.sondar(pagina(secao(1, '<p class="alvo">card</p>', ativa=True)), """
            setComentando(true);
            variations[0].querySelector('.alvo').click();
            [...$('hz-j-versoes').children].find(b => b.textContent === '5').click();
            $('hz-j-redesenhar').children[1].click();
            await new Promise(ok => setTimeout(ok, 300));
            return {lista: $('hz-com-lista').textContent, fechou: $('hz-balao').hidden};""")

        gravado = json.loads((self.pasta / ".mockup" / "comentarios.json").read_text(encoding="utf-8"))
        self.assertEqual((gravado[0]["acao"], gravado[0]["modo"], gravado[0]["versoes"], gravado[0]["seletor"]),
                         ("redesenhar", "visual", 5, "p.alvo"))
        self.assertIn("Mudar o visual · 5 versões", r["lista"])
        self.assertTrue(r["fechou"])
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd $S && python3 -m unittest tests.test_harness_tela -k janela_abre -k redesenhar_vira -v 2>&1 | tail -8`
Esperado: FALHA com `{"erro": "TypeError: Cannot read properties of null…"}` (`hz-j-redesenhar` não existe).

- [x] **Step 3: CSS da janela e a regra das versões escondidas**

Logo depois da linha `.hz-balao div { display: flex; justify-content: flex-end; gap: 0.4rem; }`:

```css
  .hz-balao { width: 320px; max-height: 84vh; overflow: auto; }
  .hz-balao .hz-j-topo { justify-content: space-between; align-items: baseline; }
  .hz-balao .hz-j-menu, .hz-balao .hz-j-cartao { display: grid; gap: 0.5rem; }
  .hz-balao .hz-j-menu[hidden], .hz-balao .hz-j-cartao[hidden] { display: none; }
  .hz-balao .hz-j-lista { display: grid; gap: 2px; }
  .hz-balao b { font-size: 11px; letter-spacing: .06em; text-transform: uppercase; color: var(--hz-muted); }
  .hz-j-item { display: flex; justify-content: space-between; gap: 0.5rem; width: 100%; padding: 0.4rem 0.5rem; border: 0;
               border-radius: 6px; background: none; font: inherit; color: var(--hz-ink); text-align: left; cursor: pointer; }
  .hz-j-item:hover { background: var(--hz-hover); }
  .hz-j-item small { color: var(--hz-muted); font-weight: 600; }
  .hz-balao .hz-j-linha { justify-content: space-between; align-items: center; color: var(--hz-soft); }
  .hz-balao .hz-j-cartao b { font-size: 15px; letter-spacing: 0; text-transform: none; color: var(--hz-ink); }
  .hz-balao .hz-j-cartao p { color: var(--hz-soft); }
```

E logo depois da regra `section.variation :is([data-tela], [data-gaveta], [data-modal])[hidden] { display: none !important; }`:

```css
  /* versões de uma parte: só a escolhida aparece, mesmo que o mockup dê display à classe */
  section.variation [data-parte][hidden] { display: none !important; }
```

- [x] **Step 4: rótulo Editar e a marcação da janela**

Troque o botão `hz-comentar` (o atalho K e o id continuam):

```html
      <button class="hz-btn" id="hz-comentar" title="Editar: clique numa parte para redesenhar, corrigir ou pedir um ajuste · K" aria-pressed="false">
        <svg class="hz-ico"><use href="#hz-i-comentar"/></svg><span class="hz-label-longa">Editar</span></button>
```

Troque o `<div class="hz-balao" id="hz-balao" …>…</div>` inteiro por:

```html
<div class="hz-balao" id="hz-balao" hidden role="dialog" aria-label="Editar esta parte">
  <div class="hz-j-topo"><small id="hz-balao-alvo"></small></div>
  <div class="hz-j-menu" id="hz-j-menu">
    <b>Redesenhar</b>
    <div class="hz-j-lista" id="hz-j-redesenhar"></div>
    <div class="hz-j-linha"><span>Versões</span><span class="hz-seg" id="hz-j-versoes"></span></div>
    <b>Corrigir</b>
    <div class="hz-j-lista" id="hz-j-corrigir"></div>
    <textarea id="hz-balao-texto" placeholder="Ou escreva o que ajustar aqui"></textarea>
    <div><button class="hz-btn" id="hz-balao-remover" type="button">Remover</button>
         <button class="hz-btn" id="hz-balao-cancelar" type="button">Cancelar</button>
         <button class="hz-btn is-on" id="hz-balao-salvar" type="button">Salvar</button></div>
  </div>
  <div class="hz-j-cartao" id="hz-j-cartao" hidden></div>
</div>
```

No parágrafo `hz-com-vazio`, troque `Ligue <b>Comentar</b> (tecla K) e clique num elemento.` por
`Ligue <b>Editar</b> (tecla K) e clique numa parte.`

- [x] **Step 5: o JS do bloco Redesenhar**

Troque `const ACAO = { refazer: 'Refazer esta parte', remover: 'Remover esta parte' };` por:

```js
  const ACAO = { refazer: 'Refazer esta parte', remover: 'Remover esta parte' };
  const REDESENHAR = [['disposicao', 'Mudar a disposição'], ['visual', 'Mudar o visual'], ['tudo', 'Mudar os dois']];
  let versoes = 3;
  function rotuloDoPedido(c) {
    if (c.acao === 'redesenhar') {
      const modo = (REDESENHAR.find(m => m[0] === c.modo) || [, 'Redesenhar'])[1];
      return modo + ' · ' + c.versoes + (c.versoes > 1 ? ' versões' : ' versão');
    }
    if (c.acao === 'corrigir') return 'Corrigir: ' + c.tecnica;
    return c.texto || ACAO[c.acao] || '';
  }
  function itemDaJanela(texto, selo, aoClicar) {
    const b = el('button', 'hz-j-item');
    b.type = 'button';
    b.append(el('span', '', texto));
    if (selo) b.append(el('small', '', selo));
    b.addEventListener('click', aoClicar);
    return b;
  }
  REDESENHAR.forEach(([modo, texto]) =>
    $('hz-j-redesenhar').appendChild(itemDaJanela(texto, '', () => salvarComentario('redesenhar', { modo, versoes }))));
  [1, 3, 5].forEach(n => {
    const b = el('button', 'hz-btn', String(n));
    b.type = 'button';
    b.classList.toggle('is-active', n === versoes);
    b.addEventListener('click', () => {
      versoes = n;
      $('hz-j-versoes').querySelectorAll('button').forEach(x => x.classList.toggle('is-active', x === b));
    });
    $('hz-j-versoes').appendChild(b);
  });
```

Em `salvarComentario`, troque a assinatura e o corpo do pedido:

```js
  async function salvarComentario(acao = 'texto', extras = {}) {
    const texto = acao === 'texto' ? balaoTexto.value.trim() : '';
    if ((acao === 'texto' && !texto) || !alvoBalao) return;
    const section = alvoBalao.closest('.variation');
    const i = variations.indexOf(section);
    try {
      await api('/__comentarios', {
        acao, variacao: i + 1, titulo: section.dataset.title || 'Variação ' + (i + 1),
        seletor: seletorDe(alvoBalao, section),
        trecho: (alvoBalao.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 200),
        texto, vw: stage.dataset.vw, theme: frame.dataset.theme, ...extras });
      fecharBalao(); marcarAlvo(null);
      carregarComentarios();
    } catch (e) {
      $('hz-balao-alvo').textContent = 'Não gravou: ' + e.message;
    }
  }
```

Apague a linha `$('hz-balao-refazer').addEventListener('click', () => salvarComentario('refazer'));`.

Em `desenharComentarios`, troque `li.append(el('span', 'hz-li-texto', c.texto || ACAO[c.acao] || ''));` por
`li.append(el('span', 'hz-li-texto', rotuloDoPedido(c)));` e, em `posicionarPinos`, troque
`pino.title = c.texto || ACAO[c.acao] || '';` por `pino.title = rotuloDoPedido(c);`.

- [x] **Step 6: rodar e confirmar que passam**

Rode: `cd $S && python3 -m unittest tests.test_harness_tela.Conversa 2>&1 | tail -4`
Esperado: OK

---

### Task 8: As 11 técnicas e o cartão

**Arquivos:**
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/assets/harness.html` (JS, logo depois do bloco da Task 7)
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_harness_tela.py`

**Depende de:** Task 7

**Contrato que esta task publica:** `const TECNICAS` (lista de `{id, incomodo, nome, termo, oque, porque, tela?,
doses?, passos?}`); `abrirCartao(tecnica)`; `fecharCartao()`; a variável `cartaoAberto` (a técnica em exibição ou
`null`). Técnica com `tela: true` é resolvida pela tela (Tasks 9 e 10); as outras levam `passos` e viram pedido.

- [x] **Step 1: escrever os testes que falham**

Na classe `Conversa`:

```python
    def test_corrigir_lista_os_11_incomodos_e_diz_quem_resolve(self):
        r = self.sondar(pagina(secao(1, '<p class="alvo">card</p>', ativa=True)), """
            const itens = [...$('hz-j-corrigir').children];
            return {total: itens.length, primeiro: itens[0].textContent,
                    naHora: itens.filter(b => b.textContent.endsWith('na hora')).length,
                    agente: itens.filter(b => b.textContent.endsWith('agente')).length};""")

        self.assertEqual(r, {"total": 11, "primeiro": "Tá apertado, coladona hora", "naHora": 5, "agente": 6})

    def test_incomodo_do_agente_mostra_a_tecnica_e_vira_pedido_com_os_passos(self):
        r = self.sondar(pagina(secao(1, '<div class="alvo"><h2>Vendas</h2><p>12</p></div>', ativa=True)), """
            setComentando(true);
            variations[0].querySelector('.alvo').click();
            [...$('hz-j-corrigir').children].find(b => b.textContent.startsWith('Tudo com o mesmo peso')).click();
            const cartao = $('hz-j-cartao').textContent;
            $('hz-j-usar').click();
            await new Promise(ok => setTimeout(ok, 300));
            return {cartao, botao: 'Pedir ao agente', lista: $('hz-com-lista').textContent};""")

        gravado = json.loads((self.pasta / ".mockup" / "comentarios.json").read_text(encoding="utf-8"))
        self.assertIn("Hierarquia visual (visual hierarchy)", r["cartao"])
        self.assertIn("Pedir ao agente", r["cartao"])
        self.assertEqual((gravado[0]["acao"], gravado[0]["tecnica"]), ("corrigir", "Hierarquia visual"))
        self.assertIn("1. Escolha o elemento mais importante", gravado[0]["passos"])
        self.assertIn("Corrigir: Hierarquia visual", r["lista"])
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd $S && python3 -m unittest tests.test_harness_tela -k corrigir_lista -k incomodo_do_agente -v 2>&1 | tail -8`
Esperado: FALHA; `total` é 0 e o segundo teste devolve `{"erro": "TypeError…"}`.

- [x] **Step 3: a tabela das técnicas e o cartão**

Logo depois do bloco de JS da Task 7 (depois do `[1, 3, 5].forEach(...)`):

```js
  // A fonte única das técnicas: o que a janela mostra e o que vai no pedido ao agente.
  const TECNICAS = [
    { id: 'respiro', incomodo: 'Tá apertado, colado', nome: 'Respiro', termo: 'whitespace', tela: true,
      oque: 'Mais espaço em volta e entre os itens.',
      porque: 'O olho separa os grupos sozinho e a tela parece mais cara.' },
    { id: 'tom', incomodo: 'Cheio de borda', nome: 'Elevação por tom', termo: 'tonal elevation', tela: true,
      oque: 'Troca o contorno por um fundo um pouco diferente do resto.',
      porque: 'Some o efeito de caixinha dentro de caixinha, típico de tela feita por IA.' },
    { id: 'sombra', incomodo: 'Tá chapado', nome: 'Sombra direcional', termo: 'directional shadow', tela: true,
      oque: 'Uma sombra suave embaixo, como se a luz viesse de cima.',
      porque: 'A parte sai do fundo e mostra que é mais importante ou clicável.' },
    { id: 'tipo', incomodo: 'Letras sem personalidade', nome: 'Contraste tipográfico', termo: 'type contrast', tela: true,
      oque: 'Títulos mais pesados e mais juntos, bem diferentes do texto.',
      porque: 'Dá para ler a tela só pelos títulos.' },
    { id: 'tabular', incomodo: 'Números bagunçados', nome: 'Números tabulares', termo: 'tabular figures', tela: true,
      doses: ['ligado'],
      oque: 'Todos os algarismos com a mesma largura.',
      porque: 'Os números ficam alinhados em coluna e param de dançar quando mudam.' },
    { id: 'grid', incomodo: 'Tá desalinhado', nome: 'Grid de 8px e proximidade', termo: '8pt grid',
      oque: 'Medidas em múltiplos de 8 e itens do mesmo assunto mais perto entre si.',
      porque: 'A tela fica alinhada sem precisar de linha nenhuma.',
      passos: '1. Troque espaços e tamanhos desta parte por múltiplos de 8 px. 2. Alinhe as bordas esquerdas dos itens na mesma linha vertical. 3. Deixe itens do mesmo assunto a 8 px e grupos diferentes a 24 px.' },
    { id: 'destilar', incomodo: 'Tá carregado demais', nome: 'Destilar', termo: 'distill',
      oque: 'Tira o que repete ou não ajuda a decidir.',
      porque: 'Sobra menos coisa disputando a atenção.',
      passos: '1. Liste o que aparece nesta parte. 2. Remova rótulo que repete o título, ícone decorativo e texto de apoio óbvio. 3. Junte informações parecidas numa linha só. 4. Não remova nenhuma ação nem dado que só existe aqui.' },
    { id: 'hierarquia', incomodo: 'Tudo com o mesmo peso', nome: 'Hierarquia visual', termo: 'visual hierarchy',
      oque: 'Um elemento comanda e o resto recua.',
      porque: 'O olho sabe por onde começar.',
      passos: '1. Escolha o elemento mais importante desta parte. 2. Aumente o tamanho ou o peso só dele. 3. Diminua o contraste do que é secundário, com cor mais apagada e peso normal. 4. Deixe no máximo 3 níveis de destaque.' },
    { id: 'cor', incomodo: 'Tá sem cor, sem graça', nome: 'Regra 60-30-10', termo: '60-30-10 rule',
      oque: 'Uma cor de fundo domina, uma segunda apoia e uma de destaque aparece pouco.',
      porque: 'A cor passa a apontar o que importa.',
      passos: '1. Use a cor de superfície dos tokens em cerca de 60% desta parte. 2. Use uma cor secundária dos tokens em cerca de 30%. 3. Use a cor de acento dos tokens só no que é ação ou número principal, perto de 10%. 4. Não invente cor fora dos tokens.' },
    { id: 'assinatura', incomodo: 'Falta um destaque', nome: 'Elemento-assinatura', termo: 'signature element',
      oque: 'Um detalhe marcante que só esta tela tem.',
      porque: 'A tela deixa de parecer modelo pronto.',
      passos: '1. Escolha UM ponto desta parte para o destaque: um número bem grande, uma faixa de cor ou uma barra de progresso. 2. Desenhe esse ponto com os tokens do projeto. 3. Não acrescente mais de um destaque.' },
    { id: 'movimento', incomodo: 'Tá parado, sem vida', nome: 'Movimento deliberado', termo: 'purposeful motion',
      oque: 'Transições curtas quando algo aparece ou responde ao clique.',
      porque: 'A tela parece viva e mostra o que mudou.',
      passos: '1. Dê transição de 150 a 200 ms ao hover e ao foco dos itens clicáveis desta parte. 2. Faça a parte entrar com opacidade e 8 px de deslocamento, em até 300 ms. 3. Envolva tudo em @media (prefers-reduced-motion: no-preference).' },
  ];
  let cartaoAberto = null;
  TECNICAS.forEach(t =>
    $('hz-j-corrigir').appendChild(itemDaJanela(t.incomodo, t.tela ? 'na hora' : 'agente', () => abrirCartao(t))));

  function abrirCartao(t) {
    cartaoAberto = t;
    const cartao = $('hz-j-cartao');
    cartao.replaceChildren(el('b', '', t.nome + ' (' + t.termo + ')'), el('p', '', t.oque), el('p', '', t.porque));
    const pe = el('div');
    const voltar = el('button', 'hz-btn', 'Voltar');
    voltar.type = 'button';
    voltar.addEventListener('click', fecharCartao);
    const usar = el('button', 'hz-btn is-on', t.tela ? 'Usar esta' : 'Pedir ao agente');
    usar.type = 'button';
    usar.id = 'hz-j-usar';
    usar.addEventListener('click', () => salvarComentario('corrigir', { tecnica: t.nome, passos: t.passos }));
    pe.append(voltar, usar);
    cartao.append(pe);
    $('hz-j-menu').hidden = true;
    cartao.hidden = false;
  }
  function fecharCartao() {
    cartaoAberto = null;
    $('hz-j-cartao').hidden = true;
    $('hz-j-menu').hidden = false;
  }
```

Em `fecharBalao`, acrescente a chamada, para a janela reabrir sempre no menu:

```js
  function fecharBalao() { fecharCartao(); balao.hidden = true; alvoBalao = null; }
```

- [x] **Step 4: rodar e confirmar que passam**

Rode: `cd $S && python3 -m unittest tests.test_harness_tela.Conversa 2>&1 | tail -4`
Esperado: OK

---

### Task 9: O motor de doses e a prévia no lugar

**Arquivos:**
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/assets/harness.html` (JS, depois do bloco da Task 8; `abrirCartao` e `fecharCartao`)
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_harness_tela.py`

**Depende de:** Task 8

**Contrato que esta task publica:** `MOTOR[id](elemento, i) -> [{sufixo, declaracoes}]`, com `i` 0, 1 ou 2 (leve,
média, forte); lista vazia = nada para mudar. `dosesDe(tecnica) -> string[]`; `previa(regras)`; `limparPrevia()`;
`let doseAtual` (o nome da dose em prévia) e `let regrasAtuais` (as regras dela, medidas na parte original). Os sufixos são os de `correcoes.SUFIXOS`.

- [x] **Step 1: escrever os testes que falham**

Na classe `Conversa`:

```python
    CARTOES = secao(1, """
      <div class="grupo" style="display:flex;gap:8px;padding:8px">
        <div class="cartao" style="border:1px solid #999;padding:8px"><h3>Vendas</h3><p>R$ 1.204,50</p></div>
        <div class="cartao" style="border:1px solid #999;padding:8px"><h3>Pedidos</h3><p>87</p></div>
      </div>
      <p class="solto">sem título nem borda</p>""", ativa=True)

    def test_cada_tecnica_de_tres_doses_da_tres_resultados_diferentes(self):
        r = self.sondar(pagina(self.CARTOES), """
            const grupo = variations[0].querySelector('.grupo');
            const saida = {};
            for (const id of ['respiro', 'tom', 'sombra', 'tipo'])
              saida[id] = [0, 1, 2].map(i => JSON.stringify(MOTOR[id](grupo, i)));
            saida.tabular = MOTOR.tabular(grupo, 0);
            return saida;""")

        for tecnica in ("respiro", "tom", "sombra", "tipo"):
            self.assertEqual(len(set(r[tecnica])), 3, tecnica)
            self.assertNotIn("[]", r[tecnica], tecnica)
        self.assertEqual(r["tabular"], [{"sufixo": "", "declaracoes": {"font-variant-numeric": "tabular-nums"}}])

    def test_motor_nao_grava_cor_fixa_nem_sufixo_fora_da_lista(self):
        r = self.sondar(pagina(self.CARTOES), """
            const grupo = variations[0].querySelector('.grupo');
            return ['respiro', 'tom', 'sombra', 'tipo', 'tabular'].flatMap(id => [0, 1, 2].flatMap(i => MOTOR[id](grupo, i)));""")

        sufixos = {regra["sufixo"] for regra in r}
        valores = " ".join(v for regra in r for v in regra["declaracoes"].values())
        self.assertLessEqual(sufixos, {"", " > *", " :is(h1, h2, h3, h4, h5, h6, [data-titulo])"})
        self.assertNotIn("#", valores)
        self.assertNotRegex(valores, r"rgb\((?!0 0 0 /)")

    def test_dose_nova_parte_do_original_e_nao_da_correcao_ja_gravada(self):
        gravada = '<style data-hz-correcoes>\n[data-hz="h1"] { padding: 12px !important; }\n</style>\n'
        html = pagina(self.CARTOES.replace('class="grupo"', 'class="grupo" data-hz="h1"'))
        r = self.sondar(html.replace("</body>", gravada + "</body>"), """
            alvoBalao = variations[0].querySelector('.grupo');
            const comCorrecao = getComputedStyle(alvoBalao).paddingTop;
            return {comCorrecao, forte: regrasDaDose(TECNICAS[0], 'forte')[0].declaracoes.padding};""")

        self.assertEqual(r, {"comCorrecao": "12px", "forte": "16px min(16px, 8vw)"})

    def test_tecnica_sem_efeito_na_parte_diz_que_nao_ha_o_que_mudar(self):
        r = self.sondar(pagina(self.CARTOES), """
            setComentando(true);
            variations[0].querySelector('.solto').click();
            [...$('hz-j-corrigir').children].find(b => b.textContent.startsWith('Cheio de borda')).click();
            return {texto: $('hz-j-cartao').textContent, usar: !!$('hz-j-usar')};""")

        self.assertIn("Nada para mudar aqui", r["texto"])
        self.assertFalse(r["usar"])

    def test_previa_muda_a_parte_na_hora_e_voltar_desfaz(self):
        r = self.sondar(pagina(self.CARTOES), """
            const grupo = variations[0].querySelector('.grupo');
            const medir = () => getComputedStyle(grupo).paddingTop;
            setComentando(true);
            grupo.click();
            const antes = medir();
            [...$('hz-j-corrigir').children].find(b => b.textContent.startsWith('Tá apertado')).click();
            const media = medir();
            [...$('hz-j-doses').children].find(b => b.textContent === 'Forte').click();
            const forte = medir();
            [...$('hz-j-cartao').querySelectorAll('button')].find(b => b.textContent === 'Voltar').click();
            return {antes, media, forte, depois: medir(), ativa: doseAtual};""")

        self.assertEqual((r["antes"], r["media"], r["forte"], r["depois"]), ("8px", "12px", "16px", "8px"))
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd $S && python3 -m unittest tests.test_harness_tela -k tres_doses -k cor_fixa -k dose_nova -k sem_efeito -k previa_muda -v 2>&1 | tail -10`
Esperado: FALHA com `{"erro": "ReferenceError: MOTOR is not defined"}` nos dois primeiros.

- [x] **Step 3: escrever o motor e a prévia**

Logo depois de `fecharCartao`:

```js
  // ---- motor de doses: lê a parte como está e devolve as regras de cada dose. Só medida e
  //      estilo de uma lista fechada; cor sempre relativa, para valer nos dois temas. ----
  const px = v => parseFloat(v) || 0;
  const TITULOS = 'h1, h2, h3, h4, h5, h6, [data-titulo]';
  const MOTOR = {
    respiro(n, i) {
      const s = getComputedStyle(n);
      if (s.display === 'inline') return [];
      const maior = v => Math.round(Math.max(px(v), 8) * [1.25, 1.5, 2][i]);
      const d = { padding: maior(s.paddingTop) + 'px min(' + maior(s.paddingLeft) + 'px, 8vw)' };
      if (/flex|grid/.test(s.display)) d.gap = maior(s.rowGap) + 'px';
      return [{ sufixo: '', declaracoes: d }];
    },
    tom(n, i) {
      const comBorda = x => px(getComputedStyle(x).borderTopWidth) > 0;
      const sufixo = comBorda(n) ? '' : [...n.children].some(comBorda) ? ' > *' : null;
      if (sufixo === null) return [];
      return [{ sufixo, declaracoes: { 'border-color': 'transparent',
        'background-color': 'color-mix(in srgb, currentColor ' + [4, 7, 11][i] + '%, transparent)' } }];
    },
    sombra(n, i) {
      if (getComputedStyle(n).display === 'inline') return [];
      return [{ sufixo: '', declaracoes: { 'box-shadow':
        ['0 2px 6px rgb(0 0 0 / .08)', '0 6px 18px rgb(0 0 0 / .12)', '0 14px 36px rgb(0 0 0 / .18)'][i] } }];
    },
    tipo(n, i) {
      const d = { 'font-weight': ['700', '800', '800'][i], 'letter-spacing': ['-0.01em', '-0.015em', '-0.025em'][i],
                  'line-height': '1.15' };
      if (n.matches(TITULOS)) {
        d['font-size'] = Math.round(px(getComputedStyle(n).fontSize) * [1.1, 1.25, 1.5][i]) + 'px';
        return [{ sufixo: '', declaracoes: d }];
      }
      return n.querySelector(TITULOS) ? [{ sufixo: ' :is(' + TITULOS + ')', declaracoes: d }] : [];
    },
    tabular(n) {
      return /\d/.test(n.textContent) ? [{ sufixo: '', declaracoes: { 'font-variant-numeric': 'tabular-nums' } }] : [];
    },
  };
  const NOME_DA_DOSE = { leve: 'Leve', media: 'Média', forte: 'Forte', ligado: 'Ligado' };
  const dosesDe = t => t.doses || ['leve', 'media', 'forte'];
  let doseAtual = null, regrasAtuais = [];

  function previa(regras) {
    limparPrevia();
    const estilo = el('style');
    estilo.id = 'hz-previa';
    estilo.textContent = regras.map(r => '[data-hz-previa]' + r.sufixo + ' { ' +
      Object.entries(r.declaracoes).map(([p, v]) => p + ': ' + v + ' !important;').join(' ') + ' }').join('\n');
    document.head.appendChild(estilo);
    alvoBalao.setAttribute('data-hz-previa', '');
  }
  function limparPrevia() {
    const estilo = $('hz-previa');
    if (estilo) estilo.remove();
    frame.querySelectorAll('[data-hz-previa]').forEach(n => n.removeAttribute('data-hz-previa'));
  }
  // A medida sai sempre da parte ORIGINAL: sem a prévia e sem correção já gravada. Senão a dose
  // Forte seria calculada em cima da Média, e trocar de dose acumularia.
  function regrasDaDose(t, dose) {
    limparPrevia();
    const gravadas = document.querySelector('style[data-hz-correcoes]');
    if (gravadas) gravadas.disabled = true;
    try {
      return MOTOR[t.id](alvoBalao, Math.max(0, ['leve', 'media', 'forte'].indexOf(dose)));
    } finally {
      if (gravadas) gravadas.disabled = false;
    }
  }
  function escolherDose(t, dose) {
    doseAtual = dose;
    $('hz-j-doses').querySelectorAll('button').forEach(b => b.classList.toggle('is-active', b.dataset.dose === dose));
    regrasAtuais = regrasDaDose(t, dose);
    previa(regrasAtuais);
  }
```

- [x] **Step 4: ligar o motor ao cartão**

Troque a função `abrirCartao` inteira por:

```js
  function abrirCartao(t) {
    cartaoAberto = t;
    const cartao = $('hz-j-cartao');
    cartao.replaceChildren(el('b', '', t.nome + ' (' + t.termo + ')'), el('p', '', t.oque), el('p', '', t.porque));
    const pe = el('div');
    const voltar = el('button', 'hz-btn', 'Voltar');
    voltar.type = 'button';
    voltar.addEventListener('click', fecharCartao);
    pe.append(voltar);
    const doses = dosesDe(t), inicial = doses[Math.min(1, doses.length - 1)];
    const semEfeito = t.tela && !regrasDaDose(t, inicial).length;
    if (semEfeito) {
      cartao.append(el('p', 'hz-vazio', 'Nada para mudar aqui: esta parte não tem o que esta técnica ajusta.'));
    } else {
      const usar = el('button', 'hz-btn is-on', t.tela ? 'Usar esta' : 'Pedir ao agente');
      usar.type = 'button';
      usar.id = 'hz-j-usar';
      usar.addEventListener('click', () => t.tela ? usarCorrecao(t)
        : salvarComentario('corrigir', { tecnica: t.nome, passos: t.passos }));
      pe.append(usar);
    }
    if (t.tela && !semEfeito) {
      const seg = el('span', 'hz-seg');
      seg.id = 'hz-j-doses';
      doses.forEach(dose => {
        const b = el('button', 'hz-btn', NOME_DA_DOSE[dose]);
        b.type = 'button';
        b.dataset.dose = dose;
        b.addEventListener('click', () => escolherDose(t, dose));
        seg.appendChild(b);
      });
      cartao.append(seg);
    }
    cartao.append(pe);
    $('hz-j-menu').hidden = true;
    cartao.hidden = false;
    if (t.tela && !semEfeito) escolherDose(t, inicial);
  }
```

Troque a função `fecharCartao` inteira por:

```js
  function fecharCartao() {
    limparPrevia();
    doseAtual = null;
    cartaoAberto = null;
    $('hz-j-cartao').hidden = true;
    $('hz-j-menu').hidden = false;
  }
```

E crie, por ora, o gancho que a Task 10 preenche, logo depois de `escolherDose`:

```js
  async function usarCorrecao(t) {
    mkToast('Gravar a correção chega na próxima etapa');
  }
```

- [x] **Step 5: rodar e confirmar que passam**

Rode: `cd $S && python3 -m unittest tests.test_harness_tela.Conversa 2>&1 | tail -4`
Esperado: OK

---

### Task 10: Usar esta grava a correção

**Arquivos:**
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/assets/harness.html` (`usarCorrecao`, criado na Task 9)
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_harness_tela.py`

**Depende de:** Task 5, Task 9

**Contrato que esta task publica:** `contagem(elemento, section) -> {tag, ordem, total, classes}` (o que o servidor
precisa para carimbar; a própria `section` devolve `ordem: 0`); `usarCorrecao(tecnica)` grava em `POST /__correcoes`
e fecha a janela, ou mostra o motivo da recusa dentro do cartão.

- [x] **Step 1: escrever os testes que falham**

Na classe `Conversa`:

```python
    def test_usar_esta_carimba_o_cartao_clicado_e_grava_a_regra(self):
        r = self.sondar(pagina(self.CARTOES), """
            setComentando(true);
            variations[0].querySelectorAll('.cartao')[1].click();
            [...$('hz-j-corrigir').children].find(b => b.textContent.startsWith('Tá apertado')).click();
            [...$('hz-j-doses').children].find(b => b.textContent === 'Forte').click();
            $('hz-j-usar').click();
            await new Promise(ok => setTimeout(ok, 400));
            return {fechou: $('hz-balao').hidden, previa: !!document.getElementById('hz-previa')};""")

        html = (self.pasta / "index.html").read_text(encoding="utf-8")
        gravado = json.loads((self.pasta / ".mockup" / "correcoes.json").read_text(encoding="utf-8"))
        self.assertEqual(r, {"fechou": True, "previa": False})
        self.assertEqual((gravado[0]["tecnica"], gravado[0]["dose"], gravado[0]["variacao"]), ("Respiro", "forte", 1))
        self.assertRegex(html, r'<div data-hz="h\d+" class="cartao"[^>]*><h3>Pedidos</h3>')
        self.assertIn('{ padding: 16px min(16px, 8vw) !important; }', html)

    def test_gaveta_aberta_nao_atrapalha_o_carimbo(self):
        corpo = """<div class="cartao"><p>um</p></div><button data-abre="f">Filtros</button>
                   <aside data-gaveta="f" hidden><div class="cartao"><p>dentro</p></div></aside>
                   <div class="cartao"><p>ultimo</p></div>"""
        r = self.sondar(pagina(secao(1, corpo, ativa=True)), """
            variations[0].querySelector('[data-abre]').click();
            const alvo = [...variations[0].querySelectorAll('.cartao')].pop();
            return contagem(alvo, variations[0]);""")

        self.assertEqual(r, {"tag": "div", "ordem": 3, "total": 3, "classes": ["cartao"]})

    def test_recusa_do_servidor_aparece_no_cartao_e_nada_e_gravado(self):
        r = self.sondar(pagina(self.CARTOES), """
            setComentando(true);
            const alvo = variations[0].querySelector('.grupo');
            alvo.click();
            [...$('hz-j-corrigir').children].find(b => b.textContent.startsWith('Tá chapado')).click();
            alvo.insertAdjacentHTML('afterend', '<div class="extra">criado por script</div>');
            $('hz-j-usar').click();
            await new Promise(ok => setTimeout(ok, 400));
            return {aberta: !$('hz-balao').hidden, texto: $('hz-j-cartao').textContent};""")

        self.assertTrue(r["aberta"])
        self.assertIn("Não consegui gravar aqui", r["texto"])
        self.assertFalse((self.pasta / ".mockup" / "correcoes.json").exists())
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd $S && python3 -m unittest tests.test_harness_tela -k usar_esta -k gaveta_aberta -k recusa_do_servidor -v 2>&1 | tail -8`
Esperado: FALHA; `correcoes.json` não existe e `contagem is not defined`.

- [x] **Step 3: escrever a contagem e a gravação**

Troque a `usarCorrecao` provisória da Task 9 por:

```js
  // O que o servidor precisa para achar o mesmo elemento no arquivo: a posição entre os de mesma
  // tag DENTRO da variação e o total. O fundo que o harness põe com a gaveta aberta não conta.
  function contagem(n, section) {
    if (n === section) return { tag: 'section', ordem: 0, total: 0, classes: [] };
    const tag = n.localName.toLowerCase();
    const iguais = [...section.querySelectorAll('*')]
      .filter(x => x.localName.toLowerCase() === tag && !x.classList.contains('mk-fundo'));
    return { tag, ordem: iguais.indexOf(n) + 1, total: iguais.length,
             classes: [...n.classList].filter(c => !c.startsWith('hz-') && !c.startsWith('mk-')) };
  }
  async function usarCorrecao(t) {
    const section = alvoBalao.closest('.variation');
    const i = variations.indexOf(section);
    try {
      await api('/__correcoes', {
        variacao: i + 1, titulo: section.dataset.title || 'Variação ' + (i + 1),
        trecho: (alvoBalao.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 200),
        tecnica: t.nome, dose: doseAtual, regras: regrasAtuais, ...contagem(alvoBalao, section) });
      fecharBalao(); marcarAlvo(null);
    } catch (e) {
      $('hz-j-cartao').append(el('p', 'hz-vazio', 'Não consegui gravar aqui: ' + e.message));
    }
  }
```

- [x] **Step 4: rodar e confirmar que passam**

Rode: `cd $S && python3 -m unittest tests.test_harness_tela.Conversa 2>&1 | tail -4`
Esperado: OK

---

### Task 11: Spike das doses (o dono julga)

**Arquivos:**
- Alterar: `docs/specs/2026-12-22-janela-de-incomodos-com-doses/plan.md` (só o registro do resultado)

**Depende de:** Task 10

**Critério do spike:** em 2 mockups do dono, ele experimenta Respiro, Elevação por tom e Sombra direcional numa
parte de cada, no tema claro, no escuro e em 390 px. Passa se ele usaria pelo menos 2 das 3. **Se falhar:** as
técnicas reprovadas perdem o `tela: true` em `TECNICAS` e ganham `passos`, virando pedido ao agente; registre quais.

- [ ] **Step 1: pedir ao dono os 2 mockups**

Via `AskUserQuestion`: quais mockups usar. Não invente a tela. Copie a casca nova (`assets/harness.html`) para
dentro deles só se o dono pedir; o caminho normal é gerar o mockup de novo com a skill.

- [ ] **Step 2: servir e entregar a URL**

Suba `scripts/serve.py` na pasta de cada mockup, guarde o PID e mande a URL com o roteiro: ligar Editar, clicar numa
parte, abrir cada uma das 3 técnicas, trocar as doses, trocar o tema (T) e a largura (1).

- [ ] **Step 3: perguntar o veredito de cada técnica**

Via `AskUserQuestion`, uma pergunta por técnica: **Usaria** / **Usaria com ajuste** (o dono diz qual) / **Não usaria**.

- [ ] **Step 4: registrar e encerrar**

Escreva o placar e os ajustes pedidos em "Ajustes durante a execução". Mate os `serve.py` que você subiu, pelo PID.

---

### Task 12: Aba Partes com as versões de cada parte

**Arquivos:**
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/assets/harness.html` (abas do painel em `:487-492`, painéis em `:516-520`, `const ABAS` em `:819`, `depoisDeMudar` em `:1361-1365`, `atualizarLote` em `:1215-1218`)
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_harness_tela.py`

**Depende de:** Task 5, Task 7

**Contrato que esta task publica:** `gruposDePartes(section) -> Map<parte, elemento[]>` (em ordem de versão);
`mostrarVersao(lista, versao)`; `desenharPartes()`; `carregarPartes()`; as variáveis `partesEscolhidas` e
`correcoesGravadas`; os elementos `#hz-partes-lista`, `#hz-partes-vazio` e `#hz-conta-partes`.

- [x] **Step 1: escrever os testes que falham**

Na classe `Conversa`:

```python
    VERSOES = secao(1, """
      <header class="topo" data-parte="p7" data-versao="1"><b>Painel original</b></header>
      <header class="topo" data-parte="p7" data-versao="2" hidden><b>Painel novo</b></header>
      <header class="topo" data-parte="p7" data-versao="3" hidden><b>Painel outro</b></header>
      <p>resto</p>""", ativa=True)

    def test_versao_escondida_nao_aparece_mesmo_com_display_do_mockup(self):
        r = self.sondar(pagina(self.VERSOES, estilo=".topo { display: flex; }"), """
            return [...variations[0].querySelectorAll('.topo')].map(n => getComputedStyle(n).display);""")

        self.assertEqual(r, ["flex", "none", "none"])

    def test_aba_partes_troca_a_versao_no_lugar_e_grava_a_escolhida(self):
        r = self.sondar(pagina(self.VERSOES), """
            await carregarPartes();
            const visivel = () => [...variations[0].querySelectorAll('.topo')].find(n => !n.hidden).textContent;
            const linha = $('hz-partes-lista').children[0];
            const antes = {visivel: visivel(), rotulo: linha.querySelector('.hz-li-topo').textContent,
                           botoes: [...linha.querySelectorAll('.hz-seg button')].map(b => b.textContent)};
            linha.querySelectorAll('.hz-seg button')[1].click();
            const trocou = visivel();
            [...$('hz-partes-lista').querySelectorAll('.hz-link')].find(b => b.textContent === 'Usar esta').click();
            await new Promise(ok => setTimeout(ok, 300));
            return {antes, trocou, conta: $('hz-conta-partes').textContent,
                    estado: $('hz-partes-lista').querySelector('.hz-link').textContent};""")

        self.assertEqual(r["antes"], {"visivel": "Painel original", "rotulo": "Painel original", "botoes": ["1", "2", "3"]})
        self.assertEqual((r["trocou"], r["conta"], r["estado"]), ("Painel novo", "1", "✓ em uso"))
        self.assertEqual(json.loads((self.pasta / ".mockup" / "partes.json").read_text(encoding="utf-8")), {"p7": 2})

    def test_versao_escolhida_volta_depois_de_recarregar(self):
        (self.pasta / ".mockup").mkdir()
        (self.pasta / ".mockup" / "partes.json").write_text('{"p7": 3}', encoding="utf-8")

        r = self.sondar(pagina(self.VERSOES), """
            await carregarPartes();
            return [...variations[0].querySelectorAll('.topo')].find(n => !n.hidden).textContent;""")

        self.assertEqual(r, "Painel outro")
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd $S && python3 -m unittest tests.test_harness_tela -k versao_escondida -k aba_partes -k versao_escolhida -v 2>&1 | tail -8`
Esperado: o primeiro PASSA (a regra de CSS entrou na Task 7) e os outros dois falham com
`ReferenceError: carregarPartes is not defined`.

- [x] **Step 3: a aba e o painel**

Entre o botão `hz-aba-comentarios` e o `hz-aba-detector`:

```html
      <button class="hz-aba" role="tab" id="hz-aba-partes" data-aba="partes" aria-controls="hz-pane-partes"><svg class="hz-ico"><use href="#hz-i-comparar"/></svg><span>Partes<span class="hz-conta" id="hz-conta-partes"></span></span></button>
```

Logo antes de `<section class="hz-pane" role="tabpanel" id="hz-pane-detector"`:

```html
    <section class="hz-pane" role="tabpanel" id="hz-pane-partes" aria-labelledby="hz-aba-partes" hidden>
      <p class="hz-vazio" id="hz-partes-vazio">Nada por aqui ainda. Ligue <b>Editar</b> (tecla K), clique numa parte e escolha Redesenhar ou Corrigir.</p>
      <ul class="hz-lista" id="hz-partes-lista"></ul>
    </section>
```

Troque `const ABAS = ['ajustes', 'direcao', 'comentarios', 'detector'];` por
`const ABAS = ['ajustes', 'direcao', 'comentarios', 'partes', 'detector'];`.

- [x] **Step 4: o JS da aba**

Logo antes do comentário `// ---- lote: "Aplicar tudo" entrega os pedidos ao agente…`:

```js
  // ---- partes: as versões que o agente devolveu (data-parte / data-versao) e, na Task 13, as
  //      correções gravadas pela tela. A escolha de versão vem do servidor na primeira carga. ----
  let partesEscolhidas = {}, correcoesGravadas = [], partesLidas = null;
  const rotuloDaParte = n => (n.textContent || '').trim().replace(/\s+/g, ' ').slice(0, 40) || n.localName;
  function gruposDePartes(section) {
    const grupos = new Map();
    section.querySelectorAll('[data-parte]').forEach(n => {
      if (!grupos.has(n.dataset.parte)) grupos.set(n.dataset.parte, []);
      grupos.get(n.dataset.parte).push(n);
    });
    grupos.forEach(lista => lista.sort((a, b) => a.dataset.versao - b.dataset.versao));
    return grupos;
  }
  function mostrarVersao(lista, versao) {
    const existe = lista.some(n => Number(n.dataset.versao) === versao);
    lista.forEach(n => { n.hidden = Number(n.dataset.versao) !== (existe ? versao : 1); });
  }
  function linhaDaParte(parte, lista) {
    const li = el('li');
    const atual = lista.find(n => !n.hidden) || lista[0];
    const versao = Number(atual.dataset.versao);
    const topo = el('span', 'hz-li-topo');
    topo.append(el('span', '', rotuloDaParte(lista[0])));
    const seg = el('span', 'hz-seg');
    lista.forEach(n => {
      const b = el('button', 'hz-btn', n.dataset.versao);
      b.type = 'button';
      b.classList.toggle('is-active', n === atual);
      b.addEventListener('click', e => { e.stopPropagation(); mostrarVersao(lista, Number(n.dataset.versao)); desenharPartes(); });
      seg.appendChild(b);
    });
    const emUso = (partesEscolhidas[parte] || 1) === versao;
    const usar = el('button', 'hz-link', emUso ? '✓ em uso' : 'Usar esta');
    usar.type = 'button';
    usar.disabled = emUso || !servido;
    usar.addEventListener('click', async e => {
      e.stopPropagation();
      try { partesEscolhidas = await api('/__partes', { parte, versao }); } catch (erro) { mkToast('Não gravou: ' + erro.message); }
      desenharPartes();
    });
    li.append(topo, seg, usar);
    li.dataset.local = '';
    li.title = 'Mostrar no canvas';
    li.addEventListener('click', () => mostrarNoCanvas(atual));
    return li;
  }
  function desenharPartes() {
    const lista = $('hz-partes-lista');
    lista.replaceChildren();
    const grupos = gruposDePartes(variations[foco]);
    const minhas = correcoesGravadas.filter(c => c.variacao === foco + 1);
    $('hz-partes-vazio').hidden = grupos.size + minhas.length > 0;
    $('hz-conta-partes').textContent = (grupos.size + minhas.length) || '';
    grupos.forEach((versoesDaParte, parte) => lista.appendChild(linhaDaParte(parte, versoesDaParte)));
  }
  async function carregarPartes() {
    if (servido) {
      let novas;
      try { novas = await api('/__correcoes'); } catch (e) { novas = []; }
      const chave = JSON.stringify(novas);
      const primeira = partesLidas === null;
      if (primeira) {
        try { partesEscolhidas = await api('/__partes'); } catch (e) { partesEscolhidas = {}; }
        variations.forEach(sec => gruposDePartes(sec).forEach((lista, parte) => mostrarVersao(lista, partesEscolhidas[parte] || 1)));
      }
      if (!primeira && chave === partesLidas) return;   // nada mudou: não recria a lista sob o mouse
      partesLidas = chave;
      correcoesGravadas = novas;
    }
    desenharPartes();
  }
```

Em `depoisDeMudar`, troque a linha do `requestAnimationFrame` por:

```js
    quadro = requestAnimationFrame(() => { desenharDirecao(); posicionarPinos(); desenharPartes(); });
```

Em `atualizarLote`, acrescente depois de `await carregarComentarios();`:

```js
    await carregarPartes();
```

E, na inicialização, troque `else $('hz-lote').hidden = true;` por `else { $('hz-lote').hidden = true; carregarPartes(); }`.

- [x] **Step 5: rodar e confirmar que passam**

Rode: `cd $S && python3 -m unittest tests.test_harness_tela 2>&1 | tail -4`
Esperado: OK (a classe `Tela` roda junto, porque o painel mudou para todos)

---

### Task 13: Correções na aba Partes, com Desfazer e "perdeu o alvo"

**Arquivos:**
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/assets/harness.html` (`desenharPartes`, criado na Task 12)
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_harness_tela.py`

**Depende de:** Task 10, Task 12

- [x] **Step 1: escrever os testes que falham**

Na classe `Conversa`:

```python
    def test_correcao_gravada_aparece_em_partes_e_o_desfazer_tira_a_regra(self):
        r = self.sondar(pagina(self.CARTOES), """
            setComentando(true);
            variations[0].querySelector('.grupo').click();
            [...$('hz-j-corrigir').children].find(b => b.textContent.startsWith('Tá chapado')).click();
            $('hz-j-usar').click();
            await new Promise(ok => setTimeout(ok, 300));
            await carregarPartes();
            const linha = $('hz-partes-lista').children[0];
            const texto = linha.textContent;
            [...linha.querySelectorAll('.hz-link')].find(b => b.textContent === 'Desfazer').click();
            await new Promise(ok => setTimeout(ok, 300));
            return {texto, sobrou: $('hz-partes-lista').children.length};""")

        html = (self.pasta / "index.html").read_text(encoding="utf-8")
        self.assertIn("Sombra direcional (média)", r["texto"])
        self.assertEqual(r["sobrou"], 0)
        self.assertNotIn("<style data-hz-correcoes>", html)

    def test_correcao_sem_alvo_avisa_e_oferece_apagar(self):
        (self.pasta / ".mockup").mkdir()
        (self.pasta / ".mockup" / "correcoes.json").write_text(json.dumps([
            {"id": 4, "variacao": 1, "titulo": "V1", "trecho": "Vendas", "tecnica": "Respiro", "dose": "forte",
             "alvo": "h4", "perdida": False, "regras": [{"sufixo": "", "declaracoes": {"gap": "16px"}}]}]),
            encoding="utf-8")

        r = self.sondar(pagina(self.CARTOES), """
            await carregarPartes();
            const linha = $('hz-partes-lista').children[0];
            return {texto: linha.textContent, botoes: [...linha.querySelectorAll('.hz-link')].map(b => b.textContent)};""")

        self.assertIn("perdeu o alvo", r["texto"])
        self.assertEqual(r["botoes"], ["Apagar"])
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd $S && python3 -m unittest tests.test_harness_tela -k correcao_gravada -k correcao_sem_alvo -v 2>&1 | tail -8`
Esperado: FALHA com `TypeError: Cannot read properties of undefined (reading 'textContent')` (a lista está vazia).

- [x] **Step 3: listar as correções**

Logo depois de `linhaDaParte`:

```js
  function linhaDaCorrecao(c) {
    const li = el('li');
    const topo = el('span', 'hz-li-topo');
    topo.append(el('span', '', c.tecnica + ' (' + NOME_DA_DOSE[c.dose].toLowerCase() + ')'),
                el('span', 'hz-estado', c.perdida ? 'perdeu o alvo' : ''));
    const tirar = el('button', 'hz-link', c.perdida ? 'Apagar' : 'Desfazer');
    tirar.type = 'button';
    tirar.addEventListener('click', async e => {
      e.stopPropagation();
      try { await api('/__correcoes/apagar', { id: c.id }); } catch (erro) { mkToast('Não desfez: ' + erro.message); }
      carregarPartes();
    });
    li.append(topo);
    if (c.trecho) li.append(el('code', '', '"' + c.trecho.slice(0, 60) + '"'));
    li.append(tirar);
    const alvo = variations[c.variacao - 1].querySelector('[data-hz="' + c.alvo + '"]');
    if (alvo) {
      li.dataset.local = '';
      li.title = 'Mostrar no canvas';
      li.addEventListener('click', () => mostrarNoCanvas(alvo));
    }
    return li;
  }
```

Em `desenharPartes`, acrescente como última linha da função:

```js
    minhas.forEach(c => lista.appendChild(linhaDaCorrecao(c)));
```

- [x] **Step 4: rodar e confirmar que passam**

Rode: `cd $S && python3 -m unittest tests.test_harness_tela.Conversa 2>&1 | tail -4`
Esperado: OK

---

### Task 14: Tela toda

**Arquivos:**
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/assets/harness.html` (marcação do topo da janela; clique que abre a janela, em `:1107-1123`)
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_harness_tela.py`

**Depende de:** Task 10

**Corte previsto no spec:** se o plano estourar o appetite, esta é a primeira task a sair. Sem ela, redesenhar a
tela inteira continua sendo um pedido escrito no chat.

- [x] **Step 1: escrever os testes que falham**

Na classe `Conversa`:

```python
    def test_tela_toda_redesenha_a_variacao_inteira(self):
        r = self.sondar(pagina(self.CARTOES), """
            setComentando(true);
            variations[0].querySelector('.cartao').click();
            $('hz-j-tela').click();
            const alvo = $('hz-balao-alvo').textContent, remover = $('hz-balao-remover').hidden;
            $('hz-j-redesenhar').children[2].click();
            await new Promise(ok => setTimeout(ok, 300));
            return {alvo, remover};""")

        gravado = json.loads((self.pasta / ".mockup" / "comentarios.json").read_text(encoding="utf-8"))
        self.assertEqual(r, {"alvo": "V1 · tela toda", "remover": True})
        self.assertEqual((gravado[0]["acao"], gravado[0]["modo"], gravado[0]["seletor"]), ("redesenhar", "tudo", ""))

    def test_tela_toda_corrigida_carimba_a_propria_variacao(self):
        self.sondar(pagina(self.CARTOES), """
            setComentando(true);
            variations[0].querySelector('.cartao').click();
            $('hz-j-tela').click();
            [...$('hz-j-corrigir').children].find(b => b.textContent.startsWith('Números bagunçados')).click();
            $('hz-j-usar').click();
            await new Promise(ok => setTimeout(ok, 400));
            return true;""")

        html = (self.pasta / "index.html").read_text(encoding="utf-8")
        self.assertRegex(html, r'<section data-hz="h\d+" class="variation is-active"')
        self.assertIn("font-variant-numeric: tabular-nums !important;", html)
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd $S && python3 -m unittest tests.test_harness_tela -k tela_toda -v 2>&1 | tail -6`
Esperado: FALHA com `TypeError: Cannot read properties of null (reading 'click')` (`hz-j-tela` não existe).

- [x] **Step 3: o botão e o comportamento**

Troque a linha `<div class="hz-j-topo"><small id="hz-balao-alvo"></small></div>` por:

```html
  <div class="hz-j-topo"><small id="hz-balao-alvo"></small>
    <button class="hz-link" id="hz-j-tela" type="button">Tela toda</button></div>
```

No clique que abre a janela (o `frame.addEventListener('click', …, true)`), logo depois de `alvoBalao = e.target;`:

```js
    $('hz-j-tela').hidden = false;
    $('hz-balao-remover').hidden = false;
```

E, logo depois da linha `$('hz-balao-cancelar').addEventListener(...)`:

```js
  $('hz-j-tela').addEventListener('click', () => {
    const section = alvoBalao.closest('.variation');
    fecharCartao();
    alvoBalao = section;
    marcarAlvo(section);
    $('hz-balao-alvo').textContent = (section.dataset.title || 'Variação') + ' · tela toda';
    $('hz-j-tela').hidden = true;
    $('hz-balao-remover').hidden = true;      // remover a tela inteira não é pedido de um clique
  });
```

- [x] **Step 4: rodar e confirmar que passam**

Rode: `cd $S && python3 -m unittest tests.test_harness_tela.Conversa 2>&1 | tail -4`
Esperado: OK

---

### Task 15: Documentar para o agente e para o usuário

**Arquivos:**
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/references/tela-do-preview.md:9-23`
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/references/aplicar-e-fidelidade.md`
- Alterar: `~/.claude/skills/sw-frontend-mockup-preview/assets/harness.html:14-29` (comentário do cabeçalho)
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_skill_md.py`

**Depende de:** Task 14

- [x] **Step 1: escrever o teste que falha**

Em `tests/test_skill_md.py`, no fim da classe de testes:

```python
    def test_documentos_falam_do_editor_e_das_correcoes(self):
        tela = " ".join((RAIZ / "references" / "tela-do-preview.md").read_text(encoding="utf-8").split())
        aplicar = " ".join((RAIZ / "references" / "aplicar-e-fidelidade.md").read_text(encoding="utf-8").split())

        for trecho in ("**Editar**", "**Redesenhar**", "**Corrigir**", "aba **Partes**", "Leve, Média e Forte"):
            self.assertIn(trecho, tela, trecho)
        self.assertNotIn("balão do **Comentar**", tela)
        for trecho in (".mockup/partes.json", "data-hz-correcoes", "references/editor-da-tela.md"):
            self.assertIn(trecho, aplicar, trecho)
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd $S && python3 -m unittest tests.test_skill_md -k documentos_falam -v 2>&1 | tail -5`
Esperado: FALHA com `'**Editar**' not found`.

- [x] **Step 3: atualizar `references/tela-do-preview.md`**

No item **Barra (uma linha)**, troque `**Comentar**` por `**Editar**`. No item **Painel lateral**, troque
`**Notas** (os comentários) e **Detector**` por
`**Notas** (os pedidos), **Partes** (as versões de cada parte e as correções gravadas) e **Detector**`.
No item **Atalhos**, troque `K comentar` por `K editar`. Troque o item **Pedir na tela** inteiro por:

```markdown
  - **Editar na tela:** com **Editar** ligado, clicar numa parte abre a janela. **Redesenhar** (Mudar a disposição,
    Mudar o visual, Mudar os dois, em 1, 3 ou 5 versões) e os incômodos marcados "agente" em **Corrigir** viram
    pedido na aba Notas e saem no **Aplicar tudo**. Os incômodos marcados "na hora" a própria tela resolve: mostra
    o nome da técnica, o que ela faz e as doses Leve, Média e Forte no lugar, e **Usar esta** grava no
    `index.html`, sem passar pelo agente. **Tela toda** troca o alvo para a variação inteira. O pedido escrito e
    o **Remover** continuam no rodapé da janela.
  - **Aba Partes:** cada parte redesenhada aparece com os botões das versões (a 1 é a original) e **Usar esta**;
    cada correção gravada aparece com **Desfazer**. Correção cuja parte o agente reescreveu mostra "perdeu o
    alvo".
  - **Fila e escuta:** na aba Notas, cada pedido mostra o estado (na fila, aplicando…, ✓ feito) e o rodapé tem
    **Aplicar tudo (n)**, o selo **● ouvindo** / **○ ninguém ouvindo**, **Parar de ouvir** e, depois de um lote,
    **Desfazer**.
```

- [x] **Step 4: atualizar `references/aplicar-e-fidelidade.md`**

Acrescente, como último item da lista de conferência antes de aplicar no código:

```markdown
- **O que o usuário fez pela tela vai junto.** Leia `.mockup/partes.json` e o bloco `<style data-hz-correcoes>` do
  `index.html`, e siga "Antes de levar ao código" em `references/editor-da-tela.md`: só a versão escolhida de cada
  parte vai para o código, com as correções gravadas nela.
```

- [x] **Step 5: atualizar o comentário do cabeçalho do `assets/harness.html`**

Troque `comment mode · theme · detector badge · side panel toggle` por
`edit mode · theme · detector badge · side panel toggle`; troque a linha do **Feedback** e a seguinte por:

```html
    • Feedback    — with scripts/serve.py, the Edit window (redesign, fix, free request) and the chosen
                    variation are saved under .mockup/ for the agent; fixes the page can do alone are
                    written to a <style data-hz-correcoes> block in this file.
```

e, na linha **Keys**, troque `K comment` por `K edit`.

- [x] **Step 6: rodar e confirmar que passam**

Rode: `cd $S && python3 -m unittest tests.test_skill_md tests.test_sem_duplicacao tests.test_detectar 2>&1 | tail -4`
Esperado: OK

---

### Task 16: As correções não estouram a tela

**Arquivos:**
- Teste: `~/.claude/skills/sw-frontend-mockup-preview/tests/test_harness_tela.py`

**Depende de:** Task 10

- [x] **Step 1: escrever o teste**

Na classe `Conversa`:

```python
    def test_mockup_com_as_cinco_correcoes_na_dose_forte_passa_no_checar(self):
        corpo = """<div class="grupo" style="display:flex;flex-wrap:wrap;gap:8px;padding:8px">
          <div class="cartao" style="border:1px solid #999;padding:8px;flex:1 1 140px"><h3>Vendas</h3><p>R$ 1.204,50</p></div>
          <div class="cartao" style="border:1px solid #999;padding:8px;flex:1 1 140px"><h3>Pedidos</h3><p>87</p></div></div>"""
        gravadas = self.sondar(pagina(secao(1, corpo, ativa=True)), """
            const grupo = variations[0].querySelector('.grupo');
            for (const t of TECNICAS.filter(x => x.tela)) {
              alvoBalao = grupo;
              doseAtual = dosesDe(t).pop();
              regrasAtuais = regrasDaDose(t, doseAtual);
              await usarCorrecao(t);
            }
            return (await api('/__correcoes')).length;""")
        limpo = re.sub(r"<script>setTimeout\(async.*?</script>\n", "", (self.pasta / "index.html").read_text(encoding="utf-8"), flags=re.S)
        (self.pasta / "index.html").write_text(limpo, encoding="utf-8")

        r = subprocess.run([sys.executable, str(RAIZ / "scripts" / "checar.py"), str(self.pasta / "index.html")],
                           capture_output=True, text=True, timeout=120)

        self.assertEqual(gravadas, 5)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
```

- [x] **Step 2: rodar**

Rode: `cd $S && python3 -m unittest tests.test_harness_tela -k cinco_correcoes -v 2>&1 | tail -6`
Esperado: PASSA. Se o `checar.py` sair 2 com estouro em 390 px, o limite `min(…, 8vw)` do Respiro não bastou: troque
`8vw` por `6vw` em `MOTOR.respiro`, ajuste os dois testes que citam `8vw` (Tasks 9 e 10) e rode de novo.

- [x] **Step 3: conferir a restrição de largura do spec**

O teste acima é a medida da linha "Largura" da tabela de restrições. Registre em "Ajustes durante a execução" se o
limite precisou mudar.

---

### Task 17: Publicar

**Arquivos:**
- Alterar: `CHANGELOG.md`
- Alterar: `docs/specs/2026-12-22-janela-de-incomodos-com-doses/spec.md` (anotações da execução)

**Depende de:** Task 2b, Task 11, Task 13, Task 15, Task 16

- [ ] **Step 1: conferir que o `SKILL.md` não mudou**

Rode: `wc -l < $S/SKILL.md` e `python3 -c "import pathlib,sys; print(sum(1 for _ in open(sys.argv[1])))" $S/SKILL.md`
Esperado: `320` nos dois. Rode também `cd $S && python3 -m unittest tests.test_skill_md 2>&1 | tail -3` → OK.

- [ ] **Step 2: conferir dependências e arquivos novos**

Rode: `grep -hE "^(import|from) " $S/scripts/correcoes.py $S/scripts/serve.py | sort -u` e `ls $S/assets`
Esperado: só módulos da stdlib (`re`, `html.parser`, `json`, `threading`…) e `correcoes`; em `assets/`, só `harness.html`.

- [ ] **Step 3: fotos da janela e da aba Partes**

Com um mockup de teste na pasta temporária da sessão e o Chrome headless (`--screenshot`), fotografe a janela
aberta, o cartão com as doses e a aba Partes, em 1280 px e em 390 px, no claro e no escuro. Confira: nada cortado,
as cinco abas do painel cabem na largura, texto legível nos dois temas. Corrija o CSS que falhar e apague as fotos.

- [ ] **Step 4: suíte completa**

Rode: `cd $S && find . -name __pycache__ -type d -exec rm -rf {} + ; python3 -m unittest discover -s tests 2>&1 | tail -4`
(com timeout de 300 s). Esperado: OK. Falhou: corrija, rode os testes que falharam e os da área da correção.

- [ ] **Step 5: anotar no spec o que a execução mudou**

```bash
python3 ~/.claude/skills/sw-brainstorming/scripts/dossie.py anotar 2026-12-22-janela-de-incomodos-com-doses \
  --texto "execução: a lista fechada de sufixos tem três itens (o terceiro alcança os títulos, para o Contraste tipográfico); o teste de tema confere que o motor não grava cor fixa, no lugar da medida de contraste; a dose é sempre calculada a partir da parte original."
```

- [ ] **Step 6: sincronizar e registrar**

```bash
cd /var/www/ai-marketplace && make sync SKILL=sw-frontend-mockup-preview BUMP=minor
```

Em `CHANGELOG.md`, logo depois do primeiro `### Alterado`:

```markdown
- **sw-frontend-mockup-preview 0.12.0**: editor na tela do preview. O botão Editar abre uma janela na parte
  clicada, com Redesenhar (o agente devolve 1, 3 ou 5 versões, trocadas no lugar pela aba Partes) e Corrigir (11
  incômodos em linguagem simples; 5 a própria tela resolve em doses Leve, Média e Forte, sem o modelo, gravando num
  bloco de estilo próprio do mockup).
```

- [ ] **Step 7: gate de segurança**

```bash
git add -A CHANGELOG.md README.md .claude-plugin plugins/sw-frontend-mockup-preview docs/specs
grep -rln "claude-1000\|/home/\|iamonitor\|philipinho" $(git diff --cached --name-only --diff-filter=d)
make check
```

Esperado: o `grep` só lista este `plan.md` (por causa desta própria linha) e o `make check` passa. O commit e o
push ficam para o checkpoint, com o sim do dono.

---

## Ajustes durante a execução

- **2026-12-22** — execução iniciada no modo um agente por task, juiz no fim e code review final. Base da revisão
  final: a skill vive fora do git, então a base é uma cópia da pasta da skill tirada antes da Task 1, guardada na
  pasta temporária da sessão (`base-mockup/`); o diff da revisão é `diff -ru` entre ela e a skill.
- **2026-12-22** — Task 1 (spike do carimbo): passou. Em 4 mockups reais, 29 elementos sondados: 28 carimbados no
  elemento certo, 1 recusa e nenhum carimbo no vizinho. Os 2 maiores mockups só tinham 14 tipos de elemento (sem
  tabela), por isso a sonda foi estendida a mais 2, com `tr` e `td`. A recusa foi num `svg`: a tela contou 23 e o
  arquivo tem 22 (um é criado por script). É o comportamento desenhado: a tela mostra "Não consegui gravar aqui" e
  nada é gravado. Limite conhecido: numa variação com elemento de mesma tag criado por script, as correções nessa
  tag são recusadas.
- **2026-12-22** — Task 2: o plano previa 4 testes vermelhos no step 2 e foram 3 mais 1 erro; `corrigir` sem passos
  já era recusado, pela ação desconhecida. Sem efeito na implementação.
- **2026-12-22** — Task 3: a lista fechada de sufixos ficou com três itens (o terceiro alcança os títulos); a nota vai ao spec na Task 17.
- **2026-12-22** — Tasks 9, 13 e 14: no step do vermelho, a falha apareceu como `KeyError`/`FileNotFoundError` no Python e não como o `TypeError` previsto, porque a sonda dos testes devolve o erro do JS como dado. A causa era a prevista; sem efeito na implementação.
- **2026-12-22** — Task 15, três ajustes ao texto do plano: (1) o comentário do cabeçalho do harness cita
  `style[data-hz-correcoes]` e não a tag literal, porque a tag dentro do comentário fazia o detector casar dali até o
  primeiro `</style>` e pular o CSS real (14 testes do detector caíam); (2) o item de `tela-do-preview.md` começa por
  "**Versões e correções:** na aba **Partes**", para bater com o teste; (3) a outra menção a **Comentar** nesse
  arquivo (botões desligados sem o `serve.py`) também virou **Editar**.
- **2026-12-22** — Task 16: o limite `min(…, 8vw)` do Respiro bastou; as cinco correções na dose Forte passam no `checar.py` de primeira.
- **2026-12-22** — suíte completa: 273 testes, 1 falha. `test_so_biblioteca_padrao` não conhecia o módulo irmão
  `correcoes`; a lista de módulos da própria skill ganhou esse nome.
- **2026-12-22** — **pedido do dono no meio da execução: sem Leve, Média e Forte.** Entra nesta fatia. Cada correção
  da tela tem uma intensidade só (a que era a Média): o cartão já mostra a correção aplicada na parte, com Voltar e
  Usar esta. Saíram o seletor de doses, `NOME_DA_DOSE`, `dosesDe`, `doseAtual`, `escolherDose` e o campo `dose` do
  servidor (`ROTULO_DA_DOSE`, a validação e o rótulo no comentário do bloco); `regrasDaDose(t, dose)` virou
  `regrasDe(t)` e `MOTOR[id](elemento)` não recebe mais o índice. A Task 11 (spike das doses) vira "o dono julga as
  5 correções". Onde as Tasks 9, 10, 13, 15 e 16 falam em dose, vale isto.
- **2026-12-22** — juiz e code review (os dois rodaram; 2 defeitos altos confirmados pelos dois). Corrigido:
  (1) clicar em outra parte com o cartão aberto gravava as regras da parte anterior: o clique agora fecha o cartão;
  (2) a prévia perdia para a correção já gravada na mesma parte: o seletor da prévia tem especificidade dobrada;
  (3) `GET /__correcoes` regravava o `index.html` com o agente no meio do lote: nesse caso só lê;
  (4) bloco de correções com CRLF ou `</style>` colado virava regra órfã: o regex do bloco tolera os dois;
  (5) Esc não fechava a janela com o cartão aberto; (6) apagar correção sem `index.html` derrubava a conexão: vira
  409 sem mexer na lista; (7) rótulos antigos "Comentar" na tela e "Refazer" numa linha do `SKILL.md` (troca de
  palavras, 320 linhas mantidas) e a lista de ações em `iterar.md`; (8) `cartaoAberto` e um fallback sem uso saíram.
  Testes novos para 1 a 6 e para carimbo em tabela. **Não feito, registrado:** teste de contraste 4,5 no escuro
  (trocado pela garantia de que o motor não grava cor fixa); a janela não barra elemento com `data-tela`,
  `data-gaveta` ou `data-modal` como parte (só a instrução do agente fala disso).
- **2026-12-23** — fotos do editor num mockup novo (painel com números, 3 variações) acharam três defeitos de
  CSS que os testes não viam, corrigidos: a janela herdava o alinhamento à direita da regra geral dos `div` (as
  listas apareciam deslocadas); com trecho longo no cabeçalho o cartão crescia além da janela e escondia Voltar e
  Usar esta (a janela ganhou `grid-template-columns: minmax(0, 1fr)`); "Tela toda" quebrava em duas linhas.
  Limite conhecido: a janela pode cobrir parte do que está em prévia; ela não é arrastável.
- **2026-12-23** — **pedido do dono no teste: preview no ar é agente ouvindo.** Entra nesta fatia. O botão **Parar
  de ouvir** saiu da tela; a rota `/__parar` e o estado `parar` saíram do servidor; `esperar.py` só devolve o lote ou
  `[]`. `iterar.md` e a linha "Ouça a tela" do `SKILL.md` (320 linhas mantidas) dizem que a escuta roda até o mockup
  ser encerrado, sem o limite de 30 minutos. Três testes do parar viraram um (a rota não existe e a escuta continua).
- **2026-12-23** — `editor-da-tela.md`: pedido de redesenhar numa parte que já tem `data-parte` continua a numeração
  da mesma parte, em vez de criar outra.
- **2026-12-23** — **achado do dono no teste: "pedi para mudar o visual e não mudou".** As versões chegavam
  escondidas e a tela voltava mostrando a original. Agora, parte com versões e sem escolha gravada abre mostrando a
  primeira versão nova, com o painel na aba Partes e um aviso. `partes.json` continua valendo como antes (ausente =
  a original vai para o código até o usuário clicar em Usar esta). Teste novo e dois ajustados.
- **2026-12-23** — suíte completa depois de todas as mudanças do teste: 279 testes, sem falha. Por decisão do
  dono, saíram da skill de mockup os três restos da polish (a linha em "As skills irmãs", `vindo-da-polish.md` e o
  teste dele); a skill `sw-frontend-polish` em si fica para a fatia 3. `SKILL.md` segue com 320 linhas.
- **2026-12-23** — Task 2b (modelo local) não rodou antes da publicação: nenhum agente do dono abriu escuta num
  preview nesta sessão. Fica como teste do dono depois de publicar.
