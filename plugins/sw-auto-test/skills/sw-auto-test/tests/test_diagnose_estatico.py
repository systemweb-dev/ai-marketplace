# tests/test_diagnose_estatico.py
import json

import diagnose
from lib import pastas
from projeto import projeto_phpunit, projeto_pytest, projeto_vitest
from runners import chamadas, instalar


def rodar(repo, *args):
    return diagnose.main(["--repo", str(repo.path), *args])


def test_grava_fatos_com_repositorio_branch_e_head(repo, capsys):
    projeto_pytest(repo)

    assert rodar(repo) == 0
    fatos = json.loads(pastas.fatos(repo.path).read_text(encoding="utf-8"))

    assert fatos["versao"] == 1
    assert fatos["repo"]["branch"] == "master"
    assert len(fatos["repo"]["head"]) == 40
    assert fatos["execucao"]["rodou"] is False
    assert fatos["cobertura"]["disponivel"] is False


def test_detecta_a_stack_e_o_runner(repo):
    projeto_vitest(repo)
    rodar(repo)
    fatos = json.loads(pastas.fatos(repo.path).read_text(encoding="utf-8"))

    assert [(s["linguagem"], s["runner"], s["nativo"]) for s in fatos["stacks"]] == [("js", "vitest", True)]


def test_sinais_entram_nos_fatos_com_caminho_relativo(repo):
    projeto_pytest(repo)
    rodar(repo)
    fatos = json.loads(pastas.fatos(repo.path).read_text(encoding="utf-8"))

    regras = {s["regra"] for s in fatos["sinais"]}
    assert "marcado_para_pular" in regras
    assert all(not s["caminho"].startswith("/") for s in fatos["sinais"])
    assert "tests/unit/test_problemas.py" in fatos["suspeitos"]


def test_sem_executar_nenhum_runner_e_chamado(repo, tmp_path, monkeypatch):
    """Restrição verificável 2: nada executa sem aprovação."""
    projeto_pytest(repo)
    registros = [instalar(tmp_path, monkeypatch, nome, {"__padrao__": ("", None, None, 0)})
                 for nome in ("pytest", "vitest", "jest", "phpunit")]

    rodar(repo)

    assert [chamadas(r) for r in registros] == [[], [], [], []]


def test_projeto_sem_teste_nenhum_avisa_e_nao_grava_fatos(repo, capsys):
    codigo = rodar(repo)

    assert codigo == 2
    assert "nenhum arquivo de teste" in capsys.readouterr().err.lower()
    assert not pastas.fatos(repo.path).exists()


def test_repo_inexistente_para_com_mensagem(tmp_path, capsys):
    codigo = diagnose.main(["--repo", str(tmp_path / "nao-existe")])

    assert codigo == 2
    assert "não existe" in capsys.readouterr().err


def test_residuo_de_backup_e_restaurado_antes_de_qualquer_coisa(repo, capsys):
    projeto_pytest(repo)
    from lib import backup
    backup.guardar(repo.path, "src/calculadora.py")
    (repo.path / "src/calculadora.py").write_text("QUEBRADO\n", encoding="utf-8")

    rodar(repo)

    assert (repo.path / "src/calculadora.py").read_text(encoding="utf-8").startswith("def somar")
    assert "restaurado" in capsys.readouterr().out


def test_escopo_fora_da_raiz_para_com_mensagem(repo, capsys):
    codigo = diagnose.main(["--repo", str(repo.path), "--escopo", "../.."])

    assert codigo == 2
    assert "dentro" in capsys.readouterr().err


def test_fatos_trazem_a_origem_do_tipo_e_a_organizacao(repo):
    # Arrange
    repo.escrever({
        "tests/test_calc.py": "def test_soma():\n    assert 1 + 1 == 2\n",
        "tests/test_api.py": "def test_api():\n    assert TestClient(app).get('/').status_code == 200\n",
    })
    repo.commit("chore: testes")
    # Act
    assert rodar(repo) == 0
    fatos = json.loads(pastas.fatos(repo.path).read_text(encoding="utf-8"))
    # Assert
    assert {a["caminho"]: a["origem"] for a in fatos["inventario"]["lista"]} == {
        "tests/test_api.py": "conteudo", "tests/test_calc.py": "padrao"}
    assert [(s["caminho"], s["destino"]) for s in fatos["inventario"]["organizacao"]] == [
        ("tests/test_api.py", "tests/integration"), ("tests/test_calc.py", "tests/unit")]


def _dois_pacotes(repo):
    repo.escrever({
        "api/pyproject.toml": "[tool.pytest.ini_options]\ntestpaths = ['tests']\n",
        "api/tests/test_a.py": "def test_a():\n    assert 1\n",
        "web/pyproject.toml": "[tool.pytest.ini_options]\ntestpaths = ['tests']\n",
        "web/tests/test_b.py": "import time\n\ndef test_b():\n    time.sleep(1)\n    assert 1\n",
    })
    repo.commit("chore: dois pacotes")


def test_varios_escopos_viram_um_fatos_so(repo):
    # Arrange
    _dois_pacotes(repo)
    # Act
    codigo = rodar(repo, "--escopo", "api", "--escopo", "web", "--escopo", "api/")
    # Assert
    assert codigo == 0
    fatos = json.loads(pastas.fatos(repo.path).read_text(encoding="utf-8"))
    assert fatos["escopo"] == {"tipo": "varios", "raiz": ".", "raizes": ["api", "web"]}
    assert [a["caminho"] for a in fatos["inventario"]["lista"]] == ["api/tests/test_a.py", "web/tests/test_b.py"]
    assert [(s["regra"], s["caminho"]) for s in fatos["sinais"]] == [("espera_fixa", "web/tests/test_b.py")]
    assert [e["raiz"] for e in fatos["escopos"]] == ["api", "web"]


def test_um_escopo_so_nao_ganha_escopos(repo):
    # Arrange
    _dois_pacotes(repo)
    # Act
    assert rodar(repo, "--escopo", "api") == 0
    # Assert
    fatos = json.loads(pastas.fatos(repo.path).read_text(encoding="utf-8"))
    assert "escopos" not in fatos
    assert fatos["escopo"] == {"tipo": "pacote", "raiz": "api"}


def test_pacotes_lista_e_sai_sem_gravar_fatos(repo, capsys):
    # Arrange
    _dois_pacotes(repo)
    # Act
    codigo = rodar(repo, "--pacotes")
    # Assert
    assert codigo == 0
    assert capsys.readouterr().out.splitlines() == [
        "api\tpyproject.toml\t1 arquivo(s) · 1 teste(s)", "web\tpyproject.toml\t1 arquivo(s) · 1 teste(s)"]
    assert not pastas.fatos(repo.path).exists()


def test_escopo_dentro_de_outro_da_rodada_e_descartado_com_aviso(repo, capsys):
    # Arrange
    _dois_pacotes(repo)
    # Act
    codigo = rodar(repo, "--escopo", "api", "--escopo", "api/tests")
    # Assert
    assert codigo == 0
    fatos = json.loads(pastas.fatos(repo.path).read_text(encoding="utf-8"))
    assert fatos["escopo"] == {"tipo": "pacote", "raiz": "api"}
    assert "api/tests já está dentro de api" in capsys.readouterr().out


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
