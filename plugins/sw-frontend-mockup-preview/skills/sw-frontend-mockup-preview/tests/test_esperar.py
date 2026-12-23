"""O esperar.py é o ouvido do agente: fica parado até o "Aplicar tudo" da tela e imprime o lote."""
import ast
import functools
import http.server
import json
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import serve  # noqa: E402


def post(url, dados):
    pedido = urllib.request.Request(url, data=json.dumps(dados).encode("utf-8"), method="POST",
                                    headers={"Content-Type": "application/json"})
    urllib.request.urlopen(pedido, timeout=5).close()


def rodar(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "esperar.py"), *args],
                          capture_output=True, text=True, timeout=30)


class Esperar(unittest.TestCase):
    def test_imprime_o_lote_que_a_tela_mandou(self):
        pasta = Path(tempfile.mkdtemp())
        (pasta / "index.html").write_text("<p>oi</p>", encoding="utf-8")
        servidor = serve.ThreadingServer(("127.0.0.1", 0), serve.make_handler(pasta))
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{servidor.server_address[1]}/"
        try:
            post(url + "__comentarios", {"variacao": 1, "texto": "título maior"})
            post(url + "__aplicar", {})
            r = rodar(url, "--prazo", "2")
        finally:
            servidor.shutdown()
            servidor.server_close()

        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([c["texto"] for c in json.loads(r.stdout)], ["título maior"])

    def test_sem_preview_sai_com_2_e_diz_o_que_fazer(self):
        r = rodar("http://127.0.0.1:9/", "--prazo", "1")

        self.assertEqual(r.returncode, 2)
        self.assertIn("serve.py", r.stderr)

    def test_resposta_de_erro_nao_manda_subir_outro_servidor(self):
        pasta = Path(tempfile.mkdtemp())
        servidor = http.server.ThreadingHTTPServer(
            ("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(pasta)))
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        try:
            r = rodar(f"http://127.0.0.1:{servidor.server_address[1]}/", "--prazo", "1")
        finally:
            servidor.shutdown()
            servidor.server_close()

        self.assertEqual(r.returncode, 2)
        self.assertIn("respondeu 404", r.stderr)
        self.assertNotIn("Suba", r.stderr)

    def test_so_biblioteca_padrao(self):
        for nome in ("esperar.py", "serve.py"):
            arvore = ast.parse((SCRIPTS / nome).read_text(encoding="utf-8"))
            modulos = {a.name.split(".")[0] for n in ast.walk(arvore) if isinstance(n, ast.Import) for a in n.names}
            modulos |= {n.module.split(".")[0] for n in ast.walk(arvore) if isinstance(n, ast.ImportFrom) and n.module}
            with self.subTest(nome=nome):
                self.assertLessEqual(modulos - {"detectar", "correcoes"}, set(sys.stdlib_module_names))


if __name__ == "__main__":
    unittest.main()
