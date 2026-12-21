# Direção e identidade

O detalhe dos passos 1b e 2b.

**Refinando uma tela que já existe?** Se o pedido não deixa claro o que manter, inclua no mesmo
menu do passo 3 a pergunta **"o que preservar?"** (a estrutura, a cópia, a paleta, a
tipografia...). Refinar preserva; redesenhar substitui — e o pior resultado é o meio-termo:
polir um visual que o usuário queria trocar.

**Modo didático** *(opcional)*: se o usuário pedir para entender as escolhas ("me explica",
"por que isso?", "modo didático"), anexe a cada decisão uma dica curta com o nome da técnica,
tirada de `references/tecnicas-de-design.md`, no formato de lá. Uma dica por decisão, não um parágrafo. Sem o pedido, vá direto ao ponto.

**Três níveis de mudança** (pergunta 2 do passo 3; "mesma identidade" é o Manter, "nova direção" é o Direção nova):
- **Manter o padrão** *(sugerido quando o projeto tem padrão)*: varia a expressão dentro da trava. Fonte, cor e
  estética do projeto ficam; o piso de `references/visual-moderno.md` (respiro, destaque visual, tom em vez de
  contorno) vale mesmo assim: manter a marca não é manter o acabamento datado.
- **Modernizar mantendo a marca**: ficam a cor principal, o logo e o nome; tipografia, superfícies, raios,
  espaçamento e componentes ganham estilo atual, com o catálogo de `references/visual-moderno.md`. Lado a lado com a
  tela de hoje, é a mesma marca dois anos depois.
- **Direção nova**: com o pedido explícito ("refaz do zero", "algo completamente diferente", "muda tudo") ou sem
  design system (passo 2). Cada variação parte de um **referente concreto do mundo** do assunto e de uma linha
  diferente do catálogo de `references/visual-moderno.md`, com paleta e fontes declaradas na própria variação.

**Pedido no meio do caminho:** "faz diferente", "deixa mais moderno", "tá datado", "tá sem graça" sobre um projeto
com padrão não é "refaz do zero": ofereça via `AskUserQuestion` subir para **Modernizar mantendo a marca** (ou
**Direção nova**), em vez de gerar mais três variações presas ao visual de hoje.
