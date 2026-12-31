"""Lê do Loki os pedidos de arquivo secreto, sem derrubá-lo.

Um pedido por vez, do dia mais novo para o mais antigo. O primeiro erro tranca o Loki até o fim da rodada, e a
memória dele é medida antes de cada consulta: cada dia lido fica nela por um tempo, e ler sete de uma vez já
derrubou um Loki de 512 MB. Passou de 70% do limite, tranca também.
"""
import json
import re
from urllib.parse import quote, urlencode

from lib import acessos, catalogo_logs, http_get
from lib.adaptadores.logql import FORMATO, NAO_RESPONDEU, do_loki
from lib.adaptadores.promql import momento
from lib.logins import carimbo
from lib.orcamento import Prazo

DIA = 86400
LIMITE = 1000
ORCAMENTO = 150
TIMEOUT = 40                 # um dia de log levou até 15 s num Loki pequeno
MAX_BYTES = 8 * 1024 * 1024
MAXIMO_DE_SITES = 4
MEMORIA_PADRAO_MB = 512       # sem `logs_memoria_mb` no alvo, supõe um Loki pequeno
DIAS_SEM_MEDIR = 2
TEMPO_ACABOU = "o tempo da leitura acabou"
SEM_LOGS_URL = "o cluster não declara `logs_url` no alvos.toml: aponte o Loki que recebe o log de acesso do Traefik"
MEMORIA = re.compile(r"^process_resident_memory_bytes (\d[\d.]*(?:e\+?\d{1,2})?)$", re.MULTILINE)


def _codificado(texto):
    """Cada letra aceita também a forma `%XX`: `/.e%6ev` entrega o mesmo arquivo."""
    return "".join(f"(?:{re.escape(letra)}|%{ord(letra):02x})" for letra in texto)


ACESSO = '|= `"RequestPath":"`'
SECRETO = ('|~ `(?i)"RequestPath":"[^"?]*' + _codificado("/")
           + "(?:" + "|".join(_codificado(trecho) for tipo in acessos.TIPOS for trecho in tipo["procura"]) + ")`")
ENTREGUE = '|~ `"DownstreamStatus":20[06][,}]`'
CAMPOS = ('| json h="RequestHost", p="RequestPath", m="RequestMethod", s="DownstreamStatus", z="DownstreamContentSize", '
          'a="ClientAddr", c="[\\"request_Cf-Connecting-Ip\\"]" | __error__="" | '
          'line_format "{{.h}}\\t{{.p}}\\t{{.m}}\\t{{.s}}\\t{{.z}}\\t{{.a}}\\t{{.c}}"')
PROVA = '|= `"RequestMethod":"GET"` |= `"DownstreamStatus":200`'


class Parou(Exception):
    """A leitura termina aqui. O texto é nosso, nunca do log."""


def memoria(raiz, timeout):
    """(bytes em uso, erro). Os dois None: o Loki respondeu, e não informa a memória."""
    status, corpo = http_get.get_com_status(f"{raiz}/metrics", [http_get.destino(raiz)], timeout=timeout)
    if status is None or status >= 500:
        return None, _motivo(status)
    m = MEMORIA.search(corpo) if status == 200 else None
    # nan-ok: a expressão só casa número escrito com dígitos
    return (float(m[1]) if m else None), None


def _motivo(status):
    return NAO_RESPONDEU if status is None else f"o Loki respondeu {status}"


def conferir_memoria(contexto):
    """Tranca o Loki que está perto do limite. Roda antes de cada consulta daqui, e uma vez antes das URLs mais acessadas.
    `mede` é None até a primeira medida; False é o Loki que não informa."""
    raiz, estado = do_loki(contexto)
    if estado["trancado"] or estado["mede"] is False:
        return
    agora, estado["trancado"] = memoria(raiz, contexto.get("http_timeout", contexto["timeout"]))
    if agora is None and estado["mede"] and not estado["trancado"]:
        estado["trancado"] = "o Loki parou de informar a memória"
    estado["mede"] = agora is not None
    limite = (contexto.get("logs_memoria_mb") or MEMORIA_PADRAO_MB) * 1024 ** 2
    if agora is not None and agora > 0.7 * limite:
        estado["trancado"] = (f"o Loki já usava {agora / 1024 ** 2:.0f} MB de memória, e ler mais poderia derrubá-lo; se o limite "
                              f"dele não é {limite / 1024 ** 2:.0f} MB, declare `logs_memoria_mb` no alvos.toml")


def _linhas(corpo):
    """[(segundos, texto)], ou None se não é a resposta esperada. Só `values`: o rótulo `stream` traz o caminho cru, e nem é tocado."""
    try:
        dados = json.loads(corpo)["data"]
        return [(int(quando) / 10 ** 9, texto) for s in dados["result"] for quando, texto in s["values"]
                if isinstance(texto, str)]
    except (ValueError, TypeError, KeyError):
        return None


class _Loki:
    def __init__(self, contexto, prazo):
        self.familia = catalogo_logs.familias()[0]
        self.raiz, self.estado = do_loki(contexto)
        self.prazo, self.contexto = prazo, contexto

    def consultar(self, filtro, inicio, fim, limite, direcao="backward"):
        conferir_memoria(self.contexto)
        if self.estado["trancado"]:
            raise Parou(self.estado["trancado"])
        if self.prazo.restante() < 1:
            raise Parou(TEMPO_ACABOU)
        timeout = self.prazo.timeout(TIMEOUT)
        url = f'{self.raiz}{self.familia["rota"]}?' + urlencode(
            {"query": f'{self.familia["seletor"]} {filtro} {CAMPOS}', "start": int(inicio) * 10 ** 9,
             "end": int(fim) * 10 ** 9, "limit": limite, "direction": direcao}, quote_via=quote)
        try:
            status, corpo = http_get.get_com_status(url, [http_get.destino(self.raiz)],
                                                    timeout=timeout, maximo=MAX_BYTES)
        except http_get.RespostaGrandeDemais:
            self._trancar("a resposta do Loki veio grande demais")
        if status is None and timeout < TIMEOUT and self.prazo.restante() < 1:
            raise Parou(TEMPO_ACABOU)          # quem cortou foi o nosso prazo, e não o Loki
        if status != 200:
            self._trancar(_motivo(status))
        linhas = _linhas(corpo)
        return self._trancar(FORMATO) if linhas is None else linhas

    def _trancar(self, motivo):
        self.estado["trancado"] = motivo
        raise Parou(motivo)


def _dias(loki, fim):
    """(acessos, desde quando, motivos do que faltou, se a contagem é um piso). `desde` é None se nada foi lido."""
    lidas, desde, falta, piso = set(), None, [], False
    dias = acessos.DIAS if loki.estado["mede"] else DIAS_SEM_MEDIR
    try:
        for n in range(dias):
            periodo = fim - (n + 1) * DIA, fim - n * DIA
            linhas = loki.consultar(f"{ACESSO} {SECRETO}", *periodo, LIMITE)
            lidas.update(linhas)
            if len(linhas) >= LIMITE:
                piso = True
                desde = min(quando for quando, _ in linhas)      # se a próxima falhar, o que já veio vale
                entregues = loki.consultar(f"{ACESSO} {SECRETO} {ENTREGUE}", *periodo, LIMITE)
                if len(entregues) >= LIMITE:
                    falta.append("houve pedidos demais num dia, e só os mais novos foram lidos")
                lidas.update(entregues)
            desde = periodo[0]
    except Parou as motivo:
        falta.append(str(motivo))
    if dias < acessos.DIAS and desde == fim - dias * DIA:
        falta.append(f"o Loki não informa quanta memória usa, e a leitura ficou em {dias} dias para não derrubá-lo")
    return acessos.ler(sorted(lidas)), desde, falta, piso


def _paginas(loki, duvidas):
    """{site: (tamanhos da página inicial, horário)}, no dia da última entrega. Sem ela, o caso fica "a conferir"."""
    paginas = {}
    try:
        for site, quando in duvidas[:MAXIMO_DE_SITES]:
            linhas = loki.consultar(f'|= `"RequestPath":"/"` |= `"RequestHost":"{site}"` {PROVA}',
                                    quando - acessos.MEIO_DIA, quando + acessos.MEIO_DIA, 50)
            paginas[site] = {a.tamanho for a in acessos.ler(linhas) if a.tamanho}, quando
    except Parou:
        pass
    return paginas


def _ler(alvo, contexto):
    fim = momento(contexto["at"])
    loki = _Loki(contexto, Prazo(ORCAMENTO))
    if loki.estado["lido_em"]:
        return {"lido": False, "motivo": None, "junto_com": loki.estado["lido_em"]}, []
    loki.estado["lido_em"] = alvo
    prova = acessos.ler(loki.consultar(f"{ACESSO} {PROVA}", fim - DIA, fim, 1))
    if not prova or prova[0].tamanho is None:
        raise Parou("não há acesso com sucesso e tamanho nas últimas 24 horas do log: o Traefik pode guardar só erros, "
                    "omitir o tamanho ou ter parado de enviar")
    inicio = fim - acessos.DIAS * DIA
    [(primeira, _), *_] = loki.consultar(ACESSO, inicio, fim, 1, "forward") or [(fim, "")]
    lidos, lido_desde, falta, piso = _dias(loki, fim)
    if lido_desde is None:
        raise Parou(falta[0])
    desde = max(primeira if primeira > inicio + DIA else inicio, lido_desde)
    encontrados = acessos.achados(alvo, lidos, _paginas(loki, acessos.em_duvida(lidos)))
    return ({"lido": True, "pedidos": sum(a.tipo is not None for a in lidos), "piso": piso,
             "desde": carimbo(desde) if desde > inicio else None, "falta": falta}, encontrados)


def ler(alvo, contexto):
    """(fatos, achados). Falha vira motivo, sem texto do log e sem derrubar a coleta."""
    if not contexto.get("logs_url"):
        return {"lido": False, "motivo": SEM_LOGS_URL}, []
    try:
        return _ler(alvo, contexto)
    except Parou as motivo:
        return {"lido": False, "motivo": str(motivo)}, []
    except Exception as erro:                      # noqa: BLE001 — a mensagem poderia citar a linha
        return {"lido": False, "motivo": f"erro interno: {type(erro).__name__}"}, []
