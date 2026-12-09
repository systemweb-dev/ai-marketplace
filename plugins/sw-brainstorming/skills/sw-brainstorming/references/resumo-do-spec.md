# Resumo do spec

Lido pela `sw-brainstorming` quando o usuário pede **Resumir** no gate do spec.

É a opção **Resumir** do gate de revisão, ou o pedido do usuário a qualquer momento depois de o
spec existir. Serve para decidir sem abrir o documento, então vem **antes** da aprovação; quem
precisa de linguagem de negócio usa o Briefing.

Releia o `spec.md` do disco e mostre o resumo em **mensagem normal no chat, nunca dentro do
`AskUserQuestion`**: aquele campo só comporta poucas linhas, e é assim que um resumo vira duas
frases. Só depois da mensagem venha o menu do gate.

**Tamanho:** 30 a 50 linhas; spec longo pode chegar a 80, e só spec muito pequeno fica abaixo de 30.
Use estes títulos, sem pular nenhum (o que não se aplica diz isso em uma linha):

- **Problema e objetivo:** a dor real, para quem é e a medida que diz que resolveu.
- **Como vai funcionar:** a abordagem escolhida e o fluxo principal, em passos numerados.
- **O que muda:** por parte do sistema, os arquivos ou módulos, dados e comportamentos afetados.
- **O que entra e o que fica de fora:** duas listas, com os itens do spec.
- **Decisões:** uma linha por decisão, no formato `decisão: motivo; descartado: alternativa`.
- **Riscos e suposições:** o que pode derrubar o design e como validar cada um.
- **Em aberto:** o que ainda depende de alguém, e de quem.

**Detalhe concreto:** cite os nomes, valores e limites que estão no spec. "Melhora a validação" não
serve; "`spec_check.py` recusa spec sem não-objetivos" serve. Linha que caberia em qualquer spec
deve ser reescrita ou cortada.

- Tudo sai do arquivo: nada que não esteja no spec entra no resumo. Se notar lacuna ao resumir,
  aponte separadamente e pergunte se ajusta o spec.
- Não grave arquivo, a menos que o usuário peça: uma segunda versão do spec fica velha sozinha.

O resumo do **plano** é oferecido pela `sw-plan`, no gate de aprovação, porque o plano só existe
depois desta skill terminar.
