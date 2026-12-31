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
| 2 | Sites | Quem procura arquivo secreto, varre o site ou insiste no login, com destaque para a tentativa que recebeu resposta de sucesso | 1 | a fazer | | |
| 3 | Sinais de que já entraram | Container, tarefa agendada, chave de acesso ou porta que não existiam na auditoria anterior | 1 | a fazer | | |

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
