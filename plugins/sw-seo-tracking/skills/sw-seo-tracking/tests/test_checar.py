import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "scripts"))
from checar import checar_catalogo  # noqa: E402

FIXTURES = os.path.join(AQUI, "fixtures")
with open(os.path.join(FIXTURES, "corrigido", "tracking", "events.json"), encoding="utf-8") as _arquivo:
    CATALOGO = json.load(_arquivo)


def regras(catalogo):
    return sorted((p["regra"], p["evento"]) for p in checar_catalogo(catalogo, "tracking/events.json"))


def com(nome, **mudancas):
    """Cópia do catálogo certo com um evento a mais, baseado no `report_modal_opened`."""
    catalogo = copy.deepcopy(CATALOGO)
    evento = copy.deepcopy(catalogo["events"]["report_modal_opened"])
    evento["destinations"] = {"ga4": nome, "meta": nome, "umami": nome}
    evento.update(mudancas)
    catalogo["events"][nome] = evento
    return catalogo


class Catalogo(unittest.TestCase):
    def test_catalogo_no_padrao_nao_tem_problema(self):
        self.assertEqual(regras(CATALOGO), [])

    def test_nome_fora_do_formato(self):
        self.assertEqual(regras(com("ReportModalOpen")), [("formato", "ReportModalOpen")])
        self.assertEqual(regras(com("a" * 41)), [("formato", "a" * 41)])
        self.assertEqual(regras(com("ga_report_opened")), [("formato", "ga_report_opened")])

    def test_nome_generico(self):
        self.assertEqual(regras(com("button_click")), [("generico", "button_click")])

    def test_nome_da_meta_no_lugar_do_nome_do_google(self):
        problemas = checar_catalogo(com("complete_registration"), "tracking/events.json")

        self.assertEqual([(p["regra"], p["detalhe"]) for p in problemas],
                         [("nome_oficial", "use o nome do Google: sign_up")])

    def test_evento_sem_descricao(self):
        self.assertEqual(regras(com("plan_selected", description=" ")), [("descricao", "plan_selected")])

    def test_parametro_fora_do_formato_ou_com_dado_pessoal(self):
        self.assertEqual(regras(com("plan_selected", params=["planSlug"])), [("parametro", "plan_selected")])
        self.assertEqual(regras(com("plan_selected", params=["user_email"])), [("dado_pessoal", "plan_selected")])

    def test_evento_oficial_precisa_do_nome_oficial_na_meta(self):
        catalogo = com("sign_up", destinations={"ga4": "sign_up", "meta": "sign_up", "umami": "sign_up"})

        self.assertEqual(regras(catalogo), [("traducao", "sign_up")])

    def test_evento_proprio_pode_usar_um_evento_padrao_da_meta(self):
        catalogo = com("trial_started", destinations={"ga4": "trial_started", "meta": "StartTrial"})

        self.assertEqual(regras(catalogo), [])

    def test_ga4_e_umami_recebem_o_nome_do_catalogo(self):
        catalogo = com("plan_selected", destinations={"ga4": "PlanSelected", "umami": "plan_selected"})

        self.assertEqual(regras(catalogo), [("traducao", "plan_selected")])

    def test_evento_sem_destino_ou_com_destino_desconhecido(self):
        self.assertEqual(regras(com("plan_selected", destinations={})), [("traducao", "plan_selected")])
        self.assertEqual(regras(com("plan_selected", destinations={"tiktok": "x"})), [("traducao", "plan_selected")])


class LinhaDeComando(unittest.TestCase):
    def rodar(self, projeto):
        rodada = subprocess.run([sys.executable, os.path.join(AQUI, "..", "scripts", "checar.py"),
                                 os.path.join(FIXTURES, projeto)], capture_output=True, text=True)
        achados = json.loads(rodada.stdout)["problemas"]
        return rodada.returncode, sorted((p["regra"], p.get("linha"), p["detalhe"]) for p in achados)

    def test_projeto_corrigido_sai_com_0(self):
        self.assertEqual(self.rodar("corrigido"), (0, []))

    def test_projeto_sem_tracking_sai_com_0(self):
        self.assertEqual(self.rodar("vazio"), (0, []))

    def test_projeto_com_fachada_antiga_lista_cada_problema(self):
        codigo, problemas = self.rodar("fachada")

        self.assertEqual(codigo, 2)
        self.assertEqual(problemas, [
            ("chamada_direta", 15, "meta chamado fora da fachada: Lead"),
            ("dado_pessoal", 7, "user_email"),
            ("fora_do_catalogo", 1, "nav_click"),
            ("fora_do_catalogo", 5, "ReportModalOpen"),
            ("fora_do_catalogo", 8, "help_source_click"),
            ("fora_do_catalogo", 9, "help_search"),
            ("fora_do_catalogo", 13, "button_click"),
            ("fora_do_catalogo", 17, "Purchase"),
            ("nome_dinamico", 14, "analytics.trackEvent(EVENTS.MISSING);"),
            ("sem_catalogo", None, "o catálogo de eventos não existe"),
        ])

    def test_chamada_direta_acusa_mas_a_visita_automatica_nao(self):
        codigo, problemas = self.rodar("direto")
        diretas = [detalhe for regra, _, detalhe in problemas if regra == "chamada_direta"]

        self.assertEqual(codigo, 2)
        self.assertEqual(len(diretas), 4)
        self.assertNotIn("meta chamado fora da fachada: PageView", diretas)


class ProjetoCorrigidoComUmDefeito(unittest.TestCase):
    """Cada teste parte do projeto certo, estraga uma coisa e espera a regra correspondente."""

    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        self.raiz = os.path.join(self.pasta.name, "projeto")
        shutil.copytree(os.path.join(FIXTURES, "corrigido"), self.raiz)

    def trocar(self, relativo, antes, depois):
        caminho = os.path.join(self.raiz, relativo)
        with open(caminho, encoding="utf-8") as arquivo:
            texto = arquivo.read()
        self.assertIn(antes, texto)
        with open(caminho, "w", encoding="utf-8") as arquivo:
            arquivo.write(texto.replace(antes, depois))

    def rodar(self, *extras):
        rodada = subprocess.run([sys.executable, os.path.join(AQUI, "..", "scripts", "checar.py"), self.raiz, *extras],
                                capture_output=True, text=True)
        achados = json.loads(rodada.stdout)["problemas"]
        return rodada.returncode, sorted((p["regra"], p["detalhe"]) for p in achados)

    def test_sem_defeito_sai_com_0(self):
        self.assertEqual(self.rodar(), (0, []))

    def test_fachada_declarada_com_caminho_errado(self):
        self.trocar("tracking/events.json", "src/fachada.js", "src/facade.js")
        self.trocar("src/pages.js", "track('report_modal_opened'", "track('ReportModalOpen'")

        codigo, problemas = self.rodar()

        self.assertEqual(codigo, 2)
        self.assertIn(("fachada", "o arquivo da fachada não foi achado: src/facade.js"), problemas)

    def test_catalogo_sem_a_fachada_declarada(self):
        self.trocar("tracking/events.json", '"facade": { "file": "src/fachada.js", "entries": ["track"] },', "")

        codigo, problemas = self.rodar()

        self.assertEqual(codigo, 2)
        self.assertIn(("fachada", "falta facade com file e entries"), problemas)

    def test_catalogo_pedido_que_nao_existe(self):
        codigo, problemas = self.rodar("--catalogo", "outro/events.json")

        self.assertEqual(codigo, 2)
        self.assertIn(("sem_catalogo", "o catálogo de eventos não existe"), problemas)

    def test_catalogo_com_json_invalido(self):
        self.trocar("tracking/events.json", '"events": {', '"events": {{')

        codigo, problemas = self.rodar()

        self.assertEqual((codigo, [regra for regra, _ in problemas]), (2, ["catalogo_invalido"]))

    def test_atributo_do_umami_com_nome_do_catalogo_e_aceito(self):
        self.trocar("index.html", "<body>", '<body><button data-umami-event="purchase">Comprar</button>')

        self.assertEqual(self.rodar(), (0, []))

    def test_atributo_do_umami_com_nome_antigo(self):
        self.trocar("index.html", "<body>", '<body><button data-umami-event="Signup button">Criar</button>')

        self.assertEqual(self.rodar(), (2, [("fora_do_catalogo", "Signup button")]))

    def test_parametro_no_codigo_que_o_catalogo_nao_tem(self):
        self.trocar("src/pages.js", "plan_slug: planSlug", "planSlug")

        self.assertEqual(self.rodar(), (2, [("parametro_fora_do_catalogo", "purchase: planSlug")]))

    def test_chamada_com_nome_fixo_dentro_da_fachada(self):
        self.trocar("src/fachada.js", "export function createTracker",
                    "window.fbq('track', 'Lead');\n\nexport function createTracker")

        self.assertEqual(self.rodar(), (2, [("chamada_direta", "meta chamado fora do catálogo: Lead")]))

    def test_duas_fachadas_declaradas_saem_com_0(self):
        os.mkdir(os.path.join(self.raiz, "site"))
        shutil.copy(os.path.join(self.raiz, "src", "fachada.js"), os.path.join(self.raiz, "site", "fachada.js"))
        self.trocar("tracking/events.json", '"facade": { "file": "src/fachada.js", "entries": ["track"] }',
                    '"facade": [{ "file": "src/fachada.js", "entries": ["track"] },'
                    ' { "file": "site/fachada.js", "entries": ["track"] }]')

        self.assertEqual(self.rodar(), (0, []))


if __name__ == "__main__":
    unittest.main()
