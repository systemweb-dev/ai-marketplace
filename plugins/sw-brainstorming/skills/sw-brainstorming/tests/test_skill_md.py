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


class Fronteira(unittest.TestCase):
    def test_descricao_manda_ideia_solta_para_a_sw_explore_ideas(self):
        self.assertNotIn('"bora pensar nessa ideia"', SKILL)
        self.assertIn("ideia ainda solta, sem algo definido para construir", SKILL)
        self.assertIn("(sw-explore-ideas)", SKILL)

    def test_recebe_o_documento_de_ideia_sem_repetir_perguntas(self):
        for trecho in ("**Veio da sw-explore-ideas?**", "não repita as perguntas",
                       "sem algo definido para construir, ofereça a `sw-explore-ideas`"):
            self.assertIn(trecho, SKILL)
