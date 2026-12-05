---
titulo: sw-screencast demo narrada em video com guia e PDF
slug: 2026-12-04-sw-screencast-demo-narrada-em-video-com-guia-e-pdf
criado: 2026-12-04
estado: concluido
---

# sw-screencast — demo narrada em vídeo, com guia e PDF

> Fontes externas conferidas em [`referencias/fontes.md`](referencias/fontes.md).

## Objetivo & outcome

Mostrar como funciona uma funcionalidade do sistema, ou o uso do sistema do início ao fim em ordem
cronológica, sem reunião: o Claude abre o browser, executa o fluxo, grava a tela e narra. [usuário]

**Outcome:** um pedido em linguagem natural ("grava uma demo do cadastro de cliente") gera, sem
edição manual, uma pasta com o vídeo narrado (MP4 com faixa de legenda e `demo.vtt` ao lado), um guia HTML (vídeo + passo a passo
com prints) e um guia PDF (prints + texto, A4). Quando a tela muda, "regrava a demo" refaz tudo a
partir do roteiro salvo. [usuário]

**Público:** padrão é o time interno (dev, suporte, QA); a cada gravação dá para escolher outro
público (cliente, apresentação), que muda o tom das falas. [usuário]

## Não-objetivos

- Música de fundo, vinheta, edição de vídeo. [usuário]
- Outros idiomas: narração e legenda só em pt-BR. [usuário]
- App desktop ou mobile: só sistema web no browser. [usuário]
- Publicar fora (YouTube, Drive): só grava local. [usuário]
- Gravar produção: só local ou homologação. [usuário]
- Ações livres em código no roteiro: só o vocabulário fechado abaixo.

**Restrição de simplicidade:** um maestro, um gravador, adaptadores de voz atrás de uma interface
única. Nada de editor visual de roteiro nem servidor próprio. Se for preciso cortar, a galeria
`index.html` e o Piper são os primeiros a adiar.

**Appetite:** médio (comparável à `sw-flow-diagram`). **MVP:** valida o ciclo roteiro → vídeo →
guia num fluxo real; acabamento visual do guia é secundário.

## Design

### Fluxo de uma rodada

0. **Preparar** (1ª vez no projeto): confere dependências, cria `docs/demos/config.yml`, põe
   `docs/demos/` no `.gitignore` do projeto. [usuário]
1. **Entender:** funcionalidade (1-3 min) ou jornada (capítulos); público.
2. **Roteiro:** padrão é o Claude ler o código, explorar o sistema e escrever o `roteiro.yml`;
   alternativa é o usuário navegar no `playwright codegen` e o Claude converter e escrever as falas. [usuário]
3. **Aprovar o roteiro** (menu): nada é gravado antes.
4. **Ensaio:** roda `antes_de_gravar` (se houver) e executa o roteiro sem gravar, validando cada
   seletor. Quebrou → mostra o print e propõe a correção.
5. **Gravar:** roda `antes_de_gravar` de novo, gera a voz de todos os passos, grava o vídeo com
   cursor visível, tira um print por passo e grava `tempos.json`.
6. **Montar:** corta o vídeo a partir do flash T0 (some a abertura em branco), mistura as falas
   (`adelay` + `amix`) e embute a legenda como faixa `mov_text`: `demo.mp4` H.264 + AAC + legenda.
   O `demo.vtt` fica ao lado, com o mesmo conteúdo.
7. **Documentar:** `guia.html` (vídeo + passos, legenda embutida), `guia.pdf` (via `page.pdf()` do
   Chrome), atualiza `docs/demos/index.html`.
8. **Entregar:** caminhos e oferta de abrir o guia.

**Jornada:** a jornada inteira roda num **único contexto do browser**, gravada de uma vez, para a
sessão e os dados criados num capítulo seguirem para o próximo. O vídeo completo é essa gravação;
os vídeos por capítulo são **cortes** dela pelos tempos de início de cada capítulo (vídeo, áudio e VTT
com offset). `antes_de_gravar` roda uma vez por jornada, e `{{rodada}}` é o mesmo em todos os
capítulos. Guia com sumário.
**Regravar:** reusa o `roteiro.yml` e refaz da fase 4 em diante. Numa jornada, regrava a jornada
inteira; regravar um capítulo isolado fica fora da v1.

### Sincronia

A voz de todos os passos é gerada antes, então a duração de cada fala é conhecida. Na gravação,
cada passo marca o instante de início e espera `max(ação, fala)`. O deslocamento entre o relógio do
Node e o início real do vídeo é medido com um flash num instante T0 conhecido no relógio do Node:
o ffmpeg acha o primeiro frame claro depois da abertura em branco, e o deslocamento é descontado de
todos os `adelay`. Na gravação real há um flash só; o "flash por passo" é um modo de teste do
`gravar.mjs`. `viewport` e `recordVideo.size` são ambos 1920x1080 (sem `size`, o Playwright reduz
para no máximo 800x800). Passos com silêncio acima de 3 s são avisados no fim.

### Roteiro

```yaml
titulo: Cadastro de cliente
publico: interno
mascarar: [".cpf", "[data-sensivel]"]   # blur por CSS antes de gravar
passos:
  - fala: "Na tela inicial, abrimos o menu Clientes."
    acao: { clicar: "nav >> text=Clientes" }
  - fala: "Preenchemos o nome, que aceita qualquer texto."
    acao: { preencher: { "#nome": "Padaria Bom Dia {{rodada}}" } }
```

Vocabulário fechado: `abrir`, `clicar`, `preencher`, `selecionar`, `esperar`, `rolar`, `destacar`,
`pausa`, `tecla`, `passar` (hover). [usuário] Clique que abre aba nova ou popup fica fora: o ensaio
acusa e para, porque geraria um segundo arquivo de vídeo. `{{rodada}}` gera dado único por gravação. Jornada
agrupa passos em `capitulos:`.

### Config do projeto (`docs/demos/config.yml`)

```yaml
alvo:
  url: http://localhost:8080
  hosts_permitidos: [localhost, homolog.exemplo.com]
  login:
    url: /login
    campos: { usuario: "#email", senha: "#senha", entrar: "button[type=submit]" }
    usuario_env: DEMO_USER          # lidos do .env do projeto
    senha_env: DEMO_PASS
antes_de_gravar: "php bin/seed-demo.php"                    # opcional
voz: { motor: edge-tts, nome: pt-BR-AntonioNeural }
publico_padrao: interno
tela: desktop                 # desktop (1920x1080) | mobile (aparelho emulado); o roteiro pode trocar
```

### Tela na proporção correta

O viewport é sempre o tamanho da tela gravada, e o vídeo tem o mesmo aspecto: desktop em 1920x1080
(viewport = `recordVideo.size`); mobile pelo descritor do aparelho do Playwright (`iPhone 15` padrão:
viewport, `isMobile`, toque e escala), com o vídeo em 2x o viewport. Nunca página renderizada menor
que a janela, com faixa vazia ao lado, nem a barra de automação do Chrome. Vale também para a
exploração do Claude com o browser ao montar o roteiro: antes de capturar, o browser é redimensionado
para a tela da demo. [usuário]

### Login

O login acontece **antes** da gravação, num contexto separado e sem vídeo: o `screencast.py` lê só
as duas variáveis do `.env` da raiz do projeto, preenche os `campos` e salva a sessão em
`docs/demos/.auth/<host>.json` (fora do git, com o resto). O contexto que grava já abre logado,
com esse `storageState`. Para 2FA ou SSO, o usuário gera o mesmo arquivo uma vez com
`playwright codegen --save-storage=docs/demos/.auth/<host>.json`. Sessão expirada → refaz pelo
mesmo caminho. O login não aparece no vídeo na v1; se a demo precisar mostrá-lo, é um passo comum do
roteiro, e a fala nunca contém os valores.

### Voz

Interface única `gerar(texto, saida) -> duração`. Motores: [usuário]
- `edge-tts` (padrão; online; ao escolher, a skill avisa que o texto das falas vai para a Microsoft);
- `piper` (offline);
- `chatterbox` (Chatterbox Multilingual, MIT, local na GPU) para clonar a voz do usuário; a cada
  gravação a skill pergunta se usa a voz clonada [doc: referencias/fontes.md · Chatterbox · 2026-12-04];
- `fake` (tom com duração proporcional ao texto), só para teste offline.

O XTTS-v2 foi descartado: licença não comercial, inclusive para o áudio gerado
[doc: referencias/fontes.md · CPML 1.0 · 2026-12-04]. A amostra da voz fica em lugar único,
`~/.config/sw-screencast/voz/`, nunca dentro de uma demo. Só a voz do próprio usuário; a de outra
pessoa exige o consentimento dela.

### Saída no projeto (fora do git)

```
docs/demos/
  config.yml
  index.html                         galeria
  <AAAA-MM-DD>-<slug>/               pasta autocontida: abre por duplo clique e vai zipada ao suporte
    roteiro.yml  demo.mp4  demo.vtt  passos/NN.png  guia.html  guia.pdf
    .tmp/                            intermediários, para remontar sem regravar
```

### Peças da skill

```
sw-screencast/
  SKILL.md
  references/  roteiro.md · voz.md · privacidade.md
  scripts/     screencast.py (CLI: preparar|ensaiar|gravar|montar|documentar|indice)
               voz.py (adaptadores) · gravar.mjs (Playwright) · cursor.js
  assets/      guia.html · index.html · texto-amostra.md
  tests/       app-fixture/ · smoke.sh
```

Dependências em `~/.cache/sw-screencast/` (venv Python; `node_modules` com o pacote `playwright` na
versão que casa com os browsers já em cache). O Chatterbox só é instalado quando o usuário escolhe a
voz clonada. O cursor falso guarda a última posição entre navegações.

### Erros e privacidade

| Falha | Reação |
|---|---|
| Seletor quebrado | ensaio para, mostra print e propõe correção |
| Host fora de `hosts_permitidos` | para e pergunta antes de abrir |
| Sistema fora do ar / login falhou | para; pede refazer a sessão salva ou conferir o `.env` |
| Motor de voz indisponível | menu com outro motor; Chatterbox sem GPU cai para CPU com aviso |
| ffmpeg falha | intermediários ficam em `.tmp/` |

Credencial nunca entra em roteiro, fala, legenda ou log. Campos de `mascarar` saem borrados no
vídeo, nos prints e no PDF.

### Testes

`tests/smoke.sh` sobe o `app-fixture` com `python3 -m http.server`, grava 3 passos com o motor
`fake` e confere com `ffprobe` e no guia. A `sw-skill-test` mede o disparo.

## Restrições verificáveis

| Restrição | Como checar |
|---|---|
| `demo.mp4` tem faixas H.264, AAC e `mov_text`; depois do corte em T0, duração = soma de `max(ação, fala)` ± 0,5 s | `ffprobe` no `smoke.sh` |
| Fala começa no máximo 200 ms antes ou depois do início do seu passo | `smoke.sh`: fixture com flash por passo, comparado aos `adelay` |
| `guia.html` aberto por `file://` mostra a legenda | `smoke.sh` abre no Chromium e confere `textTracks[0].cues.length > 0` |
| Nenhum caminho absoluto dentro da pasta da demo | `grep` no `smoke.sh` |
| Página ocupa a tela inteira: `clientWidth` = largura pedida e vídeo no tamanho esperado (desktop 1920x1080; mobile 2x o viewport) | `gravar.test.mjs` e `smoke.sh` |
| Disparo: "grava uma demo de…" dispara; "grava um teste e2e" e "faz um diagrama do fluxo" não | juiz da `sw-skill-test` |

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| O `recordVideo` do Playwright dá texto legível em 1920x1080, deslocamento mensurável e drift < 200 ms em 3 min | troca para screencast CDP (mais código) | spike: fixture de ~3 min com flash por passo, gravado nos dois; comparar nitidez e o erro no último passo |
| Existe versão do pacote npm `playwright` que casa com os browsers em cache, ou `channel: 'chrome'` serve | download extra de ~150 MB na primeira rodada | spike: `npx playwright@<versão> --version` e gravar com `channel: 'chrome'` |
| Chatterbox pt-BR soa natural com 10 s de amostra e roda na GPU de 6 GB com o Python desta máquina | clonagem adia para a v2 | spike: gerar 3 frases com uma amostra do usuário |
| edge-tts funciona com vozes pt-BR sem chave | padrão vira Piper | spike: gerar uma frase |
| Legenda embutida (blob gerado por JS) aparece em `file://` | guia precisa de servidor local | spike: abrir o guia no Chrome por `file://` |

## Decisões

- **Motor de gravação:** Playwright `recordVideo`; troca para screencast CDP se o spike reprovar
  nitidez ou sincronia. Descartado: slideshow de prints (sem movimento real). [usuário]
- **Clonagem:** Chatterbox. Descartados: XTTS-v2 (licença), ElevenLabs (pago e externo). [usuário]
- **Estado:** `antes_de_gravar` quando o projeto tiver seed; senão `{{rodada}}`. Descartado: ensaio
  sem salvar (não valida o fluxo inteiro). [usuário]
- **Entrega:** pasta autocontida, `docs/demos/` inteiro fora do git. Descartado: vídeo no git. [usuário]
- **Jornada:** um contexto, uma gravação, capítulos por corte. Descartados: contexto novo por
  capítulo (perde sessão e dados) e segunda gravação do completo (estado e tempo dobrados).
  Consequência: regravar um capítulo isolado fica para depois.
- **Login:** fora do vídeo, num contexto separado que salva o `storageState`. Descartado: login como
  passo do roteiro por padrão (põe a credencial no fluxo gravado).

## Exploração & decisões

Modo Direto. O desenho passou por um revisor independente, que levantou o estado entre ensaio e
gravação, a legenda bloqueada em `file://`, o deslocamento do `recordVideo`, a amostra de voz
espalhada pelas demos e a licença do XTTS-v2. Todos viraram decisão acima.

## Revisões do spec

- **2026-12-05** — o dono pediu, com um print de página cortada (viewport menor que a janela), que
  todo teste e gravação use a proporção correta, em tela cheia ou mobile. Entrou a seção "Tela na
  proporção correta", a opção `tela: desktop|mobile` e uma restrição verificável. Afeta as tasks 5,
  8, 9, 11 e 12 do plano.
