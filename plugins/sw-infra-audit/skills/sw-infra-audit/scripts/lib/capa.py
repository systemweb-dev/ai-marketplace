import math
import re
from datetime import datetime

from lib import remediacao, servicos_host
from lib.blocos.consumo import _cores as nucleos
from lib.blocos.entrada import FAIXA_DE_LATENCIA
from lib.blocos.maquinas import _tom as tom_de_uso
from lib.coletores.http import DIAS_DE_ALERTA
from lib.estado_servico import com_alerta, estado_de, replicas_de
from lib.html_comum import SEM_DADO, _e, inteiro, medido, nao_medido, painel, percentual, plural, tamanho
from lib.nota import _aceitos, _conta_do_alvo
from lib.regras import REGRAS, esperada
from lib.rule_meta import meta
from lib.stacks import no_alvo, stack_of, varios_alvos
from lib.triagem import ORDEM_SEVERIDADE

METRICAS = (("erros", "Erros nos sites"), ("resposta", "Tempo de resposta"),
            ("cpu", "CPU das máquinas"), ("memoria", "Memória"), ("disco", "Disco"))
ERROS_ATENCAO, ERROS_CRITICO = 1, 5
CIRCUNFERENCIA = 2 * math.pi * 46
MAXIMO_DE_NOMES = 5
REDUNDANCIA_BOA, REDUNDANCIA_MEDIA = 80, 60
MAXIMO_DE_FALTOU = 6
GRAVIDADE = {"critical": "crítico", "high": "alto", "medium": "médio", "low": "baixo"}
ORDEM_ESTADO = ("fora", "parcial", "sem_dado", "alerta", "online", "proposital")
ROTULO_ESTADO = {"fora": "Fora do ar", "parcial": "Parcial",
                 "sem_dado": "Sem dado", "alerta": "Online, com alerta", "online": "Online", "proposital": "Parado de propósito"}
TOM_ESTADO = {"fora": "crit", "parcial": "warn", "sem_dado": "warn", "alerta": "warn",
              "online": "ok", "proposital": "neutro"}
ID_DE_REGRA = re.compile(r"\b(?:" + "|".join(sorted(REGRAS, key=len, reverse=True))
                         + r"|(?:OPS|SEC)_[A-Z0-9_]+)\b")
COLUNAS_SAUDE = (("Sistema", "bl-e", 21), ("Online", "bl-d", 8), ("Estado", "bl-e", 14),
                 ("Disponível (7 dias)", "bl-d", 13), ("Resposta", "bl-d", 10), ("CPU", "bl-e", 17),
                 ("Memória", "bl-e", 17))


def _nome_da_regra(regra):
    rotulo = meta(regra)["label"]
    if rotulo != regra:
        return rotulo
    bloco = remediacao.para(regra)
    return bloco["titulo"] if bloco else regra.split("_", 1)[-1].replace("_", " ").capitalize()


def _legivel(texto):
    """A recomendação vem do agente e o histórico traz a chave do achado: nos dois pode vir id."""
    return ID_DE_REGRA.sub(lambda casou: _nome_da_regra(casou.group()),
                           "" if texto is None else str(texto))


def _e_mais(total, visiveis):
    return f" e mais {total - visiveis}" if total > visiveis else ""


def _data_curta(texto):
    casou = re.search(r"\d{4}-(\d{2})-(\d{2})", str(texto))
    return f"{casou.group(2)}/{casou.group(1)}" if casou else str(texto)


def _data_completa(carimbo):
    try:
        return datetime.fromisoformat(str(carimbo).replace("Z", "+00:00")).strftime("%d/%m/%Y")
    except ValueError:
        return str(carimbo)


def _contexto(ctx):
    nomes = [a.get("nome") for a in ctx.get("alvos") or [] if a.get("coletado", True) and a.get("nome")]
    partes = [", ".join(nomes[:MAXIMO_DE_NOMES]) + _e_mais(len(nomes), MAXIMO_DE_NOMES)] if nomes else []
    if ctx.get("gerado_em"):
        partes.append(f'Auditoria de {_data_completa(ctx["gerado_em"])}')
    anterior = (ctx.get("historico") or {}).get("vs")
    if anterior:
        partes.append(f"comparada com {_data_curta(anterior)}")
    return f'<div class="bl-hm">{_e(" · ".join(partes))}</div>' if partes else ""


def _curtos(nomes):
    """Sem o prefixo da stack, exceto quando dois serviços ficariam com o mesmo nome."""
    sem_stack = [n.split("_", 1)[-1] for n in nomes]
    return [curto if sem_stack.count(curto) == 1 else nome for nome, curto in zip(nomes, sem_stack)]


def enderecos_fora(alvos, aceites):
    return [a.get("nome") for a in alvos if a.get("coletado", True) and a.get("tipo") == "http"
            and _conta_do_alvo(a, aceites)["fora"]]


def _nomes_por_estado(ctx):
    """Quem pede atenção, em ordem de gravidade: `fora`, `parcial` e `alerta`."""
    aceites = ctx.get("aceites") or []
    nomes = {"fora": enderecos_fora(ctx.get("alvos") or [], aceites), "parcial": [], "alerta": []}
    for alvo in ctx.get("alvos") or []:
        if not alvo.get("coletado", True) or alvo.get("tipo") == "http":
            continue
        if alvo.get("tipo") == "host":
            servicos, aceitos = servicos_host.servicos(alvo), servicos_host.aceitos(alvo, aceites)
        else:
            servicos = (alvo.get("fatos") or {}).get("services")
            aceitos = _aceitos(alvo, aceites)
        for s in servicos if isinstance(servicos, list) else []:
            estado = estado_de(s, aceitos)
            if com_alerta(s, aceitos):
                nomes["alerta"].append(s.get("name"))
            elif estado in ("fora", "parcial"):
                nomes[estado].append(s.get("name"))
    todos = [str(n) for grupo in nomes.values() for n in grupo]
    curto = dict(zip(todos, _curtos(todos)))
    return {estado: [curto[n] for n in sorted(map(str, grupo))] for estado, grupo in nomes.items()}


def _anel(nota):
    arco = CIRCUNFERENCIA * min(max(nota["valor"], 0), 100) / 100
    return (f'<svg class="bl-nota bl-f-{nota["faixa"]}" viewBox="0 0 112 112" role="img" aria-label="Nota {nota["valor"]} de 100">'
            '<circle class="bl-nota-f" cx="56" cy="56" r="46"/>'
            f'<circle class="bl-nota-v" cx="56" cy="56" r="46" stroke-dasharray="{arco:.1f} '
            f'{CIRCUNFERENCIA:.1f}" transform="rotate(-90 56 56)"/>'
            f'<text x="56" y="67" text-anchor="middle" class="bl-nota-n">{nota["valor"]}</text></svg>')


def _limitada(nota):
    return nota.get("teto") is not None and nota["valor"] == nota["teto"]


def _nomes_da_barra(nomes):
    """Até cinco nomes no total, do mais grave ao mais leve. Grupo sem vaga mostra só a contagem."""
    vagas, partes = MAXIMO_DE_NOMES, []
    for estado, rotulo in (("fora", "Fora"), ("parcial", "Parcial"), ("alerta", "Com alerta")):
        grupo = nomes[estado]
        if not grupo:
            continue
        visiveis = grupo[:vagas]
        vagas -= len(visiveis)
        lista = f'{", ".join(visiveis)}{_e_mais(len(grupo), len(visiveis))}' if visiveis else str(len(grupo))
        partes.append(f"{rotulo}: {lista}")
    return f'<small>{_e(". ".join(partes))}</small>' if partes else ""


def _citados(nomes):
    visiveis = nomes[:MAXIMO_DE_NOMES]
    return f' ({", ".join(visiveis)}{_e_mais(len(nomes), len(visiveis))})' if visiveis else ""


def _causas_do_teto(nota, nomes):
    limites = nota.get("limites") or {}
    if nota["teto"] <= 59:
        return [c for c in (
            limites.get("fora") and plural(limites["fora"], "serviço fora do ar", "serviços fora do ar")
            + _citados(nomes["fora"]),
            limites.get("invasoes") and plural(limites["invasoes"], "possível invasão em aberto", "possíveis invasões em aberto"),
            limites.get("arquivos") and plural(limites["arquivos"], "arquivo secreto entregue por site", "arquivos secretos entregues por sites"),
            limites.get("nos_fora") and plural(limites["nos_fora"], "nó fora do ar", "nós fora do ar")) if c]
    regras = [_nome_da_regra(r) for r in limites.get("regras_altas") or []]
    return [c for c in (
        limites.get("parciais") and plural(limites["parciais"], "serviço parcial", "serviços parciais")
        + _citados(nomes["parcial"]),
        limites.get("altos") and plural(limites["altos"], "problema alto", "problemas altos")
        + _citados(regras)) if c]


def _por_que(nota, nomes):
    alerta = nota.get("com_alerta", 0)
    fatos = [f'Serviços: {nota["online"]} de {nota["base"]} online'
             + (f", {alerta} com alerta." if alerta else ".")]
    if nota.get("parcial"):
        fatos.append("Nota parcial: nem tudo foi medido.")
    parcelas = nota.get("parcelas") or {}
    if "estabilidade" in parcelas:
        valor = parcelas["estabilidade"]
        nivel = ("boa" if valor >= REDUNDANCIA_BOA else "média" if valor >= REDUNDANCIA_MEDIA else "baixa") \
            if valor is not None else None
        fatos.append(f"Redundância {nivel}: {valor}%." if nivel else "Redundância não medida.")
    if "praticas" in parcelas:
        valor = parcelas["praticas"]
        fatos.append("Boas práticas não medidas." if valor is None else f"Boas práticas: {valor}%.")
    if _limitada(nota):
        causas = _causas_do_teto(nota, nomes)
        fatos.append(f'Nota limitada a {nota["teto"]}: {_lista(causas)}.' if causas
                     else f'Nota limitada a {nota["teto"]}.')
    return f'<p class="bl-porque"><b>Por que esta nota:</b> {_e(" ".join(fatos))}</p>'


def _quem_age(regra):
    if regra.startswith("SEC_") or regra in ("sem_tls", "certificado_vencendo"):
        return "Segurança"
    return "Aplicação" if regra.startswith("fila_") else "Infraestrutura"


def _por_que_importa(regra, quantos):
    ocorrencias = plural(quantos, "ocorrência", "ocorrências")
    motivo = re.split(r"(?<=\.)\s", meta(regra)["why"], maxsplit=1)[0]
    return f"{ocorrencias}. {motivo}".strip()


def _problemas_prioritarios(achados, regras_das_recomendacoes):
    grupos = {}
    for a in achados:
        regra = a.get("regra")
        if regra and a.get("severidade") in GRAVIDADE and regra not in regras_das_recomendacoes \
                and not a.get("esperada") and not esperada(regra):
            grupos.setdefault(regra, []).append(ORDEM_SEVERIDADE.index(a["severidade"]))
    ordem = sorted(grupos, key=lambda regra: (min(grupos[regra]), -len(grupos[regra]), regra))
    return [{"impacto": GRAVIDADE[ORDEM_SEVERIDADE[min(grupos[regra])]], "titulo": _nome_da_regra(regra),
             "porque": _por_que_importa(regra, len(grupos[regra])), "alvo": _quem_age(regra), "regra": regra}
            for regra in ordem]


def _exemplos(itens):
    return f'<span>{_e(_legivel(itens[0]))}{_e_mais(len(itens), 1)}</span>' if itens else ""


def _mudou(h, nota):
    if not h:
        return ""
    novos, resolvidos = h.get("novos") or [], h.get("resolvidos") or []
    titulo = f'Desde {_data_curta(h["vs"])}' if h.get("vs") else "Desde a última auditoria"
    linhas = (f'<li><b class="bl-c-ok">{len(resolvidos)} {"resolvido" if len(resolvidos) == 1 else "resolvidos"}</b>'
              f'{_exemplos(resolvidos)}</li>'
              f'<li><b class="bl-c-warn">{len(novos)} {"novo" if len(novos) == 1 else "novos"}</b>{_exemplos(novos)}</li>')
    anterior = h.get("nota_anterior")
    if anterior is not None and nota:
        tom = "ok" if nota["valor"] > anterior else "crit" if nota["valor"] < anterior else "warn"
        linhas += f'<li><b class="bl-c-{tom}">nota {_e(anterior)} → {nota["valor"]}</b></li>'
    aviso = f'<p class="bl-mini">{_e(h["aviso"])}</p>' if h.get("aviso") else ""
    return f'<div><h2 class="bl-tit">{_e(titulo)}</h2><ul class="bl-mudou">{linhas}</ul>{aviso}</div>'


def linha_tendencia(valores):
    if len(valores) < 2:
        return ""
    alto, baixo = max(valores), min(valores)
    amplitude = (alto - baixo) or 1
    pontos = " ".join(f"{i * 100 / (len(valores) - 1):.1f},{26 - (v - baixo) * 22 / amplitude:.1f}"
                      for i, v in enumerate(valores))
    return ('<svg class="bl-spark" viewBox="0 0 100 30" preserveAspectRatio="none" aria-hidden="true">'
            f'<polyline points="{pontos}" fill="none" stroke="currentColor" stroke-width="2" '
            'vector-effect="non-scaling-stroke"/></svg>')


def _valor_da_metrica(nome, valor):
    if nome == "erros":
        return f"{valor:.1f}%".replace(".", ",")
    return f"{inteiro(valor)} ms" if nome == "resposta" else percentual(valor)


def _tom_da_metrica(nome, valor):
    if nome == "erros":
        return "crit" if valor >= ERROS_CRITICO else "warn" if valor >= ERROS_ATENCAO else "ok"
    if nome == "resposta":
        return ("ok" if valor <= FAIXA_DE_LATENCIA["bom_ate"]
                else "crit" if valor >= FAIXA_DE_LATENCIA["ruim_a_partir"] else "warn")
    return tom_de_uso(valor)


def _tendencias(t):
    itens = ""
    for nome, rotulo in METRICAS:
        if nome not in t:
            continue
        serie = t[nome]
        if not serie:
            itens += f'<div class="bl-met"><span>{rotulo}</span><b>não medido</b></div>'
        else:
            tom = _tom_da_metrica(nome, serie[-1])
            itens += (f'<div class="bl-met bl-c-{tom}"><span>{rotulo}</span>'
                      f'<b>{_valor_da_metrica(nome, serie[-1])}</b>{linha_tendencia(serie)}</div>')
    return f'<div class="bl-mets">{itens}</div>' if itens else ""


def _validade(dias):
    if dias is None:
        return "ok", medido(None)
    if dias <= 0:
        return "crit", "vencido"
    tom = "warn" if dias <= DIAS_DE_ALERTA else "ok"
    return tom, f"{inteiro(dias)} {'dia' if dias == 1 else 'dias'}"


def _certificados(certs):
    if not certs:
        return ""
    ordem = sorted(certs, key=lambda c: (c.get("dias") is None, c.get("dias") or 0, str(c.get("nome") or "")))
    linhas = ""
    for c in ordem:
        tom, texto = _validade(c.get("dias"))
        linhas += f'<li><span class="bl-n">{_e(c.get("nome"))}</span><b class="bl-c-{tom}">{texto}</b></li>'
    return painel("Certificados", "validade de cada endereço", f'<ul class="bl-cert">{linhas}</ul>', cheio=True)


def _pior(servicos):
    return min((estado for estado, _, _ in servicos), key=ORDEM_ESTADO.index)


def contar_estados(sistemas):
    conta = {}
    for servicos in sistemas.values():
        tom = TOM_ESTADO[_pior(servicos)]
        conta[tom] = conta.get(tom, 0) + 1
    return conta


def _resumo_da_saude(sistemas):
    conta = contar_estados(sistemas)
    partes = ((conta.get("ok"), "online"), (conta.get("warn"), "com atenção"), (conta.get("crit"), "fora do ar"),
              (conta.get("neutro"), "parado de propósito"))
    return " · ".join(f"{n} {rotulo}" for n, rotulo in partes if n)


def _celula_de_cpu(cpu):
    """A soma de `app.cpu` tem 100 por núcleo e passa de 100: não é percentual de nada."""
    return f'<td class="bl-e">{medido(cpu, nucleos)}</td>'


def _celula_de_memoria(bytes_em_uso):
    """`app.memoria` vem em bytes e nenhuma fonte diz o limite: sem denominador não há percentual."""
    return f'<td class="bl-e">{medido(bytes_em_uso, tamanho)}</td>'


def _replicas(servicos):
    """Soma do sistema. Parado de propósito não falta: `0/1` de job concluído daria "8/9" em "Online"."""
    contam = [r for estado, r, _ in servicos if estado != "proposital"] or [r for _, r, _ in servicos]
    lidas = [par for par in map(replicas_de, contam) if par]
    return f"{sum(p[0] for p in lidas)}/{sum(p[1] for p in lidas)}" if lidas else SEM_DADO


def _medidas_do_sistema(servicos, medidas):
    """Um rótulo pode juntar stacks: CPU e memória somam, disponível é o menor, resposta é a maior."""
    grupo = [medidas.get(stack, {}) for stack in sorted({s[2] for s in servicos})]
    regras = {"cpu": sum, "memoria": sum, "disponivel": min, "resposta": max}
    valores = {chave: [m[chave] for m in grupo if m.get(chave) is not None] for chave in regras}
    return {chave: regras[chave](lidos) for chave, lidos in valores.items() if lidos}


def _linha_do_sistema(nome, servicos, medidas):
    pior = _pior(servicos)
    tom = TOM_ESTADO[pior]
    m = _medidas_do_sistema(servicos, medidas)
    return (f'<tr><td class="bl-e"><span class="bl-nome"><i class="bl-pt bl-fl-{tom}"></i><b>{_e(nome)}</b></span></td>'
            f'<td class="bl-d">{_replicas(servicos)}</td><td class="bl-e"><b class="bl-c-{tom}">{_e(ROTULO_ESTADO[pior])}</b></td>'
            f'<td class="bl-d">{medido(m.get("disponivel"), lambda v: f"{v}%")}</td>'
            f'<td class="bl-d">{medido(m.get("resposta"), lambda v: f"{inteiro(v)} ms")}</td>'
            f'{_celula_de_cpu(m.get("cpu"))}{_celula_de_memoria(m.get("memoria"))}</tr>')


def _endpoints(alvos, aceites):
    """Só quando nenhum alvo trouxe serviço. Ninguém respondeu: fica "não medido", sem lista de "sem dado"."""
    http = [a for a in alvos if a.get("tipo") == "http"]
    if not any(a.get("fatos") for a in http):
        return {}
    sistemas = {}
    for alvo in http:
        conta = _conta_do_alvo(alvo, aceites)
        estado = "sem_dado" if not conta["base"] else "fora" if conta["fora"] else "online"
        replicas = f'{conta["online"]}/{conta["base"]}' if conta["base"] else None
        sistemas[alvo.get("nome")] = [(estado, replicas, alvo.get("nome"))]
    return sistemas


def sistemas_da_rodada(alvos, aceites):
    """({nome: [(estado, réplicas, stack)]}, rótulo). Sem serviço nenhum, lista os endpoints."""
    varios = varios_alvos(alvos)
    rodada = [a for a in alvos if a.get("coletado", True)]
    sistemas = {}
    for alvo in rodada:
        if alvo.get("tipo") == "host":
            aceitos = servicos_host.aceitos(alvo, aceites)
            linhas = [("alerta" if com_alerta(s, aceitos) else estado_de(s, aceitos), s.get("replicas"), s.get("name"))
                      for s in servicos_host.servicos(alvo)]
            if not linhas and not alvo.get("fatos"):
                # host que não respondeu (VPN fora) fica visível como "Sem dado", nunca some da tabela
                linhas = [("sem_dado", None, alvo.get("nome"))]
            if linhas:      # host que respondeu e só tem a máquina não tem serviço a listar aqui
                sistemas[alvo.get("nome")] = linhas
            continue
        servicos = (alvo.get("fatos") or {}).get("services")
        if not isinstance(servicos, list):
            continue
        aceitos, rotulos = _aceitos(alvo, aceites), alvo.get("rotulos") or {}
        for s in servicos:
            pilha = stack_of(s.get("name"))
            sistemas.setdefault(no_alvo(alvo, rotulos.get(pilha, pilha), varios), []).append(
                ("alerta" if com_alerta(s, aceitos) else estado_de(s, aceitos), s.get("replicas"),
                 no_alvo(alvo, pilha, varios)))
    return (sistemas, ("sistema", "sistemas")) if sistemas else (_endpoints(rodada, aceites), ("endpoint", "endpoints"))


def saude_por_sistema(alvos, aceites, juntar_online=False, medidas=None):
    sistemas, rotulo = sistemas_da_rodada(alvos, aceites)
    if not sistemas:
        return nao_medido("nenhum sistema foi medido nesta rodada")
    linhas, online = [], 0
    for nome in sorted(sistemas):
        if juntar_online and _pior(sistemas[nome]) == "online":
            online += 1
            continue
        linhas.append(_linha_do_sistema(nome, sistemas[nome], medidas or {}))
    if online:
        linhas.append(f'<tr><td colspan="{len(COLUNAS_SAUDE)}">{online} sistema{"s" if online > 1 else ""} online</td></tr>')
    larguras = "".join(f'<col style="width:{largura}%">' for _, _, largura in COLUNAS_SAUDE)
    titulos = "".join(f'<th class="{classe}">{titulo}</th>' for titulo, classe, _ in COLUNAS_SAUDE)
    tabela = (f'<table class="bl-tb bl-sis"><colgroup>{larguras}</colgroup><thead><tr>{titulos}</tr></thead>'
              f'<tbody>{"".join(linhas)}</tbody></table>')
    return painel(plural(len(sistemas), *rotulo), _resumo_da_saude(sistemas), tabela)


def _lista(itens):
    return f"{', '.join(itens[:-1])} e {itens[-1]}" if len(itens) > 1 else "".join(itens)


def _linha_do_que_faltou(faltou, motivo):
    visiveis = faltou[:MAXIMO_DE_FALTOU]
    if len(faltou) > len(visiveis):
        lista = f"{', '.join(visiveis)}{_e_mais(len(faltou), len(visiveis))}"
    else:
        lista = _lista(visiveis)
    porque = f" Motivo mais comum: {motivo}." if motivo else ""
    return (f'<div class="bl-naoviu"><p class="bl-nm"><b>Não medido:</b> {_e(lista)}.{_e(porque)} '
            'Isso não significa que estão bem.</p></div>')
