"""Storyboard da demo: vozes com cache, ritmo por passo e imagens para o chat."""
from __future__ import annotations

import hashlib
import html
import os
import subprocess
from pathlib import Path
from typing import Callable

from documentar import _preencher
from voz import ajustes_clonada, caminho_amostra, duracao

POR_PAGINA = 8
SILENCIO_S = 2.0
TELA_PARADA_S = 4.0
CHARS_POR_S = 14
ASSETS = Path(__file__).resolve().parents[1] / 'assets'
ROTULOS = {'silencio': 'silêncio', 'tela_parada': 'tela parada'}
ORIGENS = {'glossario': 'glossário', 'lista': 'sigla', 'silaba': 'sílaba', 'termo': 'termo'}


def chave_voz(voz: dict, fala: str) -> str:
    # 'frases-v3': blocos de frases (junção e pausa do estilo), 80 ms de respiro no fim de cada bloco e
    # volume igualado; trocar o jeito de gerar muda a versão e regera o cache antigo
    partes = ['frases-v3'] + [str(voz.get(k, '')) for k in ('motor', 'nome', 'velocidade', 'tom', 'modelo', 'amostra',
                                                             'pausa_ponto', 'juntar')]
    if voz.get('motor') == 'chatterbox':
        amostra = caminho_amostra(voz)
        st = amostra.stat() if amostra.exists() else None
        partes += [str(amostra), str(st.st_mtime_ns) if st else '', str(st.st_size) if st else '']
        partes += [f'{k}={v}' for k, v in sorted(ajustes_clonada(voz).items())]
    return hashlib.sha1('|'.join([*partes, fala]).encode('utf-8')).hexdigest()


def voz_em_cache(dir_vozes: Path, voz: dict, fala: str,
                 gerar: Callable[[str, str, Path, dict], float]) -> tuple[Path, float]:
    chave = chave_voz(voz, fala)
    wav = Path(dir_vozes) / f'{chave}.wav'
    if wav.exists() and wav.stat().st_size > 0:
        return wav, duracao(wav)
    wav.parent.mkdir(parents=True, exist_ok=True)
    parcial = wav.with_name(f'{chave}.parcial.wav')
    try:
        segundos = gerar(voz['motor'], fala, parcial, voz)
    except BaseException:
        parcial.unlink(missing_ok=True)
        raise
    os.replace(parcial, wav)
    return wav, segundos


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


def _s(segundos: float) -> str:
    return f'{segundos:.1f}'.replace('.', ',') + ' s'


def resumo_acao(acao: dict) -> str:
    verbo, alvo = next(iter(acao.items()))
    if isinstance(alvo, dict):
        alvo = alvo['alvo'] if verbo == 'destacar' and 'alvo' in alvo else ', '.join(alvo)
    return f'{verbo} {alvo}'[:60]


def faixa_pronuncia(itens: list, trocas: dict[str, list[dict]] | None) -> str:
    unicas = []
    for p in itens:
        for t in (trocas or {}).get(p.id, []):
            if t not in unicas:
                unicas.append(t)
    if not unicas:
        return ''
    linhas = ''.join(f'<li>{html.escape(t["termo"])} → {html.escape(t["dito"])} '
                     f'({ORIGENS[t["origem"]]})</li>' for t in unicas)
    return f'<section class="pronuncia"><h2>Pronúncia</h2><ul>{linhas}</ul></section>'


def gerar_html(roteiro, ritmo: list[dict], voz_rotulo: str, pagina: int, total_paginas: int,
               itens: list, dir_prints: str, raiz: Path | None = None,
               trocas: dict[str, list[dict]] | None = None) -> str:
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
        zoom = raiz is not None and (Path(raiz) / dir_prints / f'{p.id}-zoom.png').exists()
        quadros.append(
            f'<article class="quadro"><img src="{dir_prints}/{p.id}{"-zoom" if zoom else ""}.png" alt="">'
            f'<div class="corpo"><div class="topo"><span class="num">{p.id}</span>{selos}</div>'
            f'<p class="fala">{html.escape(p.fala)}</p>'
            f'<p class="acao">{html.escape(resumo_acao(p.acao))}</p>'
            f'<p class="tempo">fala {_s(r["fala_s"])} · ação {_s(r["acao_s"])}</p></div></article>')
    resumo = (f'{len(ritmo)} passos · total estimado {_s(total)} · voz {html.escape(voz_rotulo)}'
              f' · página {pagina} de {total_paginas}')
    return _preencher((ASSETS / 'storyboard.html').read_text(encoding='utf-8'),
                      {'titulo': html.escape(roteiro.titulo), 'resumo': resumo, 'quadros': ''.join(quadros),
                       'pronuncia': faixa_pronuncia(itens, trocas)})


def gerar_pngs(demo: Path, roteiro, ritmo: list[dict], voz_rotulo: str,
               trocas: dict[str, list[dict]] | None = None) -> list[Path]:
    demo = Path(demo)
    for velho in demo.glob('storyboard-*.png'):
        velho.unlink()
    passos = [p for c in roteiro.capitulos for p in c.passos]
    grupos = paginas(passos)
    saidas = []
    for i, grupo in enumerate(grupos, 1):
        pagina_html = demo / '.tmp' / f'storyboard-{i:02d}.html'
        pagina_html.write_text(gerar_html(roteiro, ritmo, voz_rotulo, i, len(grupos), grupo, 'ensaio/passos',
                                          demo / '.tmp', trocas=trocas),
                               encoding='utf-8')
        png = demo / f'storyboard-{i:02d}.png'
        subprocess.run(['node', str(Path(__file__).with_name('png.mjs')), str(pagina_html), str(png)],
                       check=True, env=os.environ.copy())
        saidas.append(png)
    return saidas
