"""Registro explícito de regras — a única lista enumerável de tudo que vira achado.

Antes, os identificadores eram literais no corpo das funções de `rules.py`, e o coletor http
criava os seus por fora. Enumerar isso exigia ler AST; e o que não se enumera não se cobra —
por isso era possível existir achado sem remediação, e por isso `rule_meta` carregava uma
entrada morta (`OPS_SERVICE_DOWN`, que nenhum produtor emite).

`esperada = True` marca a regra que descreve comportamento NORMAL: o proxy monta o docker.sock
porque é assim que ele descobre serviços; um job de migração em 0 réplicas concluiu. Essas não
pesam na nota e não exigem arquivo de remediação — dizer "corrija" ali seria ruído.

A severidade aqui é a PADRÃO da regra; o achado pode trazer a sua (o vocabulário antigo usa
`crit/high/med/low`, o novo usa `critical/high/medium/low/info`).
"""

REGRAS = {
    # --- segurança (lib/rules.py)
    "SEC_PRIVILEGED":           {"severidade_padrao": "high",   "origem": "rules", "esperada": False},
    "SEC_DOCKER_SOCK":          {"severidade_padrao": "high",   "origem": "rules", "esperada": False},
    "SEC_DOCKER_SOCK_EXPECTED": {"severidade_padrao": "low",    "origem": "rules", "esperada": True},
    "SEC_PORT_EXPOSED":         {"severidade_padrao": "medium", "origem": "rules", "esperada": False},
    "SEC_IMAGE_UNPINNED":       {"severidade_padrao": "medium", "origem": "rules", "esperada": False},
    "SEC_USER_ROOT":            {"severidade_padrao": "medium", "origem": "rules", "esperada": False},
    # --- operação (lib/rules.py)
    "OPS_NODE_DOWN":            {"severidade_padrao": "high",   "origem": "rules", "esperada": False},
    "OPS_NODE_DRAIN":           {"severidade_padrao": "low",    "origem": "rules", "esperada": False},
    "OPS_SERVICE_STOPPED":      {"severidade_padrao": "medium", "origem": "rules", "esperada": False},
    "OPS_REPLICAS_DEGRADED":    {"severidade_padrao": "medium", "origem": "rules", "esperada": False},
    "OPS_TASK_FAILING":         {"severidade_padrao": "medium", "origem": "rules", "esperada": False},
    "OPS_NO_HEALTHCHECK":       {"severidade_padrao": "low",    "origem": "rules", "esperada": False},
    "OPS_NO_LIMITS":            {"severidade_padrao": "low",    "origem": "rules", "esperada": False},
    "OPS_ENGINE_DRIFT":         {"severidade_padrao": "low",    "origem": "rules", "esperada": False},
    "OPS_JOB_COMPLETED":        {"severidade_padrao": "low",    "origem": "rules", "esperada": True},
    "OPS_TLS_EXPIRED":          {"severidade_padrao": "high",   "origem": "rules", "esperada": False},
    "OPS_TLS_EXPIRING":         {"severidade_padrao": "medium", "origem": "rules", "esperada": False},
    "OPS_DAEMON_UNREACHABLE":   {"severidade_padrao": "high",   "origem": "rules", "esperada": False},
    # --- coletor http
    "certificado_vencendo":     {"severidade_padrao": "high",    "origem": "coletor_http", "esperada": False},
    "sem_tls":                  {"severidade_padrao": "medium",  "origem": "coletor_http", "esperada": False},
    "http_fora_do_ar":          {"severidade_padrao": "critical", "origem": "coletor_http", "esperada": False},
    "http_resposta_de_erro":    {"severidade_padrao": "medium",  "origem": "coletor_http", "esperada": False},
    # --- coletor host (descoberta): `servico_declarado_ausente` é a única regra que nasce de
    # ausência, e só quando a fonte que originou o componente respondeu.
    "servico_declarado_ausente": {"severidade_padrao": "high",  "origem": "coletor_host", "esperada": False},
    "SEC_BIND_ALL_INTERFACES":   {"severidade_padrao": "medium", "origem": "coletor_host", "esperada": False},
    # --- limiar de pergunta canônica (lib/perguntas.py)
    # A primeira regra da skill que nasce de uma MEDIDA, e não de como o serviço está declarado.
    # Por isso depende de coleta que respondeu: `sem_dados` nunca vira este achado.
    "fila_sem_consumidor":      {"severidade_padrao": "high",    "origem": "limiar", "esperada": False},
    # --- capacidade da máquina (lib/capacidade.py): só resposta com número produz achado
    "disco_quase_cheio":        {"severidade_padrao": "high",    "origem": "capacidade", "esperada": False},
    "memoria_sem_folga":        {"severidade_padrao": "medium",  "origem": "capacidade", "esperada": False},
    # --- produto em host (lib/limites_produto.py): só resposta com número produz achado
    "backup_atrasado":          {"severidade_padrao": "high",    "origem": "produto", "esperada": False},
    "conexoes_no_limite":       {"severidade_padrao": "medium",  "origem": "produto", "esperada": False},
    "servico_reiniciando":      {"severidade_padrao": "medium",  "origem": "produto", "esperada": False},
    # --- quem tentou entrar por SSH (lib/logins.py)
    "entrada_suspeita":         {"severidade_padrao": "critical", "origem": "logins", "esperada": False},
    "senha_sob_ataque":         {"severidade_padrao": "medium",  "origem": "logins", "esperada": False},
    # --- site que entregou arquivo secreto (lib/acessos.py)
    "arquivo_exposto":          {"severidade_padrao": "critical", "origem": "acessos", "esperada": False},
    "arquivo_a_conferir":       {"severidade_padrao": "low",     "origem": "acessos", "esperada": False},
    # --- o que passou a dar poder sobre o servidor (lib/acesso_novo.py)
    "chave_nova":               {"severidade_padrao": "low",     "origem": "acesso", "esperada": False},
    "tarefa_nova":              {"severidade_padrao": "low",     "origem": "acesso", "esperada": False},
    "porta_nova":               {"severidade_padrao": "low",     "origem": "acesso", "esperada": False},
    "container_com_poder":      {"severidade_padrao": "low",     "origem": "acesso", "esperada": False},
    "acesso_inicial":           {"severidade_padrao": "low",     "origem": "acesso", "esperada": False},
}

# Fica aberta até o dono responder, limita a nota a 59 e deixa o alvo vermelho.
REGRAS_DE_INVASAO = ("entrada_suspeita", "arquivo_exposto")
# Para o aceite, as duas são o mesmo caso: a evidência pode ficar mais forte de uma rodada para a outra.
REGRAS_DE_ARQUIVO = ("arquivo_exposto", "arquivo_a_conferir")
# Pode ter sido o dono: fica aberta até ele responder, mas não mexe na nota nem na saúde.
REGRAS_DE_NOVIDADE = ("chave_nova", "tarefa_nova", "porta_nova", "container_com_poder", "acesso_inicial")


# Em que parte do relatório o problema é explicado. Lista fechada, sem padrão: regra nova sem parte
# quebra o teste, em vez de cair calada num assunto qualquer.
PARTE_DA_REGRA = {regra: parte for parte, regras in {
    "invasao": ("entrada_suspeita", "senha_sob_ataque", *REGRAS_DE_ARQUIVO, *REGRAS_DE_NOVIDADE),
    "seguranca": ("SEC_PRIVILEGED", "SEC_DOCKER_SOCK", "SEC_DOCKER_SOCK_EXPECTED", "SEC_PORT_EXPOSED",
                  "SEC_IMAGE_UNPINNED", "SEC_USER_ROOT", "SEC_BIND_ALL_INTERFACES"),
    "dados": ("fila_sem_consumidor", "backup_atrasado", "conexoes_no_limite"),
    "maquinas": ("disco_quase_cheio", "memoria_sem_folga", "OPS_NODE_DOWN", "OPS_NODE_DRAIN", "OPS_ENGINE_DRIFT",
                 "OPS_DAEMON_UNREACHABLE", "OPS_TLS_EXPIRED", "OPS_TLS_EXPIRING", "servico_reiniciando",
                 "servico_declarado_ausente"),
    "sites": ("sem_tls", "certificado_vencendo", "http_fora_do_ar", "http_resposta_de_erro"),
    "sistemas": ("OPS_SERVICE_STOPPED", "OPS_REPLICAS_DEGRADED", "OPS_TASK_FAILING", "OPS_NO_HEALTHCHECK",
                 "OPS_NO_LIMITS", "OPS_JOB_COMPLETED"),
}.items() for regra in regras}


def severidade(regra, padrao="info"):
    return REGRAS.get(regra, {}).get("severidade_padrao", padrao)


def esperada(regra):
    return REGRAS.get(regra, {}).get("esperada", False)


def exigem_remediacao():
    """As regras que precisam de arquivo em references/remediacao/.

    Regra esperada fica de fora: ela descreve o normal, não um problema a corrigir.
    """
    return {id_ for id_, meta in REGRAS.items() if not meta["esperada"]}
