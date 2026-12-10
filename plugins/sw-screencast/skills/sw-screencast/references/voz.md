# Voz da narração

| Motor | Onde roda | Quando usar | Atenção |
|---|---|---|---|
| `edge-tts` (padrão) | online | vozes neurais pt-BR (`pt-BR-ThalitaMultilingualNeural`, `pt-BR-FranciscaNeural`, `pt-BR-AntonioNeural`); aceita `velocidade` (`-8%`) e `tom` (`-2Hz`) | o texto das falas vai para a Microsoft: avise o usuário ao escolher; não é API oficial e pode parar |
| `piper` | offline | sistema sensível ou sem internet | não vem no `preparar`: veja "Instalar o Piper"; voz mais robótica |
| `chatterbox` | local, GPU (CPU com aviso de lentidão) | narrar com a voz do próprio usuário | licença MIT; toda saída leva marca d'água inaudível (PerTh); instala com `screencast.py preparar --voz-clonada` |
| `fake` | local | só teste (`smoke.sh`) | tom com duração proporcional ao texto |

## Instalar o Piper

1. `~/.cache/sw-screencast/venv/bin/pip install piper-tts` (o adaptador procura o executável em
   `~/.cache/sw-screencast/venv/bin/piper` e, se não achar, no `PATH`).
2. Baixe uma voz pt-BR do Piper (ex.: `pt_BR-faber-medium`, em `huggingface.co/rhasspy/piper-voices`):
   o `.onnx` e o `.onnx.json` de mesmo nome, juntos, em `~/.config/sw-screencast/voz/`. Nunca dentro
   de `docs/demos/`.
3. No `config.yml`: `voz: { motor: piper, modelo: ~/.config/sw-screencast/voz/pt_BR-faber-medium.onnx }`
   (aceita `~`; caminho relativo vale a partir da pasta onde o comando roda).

## Gravar a amostra da sua voz

1. Sala silenciosa, microfone a um palmo da boca.
2. Leia o texto de `assets/texto-amostra.md` (10 a 30 s), no ritmo de uma explicação para um colega.
3. Salve como WAV em `~/.config/sw-screencast/voz/amostra.wav` (ou aponte outro caminho em `voz.amostra` no `config.yml`). Nunca dentro de `docs/demos/`.

## Consentimento

Só a voz do próprio usuário. A voz de outra pessoa só com o consentimento dela, por escrito.

## Descartado

XTTS-v2: licença Coqui Public Model License, só uso não comercial, inclusive do áudio gerado.

## Escolher na hora

`gravar --voz <preset>` passa por cima do `config.yml` só naquela gravação:

| Preset | Voz |
|---|---|
| `thalita` | `pt-BR-ThalitaMultilingualNeural`, a mais natural do edge-tts |
| `francisca` | `pt-BR-FranciscaNeural`, velocidade `-5%` |
| `antonio` | `pt-BR-AntonioNeural`, velocidade `-8%`, tom `-2Hz` (`antonio-calmo` continua valendo) |
| `clonada` | Chatterbox com `~/.config/sw-screencast/voz/amostra.wav` (ou `voz.amostra`), ajuste `cfg: 0.25`, `emocao: 0.35`, `ritmo: 1.15` |

`--ritmo lento|normal|agil` passa por cima da velocidade e do tom do preset (ou do `config.yml`):

| Voz | Lento | Normal | Ágil |
|---|---|---|---|
| Francisca | `-5%` | `+0%` | `+8%`, tom `+2Hz` |
| Antonio | `-8%`, tom `-2Hz` | `+0%` | `+6%`, tom `+1Hz` |
| Thalita e outras edge-tts | `-6%` | `+0%` | `+7%`, tom `+1Hz` |
| Clonada | velocidade 1,03× | 1,15× | 1,25× |

Sem `--ritmo`, vale o ritmo do estilo de fala (Conversa → normal, Tutorial → lento, Apresentação e
Direto → ágil).

**Estilo e prioridade.** O estilo de fala traz ritmo, pausa depois do ponto, junção de frases e (na
clonada) emoção. Ordem de quem vence: `--ritmo` > o que está escrito em `voz:` no config.yml >
estilo > preset da voz. Cada chave escrita vale sozinha: um `tom` no config não impede a velocidade
do estilo. Com `--voz <preset>`, só a `amostra` do config é aproveitada, e o estilo vence o preset.
A exceção é `--voz clonada` (ou `--voz-clonada`) com o config já em `motor: chatterbox`: o `cfg`, a
`emocao` e o `ritmo` escritos ali continuam valendo.

| Estilo | Ritmo | Pausa no ponto | Junta frases até | Emoção (clonada) |
|---|---|---|---|---|
| Conversa | normal | 0,20 s | 130 caracteres | 0,45 |
| Tutorial | lento | 0,50 s | não junta | 0,35 |
| Apresentação | ágil | 0,30 s | 90 caracteres | 0,55 |
| Direto | ágil | 0,25 s | não junta | 0,30 |

## Blocos de frases

Toda fala é gerada em blocos: frases seguidas viram um bloco só enquanto couberem no limite do estilo
(sem junção, cada frase é um bloco). O silêncio que o motor deixa no começo de cada bloco é cortado
e, no fim, sobram 80 ms do próprio áudio como respiro. Os blocos são juntados com a pausa da
pontuação da última frase (ponto: a do estilo; exclamação e pergunta: 0,1 s a mais; reticências:
0,15 s), e o volume é igualado (`loudnorm`, -16 LUFS), para todas as falas soarem da mesma sessão. O
motor `fake` (testes) não passa por isso. A versão 0.5.0 mudou o jeito de gerar (cache `frases-v3`):
a primeira gravação depois dela gera todas as falas de novo, o que demora na voz clonada.

As falas ficam em cache em `.vozes/`, pela voz (motor, nome, velocidade, tom, modelo do Piper, pausa e
junção do estilo) e pelo texto; na voz clonada, regravar a amostra (outro tamanho ou data) gera as falas de novo.

## Ajuste da voz clonada

O Chatterbox multilíngue puxa o português para o sotaque europeu. Com `cfg` e `emocao` baixos ele
segue mais a sua amostra, e o sotaque fica o seu. `ritmo` acelera a fala depois de gerada, sem
mudar o tom. Para mudar, no `config.yml`: `voz: { motor: chatterbox, cfg: 0.3, emocao: 0.4, ritmo: 1.15 }`.
Mudar qualquer um gera as falas de novo. Um `ritmo` ou `emocao` escrito no `config.yml` vale por cima
do estilo de fala.

## Português do Brasil

`scripts/pronuncia.py` reescreve a fala só para a voz: siglas soletradas (CNPJ → cê ene pê jota; PIX
e CEP ficam como palavra), `R$ 12,50` → doze reais e cinquenta centavos (`R$ 2,5` → dois reais e
cinquenta centavos; `R$ 1.500.000,00` → um milhão e quinhentos mil reais), `15%` → quinze por cento,
`e/ou` → e ou, `Status/Situação` → Status ou Situação (rota `/clientes` e data `05/12` ficam),
`Capítulo II` → Capítulo dois (também Parte e Fase, até XX), `@` → arroba e termos como dashboard,
upload, download, login (lóguin) e e-mail (i-mêil) na pronúncia brasileira. O glossário do projeto
(`docs/demos/pronuncia.yml`, uma linha `TERMO: como se fala`) vence tudo; depois vem a lista
genérica `SIGLAS` (PDF, API, ID, UF…) e, por fim, a regra de sílaba: uma palavra em caixa alta só é
lida como palavra quando dá para dividi-la em sílabas do português (OK, WEB, APP, NOVO); senão, é
soletrada. Plural minúsculo segue a base (PDFs → pê dê efes). `screencast.py termos` lista o que
ainda não está no glossário, e o storyboard mostra cada troca na faixa "Pronúncia". A legenda e o
guia usam o texto original. A voz padrão é `pt-BR-FranciscaNeural`; a Thalita é multilíngue e pode
ler palavra estrangeira com sotaque.