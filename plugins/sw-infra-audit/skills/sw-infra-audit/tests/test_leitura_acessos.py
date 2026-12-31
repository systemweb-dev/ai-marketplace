# tests/test_leitura_acessos.py
"""A leitura do Loki: o que ela pergunta, quando para e o que diz que não leu."""
import json
import re

import pytest

from apoio_loki import AT, DIA, FIM, MB, URL, Loki, acesso
from lib import http_get, leitura_acessos
from lib.adaptadores import logql
from lib.orcamento import Prazo

VAZOU = [acesso("/.env", tamanho=700), acesso("/api/.env", 404, 19)]


@pytest.fixture
def ler(monkeypatch):
    def rodada(loki, alvos=("cluster",), urls=False, **extra):
        monkeypatch.setattr(http_get, "get_com_status", loki)
        contexto = {"at": AT, "timeout": 20, "http_timeout": 8, "logs_url": URL, "logs_da_rodada": {}, "janela": "24h", **extra}
        rodada.contexto = contexto
        if contexto["logs_url"]:
            leitura_acessos.conferir_memoria(contexto)
        if urls:
            rodada.urls = logql.perguntar(logql.PERGUNTA, {}, dict(contexto, cache={}))
        return [leitura_acessos.ler(alvo, contexto) for alvo in alvos]
    return rodada


def test_vazamento_do_loki_ao_achado(ler):
    loki = Loki(VAZOU)

    [(fatos, achados)] = ler(loki)

    assert fatos == {"lido": True, "pedidos": 2, "piso": False, "desde": None, "falta": []}
    assert [(a["regra"], a["objeto"], a["alvo"]) for a in achados] == [("arquivo_exposto", "loja.exemplo.test · arquivo .env", "cluster")]
    assert len(loki.consultas) == 10                                   # prova, começo, 7 dias e 1 página inicial


@pytest.mark.parametrize("caminho", ["/.e%6ev", "/%2Eenv", "/.ENV", "//.env?x", "/a/b/.env.production", "/.git/config", "/.aws/credentials",
                                     "/.ssh/id_rsa", "/wp-config.php.bak", "/dump.sql.gz"])
def test_o_filtro_acha_o_pedido_escrito_de_outro_jeito(ler, caminho):
    assert ler(Loki([acesso(caminho, tamanho=700)]))[0][0]["pedidos"] == 1


def test_o_filtro_olha_so_o_caminho(ler):
    outras = [acesso("/produtos", **{"request_Referer": "https://loja.exemplo.test/.env"}), acesso("/busca?q=/.env"),
              (FIM - 5, r'level=info caller=metrics.go query="{job=\"traefik\"} |= `\"RequestPath\":\"/.env`"'),
              (FIM - 5, 'caller=x "RequestPath":"/.env" sem json')]

    assert ler(Loki(outras))[0][0]["pedidos"] == 0


def test_nenhuma_consulta_pede_cabecalho_com_segredo_e_todas_reescrevem_a_linha(ler):
    loki = Loki(VAZOU)

    ler(loki)

    assert all("line_format" in q and not re.search("cookie|authorization", q, re.I) for q in loki.consultas)


@pytest.mark.parametrize("falha, motivo", [
    ((500, ""), "o Loki respondeu 500"), ((429, ""), "o Loki respondeu 429"), ((None, None), "não respondeu"),
    (http_get.RespostaGrandeDemais(1), "grande demais"), ((200, '{"data": {"resu'), "formato inesperado"),
])
@pytest.mark.parametrize("pedido", [1, 2, 3, 5])
def test_depois_do_primeiro_erro_ninguem_mais_pergunta_nada(ler, falha, motivo, pedido):
    loki = Loki(VAZOU, falha=lambda n: falha if n >= pedido else None)

    primeiro, segundo = ler(loki, alvos=("a", "b"))

    assert len(loki.consultas) == pedido
    texto = primeiro[0]["motivo"] if pedido <= 3 else primeiro[0]["falta"][0]
    assert motivo in texto and segundo[0]["junto_com"] == "a"


def test_erro_nas_urls_mais_acessadas_tranca_esta_leitura(ler):
    loki = Loki(falha=lambda n: (500, "") if n == 3 else None)

    [(fatos, _)] = ler(loki, urls=True)

    assert len(loki.consultas) == 3 and fatos == {"lido": False, "motivo": "o Loki respondeu 500"}
    assert len(ler.urls["janelas"]["cobertas"]) == 2


def test_memoria_alta_para_a_leitura_e_o_relatorio_diz_desde_quando(ler):
    # início, prova, começo e dois dias com folga; antes do terceiro, passou de 70% de 512 MB
    loki = Loki(VAZOU, memoria=[90 * MB, 100 * MB, 120 * MB, 200 * MB, 350 * MB, 400 * MB])

    [(fatos, achados)] = ler(loki)

    assert (len(loki.consultas), loki.medidas) == (4, 6)
    assert fatos["desde"] == "2026-12-29T10:00:00Z" and "400 MB" in fatos["falta"][0]
    assert achados[0]["regra"] == "arquivo_a_conferir"                  # sem a página inicial, não há certeza


def test_loki_que_ja_comeca_alto_nao_recebe_consulta_nenhuma(ler):
    """Duas auditorias seguidas: a segunda encontra o Loki ainda cheio. Vale também para as URLs."""
    loki = Loki(VAZOU, memoria=[360 * MB])

    [(fatos, _)] = ler(loki, urls=True)

    assert loki.consultas == [] and "360 MB" in fatos["motivo"] and "logs_memoria_mb" in fatos["motivo"]


def test_o_limite_declarado_vale_no_lugar_do_padrao(ler):
    assert ler(Loki(memoria=[1400 * MB]), logs_memoria_mb=2048)[0][0]["lido"] is True
    assert ler(Loki(memoria=[1500 * MB]), logs_memoria_mb=2048)[0][0]["lido"] is False


def test_o_segundo_alvo_nao_le_as_urls_de_um_loki_cheio(ler):
    loki = Loki(VAZOU, memoria=[90 * MB] * 4 + [400 * MB])
    ler(loki)
    antes = len(loki.consultas)

    logql.perguntar(logql.PERGUNTA, {}, dict(ler.contexto, cache={}))

    assert len(loki.consultas) == antes


def test_loki_trancado_nao_e_nem_medido(ler):
    loki = Loki(memoria=None, falha=lambda n: (500, ""))
    ler(loki)
    antes = loki.medidas

    leitura_acessos.conferir_memoria(ler.contexto)

    assert loki.medidas == antes


@pytest.mark.parametrize("resposta", [(None, None), (500, "")])
def test_erro_ao_medir_a_memoria_tranca(ler, monkeypatch, resposta):
    loki = Loki(VAZOU)
    monkeypatch.setattr(leitura_acessos, "memoria", lambda *a: (None, leitura_acessos._motivo(resposta[0])))

    [(fatos, _)] = ler(loki, urls=True)

    assert fatos["lido"] is False and loki.consultas == []


@pytest.mark.parametrize("status, erro", [(None, True), (503, True), (404, False), (200, False)])
def test_so_falha_do_loki_e_erro_de_medida(monkeypatch, status, erro):
    monkeypatch.setattr(http_get, "get_com_status", lambda *a, **k: (status, None if status is None else ""))

    medida, motivo = leitura_acessos.memoria(URL, 8)

    assert medida is None and bool(motivo) is erro


@pytest.mark.parametrize("sobra, demora, trancado", [(5, 1, None), (100, 1, logql.NAO_RESPONDEU), (5, 0, logql.NAO_RESPONDEU)],
                         ids=["nosso-prazo", "o-loki", "recusou-na-hora"])
def test_so_a_demora_do_loki_tranca(monkeypatch, sobra, demora, trancado):
    relogio = [0]
    monkeypatch.setattr(http_get, "get_com_status", lambda *a, timeout, **k: relogio.__setitem__(0, relogio[0] + timeout * demora) or (None, None))
    contexto = {"at": AT, "timeout": 20, "http_timeout": 8, "logs_url": URL, "prazo": Prazo(sobra + 0.5, agora=lambda: relogio[0])}

    logql.perguntar(logql.PERGUNTA, {}, contexto)

    assert logql.do_loki(contexto)[1]["trancado"] == trancado


def test_o_corte_do_nosso_prazo_nesta_leitura_nao_culpa_o_loki(ler, monkeypatch):
    relogio = [0]
    monkeypatch.setattr(leitura_acessos, "Prazo", lambda s: Prazo(30, agora=lambda: relogio[0]))

    [(demorou, _)] = ler(Loki(falha=lambda n: relogio.__setitem__(0, 30) or (None, None)))
    relogio[0] = 0
    [(caiu, _)] = ler(Loki(falha=lambda n: (None, None)))

    assert demorou["motivo"] == "o tempo da leitura acabou" and "não respondeu" in caiu["motivo"]


def test_loki_que_nao_informa_a_memoria_e_lido_por_dois_dias(ler):
    [(fatos, _)] = ler(Loki(memoria=None))

    assert fatos["desde"] == "2026-12-29T10:00:00Z" and "não informa quanta memória usa" in fatos["falta"][0]


@pytest.mark.parametrize("linhas", [
    [], [acesso("/.env", 404, 19)], [acesso(tamanho=None)], [acesso(quando=FIM - 3 * DIA)],
], ids=["vazio", "so-erros", "sem-tamanho", "parou-ha-3-dias"])
def test_sem_a_prova_nada_e_dito_sobre_os_sites(ler, linhas):
    loki = Loki()
    loki.linhas = linhas

    [(fatos, achados)] = ler(loki)

    assert fatos["lido"] is False and "não há acesso com sucesso" in fatos["motivo"] and achados == []


def test_loki_que_perdeu_o_historico_diz_desde_quando(ler):
    loki = Loki()
    loki.linhas = [acesso(quando=FIM - 60), acesso(quando=FIM - 2 * DIA)]

    assert ler(loki)[0][0]["desde"] == "2026-12-29T10:00:00Z"


def test_dia_cheio_busca_as_entregas_a_parte(ler):
    barulho = [acesso(f"/{n}/.env", 404, 19, quando=FIM - 10) for n in range(1000)]
    loki = Loki([*barulho, acesso("/.env", tamanho=700, quando=FIM - 9000)])

    [(fatos, achados)] = ler(loki)

    assert (fatos["pedidos"], fatos["piso"], fatos["falta"]) == (1001, True, [])
    assert achados[0]["regra"] == "arquivo_exposto"


@pytest.mark.parametrize("extra", [{"memoria": [90 * MB] * 4 + [400 * MB]}, {"falha": lambda n: (500, "") if n == 4 else None}],
                         ids=["memoria", "erro"])
def test_dia_cheio_que_para_no_meio_nao_perde_o_que_ja_veio(ler, extra):
    barulho = [acesso(f"/{n}/.env", 404, 19, quando=FIM - 900) for n in range(998)]
    loki = Loki([*barulho, acesso("/.env", tamanho=700, quando=FIM - 10), acesso("/x/.env", 404, 19, quando=FIM - 1200),
                 acesso("/y/.env", 404, 19, quando=FIM - 5000)], **extra)

    [(fatos, achados)] = ler(loki)

    assert fatos["lido"] is True and fatos["desde"] == "2026-12-31T09:40:00Z" and len(fatos["falta"]) == 1
    assert [a["objeto"] for a in achados] == ["loja.exemplo.test · arquivo .env"]


def test_entregas_demais_num_dia_e_leitura_em_parte(ler):
    [(fatos, _)] = ler(Loki([acesso(f"/{n}/.env", tamanho=700, quando=FIM - 10) for n in range(1001)]))

    assert "pedidos demais num dia" in fatos["falta"][0]


def test_no_pior_caso_sao_vinte_consultas(ler):
    cheio = [acesso(f"/{n}/.env", tamanho=700 + n % 7, site=f"s{n % 6}.test", quando=FIM - d * DIA - 9)
             for d in range(7) for n in range(1000)]
    loki = Loki(cheio)

    ler(loki)

    assert len(loki.consultas) == 20


def test_dois_alvos_no_mesmo_loki_leem_uma_vez(ler):
    loki = Loki(VAZOU)

    (_, achados), (fatos, repetidos) = ler(loki, alvos=("a", "b"))

    assert len(achados) == 1 and repetidos == []
    assert fatos == {"lido": False, "motivo": None, "junto_com": "a"} and len(loki.consultas) == 10


def test_sem_logs_url_nao_ha_rede(ler):
    loki = Loki()

    [(fatos, _)] = ler(loki, logs_url=None)

    assert "logs_url" in fatos["motivo"] and (loki.consultas, loki.medidas) == ([], 0)


def test_o_tempo_acabou(ler, monkeypatch):
    monkeypatch.setattr(leitura_acessos, "ORCAMENTO", 0)
    loki = Loki()

    assert ler(loki)[0][0]["motivo"] == "o tempo da leitura acabou" and loki.consultas == []


@pytest.mark.parametrize("corpo", ["<html>marcador", '{"data": {"result": [{"values": [["x", "marcador"]]}]}}', "[]"])
def test_resposta_estranha_vira_motivo_sem_texto_do_log(ler, corpo):
    [(fatos, _)] = ler(Loki(falha=lambda n: (200, corpo)))

    assert fatos["lido"] is False and "marcador" not in json.dumps(fatos)


def test_nada_do_que_o_atacante_escreveu_sai(ler):
    sujo = [acesso("/marcador/.env?marcador", tamanho=700, site="marcador", informado="marcador", metodo="GET"),
            acesso("/marcador/.git/config", tamanho=900)]

    assert "marcador" not in json.dumps(ler(Loki(sujo)), ensure_ascii=False)
