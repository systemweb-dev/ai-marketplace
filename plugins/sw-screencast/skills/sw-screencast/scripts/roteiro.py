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
    efeito: bool = False
    origem: str = ''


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
    estilo: str | None = None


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
    if verbo == 'destacar':
        arg = acao['destacar']
        if not (isinstance(arg, str) and arg.strip()) and not (isinstance(arg, dict) and str(arg.get('alvo', '')).strip()):
            raise RoteiroInvalido(f'passo {pid}: destacar precisa de um seletor ou de alvo')
    efeito = bruto.get('efeito', False)
    if not isinstance(efeito, bool):
        raise RoteiroInvalido(f'passo {pid}: efeito precisa ser true ou false')
    return Passo(pid, str(bruto['fala']).strip(), acao, efeito, str(bruto.get('origem') or ''))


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
    for cap in capitulos:
        if not cap.passos:
            raise RoteiroInvalido(f'capitulo {cap.titulo} sem passos')
    return Roteiro(titulo, str(dados.get('publico', 'interno')), list(dados.get('mascarar') or []), capitulos,
                   str(dados['estilo']).strip() if dados.get('estilo') else None)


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
