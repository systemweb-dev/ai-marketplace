---
titulo: sw-auto-test melhorias de diagnostico e apoio
slug: 2026-12-18-sw-auto-test-melhorias-de-diagnostico-e-apoio
criado: 2026-12-18
estado: concluido
tipo: mapa
---

# Mapa — sw-auto-test melhorias de diagnostico e apoio

**Objetivo geral:** o diagnóstico da sw-auto-test não deixa relatório dentro do projeto, erra menos, diz que tipo
de teste cada arquivo é mesmo num `tests/` sem subpastas, cobre várias pastas numa rodada, e a skill recomenda
as bibliotecas de apoio certas para a stack (Mockery e afins) [usuário].

## Fatias

| # | Fatia | Entrega | Depende de | Estado | Dossiê | Impacto |
|---|---|---|---|---|---|---|
| 1 | Relatório fora do projeto | `test-health-report.md` deixa de ir para a raiz do projeto; sem risco de vazar para o repo | — | concluido | [2026-12-18-sw-auto-test-relatorio-fora-do-projeto](../2026-12-18-sw-auto-test-relatorio-fora-do-projeto/spec.md) | |
| 2 | Menos falso positivo | `def test_` dentro de string não conta como teste; `skipUnless`/`skipIf` condicional não é "teste desligado" | — | concluido | [2026-12-18-sw-auto-test-menos-falso-positivo](../2026-12-18-sw-auto-test-menos-falso-positivo/spec.md) | |
| 3 | Tipo pelo conteúdo e pastas | num `tests/` plano, unit ou integração pelo que o teste usa; o relatório sugere a organização por pasta | 2 | concluido | [2026-12-18-sw-auto-test-tipo-pelo-conteudo-e-pastas](../2026-12-18-sw-auto-test-tipo-pelo-conteudo-e-pastas/spec.md) | |
| 4 | Várias pastas numa rodada | um diagnóstico cobre mais de um escopo e sai num relatório só | 1 | concluido | [2026-12-18-sw-auto-test-varias-pastas-numa-rodada](../2026-12-18-sw-auto-test-varias-pastas-numa-rodada/spec.md) | resolvido: vários pacotes numa rodada saem num relatório só |
| 5 | Bibliotecas de apoio | a skill analisa o manifesto e recomenda pacotes de teste da stack (Mockery, faker, freezegun, testcontainers…), sem instalar sem o sim | — | concluido | [2026-12-18-sw-auto-test-bibliotecas-de-apoio](../2026-12-18-sw-auto-test-bibliotecas-de-apoio/spec.md) | |

## Decisões que valem para todas as fatias

- Nada é gravado dentro do projeto além dos testes que o usuário pediu; artefatos da skill ficam no git-dir ou no temp [usuário].
- Nada é instalado sem o sim explícito do usuário (regra que a skill já tem) [usuário].
- Cada fatia termina com testes na suíte da própria skill e é publicada sozinha.
- O `test-health-report.md` mora na pasta de trabalho da skill (`<git-dir>/sw-auto-test` ou temp), nunca no projeto (fatia 1).

## Fora do mapa

- Mudanças na sw-skill-test (skill de testar skill): ficam para outro trabalho.
- Suporte a stacks novas no diagnóstico (Go, Ruby, Java) além de Python, JS e PHP.
