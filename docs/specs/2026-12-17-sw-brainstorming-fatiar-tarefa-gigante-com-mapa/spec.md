---
titulo: sw-brainstorming fatiar tarefa gigante com mapa
slug: 2026-12-17-sw-brainstorming-fatiar-tarefa-gigante-com-mapa
criado: 2026-12-17
estado: concluido
---

# sw-brainstorming fatiar tarefa gigante com mapa

## Objetivo & outcome

Tarefa grande ou gigante vira **fatias verticais** (cada uma entrega algo que funciona de ponta a
ponta) num **mapa**, e só a fatia 1 entra no ciclo spec → plano → código. Outcome: nenhum spec
mistura entregas independentes, e cada fatia publica sozinha.

Evidência de hoje [visto: docs/specs/README.md:1]: specs de 120 a 637 linhas com regra de 80; planos de até
4.621 linhas; a única regra de decompor só pega "vários subsistemas independentes"
[visto: plugins/sw-brainstorming/skills/sw-brainstorming/SKILL.md:340].

## Design

**1. Medidor (sw-brainstorming, logo depois de explorar o contexto).** Conta as **entregas
independentes** do pedido (o que dá para usar sem as outras) e estima as tasks.

| Tamanho | Sinal | O que faz |
|---|---|---|
| P | 1 entrega, até ~5 tasks | fluxo normal |
| M | 1-2 entregas, 6-12 tasks | fluxo normal |
| G | 3+ entregas, ou mais de ~12 tasks | propõe as fatias antes de qualquer pergunta de detalhe |

No G: mostra as fatias (nome, o que entrega, de qual depende, ordem) e pergunta
**Fatiar assim / Ajustar as fatias / Seguir inteiro** [usuário]. Fatiar é vertical, nunca por camada.

**2. Mapa.** Um dossiê com `tipo: mapa` no frontmatter; o `spec.md` dele é o mapa (~30 linhas):
objetivo geral, tabela de fatias (`# · Fatia · Entrega · Depende de · Estado · Dossiê · Impacto`),
**Decisões que valem para todas as fatias** e **Fora do mapa**.

**3. Dossiê por fatia.** Criado só quando a fatia começa, com `mapa: <slug>` e `fatia: <n>` no
frontmatter. O brainstorming da fatia **lê o mapa antes** e não contradiz as decisões dele.

**4. Uma fatia afeta outra.**
- *Para frente* (descobre algo que muda uma fatia futura): nota na coluna Impacto da fatia futura.
- *Para trás* (precisa mudar o que uma fatia pronta entregou): entra no spec da fatia atual; os
  testes da fatia pronta são a prova; o mapa anota `fatia 1 alterada pela 3: <o quê>`. Grande
  demais para caber: vira fatia nova no mapa.
- Decisão que as próximas fatias precisam respeitar sobe para "Decisões que valem para todas".
- Juntar, separar, reordenar ou cancelar fatias: com aprovação, e o mapa registra o motivo.

**5. Script (`dossie.py`).**
- `novo --titulo X --mapa` cria o dossiê-mapa com o esqueleto da tabela.
- `novo --titulo X --mapa-de <slug> --fatia <n>` cria a fatia e preenche a coluna Dossiê da linha n.
- `estado <slug-da-fatia> <estado>` também atualiza a coluna Estado da linha no mapa.
- `listar` mostra o mapa com o andamento (`mapa 1/4`) e as fatias indentadas embaixo.

**6. sw-plan.** Ao concluir a fatia: marca o estado (o script atualiza o mapa), sobe as decisões
compartilhadas e oferece começar a próxima fatia. Pedido novo durante a execução que não está no
spec: pergunta **Nova fatia no mapa / Entra nesta fatia (atualiza o spec) / Descartar**, em vez de
virar linha do log de ajustes.

## Testes

`plugins/sw-brainstorming/skills/sw-brainstorming/tests/test_dossie.py`: criar mapa; criar fatia preenche a linha; `estado` da fatia atualiza o
mapa; `listar` mostra `mapa n/N`; dossiê sem mapa continua igual. `test_skill_md`/lint: SKILL.md
cita o medidor e o mapa. Rodada real: pedido gigante em fixture → propõe ≥ 3 fatias verticais.

## Não-objetivos

- Lint de tamanho de spec e plano (proposta C/E) e spec salvo desde o início (B): ficam para depois.
- Fatiar por camada; mapa dentro de um dossiê só; fatiar sem perguntar.
- Migrar dossiês antigos para mapas.

## Restrição de simplicidade

O mapa é um `spec.md` com outro `tipo`, para o índice e o `listar` reaproveitarem o que existe.
Nada de arquivo novo além disso, nem estado guardado fora do frontmatter e da tabela.

## Appetite

Uma rodada curta: ~7 tasks, duas skills (sw-brainstorming e sw-plan).

## Decisões

| Contexto | Decisão | Descartadas | Consequência |
|---|---|---|---|
| Como fatiar | vertical [usuário] | por camada; esqueleto primeiro | dá para parar depois de qualquer fatia |
| Onde ficam | mapa + dossiê por fatia [usuário] | tudo num dossiê; só dossiês ligados | o mapa é a visão geral e cada fatia tem ciclo próprio |
| Quando fatiar | medidor propõe, o dono decide [usuário] | sempre no G; só quando pedir | o dono pode seguir inteiro |
| Fatia afeta outra | para frente: nota no mapa; para trás: entra na fatia atual [usuário] | reabrir a fatia pronta | fatia pronta continua fechada, os testes dela protegem |
| Estado no mapa | o script atualiza a linha | a skill edita a tabela à mão | o mapa não mente sobre o andamento |

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| O medidor por "entregas independentes" separa P/M/G de forma estável | fatia demais ou de menos | rodada real com 3 pedidos (pequeno, médio, gigante) e conferir a classificação |
| Atualizar a linha da tabela pelo número da fatia é robusto | mapa editado à mão quebra a atualização | teste com tabela reordenada e com coluna a mais |

## Decisões da execução

- **Entrega** virou "cada parte que, pronta, já dá para usar e mostrar, mesmo dependendo de uma anterior": a definição "usa sem as outras" brigava com a coluna "Depende de" (rodada real da Task 6). O caminho trivial não mede.
- O script protege o mapa editado à mão: `\|` dentro da célula não desloca colunas; uma segunda fatia com o mesmo número é recusada; `--mapa` não vai com `--mapa-de`; fatia sem número no frontmatter só gera aviso no `estado` e não derruba o `listar`.
- Célula vazia é gravada como `| |`.
