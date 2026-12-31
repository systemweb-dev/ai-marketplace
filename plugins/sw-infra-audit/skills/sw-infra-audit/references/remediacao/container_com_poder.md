---
regra: container_com_poder
titulo: Container ganhou poder sobre o servidor
severidade_padrao: low
---

## Por que importa

Quem controla este container controla o servidor inteiro. Ferramenta de monitoramento e proxy costumam pedir isso; um
programa comum, não.

## Como resolver

1. Confira quem publicou este container e se ele precisa mesmo deste poder.
2. Se foi você, conte à skill: ela para de avisar.
3. Se ninguém reconhece, pare o container, guarde a imagem para análise e troque as senhas que estavam no servidor.

## Como confirmar

O container não existe mais, ou roda sem o poder listado acima.

## Quando NÃO fazer

Não remova sem saber o que é: o proxy de entrada pode depender disso, e os sites sairiam do ar.
