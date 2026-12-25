import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "scripts"))
from inventario import fachadas_do_catalogo, inventariar, pessoal  # noqa: E402

FIXTURES = os.path.join(AQUI, "fixtures")


def nomes(inventario, origem=None):
    return sorted(e["nome"] for e in inventario["eventos"] if e["nome"] and origem in (None, e["origem"]))


class ProjetoComChamadasDiretas(unittest.TestCase):
    def setUp(self):
        self.inventario = inventariar(os.path.join(FIXTURES, "direto"))

    def test_acha_os_tres_destinos_com_os_identificadores(self):
        destinos = self.inventario["destinos"]

        self.assertEqual(sorted(destinos), ["ga4", "meta", "umami"])
        self.assertEqual(destinos["ga4"]["ids"], ["G-TEST000001"])
        self.assertEqual(destinos["meta"]["ids"], ["100000000000001"])
        self.assertEqual(destinos["umami"]["ids"], ["00000000-0000-4000-8000-000000000001"])

    def test_lista_cada_evento_com_o_destino_de_origem(self):
        self.assertEqual(nomes(self.inventario, "ga4"), ["purchase"])
        self.assertEqual(nomes(self.inventario, "meta"), ["PageView", "Purchase", "button_click"])
        self.assertEqual(nomes(self.inventario, "umami"), ["ReportModalOpen"])

    def test_evento_no_atributo_do_umami_e_um_atributo(self):
        self.assertEqual(nomes(self.inventario, "atributo"), ["Signup button"])

    def test_guarda_arquivo_linha_e_parametros(self):
        compra = next(e for e in self.inventario["eventos"] if e["nome"] == "purchase")

        self.assertEqual((compra["arquivo"], compra["linha"]), ("src/checkout.js", 2))
        self.assertEqual(compra["params"], ["value", "currency", "user_email"])

    def test_nome_montado_na_hora_fica_sem_nome_e_com_o_trecho(self):
        sem_nome = [e for e in self.inventario["eventos"] if e["nome"] is None]

        self.assertEqual(len(sem_nome), 1)
        self.assertEqual(sem_nome[0]["trecho"], "gtag('event', 'click_' + kind);")

    def test_ignora_dependencias_e_arquivos_gerados(self):
        arquivos = {e["arquivo"] for e in self.inventario["eventos"]}

        self.assertEqual(arquivos, {"index.html", "src/checkout.js"})

    def test_sem_fachada_quando_cada_destino_e_chamado_direto(self):
        self.assertEqual(self.inventario["fachadas"], {})

    def test_aponta_o_parametro_com_dado_pessoal(self):
        self.assertEqual(self.inventario["pessoais"],
                         [{"arquivo": "src/checkout.js", "chave": "user_email", "linha": 2}])


class ProjetoComFachada(unittest.TestCase):
    def setUp(self):
        self.inventario = inventariar(os.path.join(FIXTURES, "fachada"))

    def test_reconhece_a_fachada_e_a_funcao_de_entrada(self):
        fachada = self.inventario["fachadas"]["src/analytics.js"]

        self.assertEqual(fachada["destinos"], ["ga4", "meta", "umami"])
        self.assertEqual(fachada["entradas"], ["trackEvent"])

    def test_o_repasse_da_fachada_nao_vira_evento(self):
        na_fachada = [e["nome"] for e in self.inventario["eventos"] if e["arquivo"] == "src/analytics.js"]

        self.assertEqual(na_fachada, ["Purchase"])

    def test_resolve_o_nome_guardado_em_constante(self):
        evento = next(e for e in self.inventario["eventos"] if e.get("constante") == "EVENTS.REPORT_OPEN")

        self.assertEqual(evento["nome"], "ReportModalOpen")

    def test_constante_que_nao_existe_fica_sem_nome(self):
        sem_nome = [e["trecho"] for e in self.inventario["eventos"] if e["nome"] is None]

        self.assertEqual(sem_nome, ["analytics.trackEvent(EVENTS.MISSING);"])

    def test_segue_a_funcao_que_so_repassa_para_a_fachada(self):
        self.assertEqual(self.inventario["fachadas"]["src/help.js"]["entradas"], ["trackHelp"])
        self.assertIn("help_source_click", nomes(self.inventario, "fachada"))

    def test_acha_o_evento_escrito_no_atributo_do_html(self):
        self.assertEqual(nomes(self.inventario, "atributo"), ["nav_click"])

    def test_chamada_direta_fora_da_fachada_continua_listada(self):
        self.assertEqual(nomes(self.inventario, "meta"), ["Lead"])

    def test_avisa_do_destino_que_ainda_nao_trata(self):
        self.assertEqual(self.inventario["nao_tratados"], {"linkedin": ["index.html"]})

    def test_aponta_dado_pessoal_acrescentado_pela_fachada(self):
        self.assertEqual(self.inventario["pessoais"],
                         [{"arquivo": "src/analytics.js", "chave": "user_email", "linha": 7}])


class FachadaDeclaradaNoCatalogo(unittest.TestCase):
    def test_usa_a_fachada_do_catalogo_e_nao_lista_o_repasse_dela(self):
        raiz = os.path.join(FIXTURES, "corrigido")
        with open(os.path.join(raiz, "tracking", "events.json"), encoding="utf-8") as arquivo:
            declaradas = fachadas_do_catalogo(json.load(arquivo))

        inventario = inventariar(raiz, declaradas)

        self.assertEqual(list(inventario["fachadas"]), ["src/fachada.js"])
        self.assertEqual(nomes(inventario), ["purchase", "report_modal_opened"])


    def test_sem_declaracao_reconhece_o_molde_e_a_funcao_que_ele_devolve(self):
        inventario = inventariar(os.path.join(FIXTURES, "corrigido"))

        fachada = inventario["fachadas"]["src/fachada.js"]
        self.assertEqual(fachada["destinos"], ["ga4", "meta", "umami"])
        self.assertIn("track", fachada["entradas"])
        self.assertEqual(nomes(inventario), ["purchase", "report_modal_opened"])

    def test_aceita_duas_fachadas_declaradas(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = os.path.join(pasta, "projeto")
            shutil.copytree(os.path.join(FIXTURES, "corrigido"), raiz)
            os.mkdir(os.path.join(raiz, "site"))
            shutil.copy(os.path.join(raiz, "src", "fachada.js"), os.path.join(raiz, "site", "fachada.js"))
            declaradas = fachadas_do_catalogo({"facade": [{"file": "src/fachada.js", "entries": ["track"]},
                                                          {"file": "site/fachada.js", "entries": ["track"]}]})

            inventario = inventariar(raiz, declaradas)

        self.assertEqual(sorted(inventario["fachadas"]), ["site/fachada.js", "src/fachada.js"])
        self.assertEqual([e for e in inventario["eventos"] if e["nome"] is None], [])

    def test_declaracao_malformada_e_ignorada(self):
        self.assertEqual(fachadas_do_catalogo({"facade": {"file": "src/fachada.js"}}), [])
        self.assertEqual(fachadas_do_catalogo({}), [])


class ChamadaComEncadeamentoOpcional(unittest.TestCase):
    def setUp(self):
        self.inventario = inventariar(os.path.join(FIXTURES, "encadeado"))

    def test_acha_os_destinos_e_os_eventos_escritos_com_interrogacao_ponto(self):
        self.assertEqual(sorted(self.inventario["destinos"]), ["ga4", "meta", "umami"])
        self.assertEqual(nomes(self.inventario), ["Purchase", "ReportModalOpen", "purchase"])
        self.assertEqual(self.inventario["pessoais"], [{"arquivo": "src/app.js", "chave": "user_email", "linha": 2}])

    def test_linha_longa_e_pulada_mas_o_resto_do_arquivo_e_lido(self):
        destinos = self.inventario["destinos"]

        self.assertEqual(destinos["ga4"]["ids"], ["G-TEST000004"])
        self.assertEqual(destinos["meta"]["ids"], ["100000000000004"])
        self.assertEqual(destinos["umami"]["ids"], ["00000000-0000-4000-8000-000000000004"])

    def test_parametros_em_variavel_sao_marcados_como_dinamicos(self):
        evento = next(e for e in self.inventario["eventos"] if e["nome"] == "Purchase")

        self.assertEqual((evento["params"], evento["params_dinamicos"]), ([], True))


class ProjetoSemTracking(unittest.TestCase):
    def test_devolve_tudo_vazio(self):
        inventario = inventariar(os.path.join(FIXTURES, "vazio"))

        self.assertEqual(inventario, {"destinos": {}, "nao_tratados": {}, "fachadas": {}, "eventos": [],
                                      "pessoais": []})


class ChaveComDadoPessoal(unittest.TestCase):
    def test_acusa_as_chaves_que_identificam_a_pessoa(self):
        for chave in ("email", "user_email", "userEmail", "phone", "cpf", "user_name", "full_name", "customerName",
                      "USER_EMAIL", "useremail", "emails", "lastname", "nome_cliente", "nome_completo",
                      "nome_do_usuario", "cnpj", "token", "login"):
            self.assertTrue(pessoal(chave), chave)

    def test_nao_acusa_id_interno_nem_dado_do_negocio(self):
        for chave in ("user_id", "uuid", "order_id", "plan_name", "name", "has_whatsapp", "value", "currency",
                      "email_sent", "email_verified_at"):
            self.assertFalse(pessoal(chave), chave)


class LinhaDeComando(unittest.TestCase):
    def rodar(self, *argumentos):
        return subprocess.run([sys.executable, os.path.join(AQUI, "..", "scripts", "inventario.py"), *argumentos],
                              capture_output=True, text=True)

    def test_duas_execucoes_devolvem_a_mesma_saida(self):
        raiz = os.path.join(FIXTURES, "fachada")

        primeira, segunda = self.rodar(raiz), self.rodar(raiz)

        self.assertEqual(primeira.returncode, 0)
        self.assertEqual(primeira.stdout, segunda.stdout)

    def test_catalogo_com_json_invalido_sai_com_2_e_mensagem(self):
        with tempfile.TemporaryDirectory() as pasta:
            os.mkdir(os.path.join(pasta, "tracking"))
            with open(os.path.join(pasta, "tracking", "events.json"), "w", encoding="utf-8") as arquivo:
                arquivo.write("{ isto não é json")

            rodada = self.rodar(pasta)

        self.assertEqual(rodada.returncode, 2)
        self.assertIn("catálogo inválido", rodada.stderr)

    def test_sem_a_raiz_explica_o_uso_e_sai_com_2(self):
        rodada = self.rodar()

        self.assertEqual(rodada.returncode, 2)
        self.assertIn("uso: inventario.py", rodada.stderr)


if __name__ == "__main__":
    unittest.main()
