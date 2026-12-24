---
name: sw-browser-qa
description: >-
  Testa o sistema web no browser, sem janela ou numa janela para o usuário assistir: lê no código a tela
  que o usuário pediu, executa o passo a passo (abrir, clicar, preencher, conferir) um passo por vez contra
  o ambiente que ele escolher, olhando a tela a cada passo, e devolve um relatório com o que passou, o que
  quebrou, print do passo que falhou, erros de console e chamadas de rede com erro, no desktop e no celular.
  Não cria arquivo de fluxo no projeto. Use SEMPRE que o usuário quiser ver se o sistema funciona de verdade
  no browser — "testa no browser", "abre o sistema e testa", "vê se o cadastro está funcionando", "testa o
  fluxo de pedido", "confere se a tela X abre", "testa o que eu mudei no browser", "testa com o Playwright",
  "roda o QA", "o login está funcionando?". NÃO use para escrever arquivos de teste e2e no projeto (.spec.ts,
  suíte do CI: sw-auto-test), gravar demo em vídeo (sw-screencast), mockup de tela que ainda não existe
  (sw-frontend-mockup-preview) nem revisar código (sw-code-review). Interação em português, via
  AskUserQuestion.
---

# QA no browser

O usuário pede um teste ("testa o cadastro de cliente") e recebe o resultado: você lê o código daquela tela, executa
um passo por vez num browser que fica aberto e olha a tela a cada passo, para o passo seguinte usar o nome real do
botão e do campo. **Não crie arquivo de fluxo** nem nada no projeto além da pasta de relatório.

**Toda pergunta é via `AskUserQuestion`.** O script é `node <skill-dir>/scripts/qa.mjs`, chamado aqui de `QA`.

## 1. Preparar

Rode `QA preparar --raiz .` (uma vez por máquina e por projeto; repetir não faz mal). Ele instala o Playwright em
`~/.cache/sw-browser-qa/node`, nunca no projeto, e põe `docs/e2e/relatorios/` e `docs/e2e/.auth/` no `.gitignore`.
O browser é o Chrome da máquina. Projeto com `docs/e2e/fluxos.yml` de uma versão anterior: o arquivo não é mais lido;
avise uma vez que pode ser apagado.

## 2. Ler o código

Teste só o que foi pedido. Antes de abrir o browser, leia **só** a rota, a tela e o que ela chama: de lá saem o
endereço, os nomes dos campos e dos botões e o que aparece quando dá certo. Com `docs/e2e/mapa.md`, use-o para achar
a tela. Pedido de "testar o que mudou": leia o `git diff` e teste as telas tocadas.

Diga o roteiro no chat em 3 a 6 linhas e já comece. Pergunte antes só se o teste cria dado e o alvo não é local, ou
se há ação destrutiva (excluir, remover, cancelar, pagar).

## 3. Executar

1. **Sempre pergunte o alvo** antes de abrir, mesmo que só exista um: as opções são os endereços que você achar no
   projeto (`.env`, docker-compose) e o "Other" aceita outro.
2. **Pergunte se é para ver no browser**, na mesma chamada do alvo: **Sem janela** (rápido, padrão) / **Ver no
   browser** (abre o Chrome, só serve para quem está na frente desta máquina). Com **Ver no browser**, pergunte também
   a tela: **Desktop** / **Mobile** / **Ambas**. Com janela, os passos rodam devagar, o elemento ganha um contorno
   vermelho antes de cada ação e **a janela fica aberta no erro até o `QA fechar`**: avise isso antes.
3. `QA abrir --raiz . --alvo <url> --rota <caminho> --nome "<o que está sendo testado>"`, mais `--ver` e
   `--tela desktop|mobile|ambas` se escolhidos (padrão: ambas, sem janela). Ele abre a tela e imprime o que há nela.
4. Um `QA passo <verbo> <argumento>` por vez; verbos, seletores e a resposta estão em `references/passos.md`: **leia
   antes do primeiro passo.** Escolha o próximo passo pela resposta do anterior (`botoes`, `campos`, `url`), não de
   memória. Termine num `conferir` do resultado que importa para o negócio.
5. **Passo que falhou** (saída 1): leia a resposta e o código, corrija e mande de novo; **no máximo 2 correções por
   passo**. Não passou: pare, é achado. Saída 2 é algo a resolver antes (a mensagem diz o quê).
6. `QA fechar --raiz .` repete no celular os passos que deram certo, grava o relatório, imprime a pasta e sai com 0
   (tudo ok) ou 1 (algo falhou). **Sempre feche**, mesmo desistindo do teste: a sessão é um processo aberto.
7. **Login.** Havendo sessão salva em `docs/e2e/.auth/<host>.json`, o `abrir` já entra logado. Sem ela (a tela
   redireciona para o login): leia a tela de login no código, faça `QA abrir` nela, os passos de login com
   `{{env:E2E_USUARIO}}` e `{{env:E2E_SENHA}}` no lugar dos valores (o script lê do ambiente ou do `.env` da raiz;
   nunca escreva a senha no comando), um `conferir` de algo que só aparece logado e `QA fechar --login`, que grava a
   sessão sem gerar relatório (se o login não passou, sai com 1 e não grava). Sem as variáveis,
   o passo sai com 2 e mostra um comando `npx playwright@<versão> codegen …`. Esse comando abre janela: **quem roda é
   o usuário**, nunca você. Mostre e espere.
8. **Sem o sim, nunca abra janela.** Janela só com **Ver no browser** escolhido nesta rodada, e sempre pelo `--ver`:
   nada de Playwright MCP.

## 4. Ler o resultado

Leia o `resultado.json` da pasta impressa. Por tela (desktop e mobile): `ok`; na falha, `passo`, `motivo`, `erro`, `url` e
`print`; sempre `console`, `rede` e `estouros`. Mostre no chat uma tabela curta (teste · desktop · mobile) e mande os
prints das falhas. Depois, por motivo:

- **`seletor`** (não achou o elemento, mesmo depois das correções): olhe o print e a URL e diga se **a tela mudou**
  em relação ao código (o botão existe no código e não na tela: build ou ambiente desatualizado) ou se **é bug** (a
  tela não carregou, sumiu o que devia estar lá).
- **`conferir`**: a tela abriu, mas o esperado não apareceu. Quase sempre é bug: diga o que apareceu no lugar.
- **`navegacao`**: a página não abriu ou respondeu erro. Com o alvo fora do ar, nada mais roda: diga e pare.
- **`tempo`**: algo demorou mais que `tempo` segundos. Sugira aumentar só se a tela é lenta de verdade.

Mesmo com o teste ok, erro de `console`, `rede` com 4xx/5xx e `estouros` (página mais larga que a tela) são
achados: liste. O `relatorio.html` da mesma pasta é a versão legível.

**Relatório.** Depois de mostrar o resultado, sempre pergunte numa chamada só: **para quem** (Quem decide / Cliente /
Equipe técnica / Não precisa), o **formato** (multiSelect: Markdown, HTML, PDF, Slides) e se há **logomarca** (o
caminho da imagem no "Other"). Com público escolhido, grave `resumo.json` na pasta da rodada seguindo
`references/relatorio.md` e rode `QA relatorio --pasta <pasta> --formato md,html,pdf,slides [--logo <imagem>]`, só com
os formatos pedidos. Mande os arquivos impressos ao usuário. O `relatorio.html` técnico continua na pasta.

## Mapa do sistema

`docs/e2e/mapa.md` diz quais telas o sistema tem e o que cada uma faz. Faça quando o usuário pedir
("faz o mapa", "atualiza o mapa") ou ofereça quando o usuário não souber dizer qual tela testar. **Só atualize quando o
usuário pedir.**

1. Liste as URLs das telas. Com `docs/project/inventory.json` (sw-codebase-guide), a seção `superficie` aponta os
   arquivos de rota: leia só esses. Sem ele, procure as rotas no código (backend e páginas do front).
2. Pergunte o alvo e rode `QA telas --raiz . --alvo <url> --rotas /a,/b/{id}`. Ele abre cada tela sem janela (logado,
   se houver sessão salva: ver Login) e imprime título, botões, links e campos; `{id}` é resolvido pela lista.
3. Escreva o mapa no formato de `references/mapa.md`.

Ao usar o mapa, diga de quando ele é e quantos commits tem de atraso (`git rev-list --count <commit>..HEAD`).

## Não faz

Guardar o passo a passo para repetir depois; escrever `.spec.ts` ou suíte de CI (sw-auto-test); gravar vídeo
(sw-screencast); teste de carga.
