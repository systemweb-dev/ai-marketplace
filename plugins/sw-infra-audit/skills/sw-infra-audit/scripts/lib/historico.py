"""Diff contra a execução anterior. A chave inclui o ALVO — sem ele, dois serviços de mesmo nome
em alvos diferentes viram o mesmo achado, e o histórico mente.
"""
import json
from pathlib import Path

from lib import acesso_novo, acessos
from lib.regras import REGRAS_DE_INVASAO, REGRAS_DE_NOVIDADE

# o v2 não tinha componentes; comparar com ele vale, desde que o relatório diga a ressalva.
# Recusar em silêncio faria a seção "desde a auditoria anterior" mentir por omissão.
ESQUEMAS_COMPARAVEIS = (2, 3)


def _relatorio(pasta):
    arquivo = Path(pasta) / "report.json"
    if not arquivo.exists():
        return None
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
    except (ValueError, UnicodeDecodeError, OSError):
        return None                       # pasta-irmã com lixo não pode matar a auditoria
    if not isinstance(dados, dict):
        return None
    return dados if dados.get("schema_version") in ESQUEMAS_COMPARAVEIS else None


def _anteriores(pasta_atual, com_a_atual=False):
    """As pastas irmãs com report.json comparável (schema 2 ou 3), da mais nova para a mais antiga.
    O layout v1 fica de fora."""
    atual = Path(pasta_atual).resolve()
    if not atual.parent.is_dir():
        return               # primeira auditoria do projeto: a pasta ainda nem existe
    for pasta in sorted((p for p in atual.parent.iterdir() if p.is_dir()
                         and (p.name < atual.name or com_a_atual and p == atual)), reverse=True):
        relatorio = _relatorio(pasta)
        if relatorio is not None:
            yield pasta, relatorio


def pasta_anterior(pasta_atual):
    return next((pasta for pasta, _ in _anteriores(pasta_atual)), None)


def _logins(alvo):
    return (alvo.get("fatos") or {}).get("logins") or {}


def _lido(alvo):
    fatos = alvo.get("fatos") or {}
    return any((fatos.get(leitura) or {}).get("lido") for leitura in ("logins", "acessos"))


def trazer_entradas_abertas(pasta_atual, alvos):
    """Possível invasão fica aberta até o dono resolver, mesmo que o registro já não a mostre.

    Vale a rodada mais nova em que o alvo foi lido ou em que havia uma em aberto: a que não o leu nem
    trouxe nada não prova que acabou. A própria pasta conta: refazer a rodada nela apagaria o que ela achou.
    """
    faltam = {a["nome"]: a for a in alvos if a.get("tipo") in ("host", "docker")}
    for _, relatorio in _anteriores(pasta_atual, com_a_atual=True) if faltam else ():
        for antigo in relatorio.get("alvos", []):
            alvo = faltam.get(antigo.get("nome"))
            abertas = [f for f in antigo.get("achados") or [] if f.get("regra") in REGRAS_DE_INVASAO]
            if alvo is None or not (abertas or _lido(antigo)):
                continue
            del faltam[antigo["nome"]]
            ja_vistas = {f.get("objeto"): f for f in alvo["achados"]}
            for aberta in abertas:
                nova = ja_vistas.get(aberta.get("objeto"))
                if nova is None:
                    alvo["achados"].append(aberta)
                elif aberta["regra"] == "arquivo_exposto":
                    acessos.juntar(nova, aberta)
        if not faltam:
            return


def _acesso(alvo):
    return (alvo.get("fatos") or {}).get("acesso_novo") or {"fontes": {}, "contas": None}


def comparar_acesso(pasta_atual, alvos, em):
    """Acrescenta a cada alvo o que surgiu desde a última rodada que leu cada coisa, e o que segue aberto.

    A própria pasta conta como rodada anterior: refazer nela não pode apagar nem repetir o que ela achou.
    """
    acesso_novo.repartir(alvos)
    memoria = {a["nome"]: {"base": {}, "contas": None, "abertos": None} for a in alvos if a.get("tipo") in ("host", "docker")}
    for _, relatorio in _anteriores(pasta_atual, com_a_atual=True) if memoria else ():
        for antigo in relatorio.get("alvos", []):
            m = memoria.get(antigo.get("nome"))
            if m is None or not (relatorio.get("opcoes") or {}).get("acesso_novo"):
                continue
            if m["abertos"] is None:                  # toda rodada carrega o que está aberto: basta a mais nova
                m["abertos"] = [a for a in antigo.get("achados") or [] if a.get("regra") in REGRAS_DE_NOVIDADE]
            lido = _acesso(antigo)
            for fonte, escopos in lido["fontes"].items():
                for onde, dados in escopos.items():
                    leituras = m["base"].setdefault((fonte, onde), [])
                    # uma leitura inteira encerra a busca; a que leu em parte não diz o que faltou nela
                    if dados["lido"] != "nao" and not (leituras and leituras[-1][0]["lido"] == "sim" and not leituras[-1][0]["sem_ler"]
                                                       and not leituras[-1][0].get("cedidos")):
                        leituras.append((dados, relatorio["generated_at"]))
            if m["contas"] is None and lido["contas"] is not None:
                m["contas"] = (lido["contas"], relatorio["generated_at"])
    for alvo in alvos:
        if m := memoria.get(alvo["nome"]):
            alvo["achados"] += acesso_novo.comparar(alvo["nome"], (alvo.get("fatos") or {}).get("acesso_novo"), m["base"], m["contas"],
                                                m["abertos"] or [], em)


def _chaves(relatorio, com_componente=True):
    """A chave inclui o COMPONENTE: duas filas com o mesmo problema no mesmo alvo são dois
    achados distintos, e o histórico precisa distinguir 'resolveu uma' de 'resolveu as duas'.

    `com_componente=False` é para comparar com um relatório v2, que não tinha essa dimensão:
    lá, o mesmo achado teria chave diferente dos dois lados e apareceria como resolvido E como
    novo ao mesmo tempo — a primeira rodada v3 de qualquer projeto existente anunciaria como
    resolvido o que continua no ar.
    """
    return {(a.get("nome"), (f.get("componente") or "") if com_componente else "",
             f.get("regra"), f.get("objeto") or "")
            for a in relatorio.get("alvos", []) for f in a.get("achados", [])}


def _formatar(chaves):
    """`alvo · componente · regra · objeto`, pulando o componente quando não há — o texto vai
    para o relatório e um separador vazio no meio só confunde quem lê."""
    return sorted(" · ".join(parte for parte in (alvo, componente, regra, objeto) if parte)
                  for alvo, componente, regra, objeto in chaves)


def comparar(anterior, atual, nome_anterior):
    mesmo_formato = anterior.get("schema_version") == atual.get("schema_version")
    antes = _chaves(anterior, com_componente=mesmo_formato)
    agora = _chaves(atual, com_componente=mesmo_formato)
    # sem saber se o servidor ainda aceita senha, não dá para dizer que ele a fechou
    lidos = {a.get("nome") for a in atual.get("alvos", [])
             if _logins(a).get("lido") and _logins(a).get("aceita_senha") != "nao_sei"}
    # e a dúvida que saiu dos 7 dias não foi resolvida por ninguém
    # e a novidade some também quando o dono a aceita, ou quando muda de novo
    resolvidos = {c for c in antes - agora
                  if c[2] not in ("arquivo_a_conferir", *REGRAS_DE_NOVIDADE) and (c[2] != "senha_sob_ataque" or c[0] in lidos)}
    saida = {"vs": nome_anterior,
             "resolvidos": _formatar(resolvidos),
             "novos": _formatar(agora - antes),
             "nota_anterior": (anterior.get("nota_geral") or {}).get("valor")}
    if not mesmo_formato:
        saida["aviso"] = ("formato anterior: a comparação ignora o componente, que não existia "
                          "no relatório anterior")
    return saida
