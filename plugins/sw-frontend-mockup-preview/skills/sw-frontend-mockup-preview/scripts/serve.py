#!/usr/bin/env python3
"""Self-contained live-reload static server (Python stdlib only).

Serves a directory over HTTP and auto-refreshes connected browsers whenever any
file in that directory changes. No external dependencies and no `npm install` —
it uses Server-Sent Events plus mtime polling, so it works even with no network.

This exists so the mockup-preview loop is frictionless: the agent edits the
mockup HTML in response to user feedback, and the user's browser refreshes on
its own. The user never has to reload.

Usage:
    python3 serve.py <directory> [--port 8765] [--host 127.0.0.1]   # --host 0.0.0.0 p/ acesso na rede
"""
import argparse
import http.server
import json
import os
import re
import shutil
import socket
import socketserver
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import correcoes  # noqa: E402

# O que o usuário diz pela tela (comentários num elemento, a variação escolhida) vai para
# esta pasta, dentro do diretório do mockup, e o agente lê de lá. Fica fora do live-reload.
PASTA_FEEDBACK = ".mockup"
MAX_CORPO = 64 * 1024
MAX_TEXTO = 4000
# Só estes campos são gravados; o resto do JSON enviado é descartado. Valor: (tipo, limite).
CAMPOS_COMENTARIO = {"variacao": (int, None), "titulo": (str, 200), "seletor": (str, 500),
                     "trecho": (str, 200), "texto": (str, MAX_TEXTO), "vw": (str, 20),
                     "theme": (str, 10), "acao": (str, 10), "tecnica": (str, 60),
                     "passos": (str, MAX_TEXTO), "modo": (str, 10), "versoes": (int, None)}
ACOES = {"texto", "refazer", "remover", "corrigir", "redesenhar"}
MODOS = {"disposicao", "visual", "tudo"}
CAMPOS_ESCOLHA = {"variacao": (int, None), "titulo": (str, 200), "knobs": (dict, None),
                  "vw": (str, 20), "theme": (str, 10), "fonte_titulo": (str, 80),
                  "fonte_corpo": (str, 80), "nota": (str, MAX_TEXTO)}
_trava_arquivo = threading.Lock()

# Injected before </body> of every HTML response. Opens an SSE channel and
# reloads the page when the server signals a change. Wrapped in try/catch so a
# mockup never breaks just because live-reload hiccups.
RELOAD_SNIPPET = b"""
<script>
(function(){
  try {
    var es = new EventSource("/__livereload");
    es.onmessage = function(e){ if (e.data === "reload") location.reload(); };
  } catch (err) {}
})();
</script>
"""


def snapshot(root):
    """Map of file path -> mtime for everything under root. Comparing two
    snapshots tells us if anything changed, added, or was removed."""
    sig = {}
    for p in Path(root).rglob("*"):
        if PASTA_FEEDBACK in p.relative_to(root).parts:
            continue  # feedback gravado pela tela não é edição do mockup
        if p.is_file():
            try:
                sig[str(p)] = p.stat().st_mtime
            except OSError:
                pass
    return sig


class Recusa(Exception):
    def __init__(self, status, mensagem):
        super().__init__(mensagem)
        self.status = status


def limpar(dados, campos, obrigatorios):
    """Fica só com os campos conhecidos, do tipo certo e dentro do limite."""
    if not isinstance(dados, dict):
        raise Recusa(400, "o corpo precisa ser um objeto JSON")
    limpo = {}
    for nome, (tipo, limite) in campos.items():
        if nome not in dados or dados[nome] is None:
            continue
        valor = dados[nome]
        if tipo is int and (isinstance(valor, bool) or not isinstance(valor, int)):
            raise Recusa(400, f"'{nome}' precisa ser número inteiro")
        if not isinstance(valor, tipo):
            raise Recusa(400, f"'{nome}' tem o tipo errado")
        if tipo is str:
            valor = valor.strip()
            if limite and len(valor) > limite:
                raise Recusa(400, f"'{nome}' passa de {limite} caracteres")
        if tipo is dict:
            valor = {str(k)[:40]: v for k, v in list(valor.items())[:8]
                     if isinstance(v, (str, int, float, bool)) and len(str(v)) <= 80}
        limpo[nome] = valor
    for nome in obrigatorios:
        if limpo.get(nome) in (None, ""):
            raise Recusa(400, f"'{nome}' é obrigatório")
    return limpo


def id_de(dados):
    if not isinstance(dados, dict) or isinstance(dados.get("id"), bool) or not isinstance(dados.get("id"), int):
        raise Recusa(400, "'id' precisa ser número inteiro")
    return dados["id"]


def make_handler(root):
    feedback = Path(root) / PASTA_FEEDBACK
    # O lote: "Aplicar tudo" marca os pedidos da fila como enviados e acorda quem espera em /__esperar.
    cond = threading.Condition(_trava_arquivo)
    espera = {"vez": 0, "dono": None, "entregue": False}

    def ler_json(nome, padrao):
        try:
            return json.loads((feedback / nome).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return padrao

    def gravar_json(nome, dados):
        feedback.mkdir(exist_ok=True)
        temporario = feedback / (nome + ".tmp")
        temporario.write_text(json.dumps(dados, ensure_ascii=False, indent=2), encoding="utf-8")
        temporario.replace(feedback / nome)

    indice = Path(root) / "index.html"

    def ler_indice():
        with open(indice, encoding="utf-8", newline="") as f:      # newline="": CRLF fica como está
            return f.read()

    def gravar_indice(html):
        feedback.mkdir(exist_ok=True)
        temporario = feedback / "index.tmp"
        with open(temporario, "w", encoding="utf-8", newline="") as f:
            f.write(html)
        temporario.replace(indice)

    def lote_com_agente():
        return espera["entregue"] and any(c.get("estado") == "enviado" for c in ler_json("comentarios.json", []))

    def reconciliar():
        """Chamado com a trava. Marca a correção cujo carimbo sumiu, refaz o bloco e esquece a escolha de
        parte que não existe mais. Só grava o que mudou, para não disparar live-reload à toa."""
        lista = ler_json("correcoes.json", [])
        try:
            html = ler_indice()
        except OSError:
            return lista
        presentes = correcoes.carimbos(html)
        marcadas = [dict(c, perdida=c["alvo"] not in presentes) for c in lista]
        if marcadas != lista:
            gravar_json("correcoes.json", marcadas)
        novo = correcoes.reescrever_bloco(html, marcadas)
        if novo != html:
            gravar_indice(novo)
        partes = ler_json("partes.json", {})
        vivas = {p: v for p, v in partes.items() if f'data-parte="{p}"' in html}
        if vivas != partes:
            gravar_json("partes.json", vivas)
        return marcadas


    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=str(root), **k)

        def log_message(self, *a):  # keep the console quiet
            pass

        def do_GET(self):
            if self.path == "/__livereload":
                self._serve_sse()
                return
            if self.path.split("?")[0] == "/__detector":
                self._serve_detector()
                return
            if self.path.split("?")[0] == "/__ouvindo":
                self._json(200, {"ouvindo": espera["dono"] is not None, "entregue": espera["entregue"],
                                 "desfazer": (feedback / "antes.html").exists()})
                return
            if self.path.split("?")[0] == "/__esperar":
                try:
                    self._json(200, self._esperar())
                except Recusa as recusa:
                    self._json(recusa.status, {"erro": str(recusa)})
                except (BrokenPipeError, ConnectionResetError):
                    pass  # o comando foi cortado: o lote continua lá para o próximo esperar
                return
            if self.path.split("?")[0] == "/__correcoes":
                with _trava_arquivo:      # com o agente no meio do lote, só lê: não regrava o index.html dele
                    lista = ler_json("correcoes.json", []) if lote_com_agente() else reconciliar()
                self._json(200, lista)
                return
            if self.path.split("?")[0] == "/__partes":
                self._json(200, ler_json("partes.json", {}))
                return
            if self.path.split("?")[0] == "/__comentarios":
                self._json(200, ler_json("comentarios.json", []))
                return
            if self.path.split("?")[0] == "/__escolha":
                self._json(200, ler_json("escolha.json", None))
                return

            path = self.translate_path(self.path)
            if os.path.isdir(path):
                index = os.path.join(path, "index.html")
                if os.path.exists(index):
                    path = index

            if path.endswith(".html") and os.path.exists(path):
                self._serve_html(path)
                return

            super().do_GET()

        def do_POST(self):
            rotas = {"/__comentarios": self._comentar, "/__comentarios/apagar": self._apagar,
                     "/__comentarios/feito": self._feito, "/__aplicar": self._aplicar,
                     "/__desfazer": self._desfazer, "/__escolha": self._escolher,
                     "/__correcoes": self._corrigir, "/__correcoes/apagar": self._apagar_correcao,
                     "/__partes": self._escolher_parte}
            rota = rotas.get(self.path.split("?")[0])
            try:
                if rota is None:
                    raise Recusa(404, "rota desconhecida")
                self._json(200, rota(self._corpo()))
            except Recusa as recusa:
                self._json(recusa.status, {"erro": str(recusa)})

        def _corpo(self):
            origem = self.headers.get("Origin")
            if origem and urlsplit(origem).netloc != self.headers.get("Host"):
                raise Recusa(403, "origem diferente da do preview")
            if self.headers.get("Content-Type", "").split(";")[0].strip() != "application/json":
                raise Recusa(415, "só aceita application/json")
            try:
                tamanho = int(self.headers.get("Content-Length", "0"))
            except ValueError:
                raise Recusa(400, "Content-Length inválido")
            if tamanho > MAX_CORPO:
                raise Recusa(413, "corpo grande demais")
            try:
                return json.loads(self.rfile.read(tamanho) or b"null")
            except ValueError:
                raise Recusa(400, "JSON inválido")

        def _comentar(self, dados):
            novo = limpar(dados, CAMPOS_COMENTARIO, [])
            novo.setdefault("acao", "texto")
            if novo["acao"] not in ACOES:
                raise Recusa(400, "'acao' precisa ser texto, refazer, remover, corrigir ou redesenhar")
            if novo["acao"] == "texto" and not novo.get("texto"):
                raise Recusa(400, "'texto' é obrigatório")
            if novo["acao"] == "corrigir" and not (novo.get("tecnica") and novo.get("passos")):
                raise Recusa(400, "'tecnica' e 'passos' são obrigatórios em corrigir")
            if novo["acao"] == "redesenhar" and (novo.get("modo") not in MODOS or novo.get("versoes") not in (1, 3, 5)):
                raise Recusa(400, "'modo' precisa ser disposicao, visual ou tudo, e 'versoes' 1, 3 ou 5")
            with _trava_arquivo:
                lista = ler_json("comentarios.json", [])
                estado = ler_json("estado.json", {"proximo_id": 1})
                novo = {"id": estado["proximo_id"], **novo, "estado": "fila",
                        "criado": datetime.now(timezone.utc).isoformat(timespec="seconds")}
                lista.append(novo)
                gravar_json("comentarios.json", lista)
                gravar_json("estado.json", {"proximo_id": novo["id"] + 1})
            return novo

        def _apagar(self, dados):
            alvo = id_de(dados)
            with _trava_arquivo:
                lista = [c for c in ler_json("comentarios.json", []) if c.get("id") != alvo]
                gravar_json("comentarios.json", lista)
            return {"ok": True}

        def _corrigir(self, dados):
            try:
                nova = correcoes.validar(dados)
            except ValueError as erro:
                raise Recusa(400, str(erro))
            tela = nova.pop("tela")
            with cond:
                if lote_com_agente():
                    raise Recusa(409, "o agente está aplicando um lote; tente em seguida")
                estado = ler_json("estado.json", {"proximo_id": 1})
                numero = estado["proximo_id"]
                try:
                    html, carimbo = correcoes.carimbar(ler_indice(), nova["variacao"], tela["tag"], tela["ordem"],
                                                       tela["total"], tela["classes"], f"h{numero}")
                except (correcoes.Conflito, OSError) as erro:
                    raise Recusa(409, str(erro))
                nova = {"id": numero, **nova, "alvo": carimbo, "perdida": False,
                        "criado": datetime.now(timezone.utc).isoformat(timespec="seconds")}
                lista = [c for c in ler_json("correcoes.json", [])
                         if (c["alvo"], c["tecnica"]) != (carimbo, nova["tecnica"])] + [nova]
                gravar_json("correcoes.json", lista)
                gravar_json("estado.json", {"proximo_id": numero + 1})
                gravar_indice(correcoes.reescrever_bloco(html, lista))
            return nova

        def _apagar_correcao(self, dados):
            alvo = id_de(dados)
            with cond:
                if lote_com_agente():
                    raise Recusa(409, "o agente está aplicando um lote; tente em seguida")
                try:
                    html = ler_indice()
                except OSError:
                    raise Recusa(409, "não achei o index.html do mockup") from None
                lista = [c for c in ler_json("correcoes.json", []) if c.get("id") != alvo]
                gravar_json("correcoes.json", lista)
                gravar_indice(correcoes.reescrever_bloco(ler_indice(), lista))
            return {"ok": True}

        def _escolher_parte(self, dados):
            parte = dados.get("parte") if isinstance(dados, dict) else None
            versao = dados.get("versao") if isinstance(dados, dict) else None
            if not isinstance(parte, str) or not re.fullmatch(r"p\d{1,9}", parte):
                raise Recusa(400, "'parte' inválida")
            if isinstance(versao, bool) or not isinstance(versao, int) or not 1 <= versao <= 6:
                raise Recusa(400, "'versao' precisa ser de 1 a 6")
            with _trava_arquivo:
                partes = {**ler_json("partes.json", {}), parte: versao}
                gravar_json("partes.json", partes)
            return partes

        def _aplicar(self, dados):
            with cond:
                lista = ler_json("comentarios.json", [])
                if any(c.get("estado") == "enviado" for c in lista):
                    raise Recusa(409, "o lote anterior ainda está sendo aplicado")
                fila = [c for c in lista if c.get("estado", "fila") == "fila"]
                if not fila:
                    raise Recusa(400, "nenhum pedido na fila")
                espera["entregue"] = False
                for c in fila:
                    c["estado"] = "enviado"
                feedback.mkdir(exist_ok=True)
                shutil.copyfile(Path(root) / "index.html", feedback / "antes.html")
                gravar_json("comentarios.json", lista)
                cond.notify_all()
            return {"enviados": len(fila)}

        def _feito(self, dados):
            alvo = id_de(dados)
            with cond:
                lista = ler_json("comentarios.json", [])
                pedido = next((c for c in lista if c.get("id") == alvo), None)
                if pedido is None:
                    raise Recusa(404, "pedido não existe")
                pedido["estado"] = "feito"
                gravar_json("comentarios.json", lista)
                reconciliar()
            return {"ok": True}

        def _desfazer(self, dados):
            antes = feedback / "antes.html"
            with cond:
                if any(c.get("estado") == "enviado" for c in ler_json("comentarios.json", [])):
                    raise Recusa(409, "espere o lote terminar")
                if not antes.exists():
                    raise Recusa(409, "nada para desfazer")
                antes.replace(Path(root) / "index.html")
                reconciliar()
            return {"ok": True}

        def _esperar(self):
            try:
                prazo = min(max(int(parse_qs(urlsplit(self.path).query).get("prazo", ["90"])[0]), 1), 600)
            except ValueError:
                raise Recusa(400, "'prazo' precisa ser um número de segundos")
            fim = time.monotonic() + prazo
            with cond:
                espera["vez"] += 1
                minha = espera["vez"]
                espera["dono"] = minha
                cond.notify_all()  # o esperar anterior acorda e vê que perdeu a vez
                try:
                    while True:
                        if espera["dono"] != minha:
                            return []
                        lote = [c for c in ler_json("comentarios.json", []) if c.get("estado") == "enviado"]
                        resto = fim - time.monotonic()
                        if lote or resto <= 0:
                            espera["entregue"] = espera["entregue"] or bool(lote)
                            return lote
                        cond.wait(resto)
                finally:
                    if espera["dono"] == minha:
                        espera["dono"] = None

        def _escolher(self, dados):
            escolha = limpar(dados, CAMPOS_ESCOLHA, ["variacao", "titulo"])
            escolha["criado"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
            with _trava_arquivo:
                gravar_json("escolha.json", escolha)
            return escolha

        def _json(self, status, dados):
            corpo = json.dumps(dados, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

        def _serve_html(self, path):
            with open(path, "rb") as f:
                body = f.read()
            if b"</body>" in body:
                body = body.replace(b"</body>", RELOAD_SNIPPET + b"</body>", 1)
            else:
                body += RELOAD_SNIPPET
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _serve_detector(self):
            """O resultado do detector anti-slop sobre o index.html, em JSON. A tela do harness
            pede isto a cada carga e mostra o selo; erro vira JSON legível, nunca derruba o
            servidor."""
            try:
                sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
                import detectar
                with open(os.path.join(root, "index.html"), encoding="utf-8") as f:
                    resultado = detectar.analisar(f.read())
            except (OSError, ValueError) as erro:
                resultado = {"erro": str(erro)}
            corpo = json.dumps(resultado, ensure_ascii=False).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(corpo)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(corpo)

        def _serve_sse(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("Connection", "keep-alive")
            self.end_headers()
            last = snapshot(root)
            try:
                while True:
                    time.sleep(0.5)
                    cur = snapshot(root)
                    if cur != last:
                        last = cur
                        self.wfile.write(b"data: reload\n\n")
                    else:
                        self.wfile.write(b": ping\n\n")  # keepalive
                    self.wfile.flush()
            except (BrokenPipeError, ConnectionResetError):
                return

    return Handler


class ThreadingServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    # Threaded so the long-lived SSE connection doesn't block normal requests.
    daemon_threads = True
    allow_reuse_address = True


def find_free_port(host, preferred, attempts=50):
    """Return a bindable port, starting at `preferred` and walking up. Avoids the
    manual 'port busy, try the next one' dance — the script just picks one."""
    for port in range(preferred, preferred + attempts):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind((host, port))
                return port
            except OSError:
                continue
    raise SystemExit(f"mockup-preview: no free port in {preferred}-{preferred + attempts}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("directory")
    ap.add_argument("--port", type=int, default=8765)
    # Local por padrão (não expõe o preview na rede). Use --host 0.0.0.0 só se precisar
    # abrir de outra máquina/celular na mesma rede.
    ap.add_argument("--host", default="127.0.0.1")
    args = ap.parse_args()

    root = Path(args.directory).resolve()
    root.mkdir(parents=True, exist_ok=True)

    port = find_free_port(args.host, args.port)
    httpd = ThreadingServer((args.host, port), make_handler(root))
    # Machine-readable line so the launcher can grep the actual URL/PID reliably.
    print(f"MOCKUP_PREVIEW_URL=http://localhost:{port}/")
    print(f"MOCKUP_PREVIEW_PID={os.getpid()}")
    print(f"mockup-preview: serving {root}")
    print(f"mockup-preview: open http://localhost:{port}/ (live-reload on)")
    sys.stdout.flush()
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
