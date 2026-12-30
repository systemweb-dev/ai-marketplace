# tests/test_ferramenta_ponta_a_ponta.py
"""A rodada inteira pelos comandos de verdade: declarar, coletar, explorar e gerar o relatório."""
import http.server
import json
import threading

import pytest

import build_report
import collect
import configurar
import explorar
from test_keys import VALOR


class SoComChave(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        certo = self.headers.get("Authorization") == f"Bearer {VALOR}"
        self.send_response(200 if certo else 401)
        self.end_headers()
        self.wfile.write(json.dumps({"alertas": ["disco cheio"], "eco": self.headers.get("Authorization")}).encode())

    def log_message(self, *_):
        pass


@pytest.fixture
def url():
    servidor = http.server.HTTPServer(("127.0.0.1", 0), SoComChave)
    threading.Thread(target=servidor.serve_forever, args=(0.01,), daemon=True).start()
    yield f"http://127.0.0.1:{servidor.server_port}"
    servidor.shutdown()
    servidor.server_close()


def test_do_cadastro_ao_relatorio_sem_a_chave_aparecer(tmp_path, keys_env, capsys, url):
    onde = ["--infra", str(tmp_path / "alvos.toml"), "--projeto", str(tmp_path / "config.toml")]
    rodada = tmp_path / "rodada"
    (tmp_path / "alvos.toml").write_text("", encoding="utf-8")

    assert configurar.main(["ferramenta", *onde, "--nome", "grafana", "--url", url, "--olhar", "alertas",
                            "--modo", "bearer"]) == 0
    keys_env.write_text(keys_env.read_text(encoding="utf-8").replace("GRAFANA_TOKEN=", f"GRAFANA_TOKEN={VALOR}"),
                        encoding="utf-8")
    assert collect.main([*onde, "--out", str(rodada), "--at", "2026-12-30T10:00:00Z",
                         "--confirmar", "grafana"]) == 0
    assert explorar.main([*onde, "--dir", str(rodada), "--alvo", "grafana", "--confirmar", "grafana",
                          "/api/alertas"]) == 0
    report = json.loads((rodada / "report.json").read_text(encoding="utf-8"))
    report["ferramentas"] = [{"alvo": "grafana", "resumo": "1 alerta ativo", "observacoes": [
        {"titulo": "Disco cheio", "porque": "o alerta está disparando", "leitura": 1}]}]
    (rodada / "report.json").write_text(json.dumps(report), encoding="utf-8")
    assert build_report.main(["--dir", str(rodada), "--formato", "html"]) == 0

    tela = capsys.readouterr()
    arquivos = {a.name: a.read_text(encoding="utf-8") for a in [*rodada.iterdir(), *tmp_path.glob("alvos.toml*")]}
    assert '"disco cheio"' in tela.out and "Disco cheio" in arquivos["relatorio.html"]
    assert VALOR not in tela.out + tela.err + "".join(arquivos.values())
