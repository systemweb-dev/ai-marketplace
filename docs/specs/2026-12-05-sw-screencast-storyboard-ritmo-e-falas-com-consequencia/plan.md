# Plano de implementação — sw-screencast: storyboard, ritmo e falas com consequência

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** antes de gravar, mostrar no chat um storyboard com prints reais e tempos, ajustar o ritmo das falas e narrar o que cada ação faz e onde afeta o sistema.

**Arquitetura:** um módulo novo `scripts/storyboard.py` (cache de voz, ritmo, páginas e PNG) chamado por um subcomando `storyboard` do maestro, que roda o ensaio existente. O `gravar` passa a ler as vozes do mesmo cache, então o gravado é o aprovado. O resto é texto no `SKILL.md` e no `references/roteiro.md`.

**Stack:** Python 3 (venv `~/.cache/sw-screencast/venv`, pytest), Node 24 + Playwright 1.65.2 (`scripts/pw.mjs`), ffprobe.

`$SK` = `~/.claude/skills/sw-screencast` · `$PY` = `~/.cache/sw-screencast/venv/bin/python`

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| storyboard legível no celular (PNG 1600 px, até 8 quadros) | Task 2 step 1 (8 por página) + Task 6 step 3 (largura do PNG no smoke) |
| gravado = aprovado | Task 2 (cache não regera) + Task 6 step 3 (smoke: `gravar` não cria voz em `.vozes`) |
| sem caminho do home na demo | Task 6 step 3 (grep em `.vozes`, `ritmo.json`, PNGs) |
| holofote com balão no DOM durante o `destacar` e removido depois | Task 7 step 1 (`tests/holofote.test.mjs`) |
| `falada('CNPJ R$ 12,50')` = `'cê ene pê jota doze reais e cinquenta centavos'` | Task 8 step 1 (`tests/test_pronuncia.py`) |
| galeria com fluxo completo, módulos e atualizações a partir do `demos.json` | Task 9 step 1 (`tests/test_catalogo.py`) |
| demo só com vídeo aparece na galeria com link para `demo.mp4` | Task 10 step 1 |

---

### Task 1: Spike — a duração da voz se repete para o mesmo texto?

**Arquivos:**
- Criar: `$TMP/spike_voz.py` (descartável, não vai para a skill; `$TMP=$(mktemp -d)`)

**Depende de:** nada

Deu certo se a mesma fala, gerada 3× na mesma voz, varia no máximo 50 ms. Se não der, o plano não muda: o `gravar` reaproveita o **mesmo arquivo** do cache, então o ritmo aprovado continua igual; só se registra em "Ajustes" que regerar uma fala pode mudar o tempo dela.

- [x] **Step 1: escrever o spike**

```python
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path.home() / '.claude/skills/sw-screencast/scripts'))
from voz import gerar

FALA = 'Ao salvar, o cliente já aparece em Vendas, Novo pedido, pronto para ser escolhido.'
OUT = Path(tempfile.mkdtemp())
for nome in ('pt-BR-ThalitaMultilingualNeural', 'pt-BR-AntonioNeural'):
    ds = [gerar('edge-tts', FALA, OUT / f'{nome}-{i}.wav', {'nome': nome}) for i in range(3)]
    print(nome, [round(d, 3) for d in ds], 'variacao_ms', round((max(ds) - min(ds)) * 1000))
```

- [x] **Step 2: rodar e registrar**

Rode: `$PY $TMP/spike_voz.py`
Esperado: duas linhas com `variacao_ms` ≤ 50. Registre o resultado em "Ajustes durante a execução".

---

### Task 2: Núcleo do storyboard (cache, alertas, ritmo, páginas)

**Arquivos:**
- Criar: `$SK/scripts/storyboard.py`
- Teste: `$SK/tests/test_storyboard.py`

**Depende de:** Task 1

**Contrato que esta task publica:**
`chave_voz(voz: dict, fala: str) -> str` · `voz_em_cache(dir_vozes: Path, voz: dict, fala: str, gerar) -> tuple[Path, float]` · `alerta(fala_s: float, acao_s: float) -> str | None` · `estimar(fala: str) -> float` · `calcular_ritmo(tempos: dict, duracoes: dict[str, float], estimado: bool) -> list[dict]` · `paginas(itens: list, n: int = 8) -> list[list]` · constantes `POR_PAGINA = 8`, `SILENCIO_S = 2.0`, `TELA_PARADA_S = 4.0`

- [x] **Step 1: escrever os testes que falham**

```python
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from storyboard import chave_voz, voz_em_cache, alerta, estimar, calcular_ritmo, paginas  # noqa: E402

VOZ = {'motor': 'edge-tts', 'nome': 'pt-BR-ThalitaMultilingualNeural'}


def _wav(caminho: Path, segundos: float) -> float:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(caminho), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
        w.writeframes(b'\0\0' * int(24000 * segundos))
    return segundos


def test_chave_muda_com_a_fala_e_com_a_voz_e_se_repete_para_o_mesmo_par():
    assert chave_voz(VOZ, 'Salvamos.') == chave_voz(dict(VOZ), 'Salvamos.')
    assert chave_voz(VOZ, 'Salvamos.') != chave_voz(VOZ, 'Salvamos o cliente.')
    assert chave_voz(VOZ, 'Salvamos.') != chave_voz({**VOZ, 'velocidade': '-5%'}, 'Salvamos.')


def test_fala_ja_em_cache_nao_chama_o_gerador_de_novo(tmp_path):
    chamadas = []

    def gerar(motor, texto, saida, opcoes):
        chamadas.append(texto)
        return _wav(saida, 1.5)

    wav1, d1 = voz_em_cache(tmp_path / '.vozes', VOZ, 'Salvamos.', gerar)
    wav2, d2 = voz_em_cache(tmp_path / '.vozes', VOZ, 'Salvamos.', gerar)

    assert chamadas == ['Salvamos.']
    assert wav1 == wav2 and wav1.exists()
    assert d1 == 1.5 and abs(d2 - 1.5) < 0.01


def test_alerta_respeita_os_limites_de_2_e_4_segundos():
    assert alerta(fala_s=1.0, acao_s=3.0) is None
    assert alerta(fala_s=1.0, acao_s=3.1) == 'silencio'
    assert alerta(fala_s=8.0, acao_s=4.0) is None
    assert alerta(fala_s=8.1, acao_s=4.0) == 'tela_parada'


def test_estimar_usa_14_caracteres_por_segundo():
    assert estimar('x' * 28) == 2.0


def test_calcular_ritmo_junta_fala_acao_e_alerta_por_passo():
    tempos = {'passos': [{'id': '01', 'inicio_ms': 0, 'fim_ms': 500},
                         {'id': '02', 'inicio_ms': 500, 'fim_ms': 6500}]}

    ritmo = calcular_ritmo(tempos, {'01': 2.0, '02': 1.0}, estimado=False)

    assert ritmo == [
        {'id': '01', 'fala_s': 2.0, 'acao_s': 0.5, 'alerta': None, 'estimado': False},
        {'id': '02', 'fala_s': 1.0, 'acao_s': 6.0, 'alerta': 'silencio', 'estimado': False},
    ]


def test_nove_passos_viram_duas_paginas_de_ate_oito():
    grupos = paginas(list(range(9)))
    assert [len(g) for g in grupos] == [8, 1]
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd $SK && $PY -m pytest -q tests/test_storyboard.py`
Esperado: FALHA na coleta com `ModuleNotFoundError: No module named 'storyboard'`

- [x] **Step 3: escrever o mínimo que faz passar**

```python
"""Storyboard da demo: vozes com cache, ritmo por passo e imagens para o chat."""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Callable

from voz import duracao

POR_PAGINA = 8
SILENCIO_S = 2.0
TELA_PARADA_S = 4.0
CHARS_POR_S = 14


def chave_voz(voz: dict, fala: str) -> str:
    partes = [str(voz.get(k, '')) for k in ('motor', 'nome', 'velocidade', 'tom', 'amostra')]
    return hashlib.sha1('|'.join([*partes, fala]).encode('utf-8')).hexdigest()


def voz_em_cache(dir_vozes: Path, voz: dict, fala: str,
                 gerar: Callable[[str, str, Path, dict], float]) -> tuple[Path, float]:
    wav = Path(dir_vozes) / f'{chave_voz(voz, fala)}.wav'
    if wav.exists():
        return wav, duracao(wav)
    wav.parent.mkdir(parents=True, exist_ok=True)
    return wav, gerar(voz['motor'], fala, wav, voz)


def alerta(fala_s: float, acao_s: float) -> str | None:
    if acao_s - fala_s > SILENCIO_S:
        return 'silencio'
    if fala_s - acao_s > TELA_PARADA_S:
        return 'tela_parada'
    return None


def estimar(fala: str) -> float:
    return round(len(fala) / CHARS_POR_S, 2)


def calcular_ritmo(tempos: dict, duracoes: dict[str, float], estimado: bool) -> list[dict]:
    ritmo = []
    for p in tempos['passos']:
        acao_s = round((p['fim_ms'] - p['inicio_ms']) / 1000, 2)
        fala_s = round(duracoes[p['id']], 2)
        ritmo.append({'id': p['id'], 'fala_s': fala_s, 'acao_s': acao_s,
                      'alerta': alerta(fala_s, acao_s), 'estimado': estimado})
    return ritmo


def paginas(itens: list, n: int = POR_PAGINA) -> list[list]:
    return [itens[i:i + n] for i in range(0, len(itens), n)]
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd $SK && $PY -m pytest -q tests/test_storyboard.py`
Esperado: `6 passed`

---

### Task 3: Roteiro aceita `efeito` e `origem`

**Arquivos:**
- Alterar: `$SK/scripts/roteiro.py` (dataclass `Passo` e `_passo`)
- Teste: `$SK/tests/test_roteiro.py`

**Depende de:** nada

**Contrato que esta task publica:** `Passo(id, fala, acao, efeito: bool = False, origem: str = '')`

- [x] **Step 1: escrever os testes que falham** (acrescentar ao fim de `tests/test_roteiro.py`)

```python
def test_passo_de_efeito_guarda_a_origem_sem_mexer_na_fala(tmp_path):
    arq = tmp_path / 'roteiro.yml'
    arq.write_text(
        'titulo: T\n'
        'passos:\n'
        '  - { fala: "Salvamos.", acao: { clicar: "#salvar" } }\n'
        '  - { fala: "Ele aparece no pedido.", acao: { abrir: "/pedidos/novo" }, efeito: true,\n'
        '      origem: "app/Pedidos/Form.vue:42 lista clientes ativos" }\n', encoding='utf-8')

    r = carregar(arq)
    p1, p2 = r.capitulos[0].passos

    assert (p1.efeito, p1.origem) == (False, '')
    assert (p2.efeito, p2.origem, p2.fala) == (True, 'app/Pedidos/Form.vue:42 lista clientes ativos', 'Ele aparece no pedido.')


def test_efeito_que_nao_e_booleano_e_recusado(tmp_path):
    arq = tmp_path / 'roteiro.yml'
    arq.write_text('titulo: T\npassos:\n  - { fala: "x", acao: { clicar: "#a" }, efeito: "sim" }\n', encoding='utf-8')
    with pytest.raises(RoteiroInvalido, match='efeito precisa ser true ou false'):
        carregar(arq)
```

(Se `tests/test_roteiro.py` ainda não importa `pytest`, `carregar` e `RoteiroInvalido`, acrescente `import pytest` e `from roteiro import carregar, RoteiroInvalido` no topo.)

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd $SK && $PY -m pytest -q tests/test_roteiro.py`
Esperado: 2 FALHAS com `AttributeError: 'Passo' object has no attribute 'efeito'` e `DID NOT RAISE`

- [x] **Step 3: escrever o mínimo que faz passar** — em `scripts/roteiro.py`, troque a dataclass e o `return` de `_passo`:

```python
@dataclass
class Passo:
    id: str
    fala: str
    acao: dict
    efeito: bool = False
    origem: str = ''
```

```python
    efeito = bruto.get('efeito', False)
    if not isinstance(efeito, bool):
        raise RoteiroInvalido(f'passo {pid}: efeito precisa ser true ou false')
    return Passo(pid, str(bruto['fala']).strip(), acao, efeito, str(bruto.get('origem') or ''))
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd $SK && $PY -m pytest -q tests`
Esperado: todos verdes (48 anteriores + 6 da Task 2 + 2 desta)

---

### Task 4: Imagem do storyboard (HTML + PNG de 1600 px)

**Arquivos:**
- Criar: `$SK/assets/storyboard.html`
- Criar: `$SK/scripts/png.mjs`
- Alterar: `$SK/scripts/storyboard.py` (acrescentar `resumo_acao`, `gerar_html`, `gerar_pngs`)
- Teste: `$SK/tests/test_storyboard.py`

**Depende de:** Tasks 2 e 3

**Contrato que esta task publica:** `resumo_acao(acao: dict) -> str` · `gerar_html(roteiro, ritmo: list[dict], voz_rotulo: str, pagina: int, total_paginas: int, itens: list[dict], dir_prints: str) -> str` · `gerar_pngs(demo: Path, roteiro, ritmo: list[dict], voz_rotulo: str) -> list[Path]` (grava `<demo>/storyboard-NN.png`, apaga os antigos)

- [x] **Step 1: escrever os testes que falham** (acrescentar a `tests/test_storyboard.py`)

```python
from roteiro import Roteiro, Capitulo, Passo  # noqa: E402
from storyboard import resumo_acao, gerar_html  # noqa: E402


def _roteiro():
    return Roteiro('Cadastro', 'interno', [], [Capitulo('Cadastro', [
        Passo('01', 'Abrimos <Clientes>.', {'clicar': '#menu-clientes'}),
        Passo('02', 'Ele aparece no pedido.', {'abrir': '/pedidos/novo'}, efeito=True),
    ])])


def test_resumo_acao_mostra_verbo_e_alvo_curto():
    assert resumo_acao({'clicar': '#menu-clientes'}) == 'clicar #menu-clientes'
    assert resumo_acao({'preencher': {'#nome': 'Padaria {{rodada}}'}}) == 'preencher #nome'
    assert resumo_acao({'destacar': {'alvo': '#lista li:last-child', 'texto': 'Novo cliente aqui'}}) == 'destacar #lista li:last-child'
    assert len(resumo_acao({'clicar': 'x' * 200})) <= 60


def test_html_do_storyboard_tem_quadro_tempos_selos_e_escapa_a_fala():
    ritmo = [{'id': '01', 'fala_s': 2.0, 'acao_s': 0.5, 'alerta': None, 'estimado': False},
             {'id': '02', 'fala_s': 1.0, 'acao_s': 6.0, 'alerta': 'silencio', 'estimado': False}]
    itens = [p for c in _roteiro().capitulos for p in c.passos]

    pagina = gerar_html(_roteiro(), ritmo, 'thalita', 1, 1, itens, 'ensaio/passos')

    assert 'ensaio/passos/01.png' in pagina and 'ensaio/passos/02.png' in pagina
    assert 'Abrimos &lt;Clientes&gt;.' in pagina
    assert 'fala 2,0 s · ação 0,5 s' in pagina
    assert 'efeito' in pagina and 'silêncio' in pagina
    assert '2 passos' in pagina and 'thalita' in pagina and '8,0 s' in pagina
```

(`8,0 s` = soma de `max(fala, ação)`: 2,0 + 6,0.)

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd $SK && $PY -m pytest -q tests/test_storyboard.py`
Esperado: FALHA com `ImportError: cannot import name 'resumo_acao'`

- [x] **Step 3: criar o molde `assets/storyboard.html`**

```html
<!doctype html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<title>Storyboard — {{titulo}}</title>
<style>
  body { margin: 0; width: 1600px; font: 18px/1.4 system-ui, sans-serif; color: #17171a; background: #f4f4f5; }
  header { padding: 24px 32px; background: #fff; border-bottom: 1px solid #e3e3e5; }
  h1 { margin: 0 0 6px; font-size: 30px; }
  .resumo { color: #55555c; font-size: 20px; }
  .grade { display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; padding: 24px 32px; }
  .quadro { background: #fff; border: 1px solid #e3e3e5; border-radius: 10px; overflow: hidden; }
  .quadro img { display: block; width: 100%; aspect-ratio: 16/9; object-fit: cover; border-bottom: 1px solid #e3e3e5; }
  .corpo { padding: 12px 14px 16px; }
  .topo { display: flex; gap: 8px; align-items: center; margin-bottom: 8px; }
  .num { font-weight: 700; font-size: 22px; }
  .selo { font-size: 14px; font-weight: 600; padding: 2px 8px; border-radius: 999px; }
  .efeito { background: #e3effa; color: #2a5f86; }
  .silencio, .tela_parada { background: #fdecc8; color: #8a5300; }
  .estimado { background: #ececee; color: #55555c; }
  .fala { margin: 0 0 8px; }
  .acao, .tempo { margin: 0; color: #55555c; font-size: 15px; }
</style>
</head>
<body>
<header><h1>{{titulo}}</h1><div class="resumo">{{resumo}}</div></header>
<main class="grade">{{quadros}}</main>
</body>
</html>
```

- [x] **Step 4: criar `scripts/png.mjs`**

```javascript
// node png.mjs <pagina.html> <saida.png> — storyboard em 1600 px de largura
import { lancar } from './pw.mjs';
import { pathToFileURL } from 'node:url';
const [pagina, png] = process.argv.slice(2);
const b = await lancar();
const p = await b.newPage({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1 });
await p.goto(pathToFileURL(pagina).href, { waitUntil: 'load' });
await p.screenshot({ path: png, fullPage: true });
await b.close();
```

- [x] **Step 5: acrescentar a `scripts/storyboard.py`**

```python
import html
import os
import subprocess

from documentar import _preencher

ASSETS = Path(__file__).resolve().parents[1] / 'assets'
ROTULOS = {'silencio': 'silêncio', 'tela_parada': 'tela parada'}


def _s(segundos: float) -> str:
    return f'{segundos:.1f}'.replace('.', ',') + ' s'


def resumo_acao(acao: dict) -> str:
    verbo, alvo = next(iter(acao.items()))
    if isinstance(alvo, dict):
        alvo = alvo['alvo'] if verbo == 'destacar' and 'alvo' in alvo else ', '.join(alvo)
    return f'{verbo} {alvo}'[:60]


def gerar_html(roteiro, ritmo: list[dict], voz_rotulo: str, pagina: int, total_paginas: int,
               itens: list, dir_prints: str) -> str:
    por_id = {r['id']: r for r in ritmo}
    total = sum(max(r['fala_s'], r['acao_s']) for r in ritmo)
    quadros = []
    for p in itens:
        r = por_id[p.id]
        marcas = []
        if p.efeito:
            marcas.append(('efeito', 'efeito'))
        if r['alerta']:
            marcas.append((r['alerta'], ROTULOS[r['alerta']]))
        if r['estimado']:
            marcas.append(('estimado', 'estimado'))
        selos = ''.join(f'<span class="selo {c}">{t}</span>' for c, t in marcas)
        quadros.append(
            f'<article class="quadro"><img src="{dir_prints}/{p.id}.png" alt="">'
            f'<div class="corpo"><div class="topo"><span class="num">{p.id}</span>{selos}</div>'
            f'<p class="fala">{html.escape(p.fala)}</p>'
            f'<p class="acao">{html.escape(resumo_acao(p.acao))}</p>'
            f'<p class="tempo">fala {_s(r["fala_s"])} · ação {_s(r["acao_s"])}</p></div></article>')
    resumo = (f'{len(ritmo)} passos · total estimado {_s(total)} · voz {html.escape(voz_rotulo)}'
              f' · página {pagina} de {total_paginas}')
    return _preencher((ASSETS / 'storyboard.html').read_text(encoding='utf-8'),
                      {'titulo': html.escape(roteiro.titulo), 'resumo': resumo, 'quadros': ''.join(quadros)})


def gerar_pngs(demo: Path, roteiro, ritmo: list[dict], voz_rotulo: str) -> list[Path]:
    demo = Path(demo)
    for velho in demo.glob('storyboard-*.png'):
        velho.unlink()
    passos = [p for c in roteiro.capitulos for p in c.passos]
    grupos = paginas(passos)
    saidas = []
    for i, grupo in enumerate(grupos, 1):
        pagina_html = demo / '.tmp' / f'storyboard-{i:02d}.html'
        pagina_html.write_text(gerar_html(roteiro, ritmo, voz_rotulo, i, len(grupos), grupo, 'ensaio/passos'),
                               encoding='utf-8')
        png = demo / f'storyboard-{i:02d}.png'
        subprocess.run(['node', str(Path(__file__).with_name('png.mjs')), str(pagina_html), str(png)],
                       check=True, env=os.environ.copy())
        saidas.append(png)
    return saidas
```

- [x] **Step 6: rodar e confirmar que passa**

Rode: `cd $SK && $PY -m pytest -q tests/test_storyboard.py`
Esperado: `8 passed`

---

### Task 5: Subcomando `storyboard` e `gravar` lendo o cache

**Arquivos:**
- Alterar: `$SK/scripts/screencast.py` (imports, nova função `storyboard`, laço de vozes do `gravar`, `main`)
- Teste: `$SK/tests/test_screencast.py`

**Depende de:** Task 4

**Contrato que esta task publica:** `storyboard(raiz: Path, roteiro_path: Path, voz_preset: str | None = None) -> list[Path]` · CLI `screencast.py storyboard --roteiro X [--voz P]` · `<demo>/ritmo.json` · `<demo>/.vozes/<sha1>.wav`

- [x] **Step 1: escrever os testes que falham** (acrescentar a `tests/test_screencast.py`)

```python
def _demo_storyboard(tmp_path, monkeypatch, gerar):
    import json
    import screencast
    raiz = tmp_path
    (raiz / 'docs/demos').mkdir(parents=True)
    (raiz / 'docs/demos/config.yml').write_text('alvo: { url: "http://127.0.0.1:9" }\nvoz: { motor: fake }\n', encoding='utf-8')
    demo = raiz / 'docs/demos/d'; demo.mkdir()
    (demo / 'roteiro.yml').write_text('titulo: T\npassos:\n  - { fala: "Abrimos.", acao: { clicar: "#a" } }\n'
                                      '  - { fala: "Salvamos.", acao: { clicar: "#b" } }\n', encoding='utf-8')

    def ensaio_falso(r, p):
        ens = p.parent / '.tmp/ensaio'; ens.mkdir(parents=True)
        (ens / 'tempos.json').write_text(json.dumps({'passos': [{'id': '01', 'inicio_ms': 0, 'fim_ms': 400},
                                                                {'id': '02', 'inicio_ms': 400, 'fim_ms': 5400}]}))
        return 0
    monkeypatch.setattr(screencast, 'ensaiar', ensaio_falso)
    monkeypatch.setattr(screencast, 'gerar_voz', gerar)
    monkeypatch.setattr(screencast, 'gerar_pngs', lambda demo, r, ritmo, rot: [demo / 'storyboard-01.png'])
    return screencast, raiz, demo


def test_storyboard_grava_ritmo_com_alerta_e_reaproveita_voz(tmp_path, monkeypatch):
    import json
    chamadas = []

    def gerar(motor, texto, saida, opcoes):
        chamadas.append(texto)
        saida.parent.mkdir(parents=True, exist_ok=True); saida.write_bytes(b'x')
        return 1.0
    sc, raiz, demo = _demo_storyboard(tmp_path, monkeypatch, gerar)
    monkeypatch.setattr('storyboard.duracao', lambda wav: 1.0)

    sc.storyboard(raiz, demo / 'roteiro.yml')
    sc.storyboard(raiz, demo / 'roteiro.yml')

    ritmo = json.loads((demo / 'ritmo.json').read_text())
    assert [r['alerta'] for r in ritmo] == [None, 'silencio']
    assert chamadas == ['Abrimos.', 'Salvamos.']
    assert len(list((demo / '.vozes').glob('*.wav'))) == 2


def test_storyboard_sem_voz_estima_pelo_texto_e_avisa(tmp_path, monkeypatch, capsys):
    import json
    from voz import VozIndisponivel

    def gerar(motor, texto, saida, opcoes):
        raise VozIndisponivel('edge-tts falhou (sem internet?)')
    sc, raiz, demo = _demo_storyboard(tmp_path, monkeypatch, gerar)

    sc.storyboard(raiz, demo / 'roteiro.yml')

    ritmo = json.loads((demo / 'ritmo.json').read_text())
    assert all(r['estimado'] for r in ritmo)
    assert ritmo[0]['fala_s'] == round(len('Abrimos.') / 14, 2)
    assert 'estimados pelo texto' in capsys.readouterr().err


def test_storyboard_para_se_o_ensaio_quebra(tmp_path, monkeypatch):
    sc, raiz, demo = _demo_storyboard(tmp_path, monkeypatch, lambda *a: 1.0)
    monkeypatch.setattr(sc, 'ensaiar', lambda r, p: 2)
    with pytest.raises(sc.GravacaoFalhou, match='ensaio quebrou'):
        sc.storyboard(raiz, demo / 'roteiro.yml')
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd $SK && $PY -m pytest -q tests/test_screencast.py -k storyboard`
Esperado: 3 FALHAS com `AttributeError: module 'screencast' has no attribute 'storyboard'`

- [x] **Step 3: implementar em `scripts/screencast.py`**

Nos imports (depois da linha `from documentar import ...`):

```python
from storyboard import voz_em_cache, calcular_ritmo, estimar, gerar_pngs  # noqa: E402
```

Nova função, logo depois de `gravar`:

```python
def storyboard(raiz: Path, roteiro_path: Path, voz_preset: str | None = None) -> list[Path]:
    cfg = carregar_config(raiz)
    demo = roteiro_path.parent
    r = carregar(roteiro_path)
    if ensaiar(raiz, roteiro_path) != 0:
        raise GravacaoFalhou('o ensaio quebrou: corrija o roteiro antes do storyboard')
    voz = escolher_voz(cfg['voz'], voz_preset)
    duracoes, estimado = {}, False
    for c in r.capitulos:
        for p in c.passos:
            try:
                duracoes[p.id] = voz_em_cache(demo / '.vozes', voz, p.fala, gerar_voz)[1]
            except VozIndisponivel as e:
                if not estimado:
                    print(f'aviso: {e}; tempos de fala estimados pelo texto', file=sys.stderr)
                estimado = True
                duracoes[p.id] = estimar(p.fala)
    tempos = json.loads((demo / '.tmp/ensaio/tempos.json').read_text(encoding='utf-8'))
    ritmo = calcular_ritmo(tempos, duracoes, estimado)
    (demo / 'ritmo.json').write_text(json.dumps(ritmo, ensure_ascii=False, indent=2), encoding='utf-8')
    return gerar_pngs(demo, r, ritmo, voz_preset or voz.get('nome') or voz['motor'])
```

No `gravar`, troque o laço de vozes:

```python
    duracoes = {}
    for c in r.capitulos:
        for p in c.passos:
            wav, duracoes[p.id] = voz_em_cache(demo / '.vozes', voz, p.fala, gerar_voz)
            destino = tmp / 'falas' / f'{p.id}.wav'
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(wav, destino)
```

No `main`: acrescente `'storyboard'` em `choices` e na tupla que exige `--roteiro`, e o ramo:

```python
        elif a.comando == 'storyboard':
            for png in storyboard(raiz, a.roteiro.resolve(), a.voz):
                print(png.relative_to(raiz))
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd $SK && $PY -m pytest -q tests`
Esperado: todos verdes (48 + 8 + 2 + 3 = 61)

---

### Task 6: SKILL.md, references e smoke

**Arquivos:**
- Alterar: `$SK/SKILL.md` (parágrafo "Boas falas" da Fase 2; Fases 3 e 4)
- Alterar: `$SK/references/roteiro.md` (seção "Falas por público")
- Alterar: `$SK/tests/smoke.sh` (antes e depois da linha do `gravar`)

**Depende de:** Task 5

- [x] **Step 1: SKILL.md** — substitua o parágrafo que começa em "Boas falas: uma ou duas frases" (até "liste os seletores em `mascarar:`.") por:

```markdown
**Falas que explicam, não que narram o clique.** Cada fala diz **o que fazer** e, quando a ação
grava ou muda algo, **onde isso afeta o sistema** — em até duas frases, no tom do público. Antes de
escrever, procure no código o efeito de cada passo: onde o dado aparece depois (menu, lista, select,
relatório), o que dispara (e-mail, notificação, status, estoque) e a regra que vale (obrigatório,
validação, permissão). Só entra efeito achado no código; registre de onde veio em `origem:` (a
narração ignora esse campo). Sem efeito encontrado, a fala fica no "o que fazer" — não invente.

- Robótico: "Clicamos em Salvar."
- Explica: "Ao salvar, o cliente já aparece em Vendas > Novo pedido e entra no relatório do mês."

A **consequência principal** da demo merece ser vista: acrescente depois dela passos com
`efeito: true` que navegam até lá e destacam o item ("Veja: ele já está na lista de clientes do
pedido."). As demais só são ditas. Exemplos por público em `references/roteiro.md`.

Nunca coloque credencial, nem o valor de `{{rodada}}`, numa fala. Use `{{rodada}}` nos valores
digitados, para a gravação não colidir com dados de gravações anteriores. Se a tela mostra dado
real de cliente (homologação com cópia de produção), liste os seletores em `mascarar:`.
```

E substitua tudo de `## Fase 3 — Aprovar o roteiro` até a linha antes de `## Fase 5 a 7` por:

````markdown
## Fase 3 — Storyboard: ver antes de gravar

```bash
$PY $SC storyboard --raiz . --roteiro docs/demos/<demo>/roteiro.yml --voz <escolhida na fase 1>
```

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
`AskUserQuestion`: **Aprovar / Ajustar / Cancelar**. Em "Ajustar", o usuário comenta livre ("corta
o 3", "fala do 5 mais curta", "mostra o filtro antes de salvar"): edite o `roteiro.yml`, rode o
`storyboard` de novo e mande as imagens novas com a lista do que mudou. Nada é gravado antes do
"Aprovar".
````

- [x] **Step 2: references/roteiro.md** — logo depois da tabela "Falas por público", acrescente:

````markdown
### Fala com consequência

Diga o que fazer e onde afeta, a partir do que o código mostra:

| Público | Exemplo |
|---|---|
| `interno` | "Ao salvar, o cliente entra na tabela `clientes` e já aparece no select de Vendas > Novo pedido." |
| `cliente` | "Depois de salvar, você já encontra este cliente ao criar um pedido." |
| `apresentacao` | "Salvou, já está disponível para vender." |

Passo que mostra a consequência principal e de onde ela veio:

```text
- { fala: "Veja: ele já aparece na lista de clientes do pedido.", acao: { abrir: "/pedidos/novo" },
    efeito: true, origem: "app/Pedidos/Form.vue:42 carrega clientes ativos" }
```

`efeito` (true/false) marca o passo no storyboard; `origem` é só para quem escreve o roteiro e nunca
é narrada.
````

- [x] **Step 3: smoke** — em `tests/smoke.sh`, imediatamente **antes** da linha que roda `gravar ... --teste-flash --manter-tmp`, insira:

```bash
# 9. storyboard: PNG de 1600 px, ritmo e vozes em cache
$PY "$SK/scripts/screencast.py" storyboard --raiz "$PROJ" --roteiro "$D/roteiro.yml" >/dev/null || falha "storyboard"
[ -s "$D/storyboard-01.png" ] && [ -s "$D/ritmo.json" ] || falha "storyboard sem png ou ritmo"
[ "$($PY -c "import struct;print(struct.unpack('>I',open('$D/storyboard-01.png','rb').read()[16:20])[0])")" = "1600" ] || falha "storyboard sem 1600 px"
NVOZ=$(ls "$D/.vozes" | wc -l)
```

e imediatamente **depois** dela:

```bash
# 10. gravado = aprovado: o gravar não gera voz nova; nada do home no storyboard
[ "$(ls "$D/.vozes" | wc -l)" = "$NVOZ" ] && [ -z "$(find "$D/.vozes" -newer "$D/ritmo.json")" ] || falha "gravar gerou voz nova"
if grep -rlE '/(home|Users)/' "$D/.vozes" "$D/ritmo.json" "$D"/storyboard-*.png >/dev/null; then falha "caminho do home no storyboard"; fi
```

- [x] **Step 4: rodar tudo**

Rode: `cd $SK && $PY -m pytest -q tests && node --test tests/*.test.mjs && tests/smoke.sh`
Esperado: 61 passed; testes node verdes; `smoke ok (...)`

- [x] **Step 5: conferir a imagem**

Rode o storyboard no fixture (o smoke apaga o projeto; para olhar, repita os passos 1-9 do smoke num diretório do scratchpad) e abra `storyboard-01.png` com a ferramenta de leitura: quadros legíveis, fala inteira, tempos e selos visíveis.

---

### Task 7: Destaque com holofote e balão

**Arquivos:**
- Criar: `$SK/scripts/holofote.js`
- Alterar: `$SK/scripts/gravar.mjs` (init script e o `case 'destacar'`)
- Alterar: `$SK/scripts/roteiro.py` (`_passo` valida o argumento do `destacar`)
- Alterar: `$SK/references/roteiro.md` (linha do `destacar` na tabela do vocabulário)
- Teste: `$SK/tests/holofote.test.mjs`, `$SK/tests/test_roteiro.py`

**Depende de:** Task 6

**Contrato que esta task publica:** no browser, `window.__swHolofote(el, texto, ms) -> Promise` (resolve depois do fade de entrada) e o overlay `#__sw-holofote` com o balão `.__sw-balao`; no roteiro, `destacar: "<seletor>"` ou `destacar: { alvo: "<seletor>", texto: "<até 60 caracteres>" }`

- [x] **Step 1: escrever os testes que falham**

`tests/holofote.test.mjs`:

```javascript
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';
import { lancar } from '../scripts/pw.mjs';

const aqui = dirname(fileURLToPath(import.meta.url));

test('holofote escurece em volta do elemento, mostra o balao e some depois', async () => {
  const b = await lancar();
  const p = await b.newPage({ viewport: { width: 1920, height: 1080 } });
  await p.setContent('<main style="padding:200px"><button id="salvar">Salvar</button></main>');
  await p.addScriptTag({ path: join(aqui, '..', 'scripts', 'holofote.js') });

  await p.evaluate(() => window.__swHolofote(document.getElementById('salvar'), 'Salve aqui', 600));
  const durante = await p.evaluate(() => ({
    overlay: !!document.getElementById('__sw-holofote'),
    balao: document.querySelector('#__sw-holofote .__sw-balao')?.textContent,
  }));
  await p.waitForTimeout(1100);
  const depois = await p.evaluate(() => !!document.getElementById('__sw-holofote'));
  await b.close();

  assert.deepEqual(durante, { overlay: true, balao: 'Salve aqui' });
  assert.equal(depois, false);
});
```

Acrescente a `tests/test_roteiro.py`:

```python
def test_destacar_aceita_seletor_ou_alvo_com_texto_e_recusa_sem_alvo(tmp_path):
    arq = tmp_path / 'roteiro.yml'
    arq.write_text('titulo: T\npassos:\n'
                   '  - { fala: "a", acao: { destacar: "#a" } }\n'
                   '  - { fala: "b", acao: { destacar: { alvo: "#b", texto: "Aqui" } } }\n', encoding='utf-8')
    assert [p.acao for p in carregar(arq).capitulos[0].passos] == [
        {'destacar': '#a'}, {'destacar': {'alvo': '#b', 'texto': 'Aqui'}}]

    arq.write_text('titulo: T\npassos:\n  - { fala: "c", acao: { destacar: { texto: "Aqui" } } }\n', encoding='utf-8')
    with pytest.raises(RoteiroInvalido, match='destacar precisa de um seletor ou de alvo'):
        carregar(arq)
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd $SK && node --test tests/holofote.test.mjs; $PY -m pytest -q tests/test_roteiro.py -k destacar`
Esperado: node falha com erro de arquivo `holofote.js` inexistente; pytest falha com `DID NOT RAISE`

- [x] **Step 3: criar `scripts/holofote.js`**

```javascript
// holofote: escurece a tela, recorta o elemento com um anel suave e mostra um balão curto
window.__swHolofote = (el, texto, ms = 2500) => new Promise((pronto) => {
  document.getElementById('__sw-holofote')?.remove();
  el.scrollIntoView({ block: 'center', inline: 'nearest' });
  const r = el.getBoundingClientRect();
  const m = 8;
  const sombra = (brilho) => `0 0 0 9999px rgba(15,23,42,.6),0 0 0 3px rgba(255,255,255,.95),0 0 ${brilho}`;
  const raiz = document.createElement('div');
  raiz.id = '__sw-holofote';
  raiz.style.cssText = 'position:fixed;inset:0;z-index:2147483646;pointer-events:none;opacity:0;transition:opacity .3s ease';
  const estilo = document.createElement('style');
  estilo.textContent = `@keyframes __swPulso{0%,100%{box-shadow:${sombra('18px 4px rgba(56,189,248,.45)')}}`
    + `50%{box-shadow:${sombra('32px 10px rgba(56,189,248,.7)')}}}`;
  const furo = document.createElement('div');
  furo.style.cssText = `position:fixed;left:${r.left - m}px;top:${r.top - m}px;width:${r.width + 2 * m}px;`
    + `height:${r.height + 2 * m}px;border-radius:12px;box-shadow:${sombra('18px 4px rgba(56,189,248,.45)')};`
    + 'animation:__swPulso 1.2s ease-in-out infinite';
  raiz.append(estilo, furo);
  if (texto) {
    const balao = document.createElement('div');
    balao.className = '__sw-balao';
    balao.textContent = texto;
    const abaixo = r.bottom + m + 80 < innerHeight;
    const topo = abaixo ? r.bottom + m + 14 : Math.max(16, r.top - m - 64);
    balao.style.cssText = `position:fixed;left:${Math.max(16, Math.min(r.left, innerWidth - 436))}px;top:${topo}px;`
      + 'max-width:420px;padding:10px 16px;border-radius:10px;background:#fff;color:#0f172a;'
      + 'font:600 20px/1.3 system-ui,sans-serif;box-shadow:0 8px 24px rgba(0,0,0,.25)';
    raiz.append(balao);
  }
  document.documentElement.append(raiz);
  requestAnimationFrame(() => { raiz.style.opacity = '1'; });
  setTimeout(() => { raiz.style.opacity = '0'; setTimeout(() => raiz.remove(), 300); }, ms);
  setTimeout(pronto, 320);
});
```

- [x] **Step 4: ligar no `gravar.mjs` e validar no roteiro**

Em `scripts/gravar.mjs`, logo depois de `await ctx.addInitScript({ path: join(aqui, 'cursor.js') });`:

```javascript
await ctx.addInitScript({ path: join(aqui, 'holofote.js') });
```

E troque o `case 'destacar'` inteiro (as duas linhas do contorno laranja) por:

```javascript
    case 'destacar': {
      const { alvo, texto } = typeof arg === 'string' ? { alvo: arg, texto: '' } : arg;
      const l = page.locator(alvo).first(); await l.waitFor(T);
      return l.evaluate((el, t) => window.__swHolofote(el, t, 2500), texto || '');
    }
```

Em `scripts/roteiro.py`, dentro de `_passo`, logo antes da validação de `efeito`:

```python
    if verbo == 'destacar':
        arg = acao['destacar']
        if not (isinstance(arg, str) and arg.strip()) and not (isinstance(arg, dict) and str(arg.get('alvo', '')).strip()):
            raise RoteiroInvalido(f'passo {pid}: destacar precisa de um seletor ou de alvo')
```

Em `references/roteiro.md`, troque a linha do `destacar` na tabela do vocabulário por:

```markdown
| `destacar` | seletor, ou `{ alvo: seletor, texto: "até 60 caracteres" }` | holofote por 2,5 s: escurece o resto da tela, recorta o elemento com um anel suave e mostra o balão com `texto`. Vale o **primeiro** que casa: para o item recém-criado numa lista, use `#lista li:last-child`. Use o `texto` no que é importante ("Novo cliente aqui") |
```

- [x] **Step 5: rodar e confirmar que passa**

Rode: `cd $SK && node --test tests/*.test.mjs && $PY -m pytest -q tests`
Esperado: todos verdes

---

### Task 8: Voz sempre em português do Brasil

**Arquivos:**
- Criar: `$SK/scripts/pronuncia.py`
- Alterar: `$SK/scripts/screencast.py` (`CONFIG_INICIAL`, `gravar` e `storyboard` usam `falada`, aviso da voz multilíngue)
- Alterar: `$SK/SKILL.md` (Fase 1, item Voz) e `$SK/references/voz.md`
- Teste: `$SK/tests/test_pronuncia.py`, `$SK/tests/test_screencast.py`

**Depende de:** Task 7

**Contrato que esta task publica:** `extenso(n: int) -> str` · `falada(texto: str) -> str`

- [x] **Step 1: escrever os testes que falham**

`tests/test_pronuncia.py`:

```python
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from pronuncia import extenso, falada  # noqa: E402


def test_extenso_cobre_dezenas_centenas_e_milhar():
    assert [extenso(n) for n in (1, 21, 100, 115, 1000, 1234, 2005)] == [
        'um', 'vinte e um', 'cem', 'cento e quinze', 'mil', 'mil duzentos e trinta e quatro', 'dois mil e cinco']


def test_sigla_e_real_viram_forma_falada():
    assert falada('CNPJ R$ 12,50') == 'cê ene pê jota doze reais e cinquenta centavos'
    assert falada('Custa R$ 1,00.') == 'Custa um real.'


def test_porcentagem_termo_em_ingles_e_simbolo():
    assert falada('100% no dashboard') == 'cem por cento no déchbord'
    assert falada('Faça o upload e/ou o download') == 'Faça o âploud e ou o dáunloud'


def test_sigla_que_se_le_como_palavra_e_texto_comum_ficam_iguais():
    assert falada('Pague com PIX e informe o CEP.') == 'Pague com PIX e informe o CEP.'
    assert falada('Abrimos o menu Clientes.') == 'Abrimos o menu Clientes.'
```

Acrescente a `tests/test_screencast.py` (usa o `_demo_storyboard` da Task 5):

```python
def test_storyboard_manda_para_a_voz_o_texto_falado_e_avisa_voz_multilingue(tmp_path, monkeypatch, capsys):
    textos = []

    def gerar(motor, texto, saida, opcoes):
        textos.append(texto)
        saida.parent.mkdir(parents=True, exist_ok=True); saida.write_bytes(b'x')
        return 1.0
    sc, raiz, demo = _demo_storyboard(tmp_path, monkeypatch, gerar)
    (demo / 'roteiro.yml').write_text('titulo: T\npassos:\n  - { fala: "Digite o CNPJ.", acao: { clicar: "#a" } }\n'
                                      '  - { fala: "Salvamos.", acao: { clicar: "#b" } }\n', encoding='utf-8')

    sc.storyboard(raiz, demo / 'roteiro.yml', 'thalita')

    assert textos == ['Digite o cê ene pê jota.', 'Salvamos.']
    assert 'multilingue' in capsys.readouterr().err


def test_config_inicial_usa_voz_so_pt_br():
    import screencast
    assert 'pt-BR-FranciscaNeural' in screencast.CONFIG_INICIAL
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd $SK && $PY -m pytest -q tests/test_pronuncia.py tests/test_screencast.py -k "pronuncia or falado or pt_br or extenso or sigla or porcentagem"`
Esperado: `ModuleNotFoundError: No module named 'pronuncia'` e as duas de `test_screencast.py` falhando

- [x] **Step 3: criar `scripts/pronuncia.py`**

```python
"""Deixa a fala em português do Brasil antes da voz: siglas, valores, porcentagens e termos."""
from __future__ import annotations

import re

UNIDADES = ['zero', 'um', 'dois', 'três', 'quatro', 'cinco', 'seis', 'sete', 'oito', 'nove', 'dez', 'onze',
            'doze', 'treze', 'catorze', 'quinze', 'dezesseis', 'dezessete', 'dezoito', 'dezenove']
DEZENAS = ['', '', 'vinte', 'trinta', 'quarenta', 'cinquenta', 'sessenta', 'setenta', 'oitenta', 'noventa']
CENTENAS = ['', 'cento', 'duzentos', 'trezentos', 'quatrocentos', 'quinhentos', 'seiscentos', 'setecentos',
            'oitocentos', 'novecentos']
LETRAS = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ',
                  ['a', 'bê', 'cê', 'dê', 'é', 'efe', 'gê', 'agá', 'i', 'jota', 'cá', 'ele', 'eme', 'ene', 'ó',
                   'pê', 'quê', 'erre', 'esse', 'tê', 'u', 'vê', 'dáblio', 'xis', 'ípsilon', 'zê']))
SIGLAS_PALAVRA = {'PIX', 'CEP'}
TERMOS = {'dashboard': 'déchbord', 'upload': 'âploud', 'download': 'dáunloud', 'feedback': 'fídbéque',
          'software': 'sóftuer', 'deploy': 'diplói'}


def extenso(n: int) -> str:
    if n < 20:
        return UNIDADES[n]
    if n < 100:
        d, u = divmod(n, 10)
        return DEZENAS[d] + ('' if u == 0 else ' e ' + UNIDADES[u])
    if n == 100:
        return 'cem'
    if n < 1000:
        c, r = divmod(n, 100)
        return CENTENAS[c] + ('' if r == 0 else ' e ' + extenso(r))
    if n < 1_000_000:
        m, r = divmod(n, 1000)
        milhar = 'mil' if m == 1 else extenso(m) + ' mil'
        if r == 0:
            return milhar
        return milhar + (' e ' if r < 100 or r % 100 == 0 else ' ') + extenso(r)
    return str(n)


def _real(m: re.Match) -> str:
    reais = int(m.group(1).replace('.', ''))
    centavos = int(m.group(2) or 0)
    partes = []
    if reais or not centavos:
        partes.append(f'{extenso(reais)} {"real" if reais == 1 else "reais"}')
    if centavos:
        partes.append(f'{extenso(centavos)} {"centavo" if centavos == 1 else "centavos"}')
    return ' e '.join(partes)


def _porcento(m: re.Match) -> str:
    inteiro = extenso(int(m.group(1)))
    return f'{inteiro} vírgula {extenso(int(m.group(2)))} por cento' if m.group(2) else f'{inteiro} por cento'


def _sigla(m: re.Match) -> str:
    s = m.group(0)
    return s if s in SIGLAS_PALAVRA else ' '.join(LETRAS[c] for c in s)


def falada(texto: str) -> str:
    t = re.sub(r'R\$\s?(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{2}))?', _real, texto)
    t = re.sub(r'(\d+)(?:,(\d+))?\s?%', _porcento, t)
    t = re.sub(r'\b[A-Z]{2,5}\b', _sigla, t)
    t = re.sub(r'\be/ou\b', 'e ou', t)
    t = t.replace(' & ', ' e ').replace('@', ' arroba ')
    for termo, dito in TERMOS.items():
        t = re.sub(rf'\b{termo}\b', dito, t, flags=re.IGNORECASE)
    return t
```

- [x] **Step 4: ligar no maestro**

Em `scripts/screencast.py`:
- nos imports, depois do import do `storyboard`: `from pronuncia import falada  # noqa: E402`
- em `CONFIG_INICIAL`, troque `voz: { motor: edge-tts, nome: pt-BR-AntonioNeural }` por `voz: { motor: edge-tts, nome: pt-BR-FranciscaNeural }`
- logo depois de `escolher_voz`, acrescente a função:

```python
def _avisar_multilingue(voz: dict) -> None:
    if 'Multilingual' in str(voz.get('nome', '')):
        print('aviso: voz multilingue; palavras estrangeiras podem sair com sotaque. '
              'Para portugues do Brasil puro use --voz francisca ou antonio-calmo', file=sys.stderr)
```

- em `gravar` e em `storyboard`, logo depois de `voz = escolher_voz(...)`, chame `_avisar_multilingue(voz)`;
- nos dois laços de voz (`gravar` e `storyboard`), troque `voz_em_cache(demo / '.vozes', voz, p.fala, gerar_voz)` por `voz_em_cache(demo / '.vozes', voz, falada(p.fala), gerar_voz)`. A legenda e o guia continuam usando `p.fala`.

- [x] **Step 5: textos**

Em `SKILL.md`, Fase 1, no item **Voz**, troque a ordem para **Francisca** (feminina, só pt-BR, padrão), **Antonio calmo** (masculina, só pt-BR), **Thalita** (multilíngue: avise que palavra estrangeira pode sair com sotaque) e **Minha voz clonada**, e acrescente: "Antes de gerar a voz, siglas, valores em real, porcentagens e termos em inglês comuns viram a forma falada em português (CNPJ → cê ene pê jota); a legenda mantém o texto escrito."

Em `references/voz.md`, acrescente ao fim:

```markdown
## Português do Brasil

`scripts/pronuncia.py` reescreve a fala só para a voz: siglas soletradas (CNPJ → cê ene pê jota;
PIX e CEP ficam como palavra), `R$ 12,50` → doze reais e cinquenta centavos, `15%` → quinze por
cento, `e/ou` → e ou, `@` → arroba e termos como dashboard, upload e download na pronúncia
brasileira. A legenda e o guia usam o texto original. A voz padrão é `pt-BR-FranciscaNeural`; a
Thalita é multilíngue e pode ler palavra estrangeira com sotaque.
```

- [x] **Step 6: rodar e confirmar que passa**

Rode: `cd $SK && $PY -m pytest -q tests`
Esperado: todos verdes

---

### Task 9: Pastas por tipo e módulo, manifesto e galeria agrupada

**Arquivos:**
- Criar: `$SK/scripts/catalogo.py`
- Alterar: `$SK/scripts/documentar.py` (`gerar_indice`) e `$SK/assets/index.html`
- Alterar: `$SK/scripts/screencast.py` (`documentar_demo`, subcomando `pasta`)
- Alterar: `$SK/SKILL.md` (Fase 2, criação da pasta; seção Regravar) e `$SK/tests/smoke.sh` (caminho da demo)
- Teste: `$SK/tests/test_catalogo.py`

**Depende de:** Task 8

**Contrato que esta task publica:** `raiz_demos(caminho: Path) -> Path` · `pasta_demo(raiz: Path, tipo: str, slug: str, modulo: str | None = None, de: Path | None = None, hoje: str | None = None) -> Path` (tipos `fluxo-completo`, `funcionalidade`, `atualizacao`) · `registrar(demo: Path, roteiro, hoje: str | None = None) -> dict` (grava/atualiza `docs/demos/demos.json`) · `gerar_indice(dir_demos: Path) -> Path` agrupado · CLI `screencast.py pasta --tipo T --slug S [--modulo M] [--de PASTA]`

- [x] **Step 1: escrever os testes que falham**

`tests/test_catalogo.py`:

```python
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from catalogo import pasta_demo, registrar, raiz_demos  # noqa: E402
from documentar import gerar_indice  # noqa: E402
from roteiro import Roteiro, Capitulo, Passo  # noqa: E402


def _roteiro(titulo):
    return Roteiro(titulo, 'interno', [], [Capitulo(titulo, [
        Passo('01', 'a', {'abrir': '/clientes'}), Passo('02', 'b', {'clicar': '#salvar'}),
        Passo('03', 'c', {'abrir': '/pedidos/novo'})])])


def _demo(pasta: Path, titulo: str) -> Path:
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / 'guia.html').write_text(f'<title>{titulo}</title>', encoding='utf-8')
    return pasta


def test_pasta_demo_separa_fluxo_funcionalidade_e_atualizacao(tmp_path):
    func = pasta_demo(tmp_path, 'funcionalidade', 'cadastro-de-cliente', modulo='clientes')

    assert pasta_demo(tmp_path, 'fluxo-completo', 'jornada') == tmp_path / 'docs/demos/fluxo-completo/jornada'
    assert func == tmp_path / 'docs/demos/funcionalidades/clientes/cadastro-de-cliente'
    assert pasta_demo(tmp_path, 'atualizacao', 'campo-cnpj', de=func, hoje='2027-01-10') == \
        func / 'atualizacoes/2027-01-10-campo-cnpj'
    assert func.is_dir()


def test_pasta_demo_recusa_funcionalidade_sem_modulo_e_tipo_desconhecido(tmp_path):
    with pytest.raises(ValueError, match='modulo'):
        pasta_demo(tmp_path, 'funcionalidade', 'x')
    with pytest.raises(ValueError, match='tipo'):
        pasta_demo(tmp_path, 'outro', 'x')


def test_registrar_grava_tipo_modulo_e_rotas_e_atualiza_sem_duplicar(tmp_path):
    func = _demo(pasta_demo(tmp_path, 'funcionalidade', 'cadastro', modulo='clientes'), 'Cadastro')

    registrar(func, _roteiro('Cadastro'), hoje='2026-12-05')
    registrar(func, _roteiro('Cadastro de cliente'), hoje='2026-12-06')

    dados = json.loads((tmp_path / 'docs/demos/demos.json').read_text(encoding='utf-8'))
    assert dados == [{'caminho': 'funcionalidades/clientes/cadastro', 'tipo': 'funcionalidade',
                      'modulo': 'clientes', 'titulo': 'Cadastro de cliente',
                      'rotas': ['/clientes', '/pedidos/novo'], 'gravado_em': '2026-12-06', 'de': None}]


def test_galeria_agrupa_fluxo_modulos_atualizacoes_e_antigas(tmp_path):
    func = _demo(pasta_demo(tmp_path, 'funcionalidade', 'cadastro', modulo='clientes'), 'Cadastro')
    atu = _demo(pasta_demo(tmp_path, 'atualizacao', 'campo-cnpj', de=func, hoje='2027-01-10'), 'Campo CNPJ')
    jor = _demo(pasta_demo(tmp_path, 'fluxo-completo', 'jornada'), 'Jornada')
    _demo(tmp_path / 'docs/demos/2026-12-04-antiga', 'Antiga')
    for d, t in ((func, 'Cadastro'), (atu, 'Campo CNPJ'), (jor, 'Jornada')):
        registrar(d, _roteiro(t), hoje='2027-01-10')

    html = gerar_indice(raiz_demos(func)).read_text(encoding='utf-8')

    assert html.index('Fluxo completo') < html.index('Jornada') < html.index('Funcionalidades')
    assert 'clientes' in html and 'funcionalidades/clientes/cadastro/guia.html' in html
    assert 'funcionalidades/clientes/cadastro/atualizacoes/2027-01-10-campo-cnpj/guia.html' in html
    assert html.index('Cadastro') < html.index('Campo CNPJ')
    assert 'Sem categoria' in html and '2026-12-04-antiga/guia.html' in html
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd $SK && $PY -m pytest -q tests/test_catalogo.py`
Esperado: `ModuleNotFoundError: No module named 'catalogo'`

- [x] **Step 3: criar `scripts/catalogo.py`**

```python
"""Onde cada demo mora (tipo e módulo) e o manifesto docs/demos/demos.json."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

TIPOS = ('fluxo-completo', 'funcionalidade', 'atualizacao')


def raiz_demos(caminho: Path) -> Path:
    for p in [Path(caminho), *Path(caminho).parents]:
        if p.name == 'demos' and p.parent.name == 'docs':
            return p
    raise ValueError(f'{caminho} nao esta dentro de docs/demos')


def pasta_demo(raiz: Path, tipo: str, slug: str, modulo: str | None = None, de: Path | None = None,
               hoje: str | None = None) -> Path:
    base = Path(raiz) / 'docs/demos'
    if tipo == 'fluxo-completo':
        pasta = base / 'fluxo-completo' / slug
    elif tipo == 'funcionalidade':
        if not modulo:
            raise ValueError('funcionalidade precisa de modulo')
        pasta = base / 'funcionalidades' / modulo / slug
    elif tipo == 'atualizacao':
        if de is None:
            raise ValueError('atualizacao precisa da pasta da funcionalidade (de)')
        pasta = Path(de) / 'atualizacoes' / f'{hoje or dt.date.today().isoformat()}-{slug}'
    else:
        raise ValueError(f'tipo {tipo} desconhecido; use: {", ".join(TIPOS)}')
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta


def _classificar(rel: Path) -> tuple[str | None, str | None, str | None]:
    partes = rel.parts
    if 'atualizacoes' in partes:
        i = partes.index('atualizacoes')
        modulo = partes[1] if partes[0] == 'funcionalidades' else None
        return 'atualizacao', modulo, '/'.join(partes[:i])
    if partes[0] == 'fluxo-completo':
        return 'fluxo-completo', None, None
    if partes[0] == 'funcionalidades' and len(partes) >= 3:
        return 'funcionalidade', partes[1], None
    return None, None, None


def registrar(demo: Path, roteiro, hoje: str | None = None) -> dict:
    raiz = raiz_demos(demo)
    rel = Path(demo).resolve().relative_to(raiz.resolve())
    tipo, modulo, de = _classificar(rel)
    rotas = []
    for c in roteiro.capitulos:
        for p in c.passos:
            alvo = p.acao.get('abrir')
            if isinstance(alvo, str) and alvo not in rotas:
                rotas.append(alvo)
    item = {'caminho': rel.as_posix(), 'tipo': tipo, 'modulo': modulo, 'titulo': roteiro.titulo,
            'rotas': rotas, 'gravado_em': hoje or dt.date.today().isoformat(), 'de': de}
    arq = raiz / 'demos.json'
    dados = json.loads(arq.read_text(encoding='utf-8')) if arq.exists() else []
    dados = [d for d in dados if d['caminho'] != item['caminho']] + [item]
    arq.write_text(json.dumps(sorted(dados, key=lambda d: d['caminho']), ensure_ascii=False, indent=2),
                   encoding='utf-8')
    return item
```

- [x] **Step 4: galeria agrupada** — em `scripts/documentar.py`, troque a função `gerar_indice` inteira por:

```python
def _link(caminho: str, titulo: str, dir_demos: Path, data: str = '') -> str:
    pdf = f' · <a href="{caminho}/guia.pdf">PDF</a>' if (dir_demos / caminho / 'guia.pdf').exists() else ''
    quando = f' · {html.escape(data)}' if data else ''
    return f'<li><a href="{caminho}/guia.html">{html.escape(titulo)}</a>{quando}{pdf}</li>'


def gerar_indice(dir_demos: Path) -> Path:
    import json
    dir_demos = Path(dir_demos)
    arq = dir_demos / 'demos.json'
    demos = json.loads(arq.read_text(encoding='utf-8')) if arq.exists() else []
    demos = [d for d in demos if (dir_demos / d['caminho'] / 'guia.html').exists()]
    atualizacoes = {}
    for d in demos:
        if d['tipo'] == 'atualizacao':
            atualizacoes.setdefault(d['de'], []).append(d)
    blocos = []
    fluxos = [d for d in demos if d['tipo'] == 'fluxo-completo']
    if fluxos:
        blocos.append('<h2>Fluxo completo</h2><ul>' + ''.join(
            _link(d['caminho'], d['titulo'], dir_demos, d['gravado_em']) for d in fluxos) + '</ul>')
    funcs = [d for d in demos if d['tipo'] == 'funcionalidade']
    if funcs:
        partes = ['<h2>Funcionalidades</h2>']
        for modulo in sorted({d['modulo'] for d in funcs}):
            itens = []
            for d in (f for f in funcs if f['modulo'] == modulo):
                filhos = sorted(atualizacoes.get(d['caminho'], []), key=lambda a: a['caminho'])
                sub = ('<ul class="atualizacoes">' + ''.join(
                    _link(a['caminho'], a['titulo'], dir_demos, a['gravado_em']) for a in filhos) + '</ul>') if filhos else ''
                itens.append(_link(d['caminho'], d['titulo'], dir_demos, d['gravado_em'])[:-5] + sub + '</li>')
            partes.append(f'<h3>{html.escape(modulo)}</h3><ul>{"".join(itens)}</ul>')
        blocos.append(''.join(partes))
    registradas = {d['caminho'] for d in demos}
    antigas = sorted((p for p in dir_demos.iterdir() if (p / 'guia.html').exists() and p.name not in registradas),
                     reverse=True)
    if antigas:
        itens = []
        for d in antigas:
            titulo = re.search(r'<title>(.*?)</title>', (d / 'guia.html').read_text(encoding='utf-8'))
            itens.append(_link(d.name, titulo.group(1) if titulo else d.name, dir_demos, d.name[:10]))
        blocos.append('<h2>Sem categoria</h2><ul>' + ''.join(itens) + '</ul>')
    saida = dir_demos / 'index.html'
    saida.write_text(_preencher((ASSETS / 'index.html').read_text(encoding='utf-8'), {'itens': ''.join(blocos)}),
                     encoding='utf-8')
    return saida
```

Em `assets/index.html`, troque `<ul id="l">{{itens}}</ul>` por `<div id="l">{{itens}}</div>` e, no `<style>`, acrescente `h2{margin-top:32px} h3{margin:16px 0 4px;color:#55555c} .atualizacoes{margin-left:16px;font-size:14px}`. O script de busca continua filtrando os `li`.

- [x] **Step 5: ligar no maestro e no SKILL.md**

Em `scripts/screencast.py`:
- import: `from catalogo import pasta_demo, registrar, raiz_demos  # noqa: E402`
- em `documentar_demo`, troque `gerar_indice(demo.parent)` por:

```python
    try:
        registrar(demo, r)
        gerar_indice(raiz_demos(demo))
    except ValueError:
        gerar_indice(demo.parent)
```

- no `main`: acrescente `'pasta'` em `choices`, os argumentos `ap.add_argument('--tipo')`, `ap.add_argument('--slug')`, `ap.add_argument('--modulo')`, `ap.add_argument('--de', type=Path)` e o ramo:

```python
        elif a.comando == 'pasta':
            if not (a.tipo and a.slug):
                ap.error('pasta precisa de --tipo e --slug')
            print(pasta_demo(raiz, a.tipo, a.slug, a.modulo, a.de.resolve() if a.de else None).relative_to(raiz))
```

Em `SKILL.md`, Fase 2, troque a frase "Crie a pasta `docs/demos/<AAAA-MM-DD>-<slug>/` e escreva o `roteiro.yml` nela." por:

````markdown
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
mudou. Escreva o `roteiro.yml` dentro da pasta impressa.
````

E na seção **Regravar**, troque "ache a pasta em `docs/demos/`" por "ache a pasta pelo `docs/demos/demos.json`".

Em `tests/smoke.sh`, troque `D="$PROJ/docs/demos/2026-12-04-cadastro"; mkdir -p "$D"` por:

```bash
D="$PROJ/$($PY "$SK/scripts/screencast.py" pasta --raiz "$PROJ" --tipo funcionalidade --modulo clientes --slug cadastro)"
```

e, antes da linha final `echo "smoke ok ..."`, acrescente:

```bash
# 11. manifesto e galeria por categoria
$PY -c "import json,sys;d=json.load(open('$PROJ/docs/demos/demos.json'));sys.exit(0 if d[0]['caminho']=='funcionalidades/clientes/cadastro' and d[0]['tipo']=='funcionalidade' else 1)" || falha "demos.json"
grep -q 'funcionalidades/clientes/cadastro/guia.html' "$PROJ/docs/demos/index.html" || falha "galeria sem a categoria"
```

- [x] **Step 6: rodar tudo**

Rode: `cd $SK && $PY -m pytest -q tests && node --test tests/*.test.mjs && tests/smoke.sh`
Esperado: tudo verde e `smoke ok (...)`

- [x] **Step 7: conferir o visual**

Grave a demo do fixture fora do smoke (no scratchpad), com um `destacar: { alvo: "#lista li:last-child", texto: "Novo cliente aqui" }`, extraia um quadro do momento do holofote (`ffmpeg -ss <s> -i demo.mp4 -frames:v 1 q.png`) e abra com a ferramenta de leitura: tela escurecida em volta, anel visível, balão legível, CPF borrado.

---

### Task 10: Escolher só vídeo ou vídeo + guia

**Arquivos:**
- Alterar: `$SK/scripts/screencast.py` (`gravar`, `montar_demo`, `documentar_demo`, `main`)
- Alterar: `$SK/scripts/documentar.py` (`_link` e os filtros de `gerar_indice`)
- Alterar: `$SK/SKILL.md` (Fase 1 e o comando da Fase 5 a 7)
- Teste: `$SK/tests/test_catalogo.py`, `$SK/tests/test_screencast.py`

**Depende de:** Task 9

**Contrato que esta task publica:** `gravar(..., guia: bool = True)` · `documentar_demo(roteiro_path, r=None, guia: bool = True)` · CLI `gravar --sem-guia` · a demo só com vídeo entra na galeria com link para `demo.mp4`

- [x] **Step 1: escrever os testes que falham**

Acrescente a `tests/test_catalogo.py`:

```python
def test_galeria_liga_para_o_video_quando_a_demo_nao_tem_guia(tmp_path):
    func = pasta_demo(tmp_path, 'funcionalidade', 'so-video', modulo='clientes')
    (func / 'demo.mp4').write_bytes(b'x')
    registrar(func, _roteiro('Só vídeo'), hoje='2027-01-10')

    html = gerar_indice(raiz_demos(func)).read_text(encoding='utf-8')

    assert 'funcionalidades/clientes/so-video/demo.mp4' in html
    assert 'so-video/guia.html' not in html
```

Acrescente a `tests/test_screencast.py`:

```python
def test_documentar_sem_guia_nao_gera_guia_nem_pdf_e_registra_a_demo(tmp_path, monkeypatch):
    import json
    import screencast
    demo = tmp_path / 'docs/demos/funcionalidades/clientes/x'
    (demo / '.tmp').mkdir(parents=True)
    (demo / '.tmp/atrasos.json').write_text(json.dumps({'01': 0.4}))
    (demo / 'demo.mp4').write_bytes(b'x')
    (demo / 'roteiro.yml').write_text('titulo: X\npassos:\n  - { fala: "a", acao: { clicar: "#a" } }\n', encoding='utf-8')
    chamadas = []
    monkeypatch.setattr(screencast, 'gerar_guia', lambda *a: chamadas.append('guia'))
    monkeypatch.setattr(screencast, 'gerar_pdf', lambda *a: chamadas.append('pdf'))

    screencast.documentar_demo(demo / 'roteiro.yml', guia=False)

    assert chamadas == []
    dados = json.loads((tmp_path / 'docs/demos/demos.json').read_text(encoding='utf-8'))
    assert dados[0]['caminho'] == 'funcionalidades/clientes/x'
    assert 'clientes/x/demo.mp4' in (tmp_path / 'docs/demos/index.html').read_text(encoding='utf-8')
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd $SK && $PY -m pytest -q tests/test_catalogo.py tests/test_screencast.py -k "sem_guia or nao_tem_guia"`
Esperado: 2 FALHAS (`TypeError: documentar_demo() got an unexpected keyword argument 'guia'` e o link para `demo.mp4` ausente)

- [x] **Step 3: galeria aceita demo só com vídeo** — em `scripts/documentar.py`:

Troque a função `_link` por:

```python
def _link(caminho: str, titulo: str, dir_demos: Path, data: str = '') -> str:
    pasta = dir_demos / caminho
    alvo = 'guia.html' if (pasta / 'guia.html').exists() else 'demo.mp4'
    pdf = f' · <a href="{caminho}/guia.pdf">PDF</a>' if (pasta / 'guia.pdf').exists() else ''
    quando = f' · {html.escape(data)}' if data else ''
    return f'<li><a href="{caminho}/{alvo}">{html.escape(titulo)}</a>{quando}{pdf}</li>'
```

Em `gerar_indice`, troque o filtro do manifesto por:

```python
    demos = [d for d in demos if (dir_demos / d['caminho'] / 'guia.html').exists()
             or (dir_demos / d['caminho'] / 'demo.mp4').exists()]
```

- [x] **Step 4: maestro** — em `scripts/screencast.py`:

`documentar_demo` passa a ser:

```python
def documentar_demo(roteiro_path: Path, r=None, guia: bool = True) -> Path:
    demo = roteiro_path.parent
    r = r or carregar(roteiro_path)
    if guia:
        atrasos = json.loads((demo / '.tmp/atrasos.json').read_text(encoding='utf-8'))
        caps = demo / '.tmp/capitulos.json'
        videos_cap = json.loads(caps.read_text(encoding='utf-8')) if caps.exists() else []
        gerar_pdf(gerar_guia(demo, r, atrasos, videos_cap))
    try:
        registrar(demo, r)
        gerar_indice(raiz_demos(demo))
    except ValueError:
        gerar_indice(demo.parent)
    return demo
```

`montar_demo(roteiro_path, r=None, guia: bool = True)` repassa: troque o `return documentar_demo(roteiro_path, r)` do fim por `return documentar_demo(roteiro_path, r, guia)`.

`gravar` ganha o parâmetro `guia: bool = True` (depois de `manter_tmp`) e troca `montar_demo(roteiro_path, r)` por `montar_demo(roteiro_path, r, guia)`.

No `main`: `ap.add_argument('--sem-guia', action='store_true', help='entrega so o video, sem guia HTML e PDF')` e, no ramo `gravar`, passe `guia=not a.sem_guia` na chamada de `gravar`.

- [x] **Step 5: SKILL.md**

Na Fase 1, acrescente à lista de perguntas (ela continua numa só chamada de `AskUserQuestion`):

```markdown
- **Entrega:** **só o vídeo** ou **vídeo + guia** (passo a passo em HTML e PDF). Padrão: vídeo + guia.
```

No comando da Fase 5 a 7, acrescente uma linha depois do bloco: "Escolheu só o vídeo? Acrescente `--sem-guia`: o guia e o PDF não são gerados, e a demo entra na galeria com link para o `demo.mp4`."

- [x] **Step 6: rodar e confirmar que passa**

Rode: `cd $SK && $PY -m pytest -q tests && tests/smoke.sh`
Esperado: tudo verde e `smoke ok (...)`

---

### Task 11: Publicar (v0.2.0)

**Arquivos:**
- Alterar: `CHANGELOG.md`
- Alterar (pelo sync): `plugins/sw-screencast/`, `.claude-plugin/marketplace.json`, `README.md`

**Depende de:** Task 10

- [x] **Step 1: limpar caches e sincronizar**

```bash
cd ~/.claude/skills/sw-screencast && find . -name __pycache__ -o -name .pytest_cache | xargs rm -rf
cd /var/www/ai-marketplace && make sync SKILL=sw-screencast BUMP=minor
```

Esperado: `versão: 0.2.0`.

- [x] **Step 2: CHANGELOG** — em `[Não publicado]` › `### Adicionado`, no topo:

```markdown
- `sw-screencast` (v0.2.0): **storyboard antes de gravar e falas que explicam.** Novo comando
  `storyboard`: ensaia, gera as vozes (com cache em `.vozes/`, reaproveitado pelo `gravar`) e manda
  imagens com print real, fala, ação e tempos de cada passo, para aprovar pelo chat. Ritmo ajustado
  sozinho (alerta de silêncio acima de 2 s e de tela parada acima de 4 s, até 2 rodadas) e ajuste por
  comentário ("corta o 3"). Falas dizem o que fazer e onde afeta o sistema, a partir do código; a
  consequência principal ganha passos `efeito: true` que mostram onde o dado aparece. Destaque novo
  com holofote e balão (`destacar: { alvo, texto }`). Voz sempre em pt-BR: siglas, valores em real,
  porcentagens e termos em inglês viram a forma falada antes da voz (a legenda fica igual), e a voz
  padrão passa a ser a Francisca. Demos organizadas por tipo e módulo (`fluxo-completo/`,
  `funcionalidades/<modulo>/`, `atualizacoes/` dentro de cada funcionalidade), com manifesto
  `demos.json` para achar o vídeo existente antes de gravar uma atualização. Escolha da entrega: só
  vídeo (`--sem-guia`) ou vídeo + guia HTML e PDF.
```

- [x] **Step 3: gate de segurança**

```bash
cd /var/www/ai-marketplace && git add plugins/sw-screencast CHANGELOG.md .claude-plugin/marketplace.json README.md \
  docs/specs/2026-12-05-sw-screencast-storyboard-ritmo-e-falas-com-consequencia docs/specs/README.md && make check
if git diff --cached | grep -nE '^\+.*(/home/|/Users/|tmp/claude-1000)' | grep -v 'grep -'; then echo "CAMINHO PESSOAL"; else echo "caminhos ok"; fi
```

Esperado: `make check` verde e `caminhos ok`. Commit e push só com o sim do dono.

## Ajustes durante a execução
- **2026-12-05** — Plano aprovado: Subagent-Driven, juiz no fim, sw-code-review no fim. Base da revisão final: 3fcf40dd176b8b3927dd05cac0068ae6f68222c7
- **2026-12-05** — Spec revisado antes da execução (holofote, voz pt-BR, pastas por categoria): tasks 7-9 novas, publicar virou task 10; plano reaprovado.
- **2026-12-05** — Task 1 (spike): mesma fala 3× deu a mesma duração nas duas vozes (Thalita 5,664 s; Antonio 6,36 s; variação 0 ms). Suposição confirmada.
- **2026-12-05** — Tasks 2 e 3 em paralelo, sem divergência: 56 testes verdes.
- **2026-12-05** — Task 4: 58 testes verdes; PNG real de 1600 px conferido (fala escapada, tempos e selos legíveis).
- **2026-12-05** — o dono pediu escolher a entrega (só vídeo ou vídeo + guia): nova Task 10; publicar virou Task 11.
- **2026-12-05** — Task 5: 61 testes verdes. Três fakes de teste ajustados (gerar_voz falso escreve o wav, `storyboard.duracao` patchado no 2º gravar, `mkdir(exist_ok=True)` no ensaio falso). Smoke: 1 falha intermitente em 7 rodadas (blackdetect achou 2 flashes para 3 passos no `sincronia.py`); 6 ok. Investigar na revisão final.
- **2026-12-05** — Task 6: 61 pytest + 10 node verdes, smoke ok. Storyboard real do fixture: 3 vozes em cache, sem alertas. Observação: em quadros de ~370 px, o print de uma tela 1920 fica pequeno para ler texto miúdo (no fixture, ilegível).
- **2026-12-05** — Task 7: 62 pytest + 11 node verdes, smoke ok; holofote conferido em screenshot (escurecido, anel, balão legível, CPF borrado). Teste do holofote ganhou try/finally para não travar o `node --test` quando falha.
- **2026-12-05** — Task 8: 68 pytest + 11 node verdes, smoke ok. Áudio real com Francisca: siglas, R$ 1.250,90, dashboard e 15% saíram na forma falada.
- **2026-12-05** — Task 9: 72 pytest + 11 node verdes, smoke ok; galeria agrupada conferida em screenshot. Step 7 (quadro do holofote no vídeo) coberto pela conferência da Task 7 e fica para o juiz final.
- **2026-12-05** — Task 10: 74 pytest + 11 node verdes, smoke ok. Fase 1 passou a ter 5 perguntas possíveis (limite de 4 por chamada): Entrega vai numa segunda chamada quando sobrarem 5.
- **2026-12-05** — Juiz e sw-code-review: 12 achados (3 médios, resto leve) + prints ilegíveis. Dono escolheu corrigir todos: galeria (demo antiga, atualização de fluxo, escape duplo), `ForaDeDemos`/`ManifestoCorrompido`, `--sem-guia` lembrado em `.tmp/entrega.json`, teste gravado = aprovado, SKILL.md (fases renumeradas: storyboard é a 3, gravar a 4, entregar a 5), chave do cache com modelo/amostra, gravação atômica da voz, pronúncia (login, e-mail, barra, siglas só conhecidas ou sem vogal, romanos de capítulo, centavos com 1 dígito, milhões), holofote abaixo do cursor e acompanhando a rolagem, zoom `NN-zoom.png` no ensaio. Recorte mínimo de 480 px (dono escolheu entre 480/4 colunas, 960/2 colunas e 640/3 colunas). 99 pytest + 13 node verdes, smoke ok; storyboard real legível.
- **2026-12-05** — Task 11: sync v0.2.0, CHANGELOG, `make check` verde; grep de caminho só acusou a linha da restrição que cita `/home/` como padrão (falso positivo). Dossiê concluído; commit e push aguardando o dono.
