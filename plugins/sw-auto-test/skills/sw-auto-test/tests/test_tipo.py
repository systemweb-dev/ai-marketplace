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
    tipos = [tipo.classificar(c, "", {})[:2] for c in ("tests/Http/ATest.php", "tests/api/x.test.ts")]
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
    assert navegador == ("e2e", "conteudo", "playwright")
    assert banco == ("integracao", "conteudo", "TestClient(")


def test_sem_sinal_e_unit_por_padrao():
    # Act
    resultado = tipo.classificar("tests/test_calc.py", "def test_soma():\n    assert soma(1, 2) == 3\n", {})
    # Assert
    assert resultado == ("unit", "padrao", "sem dependência externa aparente")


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


def test_sinal_dentro_de_string_de_fixture_nao_decide_o_tipo():
    # Arrange
    fixture = ('PROJETO = """\nfrom fastapi.testclient import TestClient\n'
               'client = TestClient(app)\n"""\nPEST = "test(\'x\')->group(\'integration\');"\n\n'
               'def test_a():\n    assert PROJETO\n')
    # Act
    resultado = tipo.classificar("tests/test_fixture.py", fixture, {})
    # Assert
    assert resultado == ("unit", "padrao", "sem dependência externa aparente")


def test_marcador_em_comentario_e_import_de_pacote_valem():
    # Arrange
    docblock = "<?php\n/**\n * @group integration\n */\nclass PedidoTest extends TestCase {}\n"
    importa = "import { test, expect } from '@playwright/test'\n\ntest('compra', async () => {})\n"
    # Act
    tipos = [tipo.classificar("tests/x", texto, {})[:2] for texto in (docblock, importa)]
    # Assert
    assert tipos == [("integracao", "marcador"), ("e2e", "conteudo")]


def test_pasta_mais_proxima_decide_e_http_api_so_valem_dentro_de_testes():
    # Arrange
    caminhos = ["apps/api/tests/unit/test_x.py", "services/http/tests/Unit/FooTest.php",
                "src/api/client.test.ts", "internal/http/router_test.go", "tests/Feature/LoginTest.php"]
    # Act
    tipos = [tipo.classificar(c, "", {})[:2] for c in caminhos]
    # Assert
    assert tipos == [("unit", "pasta"), ("unit", "pasta"), ("unit", "padrao"), ("unit", "padrao"),
                     ("integracao", "pasta")]


def test_phpunit_respeita_exclude_e_a_pasta_mais_especifica(tmp_path):
    # Arrange
    (tmp_path / "phpunit.xml").write_text(
        '<phpunit><testsuites><testsuite name="Unit"><directory>./tests</directory>'
        '<exclude>./tests/Integration</exclude><exclude>./tests/Legado</exclude></testsuite>'
        '<testsuite name="Integration"><directory>./tests/Integration</directory></testsuite>'
        '</testsuites></phpunit>', encoding="utf-8")
    config = tipo.config_do_runner(tmp_path)
    # Act
    tipos = [tipo.classificar(c, "", config)[:2] for c in
             ("tests/Integration/RepoTest.php", "tests/Legado/XTest.php", "tests/Models/UserTest.php")]
    # Assert
    assert tipos == [("integracao", "config"), ("unit", "padrao"), ("unit", "config")]


def test_marcadores_e_imports_de_varias_linguagens():
    # Arrange
    casos = {
        "<?php\n#[Group('integration')]\nfinal class PedidoTest extends TestCase {}\n": "integracao",
        "using Microsoft.Playwright;\n\npublic class LojaTests {}\n": "e2e",
        "using Testcontainers.PostgreSql;\n\npublic class RepoTests {}\n": "integracao",
        "await Page.GotoAsync(\"/loja\");\n": "e2e",
        "var app = new WebApplicationFactory<Program>();\n": "integracao",
        '[Category("Integration")]\npublic class A {}\n': "integracao",
        '[TestCategory("Integration")]\npublic void B() {}\n': "integracao",
        'package loja\n\nimport (\n\t"testing"\n\t"github.com/testcontainers/testcontainers-go"\n)\n': "integracao",
        "//go:build linux && integration\n\npackage loja\n": "integracao",
        "// +build integration\n\npackage loja\n": "integracao",
        "@Category(IntegrationTest.class)\npublic class RepoTest {}\n": "integracao",
        "var request = require('supertest');\n": "integracao",
    }
    # Act
    tipos = {texto: tipo.classificar("tests/x", texto, {})[0] for texto in casos}
    # Assert
    assert tipos == casos


def test_sinal_amplo_demais_nao_decide():
    # Arrange
    textos = ["import { parseCypressConfig } from '../src/cypress-config'\n",
              "import { mount } from 'cypress/react'\n",
              "DB::shouldReceive('transaction')->once();\n",
              "//go:build !integration\n\npackage loja\n"]
    # Act
    tipos = [tipo.classificar("tests/x", texto, {})[:2] for texto in textos]
    # Assert
    assert tipos == [("unit", "padrao")] * 4


def test_destino_fica_no_mesmo_pacote_e_prefere_o_nome_generico():
    # Arrange
    lista = [_item("pkg-a/tests/integration/test_x.py", "integracao", "pasta"),
             _item("pkg-b/tests/test_a.py", "unit", "padrao"),
             _item("pkg-b/tests/test_b.py", "integracao", "conteudo"),
             _item("api/tests/Http/LoginTest.php", "integracao", "config"),
             _item("api/tests/Integration/RepoTest.php", "integracao", "config"),
             _item("api/tests/ATest.php", "unit", "padrao"),
             _item("api/tests/BTest.php", "integracao", "conteudo")]
    # Act
    destinos = {s["caminho"]: s["destino"] for s in tipo.organizacao(lista)}
    # Assert
    assert destinos == {"pkg-b/tests/test_a.py": "pkg-b/tests/unit",
                        "pkg-b/tests/test_b.py": "pkg-b/tests/integration",
                        "api/tests/ATest.php": "api/tests/unit",
                        "api/tests/BTest.php": "api/tests/Integration"}


def test_go_e_teste_ao_lado_do_codigo_nao_recebem_sugestao_de_pasta():
    # Arrange
    lista = [_item("internal/loja/pedido_test.go", "unit", "padrao"),
             _item("internal/loja/repo_test.go", "integracao", "marcador"),
             _item("src/components/Button.test.tsx", "unit", "padrao"),
             _item("src/components/Form.test.tsx", "e2e", "conteudo")]
    # Act / Assert
    assert tipo.organizacao(lista) == []
