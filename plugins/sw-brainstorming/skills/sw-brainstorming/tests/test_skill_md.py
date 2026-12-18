"""O que a SKILL.md promete sobre tarefa grande: medir, fatiar e ler o mapa."""
import unittest
from pathlib import Path

# Espaços normalizados: a quebra de linha do Markdown não pode reprovar o teste.
SKILL = " ".join((Path(__file__).resolve().parent.parent / "SKILL.md").read_text(encoding="utf-8").split())


class TarefaGrande(unittest.TestCase):
    def test_mede_o_tamanho_e_no_g_propoe_fatias_verticais(self):
        for trecho in ("## Tarefa grande: medir e fatiar", "**Fatiar assim / Ajustar as fatias / Seguir inteiro**",
                       "nunca uma camada", "--mapa-de <slug-do-mapa> --fatia 1"):
            self.assertIn(trecho, SKILL)

    def test_fatia_le_o_mapa_e_trata_impacto_nos_dois_sentidos(self):
        for trecho in ("leia o mapa antes da primeira pergunta", "*para frente*", "*para trás*"):
            self.assertIn(trecho, SKILL)

    def test_checklist_mede_antes_de_perguntar(self):
        self.assertLess(SKILL.index("1b. **Medir o tamanho**"), SKILL.index("2. **Profundidade + perguntas**"))
