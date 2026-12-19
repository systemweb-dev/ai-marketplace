---
titulo: sw-browser-qa fluxos que rodam
slug: 2026-12-19-sw-browser-qa-fluxos-que-rodam
criado: 2026-12-19
estado: concluido
mapa: 2026-12-19-sw-browser-qa-testar-o-sistema-no-browser
fatia: 1
---

# sw-browser-qa — fatia 1: fluxos que rodam

## Objetivo & outcome

O dono pede com frequência "testa no browser" e hoje o agente refaz tudo do zero, abrindo janela do Playwright, sem
lugar para guardar o que testou [usuário]. Outcome desta fatia: a skill nova `sw-browser-qa` roda, headless, os
fluxos guardados em `docs/e2e/fluxos.yml` do projeto contra o alvo que o dono escolher, e devolve um relatório com
✓/✗ por fluxo, print do passo que falhou, erros de console e chamadas de rede com erro. Isto já resolve "conferir que
funciona agora"; explorar e "o que mudou" são a fatia 2 (ver o mapa).

## Arquitetura

```
~/.claude/skills/sw-browser-qa/        (publicada com make sync SKILL=sw-browser-qa CATEGORY=development)
  SKILL.md                ← quando rodar, perguntar o alvo, ler o resultado, dizer se a tela mudou ou é bug
  references/fluxos.md    ← formato do fluxos.yml, verbos, seletores, exemplos
  scripts/qa.mjs          ← preparar · validar · rodar (Node, só ele)
  tests/*.test.mjs        ← node --test; app de exemplo em tests/app/
```

**Uma linguagem só (Node).** O YAML, o Playwright e o relatório vivem no mesmo script; o `preparar` usa só módulos
nativos e instala `playwright@1.65.2` (a mesma versão da sw-screencast
[visto: plugins/sw-screencast/skills/sw-screencast/scripts/screencast.py:19]) e `yaml@2.9.1` [doc: npm view yaml
version · 2.9.1 · 2026-12-19] em `~/.cache/sw-browser-qa/node`, como a sw-screencast faz com o dela
[visto: plugins/sw-screencast/skills/sw-screencast/scripts/screencast.py:149]. Browser: o Chrome da máquina
(`channel: 'chrome'`), como a sw-screencast [visto: plugins/sw-screencast/skills/sw-screencast/scripts/pw.mjs:6].

**`docs/e2e/fluxos.yml`** [usuário: catálogo no projeto]:

```yaml
alvos: { local: http://localhost:8080, homologacao: https://homolog.exemplo.com }
tela: ambas                               # desktop (1920x1080, padrão) | mobile ("iPhone 15", 393 px) | ambas
login:
  sessao: docs/e2e/.auth/{host}.json
  env: { usuario: E2E_USUARIO, senha: E2E_SENHA,
         campos: { usuario: "#email", senha: "#senha", entrar: "text=Entrar" } }
fluxos:
  - nome: Cadastro de cliente
    telas: ["/clientes"]
    passos:
      - abrir: /clientes
      - clicar: "text=Novo cliente"
      - preencher: { "#nome": "Padaria {{rodada}}" }
      - clicar: "text=Salvar"
      - conferir: { texto: "Cliente salvo" }
```

Verbos: os da sw-screencast sem os de narração (`abrir`, `clicar`, `preencher`, `selecionar`, `esperar`, `tecla`,
`passar`, `rolar`) [visto: plugins/sw-screencast/skills/sw-screencast/references/roteiro.md:38], mais `conferir` com
um de `texto`, `seletor`, `url` (trecho) ou `ausente` (seletor que não pode estar). Um verbo por passo; `{{rodada}}`
vira um código aleatório por execução. `telas` é opcional nesta fatia (a fatia 2 usa).

**Comandos.** `qa.mjs preparar --raiz .` instala o que faltar e põe `docs/e2e/relatorios/` e `docs/e2e/.auth/` no
`.gitignore`. `qa.mjs validar --raiz .` recusa YAML errado dizendo fluxo, passo e motivo. `qa.mjs rodar --raiz .
--alvo <url> [--fluxo <nome>]` roda e imprime o caminho de `docs/e2e/relatorios/<AAAA-MM-DD-HHMM>/`.

**Fluxo da skill.** Sem `fluxos.yml`: a skill propõe os primeiros fluxos lendo rotas e telas do projeto e grava só
com o sim. Sempre pergunta o alvo via `AskUserQuestion` (os de `alvos` + "Other") [usuário: qualquer um, sempre
pergunta]. Login, nesta ordem [usuário: as duas, detectando]: o arquivo de sessão do host existe → usa; senão as
variáveis do `env` existem (no ambiente do processo ou, se não, no `.env` da raiz do projeto) → loga pelo formulário
e grava a sessão em `docs/e2e/.auth/<host>.json` para as próximas vezes; senão para e mostra ao dono o comando
`npx playwright@1.65.2 codegen --save-storage=docs/e2e/.auth/<host>.json <url>`, que **o dono** roda (ele abre
janela; a skill nunca roda). Cada fluxo roda num contexto novo, por tela pedida; viewport =
tela (`clientWidth` conferido) [usuário: proporção correta]. Depois de cada passo, se a página passa da largura
(`scrollWidth > clientWidth`), o fluxo registra `estouro` com a URL e a largura (bug do mapa; não reprova o fluxo,
entra como achado).

**Resultado.** Na pasta do relatório: `resultado.json` (por fluxo e tela: ok, passo que falhou, motivo, url, print,
erros de console, respostas ≥ 400 com método e URL, estouros de largura), `relatorio.html` (o mesmo conteúdo, legível,
com os prints) e os prints. Motivo da falha é um de
`seletor` (não achou), `conferir` (achou a tela, mas o esperado não estava), `navegacao` (erro ao abrir) ou
`tempo`. No chat: resumo curto e os prints das falhas; falha de `seletor` → a skill olha o print e a URL do relatório (se
precisar, roda de novo só aquele fluxo; nunca abre janela nem usa o Playwright MCP), diz se a tela mudou ou é bug e
propõe o ajuste no YAML.

## Erro

YAML inválido: `validar` e `rodar` saem com código 2 sem abrir o browser. Dependência faltando: código 2 mandando
rodar `preparar`. Alvo fora do ar: o fluxo falha com `navegacao` e os outros não rodam (código 1). Falha de fluxo:
código 1, relatório gerado igual. Tudo ok: código 0.

## Testes

`node --test tests/`: validação (verbo desconhecido, dois verbos no passo, `conferir` sem critério, fluxo sem
passos); escolha do login (sessão > variável do processo > `.env` da raiz > pedir) e sessão gravada depois do login
por formulário; `preparar` no `.gitignore` (idempotente); integração real headless
contra `tests/app/` servido em `127.0.0.1`: um fluxo passa, um falha em `conferir`, um em `seletor`, e a página com
`console.error`, uma chamada 500 e uma página mais larga que o celular aparecem no `resultado.json`; `clientWidth` igual à viewport nas duas telas.

## Não-objetivos

`explorar` e "o que mudou" (fatia 2); gerar `.spec.ts` (sw-auto-test); vídeo (sw-screencast); rodar em paralelo;
teste de carga; acessibilidade completa.

## Restrição de simplicidade

Um script Node, duas dependências fixas no cache, sem banco, sem servidor próprio. O YAML é a fonte.

## Appetite

Um dia; tamanho M (uma entrega).

## Decisões

- **Executor próprio headless** e não o Playwright MCP [usuário: abordagem C]: repete igual e não abre janela.
- **Só Node** e não Python + Node como a sw-screencast: o YAML precisaria de `pyyaml` num venv; com o `yaml` do npm
  tudo fica num processo e num cache.
- **Vocabulário da sw-screencast** [usuário]: um fluxo testado pode virar demo depois; cópia própria do executor,
  porque cada plugin é instalado sozinho.
- **Relatório e sessão fora do git**: execução real nunca vai para commit.

## Restrições verificáveis

| Restrição | Como checar |
|---|---|
| Nunca abre janela | teste: `rodar` lança com `headless: true`; `grep -n "headless: false" scripts/qa.mjs` vazio |
| Página sem corte | teste: `clientWidth` = largura da viewport em desktop e mobile |
| Relatório e sessão fora do git | teste: `preparar` grava as duas linhas no `.gitignore` uma vez só |

## Suposições

| Suposição | Risco | Como validar |
|---|---|---|
| `playwright@1.65.2` instalado no cache roda com `channel: 'chrome'` desta máquina em headless | o executor nem abre | spike: task 1, abrir `tests/app/` e tirar um print |
| A skill sabe distinguir "tela mudou" de "bug" só com o print e a URL | diagnóstico errado | rodada real com o dono num projeto dele |

## Decisões da execução

- O YAML ganhou `tempo` (segundos de espera por elemento, padrão 10) e `login.env.pagina` (padrão `/`).
- A pasta do relatório leva os segundos (`AAAA-MM-DD-HHMMSS`) e só nasce depois do login.
- Demora ao abrir é `tempo`, não fora do ar; só erro de rede para a rodada. Login, sessão ilegível, Chrome ausente,
  `--alvo` sem http e opção desconhecida saem com 2. O `validar` confere o tipo do argumento de cada verbo.
- O console ignora "Failed to load resource" (já está em `rede`) e a rede ignora o 404 do `/favicon.ico`.
- A sw-auto-test ganhou a fronteira na descrição; disparo 12/12 nos dois juízes.
