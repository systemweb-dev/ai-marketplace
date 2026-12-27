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


class OpcaoRecomendada(unittest.TestCase):
    def test_com_certeza_marca_a_melhor_opcao_em_primeiro_com_o_motivo(self):
        for trecho in ("**Opção recomendada:**", "vem em primeiro", '"(Recomendado)" no fim do nome',
                       "o motivo ligado ao caso", "No máximo uma por pergunta",
                       "Sem certeza, não marque nenhuma"):
            self.assertIn(trecho, SKILL)

    def test_portao_de_aprovacao_fica_sem_marca(self):
        self.assertIn("Não marque nos portões de aprovação (plano, task, batch)", SKILL)

    def test_juiz_e_recomendado_conforme_o_caso(self):
        self.assertNotIn("**Sem revisor extra** *(padrão)*", SKILL)
        self.assertNotIn("*(recomendado p/ código sensível)*", SKILL)
        self.assertIn("Recomende conforme o caso", SKILL)
