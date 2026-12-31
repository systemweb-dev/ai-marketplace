#!/usr/bin/env python3
"""Modo auditar: confirma os alvos, chama um coletor por tipo e grava o report.json v3.

Não escreve nada fora da pasta de saída. Falha de coleta nunca vira achado: vira `nao_coletado`
com o motivo — confundir "não consegui ver" com "está ruim" é o jeito mais fácil de mentir.
"""
import argparse
import json
import re
import sys
from datetime import date
from pathlib import Path

from lib import alvos as alvos_mod
from lib import leitura_acessos
from lib import report as report_mod
from lib.adaptadores.logql import horas_da_janela
from lib.falhas import FalhaDeColeta
from lib.orcamento import Prazo
from lib.config import ConfigInvalida, caminho_do_projeto, caminho_dos_alvos, carregar,\
    exigir_pasta_protegida

EXIT_OK, EXIT_PARADA = 0, 2
JANELA_VALIDA = re.compile(r"[1-9]\d*[hd]")

PADRAO_DA_SKILL = Path(__file__).resolve().parent.parent / "default.toml"


def adaptadores_padrao():
    """O registro de verdade. Importado aqui dentro para o módulo não puxar rede à toa — e
    para o teste conseguir rodar com adaptadores falsos."""
    from lib import adaptadores
    return adaptadores.todos()


# A saúde que o coletor gravou não enxerga achado nascido de limiar: ela é decidida ANTES de as
# perguntas serem feitas. Sem agravar depois, o painel anuncia "1 alvo 🟢 · 1 achado" com um
# achado crítico aberto — e o estado é o único número que o leitor bate o olho.
_PIOR_ESTADO = {"critical": "🔴", "high": "🔴", "medium": "🟡"}
_GRAVIDADE = {"🟢": 0, "🟡": 1, "🔴": 2}


def agravar_saude(registro):
    """Sobe a saúde do alvo até o que os achados DE LIMIAR exigem. Nunca desce.

    Só agrava: um achado `low` não pode promover um alvo que o coletor deu como degradado. E
    `sem dados` fica como está — não é um estado bom a ser piorado, é a ausência de leitura.

    Só olha achado nascido de limiar (`origem = "limiar"` no registro de regras). A nota do
    coletor docker já leva os achados DELE em conta; agravar de novo por eles mudaria, calado,
    a saúde de relatórios que não têm nada a ver com limiar — a primeira versão desta função
    fazia isso, e um `SEC_PRIVILEGED` subia um alvo de 🟡 para 🔴.

    Roda no `main`, DEPOIS dos aceites. Rodando antes, o aceite tirava o achado e o alvo
    continuava vermelho — sem nenhum achado no relatório para explicar por quê.
    """
    from lib.regras import REGRAS, REGRAS_DE_INVASAO

    # vale até para servidor que não respondeu: a invasão em aberto continua em aberto
    if any(isinstance(a, dict) and a.get("regra") in REGRAS_DE_INVASAO for a in registro.get("achados") or []):
        registro["saude"] = "🔴"
        return registro
    atual = registro.get("saude")
    if atual not in _GRAVIDADE:
        return registro
    for achado in registro.get("achados") or []:
        if not isinstance(achado, dict):
            continue
        if REGRAS.get(achado.get("regra"), {}).get("origem") != "limiar":
            continue
        exigido = _PIOR_ESTADO.get(achado.get("severidade"))
        if exigido and _GRAVIDADE[exigido] > _GRAVIDADE[registro["saude"]]:
            registro["saude"] = exigido
    return registro


def aplicar_cobertura(alvos, aceites_vigentes):
    """Mede a cobertura de cada alvo e aplica o teto de saúde que ela impõe.

    Roda DEPOIS do `agravar_saude` e depois dos aceites, pelo mesmo motivo que ele: um achado
    aceito não deve deixar o alvo vermelho, e uma regra já aceita não deve travar o verde.
    """
    from lib.cobertura import medir, teto_por_cobertura

    for alvo in alvos:
        alvo["cobertura"] = medir(alvo)
        teto_por_cobertura(alvo, aceites_vigentes=aceites_vigentes)


def achados_da_resposta(resposta, limiar, componente):
    """Resposta que cruza o limiar declarado vira achado — a ponte entre insight e achado.

    O campo `limiar` existia no registro de perguntas desde o plano 1 e nada o lia: a skill
    colecionava respostas e nenhuma virava achado. Esta é a primeira regra que nasce de uma
    MEDIDA, e não de uma inspeção de configuração.

    As travas valem mais que a função:
      - resposta `sem_dados` ou `erro_interno` nunca gera achado, mesmo trazendo valor
        residual. Achado nasce de fato presente; "não li a fila" não pode virar "a fila
        parou".
      - a `regra` precisa estar em `lib/regras.py`. Sem isso, o achado entra sem remediação e
        com severidade `info`, e o relatório desenha o id cru como título — e, pior, a regra
        vira caminho de arquivo (`references/remediacao/<regra>.md`), então `../../SKILL`
        lia fora da pasta e a exceção subia até matar a auditoria.
      - a `severidade` precisa ser uma das conhecidas. `alta` é o erro natural num catálogo em
        português, e cru chegava ao HTML como `class="grp alta"`: badge vazia, sem cor.
      - nada aqui levanta. Limiar malformado, resposta malformada e expressão inválida são bug
        da skill, e bug da skill não pode apagar o inventário de um alvo inteiro.
    """
    from lib import limiar as limiar_mod
    from lib import redact, regras, report

    if not isinstance(limiar, dict) or not isinstance(resposta, dict):
        return []
    if resposta.get("sem_dados") or resposta.get("erro_interno"):
        return []
    regra = limiar.get("regra")
    if regra not in regras.REGRAS:
        return []
    try:
        cruzou = limiar_mod.compilar(limiar.get("quando"))
    except limiar_mod.LimiarInvalido:
        return []

    severidade = limiar.get("severidade")
    if severidade not in report.SEVERIDADES:
        severidade = regras.severidade(regra)

    valor = resposta.get("valor")
    itens = valor if isinstance(valor, list) else [{"valor": valor}]
    achados = []
    for item in itens:
        if not isinstance(item, dict) or not cruzou(item):
            continue
        achados.append({
            "regra": regra,
            "severidade": severidade,
            "objeto": _objeto(item, componente),
            "detalhe": redact.scrub_text(_detalhe(item, resposta.get("identidade")),
                                         limit=400),
        })
    return achados


def _objeto(item, componente):
    """Quem é o item. `objeto` é a identidade composta que o adaptador monta quando o nome sozinho
    não distingue (fila de mesmo nome em vhosts diferentes); `nome` é o que a extração de API
    produz; `chave` é o que o `promql` produz — sem ele, todo achado de lista vindo do `promql`
    teria o nome do componente e o relatório mostraria N linhas indistinguíveis."""
    for campo in ("objeto", "nome", "chave"):
        valor = item.get(campo)
        if isinstance(valor, (str, int, float)) and not isinstance(valor, bool) and str(valor):
            return str(valor)
    return str(componente)


def _detalhe(item, identidade=None):
    """Os números e fatos que fizeram o limiar disparar.

    Fica de fora o que já é o `objeto` do achado: `objeto`, `nome`, `chave` e os campos que a
    resposta declara como `identidade` (em fila, `nome` e `vhost` — `orfa-000@staging` já diz o
    vhost). O filtro é pelo NOME do campo: a versão anterior comparava o VALOR, e um vhost
    chamado `stream` faria sumir um campo `tipo: stream`.
    """
    fora = {"objeto", "nome", "chave", *(identidade or [])}
    partes = [f"{nome}: {valor}" for nome, valor in item.items()
              if nome not in fora and valor is not None]
    return " · ".join(partes) or "sem detalhe"


def _sem_numero(resposta, pergunta):
    """Lista de uma pergunta numérica em que NENHUM item traz número vira `sem_dados`.

    Com as estatísticas do broker desligadas, as perguntas SEM limiar saíam como tabelas de 500
    linhas de "—", carimbadas com a fonte: pareciam respondidas e não diziam nada.
    """
    valor = resposta.get("valor")
    if (resposta.get("sem_dados") or not pergunta.get("unidade")
            or not isinstance(valor, list) or not valor):
        return resposta
    tem_numero = any(isinstance(v, (int, float)) and not isinstance(v, bool)
                     for item in valor if isinstance(item, dict) for v in item.values())
    if tem_numero:
        return resposta
    return {"pergunta": resposta.get("pergunta"), "sem_dados": True,
            "motivo": "a resposta não traz nenhum número — as estatísticas do componente "
                      "podem estar desligadas"}


def _sem_contadores(resposta, limiar):
    """Lista em que NENHUM item traz os campos que o limiar compara vira `sem_dados`.

    Com as estatísticas do broker desligadas, a listagem de filas vem só com nome e vhost. Eram
    300 itens com None, zero achados e alvo verde: a pergunta aparecia como respondida sobre
    números que ninguém leu. None não é zero — no agregado também não.

    Basta UM item com os contadores para a resposta valer: uma fila recém-criada sem contador
    não anula as outras.
    """
    from lib.limiar import campos

    valor = resposta.get("valor")
    if not limiar or resposta.get("sem_dados") or not isinstance(valor, list):
        return resposta
    if not valor:
        # A fonte respondeu "nenhum item". Com limiar, isso NÃO é uma medida de zero
        # ocorrências: é a ausência da medida. Deixar passar marcaria 100% de cobertura
        # sem nada ter sido medido, e o achado que o limiar produziria nunca nasceria.
        return {**resposta, "sem_dados": True,
                "motivo": "a fonte não devolveu nenhum item"}
    necessarios = campos(limiar.get("quando")) - {"valor"}
    if not necessarios:
        return resposta
    if any(isinstance(item, dict) and all(item.get(c) is not None for c in necessarios)
           for item in valor):
        return resposta
    return {"pergunta": resposta.get("pergunta"), "sem_dados": True,
            "motivo": (f"a resposta não traz os contadores que a regra compara "
                       f"({', '.join(sorted(necessarios))}) em nenhum item — as estatísticas "
                       f"do componente podem estar desligadas")}


def identificar(componentes, contexto, adaptadores, prazo, fonte_do_alvo=None):
    """O passe de identificação: pergunta a cada FONTE quem está publicando nela.

    Roda ANTES das perguntas, porque é ele que decide quais perguntas cada componente recebe. O
    custo é por (fonte, família) — nunca por componente —, e por isso inverter a ordem saiu mais
    barato que o estado anterior, em que a mesma identificação rodava uma vez por pergunta.

    A sonda vem primeiro e vale pela fonte inteira: sem ela, uma fonte morta custaria F timeouts
    antes da primeira pergunta, e o alvo sairia todo `sem dados` em vez de "algumas respondidas,
    o resto sem orçamento".
    """
    from lib import identificacao

    fontes = {identificacao.base_da_fonte(c.get("metricas_url"))
              for c in componentes if c.get("metricas_url")}
    # A fonte do ALVO entra mesmo sem componente nenhum: um swarm vazio, ou um em que todos os
    # componentes foram recusados, continua merecendo a nota de "o endereço está errado" — ela
    # era a única coisa que distinguia endereço errado de cluster sem nada para medir.
    if fonte_do_alvo:
        fontes.add(identificacao.base_da_fonte(fonte_do_alvo))
    reconhecido, mortas = {}, []
    # A alcançabilidade fica no cache do ALVO para `perguntar` consultá-la em vez de sondar de
    # novo por pergunta — é a segunda das duas chamadas que a restrição nº 1 manda tirar.
    viva = contexto.setdefault("cache", {}).setdefault("fonte_viva", {})
    for fonte in sorted(fontes):
        if prazo.esgotado():
            break
        contexto_fonte = dict(contexto, timeout=prazo.timeout(contexto["timeout"]))
        for adaptador in adaptadores:
            if not hasattr(adaptador, "reconhecer"):
                continue
            if not adaptador.alcancavel(fonte, contexto_fonte):
                viva[fonte] = False
                mortas.append(fonte)
                continue                       # curto-circuita as F consultas desta fonte
            viva[fonte] = True
            reconhecido.setdefault(fonte, []).extend(
                adaptador.reconhecer(fonte, contexto_fonte))

    # `exportador` chega marcado pelo COLETOR, que é quem tem a imagem em mãos: `novo_componente`
    # não a guarda, e pelo nome do serviço um `monitoring_agent` rodando um exporter escaparia.
    resolvido = identificacao.resolver(componentes, reconhecido)
    for componente in componentes:
        decidido = resolvido.get(componente["nome"])
        if not decidido:
            continue
        componente["papel"] = decidido["papel"]
        componente["papel_origem"] = decidido["papel_origem"]
        if decidido["ambiguidade"]:
            componente["papel_ambiguo"] = decidido["ambiguidade"]
        contexto.setdefault("cache", {}).setdefault("resolvido", {})[componente["nome"]] = decidido
    return {"resolvido": resolvido, "fontes_mortas": sorted(set(mortas))}


def responder(componente, contexto, adaptadores, prazo, por_ultimo=False):
    """Faz as perguntas do papel do componente e guarda a resposta com a fonte.

    `por_ultimo` escolhe a passada: as perguntas caras rodam depois de todas as outras, com
    orçamento PRÓPRIO (`orcamento_urls`). Com a sobra do alvo, as URLs ficavam de fora em toda
    rodada real; o orçamento esgotado nesta passada continua não virando lacuna.

    Cada pergunta tem o seu contorno: bug de adaptador vira `erro_interno` DAQUELA pergunta e a
    coleta segue. Sem isso, uma pergunta quebrada apagaria o inventário inteiro do alvo.

    A ordem dos adaptadores é a de especificidade: o primeiro que souber responder vence, e o
    motivo guardado é o do primeiro que tentou — é ele que explica o que falta declarar.
    """
    from lib.perguntas import perguntas_do_componente

    # o padrão `app` é o que o `do_papel` recebia aqui; `peneirar_componentes` já garante `papel`
    for pergunta in perguntas_do_componente({"papel": "app", **componente}):
        if bool(pergunta.get("por_ultimo")) != por_ultimo:
            continue
        if prazo.esgotado():
            sem_tempo = {"pergunta": pergunta["id"], "sem_dados": True, "motivo": prazo.motivo()}
            componente["respostas"].append(dict(sem_tempo, nao_publica=True) if por_ultimo else sem_tempo)
            continue
        # A cópia é rasa de propósito: `cache` é o MESMO dicionário em todas as perguntas do
        # alvo. Sem isso, o cache de identificação caía na cópia e morria com ela — três
        # perguntas, três identificações. E o HTTP usa o `http_timeout` configurado, não o de
        # comando: num endereço que não responde, 20 s por pergunta comiam o orçamento inteiro.
        contexto.setdefault("cache", {})
        contexto_pergunta = dict(
            contexto, timeout=prazo.timeout(contexto["timeout"]), prazo=prazo,
            http_timeout=prazo.timeout(contexto.get("http_timeout", contexto["timeout"])))
        resposta = None
        for adaptador in adaptadores:
            try:
                candidata = adaptador.perguntar(pergunta["id"], componente, contexto_pergunta)
            except Exception as erro:              # noqa: BLE001 — bug do adaptador, não falha de acesso
                candidata = {"pergunta": pergunta["id"], "erro_interno": True,
                             "motivo": f"{adaptador.ID}: {type(erro).__name__}: {erro}"}
            if not candidata.get("sem_dados") and not candidata.get("erro_interno"):
                resposta = candidata
                break
            # `erro_interno` NÃO encerra a busca: um adaptador com bug não pode impedir o
            # próximo de responder. Se ninguém responder, o erro fica — escondê-lo seria mentir.
            # Guarda o motivo do primeiro adaptador que PODERIA responder. Um que nem conhece a
            # pergunta (`nao_se_aplica`) só fica se nenhum outro conhecer — senão um proxy sem
            # nada declarado seria mandado declarar `admin_url` em vez de `metricas_url`.
            # `explica_a_falta` vem do adaptador de produto num host: lá, "declare metricas_url"
            # mandaria configurar o que não precisa, e o motivo dele é o que diz o que fazer.
            if (resposta is None or candidata.get("explica_a_falta")
                    or (resposta.get("nao_se_aplica") and not candidata.get("nao_se_aplica"))):
                resposta = candidata
        if resposta is not None:
            resposta.pop("nao_se_aplica", None)   # marca interna, não é do relatório
            resposta.pop("explica_a_falta", None)
            resposta = _sem_contadores(_sem_numero(resposta, pergunta),
                                       pergunta.get("limiar"))
            componente["respostas"].append(resposta)
            componente.setdefault("achados", []).extend(
                achados_da_resposta(resposta, pergunta.get("limiar"),
                                    componente.get("nome")))
    return componente


def coletores_padrao():
    """O registro de verdade. Importado aqui dentro para o módulo não puxar coletor à toa —
    e para o teste conseguir rodar o orquestrador com coletores falsos."""
    from lib.coletores import docker as coletor_docker
    from lib.coletores import host as coletor_host
    from lib.coletores import http as coletor_http

    return {"docker": coletor_docker.coletar, "http": coletor_http.coletar,
            "host": coletor_host.coletar}


def onde_de(alvo):
    """Como o alvo é identificado no relatório — sem credencial, sempre."""
    if alvo["tipo"] == "docker":
        return f"context: {alvo['context']}"
    if alvo["tipo"] in ("http", "ferramenta"):
        return alvo["url"]
    if alvo["tipo"] == "host":
        porta = f":{alvo['porta']}" if alvo.get("porta") else ""
        return f"ssh: {alvo['ssh_destino']}{porta}"
    return alvo.get("host", "")


# o coletor só preenche estes campos: identidade do alvo é do orquestrador, não dele
CAMPOS_DO_COLETOR = ("saude", "dimensoes", "fatos", "achados", "componentes")


def peneirar_componentes(registro):
    """Deixa passar só componente que é dicionário com nome — o resto vira `nao_coletado`.

    A promoção mexe em `componente["nome"]` e `componente["achados"]`: sem esta peneira, um
    coletor que devolvesse `["proxy"]` derrubaria a auditoria inteira com AttributeError, o
    oposto do que este módulo promete.
    """
    validos = []
    for bruto in registro.get("componentes", []):
        if not isinstance(bruto, dict) or not isinstance(bruto.get("nome"), str):
            registro["nao_coletado"].append(report_mod.na(
                f"componente ignorado: esperava um bloco com nome, veio {type(bruto).__name__}"))
            continue
        bruto.setdefault("papel", "app")
        bruto.setdefault("respostas", [])
        bruto.setdefault("achados", [])
        bruto.setdefault("analise", "")
        validos.append(bruto)
    registro["componentes"] = validos
    return registro


def promover_achados(registro):
    """Achado nasce no componente e sobe para o alvo, carregando de onde veio.

    O alvo é a fonte única para ordenação, inventário e histórico; o componente guarda a sua
    cópia para a ficha dele no relatório. Assim quem aceita um risco pode mirar o alvo inteiro
    ou um componente só.
    """
    for componente in registro.get("componentes", []):
        for achado in componente.get("achados", []):
            achado.setdefault("alvo", registro["nome"])
            achado["componente"] = componente["nome"]
            registro["achados"].append(dict(achado))
    return registro


def componentes_de_maquina(alvo, fatos):
    """Um componente por nó, medido pela fonte do alvo.

    `papel_origem` é `declarado` porque o nó vem do Swarm, não de palpite: assim nenhuma família
    o reclassifica. O valor de etiqueta só entra quando um único container liga a ele. Dois
    containers no mesmo nó são ambíguos, e escolher um seria inventar.
    """
    url, nos = alvo.get("metricas_url"), fatos.get("nodes")
    if not url or not isinstance(nos, list):
        return []
    ligados = {}
    for container, hostname in sorted((fatos.get("exporter_por_container") or {}).items()):
        ligados.setdefault(hostname, []).append(container)
    componentes = []
    for no in nos:
        hostname = no.get("hostname") if isinstance(no, dict) else None
        if not hostname:
            continue
        componente = {"nome": hostname, "papel": "maquina", "papel_origem": "declarado",
                      "metricas_url": url, "respostas": [], "achados": []}
        if len(ligados.get(hostname, [])) == 1:
            componente["valor_de_etiqueta"] = ligados[hostname][0]
        componentes.append(componente)
    return componentes


def somar_maquinas(registro, alvo):
    """Acrescenta os nós aos componentes.

    O passe de identificação indexa por nome: um nó com o nome de um serviço trocaria o papel
    do serviço. O serviço fica, e o nó é dito em `nao_coletado`.
    """
    nomes = {c["nome"] for c in registro["componentes"]}
    for maquina in componentes_de_maquina(alvo, registro["fatos"]):
        if maquina["nome"] in nomes:
            registro["nao_coletado"].append(report_mod.na(
                f"máquina {maquina['nome']!r} não medida: o nome já é de outro componente"))
            continue
        nomes.add(maquina["nome"])
        registro["componentes"].append(maquina)
    peneirar_componentes(registro)


def tendencias_do_alvo(registro, alvo, contexto, prazo):
    """As séries da capa, só de fonte que o passe viu viva.

    Fonte morta custaria um timeout por série. E o que falhar aqui não pode apagar o que a
    coleta do alvo já leu: vira `nao_coletado`. Alvo que declara fonte e não mediu devolve os
    nomes com `None`, para os cartões da capa dizerem "não medido" em vez de sumir.
    """
    from lib.capa import METRICAS
    from lib.identificacao import base_da_fonte
    from lib.tendencias import coletar_tendencias

    fonte = alvo.get("metricas_url")
    if not fonte:
        return {}
    sem_medida = dict.fromkeys(nome for nome, _ in METRICAS)
    viva = contexto["cache"].get("fonte_viva", {}).get(base_da_fonte(fonte))
    if viva is None:                               # `False` já foi dita pelo passe
        registro["nao_coletado"].append(
            report_mod.na("tendências: a fonte não foi sondada nesta rodada"))
    if not viva:
        return sem_medida
    try:
        return coletar_tendencias(alvo, contexto.get("at"), contexto["timeout"], prazo,
                                  registro["nao_coletado"])
    except Exception as erro:                      # noqa: BLE001 — a coleta do alvo segue
        registro["nao_coletado"].append(
            report_mod.na(f"tendências: {type(erro).__name__}: {erro}"))
        return sem_medida


def coletar_alvo(alvo, coletor, contexto, adaptadores=()):
    """Roda um coletor e traduz qualquer falha em `nao_coletado`.

    Nada que o coletor devolva pode derrubar a auditoria dos outros alvos, e nada que ele devolva
    pode reescrever `nome`, `tipo` ou `onde` — esses vão para o inventário e para a chave do
    histórico; deixá-los editáveis seria deixar o relatório mentir.
    """
    registro = report_mod.novo_alvo(alvo["nome"], alvo["tipo"], onde_de(alvo))
    registro["rotulos"] = alvo.get("rotulos")
    # Contexto próprio do alvo: o nome dele (a credencial é amarrada a ele) e um cache que não
    # vaza para o próximo alvo — dois alvos podem apontar para o mesmo endereço com credenciais
    # diferentes.
    contexto = dict(contexto, alvo=alvo["nome"], docker_context=alvo.get("context"), cache={},
                    logs_url=alvo.get("logs_url"), logs_memoria_mb=alvo.get("logs_memoria_mb"),
                    logs_da_rodada=contexto.get("logs_da_rodada", {}))
    if alvo["tipo"] == "ferramenta":
        return registro             # quem lê é a IA, depois, pelo explorar.py: aqui não há rede nem lacuna
    if coletor is None:
        registro["nao_coletado"].append(report_mod.na(f"tipo {alvo['tipo']} sem coletor nesta versão"))
        return registro
    try:
        resultado = coletor(alvo, contexto)
        if not isinstance(resultado, dict):
            raise FalhaDeColeta(f"o coletor devolveu {type(resultado).__name__}, não um dicionário")
    except TimeoutError as erro:
        registro["nao_coletado"].append(report_mod.na(f"orçamento do alvo estourou: {erro}"))
        return registro
    except FalhaDeColeta as erro:
        registro["nao_coletado"].append(report_mod.na(str(erro)))
        return registro
    except Exception as erro:                      # noqa: BLE001 — bug do coletor, não falha de acesso
        registro["erro_interno"] = True
        registro["nao_coletado"].append(
            report_mod.na(f"erro interno do coletor {type(erro).__name__}: {erro}"))
        return registro

    for campo in CAMPOS_DO_COLETOR:
        if campo not in resultado:
            continue
        valor = resultado[campo]
        esperado = type(registro[campo])
        if not isinstance(valor, esperado):
            registro["nao_coletado"].append(report_mod.na(
                f"o coletor devolveu {campo} inválido ({type(valor).__name__})"))
            continue
        registro[campo] = valor

    peneirar_componentes(registro)
    somar_maquinas(registro, alvo)
    prazo = Prazo(contexto.get("orcamento", 120))
    # O passe decide quais perguntas cada componente recebe, então roda ANTES delas. O `prazo`
    # já existe aqui, e é ele que impede uma fonte lenta de comer o alvo inteiro.
    passe = identificar(registro["componentes"], contexto, adaptadores, prazo,
                        fonte_do_alvo=alvo.get("metricas_url"))
    for fonte in passe["fontes_mortas"]:
        registro["nao_coletado"].append(report_mod.na(
            f"métricas: {fonte} não respondeu a uma consulta trivial — confira o endereço e "
            f"se é a API de um Prometheus (`/api/v1/query`)"))
    for componente in registro["componentes"]:
        responder(componente, contexto, adaptadores, prazo)
    registro["tendencias"] = tendencias_do_alvo(registro, alvo, contexto, prazo)
    if alvo.get("logs_url"):
        leitura_acessos.conferir_memoria(contexto)
    prazo_ultimo = Prazo(contexto.get("orcamento_urls", 120))
    for componente in registro["componentes"]:
        responder(componente, contexto, adaptadores, prazo_ultimo, por_ultimo=True)
    if alvo.get("logs_url") and not any(c["papel"] == "entrada" for c in registro["componentes"]):
        registro["nao_coletado"].append(report_mod.na(
            "URLs mais acessadas: a `logs_url` está declarada, mas nenhum componente tem o papel "
            "`entrada` — declare `papel = \"entrada\"` no proxy"))
    if alvo["tipo"] == "docker":
        # depois das URLs: é a leitura que mais enche a memória do Loki, e a que sabe parar por ela
        registro["fatos"]["acessos"], expostos = leitura_acessos.ler(alvo["nome"], contexto)
        registro["achados"].extend(expostos)
    from lib import capacidade, limites_produto
    for componente in registro["componentes"]:
        componente["achados"].extend(capacidade.achados(componente))
        componente["achados"].extend(limites_produto.achados(componente))
    promover_achados(registro)

    extras = resultado.get("nao_coletado", [])
    if isinstance(extras, list):
        registro["nao_coletado"].extend(e for e in extras if isinstance(e, dict))
    elif extras:
        registro["nao_coletado"].append(report_mod.na("o coletor devolveu nao_coletado inválido"))
    return registro


def opcoes_invalidas(janela, top):
    """Vale para flag e para o config.toml: as duas portas gravam no mesmo report."""
    if not JANELA_VALIDA.fullmatch(str(janela)) or horas_da_janela(janela) > 168:
        return f"insights.janela precisa ser como 24h ou 2d, até 168 horas; veio {janela!r}"
    if type(top) is not int or not 5 <= top <= 50:
        return f"insights.top precisa ser inteiro de 5 a 50; veio {top!r}"
    return None


def main(argv=None, coletores=None, adaptadores=None) -> int:
    ap = argparse.ArgumentParser(description="Auditoria read-only por alvos.")
    ap.add_argument("--out", required=True, help="pasta desta execução")
    ap.add_argument("--at", required=True, help="carimbo de tempo (injetado, para ser determinístico)")
    ap.add_argument("--confirmar", nargs="*", default=[], help="nomes dos alvos autorizados nesta rodada")
    ap.add_argument("--janela-horas", type=int, default=None, help="horas de acessos, 1 a 168")
    ap.add_argument("--top", type=int, default=None, help="linhas de sites e URLs, 5 a 50")
    ap.add_argument("--orcamento", type=int, default=None, help="segundos por alvo, 30 a 900")
    ap.add_argument("--padrao", default=None)
    ap.add_argument("--infra", default=None)
    ap.add_argument("--projeto", default=None)
    args = ap.parse_args(argv)

    from lib import acessos, logins
    from lib.adaptadores.promql import momento

    # O carimbo vira a data que decide aceite vencido e o `time=` de toda consulta. Sem instante
    # válido, a consulta sairia sem âncora e a janela andaria com o relógio de quem rodou.
    for nome, valor, minimo, maximo in (("--janela-horas", args.janela_horas, 1, 168), ("--top", args.top, 5, 50),
                                        ("--orcamento", args.orcamento, 30, 900)):
        if valor is not None and not minimo <= valor <= maximo:
            print(f"{nome} precisa estar entre {minimo} e {maximo}, veio {valor}", file=sys.stderr)
            return 2
    try:
        date.fromisoformat(args.at[:10])
        valido = momento(args.at) is not None
    except ValueError:
        valido = False
    if not valido:
        print(f"--at precisa ser uma data ou um instante ISO 8601, como 2026-11-01 ou "
              f"2026-11-01T10:00:00Z, veio {args.at!r}", file=sys.stderr)
        return EXIT_PARADA

    padrao = Path(args.padrao) if args.padrao else PADRAO_DA_SKILL
    projeto = caminho_do_projeto(args.projeto)

    try:
        # os alvos moram na pasta do relatório, dentro do projeto: só pode se o git a ignora
        infra = caminho_dos_alvos(padrao=padrao, projeto=projeto, explicito=args.infra)
        exigir_pasta_protegida(infra)
        cfg = carregar(padrao=padrao, infra=infra, projeto=projeto)
        declarados, avisos = alvos_mod.ler(infra)
        escolhidos = alvos_mod.selecionar(declarados, cfg.alvos_escolhidos())
    except (ConfigInvalida, alvos_mod.AlvoInvalido) as erro:
        print(str(erro), file=sys.stderr)
        return EXIT_PARADA

    for aviso in avisos:                    # antes do gate: sem alvos.toml, é isto que orienta
        print(f"aviso: {aviso}")

    confirmados = list(args.confirmar)
    desconhecidos = [n for n in confirmados if n not in {a["nome"] for a in escolhidos}]
    if desconhecidos:
        print(f"--confirmar cita alvo que não está na auditoria: {', '.join(desconhecidos)}",
              file=sys.stderr)
        return EXIT_PARADA
    if not confirmados:
        print("nenhum alvo confirmado: nada foi tocado. Confirme com --confirmar <nomes>.",
              file=sys.stderr)
        return EXIT_PARADA

    # sem registro explícito (linha de comando), usa os coletores de verdade
    coletores = coletores_padrao() if coletores is None else coletores
    adaptadores = adaptadores_padrao() if adaptadores is None else adaptadores
    def limite(chave, padrao):
        """`or` não serve aqui: `0` é um valor que o dono pode ter escrito de propósito, e
        `0 or 120` devolve 120 — o limite configurado sumiria sem uma palavra."""
        valor = cfg.valor(chave)
        return padrao if valor is None else valor

    # sem padrão, um limite ausente viraria espera infinita no coletor
    contexto = {"timeout": limite("limites.timeout_por_comando", 20),
                "orcamento": limite("limites.orcamento_por_alvo", 120),
                "orcamento_urls": limite("limites.orcamento_urls", 120),
                "http_timeout": limite("limites.http_timeout", 8),
                # a janela dos insights é ancorada no --at pelo adaptador; aqui só o tamanho
                "janela": limite("insights.janela", "24h"),
                "at": args.at,
                "logs_da_rodada": {}}      # um por endereço, e não por alvo: o erro num tranca para todos

    if args.janela_horas is not None:
        contexto["janela"] = f"{args.janela_horas}h"
    if args.orcamento is not None:
        contexto["orcamento"] = args.orcamento

    top = args.top if args.top is not None else limite("insights.top", 15)
    erro = opcoes_invalidas(contexto["janela"], top)
    if erro:
        print(erro, file=sys.stderr)
        return EXIT_PARADA

    relatorio = report_mod.novo(generated_at=args.at)
    relatorio["opcoes"] = {"janela": contexto["janela"], "orcamento": contexto["orcamento"],
                           "orcamento_urls": contexto["orcamento_urls"], "top": top, "dias_de_logins": logins.DIAS,
                           "dias_de_acessos": acessos.DIAS, "acesso_novo": True}
    for alvo in escolhidos:
        if alvo["nome"] not in confirmados:
            registro = report_mod.novo_alvo(alvo["nome"], alvo["tipo"], onde_de(alvo))
            registro["nao_coletado"].append(report_mod.na("alvo não confirmado nesta execução"))
            registro["coletado"] = False
            relatorio["alvos"].append(registro)
            continue
        registro = coletar_alvo(alvo, coletores.get(alvo["tipo"]), contexto, adaptadores)
        registro["coletado"] = True
        relatorio["alvos"].append(registro)

    from lib import aceites as aceites_mod
    from lib import historico as hist
    # antes dos aceites, para o "era eu" valer também para o que veio de outra rodada
    hist.trazer_entradas_abertas(Path(args.out), relatorio["alvos"])
    hist.comparar_acesso(Path(args.out), relatorio["alvos"], args.at)
    try:
        relatorio["aceites"] = aceites_mod.aplicar(relatorio["alvos"], cfg.aceites(),
                                                   hoje=args.at[:10])
    except ValueError as erro:        # aceite mal escrito: dizer qual linha arrumar, não um traceback
        print(f"aceite inválido: {erro}", file=sys.stderr)
        return EXIT_PARADA
    # a saúde só depois do aceite: achado aceito não pode deixar o alvo vermelho
    for registro in relatorio["alvos"]:
        agravar_saude(registro)
    # a cobertura vem depois: o teto do verde não pode ser aplicado antes de os aceites
    # terem tirado de cena as regras que o dono já decidiu aceitar
    aplicar_cobertura(relatorio["alvos"],
                      aceites_vigentes={x.get("regra")
                                        for x in (relatorio.get("aceites") or [])
                                        if not x.get("vencido")})
    from lib.nota import nota_geral
    relatorio["nota_geral"] = nota_geral(relatorio["alvos"], relatorio["aceites"])
    # a remediação vem do catálogo versionado, depois do aceite: achado aceito não precisa de
    # passo a passo, e achado que sobrou precisa — inclusive o de aceite vencido
    from lib import remediacao
    for registro in relatorio["alvos"]:
        for achado in registro["achados"]:
            bloco = remediacao.para(achado.get("regra"))
            if bloco:
                achado["como_resolver"] = bloco

    relatorio = report_mod.ordenar(relatorio)
    relatorio["inventario"] = report_mod.montar_inventario(relatorio)

    if cfg.valor("historico.comparar_com_anterior"):
        anterior = hist.pasta_anterior(Path(args.out))
        if anterior is not None:
            relatorio["historico"] = hist.comparar(
                json.loads((anterior / "report.json").read_text(encoding="utf-8")),
                relatorio, nome_anterior=anterior.name)

    try:
        # allow_nan=False: NaN e Infinity são aceitos pelo json do Python e REJEITADOS por
        # todo o resto do mundo. Melhor parar dizendo o que veio errado do que entregar um
        # arquivo que só o Python relê.
        conteudo = json.dumps(relatorio, ensure_ascii=False, indent=1, allow_nan=False)
    except ValueError as erro:
        print(f"o relatório trouxe um valor que não é um número representável em JSON "
              f"({erro}); nada foi gravado", file=sys.stderr)
        return EXIT_PARADA

    saida = Path(args.out)
    saida.mkdir(parents=True, exist_ok=True)
    destino = saida / "report.json"
    destino.write_text(conteudo, encoding="utf-8")

    print(f"report.json: {destino}")
    for alvo in relatorio["alvos"]:
        print(f"  {alvo['saude']:<10} {alvo['nome']:<24} {alvo['tipo']}")
    return EXIT_OK


if __name__ == "__main__":
    raise SystemExit(main())
