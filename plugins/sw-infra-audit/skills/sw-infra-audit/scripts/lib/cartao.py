"""O que se cobra de quem lê: achado esperado descreve o normal e fica de fora."""
from lib.regras import esperada

ROTULO = {"critical": "Crítico", "high": "Alto", "medium": "Médio", "low": "Baixo", "info": "Informativo"}


def cobrados(achados):
    return [a for a in achados if not a.get("esperada") and not esperada(a.get("regra"))]
