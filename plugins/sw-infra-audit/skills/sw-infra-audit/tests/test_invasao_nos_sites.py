# tests/test_invasao_nos_sites.py
"""Os sites na parte "Invasão": a frase única, os itens e o que faltou verificar."""
import html
import re

import pytest

from lib import remediacao
from lib.nota import nota_geral
from fixtures.relatorio_grande import relatorio_grande
from test_parte_invasao import MUDO, SENHA, cabeca, cluster, partes_de, relatorio as so_servidores, servidor, suspeita

LIDO = {"lido": True, "pedidos": 0, "piso": False, "desde": None, "falta": []}
SEM_LOG = {"lido": False, "motivo": "o cluster não declara `logs_url`"}
FALTOU = " Faltou verificar os sites de 1 cluster."


def arquivo(regra="arquivo_exposto", site="loja.exemplo.test", tipo="arquivo .env"):
    return {"regra": regra, "severidade": "critical" if regra == "arquivo_exposto" else "low", "alvo": "cluster", "site": site, "tipo": tipo,
            "objeto": f"{site} · {tipo}", "vezes": 1, "quem": "203.0.113.7 (endereço da conexão)", "aconteceu": f"O site respondeu com {tipo}.",
            "como_resolver": remediacao.para(regra)}


def sites(*achados, nome="cluster", **fatos):
    alvo = cluster("m")
    alvo["nome"] = nome
    alvo["fatos"]["acessos"] = fatos if "lido" in fatos else {**LIDO, **fatos}
    alvo["achados"] = [dict(a, alvo=nome) for a in achados]
    return alvo


def relatorio(*alvos, **campos):
    return so_servidores(*alvos, **{"opcoes": {"dias_de_logins": 7, "dias_de_acessos": 7}, **campos})


@pytest.mark.parametrize("alvos, estado, frase", [
    ([servidor(), sites(arquivo(), pedidos=9)], "agir", "1 site pode ter entregado um arquivo secreto."),
    ([servidor(achados=[suspeita()], tentativas=9), sites(arquivo(), arquivo(site="b.test"), pedidos=9), MUDO], "agir",
     "Alguém pode ter entrado em 1 servidor. 2 sites podem ter entregado um arquivo secreto. Faltou verificar 1 servidor."),
    ([servidor(achados=[SENHA], tentativas=1240, aceita_senha="sim"), sites(arquivo("arquivo_a_conferir"), pedidos=430)], "atencao",
     "1.240 tentativas nos servidores e 430 pedidos de arquivo secreto nos sites. 1 servidor precisa fechar a senha. Confira 1 site."),
    ([sites(**SEM_LOG)], "sem_medida", "As tentativas de invasão não foram verificadas. Faltou verificar 1 servidor e os sites de 1 cluster."),
    ([servidor(tentativas=5), sites(**SEM_LOG)], "sem_medida", "5 tentativas no que foi lido." + FALTOU),
    ([servidor(), MUDO, sites(desde="2026-12-29T10:00:00Z")], "sem_medida",
     "Nenhuma tentativa no que foi lido. Faltou verificar 1 servidor e os sites de 1 cluster."),
    ([servidor(tentativas=9, aceita_senha="nao_sei"), sites(pedidos=1)], "sem_medida",
     "9 tentativas nos servidores e 1 pedido de arquivo secreto nos sites. Falta confirmar se 1 servidor aceita senha."),
    ([servidor(tentativas=1240), sites(pedidos=430)], "ok",
     "1.240 tentativas nos servidores e 430 pedidos de arquivo secreto nos sites. Nada suspeito em aberto."),
    ([servidor(tentativas=1), sites(pedidos=1000, piso=True)], "ok",
     "1 tentativa nos servidores e mais de 1.000 pedidos de arquivo secreto nos sites. Nada suspeito em aberto."),
    ([servidor(), sites()], "ok", "Nenhuma tentativa em 7 dias."),
])
def test_cada_situacao_tem_a_sua_frase(alvos, estado, frase):
    assert cabeca(partes_de(relatorio(*alvos))["invasao"]) == (estado, frase)


def test_so_sites_lidos_com_o_servidor_do_cluster_sem_leitura():
    parte = partes_de(relatorio(sites(pedidos=430)))

    assert cabeca(parte["invasao"]) == ("sem_medida", "430 pedidos de arquivo secreto nos sites no que foi lido. Faltou verificar 1 servidor.")
    assert "Arquivos secretos nos sites" in parte["inicio"]


def test_o_item_diz_o_site_quem_o_que_fazer_e_como_conferir():
    parte = html.unescape(partes_de(relatorio(servidor(), sites(arquivo())))["invasao"])

    assert "Site entregou arquivo secreto: loja.exemplo.test · arquivo .env" in parte and "203.0.113.7 (endereço da conexão)" in parte
    for campo in ("Quem foi", "O que aconteceu", "O que pode acontecer", "Como resolver", "Como conferir"):
        assert parte.count(f"<h4>{campo}</h4>") == 1
    assert "Login nos sites não é verificado" in parte and "log de acesso dos sites" in parte


def test_em_relatorio_grande_o_item_a_conferir_continua_inteiro():
    """Lá, problema de gravidade baixa vira só uma contagem, que não diria qual site abrir."""
    r = relatorio_grande()
    r["opcoes"] = {"dias_de_logins": 7, "dias_de_acessos": 7}
    r["alvos"].append(sites(arquivo("arquivo_a_conferir")))

    parte = html.unescape(partes_de(r)["invasao"])

    assert "Confira se o site entregou arquivo secreto: loja.exemplo.test" in parte and "<h4>Como resolver</h4>" in parte


def test_dezenas_de_sites_inventados_nao_enchem_o_relatorio():
    parte = html.unescape(partes_de(relatorio(servidor(), sites(*(arquivo("arquivo_a_conferir", f"s{n:02d}.test") for n in range(40)))))["invasao"])

    assert parte.count("<article") == 10 and "E mais 30 sites ou arquivos para conferir" in parte


@pytest.mark.parametrize("regra, valor, na_capa", [("arquivo_exposto", 59, True), ("arquivo_a_conferir", None, False)])
def test_so_a_evidencia_forte_limita_a_nota(regra, valor, na_capa):
    r = relatorio(servidor(), sites(arquivo(regra)))
    sem = nota_geral([servidor(), sites()], [])["valor"]

    assert nota_geral(r["alvos"], [])["valor"] == (valor or sem) and sem > 59
    assert ("1 arquivo secreto entregue por site" in html.unescape(partes_de(r)["inicio"])) is na_capa


@pytest.mark.parametrize("regra, urgencia, estado", [("arquivo_exposto", "depois", "agir"), ("arquivo_a_conferir", "agora", "atencao")])
def test_a_ia_nao_muda_a_urgencia(regra, urgencia, estado):
    r = relatorio(servidor(), sites(arquivo(regra)), recomendacoes=[{"regra": regra, "titulo": "x", "porque": "x", "urgencia": urgencia}])

    assert cabeca(partes_de(r)["invasao"])[0] == estado


def test_o_site_mais_pedido_nao_sai_da_lista_por_causa_dos_inventados():
    varios = [arquivo("arquivo_a_conferir", f"a{n:02d}.test") for n in range(10)] + [dict(arquivo("arquivo_a_conferir"), vezes=50)]

    assert "arquivo secreto: loja.exemplo.test" in html.unescape(partes_de(relatorio(servidor(), sites(*varios)))["invasao"])


@pytest.mark.parametrize("fatos, numero, legenda", [({"pedidos": 1}, "1", "pedido"), ({"pedidos": 1000, "piso": True}, "1.000+", "pedidos")])
def test_quadro_do_inicio_no_singular_e_com_piso(fatos, numero, legenda):
    inicio = re.sub(r"<[^>]+>", " ", partes_de(relatorio(sites(**fatos)))["inicio"])

    assert re.search(rf"{re.escape(numero)}\s+{legenda} em 7 dias", inicio)


def test_o_que_faltou_diz_o_motivo_e_desde_quando():
    r = relatorio(servidor(), sites(nome="a", **SEM_LOG), sites(nome="b", desde="2026-12-29T10:00:00Z", falta=["o Loki respondeu 500"]),
                  sites(nome="c", falta=["houve pedidos demais"]), sites(nome="d", lido=False, motivo=None, junto_com="b"))

    parte = html.unescape(partes_de(r)["invasao"])

    assert "Sites de a: não deu para verificar (o cluster não declara `logs_url`)." in parte
    assert "Sites de b: o log de acesso só foi lido a partir de 29/12/2026 às 10:00 (UTC) (o Loki respondeu 500)." in parte
    assert "Sites de c: o log de acesso foi lido em parte (houve pedidos demais)." in parte
    assert "Sites de d: o log é o mesmo de b, e não é lido de novo." in parte
    assert "Faltou verificar os sites de 3 clusters." in parte


def test_nada_a_fazer_nao_e_dito_com_site_sem_ler():
    assert cabeca(partes_de(relatorio(servidor(), sites(**SEM_LOG)))["fazer"]) == ("sem_medida", "Nada a fazer no que foi lido.")


def test_relatorio_da_versao_anterior_nao_diz_que_os_sites_falharam():
    parte = html.unescape(partes_de(so_servidores(servidor(tentativas=9), cluster("m")))["invasao"])

    assert cabeca(parte) == ("ok", "9 tentativas. Nenhuma entrada suspeita em aberto.") and "arquivo secreto nos sites." not in parte and "Login nos sites" not in parte
    assert "log de acesso" not in parte
