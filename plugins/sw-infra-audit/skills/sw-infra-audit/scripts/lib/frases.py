"""A frase grande e o estado de cada parte, escritos pelos dados: nunca contradizem o número ao lado."""
from lib.html_comum import inteiro, percentual, plural

EXTENSO = ("nenhuma", "uma", "duas", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez")
ESTADOS = {"agir": "Agir agora", "atencao": "Atenção", "ok": "Tudo certo", "sem_medida": "Não medido"}
USO_DE_ATENCAO, USO_ALTO = 70, 85


def extenso(n):
    return EXTENSO[n] if n < len(EXTENSO) else inteiro(n)


def estado(urgencias, fora=False, alerta=False, medida=True):
    """Vale a primeira que casar. `urgencias` são as das ações da parte."""
    if fora or "agora" in urgencias:
        return "agir"
    if alerta or urgencias:
        return "atencao"
    return "ok" if medida else "sem_medida"


def inicio(nota, agora, parcial=False):
    urgentes = f", com {extenso(agora)} {'coisa' if agora == 1 else 'coisas'} para fazer agora." if agora else "."
    if not nota:
        return "Sem nota nesta rodada" + urgentes
    parciais = (nota.get("limites") or {}).get("parciais", 0)
    fora = nota["base"] - nota["online"] - parciais
    if fora:
        comeco = plural(fora, "serviço fora do ar", "serviços fora do ar")
    elif parciais:
        comeco = "Quase tudo no ar"
    else:
        comeco = "Tudo no ar no que foi lido" if parcial else "Tudo no ar"
    if agora:
        return comeco + urgentes
    return f"{comeco}, com alertas para acompanhar." if nota.get("com_alerta") else f"{comeco}."


def fazer(agora, resto, parcial=False):
    if not agora and not resto:
        return "Nada a fazer no que foi lido." if parcial else "Nada a fazer nesta rodada."
    if not agora:
        return "Nada urgente. O resto pode esperar."
    comeco = f"{extenso(agora).capitalize()} {'coisa' if agora == 1 else 'coisas'} agora."
    return f"{comeco} O resto pode esperar." if resto else comeco


def sistemas(conta, parcial=False):
    if not sum(conta.values()):
        return "Nenhum sistema foi medido."
    if conta.get("crit"):
        return f"{plural(conta['crit'], 'sistema está', 'sistemas estão')} fora do ar."
    if conta.get("warn"):
        return f"Quase tudo. {plural(conta['warn'], 'sistema pede', 'sistemas pedem')} atenção."
    return "No que foi lido, todos no ar." if parcial else "Sim. Todos no ar."


def maquinas(itens, fora=0):
    if fora:
        return f"{plural(fora, 'máquina está', 'máquinas estão')} fora do ar."
    medidas = [(i.get(campo), rotulo, i.get("nome")) for i in itens
               for campo, rotulo in (("memoria", "da memória"), ("disco", "do disco"), ("cpu", "da CPU"))
               if i.get(campo) is not None]
    if not medidas:
        return "O uso das máquinas não foi medido."
    cheias = {nome for uso, _, nome in medidas if uso >= USO_ALTO}
    uso, rotulo, nome = max(medidas, key=lambda m: m[0])
    if len(cheias) == 1:
        return f"Uma: {nome}, em {percentual(uso)} {rotulo}."
    if cheias:
        return f"{extenso(len(cheias)).capitalize()}. A pior é {nome}, em {percentual(uso)} {rotulo}."
    if uso >= USO_DE_ATENCAO:
        return f"Nenhuma cheia. A maior é {nome}, em {percentual(uso)} {rotulo}."
    sem_medida = len(itens) - len({nome for _, _, nome in medidas})
    if sem_medida:
        return f"Nenhuma das medidas. {plural(sem_medida, 'não foi medida', 'não foram medidas')}."
    return "Nenhuma. Todas têm folga."


def sites(certo, vencendo, fora, urls=0):
    if fora:
        return f"{plural(fora, 'endereço está', 'endereços estão')} fora do ar."
    if vencendo:
        return f"{plural(vencendo, 'certificado vence', 'certificados vencem')} em breve."
    if certo is not None:
        return f"{percentual(certo)} dos acessos dão certo."
    return f"{plural(urls, 'URL medida', 'URLs medidas')}." if urls else "Os acessos não foram medidos."


def dados(paradas, fora_do_limite, filas, servicos):
    if paradas:
        return f"{plural(paradas, 'fila está parada', 'filas estão paradas')}."
    if fora_do_limite:
        return f"{plural(fora_do_limite, 'medida fora do limite', 'medidas fora do limite')}."
    if filas:
        return "As filas estão andando."
    return (f"{plural(servicos, 'serviço de dados medido', 'serviços de dados medidos')}." if servicos
            else "Filas e bancos não foram medidos.")


def cair(itens, mediu, parcial=False):
    if not mediu:
        return "Os pontos de falha não foram medidos."
    if itens:
        return f"{plural(len(itens), 'ponto derruba', 'pontos derrubam')} mais de uma coisa."
    return "Nenhum ponto único de falha no que foi lido." if parcial else "Nenhum ponto único de falha apontado."


def seguranca(graves, outros, mediu, parcial=False):
    if not mediu:
        return "A segurança não foi medida."
    if graves:
        return f"{plural(graves, 'falha grave', 'falhas graves')} para corrigir."
    if outros:
        return f"Nada grave. {plural(outros, 'cuidado', 'cuidados')} a tomar."
    return "Nenhuma falha no que foi lido. Parte da rodada não foi lida." if parcial else "Nenhuma falha encontrada."


def invasao(com_entrada, com_senha, tentativas, lidos, faltou, a_confirmar, sites=None, novidades=None):
    """Contagens de servidores, menos `tentativas`. `sites` traz as dos sites, ou None se a rodada não os leu nem devia.
    `novidades`, o que surgiu desde a última auditoria: {"novas", "onde", "iniciais", "faltou"}.
    Vale a primeira que casar."""
    s = sites or {"clusters": 0, "lidos": 0, "faltou": 0, "pedidos": 0, "piso": False, "expostos": 0, "a_conferir": 0}
    n = novidades or {"novas": 0, "iniciais": "", "faltou": 0}
    faltas = [plural(faltou, "servidor", "servidores")] if faltou else []
    if n["faltou"]:
        faltas.append(plural(n["faltou"], "cluster", "clusters"))
    if s["faltou"]:
        faltas.append(f'os sites de {plural(s["faltou"], "cluster", "clusters")}')
    falta = f" Faltou verificar {' e '.join(faltas)}." if faltas else ""
    achou = [f"Alguém pode ter entrado em {plural(com_entrada, 'servidor', 'servidores')}."] if com_entrada else []
    if s["expostos"]:
        achou.append(plural(s["expostos"], "site pode ter entregado um arquivo secreto.", "sites podem ter entregado um arquivo secreto."))
    if achou:
        return " ".join(achou) + falta
    houve = plural(tentativas, "tentativa", "tentativas")
    if s["lidos"]:
        pedidos = ("mais de " if s["piso"] else "") + plural(s["pedidos"], "pedido", "pedidos") + " de arquivo secreto nos sites"
        houve = f"{houve} nos servidores e {pedidos}" if lidos else pedidos[0].upper() + pedidos[1:]
    pedem = [f"{plural(com_senha, 'servidor precisa', 'servidores precisam')} fechar a senha."] if com_senha else []
    if s["a_conferir"]:
        pedem.append(f'Confira {plural(s["a_conferir"], "site", "sites")}.')
    if n["novas"]:
        pedem.append(f'Confira {plural(n["novas"], "novidade", "novidades")} em {n["onde"]}.')
    if n["iniciais"]:
        pedem.append(f'Confira quem tem acesso a {n["iniciais"]}.')
    if pedem and not lidos and not s["lidos"]:
        return f"{' '.join(pedem)} As tentativas de entrar não foram verificadas.{falta}"
    if pedem:
        return f"{houve}. {' '.join(pedem)}{falta}"
    if not lidos and not s["lidos"]:
        return f"As tentativas de invasão não foram verificadas.{falta}" if s["clusters"] else "As tentativas de entrar não foram verificadas."
    nada = not tentativas and not s["pedidos"]
    if falta:
        return ("Nenhuma tentativa no que foi lido." if nada else f"{houve} no que foi lido.") + falta
    if a_confirmar:
        return f"{houve}. Falta confirmar se {plural(a_confirmar, 'servidor aceita', 'servidores aceitam')} senha."
    if nada:
        return "Nenhuma tentativa em 7 dias."
    return f"{houve}. " + ("Nada suspeito em aberto." if s["lidos"] else "Nenhuma entrada suspeita em aberto.")


def ferramentas(ajustes, lidas):
    if not lidas:
        return "Nenhuma ferramenta respondeu."
    return f"{plural(ajustes, 'ajuste sugerido', 'ajustes sugeridos')}." if ajustes else "Nada a ajustar."


def registro(aceites, vencidos):
    if vencidos:
        return f"{plural(vencidos, 'risco aceito venceu', 'riscos aceitos venceram')}."
    return f"{plural(aceites, 'risco aceito', 'riscos aceitos')} por você." if aceites else "Nenhum risco aceito."
