"""O que a SKILL.md promete sobre fatia de mapa e pedido novo no meio da execução."""
import unittest
from pathlib import Path

# Espaços normalizados: a quebra de linha do Markdown não pode reprovar o teste.
SKILL = " ".join((Path(__file__).resolve().parent.parent / "SKILL.md").read_text(encoding="utf-8").split())


class Fatias(unittest.TestCase):
    def test_fim_de_fatia_atualiza_o_mapa_e_oferece_a_proxima(self):
        for trecho in ("**Fatia de um mapa**", "Decisões que valem para todas as fatias",
                       "**Começar a fatia N / Depois**"):
            self.assertIn(trecho, SKILL)

    def test_pedido_novo_nao_vai_para_o_log_de_ajustes(self):
        for trecho in ("**Pedido novo no meio da execução:**",
                       "**Entra nesta fatia**", "**Nova fatia no mapa**", "**Descartar**"):
            self.assertIn(trecho, SKILL)
