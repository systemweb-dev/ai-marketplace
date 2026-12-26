import json
import os
import re
import unittest

SEO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "seo")


def carregar(nome):
    with open(os.path.join(SEO, nome), encoding="utf-8") as arquivo:
        return json.load(arquivo)


class Regras(unittest.TestCase):
    def setUp(self):
        self.regras = carregar("regras.json")["regras"]

    def test_toda_regra_de_problema_tem_fonte_lida_ou_e_da_casa(self):
        for regra in self.regras:
            if regra["nivel"] != "problema" or regra["casa"] or regra["interna"]:
                continue
            self.assertRegex(regra["fonte"] or "", r"^https://", regra["id"])
            self.assertRegex(regra["lido_em"] or "", r"^\d{4}-\d{2}-\d{2}$", regra["id"])

    def test_nenhum_id_se_repete_e_os_campos_sao_os_do_contrato(self):
        ids = [regra["id"] for regra in self.regras]

        self.assertEqual(len(ids), len(set(ids)))
        for regra in self.regras:
            self.assertEqual(sorted(regra), ["casa", "confere", "fonte", "grupo", "id", "interna", "lido_em",
                                             "nivel", "o_que"], regra["id"])
            self.assertIn(regra["nivel"], ("problema", "opcional"))
            self.assertIn(regra["confere"], ("script", "agente"))

    def test_o_llms_txt_e_problema_por_regra_da_casa(self):
        llms = [regra for regra in self.regras if regra["id"].startswith("llms_")]

        self.assertEqual(len(llms), 4)
        self.assertEqual(sorted(regra["id"] for regra in self.regras if regra["casa"] and not regra["id"].startswith("llms_")),
                         ["canonical_ausente", "pagina_sem_descricao", "rota_fora_do_sitemap", "sitemap_rota_inexistente"])
        for regra in llms:
            self.assertEqual((regra["nivel"], regra["casa"]), ("problema", True), regra["id"])


class Oficiais(unittest.TestCase):
    def test_os_robos_de_busca_e_de_treino_nao_se_misturam(self):
        robos = carregar("oficiais.json")["robos_ia"]

        self.assertEqual(robos["busca"], ["OAI-SearchBot", "Claude-SearchBot", "PerplexityBot"])
        self.assertEqual(set(robos["busca"]) & set(robos["treino"]), set())
        self.assertIn("GPTBot", robos["treino"])


FICHAS = {"pagina": "pagina.md", "compartilhamento": "pagina.md", "rastreamento": "rastreamento.md",
          "busca_por_ia": "busca-por-ia.md", "dado_estruturado": "dado-estruturado.md"}


class Fichas(unittest.TestCase):
    def test_cada_regra_esta_explicada_na_ficha_do_seu_grupo(self):
        for regra in carregar("regras.json")["regras"]:
            with open(os.path.join(SEO, FICHAS[regra["grupo"]]), encoding="utf-8") as arquivo:
                self.assertIn("`%s`" % regra["id"], arquivo.read(), regra["id"])

    def test_nenhuma_ficha_cita_regra_que_nao_existe(self):
        ids = {regra["id"] for regra in carregar("regras.json")["regras"]}

        for nome in sorted(set(FICHAS.values())):
            with open(os.path.join(SEO, nome), encoding="utf-8") as arquivo:
                citadas = set(re.findall(r"^\| `(\w+)` \|", arquivo.read(), re.M))
            self.assertEqual(citadas - ids, set(), nome)


if __name__ == "__main__":
    unittest.main()
