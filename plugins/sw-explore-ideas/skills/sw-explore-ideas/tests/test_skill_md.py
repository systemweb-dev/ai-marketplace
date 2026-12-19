"""O que a SKILL.md promete: rodadas com pesquisa, privacidade da busca, documento e passagem com o sim."""
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SKILL = " ".join((RAIZ / "SKILL.md").read_text(encoding="utf-8").split())
RODADAS = " ".join((RAIZ / "references" / "rodadas.md").read_text(encoding="utf-8").split())


class Rodadas(unittest.TestCase):
    def test_regra_de_qualidade_e_os_quatro_tipos_de_pergunta(self):
        self.assertIn("pelo menos 1 fato pesquisado com link e 1 pergunta nova", SKILL)
        for tipo in ("**Aprofundar**", "**Contrastar**", "**Cenário**", "**Sugestão**"):
            self.assertIn(tipo, RODADAS)

    def test_busca_nunca_leva_dado_privado(self):
        self.assertIn("nunca nome de cliente, código ou caminho interno", SKILL)

    def test_documento_e_passagem_com_o_sim(self):
        for trecho in ("ideas.py list", "`--onde pessoal`", "ideas.py handoff",
                       "só com o sim", "sw-brainstorming"):
            self.assertIn(trecho, SKILL)

    def test_descricao_tem_a_fronteira(self):
        self.assertIn("NÃO use quando o usuário já sabe o que quer construir", SKILL)
