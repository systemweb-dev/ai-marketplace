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

Pergunte via `AskUserQuestion` só o que o pedido não respondeu. Uma chamada aceita até 4 perguntas:
faça **Formato, Público, Estilo e Voz** na primeira e **Tela, Ritmo e Entrega** numa segunda, logo em seguida
(o que o pedido já respondeu sai da lista e as duas chamadas podem virar uma).

- **Formato:** funcionalidade (um fluxo, 1-3 min) ou jornada (o sistema do início ao fim, em capítulos).
- **Público:** interno (padrão: dev, suporte, QA), cliente ou apresentação. Diz quanto detalhe
  técnico entra nas falas e sugere o estilo de fala.
- **Tela:** desktop ou mobile, quando o `config.yml` não decidir.
- **Voz:** ofereça as quatro, nesta ordem: **Francisca** (feminina, só pt-BR, padrão),
  **Antonio** (masculina, só pt-BR), **Thalita** (multilíngue: avise que palavra estrangeira
  pode sair com sotaque) e **Minha voz clonada**. A clonada só aparece se existir
  `~/.config/sw-screencast/voz/amostra.wav`; se não existir, diga numa linha como criar (seção "Voz clonada"). Ao escolher uma edge-tts, avise em uma linha que o
  texto das falas vai para a Microsoft. A escolha vira `--voz thalita|francisca|antonio|clonada`.
  Antes de gerar a voz, siglas, valores em real, porcentagens e termos em inglês comuns viram a
  forma falada em português (CNPJ → cê ene pê jota); a legenda mantém o texto escrito.
  Junto com as quatro, ofereça **Ouvir antes**: com o estilo escolhido na mesma chamada, gere a
  mesma frase curta com cada voz (`$PY $SC ouvir --raiz . --frase "<frase do roteiro>" --voz <voz>
  --estilo <estilo>`, mais `--ritmo <ritmo>` se o dono escolheu um), mande os mp3 (cada voz, estilo
  e ritmo sai num arquivo próprio, impresso pelo comando) e pergunte de novo qual fica.
- **Estilo de fala:** **Conversa** (alguém do lado explicando: "olha", "repara", frases encadeadas,
  pausas curtas), **Tutorial** (passo a passo calmo: "primeiro… depois… por último"),
  **Apresentação** (o ganho antes do clique, mais animada) ou **Direto** (só a ação e o efeito).
  Marque como recomendada a sugerida pelo público: interno → Conversa, cliente → Tutorial,
  apresentação → Apresentação. Vai para `estilo:` no roteiro. Cada estilo já traz pausa, junção de
  frases, emoção da voz clonada e ritmo.
- **Ritmo:** **Manter o do estilo** (recomendado), **Lento** (calmo, bom para treinamento e público
  leigo), **Normal** ou **Ágil** (mais rápido e animado). Só a escolha explícita vira
  `--ritmo lento|normal|agil`, que ajusta velocidade e tom da voz (na clonada, só a velocidade).
  Use o mesmo `--ritmo` no `storyboard` e no `gravar`, senão as falas são geradas de novo.
- **Entrega:** **só o vídeo** ou **vídeo + guia** (passo a passo em HTML e PDF). Padrão: vídeo + guia.

## Fase 2 — Montar o roteiro

**Antes de criar, veja se já existe.** Leia `docs/demos/demos.json` (título, módulo e `rotas` de
cada demo). Achou uma demo da mesma funcionalidade? Pergunte via `AskUserQuestion`: **vídeo só da
atualização** (curto, só o que mudou) / **regravar o principal** / **os dois**.

Crie a pasta pelo tipo, nunca pela data:

```bash
$PY $SC pasta --raiz . --tipo funcionalidade --modulo clientes --slug cadastro-de-cliente
$PY $SC pasta --raiz . --tipo fluxo-completo --slug jornada-do-sistema
$PY $SC pasta --raiz . --tipo atualizacao --de docs/demos/funcionalidades/clientes/cadastro-de-cliente --slug campo-cnpj
```

O módulo é o nome do menu ou da área do sistema (clientes, vendas, financeiro), em minúsculas e sem
acento. O vídeo de atualização mostra só a parte que mudou, com uma fala de abertura dizendo o que
mudou. Escreva o `roteiro.yml` dentro da pasta impressa. O formato e o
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

**Falas que explicam, não que narram o clique.** Cada fala diz **o que fazer** e, quando a ação
grava ou muda algo, **onde isso afeta o sistema** — em até duas frases, no jeito do estilo escolhido. Antes de
escrever, procure no código o efeito de cada passo: onde o dado aparece depois (menu, lista, select,
relatório), o que dispara (e-mail, notificação, status, estoque) e a regra que vale (obrigatório,
validação, permissão). Só entra efeito achado no código; registre de onde veio em `origem:` (a
narração ignora esse campo). Sem efeito encontrado, a fala fica no "o que fazer" — não invente.

- Robótico: "Clicamos em Salvar."
- Explica: "Ao salvar, o cliente já aparece em Vendas > Novo pedido e entra no relatório do mês."

**Escreva como se fala, não como se lê.** A voz imita o ritmo do texto: texto de manual sai voz de
robô. Fale com a pessoa ("clica em Novo", não "clicamos no botão Novo"), siga as regras do estilo (tabela
"Falas por estilo" em `references/roteiro.md`), frases curtas e uma ideia por frase. A pontuação vira
pausa, e o estilo decide quanto: na Conversa, frases curtas seguidas saem num fôlego só e o ponto
pausa 0,2 s; no Tutorial, cada frase sai separada e o ponto pausa 0,5 s. Reticências dão uma pausa
curta (0,15 s) no meio da ideia.

- De manual: "Preenchemos o campo nome. Clicamos em Salvar. O cliente é exibido na lista de pedidos."
- Falada: "Coloca o nome dele... e salva. Pronto! Ele já aparece lá na lista de pedidos."

A **consequência principal** da demo merece ser vista: acrescente depois dela passos com
`efeito: true` que navegam até lá e destacam o item ("Veja: ele já está na lista de clientes do
pedido."). As demais só são ditas. Exemplos por estilo em `references/roteiro.md`.

**Confira a pronúncia antes do storyboard.** Rode `$PY $SC termos --raiz . --roteiro <roteiro>`:
ele lista os termos das falas que ainda não estão em `docs/demos/pronuncia.yml` (siglas, nomes
com maiúscula no meio, palavras com número, termos em inglês) e como a voz falaria cada um hoje.
Para cada termo, proponha a forma falada e pergunte via `AskUserQuestion`, até 4 termos por
chamada, com as formas prováveis como opções (soletrar, ler como palavra, a forma por extenso) e
"Other" para o usuário escrever. Grave o aprovado com
`$PY $SC termos --raiz . --roteiro <roteiro> --adicionar "TERMO: como se fala"` (repita
`--adicionar` para vários). O glossário é do projeto e vale para todas as demos dele; a skill não
traz nenhum termo de domínio.

Nunca coloque credencial, nem o valor de `{{rodada}}`, numa fala. Use `{{rodada}}` nos valores
digitados, para a gravação não colidir com dados de gravações anteriores. Se a tela mostra dado
real de cliente (homologação com cópia de produção), liste os seletores em `mascarar:`.

## Fase 3 — Storyboard: ver antes de gravar

```bash
$PY $SC storyboard --raiz . --roteiro docs/demos/<demo>/roteiro.yml --voz <escolhida na fase 1> [--ritmo <escolhido>]
```

O estilo vem do `estilo:` do roteiro. Passe `--estilo <estilo>` só para ouvir outro estilo sem mudar
o roteiro, e `--ritmo` só se o dono escolheu um ritmo fora do estilo; use os mesmos valores no
`gravar`.

Roda o ensaio (prints reais e tempo de cada ação), gera a voz de cada fala em `<demo>/.vozes/`
(só o que mudou desde a última vez), grava `ritmo.json` e as imagens `storyboard-NN.png` (até 8
passos cada). Se o ensaio quebrar, o JSON traz o passo, a mensagem e o print: abra o print, corrija
o seletor e rode de novo. "abriu nova aba" significa que o fluxo saiu do vocabulário: proponha outro
caminho. Host fora de `hosts_permitidos` para tudo: pergunte ao usuário antes de mexer no config.

**Ajuste o ritmo antes de mostrar.** Leia `ritmo.json`. Passo com `silencio` (a ação passa a fala
em mais de 2 s): alongue a fala com algo útil, como a consequência ou o porquê. Passo com
`tela_parada` (a fala passa a ação em mais de 4 s): encurte a fala ou divida o passo. Reescreva só
esses e rode o `storyboard` de novo — no máximo 2 rodadas; o que sobrar fica marcado no quadro.

**Mostre no chat.** Envie as imagens `storyboard-NN.png` ao usuário (com `SendUserFile` quando
existir; senão, diga o caminho) com uma linha do que foi ajustado sozinho, e pergunte via
`AskUserQuestion`: **Aprovar / Ajustar / Corrigir pronúncia / Cancelar**. Em "Corrigir pronúncia",
refaça os menus do `termos` para os itens da faixa "Pronúncia" que o usuário apontar e rode o
`storyboard` de novo. Em "Ajustar", o usuário comenta livre ("corta
o 3", "fala do 5 mais curta", "mostra o filtro antes de salvar"): edite o `roteiro.yml`, rode o
`storyboard` de novo e mande as imagens novas com a lista do que mudou. Nada é gravado antes do
"Aprovar".

## Fase 4 — Gravar, montar e documentar

```bash
$PY $SC gravar --raiz . --roteiro docs/demos/<demo>/roteiro.yml --voz <escolhida na fase 1> [--ritmo <escolhido>]
```

Escolheu só o vídeo? Acrescente `--sem-guia`: o guia e o PDF não são gerados, e a demo entra na galeria com link para o `demo.mp4`.

Um comando faz o resto: reaproveita as vozes do storyboard (`<demo>/.vozes/`) e gera só a que
faltar, grava com cursor visível e destaque de clique, mistura as falas no tempo certo, embute a
legenda e gera `demo.mp4`, `demo.vtt`, `passos/NN.png` (e `capitulos/NN.mp4` na jornada), além de
atualizar `docs/demos/index.html`. `guia.html` e `guia.pdf` só saem se a entrega incluir o guia.

Leia os avisos da saída:
- **página renderizou com N px numa tela de M px:** a página não ocupa a tela (no mobile, o sistema
  não tem `<meta name="viewport">`). Mostre ao usuário antes de entregar.
- **passos com mais de 3 s de silêncio:** a ação demorou mais que a fala. Sugira dividir o passo ou
  alongar a fala.

Se o ffmpeg ou o PDF falharem, os intermediários ficam em `.tmp/`: rode `$PY $SC montar` ou
`$PY $SC documentar` com o mesmo `--roteiro`, sem regravar (se o `gravar` foi com `--sem-guia`,
eles leem isso de `.tmp/entrega.json` e também pulam o guia). Com sucesso, o `gravar` apaga `.tmp/`
(tem caminhos absolutos da máquina); para remontar depois sem regravar, grave com `--manter-tmp`.

## Fase 5 — Entregar

Confira você mesmo antes de entregar: extraia um quadro do meio do vídeo
(`ffmpeg -ss <s> -i demo.mp4 -frames:v 1 quadro.png`) e abra com a ferramenta de leitura. Cursor
visível, campos mascarados borrados, página na largura inteira e sem tela de login. Depois, mostre
os caminhos: com entrega vídeo + guia, o vídeo, o guia e o PDF, e ofereça abrir o guia; com só o
vídeo, o vídeo e o link da galeria (`docs/demos/index.html`). A pasta da demo é autocontida: abre por
duplo clique e pode ir zipada para o suporte (sem `.tmp/`, que o `gravar` apaga ao terminar bem;
se a pasta foi gravada com `--manter-tmp`, apague `.tmp/` antes de zipar).

## Regravar

"Regrava a demo de X" → ache a pasta pelo `docs/demos/demos.json`, rode o `storyboard` (Fase 3) e,
depois do "Aprovar", o `gravar`. Numa jornada, regrave a jornada inteira; regravar um capítulo isolado ainda não existe.

## Voz clonada

Só a voz do próprio usuário (a de outra pessoa exige o consentimento dela). Para criar a amostra,
mostre o texto de `assets/texto-amostra.md` e peça uma gravação de 10 a 30 s, num lugar silencioso.
Serve qualquer formato (o gravador do celular dá m4a, o WhatsApp dá ogg): converta para o lugar
certo, nunca dentro de `docs/demos/`:

```bash
mkdir -p ~/.config/sw-screencast/voz
ffmpeg -y -i <arquivo recebido> -ac 1 -ar 24000 ~/.config/sw-screencast/voz/amostra.wav
```

Gere uma frase de teste com `$PY $SC ouvir --raiz . --frase "…" --voz clonada` e mande ao usuário para aprovar antes de gravar a demo. Na primeira vez, instale
com `$PY $SC preparar --raiz . --voz-clonada`. Detalhes e motores em `references/voz.md`.

## Regras que não se negociam

- Só `localhost` ou host declarado em `hosts_permitidos`. Produção nunca.
- Credencial só no `.env`, lida por nome. Nunca em roteiro, fala, legenda, log ou mensagem.
- Tela na proporção correta em toda exploração e gravação: viewport igual à tela gravada.
- `docs/demos/` fica fora do git do projeto.
