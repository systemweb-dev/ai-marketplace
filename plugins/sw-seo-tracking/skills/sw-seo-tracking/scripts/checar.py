#!/usr/bin/env python3
"""Confere o catálogo de eventos contra o padrão e o código contra o catálogo. Sai 0 sem problema, 2 com."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inventario import argumentos, fachadas_do_catalogo, inventariar, ler_catalogo, pessoal  # noqa: E402

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "destinos", "oficiais.json"),
          encoding="utf-8") as _arquivo:
    OFICIAIS = json.load(_arquivo)

FORMATO = re.compile(r"^[a-z][a-z0-9_]*$")
GENERICOS = {"click", "button_click", "link_click", "event", "action", "interaction", "submit", "view"}
LIMITE = 40  # o do GA4, o mais curto dos três
DESTINOS = ("ga4", "meta", "umami", "tiktok", "google_ads", "linkedin")
ROTULO_DO_ADS = re.compile(r"(AW-\d{6,})/[\w-]+")
AUTOMATICOS = {("ga4", "page_view"), ("meta", "PageView")}  # disparados junto com o carregamento do destino


def _snake(nome):
    return re.sub(r"(?<!^)([A-Z])", r"_\1", nome).lower()


NOME_DA_META = {_snake(meta): ga4 for ga4, meta in OFICIAIS["ga4_to_meta"].items()}


def checar_catalogo(catalogo, onde):
    problemas = []

    def acusar(regra, evento, detalhe):
        problemas.append({"regra": regra, "arquivo": onde, "evento": evento, "detalhe": detalhe})

    for nome, dados in sorted(catalogo.get("events", {}).items()):
        if not FORMATO.match(nome) or len(nome) > LIMITE:
            acusar("formato", nome, "minúsculas, números e _, começando por letra, até 40 caracteres")
        if any(nome.startswith(prefixo) for prefixo in OFICIAIS["ga4_reserved_prefixes"]):
            acusar("formato", nome, "prefixo reservado do GA4")
        if nome in GENERICOS:
            acusar("generico", nome, "diga o que a ação significa (ex.: plan_selected)")
        if nome in NOME_DA_META and nome not in OFICIAIS["ga4"]:
            acusar("nome_oficial", nome, "use o nome do Google: %s" % NOME_DA_META[nome])
        if not str(dados.get("description", "")).strip():
            acusar("descricao", nome, "falta a descrição")
        for parametro in dados.get("params", []):
            if not FORMATO.match(parametro):
                acusar("parametro", nome, "parâmetro fora do formato: %s" % parametro)
            if pessoal(parametro):
                acusar("dado_pessoal", nome, "parâmetro com dado pessoal: %s" % parametro)
        destinos = dados.get("destinations") or {}
        if not destinos:
            acusar("traducao", nome, "falta destinations")
        for destino, enviado in sorted(destinos.items()):
            if destino not in DESTINOS:
                acusar("traducao", nome, "destino desconhecido: %s" % destino)
            elif destino == "meta":
                esperado = OFICIAIS["ga4_to_meta"].get(nome)
                if esperado and enviado != esperado:
                    acusar("traducao", nome, "na Meta o nome oficial é %s" % esperado)
                elif not esperado and enviado != nome and enviado not in OFICIAIS["meta"]:
                    acusar("traducao", nome, "na Meta use o próprio nome ou um evento padrão dela")
            elif destino == "tiktok":
                esperado = OFICIAIS["ga4_to_tiktok"].get(nome)
                if esperado and enviado != esperado:
                    acusar("traducao", nome, "no TikTok o evento padrão é %s" % esperado)
                elif enviado in OFICIAIS["tiktok_reserved"]:
                    acusar("traducao", nome, "%s é nome reservado do TikTok: use um evento padrão dele" % enviado)
                elif not esperado and enviado != nome and enviado not in OFICIAIS["tiktok"]:
                    acusar("traducao", nome, "no TikTok use um evento padrão dele ou o próprio nome")
            elif destino == "google_ads":
                if not isinstance(enviado, str) or not ROTULO_DO_ADS.fullmatch(enviado):
                    acusar("traducao", nome, "no Google Ads o valor é o send_to do painel: AW-<id>/<rótulo>")
            elif destino == "linkedin":
                if isinstance(enviado, bool) or not isinstance(enviado, int) or enviado <= 0:
                    acusar("traducao", nome, "no LinkedIn o valor é o número da conversão criada no painel")
            elif enviado != nome:
                acusar("traducao", nome, "no %s o nome é o do catálogo: %s" % (destino, nome))
    return problemas


def checar_fachada(catalogo, inventario, onde):
    """Sem fachada declarada e achada, o inventário deduz, e um 0 não prova nada."""
    declaradas = fachadas_do_catalogo(catalogo)
    bruto = catalogo.get("facade") or []
    faltas = [] if declaradas and len(declaradas) == len(bruto if isinstance(bruto, list) else [bruto]) \
        else ["falta facade com file e entries"]
    faltas += ["o arquivo da fachada não foi achado: %s" % f["file"] for f in declaradas
               if f["file"] not in inventario["fachadas"]]
    return [{"regra": "fachada", "arquivo": onde, "detalhe": falta} for falta in faltas]


def checar_destinos(catalogo, inventario, onde):
    """Destino do catálogo que o projeto não carrega ou que o ponto único não envia."""
    usados = {}
    for dados in catalogo.get("events", {}).values():
        for destino, enviado in (dados.get("destinations") or {}).items():
            usados.setdefault(destino, []).append(enviado)
    fora = set(catalogo.get("loaded_elsewhere") or [])
    achados = inventario["destinos"]
    faltas = []
    # só os destinos de anúncio: nos outros o identificador costuma vir de variável de ambiente
    for destino in sorted({"google_ads", "linkedin", "tiktok"} & set(usados) - fora):
        carregados = achados.get(destino, {}).get("ids") or []
        contas = sorted({conta.group(1) for conta in map(ROTULO_DO_ADS.fullmatch, map(str, usados[destino])) if conta}
                        - set(carregados)) if destino == "google_ads" and carregados else []
        if not carregados:
            faltas.append(("destino_sem_carregamento",
                           "%s está no catálogo, mas o projeto não carrega esse destino" % destino))
        faltas += [("destino_sem_carregamento", "o catálogo usa a conta %s, que o projeto não carrega" % conta)
                   for conta in contas]
    declaradas = [inventario["fachadas"][f["file"]] for f in fachadas_do_catalogo(catalogo)
                  if f["file"] in inventario["fachadas"]]
    enviados = {destino for fachada in declaradas for destino in fachada["destinos"]}
    for destino in sorted(set(usados) & set(DESTINOS) - enviados) if declaradas else ():
        faltas.append(("destino_sem_envio", "%s está no catálogo, mas o ponto único não envia a esse destino" % destino))
    return [{"regra": regra, "arquivo": onde, "detalhe": detalhe} for regra, detalhe in faltas]


def checar_codigo(inventario, catalogo):
    problemas = []
    conhecidos = catalogo.get("events", {})
    for evento in inventario["eventos"]:
        local = {"arquivo": evento["arquivo"], "linha": evento["linha"]}
        if evento["nome"] is None:
            problemas.append(dict(local, regra="nome_dinamico", detalhe=evento["trecho"]))
        elif evento["origem"] in DESTINOS:
            # dentro da fachada só sobra chamada com nome fixo: ela não passa pelo catálogo
            fora = "do catálogo" if evento["arquivo"] in inventario["fachadas"] else "da fachada"
            if (evento["origem"], evento["nome"]) not in AUTOMATICOS:
                problemas.append(dict(local, regra="chamada_direta",
                                      detalhe="%s chamado fora %s: %s" % (evento["origem"], fora, evento["nome"])))
        elif evento["nome"] not in conhecidos:
            problemas.append(dict(local, regra="fora_do_catalogo", detalhe=evento["nome"]))
        else:
            previstos = conhecidos[evento["nome"]].get("params", [])
            for parametro in evento.get("params", []):
                if parametro not in previstos:
                    problemas.append(dict(local, regra="parametro_fora_do_catalogo",
                                          detalhe="%s: %s" % (evento["nome"], parametro)))
    for achado in inventario["pessoais"]:
        problemas.append({"arquivo": achado["arquivo"], "linha": achado["linha"], "regra": "dado_pessoal",
                          "detalhe": achado["chave"]})
    return problemas


def main():
    lidos = argumentos(sys.argv)
    if lidos is None:
        print("uso: checar.py <raiz do projeto> [--catalogo caminho/events.json]", file=sys.stderr)
        return 2
    try:
        catalogo, onde = ler_catalogo(*lidos)
    except ValueError as erro:
        problemas = [{"regra": "catalogo_invalido", "arquivo": lidos[1] or "tracking/events.json",
                      "detalhe": str(erro)}]
        print(json.dumps({"problemas": problemas}, ensure_ascii=False, indent=2, sort_keys=True))
        return 2
    inventario = inventariar(lidos[0], fachadas_do_catalogo(catalogo))
    if catalogo is None and not inventario["eventos"] and lidos[1] is None:
        problemas = []
    elif catalogo is None:
        problemas = [{"regra": "sem_catalogo", "arquivo": onde, "detalhe": "o catálogo de eventos não existe"}]
    else:
        problemas = (checar_catalogo(catalogo, onde) + checar_fachada(catalogo, inventario, onde)
                     + checar_destinos(catalogo, inventario, onde))
    problemas += checar_codigo(inventario, catalogo or {})
    print(json.dumps({"problemas": problemas}, ensure_ascii=False, indent=2, sort_keys=True))
    return 2 if problemas else 0


if __name__ == "__main__":
    sys.exit(main())
