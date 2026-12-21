---
name: sw-browser-qa
description: >-
  Testa o sistema web no browser, sem janela ou numa janela para o usuário assistir: roda os fluxos de
  docs/e2e/fluxos.yml (abrir, clicar, preencher, conferir) contra o ambiente que o usuário escolher e
  devolve um relatório com o que passou, o que quebrou, print do passo que falhou, erros de console e
  chamadas de rede com erro, no desktop e no celular. Sem fluxos ainda, propõe os primeiros lendo as
  telas do projeto. Use SEMPRE que o usuário quiser ver se o sistema funciona de verdade no browser —
  "testa no browser", "abre o sistema e testa", "vê se o cadastro está funcionando", "roda os testes
  e2e", "testa o fluxo de pedido", "confere se a tela X abre", "testa com o Playwright", "roda o QA",
  "o login está funcionando?". NÃO use para escrever arquivos de teste e2e no projeto (.spec.ts, suíte
  do CI: sw-auto-test), gravar demo em vídeo (sw-screencast), mockup de tela que ainda não existe
  (sw-frontend-mockup-preview) nem revisar código (sw-code-review). Interação em português, via
  AskUserQuestion.
---

# QA no browser

Testar "abrindo o Playwright" do zero toda vez gasta tempo e não deixa nada para a próxima. Esta skill guarda os
fluxos num arquivo do projeto e roda todos do mesmo jeito, na largura certa da tela, com um relatório que diz o que
quebrou e onde. Roda sem janela, ou numa janela para o usuário assistir, se ele quiser.

**Toda pergunta é via `AskUserQuestion`.** O script é `node <skill-dir>/scripts/qa.mjs`, chamado aqui de `QA`.

## 1. Preparar

Rode `QA preparar --raiz .` (uma vez por máquina e por projeto; repetir não faz mal). Ele instala o Playwright e o
leitor de YAML em `~/.cache/sw-browser-qa/node`, nunca no projeto, e põe `docs/e2e/relatorios/` e `docs/e2e/.auth/`
no `.gitignore`. O browser é o Chrome da máquina.

## 2. Os fluxos

Ficam em `docs/e2e/fluxos.yml`; formato, verbos e seletores em `references/fluxos.md`: **leia antes de escrever ou
mudar um fluxo.** Sem o arquivo, parta do mapa (seção "Mapa do sistema"; sem mapa, ofereça fazê-lo) e
proponha de 3 a 6 fluxos dos caminhos principais (login, cadastro principal, a transação do negócio) e grave só com o
sim do usuário. Pedido de testar algo sem fluxo: escreva o fluxo novo, mostre e grave com o sim. Depois de gravar ou
mudar, rode `QA validar --raiz .`.

## 3. Rodar

1. **Sempre pergunte o alvo** antes de rodar, mesmo que só exista um: as opções são os `alvos` do YAML e o "Other"
   aceita outro endereço. Os fluxos podem criar dados: diga isso quando o alvo não for local.
2. **Pergunte se é para ver no browser**, na mesma chamada do alvo: **Sem janela** (rápido, padrão) / **Ver no
   browser** (abre o Chrome, só serve para quem está na frente desta máquina). Com **Ver no browser**, pergunte também
   a tela: **Desktop** / **Mobile** / **Ambas** (`--tela desktop|mobile|ambas`). Com janela, os passos rodam devagar,
   o elemento ganha um contorno vermelho antes de cada ação, o fluxo que passa fecha sozinho e **o que falha fica
   parado no erro até o usuário fechar a janela**: avise isso antes de rodar.
3. Rode `QA rodar --raiz . --alvo <url>`, mais `--ver` e `--tela` se escolhidos (ou `--fluxo "<nome>"` para um só).
   Ele imprime a pasta do relatório e sai com 0 (tudo ok), 1 (algum fluxo falhou) ou 2 (YAML, dependência ou login a
   resolver: a mensagem diz o quê). Com `--ver`, rode em segundo plano: ele espera o usuário fechar a janela da falha.
4. **Login.** O script escolhe sozinho: a sessão salva em `docs/e2e/.auth/<host>.json`; senão, usuário e senha das
   variáveis do bloco `login.env` (no ambiente ou no `.env` da raiz), e grava a sessão; senão sai com 2 e mostra um
   comando `npx playwright@<versão> codegen …`. Esse comando abre janela: **quem roda é o usuário**, nunca você.
   Mostre e espere.
5. **Sem o sim, nunca abra janela.** Janela só com **Ver no browser** escolhido nesta rodada, e sempre pelo `--ver`:
   nada de Playwright MCP. As larguras de cada tela estão em `references/fluxos.md`; com janela, o desktop usa a
   janela maximizada.

## 4. Ler o resultado

Leia o `resultado.json` da pasta impressa. Por fluxo e tela: `ok`; na falha, `passo`, `motivo`, `erro`, `url` e
`print`; sempre `console`, `rede` e `estouros`. Mostre no chat uma tabela curta (fluxo · desktop · mobile) e mande os
prints das falhas. Depois, por motivo:

- **`seletor`** (não achou o elemento): olhe o print e a URL e diga se **a tela mudou** (o botão mudou de nome ou de
  lugar: proponha o ajuste no YAML) ou se **é bug** (a tela não carregou, sumiu o que devia estar lá). Na dúvida,
  rode de novo só aquele fluxo com `--fluxo`.
- **`conferir`**: a tela abriu, mas o esperado não apareceu. Quase sempre é bug: diga o que apareceu no lugar.
- **`navegacao`**: a página não abriu ou respondeu erro. Com o alvo fora do ar, nada mais roda: diga e pare.
- **`tempo`**: algo demorou mais que `tempo` segundos. Sugira aumentar só se a tela é lenta de verdade.

Mesmo com o fluxo ok, erro de `console`, `rede` com 4xx/5xx e `estouros` (página mais larga que a tela) são
achados: liste. O `relatorio.html` da mesma pasta é a versão legível.

**Relatório.** Depois de mostrar o resultado, sempre pergunte numa chamada só: **para quem** (Quem decide / Cliente /
Equipe técnica / Não precisa), o **formato** (multiSelect: Markdown, HTML, PDF, Slides) e se há **logomarca** (o
caminho da imagem no "Other"). Com público escolhido, grave `resumo.json` na pasta da rodada seguindo
`references/relatorio.md` e rode `QA relatorio --pasta <pasta> --formato md,html,pdf,slides [--logo <imagem>]`, só com
os formatos pedidos. Mande os arquivos impressos ao usuário. O `relatorio.html` técnico continua na pasta.

## Mapa do sistema

`docs/e2e/mapa.md` diz quais telas o sistema tem, o que cada uma faz e quais já têm fluxo. Faça quando o usuário pedir
("faz o mapa", "atualiza o mapa") ou ofereça antes de propor fluxos, se ele não existir. **Só atualize quando o
usuário pedir.**

1. Liste as URLs das telas. Com `docs/project/inventory.json` (sw-codebase-guide), a seção `superficie` aponta os
   arquivos de rota: leia só esses. Sem ele, procure as rotas no código (backend e páginas do front).
2. Pergunte o alvo e rode `QA telas --raiz . --alvo <url> --rotas /a,/b/{id}`. Ele abre cada tela sem janela (logado,
   se o `fluxos.yml` tiver `login`) e imprime título, botões, links e campos; `{id}` é resolvido pela lista.
3. Escreva o mapa no formato de `references/mapa.md`.

Ao usar o mapa, diga de quando ele é e quantos commits tem de atraso (`git rev-list --count <commit>..HEAD`).

## Não faz

Escrever `.spec.ts` ou suíte de CI (sw-auto-test); gravar vídeo (sw-screencast); teste de carga.
