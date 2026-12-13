---
titulo: Código mínimo: lista de código de IA inflado em plan, refactor e standards-php
slug: 2026-12-12-codigo-minimo-lista-de-codigo-de-ia-inflado-em-plan-refactor-e-standards-php
criado: 2026-12-12
estado: concluido
---

# Código mínimo: lista de código de IA inflado em plan, refactor e standards-php

> Dossiê deste trabalho. `spec.md` é a fonte da verdade do design; `plan.md` é o passo a
> passo de execução; `referencias/` guarda o material de apoio (prints, PDFs, diagramas).


## Objetivo & outcome

O código que a IA escreve sai menor e no jeito do projeto: sem interface, fábrica ou arquivo a mais, sem defesa
repetida e sem camada que o projeto não usa [usuário]. Depois disto:

- o plano da `sw-plan` sai sem os 9 sinais da lista;
- a `sw-refactor` e a `sw-standards-php` acusam esses sinais no código que já existe.

## A lista

Arquivo `references/codigo-inflado.md`, igual na `sw-plan` e na `sw-refactor`, com um aviso no topo: "cópia
idêntica nas duas skills; mude as duas". Cada sinal traz o que fica no lugar e a exceção [usuário].

| # | Sinal | No lugar | Exceção (não é inflado) |
|---|---|---|---|
| 1 | interface, fábrica ou strategy com uma implementação | a classe direta | troca em teste (`fake()`), contrato de pacote público, a 2ª implementação no mesmo trabalho, o idiomático do framework pede (injeção de dependência em Spring, .NET, Symfony) [usuário] |
| 2 | função ou método que só repassa a chamada | chamar o destino | cumpre contrato do framework ou de interface |
| 3 | parâmetro opcional que nenhum chamador passa | tirar o parâmetro | API pública de pacote |
| 4 | config ou constante para valor usado uma vez e que não muda por ambiente | o valor no lugar | varia por ambiente, ou é segredo |
| 5 | try/catch que só relança, ou loga e relança | tirar o bloco | traduz o erro para o domínio, ou libera recurso |
| 6 | checar o que a borda já garantiu | confiar no tipo | dado de fora, sem validação |
| 7 | helper usado uma vez, com poucas linhas | o código no lugar | o nome explica regra de negócio, ou tem teste próprio |
| 8 | arquivo ou classe nova para poucas linhas, com um usuário só | junto de quem usa | a convenção do framework pede (um middleware por rota) |
| 9 | camada que o projeto não tem (Repository, DTO, injeção) | o jeito do projeto | regra escrita do projeto pede |

Cada sinal tem um exemplo curto antes e depois, em pseudocódigo, que vale para qualquer linguagem. Comentário de IA
fica fora: a lista aponta para a `sw-dead-code-scan` [usuário]. Os sinais 3 e 7 tratam do que é **pouco usado** (um
chamador); o que **não tem uso** nenhum continua com a `sw-dead-code-scan`.

## Onde cada skill muda

| Skill | Onde | Hoje | Depois |
|---|---|---|---|
| `sw-plan` | self-review [visto: plugins/sw-plan/skills/sw-plan/SKILL.md:270] | 5 itens, o último é consistência de tipos [visto: plugins/sw-plan/skills/sw-plan/SKILL.md:294] | item "6. Código mínimo": o código de cada task passa pela lista e encolhe na hora |
| `sw-plan` | "Lembre" [visto: plugins/sw-plan/skills/sw-plan/SKILL.md:263] | "DRY, YAGNI, TDD" | mais "Código mínimo (`references/codigo-inflado.md`)" |
| `sw-plan` | o que o juiz checa [visto: plugins/sw-plan/skills/sw-plan/SKILL.md:361] | escopo, testes, bug óbvio [visto: plugins/sw-plan/skills/sw-plan/SKILL.md:366] | mais "código além do necessário pela lista" |
| `sw-plan` | revisor do plano (`plan-document-reviewer-prompt.md`) | não olha a lista | confere o código das tasks contra a lista. O item 6 do self-review é a garantia sempre ativa; juiz e revisor são opcionais |
| `sw-refactor` | grupo "e" da descoberta [visto: plugins/sw-refactor/skills/sw-refactor/references/subagente-descoberta.md:15] | "abstração sem uso real" solto | os 9 sinais, contados pela lista, com `arquivo:linha` |
| `sw-refactor` | decisão [visto: plugins/sw-refactor/skills/sw-refactor/SKILL.md:103] | só os limites de complexidade são fixos | a lista também é fixa: não entra no voto de 80% [visto: plugins/sw-refactor/skills/sw-refactor/SKILL.md:89]. Libera: regra escrita do projeto, ou o idiomático do framework anotado em `references/idiomatico.md` (sinal 1) |
| `sw-refactor` | sinal 9 | — | usa o resultado do grupo "c" (dados e camadas): camada que o projeto não tem é a que a descoberta mediu como ausente ou minoritária |
| `sw-refactor` | fechamento [visto: plugins/sw-refactor/skills/sw-refactor/SKILL.md:59] | nova descoberta só nas dimensões tratadas | a lista conta como a dimensão "código inflado" do grupo "e": a nova descoberta a cobre. O que foi liberado vai para o `state.md`; o `patterns.md` não muda |
| `sw-refactor` | relatório de desvios [visto: plugins/sw-refactor/skills/sw-refactor/SKILL.md:59] | por padrão | mais a parte "Código inflado" |
| `sw-standards-php` | regra nova `references/regras/codigo-minimo.md` | não existe | 6 seções, exemplos em PHP, exceções da casa |
| `sw-standards-php` | família Código da auditoria [visto: plugins/sw-standards-php/skills/sw-standards-php/references/subagentes.md:14] | 6 regras | mais `codigo-minimo`, também no prompt do subagente [visto: plugins/sw-standards-php/skills/sw-standards-php/references/subagentes.md:92] |
| `sw-standards-php` | "Sempre, em todo PHP" do modo escrever [visto: plugins/sw-standards-php/skills/sw-standards-php/SKILL.md:86] | `estilo`, `nomes-e-enums`, `tipos-e-comentarios` | mais `codigo-minimo` |
| `sw-standards-php` | tabela de regras e título "As 25 regras" [visto: plugins/sw-standards-php/skills/sw-standards-php/SKILL.md:216] | 25 regras | 26, com a linha de `codigo-minimo`. A tabela "Tipo de arquivo → regras" não muda: a regra entra em "Sempre" |

**Exceções da casa na `codigo-minimo`.** A regra cede a toda estrutura que outra regra da casa exige. Essas
estruturas ficam escritas dentro dela, porque o subagente da família Código não lê as regras de Arquitetura:
- sinal 1: a interface de integração com `instance()` e `fake()`, mesmo com uma implementação [visto: plugins/sw-standards-php/skills/sw-standards-php/references/regras/services-e-integracoes.md:6];
- sinal 2: a ação de controller que lê `shared()`, chama o service e responde (regra `controller-fino`);
- sinal 4: valor fixo de coluna vira enum, nunca valor solto (regra `nomes-e-enums`);
- sinal 7: Helper não tem regra de negócio, então a exceção "o nome explica regra de negócio" não vale para ele;
- sinal 8: um service por ação em `Services/<Domínio>/`, o enum em arquivo próprio, o Dto nos casos da regra `dto` e
  o middleware de validação por rota;
- sinal 9: as camadas da casa (middleware, service, model, integração) não são "camada a mais"; Repository é
  proibido pela `services-e-integracoes`.

O sinal 6 só aponta para a `ruido-defensivo`, sem repetir o texto dela [visto: plugins/sw-standards-php/skills/sw-standards-php/references/regras/ruido-defensivo.md].

## Erro

- **sw-refactor:** uma regra escrita do projeto que pede o padrão vence a lista [visto: plugins/sw-refactor/skills/sw-refactor/SKILL.md:27]. O achado
  vira "liberado por regra escrita", não é corrigido e fica registrado no `state.md`.
- **sw-standards-php:** a skill é a fonte única e não segue regra escrita do projeto [visto: plugins/sw-standards-php/skills/sw-standards-php/SKILL.md:23]. O
  escape é a exceção aceita no `docs/sw-standards/config.md` [visto: plugins/sw-standards-php/skills/sw-standards-php/SKILL.md:37].
- Na dúvida entre um sinal e a sua exceção, a skill não corrige: aponta e pergunta.

## Testes

- **sw-standards-php:**
  - o `tests/checar_regras.py` passa a contar 26 regras, com as 6 seções e exemplos no estilo;
  - no projeto de teste entram 1 violação plantada, uma fábrica com uma implementação em
    `app/LogicApp/Services/Billing/` (fora de `Integrations/` e de `Helpers/`, para não cair em outra regra), e 1
    armadilha, a integração `Aws` com `fake()`, que já existe; o `tests/GABARITO.md` registra a violação [visto: plugins/sw-standards-php/skills/sw-standards-php/tests/GABARITO.md:12]
    (o título passa a contar a 1 da v0.4.0) e a armadilha A8 [visto: plugins/sw-standards-php/skills/sw-standards-php/tests/GABARITO.md:41].
- **sw-refactor:** o projeto de teste já tem a fábrica sem uso real como D4 [visto: plugins/sw-refactor/skills/sw-refactor/tests/fixture/GABARITO.md:14].
  Entram, em Python, em `app/services/`, um try/catch que só relança e uma armadilha: uma interface com duas
  implementações, que não é inflada.
- **sw-plan:** sem fixture; a mudança é de texto.
- **Conferência:** antes de publicar, rodar a família Código da `sw-standards-php` e a descoberta do grupo "e" da
  `sw-refactor` nos projetos de teste. Os casos plantados são achados e as armadilhas não.

## Não-objetivos

- skill nova; mudanças na `sw-brainstorming` [usuário];
- detector automático (lint) para a lista;
- comentários de IA, que continuam com a `sw-dead-code-scan`;
- reescrever as regras que já existem.

## Restrição de simplicidade

Um arquivo de lista copiado em duas skills e uma regra nova. Nada de script, schema ou checagem entre plugins.

## Appetite

Meio dia.

## Decisões

| Contexto | Decisão | Descartadas | Consequência |
|---|---|---|---|
| plugins não compartilham arquivo | lista igual em plan e refactor, com aviso no topo [usuário] | cada skill com a sua versão | mudar a lista é mudar dois arquivos |
| na `sw-refactor`, 80% vira padrão | a lista é regra fixa, fora do voto [usuário] | entrar no voto; fixa, mas perguntando | fábrica espalhada pela IA não vira padrão |
| a casa exige estruturas que parecem inflado | as exceções escritas dentro da `codigo-minimo` | só apontar para as outras regras | o subagente da família Código decide sozinho, sem ler a Arquitetura |
| DI de Spring, .NET ou Symfony pede interface por service | o idiomático do framework libera o sinal 1 [usuário] | fixa sempre | a skill não acusa o projeto inteiro nesses frameworks |

## Restrições verificáveis

| Restrição | Medida |
|---|---|
| Listas iguais | `diff` entre `references/codigo-inflado.md` da `sw-plan` e da `sw-refactor` sai vazio |
| Regra completa | `python3 tests/checar_regras.py --estilo` na `sw-standards-php` diz `26 regras, 0 problema(s)` |
| Acha o plantado | a família Código acha a violação nova no `arquivo:linha` do gabarito |
| Não acusa a armadilha | nenhuma integração com `fake()`, nenhum service por ação e nenhum enum aparece como violação de `codigo-minimo` |

## Suposições

| Suposição | Risco | Como validar |
|---|---|---|
| as exceções bastam para a lista não acusar código legítimo [suposição] | alto: auditoria cheia de falso positivo vira ruído | rodar a família Código e o grupo "e" nos dois projetos de teste e contar os falsos positivos (meta: zero nas armadilhas) |
| o subagente da família Código dá conta de mais uma regra sem perder as outras [suposição] | médio | conferir que as violações já plantadas continuam achadas |

## Rollout

`make sync` com `BUMP=minor` nas três skills, entrada no `CHANGELOG.md`, `make check`, commit e push só com
aprovação.

## Decisões da execução

- **Exceções que o spike mostrou.** A 1ª medição da regra PHP acusou o que a casa exige. A regra ganhou como
  exceções:
  - o método de service que só chama o model, porque o controller não pode chamar o model;
  - a chave de `config/Config.php`;
  - a pasta `tests/Support/`, que vem da skill;
  - o achado que outra regra já nomeia, que fica com ela.

  A lista agnóstica ganhou as mesmas exceções de forma genérica, nos sinais 2 e 4.
- **Sinal 7 com teste próprio.** A função com teste próprio continua liberada também na casa. Só a exceção "o nome
  explica a regra" não vale para Helper.
- **Descoberta da sw-refactor.** O prompt do grupo "e" ganhou o campo `[LISTA_INFLADO]` e o bloco `inflado` na
  resposta. Sem eles, os sinais voltariam a ser contados como variante e entrariam no voto.
- **O que foi liberado na sw-refactor** vai para `Released inflated code` do `state.md`, e não para
  `Pending deviations`, que outro agente lê como pendência.
- **sw-plan.** O revisor e o juiz recebem o caminho absoluto da lista, porque o subagente roda na pasta do projeto.
- **Projetos de teste.** Os casos plantados têm chamador. Sem chamador, eles seriam código morto, que é assunto da
  `sw-dead-code-scan`.
