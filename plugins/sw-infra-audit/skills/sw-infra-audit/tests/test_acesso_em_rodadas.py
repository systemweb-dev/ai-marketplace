# tests/test_acesso_em_rodadas.py
"""Rodada após rodada, com a coleta de verdade: a novidade fica até o dono responder ou o item sumir."""
import copy
import json

import pytest

import build_report as br
import collect
import configurar
from lib import aceites, acesso_novo as an
from tests.test_parte_invasao import LIDO

CHAVE = {"k1": {"nome": "ana@casa", "valor": ""}}
INTRUSA = {**CHAVE, "k2": {"nome": "volta", "valor": ""}}


@pytest.fixture
def rodar(tmp_path):
    (tmp_path / "default.toml").write_text('[relatorio]\npasta = "docs/infra"\n[historico]\ncomparar_com_anterior = true\n', encoding="utf-8")
    (tmp_path / "alvos.toml").write_text('[[alvo]]\nnome = "srv"\ntipo = "host"\nssh_destino = "root@srv"\n'
                                         '[[alvo]]\nnome = "outro"\ntipo = "host"\nssh_destino = "root@outro"\n', encoding="utf-8")
    (tmp_path / "config.toml").write_text('alvos = ["srv", "outro"]\n', encoding="utf-8")

    def rodada(dia, chaves=(), lido="sim", confirmar="srv", hora="10", **fontes):
        fontes = {"chaves": {"root": an.escopo(lido, None if lido == "sim" else "x", copy.deepcopy(dict(chaves)))}, **fontes}

        def coletor(alvo, contexto):
            acesso = {"maquina": "m", "faltas": [], "contas": ["root"], "fontes": copy.deepcopy(fontes)}
            return {"saude": "🟢", "fatos": {"logins": LIDO, "acesso_novo": acesso}, "componentes": [], "achados": [], "nao_coletado": []}
        pasta = tmp_path / "saida" / f"2026-12-{dia:02d}_1000"
        assert collect.main(["--padrao", str(tmp_path / "default.toml"), "--infra", str(tmp_path / "alvos.toml"),
                             "--projeto", str(tmp_path / "config.toml"), "--out", str(pasta), "--at", f"2026-12-{dia:02d}T{hora}:00:00Z",
                             "--confirmar", confirmar], coletores={"host": coletor}) == 0
        relatorio = json.loads((pasta / "report.json").read_text(encoding="utf-8"))
        return relatorio, next(a for a in relatorio["alvos"] if a["nome"] == "srv")

    def aceitar(achado):
        return configurar.main(["aceitar", "--projeto", str(tmp_path / "config.toml"), "--alvo", "srv", "--regra", achado["regra"],
                                "--objeto", achado["objeto"], "--motivo", "fui eu"])

    rodada.aceitar, rodada.projeto = aceitar, tmp_path / "config.toml"
    return rodada


def regras(alvo):
    return [a["regra"] for a in alvo["achados"]]


def test_estreia_pede_para_conferir_ate_o_dono_responder(rodar):
    _, alvo = rodar(1, CHAVE)
    assert regras(alvo) == ["acesso_inicial"] and alvo["saude"] == "🟢"
    assert regras(rodar(2, CHAVE)[1]) == ["acesso_inicial"]

    assert rodar.aceitar(alvo["achados"][0]) == 0
    assert regras(rodar(3, CHAVE)[1]) == []


@pytest.mark.parametrize("depois", [{"chaves": INTRUSA}, {"lido": "nao"}, {"confirmar": "outro"}], ids=["igual", "nao-lido", "fora"])
def test_chave_nova_continua_aberta(rodar, depois):
    rodar.aceitar(rodar(1, CHAVE)[1]["achados"][0])
    [nova] = rodar(2, INTRUSA)[1]["achados"]
    rodar(3, **depois)
    _, alvo = rodar(4, **depois)

    assert nova["regra"] == "chave_nova" and "01/12/2026" in nova["aconteceu"] and "02/12/2026" in nova["aconteceu"]
    assert [a["objeto"] for a in alvo["achados"]] == [nova["objeto"]]


def test_fui_eu_vale_para_sempre_e_a_chave_que_volta_avisa_de_novo(rodar):
    rodar.aceitar(rodar(1, CHAVE)[1]["achados"][0])
    rodar.aceitar(rodar(2, INTRUSA)[1]["achados"][0])

    relatorio, alvo = rodar(3, INTRUSA)
    assert regras(alvo) == [] and not any(a.get("obsoleto") for a in relatorio["aceites"])
    rodar(4, CHAVE)
    assert regras(rodar(5, INTRUSA)[1]) == ["chave_nova"]


def test_refazer_a_mesma_pasta_nao_perde_nem_repete(rodar):
    rodar.aceitar(rodar(1, CHAVE)[1]["achados"][0])
    [nova] = rodar(2, INTRUSA)[1]["achados"]
    assert [a["objeto"] for a in rodar(2, INTRUSA, hora="12")[1]["achados"]] == [nova["objeto"]]

    rodar.aceitar(nova)
    rodar(2, INTRUSA, hora="13")
    assert regras(rodar(2, INTRUSA, hora="14")[1]) == []


def test_aceita_ou_sumida_nao_sai_como_resolvida(rodar):
    rodar.aceitar(rodar(1, CHAVE)[1]["achados"][0])
    rodar.aceitar(rodar(2, INTRUSA)[1]["achados"][0])

    assert rodar(3, INTRUSA)[0]["historico"]["resolvidos"] == []


def test_aceite_sem_objeto_e_recusado(rodar, capsys):
    assert configurar.main(["aceitar", "--projeto", str(rodar.projeto), "--alvo", "srv", "--regra", "chave_nova", "--motivo", "x"]) != 0
    assert "--objeto" in capsys.readouterr().err


def test_aceite_escrito_a_mao_sem_objeto_para_a_auditoria():
    with pytest.raises(ValueError, match="sem objeto"):
        aceites.aplicar([], [{"alvo": "srv", "regra": "chave_nova", "motivo": "x"}], "2026-12-31")


def test_o_relatorio_mostra_a_novidade_e_nao_o_codigo_de_estranho(rodar):
    rodar.aceitar(rodar(1, CHAVE)[1]["achados"][0])
    relatorio, _ = rodar(2, INTRUSA)
    pagina = br.render_html_v3(relatorio)

    assert "Confira 1 novidade em 1 servidor." in pagina and "Chave de acesso nova no servidor: srv · volta" in pagina


def test_porta_que_surge_depois_de_uma_leitura_em_parte_e_avisada(rodar):
    def portas(*numeros, lido="sim"):
        return {"portas": {"servicos": an.escopo(lido, None, {f"tcp/{n}": {"nome": f"porta {n}", "valor": ""} for n in numeros})}}

    rodar(1, **portas(80))
    rodar(2, **portas(80, lido="parte"))
    _, alvo = rodar(3, **portas(80, 4444))

    assert [a["onde"] for a in alvo["achados"] if a["regra"] == "porta_nova"] == ["srv · porta 4444"]
