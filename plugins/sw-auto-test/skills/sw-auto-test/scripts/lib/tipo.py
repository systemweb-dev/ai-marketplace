"""De que tipo é cada arquivo de teste: config do runner, pasta, marcador, conteúdo ou o padrão (unit)."""
import re
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath

from lib import sinais

PASTAS = (
    ("e2e", ("e2e", "end-to-end", "acceptance", "cypress", "playwright")),
    ("integracao", ("integration", "integracao", "feature", "functional", "http", "api")),
    ("unit", ("unit", "unitario", "unitarios")),
)
# nomes comuns também fora de teste (apps/api, internal/http): só valem dentro de uma pasta de testes
_SO_DENTRO_DE_TESTES = {"feature", "functional", "http", "api"}
RAIZES_DE_TESTE = {"tests", "test", "__tests__", "spec", "specs"}
_GENERICOS = {"unit", "unitario", "unitarios", "integration", "integracao", "e2e", "end-to-end"}

_MARCADOR = re.compile(
    r"(?:->group\(\s*['\"]|@group\s+|#\[Group\(\s*['\"]|pytest\.mark\.|//\s*go:build\s+[^\n]*?|"
    r"//\s*\+build\s+[^\n]*?|@Tag\(\s*\"|Trait\(\s*\"Category\",\s*\"|\[(?:Test)?Category\(\s*\"|"
    r"@Category\(\s*)(?<!!)(integration|integracao|e2e|end-to-end)(?:tests?)?\b", re.I)
# o pacote mora entre aspas no import do JS: vale a linha cujo `import`/`using`/`require` é código
_IMPORTA = re.compile(r"^[ \t]*(?P<k>import|from|use|using|require|const|let|var)\b(?P<resto>[^\n]*)", re.M)
_IMPORTA_GO = re.compile(r"(?P<k>\bimport)\s*\((?P<resto>[^)]*)\)")
_PACOTE = re.compile(r"(?<![\w/-])@?(playwright|cypress|selenium|puppeteer|webdriver|chromedp|supertest|"
                     r"testcontainers|testclient)(?!/(?:react|vue|angular|svelte)\b)(?!\w)", re.I)
_PACOTE_GO = re.compile(r"(playwright|selenium|chromedp|testcontainers)(?!\w)", re.I)
_E2E = {"playwright", "cypress", "selenium", "puppeteer", "webdriver", "chromedp"}
_CONTEUDO = (
    ("e2e", re.compile(r"\bcy\.visit\(|\bpage\.goto(?:async)?\(|\$this->browse\(", re.I)),
    ("integracao", re.compile(r"RefreshDatabase|DatabaseTransactions|TestClient\(|WebApplicationFactory|"
                              r"MockMvc|@SpringBootTest|httptest\.NewServer|django_db|"
                              r"\bDB::(?!shouldReceive|partialMock|spy|fake|swap)|"
                              r"\$this->(?:get|post|put|patch|delete)Json\(")),
)


def _no_codigo(regra, texto: str, mascara: str):
    """Achados cujo início é código na máscara: exemplo dentro de string de fixture não conta."""
    for achado in regra.finditer(texto):
        inicio = achado.start("k") if "k" in regra.groupindex else achado.start()
        if mascara[inicio] != " ":
            yield achado


def pelo_nome(nome: str):
    nome = nome.lower()
    return next((suite for suite, marcas in PASTAS if nome in marcas), None)


def _pasta_do_tipo(partes) -> tuple:
    """(suite, índice da parte) da pasta de tipo mais próxima do arquivo, ou (None, None)."""
    for indice in range(len(partes) - 1, -1, -1):
        nome = partes[indice].lower()
        suite = pelo_nome(nome)
        if suite and (nome not in _SO_DENTRO_DE_TESTES
                      or any(p.lower() in RAIZES_DE_TESTE for p in partes[:indice])):
            return suite, indice
    return None, None


def config_do_runner(raiz) -> dict:
    """{pasta relativa: suite} do phpunit.xml; pasta excluída vale None. Config ilegível vale como ausente."""
    for nome in ("phpunit.xml", "phpunit.xml.dist"):
        arquivo = Path(raiz) / nome
        if not arquivo.is_file():
            continue
        try:
            arvore = ET.parse(arquivo)
        except (ET.ParseError, OSError):
            return {}
        saida, excluidas = {}, set()
        for suite in arvore.iter("testsuite"):
            tipo = pelo_nome(suite.get("name", ""))
            for pasta in suite.iter("directory"):
                if tipo and pasta.text:
                    saida[str(PurePosixPath(pasta.text.strip()))] = tipo
            excluidas.update(str(PurePosixPath(e.text.strip())) for e in suite.iter("exclude") if e.text)
        for pasta in excluidas:
            saida.setdefault(pasta, None)
        return saida
    return {}


def classificar(relativo, texto: str, config: dict) -> tuple:
    """(suite, origem, motivo) do arquivo; a primeira fonte que responder decide."""
    caminho = PurePosixPath(relativo)
    declaradas = sorted((p for p in config if caminho.is_relative_to(p)), key=lambda p: -len(PurePosixPath(p).parts))
    if declaradas and config[declaradas[0]]:
        return config[declaradas[0]], "config", f"phpunit.xml: {declaradas[0]}"
    suite, indice = _pasta_do_tipo(caminho.parts[:-1])
    if suite:
        return suite, "pasta", caminho.parts[indice].lower()
    marcador = next(_no_codigo(_MARCADOR, texto, sinais._mascarar(texto, comentarios=False)), None)
    if marcador:
        suite = "e2e" if marcador.group(1).lower() in ("e2e", "end-to-end") else "integracao"
        return suite, "marcador", marcador.group(0).strip()
    mascara = sinais._mascarar(texto)
    for regra, pacote_re in ((_IMPORTA, _PACOTE), (_IMPORTA_GO, _PACOTE_GO)):
        for linha in _no_codigo(regra, texto, mascara):
            pacote = pacote_re.search(linha.group("resto"))
            if pacote:
                nome = pacote.group(1).lower()
                return ("e2e" if nome in _E2E else "integracao"), "conteudo", nome
    for suite, regra in _CONTEUDO:
        achado = next(_no_codigo(regra, texto, mascara), None)
        if achado:
            return suite, "conteudo", achado.group(0)
    return "unit", "padrao", "sem dependência externa aparente"


_PADRAO = {"unit": "unit", "integracao": "integration", "e2e": "e2e"}


def _destino(pasta: PurePosixPath, suite: str, existentes: list) -> str:
    """Pasta do tipo que o projeto já usa no mesmo pacote (a mais próxima; no empate, a de nome genérico)."""
    validas = [(pai, nome) for s, pai, nome in existentes if s == suite and pasta.is_relative_to(pai)]
    if not validas:
        return str(pasta / _PADRAO[suite])
    pai, nome = max(validas, key=lambda v: (len(v[0].parts), v[1].lower() in _GENERICOS, -len(v[1])))
    return str(pai / nome)


def organizacao(lista: list) -> list:
    """Pastas de teste que misturam tipos sem que a pasta os separe: para onde cada arquivo deduzido iria.

    Go fica de fora (mudar de pasta muda o pacote; lá o idioma é a build tag), e teste ao lado do código
    também (mover quebra o padrão e os imports relativos).
    """
    existentes = set()
    for item in lista:
        if item["origem"] in ("pasta", "config"):
            partes = PurePosixPath(item["caminho"]).parts[:-1]
            suite, indice = _pasta_do_tipo(partes)
            if suite == item["suite"]:
                existentes.add((suite, PurePosixPath(*partes[:indice]), partes[indice]))
    por_pasta = {}
    for item in lista:
        por_pasta.setdefault(PurePosixPath(item["caminho"]).parent, []).append(item)
    saida = []
    for pasta, itens in sorted(por_pasta.items()):
        if len({i["suite"] for i in itens}) < 2 or not any(p.lower() in RAIZES_DE_TESTE for p in pasta.parts):
            continue
        for item in itens:
            if item["origem"] in ("pasta", "config") or item["caminho"].endswith(".go"):
                continue
            saida.append({"caminho": item["caminho"], "suite": item["suite"],
                          "destino": _destino(pasta, item["suite"], sorted(existentes)), "motivo": item["motivo"]})
    return saida
