"""As correções que a tela grava sozinha: carimbo no elemento e bloco de estilo no index.html."""
import json
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import serve  # noqa: E402

PAGINA = """<html><body>
<section class="variation is-active" data-title="V1">
  <div class="card"><p>um</p></div>
  <div class="card destaque"><p>dois</p></div>
</section>
</body></html>"""
PEDIDO = {"variacao": 1, "titulo": "V1", "trecho": "dois", "tecnica": "Respiro",
          "tag": "div", "ordem": 2, "total": 2, "classes": ["card", "destaque"],
          "regras": [{"sufixo": "", "declaracoes": {"padding": "24px", "gap": "16px"}}]}
COMENTARIO = {"variacao": 1, "titulo": "V1", "seletor": "div.card", "texto": "maior"}


class Base(unittest.TestCase):
    def setUp(self):
        self.pasta = Path(tempfile.mkdtemp())
        self.indice = self.pasta / "index.html"
        self.indice.write_text(PAGINA, encoding="utf-8")
        self.servidor = serve.ThreadingServer(("127.0.0.1", 0), serve.make_handler(self.pasta))
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.servidor.server_address[1]}"

    def tearDown(self):
        self.servidor.shutdown()
        self.servidor.server_close()

    def enviar(self, caminho, dados):
        pedido = urllib.request.Request(self.base + caminho, data=json.dumps(dados).encode("utf-8"),
                                        method="POST", headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(pedido, timeout=5) as r:
                return r.status, json.loads(r.read())
        except urllib.error.HTTPError as erro:
            return erro.code, json.loads(erro.read() or b"{}")

    def ler(self, caminho):
        with urllib.request.urlopen(self.base + caminho, timeout=5) as r:
            return json.loads(r.read())

    def html(self):
        return self.indice.read_text(encoding="utf-8")


class Gravar(Base):
    def test_correcao_carimba_o_elemento_e_escreve_a_regra_no_mockup(self):
        status, gravada = self.enviar("/__correcoes", PEDIDO)

        self.assertEqual(status, 200)
        self.assertIn(f'<div data-hz="{gravada["alvo"]}" class="card destaque">', self.html())
        self.assertIn(f'[data-hz="{gravada["alvo"]}"] {{ padding: 24px !important; gap: 16px !important; }}', self.html())
        self.assertEqual([c["tecnica"] for c in self.ler("/__correcoes")], ["Respiro"])

    def test_propriedade_fora_da_lista_e_recusada(self):
        regras = [{"sufixo": "", "declaracoes": {"position": "fixed"}}]

        status, corpo = self.enviar("/__correcoes", dict(PEDIDO, regras=regras))

        self.assertEqual(status, 400)
        self.assertIn("position", corpo["erro"])
        self.assertEqual(self.html(), PAGINA)

    def test_elemento_que_nao_bate_com_o_arquivo_e_recusado_sem_gravar(self):
        status, _ = self.enviar("/__correcoes", dict(PEDIDO, total=5))

        self.assertEqual(status, 409)
        self.assertEqual(self.html(), PAGINA)
        self.assertEqual(self.ler("/__correcoes"), [])

    def test_apagar_tira_a_regra_e_deixa_so_o_carimbo(self):
        _, gravada = self.enviar("/__correcoes", PEDIDO)

        self.enviar("/__correcoes/apagar", {"id": gravada["id"]})

        self.assertEqual(self.html().replace(f' data-hz="{gravada["alvo"]}"', ""), PAGINA)
        self.assertEqual(self.ler("/__correcoes"), [])

    def test_mesma_tecnica_no_mesmo_elemento_regrava_em_vez_de_somar(self):
        self.enviar("/__correcoes", PEDIDO)
        nova = [{"sufixo": "", "declaracoes": {"padding": "40px"}}]

        self.enviar("/__correcoes", dict(PEDIDO, regras=nova))

        self.assertEqual([c["regras"] for c in self.ler("/__correcoes")], [nova])
        self.assertEqual(self.html().count("/* c"), 1)

    def test_mockup_convertido_para_crlf_nao_deixa_regra_orfa(self):
        _, gravada = self.enviar("/__correcoes", PEDIDO)
        (self.pasta / "index.html").write_bytes(self.html().replace("\n", "\r\n").encode("utf-8"))

        self.ler("/__correcoes")
        self.enviar("/__correcoes/apagar", {"id": gravada["id"]})

        self.assertNotIn("data-hz-correcoes", (self.pasta / "index.html").read_bytes().decode("utf-8"))

    def test_apagar_sem_o_index_e_recusado_sem_mexer_na_lista(self):
        _, gravada = self.enviar("/__correcoes", PEDIDO)
        (self.pasta / "index.html").unlink()

        status, _ = self.enviar("/__correcoes/apagar", {"id": gravada["id"]})

        self.assertEqual(status, 409)
        self.assertEqual(len(json.loads((self.pasta / ".mockup" / "correcoes.json").read_text(encoding="utf-8"))), 1)

    def test_duas_tecnicas_no_mesmo_elemento_dividem_o_carimbo(self):
        _, uma = self.enviar("/__correcoes", PEDIDO)

        _, outra = self.enviar("/__correcoes", dict(PEDIDO, tecnica="Sombra direcional", regras=[
            {"sufixo": "", "declaracoes": {"box-shadow": "0 6px 18px rgb(0 0 0 / .12)"}}]))

        self.assertEqual(uma["alvo"], outra["alvo"])
        self.assertEqual(self.html().count(' data-hz="'), 1)        # o atributo; o seletor é [data-hz=


class ComLote(Base):
    def ouvir(self):
        resultado = {}

        def esperar():
            with urllib.request.urlopen(f"{self.base}/__esperar?prazo=5", timeout=10) as r:
                resultado["lote"] = json.loads(r.read())
        fio = threading.Thread(target=esperar)
        fio.start()
        for _ in range(100):
            if self.ler("/__ouvindo")["ouvindo"]:
                return fio, resultado
            time.sleep(0.05)
        self.fail("o esperar não abriu")

    def test_com_agente_aplicando_o_lote_a_tela_espera(self):
        self.enviar("/__comentarios", COMENTARIO)
        fio, _ = self.ouvir()
        self.enviar("/__aplicar", {})
        fio.join(5)

        status, corpo = self.enviar("/__correcoes", PEDIDO)

        self.assertEqual(status, 409)
        self.assertIn("aplicando", corpo["erro"])

    def test_com_agente_aplicando_o_lote_a_consulta_nao_regrava_o_mockup(self):
        _, gravada = self.enviar("/__correcoes", PEDIDO)
        self.enviar("/__comentarios", COMENTARIO)
        fio, _ = self.ouvir()
        self.enviar("/__aplicar", {})
        fio.join(5)
        no_meio = self.html().replace(f' data-hz="{gravada["alvo"]}"', "")      # o agente no meio da edição
        (self.pasta / "index.html").write_text(no_meio, encoding="utf-8")

        self.ler("/__correcoes")
        status, _ = self.enviar("/__correcoes/apagar", {"id": gravada["id"]})

        self.assertEqual(self.html(), no_meio)
        self.assertEqual(status, 409)

    def test_lote_enviado_sem_ninguem_ouvindo_nao_trava_a_tela(self):
        self.enviar("/__comentarios", COMENTARIO)
        self.enviar("/__aplicar", {})

        status, _ = self.enviar("/__correcoes", PEDIDO)

        self.assertEqual(status, 200)


class Reconciliar(Base):
    def test_carimbo_apagado_pelo_agente_vira_perdeu_o_alvo_e_a_regra_sai(self):
        _, gravada = self.enviar("/__correcoes", PEDIDO)
        self.indice.write_text(self.html().replace(f' data-hz="{gravada["alvo"]}"', ""), encoding="utf-8")

        lista = self.ler("/__correcoes")

        self.assertEqual([c["perdida"] for c in lista], [True])
        self.assertEqual(self.html(), PAGINA)

    def test_consulta_sem_mudanca_nao_regrava_o_mockup(self):
        self.enviar("/__correcoes", PEDIDO)
        antes = self.indice.stat().st_mtime_ns

        self.ler("/__correcoes")

        self.assertEqual(self.indice.stat().st_mtime_ns, antes)

    def test_desfazer_o_lote_nao_deixa_regra_sem_alvo(self):
        self.enviar("/__comentarios", COMENTARIO)
        self.enviar("/__aplicar", {})                       # guarda o antes.html, ainda sem correção
        with urllib.request.urlopen(f"{self.base}/__esperar?prazo=1", timeout=5) as r:
            lote = json.loads(r.read())
        self.enviar("/__comentarios/feito", {"id": lote[0]["id"]})
        self.enviar("/__correcoes", PEDIDO)

        self.enviar("/__desfazer", {})

        self.assertEqual(self.html(), PAGINA)
        self.assertEqual([c["perdida"] for c in self.ler("/__correcoes")], [True])

    def test_feito_reconcilia_o_que_o_agente_mexeu(self):
        _, gravada = self.enviar("/__correcoes", PEDIDO)
        self.enviar("/__comentarios", COMENTARIO)
        self.enviar("/__aplicar", {})
        with urllib.request.urlopen(f"{self.base}/__esperar?prazo=1", timeout=5) as r:
            lote = json.loads(r.read())
        self.indice.write_text(PAGINA, encoding="utf-8")      # o agente reescreveu tudo e perdeu o carimbo

        self.enviar("/__comentarios/feito", {"id": lote[0]["id"]})

        gravado = json.loads((self.pasta / ".mockup" / "correcoes.json").read_text(encoding="utf-8"))
        self.assertEqual([c["perdida"] for c in gravado], [True])


class Partes(Base):
    COM_VERSOES = PAGINA.replace('<div class="card"><p>um</p></div>',
                                 '<div class="card" data-parte="p7" data-versao="1"><p>um</p></div>'
                                 '<div class="card" data-parte="p7" data-versao="2" hidden><p>novo</p></div>')

    def test_versao_escolhida_fica_gravada(self):
        self.indice.write_text(self.COM_VERSOES, encoding="utf-8")

        status, mapa = self.enviar("/__partes", {"parte": "p7", "versao": 2})

        self.assertEqual((status, mapa, self.ler("/__partes")), (200, {"p7": 2}, {"p7": 2}))

    def test_parte_ou_versao_invalida_e_recusada(self):
        for corpo in ({"parte": "../x", "versao": 2}, {"parte": "p7", "versao": 9}, {"parte": "p7"}):
            with self.subTest(corpo=corpo):
                self.assertEqual(self.enviar("/__partes", corpo)[0], 400)

    def test_escolha_de_parte_que_sumiu_do_mockup_e_esquecida(self):
        self.indice.write_text(self.COM_VERSOES, encoding="utf-8")
        self.enviar("/__partes", {"parte": "p7", "versao": 2})
        self.indice.write_text(PAGINA, encoding="utf-8")

        self.ler("/__correcoes")

        self.assertEqual(self.ler("/__partes"), {})


if __name__ == "__main__":
    unittest.main()
