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
| `antonio-calmo` | `pt-BR-AntonioNeural`, velocidade `-8%`, tom `-2Hz` |
| `clonada` | Chatterbox com `~/.config/sw-screencast/voz/amostra.wav` (ou `voz.amostra`) |
