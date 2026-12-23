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
- A parte pedida **já tem** `data-parte` (o usuário pediu mais versões dela): não crie outra parte. Mantenha o
  mesmo `data-parte` e continue a numeração (`data-versao` 5, 6, 7…), sem repetir o visual das que já existem.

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
