"""Onde cada demo mora (tipo e módulo) e o manifesto docs/demos/demos.json."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

TIPOS = ('fluxo-completo', 'funcionalidade', 'atualizacao')


class ForaDeDemos(ValueError):
    pass


class ManifestoCorrompido(Exception):
    pass


def raiz_demos(caminho: Path) -> Path:
    for p in [Path(caminho), *Path(caminho).parents]:
        if p.name == 'demos' and p.parent.name == 'docs':
            return p
    raise ForaDeDemos(f'{caminho} nao esta dentro de docs/demos')


def ler_manifesto(dir_demos: Path) -> list[dict]:
    arq = Path(dir_demos) / 'demos.json'
    if not arq.exists():
        return []
    try:
        return json.loads(arq.read_text(encoding='utf-8'))
    except json.JSONDecodeError:
        raise ManifestoCorrompido('docs/demos/demos.json está corrompido: corrija ou apague') from None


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
    if tipo is None:
        return item
    arq = raiz / 'demos.json'
    dados = ler_manifesto(raiz)
    dados = [d for d in dados if d['caminho'] != item['caminho']] + [item]
    arq.write_text(json.dumps(sorted(dados, key=lambda d: d['caminho']), ensure_ascii=False, indent=2),
                   encoding='utf-8')
    return item
