# tests/apoio_inicio.py
"""Monta o Início, "O que fazer" e os certificados com só o que o teste declara."""
from lib import capa
from lib.orcamento_paginas import cortes
from lib.partes import _fazer, _inicio
from lib.urgencia import acoes


def render_capa(ctx, nota, resumo="", faltou=()):
    ctx = {"alvos": [], "aceites": [], "clusters_mudos": [], "parcial": False, "tendencias": {}, "historico": {}, "gerado_em": None, "motivo_do_que_faltou": None,
           "corte": cortes({}), "html": {"balanco": "", "fora": ""}, **ctx,
           "nota": nota, "resumo_html": resumo, "faltou": list(faltou),
           "acoes": acoes(ctx.get("recomendacoes") or [], ctx.get("achados") or [], set())}
    partes = [_inicio(ctx, []), _fazer(ctx)]
    return "".join(p["resposta"] + p.get("anel", "") + p["apoio"] + "".join(p["blocos"]) for p in partes) \
        + capa._certificados(ctx.get("certificados") or [])
