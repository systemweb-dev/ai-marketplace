---
titulo: sw-infra-audit: estão tentando entrar?
slug: 2026-12-30-sw-infra-audit-estao-tentando-entrar
criado: 2026-12-30
estado: aprovado
tipo: mapa
---

# Mapa — sw-infra-audit: estão tentando entrar?

**Objetivo geral:** o relatório ganha a parte "Estão tentando entrar?", que diz quem tentou invadir, se alguém conseguiu e o que fazer, juntando servidores, sites e sinais de que já entraram.

## Fatias

| # | Fatia | Entrega | Depende de | Estado | Dossiê | Impacto |
|---|---|---|---|---|---|---|
| 1 | Servidores | A parte nova no relatório, com as tentativas de entrar por SSH, a entrada que deu certo depois de várias erradas e se o SSH está bem fechado | nada | concluido | [2026-12-30-sw-infra-audit-tentativas-de-entrar-nos-servidores](../2026-12-30-sw-infra-audit-tentativas-de-entrar-nos-servidores/spec.md) | |
| 2 | Sites | Site que entregou arquivo secreto a quem pediu, com a contagem de quem só procurou | 1 | concluido | [2026-12-31-sw-infra-audit-arquivo-secreto-nos-sites](../2026-12-31-sw-infra-audit-arquivo-secreto-nos-sites/spec.md) | |
| 3 | Sinais de que já entraram | Container, tarefa agendada, chave de acesso ou porta que não existiam na auditoria anterior | 1 | concluido | [2026-12-31-sw-infra-audit-sinais-de-que-ja-entraram](../2026-12-31-sw-infra-audit-sinais-de-que-ja-entraram/spec.md) | |
| 4 | Login nos sites | Quem entrou num site depois de muitos erros de senha, só onde o log permite saber | 2 | a fazer | | saiu da fatia 2: o log nem sempre separa erro de acerto |

## Decisões que valem para todas as fatias

- Uma parte única no relatório para as três fontes.
- Só vira item o que pede uma ação do dono, sempre com: quem foi, o que aconteceu, o que pode acontecer, como resolver e como conferir. A dica é ligada ao que foi achado, nunca conselho genérico.
- Sem invasão, o resto cabe em uma linha de resumo, sem lista de endereços.
- O que não pôde ser verificado é dito. A parte nunca afirma que ninguém entrou sem ter lido a fonte.
- Continua só leitura: a skill não bloqueia endereço nem muda configuração.
- É um retrato do momento da auditoria, não um alarme.

## Fora do mapa

- Bloqueio de endereço, alarme em tempo real e instalação de ferramenta de proteção.
- Ler o que o CrowdSec ou ferramenta parecida já bloqueou: já dá para citar a ferramenta (fatia 2 do mapa das ferramentas citadas).

## Revisões do spec

- **2026-12-31** — Login nos sites saiu da fatia 2 e virou a fatia 4, por escolha do dono: o log nem sempre diz se a senha estava certa.
