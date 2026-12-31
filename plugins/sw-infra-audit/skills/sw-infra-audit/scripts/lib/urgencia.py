"""A urgência de cada ação: agora, esta semana ou quando der.

Quem diz é a IA, que conhece a rodada; calada, vale a gravidade. Não mexe na nota nem na gravidade.
"""
from lib.capa import _problemas_prioritarios
from lib.regras import PARTE_DA_REGRA, REGRAS_DE_INVASAO, REGRAS_DE_NOVIDADE

URGENCIAS = ("agora", "semana", "depois")
DO_IMPACTO = {"crítico": "agora", "critico": "agora", "alto": "agora", "baixo": "depois"}


def urgencia(item):
    if item.get("regra") in REGRAS_DE_INVASAO:
        return "agora"                # a IA não rebaixa uma possível invasão
    if item.get("regra") in ("arquivo_a_conferir", *REGRAS_DE_NOVIDADE):
        return "semana"               # nem transforma uma dúvida em urgência
    return item.get("urgencia") or DO_IMPACTO.get(str(item.get("impacto") or "").strip().lower(), "semana")


def conferir_recomendacoes(recomendacoes):
    """A mensagem diz a posição do item, e nunca o texto: ele pode ter credencial."""
    for n, r in enumerate(recomendacoes or [], 1):
        if not isinstance(r, dict):
            raise ValueError(f"recomendacoes: o item {n} não é um objeto")
        if r.get("urgencia") is not None and r["urgencia"] not in URGENCIAS:
            raise ValueError(f"recomendacoes: `urgencia` do item {n} precisa ser {', '.join(URGENCIAS)}")
        if r.get("conferir") is not None and not isinstance(r["conferir"], str):
            raise ValueError(f"recomendacoes: `conferir` do item {n} precisa ser texto")


def acoes(recomendacoes, achados, visiveis, ferramentas=()):
    """Uma ação por recomendação e uma por problema que nenhuma recomendação cobre.

    `parte` é onde o motivo está explicado; None quer dizer que o próprio cartão explica: a regra não
    está à vista (só em contagem, aceita, esperada ou ausente) ou a recomendação não tem regra.
    """
    lista = [dict(r, urgencia=urgencia(r), da_ia=True, ancora=f'regra-{r.get("regra")}',
                  parte=PARTE_DA_REGRA.get(r.get("regra")) if r.get("regra") in visiveis else None,
                  assunto=PARTE_DA_REGRA.get(r.get("regra")) or ("ferramentas" if r.get("alvo") in ferramentas else None))
             for r in recomendacoes]
    for p in _problemas_prioritarios(achados, {r.get("regra") for r in recomendacoes}):
        parte = PARTE_DA_REGRA.get(p["regra"], "sistemas")
        # o problema mostrado só em contagem não tem bloco próprio: o link vai para a parte
        ancora = f'regra-{p["regra"]}' if p["regra"] in visiveis else parte
        lista.append(dict(p, urgencia=urgencia(p), da_ia=False, parte=parte, assunto=parte, ancora=ancora))
    return lista
