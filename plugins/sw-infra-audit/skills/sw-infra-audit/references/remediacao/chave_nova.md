---
regra: chave_nova
titulo: Chave de acesso nova no servidor
severidade_padrao: low
---

## Por que importa

Quem tem a chave entra no servidor sem senha, quando quiser. Deixar uma chave é o jeito mais comum de um invasor garantir a volta.

## Como resolver

1. Pergunte a quem cuida do servidor se alguém incluiu esta chave.
2. Se foi alguém seu, conte à skill que foi você: ela para de avisar.
3. Se ninguém reconhece, apague a linha da chave no arquivo de chaves da conta, troque as senhas do servidor e procure
   outras mudanças da mesma época.

## Como confirmar

Rode `ssh-keygen -l -f ~/.ssh/authorized_keys` na conta: o código da chave não aparece mais.

## Quando NÃO fazer

Não apague a chave sem conferir se é a que você mesmo usa: você perderia o acesso ao servidor.
