"""Risco já decidido: sai dos achados, vai para a lista de aceites, e volta quando vence.

Aplicado DEPOIS das regras, nunca antes: se o aceite filtrasse a coleta, ninguém veria o risco
mudar de tamanho. E aceite que não casa com nada é reportado — a justificativa envelheceu junto
com o problema que ela explicava.
"""

from datetime import date, datetime, timezone

from lib.acessos import SEM_SITE, perto
from lib.regras import REGRAS_DE_ARQUIVO, REGRAS_DE_NOVIDADE

PRECEDENCIA = {"infra": 0, "projeto": 1}     # o mais específico vence


def _data(valor, onde):
    """Data ISO, sempre. Comparar texto faria "31/12/2026" nunca vencer e "19/09/2026" vencer
    sempre — silenciosamente, que é o pior jeito de errar num registro de risco aceito."""
    try:
        return date.fromisoformat(str(valor))
    except (TypeError, ValueError) as erro:
        raise ValueError(f"{onde}: data precisa ser AAAA-MM-DD, veio {valor!r}") from erro


def conferir_arquivo(aceite):
    """O aceite de arquivo secreto diz até quando, ou para quais tamanhos, ele vale: sem isso calaria outro vazamento."""
    onde = f"aceite de {aceite['regra']} em {aceite['alvo']}"
    if not aceite.get("objeto"):
        raise ValueError(f"{onde} sem objeto: ele calaria qualquer vazamento futuro")
    if ("tratado_em" in aceite) == ("tamanhos" in aceite):
        raise ValueError(f"{onde}: precisa de `tratado_em` (já tratei) ou de `tamanhos` (alarme falso), um só")
    if "tratado_em" in aceite:
        texto, formato = str(aceite["tratado_em"]), "%Y-%m-%dT%H:%M:%SZ"
        try:
            # a comparação com as entregas é de texto: `T8:00` passaria de `T09:00`
            certo = datetime.strptime(texto, formato).strftime(formato) == texto
        except ValueError:
            certo = False
        if not certo:
            raise ValueError(f"{onde}: `tratado_em` precisa ser como 2026-12-31T10:00:00Z")
        if texto > datetime.now(timezone.utc).strftime(formato):
            raise ValueError(f"{onde}: `tratado_em` está no futuro, e calaria um vazamento que ainda não aconteceu")
    elif not (isinstance(aceite["tamanhos"], list) and aceite["tamanhos"] and all(type(t) is int for t in aceite["tamanhos"])):
        raise ValueError(f"{onde}: `tamanhos` precisa ser uma lista de números")
    elif aceite["objeto"].startswith(SEM_SITE):
        raise ValueError(f"{onde}: sem saber o site, `tamanhos` calaria outros sites; use `tratado_em`")


def _mesmo_arquivo(achado, aceite):
    return (achado.get("regra") in REGRAS_DE_ARQUIVO and aceite.get("regra") in REGRAS_DE_ARQUIVO
            and (aceite.get("alvo"), aceite.get("objeto")) == (achado.get("alvo"), achado.get("objeto")))


def _cobre(aceite, entrega, variavel):
    if "tratado_em" in aceite:
        return entrega["ultima"] <= aceite["tratado_em"]
    return not variavel and entrega["tamanho"] is not None and any(perto(entrega["tamanho"], t) for t in aceite["tamanhos"])


def _casa(achado, aceite, todos):
    if aceite.get("regra") in REGRAS_DE_ARQUIVO:
        # "já tratei" e "alarme falso" se somam, e juntos têm de cobrir TODAS as respostas: a que sobra é outro vazamento
        do_caso = [a for a in todos if _mesmo_arquivo(achado, a)]
        return _mesmo_arquivo(achado, aceite) and all(
            any(_cobre(a, entrega, achado["variavel"]) for a in do_caso) for entrega in achado["entregas"])
    if aceite.get("alvo") != achado.get("alvo") or aceite.get("regra") != achado.get("regra"):
        return False
    # componente ausente no aceite = vale para o alvo inteiro (era assim antes dos componentes)
    componente = aceite.get("componente")
    if componente is not None and componente != achado.get("componente"):
        return False
    alvo_objeto = aceite.get("objeto")
    return alvo_objeto in (None, achado.get("objeto"))


def _filtrar(achados, aceite, vencido, casou, todos):
    """Tira os achados aceitos da lista. Vencido continua, marcado: o risco volta a contar
    quando a justificativa expira."""
    restantes = []
    for achado in achados:
        if not _casa(achado, aceite, todos):
            restantes.append(achado)
            continue
        casou.append(True)
        if vencido:
            achado["aceite_vencido"] = True
            restantes.append(achado)
    return restantes


def _vencido(aceite, hoje):
    revisar = aceite.get("revisar_em")
    if revisar is None:
        return False                        # sem data de revisão: vale, e o relatório mostra isso
    return _data(revisar, f"aceite de {aceite.get('alvo')}") < _data(hoje, "--at")


def aplicar(alvos, aceites, hoje):
    """Remove dos `alvos` os achados aceitos e devolve a lista de aceites para o relatório.

    Muta `alvos` de propósito: o achado aceito não pode continuar contando para a nota.
    """
    escolhidos = {}
    for aceite in aceites:
        if not aceite.get("alvo") or not aceite.get("regra"):
            raise ValueError(f"aceite sem alvo ou regra: {aceite}")
        if aceite["regra"] in ("entrada_suspeita", *REGRAS_DE_NOVIDADE) and not aceite.get("objeto"):
            raise ValueError(f"aceite de {aceite['regra']} em {aceite['alvo']} sem objeto: ele calaria qualquer invasão futura")
        if aceite["regra"] in REGRAS_DE_ARQUIVO:
            conferir_arquivo(aceite)
        # "já tratei" e "alarme falso" do mesmo caso convivem: um não substitui o outro
        chave = (aceite.get("alvo"), aceite.get("componente"), aceite.get("regra"),
                 aceite.get("objeto"), aceite.get("tratado_em"), str(aceite.get("tamanhos")))
        atual = escolhidos.get(chave)
        if atual is None or PRECEDENCIA.get(aceite.get("origem"), 0) > \
                PRECEDENCIA.get(atual.get("origem"), 0):
            novo = dict(aceite)
            if atual is not None:
                novo["sobrepoe"] = atual.get("origem")
            escolhidos[chave] = novo

    auditados = {alvo.get("nome") for alvo in alvos}
    # alvo sem coleta não tem achado: marcar obsoleto faria o usuário apagar justificativa válida
    coletados = {alvo.get("nome") for alvo in alvos if alvo.get("coletado", True)}
    saida = []
    for aceite in escolhidos.values():
        # aceite de alvo que não entrou nesta auditoria não é obsoleto: apenas não se aplica hoje
        if aceite.get("alvo") not in auditados:
            continue
        vencido = _vencido(aceite, hoje)
        casou = []
        for alvo in alvos:
            alvo["achados"] = _filtrar(alvo.get("achados", []), aceite, vencido, casou, escolhidos.values())
            for componente in alvo.get("componentes", []):
                componente["achados"] = _filtrar(componente.get("achados", []), aceite,
                                                 vencido, casou, escolhidos.values())
        saida.append({**aceite, "vencido": vencido,
                      # "era eu" vale para sempre: a entrada sai da janela, e a decisão continua certa
                      "obsoleto": not casou and aceite["alvo"] in coletados
                                  and aceite["regra"] not in ("entrada_suspeita", *REGRAS_DE_ARQUIVO, *REGRAS_DE_NOVIDADE)})
    return sorted(saida, key=lambda a: (a.get("alvo") or "", a.get("regra") or ""))
