---
name: sw-screencast
description: >
  Grava uma demonstração narrada de um sistema web: abre o browser, executa o fluxo, grava a tela
  com cursor visível e narra cada passo, e entrega um vídeo MP4 com legenda, um guia HTML com o
  passo a passo em prints e um guia PDF em A4, tudo a partir de um roteiro.yml que dá para regravar
  quando a tela muda. Serve para uma funcionalidade só (1-3 min) ou para a jornada inteira do
  sistema em ordem cronológica, dividida em capítulos. A voz é configurável: edge-tts (padrão),
  Piper offline ou a voz do próprio usuário, clonada com Chatterbox. Use SEMPRE que o usuário quiser
  MOSTRAR como algo funciona no sistema em vídeo ou em guia — "grava uma demo de…", "mostra em
  vídeo como funciona o cadastro", "faz um vídeo narrado do fluxo de pedido", "tutorial em vídeo do
  sistema", "documenta essa funcionalidade em vídeo", "do início ao fim, como usar o sistema",
  "guia em PDF de como usar o módulo X", "regrava a demo, a tela mudou", "screencast da feature".
  Dispare mesmo sem a palavra "vídeo" quando a intenção for demonstrar o uso de uma tela ou de um
  fluxo para outra pessoa (suporte, QA, dev novo, cliente, gestor). NÃO use para teste e2e ou
  automação de teste (sw-auto-test), diagrama de fluxo ou arquitetura (sw-flow-diagram), mockup de
  tela que ainda não existe (sw-frontend-mockup-preview), documentação do código do projeto
  (sw-codebase-guide), nem para gravar ambiente de produção. Interação em português (PT-BR), toda
  decisão via AskUserQuestion.
---

# Screencast — demo narrada em vídeo, guia e PDF

Transforma "mostra como funciona X" num pacote que a pessoa assiste ou consulta sem precisar de
reunião: um vídeo narrado, um guia HTML com prints e um PDF. O coração é o `roteiro.yml`: cada passo
tem uma fala e uma ação. Como o roteiro fica salvo, regravar quando a tela muda custa minutos.

**Toda decisão ao usuário é via `AskUserQuestion`** (menu clicável), nunca pergunta em texto solto.
A única exceção é o usuário descrevendo livremente o fluxo ou um ajuste no roteiro.

`<skill-dir>` é a pasta desta skill. O maestro é `scripts/screencast.py`, rodado com o Python do
venv da skill:

```bash
PY=~/.cache/sw-screencast/venv/bin/python
SC="<skill-dir>/scripts/screencast.py"
```

## Fase 0 — Preparar (1ª vez no projeto)

Se `~/.cache/sw-screencast/venv` não existe, crie antes (o maestro precisa do `pyyaml`):

```bash
python3 -m venv ~/.cache/sw-screencast/venv && ~/.cache/sw-screencast/venv/bin/pip install -q pyyaml
$PY $SC preparar --raiz .
```

O `preparar` instala o que faltar, mesmo com o venv já criado (edge-tts, pytest e o Playwright
em `~/.cache/sw-screencast/`, nunca no projeto), cria `docs/demos/config.yml` e põe `docs/demos/`
no `.gitignore`. Depois, leia o `config.yml` com o usuário e ajuste: `alvo.url`, `hosts_permitidos`,
o bloco `login` (seletores do formulário e os nomes das variáveis no `.env`), `antes_de_gravar`
(seed/reset, se o projeto tiver), `voz` e `tela` (`desktop` ou `mobile`). Detalhes em `references/privacidade.md`.

Se o login tem 2FA ou SSO, não tente automatizar: peça ao usuário para gerar a sessão uma vez com o
comando que o `login` sugere (`npx playwright@1.65.2 codegen --save-storage=docs/demos/.auth/<host>.json <url>`).

## Fase 1 — Entender o pedido

Pergunte numa só chamada de `AskUserQuestion` (até 4 perguntas), só o que o pedido não respondeu:

- **Formato:** funcionalidade (um fluxo, 1-3 min) ou jornada (o sistema do início ao fim, em capítulos).
- **Público:** interno (padrão: dev, suporte, QA), cliente ou apresentação. Muda o tom das falas.
- **Tela:** desktop ou mobile, quando o `config.yml` não decidir.
- **Voz:** ofereça as quatro, nesta ordem: **Thalita** (feminina, a mais natural do edge-tts),
  **Francisca** (feminina, mais lenta), **Antonio calmo** (masculina) e **Minha voz clonada**. A
  clonada só aparece se existir `~/.config/sw-screencast/voz/amostra.wav`; se não existir, diga
  numa linha como criar (seção "Voz clonada"). Ao escolher uma edge-tts, avise em uma linha que o
  texto das falas vai para a Microsoft. A escolha vira `--voz thalita|francisca|antonio-calmo|clonada`.

## Fase 2 — Montar o roteiro

Crie a pasta `docs/demos/<AAAA-MM-DD>-<slug>/` e escreva o `roteiro.yml` nela. O formato e o
vocabulário fechado de ações (`abrir`, `clicar`, `preencher`, `selecionar`, `esperar`, `rolar`,
`destacar`, `pausa`, `tecla`, `passar`) estão em `references/roteiro.md` — leia antes de escrever.

Dois caminhos, ofereça via menu quando não for óbvio:

1. **Você monta (padrão).** Leia o código que o pedido toca (rotas, telas, componentes) para entender
   o fluxo e achar seletores estáveis (`#id`, `data-testid`, `text=`, `role=`). Se houver um browser
   via MCP, navegue no sistema para confirmar o caminho — **com a tela na proporção da demo**: antes
   de qualquer print, redimensione para 1920x1080 (ou para o aparelho mobile). Página renderizada
   menor que a janela, com faixa vazia ao lado, é print errado.
2. **O usuário navega.** Ele abre `npx playwright@1.65.2 codegen <url>`, clica no fluxo e cola o
   código gerado. Você converte cada ação para o vocabulário do roteiro e escreve as falas.

Boas falas: uma ou duas frases por passo, explicando o porquê no tom do público. Nunca coloque
credencial, nem o valor de `{{rodada}}`, numa fala. Use `{{rodada}}` nos valores digitados, para a
gravação não colidir com dados de gravações anteriores. Se a tela mostra dado real de cliente
(homologação com cópia de produção), liste os seletores em `mascarar:`.

## Fase 3 — Aprovar o roteiro

Mostre o roteiro em formato legível (número, fala, ação) e peça aprovação via `AskUserQuestion`:
**Aprovar / Ajustar / Cancelar**. Nada é gravado antes do "Aprovar".

## Fase 4 — Ensaio

```bash
$PY $SC ensaiar --raiz . --roteiro docs/demos/<demo>/roteiro.yml
```

Roda `antes_de_gravar` e executa o roteiro sem gravar. Código 2 = algum passo quebrou: o JSON
impresso traz o passo, a mensagem e o print da tela naquele momento. Abra o print, corrija o seletor
no roteiro e ensaie de novo. "abriu nova aba" significa que o fluxo saiu do vocabulário: proponha
outro caminho. Host fora de `hosts_permitidos` para tudo: pergunte ao usuário antes de mexer no config.

## Fase 5 a 7 — Gravar, montar e documentar

```bash
$PY $SC gravar --raiz . --roteiro docs/demos/<demo>/roteiro.yml --voz <escolhida na fase 1>
```

Um comando faz o resto: gera a voz de cada passo, grava com cursor visível e destaque de clique,
mistura as falas no tempo certo, embute a legenda e gera `demo.mp4`, `demo.vtt`, `passos/NN.png`,
`guia.html`, `guia.pdf` (e `capitulos/NN.mp4` na jornada), além de atualizar `docs/demos/index.html`.

Leia os avisos da saída:
- **página renderizou com N px numa tela de M px:** a página não ocupa a tela (no mobile, o sistema
  não tem `<meta name="viewport">`). Mostre ao usuário antes de entregar.
- **passos com mais de 3 s de silêncio:** a ação demorou mais que a fala. Sugira dividir o passo ou
  alongar a fala.

Se o ffmpeg ou o PDF falharem, os intermediários ficam em `.tmp/`: rode `$PY $SC montar` ou
`$PY $SC documentar` com o mesmo `--roteiro`, sem regravar. Com sucesso, o `gravar` apaga `.tmp/`
(tem caminhos absolutos da máquina); para remontar depois sem regravar, grave com `--manter-tmp`.

## Fase 8 — Entregar

Confira você mesmo antes de entregar: extraia um quadro do meio do vídeo
(`ffmpeg -ss <s> -i demo.mp4 -frames:v 1 quadro.png`) e abra com a ferramenta de leitura. Cursor
visível, campos mascarados borrados, página na largura inteira e sem tela de login. Depois, mostre
os caminhos (vídeo, guia, PDF) e ofereça abrir o guia. A pasta da demo é autocontida: abre por
duplo clique e pode ir zipada para o suporte (sem `.tmp/`, que o `gravar` apaga ao terminar bem;
se a pasta foi gravada com `--manter-tmp`, apague `.tmp/` antes de zipar).

## Regravar

"Regrava a demo de X" → ache a pasta em `docs/demos/`, rode o ensaio (fase 4) e, se passar, o
`gravar`. Numa jornada, regrave a jornada inteira; regravar um capítulo isolado ainda não existe.

## Voz clonada

Só a voz do próprio usuário (a de outra pessoa exige o consentimento dela). Para criar a amostra,
mostre o texto de `assets/texto-amostra.md` e peça uma gravação de 10 a 30 s, num lugar silencioso.
Serve qualquer formato (o gravador do celular dá m4a, o WhatsApp dá ogg): converta para o lugar
certo, nunca dentro de `docs/demos/`:

```bash
mkdir -p ~/.config/sw-screencast/voz
ffmpeg -y -i <arquivo recebido> -ac 1 -ar 24000 ~/.config/sw-screencast/voz/amostra.wav
```

Gere uma frase de teste com a voz clonada e mande ao usuário para aprovar antes de gravar a demo. Na primeira vez, instale
com `$PY $SC preparar --raiz . --voz-clonada`. Detalhes e motores em `references/voz.md`.

## Regras que não se negociam

- Só `localhost` ou host declarado em `hosts_permitidos`. Produção nunca.
- Credencial só no `.env`, lida por nome. Nunca em roteiro, fala, legenda, log ou mensagem.
- Tela na proporção correta em toda exploração e gravação: viewport igual à tela gravada.
- `docs/demos/` fica fora do git do projeto.
