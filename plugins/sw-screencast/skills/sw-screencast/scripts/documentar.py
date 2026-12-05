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
