# tests/test_parte_invasao.py
"""A parte "Invasão": nunca diz que está tudo certo sem ter lido, e só cobra o que pede ação."""
import html
import re

import pytest

import build_report as br
from lib import logins, remediacao, report as report_mod
from lib.nota import nota_geral

IP = "203.0.113.7"
LIDO = {"lido": True, "maquina": "m", "tentativas": 0, "ultimo_erro": None, "aceita_senha": "nao", "desde": None,
        "sem_conferir": 0, "descartou": False}


def servidor(nome="banco-01", achados=(), coletado=True, **fatos):
    lido = {**LIDO, **fatos} if fatos.get("lido", True) else {"lido": False, "motivo": "sem prova", "maquina": fatos.get("maquina")}
    return {**report_mod.novo_alvo(nome, "host", f"ssh: root@{nome}"), "saude": "🟢", "coletado": coletado,
            "fatos": {"usuario": "root", "logins": lido} if coletado else {},
            "achados": [dict(a, alvo=nome, como_resolver=remediacao.para(a["regra"])) for a in achados]}


def cluster(*nos):
    return {**report_mod.novo_alvo("cluster", "docker", "context: c"), "saude": "🟢", "coletado": True, "fatos": {
        "services": [{"name": "loja_web", "replicas": "1/1"}], "nodes": [{"hostname": n, "state": "ready"} for n in nos]}}


def relatorio(*alvos, **campos):
    return {**report_mod.novo("2026-12-30T10:00:00Z"), "opcoes": {"dias_de_logins": 7}, "alvos": list(alvos), **campos}


def partes_de(r):
    texto = br.render_html_v3(r)
    return dict(re.findall(r'<section class="pt" id="(\w+)">(.*?)(?=<section class="pt"|</main>)', texto, re.S))


def cabeca(parte):
    return re.search(r"rl-e-(\w+)", parte)[1], html.unescape(re.search(r"<h2>(.*?)</h2>", parte, re.S)[1])


def suspeita(quando="2026-12-28T03:12:00Z", ip=IP):
    return {"regra": "entrada_suspeita", "severidade": "critical", "objeto": f"{ip} em {quando}", "quem": f"{ip}, com a conta root",
            "aconteceu": f"38 senhas erradas e depois uma certa, em {logins.dia(quando)}"}


SENHA = {"regra": "senha_sob_ataque", "severidade": "medium", "objeto": "banco-01", "quem": f"{IP} e mais 41 endereços",
         "aconteceu": "1.240 tentativas em 7 dias"}
MUDO = servidor("mudo", lido=False)
FALTOU = " Faltou verificar 1 servidor."
SEM_LISTA = cluster()
SEM_LISTA["fatos"]["nodes"] = "tempo esgotado"


@pytest.mark.parametrize("alvos, estado, frase", [
    ([servidor(achados=[suspeita()], tentativas=38)], "agir", "Alguém pode ter entrado em 1 servidor."),
    ([servidor(achados=[suspeita()], tentativas=38), MUDO], "agir", "Alguém pode ter entrado em 1 servidor." + FALTOU),
    ([servidor(achados=[SENHA], tentativas=1240, aceita_senha="sim")], "atencao",
     "1.240 tentativas. 1 servidor precisa fechar a senha."),
    ([servidor(achados=[SENHA], tentativas=1240, aceita_senha="sim"), MUDO], "atencao",
     "1.240 tentativas. 1 servidor precisa fechar a senha." + FALTOU),
    ([MUDO], "sem_medida", "As tentativas de entrar não foram verificadas."),
    ([cluster("no-1")], "sem_medida", "As tentativas de entrar não foram verificadas."),
    ([servidor(tentativas=9), MUDO], "sem_medida", "9 tentativas no que foi lido." + FALTOU),
    ([servidor(), MUDO], "sem_medida", "Nenhuma tentativa no que foi lido." + FALTOU),
    ([servidor(desde="2026-12-29T00:00:00Z")], "sem_medida", "Nenhuma tentativa no que foi lido." + FALTOU),
    ([servidor(descartou=True)], "sem_medida", "Nenhuma tentativa no que foi lido." + FALTOU),
    ([servidor(), servidor("b", lido=False, maquina="no-1"), cluster("no-1", "m")], "sem_medida",
     "Nenhuma tentativa no que foi lido." + FALTOU),
    ([servidor(), cluster("no-1")], "sem_medida", "Nenhuma tentativa no que foi lido." + FALTOU),
    ([servidor(tentativas=9, aceita_senha="nao_sei")], "sem_medida",
     "9 tentativas. Falta confirmar se 1 servidor aceita senha."),
    ([servidor(tentativas=9), servidor("b", aceita_senha="sim")], "ok", "9 tentativas. Nenhuma entrada suspeita em aberto."),
    ([servidor(), SEM_LISTA], "sem_medida", "Nenhuma tentativa no que foi lido." + FALTOU),
    ([SEM_LISTA], "sem_medida", "As tentativas de entrar não foram verificadas."),
    ([servidor(), servidor("fora", coletado=False)], "sem_medida", "Nenhuma tentativa no que foi lido." + FALTOU),
    ([servidor(), cluster("m")], "ok", "Nenhuma tentativa em 7 dias."),
])
def test_cada_situacao_tem_a_sua_frase(alvos, estado, frase):
    assert cabeca(partes_de(relatorio(*alvos))["invasao"]) == (estado, frase)


def test_cada_entrada_tem_bloco_proprio_com_os_cinco_campos_e_sem_corte():
    varias = [suspeita(f"2026-12-28T03:{n:02d}:00Z", f"203.0.113.{n}") for n in range(12)]

    parte = html.unescape(partes_de(relatorio(servidor(achados=varias)))["invasao"])

    assert all(f"203.0.113.{n}, com a conta root" in parte for n in range(12))
    for campo in ("Quem foi", "O que aconteceu", "O que pode acontecer", "Como resolver", "Como conferir"):
        assert parte.count(f"<h4>{campo}</h4>") == 12
    assert parte.count('id="regra-entrada_suspeita"') == 1


def test_sem_nada_a_resolver_nao_lista_endereco_nem_bloco():
    parte = partes_de(relatorio(servidor(tentativas=1240)))["invasao"]

    assert "rl-problema" not in parte and "O que faltou verificar" not in parte


def test_a_ia_nao_rebaixa_a_invasao():
    r = relatorio(servidor(achados=[suspeita()]), recomendacoes=[
        {"regra": "entrada_suspeita", "titulo": "Ver depois", "porque": "x", "urgencia": "depois", "conferir": "olhe o last"}])

    partes = partes_de(r)

    assert cabeca(partes["invasao"])[0] == "agir" and "olhe o last" in partes["invasao"]
    assert "Uma coisa agora." in cabeca(partes["fazer"])[1]


def test_invasao_em_servidor_fora_da_rodada_continua_na_capa_na_parte_e_na_nota():
    r = relatorio(cluster(), servidor(achados=[suspeita()], coletado=False))

    partes = partes_de(r)
    nota = nota_geral(r["alvos"], [])

    assert cabeca(partes["invasao"])[0] == "agir"
    assert (nota["valor"], nota["faixa"], nota["limites"]["invasoes"]) == (59, "critico", 1)
    assert "1 possível invasão em aberto" in html.unescape(partes["inicio"])


def test_senha_sob_ataque_nao_muda_a_nota():
    com, sem = (nota_geral([cluster(), servidor(achados=a)], [])["valor"] for a in ([SENHA], []))

    assert com == sem


def test_o_que_faltou_diz_o_motivo_e_o_que_fazer():
    r = relatorio(servidor(tentativas=9, aceita_senha="nao_sei", ultimo_erro="2026-12-28T03:12:00Z"), MUDO,
                  servidor("curto", desde="2026-12-29T00:00:00Z", sem_conferir=2), cluster("no-1", "m"),
                  servidor("cheio", desde="2026-12-29T00:00:00Z", sem_conferir=None), servidor("fora", coletado=False), SEM_LISTA)

    parte = html.unescape(partes_de(r)["invasao"])

    assert "mudo: não deu para verificar (sem prova)." in parte
    assert "houve senha errada até 28/12/2026 às 03:12 (UTC)" in parte and "some em até 7 dias" in parte
    assert "curto: o registro só foi lido a partir de 29/12/2026" in parte and "Em 2 entradas por senha" in parte
    assert "1 máquina do cluster ficou de fora: no-1." in parte
    assert "As entradas de antes disso não puderam ser lidas." in parte and "fora: não deu para verificar (ficou fora desta rodada)." in parte
    assert "cluster: não deu para saber quais máquinas o cluster tem (a lista não foi lida)." in parte


@pytest.mark.parametrize("alvo", [MUDO, servidor(desde="2026-12-29T00:00:00Z"), servidor(tentativas=9, aceita_senha="nao_sei"),
                                  servidor(descartou=True), cluster("no-1"), SEM_LISTA],
                         ids=["mudo", "curto", "a-confirmar", "descartou", "no-do-cluster", "cluster-sem-lista"])
def test_nada_a_fazer_nao_e_dito_com_leitura_faltando(alvo):
    assert cabeca(partes_de(relatorio(servidor("lido"), alvo))["fazer"]) == ("sem_medida", "Nada a fazer no que foi lido.")


def test_inicio_sem_nota_ainda_manda_agir():
    assert cabeca(partes_de(relatorio(servidor(achados=[suspeita()])))["inicio"]) == (
        "agir", "Sem nota nesta rodada, com uma coisa para fazer agora.")
    assert cabeca(partes_de(relatorio(servidor()))["inicio"]) == ("sem_medida", "Sem nota nesta rodada.")


@pytest.mark.parametrize("alvo, legenda", [(servidor(), "tentativas em 7 dias"),
                                           (servidor(desde="2026-12-29T00:00:00Z"), "tentativas no que foi lido")])
def test_o_quadro_do_inicio_nao_promete_sete_dias_sem_ter_lido(alvo, legenda):
    assert legenda in partes_de(relatorio(alvo))["inicio"]


@pytest.mark.parametrize("r, motivo", [
    (relatorio(servidor(), opcoes={}), "é de antes da leitura do registro de entradas"),
    (relatorio({**report_mod.novo_alvo("site", "http", "https://site.exemplo.test"), "fatos": {"codigo": 200}}),
     "nenhum servidor nem cluster nesta rodada"),
])
def test_parte_que_nao_se_aplica_sai_do_menu_com_motivo(r, motivo):
    partes = partes_de(r)

    assert "invasao" not in partes and f"Invasão: {'esta rodada ' if 'antes' in motivo else ''}{motivo}" in html.unescape(partes["registro"])
