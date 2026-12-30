---
titulo: sw-infra-audit: relatório novo
slug: 2026-12-30-sw-infra-audit-relatorio-novo
criado: 2026-12-30
estado: concluido
mapa: 2026-12-29-sw-infra-audit-chaves-de-acesso-e-ferramentas-citadas-pelo-dono
fatia: 3
---

# sw-infra-audit: relatório novo

Fatia 3 do [mapa](../2026-12-29-sw-infra-audit-chaves-de-acesso-e-ferramentas-citadas-pelo-dono/spec.md). Alvo: `plugins/sw-infra-audit/skills/sw-infra-audit` 0.24.0, publicada como 0.25.0.

## Objetivo & outcome

Trocar o relatório inteiro pelo visual que o dono aprovou, no HTML e no PDF, com os dados que a skill já coleta. Quem não é técnico entende cada parte sem ajuda, e o PDF deixa de ter folhas quase vazias. `[usuário]`

Medida: numa rodada real de 29/12 o PDF atual saiu com 29 folhas, várias quase vazias; o mockup com o mesmo conteúdo ficou em 11. A causa são as quebras forçadas `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/assets/report-template/template_v3.html:1204]`.

## Exploração & decisões

Foram sete rodadas de mockup. O dono escolheu a versão "menu ao lado" e pediu: rolagem contínua, início que mostra tudo, faixa de números logo abaixo da nota, conteúdo largo, espaçamento maior e explicação do que é cada coisa. `[usuário]`

Referência com nomes fictícios, que vale para cor, espaçamento, tipografia e ordem dos blocos:
- `visual.html` (HTML em rolagem) e `inicio.png`
- `folhas.html` (as folhas do PDF) e `folhas.png`
- As quatro ficam só na máquina do dono, fora do git: os nomes são fictícios, mas os números vêm de uma rodada real

A parte "Erros", a tabela de repositórios e o gráfico de memória do mockup usam dados que só chegam na fatia 4: aqui elas não existem.

## Partes do relatório

Cada parte tem: pergunta curta, frase grande com a resposta, estado (tudo certo, atenção, agir agora), faixa "O que é", blocos e fonte no rodapé.

| Parte | Conteúdo | Origem atual |
|---|---|---|
| Início | nota e o porquê dela, `resumo`, o que mudou, 5 números com gráfico, "Fazer agora", um bloco por parte, pontos positivos e de atenção (com `fortes` e `fracos`), avisos de corte e a linha do que não foi medido | capa, `_balanco` |
| O que fazer | ações em três colunas: Agora, Esta semana, Quando der | recomendações e problemas prioritários |
| Sistemas | um quadro por sistema, com problema primeiro; depois a tabela de CPU, memória, resposta e disponibilidade | saúde por sistema, consumo, papéis sem bloco |
| Máquinas | CPU, memória, disco, nós, serviços dos servidores, descobertos e não declarados, disco e TLS do acesso ao Docker; destaque para a que passou do limite | `maquinas`, `servidores` |
| Sites | acessos, erros, resposta, a faixa do que é rápido ou lento, URLs mais acessadas e lentas, certificados dos endereços | `entrada`, `urls`, certificados |
| Filas e bancos | filas, bancos, cache e busca | `fila`, `banco`, `cache`, `busca` |
| Se cair | cenário e consequência | `falhas` |
| Segurança | problemas de configuração, com o que fazer e o comando | problemas `SEC_*` |
| Ferramentas | por ferramenta citada: resumo, observações, o que ajustar e a leitura que sustenta | ferramentas citadas |
| Registro | riscos aceitos, o que falta declarar, divergências, o que não foi medido, contagem de achados esperados, a nota sobre papel identificado, alvos e fontes | registro |

Regras de conteúdo:

1. **Cada fato é explicado uma vez.** O Início e "O que fazer" resumem e apontam; motivo, comando e afetados ficam só na parte do assunto.
2. **Problema vai para o assunto da regra**, por uma lista explícita, id por id, sem padrão para o que faltar (um teste exige que toda regra de `REGRAS` esteja nela):

   | Parte | Regras |
   |---|---|
   | Segurança | todas as `SEC_*` |
   | Filas e bancos | `fila_sem_consumidor`, `backup_atrasado`, `conexoes_no_limite` |
   | Máquinas | `disco_quase_cheio`, `memoria_sem_folga`, `OPS_NODE_DOWN`, `OPS_NODE_DRAIN`, `OPS_ENGINE_DRIFT`, `OPS_DAEMON_UNREACHABLE`, `OPS_TLS_EXPIRED`, `OPS_TLS_EXPIRING`, `servico_reiniciando`, `servico_declarado_ausente` |
   | Sites | `sem_tls`, `certificado_vencendo`, `http_fora_do_ar`, `http_resposta_de_erro` |
   | Sistemas | `OPS_SERVICE_STOPPED`, `OPS_REPLICAS_DEGRADED`, `OPS_TASK_FAILING`, `OPS_NO_HEALTHCHECK`, `OPS_NO_LIMITS`, `OPS_JOB_COMPLETED` |

3. **Recomendação com `regra` e problema visível** é detalhada junto do problema. Nos outros casos (sem `regra`, ou com problema só em contagem, aceito, esperado ou ausente), o motivo e o comando ficam inteiros no cartão de "O que fazer". Todas aparecem, em qualquer quantidade.
4. **Quando a parte aparece:**
   - não se aplica à rodada (só sites, sem fila nem banco; nenhuma ferramenta citada): sai do menu;
   - se aplica e foi medida, sem problema: fica, com estado "Tudo certo";
   - se aplica e não foi medida: fica, com estado "Não medido" e o motivo. Nunca zero.

   Início, O que fazer e Registro existem sempre.
5. **A faixa "O que é"** traz a definição da parte e até 3 termos, escolhidos de um glossário fixo só quando o termo aparece naquela parte.
6. Achado esperado, risco aceito, cortes com aviso, alvos fora da rodada e a linha "não significa que estão bem" continuam como hoje.

### Estado de cada parte

São quatro: **agir agora**, **atenção**, **tudo certo** e **não medido** (cinza). Vale a primeira linha que casar:

| Estado | Critério |
|---|---|
| Agir agora | a parte tem ação com urgência `agora`, ou serviço, servidor ou endereço fora do ar |
| Atenção | tem outra ação ou problema cobrado, ou medida em amarelo ou vermelho pelas faixas que os blocos já usam |
| Não medido | nenhuma medida da parte veio |
| Tudo certo | o resto |

A urgência manda na cor: problema alto que a IA marcou `depois` deixa a parte em atenção. A gravidade continua escrita no problema. Início segue a faixa da nota; "Se cair" fica em atenção quando houver ponto de falha; Registro, quando houver aceite vencido; Ferramentas, quando houver observação com `ajuste`.

## Arquitetura

- `scripts/lib/partes.py`: `montar_partes(ctx) -> [Parte]`, sem HTML de página. `Parte` tem `id`, `nome`, `pergunta`, `resposta`, `estado`, `apoio`, `termos`, `blocos`, `fonte` e `resumo` (o bloco dela no Início).
- `scripts/lib/frases.py`: uma função pura por parte, dos dados para a frase e o estado. A IA não escreve essas frases. `[usuário]`
- `scripts/lib/urgencia.py`: a urgência de uma ação.
- `scripts/lib/pagina.py`: `pagina_rolagem(partes)` e `pagina_folhas(partes)`, com o mesmo CSS. O modelo novo substitui `template_v3.html`.
- `scripts/lib/blocos/*.py`: continuam um por papel, com a marcação nova.
- `render_html_v3` `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/build_report.py:2136]` passa a montar o contexto e chamar os módulos acima. `build` `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/build_report.py:707]` grava `relatorio.html` e, para o PDF, escreve a página de folhas na pasta da rodada, que o Chromium já lê hoje (snap não enxerga o `/tmp` de fora), com nome aleatório e permissão 0600, converte e apaga, inclusive em erro.

**HTML:** uma página só. Menu parado à esquerda no computador e no alto, com rolagem lateral, no celular. Os itens são links `#parte`. Um script inline marca a parte visível com `aria-current`. Sem script, tudo continua legível e os links funcionam.

**PDF:** A4 deitado. Um script inline mede cada bloco e abre folha nova quando não cabe, repetindo menu e cabeçalho com "continua". Cada parte começa em folha própria, como no mockup; dentro dela, os problemas dividem a folha quando cabem inteiros. Lista, tabela e comando longo se dividem por linha quando não cabem ou quando deixariam mais de 40% da folha vazia; cartão e gráfico não se dividem. Se a última folha da parte ficar com menos de 25% ocupado, ela puxa blocos da anterior. A distribuição não descarta nem reduz nada: só o corte por contagem, que avisa, encurta listas. O PDF sai sempre no tema claro.

**Sem rede:** fontes embutidas, como hoje; nenhum endereço externo no arquivo.

## Dados novos no `report.json`

Todos opcionais, com `schema_version` ainda 3. Quem os escreve é a IA, no passo de interpretar.

| Campo | Regra |
|---|---|
| `recomendacoes[].urgencia` | `agora`, `semana` ou `depois`. Ausente: impacto crítico ou alto vira `agora`, médio ou desconhecido `semana`, baixo `depois`. Problema sem recomendação usa a mesma conversão sobre a gravidade |
| `recomendacoes[].conferir` | uma frase: como saber que resolveu |
| `ferramentas[].observacoes[].ajuste` | uma frase: o que ajustar. Sem passo a passo de cliques |
| `ferramentas[].observacoes[].conferir` | uma frase |

- Urgência não muda nota nem gravidade. Valor fora da lista, ou campo que não é texto: `build_report.py` sai com código 2 e diz a posição do item, sem repetir o conteúdo. A validação de `recomendacoes` é nova; a de `ferramentas` entra em `_conferir_ferramentas`.
- Todas as recomendações viram cartão. Problemas sem recomendação só completam a coluna até 3, pela gravidade; o que sobrar vira "mais N", com um link por parte onde eles estão. O Início mostra os 3 primeiros de Agora.
- O teto de 8 observações por ferramenta continua, com o aviso "mais N no report.json".
- Redação de segredos: `urgencia` e `conferir` da recomendação entram em `CAMPOS_DA_RECOMENDACAO` `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/build_report.py:2068]`; `ajuste` e `conferir` da observação, na função de ferramenta de `_redigir_texto_do_agente` `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/build_report.py:2110]`.
- `SKILL.md`: atualizar a tabela de campos, a descrição das partes e o limite de páginas.

## Erros

- Sem Chromium, tempo esgotado ou conversão com falha: sai só o HTML e o motivo, como hoje.
- A página das folhas nasce com o título "incompleta"; ao terminar, o script troca pelo título final com o número de folhas. O Chromium grava o título nos metadados do PDF, e `build` confere: título incompleto ou número diferente das páginas, o PDF é apagado e o motivo é dito. Testado com script bom e com script quebrado.
- `report.json` da 0.24.0, sem os campos novos, gera o relatório novo.

## Testes

Teste antes do código, `pytest`, dados fictícios.

- **Nada some:** para as fixtures atuais, todo nome, número, motivo, comando e aviso do relatório antigo aparece no novo, com os mesmos cortes. Exceção só com motivo escrito no próprio teste.
- **Nada se repete:** motivo e comando de cada problema aparecem uma vez; cada termo do glossário é definido uma vez por parte.
- **PDF de verdade:** todos os blocos presentes, nada fora da folha, menu com links em todas as folhas.
- **Rodadas:** pequena, grande, só site, só servidor, sem dados, com ferramenta e sem ferramenta.
- **Frases:** zero, um e vários casos por parte, mais "não medido".
- **Segurança:** segredo e marcação HTML plantados em cada campo novo não saem no HTML nem no PDF.
- Dos testes atuais, os que olham a marcação antiga são reescritos; os de conteúdo e segurança mantêm a intenção. Nenhum é apagado sem substituto ou motivo anotado.

## Não-objetivos

- Colocar dados de Grafana, Loki ou GitHub dentro dos assuntos, criar gráficos deles ou deixar de ler a origem quando a ferramenta já traz o dado (fatia 4).
- Mudar coleta, regras, nota ou gravidade.
- Tema escuro no PDF, exportar para outros formatos, busca ou filtros na página.
- Remover o código dos formatos anteriores ao 3.

**Simplicidade:** nenhuma biblioteca nova, nenhum motor de modelo, dois scripts curtos inline. **Appetite:** cerca de 14 tasks; se passar, corta-se acabamento, nunca conteúdo.

## Decisões

| Contexto | Decisão | Descartado | Consequência |
|---|---|---|---|
| Folhas vazias e texto partido no PDF | a página mede e distribui os blocos | estimar linhas (erra); uma página com `@media print` (o menu não marca a parte atual) | o PDF usa uma página própria, gerada do mesmo conteúdo |
| Quem escreve a frase grande | o programa, pelos dados | a IA em cada rodada | testável, nunca contradiz o número ao lado |
| Quem decide a urgência | a IA, com reserva pela gravidade | sempre a gravidade | campo opcional novo |
| Cada problema em folha própria (decisão antiga) | juntam-se na mesma folha se couberem inteiros | manter | menos folhas |
| Relatório sem script até hoje | dois scripts inline, sem rede | manter sem script | a página precisa funcionar também sem eles |

## Restrições verificáveis

1. Em todas as fixtures, nenhum elemento passa da área da folha (medido no Chromium).
2. Toda folha tem ao menos 25% de área ocupada, exceto a de parte que tem uma folha só.
3. A fixture grande gera no máximo 21 folhas. `_linhas` é recalibrado para a folha nova e passa a contar as ferramentas. Se nem o corte máximo de hoje bastar, o limite cede e o relatório avisa: não se corta mais do que hoje.
4. O HTML e a página das folhas não contêm `http://` nem `https://` em `src`, `href` ou `url()`, fora endereços mostrados como texto.
5. Sem rolagem lateral da página em 390, 1280 e 1920 px.

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| O script distribui os blocos antes de o Chromium imprimir, com fontes embutidas e conteúdo real | o PDF sai incompleto e a decisão A cai | spike na primeira task: a fixture grande, com tabelas e comando longo, comparando os blocos da página com o texto do PDF. Um teste simples com 60 blocos já passou |
| O corte por contagem de hoje basta para 21 folhas | recalibrar `ORCAMENTO` `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/orcamento_paginas.py:3]` | gerar a fixture grande e contar |

## Rollout

Skill local, sem dado a migrar: relatórios já gerados não mudam. Para voltar, basta a versão 0.24.0. Antes de publicar: regerar a última rodada real do dono numa pasta temporária, fora do repositório, para ele olhar. Commit e push só com o sim dele.
