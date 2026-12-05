"""Gera o guia HTML, o PDF e a galeria de demos."""
from __future__ import annotations

import datetime as dt
import html
import os
import re
import subprocess
from pathlib import Path

from catalogo import TIPOS, ler_manifesto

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


def _link(caminho: str, titulo: str, dir_demos: Path, data: str = '') -> str:
    pasta = dir_demos / caminho
    alvo = 'guia.html' if (pasta / 'guia.html').exists() else 'demo.mp4'
    pdf = f' · <a href="{caminho}/guia.pdf">PDF</a>' if (pasta / 'guia.pdf').exists() else ''
    quando = f' · {html.escape(data)}' if data else ''
    return f'<li><a href="{caminho}/{alvo}">{html.escape(titulo)}</a>{quando}{pdf}</li>'


def gerar_indice(dir_demos: Path) -> Path:
    dir_demos = Path(dir_demos)
    demos = [d for d in ler_manifesto(dir_demos) if (dir_demos / d['caminho'] / 'guia.html').exists()
             or (dir_demos / d['caminho'] / 'demo.mp4').exists()]
    pais = {d['caminho'] for d in demos if d['tipo'] in ('fluxo-completo', 'funcionalidade')}
    atualizacoes, sem_categoria = {}, []
    for d in demos:
        if d['tipo'] == 'atualizacao' and d['de'] in pais:
            atualizacoes.setdefault(d['de'], []).append(d)
        elif d['tipo'] not in TIPOS or d['tipo'] == 'atualizacao':
            sem_categoria.append(d)

    def com_atualizacoes(d):
        filhos = sorted(atualizacoes.get(d['caminho'], []), key=lambda a: a['caminho'])
        sub = ('<ul class="atualizacoes">' + ''.join(
            _link(a['caminho'], a['titulo'], dir_demos, a['gravado_em']) for a in filhos) + '</ul>') if filhos else ''
        return _link(d['caminho'], d['titulo'], dir_demos, d['gravado_em'])[:-5] + sub + '</li>'
    blocos = []
    fluxos = [d for d in demos if d['tipo'] == 'fluxo-completo']
    if fluxos:
        blocos.append('<h2>Fluxo completo</h2><ul>' + ''.join(com_atualizacoes(d) for d in fluxos) + '</ul>')
    funcs = [d for d in demos if d['tipo'] == 'funcionalidade']
    if funcs:
        partes = ['<h2>Funcionalidades</h2>']
        for modulo in sorted({d['modulo'] for d in funcs}):
            itens = [com_atualizacoes(d) for d in funcs if d['modulo'] == modulo]
            partes.append(f'<h3>{html.escape(modulo)}</h3><ul>{"".join(itens)}</ul>')
        blocos.append(''.join(partes))
    registradas = {d['caminho'] for d in demos}
    antigas = sorted((p for p in dir_demos.iterdir() if (p / 'guia.html').exists() and p.name not in registradas),
                     reverse=True)
    if antigas or sem_categoria:
        itens = [_link(d['caminho'], d['titulo'], dir_demos, d['gravado_em'])
                 for d in sorted(sem_categoria, key=lambda d: d['caminho'], reverse=True)]
        for d in antigas:
            titulo = re.search(r'<title>(.*?)</title>', (d / 'guia.html').read_text(encoding='utf-8'))
            itens.append(_link(d.name, html.unescape(titulo.group(1)) if titulo else d.name, dir_demos, d.name[:10]))
        blocos.append('<h2>Sem categoria</h2><ul>' + ''.join(itens) + '</ul>')
    saida = dir_demos / 'index.html'
    saida.write_text(_preencher((ASSETS / 'index.html').read_text(encoding='utf-8'), {'itens': ''.join(blocos)}),
                     encoding='utf-8')
    return saida
