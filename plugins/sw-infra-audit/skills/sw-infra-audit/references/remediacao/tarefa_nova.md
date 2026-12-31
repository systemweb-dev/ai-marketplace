---
regra: tarefa_nova
titulo: Tarefa agendada nova ou alterada
severidade_padrao: low
---

## Por que importa

O servidor roda este arquivo sozinho, muitas vezes com poder total. Um invasor usa isso para voltar mesmo depois de a
senha ser trocada. Atualização do sistema também muda estes arquivos.

## Como resolver

1. Abra o arquivo no servidor e veja que programa ele roda.
2. Se foi você, ou uma atualização do sistema, conte à skill: ela para de avisar.
3. Se ninguém reconhece, guarde uma cópia, tire o arquivo do lugar e olhe também o programa que ele chamava.

## Como confirmar

O arquivo não está mais na pasta, ou voltou ao conteúdo de antes. O aviso some na auditoria seguinte.

## Quando NÃO fazer

Não apague o arquivo sem guardar uma cópia: ela mostra o que o invasor fez.
