# tests/test_novidades_no_relatorio.py
"""A novidade na parte "Invasão": pede para conferir, não mexe na nota e nunca cala o que não foi lido."""
import html

import pytest

import build_report as br
from lib import acesso_novo as an, remediacao
from lib.nota import nota_geral
from tests.test_parte_invasao import MUDO, cabeca, cluster, partes_de, relatorio, servidor, suspeita

NOVA = {"regra": "chave_nova", "severidade": "low", "objeto": "abc visto em 2026-12-30T10:00:00Z", "onde": "banco-01 · volta",
        "quem": "A leitura não mostra quem fez.", "aconteceu": "A chave apareceu entre a auditoria de 20/12/2026 e a de 30/12/2026."}
INICIAL = {"regra": "acesso_inicial", "severidade": "low", "objeto": "ponto de partida x", "onde": "banco-01", "quem": "Quem já tinha acesso.",
           "aconteceu": "Primeira leitura.", "lista": [f"Chave de acesso c{n}" for n in range(30)]}
INTEIRO = {"maquina": "m", "faltas": [], "contas": [], "fontes": {"tarefas": {"/etc/cron.d": an.escopo()}}}
FALTA = {**INTEIRO, "fontes": {"tarefas": {"/etc/cron.d": an.escopo("nao", an.SEM_PERMISSAO)}}}


def com(alvo, acesso=INTEIRO, achados=()):
    alvo["fatos"]["acesso_novo"] = acesso
    alvo["achados"] += [dict(a, alvo=alvo["nome"], como_resolver=remediacao.para(a["regra"])) for a in achados]
    return alvo


@pytest.mark.parametrize("alvos, estado, frase", [
    (lambda: [com(servidor(tentativas=9), achados=[NOVA, NOVA])], "atencao", "9 tentativas. Confira 2 novidades em 1 servidor."),
    (lambda: [com(servidor(tentativas=9), achados=[INICIAL])], "atencao", "9 tentativas. Confira quem tem acesso a 1 servidor."),
    (lambda: [com(servidor(tentativas=9), FALTA, [NOVA])], "atencao", "9 tentativas. Confira 1 novidade em 1 servidor. Faltou verificar 1 servidor."),
    (lambda: [com(servidor(tentativas=9), FALTA)], "sem_medida", "9 tentativas no que foi lido. Faltou verificar 1 servidor."),
    (lambda: [com(servidor(achados=[suspeita()], tentativas=9), achados=[NOVA])], "agir", "Alguém pode ter entrado em 1 servidor."),
    (lambda: [com(cluster(), achados=[NOVA])], "atencao", "Confira 1 novidade em 1 cluster. As tentativas de entrar não foram verificadas."),
    (lambda: [servidor(tentativas=9), com(cluster("m"), FALTA)], "sem_medida", "9 tentativas no que foi lido. Faltou verificar 1 cluster."),
    (lambda: [com(servidor(tentativas=9))], "ok", "9 tentativas. Nenhuma entrada suspeita em aberto."),
])
def test_frase_e_estado(alvos, estado, frase):
    assert cabeca(partes_de(relatorio(*alvos()))["invasao"]) == (estado, frase)


def test_bloco_com_os_cinco_campos_a_lista_inteira_e_a_ressalva():
    parte = html.unescape(partes_de(relatorio(com(servidor(), achados=[NOVA, INICIAL])))["invasao"])

    for campo in ("Quem foi", "O que aconteceu", "O que pode acontecer", "Como resolver", "Como conferir"):
        assert parte.count(f"<h4>{campo}</h4>") == 2
    assert all(f"<li>Chave de acesso c{n}</li>" in parte for n in range(30))
    assert parte.index("Chave de acesso nova no servidor") < parte.index("Confira quem já tem acesso")
    assert "banco-01 · volta" in parte and "pode apagar os próprios rastros" in parte


def test_o_que_faltou_traz_o_motivo_e_o_que_fazer():
    parte = html.unescape(partes_de(relatorio(com(servidor(), FALTA)))["invasao"])

    assert f"banco-01: não deu para ver as tarefas em /etc/cron.d ({an.SEM_PERMISSAO})." in parte


def test_novidade_nao_mexe_na_nota_e_a_ia_nao_a_torna_urgente():
    com_ela, sem = (nota_geral([cluster(), com(servidor(), achados=a)], [])["valor"] for a in ([NOVA], []))
    r = relatorio(com(servidor(), achados=[NOVA]), recomendacoes=[
        {"regra": "chave_nova", "titulo": "Ver", "porque": "x", "urgencia": "agora", "conferir": "y"}])

    assert com_ela == sem and "agora." not in cabeca(partes_de(r)["fazer"])[1]
