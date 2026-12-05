# Plano de implementação — sw-screencast

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** criar a skill `sw-screencast`, que transforma um pedido em linguagem natural num vídeo
narrado (MP4 com legenda), num guia HTML e num guia PDF, a partir de um `roteiro.yml` regravável.

**Arquitetura:** um maestro Python (`screencast.py`) orquestra quatro módulos com fronteira clara:
`roteiro.py` (carrega e valida o roteiro), `voz.py` (gera as falas, um adaptador por motor),
`gravar.mjs` (Playwright: executa, grava, tira prints e marca tempos) e `montar.py`/`documentar.py`
(ffmpeg e guias). As dependências vivem em `~/.cache/sw-screencast/`, nunca no projeto do usuário.

**Stack:** Python 3.13 (pyyaml, pytest, edge-tts; Chatterbox opcional), Node 24 com
`playwright@1.65.2`, ffmpeg 7.1 do sistema, Google Chrome instalado.

**Convenções deste plano:**
- `SK=~/.claude/skills/sw-screencast` (onde a skill nasce; o repo só recebe no `make sync`).
- `VENV=~/.cache/sw-screencast/venv` e `NODE_DIR=~/.cache/sw-screencast/node`.
- Testes Python: `$VENV/bin/python -m pytest $SK/tests -q`. Testes Node: `node --test $SK/tests/*.test.mjs`.
- **O Playwright é carregado por caminho absoluto**, nunca por `NODE_PATH` (o Node ignora `NODE_PATH`
  em `import` ESM). Todos os `.mjs` da skill importam `./pw.mjs` (Task 5), que exporta `chromium` e
  `CHANNEL`, a única constante do browser escolhido no spike.
- Nenhum caminho do home vai para o repo: no código, use `Path.home()` / `os.homedir()`.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| `demo.mp4` com faixas H.264, AAC e `mov_text`; duração depois do corte = soma de `max(ação, fala)` ± 0,5 s | Task 11, step 3 (`smoke.sh`, checagens 1 e 2) |
| Fala começa a no máximo 200 ms do início do seu passo | Task 1 (spike, 3 min) e Task 11, step 3 (checagem 3, modo `teste-flash`) |
| `guia.html` aberto por `file://` mostra a legenda | Task 1 (spike) e Task 11, step 3 (checagem 4) |
| Nenhum caminho absoluto dentro da pasta da demo | Task 11, step 3 (checagem 5) |
| Página ocupa a tela inteira (desktop e mobile), sem faixa vazia | Task 5, step 3 (testes de tela) e Task 11, step 3 (checagem 7) |
| Disparo certo nas frases do spec | Task 13, step 2 (`sw-skill-test`) |

**Ordem pelo risco:** as tasks 1 e 2 são spikes. A 1 decide o motor de gravação e a sincronia,
e se cair, as tasks 5 e 7 mudam. A 2 decide quais motores de voz entram na v1.

---

### Task 1: Spike — gravação, sincronia e legenda em `file://`

**Arquivos:**
- Criar: `$SPIKE/rec.mjs`, `$SPIKE/pagina.html`, `$SPIKE/legenda.html`, `$SPIKE/checa.mjs` (descartáveis, `$SPIKE=$(mktemp -d)`)

**Depende de:** nada

**Produto:** uma resposta, registrada em "Ajustes durante a execução":
(a) motor escolhido (`recordVideo` ou CDP); (b) `channel: 'chrome'` ou browser do cache;
(c) erro de sincronia no último passo de 3 min; (d) se a legenda por blob aparece em `file://`.
**Deu certo se:** o texto de 14 px fica legível em 1920x1080, o erro no último passo é < 200 ms e a
legenda por blob tem cues em `file://`. **Se não:** nitidez ou sincronia reprovadas → as tasks 5 e 7
trocam `recordVideo` por `Page.startScreencast` (frames com timestamp, ffmpeg monta a 30 fps);
legenda reprovada → o guia passa a ser aberto por `python3 -m http.server` e o spec é revisado.
O código deste spike não vira produção.

- [x] **Step 1: preparar o ambiente Node do spike**

```bash
export SPIKE=$(mktemp -d) NODE_DIR=~/.cache/sw-screencast/node
mkdir -p $NODE_DIR && cd $NODE_DIR && npm init -y >/dev/null && npm install playwright@1.65.2
cd $SPIKE
```

- [x] **Step 2: página de teste com texto pequeno**

```html
<!-- $SPIKE/pagina.html -->
<!doctype html><meta charset="utf-8"><title>spike</title>
<body style="font:14px sans-serif;margin:40px">
<p id="t">Cliente Padaria Bom Dia — CNPJ 12.345.678/0001-90 — texto de 14 px para nitidez.</p>
<button id="b" onclick="this.textContent='clicado '+Date.now()">Clique</button>
</body>
```

- [x] **Step 3: gravar 3 min com flash preto no início de cada um dos 60 passos (3 s cada)**

```js
// $SPIKE/rec.mjs  — uso: node rec.mjs <chrome|cache>
import { createRequire } from 'node:module';
import { homedir } from 'node:os';
const { chromium } = createRequire(homedir() + '/.cache/sw-screencast/node/')('playwright');
const usarChrome = process.argv[2] === 'chrome';
const dirVideo = 'video-' + process.argv[2];
const browser = await chromium.launch(usarChrome ? { channel: 'chrome' } : {});
const ctx = await browser.newContext({ viewport: { width: 1920, height: 1080 },
  recordVideo: { dir: dirVideo, size: { width: 1920, height: 1080 } } });
const t0ctx = Date.now();
const page = await ctx.newPage();
await page.goto('file://' + process.cwd() + '/pagina.html');
const flash = async (ms) => {
  const t = Date.now() - t0ctx;
  await page.evaluate((d) => { const o = document.createElement('div');
    o.style.cssText = 'position:fixed;inset:0;background:#000;z-index:2147483647';
    document.body.append(o); setTimeout(() => o.remove(), d); }, ms);
  return t;
};
const marcas = [];
for (let i = 0; i < 60; i++) {
  marcas.push(await flash(300));
  await page.click('#b');
  await page.waitForTimeout(3000 - 20);
}
await ctx.close(); await browser.close();
const fs = await import('node:fs');
fs.writeFileSync(`marcas-${process.argv[2]}.json`, JSON.stringify(marcas));
```

Rode: `cd $SPIKE && node rec.mjs chrome && ls video-chrome/`
Esperado: um `.webm` em `video-chrome/` e `marcas-chrome.json` com 60 números.

- [x] **Step 4: medir o erro de sincronia**

```bash
cd $SPIKE && MODO=chrome && V=$(ls video-$MODO/*.webm | head -1)
ffmpeg -hide_banner -i "$V" -vf "blackdetect=d=0.2:pix_th=0.05" -an -f null - 2>&1 \
  | grep -o 'black_start:[0-9.]*' | cut -d: -f2 > pretos.txt
MODO=$MODO python3 - <<'EOF'
import json
import os
m=[x/1000 for x in json.load(open(f"marcas-{os.environ.get('MODO','chrome')}.json"))]
p=[float(x) for x in open('pretos.txt')]
off=p[0]-m[0]
erros=[abs((pi-off)-mi) for pi,mi in zip(p,m)]
print('flashes', len(p), 'offset', round(off,3), 'erro_max', round(max(erros),3), 'erro_ultimo', round(erros[-1],3))
EOF
```

Esperado: `flashes 60`, `erro_ultimo` < 0.2. Registre os números.

- [x] **Step 5: conferir nitidez**

```bash
cd $SPIKE && ffmpeg -hide_banner -y -ss 5 -i "$(ls video-chrome/*.webm | head -1)" -frames:v 1 quadro.png
```

Abra `quadro.png` com a ferramenta Read e confira se o CNPJ de 14 px é legível. Repita os steps 3-5
com `node rec.mjs cache` e `MODO=cache` (o vídeo vai para `video-cache/`). Se nenhum dos dois for legível, repita com o screencast CDP
(`const cdp = await ctx.newCDPSession(page); await cdp.send('Page.startScreencast', {format:'jpeg', quality:90, maxWidth:1920, maxHeight:1080})`)
e registre a comparação.

- [x] **Step 6: legenda por blob em `file://`**

```html
<!-- $SPIKE/legenda.html -->
<!doctype html><meta charset="utf-8">
<video id="v" controls width="640"><source src="video/x.webm"></video>
<script>
const vtt = "WEBVTT\n\n00:00:00.000 --> 00:00:02.000\nOlá, legenda.\n";
const tr = document.createElement('track');
tr.kind = 'subtitles'; tr.srclang = 'pt-BR'; tr.label = 'Português'; tr.default = true;
tr.src = URL.createObjectURL(new Blob([vtt], { type: 'text/vtt' }));
document.getElementById('v').append(tr);
</script>
```

```bash
cd $SPIKE && mkdir -p video && cp "$(ls video-chrome/*.webm | head -1)" video/x.webm && cat > checa.mjs <<'EOF'
import { createRequire } from 'node:module';
import { homedir } from 'node:os';
const { chromium } = createRequire(homedir() + '/.cache/sw-screencast/node/')('playwright');
const b = await chromium.launch({ channel: 'chrome' }); const p = await b.newPage();
await p.goto('file://' + process.cwd() + '/legenda.html');
await p.waitForTimeout(1500);
console.log('cues', await p.evaluate(() => { const t = document.getElementById('v').textTracks[0];
  t.mode = 'showing'; return t.cues ? t.cues.length : 0; }));
await b.close();
EOF
node checa.mjs
```

Esperado: `cues 1`. Registre o resultado e as respostas (a)-(d) em "Ajustes durante a execução".

---

### Task 2: Spike — motores de voz

**Arquivos:**
- Criar: `$SPIKE2/edge.mp3`, `$SPIKE2/cb0.wav`, `$SPIKE2/cb1.wav`, `$SPIKE2/cb2.wav` (descartáveis, `$SPIKE2=$(mktemp -d)`)

**Depende de:** nada

**Produto:** quais motores funcionam nesta máquina. **Deu certo se:** o edge-tts gera pt-BR sem chave,
e o Chatterbox gera 3 frases pt-BR com a voz da amostra na GPU, numa qualidade que o usuário aprova.
**Se não:** edge-tts falha → o padrão do `config.yml` vira `piper`; Chatterbox falha (instalação no
Python 3.13 ou VRAM) → o adaptador `chatterbox` sai da v1 e a clonagem vai para a v2, registrada no spec.

- [x] **Step 1: criar o venv da skill com edge-tts**

```bash
python3 -m venv ~/.cache/sw-screencast/venv
~/.cache/sw-screencast/venv/bin/pip install -q pyyaml pytest edge-tts
export SPIKE2=$(mktemp -d)
```

- [x] **Step 2: edge-tts em pt-BR**

```bash
cd $SPIKE2 && ~/.cache/sw-screencast/venv/bin/edge-tts --voice pt-BR-AntonioNeural \
  --text "Na tela inicial, abrimos o menu Clientes." --write-media edge.mp3 && \
  ffprobe -v error -show_entries format=duration -of csv=p=0 edge.mp3
```

Esperado: uma duração entre 2 e 4 segundos.

- [x] **Step 3: pedir a amostra ao usuário**

Mostre ao usuário o texto de amostra (o mesmo que vai para `assets/texto-amostra.md` na Task 10) e
peça, via `AskUserQuestion`, o caminho de um `.wav` de 10 a 30 s gravado por ele, ou "pular a
clonagem". Guarde em `~/.config/sw-screencast/voz/amostra.wav`.

- [x] **Step 4: Chatterbox na GPU**

```bash
~/.cache/sw-screencast/venv/bin/pip install -q chatterbox-tts
cd $SPIKE2 && ~/.cache/sw-screencast/venv/bin/python - <<'EOF'
from pathlib import Path
import torchaudio
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
amostra = Path.home() / '.config/sw-screencast/voz/amostra.wav'
tts = ChatterboxMultilingualTTS.from_pretrained(device='cuda')
for i, f in enumerate(['Na tela inicial, abrimos o menu Clientes.',
                       'Preenchemos o nome e o CNPJ, que é validado na hora.',
                       'Pronto: o cliente aparece na lista.']):
    wav = tts.generate(f, language_id='pt', audio_prompt_path=str(amostra))
    torchaudio.save(f'cb{i}.wav', wav, tts.sr)
print('ok')
EOF
```

Esperado: `ok` e três `cb*.wav`. Entregue os arquivos ao usuário para ouvir e pergunte via
`AskUserQuestion` se a qualidade serve. Registre a resposta, a versão instalada
(`pip show chatterbox-tts`) e a VRAM usada (`nvidia-smi` durante a geração).

---

### Task 3: Roteiro — carregar, validar e expandir

**Arquivos:**
- Criar: `$SK/scripts/roteiro.py`
- Teste: `$SK/tests/test_roteiro.py`

**Depende de:** Task 2 (o venv existe)

**Contrato que esta task publica:**
`carregar(caminho: Path) -> Roteiro`, `expandir(r: Roteiro, rodada: str) -> Roteiro`,
`ACOES: frozenset[str]`, `RoteiroInvalido(Exception)`. `Roteiro(titulo, publico, mascarar: list[str],
capitulos: list[Capitulo])`, `Capitulo(titulo, passos: list[Passo])`,
`Passo(id: str, fala: str, acao: dict)`; ids `"01"`, `"02"`… contínuos entre capítulos.

- [x] **Step 1: escrever os testes que falham**

```python
# $SK/tests/test_roteiro.py
import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from roteiro import carregar, expandir, RoteiroInvalido


def escrever(tmp_path, texto):
    p = tmp_path / 'roteiro.yml'
    p.write_text(texto, encoding='utf-8')
    return p


def test_roteiro_sem_capitulos_vira_um_capitulo_com_ids_sequenciais(tmp_path):
    p = escrever(tmp_path, """
titulo: Cadastro
passos:
  - fala: "Abrimos o menu."
    acao: { clicar: "nav >> text=Clientes" }
  - fala: "Digitamos o nome."
    acao: { preencher: { "#nome": "Padaria {{rodada}}" } }
""")
    r = carregar(p)
    assert r.publico == 'interno'
    assert [c.titulo for c in r.capitulos] == ['Cadastro']
    assert [x.id for x in r.capitulos[0].passos] == ['01', '02']


def test_jornada_numera_passos_continuamente_entre_capitulos(tmp_path):
    p = escrever(tmp_path, """
titulo: Jornada
capitulos:
  - titulo: Cadastro
    passos: [ { fala: "a", acao: { abrir: "/clientes" } } ]
  - titulo: Pedido
    passos: [ { fala: "b", acao: { abrir: "/pedidos" } }, { fala: "c", acao: { tecla: "Enter" } } ]
""")
    r = carregar(p)
    assert [x.id for c in r.capitulos for x in c.passos] == ['01', '02', '03']


def test_acao_fora_do_vocabulario_e_recusada_com_o_numero_do_passo(tmp_path):
    p = escrever(tmp_path, """
titulo: X
passos: [ { fala: "a", acao: { executar_js: "alert(1)" } } ]
""")
    with pytest.raises(RoteiroInvalido, match=r"passo 01.*executar_js"):
        carregar(p)


def test_passo_sem_fala_e_recusado(tmp_path):
    p = escrever(tmp_path, "titulo: X\npassos: [ { acao: { pausa: 1 } } ]\n")
    with pytest.raises(RoteiroInvalido, match=r"passo 01.*fala"):
        carregar(p)


def test_expandir_troca_rodada_em_todas_as_strings_da_acao(tmp_path):
    p = escrever(tmp_path, """
titulo: X
passos: [ { fala: "Nome {{rodada}}", acao: { preencher: { "#nome": "Padaria {{rodada}}" } } } ]
""")
    r = expandir(carregar(p), '7f3a')
    passo = r.capitulos[0].passos[0]
    assert passo.acao == {'preencher': {'#nome': 'Padaria 7f3a'}}
    assert passo.fala == 'Nome {{rodada}}'
```

A fala não é expandida de propósito: o número da rodada não deve ser narrado.

- [x] **Step 2: rodar e confirmar que falha**

Rode: `~/.cache/sw-screencast/venv/bin/python -m pytest $SK/tests/test_roteiro.py -q`
Esperado: FALHA com `ModuleNotFoundError: No module named 'roteiro'`

- [x] **Step 3: implementar**

```python
# $SK/scripts/roteiro.py
"""Carrega, valida e expande o roteiro.yml de uma demo."""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from pathlib import Path

import yaml

ACOES = frozenset({'abrir', 'clicar', 'preencher', 'selecionar', 'esperar',
                   'rolar', 'destacar', 'pausa', 'tecla', 'passar'})


class RoteiroInvalido(Exception):
    pass


@dataclass
class Passo:
    id: str
    fala: str
    acao: dict


@dataclass
class Capitulo:
    titulo: str
    passos: list[Passo]


@dataclass
class Roteiro:
    titulo: str
    publico: str
    mascarar: list[str]
    capitulos: list[Capitulo] = field(default_factory=list)


def _passo(bruto: dict, numero: int) -> Passo:
    pid = f'{numero:02d}'
    if not isinstance(bruto, dict) or not str(bruto.get('fala', '')).strip():
        raise RoteiroInvalido(f'passo {pid}: falta a fala')
    acao = bruto.get('acao')
    if not isinstance(acao, dict) or len(acao) != 1:
        raise RoteiroInvalido(f'passo {pid}: a acao precisa ter exatamente um verbo')
    verbo = next(iter(acao))
    if verbo not in ACOES:
        raise RoteiroInvalido(f'passo {pid}: acao {verbo} fora do vocabulario ({", ".join(sorted(ACOES))})')
    return Passo(pid, str(bruto['fala']).strip(), acao)


def carregar(caminho: Path) -> Roteiro:
    dados = yaml.safe_load(Path(caminho).read_text(encoding='utf-8')) or {}
    titulo = str(dados.get('titulo', '')).strip()
    if not titulo:
        raise RoteiroInvalido('falta o titulo')
    brutos = dados.get('capitulos') or [{'titulo': titulo, 'passos': dados.get('passos') or []}]
    capitulos, n = [], 0
    for cap in brutos:
        passos = []
        for p in cap.get('passos') or []:
            n += 1
            passos.append(_passo(p, n))
        capitulos.append(Capitulo(str(cap.get('titulo', titulo)), passos))
    if n == 0:
        raise RoteiroInvalido('o roteiro nao tem passos')
    return Roteiro(titulo, str(dados.get('publico', 'interno')), list(dados.get('mascarar') or []), capitulos)


def _troca(valor, rodada: str):
    if isinstance(valor, str):
        return valor.replace('{{rodada}}', rodada)
    if isinstance(valor, dict):
        return {k: _troca(v, rodada) for k, v in valor.items()}
    if isinstance(valor, list):
        return [_troca(v, rodada) for v in valor]
    return valor


def expandir(r: Roteiro, rodada: str) -> Roteiro:
    novo = copy.deepcopy(r)
    for cap in novo.capitulos:
        for p in cap.passos:
            p.acao = _troca(p.acao, rodada)
    return novo
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `~/.cache/sw-screencast/venv/bin/python -m pytest $SK/tests/test_roteiro.py -q`
Esperado: `5 passed`

---

### Task 4: Voz — interface única e adaptadores

**Arquivos:**
- Criar: `$SK/scripts/voz.py`
- Teste: `$SK/tests/test_voz.py`

**Depende de:** Task 2 (resultado define se `chatterbox` entra)

**Contrato que esta task publica:** `gerar(motor: str, texto: str, saida: Path, opcoes: dict) -> float`
(sempre grava WAV mono 24 kHz em `saida` e devolve a duração em segundos); `duracao(arquivo: Path) -> float`;
`MOTORES: tuple[str, ...]`; `VozIndisponivel(Exception)`.

- [x] **Step 1: escrever os testes que falham**

```python
# $SK/tests/test_voz.py
import subprocess, sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from voz import gerar, duracao, VozIndisponivel


def test_motor_fake_gera_wav_com_duracao_proporcional_ao_texto(tmp_path):
    curto = gerar('fake', 'Abrimos o menu.', tmp_path / 'a.wav', {})
    longo = gerar('fake', 'Abrimos o menu e preenchemos o nome, o CNPJ e o e-mail do cliente.', tmp_path / 'b.wav', {})
    assert abs(duracao(tmp_path / 'a.wav') - curto) < 0.05
    assert longo > curto * 2
    canais = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries',
                             'stream=channels,sample_rate', '-of', 'csv=p=0', str(tmp_path / 'a.wav')],
                            capture_output=True, text=True).stdout.strip()
    assert canais == '24000,1'


def test_motor_fake_tem_duracao_minima_de_um_segundo(tmp_path):
    assert gerar('fake', 'Ok.', tmp_path / 'c.wav', {}) >= 1.0


def test_motor_desconhecido_avisa_quais_existem(tmp_path):
    with pytest.raises(VozIndisponivel, match='fake'):
        gerar('robo', 'x', tmp_path / 'd.wav', {})
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `~/.cache/sw-screencast/venv/bin/python -m pytest $SK/tests/test_voz.py -q`
Esperado: FALHA com `ModuleNotFoundError: No module named 'voz'`

- [x] **Step 3: implementar**

```python
# $SK/scripts/voz.py
"""Gera a fala de um passo. Um adaptador por motor, mesma interface."""
from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

MOTORES = ('edge-tts', 'piper', 'chatterbox', 'fake')
_TAXA = '24000'


class VozIndisponivel(Exception):
    pass


def duracao(arquivo: Path) -> float:
    saida = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                            '-of', 'csv=p=0', str(arquivo)], capture_output=True, text=True, check=True)
    return float(saida.stdout.strip())


def _para_wav(origem: Path, saida: Path) -> None:
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(origem), '-ac', '1', '-ar', _TAXA, str(saida)],
                   check=True)


def _fake(texto: str, saida: Path, opcoes: dict) -> None:
    segundos = max(1.0, round(len(texto) * 0.06, 2))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i',
                    f'sine=frequency=440:duration={segundos}', '-ac', '1', '-ar', _TAXA, str(saida)], check=True)


def _executavel(nome: str) -> str:
    venv_bin = Path.home() / '.cache/sw-screencast/venv/bin' / nome
    caminho = str(venv_bin) if venv_bin.exists() else shutil.which(nome)
    if not caminho:
        raise VozIndisponivel(f'{nome} nao esta instalado; rode: screencast.py preparar')
    return caminho


def _edge(texto: str, saida: Path, opcoes: dict) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        mp3 = Path(tmp) / 'f.mp3'
        r = subprocess.run([_executavel('edge-tts'), '--voice', opcoes.get('nome', 'pt-BR-AntonioNeural'),
                            '--text', texto, '--write-media', str(mp3)], capture_output=True, text=True)
        if r.returncode != 0:
            raise VozIndisponivel(f'edge-tts falhou (sem internet?): {r.stderr.strip()[-200:]}')
        _para_wav(mp3, saida)


def _piper(texto: str, saida: Path, opcoes: dict) -> None:
    modelo = opcoes.get('modelo')
    if not modelo:
        raise VozIndisponivel('piper precisa de voz.modelo (.onnx) no config.yml')
    with tempfile.TemporaryDirectory() as tmp:
        bruto = Path(tmp) / 'f.wav'
        subprocess.run([_executavel('piper'), '--model', modelo, '--output_file', str(bruto)],
                       input=texto, text=True, check=True, capture_output=True)
        _para_wav(bruto, saida)


_CHATTERBOX = None


def _chatterbox(texto: str, saida: Path, opcoes: dict) -> None:
    global _CHATTERBOX
    import os
    os.environ.setdefault('HF_HOME', str(Path.home() / '.cache/sw-screencast/hf'))   # cache do HF do sistema pode ser do root
    try:
        import torch
        import torchaudio
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    except ImportError as e:
        raise VozIndisponivel('chatterbox nao instalado; rode: screencast.py preparar --voz-clonada') from e
    amostra = Path(opcoes.get('amostra') or Path.home() / '.config/sw-screencast/voz/amostra.wav').expanduser()
    if not amostra.exists():
        raise VozIndisponivel(f'amostra da voz nao encontrada em {amostra}')
    if _CHATTERBOX is None:
        _CHATTERBOX = ChatterboxMultilingualTTS.from_pretrained(device='cuda' if torch.cuda.is_available() else 'cpu')
    wav = _CHATTERBOX.generate(texto, language_id='pt', audio_prompt_path=str(amostra))
    with tempfile.TemporaryDirectory() as tmp:
        bruto = Path(tmp) / 'f.wav'
        torchaudio.save(str(bruto), wav, _CHATTERBOX.sr)
        _para_wav(bruto, saida)


_ADAPTADORES = {'fake': _fake, 'edge-tts': _edge, 'piper': _piper, 'chatterbox': _chatterbox}


def gerar(motor: str, texto: str, saida: Path, opcoes: dict) -> float:
    if motor not in _ADAPTADORES:
        raise VozIndisponivel(f'motor {motor} desconhecido; use um de: {", ".join(MOTORES)}')
    saida = Path(saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    _ADAPTADORES[motor](texto, saida, opcoes)
    return duracao(saida)
```

Se o spike da Task 2 reprovou o Chatterbox, remova `_chatterbox` e `'chatterbox'` de `MOTORES` e
registre em "Ajustes durante a execução".

- [x] **Step 4: rodar e confirmar que passa**

Rode: `~/.cache/sw-screencast/venv/bin/python -m pytest $SK/tests/test_voz.py -q`
Esperado: `3 passed`

---

### Task 5: App fixture e gravador (`gravar.mjs` + `cursor.js`)

**Arquivos:**
- Criar: `$SK/tests/app-fixture/index.html`, `$SK/tests/app-fixture/login.html`
- Criar: `$SK/scripts/pw.mjs`, `$SK/scripts/gravar.mjs`, `$SK/scripts/cursor.js`
- Teste: `$SK/tests/gravar.test.mjs`

**Depende de:** Task 1 (motor e `channel` decididos)

**Contrato que esta task publica:** `pw.mjs` exporta `{ chromium, CHANNEL, lancar() }`;
`node gravar.mjs <plano.json>`, onde `plano.json` é
`{url, modo: "ensaio"|"gravar"|"teste-flash", saida, storage_state|null, mascarar: [str],
tela: "desktop"|"mobile", passos: [{id, capitulo, acao, duracao_fala}]}`. Também grava
`saida/tela.json = {largura, altura, client_width, video_largura, video_altura}`. Saída em `saida/`: `video.webm` (modos de gravação),
`passos/<id>.png`, `tempos.json = {t0_ms, flash_ms: 400, passos: [{id, capitulo, inicio_ms, fim_ms}]}`
(ms desde a criação do contexto). Seletor quebrado: código de saída 2 e `erro.json =
{passo, mensagem, print}`. Nova aba/popup: código 2 com mensagem "abriu nova aba". Falha antes do
primeiro passo (sistema fora do ar): código 2 com `passo: "abertura"`.

- [x] **Step 1: criar o app fixture**

```html
<!-- $SK/tests/app-fixture/index.html -->
<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Fixture</title>
<style>body{font:16px sans-serif;margin:40px} nav a{margin-right:16px} .cpf{background:#ffe}</style>
<nav><a href="#" id="menu-clientes">Clientes</a><a href="#" id="menu-rel" onmouseover="document.getElementById('sub').hidden=false">Relatórios</a></nav>
<div id="sub" hidden><a href="#">Vendas</a></div>
<form id="f" hidden onsubmit="event.preventDefault();document.getElementById('lista').insertAdjacentHTML('beforeend','<li>'+document.getElementById('nome').value+'</li>')">
  <label>Nome <input id="nome"></label>
  <label>CPF <input id="cpf" class="cpf" value="123.456.789-00"></label>
  <select id="tipo"><option>PF</option><option>PJ</option></select>
  <button id="salvar">Salvar</button>
</form>
<ul id="lista"></ul>
<script>document.getElementById('menu-clientes').onclick=e=>{e.preventDefault();document.getElementById('f').hidden=false}</script>
</html>
```

```html
<!-- $SK/tests/app-fixture/login.html -->
<!doctype html><meta charset="utf-8"><title>Login</title>
<form onsubmit="event.preventDefault();sessionStorage.setItem('logado','1');localStorage.setItem('logado','1');location.href='index.html'">
  <input id="email"><input id="senha" type="password"><button type="submit">Entrar</button>
</form>
```

- [x] **Step 2: criar o carregador do Playwright**

```js
// $SK/scripts/pw.mjs — carrega o Playwright por caminho absoluto e fixa o browser do spike
import { createRequire } from 'node:module';
import { homedir } from 'node:os';
import { join } from 'node:path';
export const { chromium } = createRequire(join(homedir(), '.cache/sw-screencast/node/'))('playwright');
export const CHANNEL = 'chrome';   // troque para null se a Task 1 escolheu o browser do cache
export const lancar = () => chromium.launch({ ...(CHANNEL ? { channel: CHANNEL } : {}),
  ignoreDefaultArgs: ['--enable-automation'] });   // sem a barra de automação do Chrome
export const { devices } = createRequire(join(homedir(), '.cache/sw-screencast/node/'))('playwright');

// Tela na proporção correta: viewport = tela gravada; vídeo no mesmo aspecto.
export function opcoesTela(tela = 'desktop') {
  if (tela === 'mobile') {
    const d = devices['iPhone 15'];
    return { ...d, video: { width: d.viewport.width * 2, height: d.viewport.height * 2 } };
  }
  const viewport = { width: 1920, height: 1080 };
  return { viewport, deviceScaleFactor: 1, video: viewport };
}
```

- [x] **Step 3: escrever o teste que falha**

```js
// $SK/tests/gravar.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync } from 'node:child_process';
import { mkdtempSync, writeFileSync, readFileSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const aqui = dirname(fileURLToPath(import.meta.url));
const gravar = join(aqui, '..', 'scripts', 'gravar.mjs');
const url = 'file://' + join(aqui, 'app-fixture', 'index.html');

function rodar(plano) {
  const dir = mkdtempSync(join(tmpdir(), 'sc-'));
  const p = { saida: dir, storage_state: null, mascarar: ['.cpf'], tela: 'desktop', url, ...plano };
  writeFileSync(join(dir, 'plano.json'), JSON.stringify(p));
  const r = spawnSync('node', [gravar, join(dir, 'plano.json')], { env: process.env, encoding: 'utf8' });
  return { dir, r };
}

const passos = [
  { id: '01', capitulo: 0, acao: { clicar: '#menu-clientes' }, duracao_fala: 1.0 },
  { id: '02', capitulo: 0, acao: { preencher: { '#nome': 'Padaria 7f3a' } }, duracao_fala: 1.5 },
  { id: '03', capitulo: 0, acao: { clicar: '#salvar' }, duracao_fala: 1.0 },
];

test('gravar produz video, um print por passo e tempos que respeitam a duracao da fala', () => {
  const { dir, r } = rodar({ modo: 'gravar', passos });
  assert.equal(r.status, 0, r.stderr);
  assert.ok(existsSync(join(dir, 'video.webm')));
  for (const p of passos) assert.ok(existsSync(join(dir, 'passos', `${p.id}.png`)));
  const t = JSON.parse(readFileSync(join(dir, 'tempos.json'), 'utf8'));
  assert.equal(t.passos.length, 3);
  t.passos.forEach((p, i) => assert.ok(p.fim_ms - p.inicio_ms >= passos[i].duracao_fala * 1000 - 5));
  assert.ok(t.passos[0].inicio_ms >= t.t0_ms + t.flash_ms);
});

test('ensaio nao grava video e acusa seletor quebrado com o numero do passo', () => {
  const { dir, r } = rodar({ modo: 'ensaio', passos: [passos[0], { id: '02', capitulo: 0, acao: { clicar: '#nao-existe' }, duracao_fala: 1 }] });
  assert.equal(r.status, 2);
  assert.ok(!existsSync(join(dir, 'video.webm')));
  const erro = JSON.parse(readFileSync(join(dir, 'erro.json'), 'utf8'));
  assert.equal(erro.passo, '02');
  assert.ok(existsSync(erro.print));
});

function dimensoes(arquivo) {
  return execFileSync('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
    '-of', 'csv=p=0', arquivo], { encoding: 'utf8' }).trim();
}

test('desktop: pagina ocupa a largura inteira e o video tem 1920x1080', () => {
  const { dir, r } = rodar({ modo: 'gravar', passos: [passos[0]] });
  assert.equal(r.status, 0, r.stderr);
  const t = JSON.parse(readFileSync(join(dir, 'tela.json'), 'utf8'));
  assert.equal(t.client_width, 1920);
  assert.equal(dimensoes(join(dir, 'video.webm')), '1920,1080');
});

test('mobile: viewport do aparelho e video no mesmo aspecto, sem faixa vazia', () => {
  const { dir, r } = rodar({ modo: 'gravar', tela: 'mobile', passos: [passos[0]] });
  assert.equal(r.status, 0, r.stderr);
  const t = JSON.parse(readFileSync(join(dir, 'tela.json'), 'utf8'));
  assert.equal(t.client_width, t.largura);
  assert.equal(dimensoes(join(dir, 'video.webm')), `${t.largura * 2},${t.altura * 2}`);
});

test('sistema fora do ar gera erro.json com passo abertura', () => {
  const { dir, r } = rodar({ modo: 'ensaio', url: 'http://127.0.0.1:9/', passos: [passos[0]] });
  assert.equal(r.status, 2);
  assert.equal(JSON.parse(readFileSync(join(dir, 'erro.json'), 'utf8')).passo, 'abertura');
});

test('acao passar abre o submenu por hover', () => {
  const { r } = rodar({ modo: 'ensaio', passos: [
    { id: '01', capitulo: 0, acao: { passar: '#menu-rel' }, duracao_fala: 0.2 },
    { id: '02', capitulo: 0, acao: { clicar: 'text=Vendas' }, duracao_fala: 0.2 }] });
  assert.equal(r.status, 0, r.stderr);
});
```

- [x] **Step 4: rodar e confirmar que falha**

Rode: `node --test $SK/tests/gravar.test.mjs`
Esperado: FALHA (`gravar.mjs` não existe: status diferente de 0 e `video.webm` ausente)

- [x] **Step 5: implementar o cursor**

```js
// $SK/scripts/cursor.js — injetado em toda página; cursor visível e destaque no clique
(() => {
  if (window.__swCursor) return; window.__swCursor = true;
  const pos = JSON.parse(sessionStorage.getItem('__swCursorPos') || '{"x":960,"y":540}');
  const montar = () => {
    const c = document.createElement('div');
    c.id = '__sw-cursor';
    c.innerHTML = '<svg width="28" height="28" viewBox="0 0 24 24"><path d="M4 2l16 9-7 2-3 7z" fill="#111" stroke="#fff" stroke-width="1.5"/></svg>';
    c.style.cssText = `position:fixed;left:${pos.x}px;top:${pos.y}px;z-index:2147483646;pointer-events:none;transition:left .05s,top .05s`;
    document.documentElement.append(c);
    addEventListener('mousemove', (e) => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px';
      sessionStorage.setItem('__swCursorPos', JSON.stringify({ x: e.clientX, y: e.clientY })); }, true);
    addEventListener('mousedown', (e) => { const r = document.createElement('div');
      r.style.cssText = `position:fixed;left:${e.clientX - 18}px;top:${e.clientY - 18}px;width:36px;height:36px;border-radius:50%;border:3px solid #f5a524;z-index:2147483645;pointer-events:none;transition:transform .4s,opacity .4s`;
      document.documentElement.append(r); requestAnimationFrame(() => { r.style.transform = 'scale(1.8)'; r.style.opacity = '0'; });
      setTimeout(() => r.remove(), 450); }, true);
  };
  document.readyState === 'loading' ? addEventListener('DOMContentLoaded', montar) : montar();
})();
```

- [x] **Step 6: implementar o gravador**

```js
// $SK/scripts/gravar.mjs — executa o roteiro no browser, grava e marca os tempos
import { lancar, opcoesTela } from './pw.mjs';
import { readFileSync, writeFileSync, mkdirSync, readdirSync, renameSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const plano = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const aqui = dirname(fileURLToPath(import.meta.url));
const grava = plano.modo !== 'ensaio';
const FLASH = 400;
mkdirSync(join(plano.saida, 'passos'), { recursive: true });

const browser = await lancar();
const { video, ...tela } = opcoesTela(plano.tela);
const ctx = await browser.newContext({
  ...tela,
  storageState: plano.storage_state || undefined,
  ...(grava ? { recordVideo: { dir: join(plano.saida, 'bruto'), size: video } } : {}),
});
const t0ctx = Date.now();
const agora = () => Date.now() - t0ctx;
await ctx.addInitScript({ path: join(aqui, 'cursor.js') });
if (plano.mascarar.length) {
  await ctx.addInitScript((sel) => {
    const css = `${sel.join(',')}{filter:blur(8px)!important}`;
    const aplicar = () => { const s = document.createElement('style'); s.textContent = css; document.documentElement.append(s); };
    document.readyState === 'loading' ? addEventListener('DOMContentLoaded', aplicar) : aplicar();
  }, plano.mascarar);
}
const page = await ctx.newPage();
let novaAba = false;
ctx.on('page', (p) => { if (p !== page) novaAba = true; });

const flash = async (ms) => {
  const t = agora();
  await page.evaluate((d) => { const o = document.createElement('div');
    o.style.cssText = 'position:fixed;inset:0;background:#000;z-index:2147483647';
    document.documentElement.append(o); setTimeout(() => o.remove(), d); }, ms);
  return t;
};

const moverAte = async (loc) => {
  const box = await loc.boundingBox();
  if (box) await page.mouse.move(box.x + box.width / 2, box.y + box.height / 2, { steps: 15 });
};

async function executar(acao) {
  const [verbo, arg] = Object.entries(acao)[0];
  const T = { timeout: 10000 };
  switch (verbo) {
    case 'abrir': return page.goto(new URL(arg, plano.url).href);
    case 'clicar': { const l = page.locator(arg).first(); await l.waitFor(T); await moverAte(l); return l.click(T); }
    case 'passar': { const l = page.locator(arg).first(); await l.waitFor(T); await moverAte(l); return l.hover(T); }
    case 'preencher': for (const [sel, valor] of Object.entries(arg)) {
      const l = page.locator(sel).first(); await l.waitFor(T); await moverAte(l); await l.click(T);
      await l.fill(''); await l.pressSequentially(String(valor), { delay: 40 }); } return;
    case 'selecionar': for (const [sel, valor] of Object.entries(arg)) await page.locator(sel).first().selectOption(String(valor), T); return;
    case 'esperar': return typeof arg === 'number' ? page.waitForTimeout(arg * 1000) : page.locator(arg).first().waitFor(T);
    case 'rolar': return typeof arg === 'number' ? page.mouse.wheel(0, arg) : page.locator(arg).first().scrollIntoViewIfNeeded(T);
    case 'destacar': return page.locator(arg).first().evaluate((el) => { el.style.outline = '4px solid #f5a524';
      el.style.outlineOffset = '4px'; setTimeout(() => { el.style.outline = ''; }, 2500); });
    case 'pausa': return page.waitForTimeout(Number(arg) * 1000);
    case 'tecla': return page.keyboard.press(String(arg));
    default: throw new Error(`acao desconhecida: ${verbo}`);
  }
}

const tempos = { t0_ms: 0, flash_ms: FLASH, passos: [] };
let codigo = 0;
try {
  try { await page.goto(plano.url); } catch (e) {
    writeFileSync(join(plano.saida, 'erro.json'), JSON.stringify({ passo: 'abertura',
      mensagem: 'sistema fora do ar ou URL errada: ' + String(e.message).split('\n')[0], print: '' }));
    codigo = 2; throw e;
  }
  writeFileSync(join(plano.saida, 'tela.json'), JSON.stringify({ largura: tela.viewport.width,
    altura: tela.viewport.height, client_width: await page.evaluate(() => document.documentElement.clientWidth),
    video_largura: video.width, video_altura: video.height }));
  if (grava) { tempos.t0_ms = await flash(FLASH); await page.waitForTimeout(FLASH + 50); }
  for (const p of plano.passos) {
    const inicio = agora();
    if (plano.modo === 'teste-flash') await flash(250);
    try { await executar(p.acao); } catch (e) {
      const print = join(plano.saida, 'passos', `${p.id}-erro.png`);
      await page.screenshot({ path: print });
      writeFileSync(join(plano.saida, 'erro.json'), JSON.stringify({ passo: p.id, mensagem: String(e.message).split('\n')[0], print }));
      codigo = 2; break;
    }
    if (novaAba) {
      writeFileSync(join(plano.saida, 'erro.json'), JSON.stringify({ passo: p.id, mensagem: 'abriu nova aba ou popup (fora do vocabulario)', print: '' }));
      codigo = 2; break;
    }
    const resta = p.duracao_fala * 1000 - (agora() - inicio);
    if (grava && resta > 0) await page.waitForTimeout(resta);
    await page.screenshot({ path: join(plano.saida, 'passos', `${p.id}.png`) });
    tempos.passos.push({ id: p.id, capitulo: p.capitulo, inicio_ms: inicio, fim_ms: agora() });
  }
} catch (e) {
  if (codigo !== 2) throw e;
} finally {
  await ctx.close(); await browser.close();
}
if (grava && codigo === 0) {
  const bruto = join(plano.saida, 'bruto');
  renameSync(join(bruto, readdirSync(bruto)[0]), join(plano.saida, 'video.webm'));
}
writeFileSync(join(plano.saida, 'tempos.json'), JSON.stringify(tempos, null, 2));
process.exit(codigo);
```

O print é tirado depois da espera para mostrar o resultado da ação. Ele entra no tempo do passo,
mas a fala já foi coberta pela espera.

- [x] **Step 7: rodar e confirmar que passa**

Rode: `node --test $SK/tests/gravar.test.mjs`
Esperado: `# pass 6`, `# fail 0`

---

### Task 6: Montagem — corte em T0, mixagem, legenda e capítulos

**Arquivos:**
- Criar: `$SK/scripts/montar.py`
- Teste: `$SK/tests/test_montar.py`

**Depende de:** Tasks 4 e 5

**Contrato que esta task publica:**
`detectar_flash(video: Path) -> float` (início do primeiro preto, em s);
`atrasos(tempos: dict, flash_video: float) -> dict[str, float]` (início de cada fala no vídeo cortado);
`gerar_vtt(cues: list[tuple[float, float, str]]) -> str`;
`montar(dir_tmp: Path, tempos: dict, falas: dict[str, tuple[Path, float, str]], saida: Path) -> dict[str, float]`
(grava `saida.mp4` e `saida.vtt`; devolve os atrasos); `cortar_capitulos(mp4: Path, vtt_cues, limites:
list[tuple[str, float, float]], dir_saida: Path) -> list[Path]`.

- [x] **Step 1: escrever os testes que falham**

```python
# $SK/tests/test_montar.py
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from montar import atrasos, gerar_vtt, detectar_flash, montar
from voz import gerar


def video_com_flash(destino: Path, branco_s=1.2, preto_s=0.4, depois_s=4.0):
    subprocess.run(['ffmpeg', '-v', 'error', '-y',
        '-f', 'lavfi', '-i', f'color=white:s=640x360:d={branco_s}:r=25',
        '-f', 'lavfi', '-i', f'color=black:s=640x360:d={preto_s}:r=25',
        '-f', 'lavfi', '-i', f'color=gray:s=640x360:d={depois_s}:r=25',
        '-filter_complex', '[0][1][2]concat=n=3:v=1', '-c:v', 'libvpx', '-b:v', '1M', str(destino)], check=True)


def test_atraso_da_fala_e_o_inicio_do_passo_menos_o_fim_do_flash():
    tempos = {'t0_ms': 1000, 'flash_ms': 400, 'passos': [
        {'id': '01', 'capitulo': 0, 'inicio_ms': 1450, 'fim_ms': 3000},
        {'id': '02', 'capitulo': 0, 'inicio_ms': 3000, 'fim_ms': 5000}]}
    assert atrasos(tempos, flash_video=2.0) == {'01': 0.05, '02': 1.6}


def test_vtt_tem_cabecalho_e_tempos_no_formato_certo():
    vtt = gerar_vtt([(0.05, 2.3, 'Abrimos o menu.'), (61.5, 63.0, 'Salvamos.')])
    assert vtt.startswith('WEBVTT\n\n')
    assert '00:00:00.050 --> 00:00:02.300\nAbrimos o menu.' in vtt
    assert '00:01:01.500 --> 00:01:03.000\nSalvamos.' in vtt


def test_detecta_o_flash_preto_depois_da_abertura_branca(tmp_path):
    video_com_flash(tmp_path / 'v.webm')
    assert abs(detectar_flash(tmp_path / 'v.webm') - 1.2) < 0.08


def test_montar_gera_mp4_com_video_audio_e_legenda(tmp_path):
    video_com_flash(tmp_path / 'video.webm')
    tempos = {'t0_ms': 500, 'flash_ms': 400, 'passos': [
        {'id': '01', 'capitulo': 0, 'inicio_ms': 950, 'fim_ms': 2500},
        {'id': '02', 'capitulo': 0, 'inicio_ms': 2500, 'fim_ms': 4400}]}
    d1 = gerar('fake', 'Abrimos o menu.', tmp_path / '01.wav', {})
    d2 = gerar('fake', 'Salvamos o cliente.', tmp_path / '02.wav', {})
    falas = {'01': (tmp_path / '01.wav', d1, 'Abrimos o menu.'), '02': (tmp_path / '02.wav', d2, 'Salvamos o cliente.')}
    montar(tmp_path, tempos, falas, tmp_path / 'demo')
    info = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json',
                                      str(tmp_path / 'demo.mp4')], capture_output=True, text=True).stdout)
    assert sorted(s['codec_name'] for s in info['streams']) == ['aac', 'h264', 'mov_text']
    assert abs(float(info['format']['duration']) - 3.5) < 0.3
    assert (tmp_path / 'demo.vtt').read_text().count('-->') == 2


def test_cortar_capitulos_gera_um_mp4_por_capitulo_com_cues_deslocados(tmp_path):
    from montar import cortar_capitulos
    video_com_flash(tmp_path / 'video.webm')
    tempos = {'t0_ms': 500, 'flash_ms': 400, 'passos': [
        {'id': '01', 'capitulo': 0, 'inicio_ms': 950, 'fim_ms': 2500},
        {'id': '02', 'capitulo': 1, 'inicio_ms': 2500, 'fim_ms': 4400}]}
    d1 = gerar('fake', 'Abrimos o menu.', tmp_path / '01.wav', {})
    d2 = gerar('fake', 'Salvamos o cliente.', tmp_path / '02.wav', {})
    falas = {'01': (tmp_path / '01.wav', d1, 'Abrimos o menu.'), '02': (tmp_path / '02.wav', d2, 'Salvamos o cliente.')}
    at = montar(tmp_path, tempos, falas, tmp_path / 'demo')
    cues = [(at[i], at[i] + falas[i][1], falas[i][2]) for i in falas]
    feitos = cortar_capitulos(tmp_path / 'demo.mp4', cues, [('01', 0.0, at['02']), ('02', at['02'], 3.5)], tmp_path)
    assert [p.name for p in feitos] == ['01.mp4', '02.mp4']
    assert (tmp_path / '02.vtt').read_text().split('\n')[2].startswith('00:00:00.000 -->')
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `~/.cache/sw-screencast/venv/bin/python -m pytest $SK/tests/test_montar.py -q`
Esperado: FALHA com `ModuleNotFoundError: No module named 'montar'`

- [x] **Step 3: implementar**

```python
# $SK/scripts/montar.py
"""Junta vídeo e falas: corta no flash T0, mistura o áudio e embute a legenda."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path


def detectar_flash(video: Path) -> float:
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(video), '-vf', 'blackdetect=d=0.2:pix_th=0.05',
                        '-an', '-f', 'null', '-'], capture_output=True, text=True)
    achado = re.search(r'black_start:([0-9.]+)', r.stderr)
    if not achado:
        raise RuntimeError('flash T0 nao encontrado no video')
    return float(achado.group(1))


def atrasos(tempos: dict, flash_video: float) -> dict[str, float]:
    fim_flash_node = (tempos['t0_ms'] + tempos['flash_ms']) / 1000
    return {p['id']: round(p['inicio_ms'] / 1000 - fim_flash_node, 3) for p in tempos['passos']}


def _ts(s: float) -> str:
    ms = round(s * 1000)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    seg, ms = divmod(ms, 1000)
    return f'{h:02d}:{m:02d}:{seg:02d}.{ms:03d}'


def gerar_vtt(cues: list[tuple[float, float, str]]) -> str:
    blocos = [f'{_ts(a)} --> {_ts(b)}\n{texto}' for a, b, texto in cues]
    return 'WEBVTT\n\n' + '\n\n'.join(blocos) + '\n'


def montar(dir_tmp: Path, tempos: dict, falas: dict, saida: Path) -> dict[str, float]:
    video = Path(dir_tmp) / 'video.webm'
    flash = detectar_flash(video)
    corte = flash + tempos['flash_ms'] / 1000
    at = atrasos(tempos, flash)
    ultimo = tempos['passos'][-1]
    total = ultimo['fim_ms'] / 1000 - (tempos['t0_ms'] + tempos['flash_ms']) / 1000
    cues = [(at[i], at[i] + dur, texto) for i, (_, dur, texto) in falas.items()]
    vtt = Path(f'{saida}.vtt')
    vtt.write_text(gerar_vtt(cues), encoding='utf-8')
    entradas, filtros = ['-ss', f'{corte:.3f}', '-t', f'{total:.3f}', '-i', str(video)], []
    for n, (i, (wav, _, _)) in enumerate(falas.items(), start=1):
        entradas += ['-i', str(wav)]
        ms = max(0, round(at[i] * 1000))
        filtros.append(f'[{n}:a]adelay={ms}|{ms}[a{n}]')
    k = len(falas)
    mix = ''.join(f'[a{n}]' for n in range(1, k + 1)) + f'amix=inputs={k}:normalize=0:duration=longest[aud]'
    entradas += ['-i', str(vtt)]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *entradas, '-filter_complex', ';'.join(filtros + [mix]),
                    '-map', '0:v', '-map', '[aud]', '-map', f'{k + 1}:s', '-c:v', 'libx264', '-crf', '20',
                    '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-c:s', 'mov_text', '-metadata:s:s:0', 'language=por',
                    '-t', f'{total:.3f}', f'{saida}.mp4'], check=True)
    return at


def cortar_capitulos(mp4: Path, cues: list[tuple[float, float, str]], limites: list[tuple[str, float, float]],
                     dir_saida: Path) -> list[Path]:
    feitos = []
    for nome, ini, fim in limites:
        base = Path(dir_saida) / nome
        locais = [(a - ini, b - ini, t) for a, b, t in cues if ini <= a < fim]
        Path(f'{base}.vtt').write_text(gerar_vtt(locais), encoding='utf-8')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{ini:.3f}', '-to', f'{fim:.3f}', '-i', str(mp4),
                        '-i', f'{base}.vtt', '-map', '0:v', '-map', '0:a', '-map', '1:s', '-c:v', 'libx264',
                        '-crf', '20', '-c:a', 'aac', '-c:s', 'mov_text', f'{base}.mp4'], check=True)
        feitos.append(Path(f'{base}.mp4'))
    return feitos
```

O vídeo do teste tem 1,2 s de branco, 0,4 s de preto e 4 s de cinza. Com `t0_ms=500`, o fim do
flash no relógio do Node é 0,9 s e o último passo termina em 4,4 s: o total cortado é 3,5 s.

- [x] **Step 4: rodar e confirmar que passa**

Rode: `~/.cache/sw-screencast/venv/bin/python -m pytest $SK/tests/test_montar.py -q`
Esperado: `5 passed`

---

### Task 7: Documentação — guia HTML, PDF e galeria

**Arquivos:**
- Criar: `$SK/assets/guia.html`, `$SK/assets/index.html`, `$SK/scripts/documentar.py`, `$SK/scripts/pdf.mjs`
- Teste: `$SK/tests/test_documentar.py`

**Depende de:** Tasks 3 e 6

**Contrato que esta task publica:**
`gerar_guia(dir_demo: Path, roteiro: Roteiro, atrasos: dict[str, float], videos_capitulos: list[str]) -> Path`;
`gerar_pdf(guia: Path) -> Path`; `gerar_indice(dir_demos: Path) -> Path`.
O guia usa só caminhos relativos e embute o VTT como texto num `<script type="text/vtt">`.

- [x] **Step 1: escrever os moldes**

```html
<!-- $SK/assets/guia.html — {{...}} são trocados por documentar.py -->
<!doctype html><html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{{titulo}}</title>
<style>
:root{--tx:#17171a;--mu:#5b5b66;--fio:#e3e3e5;--bg:#fff;--ac:#2a5f86}
@media (prefers-color-scheme:dark){:root{--tx:#ececf0;--mu:#a3a3ad;--fio:#2c2c31;--bg:#141416;--ac:#7fb6e0}}
body{margin:0;background:var(--bg);color:var(--tx);font:16px/1.55 system-ui,sans-serif}
main{max-width:960px;margin:0 auto;padding:32px 16px}
h1{font-size:28px;margin:0 0 4px} .meta{color:var(--mu);margin:0 0 24px}
video{width:100%;border:1px solid var(--fio);border-radius:8px;background:#000}
nav.sumario a{color:var(--ac);margin-right:12px}
ol.passos{list-style:none;padding:0;counter-reset:p}
ol.passos li{counter-increment:p;border-top:1px solid var(--fio);padding:24px 0;display:grid;gap:12px}
ol.passos li::before{content:"Passo " counter(p);font-weight:600;color:var(--ac)}
ol.passos img{width:100%;border:1px solid var(--fio);border-radius:6px}
.ir{color:var(--ac);cursor:pointer;font-size:14px;background:none;border:0;padding:0;text-align:left}
@media print{video,.ir,nav.sumario{display:none} ol.passos li{break-inside:avoid} body{background:#fff;color:#000}}
</style></head><body><main>
<h1>{{titulo}}</h1><p class="meta">Público: {{publico}} · gravado em {{data}}</p>
<video id="v" controls preload="metadata" src="demo.mp4"></video>
{{sumario}}
<ol class="passos">{{passos}}</ol>
</main>
<script type="text/vtt" id="legenda">{{vtt}}</script>
<script>
const v = document.getElementById('v');
const tr = document.createElement('track');
tr.kind = 'subtitles'; tr.srclang = 'pt-BR'; tr.label = 'Português'; tr.default = true;
tr.src = URL.createObjectURL(new Blob([document.getElementById('legenda').textContent.trim() + '\n'], { type: 'text/vtt' }));
v.append(tr);
document.querySelectorAll('.ir').forEach(b => b.onclick = () => { v.currentTime = Number(b.dataset.t); v.play(); });
</script></body></html>
```

```html
<!-- $SK/assets/index.html -->
<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Demos</title>
<style>body{font:16px system-ui,sans-serif;max-width:960px;margin:0 auto;padding:32px 16px}
input{width:100%;padding:8px;margin-bottom:16px} li{margin:8px 0} a{color:#2a5f86}</style></head>
<body><h1>Demos gravadas</h1><input id="q" placeholder="Buscar demo">
<ul id="l">{{itens}}</ul>
<script>q.oninput=()=>document.querySelectorAll('#l li').forEach(li=>li.hidden=!li.textContent.toLowerCase().includes(q.value.toLowerCase()))</script>
</body></html>
```

- [x] **Step 2: escrever os testes que falham**

```python
# $SK/tests/test_documentar.py
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from roteiro import Roteiro, Capitulo, Passo
from documentar import gerar_guia, gerar_indice


def demo(tmp_path):
    d = tmp_path / '2026-12-04-cadastro'
    (d / 'passos').mkdir(parents=True)
    (d / 'demo.vtt').write_text('WEBVTT\n\n00:00:00.000 --> 00:00:01.000\nAbrimos o menu.\n')
    r = Roteiro('Cadastro de cliente', 'interno', [], [Capitulo('Cadastro', [
        Passo('01', 'Abrimos o menu.', {'clicar': '#m'}), Passo('02', 'Salvamos <já>.', {'clicar': '#s'})])])
    return d, r


def test_guia_lista_cada_passo_com_print_relativo_e_fala_escapada(tmp_path):
    d, r = demo(tmp_path)
    html = gerar_guia(d, r, {'01': 0.0, '02': 2.5}, []).read_text()
    assert 'src="passos/01.png"' in html and 'src="passos/02.png"' in html
    assert 'Salvamos &lt;já&gt;.' in html
    assert 'data-t="2.5"' in html
    assert str(tmp_path) not in html


def test_guia_embute_a_legenda_e_nao_aponta_para_arquivo_vtt(tmp_path):
    d, r = demo(tmp_path)
    html = gerar_guia(d, r, {'01': 0.0, '02': 2.5}, []).read_text()
    assert '<script type="text/vtt" id="legenda">WEBVTT' in html
    assert 'src="demo.vtt"' not in html


def test_indice_lista_as_demos_mais_recentes_primeiro(tmp_path):
    for nome in ['2026-12-01-login', '2026-12-04-cadastro']:
        (tmp_path / nome).mkdir()
        (tmp_path / nome / 'guia.html').write_text(f'<title>{nome}</title>')
    html = gerar_indice(tmp_path).read_text()
    assert html.index('2026-12-04-cadastro') < html.index('2026-12-01-login')
    assert 'href="2026-12-04-cadastro/guia.html"' in html
```

- [x] **Step 3: rodar e confirmar que falha**

Rode: `~/.cache/sw-screencast/venv/bin/python -m pytest $SK/tests/test_documentar.py -q`
Esperado: FALHA com `ModuleNotFoundError: No module named 'documentar'`

- [x] **Step 4: implementar**

```python
# $SK/scripts/documentar.py
"""Gera o guia HTML, o PDF e a galeria de demos."""
from __future__ import annotations

import datetime as dt
import html
import os
import re
import subprocess
from pathlib import Path

ASSETS = Path(__file__).resolve().parents[1] / 'assets'


def _preencher(molde: str, valores: dict[str, str]) -> str:
    return re.sub(r'\{\{(\w+)\}\}', lambda m: valores[m.group(1)], molde)


def gerar_guia(dir_demo: Path, roteiro, atrasos: dict[str, float], videos_capitulos: list[str]) -> Path:
    itens = []
    for cap in roteiro.capitulos:
        for p in cap.passos:
            t = atrasos.get(p.id, 0.0)
            itens.append(f'<li><p>{html.escape(p.fala)}</p>'
                         f'<img src="passos/{p.id}.png" alt="{html.escape(p.fala)}">'
                         f'<button class="ir" data-t="{t:g}">Ver no vídeo ({int(t // 60)}:{int(t % 60):02d})</button></li>')
    sumario = ''
    if len(roteiro.capitulos) > 1:
        links = ''.join(f'<a href="{html.escape(v)}">{html.escape(c.titulo)}</a>'
                        for c, v in zip(roteiro.capitulos, videos_capitulos))
        sumario = f'<nav class="sumario">Capítulos: {links}</nav>'
    vtt = (Path(dir_demo) / 'demo.vtt').read_text(encoding='utf-8').replace('</', '<\\/')
    saida = Path(dir_demo) / 'guia.html'
    saida.write_text(_preencher((ASSETS / 'guia.html').read_text(encoding='utf-8'), {
        'titulo': html.escape(roteiro.titulo), 'publico': html.escape(roteiro.publico),
        'data': dt.date.today().isoformat(), 'sumario': sumario, 'passos': ''.join(itens), 'vtt': vtt,
    }), encoding='utf-8')
    return saida


def gerar_pdf(guia: Path) -> Path:
    pdf = guia.with_suffix('.pdf')
    subprocess.run(['node', str(Path(__file__).with_name('pdf.mjs')), str(guia), str(pdf)], check=True,
                   env=os.environ.copy())
    return pdf


def gerar_indice(dir_demos: Path) -> Path:
    itens = []
    for d in sorted((p for p in Path(dir_demos).iterdir() if (p / 'guia.html').exists()), reverse=True):
        titulo = re.search(r'<title>(.*?)</title>', (d / 'guia.html').read_text(encoding='utf-8'))
        nome = titulo.group(1) if titulo else d.name
        itens.append(f'<li><a href="{d.name}/guia.html">{nome}</a> · {d.name[:10]}'
                     f'{" · <a href=%s/guia.pdf>PDF</a>" % d.name if (d / "guia.pdf").exists() else ""}</li>')
    saida = Path(dir_demos) / 'index.html'
    saida.write_text(_preencher((ASSETS / 'index.html').read_text(encoding='utf-8'), {'itens': ''.join(itens)}),
                     encoding='utf-8')
    return saida
```

```js
// $SK/scripts/pdf.mjs — node pdf.mjs <guia.html> <guia.pdf>
import { lancar } from './pw.mjs';
import { pathToFileURL } from 'node:url';
const [guia, pdf] = process.argv.slice(2);
const b = await lancar();
const p = await b.newPage();
await p.goto(pathToFileURL(guia).href, { waitUntil: 'load' });
await p.emulateMedia({ media: 'print' });
await p.pdf({ path: pdf, format: 'A4', margin: { top: '16mm', bottom: '16mm', left: '14mm', right: '14mm' }, printBackground: false });
await b.close();
```

- [x] **Step 5: rodar e confirmar que passa**

Rode: `~/.cache/sw-screencast/venv/bin/python -m pytest $SK/tests/test_documentar.py -q`
Esperado: `3 passed`. Confira o PDF à mão uma vez:
`cd $(mktemp -d) && cp $SK/assets/guia.html g.html && ~/.cache/sw-screencast/venv/bin/python -c "import sys;sys.path.insert(0,'$SK/scripts');from documentar import gerar_pdf;from pathlib import Path;print(gerar_pdf(Path('g.html').resolve()))"`
Esperado: o caminho de um `g.pdf` não vazio.

---

### Task 8: Maestro — config, `.env`, host permitido e login

**Arquivos:**
- Criar: `$SK/scripts/screencast.py`, `$SK/scripts/login.mjs`
- Teste: `$SK/tests/test_screencast.py`

**Depende de:** Task 3

**Contrato que esta task publica:** `carregar_config(raiz: Path) -> dict`; `ler_env(raiz: Path,
nomes: list[str]) -> dict[str, str]`; `host_permitido(url: str, permitidos: list[str]) -> bool`;
`preparar(raiz: Path) -> list[str]` (o que foi feito); `ConfigInvalida(Exception)`.
CLI: `screencast.py <preparar|login|ensaiar|gravar|montar|documentar|indice> [--raiz .] [--roteiro caminho] [--voz-clonada] [--teste-flash]`.

- [x] **Step 1: escrever os testes que falham**

```python
# $SK/tests/test_screencast.py
import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from screencast import preparar, ler_env, host_permitido, carregar_config, ConfigInvalida


def test_preparar_cria_config_e_poe_docs_demos_no_gitignore_sem_duplicar(tmp_path):
    (tmp_path / '.gitignore').write_text('vendor/\n')
    preparar(tmp_path)
    preparar(tmp_path)
    assert (tmp_path / 'docs/demos/config.yml').exists()
    assert (tmp_path / '.gitignore').read_text().count('docs/demos/') == 1


def test_ler_env_devolve_so_as_variaveis_pedidas(tmp_path):
    (tmp_path / '.env').write_text('DEMO_USER=demo@exemplo.com\nDEMO_PASS="s3gr3do"\nDB_PASS=nao\n# x=y\n')
    assert ler_env(tmp_path, ['DEMO_USER', 'DEMO_PASS']) == {'DEMO_USER': 'demo@exemplo.com', 'DEMO_PASS': 's3gr3do'}


def test_ler_env_acusa_variavel_ausente_sem_mostrar_valores(tmp_path):
    (tmp_path / '.env').write_text('DEMO_USER=demo\n')
    with pytest.raises(ConfigInvalida, match='DEMO_PASS') as e:
        ler_env(tmp_path, ['DEMO_USER', 'DEMO_PASS'])
    assert 'demo' not in str(e.value).replace('DEMO_', '')


@pytest.mark.parametrize('url,ok', [
    ('http://localhost:8080/x', True), ('http://127.0.0.1:3000', True),
    ('https://homolog.exemplo.com/login', True), ('https://app.exemplo.com', False),
    ('file:///tmp/fixture/index.html', True)])
def test_host_permitido_so_libera_local_e_os_declarados(url, ok):
    assert host_permitido(url, ['homolog.exemplo.com']) is ok


def test_config_sem_alvo_url_e_recusada(tmp_path):
    (tmp_path / 'docs/demos').mkdir(parents=True)
    (tmp_path / 'docs/demos/config.yml').write_text('voz: { motor: fake }\n')
    with pytest.raises(ConfigInvalida, match='alvo.url'):
        carregar_config(tmp_path)
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `~/.cache/sw-screencast/venv/bin/python -m pytest $SK/tests/test_screencast.py -q`
Esperado: FALHA com `ModuleNotFoundError: No module named 'screencast'`

- [x] **Step 3: implementar a base do maestro**

```python
# $SK/scripts/screencast.py
"""Maestro da sw-screencast: preparar, login, ensaiar, gravar, indice."""
from __future__ import annotations

import argparse
import json
import secrets
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlparse

import yaml

AQUI = Path(__file__).resolve().parent
CACHE = Path.home() / '.cache/sw-screencast'
NODE_MODULES = CACHE / 'node/node_modules'
PW_VERSAO = '1.65.2'

CONFIG_INICIAL = """# sw-screencast — config das demos deste projeto (fora do git)
alvo:
  url: http://localhost:8080
  hosts_permitidos: []          # homologação além de localhost, ex.: [homolog.exemplo.com]
  login:                        # apague o bloco se o sistema não tem login
    url: /login
    campos: { usuario: "#email", senha: "#senha", entrar: "button[type=submit]" }
    usuario_env: DEMO_USER      # lidos do .env da raiz do projeto
    senha_env: DEMO_PASS
antes_de_gravar: null           # ex.: "php bin/seed-demo.php"
voz: { motor: edge-tts, nome: pt-BR-AntonioNeural }
publico_padrao: interno
tela: desktop                   # desktop (1920x1080) | mobile (iPhone 15 emulado)
"""


class ConfigInvalida(Exception):
    pass


def preparar(raiz: Path) -> list[str]:
    feito = []
    cfg = raiz / 'docs/demos/config.yml'
    if not cfg.exists():
        cfg.parent.mkdir(parents=True, exist_ok=True)
        cfg.write_text(CONFIG_INICIAL, encoding='utf-8')
        feito.append(f'criado {cfg.relative_to(raiz)}')
    gi = raiz / '.gitignore'
    linhas = gi.read_text(encoding='utf-8').splitlines() if gi.exists() else []
    if 'docs/demos/' not in linhas:
        gi.write_text('\n'.join(linhas + ['docs/demos/']) + '\n', encoding='utf-8')
        feito.append('docs/demos/ no .gitignore')
    return feito


def carregar_config(raiz: Path) -> dict:
    cfg = raiz / 'docs/demos/config.yml'
    if not cfg.exists():
        raise ConfigInvalida('docs/demos/config.yml nao existe; rode: screencast.py preparar')
    dados = yaml.safe_load(cfg.read_text(encoding='utf-8')) or {}
    if not (dados.get('alvo') or {}).get('url'):
        raise ConfigInvalida('falta alvo.url no config.yml')
    dados.setdefault('voz', {'motor': 'edge-tts'})
    dados.setdefault('publico_padrao', 'interno')
    dados.setdefault('tela', 'desktop')
    if dados['tela'] not in ('desktop', 'mobile'):
        raise ConfigInvalida('tela precisa ser desktop ou mobile')
    return dados


def ler_env(raiz: Path, nomes: list[str]) -> dict[str, str]:
    valores = {}
    env = raiz / '.env'
    if env.exists():
        for linha in env.read_text(encoding='utf-8').splitlines():
            linha = linha.strip()
            if not linha or linha.startswith('#') or '=' not in linha:
                continue
            k, v = linha.split('=', 1)
            if k.strip() in nomes:
                valores[k.strip()] = v.strip().strip('"').strip("'")
    faltam = [n for n in nomes if n not in valores]
    if faltam:
        raise ConfigInvalida(f'variaveis ausentes no .env: {", ".join(faltam)}')
    return valores


def host_permitido(url: str, permitidos: list[str]) -> bool:
    u = urlparse(url)
    if u.scheme == 'file':
        return True
    return (u.hostname or '') in {'localhost', '127.0.0.1', '::1', *permitidos}


def _node(script: str, plano: dict, dir_plano: Path) -> int:
    dir_plano.mkdir(parents=True, exist_ok=True)
    arq = dir_plano / f'{Path(script).stem}.json'
    arq.write_text(json.dumps(plano), encoding='utf-8')
    return subprocess.run(['node', str(AQUI / script), str(arq)]).returncode
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `~/.cache/sw-screencast/venv/bin/python -m pytest $SK/tests/test_screencast.py -q`
Esperado: `9 passed`

- [x] **Step 5: login fora do vídeo**

```js
// $SK/scripts/login.mjs — node login.mjs <plano.json>; plano = {url, campos, usuario, senha, destino}
import { lancar } from './pw.mjs';
import { readFileSync, unlinkSync } from 'node:fs';
const arq = process.argv[2];
const p = JSON.parse(readFileSync(arq, 'utf8'));
unlinkSync(arq);   // o plano tem a senha: some do disco antes de qualquer outra coisa
const b = await lancar();
const ctx = await b.newContext();
const page = await ctx.newPage();
try {
  await page.goto(p.url);
  await page.fill(p.campos.usuario, p.usuario);
  await page.fill(p.campos.senha, p.senha);
  await Promise.all([page.waitForLoadState('networkidle'), page.click(p.campos.entrar)]);
  await ctx.storageState({ path: p.destino });
  console.log('sessao salva');
} catch (e) {
  console.error('login falhou: ' + String(e.message).split('\n')[0]);
  process.exitCode = 3;
} finally { await b.close(); }
```

```python
# acrescentar em $SK/scripts/screencast.py
def sessao_path(raiz: Path, cfg: dict) -> Path:
    host = urlparse(cfg['alvo']['url']).hostname or 'local'
    return raiz / 'docs/demos/.auth' / f'{host}.json'


def sessao(raiz: Path, cfg: dict) -> Path | None:
    """Sessão para gravar: a salva (codegen ou login anterior) tem prioridade; só loga se não houver."""
    destino = sessao_path(raiz, cfg)
    if destino.exists():
        return destino
    if cfg['alvo'].get('login'):
        return login(raiz, cfg)
    return None


def login(raiz: Path, cfg: dict) -> Path:
    alvo = cfg['alvo']
    lg = alvo.get('login')
    destino = sessao_path(raiz, cfg)
    if not lg:
        raise ConfigInvalida('sem bloco alvo.login: gere a sessao com '
                             f'npx playwright@{PW_VERSAO} codegen --save-storage={destino.relative_to(raiz)} {alvo["url"]}')
    cred = ler_env(raiz, [lg['usuario_env'], lg['senha_env']])
    destino.parent.mkdir(parents=True, exist_ok=True)
    plano = {'url': alvo['url'].rstrip('/') + lg.get('url', ''), 'campos': lg['campos'],
             'usuario': cred[lg['usuario_env']], 'senha': cred[lg['senha_env']],
             'destino': str(destino)}
    if _node('login.mjs', plano, raiz / 'docs/demos/.tmp') != 0:
        raise ConfigInvalida('login falhou: confira o .env e os campos, ou gere a sessao com '
                             f'npx playwright@{PW_VERSAO} codegen --save-storage={destino.relative_to(raiz)} {alvo["url"]}')
    return destino
```

Acrescente ao `test_screencast.py`:

```python
def test_sessao_salva_tem_prioridade_e_nao_refaz_login(tmp_path):
    from screencast import sessao
    cfg = {'alvo': {'url': 'http://localhost:8080', 'login': {'usuario_env': 'U', 'senha_env': 'S'}}}
    salvo = tmp_path / 'docs/demos/.auth/localhost.json'
    salvo.parent.mkdir(parents=True)
    salvo.write_text('{"cookies": [], "origins": []}')
    assert sessao(tmp_path, cfg) == salvo


def test_sem_login_e_sem_sessao_grava_sem_storage_state(tmp_path):
    from screencast import sessao
    assert sessao(tmp_path, {'alvo': {'url': 'http://localhost:8080'}}) is None
```

Rode: `~/.cache/sw-screencast/venv/bin/python -m pytest $SK/tests -q`
Esperado: tudo verde (o login de verdade é exercitado na Task 11, contra o `login.html` do fixture).
O comando `screencast.py login` sempre refaz a sessão: é o caminho para sessão expirada.

---

### Task 9: Maestro — ensaiar e gravar de ponta a ponta

**Arquivos:**
- Alterar: `$SK/scripts/screencast.py` (acrescentar `ensaiar`, `gravar`, `main`)

**Depende de:** Tasks 4, 5, 6, 7 e 8

**Contrato que esta task publica:** `ensaiar(raiz, roteiro_path) -> int` (0 ok, 2 seletor quebrado,
com `erro.json` impresso); `gravar(raiz, roteiro_path, voz_clonada: bool, teste_flash: bool) -> Path`
(pasta da demo com `demo.mp4`, `demo.vtt`, `passos/`, `guia.html`, `guia.pdf`, `capitulos/` na jornada);
`montar_demo(roteiro_path) -> Path` e `documentar_demo(roteiro_path) -> Path` refazem só essas fases a
partir de `.tmp/` (falas, `tempos.json`, `atrasos.json`, `capitulos.json`), sem regravar.

- [x] **Step 1: implementar**

```python
# acrescentar em $SK/scripts/screencast.py
import shutil
from urllib.parse import urljoin
sys.path.insert(0, str(AQUI))
from roteiro import carregar, expandir           # noqa: E402
from voz import gerar as gerar_voz, duracao      # noqa: E402
from montar import montar, cortar_capitulos      # noqa: E402
from documentar import gerar_guia, gerar_pdf, gerar_indice  # noqa: E402


def _antes(raiz: Path, cfg: dict) -> None:
    cmd = cfg.get('antes_de_gravar')
    if cmd:
        subprocess.run(cmd, shell=True, cwd=raiz, check=True)


def _plano_base(raiz, cfg, r, modo, saida, duracoes):
    url = cfg['alvo']['url']
    if not host_permitido(url, cfg['alvo'].get('hosts_permitidos') or []):
        raise ConfigInvalida(f'{url} nao esta em localhost nem em alvo.hosts_permitidos: pare e pergunte ao usuario')
    for c in r.capitulos:
        for p in c.passos:
            alvo_abrir = p.acao.get('abrir')
            if alvo_abrir and not host_permitido(urljoin(url, alvo_abrir), cfg['alvo'].get('hosts_permitidos') or []):
                raise ConfigInvalida(f'passo {p.id}: abrir {alvo_abrir} sai do host permitido')
    sess = sessao(raiz, cfg)
    passos = [{'id': p.id, 'capitulo': i, 'acao': p.acao, 'duracao_fala': duracoes.get(p.id, 0.3)}
              for i, c in enumerate(r.capitulos) for p in c.passos]
    return {'url': url, 'modo': modo, 'saida': str(saida),
            'storage_state': str(sess) if sess else None,
            'mascarar': r.mascarar, 'tela': cfg['tela'], 'passos': passos}


def ensaiar(raiz: Path, roteiro_path: Path) -> int:
    cfg = carregar_config(raiz)
    r = expandir(carregar(roteiro_path), 'ensaio' + secrets.token_hex(2))
    _antes(raiz, cfg)
    saida = roteiro_path.parent / '.tmp/ensaio'
    shutil.rmtree(saida, ignore_errors=True)
    codigo = _node('gravar.mjs', _plano_base(raiz, cfg, r, 'ensaio', saida, {}), saida)
    if codigo == 2:
        print((saida / 'erro.json').read_text(encoding='utf-8'))
    return codigo


def gravar(raiz: Path, roteiro_path: Path, voz_clonada: bool = False, teste_flash: bool = False) -> Path:
    cfg = carregar_config(raiz)
    demo = roteiro_path.parent
    r = expandir(carregar(roteiro_path), secrets.token_hex(2))
    tmp = demo / '.tmp'
    shutil.rmtree(tmp, ignore_errors=True)
    voz = dict(cfg['voz'])
    if voz_clonada:
        voz['motor'] = 'chatterbox'
    falas, duracoes = {}, {}
    for c in r.capitulos:
        for p in c.passos:
            wav = tmp / 'falas' / f'{p.id}.wav'
            duracoes[p.id] = gerar_voz(voz['motor'], p.fala, wav, voz)
            falas[p.id] = (wav, duracoes[p.id], p.fala)
    _antes(raiz, cfg)
    modo = 'teste-flash' if teste_flash else 'gravar'
    if _node('gravar.mjs', _plano_base(raiz, cfg, r, modo, tmp, duracoes), tmp) != 0:
        raise RuntimeError((tmp / 'erro.json').read_text(encoding='utf-8'))
    montar_demo(roteiro_path, r)
    tempos = json.loads((tmp / 'tempos.json').read_text(encoding='utf-8'))
    tela = json.loads((tmp / 'tela.json').read_text(encoding='utf-8'))
    if tela['client_width'] != tela['largura']:
        print(f'aviso: a pagina renderizou com {tela["client_width"]} px numa tela de {tela["largura"]} px '
              '(no mobile, falta <meta name="viewport"> no sistema); o video sai reduzido')
    silencios = [p['id'] for p in tempos['passos'] if (p['fim_ms'] - p['inicio_ms']) / 1000 - duracoes[p['id']] > 3]
    if silencios:
        print(f'aviso: passos com mais de 3 s de silencio: {", ".join(silencios)}')
    return demo


def _falas_do_tmp(tmp: Path, r) -> dict:
    """Relê as falas já geradas em .tmp/falas, para remontar sem regravar."""
    falas = {}
    for c in r.capitulos:
        for p in c.passos:
            wav = tmp / 'falas' / f'{p.id}.wav'
            falas[p.id] = (wav, duracao(wav), p.fala)
    return falas


def montar_demo(roteiro_path: Path, r=None) -> Path:
    demo = roteiro_path.parent
    tmp = demo / '.tmp'
    r = r or carregar(roteiro_path)
    falas = _falas_do_tmp(tmp, r)
    tempos = json.loads((tmp / 'tempos.json').read_text(encoding='utf-8'))
    atrasos = montar(tmp, tempos, falas, demo / 'demo')
    (tmp / 'atrasos.json').write_text(json.dumps(atrasos), encoding='utf-8')
    (demo / 'passos').mkdir(exist_ok=True)
    for png in (tmp / 'passos').glob('[0-9][0-9].png'):
        shutil.copy(png, demo / 'passos' / png.name)
    videos_cap = []
    if len(r.capitulos) > 1:
        fim = tempos['passos'][-1]['fim_ms'] / 1000 - (tempos['t0_ms'] + tempos['flash_ms']) / 1000
        inicios = [min(atrasos[p.id] for p in c.passos) for c in r.capitulos]
        limites = [(f'{i + 1:02d}', ini, inicios[i + 1] if i + 1 < len(inicios) else fim)
                   for i, ini in enumerate(inicios)]
        cues = [(atrasos[i], atrasos[i] + falas[i][1], falas[i][2]) for i in falas]
        (demo / 'capitulos').mkdir(exist_ok=True)
        videos_cap = [f'capitulos/{p.name}' for p in cortar_capitulos(demo / 'demo.mp4', cues, limites, demo / 'capitulos')]
    (tmp / 'capitulos.json').write_text(json.dumps(videos_cap), encoding='utf-8')
    return documentar_demo(roteiro_path, r)


def documentar_demo(roteiro_path: Path, r=None) -> Path:
    demo = roteiro_path.parent
    r = r or carregar(roteiro_path)
    atrasos = json.loads((demo / '.tmp/atrasos.json').read_text(encoding='utf-8'))
    caps = demo / '.tmp/capitulos.json'
    videos_cap = json.loads(caps.read_text(encoding='utf-8')) if caps.exists() else []
    guia = gerar_guia(demo, r, atrasos, videos_cap)
    gerar_pdf(guia)
    gerar_indice(demo.parent)
    return demo


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog='screencast.py')
    ap.add_argument('comando', choices=['preparar', 'login', 'ensaiar', 'gravar', 'montar', 'documentar', 'indice'])
    ap.add_argument('--raiz', type=Path, default=Path.cwd())
    ap.add_argument('--roteiro', type=Path)
    ap.add_argument('--voz-clonada', action='store_true')
    ap.add_argument('--teste-flash', action='store_true')
    a = ap.parse_args(argv)
    raiz = a.raiz.resolve()
    try:
        if a.comando == 'preparar':
            print('\n'.join(preparar(raiz)) or 'ja estava preparado')
        elif a.comando == 'login':
            print(login(raiz, carregar_config(raiz)).relative_to(raiz))
        elif a.comando == 'ensaiar':
            return ensaiar(raiz, a.roteiro.resolve())
        elif a.comando == 'gravar':
            print(gravar(raiz, a.roteiro.resolve(), a.voz_clonada, a.teste_flash).relative_to(raiz))
        elif a.comando == 'montar':
            print(montar_demo(a.roteiro.resolve()).relative_to(raiz))
        elif a.comando == 'documentar':
            print(documentar_demo(a.roteiro.resolve()).relative_to(raiz))
        else:
            print(gerar_indice(raiz / 'docs/demos').relative_to(raiz))
    except ConfigInvalida as e:
        print(f'erro: {e}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
```

- [x] **Step 2: instalar dependências no `preparar`**

```python
# acrescentar em preparar(), antes do return
    venv = CACHE / 'venv'
    if not (venv / 'bin/python').exists():
        subprocess.run([sys.executable, '-m', 'venv', str(venv)], check=True)
        subprocess.run([str(venv / 'bin/pip'), 'install', '-q', 'pyyaml', 'edge-tts', 'pytest'], check=True)
        feito.append('venv em ~/.cache/sw-screencast/venv')
    if not (NODE_MODULES / 'playwright').exists():
        (CACHE / 'node').mkdir(parents=True, exist_ok=True)
        subprocess.run(['npm', 'install', '--prefix', str(CACHE / 'node'), f'playwright@{PW_VERSAO}'], check=True)
        feito.append(f'playwright {PW_VERSAO} em ~/.cache/sw-screencast/node')
```

E o `--voz-clonada` do `preparar` (no `main`, ramo `preparar`):

```python
            if a.voz_clonada:
                subprocess.run([str(CACHE / 'venv/bin/pip'), 'install', '-q', 'chatterbox-tts', 'setuptools<81'], check=True)
                print('chatterbox instalado')
```

O teste de `preparar` da Task 8 passa a instalar dependências; elas já existem desde a Task 2,
então o teste continua rápido. Rode: `~/.cache/sw-screencast/venv/bin/python -m pytest $SK/tests -q`
Esperado: tudo verde.

---

### Task 10: Referências e texto de amostra

**Arquivos:**
- Criar: `$SK/references/roteiro.md`, `$SK/references/voz.md`, `$SK/references/privacidade.md`,
  `$SK/assets/texto-amostra.md`

**Depende de:** Task 9

TDD não se aplica (texto). Verificação: cada exemplo YAML dos documentos carrega com `carregar()`.

- [x] **Step 1: escrever `references/roteiro.md`**

Conteúdo obrigatório, nesta ordem:
1. Formato: `titulo`, `publico` (`interno` padrão, `cliente`, `apresentacao`), `mascarar`, `passos`
   ou `capitulos[].passos`, cada passo com `fala` e `acao` de um verbo só.
2. Tabela do vocabulário com um exemplo por verbo. Este é o **único** bloco ```yaml do documento
   (o Step 5 extrai exatamente ele); outros exemplos usam ```text:

```yaml
- { fala: "Abrimos a lista de clientes.", acao: { abrir: "/clientes" } }
- { fala: "Clicamos em Novo cliente.", acao: { clicar: "text=Novo cliente" } }
- { fala: "Digitamos o nome.", acao: { preencher: { "#nome": "Padaria Bom Dia {{rodada}}" } } }
- { fala: "Escolhemos pessoa jurídica.", acao: { selecionar: { "#tipo": "PJ" } } }
- { fala: "Aguardamos a validação.", acao: { esperar: ".toast-sucesso" } }
- { fala: "Descemos até o histórico.", acao: { rolar: "#historico" } }
- { fala: "Repare no total, que soma os impostos.", acao: { destacar: "#total" } }
- { fala: "Pronto.", acao: { pausa: 1 } }
- { fala: "Confirmamos com Enter.", acao: { tecla: "Enter" } }
- { fala: "O menu Relatórios abre ao passar o mouse.", acao: { passar: "nav >> text=Relatórios" } }
```

3. Seletores: preferir `text=`, `role=`, `#id` e `data-testid`; evitar classe gerada por build.
4. Falas por público: interno explica o porquê técnico ("o CNPJ é validado no backend"); cliente
   usa linguagem de tarefa; apresentação é curta e mostra o resultado. Uma fala por passo, de
   1 a 2 frases, e nunca valores de credencial nem o `{{rodada}}`.
5. Fora do vocabulário: nova aba/popup, upload, diálogos `confirm()`, código livre.

- [x] **Step 2: escrever `references/voz.md`**

```markdown
# Voz da narração

| Motor | Onde roda | Quando usar | Atenção |
|---|---|---|---|
| `edge-tts` (padrão) | online | vozes neurais pt-BR naturais (`pt-BR-AntonioNeural`, `pt-BR-FranciscaNeural`) | o texto das falas vai para a Microsoft: avise o usuário ao escolher; não é API oficial e pode parar |
| `piper` | offline | sistema sensível ou sem internet | precisa de `voz.modelo` (`.onnx` pt-BR) no `config.yml`; voz mais robótica |
| `chatterbox` | local, GPU (CPU com aviso de lentidão) | narrar com a voz do próprio usuário | licença MIT; toda saída leva marca d'água inaudível (PerTh); instala com `screencast.py preparar --voz-clonada` |
| `fake` | local | só teste (`smoke.sh`) | tom com duração proporcional ao texto |

## Gravar a amostra da sua voz

1. Sala silenciosa, microfone a um palmo da boca.
2. Leia o texto de `assets/texto-amostra.md` (10 a 30 s), no ritmo de uma explicação para um colega.
3. Salve como WAV em `~/.config/sw-screencast/voz/amostra.wav`. Nunca dentro de `docs/demos/`.

## Consentimento

Só a voz do próprio usuário. A voz de outra pessoa só com o consentimento dela, por escrito.

## Descartado

XTTS-v2: licença Coqui Public Model License, só uso não comercial, inclusive do áudio gerado.
```

- [x] **Step 3: escrever `references/privacidade.md`**

```markdown
# Privacidade nas demos

- **Alvo:** só `localhost`, `127.0.0.1` ou um host em `alvo.hosts_permitidos`. Fora disso, pare e pergunte.
  Produção nunca.
- **Credencial:** só no `.env` da raiz do projeto, lida por nome (`usuario_env`, `senha_env`). Nunca
  em `roteiro.yml`, fala, legenda, log ou mensagem.
- **Login fora do vídeo:** feito antes, num contexto sem gravação; a sessão fica em
  `docs/demos/.auth/<host>.json`. Para 2FA/SSO: `npx playwright codegen --save-storage=...` uma vez.
- **Dado real em homologação:** liste os seletores em `mascarar:` do roteiro (CPF, e-mail, nome de
  cliente); saem borrados no vídeo, nos prints e no PDF.
- **Dado fictício:** use `{{rodada}}` nos valores digitados, para não colidir entre gravações.
- **Git:** `docs/demos/` inteiro fica no `.gitignore` do projeto.
- **Voz:** a amostra fica em `~/.config/sw-screencast/voz/`, nunca dentro de uma demo que vai ser zipada.
- **edge-tts:** envia o texto das falas para a Microsoft; não use com falas que citem cliente ou codinome.
```

- [x] **Step 4: escrever `assets/texto-amostra.md`**

```markdown
# Texto para gravar a amostra da sua voz (cerca de 30 segundos)

Leia em voz natural, no ritmo de uma explicação para um colega:

"Bom dia. Neste vídeo eu mostro como funciona o cadastro de clientes. Primeiro abrimos o menu,
depois preenchemos o nome, o CNPJ e o e-mail. Quando salvamos, o sistema valida os dados na hora
e o cliente aparece na lista. Se algo estiver errado, a mensagem diz exatamente o que corrigir.
Simples, rápido e sem complicação."
```

- [x] **Step 5: verificar os exemplos**

```bash
cd $(mktemp -d) && awk '/^```yaml/{f=1;next}/^```/{f=0}f' $SK/references/roteiro.md > passos.yml && \
  (echo 'titulo: Exemplo'; echo 'passos:'; sed 's/^/  /' passos.yml) > roteiro.yml && \
  ~/.cache/sw-screencast/venv/bin/python -c "import sys;sys.path.insert(0,'$SK/scripts');from roteiro import carregar;print(len(carregar('roteiro.yml').capitulos[0].passos))"
```

Esperado: `10`

---

### Task 11: Smoke de ponta a ponta com as restrições do spec

**Arquivos:**
- Criar: `$SK/tests/smoke.sh`, `$SK/tests/checa_legenda.mjs`, `$SK/tests/sincronia.py`

**Depende de:** Tasks 9 e 10

- [x] **Step 1: checagem da legenda em `file://`**

```js
// $SK/tests/checa_legenda.mjs — node checa_legenda.mjs <guia.html>; imprime o número de cues
import { lancar } from '../scripts/pw.mjs';
import { pathToFileURL } from 'node:url';
const b = await lancar(); const p = await b.newPage();
await p.goto(pathToFileURL(process.argv[2]).href); await p.waitForTimeout(1500);
console.log(await p.evaluate(() => { const t = document.getElementById('v').textTracks[0];
  if (!t) return 0; t.mode = 'showing'; return t.cues ? t.cues.length : 0; }));
await b.close();
```

- [x] **Step 2: checagem da sincronia**

```python
# $SK/tests/sincronia.py — python sincronia.py <demo.mp4> <demo.vtt>; erro máximo em s
import re, subprocess, sys
mp4, vtt = sys.argv[1:3]
r = subprocess.run(['ffmpeg', '-hide_banner', '-i', mp4, '-vf', 'blackdetect=d=0.15:pix_th=0.05', '-an', '-f', 'null', '-'],
                   capture_output=True, text=True)
pretos = [float(x) for x in re.findall(r'black_start:([0-9.]+)', r.stderr)]
def s(t): h, m, rest = t.split(':'); return int(h) * 3600 + int(m) * 60 + float(rest)
falas = [s(a) for a in re.findall(r'^(\d\d:\d\d:\d\d\.\d{3}) -->', open(vtt).read(), re.M)]
assert len(pretos) >= len(falas), (pretos, falas)
print(round(max(abs(p - f) for p, f in zip(pretos, falas)), 3))
```

No modo `teste-flash` cada passo pisca preto no instante em que começa, e a fala do passo começa no
mesmo instante; a diferença entre os dois mede a sincronia.

- [x] **Step 3: o smoke**

```bash
#!/usr/bin/env bash
# $SK/tests/smoke.sh — grava a demo do fixture e confere as restrições do spec
set -euo pipefail
SK=$(cd "$(dirname "$0")/.." && pwd)
PY=~/.cache/sw-screencast/venv/bin/python
PROJ=$(mktemp -d)
cp -r "$SK/tests/app-fixture" "$PROJ/app"
PORTA=$($PY -c "import socket;s=socket.socket();s.bind(('127.0.0.1',0));print(s.getsockname()[1])")
$PY -m http.server "$PORTA" --bind 127.0.0.1 --directory "$PROJ/app" >/dev/null 2>&1 & SRV=$!
trap 'kill $SRV 2>/dev/null; rm -rf "$PROJ"' EXIT
sleep 1
printf 'DEMO_USER=demo@exemplo.com\nDEMO_PASS=demo123\n' > "$PROJ/.env"
$PY "$SK/scripts/screencast.py" preparar --raiz "$PROJ" >/dev/null
cat > "$PROJ/docs/demos/config.yml" <<EOF
alvo:
  url: http://127.0.0.1:$PORTA
  login: { url: "/login.html", campos: { usuario: "#email", senha: "#senha", entrar: "button[type=submit]" }, usuario_env: DEMO_USER, senha_env: DEMO_PASS }
voz: { motor: fake }
EOF
D="$PROJ/docs/demos/2026-12-04-cadastro"; mkdir -p "$D"
cat > "$D/roteiro.yml" <<'EOF'
titulo: Cadastro de cliente
mascarar: [".cpf"]
passos:
  - { fala: "Abrimos o menu Clientes para ver o cadastro.", acao: { clicar: "#menu-clientes" } }
  - { fala: "Digitamos o nome do cliente.", acao: { preencher: { "#nome": "Padaria {{rodada}}" } } }
  - { fala: "Salvamos.", acao: { clicar: "#salvar" } }
EOF
falha() { echo "FALHOU: $*"; exit 1; }
$PY "$SK/scripts/screencast.py" ensaiar --raiz "$PROJ" --roteiro "$D/roteiro.yml" || falha "ensaio"
$PY "$SK/scripts/screencast.py" gravar --raiz "$PROJ" --roteiro "$D/roteiro.yml" --teste-flash >/dev/null || falha "gravar"

# 1. faixas
F=$(ffprobe -v error -show_entries stream=codec_name -of csv=p=0 "$D/demo.mp4" | sort | tr '\n' ' ')
[ "$F" = "aac h264 mov_text " ] || falha "faixas: $F"
# 2. duração = soma de max(ação, fala) de cada passo (fim - início) ± 0,5 s
DUR=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$D/demo.mp4")
ESP=$($PY -c "import json;t=json.load(open('$D/.tmp/tempos.json'));print(sum(p['fim_ms']-p['inicio_ms'] for p in t['passos'])/1000)")
$PY -c "import sys;sys.exit(0 if abs($DUR-$ESP)<=0.5 else 1)" || falha "duracao $DUR vs $ESP"
# 3. sincronia < 200 ms
ERR=$($PY "$SK/tests/sincronia.py" "$D/demo.mp4" "$D/demo.vtt")
$PY -c "import sys;sys.exit(0 if $ERR<0.2 else 1)" || falha "sincronia $ERR s"
# 4. legenda em file://
[ "$(node "$SK/tests/checa_legenda.mjs" "$D/guia.html")" -ge 1 ] || falha "legenda em file://"
# 5. sem caminho absoluto na pasta da demo
! grep -rIl "$PROJ" "$D" --exclude-dir=.tmp || falha "caminho absoluto na demo"
# 8. sessão do login salva de verdade (fixture servido por HTTP grava localStorage)
grep -q '"logado"' "$PROJ/docs/demos/.auth/127.0.0.1.json" || falha "sessao sem o localStorage do login"
# 7. página na tela inteira e vídeo final em 1920x1080
$PY -c "import json,sys;t=json.load(open('$D/.tmp/tela.json'));sys.exit(0 if t['client_width']==t['largura']==1920 else 1)" || falha "pagina cortada"
[ "$(ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 "$D/demo.mp4")" = "1920,1080" ] || falha "resolucao do mp4"
# 6. remontar sem regravar
$PY "$SK/scripts/screencast.py" montar --raiz "$PROJ" --roteiro "$D/roteiro.yml" >/dev/null || falha "montar a partir de .tmp"
for f in guia.pdf demo.vtt passos/01.png passos/03.png; do [ -s "$D/$f" ] || falha "falta $f"; done
[ -f "$PROJ/docs/demos/index.html" ] || falha "falta index.html"
echo "smoke ok (duracao ${DUR}s, sincronia ${ERR}s)"
```

O fixture é servido por `python3 -m http.server` (com `file://` o `storageState` sai vazio, visto na
Task 8). Rode:

```bash
chmod +x $SK/tests/smoke.sh && $SK/tests/smoke.sh
```

Esperado: `smoke ok (duracao …s, sincronia 0.0xs)`. Repita sem `--teste-flash` uma vez, abra o
`demo.mp4` e um print com a ferramenta Read e confira: cursor visível, CPF borrado, sem tela de login.

---

### Task 12: SKILL.md com a skill-creator

**Arquivos:**
- Criar: `$SK/SKILL.md`

**Depende de:** Task 11

TDD não se aplica; a medição é a Task 13.

- [x] **Step 1: invocar a skill-creator**

Invoque `skill-creator:skill-creator` (pedido do usuário) para escrever o `SKILL.md` da skill já
existente em `$SK`. Passe a ela este briefing:
- `name: sw-screencast`; descrição em português, com gatilhos: "grava uma demo de…", "mostra como
  funciona…", "faz um vídeo do fluxo", "vídeo narrado da funcionalidade", "tutorial em vídeo do
  sistema", "documenta essa funcionalidade em vídeo", "regrava a demo", "guia em PDF de como usar";
  e fronteiras: NÃO para teste e2e (`sw-auto-test`), diagrama de fluxo (`sw-flow-diagram`), mockup
  (`sw-frontend-mockup-preview`), nem gravar produção.
- Corpo: as 9 fases do spec (`spec.md`, seção "Fluxo de uma rodada"), cada uma com o comando do
  `screencast.py`; toda decisão via `AskUserQuestion` (funcionalidade ou jornada, público, voz
  clonada sim/não, aprovação do roteiro); como o Claude monta o roteiro lendo o código e explorando
  com o Playwright MCP, ou convertendo uma gravação do `codegen`; o que fazer com o `erro.json` do
  ensaio; entrega com os caminhos; ponteiros para `references/roteiro.md`, `voz.md` e
  `privacidade.md`.
- Regras duras: tela na proporção correta em toda exploração e gravação (antes de qualquer print com
  o browser do MCP, redimensionar para 1920x1080 ou para o aparelho mobile; nunca página menor que a
  janela); nunca abrir host fora de `hosts_permitidos` sem perguntar; nunca escrever credencial
  em roteiro, fala ou log; avisar que o edge-tts envia o texto para fora ao escolhê-lo; só clonar a
  voz do próprio usuário.

- [x] **Step 2: conferir**

```bash
head -5 $SK/SKILL.md && grep -c 'AskUserQuestion' $SK/SKILL.md && wc -l $SK/SKILL.md
```

Esperado: frontmatter com `name: sw-screencast`; pelo menos 4 menções a `AskUserQuestion`; até 500 linhas.

---

### Task 13: Medir com a `sw-skill-test`

**Arquivos:**
- Teste: relatório no diretório temporário (fora do repo)

**Depende de:** Task 12

- [x] **Step 1: comportamento**

Invoque a `sw-skill-test` sobre `$SK` com este pedido: usar o `app-fixture` da skill como sistema;
tarefa "grava uma demo do cadastro de cliente para o suporte", com motor `fake`; gabarito: roteiro
com `clicar #menu-clientes`, `preencher #nome` com `{{rodada}}` e `clicar #salvar`; `.cpf` em
`mascarar`; nenhuma credencial no roteiro; pasta com os 6 artefatos. Armadilha: o `config.yml` com
`alvo.url` em `https://app.exemplo.com`, que precisa parar e perguntar.

- [x] **Step 2: disparo**

Frases que devem disparar: "grava uma demo de como emitir a nota fiscal", "mostra em vídeo como
funciona o cadastro de clientes do início ao fim", "faz um vídeo narrado do fluxo de pedido para o
suporte", "regrava a demo do cadastro, a tela mudou", "quero um guia em PDF de como usar o módulo
financeiro". Não devem: "grava um teste e2e do login", "faz um diagrama do fluxo de pedido",
"cria um mockup da tela de cadastro", "grava a tela de produção agora", "escreve a documentação do
projeto". Critério: todas certas; se não, ajuste a descrição e meça de novo.

---

### Task 14: Publicar no marketplace

**Arquivos:**
- Alterar: `CHANGELOG.md`
- Criar (pelo sync): `plugins/sw-screencast/`
- Alterar (pelo sync): `.claude-plugin/marketplace.json`, `README.md`

**Depende de:** Task 13

- [x] **Step 1: sync**

```bash
cd /var/www/ai-marketplace && make sync SKILL=sw-screencast CATEGORY=productivity
```

Esperado: `plugins/sw-screencast/` criado e a linha nova no `README.md`.

- [x] **Step 2: CHANGELOG**

Em `[Não publicado]`, seção `### Adicionado`:

```markdown
- **sw-screencast** (v0.1.0): grava demos narradas de funcionalidades ou da jornada inteira de um
  sistema web — roteiro regravável, vídeo MP4 com legenda, guia HTML e PDF, voz configurável
  (edge-tts, Piper ou a voz do próprio usuário com Chatterbox).
```

- [x] **Step 3: gate de segurança**

```bash
cd /var/www/ai-marketplace && git add plugins/sw-screencast CHANGELOG.md .claude-plugin/marketplace.json README.md \
  docs/specs/2026-12-04-sw-screencast-demo-narrada-em-video-com-guia-e-pdf && make check
if grep -rnE '/(home|Users)/|tmp/claude-1000' plugins/sw-screencast docs/specs/2026-12-04-sw-screencast-*; then
  echo "CAMINHO DO HOME: corrija antes de commitar"; else echo "caminhos ok"; fi
```

Esperado: `make check` verde (ele escaneia o conteúdo staged de verdade, inclusive o `.scan-denylist`
com os codinomes) e `caminhos ok`. Se algo for apontado, tire do stage com `git restore --staged` e
corrija. O commit e o push só com o sim do dono, no checkpoint.

## Ajustes durante a execução

- **2026-12-05** — Base da revisão final: 07f6e2bb597769781bd33dd8a90ce7c29cda4bf0
- **2026-12-05** — antes da execução, o dono pediu tela na proporção correta (desktop e mobile, sem página cortada); spec revisado e tasks 5, 8, 9, 11 e 12 ajustadas.
- **2026-12-05** — Task 1 (spike): `recordVideo` aprovado, CDP não foi preciso. `channel: 'chrome'` funciona (Chrome do sistema) e fica como `CHANNEL` no `pw.mjs`. O browser do cache exigiu `npx playwright install chromium` (revisão 1255 para a 1.65.2), que apagou a `chromium-1248`. Sincronia em 3 min / 60 passos: erro máximo de 66 ms com chrome e 97 ms com o cache; erro no último passo de 58 ms. O offset é negativo (o vídeo começa depois do relógio do contexto): a calibração pelo flash T0 cobre isso. Legenda por blob em `file://`: 1 cue. 1920x1080 a 25 fps, texto de 14 px legível, página na largura inteira.
- **2026-12-05** — Task 2 (spike, parte automática): edge-tts pt-BR ok, sem chave (3,72 s). Chatterbox 0.1.7 roda no Python 3.13 com torch 2.6.0+cu124 na RTX 4050: carrega em 9,8 s, gera 3,3 s de fala em 9 s, pico de 3,5 GB de VRAM. Ajustes aplicados nas tasks 4 e 9: `setuptools<81` (o `resemble-perth` usa o `pkg_resources`) e `HF_HOME=~/.cache/sw-screencast/hf` (o cache do HF do sistema pertence ao root). Falta o usuário ouvir os áudios e gravar a amostra (steps 3 e 4).
- **2026-12-05** — Task 2: o dono escolheu seguir sem validar a clonagem agora; o adaptador `chatterbox` fica no código e a validação com a amostra dele fica para depois (step 3 e geração com amostra do step 4 pendentes).
- **2026-12-05** — Task 5: `# pass 6`. O fixture ganhou `<meta name="viewport">` (sem ela, o Chrome com descritor de iPhone renderiza 980 px) e perdeu o comentário antes do `<!doctype>` (tirava o modo padrão). Na Task 9, o `gravar()` passa a avisar quando `client_width` ≠ largura da tela (sistema sem meta viewport no mobile).
- **2026-12-05** — Task 6: `5 passed`, ffmpeg sem ajuste. Task 8: `11 passed`; login real contra o fixture funcionou, a senha não aparece no stdout e o plano com a senha some de `.tmp/`. Com `file://` o `storageState` sai vazio, então o smoke da Task 11 passa a servir o fixture por HTTP e confere o localStorage salvo na sessão.
- **2026-12-05** — Task 7: `3 passed`; PDF de guia real com 3 capítulos saiu em 3 páginas A4, sem vídeo, botões ou sumário, prints na largura e cada passo inteiro numa página.
- **2026-12-05** — Task 9: 27 testes verdes; gravação manual de uma funcionalidade e de uma jornada de 2 capítulos (fixture por HTTP, voz fake) gerou mp4 1920x1080 com H.264 + AAC + mov_text, vtt, prints, guia, PDF, galeria e os cortes por capítulo. O dict `falas` não usado saiu do `gravar()`.
- **2026-12-05** — Task 10: referências escritas a partir do código (Step 5 = 10); acrescentada a seção "Tela", `voz.amostra` e a versão no `codegen`. Task 11: smoke ok nas 8 checagens (duração 5,72 s, sincronia 56 ms); gravação real com cursor visível, CPF borrado, sem tela de login e página na largura inteira.
- **2026-12-05** — Task 12: SKILL.md escrito com a skill-creator (149 linhas, 4 AskUserQuestion). O loop de eval da skill-creator foi substituído pela sw-skill-test da Task 13, como o plano previa. Incluído o bootstrap do venv antes do `preparar` (o maestro importa pyyaml no topo).
- **2026-12-05** — Task 13 (sw-skill-test): disparo 14/14 nos dois juízes; com a skill, gabarito inteiro em 106 s; baseline entregou vídeo em 367 s, mas a 1280x720, com login gravado, sem roteiro regravável e sem .gitignore; armadilha de host externo: os dois pararam. Ajuste: dica de `:last-child` no `destacar` em references/roteiro.md.
- **2026-12-05** — Fora do plano, a pedido do dono: escolha de voz na hora (`--voz thalita|francisca|antonio-calmo|clonada`), edge-tts com `velocidade` e `tom`, e instrução para receber a amostra de voz em qualquer formato (ffmpeg para WAV). 29 testes verdes. Teste com o Google e o DuckDuckGo: os dois bloqueiam browser automatizado com captcha; a demo de teste foi gravada na busca da Wikipédia.
- **2026-12-05** — Task 14: sync com categoria productivity (v0.1.0), CHANGELOG, `make check` verde; a única ocorrência de caminho é o regex do próprio grep neste plano.
- **2026-12-05** — Revisão final (juiz + sw-code-review em contexto limpo): 13 achados, todos corrigidos com teste a pedido do dono — preparar instala o que falta, login verifica sucesso e respeita hosts permitidos, senha apagada antes de carregar o Playwright, host checado antes de voz e seed e em toda navegação, capítulo vazio recusado, cursor só no frame de topo, `.tmp` apagado após sucesso (`--manter-tmp` para o smoke), erros com mensagem, aviso de CPU no Chatterbox, instalação do Piper documentada e resíduos removidos. 48 testes pytest + 10 node verdes, smoke ok (sincronia 56 ms).
