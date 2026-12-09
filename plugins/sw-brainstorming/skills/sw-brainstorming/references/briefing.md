# Briefing

Lido pela `sw-brainstorming` quando o usuário aceita gerar o Briefing.

Depois do spec aprovado, **ofereça via `AskUserQuestion`** (Sim / Não):
*"Quer que eu gere um Briefing desse desenvolvimento, pra apresentar a pessoas
não-técnicas (cliente, gestor, stakeholder)?"*

Se **sim**, conduza as escolhas — **todas via `AskUserQuestion`** — nesta ordem:

**a) Campos (analise o spec primeiro).** Leia o spec e proponha os campos que fazem sentido
pra ESTE projeto — não uma lista fixa. A **base entra sempre**: *O que é · Problema que
resolve · O que muda na prática · Principais entregas*. Ofereça os **extras** como opções
selecionáveis (multiSelect), sugerindo os mais relevantes ao spec:
- **Fases / prazo em alto nível**
- **Benefício em número** (métrica de impacto: menos chamados, checkout mais rápido…)
- **Público-alvo / persona**
- **Fora de escopo** (o que NÃO entra agora — alinha expectativa)
- **Custo / prazo simplificado** (esforço em alto nível: pequeno/médio/grande ou faixa)
- **Por que foi assim** (decisões da exploração: alternativas consideradas + motivo da escolha,
  em linguagem de negócio) — sugira este campo **quando o modo exploração rodou**

**b) Formato** (multiSelect — pode mais de um):
- **Markdown** — `...-briefing.md` ao lado do spec.
- **One-pager HTML** — página única estilizada (bonita, pra mostrar/enviar/imprimir).
- **Slides** — markdown de slides (Marp) pra reunião.
- **PDF** — gerado a partir do HTML (headless Chromium / print-to-PDF). Se não houver browser
  disponível, entregue o HTML e avise.

**c) Logomarca** (Sim / Não): *"Tem uma logomarca pra incluir?"*. Se **sim**, peça o
**caminho da imagem**, **embuta** no resultado (base64 no HTML/PDF pra ficar self-contained) e
posicione no topo; grave a referência certinho. Se **não**, siga sem logo.

**Conteúdo e regras:**
- **Tom neutro explicativo** (padrão): claro e honesto, sem vender.
- **Zero jargão** (nada de "endpoint", "schema", "deploy", "API"); analogia quando ajudar.
- **Curto** — cabe numa página; escaneável.
- Foco em **valor**, não em implementação. O **spec técnico continua a fonte da verdade** —
  o Briefing é complemento.
- Salve **dentro do dossiê**, como `briefing.{md,html,pdf}` — ao lado do `spec.md`.
