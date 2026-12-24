---
titulo: sw-browser-qa testar o sistema no browser
slug: 2026-12-19-sw-browser-qa-testar-o-sistema-no-browser
criado: 2026-12-19
estado: aprovado
tipo: mapa
---

# Mapa — sw-browser-qa testar o sistema no browser

**Objetivo geral:** uma skill nova, `sw-browser-qa`, que testa o sistema web no browser (headless) para conferir que
funciona agora, caçar bug explorando e conferir o que acabou de mudar, com os fluxos guardados em `docs/e2e/fluxos.yml`
para repetir sempre.

## Fatias

| # | Fatia | Entrega | Depende de | Estado | Dossiê | Impacto |
|---|---|---|---|---|---|---|
| 1 | Fluxos que rodam | catálogo `fluxos.yml`, executor headless, alvo perguntado, login por sessão ou `.env`, relatório com prints, console e rede | — | concluido | [2026-12-19-sw-browser-qa-fluxos-que-rodam](../2026-12-19-sw-browser-qa-fluxos-que-rodam/spec.md) | |
| 2 | Limpeza e relatório | tira o duplicado da skill; ao fim da rodada pergunta para quem é o relatório e o formato (md, html, pdf) | 1 | concluido | [2026-12-20-limpeza-e-relatorio](../2026-12-20-limpeza-e-relatorio/spec.md) | |
| 3 | Mapa do sistema | lê rotas e telas no código, confere navegando sem janela, grava `docs/e2e/mapa.md`; só atualiza a pedido; os fluxos nascem do mapa | 1 | concluido | [2026-12-21-mapa-do-sistema](../2026-12-21-mapa-do-sistema/spec.md) | |
| 4 | Explorar e o que mudou | comando `explorar` (clica no que não é destrutivo e anota os erros) e escolha dos fluxos pelo `git diff` | 3 | a fazer | | o campo `telas` já existe no YAML (opcional); a detecção de estouro já roda por passo; parte do mapa da fatia 3 |

## Decisões que valem para todas as fatias

- Skill simples e boa de usar [usuário, 2026-12-21]: o agente escreve o texto (mapa, resumo); o script faz só o que precisa de browser ou de formato fixo.
- Skill nova `sw-browser-qa`, não modo da sw-auto-test nem da sw-screencast [usuário].
- Fluxos em `docs/e2e/fluxos.yml` no projeto, com o vocabulário do roteiro da sw-screencast e o verbo `conferir` [usuário].
- Executor próprio headless (Playwright com versão fixa em `~/.cache/sw-browser-qa/node`), nunca o Playwright MCP com janela [usuário].
- Alvo: qualquer ambiente, mas a skill sempre pergunta qual antes de rodar [usuário].
- Login: sessão salva ou usuário do `.env`, detectando o que existe; só pergunta se não houver nenhum [usuário].
- Bug é: erro de console, rede 4xx/5xx, `conferir` que falha, clique sem efeito e página passando da largura no celular (iPhone 15, 393 px) e em 1920 px.
- Ação destrutiva (excluir, remover, cancelar, pagar) nunca é clicada na exploração sem perguntar.
- Relatório e sessão (`docs/e2e/relatorios/`, `docs/e2e/.auth/`) ficam fora do git.
- Comando `qa.mjs` (Node), dependências em `~/.cache/sw-browser-qa/node`; teste com `node --test`. O `resultado.json` e os motivos (`seletor`, `conferir`, `navegacao`, `tempo`) são o contrato que a fatia 2 reaproveita.
- Relatório por público: o agente escreve `resumo.json` (`references/relatorio.md`) e `qa.mjs relatorio` monta md, html, pdf e slides; o `relatorio.html` técnico sai sempre. A tela do celular se chama `mobile` em tudo, menos na `description`.

## Fora do mapa

Gerar `.spec.ts` (sw-auto-test), gravar vídeo (sw-screencast), teste de carga, auditoria completa de acessibilidade.

## Revisões do spec

- **2026-12-20** — Vindas da exploração de ideias de 2026-12-20: entram as fatias 2 (limpeza e relatório) e 3 (mapa do sistema); a antiga fatia 2 vira a 4 e passa a depender do mapa.
- **2026-12-23** — Mudança de rumo [usuário]: a skill deixa de guardar fluxos em docs/e2e/fluxos.yml e passa a ler o código e executar um passo por vez (dossiê 2026-12-23-qa-no-browser-sem-yml-passo-a-passo). A decisão 'fluxos em fluxos.yml' cai e a fatia 4 deixa de existir na forma descrita: 'testa o que mudou' vira pedido normal.
