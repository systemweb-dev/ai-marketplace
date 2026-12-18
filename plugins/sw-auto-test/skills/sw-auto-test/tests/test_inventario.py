# tests/test_inventario.py
from lib import inventario
from projeto import projeto_phpunit, projeto_pytest, projeto_vitest


def test_conta_arquivos_e_testes_do_projeto_python(repo):
    projeto_pytest(repo)

    dados = inventario.varrer(repo.path)

    assert dados["arquivos"] == 2
    assert dados["testes"] == 5
    assert dados["por_suite"] == {"unit": 5}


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


def test_ignora_dependencias_e_artefatos(repo):
    projeto_vitest(repo)
    repo.escrever({
        "node_modules/lib/x.test.ts": "it('x', () => {});\n",
        "coverage/relatorio.test.ts": "it('y', () => {});\n",
    })

    dados = inventario.varrer(repo.path)

    assert [a["caminho"] for a in dados["lista"]] == ["tests/unit/carrinho.test.ts"]


def test_php_conta_metodos_de_teste(repo):
    projeto_phpunit(repo)

    dados = inventario.varrer(repo.path)

    assert dados["testes"] == 3
    assert dados["por_suite"] == {"unit": 3}


def test_escopo_limita_a_varredura_a_um_pacote(repo):
    repo.escrever({
        "packages/api/tests/unit/test_a.py": "def test_a():\n    assert 1\n",
        "packages/web/tests/unit/b.test.ts": "it('b', () => { expect(1).toBe(1); });\n",
    })
    repo.commit("chore: monorepo")

    dados = inventario.varrer(repo.path / "packages/api")

    assert dados["arquivos"] == 1
    assert dados["lista"][0]["caminho"] == "tests/unit/test_a.py"


def test_projeto_go_nao_some_do_inventario(repo):
    repo.escrever({"go.mod": "module exemplo\n",
                   "interno/soma_test.go": "func TestSoma(t *testing.T) {\n    t.Error(\"x\")\n}\n"})
    repo.commit("chore: go")

    dados = inventario.varrer(repo.path)

    assert dados["arquivos"] == 1 and dados["testes"] == 1
