"""O que a SKILL.md e o blocos.md prometem sobre figuras."""
from pathlib import Path

import figura

RAIZ = Path(__file__).resolve().parent.parent
# Espaços normalizados: a quebra de linha do Markdown não pode reprovar o teste.
SKILL = " ".join((RAIZ / "SKILL.md").read_text(encoding="utf-8").split())
BLOCOS = (RAIZ / "references" / "blocos.md").read_text(encoding="utf-8")


def test_skill_diz_quando_usar_figura_e_o_limite():
    # Assert
    for trecho in ("**Figura quando ajuda.**", "No máximo 2 por página", "nunca como enfeite"):
        assert trecho in SKILL


def test_blocos_tem_um_exemplo_valido_de_cada_tipo():
    # Act
    _, avisos = figura.expandir(BLOCOS)
    # Assert
    for tipo in ("fluxo", "memoria", "camadas"):
        assert f'"tipo":"{tipo}"' in BLOCOS
    assert avisos == []
