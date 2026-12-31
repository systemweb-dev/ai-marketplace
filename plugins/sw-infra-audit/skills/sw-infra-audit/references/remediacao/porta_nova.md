---
regra: porta_nova
titulo: Porta nova aberta para fora
severidade_padrao: low
---

## Por que importa

Uma porta aberta aceita conexão de outras máquinas. Pode ser um programa seu, ou uma entrada deixada por um invasor. O
firewall pode estar barrando a porta por fora: a leitura não vê isso.

## Como resolver

1. Veja que programa abriu a porta, com `ss -ltnp` como root.
2. Se é um programa seu, conte à skill que foi você. Se ele não precisa ser acessado de fora, deixe-o só na rede interna.
3. Se ninguém reconhece, pare o programa e descubra quem o instalou.

## Como confirmar

Rode `ss -ltnp`: a porta não aparece mais, ou aparece só em `127.0.0.1`.

## Quando NÃO fazer

Não feche a porta 22 nem a do seu acesso remoto sem ter outra forma de entrar.
