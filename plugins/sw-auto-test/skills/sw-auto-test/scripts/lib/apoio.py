"""Bibliotecas de apoio: o que resolve cada achado, por linguagem, sem instalar nada.

Só recomenda quando um sinal pede, e escolhe pela evidência (o que o teste chama de fato). O que já vem
na stack ou no projeto sai sem pacote; o pacote que o projeto já declara sai como "já instalada".
Manifesto e lockfile são procurados do escopo até a raiz do repositório: em monorepo eles moram na raiz.
"""
import json
import re
from pathlib import Path

NECESSIDADES = {
    "relogio_real": "congelar o relógio",
    "espera_fixa": "trocar a espera fixa por tempo falso",
    "aleatorio_sem_semente": "aleatório com semente",
    "rede_em_unit": "simular a rede",
}
NECESSIDADE_E2E = {"espera_fixa": "esperar pela condição, não pelo relógio",
                   "relogio_real": "congelar o relógio do navegador"}
LINGUAGEM = {".py": "py", ".js": "js", ".jsx": "js", ".mjs": "js", ".ts": "js", ".tsx": "js", ".php": "php",
             ".go": "go", ".java": "java", ".cs": "cs"}


def _opcao(linguagem: str, regra: str, evidencia: str, e2e: bool):
    """(biblioteca, pacote ou None, uso) para o sinal, ou None quando a saída é refatorar, não instalar."""
    ev = evidencia.lower()
    if regra == "rede_em_unit":
        return {
            "py": (("respx", "respx", "@respx.mock + respx.get(url).respond(...)") if "httpx" in ev else
                   ("responses", "responses", "@responses.activate + responses.add(...)") if "requests." in ev else
                   ("unittest.mock", None, 'patch("urllib.request.urlopen")')),
            "js": ("msw", "msw", "setupServer(http.get(url, () => HttpResponse.json(...)))"),
            # curl_exec e file_get_contents não passam por cliente nenhum: isole atrás de uma interface
            "php": ("Mockery", "mockery/mockery", "ponha a chamada atrás de uma interface e mocke-a"),
            "go": ("net/http/httptest", None, "srv := httptest.NewServer(handler)"),
            "java": ("WireMock", "org.wiremock:wiremock", "stubFor(get(url).willReturn(okJson(...)))"),
            "cs": ("WireMock.Net", "WireMock.Net", "WireMockServer.Start() + Given(...).RespondWith(...)"),
        }.get(linguagem)
    if regra == "relogio_real":
        if linguagem == "js" and e2e:
            return ("relógio do framework e2e", None, "await page.clock.install({ time: data }) (Cypress: cy.clock(data))")
        return {
            "py": ("freezegun", "freezegun", '@freeze_time("2026-01-01")'),
            "js": ("fake timers do runner", None, "vi.useFakeTimers(); vi.setSystemTime(data) (Jest: jest.*)"),
            "php": (("Carbon", None, "Carbon::setTestNow('2026-01-01')") if "carbon::" in ev else
                    ("symfony/clock", "symfony/clock", "MockClock injetado no lugar do relógio")),
            "go": ("relógio injetado", None, "receba um func() time.Time e passe um valor fixo no teste"),
            "java": ("java.time.Clock", None, "Clock.fixed(Instant.parse(...), ZoneOffset.UTC)"),
            "cs": ("FakeTimeProvider", "Microsoft.Extensions.TimeProvider.Testing", "new FakeTimeProvider(data)"),
        }.get(linguagem)
    if regra == "espera_fixa":
        if linguagem == "js":
            return (("espera do próprio framework", None,
                     "await expect(locator).toBeVisible() / page.waitForResponse(url) "
                     "(Cypress: cy.intercept + cy.wait('@alias'))") if e2e else
                    ("fake timers do runner", None, "vi.useFakeTimers(); vi.advanceTimersByTime(ms) (Jest: jest.*)"))
        if linguagem == "java":
            return ("Awaitility", "org.awaitility:awaitility", "await().atMost(5, SECONDS).until(() -> pronto())")
        return None
    if regra == "aleatorio_sem_semente":
        if "faker" in ev:
            return {"py": ("Faker", None, "Faker.seed(0)"), "js": ("@faker-js/faker", None, "faker.seed(123)"),
                    "php": ("Faker", None, "$faker->seed(1234)")}.get(linguagem)
        return {
            "py": ("random", None, "random.seed(0) no início do teste, ou random.Random(0) injetado"),
            "js": ("spy do runner", None, "vi.spyOn(Math, 'random').mockReturnValue(0.42) (Jest: jest.spyOn)"),
            "php": ("mt_srand", None, "mt_srand(1) antes de rand()/mt_rand()"),
            "go": ("math/rand com fonte fixa", None, "rand.New(rand.NewSource(1))"),
            "java": ("java.util.Random", None, "new Random(42) injetado"),
            "cs": ("System.Random", None, "new Random(42) injetado"),
        }.get(linguagem)
    return None


def _pastas(escopo: Path, topo: Path) -> list:
    """Do escopo até a raiz do repositório, nessa ordem."""
    saida = [escopo]
    while saida[-1] != topo and saida[-1].is_relative_to(topo) and saida[-1].parent != saida[-1]:
        saida.append(saida[-1].parent)
    return saida


def _ler(arquivo: Path) -> str:
    try:
        return arquivo.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def _json(arquivo: Path) -> dict:
    try:
        dados = json.loads(_ler(arquivo) or "{}")
    except ValueError:
        return {}
    return dados if isinstance(dados, dict) else {}


def declarados(linguagem: str, pastas: list) -> set:
    """Pacotes que os manifestos e lockfiles DESSA linguagem declaram, em minúsculas."""
    nomes = set()
    for pasta in pastas:
        if linguagem == "js":
            dados = _json(pasta / "package.json")
            for chave in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
                nomes.update(k.lower() for k in (dados.get(chave) or {}))
        elif linguagem == "php":
            dados = _json(pasta / "composer.json")
            for chave in ("require", "require-dev"):
                nomes.update(k.lower() for k in (dados.get(chave) or {}))
            trava = _json(pasta / "composer.lock")
            for chave in ("packages", "packages-dev"):
                nomes.update(p.get("name", "").lower() for p in trava.get(chave) or [] if isinstance(p, dict))
        elif linguagem == "py":
            texto = "\n".join(_ler(pasta / n) for n in ("pyproject.toml", "Pipfile", "uv.lock", "poetry.lock"))
            # string de dependência ("freezegun>=1"), chave de tabela (freezegun = "^1") ou name = "x" do lockfile
            nomes.update(m.lower() for m in re.findall(r"[\"']([A-Za-z0-9][\w.-]*)\s*(?:[<>=~!\[;@ ][^\"']*)?[\"']", texto))
            nomes.update(m.lower() for m in re.findall(r"(?m)^\s*([A-Za-z0-9][\w.-]*)\s*=", texto))
            for requisitos in sorted(pasta.glob("requirements*.txt")):
                nomes.update(m.lower() for m in re.findall(r"(?m)^\s*([A-Za-z0-9][\w.-]*)", _ler(requisitos)))
        elif linguagem == "java":
            texto = _ler(pasta / "pom.xml")
            nomes.update(f"{g}:{a}".lower() for g, a in re.findall(
                r"<groupId>\s*([\w.-]+)\s*</groupId>\s*<artifactId>\s*([\w.-]+)\s*</artifactId>", texto))
            for gradle in ("build.gradle", "build.gradle.kts"):
                nomes.update(m.lower() for m in re.findall(r"[\"']([\w.-]+:[\w.-]+)(?::[^\"']*)?[\"']",
                                                           _ler(pasta / gradle)))
        elif linguagem == "go":
            nomes.update(m.lower() for m in re.findall(r"(?m)^\s*(?:require\s+)?([\w.-]+\.[\w.-]+/[\w./-]+)\s+v",
                                                       _ler(pasta / "go.mod")))
    if linguagem == "cs":
        for projeto in pastas[0].rglob("*.csproj"):
            if not {"bin", "obj"} & set(projeto.parts):
                nomes.update(m.lower() for m in re.findall(r'PackageReference\s+Include="([^"]+)"', _ler(projeto)))
    nomes.discard("")
    return {n.replace("_", "-") for n in nomes}


def instalar(linguagem: str, pacote: str, pastas: list, csproj: str = None):
    """(comando, declarar): comando pela ferramenta do lockfile; Java só se declara no build."""
    def tem(*nomes):
        return next((n for p in pastas for n in nomes if (p / n).exists()), None)
    if linguagem == "py":
        trava = tem("uv.lock", "poetry.lock")
        return {"uv.lock": f"uv add --dev {pacote}", "poetry.lock": f"poetry add --group dev {pacote}"}.get(
            trava, f"pip install {pacote}"), None
    if linguagem == "js":
        trava = tem("pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb", "package-lock.json")
        ferramenta = {"pnpm-lock.yaml": "pnpm add -D", "yarn.lock": "yarn add -D", "bun.lock": "bun add -d",
                      "bun.lockb": "bun add -d"}.get(trava, "npm install -D")
        return f"{ferramenta} {pacote}", None
    if linguagem == "php":
        return f"composer require --dev {pacote}", None
    if linguagem == "cs":
        return f"dotnet add {csproj + ' ' if csproj else ''}package {pacote}", None
    if linguagem == "java":
        grupo, artefato = pacote.split(":")
        return None, (f'testImplementation("{pacote}") ou <dependency><groupId>{grupo}</groupId>'
                      f"<artifactId>{artefato}</artifactId><scope>test</scope></dependency>")
    return None, None


def _csproj(escopo: Path, caminho: str):
    """O .csproj mais próximo do arquivo de teste, relativo ao escopo: `dotnet add` precisa saber qual."""
    pasta = (escopo / caminho).parent
    while pasta.is_relative_to(escopo):
        achados = sorted(pasta.glob("*.csproj"))
        if achados:
            return achados[0].relative_to(escopo).as_posix()
        if pasta == escopo:
            return None
        pasta = pasta.parent
    return None


def sugerir(escopo, sinais: list, suites: dict = None, topo=None) -> list:
    """Uma sugestão por (linguagem, necessidade, biblioteca) que algum sinal pediu, na ordem do primeiro sinal.

    `suites` ({caminho: suite}) separa o e2e; `topo` é a raiz do repositório (padrão: o próprio escopo).
    """
    escopo = Path(escopo)
    pastas = _pastas(escopo, Path(topo) if topo else escopo)
    grupos = {}
    for sinal in sinais:
        linguagem = LINGUAGEM.get(Path(sinal["caminho"]).suffix)
        if sinal["regra"] not in NECESSIDADES or linguagem is None:
            continue
        e2e = (suites or {}).get(sinal["caminho"]) == "e2e"
        opcao = _opcao(linguagem, sinal["regra"], sinal.get("evidencia", ""), e2e)
        if opcao is None:
            continue
        necessidade = (NECESSIDADE_E2E.get(sinal["regra"]) if e2e and linguagem == "js" else None) \
            or NECESSIDADES[sinal["regra"]]
        grupo = grupos.setdefault((linguagem, necessidade, opcao), {"sinais": 0, "exemplo": sinal})
        grupo["sinais"] += 1
    saida = []
    for (linguagem, necessidade, (biblioteca, pacote, uso)), grupo in grupos.items():
        ja_instalada = bool(pacote) and pacote.lower().replace("_", "-") in declarados(linguagem, pastas)
        comando, declarar = (instalar(linguagem, pacote, pastas, _csproj(escopo, grupo["exemplo"]["caminho"]))
                             if pacote and not ja_instalada else (None, None))
        saida.append({"necessidade": necessidade, "regra": grupo["exemplo"]["regra"], "linguagem": linguagem,
                      "biblioteca": biblioteca, "pacote": pacote, "uso": uso, "ja_instalada": ja_instalada,
                      "instalar": comando, "declarar": declarar, "sinais": grupo["sinais"],
                      "exemplo": f"{grupo['exemplo']['caminho']}:{grupo['exemplo']['linha']}"})
    return saida
