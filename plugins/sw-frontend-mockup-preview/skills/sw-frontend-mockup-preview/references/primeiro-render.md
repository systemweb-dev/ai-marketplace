# O primeiro render

O que separa um mockup com acabamento de produto de um rascunho. Leia antes de escrever o markup (passo 4).

**Consistência com o app (princípio central).** O mockup deve refletir os mesmos
ícones, tokens, componentes e padrões que o app já usa — não versões parecidas.
Quando reaproveitar algo que já existe (um card, badge, ícone, bloco de
insights), espelhe o real, não improvise:

- **Ícones**: para libs SVG (Lucide, Heroicons, etc.), cole o SVG inline — não
  importe a lib — mas **extraia o SVG EXATO da lib instalada, não aproxime de
  memória** (paths/pontos mudam entre versões). Ex.: Lucide → leia
  `node_modules/lucide-<framework>/dist/esm/icons/<nome>.js` e copie `points`/`d`
  literalmente, com os atributos padrão (`stroke-width`, `linecap`/`linejoin`).
- **Blocos reaproveitados entre telas**: se um elemento já aparece em outra tela
  (ex.: o bloco de insights do feed), replique o mesmo desenho e rótulos na nova
  tela em vez de inventar um diferente.
- **Padrão de navegação**: descubra como o app realmente navega para a ação que
  está sendo desenhada (rota vs modal vs drawer) e reproduza isso. Se o "ver
  detalhe / ver todos" abre uma rota no app (ex.: `/x/:id/y`), simule uma
  **transição de página** no mockup — não um modal — e olhe a página real para
  copiar a estrutura (breadcrumb, header, listagem).
- **Múltiplos gatilhos → mesmo destino**: se há mais de um ponto de entrada para
  a mesma ação (um botão + um link "ver todos"), todos devem disparar o mesmo
  comportamento. Verifique essa consistência.
- **Sem redundância**: não repita a mesma informação várias vezes (ex.: o nome
  da entidade em breadcrumb + título + pill). Cabeçalho de detalhe = título +
  config + métricas, sem ecoar o nome.

**Qualidade do primeiro render (importante — o uso mostrou que isso falha por
padrão):**

- **Dimensione generoso desde o início.** Componente cortado/espremido frustra.
  Para cards num grid, prefira `minmax(~380-400px, 1fr)` (2-3 por linha, não 5
  apertados) e padding folgado. É mais fácil o usuário pedir "menor" do que
  perceber que estava grande demais.
- **Use dados realistas e estados variados**, não um único caso feliz. Renderize
  vários itens de exemplo cobrindo casos-limite: nome longo, estado inativo/erro,
  número baixo, texto que quebra. É isso que revela problemas de layout cedo.
- **Dashboard (modo operar):** se a tela é painel/admin/dados, compose a partir dos
  padrões de `references/layouts-dashboard.md` (shell, linha de KPI com hierarquia,
  grade de gráficos, tabela data-dense, densidade) — não invente a estrutura no dia.
- **Imagens reais quando ajudam.** Se o componente mostra foto (produto, avatar, capa,
  banner), não deixe só um retângulo cinza — puxe de um serviço **público** de placeholder,
  que deixa o mockup muito mais fiel:
  - **Fotos**: `https://picsum.photos/seed/<algo>/400/300` (Lorem Picsum — o `seed` mantém
    a mesma imagem entre reloads, evitando "piscar" diferente a cada refresh).
  - **Avatares**: `https://i.pravatar.cc/80?img=<n>` ou DiceBear.
  - **Caixa simples com rótulo**: `https://placehold.co/400x300`.
  Hotlink direto já funciona (online). Se precisar que rode **offline** ou que as imagens
  **apareçam nas fotos do passe de polimento**, baixe pro dir do mockup
  (`curl -o img/p1.jpg "<url>"`) e referencie local. Nunca use imagens com direitos/privadas.
- **Fuja do visual genérico de IA.** Além do catálogo de `references/piso-e-recusas.md`,
  reconheça os três defaults que IA produz independente do assunto: (1) fundo creme + serifa
  de alto contraste + acento terracota; (2) fundo quase-preto + um único acento verde-ácido
  ou vermelhão; (3) layout "jornal", com fios finos, raio zero e colunas densas; (4) slate +
  azul-500 + Inter — os tokens de exemplo do próprio harness. São legítimos quando o brief pede — viram clichê quando aparecem sozinhos. Onde o eixo está livre, faça uma
  escolha específica para ESTE caso, vinda do mundo do assunto. O objetivo é parecer
  projetado, não gerado.
- **Dados críveis, não "Jane Doe".** Nome, empresa e e-mail do lugar e do setor; números
  bagunçados como os reais (`47,2%`, `R$ 1.847,30`), nunca `99,99%` ou `1234567`.

**Variações que diferem de verdade.** Cada variação escolhe **um eixo primário diferente**,
dentro da trava de identidade (passo 2b):

| Eixo | O que muda |
|---|---|
| **Hierarquia** | qual elemento comanda o olho |
| **Topologia** | empilhado, lado a lado, grade, assimétrico, sobreposto |
| **Sistema tipográfico** | lógica do par, razão da escala, caixa e peso — com as fontes disponíveis |
| **Estratégia de cor** | qual papel da paleta carrega a superfície: contida, comprometida, paleta inteira, encharcada |
| **Densidade** | mínima, confortável, densa |
| **Decomposição** | juntar, separar, revelar aos poucos |

Uma variação por eixo: com 3, três eixos diferentes — a mesma marca vista de três ângulos;
com 5, cinco dos seis. Três variações "mais compactas" é fracasso. Com **1** variação não há
comparação: escolha o eixo que o pedido mais pede, e o resto é refino (passo 6).

**Teste do olhar semicerrado**, antes de servir: (1) compare cada variação com a trava —
paleta, voz tipográfica ou retórica que vazou é variação que atravessou para "nova direção"
sem querer: refaça; (2) confirme três eixos diferentes; (3) as três frases de `data-desc`,
lado a lado, não podem rimar; (4) a pergunta mais barata de todas: **"eu produziria isto para
qualquer pedido parecido?"** — se sim, é o default, não uma escolha: refaça a parte que é
default. No modo *nova direção*, dê a cada variação um rótulo de família próprio — rótulos
intercambiáveis significam refazer.

**Ao montar/servir o mockup:**
- [ ] **Tokens REAIS** do projeto (cores/espaçamento/fonte extraídos), não aproximados de memória?
- [ ] **Ícones** colados do `node_modules` (SVG exato da versão instalada), não desenhados de cabeça?
- [ ] **Declarou a leitura do pedido** (uma linha, com o modo) antes de gerar?
- [ ] **Sem design system:** trocou os tokens de exemplo do harness por uma paleta e um par de
      fontes por variação (nova direção)? E ofereceu registrar a escolhida no `DESIGN.md`?
- [ ] **Variações em abas** (`data-title`/`data-desc`, uma por vez), não empilhadas verticalmente?
- [ ] **Três eixos primários diferentes**, dentro da trava de identidade (a não ser que o
      usuário tenha pedido nova direção)?
- [ ] **Detector rodado** (passo 4b) e sem falha? Exceção declarada no HTML, não calada?
- [ ] **Knobs** onde o usuário poderia dizer "um pouco mais..." (composição média ou grande)?
- [ ] **Dashboard:** se o alvo é painel/tela de dados, usou os padrões de
      `references/layouts-dashboard.md` (e não inventou a estrutura no dia)?
- [ ] **Movimento:** se a tela tem animação, ela segue o catálogo
      (`references/animacoes.md`) — durações, curvas, guard?
- [ ] **Responsivo** com `@container` e conferido no **mobile** (toggle 📱), não só desktop?
- [ ] **Porta e PID** lidos da saída do `serve.py` (não assumiu 8765)?
- [ ] **Leu `.mockup/comentarios.json` e `.mockup/escolha.json`** antes de responder a cada
      turno de iteração?
- [ ] **Toda ação com destino** (tela, gaveta, modal, aba ou toast de próxima tela), 1 nível?
- [ ] **Passe de polimento** (passo 5b): `checar.py` saiu 0 e as fotos foram olhadas antes de entregar a URL?

**Antes de escrever o markup, leia `references/piso-e-recusas.md`.** Ele traz o que
verificar no resultado (contraste, estados, medida de linha, superfícies do navegador,
cópia) e o que recusar por ser padrão de categoria (cards iguais como estrutura, texto em
gradiente, borda colorida lateral, emoji como ícone, dados "Jane Doe", travessão no texto de
interface...). O brief vence qualquer recusa; o eixo livre, não.

**Responsivo de verdade (novo).** O canvas (`.hz-frame`) é um *container* CSS.
Escreva os breakpoints com `@container (max-width: 480px) { … }` (não `@media`) —
assim o toggle 📱/💻/🖥 da barra dispara os breakpoints **ao vivo**. Prefira layouts
intrínsecos (`auto-fit`/`minmax(min(100%, 380px), 1fr)`, `flex-wrap`, `clamp`) pra
refluir limpo. **Confira no mobile antes de entregar**, não só no desktop.
