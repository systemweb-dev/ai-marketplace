# tests/test_invasao_em_aberto.py
"""A possível invasão fica aberta até o dono resolver: coleta de verdade, rodada após rodada."""
import json

import pytest

import collect
import configurar
from lib import aceites, historico, logins

IP = "203.0.113.7"
SUSPEITA = {"regra": "entrada_suspeita", "severidade": "critical", "alvo": "banco-01", "objeto": f"{IP} em 2026-12-01T03:12:00Z",
            "quem": f"{IP}, com a conta root", "aconteceu": "6 senhas erradas e depois uma certa"}
SENHA = {"regra": "senha_sob_ataque", "severidade": "medium", "alvo": "banco-01", "objeto": "banco-01", "quem": IP,
         "aconteceu": "9 tentativas em 7 dias"}


@pytest.fixture
def rodar(tmp_path):
    (tmp_path / "default.toml").write_text('[relatorio]\npasta = "docs/infra"\n[historico]\ncomparar_com_anterior = true\n',
                                           encoding="utf-8")
    (tmp_path / "alvos.toml").write_text('[[alvo]]\nnome = "banco-01"\ntipo = "host"\nssh_destino = "root@banco-01"\n'
                                         '[[alvo]]\nnome = "outro"\ntipo = "host"\nssh_destino = "root@outro"\n', encoding="utf-8")
    (tmp_path / "config.toml").write_text('alvos = ["banco-01", "outro"]\n', encoding="utf-8")

    def rodada(dia, achados=(), lido=True, responde=True, confirmar="banco-01", aceita="nao"):
        def coletor(alvo, contexto):
            fatos = {"logins": {"lido": lido, "motivo": "x", "aceita_senha": aceita}} if responde else {}
            return {"saude": "🟢" if responde else "sem dados", "fatos": fatos, "componentes": [],
                    "achados": [dict(a) for a in achados], "nao_coletado": []}
        pasta = tmp_path / "saida" / f"2026-12-{dia:02d}_1000"
        codigo = collect.main(["--padrao", str(tmp_path / "default.toml"), "--infra", str(tmp_path / "alvos.toml"),
                               "--projeto", str(tmp_path / "config.toml"), "--out", str(pasta),
                               "--at", f"2026-12-{dia:02d}T10:00:00Z", "--confirmar", confirmar], coletores={"host": coletor})
        assert codigo == 0
        relatorio = json.loads((pasta / "report.json").read_text(encoding="utf-8"))
        return relatorio, next(a for a in relatorio["alvos"] if a["nome"] == "banco-01")

    rodada.projeto = tmp_path / "config.toml"
    return rodada


def abertas(alvo):
    return [a["objeto"] for a in alvo["achados"] if a["regra"] == "entrada_suspeita"]


@pytest.mark.parametrize("depois", [{}, {"lido": False}, {"responde": False}, {"confirmar": "outro"}],
                         ids=["fora-da-janela", "sem-prova", "servidor-mudo", "nao-confirmado"])
def test_continua_aberta_em_duas_rodadas_seguintes(rodar, depois):
    rodar(2, [SUSPEITA])
    rodar(12, **depois)
    relatorio, alvo = rodar(22, **depois)

    assert abertas(alvo) == [SUSPEITA["objeto"]]
    assert alvo["saude"] == "🔴"


def test_a_mesma_entrada_nao_aparece_duas_vezes(rodar):
    rodar(2, [SUSPEITA])

    assert abertas(rodar(4, [SUSPEITA])[1]) == [SUSPEITA["objeto"]]


def test_era_eu_vale_para_sempre_e_so_para_aquela_entrada(rodar, capsys):
    rodar(2, [SUSPEITA])
    codigo = configurar.main(["aceitar", "--projeto", str(rodar.projeto), "--alvo", "banco-01", "--regra", "entrada_suspeita",
                              "--objeto", SUSPEITA["objeto"], "--motivo", "era eu"])
    assert codigo == 0 and "definitivo" in capsys.readouterr().out

    _, alvo = rodar(3)
    relatorio, depois = rodar(28, [dict(SUSPEITA, objeto=f"{IP} em 2026-12-27T01:00:00Z")])

    assert abertas(alvo) == []
    assert abertas(depois) == [f"{IP} em 2026-12-27T01:00:00Z"]
    [aceite] = relatorio["aceites"]
    assert "revisar_em" not in aceite and (aceite["vencido"], aceite["obsoleto"]) == (False, False)


def test_aceite_sem_objeto_e_recusado(rodar, capsys):
    antes = rodar.projeto.read_text(encoding="utf-8")

    codigo = configurar.main(["aceitar", "--projeto", str(rodar.projeto), "--alvo", "banco-01", "--regra", "entrada_suspeita",
                              "--motivo", "era eu"])

    assert codigo == 2 and "--objeto" in capsys.readouterr().err
    assert rodar.projeto.read_text(encoding="utf-8") == antes


@pytest.mark.parametrize("lido, aceita, resolvidos", [(True, "nao", 1), (False, "nao", 0), (True, "nao_sei", 0)])
def test_senha_aberta_so_e_resolvida_com_a_senha_fechada_confirmada(rodar, lido, aceita, resolvidos):
    rodar(2, [SENHA])

    relatorio, _ = rodar(3, lido=lido, aceita=aceita)

    assert len(relatorio["historico"]["resolvidos"]) == resolvidos


def test_sem_rodada_anterior_nao_ha_o_que_trazer(tmp_path):
    alvos = [{"nome": "banco-01", "tipo": "host", "achados": []}]

    historico.trazer_entradas_abertas(tmp_path / "nova" / "2026-12-01_1000", alvos)

    assert alvos[0]["achados"] == []


def test_ataque_novo_aparece_mesmo_com_o_anterior_ja_aceito_na_mesma_janela(rodar):
    def registro(*ataques):
        return logins.ler("\n".join(f"{t + n}.0 m sshd[{n}]: " + (
            f"Failed password for root from {IP} port 1 ssh2" if n < 5 else f"Accepted password for root from {IP} port 1 ssh2")
            for t in ataques for n in range(6)))
    def achados(*ataques):
        return logins.achados("banco-01", logins.contar(registro(*ataques)), "nao")
    t1, t2 = 1_796_900_000, 1_797_100_000
    [primeira] = achados(t1)
    rodar(10, [primeira])
    assert configurar.main(["aceitar", "--projeto", str(rodar.projeto), "--alvo", "banco-01", "--regra", "entrada_suspeita",
                            "--objeto", primeira["objeto"], "--motivo", "era eu"]) == 0

    rodar(13, achados(t1, t2))
    _, alvo = rodar(28)

    assert abertas(alvo) == [f"{IP} em {logins.carimbo(t2 + 5)}"]


def test_aceite_escrito_a_mao_sem_objeto_para_a_auditoria():
    with pytest.raises(ValueError, match="sem objeto"):
        aceites.aplicar([], [{"alvo": "banco-01", "regra": "entrada_suspeita", "motivo": "x"}], "2026-12-30")


def test_refazer_a_rodada_na_mesma_pasta_nao_apaga_a_pendencia(rodar):
    rodar(2, [SUSPEITA])

    assert abertas(rodar(2, responde=False)[1]) == [SUSPEITA["objeto"]]


def test_rodada_que_nao_leu_nem_trouxe_nada_nao_encerra_a_busca(tmp_path):
    def gravar(pasta, alvo):
        (tmp_path / pasta).mkdir()
        (tmp_path / pasta / "report.json").write_text(json.dumps({"schema_version": 3, "alvos": [alvo]}), encoding="utf-8")
    gravar("2026-12-01_1000", {"nome": "banco-01", "achados": [SUSPEITA]})
    gravar("2026-12-02_1000", {"nome": "banco-01", "achados": [], "fatos": {"logins": {"lido": False}}})
    alvos = [{"nome": "banco-01", "tipo": "host", "achados": []}]

    historico.trazer_entradas_abertas(tmp_path / "2026-12-03_1000", alvos)

    assert abertas(alvos[0]) == [SUSPEITA["objeto"]]
