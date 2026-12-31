---
regra: arquivo_a_conferir
titulo: Confira se o site entregou arquivo secreto
severidade_padrao: low
---

## Por que importa

O site respondeu com sucesso, mas o log não mostra o conteúdo. Muitos sites devolvem uma página comum para
qualquer endereço. Se for o arquivo de verdade, as senhas e chaves dele vazaram.

## Como resolver

1. Abra o endereço do arquivo no site, numa janela anônima, e veja o que aparece.
2. Se for uma página comum, conte à skill que foi alarme falso: ela para de avisar enquanto a resposta for do mesmo
   tamanho.
3. Se for o arquivo, troque as senhas e chaves que estão nele, bloqueie o endereço e tire o arquivo da pasta pública.

## Como confirmar

O endereço responde "não encontrado" ou mostra só uma página comum do site.

## Quando NÃO fazer

Não marque como alarme falso sem ter aberto o endereço.
