"""O que a SKILL.md e o blocos.md prometem sobre figuras."""
import re
from pathlib import Path

import figura

RAIZ = Path(__file__).resolve().parent.parent
# Espaços normalizados: a quebra de linha do Markdown não pode reprovar o teste.
SKILL = " ".join((RAIZ / "SKILL.md").read_text(encoding="utf-8").split())
BLOCOS = (RAIZ / "references" / "blocos.md").read_text(encoding="utf-8")


def test_skill_diz_quando_usar_figura_e_o_limite():
    # Assert
    for trecho in ("**Figura quando ajuda.**", "no máximo uma por seção", "nunca como enfeite", "`papel`"):
        assert trecho in SKILL
    assert "No máximo 2 por página" not in SKILL


def test_blocos_mostra_o_no_em_objeto_com_icone_e_papel():
    # Assert
    assert '"icone":"' in BLOCOS and '"papel":"' in BLOCOS
    for nome in figura.ICONES:
        assert nome in BLOCOS


def test_blocos_tem_um_exemplo_valido_de_cada_tipo():
    # Act
    _, avisos = figura.expandir(BLOCOS)
    # Assert
    for tipo in ("fluxo", "memoria", "camadas", "sequencia", "ciclo", "linha-do-tempo", "pilha", "comparacao", "arvore"):
        assert f'"tipo":"{tipo}"' in BLOCOS, tipo
        assert f"`{tipo}`" in SKILL, tipo
    assert avisos == []


def test_skill_e_blocos_ensinam_a_cena(monkeypatch):
    # Arrange
    import cena
    monkeypatch.setattr(cena, "checar_svg", lambda svg: [])
    # Act
    _, avisos = figura.expandir(BLOCOS)
    # Assert
    assert "**Cena quando há metáfora.**" in SKILL and "no máximo uma por tópico" in SKILL
    assert "<figure data-cena" in BLOCOS and avisos == []


def test_skill_e_blocos_ensinam_o_passo_a_passo(monkeypatch):
    # Arrange
    import cena
    monkeypatch.setattr(cena, "checar_svg", lambda svg: [])
    # Act
    saida, avisos = figura.expandir(BLOCOS)
    # Assert
    assert '"passos":[' in BLOCOS and 'data-passo="1"' in BLOCOS and "▶ passo a passo" in SKILL
    assert re.search(r'<figure class="fig fig-cena" data-passos=', saida) and avisos == []


def test_skill_e_blocos_ensinam_tabela_e_macete():
    # Assert
    assert "## Tabela e macete" in BLOCOS and '<div class="macete">' in BLOCOS and '<span class="selo">' in BLOCOS
    assert "**Tabela ou macete.**" in SKILL and "`<table>` com `<thead>`" in SKILL
