---
titulo: sw-auto-test várias pastas numa rodada
slug: 2026-12-18-sw-auto-test-varias-pastas-numa-rodada
criado: 2026-12-18
estado: concluido
mapa: 2026-12-18-sw-auto-test-melhorias-de-diagnostico-e-apoio
fatia: 4
---

# sw-auto-test várias pastas numa rodada

> Fatia 4 do [mapa](../2026-12-18-sw-auto-test-melhorias-de-diagnostico-e-apoio/spec.md).

## Objetivo & outcome

Um diagnóstico cobre só um escopo [visto: plugins/sw-auto-test/skills/sw-auto-test/scripts/diagnose.py:135], e o
relatório é um por repositório (decisão da fatia 1): diagnosticar o pacote B sobrescreve o de A. Outcome: vários
pacotes numa rodada, num `fatos.json` e num relatório só, com o resultado de cada pacote.

## Arquitetura

- **`lib/escopos.py`** (novo): `pacotes(raiz)` lista as pastas até 3 níveis abaixo da raiz com manifesto
  (`package.json`, `composer.json`, `pyproject.toml`, `go.mod`, `Cargo.toml`, `pom.xml`, `build.gradle`, `Gemfile`,
  `*.csproj`…) e algum arquivo de teste; `juntar(partes, raizes)` faz um fatos só dos fatos de cada escopo, com os
  caminhos relativos ao repositório (`backend/tests/...`).
- **`diagnose.py`**: `--pacotes` imprime a lista e sai; `--escopo` vira repetível. Com dois ou mais, cada escopo passa
  por `apurar` e, com `--executar`, por `executar` na própria pasta; a checagem de banco roda em todos antes de
  qualquer execução. Com um escopo só, nada muda.
- **Fatos juntos**: `escopo = {"tipo": "varios", "raiz": ".", "raizes": [...]}`, `escopos` com o resumo e a execução de
  cada um. A execução somada: passou/falhou/pulado somam, verde só se todas forem verdes (sem leitura em alguma → sem
  leitura), a faixa é a mais lenta, `lentos` e cobertura concatenados com o prefixo.
- **`report.py`**: título com os pacotes e a seção `## Por pacote` (arquivos, testes, tipos, execução). Validação dos
  achados e relatório antigo seguem pela raiz do repositório, já que `raiz` vale `.`
  [visto: plugins/sw-auto-test/skills/sw-auto-test/scripts/report.py:22].
- **SKILL.md, passo 1**: rodar `--pacotes` e oferecer os pacotes num `AskUserQuestion` multiSelect [usuário].

## Erro

Escopo repetido conta uma vez; escopo inexistente ou fora do `--repo` para tudo antes de apurar (exit 2), como hoje.

## Testes

pytest da skill: `pacotes` acha os pacotes com teste e ignora os sem; `juntar` prefixa caminhos, sinais e
organização, soma a execução e decide o verde; `diagnose` com dois `--escopo` grava um fatos com `escopos`; banco em um
pacote barra antes de executar o outro; relatório com a seção por pacote; um escopo só igual ao de antes.

## Não-objetivos

Um relatório por pacote; paralelizar a execução; detectar pacote sem manifesto.

## Restrição de simplicidade

Reusa `apurar` e `executar` como estão; a junção é só dados.

## Appetite

Duas horas.

## Decisões

- **Um fatos e um relatório para a rodada** [usuário]: caminhos relativos ao repositório. Descartado: relatório por
  pacote (fatia 1 já fixou um por repositório; a rodada única resolve a sobrescrita).
- **Execução por pacote, somada**: cada runner roda na pasta dele. Descartado: um comando só na raiz.

## Restrições verificáveis

- Com um escopo só, o `fatos.json` não ganha `escopos` e a suíte existente passa sem mudança.

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| A pasta de saída comum (`pastas.saida`) não mistura resultados entre pacotes | execução de um pacote lida no outro | teste com dois pacotes e runner falso, cada um com sua contagem |

## Decisões da execução

- **Pacote dentro de pacote não repete**: `--pacotes` para de descer ao achar um, e escopo dentro de outro da mesma
  rodada fica de fora com aviso (num monorepo real, `frontend/android` contava os testes do `frontend` de novo).
- **Pasta de saída esvaziada antes de cada execução**: a suposição de risco se confirmou no code review; sem isso, o
  pacote cujo runner não grava resultado herdava o junit e a cobertura do anterior. Vale também para um escopo só
  (resultado de rodada anterior).
