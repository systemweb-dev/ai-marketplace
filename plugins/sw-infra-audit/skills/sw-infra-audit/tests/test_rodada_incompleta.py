"""O que a rodada não cobriu: problema achado nunca sai do relatório, e o que não respondeu não vira "está bem"."""
import html
import re

import pytest

import build_report as br
from lib import remediacao, report as report_mod
from tests.fixtures.relatorio_docker import relatorio_docker
from tests.fixtures.relatorio_grande import relatorio_grande
from tests.fixtures.relatorio_host import relatorio_com_hosts


def partes_de(report):
    texto = br.render_html_v3(report)
    return dict(re.findall(r'<section class="pt" id="(\w+)">(.*?)(?=<section class="pt"|</main>)', texto, re.S))


def cabeca(parte):
    return re.search(r"rl-e-(\w+)", parte)[1], html.unescape(re.search(r"<h2>(.*?)</h2>", parte, re.S)[1])


def cluster_mudo():
    return {**report_mod.novo_alvo("mudo", "docker", "context: mudo"), "saude": "⚪"}


def test_banco_aberto_para_todos_aparece_em_rodada_so_de_servidor():
    r = relatorio_com_hosts()
    r["alvos"][0]["achados"].append({
        "regra": "SEC_BIND_ALL_INTERFACES", "severidade": "medium", "objeto": "mariadb:3306", "alvo": r["alvos"][0]["nome"],
        "como_resolver": remediacao.para("SEC_BIND_ALL_INTERFACES")})

    partes = partes_de(r)

    assert "mariadb:3306" in partes["seguranca"] and 'id="regra-SEC_BIND_ALL_INTERFACES"' in partes["seguranca"]
    assert "Segurança:" not in partes["registro"]


def test_proxy_em_servidor_mantem_as_medidas():
    r = relatorio_com_hosts()
    r["alvos"][0]["componentes"].append({"nome": "nginx", "papel": "entrada", "papel_origem": "declarado", "achados": [],
                                         "respostas": [{"pergunta": "entrada.latencia", "valor": 4321, "fonte": "promql:x"}]})

    assert "nginx" in partes_de(r)["sites"]


def test_cluster_que_nao_respondeu_nao_vira_nenhum_banco():
    partes = partes_de({**report_mod.novo("2026-12-30T10:00:00Z"), "alvos": [cluster_mudo()]})

    assert cabeca(partes["dados"]) == ("sem_medida", "Filas e bancos não foram medidos.")
    assert "os serviços de mudo não foram lidos" in partes["dados"]


def test_um_cluster_mudo_ao_lado_de_outro_limpo_nao_da_tudo_certo():
    r = relatorio_grande()
    for a in r["alvos"]:
        a["achados"] = [x for x in a["achados"] if not x["regra"].startswith("SEC")]
    r["alvos"].append(cluster_mudo())

    estado, frase = cabeca(partes_de(r)["seguranca"])

    assert (estado, frase) == ("sem_medida", "Nenhuma falha no que foi lido. Parte da rodada não foi lida.")


SEM_DOCKER = {"status": "n/a", "reason": "o Docker não respondeu"}      # como o coletor grava a leitura que falhou


@pytest.mark.parametrize("nos", [SEM_DOCKER, [{"hostname": "no-1", "state": "Ready"}]])
def test_servicos_que_nao_foram_lidos_nao_derrubam_o_relatorio_nem_viram_tudo_certo(nos):
    alvo = {**cluster_mudo(), "fatos": {"nodes": nos, "services": SEM_DOCKER, "impact_points": []}}

    partes = partes_de({**report_mod.novo("2026-12-30T10:00:00Z"), "alvos": [alvo]})

    assert {p: cabeca(partes[p])[0] for p in ("fazer", "sistemas", "dados", "cair", "seguranca")} == dict.fromkeys(
        ("fazer", "sistemas", "dados", "cair", "seguranca"), "sem_medida")


def test_servidor_que_nao_respondeu_nao_conta_como_no_ar():
    host = {**report_mod.novo_alvo("banco-01", "host", "ssh: banco-01"), "nao_coletado": [report_mod.na("o ssh falhou")]}

    partes = partes_de({**report_mod.novo("2026-12-30T10:00:00Z"), "alvos": [host]})

    assert cabeca(partes["sistemas"]) == ("sem_medida", "Nenhum sistema foi medido.")
    assert cabeca(partes["fazer"]) == ("sem_medida", "Nada a fazer no que foi lido.")
    assert "<b>—</b><span>não medido</span>" in re.search(r'href="#sistemas" data-inteiro>.*?</a>', partes["inicio"], re.S)[0]


def test_muitos_alvos_nao_enchem_o_alto_do_inicio():
    r = relatorio_docker()
    r["alvos"] += [report_mod.novo_alvo(f"site-{i:03d}", "http", f"https://s{i}.exemplo.test") for i in range(100)]
    r["inventario"] = [{"nome": a["nome"], "tipo": a["tipo"], "onde": a["onde"]} for a in r["alvos"]]

    partes = partes_de(r)

    alto = re.search(r"<header.*?</header>", partes["inicio"], re.S)[0]
    assert alto.count("site-") <= 5 and "e mais" in alto
    assert all(f"site-{i:03d}" in partes["registro"] for i in range(100))


def test_maquina_fora_e_maquina_sem_medida_mudam_a_frase():
    r = relatorio_docker()
    alvo = next(a for a in r["alvos"] if (a.get("fatos") or {}).get("nodes"))
    alvo["componentes"].append({"nome": "no-mudo", "papel": "maquina", "papel_origem": "declarado", "achados": [],
                                "respostas": [{"pergunta": "maquina.disco", "sem_dados": True, "motivo": "não respondeu"}]})
    assert "Todas têm folga" not in cabeca(partes_de(r)["maquinas"])[1]

    alvo["fatos"]["nodes"].append({**alvo["fatos"]["nodes"][0], "hostname": "no-9", "state": "Down", "leader": False})
    assert cabeca(partes_de(r)["maquinas"]) == ("agir", "1 máquina está fora do ar.")


def test_problema_so_em_contagem_diz_por_que_importa():
    r = relatorio_grande()
    r["recomendacoes"] = []
    texto = br.render_html_v3(r)

    motivos = [html.unescape(m) for m in re.findall(r'<ul class="bl-baixos">(.*?)</ul>', texto, re.S)]

    assert any("o Swarm só sabe se o processo existe" in m for m in motivos)


def test_certificado_aparece_na_parte_dos_sites(monkeypatch):
    monkeypatch.setattr(br, "_certificados_de", lambda alvos: [{"nome": "loja.test", "dias": 12}])

    assert "loja.test" in partes_de(relatorio_docker())["sites"]


def linhas_de_tabela(texto):
    return {tuple(" ".join(html.unescape(re.sub(r"<[^>]+>", " ", c)).split()) for c in re.findall(r"<td.*?</td>", linha, re.S))
            for linha in re.findall(r"<tr.*?</tr>", texto, re.S)} - {()}


@pytest.mark.parametrize("nome, montar", [("grande", relatorio_grande), ("docker", relatorio_docker), ("host", relatorio_com_hosts)])
def test_toda_linha_de_tabela_do_relatorio_antigo_continua_igual(nome, montar):
    """Número curto casa em qualquer canto da página: aqui a linha inteira tem que ser a mesma."""
    from tests.test_nada_some import GOLDEN
    antigas = linhas_de_tabela((GOLDEN / f"relatorio_{nome}.body.html").read_text(encoding="utf-8"))

    assert sorted(antigas - linhas_de_tabela(br.render_html_v3(montar()))) == []
