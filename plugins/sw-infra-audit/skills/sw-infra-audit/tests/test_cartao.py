from lib import cartao, remediacao

BACKUP = {"regra": "backup_atrasado", "alvo": "banco-01", "componente": "mariadb", "objeto": "mariadb",
          "severidade": "high", "detalhe": "backup mais novo com 5 dias; o limite é 2",
          "como_resolver": remediacao.para("backup_atrasado")}


def test_cobrados_tira_o_esperado():
    esperado = {"regra": "OPS_JOB_COMPLETED", "alvo": "a", "severidade": "low"}
    assert cartao.cobrados([BACKUP, esperado]) == [BACKUP]
