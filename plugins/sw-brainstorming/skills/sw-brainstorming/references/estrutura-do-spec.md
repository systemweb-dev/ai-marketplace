# Estrutura do spec

Lido pela `sw-brainstorming` antes de escrever o `spec.md`.

**Estrutura do spec (proporcional ao tamanho — feature pequena leva a versão enxuta):**

**No modo Direto, mire em até 80 linhas.** Num teste com uma mudança pequena, o spec saiu com 178.
Passou disso? Corte o que não muda decisão de quem vai executar: reduza seções a uma linha, tire
alternativas descartadas óbvias e omita rollout quando não houver risco. Evidência fica; repetição
sai. Se a mudança realmente pedir mais, mantenha e diga por quê na mensagem antes do gate.

Além de arquitetura / componentes / fluxo de dados / erro / testes, o spec **fecha** com as seções
que evitam o **over-engineering e o scope-drift** — o modo de falha nº1 de quem executa o spec
(agente ou dev tende a inflar). Escale ao porte: numa feature pequena, cada uma cabe em 1 linha.

- **Objetivo & outcome** — o que resolve e **qual métrica/outcome** isso move (proporcional; nada
  de "north star" pomposo pra feature pequena).
- **Não-objetivos / Fora de escopo** — o que explicitamente **NÃO** entra agora. Corta scope-drift.
- **Restrição de simplicidade** — "a **menor solução** que resolve o objetivo": diga o que **não**
  construir por ora (sem abstração especulativa nem generalização prematura).
- **Appetite** — quanto tempo/esforço isso merece (fixa o tempo, varia o escopo — Shape Up). É
  restrição de design, não estimativa.
- **MVP vs MLP** — validar rápido (viável) ou encantar (lovable)? Define o corte de escopo.
- **Decisões (estilo ADR)** — pra cada decisão estrutural: **Contexto · Decisão · Alternativas
  descartadas · Consequências**. Você já colheu isso na conversa (e na Exploração, se rodou) —
  só registrar. Vira um corpus consultável de *por que* foi assim.
- **Restrições verificáveis (fitness functions)** — **só em specs substanciais**: 2-4 critérios
  **objetivos** que a `sw-plan` (ou um agente) possa **checar**, não só descritos — ex.: "o módulo
  A não importa B", "p95 < 200ms", "camada de domínio sem import de infra", "cobertura mínima X".
  Transforma "o design foi respeitado?" em teste, não opinião. A `sw-plan` leva cada uma para a
  tabela do cabeçalho do plano, apontando a task que a verifica — então escreva em forma de
  medida, não de desejo.
- **Suposições** — em tabela, porque é o que a `sw-plan` usa para ordenar as tasks pelo risco:

  | Suposição | Risco se for falsa | Como validar |
  |---|---|---|
  | A API do parceiro devolve o saldo em tempo real | o fluxo inteiro muda para assíncrono | chamar a API de homologação e medir |

  Uma linha por hipótese que, se cair, muda o **design** — não liste certezas. A de maior risco
  vira o primeiro spike do plano.
- **Rollout e reversibilidade** — proporcional ao risco, e só quando a feature vai para produção:
  entra atrás de **feature flag**? Vai em **etapas** (interno → 10% → todos)? Qual é o **plano de
  volta** se der errado? Mexe em **dados existentes** (migração precisa de caminho de volta)?
  Feature interna e pequena resolve em uma linha ("liga direto, dá para desligar no config"); o
  que toca dinheiro ou dado de cliente merece as quatro respostas.

**Escreva o spec como contexto pro agente executor, não prosa pra humano:** linguagem direta na
**altitude certa**, princípios + poucos exemplos canônicos (**não** enumere todo edge case), e
marque claramente o que é **hipótese/suposição a testar** vs decisão fechada.
