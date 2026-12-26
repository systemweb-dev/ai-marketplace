import json
import os
import re
import unittest

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def ler(*partes):
    with open(os.path.join(RAIZ, *partes), encoding="utf-8") as arquivo:
        return arquivo.read()


def textos_da_skill():
    for pasta, subpastas, nomes in os.walk(RAIZ):
        subpastas[:] = [p for p in subpastas if p not in ("fixtures", "__pycache__")]
        for nome in nomes:
            if nome.endswith((".md", ".py", ".js", ".mjs", ".json")):
                yield os.path.relpath(os.path.join(pasta, nome), RAIZ), ler(pasta, nome)


class SkillMd(unittest.TestCase):
    def setUp(self):
        self.texto = ler("SKILL.md")

    def test_o_nome_e_o_da_pasta_publicada(self):
        self.assertRegex(self.texto, r"(?m)^name: sw-seo-tracking$")

    def test_todo_arquivo_citado_existe(self):
        citados = re.findall(r"\]\(((?:references|assets|scripts)/[^)]+)\)", self.texto)
        citados += re.findall(r"<skill-dir>/(scripts/\w+\.py)", self.texto)

        self.assertGreaterEqual(len(citados), 18)
        for caminho in citados:
            self.assertTrue(os.path.isfile(os.path.join(RAIZ, caminho)), caminho)

    def test_a_descricao_diz_o_que_faz_e_o_que_nao_faz_com_destinos(self):
        descricao = self.texto.split("---")[1]

        for termo in ("TikTok", "Google Ads", "LinkedIn", "liga o pixel", "migrar o histórico", "Plausible",
                      "envio pelo servidor", "medir velocidade"):
            self.assertIn(termo, descricao)
        self.assertNotIn("adicionar um destino novo", descricao)
        self.assertNotIn("SEO (ainda não faz)", descricao)

    def test_a_descricao_dispara_com_pedido_de_seo(self):
        descricao = self.texto.split("---")[1]

        for termo in ("título", "descrição", "schema", "llms.txt", "robots.txt", "sitemap"):
            self.assertIn(termo, descricao)

    def test_a_primeira_pergunta_oferece_tracking_seo_ou_ambos(self):
        antes_do_passo_1 = self.texto.split("## 1. Inventário")[0]

        self.assertIn("**Tracking** / **SEO** / **Ambos**", antes_do_passo_1)

    def test_a_parte_de_seo_nao_grava_arquivo_no_projeto(self):
        seo = self.texto.split("# Parte 2")[1]

        self.assertIn("pasta temporária", seo)
        self.assertIn("--paginas", seo)

    def test_o_tracking_oferece_padronizar_ou_ligar_um_destino(self):
        antes_do_passo_1 = self.texto.split("## 1. Inventário")[0]

        self.assertIn("**Padronizar** / **Ligar um destino**", antes_do_passo_1)

    def test_ligar_um_destino_pede_o_trecho_do_painel_e_confere_antes_de_gravar(self):
        ligar = self.texto.split("## Ligar um destino")[1].split("\n# Parte 2")[0]

        for termo in ("conferir_trecho.py", "pasta temporária", "loaded_elsewhere", "tiktok.md", "google-ads.md",
                      "linkedin.md", "checar.py", "não enviar", "nunca no projeto"):
            self.assertIn(termo, ligar)

    def test_ligar_um_destino_cobre_os_casos_que_o_teste_da_skill_achou(self):
        ligar = " ".join(self.texto.split("## Ligar um destino")[1].split("\n# Parte 2")[0].split())

        for termo in ("function gtag", "Mais de um destino", "Sem o trecho", "trocar no painel", "destino_sem_envio",
                      "só no arquivo do ponto único", "build e os testes"):
            self.assertIn(termo, ligar)


class Coerencia(unittest.TestCase):
    def test_a_fachada_e_o_script_usam_a_mesma_lista_da_meta(self):
        oficiais = json.loads(ler("references", "destinos", "oficiais.json"))
        bloco = re.search(r"META_STANDARD = \[(.*?)\];", ler("assets", "fachada.js"), re.S).group(1)

        self.assertEqual(re.findall(r"'(\w+)'", bloco), oficiais["meta"])

    def test_o_projeto_de_exemplo_corrigido_usa_o_molde_sem_mudar(self):
        self.assertEqual(ler("tests", "fixtures", "corrigido", "src", "fachada.js"), ler("assets", "fachada.js"))

    def test_a_ficha_da_meta_traz_a_mesma_traducao_do_script(self):
        oficiais = json.loads(ler("references", "destinos", "oficiais.json"))
        ficha = ler("references", "destinos", "meta.md")

        for nosso, deles in oficiais["ga4_to_meta"].items():
            self.assertIn("| `%s` | `%s` |" % (nosso, deles), ficha)

    def test_a_lista_do_tiktok_tem_os_18_eventos_e_nenhum_reservado(self):
        oficiais = json.loads(ler("references", "destinos", "oficiais.json"))

        self.assertEqual(len(oficiais["tiktok"]), 18)
        self.assertIn("Purchase", oficiais["tiktok"])
        self.assertIn("CompletePayment", oficiais["tiktok_reserved"])
        self.assertEqual(set(oficiais["tiktok"]) & set(oficiais["tiktok_reserved"]), set())

    def test_a_traducao_para_o_tiktok_so_usa_evento_padrao_dele(self):
        oficiais = json.loads(ler("references", "destinos", "oficiais.json"))
        ficha = ler("references", "destinos", "tiktok.md")

        self.assertEqual(oficiais["ga4_to_tiktok"]["purchase"], "Purchase")
        for nosso, deles in oficiais["ga4_to_tiktok"].items():
            self.assertIn(deles, oficiais["tiktok"], nosso)
            self.assertIn("| `%s` | `%s` |" % (nosso, deles), ficha)

    def test_cada_destino_novo_tem_ficha_com_fonte_e_data(self):
        for nome in ("tiktok.md", "google-ads.md", "linkedin.md"):
            ficha = ler("references", "destinos", nome)

            self.assertRegex(ficha, r"https://", nome)
            self.assertIn("Conferido em 2026-12-", ficha, nome)

    def test_os_identificadores_sao_de_exemplo(self):
        for caminho, texto in textos_da_skill():
            self.assertEqual(set(re.findall(r"\bAW-[0-9X]{6,}\b", texto)) - {"AW-123456789", "AW-999999999"}, set(), caminho)
            self.assertEqual(set(re.findall(r"ttq\.load\(\s*['\"]([^'\"]+)", texto))
                             - {"C0EXEMPLO0000000TEST", "<id do pixel>"}, set(), caminho)

    def test_a_skill_nao_depende_de_framework_nem_cita_projeto(self):
        proibidos = re.compile(r"sw_seo|system-?web|laravel|symfony|/(?:home|Users)/", re.I)

        for caminho, texto in textos_da_skill():
            if caminho == os.path.join("tests", "test_skill.py"):
                continue
            self.assertIsNone(proibidos.search(texto), caminho)


if __name__ == "__main__":
    unittest.main()
