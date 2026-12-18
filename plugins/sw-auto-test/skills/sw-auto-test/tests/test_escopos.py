# tests/test_escopos.py
from lib import escopos


def test_pacotes_acha_as_pastas_com_manifesto_e_teste(repo):
    # Arrange
    repo.escrever({
        "api/pyproject.toml": "[project]\nname = 'api'\n",
        "api/tests/test_a.py": "def test_a():\n    assert 1\n",
        "web/package.json": "{}\n",
        "web/src/soma.test.ts": "it('soma', () => { expect(1).toBe(1) })\n",
        "docs/package.json": "{}\n",
        "web/node_modules/lib/package.json": "{}\n",
        "web/node_modules/lib/x.test.js": "it('x', () => {})\n",
        "tests/test_raiz.py": "def test_r():\n    assert 1\n",
    })
    # Act
    achados = escopos.pacotes(repo.path)
    # Assert
    assert achados == [{"raiz": "api", "manifesto": "pyproject.toml", "arquivos": 1, "testes": 1},
                       {"raiz": "web", "manifesto": "package.json", "arquivos": 1, "testes": 1}]


def _fatos(caminho, execucao):
    return {"versao": 1, "repo": {"toplevel": "/r", "branch": "master", "head": "h"},
            "escopo": {"tipo": "pacote", "raiz": "x"},
            "stacks": [{"linguagem": "python", "runner": "pytest", "nativo": True, "config": None}],
            "ambiente": {"banco": []},
            "inventario": {"arquivos": 1, "testes": 2, "por_suite": {"unit": 2},
                           "lista": [{"caminho": caminho, "testes": 2, "suite": "unit", "origem": "padrao",
                                      "motivo": "m"}],
                           "organizacao": [{"caminho": caminho, "suite": "unit", "destino": "tests/unit",
                                            "motivo": "m"}]},
            "execucao": execucao,
            "cobertura": {"disponivel": False, "ferramenta": None, "por_arquivo": []},
            "sinais": [{"regra": "espera_fixa", "caminho": caminho, "linha": 3, "evidencia": "sleep(", "teste": "t"},
                       {"regra": "execucao_estourou", "caminho": ".", "linha": 1, "evidencia": "e", "teste": ""}],
            "suspeitos": [caminho]}


def _execucao(verde, passou, faixa, rodou=True):
    return {"rodou": rodou, "comando": "pytest" if rodou else None, "verde": verde, "timeout": False,
            "passou": passou, "falhou": 0 if verde else 1, "pulado": 0, "duracao_faixa": faixa,
            "lentos": [{"teste": "t_lento", "faixa": faixa}] if rodou else []}


def test_juntar_prefixa_os_caminhos_e_soma_a_execucao():
    # Arrange
    a = _fatos("tests/test_a.py", _execucao(True, 2, "<1s"))
    b = _fatos("tests/test_b.py", _execucao(False, 3, "10-60s"))
    # Act
    junto = escopos.juntar([a, b], ["api", "web"])
    # Assert
    assert junto["escopo"] == {"tipo": "varios", "raiz": ".", "raizes": ["api", "web"]}
    assert [i["caminho"] for i in junto["inventario"]["lista"]] == ["api/tests/test_a.py", "web/tests/test_b.py"]
    assert [o["destino"] for o in junto["inventario"]["organizacao"]] == ["api/tests/unit", "web/tests/unit"]
    assert [s["caminho"] for s in junto["sinais"]] == ["api/tests/test_a.py", "api", "web/tests/test_b.py", "web"]
    assert junto["suspeitos"] == ["api/tests/test_a.py", "web/tests/test_b.py"]
    assert (junto["inventario"]["testes"], junto["inventario"]["por_suite"]) == (4, {"unit": 4})
    assert (junto["execucao"]["passou"], junto["execucao"]["falhou"]) == (5, 1)
    assert junto["execucao"]["verde"] is False
    assert junto["execucao"]["duracao_faixa"] == "10-60s"
    assert [lento["escopo"] for lento in junto["execucao"]["lentos"]] == ["api", "web"]
    assert [e["raiz"] for e in junto["escopos"]] == ["api", "web"]


def test_verde_so_quando_todas_que_rodaram_sao_verdes_e_sem_leitura_contamina():
    # Arrange
    verdes = [_fatos("a.py", _execucao(True, 1, "<1s")), _fatos("b.py", _execucao(True, 1, "<1s"))]
    sem_leitura = [_fatos("a.py", _execucao(True, 1, "<1s")), _fatos("b.py", _execucao(None, 0, None))]
    nada = [_fatos("a.py", _execucao(None, 0, None, rodou=False)), _fatos("b.py", _execucao(None, 0, None, rodou=False))]
    # Act
    resultados = [escopos.juntar(p, ["a", "b"])["execucao"]["verde"] for p in (verdes, sem_leitura, nada)]
    # Assert
    assert resultados == [True, None, None]


def test_pacote_dentro_de_pacote_nao_aparece_de_novo(repo):
    # Arrange
    repo.escrever({
        "app/package.json": "{}\n",
        "app/src/a.test.js": "it('a', () => { expect(1).toBe(1) })\n",
        "app/android/build.gradle": "\n",
        "app/android/src/test/java/ATest.java": "class ATest {\n  @Test\n  void a() { assertTrue(true); }\n}\n",
    })
    # Act
    achados = escopos.pacotes(repo.path)
    # Assert
    assert [(p["raiz"], p["arquivos"]) for p in achados] == [("app", 2)]
