# Plano de implementação — bibliotecas de apoio no diagnóstico

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [x]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** cada achado de relógio, espera, aleatório ou rede vem com a biblioteca que resolve, sem instalar nada.

**Arquitetura:** `lib/apoio.py` (catálogo e sugestão) → `diagnose.apurar` grava `apoio` → `escopos.juntar` concatena →
`report.montar` mostra a seção; SKILL.md oferece instalar no passo 6.

**Stack:** Python 3 stdlib, pytest. Trabalho em `~/.claude/skills/sw-auto-test` (abaixo, `AT`).

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Nenhum comando de instalação é executado pelos scripts | Task 3, `grep -n "subprocess\|os.system" scripts/lib/apoio.py` vazio |

Suposição de risco (manifesto basta para "já instalada"): Task 1 testa, Task 3 confere num backend PHP real.

---

### Task 1: `lib/apoio.py`

**Arquivos:**
- Criar: `AT/scripts/lib/apoio.py`
- Teste: `AT/tests/test_apoio.py`

**Depende de:** nada

**Contrato que esta task publica:** `sugerir(escopo, sinais: list) -> list[dict]`, `instalar(linguagem, pacote, escopo) -> str`

- [x] **Step 1: escrever os testes que falham**

```python
# tests/test_apoio.py
from lib import apoio


def _sinal(regra, caminho, linha=3, evidencia="x"):
    return {"regra": regra, "caminho": caminho, "linha": linha, "evidencia": evidencia, "teste": "t"}


def test_sem_sinal_que_peca_nao_ha_sugestao(tmp_path):
    # Act / Assert
    assert apoio.sugerir(tmp_path, [_sinal("nome_duplicado", "tests/test_a.py")]) == []


def test_sinais_do_mesmo_tipo_viram_uma_sugestao_com_a_contagem(tmp_path):
    # Arrange
    sinais = [_sinal("relogio_real", "tests/test_a.py", 4), _sinal("relogio_real", "tests/test_b.py", 9)]
    # Act
    sugestoes = apoio.sugerir(tmp_path, sinais)
    # Assert
    assert sugestoes == [{"necessidade": "congelar o relógio", "regra": "relogio_real", "linguagem": "py",
                          "biblioteca": "freezegun", "pacote": "freezegun", "uso": '@freeze_time("2026-01-01")',
                          "ja_instalada": False, "instalar": "pip install freezegun", "sinais": 2,
                          "exemplo": "tests/test_a.py:4"}]


def test_o_que_vem_na_stack_nao_tem_comando_de_instalacao(tmp_path):
    # Act
    sugestao, = apoio.sugerir(tmp_path, [_sinal("espera_fixa", "tests/a.test.ts")])
    # Assert
    assert (sugestao["biblioteca"], sugestao["pacote"], sugestao["instalar"]) == ("fake timers do runner", None, None)


def test_pacote_ja_declarado_no_manifesto_nao_e_instalado_de_novo(tmp_path):
    # Arrange
    (tmp_path / "composer.json").write_text('{"require-dev": {"fakerphp/faker": "^1.23"}}', encoding="utf-8")
    # Act
    sugestao, = apoio.sugerir(tmp_path, [_sinal("aleatorio_sem_semente", "tests/Unit/ATest.php")])
    # Assert
    assert (sugestao["ja_instalada"], sugestao["instalar"]) == (True, None)


def test_variantes_seguem_o_que_o_projeto_usa(tmp_path):
    # Arrange
    (tmp_path / "composer.json").write_text('{"require": {"nesbot/carbon": "^3"}}', encoding="utf-8")
    sinais = [_sinal("rede_em_unit", "tests/test_api.py", evidencia="httpx.get("),
              _sinal("relogio_real", "tests/Unit/ATest.php", evidencia="Carbon::now(")]
    # Act
    bibliotecas = [s["biblioteca"] for s in apoio.sugerir(tmp_path, sinais)]
    # Assert
    assert bibliotecas == ["respx", "Carbon"]


def test_comando_de_instalacao_segue_o_lockfile(tmp_path):
    # Arrange
    (tmp_path / "pnpm-lock.yaml").write_text("", encoding="utf-8")
    (tmp_path / "uv.lock").write_text("", encoding="utf-8")
    # Act
    comandos = [apoio.instalar("js", "msw", tmp_path), apoio.instalar("py", "freezegun", tmp_path),
                apoio.instalar("php", "fakerphp/faker", tmp_path), apoio.instalar("cs", "Bogus", tmp_path)]
    # Assert
    assert comandos == ["pnpm add -D msw", "uv add --dev freezegun", "composer require --dev fakerphp/faker",
                        "dotnet add package Bogus"]
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_apoio.py`
Esperado: FALHA na coleta com `ImportError: cannot import name 'apoio'`.

- [x] **Step 3: escrever o mínimo que faz passar**

```python
"""Bibliotecas de apoio: o que resolve cada achado, por linguagem, sem instalar nada.

Só recomenda quando um sinal pede. O que já vem na stack aparece sem comando de instalação; o que o
projeto já declara no manifesto aparece como "já instalada".
"""
from pathlib import Path

NECESSIDADES = {
    "relogio_real": "congelar o relógio",
    "espera_fixa": "trocar a espera fixa por tempo falso",
    "aleatorio_sem_semente": "dados falsos com semente",
    "rede_em_unit": "simular a rede",
}
# (linguagem, sinal) -> (biblioteca, pacote ou None se já vem na stack, como usar)
CATALOGO = {
    ("py", "relogio_real"): ("freezegun", "freezegun", '@freeze_time("2026-01-01")'),
    ("py", "aleatorio_sem_semente"): ("Faker", "Faker", "Faker.seed(0); random.seed(0)"),
    ("py", "rede_em_unit"): ("responses", "responses", "@responses.activate + responses.add(...)"),
    ("py", "rede_em_unit", "httpx"): ("respx", "respx", "@respx.mock + respx.get(url).respond(...)"),
    ("js", "relogio_real"): ("fake timers do runner", None, "vi.useFakeTimers(); vi.setSystemTime(data) (Jest: jest.*)"),
    ("js", "espera_fixa"): ("fake timers do runner", None, "vi.useFakeTimers(); vi.advanceTimersByTime(ms) (Jest: jest.*)"),
    ("js", "aleatorio_sem_semente"): ("@faker-js/faker", "@faker-js/faker", "faker.seed(123)"),
    ("js", "rede_em_unit"): ("msw", "msw", "setupServer(http.get(url, () => HttpResponse.json(...)))"),
    ("php", "relogio_real"): ("symfony/clock", "symfony/clock", "MockClock injetado no lugar do relógio"),
    ("php", "relogio_real", "carbon"): ("Carbon", None, "Carbon::setTestNow('2026-01-01')"),
    ("php", "aleatorio_sem_semente"): ("fakerphp/faker", "fakerphp/faker", "$faker->seed(1234)"),
    ("php", "rede_em_unit"): ("Guzzle MockHandler", None, "new Client(['handler' => HandlerStack::create(new MockHandler([...]))])"),
    ("go", "relogio_real"): ("relógio injetado", None, "receba um func() time.Time e passe um valor fixo no teste"),
    ("go", "aleatorio_sem_semente"): ("math/rand com fonte fixa", None, "rand.New(rand.NewSource(1))"),
    ("go", "rede_em_unit"): ("net/http/httptest", None, "srv := httptest.NewServer(handler)"),
    ("java", "relogio_real"): ("java.time.Clock", None, "Clock.fixed(Instant.parse(...), ZoneOffset.UTC)"),
    ("java", "aleatorio_sem_semente"): ("Datafaker", "net.datafaker:datafaker", "new Faker(new Random(42))"),
    ("java", "rede_em_unit"): ("WireMock", "org.wiremock:wiremock", "stubFor(get(url).willReturn(okJson(...)))"),
    ("cs", "relogio_real"): ("FakeTimeProvider", "Microsoft.Extensions.TimeProvider.Testing", "new FakeTimeProvider(data)"),
    ("cs", "aleatorio_sem_semente"): ("Bogus", "Bogus", "Randomizer.Seed = new Random(42)"),
    ("cs", "rede_em_unit"): ("WireMock.Net", "WireMock.Net", "WireMockServer.Start() + Given(...).RespondWith(...)"),
}
LINGUAGEM = {".py": "py", ".js": "js", ".jsx": "js", ".mjs": "js", ".ts": "js", ".tsx": "js", ".php": "php",
             ".go": "go", ".java": "java", ".cs": "cs"}
MANIFESTOS = ("composer.json", "package.json", "pyproject.toml", "requirements.txt", "requirements-dev.txt",
              "Pipfile", "go.mod", "pom.xml", "build.gradle", "build.gradle.kts")


def _manifestos(escopo: Path) -> str:
    """Texto de todos os manifestos do escopo, em minúsculas: basta para saber se um pacote já é declarado."""
    arquivos = [escopo / nome for nome in MANIFESTOS] + sorted(escopo.glob("*.csproj"))
    return "\n".join(a.read_text(encoding="utf-8", errors="replace") for a in arquivos if a.is_file()).lower()


def instalar(linguagem: str, pacote: str, escopo: Path) -> str:
    """Comando de instalação pela ferramenta que o projeto já usa (lockfile)."""
    if linguagem == "py":
        if (escopo / "uv.lock").exists():
            return f"uv add --dev {pacote}"
        if (escopo / "poetry.lock").exists():
            return f"poetry add --group dev {pacote}"
        return f"pip install {pacote}"
    if linguagem == "js":
        for trava, ferramenta in (("pnpm-lock.yaml", "pnpm add -D"), ("yarn.lock", "yarn add -D"),
                                  ("bun.lockb", "bun add -d")):
            if (escopo / trava).exists():
                return f"{ferramenta} {pacote}"
        return f"npm install -D {pacote}"
    return {"php": f"composer require --dev {pacote}", "cs": f"dotnet add package {pacote}",
            "java": f"{pacote} no pom.xml ou build.gradle, escopo de teste"}.get(linguagem, pacote)


def sugerir(escopo, sinais: list) -> list:
    """Uma sugestão por (linguagem, necessidade) que algum sinal pediu, na ordem do primeiro sinal."""
    escopo = Path(escopo)
    manifestos = _manifestos(escopo)
    grupos = {}
    for sinal in sinais:
        linguagem = LINGUAGEM.get(Path(sinal["caminho"]).suffix)
        if sinal["regra"] not in NECESSIDADES or linguagem is None:
            continue
        variante = ("httpx" if "httpx" in sinal.get("evidencia", "") else
                    "carbon" if "carbon" in manifestos else None)
        opcao = CATALOGO.get((linguagem, sinal["regra"], variante)) or CATALOGO.get((linguagem, sinal["regra"]))
        if opcao is None:
            continue
        grupo = grupos.setdefault((linguagem, sinal["regra"], opcao), {"sinais": 0, "exemplo": sinal})
        grupo["sinais"] += 1
    saida = []
    for (linguagem, regra, (biblioteca, pacote, uso)), grupo in grupos.items():
        ja_instalada = bool(pacote) and pacote.lower() in manifestos
        saida.append({"necessidade": NECESSIDADES[regra], "regra": regra, "linguagem": linguagem,
                      "biblioteca": biblioteca, "pacote": pacote, "uso": uso, "ja_instalada": ja_instalada,
                      "instalar": instalar(linguagem, pacote, escopo) if pacote and not ja_instalada else None,
                      "sinais": grupo["sinais"],
                      "exemplo": f"{grupo['exemplo']['caminho']}:{grupo['exemplo']['linha']}"})
    return saida
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_apoio.py`
Esperado: 6 passed.

### Task 2: fatos, junção, relatório e documentação

**Arquivos:**
- Alterar: `AT/scripts/diagnose.py:27-50` (`apurar`)
- Alterar: `AT/scripts/lib/escopos.py` (`juntar`)
- Alterar: `AT/scripts/report.py` (`montar`)
- Alterar: `AT/SKILL.md:192-193` (passo 6), `AT/references/diagnostico.md`, `CHANGELOG.md` (repo)
- Teste: `AT/tests/test_diagnose_estatico.py`, `AT/tests/test_report_montar.py`

**Depende de:** Task 1

- [x] **Step 1: escrever os testes que falham**

No fim de `tests/test_diagnose_estatico.py`:

```python
def test_fatos_trazem_as_bibliotecas_de_apoio_pedidas_pelos_sinais(repo):
    # Arrange
    repo.escrever({"tests/test_hora.py": "import datetime\n\ndef test_hora():\n"
                                         "    assert datetime.datetime.now()\n"})
    repo.commit("chore: relógio real")
    # Act
    assert rodar(repo) == 0
    # Assert
    fatos = json.loads(pastas.fatos(repo.path).read_text(encoding="utf-8"))
    assert [(a["biblioteca"], a["exemplo"]) for a in fatos["apoio"]] == [("freezegun", "tests/test_hora.py:4")]


def test_varios_escopos_juntam_as_bibliotecas_com_o_caminho_do_repositorio(repo):
    # Arrange
    repo.escrever({"api/pyproject.toml": "[project]\nname = 'api'\n",
                   "api/tests/test_hora.py": "import datetime\n\ndef test_hora():\n"
                                             "    assert datetime.datetime.now()\n",
                   "web/pyproject.toml": "[project]\nname = 'web'\n",
                   "web/tests/test_b.py": "def test_b():\n    assert 1\n"})
    repo.commit("chore: dois pacotes")
    # Act
    assert rodar(repo, "--escopo", "api", "--escopo", "web") == 0
    # Assert
    fatos = json.loads(pastas.fatos(repo.path).read_text(encoding="utf-8"))
    assert [(a["escopo"], a["exemplo"]) for a in fatos["apoio"]] == [("api", "api/tests/test_hora.py:4")]
```

No fim de `tests/test_report_montar.py`:

```python
def test_relatorio_lista_as_bibliotecas_de_apoio_e_diz_que_nada_foi_instalado():
    # Arrange
    apoio = [{"necessidade": "congelar o relógio", "biblioteca": "freezegun", "pacote": "freezegun",
              "uso": '@freeze_time("2026-01-01")', "ja_instalada": False, "instalar": "pip install freezegun",
              "sinais": 2, "exemplo": "tests/test_a.py:4"},
             {"necessidade": "simular a rede", "biblioteca": "net/http/httptest", "pacote": None,
              "uso": "srv := httptest.NewServer(handler)", "ja_instalada": False, "instalar": None,
              "sinais": 1, "exemplo": "pedido_test.go:9"}]
    vazio = {"versao": 1, "achados": [], "nao_e_problema": []}
    # Act
    com = report.montar(dict(FATOS, apoio=apoio), vazio, "2026-12-18")
    sem = report.montar(FATOS, vazio, "2026-12-18")
    # Assert
    assert "## Bibliotecas de apoio" in com and "Nada foi instalado" in com
    assert ('- **congelar o relógio** (2 sinal(is), ex.: `tests/test_a.py:4`): freezegun, '
            '`@freeze_time("2026-01-01")` · instalar: `pip install freezegun`') in com
    assert "httptest.NewServer(handler)` · já vem na stack" in com
    assert "## Bibliotecas de apoio" not in sem
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_diagnose_estatico.py tests/test_report_montar.py -k apoio`
Esperado: FALHA com `KeyError: 'apoio'` e no assert da seção.

- [x] **Step 3: escrever o mínimo que faz passar**

Em `apurar`, no dicionário devolvido, depois de `"suspeitos"`:

```python
        "apoio": apoio.sugerir(escopo, achados),
```

(com `apoio` no `from lib import ...`). Em `escopos.juntar`, uma lista `apoio_junto = []` alimentada no laço e devolvida
como `"apoio": apoio_junto`:

```python
        apoio_junto += [dict(a, escopo=raiz, exemplo=_no_repo(raiz, a["exemplo"])) for a in fatos.get("apoio", [])]
```

Em `report.montar`, antes de `nao_problema = ...`:

```python
    sugestoes = fatos.get("apoio") or []
    if sugestoes:
        linhas += ["## Bibliotecas de apoio", "", "O que resolve os achados acima. Nada foi instalado:", ""]
        for item in sugestoes:
            if not item.get("pacote"):
                onde = "já vem na stack"
            elif item.get("ja_instalada"):
                onde = "já instalada"
            else:
                onde = f"instalar: `{uma_linha(item.get('instalar'))}`"
            linhas.append(f"- **{uma_linha(item.get('necessidade'))}** ({item.get('sinais')} sinal(is), ex.: "
                          f"`{uma_linha(item.get('exemplo'))}`): {uma_linha(item.get('biblioteca'))}, "
                          f"`{uma_linha(item.get('uso'))}` · {onde}")
        linhas.append("")
```

No SKILL.md, a linha do menu do passo 6 (sem linha nova; o limite é 220):

```markdown
Abra um menu de rumo (`AskUserQuestion`): **corrigir os de confiança alta** · **revisar item a
item** · **só o relatório**; havendo `apoio` no fatos, ofereça também instalar cada biblioteca (só com o sim). Depois:
```

No `references/diagnostico.md`, antes de `## Onde fica o relatório`:

```markdown
## Bibliotecas de apoio

Relógio real, espera fixa, aleatório sem semente e rede em teste unitário vêm, no `fatos.apoio`, com a biblioteca da
stack que resolve, o uso e o comando de instalação pela ferramenta do lockfile. O que já vem na stack não tem
comando; o que o manifesto já declara sai como "já instalada". Os scripts nunca instalam: o agente oferece no menu do
passo 6 e só roda o comando com o sim do usuário, no pacote certo, e depois roda a suíte.
```

No `CHANGELOG.md`, primeira linha de "### Alterado" sob "## [Não publicado]":

```markdown
- sw-auto-test 0.5.0: achados de relógio real, espera fixa, aleatório sem semente e rede em teste unitário vêm com a biblioteca que resolve (Python, JS/TS, PHP, Go, Java e C#), o uso e o comando de instalação pela ferramenta do lockfile; o que já vem na stack aparece primeiro e nada é instalado sem o sim.
```

- [x] **Step 4: rodar os testes da área**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_apoio.py tests/test_diagnose_estatico.py tests/test_report_montar.py tests/test_escopos.py tests/test_skill_md.py`
Esperado: tudo passa.

### Task 3: suíte inteira e rodada real

**Arquivos:**
- Teste: `AT/tests/` (suíte inteira)

**Depende de:** Task 2

- [x] **Step 1: suíte, restrição e projeto real**

```bash
cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests | tail -1
grep -n "subprocess\|os.system" scripts/lib/apoio.py
cd scripts && python3 -c "
import sys; sys.path.insert(0, '.')
from lib import apoio, inventario, sinais
from pathlib import Path
raiz = Path('<backend-php-real>')
achados = [s for a in inventario.varrer(raiz)['lista']
           for s in sinais.varrer(a['caminho'], (raiz / a['caminho']).read_text(errors='replace'), a['suite'])]
for s in apoio.sugerir(raiz, achados): print(s['necessidade'], s['biblioteca'], s['ja_instalada'], s['instalar'])"
```

Esperado: suíte verde; `grep` vazio; no backend real, cada sugestão bate com o `composer.json` (o que está em
`require`/`require-dev` sai "já instalada"). Registre em "Ajustes durante a execução". Nada é gravado no projeto real.

---

## Ajustes durante a execução
- **2026-12-18** — Base da revisão final: cópia da skill antes da execução em <scratchpad>/at-base.
- **2026-12-18** — Task 3 (projeto real, só leitura): o backend PHP não tem sinal que peça biblioteca (só `marcado_para_pular` e `sem_assercao_aparente`), então não há sugestão, como deve ser. No website, a espera fixa está num e2e do Playwright e a sugestão saiu "fake timers do runner", errada para e2e. `sugerir` passou a receber `{caminho: suite}` e, em e2e, `espera_fixa` vira "esperar pela condição" (`expect(locator).toBeVisible()`, `page.waitForResponse`, `cy.intercept` + `cy.wait`). Teste novo; suíte 197 verdes; `grep subprocess|os.system` vazio.
- **2026-12-18** — code review (2 altos, 5 médios, 4 baixos e 1 antigo), todos corrigidos com teste: manifesto e lockfile procurados do pacote até a raiz do repositório; escolha pela evidência (httpx→respx, requests→responses, urlopen→unittest.mock, `curl_exec`→interface + Mockery, `Carbon::`→setTestNow); "já instalada" lê a dependência da própria linguagem (package.json, composer.json/lock, pyproject/lock/requirements, pom/gradle, todos os .csproj); relatório só mostra o que um achado confirmado pede; relógio em e2e → `page.clock`/`cy.clock`; `bun.lock`; aleatório da biblioteca padrão com semente nativa; Awaitility para Java e `declarar` em vez de comando; `dotnet add <csproj>`; `$stmt->fetch()` deixa de ser rede. Suíte 204 verdes; projeto real conferido de novo.
