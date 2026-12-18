# tests/test_report_montar.py
import json

import report
from lib import pastas
from test_report_validar import FATOS, achado


def montar(fatos=None, achados=None, data="2026-09-18"):
    corpo = {"versao": 1, "achados": [achado()], "nao_e_problema": []}
    return report.montar(fatos or FATOS, achados or corpo, data)


def test_cabecalho_traz_escopo_stack_e_inventario():
    texto = montar()

    assert texto.startswith("# Saúde dos testes — .\n")
    assert "pytest" in texto and "1 arquivo" in texto and "2 teste" in texto


def test_sem_execucao_cobertura_e_velocidade_ficam_sem_dados():
    texto = montar()

    assert "| Cobertura | ⚪ sem dados |" in texto
    assert "| Velocidade | ⚪ sem dados |" in texto


def test_suite_vermelha_derruba_a_confiabilidade():
    fatos = dict(FATOS, execucao=dict(FATOS["execucao"], rodou=True, verde=False, falhou=3,
                                      duracao_faixa="10-60s"))

    texto = montar(fatos=fatos)

    assert "| Confiabilidade | 🔴" in texto
    assert "3 teste(s) falhando" in texto


def test_achado_de_confianca_alta_vira_secao_propria_com_arquivo_e_linha():
    texto = montar()

    assert "### Confiança alta" in texto
    assert "`tests/unit/test_a.py:3`" in texto
    assert "reativar ou apagar" in texto


def test_confianca_baixa_entra_como_verificar_e_nunca_como_corrigir():
    corpo = {"versao": 1, "achados": [achado(confianca="baixa", sinal=None)], "nao_e_problema": []}

    texto = montar(achados=corpo)

    assert "### Verificar" in texto
    assert "### Confiança baixa" not in texto


def test_o_que_nao_e_problema_aparece_no_fim():
    corpo = {"versao": 1, "achados": [],
             "nao_e_problema": [{"caminho": "tests/unit/test_a.py", "motivo": "convenção do time"}]}

    texto = montar(achados=corpo)

    assert "## O que não é problema" in texto and "convenção do time" in texto


def test_texto_do_agente_vira_uma_linha_so():
    corpo = {"versao": 1, "achados": [achado(problema="linha um\n## título falso\nlinha dois")],
             "nao_e_problema": []}

    texto = montar(achados=corpo)

    assert "linha um ## título falso linha dois" in texto
    assert not any(linha.startswith("#") for linha in texto.splitlines()
                   if "título falso" in linha), "texto do agente não pode virar seção do relatório"


def test_relatorio_e_deterministico():
    """Restrição 4: a ordem em que o agente escreveu os achados não pode mudar o relatório."""
    um = achado(linha=1, caminho="tests/unit/test_a.py", regra="a", confianca="media", sinal=None)
    dois = achado(linha=2, caminho="tests/unit/test_a.py", regra="b", confianca="media", sinal=None)

    direto = montar(achados={"versao": 1, "achados": [um, dois], "nao_e_problema": []})
    invertido = montar(achados={"versao": 1, "achados": [dois, um], "nao_e_problema": []})

    assert direto == invertido
    assert direto.index("regra: a" if "regra: a" in direto else "*(a,") < \
        direto.index("*(b,"), "a ordem impressa é por arquivo e linha, não pela ordem de escrita"


def test_main_recusa_achados_invalidos_com_exit_3(repo, capsys, monkeypatch):
    pastas.criar(repo.path)
    pastas.fatos(repo.path).write_text(json.dumps(dict(FATOS, repo=dict(FATOS["repo"],
        toplevel=str(repo.path), branch="master"))), encoding="utf-8")
    pastas.achados(repo.path).write_text(json.dumps({"versao": 1, "achados": [achado(dimensao="x")],
                                                     "nao_e_problema": []}), encoding="utf-8")

    codigo = report.main(["--repo", str(repo.path), "--data", "2026-09-18"])

    assert codigo == 3
    assert "dimensao" in capsys.readouterr().err
    assert not (repo.path / "test-health-report.md").exists()


def test_main_recusa_fatos_de_outra_branch_com_exit_2(repo, capsys):
    pastas.criar(repo.path)
    pastas.fatos(repo.path).write_text(json.dumps(dict(FATOS, repo=dict(FATOS["repo"],
        toplevel=str(repo.path), branch="outra"))), encoding="utf-8")
    pastas.achados(repo.path).write_text(json.dumps({"versao": 1, "achados": [], "nao_e_problema": []}),
                                         encoding="utf-8")

    codigo = report.main(["--repo", str(repo.path)])

    assert codigo == 2
    assert "outra" in capsys.readouterr().err


def test_regra_do_agente_nao_cria_secao_nem_tabela():
    corpo = {"versao": 1, "achados": [achado(regra="x\n\n## Seção falsa\n\n| a | b |")],
             "nao_e_problema": []}

    texto = montar(achados=corpo)

    assert not any(linha.startswith(("#", "|")) for linha in texto.splitlines()
                   if "Seção falsa" in linha)


def test_cobertura_baixa_nao_sai_verde():
    fatos = dict(FATOS,
                 execucao=dict(FATOS["execucao"], rodou=True, verde=True, duracao_faixa="1-10s"),
                 cobertura={"disponivel": True, "ferramenta": "pytest",
                            "por_arquivo": [{"caminho": "src/a.py", "linhas_pct": 3, "ramos_pct": 0}]})

    texto = montar(fatos=fatos)

    assert "| Cobertura | 🔴" in texto and "3%" in texto


def test_timeout_nao_vira_sem_dados_por_falta_de_autorizacao():
    fatos = dict(FATOS, execucao=dict(FATOS["execucao"], rodou=True, timeout=True, verde=None))

    texto = montar(fatos=fatos)

    assert "a execução não foi autorizada" not in texto
    assert "| Velocidade | 🔴" in texto


def test_teste_lento_tira_a_velocidade_do_verde():
    fatos = dict(FATOS, execucao=dict(FATOS["execucao"], rodou=True, verde=True,
                                      duracao_faixa="1-10s",
                                      lentos=[{"teste": "test_x", "faixa": "1-10s"}]))

    texto = montar(fatos=fatos)

    assert "| Velocidade | 🟡" in texto


def test_fatos_sem_as_chaves_esperadas_sai_com_dois(repo, capsys):
    pastas.criar(repo.path)
    pastas.fatos(repo.path).write_text(json.dumps({"versao": 1, "sinais": []}), encoding="utf-8")
    pastas.achados(repo.path).write_text(json.dumps({"versao": 1, "achados": [], "nao_e_problema": []}),
                                         encoding="utf-8")

    assert report.main(["--repo", str(repo.path)]) == 2
    assert "ilegível" in capsys.readouterr().err


def test_em_monorepo_o_relatorio_nao_vai_nem_para_o_pacote_nem_para_a_raiz(repo):
    (repo.path / "packages/api/tests/unit").mkdir(parents=True)
    (repo.path / "packages/api/tests/unit/test_a.py").write_text("def test_a():\n    assert 1\n",
                                                                 encoding="utf-8")
    fatos = dict(FATOS, repo=dict(FATOS["repo"], toplevel=str(repo.path), branch="master"),
                 escopo={"tipo": "pacote", "raiz": "packages/api"})
    pastas.criar(repo.path)
    pastas.fatos(repo.path).write_text(json.dumps(fatos), encoding="utf-8")
    pastas.achados(repo.path).write_text(json.dumps({"versao": 1,
        "achados": [achado(linha=1, confianca="media", sinal=None)], "nao_e_problema": []}),
        encoding="utf-8")

    assert report.main(["--repo", str(repo.path), "--data", "2026-09-18"]) == 0
    assert (pastas.base(repo.path) / "test-health-report.md").exists()
    assert not (repo.path / "packages/api/test-health-report.md").exists()
    assert not (repo.path / "test-health-report.md").exists()


def _fatos_e_achados(raiz):
    pastas.criar(raiz)
    pastas.fatos(raiz).write_text(json.dumps(dict(FATOS, repo=dict(FATOS["repo"],
        toplevel=str(raiz), branch="master"))), encoding="utf-8")
    pastas.achados(raiz).write_text(json.dumps({"versao": 1, "achados": [], "nao_e_problema": []}),
                                    encoding="utf-8")


def test_relatorio_vai_para_a_pasta_de_trabalho_e_o_projeto_fica_limpo(repo):
    # Act
    destino, avisos = report.gravar(repo.path, repo.path, "# Saúde dos testes — .\n")
    # Assert
    assert destino == pastas.base(repo.path) / "test-health-report.md"
    assert destino.read_text(encoding="utf-8").startswith("# Saúde dos testes")
    assert not (repo.path / "test-health-report.md").exists()
    assert repo.git("status", "--porcelain").strip() == ""
    exclude = repo.path / ".git" / "info" / "exclude"
    assert not exclude.exists() or "test-health-report" not in exclude.read_text(encoding="utf-8")
    assert avisos == []


def test_fora_do_git_o_relatorio_tambem_fica_fora_do_projeto(tmp_path):
    # Arrange
    projeto = tmp_path / "skill"
    projeto.mkdir()
    # Act
    destino, _ = report.gravar(projeto, projeto, "x\n")
    # Assert
    assert destino == pastas.base(projeto) / "test-health-report.md"
    assert not destino.is_relative_to(projeto)
    assert list(projeto.iterdir()) == []


def test_relatorio_antigo_na_raiz_gera_aviso_e_fica_intacto(repo):
    # Arrange
    antigo = repo.path / "test-health-report.md"
    antigo.write_text("antigo\n", encoding="utf-8")
    # Act
    _, avisos = report.gravar(repo.path, repo.path, "novo\n")
    # Assert
    assert antigo.read_text(encoding="utf-8") == "antigo\n"
    assert avisos == [f"relatório antigo em {antigo}: pode apagar, o novo fica na pasta de trabalho"]


def test_relatorio_recusa_escrever_atraves_de_link_simbolico(repo, tmp_path):
    # Arrange
    fora = tmp_path / "fora.txt"
    fora.write_text("não pode ser sobrescrito\n", encoding="utf-8")
    _fatos_e_achados(repo.path)
    (pastas.base(repo.path) / "test-health-report.md").symlink_to(fora)
    # Act
    codigo = report.main(["--repo", str(repo.path), "--data", "2026-09-18"])
    # Assert
    assert codigo == 2
    assert fora.read_text(encoding="utf-8") == "não pode ser sobrescrito\n"


def test_pasta_de_trabalho_sem_permissao_sai_com_dois_e_mensagem(repo, capsys):
    # Arrange
    _fatos_e_achados(repo.path)
    pastas.base(repo.path).chmod(0o555)
    # Act
    try:
        codigo = report.main(["--repo", str(repo.path), "--data", "2026-09-18"])
    finally:
        pastas.base(repo.path).chmod(0o755)
    # Assert
    assert codigo == 2
    assert "não consegui gravar o relatório" in capsys.readouterr().err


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


def test_relatorio_de_varios_escopos_tem_a_secao_por_pacote():
    # Arrange
    nao_rodou = {"rodou": False, "verde": None, "timeout": False, "passou": 0, "falhou": 0}
    vermelha = {"rodou": True, "verde": False, "timeout": False, "passou": 3, "falhou": 1}
    fatos = dict(FATOS, escopo={"tipo": "varios", "raiz": ".", "raizes": ["api", "web"]},
                 escopos=[{"raiz": "api", "arquivos": 2, "testes": 5, "por_suite": {"unit": 5}, "execucao": nao_rodou},
                          {"raiz": "web", "arquivos": 1, "testes": 4, "por_suite": {"e2e": 4}, "execucao": vermelha}])
    # Act
    texto = report.montar(fatos, {"versao": 1, "achados": [], "nao_e_problema": []}, "2026-12-18")
    # Assert
    assert texto.startswith("# Saúde dos testes — api, web\n")
    assert "| `api` | 2 | 5 | unit 5 | não executada |" in texto
    assert "| `web` | 1 | 4 | e2e 4 | VERMELHA: 3 passaram, 1 falharam |" in texto


def _apoio():
    return [{"necessidade": "congelar o relógio", "regra": "relogio_real", "biblioteca": "freezegun",
             "pacote": "freezegun", "uso": '@freeze_time("2026-01-01")', "ja_instalada": False,
             "instalar": "pip install freezegun", "declarar": None, "sinais": 2, "exemplo": "tests/test_a.py:4"},
            {"necessidade": "simular a rede", "regra": "rede_em_unit", "biblioteca": "net/http/httptest",
             "pacote": None, "uso": "srv := httptest.NewServer(handler)", "ja_instalada": False,
             "instalar": None, "declarar": None, "sinais": 1, "exemplo": "pedido_test.go:9"},
            {"necessidade": "trocar a espera fixa por tempo falso", "regra": "espera_fixa", "biblioteca": "Awaitility",
             "pacote": "org.awaitility:awaitility", "uso": "await()", "ja_instalada": False, "instalar": None,
             "declarar": 'testImplementation("org.awaitility:awaitility")', "sinais": 1, "exemplo": "ATest.java:3"}]


def test_relatorio_lista_as_bibliotecas_dos_achados_confirmados():
    # Arrange
    achados = {"versao": 1, "nao_e_problema": [], "achados": [
        achado(regra="relogio_real", sinal="relogio_real"), achado(regra="x", sinal="rede_em_unit"),
        achado(regra="espera_fixa", sinal=None)]}
    # Act
    texto = report.montar(dict(FATOS, apoio=_apoio()), achados, "2026-12-18")
    # Assert
    assert "## Bibliotecas de apoio" in texto and "Nada foi instalado" in texto
    assert ('- **congelar o relógio** (2 sinal(is), ex.: `tests/test_a.py:4`): freezegun, '
            '`@freeze_time("2026-01-01")` · instalar: `pip install freezegun`') in texto
    assert "httptest.NewServer(handler)` · não precisa instalar" in texto
    assert 'declarar no build: `testImplementation("org.awaitility:awaitility")`' in texto


def test_biblioteca_sem_achado_confirmado_nao_aparece():
    # Arrange: o agente descartou o sinal; sem achado da regra, não há o que resolver
    achados = {"versao": 1, "achados": [], "nao_e_problema": [{"caminho": "tests/test_a.py", "motivo": "teste de hora"}]}
    # Act
    texto = report.montar(dict(FATOS, apoio=_apoio()), achados, "2026-12-18")
    # Assert
    assert "## Bibliotecas de apoio" not in texto

