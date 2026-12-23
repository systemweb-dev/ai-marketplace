# Plano de implementação — sw-frontend-polish, cardápio de técnicas

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** skill nova e curta, ajudante da `sw-frontend-mockup-preview`: traduz o incômodo do dono numa técnica
de design com nome, explica em português simples e aciona a de mockup, que desenha 3 doses e aplica com o sim.

**Arquitetura:** na polish, `SKILL.md` com 5 passos fixos, `references/cardapio.md` com o mapa e os menus e
`references/tecnicas/` com uma receita por arquivo, em formato fixo. Na de mockup, `references/vindo-da-polish.md`
diz o que muda no fluxo quando o pedido vem da polish. Testes de estrutura em unittest nas duas.

**Stack:** Markdown; Python 3 stdlib (`unittest`) nos testes.

**Onde fica:** `<skill>` = pasta `sw-frontend-polish` e `<mockup>` = pasta `sw-frontend-mockup-preview`, as duas
dentro da pasta local de skills (fora do git). O repositório recebe as cópias pelo `make sync`.
Testes da polish: `cd <skill> && python3 -m unittest discover -s tests`.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| SKILL.md da polish ≤ 100 linhas; receita ≤ 40 | Task 2, `test_tamanhos` |
| Nenhuma área com mais de 4 incômodos | Task 2, `test_cardapio_cabe_no_menu` |
| Toda receita tem `Nome` com termo em inglês, `O que é`, `Por que melhora` e `Doses` | Task 2, `test_receita_traduz_o_termo` e `test_receita_traz_as_tres_doses` |
| A polish passa adiante o pedido inteiro | Task 2, `test_skill_md_passa_o_pedido_inteiro_para_a_de_mockup` |
| SKILL.md da de mockup ≤ 320 linhas | Task 1, Step 5 (`test_skill_md_cabe_em_320_linhas`, que já existe) |
| Sem imagem e sem vazamento | Task 2, `test_sem_imagem_e_sem_html`; Task 7, `make check` |

---

### Task 1: Spike — o modelo do dono passa da polish para a de mockup?

Suposição mais arriscada do spec. O produto desta task é uma resposta, não a skill pronta.

**Arquivos:**
- Criar: `<skill>/SKILL.md`
- Criar: `<skill>/references/cardapio.md`
- Criar: `<skill>/references/tecnicas/elevacao-por-tom.md`
- Criar: `<mockup>/references/vindo-da-polish.md`
- Alterar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/SKILL.md` (via `<mockup>/SKILL.md` e `make sync`)
- Teste: `<mockup>/tests/test_skill_md.py`

**Depende de:** nada

**Contrato que esta task publica:** o formato da receita (título + rótulos `Incômodo:`, `Nome:`, `O que é:`,
`Por que melhora:`, `Passos:`, `CSS:`, `Doses:`), os nomes dos 12 arquivos em `cardapio.md` e o pedido que a polish
entrega à de mockup (`Tela`, `Técnica`, `Passos`, `CSS`, `Doses`).

- [x] **Step 1: escrever `<skill>/SKILL.md`**

````markdown
---
name: sw-frontend-polish
description: >-
  Ajudante de design da sw-frontend-mockup-preview: traduz o incômodo visual de uma tela que JÁ EXISTE para a
  técnica de design certa, diz o nome técnico, explica em português simples e aciona a sw-frontend-mockup-preview,
  que desenha a tela com a técnica em 3 doses e aplica no código depois do sim. O usuário diz "tá apertado", "cheio
  de borda", "sem cor", "tá chapado", "tudo com o mesmo peso", "deixa mais moderno". Use para "melhora o visual dessa
  tela", "deixa mais moderno", "tira essa cara de IA dessa página", "arruma o espaçamento", "que técnica de design
  usar aqui", "como chama isso em design". NÃO use para criar tela nova ou redesenhar do zero (vá direto à
  sw-frontend-mockup-preview) nem para gerar componentes (sw-frontend-component-kit). Interação em português (PT-BR).
---

# Polish: traduzir o incômodo e passar para o mockup

Você traduz o incômodo do usuário para UMA técnica de design e entrega o pedido pronto à
`sw-frontend-mockup-preview`. Você não desenha, não abre preview e não mexe no projeto: isso é dela.

## Passos (siga na ordem, não pule)

1. **Alvo.** Descubra qual tela e o arquivo dela. Não sabe qual tela? Pergunte.
2. **Menu.** Leia `references/cardapio.md`. Pergunte a área e depois o incômodo com `AskUserQuestion`, usando os
   menus de lá. Sem essa ferramenta, mostre a lista numerada de lá e espere o número.
   Se a área for "Não sei": leia `references/tecnicas/nao-sei.md` e siga o que ele diz.
3. **Leia só** o arquivo da técnica escolhida em `references/tecnicas/`. Não leia os outros.
4. **Traduza.** Escreva no chat três linhas, copiadas da receita: `Nome`, `O que é`, `Por que melhora`.
5. **Acione a `sw-frontend-mockup-preview`** (pela ferramenta de skill; sem ela, leia o `SKILL.md` dela e siga) com
   este pedido, preenchido com a receita, sem resumir:

   ```
   Pedido vindo da sw-frontend-polish.
   Tela: <arquivo da tela>
   Técnica: <Nome>
   Passos: <os Passos da receita>
   CSS: <o CSS da receita>
   Doses: <a linha Doses da receita>
   ```

   Daqui em diante vale o fluxo dela: preview, escolha da dose e aplicação com o sim do usuário.

## Regras

- Uma técnica por pedido.
- Nunca aplique a receita você mesmo no projeto.
- A `sw-frontend-mockup-preview` não está instalada? Diga isso, mostre a tradução e a receita, recomende
  `/plugin install sw-frontend-mockup-preview@ai-marketplace` e pare.
- A técnica não se aplica à tela (ex.: não há card nem contorno)? Diga isso e volte ao passo 2.
- Não achou a tela? Diga isso e pergunte o caminho. Nunca invente.
````

- [x] **Step 2: escrever `<skill>/references/cardapio.md`**

````markdown
# Cardápio

| Área | Incômodo | Técnica | Arquivo |
|---|---|---|---|
| Espaço e organização | Tá apertado, colado | Respiro e escala de espaçamento | `tecnicas/respiro.md` |
| Espaço e organização | Tá desalinhado | Grid de 8px e lei de proximidade | `tecnicas/grid-e-proximidade.md` |
| Espaço e organização | Tá carregado demais | Destilar | `tecnicas/destilar.md` |
| Espaço e organização | Tudo com o mesmo peso | Hierarquia visual | `tecnicas/hierarquia-visual.md` |
| Cor e profundidade | Tá sem cor, sem graça | Regra 60-30-10 e acento com significado | `tecnicas/cor-60-30-10.md` |
| Cor e profundidade | Cheio de borda, cara de IA | Elevação por tom | `tecnicas/elevacao-por-tom.md` |
| Cor e profundidade | Tá chapado | Sombra direcional | `tecnicas/sombra-direcional.md` |
| Cor e profundidade | Falta um destaque | Elemento-assinatura | `tecnicas/elemento-assinatura.md` |
| Letras e movimento | Letras sem personalidade | Contraste tipográfico e escala modular | `tecnicas/contraste-tipografico.md` |
| Letras e movimento | Números bagunçados | Números tabulares | `tecnicas/numeros-tabulares.md` |
| Letras e movimento | Tá parado, sem vida | Movimento deliberado | `tecnicas/movimento.md` |
| Não sei | Só deixa mais moderno | As 3 mais comuns, uma por variação | `tecnicas/nao-sei.md` |

## Menu 1 (área)

```json
{"question": "O que mais incomoda nessa tela?", "header": "Área", "multiSelect": false, "options": [
  {"label": "Espaço e organização", "description": "Apertado, desalinhado, carregado ou tudo com o mesmo peso."},
  {"label": "Cor e profundidade", "description": "Sem cor, cheio de borda, chapado ou sem destaque."},
  {"label": "Letras e movimento", "description": "Letras sem personalidade, números bagunçados ou tela parada."},
  {"label": "Não sei", "description": "Só quero mais moderno: o preview mostra as 3 técnicas mais comuns, uma em cada variação."}]}
```

## Menu 2 (incômodo)

Mesma forma do menu 1, com `"header": "Incômodo"` e uma opção por linha da área escolhida: `label` = a coluna
Incômodo, `description` = a coluna Técnica.

## Sem menu clicável

Mostre a tabela acima como lista numerada de 1 a 12 (`<n>. <Incômodo>`) e peça o número.
````

- [x] **Step 3: escrever `<skill>/references/tecnicas/elevacao-por-tom.md`**

```markdown
# Elevação por tom
Incômodo: "cheio de borda, cara de IA"
Nome: Elevação por tom (tonal elevation)
O que é: separar os blocos pela cor do fundo e pelo espaço, não por contorno.
Por que melhora: menos linhas na tela deixam o conteúdo aparecer; o olho separa as áreas pelo tom.
Passos:
1. Deixe o fundo da página um tom abaixo dos blocos (página cinza bem claro, bloco branco; no escuro, o inverso).
2. Em card, painel, filtro, busca, etiqueta e botão secundário: apague a linha de `border` e dê fundo, raio e padding.
3. Mantenha contorno só em campo de formulário (input, select, textarea) e em linha divisória de tabela.
4. Não troque contorno por sombra em tudo: sombra só no bloco mais importante, se houver.
CSS:
body{background:var(--surface-1, #f4f5f7)}
.card{background:var(--surface-2, #ffffff);border:0;border-radius:16px;padding:24px}
.tag{background:var(--surface-1, #f4f5f7);border:0;border-radius:999px;padding:4px 12px}
Doses: leve: tira o contorno só dos cards · média: todos os passos · forte: todos os passos, com padding de 32px nos cards e o fundo da página dois tons abaixo
```

- [x] **Step 4: ligar a de mockup à polish**

Criar `<mockup>/references/vindo-da-polish.md`:

```markdown
# Pedido que veio da sw-frontend-polish

A `sw-frontend-polish` já traduziu o incômodo do usuário para UMA técnica de design e entregou a tela, o nome da
técnica, os passos, o CSS e as doses. O fluxo é o de sempre, com estas diferenças:

- **Passo 1b.** A leitura do pedido cita a técnica: *Lendo como: \<tela>, aplicando \<técnica>.* Não pergunte a direção.
- **Passo 2b.** Mesma identidade, sempre.
- **Passo 3.** Não pergunte "Quanto mudar": é **Manter o padrão**. Tema e revisor continuam.
- **Passo 4.** As 3 variações são a tela atual com a técnica em 3 doses, nesta ordem: **Leve**, **Média**, **Forte**.
  `data-title` é a dose e `data-desc` é o que a dose muda, tirado da linha `Doses`. Só a técnica muda: estrutura,
  textos e o que a receita não cita ficam como estão na tela real. No CSS da receita, troque as variáveis pelas do
  projeto quando ele tiver as suas. Aqui a regra das variações que diferem de verdade não vale: a diferença é a dose.
- **Vieram 3 técnicas** (pedido "Não sei"): uma técnica por variação, na dose média; `data-title` é o nome dela.
- **Passo 7.** Ao aplicar, leve ao código só o que a técnica mudou, nos seletores que já existem.
- **Ao fechar,** diga o nome da técnica e a dose escolhida, para o usuário poder pedir direto da próxima vez.
```

Em `<mockup>/SKILL.md`, seção "As skills irmãs", trocar o item do `sw-frontend-component-kit` (3 linhas) por estas 3,
para o arquivo continuar com 320 linhas:

```markdown
- **Depois (aprovou) → `sw-frontend-component-kit`.** No passo 7/9, ofereça *"quer gerar o resto do kit de
  componentes nesse estilo?"*: ela materializa o padrão como código de produção no projeto.
- **Antes → `sw-frontend-polish`.** O pedido veio dela, com técnica e doses? Leia `references/vindo-da-polish.md`.
```

Em `<mockup>/tests/test_skill_md.py`, acrescentar à classe `SkillMd`:

```python
    def test_pedido_vindo_da_polish_tem_caminho_proprio(self):
        polish = " ".join((RAIZ / "references" / "vindo-da-polish.md").read_text(encoding="utf-8").split())

        self.assertIn("references/vindo-da-polish.md", SKILL)
        for trecho in ("**Leve**, **Média**, **Forte**", "Mesma identidade", "**Manter o padrão**", "uma técnica por variação"):
            self.assertIn(trecho, polish, trecho)
```

- [x] **Step 5: rodar a suíte da de mockup**

Rode: `cd <mockup> && python3 -m unittest discover -s tests` (leva cerca de 3 minutos: há testes com navegador)
Esperado: 210 testes, todos PASSAM, incluindo `test_skill_md_cabe_em_320_linhas`.

- [ ] **Step 6: o dono roda o spike**

O dono escolhe uma tela real cheia de borda e pede, no modelo dele: "melhora o visual dessa tela, tá cheio de borda".
Quem executa o plano não escolhe a tela nem roda no lugar dele. Deu certo se: (a) a polish disparou e o menu ou a
lista numerada apareceu; (b) o modelo escreveu as três linhas (`Nome`, `O que é`, `Por que melhora`); (c) a de mockup
foi acionada sem o dono pedir, não perguntou a direção nem "Quanto mudar", e o preview abriu com 3 abas: Leve, Média
e Forte; (d) as 3 abas se parecem com a tela real, diferem entre si e só a técnica mudou; (e) depois do sim, a tela
real fica como a aba escolhida. Se falhar em (c): parar e voltar à `sw-brainstorming` (o pedido vira um arquivo que
a de mockup lê, ou a ligação muda). Se falhar em (d): a linha `Doses` muda de formato antes das outras 11 receitas.
Se falhar só em (a): ajustar a `description` e a lista numerada e repetir. Registrar o resultado em "Ajustes durante
a execução".

---

### Task 2: Testes de estrutura da polish

**Arquivos:**
- Criar: `<skill>/tests/test_estrutura.py`

**Depende de:** Task 1

- [ ] **Step 1: escrever o teste**

```python
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
TECNICAS = RAIZ / "references" / "tecnicas"
SKILL = (RAIZ / "SKILL.md").read_text(encoding="utf-8")
ROTULOS = ["Incômodo:", "Nome:", "O que é:", "Por que melhora:", "Passos:", "CSS:", "Doses:"]
FORMATO_PROPRIO = {"nao-sei.md", "elemento-assinatura.md"}


def linhas_do_cardapio():
    texto = (RAIZ / "references" / "cardapio.md").read_text(encoding="utf-8")
    achadas = re.findall(r"^\| ([^|]+) \| ([^|]+) \| ([^|]+) \| `tecnicas/([^`]+)` \|$", texto, re.M)
    return [(area.strip(), arquivo) for area, _, _, arquivo in achadas]


def receitas():
    return [p for p in TECNICAS.glob("*.md") if p.name != "nao-sei.md"]


class Estrutura(unittest.TestCase):
    def test_tamanhos(self):
        self.assertLessEqual(len(SKILL.splitlines()), 100)
        for receita in TECNICAS.glob("*.md"):
            self.assertLessEqual(len(receita.read_text(encoding="utf-8").splitlines()), 40, receita.name)

    def test_cardapio_aponta_para_arquivo_que_existe(self):
        linhas = linhas_do_cardapio()
        self.assertEqual(len(linhas), 12)
        for _, arquivo in linhas:
            self.assertTrue((TECNICAS / arquivo).is_file(), arquivo)
        self.assertEqual({a for _, a in linhas}, {p.name for p in TECNICAS.glob("*.md")})

    def test_cardapio_cabe_no_menu(self):
        areas = [area for area, _ in linhas_do_cardapio()]
        self.assertLessEqual(len(set(areas)), 4)
        for area in set(areas):
            self.assertLessEqual(areas.count(area), 4, area)

    def test_receita_tem_os_rotulos_na_ordem(self):
        for receita in TECNICAS.glob("*.md"):
            texto = receita.read_text(encoding="utf-8")
            self.assertTrue(texto.startswith("# "), receita.name)
            if receita.name in FORMATO_PROPRIO:
                continue
            posicoes = [texto.find("\n" + rotulo) for rotulo in ROTULOS]
            self.assertNotIn(-1, posicoes, receita.name)
            self.assertEqual(posicoes, sorted(posicoes), receita.name)

    def test_receita_traduz_o_termo(self):
        for receita in receitas():
            texto = receita.read_text(encoding="utf-8")
            self.assertRegex(texto, r"(?m)^Nome: .+\([a-z0-9][^)]+\)", receita.name)
            self.assertRegex(texto, r"(?m)^O que é: .{20,}", receita.name)
            self.assertRegex(texto, r"(?m)^Por que melhora: .{20,}", receita.name)

    def test_receita_traz_as_tres_doses(self):
        for receita in receitas():
            texto = receita.read_text(encoding="utf-8")
            if receita.name == "elemento-assinatura.md":
                self.assertRegex(texto, r"(?m)^Doses: variação 1: .+ · variação 2: .+ · variação 3: .+", receita.name)
            else:
                self.assertRegex(texto, r"(?m)^Doses: leve: .+ · média: .+ · forte: .+", receita.name)

    def test_nao_sei_aponta_para_receitas_que_existem(self):
        citadas = re.findall(r"`([a-z0-9-]+\.md)`", (TECNICAS / "nao-sei.md").read_text(encoding="utf-8"))
        self.assertEqual(len(citadas), 3)
        for nome in citadas:
            self.assertTrue((TECNICAS / nome).is_file(), nome)

    def test_variavel_sempre_com_reserva(self):
        for receita in TECNICAS.glob("*.md"):
            for uso in re.findall(r"var\([^)]*\)", receita.read_text(encoding="utf-8")):
                self.assertIn(",", uso, f"{receita.name}: {uso}")

    def test_skill_md_passa_o_pedido_inteiro_para_a_de_mockup(self):
        self.assertIn("Acione a `sw-frontend-mockup-preview`", SKILL)
        for campo in ("Tela:", "Técnica:", "Passos:", "CSS:", "Doses:"):
            self.assertIn("\n   " + campo, SKILL, campo)
        self.assertIn("Nunca aplique a receita você mesmo", SKILL)

    def test_valores_do_piso(self):
        for nome in ("respiro.md", "elevacao-por-tom.md"):
            texto = (TECNICAS / nome).read_text(encoding="utf-8")
            self.assertIn("24px", texto, nome)
            self.assertIn("16px", texto, nome)

    def test_sem_imagem_e_sem_html(self):
        fora = [p.name for p in RAIZ.rglob("*")
                if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".webp", ".html"}]
        self.assertEqual(fora, [])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: rodar e confirmar o vermelho certo**

Rode: `cd <skill> && python3 -m unittest discover -s tests`
Esperado: FALHA em `test_cardapio_aponta_para_arquivo_que_existe` (11 arquivos ainda não existem),
`test_nao_sei_aponta_para_receitas_que_existem` (`nao-sei.md` ausente) e `test_valores_do_piso` (`respiro.md`
ausente). Os outros 8 PASSAM para o que o spike criou.

---

### Task 3: Receitas de "Espaço e organização"

**Arquivos:**
- Criar: `<skill>/references/tecnicas/respiro.md`
- Criar: `<skill>/references/tecnicas/grid-e-proximidade.md`
- Criar: `<skill>/references/tecnicas/destilar.md`
- Criar: `<skill>/references/tecnicas/hierarquia-visual.md`

**Depende de:** Task 2

- [ ] **Step 1: escrever as quatro receitas**

```markdown
# Respiro e escala de espaçamento
Incômodo: "tá apertado, colado"
Nome: Respiro (whitespace) e escala de espaçamento (spacing scale)
O que é: espaço vazio de propósito, numa régua fixa (4, 8, 12, 16, 24, 32, 48), em vez de valores soltos.
Por que melhora: com espaço em volta, cada bloco é lido como uma coisa só e a tela cansa menos.
Passos:
1. Dentro de card e painel: padding de 24px.
2. Entre blocos vizinhos: gap ou margem de 16px a 24px. Título de seção: 24px acima, 12px abaixo.
3. Linha de tabela e item de lista: altura mínima de 44px.
4. Botão e campo: padding vertical de pelo menos 8px e horizontal de 16px.
CSS:
.card{padding:24px}
.grade{gap:24px}
td,th{padding:12px 16px;min-height:44px}
Doses: leve: só o padding de 24px nos cards · média: todos os passos · forte: todos os passos, com padding e gap de 32px e linha de 52px
```

```markdown
# Grid de 8px e lei de proximidade
Incômodo: "tá desalinhado"
Nome: Grid de 8px (8pt grid) e lei de proximidade (law of proximity)
O que é: todo espaço é múltiplo de 4, e o que é do mesmo grupo fica mais perto entre si do que do grupo vizinho.
Por que melhora: espaços numa régua só parecem alinhados mesmo sem linha; a distância mostra o que pertence a quê.
Passos:
1. Troque cada margin, padding e gap pelo valor mais próximo da régua: 4, 8, 12, 16, 24, 32, 48, 64.
2. Dentro de um grupo (rótulo e campo, ícone e texto): 4px a 8px. Entre grupos: 24px ou mais.
3. Alinhe pela esquerda os textos de uma mesma coluna; nada de centralizar um bloco e alinhar o vizinho à esquerda.
CSS:
.campo{display:grid;gap:8px}
.formulario{display:grid;gap:24px}
Doses: leve: só o passo 1 (valores na régua) · média: todos os passos · forte: todos os passos, com 32px entre grupos e 48px entre seções
```

```markdown
# Destilar
Incômodo: "tá carregado demais"
Nome: Destilar (distill)
O que é: tirar o que enfeita e não informa, para o que sobra ficar mais forte.
Por que melhora: cada enfeite disputa atenção; com menos coisa, o que importa é visto primeiro.
Passos:
1. Liste no chat os enfeites da tela: ícone decorativo, divisória, badge, sombra, gradiente, segunda cor de acento.
2. Remova pelo menos dois: comece por divisória entre itens que o espaço já separa e por ícone ao lado de rótulo óbvio.
3. Deixe um único botão primário por tela; os outros viram secundários (sem fundo forte).
4. Texto de apoio com mais de duas linhas: corte para uma.
CSS:
.botao-secundario{background:transparent;color:inherit}
Doses: leve: remove 2 enfeites · média: todos os passos · forte: todos os passos e sai todo enfeite que não informa (ficam texto, dado e uma ação)
```

```markdown
# Hierarquia visual
Incômodo: "tudo com o mesmo peso"
Nome: Hierarquia visual (visual hierarchy)
O que é: deixar claro o que olhar primeiro: um elemento grande e forte, o resto mais quieto.
Por que melhora: com tudo do mesmo tamanho o olho não sabe por onde começar; tamanho e peso dão a ordem de leitura.
Passos:
1. Escolha o elemento principal da tela (o número, o título ou a ação que importa) e diga qual é no chat.
2. Principal: 32px, peso 700. Título de seção: 20px, peso 600. Texto: 14px ou 16px, peso 400.
3. Rótulo e legenda: 12px, peso 500, cor de texto secundária.
4. Use no máximo 5 tamanhos de letra na tela; troque os intermediários pelo mais próximo da lista.
CSS:
.principal{font-size:32px;font-weight:700;line-height:1.1}
.rotulo{font-size:12px;font-weight:500;color:var(--text-2, #6b7280)}
Doses: leve: só o elemento principal (32px, peso 700) · média: todos os passos · forte: principal em 48px e só 4 tamanhos de letra na tela
```

- [ ] **Step 2: rodar os testes da área**

Rode: `cd <skill> && python3 -m unittest discover -s tests`
Esperado: `test_valores_do_piso`, `test_receita_tem_os_rotulos_na_ordem`, `test_receita_traduz_o_termo` e
`test_receita_traz_as_tres_doses` PASSAM; `test_cardapio_aponta_para_arquivo_que_existe` ainda FALHA (faltam 7).

---

### Task 4: Receitas de "Cor e profundidade"

**Arquivos:**
- Criar: `<skill>/references/tecnicas/cor-60-30-10.md`
- Criar: `<skill>/references/tecnicas/sombra-direcional.md`
- Criar: `<skill>/references/tecnicas/elemento-assinatura.md`

**Depende de:** Task 2

- [ ] **Step 1: escrever as três receitas**

```markdown
# Regra 60-30-10 e acento com significado
Incômodo: "tá sem cor, sem graça"
Nome: Regra 60-30-10 (60-30-10 rule) e cor de acento (accent color)
O que é: 60% de cor de fundo, 30% de cor de apoio e 10% de uma cor forte, usada só no que pede ação ou atenção.
Por que melhora: cor forte em pouco lugar vira sinal: o olho vai direto ao que pede ação.
Passos:
1. Defina a cor de acento: a cor da marca do projeto, se houver; senão, a de reserva abaixo.
2. Aplique o acento em: botão primário, item ativo do menu, link e o número ou gráfico mais importante.
3. Dê à área de apoio (lateral ou cabeçalho) um tom próprio, diferente do fundo.
4. Não use o acento em mais de 5 lugares; verde e vermelho ficam só para positivo e negativo.
CSS:
.botao-primario{background:var(--acento, #4f46e5);color:#fff}
.menu-item[aria-current]{color:var(--acento, #4f46e5);background:var(--acento-suave, #eef2ff)}
.lateral{background:var(--surface-3, #eef0f4)}
Doses: leve: acento só no botão primário e no item ativo · média: todos os passos · forte: todos os passos e a área de apoio na cor de acento, com texto claro
```

```markdown
# Sombra direcional
Incômodo: "tá chapado"
Nome: Sombra direcional (layered shadow)
O que é: uma sombra suave com direção (luz vinda de cima), só no que está à frente do resto.
Por que melhora: a sombra diz o que está na frente; em poucos elementos, dá profundidade sem pesar.
Passos:
1. Escolha até 3 elementos que ficam "na frente": o card principal, o menu suspenso, o botão primário.
2. Dê a eles a sombra de duas camadas abaixo. Os outros blocos ficam sem sombra.
3. Remova sombras antigas iguais em todos os cards (`box-shadow` repetido).
4. No hover de elemento clicável, a sombra cresce um pouco e o elemento sobe 1px.
CSS:
.card-principal{box-shadow:0 1px 2px rgba(16,24,40,.06),0 8px 24px rgba(16,24,40,.08)}
.card-principal:hover{transform:translateY(-1px);box-shadow:0 2px 4px rgba(16,24,40,.08),0 12px 32px rgba(16,24,40,.12)}
Doses: leve: só no card principal · média: todos os passos · forte: todos os passos, com sombra maior (0 16px 48px, opacidade .14)
```

```markdown
# Elemento-assinatura
Incômodo: "falta um destaque"
Nome: Elemento-assinatura (signature element)
O que é: a única coisa memorável da tela, aquilo que se olha primeiro.
Por que melhora: uma tela com um ponto forte é lembrada; sem ele, parece igual a todas as outras.
Cada variação do preview mostra UMA opção, no lugar das doses:
Opção 1, Número-herói: o dado mais importante da tela, enorme, no topo.
CSS: .assinatura{font-size:56px;font-weight:700;letter-spacing:-.02em;line-height:1;font-variant-numeric:tabular-nums}
Opção 2, Faixa de cor: o cabeçalho da tela vira um bloco de cor com o título dentro.
CSS: .assinatura{background:linear-gradient(135deg,var(--acento, #4f46e5),var(--acento-2, #9333ea));color:#fff;border-radius:16px;padding:32px}
Opção 3, Barra de progresso: o andamento principal (meta, etapa, uso) como barra larga e colorida.
CSS: .assinatura{height:12px;border-radius:999px;background:linear-gradient(90deg,var(--acento, #4f46e5) var(--valor, 60%),var(--surface-1, #f4f5f7) 0)}
Passos:
1. Acrescente a classe `assinatura` ao elemento escolhido (esta é a única receita que cria classe).
2. Cole o CSS da opção no arquivo de estilo da tela.
3. Confirme que há um só `assinatura` na tela.
Doses: variação 1: Número-herói · variação 2: Faixa de cor · variação 3: Barra de progresso
```

- [ ] **Step 2: rodar os testes da área**

Rode: `cd <skill> && python3 -m unittest discover -s tests`
Esperado: `test_receita_traz_as_tres_doses` e `test_variavel_sempre_com_reserva` PASSAM;
`test_cardapio_aponta_para_arquivo_que_existe` ainda FALHA (faltam 4).

---

### Task 5: Receitas de "Letras e movimento" e o "Não sei"

**Arquivos:**
- Criar: `<skill>/references/tecnicas/contraste-tipografico.md`
- Criar: `<skill>/references/tecnicas/numeros-tabulares.md`
- Criar: `<skill>/references/tecnicas/movimento.md`
- Criar: `<skill>/references/tecnicas/nao-sei.md`

**Depende de:** Task 2

- [ ] **Step 1: escrever as quatro receitas**

```markdown
# Contraste tipográfico e escala modular
Incômodo: "letras sem personalidade"
Nome: Contraste tipográfico (font pairing) e escala modular (type scale)
O que é: uma fonte com caráter nos títulos e números, uma fonte neutra no texto, e tamanhos numa régua fixa.
Por que melhora: título com caráter e texto neutro dão personalidade sem atrapalhar a leitura.
Passos:
1. Se o projeto já carrega duas fontes, use a mais marcante nos títulos. Se carrega uma só, não baixe fonte nova:
   crie o contraste por peso (título 700, texto 400) e aperte o espaçamento das letras do título.
2. Título e número grande: fonte de título, `letter-spacing:-.02em`, `line-height:1.1`.
3. Texto corrido: fonte de texto, `line-height:1.5`.
4. Tamanhos só da régua: 12, 14, 16, 20, 28, 40.
CSS:
h1,h2,.numero{font-family:var(--fonte-titulo, inherit);font-weight:700;letter-spacing:-.02em;line-height:1.1}
body{font-family:var(--fonte-texto, system-ui, sans-serif);line-height:1.5}
Doses: leve: só peso 700 e letter-spacing nos títulos · média: todos os passos · forte: todos os passos, com o título principal em 40px
```

```markdown
# Números tabulares
Incômodo: "números bagunçados"
Nome: Números tabulares (tabular figures)
O que é: todo algarismo com a mesma largura, para valores alinharem em coluna como num extrato.
Por que melhora: com algarismos da mesma largura os valores alinham em coluna e dá para comparar de relance.
Passos:
1. Em toda célula, card ou lista que mostra valor, quantidade, data ou porcentagem: ative os números tabulares.
2. Coluna de número: alinhada à direita, cabeçalho também.
3. Unidade e moeda (R$, %, kg) menores e na cor de texto secundária.
CSS:
.valor,td.numero{font-variant-numeric:tabular-nums;text-align:right}
.unidade{font-size:.8em;color:var(--text-2, #6b7280)}
Doses: leve: só tabular-nums nos valores · média: todos os passos · forte: todos os passos e o valor principal de cada linha em peso 600
```

```markdown
# Movimento deliberado
Incômodo: "tá parado, sem vida"
Nome: Movimento deliberado (motion design, com easing e stagger)
O que é: poucas transições curtas, com aceleração natural (easing) e pequeno atraso entre itens (stagger).
Por que melhora: uma resposta curta ao clique e à entrada faz a tela parecer viva e mostra o que mudou.
Passos:
1. Em botão, link e card clicável: transição de 150ms em cor, sombra e transform.
2. Na entrada da tela: os blocos principais sobem 8px e aparecem em 400ms, cada um 60ms depois do anterior.
3. Nada de animação contínua (pulsar, girar) fora de indicador de carregamento.
4. Obrigatório: o bloco `prefers-reduced-motion` abaixo, que desliga tudo para quem pediu.
CSS:
.clicavel{transition:background-color .15s,box-shadow .15s,transform .15s cubic-bezier(0.16,1,0.3,1)}
.entra{animation:entra .4s cubic-bezier(0.16,1,0.3,1) both;animation-delay:calc(var(--i, 0) * 60ms)}
@keyframes entra{from{opacity:0;transform:translateY(8px)}}
@media (prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
Doses: leve: só a transição de 150ms nos clicáveis · média: todos os passos · forte: todos os passos, com entrada de 16px e 80ms entre itens
```

```markdown
# Não sei: as 3 mais comuns, uma por variação
Leia as três receitas abaixo (só estas) e traduza cada uma em três linhas (`Nome`, `O que é`, `Por que melhora`).
1. Respiro e escala de espaçamento: `respiro.md`
2. Elevação por tom: `elevacao-por-tom.md`
3. Hierarquia visual: `hierarquia-visual.md`
No pedido à `sw-frontend-mockup-preview`, mande as três: repita os campos `Técnica`, `Passos` e `CSS` para cada uma
e, no lugar de `Doses`, escreva: `Doses: uma técnica por variação, na dose média`.
```

- [ ] **Step 2: rodar a suíte da polish**

Rode: `cd <skill> && python3 -m unittest discover -s tests`
Esperado: 11 testes, todos PASSAM.

---

### Task 6: Nome único e indicação na de mockup

**Arquivos:**
- Alterar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/iterar.md` (via `<mockup>` e `make sync`)
- Alterar: `plugins/sw-frontend-mockup-preview/skills/sw-frontend-mockup-preview/references/tecnicas-de-design.md` (idem)
- Teste: `<mockup>/tests/test_skill_md.py`

**Depende de:** Task 5

- [ ] **Step 1: escrever o teste que falha, na classe `SkillMd`**

```python
    def test_indica_a_polish_e_usa_o_nome_elemento_assinatura(self):
        iterar = (RAIZ / "references" / "iterar.md").read_text(encoding="utf-8")
        glossario = (RAIZ / "references" / "tecnicas-de-design.md").read_text(encoding="utf-8")
        self.assertIn("sw-frontend-polish", iterar)
        self.assertIn("**Elemento-assinatura**", glossario)
        self.assertNotIn("**Signature element**", glossario)
```

- [ ] **Step 2: rodar e ver falhar**

Rode: `cd <mockup> && python3 -m unittest tests.test_skill_md -k elemento_assinatura`
Esperado: FALHA em `assertIn("sw-frontend-polish", iterar)`.

- [ ] **Step 3: aplicar as duas edições**

Em `references/iterar.md`, logo depois da tabela do vocabulário de refino, acrescentar:

```markdown
O usuário diz um incômodo numa **tela real que já existe** e não sabe o nome da técnica ("tá apertado", "cheio de
borda")? Indique a `sw-frontend-polish`, se instalada: ela traduz o incômodo e devolve o pedido pronto para cá.
```

Em `references/tecnicas-de-design.md`, trocar `- **Signature element** —` por `- **Elemento-assinatura** —`.

- [ ] **Step 4: rodar os testes da de mockup**

Rode: `cd <mockup> && python3 -m unittest discover -s tests`
Esperado: 211 testes, todos PASSAM.

---

### Task 7: Publicar (só com o sim do dono)

**Arquivos:**
- Criar: `plugins/sw-frontend-polish/` (gerado pelo `make sync`)
- Alterar: `CHANGELOG.md`
- Alterar: `README.md` e `.claude-plugin/marketplace.json` (pelo `make sync`, não à mão)

**Depende de:** Task 6

- [ ] **Step 1: sincronizar as duas skills**

```bash
find <skill> <mockup> -name __pycache__ -type d -exec rm -r {} +
make sync SKILL=sw-frontend-polish CATEGORY=design
make sync SKILL=sw-frontend-mockup-preview BUMP=minor
```

Antes, confira em `.claude-plugin/marketplace.json` a categoria que a `sw-frontend-mockup-preview` usa e passe a mesma
em `CATEGORY=`.

- [ ] **Step 2: registrar no CHANGELOG**

Logo depois do primeiro `### Adicionado` (ou criar a seção), a linha da `sw-frontend-polish` 0.1.0; logo depois do
primeiro `### Alterado`, a linha da `sw-frontend-mockup-preview` 0.12.0.

```markdown
- **sw-frontend-polish 0.1.0** — skill nova, ajudante da de mockup: você diz o incômodo ("tá apertado", "cheio de borda"), ela diz o nome da técnica de design, explica em português simples e aciona a `sw-frontend-mockup-preview` com a receita pronta.
- **sw-frontend-mockup-preview 0.12.0** — pedido vindo da `sw-frontend-polish`: as 3 variações viram 3 doses da mesma técnica (leve, média, forte), sem perguntar direção; o glossário passa a dizer "Elemento-assinatura".
```

- [ ] **Step 3: gate de segurança**

```bash
git add -A CHANGELOG.md README.md .claude-plugin plugins/sw-frontend-polish plugins/sw-frontend-mockup-preview docs/specs
grep -rln "claude-1000\|/home/\|/Users/" $(git diff --cached --name-only --diff-filter=d)
make check
```

Esperado: o `grep` não imprime nada e o `make check` passa. Commit e push só depois do sim do dono.

## Ajustes durante a execução

- **2026-12-22** — plano refeito depois da revisão do spec: a skill passou a traduzir o termo e mostrar uma simulação
  de antes e depois numa moldura pronta; a medição por comando e os pares de teste saíram.
- **2026-12-22** — plano refeito de novo: a polish virou ajudante e sempre aciona a `sw-frontend-mockup-preview`, que
  desenha 3 doses e aplica. A moldura de antes e depois saiu; as receitas ganharam `Doses`; a ligação na de mockup
  (`references/vindo-da-polish.md`, uma linha no `SKILL.md` e um teste) entrou na Task 1 e a suíte dela passou (210).
