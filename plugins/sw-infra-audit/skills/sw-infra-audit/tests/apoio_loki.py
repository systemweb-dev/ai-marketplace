# tests/apoio_loki.py
"""Um Loki falso que aplica os filtros da consulta à linha crua, como o de verdade. Nenhum teste abre socket."""
import json
import re
from urllib.parse import parse_qs, urlsplit

from lib.adaptadores.promql import momento

AT = "2026-12-31T10:00:00Z"
FIM = momento(AT)
DIA = 86400
URL = "http://logs.interno:3100"
CLOUDFLARE = "172.64.0.9:443"
IP = "203.0.113.7"
MB = 1024 * 1024


def acesso(caminho="/", status=200, tamanho=5000, site="loja.exemplo.test", quando=FIM - 3600, metodo="GET", conexao=CLOUDFLARE,
           informado=IP, **outros):
    campos = {"ClientAddr": conexao, "ClientHost": "192.0.2.66", "DownstreamContentSize": tamanho, "DownstreamStatus": status,
              "Duration": 1000, "RequestHost": site, "RequestMethod": metodo, "RequestPath": caminho, "request_Cookie": "sessao=marcador",
              "request_Cf-Connecting-Ip": informado, **outros}
    return quando, json.dumps({k: v for k, v in campos.items() if v is not None}, separators=(",", ":"))


SEMANA = [acesso(quando=FIM - 60), acesso(quando=FIM - 7 * DIA + 60)]      # a prova e o começo do período
CAMPO = re.compile(r'(\w)="(?:\[\\"([\w-]+)\\"\]|(\w+))"')


class Loki:
    """`memoria` é a lista de medidas, uma por pedido a /metrics (a última se repete); None: não informa."""

    def __init__(self, linhas=(), memoria=(90 * MB,), falha=None):
        self.linhas, self.memoria, self.falha = [*SEMANA, *linhas], memoria, falha
        self.consultas, self.medidas = [], 0

    def __call__(self, url, permitidos, timeout=None, maximo=None):
        assert permitidos == [("logs.interno", 3100)]
        partes = urlsplit(url)
        if partes.path == "/metrics":
            self.medidas += 1
            if self.memoria is None:
                return 404, ""
            return 200, f"go_threads 9\nprocess_resident_memory_bytes {self.memoria[min(self.medidas, len(self.memoria)) - 1]:e}\n"
        q = {k: v[0] for k, v in parse_qs(partes.query).items()}
        self.consultas.append(q["query"])
        if self.falha and (resposta := self.falha(len(self.consultas))):
            if isinstance(resposta, Exception):
                raise resposta
            return resposta
        filtros = q["query"].split("| json")[0]
        campos = {letra: composto or simples for letra, composto, simples in CAMPO.findall(q["query"].split("| json")[1])}
        achadas = []
        for quando, crua in self.linhas:
            if not int(q["start"]) <= quando * 10 ** 9 < int(q["end"]):
                continue
            if (all(texto in crua for texto in re.findall(r"\|= `([^`]*)`", filtros))
                    and all(re.search(padrao, crua) for padrao in re.findall(r"\|~ `([^`]*)`", filtros))):
                try:
                    dados = json.loads(crua)
                except ValueError:
                    continue                                     # `__error__=""`
                achadas.append((quando, "\t".join(str(dados.get(campos[c], "")) for c in re.findall(r"{{\.(\w)}}", q["query"]))))
        achadas.sort(reverse=q["direction"] == "backward")
        return 200, json.dumps({"status": "success", "data": {"resultType": "streams", "result": [
            {"stream": {"p": "/marcador"}, "values": [[str(int(quando * 10 ** 9)), texto]]} for quando, texto in achadas[:int(q["limit"])]]}})
