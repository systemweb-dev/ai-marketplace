# tests/test_arquivo_em_aberto.py
"""O vazamento fica aberto até o dono responder, e a resposta não cala o próximo: coleta de verdade, rodada após rodada."""
import json

import pytest

import collect
import configurar
from apoio_loki import DIA, URL, Loki, acesso
from lib import alvos, http_get
from lib.adaptadores.promql import momento

OBJETO = "loja.exemplo.test · arquivo .env"
NEGADO = ("/api/.env", 404, 19)
VAZOU = ("/.env", 200, 700)


@pytest.fixture
def rodar(tmp_path, monkeypatch):
    (tmp_path / "default.toml").write_text('[relatorio]\npasta = "docs/infra"\n[historico]\ncomparar_com_anterior = true\n',
                                           encoding="utf-8")
    (tmp_path / "alvos.toml").write_text(
        f'[[alvo]]\nnome = "cluster"\ntipo = "docker"\ncontext = "c"\nlogs_url = "{URL}"\n'
        '[[alvo]]\nnome = "outro"\ntipo = "docker"\ncontext = "o"\n', encoding="utf-8")
    (tmp_path / "config.toml").write_text('alvos = ["cluster", "outro"]\n', encoding="utf-8")

    def rodada(dia, *pedidos, falha=None, confirmar="cluster"):
        fim = momento(f"2026-12-{dia:02d}T10:00:00Z")
        loki = Loki([acesso(*p, quando=fim - 3600) for p in pedidos], falha=falha)
        loki.linhas += [acesso(quando=fim - 60), acesso(quando=fim - 7 * DIA + 60)]
        monkeypatch.setattr(http_get, "get_com_status", loki)
        pasta = tmp_path / "saida" / f"2026-12-{dia:02d}_1000"
        codigo = collect.main(["--padrao", str(tmp_path / "default.toml"), "--infra", str(tmp_path / "alvos.toml"),
                               "--projeto", str(tmp_path / "config.toml"), "--out", str(pasta),
                               "--at", f"2026-12-{dia:02d}T10:00:00Z", "--confirmar", confirmar],
                              coletores={"docker": lambda alvo, contexto: {"saude": "🟢", "fatos": {"services": []}, "componentes": [],
                                                                           "achados": [], "nao_coletado": []}})
        assert codigo == 0
        relatorio = json.loads((pasta / "report.json").read_text(encoding="utf-8"))
        return relatorio, next(a for a in relatorio["alvos"] if a["nome"] == "cluster")

    def responder(*extra, regra="arquivo_exposto", objeto=OBJETO):
        return configurar.main(["aceitar", "--projeto", str(tmp_path / "config.toml"), "--alvo", "cluster", "--regra", regra,
                                *(["--objeto", objeto] if objeto else []), "--motivo", "x", *extra])

    rodada.responder, rodada.projeto = responder, tmp_path / "config.toml"
    return rodada


def casos(alvo):
    return [(a["regra"], a["objeto"], a["primeira"][:10]) for a in alvo["achados"]]


ABERTO = [("arquivo_exposto", OBJETO, "2026-12-01")]


@pytest.mark.parametrize("depois", [{}, {"falha": lambda n: (500, "")}, {"confirmar": "outro"}],
                         ids=["fora-dos-7-dias", "loki-com-erro", "nao-confirmado"])
def test_continua_aberto_com_a_data_original(rodar, depois):
    rodar(1, VAZOU, NEGADO)
    rodar(12, **depois)
    relatorio, alvo = rodar(22, **depois)

    assert casos(alvo) == ABERTO and alvo["saude"] == "🔴"
    assert relatorio["historico"]["resolvidos"] == []


def test_nova_entrega_junta_no_mesmo_item_mesmo_com_evidencia_mais_fraca(rodar):
    rodar(1, VAZOU, NEGADO)
    _, alvo = rodar(12, ("/.env", 200, 900))

    [achado] = alvo["achados"]
    assert casos(alvo) == ABERTO
    assert [e["tamanho"] for e in achado["entregas"]] == [900, 700] and "a primeira em 01/12/2026" in achado["aconteceu"]


def test_a_duvida_sai_com_os_7_dias_e_nao_e_dita_resolvida(rodar):
    assert casos(rodar(1, VAZOU)[1])[0][0] == "arquivo_a_conferir"
    relatorio, alvo = rodar(12)

    assert alvo["achados"] == [] and relatorio["historico"]["resolvidos"] == []


def test_ja_tratei_vale_ate_ali_e_uma_nova_entrega_reabre(rodar, capsys):
    rodar(1, VAZOU, NEGADO)
    assert rodar.responder("--tratado-em", "2026-12-01T12:00:00Z") == 0 and "definitivo" in capsys.readouterr().out

    relatorio, calado = rodar(2)
    _, reaberto = rodar(20, VAZOU, NEGADO)

    assert calado["achados"] == [] and relatorio["aceites"][0]["obsoleto"] is False
    assert casos(reaberto) == [("arquivo_exposto", OBJETO, "2026-12-20")]


def test_alarme_falso_vale_para_aquela_resposta_e_nao_para_outra(rodar):
    rodar(1, VAZOU)
    assert rodar.responder("--tamanhos", "700", regra="arquivo_a_conferir") == 0

    assert rodar(2, ("/.env", 200, 710))[1]["achados"] == []
    assert rodar(3, VAZOU, NEGADO)[1]["achados"] == []                 # a evidência subiu, a resposta é a mesma
    assert len(rodar(4, VAZOU, ("/api/.env", 200, 2000))[1]["achados"]) == 1


def test_alarme_falso_nao_cobre_um_pedaco_do_mesmo_tamanho(rodar):
    rodar(1, VAZOU)
    rodar.responder("--tamanhos", "700", regra="arquivo_a_conferir")

    assert len(rodar(2, ("/.env", 206, 700))[1]["achados"]) == 1


def test_alarme_falso_nao_cala_caso_com_tamanhos_demais(rodar):
    muitos = [("/.env", 200, 100 * 2 ** n) for n in range(11)]
    rodar(1, *muitos)
    rodar.responder("--tamanhos", *(str(t) for _, _, t in muitos), regra="arquivo_a_conferir")

    assert len(rodar(2, *muitos)[1]["achados"]) == 1


def test_caso_que_ja_foi_variavel_continua_variavel(rodar):
    rodar(1, *(("/.env", 200, 100 * 2 ** n) for n in range(11)), ("/api/.env", 404, 19))
    _, alvo = rodar(12, ("/.env", 200, 102400))                         # um tamanho que já estava na lista

    assert alvo["achados"][0]["variavel"] is True and len(alvo["achados"][0]["entregas"]) == 10


def test_resposta_do_dono_nao_e_dita_obsoleta_quando_o_caso_sai_do_log(rodar):
    rodar(1, VAZOU)
    rodar.responder("--tamanhos", "700", regra="arquivo_a_conferir")

    assert rodar(20)[0]["aceites"][0]["obsoleto"] is False


def test_ja_tratei_e_alarme_falso_do_mesmo_caso_se_somam(rodar):
    rodar(1, VAZOU, ("/api/.env", 200, 2000))
    rodar.responder("--tamanhos", "700", regra="arquivo_a_conferir")
    rodar.responder("--tratado-em", "2026-12-01T12:00:00Z", regra="arquivo_a_conferir")

    assert rodar(3, VAZOU)[1]["achados"] == []


@pytest.mark.parametrize("extra, k", [
    ([], {}), (["--tamanhos", "700"], {"objeto": None}), (["--tratado-em", "ontem"], {}), (["--tratado-em", "2999-01-01T00:00:00Z"], {}), (["--tratado-em", "2026-12-01T8:00:00Z"], {}),
    (["--tamanhos", "700", "--tratado-em", "2026-12-01T12:00:00Z"], {}),
    (["--tamanhos", "700"], {"objeto": "site não identificado · arquivo .env"}), (["--tamanhos", "700"], {"regra": "OPS_NODE_DOWN"}),
], ids=["sem-limite", "sem-objeto", "data-ruim", "no-futuro", "hora-de-um-digito", "os-dois", "site-desconhecido", "outra-regra"])
def test_resposta_que_calaria_outro_vazamento_e_recusada(rodar, extra, k):
    antes = rodar.projeto.read_text(encoding="utf-8")

    assert rodar.responder(*extra, **k) == 2
    assert rodar.projeto.read_text(encoding="utf-8") == antes


@pytest.mark.parametrize("limite", ["", 'tamanhos = [700, "x"]\n', "tamanhos = []\n", 'tratado_em = "2999-01-01T00:00:00Z"\n'])
def test_aceite_escrito_a_mao_sem_limite_valido_para_a_auditoria(rodar, capsys, limite):
    with rodar.projeto.open("a", encoding="utf-8") as f:
        f.write(f'[[aceite]]\nalvo = "cluster"\nregra = "arquivo_exposto"\nobjeto = "{OBJETO}"\nmotivo = "x"\n{limite}')

    with pytest.raises(AssertionError):
        rodar(1, VAZOU, NEGADO)
    assert "aceite de arquivo_exposto em cluster" in capsys.readouterr().err


@pytest.mark.parametrize("valor", ["0", "-1", "true", '"512"', "0.5"])
def test_limite_de_memoria_do_loki_que_nao_e_numero_e_recusado(tmp_path, valor):
    arquivo = tmp_path / "alvos.toml"
    arquivo.write_text(f'[[alvo]]\nnome = "c"\ntipo = "docker"\ncontext = "c"\nlogs_memoria_mb = {valor}\n', encoding="utf-8")

    with pytest.raises(alvos.AlvoInvalido, match="logs_memoria_mb"):
        alvos.ler(arquivo)


def test_cluster_sem_logs_url_diz_o_que_falta(rodar):
    relatorio, _ = rodar(1, confirmar="outro")

    outro = next(a for a in relatorio["alvos"] if a["nome"] == "outro")
    assert outro["fatos"]["acessos"]["lido"] is False and "logs_url" in outro["fatos"]["acessos"]["motivo"]
    assert relatorio["opcoes"]["dias_de_acessos"] == 7
