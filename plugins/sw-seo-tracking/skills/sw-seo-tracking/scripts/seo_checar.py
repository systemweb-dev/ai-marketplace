#!/usr/bin/env python3
"""Confere os fatos de SEO de um projeto contra as regras e a lista de páginas. Sai 0 sem problema, 2 com problema."""
import json
import os
import posixpath
import re
import sys
from urllib.parse import urlparse

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from seo_inventario import DINAMICO, inventariar  # noqa: E402


def _json(nome):
    with open(os.path.join(AQUI, "..", "references", "seo", nome), encoding="utf-8") as arquivo:
        return json.load(arquivo)


REGRAS = {regra["id"]: regra for regra in _json("regras.json")["regras"]}
OFICIAIS = _json("oficiais.json")
RECURSOS = re.compile(r"\.(?:css|js)\b|^/(?:assets|static|css|js)(?:/|$)")
LINK = re.compile(r"\[[^\]]+\]\(([^)\s]+)\)")
VERSAO_MD = re.compile(r"(?:index)?(?:\.html)?\.md$|index\.html$|\.html$")
PARAMETRO = re.compile(r":\w+|\{\w+\}|\[\w+\]")
OG = ("og:title", "og:type", "og:image", "og:url")
CAMPOS = (("title", "pagina_sem_titulo", "titulo_repetido", "<title>"),
          ("description", "pagina_sem_descricao", "descricao_repetida", '<meta name="description">'),
          ("canonical", "canonical_ausente", None, '<link rel="canonical">'))
LISTAS = ("shared", "not_pages", "noindex_ok")
BLOQUEIO = re.compile(r"\b(?:noindex|nosnippet|none)\b|max-snippet\s*:\s*0\b", re.I)
FORMATO = ('{"pages": [{"route": "/", "file": "caminho/do/arquivo", "public": true, "title": "...", "description": "...", '
           '"canonical": "...", "set_in_code": []}], "shared": [], "not_pages": [], "noindex_ok": []}')


def achado(regra, arquivo, detalhe, linha=None):
    return {"regra": regra, "nivel": REGRAS[regra]["nivel"], "arquivo": arquivo, "linha": linha, "detalhe": detalhe}


def casa(rota, caminho):
    partes = ["[^/]+" if PARAMETRO.fullmatch(parte) else re.escape(parte) for parte in rota.strip("/").split("/")]
    return re.fullmatch("/".join(partes), caminho.strip("/")) is not None


def ler_lista(caminho, raiz):
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            lista = json.load(arquivo)
    except (OSError, ValueError) as erro:
        raise ValueError("não deu para ler a lista de páginas: %s" % erro)
    paginas = lista.get("pages") if isinstance(lista, dict) else None
    textos = lambda valor: isinstance(valor, list) and all(isinstance(item, str) for item in valor)  # noqa: E731
    certo = (isinstance(paginas, list) and paginas and all(textos(lista.get(chave, [])) for chave in LISTAS)
             and all(isinstance(p, dict) and isinstance(p.get("route"), str) and p["route"]
                     and isinstance(p.get("file"), str) and p["file"] and textos(p.get("set_in_code", []))
                     and all(isinstance(p.get(campo, ""), str) for campo, *_ in CAMPOS) for p in paginas))
    if not certo:
        raise ValueError("formato esperado: " + FORMATO)
    sumidos = sorted({p["file"] for p in paginas if not os.path.isfile(os.path.join(raiz, p["file"]))})
    if sumidos:
        raise ValueError("arquivo da lista que não existe no projeto: " + ", ".join(sumidos))
    return lista


def normalizar(lista):
    """Cópia da lista com os caminhos no formato do inventário (sem ./ na frente)."""
    limpo = lambda caminho: posixpath.normpath(caminho.replace(os.sep, "/"))  # noqa: E731
    saida = dict(lista, pages=[dict(pagina, file=limpo(pagina["file"])) for pagina in lista["pages"]])
    for chave in LISTAS:
        saida[chave] = [limpo(caminho) for caminho in lista.get(chave, [])]
    return saida


def marcas_do_arquivo(fato, campo):
    return {"title": fato["titles"], "description": fato["metas"].get("description", []),
            "canonical": fato["canonical"]}[campo]


def checar_paginas(lista, fatos):
    achados = []
    publicas = [pagina for pagina in lista["pages"] if pagina.get("public", True)]
    por_arquivo = {fato["arquivo"]: fato for fato in fatos}
    for campo, falta, repetido, marca in CAMPOS:
        donas = {}
        for pagina in publicas:
            valor = (pagina.get(campo) or "").strip()
            no_codigo = campo in pagina.get("set_in_code", [])
            origens = [por_arquivo[arquivo] for arquivo in [pagina["file"]] + lista["shared"] if arquivo in por_arquivo]
            if not valor:
                achados.append(achado(falta, pagina["file"], "rota %s" % pagina["route"]))
                continue
            if not no_codigo and not any(marcas_do_arquivo(fato, campo) for fato in origens):
                achados.append(achado(falta, pagina["file"], "rota %s: a lista traz o valor, mas nenhum arquivo da página "
                                      "(nem os de shared) tem %s; se é o código que escreve, declare em set_in_code"
                                      % (pagina["route"], marca)))
                continue
            proprias = marcas_do_arquivo(por_arquivo[pagina["file"]], campo) if pagina["file"] in por_arquivo else []
            for propria in proprias:
                escrito = propria["valor"].strip()
                if escrito and not DINAMICO.search(escrito + valor) and escrito not in valor and valor not in escrito:
                    achados.append(achado("lista_diverge_do_arquivo", pagina["file"],
                                          '%s: a lista diz "%s" e o arquivo diz "%s"' % (campo, valor, escrito),
                                          propria["linha"]))
            if repetido and not DINAMICO.search(valor):
                donas.setdefault(valor, []).append(pagina)
            if campo == "canonical" and not DINAMICO.search(valor) and not casa(pagina["route"], urlparse(valor).path):
                achados.append(achado("canonical_de_outra_pagina", pagina["file"],
                                      "rota %s aponta para %s" % (pagina["route"], valor)))
        for valor, paginas in donas.items():
            if len(paginas) > 1:
                rotas = ", ".join(pagina["route"] for pagina in paginas)
                achados.append(achado(repetido, paginas[0]["file"], '"%s" em %s' % (valor, rotas)))
    conhecidos = {pagina["file"] for pagina in lista["pages"]} | set(lista["shared"])
    das_publicas = ({pagina["file"] for pagina in publicas} | set(lista["shared"])) - set(lista["noindex_ok"])
    soltas = {pagina["file"] for pagina in publicas}
    for fato in fatos:
        arquivo = fato["arquivo"]
        if arquivo not in conhecidos and (fato["html"] or fato["estende"] or fato["titles"]):
            achados.append(achado("pagina_fora_da_lista", arquivo, "inclua em pages, shared ou not_pages"))
        if len(fato["canonical"]) > 1:
            achados.append(achado("canonical_duplicado", arquivo, "%d canonicals" % len(fato["canonical"]),
                                  fato["canonical"][1]["linha"]))
        if arquivo in das_publicas:
            for meta in fato["metas"].get("robots", []) + fato["metas"].get("googlebot", []):
                if BLOQUEIO.search(meta["valor"]) and not DINAMICO.search(meta["valor"]):
                    achados.append(achado("noindex_em_pagina_publica", arquivo, meta["valor"], meta["linha"]))
        if arquivo in soltas and fato["html"]:
            if fato["h1"] != 1:
                achados.append(achado("h1_ausente_ou_repetido", arquivo, "%d <h1>" % fato["h1"]))
            if not fato["lang"]:
                achados.append(achado("lang_ausente", arquivo, "<html> sem lang"))
    return achados


def checar_arquivos(fatos, conhecidos):
    achados = []
    for fato in fatos:
        achados += [achado("imagem_sem_alt", fato["arquivo"], "<img> sem alt", linha)
                    for linha in fato["imagens_sem_alt"]]
        achados += [achado("link_sem_href", fato["arquivo"], "<a> sem href", linha)
                    for linha in fato["links_sem_href"]]
    documentos = sorted((fato["arquivo"] for fato in fatos if fato["html"]), key=lambda arquivo: arquivo not in conhecidos)
    if documentos:
        if not any("viewport" in fato["metas"] for fato in fatos):
            achados.append(achado("viewport_ausente", documentos[0], "nenhum arquivo declara o viewport"))
        faltam = [marca for marca in OG if not any(fato["og"].get(marca, {}).get("valor", "").strip() for fato in fatos)]
        if faltam:
            achados.append(achado("og_incompleto", documentos[0], "falta " + ", ".join(faltam)))
        if not any("twitter:card" in fato["twitter"] for fato in fatos):
            achados.append(achado("twitter_ausente", documentos[0], "nenhum arquivo declara twitter:card"))
    return achados


def checar_rastreamento(paginas, inventario):
    achados = []
    busca = {nome.lower() for nome in OFICIAIS["robos_ia"]["busca"]}
    treino = {nome.lower() for nome in OFICIAIS["robos_ia"]["treino"]}
    if not inventario["robots"]:
        achados.append(achado("sem_robots", "robots.txt", "o site não tem robots.txt"))
    for robots in inventario["robots"]:
        for grupo in robots["grupos"]:
            tudo = bool({"/", "/*"} & set(grupo["disallow"])) and not grupo["allow"]
            if tudo and "*" in grupo["agentes"]:
                achados.append(achado("robots_bloqueia_tudo", robots["arquivo"], "User-agent: * com Disallow: /"))
            for regra in grupo["disallow"]:
                if RECURSOS.search(regra):
                    achados.append(achado("robots_bloqueia_recursos", robots["arquivo"], "Disallow: " + regra))
            for agente in grupo["agentes"] if tudo else []:
                if agente.lower() in busca:
                    achados.append(achado("robo_de_busca_ia_bloqueado", robots["arquivo"], agente))
                elif agente.lower() in treino:
                    achados.append(achado("robo_de_treino_bloqueado", robots["arquivo"], agente))
    if not inventario["sitemaps"]:
        achados.append(achado("sem_sitemap", "sitemap.xml", "o site não tem sitemap"))
        return achados
    caminhos = []
    for sitemap in inventario["sitemaps"]:
        if not sitemap["valido"]:
            achados.append(achado("sitemap_invalido", sitemap["arquivo"], "o arquivo não é um XML válido"))
        for url in sitemap["urls"]:
            caminho = urlparse(url).path
            if caminho.endswith(".xml"):
                continue
            caminhos.append(caminho)
            if not any(casa(pagina["route"], caminho) for pagina in paginas):
                achados.append(achado("sitemap_rota_inexistente", sitemap["arquivo"], url))
    if all(sitemap["valido"] for sitemap in inventario["sitemaps"]):
        for pagina in paginas:
            rota = pagina["route"]
            if (pagina.get("public", True) and not any(PARAMETRO.fullmatch(parte) for parte in rota.split("/"))
                    and not any(casa(rota, caminho) for caminho in caminhos)):
                achados.append(achado("rota_fora_do_sitemap", inventario["sitemaps"][0]["arquivo"], rota))
    return achados


def checar_llms(paginas, inventario):
    arquivos_llms = inventario["llms"]
    if not arquivos_llms:
        return [achado("llms_ausente", "llms.txt", "o site não tem llms.txt")]
    achados = []
    enderecos = [pagina.get("canonical") or "" for pagina in paginas]
    enderecos += [url for sitemap in inventario["sitemaps"] for url in sitemap["urls"]]
    enderecos += [url for robots in inventario["robots"] for url in robots["sitemaps"]]
    sites = {urlparse(url).netloc for url in enderecos} - {""}
    for llms in arquivos_llms:
        linhas = llms["texto"].split("\n")
        numero = next((numero for numero, linha in enumerate(linhas, 1) if linha.strip()), 1)
        if not linhas[numero - 1].startswith("# "):
            achados.append(achado("llms_sem_titulo", llms["arquivo"], "a primeira linha tem de ser '# Nome do site'", numero))
        em_secao = False
        for numero, linha in enumerate(linhas, 1):
            em_secao = em_secao or linha.startswith("## ")
            if em_secao and linha.lstrip().startswith(("- ", "* ")) and not LINK.search(linha):
                achados.append(achado("llms_item_sem_link", llms["arquivo"], linha.strip(), numero))
            for url in LINK.findall(linha):
                destino = urlparse(url)
                if destino.netloc == "SEU-SITE":
                    achados.append(achado("llms_link_inexistente", llms["arquivo"],
                                          url + " (troque SEU-SITE pelo endereço do site)", numero))
                    continue
                if destino.scheme not in ("", "http", "https") or (destino.netloc and destino.netloc not in sites):
                    continue
                caminhos = (destino.path, VERSAO_MD.sub("", destino.path))
                if not any(casa(pagina["route"], caminho) for pagina in paginas for caminho in caminhos):
                    achados.append(achado("llms_link_inexistente", llms["arquivo"], url, numero))
    return achados


def checar_estruturado(fatos):
    achados = []
    for fato in fatos:
        for bloco in fato["jsonld"]:
            if bloco["valido"] is False:
                achados.append(achado("jsonld_invalido", fato["arquivo"], "o bloco não é um JSON válido", bloco["linha"]))
            for item in bloco["itens"]:
                if item["tipo"] in OFICIAIS["aposentados"]:
                    achados.append(achado("tipo_aposentado", fato["arquivo"], item["tipo"], bloco["linha"]))
                for campo in OFICIAIS["obrigatorios"].get(item["tipo"], []) if item["campos"] is not None else []:
                    if campo not in item["campos"]:
                        achados.append(achado("jsonld_campo_obrigatorio", fato["arquivo"],
                                              "%s sem %s" % (item["tipo"], campo), bloco["linha"]))
        achados += [achado("tipo_aposentado", fato["arquivo"], item["tipo"], item["linha"])
                    for item in fato["microdata"] if item["tipo"] in OFICIAIS["aposentados"]]
    if any(fato["html"] for fato in fatos) and not any(fato["jsonld"] or fato["microdata"] for fato in fatos):
        achados.append(achado("sem_dado_estruturado", next(fato["arquivo"] for fato in fatos if fato["html"]),
                              "nenhum arquivo traz dado estruturado"))
    return achados


def checar(raiz, lista):
    inventario, lista = inventariar(raiz), normalizar(lista)
    fora = set(lista["not_pages"])
    fatos = [fato for fato in inventario["arquivos"] if fato["arquivo"] not in fora]
    conhecidos = {pagina["file"] for pagina in lista["pages"]} | set(lista["shared"])
    achados = [achado("arquivo_nao_lido", arquivo, "passa de 2 MB; confira à mão ou ponha em not_pages")
               for arquivo in inventario["nao_lidos"] if arquivo not in fora]
    achados += (checar_paginas(lista, fatos) + checar_arquivos(fatos, conhecidos) + checar_estruturado(fatos)
               + checar_rastreamento(lista["pages"], inventario) + checar_llms(lista["pages"], inventario))
    achados.sort(key=lambda a: (a["regra"], a["arquivo"], a["linha"] or 0, a["detalhe"]))
    return {"problemas": [a for a in achados if a["nivel"] == "problema"],
            "opcionais": [a for a in achados if a["nivel"] == "opcional"],
            "nao_conferidos": [{"rota": pagina["route"], "campos": sorted(pagina["set_in_code"])}
                               for pagina in lista["pages"] if pagina.get("public", True) and pagina.get("set_in_code")]}


def main():
    if len(sys.argv) != 4 or sys.argv[2] != "--paginas" or not os.path.isdir(sys.argv[1]):
        print("uso: seo_checar.py <raiz do projeto> --paginas <lista.json>\n" + FORMATO, file=sys.stderr)
        return 2
    try:
        resultado = checar(sys.argv[1], ler_lista(sys.argv[3], sys.argv[1]))
    except ValueError as erro:
        resultado = {"problemas": [achado("lista_de_paginas_invalida", sys.argv[3], str(erro))], "opcionais": [],
                     "nao_conferidos": []}
    print(json.dumps(resultado, ensure_ascii=False, indent=2, sort_keys=True))
    return 2 if resultado["problemas"] else 0


if __name__ == "__main__":
    sys.exit(main())
