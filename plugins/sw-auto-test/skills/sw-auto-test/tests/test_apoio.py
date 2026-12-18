# tests/test_apoio.py
from lib import apoio


def _sinal(regra, caminho, linha=3, evidencia="x"):
    return {"regra": regra, "caminho": caminho, "linha": linha, "evidencia": evidencia, "teste": "t"}


def _uma(pasta, sinal, suites=None, topo=None):
    sugestao, = apoio.sugerir(pasta, [sinal], suites, topo)
    return sugestao


def test_sem_sinal_que_peca_nao_ha_sugestao(tmp_path):
    # Act / Assert
    assert apoio.sugerir(tmp_path, [_sinal("nome_duplicado", "tests/test_a.py")]) == []


def test_sinais_do_mesmo_tipo_viram_uma_sugestao_com_a_contagem(tmp_path):
    # Arrange
    sinais = [_sinal("relogio_real", "tests/test_a.py", 4, "datetime.now("),
              _sinal("relogio_real", "tests/test_b.py", 9, "time.time(")]
    # Act
    sugestoes = apoio.sugerir(tmp_path, sinais)
    # Assert
    assert sugestoes == [{"necessidade": "congelar o relógio", "regra": "relogio_real", "linguagem": "py",
                          "biblioteca": "freezegun", "pacote": "freezegun", "uso": '@freeze_time("2026-01-01")',
                          "ja_instalada": False, "instalar": "pip install freezegun", "declarar": None,
                          "sinais": 2, "exemplo": "tests/test_a.py:4"}]


def test_o_que_vem_na_stack_nao_tem_comando_de_instalacao(tmp_path):
    # Act
    sugestao = _uma(tmp_path, _sinal("espera_fixa", "tests/a.test.ts", evidencia="setTimeout("))
    # Assert
    assert (sugestao["biblioteca"], sugestao["pacote"], sugestao["instalar"]) == ("fake timers do runner", None, None)


def test_monorepo_acha_lockfile_e_dependencia_na_raiz(tmp_path):
    # Arrange
    (tmp_path / "pnpm-lock.yaml").write_text("", encoding="utf-8")
    (tmp_path / "package.json").write_text('{"devDependencies": {"msw": "^2"}}', encoding="utf-8")
    (tmp_path / "web").mkdir()
    (tmp_path / "web" / "package.json").write_text('{"dependencies": {"ui": "workspace:*"}}', encoding="utf-8")
    (tmp_path / "uv.lock").write_text("", encoding="utf-8")
    (tmp_path / "api").mkdir()
    # Act
    web = _uma(tmp_path / "web", _sinal("rede_em_unit", "src/a.test.ts", evidencia="fetch("), topo=tmp_path)
    api = _uma(tmp_path / "api", _sinal("relogio_real", "tests/test_a.py", evidencia="datetime.now("), topo=tmp_path)
    # Assert
    assert (web["ja_instalada"], web["instalar"]) == (True, None)
    assert api["instalar"] == "uv add --dev freezegun"


def test_rede_escolhe_pela_chamada_de_verdade(tmp_path):
    # Arrange
    casos = {("tests/test_a.py", "httpx.get("): "respx", ("tests/test_a.py", "requests.get("): "responses",
             ("tests/test_a.py", "urlopen("): "unittest.mock",
             ("tests/Unit/ATest.php", "curl_exec("): "Mockery"}
    # Act
    bibliotecas = {chave: _uma(tmp_path, _sinal("rede_em_unit", chave[0], evidencia=chave[1]))["biblioteca"]
                   for chave in casos}
    # Assert
    assert bibliotecas == casos


def test_carbon_pela_evidencia_e_nao_pelo_texto_do_manifesto(tmp_path):
    # Arrange: Laravel traz o Carbon sem declarar; carbon-components no package.json não é o Carbon do PHP
    (tmp_path / "composer.json").write_text('{"require": {"laravel/framework": "^11"}}', encoding="utf-8")
    (tmp_path / "package.json").write_text('{"dependencies": {"carbon-components": "^10"}}', encoding="utf-8")
    # Act
    com_carbon = _uma(tmp_path, _sinal("relogio_real", "tests/Unit/ATest.php", evidencia="Carbon::now("))
    sem_carbon = _uma(tmp_path, _sinal("relogio_real", "tests/Unit/BTest.php", evidencia="new DateTime("))
    # Assert
    assert (com_carbon["biblioteca"], com_carbon["pacote"]) == ("Carbon", None)
    assert (sem_carbon["biblioteca"], sem_carbon["instalar"]) == ("symfony/clock", "composer require --dev symfony/clock")


def test_ja_instalada_le_a_dependencia_da_linguagem_e_nao_texto_solto(tmp_path):
    # Arrange
    (tmp_path / "pyproject.toml").write_text('[project]\ndescription = "Builds JSON responses"\n', encoding="utf-8")
    (tmp_path / "composer.json").write_text('{"require-dev": {"fakerphp/faker": "^1"}}', encoding="utf-8")
    (tmp_path / "pom.xml").write_text("<dependency><groupId>org.wiremock</groupId>"
                                      "<artifactId>wiremock</artifactId></dependency>", encoding="utf-8")
    (tmp_path / "tests" / "App.Tests").mkdir(parents=True)
    (tmp_path / "tests" / "App.Tests" / "App.Tests.csproj").write_text(
        '<Project><ItemGroup><PackageReference Include="WireMock.Net" Version="1" /></ItemGroup></Project>',
        encoding="utf-8")
    # Act
    py = _uma(tmp_path, _sinal("rede_em_unit", "tests/test_a.py", evidencia="requests.get("))
    java = _uma(tmp_path, _sinal("rede_em_unit", "src/test/java/ATest.java", evidencia="urlopen("))
    cs = _uma(tmp_path, _sinal("rede_em_unit", "tests/App.Tests/ATests.cs", evidencia="fetch("))
    # Assert
    assert (py["ja_instalada"], java["ja_instalada"], cs["ja_instalada"]) == (False, True, True)


def test_dotnet_aponta_o_csproj_e_java_so_declara(tmp_path):
    # Arrange
    (tmp_path / "tests" / "App.Tests").mkdir(parents=True)
    (tmp_path / "tests" / "App.Tests" / "App.Tests.csproj").write_text("<Project/>", encoding="utf-8")
    # Act
    cs = _uma(tmp_path, _sinal("relogio_real", "tests/App.Tests/ATests.cs", evidencia="DateTime.Now"))
    java = _uma(tmp_path, _sinal("espera_fixa", "src/test/java/ATest.java", evidencia="Thread.sleep("))
    # Assert
    assert cs["instalar"] == "dotnet add tests/App.Tests/App.Tests.csproj package Microsoft.Extensions.TimeProvider.Testing"
    assert (java["biblioteca"], java["instalar"]) == ("Awaitility", None)
    assert 'testImplementation("org.awaitility:awaitility")' in java["declarar"]


def test_e2e_pede_a_ferramenta_do_navegador(tmp_path):
    # Arrange
    suites = {"tests/e2e/a.spec.ts": "e2e"}
    # Act
    espera = _uma(tmp_path, _sinal("espera_fixa", "tests/e2e/a.spec.ts", evidencia="waitForTimeout("), suites)
    relogio = _uma(tmp_path, _sinal("relogio_real", "tests/e2e/a.spec.ts", evidencia="Date.now()"), suites)
    # Assert
    assert (espera["necessidade"], espera["pacote"]) == ("esperar pela condição, não pelo relógio", None)
    assert "toBeVisible()" in espera["uso"]
    assert "page.clock.install" in relogio["uso"] and relogio["pacote"] is None


def test_aleatorio_da_biblioteca_padrao_nao_pede_instalar(tmp_path):
    # Act
    sugestoes = [_uma(tmp_path, _sinal("aleatorio_sem_semente", c, evidencia=e)) for c, e in
                 (("tests/test_a.py", "random.r"), ("tests/Unit/ATest.php", "mt_rand("),
                  ("tests/a.test.ts", "Math.random("), ("tests/test_b.py", "Faker"))]
    # Assert
    assert [s["pacote"] for s in sugestoes] == [None, None, None, None]
    assert [s["uso"].split("(")[0] for s in sugestoes] == ["random.seed", "mt_srand", "vi.spyOn", "Faker.seed"]


def test_espera_fixa_sem_biblioteca_que_resolva_nao_gera_sugestao(tmp_path):
    # Act / Assert
    assert apoio.sugerir(tmp_path, [_sinal("espera_fixa", "tests/test_a.py", evidencia="time.sleep(")]) == []


def test_comando_de_instalacao_segue_o_lockfile(tmp_path):
    # Arrange
    (tmp_path / "bun.lock").write_text("", encoding="utf-8")
    (tmp_path / "poetry.lock").write_text("", encoding="utf-8")
    # Act
    comandos = [apoio.instalar("js", "msw", [tmp_path])[0], apoio.instalar("py", "freezegun", [tmp_path])[0],
                apoio.instalar("php", "symfony/clock", [tmp_path])[0]]
    # Assert
    assert comandos == ["bun add -d msw", "poetry add --group dev freezegun", "composer require --dev symfony/clock"]
