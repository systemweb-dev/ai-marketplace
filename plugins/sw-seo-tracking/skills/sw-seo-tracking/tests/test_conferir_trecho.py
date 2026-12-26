import json
import os
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "scripts"))
from conferir_trecho import conferir  # noqa: E402

TIKTOK = "<script>!function (w, d, t) { ttq.load('C0EXEMPLO0000000TEST'); ttq.page(); }(window, document, 'ttq');</script>"
LINKEDIN = ('<script>_linkedin_partner_id = "1234567"; window._linkedin_data_partner_ids = '
            "window._linkedin_data_partner_ids || [];</script>")


class Trecho(unittest.TestCase):
    def test_trecho_do_tiktok_devolve_o_id_do_pixel(self):
        self.assertEqual(conferir("tiktok", TIKTOK), {"ok": True, "id": "C0EXEMPLO0000000TEST", "motivo": None})

    def test_trecho_do_linkedin_devolve_o_id_de_parceiro(self):
        self.assertEqual(conferir("linkedin", LINKEDIN), {"ok": True, "id": "1234567", "motivo": None})

    def test_codigo_de_conversao_do_linkedin_devolve_o_numero(self):
        resultado = conferir("linkedin_conversao", "window.lintrk('track', { conversion_id: 7654321 });")

        self.assertEqual(resultado, {"ok": True, "id": "7654321", "motivo": None})

    def test_trecho_com_segredo_e_recusado_sem_devolver_nada_dele(self):
        for segredo in ("access_token: 'abc'", "client_secret=xyz", "Authorization: Bearer abc", "api_key = 'k'",
                        "token: 'abc'", "app_secret='abc'", "refresh_token=abc", "senha: 'abc'"):
            resultado = conferir("tiktok", TIKTOK + "\n" + segredo)

            self.assertEqual((resultado["ok"], resultado["id"]), (False, None), segredo)
            self.assertIn("segredo", resultado["motivo"])
            self.assertNotIn("abc", resultado["motivo"])

    def test_trecho_de_outra_plataforma_e_recusado(self):
        resultado = conferir("tiktok", LINKEDIN)

        self.assertEqual((resultado["ok"], resultado["id"]), (False, None))
        self.assertIn("ttq.load", resultado["motivo"])

    def test_conversao_do_linkedin_em_outro_formato_e_recusada(self):
        resultado = conferir("linkedin_conversao", "window.lintrk('track', { conversion_id: 7654321, value: 10 });")

        self.assertFalse(resultado["ok"])
        self.assertIn("conversion_id", resultado["motivo"])


class LinhaDeComando(unittest.TestCase):
    def rodar(self, *argumentos):
        return subprocess.run([sys.executable, os.path.join(AQUI, "..", "scripts", "conferir_trecho.py"), *argumentos],
                              capture_output=True, text=True)

    def test_sai_0_com_o_trecho_certo_e_2_com_o_errado(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "trecho.html")
            with open(caminho, "w", encoding="utf-8") as arquivo:
                arquivo.write(TIKTOK)

            certo, errado = self.rodar("tiktok", caminho), self.rodar("linkedin", caminho)

        self.assertEqual((certo.returncode, json.loads(certo.stdout)["id"]), (0, "C0EXEMPLO0000000TEST"))
        self.assertEqual((errado.returncode, json.loads(errado.stdout)["ok"]), (2, False))

    def test_arquivo_que_nao_e_texto_sai_com_2_sem_quebrar(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "trecho.html")
            with open(caminho, "wb") as arquivo:
                arquivo.write(b"\xff\xfe\x00")

            rodada = self.rodar("tiktok", caminho)

        self.assertEqual((rodada.returncode, json.loads(rodada.stdout)["ok"]), (2, False))

    def test_tipo_desconhecido_ou_arquivo_ausente_mostra_o_uso(self):
        rodada = self.rodar("pinterest", "nao-existe.html")

        self.assertEqual(rodada.returncode, 2)
        self.assertIn("uso: conferir_trecho.py", rodada.stderr)


if __name__ == "__main__":
    unittest.main()
