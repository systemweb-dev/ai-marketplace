# Visual moderno: o piso e o catálogo

O que faz um mockup parecer de 2026, tirado de uma galeria de 50 estilos marcados um a um (38 aprovados, 5
recusados). Vale nos três níveis do passo 3: em **Manter o padrão**, só o piso (as cores e fontes do projeto ficam);
em **Modernizar** e **Direção nova**, o piso e o catálogo.

## O piso (vale sempre)

1. **Respiro.** 24 px dentro dos cards, 16 a 24 px entre blocos, linha de tabela com pelo menos 44 px, título de
   seção com 24 px acima. Tela "colada" foi a recusa mais repetida, inclusive em tela densa de dados: a densidade
   vem de mostrar o que importa, não de apertar. Faltou lugar? Corte uma coluna ou um bloco, não o espaço.
2. **Um destaque visual por tela.** Algo para ver, não só texto e caixa: gráfico que conta a história, mapa,
   ilustração em SVG, o produto desenhado, celulares do app, cartão 3D. Tela que é só lista de texto com
   cabeçalho foi recusada; a mesma lista ao lado de um mapa ou de um gráfico foi aprovada.
3. **Separe por tom, não por contorno.** O bloco se separa do fundo por um tom de superfície acima, sombra suave e
   espaço. Contorno de 1px em botão secundário, filtro, busca, etiqueta e card **ao mesmo tempo**, em tela clara sem
   destaque visual, é a "borda de IA" que o dono apontou: um mundo de caixas cinzas. A borda fica onde tem função:
   campo, divisão de tabela, foco e o fio sutil do tema escuro.

   ```css
   /* recusado: contorno em tudo */
   .card { border: 1px solid #e5e7eb; border-radius: 8px; padding: 12px; }
   /* aprovado: tom acima e respiro */
   .card { background: var(--surface-2); border-radius: 16px; padding: 24px; }
   ```
4. **Cor com personalidade.** Gradiente vivo, blocos de cor chapada, escuro com brilho no que é interativo,
   pastel alegre: tudo aprovado. O recusado é o cinza em tudo com um azul tímido. O acento aparece pouco e com
   propósito; o fundo pode ser cor de verdade.
5. **Profundidade e toque.** Superfície que parece material (vidro sobre algo colorido, clay inflado, metal
   escovado, sombra dura do neo-brutalismo) dá vida. Clay foi aprovado com "dá para ir mais longe": quando escolher
   um estilo de toque, vá até o fim dele.
6. **O estilo levado a sério.** A versão tímida de um estilo é o que parece genérico. Escolheu Y2K, é cromado e
   ácido; escolheu luxo, é preto profundo e dourado contido.

**Recusado também:** tela de leitura quase só texto (documentação, blog) quando o pedido é tela de produto, e
geometria fria de cartaz (Bauhaus) em tela que precisa ser usada.

## Catálogo por tipo de tela (só estilos aprovados)

Ponto de partida, não fantasia: adapte ao assunto e declare paleta e fontes na variação. As 3 variações saem de
linhas diferentes da tabela.

| Tela | Estilos |
|---|---|
| Painel, admin, dados | monocromático de alto contraste · analytics com data-viz rica · material dinâmico · escuro premium · ferramenta de dev escura · uma cor só em tons · kanban colorido |
| Lista, CRM, tabela | planilha moderna (com respiro) · mapa protagonista ao lado da lista · corporativo limpo sem contorno em tudo |
| Landing, venda | gradiente em malha · tipografia gigante com o produto desenhado · aurora escura · ácido/Y2K · luxo preto e dourado |
| App de consumo | lúdico pastel · clay/3D · iridescente pastel · ilustrado e amigável · aventura ao ar livre · vidro sobre gradiente |
| Busca, comando | paleta de comando no centro sobre o app esmaecido |
| Marca com atitude | neo-brutalismo · blocos de cor · Memphis · retrô anos 70 · cyberpunk neon · pixel art · terminal retrô |
| Calmo, saúde, cuidado | clínica calma (verde-água, muito branco) · minimalismo japonês · orgânico terroso |

## Receitas de token dos mais usados

- **Escuro premium:** superfícies `#0b0b10` / `#14141b` / `#1d1d26` (nunca preto puro); texto `#ededf0` e
  `#9a9aa3`; fio `rgba(255,255,255,.08)`; um acento vivo (lima, violeta, ciano) com brilho só no que é clicável
  (`box-shadow: 0 0 16px <acento>55`); gráfico grande como destaque.
- **Gradiente em malha / aurora:** 3 ou 4 manchas de cor em `radial-gradient` sobrepostas, com `filter: blur(60px)`
  atrás do conteúdo; título grande, podendo ter gradiente no texto (é o estilo; fora dele, não); cartões de vidro
  ou superfície escura por cima.
- **Vidro:** só sobre fundo com cor ou imagem: `background: rgba(255,255,255,.14)`,
  `backdrop-filter: blur(18px) saturate(1.3)`, fio `rgba(255,255,255,.18)`. Vidro sobre fundo liso é enfeite.
- **Clay/3D:** fundo pastel; raio 24 a 32; duas sombras externas (clara em cima à esquerda, escura embaixo à
  direita) e uma interna suave; botões como pílulas infladas; um objeto 3D (cartão, pote) como destaque.
- **Neo-brutalismo / blocos de cor:** borda 2px na cor escura da paleta, sombra `4px 4px 0` sem desfoque, 2 ou 3
  cores saturadas chapadas, título pesado; declare `<!-- detector: ignorar sombra-dura (estilo neo-brutalista) -->`.
- **Lúdico pastel / ilustrado:** raio 20+, cores pastel vivas por categoria, ilustração ou mascote em SVG,
  botões grandes e arredondados, números em destaque (sequência, metas).
- **Monocromático alto contraste:** preto quase puro e branco, grid rígido, fonte geométrica, cor só no status
  (verde, vermelho); o gráfico de linha fino é o destaque.
- **Uma cor só em tons:** a interface inteira em 6 a 8 tons de um matiz (do quase branco ao profundo); o tom mais
  forte só na ação principal e no destaque.

O detector avisa (não reprova) gradiente no texto, sombra dura e brilho: num desses estilos, são a escolha.
