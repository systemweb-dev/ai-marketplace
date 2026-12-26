#!/usr/bin/env python3
"""Lista destinos de tracking, fachada e eventos de um projeto web. Só leitura, saída em JSON."""
import json
import os
import re
import sys

EXTENSOES = (".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".vue", ".svelte", ".astro", ".html", ".htm", ".twig",
             ".php", ".erb", ".ejs", ".hbs", ".liquid")
PASTAS_FORA = {"node_modules", "vendor", "dist", "build", "coverage", "bower_components", "tmp", "cache"}
LINHA_GERADA = 2000

STR = r"""(['"`])((?:(?!\1)[^\\\n])*)\1"""
ABRE = r"\s*(?:\?\.\s*)?\(\s*"  # "(" ou "?.("
DESTINOS = {
    "ga4": [r"googletagmanager\.com/gtag/js", r"\bgtag" + ABRE],
    "meta": [r"connect\.facebook\.net", r"\bfbq" + ABRE],
    "umami": [r"data-website-id", r"\bumami\s*\??\.\s*track" + ABRE, r"data-umami-event"],
    "tiktok": [r"\bttq\s*\??\.\s*(?:track|load|page)" + ABRE],
    "google_ads": [r"\bAW-\d{6,}\b", r"\bgtag" + ABRE + r"['\"]event['\"]\s*,\s*['\"]conversion['\"]"],
    "linkedin": [r"\blintrk" + ABRE, r"_linkedin_(?:data_)?partner_id"],
}
NAO_TRATADOS = {
    "gtm": [r"googletagmanager\.com/gtm\.js", r"\bdataLayer\.push\s*\(\s*\{"],
    "pinterest": [r"\bpintrk\s*\("],
    "x": [r"\btwq\s*\("],
    "clarity": [r"clarity\.ms/tag"],
    "plausible": [r"\bplausible\s*\("],
    "posthog": [r"\bposthog\.capture\s*\("],
    "matomo": [r"\b_paq\.push\s*\("],
}
# filtro barato: só arquivo que cita uma destas palavras passa pelas buscas de destino
MARCAS = ("gtag", "fbq", "umami", "googletagmanager", "facebook.net", "data-website-id", "dataLayer", "ttq",
          "lintrk", "_linkedin_", "AW-", "pintrk", "twq", "clarity.ms", "plausible", "posthog", "_paq")
IDS = {
    "ga4": r"\bG-[A-Z0-9]{6,}\b",
    "meta": r"fbq" + ABRE + r"['\"]init['\"]\s*,\s*['\"](\d{6,})['\"]",
    "umami": r"data-website-id['\"]?\s*[=,:]\s*['\"]([0-9a-f-]{36})['\"]",
    "tiktok": r"\bttq\s*\??\.\s*load" + ABRE + r"['\"]([A-Za-z0-9]{8,})['\"]",
    "google_ads": r"\bAW-\d{6,}\b",
    "linkedin": r"_linkedin_(?:data_)?partner_id\s*=\s*['\"]?(\d+)",
}
TRACK = r"['\"]track(?:Custom)?['\"]\s*"
CHAMADAS = {
    "ga4": r"\bgtag" + ABRE + r"['\"]event['\"]\s*,\s*",
    # aceita também a escolha na hora: fbq(padrao ? 'track' : 'trackCustom', nome)
    "meta": r"\bfbq" + ABRE + r"(?:[^,()'\"]*(?:\([^()]*\))?[^,()'\"]*\?\s*" + TRACK + r":\s*)?" + TRACK + r",\s*",
    "umami": r"\bumami\s*\??\.\s*track" + ABRE,
    "tiktok": r"\bttq\s*\??\.\s*track" + ABRE,
}
ATRIBUTO_UMAMI = r"data-umami-event\s*=\s*" + STR
# o LinkedIn não tem nome de evento: a conversão é um número (ou, no ponto único, a variável que o carrega)
CONVERSAO_LINKEDIN = (r"\blintrk" + ABRE + r"['\"]track['\"]"
                      r"(?:\s*,\s*\{[^}]*?['\"]?conversion_id['\"]?\s*:\s*([\w$.]+))?")
# envio de dado do visitante (e-mail, telefone) para casar com o perfil dele na plataforma
IDENTIFICACAO = {"ttq.identify": r"\bttq\s*\??\.\s*identify" + ABRE,
                 "lintrk setUserData": r"\blintrk" + ABRE + r"['\"]setUserData['\"]"}
ENVIO_DO_PONTO_UNICO = ("ga4", "conversion")  # gtag('event', 'conversion', ...) é como o ponto único fala com o Google Ads
IDENT = r"[A-Za-z_$][\w$]*"
NAO_E_FUNCAO = {"if", "for", "while", "switch", "catch", "function", "return", "gtag", "fbq", "typeof", "new"}
DEFINICAO = (r"^\s*(?:export\s+)?(?:default\s+)?(?:static\s+)?(?:async\s+)?(?:(?:const|let|var|function|return\s+function)\s+)?"
             r"(%s)\s*(?:[:=]\s*(?:async\s*)?(?:function\s*)?)?\(\s*(%s)\s*[,)=]" % (IDENT, IDENT))
CONSTANTES = r"(?:const|let|var)\s+(%s)\s*=\s*(?:Object\.freeze\(\s*)?(?=\{)" % IDENT
PESSOAIS_EXATOS = {"mail", "cpf", "rg", "cnpj", "token", "login", "username", "fullname", "firstname", "lastname",
                   "sobrenome"}
PESSOAIS_DENTRO = ("email", "phone", "telefone", "celular", "whatsapp", "address", "endereco", "birthda",
                   "nascimento", "password", "senha", "documento")
DONOS_DE_NOME = {"user", "first", "last", "full", "customer", "client", "cliente", "usuario", "completo"}
NAO_E_O_DADO = {"sent", "verified", "confirmed", "enabled", "count", "status", "at"}  # email_sent, email_verified_at


def arquivos(raiz):
    for pasta, subpastas, nomes in os.walk(raiz):
        subpastas[:] = sorted(p for p in subpastas if p not in PASTAS_FORA and not p.startswith("."))
        for nome in sorted(nomes):
            if nome.endswith(EXTENSOES) and ".min." not in nome:
                yield os.path.join(pasta, nome)


def ler(caminho):
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            texto = arquivo.read()
    except (UnicodeDecodeError, OSError):
        return None
    # linha gerada (bundle, imagem embutida) sai; o resto do arquivo fica, com a numeração de linhas intacta
    return "\n".join(linha if len(linha) <= LINHA_GERADA else "" for linha in texto.split("\n"))


def linha_de(texto, posicao):
    return texto.count("\n", 0, posicao) + 1


def pessoal(chave):
    tokens = [t.lower() for parte in re.split(r"[^A-Za-z0-9]+", chave) if parte
              for t in ([parte] if parte.isupper() else re.findall(r"[A-Z]+(?![a-z])|[A-Z]?[a-z0-9]+", parte))]
    tokens = [t for t in tokens if t not in ("do", "da", "de", "of")]
    if not tokens or tokens[0] in ("has", "is") or tokens[-1] in NAO_E_O_DADO:
        return False
    if any(t in PESSOAIS_EXATOS or any(parte in t for parte in PESSOAIS_DENTRO) for t in tokens):
        return True
    return any(t in ("name", "nome") and bool(DONOS_DE_NOME & set(tokens[max(0, i - 1):i] + tokens[i + 1:i + 2]))
               for i, t in enumerate(tokens))


def objeto_em(texto, inicio):
    """Chaves de primeiro nível do objeto literal que começa em `inicio`, e se há espalhamento (...x)."""
    if inicio >= len(texto) or texto[inicio] != "{":
        return None, False
    nivel, fim = 0, inicio
    for fim in range(inicio, min(len(texto), inicio + 3000)):
        if texto[fim] in "{[(":
            nivel += 1
        elif texto[fim] in "}])":
            nivel -= 1
            if nivel == 0:
                break
    corpo = texto[inicio + 1:fim]
    plano, nivel = [], 0
    for letra in corpo:
        if letra in "{[(":
            nivel += 1
        elif letra in "}])":
            nivel -= 1
        plano.append(letra if nivel == 0 else " ")
    chaves = []
    for parte in "".join(plano).split(","):
        parte = parte.strip()
        if parte.startswith("..."):
            continue
        achado = re.match(r"['\"]?(%s)['\"]?\s*(?::|$)" % IDENT, parte)
        if achado:
            chaves.append(achado.group(1))
    return chaves, "..." in "".join(plano)


def argumento(texto, posicao):
    """Lê o nome do evento em `posicao`: literal, ou None se for expressão. Devolve (nome, posição depois)."""
    achado = re.compile(STR).match(texto, posicao)
    if not achado or "${" in achado.group(2):
        return None, posicao
    resto = re.compile(r"\s*([,)])").match(texto, achado.end())
    if not resto:
        return None, posicao
    return achado.group(2), resto.end() if resto.group(1) == "," else achado.end()


def evento(texto, posicao, fim_do_prefixo, arquivo, origem, constantes):
    nome, depois = argumento(texto, fim_do_prefixo)
    item = {"arquivo": arquivo, "linha": linha_de(texto, posicao), "origem": origem, "nome": nome}
    if nome is None:
        achado = re.compile(r"(%s)\.(%s)\s*([,)])" % (IDENT, IDENT)).match(texto, fim_do_prefixo)
        if achado and achado.group(2) in constantes.get(achado.group(1), {}):
            item["nome"] = nome = constantes[achado.group(1)][achado.group(2)]
            item["constante"] = achado.group(1) + "." + achado.group(2)
            depois = achado.end() if achado.group(3) == "," else achado.end() - 1
    if nome is None:
        item["trecho"] = texto[posicao:texto.find("\n", posicao) if "\n" in texto[posicao:] else len(texto)].strip()[:120]
        return item
    espaco = re.compile(r"\s*").match(texto, depois).end()
    chaves, dinamico = objeto_em(texto, espaco)
    item["params"] = chaves or []
    # dinâmico: há espalhamento (...x) ou os parâmetros vêm numa variável, e o script não vê as chaves
    item["params_dinamicos"] = dinamico or (chaves is None and bool(re.match(r"[\w$\[]", texto[espaco:espaco + 1])))
    return item


def fachadas_do_catalogo(catalogo):
    """Fachadas declaradas em `facade` (um objeto ou uma lista), só as bem formadas."""
    bruto = (catalogo or {}).get("facade") or []
    return [f for f in (bruto if isinstance(bruto, list) else [bruto])
            if isinstance(f, dict) and isinstance(f.get("file"), str) and f.get("entries")
            and isinstance(f["entries"], list)]


def inventariar(raiz, declaradas=None):
    """`declaradas`: saída de `fachadas_do_catalogo`; sem nenhuma que exista no projeto, a fachada é deduzida."""
    textos = {}
    for caminho in arquivos(raiz):
        texto = ler(caminho)
        if texto is not None:
            textos[os.path.relpath(caminho, raiz).replace(os.sep, "/")] = texto

    marcados = {a: t for a, t in textos.items() if any(marca in t for marca in MARCAS)}
    destinos, nao_tratados = {}, {}
    for nome, padroes in DESTINOS.items():
        onde = sorted(a for a, t in marcados.items() if any(re.search(p, t) for p in padroes))
        if onde:
            ids = sorted({(m.group(1) if m.groups() else m.group(0))
                          for t in marcados.values() for m in re.finditer(IDS[nome], t)})
            destinos[nome] = {"arquivos": onde, "ids": ids}
    for nome, padroes in NAO_TRATADOS.items():
        onde = sorted(a for a, t in marcados.items() if any(re.search(p, t) for p in padroes))
        if onde:
            nao_tratados[nome] = onde

    # fachada: arquivo que repassa um nome variável a dois destinos ou mais
    fachadas = {}
    for declarada in declaradas or []:
        if declarada["file"] in textos:
            alvos = sorted(d for d, padroes in DESTINOS.items()
                           if any(re.search(p, textos[declarada["file"]]) for p in padroes))
            fachadas[declarada["file"]] = {"destinos": alvos, "entradas": sorted(declarada["entries"])}
    for arquivo, texto in ({} if fachadas else marcados).items():
        variaveis, alvos = set(), set()
        for destino, prefixo in CHAMADAS.items():
            for achado in re.finditer(prefixo + r"(%s)\s*[,)]" % IDENT, texto):
                variaveis.add(achado.group(1))
                alvos.add(destino)
        if len(alvos) < 2:
            continue
        entradas = {a.group(1) for a in re.finditer(DEFINICAO, texto, re.M)
                    if a.group(2) in variaveis and a.group(1) not in NAO_E_FUNCAO}
        fachadas[arquivo] = {"destinos": sorted(alvos), "entradas": sorted(entradas)}

    # função de outro arquivo que só repassa o nome para a fachada também é entrada
    entradas = {e for f in fachadas.values() for e in f["entradas"]}
    repasses = {}
    for _ in range(3):
        novas = {}
        for arquivo, texto in textos.items():
            if arquivo in fachadas or not any(entrada in texto for entrada in entradas):
                continue  # quem não cita nenhuma entrada não repassa nada
            chamada = r"(?<![\w$])(?:%s)\s*\(\s*(%s)\s*[,)|]" % ("|".join(map(re.escape, sorted(entradas))), IDENT)
            repassados = {achado.group(1) for achado in re.finditer(chamada, texto)}
            for achado in re.finditer(DEFINICAO, texto, re.M) if repassados else ():
                nome, parametro = achado.group(1), achado.group(2)
                if nome not in NAO_E_FUNCAO and nome not in entradas and parametro in repassados:
                    novas.setdefault(nome, set()).add(arquivo)
        if not novas:
            break
        for nome, onde in novas.items():
            repasses.setdefault(nome, set()).update(onde)
        entradas |= set(novas)

    constantes = {}
    for texto in textos.values():
        for achado in re.finditer(CONSTANTES, texto):
            fim = texto.find("}", achado.end())
            pares = dict(re.findall(r"(%s)\s*:\s*['\"]([^'\"\n]+)['\"]" % IDENT, texto[achado.end():fim]))
            if pares:
                constantes.setdefault(achado.group(1), {}).update(pares)

    eventos, pessoais, atributos = [], [], set()
    entradas = sorted(entradas)
    for arquivo, texto in textos.items():
        for destino, prefixo in CHAMADAS.items() if arquivo in marcados else ():
            for achado in re.finditer(prefixo, texto):
                if arquivo in fachadas and not re.compile(STR).match(texto, achado.end()):
                    continue  # é o repasse da própria fachada
                item = evento(texto, achado.start(), achado.end(), arquivo, destino, constantes)
                if arquivo in fachadas and (destino, item["nome"]) == ENVIO_DO_PONTO_UNICO:
                    continue
                eventos.append(item)
        for achado in re.finditer(CONVERSAO_LINKEDIN, texto) if arquivo in marcados else ():
            numero = achado.group(1) or "sem conversion_id"
            if arquivo in fachadas and not numero.isdigit():
                continue  # é o repasse da própria fachada
            eventos.append({"arquivo": arquivo, "linha": linha_de(texto, achado.start()), "origem": "linkedin",
                            "nome": numero, "params": [], "params_dinamicos": False})
        for chave, padrao in IDENTIFICACAO.items() if arquivo in marcados else ():
            for achado in re.finditer(padrao, texto):
                pessoais.append({"arquivo": arquivo, "linha": linha_de(texto, achado.start()), "chave": chave})
        for achado in re.finditer(ATRIBUTO_UMAMI, texto):
            eventos.append({"arquivo": arquivo, "linha": linha_de(texto, achado.start()), "origem": "atributo",
                            "nome": achado.group(2), "params": [], "params_dinamicos": False})
        for entrada in entradas:
            if entrada not in texto:
                continue
            padrao = r"(?<![\w$])(?:%s\s*\??\.\s*)*%s%s" % (IDENT, re.escape(entrada), ABRE)
            for achado in re.finditer(padrao, texto):
                antes = texto[max(0, achado.start() - 12):achado.start()]
                if re.search(r"(function|async)\s+$", antes) or re.match(r"(?:window\??\.)?(?:umami|ttq)\??\.", achado.group(0)):
                    continue
                depois = re.compile(r"(%s)\s*[,)=|]" % IDENT).match(texto, achado.end())
                if depois and (arquivo in fachadas or arquivo in repasses.get(entrada, ())
                               or any(arquivo in onde for onde in repasses.values())):
                    continue  # definição ou repasse interno
                if re.compile(r"[{)]").match(texto, achado.end()):
                    continue  # sem nome no primeiro argumento
                conjunto = re.compile(r"%s\.dataset\.(%s)\s*[,)]" % (IDENT, IDENT)).match(texto, achado.end())
                if conjunto:
                    atributos.add("data-" + re.sub(r"([A-Z])", lambda m: "-" + m.group(1).lower(), conjunto.group(1)))
                    continue
                eventos.append(evento(texto, achado.start(), achado.end(), arquivo, "fachada", constantes))
        if arquivo in fachadas:
            for achado in re.finditer(r"(?:^|[{,])\s*['\"]?(%s)['\"]?\s*:" % IDENT, texto, re.M):
                if pessoal(achado.group(1)):
                    pessoais.append({"arquivo": arquivo, "linha": linha_de(texto, achado.start(1)),
                                     "chave": achado.group(1)})
    for atributo in sorted(atributos):
        for arquivo, texto in textos.items():
            for achado in re.finditer(re.escape(atributo) + r"\s*=\s*" + STR, texto) if atributo in texto else ():
                eventos.append({"arquivo": arquivo, "linha": linha_de(texto, achado.start()), "origem": "atributo",
                                "nome": achado.group(2), "params": [], "params_dinamicos": False})
    for item in eventos:
        for chave in item.get("params", []):
            if pessoal(chave):
                pessoais.append({"arquivo": item["arquivo"], "linha": item["linha"], "chave": chave})

    ordem = lambda i: (i["arquivo"], i["linha"], i.get("origem", ""), i.get("chave", ""))
    for arquivo, onde in sorted((a, n) for n, arqs in repasses.items() for a in arqs):
        fachadas.setdefault(arquivo, {"destinos": [], "entradas": [], "repassa": True})["entradas"].append(onde)
    return {"destinos": destinos, "nao_tratados": nao_tratados, "fachadas": fachadas,
            "eventos": sorted(eventos, key=ordem),
            "pessoais": [json.loads(p) for p in sorted({json.dumps(p, sort_keys=True) for p in pessoais})]}


def ler_catalogo(raiz, caminho=None):
    """Devolve (catálogo ou None, caminho relativo à raiz). JSON inválido levanta ValueError."""
    relativo = caminho or "tracking/events.json"
    completo = os.path.join(raiz, relativo)
    if not os.path.isfile(completo):
        return None, relativo
    with open(completo, encoding="utf-8") as arquivo:
        return json.load(arquivo), relativo


def argumentos(argv):
    """<raiz> [--catalogo caminho] -> (raiz, caminho do catálogo ou None), ou None se inválido."""
    resto = argv[1:]
    caminho = None
    if "--catalogo" in resto:
        posicao = resto.index("--catalogo")
        if posicao + 1 >= len(resto):
            return None
        caminho = resto[posicao + 1]
        del resto[posicao:posicao + 2]
    if len(resto) != 1 or not os.path.isdir(resto[0]):
        return None
    return resto[0], caminho


def main():
    lidos = argumentos(sys.argv)
    if lidos is None:
        print("uso: inventario.py <raiz do projeto> [--catalogo caminho/events.json]", file=sys.stderr)
        return 2
    try:
        catalogo, _ = ler_catalogo(*lidos)
    except ValueError as erro:
        print("catálogo inválido: %s" % erro, file=sys.stderr)
        return 2
    resultado = inventariar(lidos[0], fachadas_do_catalogo(catalogo))
    print(json.dumps(resultado, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
