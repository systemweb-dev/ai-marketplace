---
titulo: sw-infra-audit: chaves de acesso e ferramentas citadas pelo dono
slug: 2026-12-29-sw-infra-audit-chaves-de-acesso-e-ferramentas-citadas-pelo-dono
criado: 2026-12-29
estado: aprovado
tipo: mapa
---

# Mapa — sw-infra-audit: chaves de acesso e ferramentas citadas pelo dono

**Objetivo geral:** a sw-infra-audit passa a ter um lugar único para as chaves de acesso e a ler qualquer ferramenta que o dono citar (dentro ou fora do cluster), dizendo o que precisa ser configurado para isso e trazendo indicações no relatório.

## Fatias

| # | Fatia | Entrega | Depende de | Estado | Dossiê | Impacto |
|---|---|---|---|---|---|---|
| 1 | Chaves num lugar só | Arquivo `keys.env` na pasta de configuração do usuário; a skill lê dali, recusa arquivo legível por outros e diz quais chaves faltam | nada | concluido | [2026-12-29-sw-infra-audit-chaves-num-lugar-so](../2026-12-29-sw-infra-audit-chaves-num-lugar-so/spec.md) | |
| 2 | Ferramentas citadas pelo dono | A skill pergunta se há outras ferramentas a analisar; para cada uma citada, diz o que configurar (endereço, chave, permissão mínima), grava o bloco no arquivo de alvos e lê por leitura livre, só GET; a IA interpreta | 1 | concluido | [2026-12-29-sw-infra-audit-ferramentas-citadas](../2026-12-29-sw-infra-audit-ferramentas-citadas/spec.md) | |
| 3 | Relatório novo | O relatório inteiro com visual novo, no HTML e no PDF, com os dados que a skill já coleta; as ferramentas citadas ganham uma parte própria com o que ajustar | 2 | concluido | [2026-12-30-sw-infra-audit-relatorio-novo](../2026-12-30-sw-infra-audit-relatorio-novo/spec.md) | |
| 4 | Ferramentas dentro dos assuntos | O que vem de cada ferramenta entra no assunto dela (máquinas, erros, segurança), com medidas e gráficos; dado que a ferramenta já traz não é lido de novo na origem, salvo algo específico | 3 | a fazer | | |

## Decisões que valem para todas as fatias

- A skill continua só leitura: nenhuma escrita, só `GET`, sem seguir redirecionamento, com limite de tamanho, e só para endereço e porta declarados e confirmados na rodada.
- O valor de uma chave nunca aparece no arquivo de alvos, no argv, no log, no `report.json`, no HTML nem no PDF; o arquivo de alvos guarda só o nome da variável.
- As chaves ficam num arquivo único na pasta de configuração do usuário, fora de todo projeto, com nome em inglês.
- Não há catálogo por ferramenta: a skill pergunta ao dono quais ferramentas ele quer analisar e lê cada uma por leitura livre.
- A skill indica o que configurar e o que vale ajustar; não configura nada na ferramenta do dono.
- Toda decisão ao dono é por menu.

## Fora do mapa

- Catálogos prontos por ferramenta (GitHub, Grafana, Loki): descartados pelo dono em 2026-12-29.
- Lista de cobrança do que "não pode faltar".
- As ideias guardadas: o que mudou desde a última auditoria, sujeira do Docker, banco por dentro e backup, atualizações e fim de suporte.
- Cofre de senhas externo e qualquer forma de escrita nas ferramentas.

## Revisões do spec

- **2026-12-29** — fatia 1 concluída (sw-infra-audit 0.23.0). Para a fatia 2: componente de fila ainda não tem comando que grave o `senha_env` (hoje é uma linha escrita à mão no `alvos.toml`); a ferramenta citada pelo dono deve gravar o nome da chave pelo mesmo caminho e criar a linha no `keys.env` com `keys.acrescentar`. Vale para as próximas fatias: a skill nunca grava valor de chave, nem quando o dono cola a senha na conversa; nome de chave fora do padrão nunca é impresso.
- **2026-12-29** — o comando que grava `senha_env` em componente de fila saiu da fatia 2 por decisão do dono (independente das ferramentas citadas); fica como pendência avulsa. Até lá, a linha é escrita à mão no `alvos.toml`.
- **2026-12-30** — fatia 2 concluída (sw-infra-audit 0.24.0). Para a fatia 3: o bloco "Ferramentas citadas" do relatório ainda não entra na conta do limite de páginas; as observações da IA são `ferramentas[]` no report.json, até 8 por ferramenta, cada uma ligada a uma leitura; observação com algo a fazer já pode virar recomendação, sem mudar a nota.
- **2026-12-30** — o dono ampliou a fatia 3: mudar o layout do relatório inteiro, não só o bloco das ferramentas. Dividida em duas: 3 (relatório novo) e 4 (ferramentas dentro dos assuntos). Vale para as duas: nada redundante no relatório, cada fato uma vez e de uma fonte só.
