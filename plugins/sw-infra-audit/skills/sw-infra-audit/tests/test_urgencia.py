# tests/test_urgencia.py
"""O que fazer primeiro: a IA diz a urgência; calada, vale a gravidade. Nenhuma ação some."""
import pytest

from lib.regras import PARTE_DA_REGRA, REGRAS
from lib.urgencia import acoes, conferir_recomendacoes, urgencia


def achado(regra, severidade):
    return {"regra": regra, "severidade": severidade, "objeto": "x", "alvo": "c"}


def test_toda_regra_tem_parte():
    assert set(REGRAS) - set(PARTE_DA_REGRA) == set()


@pytest.mark.parametrize("item, esperada", [
    ({"urgencia": "depois", "impacto": "alto"}, "depois"),
    ({"impacto": "crítico"}, "agora"), ({"impacto": "Alto"}, "agora"),
    ({"impacto": "médio"}, "semana"), ({"impacto": "baixo"}, "depois"), ({}, "semana")])
def test_urgencia_da_ia_vence_e_a_gravidade_e_a_reserva(item, esperada):
    assert urgencia(item) == esperada


def test_problema_coberto_por_recomendacao_nao_vira_segunda_acao():
    lista = acoes([{"regra": "fila_sem_consumidor", "titulo": "Ligar o consumidor", "impacto": "alto"}],
                  [achado("fila_sem_consumidor", "high"), achado("SEC_USER_ROOT", "medium")],
                  {"fila_sem_consumidor", "SEC_USER_ROOT"})

    assert [(a["regra"], a["da_ia"], a["parte"]) for a in lista] == [
        ("fila_sem_consumidor", True, "dados"), ("SEC_USER_ROOT", False, "seguranca")]


@pytest.mark.parametrize("recomendacao, visiveis", [
    ({"titulo": "Trocar a senha"}, {"SEC_USER_ROOT"}), ({"titulo": "Fixar a versão", "regra": "SEC_IMAGE_UNPINNED"}, set())])
def test_recomendacao_sem_problema_a_vista_explica_no_proprio_cartao(recomendacao, visiveis):
    assert acoes([recomendacao], [], visiveis)[0]["parte"] is None


def test_recomendacao_de_ferramenta_conta_para_a_parte_ferramentas():
    assert acoes([{"titulo": "Ligar o alerta", "alvo": "grafana"}], [], set(), {"grafana"})[0]["assunto"] == "ferramentas"


@pytest.mark.parametrize("campo", [{"urgencia": "s3gr3do-plantado"}, {"conferir": ["s3gr3do-plantado"]}])
def test_campo_invalido_para_o_relatorio_sem_repetir_o_conteudo(campo):
    with pytest.raises(ValueError) as erro:
        conferir_recomendacoes([{"titulo": "ok"}, {"titulo": "x", **campo}])

    assert "item 2" in str(erro.value) and "s3gr3do" not in str(erro.value)
