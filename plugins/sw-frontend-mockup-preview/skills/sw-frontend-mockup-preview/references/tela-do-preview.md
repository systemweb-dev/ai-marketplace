# A tela do preview

O que a casca do harness oferece, para citar ao usuário, e os knobs. Lida no passo 4.

- **Não mexa na chrome do harness** — barra, painel lateral, knobs, comentários e detector
  já vêm prontos. O tema abre no escolhido no passo 3; o usuário alterna no próprio canvas.
  O que a tela oferece, para você saber citar ao usuário:
  - **Barra (uma linha):** abas das variações · larguras 📱 390 / tablet 768 / desktop 1280 / **largura total**
    (o padrão: sem margem, moldura nem padding, de borda a borda; um componente isolado traz o próprio respiro) · tema · menu **⋯** com **Comparar** (cada coluna é um
    container próprio, então `@container` vale por coluna), **Largura livre** (arrasta a borda do canvas e mostra
    os px), **Editar** e o selo do **Detector**; o ponto no ⋯ mostra o estado do detector · painel (abre fechado
    na primeira visita e lembra a escolha).
  - **Painel lateral:** no topo, fixos, a variação em foco (título, trade-off e **Seguir com
    esta**). Embaixo, abas com contador, uma por vez: **Ajustes** (knobs, com Restaurar; com 2+ telas, também **Telas do fluxo**, miniaturas que pulam direto para cada estado; `data-tom="erro"`/`"ok"` na tela pinta a miniatura de vermelho ou verde). O **Seguir com esta** fica fixo no rodapé do painel,
    **Direção** (paleta e fontes lidas do CSS já renderizado, e dois campos, **Título** e
    **Corpo**, que aceitam **qualquer família do Google Fonts** e carregam na hora), **Notas**
    (os pedidos), **Partes** (as versões de cada parte e as correções gravadas) e **Detector** (clicar num achado rola o canvas até o elemento e o
    destaca). No comparar, clicar numa coluna a põe em foco e o painel mostra só ela.
  - **Editar na tela:** com **Editar** ligado, clicar numa parte abre a janela. **Redesenhar** (Mudar a disposição,
    Mudar o visual, Mudar os dois, em 1, 3 ou 5 versões) e os incômodos marcados "agente" em **Corrigir** viram
    pedido na aba Notas e saem no **Aplicar tudo**. Os incômodos marcados "na hora" a própria tela resolve: mostra
    o nome da técnica, o que ela faz e a correção já aplicada no lugar, e **Usar esta** grava no
    `index.html`, sem passar pelo agente. **Tela toda** troca o alvo para a variação inteira. O pedido escrito e
    o **Remover** continuam no rodapé da janela.
  - **Versões e correções:** na aba **Partes**, cada parte redesenhada aparece com os botões das versões (a 1 é
    a original) e **Usar esta**; cada correção gravada aparece com **Desfazer**. Correção cuja parte o agente
    reescreveu mostra "perdeu o alvo".
    Parte com versões novas e ainda sem escolha abre mostrando a primeira versão nova, com a aba Partes aberta.
  - **Fila e escuta:** na aba Notas, cada pedido mostra o estado (na fila, aplicando…, ✓ feito) e o rodapé tem
    **Aplicar tudo (n)**, o selo **● ouvindo** / **○ ninguém ouvindo** e, depois de um lote, **Desfazer**.
  - **Atalhos:** ← → variação · C comparar · 1-4 largura · L livre · K editar · T tema · P painel.
- **Fontes.** Os campos Título e Corpo pedem a família ao Google Fonts na hora: qualquer
  nome que exista lá funciona, sem configurar nada. **Título** troca `h1`-`h6` e o que tiver
  `data-titulo`; **Corpo** troca o resto e mantém os títulos. Marque com `data-titulo` o texto
  de display que não é heading (um número-herói, por exemplo), senão ele segue o corpo. Para
  screenshot: `?font=<corpo>&font-titulo=<título>` (espaço vira `+`).
- **Estado na URL.** Cada clique reescreve a URL. O live-reload recarrega a mesma URL, então o
  usuário não perde aba, largura, fontes nem knobs a cada edição sua, e a URL copiada abre
  exatamente o que ele está vendo.

**Knobs (ajuste ao vivo).** Cada variação pode declarar de 0 a 4 knobs em `data-knobs`, e o
harness desenha os controles na barra — o usuário ajusta **sem gerar de novo**. Exponha o eixo
que você escolheu: quando o usuário pode razoavelmente dizer "um pouco mais apertado" ou "um
toque a mais de acento" sem querer outra geração, isso é um knob.

| Peso visual da variação | Knobs |
|---|---|
| folha (botão, ícone, título solto) | 0 |
| composição pequena (card simples, campo com rótulo) | 0 a 1 |
| composição média (seção, navegação) | cerca de 2 |
| composição grande (hero, tela inteira) | 2 a 4 |

Três tipos: `range` vira a variável `--k-<id>` (escreva `var(--k-acento, .5)`), `steps` vira o
atributo `data-k-<id>` (escreva `.variation[data-k-densidade="compacta"] .x {...}`) e `toggle`
vira `--k-<id>` (0 ou 1) mais o atributo quando ligado. O formato exato está no comentário do
harness. Cada variação guarda os próprios valores ao trocar de aba. `?v=2&k=acento:0.8` abre
direto num estado (útil no passo 5b) — o `?k=` vale para a variação **ativa**, então combine com
`?v=`. Valor fora do mínimo/máximo é limitado, e opção fora da lista volta ao padrão.

O servidor também responde o detector, os comentários e a escolha da tela (passos 6 e 6b).
Aberto direto como arquivo, sem o `serve.py`, o preview funciona, mas **Editar** e
**Seguir com esta** ficam desligados. Se ele acessa de outra
máquina, ofereça `http://<ip-ou-host>:<porta>/` (escuta em 0.0.0.0).

O script **escolhe sozinho uma porta livre** (a partir de 8765) e imprime duas
linhas legíveis por máquina, além das humanas:

```
MOCKUP_PREVIEW_URL=http://localhost:<porta>/
MOCKUP_PREVIEW_PID=<pid>
```

Leia a porta real dessa saída (não assuma 8765 — pode haver outro preview
rodando) e **guarde o PID** para encerrar de forma confiável no passo 9 (em vez
de `pkill -f`, que é frágil). Passe a URL ao usuário.
