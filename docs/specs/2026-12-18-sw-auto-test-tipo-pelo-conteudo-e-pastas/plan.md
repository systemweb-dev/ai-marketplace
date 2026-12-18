# Plano de implementação — tipo de teste pelo conteúdo e sugestão de pastas

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [x]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** cada arquivo de teste recebe um tipo com a origem da decisão, e o relatório sugere separar por pasta.

**Arquitetura:** `lib/tipo.py` decide (config do runner → pasta → marcador → conteúdo → unit) e monta a sugestão de
organização; `inventario.varrer` usa e devolve `organizacao`; `report.montar` mostra a seção.

**Stack:** Python 3 stdlib (`re`, `xml.etree`), pytest. Trabalho em `~/.claude/skills/sw-auto-test` (abaixo, `AT`).

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Diagnóstico não cria, move nem altera arquivo do projeto | Task 4, `git status --porcelain` depois do `diagnose.py` e do `report.py` |

Suposição de risco (sinal de conteúdo confunde tipo): distribuição de referência em `<scratchpad>/tipos-antes.txt`;
a Task 4 compara nas skills e num backend PHP real.

---

### Task 1: `lib/tipo.py` com as cinco fontes

**Arquivos:**
- Criar: `AT/scripts/lib/tipo.py`
- Teste: `AT/tests/test_tipo.py`

**Depende de:** nada

**Contrato que esta task publica:** `classificar(relativo: str, texto: str, config: dict) -> (suite, origem, motivo)`,
`config_do_runner(raiz) -> dict[str, str]`, `pelo_nome(nome: str) -> str | None`

- [x] **Step 1: escrever os testes que falham**

```python
# tests/test_tipo.py
from lib import tipo

PHPUNIT = """<?xml version="1.0"?>
<phpunit><testsuites>
  <testsuite name="Unit"><directory suffix="Test.php">./tests/Unit</directory></testsuite>
  <testsuite name="Http"><directory suffix="Test.php">./tests/Http</directory></testsuite>
  <testsuite name="Outros"><directory>./tests/Outros</directory></testsuite>
</testsuites></phpunit>
"""


def test_config_do_runner_le_as_suites_do_phpunit(tmp_path):
    # Arrange
    (tmp_path / "phpunit.xml").write_text(PHPUNIT, encoding="utf-8")
    # Act
    config = tipo.config_do_runner(tmp_path)
    # Assert
    assert config == {"tests/Unit": "unit", "tests/Http": "integracao"}


def test_phpunit_ilegivel_vale_como_ausente(tmp_path):
    # Arrange
    (tmp_path / "phpunit.xml").write_text("<phpunit><testsuites>", encoding="utf-8")
    # Act / Assert
    assert tipo.config_do_runner(tmp_path) == {}


def test_config_vence_a_pasta():
    # Act
    resultado = tipo.classificar("tests/Unit/integration/ATest.php", "", {"tests/Unit": "unit"})
    # Assert
    assert resultado == ("unit", "config", "phpunit.xml: tests/Unit")


def test_pasta_http_e_api_viram_integracao():
    # Act
    tipos = [tipo.classificar(c, "", {})[:2] for c in ("tests/Http/ATest.php", "api/x.test.ts")]
    # Assert
    assert tipos == [("integracao", "pasta"), ("integracao", "pasta")]


def test_marcador_no_arquivo_decide_o_tipo():
    # Arrange
    casos = {
        "test('x', fn () => expect(1)->toBe(1))->group('integration');": "integracao",
        "import pytest\npytestmark = pytest.mark.integration\n": "integracao",
        "//go:build integration\n\npackage loja\n": "integracao",
        '@Tag("e2e")\nclass CompraTest {}\n': "e2e",
    }
    # Act
    tipos = {texto: tipo.classificar("tests/x", texto, {})[:2] for texto in casos}
    # Assert
    assert tipos == {texto: (suite, "marcador") for texto, suite in casos.items()}


def test_conteudo_decide_quando_nada_mais_decide():
    # Act
    navegador = tipo.classificar("tests/compra.spec.ts", "import { test } from '@playwright/test'\n", {})
    banco = tipo.classificar("tests/test_api.py", "client = TestClient(app)\n", {})
    # Assert
    assert navegador == ("e2e", "conteudo", "@playwright/test")
    assert banco == ("integracao", "conteudo", "TestClient(")


def test_sem_sinal_e_unit_por_padrao():
    # Act
    resultado = tipo.classificar("tests/test_calc.py", "def test_soma():\n    assert soma(1, 2) == 3\n", {})
    # Assert
    assert resultado == ("unit", "padrao", "sem dependência externa aparente")
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_tipo.py`
Esperado: FALHA na coleta com `ImportError: cannot import name 'tipo'`.

- [x] **Step 3: escrever o mínimo que faz passar**

```python
"""De que tipo é cada arquivo de teste: config do runner, pasta, marcador, conteúdo ou o padrão (unit)."""
import re
import xml.etree.ElementTree as ET
from pathlib import Path, PurePosixPath

PASTAS = (
    ("e2e", ("e2e", "end-to-end", "acceptance", "cypress", "playwright")),
    ("integracao", ("integration", "integracao", "feature", "functional", "http", "api")),
    ("unit", ("unit", "unitario", "unitarios")),
)
_MARCADOR = re.compile(r"(?:->group\(\s*['\"]|@group\s+|pytest\.mark\.|//go:build\s+|@Tag\(\s*\"|"
                       r"Category\",\s*\")(integration|integracao|e2e|end-to-end)\b", re.I)
_CONTEUDO = (
    ("e2e", re.compile(r"@playwright/test|from playwright|\bcy\.visit\(|\bpage\.goto\(|selenium|puppeteer|"
                       r"\$this->browse\(")),
    ("integracao", re.compile(r"RefreshDatabase|DatabaseTransactions|TestClient\(|supertest|testcontainers|"
                              r"MockMvc|@SpringBootTest|httptest\.NewServer|django_db|\bDB::|"
                              r"\$this->(?:get|post|put|patch|delete)Json\(")),
)


def pelo_nome(nome: str):
    nome = nome.lower()
    return next((suite for suite, marcas in PASTAS if nome in marcas), None)


def config_do_runner(raiz) -> dict:
    """{pasta relativa: suite} declarado no phpunit.xml; config ilegível vale como ausente."""
    for nome in ("phpunit.xml", "phpunit.xml.dist"):
        arquivo = Path(raiz) / nome
        if not arquivo.is_file():
            continue
        try:
            arvore = ET.parse(arquivo)
        except (ET.ParseError, OSError):
            return {}
        saida = {}
        for suite in arvore.iter("testsuite"):
            tipo = pelo_nome(suite.get("name", ""))
            for pasta in suite.iter("directory"):
                if tipo and pasta.text:
                    saida[str(PurePosixPath(pasta.text.strip()))] = tipo
        return saida
    return {}


def classificar(relativo, texto: str, config: dict) -> tuple:
    """(suite, origem, motivo) do arquivo; a primeira fonte que responder decide."""
    caminho = PurePosixPath(relativo)
    for pasta, suite in config.items():
        if caminho.is_relative_to(pasta):
            return suite, "config", f"phpunit.xml: {pasta}"
    pastas = [parte.lower() for parte in caminho.parts[:-1]]
    for suite, marcas in PASTAS:
        parte = next((p for p in pastas if p in marcas), None)
        if parte:
            return suite, "pasta", parte
    marcador = _MARCADOR.search(texto)
    if marcador:
        suite = "e2e" if marcador.group(1).lower() in ("e2e", "end-to-end") else "integracao"
        return suite, "marcador", marcador.group(0)
    for suite, regra in _CONTEUDO:
        achado = regra.search(texto)
        if achado:
            return suite, "conteudo", achado.group(0)
    return "unit", "padrao", "sem dependência externa aparente"
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_tipo.py`
Esperado: 7 passed.

### Task 2: sugestão de organização e o inventário usando o tipo

**Arquivos:**
- Alterar: `AT/scripts/lib/tipo.py` (fim do arquivo)
- Alterar: `AT/scripts/lib/inventario.py:13-58`
- Teste: `AT/tests/test_tipo.py`, `AT/tests/test_inventario.py:16-27`

**Depende de:** Task 1

**Contrato que esta task publica:** `organizacao(lista: list) -> list[dict]`; itens da `lista` com `origem` e `motivo`;
`varrer()` devolve também `organizacao`.

- [x] **Step 1: escrever os testes que falham**

Em `tests/test_tipo.py`:

```python
def _item(caminho, suite, origem, motivo="x"):
    return {"caminho": caminho, "testes": 1, "suite": suite, "origem": origem, "motivo": motivo}


def test_pasta_misturada_sugere_a_pasta_que_o_projeto_ja_usa():
    # Arrange
    lista = [_item("tests/Integration/BTest.php", "integracao", "pasta", "integration"),
             _item("tests/ATest.php", "unit", "padrao"),
             _item("tests/ApiTest.php", "integracao", "conteudo", "RefreshDatabase")]
    # Act
    sugestao = tipo.organizacao(lista)
    # Assert
    assert sugestao == [
        {"caminho": "tests/ATest.php", "suite": "unit", "destino": "tests/unit", "motivo": "x"},
        {"caminho": "tests/ApiTest.php", "suite": "integracao", "destino": "tests/Integration",
         "motivo": "RefreshDatabase"},
    ]


def test_pasta_de_um_tipo_so_nao_gera_sugestao():
    # Arrange
    lista = [_item("tests/test_a.py", "unit", "padrao"), _item("tests/test_b.py", "unit", "padrao"),
             _item("tests/unit/test_c.py", "unit", "pasta")]
    # Act / Assert
    assert tipo.organizacao(lista) == []
```

Em `tests/test_inventario.py`, troque `test_classifica_a_suite_pelo_caminho` por:

```python
def test_classifica_a_suite_e_diz_de_onde_veio(repo):
    # Arrange
    repo.escrever({
        "phpunit.xml": '<phpunit><testsuites><testsuite name="Http"><directory>./tests/Http</directory>'
                       '</testsuite></testsuites></phpunit>\n',
        "tests/Http/LoginTest.php": "<?php\ntest('login', fn () => expect(1)->toBe(1));\n",
        "tests/unit/test_a.py": "def test_a():\n    assert 1\n",
        "e2e/compra.spec.ts": "it('compra', () => { expect(1).toBe(1); });\n",
        "tests/test_api.py": "def test_c():\n    assert TestClient(app).get('/').status_code == 200\n",
        "tests/test_solto.py": "def test_d():\n    assert 1\n",
    })
    repo.commit("chore: suites")
    # Act
    dados = inventario.varrer(repo.path)
    # Assert
    origens = {a["caminho"]: (a["suite"], a["origem"]) for a in dados["lista"]}
    assert origens == {"tests/Http/LoginTest.php": ("integracao", "config"),
                       "tests/unit/test_a.py": ("unit", "pasta"),
                       "e2e/compra.spec.ts": ("e2e", "pasta"),
                       "tests/test_api.py": ("integracao", "conteudo"),
                       "tests/test_solto.py": ("unit", "padrao")}
    assert [s["caminho"] for s in dados["organizacao"]] == ["tests/test_api.py", "tests/test_solto.py"]
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_tipo.py tests/test_inventario.py`
Esperado: FALHA com `AttributeError: module 'lib.tipo' has no attribute 'organizacao'` e `KeyError: 'origem'`.

- [x] **Step 3: escrever o mínimo que faz passar**

No fim de `lib/tipo.py`:

```python
_PADRAO = {"unit": "unit", "integracao": "integration", "e2e": "e2e"}


def organizacao(lista: list) -> list:
    """Pastas que misturam tipos sem que a pasta os separe: para onde cada arquivo deduzido iria."""
    existentes = {}
    for item in sorted(lista, key=lambda i: len(i["caminho"])):
        if item["origem"] not in ("pasta", "config"):
            continue
        partes = PurePosixPath(item["caminho"]).parts[:-1]
        corte = next((n for n, p in enumerate(partes, 1) if pelo_nome(p) == item["suite"]), None)
        if corte:
            existentes.setdefault(item["suite"], str(PurePosixPath(*partes[:corte])))
    por_pasta = {}
    for item in lista:
        por_pasta.setdefault(PurePosixPath(item["caminho"]).parent, []).append(item)
    saida = []
    for pasta, itens in sorted(por_pasta.items()):
        if len({i["suite"] for i in itens}) < 2:
            continue
        for item in itens:
            if item["origem"] in ("pasta", "config"):
                continue
            destino = existentes.get(item["suite"]) or str(pasta / _PADRAO[item["suite"]])
            saida.append({"caminho": item["caminho"], "suite": item["suite"], "destino": destino,
                          "motivo": item["motivo"]})
    return saida
```

Em `lib/inventario.py`: apague `_SUITE` e `suite_de`, troque `from lib import sinais` por
`from lib import sinais, tipo`, e no `varrer`:

```python
    config = tipo.config_do_runner(raiz)
```

logo depois de `raiz = Path(raiz)`;

```python
            suite, origem, motivo = tipo.classificar(relativo.as_posix(), texto, config)
            lista.append({"caminho": str(relativo), "testes": quantos, "suite": suite,
                          "origem": origem, "motivo": motivo})
```

no lugar de `suite = suite_de(relativo)` e do `lista.append(...)`; e o retorno:

```python
    return {"arquivos": len(lista), "testes": total, "por_suite": por_suite, "lista": lista,
            "organizacao": tipo.organizacao(lista)}
```

- [x] **Step 4: rodar os testes da área**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_tipo.py tests/test_inventario.py tests/test_sinais.py tests/test_diagnose.py`
Esperado: tudo passa.

### Task 3: seção "Organização" no relatório e documentação

**Arquivos:**
- Alterar: `AT/scripts/report.py:176-222` (`montar`)
- Alterar: `AT/references/diagnostico.md` (seção nova antes de "Onde fica o relatório")
- Alterar: `CHANGELOG.md` (repo)
- Teste: `AT/tests/test_report_montar.py`

**Depende de:** Task 2

- [x] **Step 1: escrever os testes que falham**

```python
def test_relatorio_mostra_a_organizacao_sugerida_so_quando_ha():
    # Arrange
    sugestao = [{"caminho": "tests/test_api.py", "suite": "integracao", "destino": "tests/integration",
                 "motivo": "TestClient("}]
    com = dict(FATOS, inventario=dict(FATOS["inventario"], organizacao=sugestao))
    vazio = {"versao": 1, "achados": [], "nao_e_problema": []}
    # Act
    texto_com = report.montar(com, vazio, "2026-12-18")
    texto_sem = report.montar(FATOS, vazio, "2026-12-18")
    # Assert
    assert "## Organização" in texto_com
    assert "- `tests/test_api.py` → `tests/integration/` (integracao: TestClient()" in texto_com
    assert "nada foi movido" in texto_com
    assert "## Organização" not in texto_sem
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_report_montar.py -k organizacao`
Esperado: FALHA no primeiro assert.

- [x] **Step 3: escrever o mínimo que faz passar**

Em `montar`, antes de `nao_problema = ...`:

```python
    mover = inv.get("organizacao") or []
    if mover:
        linhas += ["## Organização", "", "Pastas que misturam tipos de teste. Sugestão; nada foi movido:", ""]
        for item in mover:
            linhas.append(f"- `{uma_linha(item.get('caminho'))}` → `{uma_linha(item.get('destino'))}/` "
                          f"({uma_linha(item.get('suite'))}: {uma_linha(item.get('motivo'))})")
        linhas.append("")
```

Em `references/diagnostico.md`, antes de `## Onde fica o relatório`:

```markdown
## Tipo de cada arquivo

O inventário decide o tipo (unit, integração, e2e) pela primeira fonte que responder: a config do runner
(`<testsuite>` do `phpunit.xml`), o nome da pasta, um marcador no arquivo (`->group('integration')`,
`pytest.mark.integration`, `//go:build integration`, `@Tag("e2e")`), o conteúdo (navegador é e2e; banco ou app de
verdade é integração) e, sem nada disso, unit. Cada arquivo traz `origem` e `motivo` no `fatos.json`: tipo com origem
`conteudo` ou `padrao` é dedução, diga isso ao citar.

Pasta que mistura tipos gera `inventario.organizacao` e a seção "Organização" do relatório. Mover arquivo é correção
como qualquer outra: só com o sim do usuário, em lote, com a suíte rodando depois.
```

No `CHANGELOG.md`, primeira linha de "### Alterado" sob "## [Não publicado]":

```markdown
- sw-auto-test 0.3.0: o tipo de cada teste sai da config do runner (`phpunit.xml`), da pasta (agora também `Http` e `Api`), de um marcador no arquivo ou do conteúdo, e sem sinal é unit; `fatos.json` diz a origem de cada um. Pasta que mistura tipos ganha a seção "Organização" no relatório, com o destino sugerido; nada é movido sem o sim.
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_report_montar.py tests/test_skill_md.py`
Esperado: tudo passa.

### Task 4: suíte inteira, distribuição comparada e rodada real

**Arquivos:**
- Criar: `<scratchpad>/tipos-depois.txt` (descartável)
- Teste: `AT/tests/` (suíte inteira)

**Depende de:** Task 3

- [x] **Step 1: suíte e distribuição**

```bash
cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests | tail -1
cd scripts && for k in ~/.claude/skills/sw-*/ <backend-php-real>/; do [ -d $k/tests ] || continue; python3 -c "
import sys; sys.path.insert(0,'.')
from lib import inventario
r=inventario.varrer('$k'); print('$(basename $k)', r['testes'], sorted(r['por_suite'].items()), len(r['organizacao']))"; done > <scratchpad>/tipos-depois.txt
diff <scratchpad>/tipos-antes.txt <scratchpad>/tipos-depois.txt
```

Esperado: suíte verde; nenhuma "desconhecida"; o total de testes de cada linha igual ao de antes; no backend PHP, os
26 que eram "desconhecida" viram integração (`tests/Http` pela config). Confira à mão 3 arquivos classificados por
`conteudo` e registre em "Ajustes durante a execução".

- [x] **Step 2: rodada real sem tocar o projeto**

```bash
G=<scratchpad>/tipo-real; rm -rf $G; mkdir -p $G/tests && cd $G && git init -q
printf 'def test_soma():\n    assert 1 + 1 == 2\n' > tests/test_calc.py
printf 'from fastapi.testclient import TestClient\n\ndef test_api():\n    assert TestClient(app).get("/").status_code == 200\n' > tests/test_api.py
git add -A && git -c user.email=t@t -c user.name=t commit -qm init && cd -
AT=~/.claude/skills/sw-auto-test/scripts
python3 $AT/diagnose.py --repo $G && echo '{"versao":1,"achados":[],"nao_e_problema":[]}' > $G/.git/sw-auto-test/achados.json
python3 $AT/report.py --repo $G && grep -A4 "## Organização" $G/.git/sw-auto-test/test-health-report.md
git -C $G status --porcelain
```

Esperado: a seção sugere `tests/test_api.py → tests/integration/` e `tests/test_calc.py → tests/unit/`; `status`
vazio. Apague `<scratchpad>/tipo-real` ao fim.

---

## Ajustes durante a execução
- **2026-12-18** — Base da revisão final: cópia da skill antes da execução em <scratchpad>/at-base.
- **2026-12-18** — Task 1: o lint acusou "todo arquivo" como TODO; virou "cada arquivo". Testes e código da Task 1 entraram juntos (o vermelho era o ImportError óbvio).
- **2026-12-18** — Task 4 (distribuição): a suíte da própria skill virou 37 integração por `TestClient(` e `->group('integration')` dentro de string de fixture. Sinal agora só vale no código: conteúdo e import checados na máscara completa, marcador na máscara só de strings (comentário vale: `@group`, `//go:build`). `_mascarar` ganhou `comentarios=`; o pacote vem da linha do `import` (motivo vira o nome do pacote, ex. `playwright`); `Category` passou a casar a partir de `Trait(`. 2 testes novos.
- **2026-12-18** — Task 4 (rodada real): a seção Organização não saía porque o `diagnose.py` copia só algumas chaves do inventário; `organizacao` entrou na lista, com teste em `test_diagnose_estatico.py`.
- **2026-12-18** — Distribuição final: skills 100% unit, salvo sw-screencast (1 e2e real, `page.goto`) e sw-standards-php (igual); backend PHP real todo decidido pelo `phpunit.xml` (19 arquivos unit, 17 integração, 0 desconhecida). Totais de teste iguais aos de antes. Suíte 169 verdes.
- **2026-12-18** — code review (1 alta, 3 médias, 2 baixas), todos corrigidos com teste: pasta mais próxima decide e `http`/`api`/`feature`/`functional` só valem dentro de pasta de testes (regressão em `apps/api/tests/unit`); `phpunit.xml` respeita `<exclude>` e a pasta mais específica; marcadores e imports de PHP 8, C#, Go (bloco, `+build`, `&&`) e Java 4; pacote casado pelo nome (não `cypress-config`, não `cypress/react`), `DB::shouldReceive` não é integração; destino da sugestão fica no mesmo pacote e prefere o nome genérico; Go e teste ao lado do código sem sugestão de pasta. Suíte 175 verdes; distribuição nas skills e no backend igual à anterior.
