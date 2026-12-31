"""Coletor do alvo docker — o miolo é o `assemble_report` que já existia, sem mudança.

O que mudou é a moldura: ele recebe um alvo, devolve o bloco daquele alvo, e a URL de métricas
vem do alvo (nunca de descoberta). O schema interno continua o v1, em `docker_report.py`.
"""
import re
from lib.redact import redact_container, redact_service, scrub_info, scrub_text
from lib.rules import (findings_for_workload, findings_operational,
                       findings_from_errors, findings_from_cert)
from lib.runner import run
import inspect
import json
from lib import acesso_novo, cert, discover, impact, metrics, produtos, stacks
from lib.coletores.docker_allowlist import ID_DE_TASK, inspect_de_task
from lib.coletores.docker_report import na, new_report, split_image

USO_POR_NO = "uso de CPU/mem em tempo real por nó"
DEFAULT_TIMEOUT = 15

# A tabela de produtos saiu daqui para `references/produtos.toml`: era a terceira lista
# chaveada por nome de imagem espalhada pelo código, e acrescentar um produto exigia editar
# três. Ver `lib/produtos.py`.


# Tipos que GUARDAM ESTADO. Nenhum deles pode ser deduzido da tag — ver `detect_kind`.
_COM_ESTADO = {"fila", "fila/broker", "banco", "cache", "cache/fila", "busca", "object-storage"}


def detect_kind(referencia):
    """Tipo do serviço a partir da referência da imagem (`repo:tag@digest`).

    O CAMINHO da imagem é a identidade do produto, e nele o casamento por substring vale.
    A TAG é o último recurso, com duas restrições:

    1. precisa NOMEAR o produto no primeiro segmento (`prometheus-v2.44.0`), não apenas
       contê-lo — é o caso real do bundle `portainer/template-swarm-monitoring`, em que o
       caminho não diz nada e a ferramenta só aparece na tag;
    2. nunca decide um tipo COM ESTADO. Na tag, um datastore quase sempre é o *sabor* da
       aplicação: `umami:postgresql-latest` é o umami que fala com Postgres, e classificá-lo
       como banco o punha em `metrics.STATEFUL` — ele saía no relatório como ponto único de
       falha com estado. Errar aqui não produz um rótulo feio, produz um risco inventado.

    Bundle que esconde um serviço com estado continua tendo saída: declarar `papel` no
    `[[alvo.componente]]` do `alvos.toml`.
    """
    partes = split_image(referencia)
    catalogo = produtos.carregar()
    kind = produtos.kind_do_caminho(partes["image"], catalogo)
    if kind:
        return kind
    primeiro = (partes["tag"] or "").lower().split("-")[0]
    return produtos.kind_da_tag(primeiro, _COM_ESTADO, catalogo) or "app"


# ---------------------------------------------------------------- gate de context (seam testável)
def _jlines(out):
    return [json.loads(l) for l in (out or "").splitlines() if l.strip()]


def _first(out):
    """`docker inspect` retorna uma lista JSON; pega o 1º objeto (ou None)."""
    if not out:
        return None
    data = json.loads(out)
    return data[0] if isinstance(data, list) and data else (data or None)


def _state(t):
    """Primeira palavra de CurrentState: 'Running 3 days ago' -> 'Running'."""
    return str(t.get("CurrentState") or "").split()[0] if t.get("CurrentState") else ""


def _completed_job(tasks):
    """Terminou com sucesso E não há nada rodando agora.

    Só `any(Complete)` seria largo demais: um worker que roda 4/4 e reinicia saindo com 0
    também acumula tasks Complete, e ficaria isento do check de serviço parado no dia em
    que caísse de verdade. Exigir zero tasks Running fecha essa brecha.
    """
    if not tasks:
        return False
    return (any(_state(t) == "Complete" for t in tasks)
            and not any(_state(t) == "Running" for t in tasks))


_ID_DE_CONTAINER = re.compile(r"[0-9a-f]{12,64}")
_TAMANHO_DO_ID_CURTO = 12


def _exporter_por_container(servicos, rodar, avisar=None):
    """`{id curto do container: hostname}` das tasks em execução do exporter de nó.

    O `nodename` das séries dele é o id curto do container, e `instance` é um IP interno que
    muda. A ligação com a máquina só existe no Swarm, e é daqui que ela sai.

    Devolve também os serviços cuja listagem falhou: sem isso, "não consegui ler" e "não há
    exporter" sairiam iguais no relatório. `avisar(serviço, nó, saída)` recebe cada task em
    execução que o inspect não ligou a um container.
    """
    mapa, falhas = {}, []
    for servico in servicos if isinstance(servicos, list) else []:
        nome = servico.get("name")
        rotulo = f'{servico.get("image") or ""}:{servico.get("tag") or ""} {nome or ""}'
        if not nome or not produtos.container_liga_no(rotulo):
            continue
        bruto = rodar(["docker", "service", "ps", nome, "--filter", "desired-state=running",
                       "--no-trunc", "--format", "{{json .}}"])
        if bruto is None:
            falhas.append(nome)
            continue
        for task in _jlines(bruto):
            id_da_task, no = task.get("ID"), task.get("Node")
            if (_state(task) != "Running" or not no
                    or not ID_DE_TASK.fullmatch(str(id_da_task or ""))):
                continue
            saida = rodar(inspect_de_task(id_da_task))
            container = (saida or "").strip()
            if _ID_DE_CONTAINER.fullmatch(container):
                mapa[container[:_TAMANHO_DO_ID_CURTO]] = no
            elif avisar:
                avisar(nome, no, saida)
    return mapa, falhas


def _acesso(r, info, svc_raw, servicos, abertas, ps_raw, soltos):
    """O que dá poder sobre as máquinas do cluster. Container solto só se vê na máquina a que o Docker conecta."""
    maquina = acesso_novo.identificar(info["Name"]) if (info or {}).get("Name") else None
    lido = {"maquina": maquina, "faltas": [], "contas": None, "fontes": {"portas": {}, "containers": {}}}
    fontes = lido["fontes"]
    if svc_raw is not None:
        fontes["containers"]["servicos"] = acesso_novo.juntar_containers(*servicos)[0]
        fontes["portas"]["servicos"] = acesso_novo.escopo(
            itens={acesso_novo.codigo(nome, str(p)): {"nome": f"porta {p} (serviço {acesso_novo.exibir(nome)})", "valor": "", "porta": p}
                   for nome, p in abertas},
            # sem o serviço, não se sabe quais portas dele sumiram: a leitura das portas não vale para fechar nada
            lido="parte" if servicos[1] else "sim", motivo="um serviço não respondeu" if servicos[1] else None)
    elif info is None or r["cluster"]["swarm"]:
        lido["faltas"].append("os serviços do cluster não foram lidos")
    if maquina and ps_raw is not None:
        fontes["containers"][f"maquina {maquina}"], fontes["portas"][f"maquina {maquina}"] = acesso_novo.juntar_containers(*soltos)
    else:
        lido["faltas"].append("os containers soltos da máquina conectada não foram lidos")
    return lido


def assemble_report(run_fn, timeout, context, generated_at, connected_node):
    """Monta o report.json a partir de comandos read-only.

    DÍVIDA TÉCNICA (code review 19/08/2026): complexidade ciclomática 25 (limite 10).
    Quando for mexer aqui, extrair _collect_nodes / _collect_services / _collect_containers.
    Adiado de propósito: é o coração da coleta e os testes cobrem o comportamento atual. `run_fn(cmd, timeout) -> str|None`."""
    r = new_report(generated_at=generated_at, context=context)
    errs = []                       # motivos reais das falhas (TLS expirado, timeout, etc.)

    # Detecta a assinatura UMA vez. Usar try/except TypeError aqui seria perigoso: um
    # TypeError vindo de DENTRO do runner (após o comando já ter rodado) causaria uma
    # segunda execução — e ainda mascararia o bug real.
    _accepts_errors = len(inspect.signature(run_fn).parameters) >= 3

    def _run(cmd, t=timeout):
        return run_fn(cmd, t, errs) if _accepts_errors else run_fn(cmd, t)

    def _why(default):
        return errs[0]["reason"] if errs else default
    r["scope"] = {"connected_node": connected_node, "container_checks_cover": "only_connected_node"}

    # --- health / info (cluster)
    info = _first_json(_run(["docker", "info", "--format", "{{json .}}"]))
    if info is not None:
        r["cluster"]["engine_version"] = info.get("ServerVersion")
        r["cluster"]["swarm"] = (info.get("Swarm", {}) or {}).get("LocalNodeState") == "active"
        r["health"]["info"] = scrub_info(info)
    else:
        r["not_collected"].append({"what": "docker info", "reason": _why("indisponível")})

    # --- nodes (swarm; capacidade — uso real não existe sem métricas)
    nodes_raw = _run(["docker", "node", "ls", "--format", "{{json .}}"])

    # UMA chamada traz as tasks de TODOS os nós (campos .Node/.Name/.CurrentState/.Error).
    # Evita 1 chamada por serviço/nó — em cluster remoto isso era o gargalo.
    all_tasks = []
    if nodes_raw:
        node_ids = [n.get("ID") or n.get("Hostname") for n in _jlines(nodes_raw)]
        node_ids = [x for x in node_ids if x]
        if node_ids:
            # Chamada mais pesada da coleta (todas as tasks do cluster de uma vez).
            # Precisa de folga: com dezenas de serviços passa fácil dos 15s padrão.
            raw = _run(["docker", "node", "ps", *node_ids,
                        "--format", "{{json .}}", "--no-trunc"], max(timeout * 4, 60))
            if raw is None:
                tasks_ok = False
                r["not_collected"].append({"what": "tasks por nó/serviço",
                                           "reason": _why("listagem de tasks indisponível")})
            else:
                tasks_ok = True
                all_tasks = _jlines(raw)
        else:
            tasks_ok = False
    else:
        tasks_ok = False

    def _task_err(t):
        """Erro de task é texto livre do daemon — sanitiza e trunca (ver redact.scrub_text)."""
        return scrub_text(t.get("Error") or t.get("CurrentState") or "")

    def _is_recent(t):
        """CurrentState traz 'X minutes/hours/days ago' — só conta falha das últimas ~24h."""
        cs = str(t.get("CurrentState") or "").lower()
        return not any(w in cs for w in (" days ago", " weeks ago", " months ago", " years ago"))

    # o `docker node ps` com vários nós repete a listagem — dedupe pelo ID da task
    seen_ids, deduped = set(), []
    for t in all_tasks:
        tid = t.get("ID")
        if tid and tid in seen_ids:
            continue
        seen_ids.add(tid)
        deduped.append(t)
    all_tasks = deduped

    tasks_by_node, tasks_by_service = {}, {}
    for t in all_tasks:
        tasks_by_node.setdefault(t.get("Node"), []).append(t)
        tasks_by_service.setdefault(str(t.get("Name") or "").split(".")[0], []).append(t)
    if nodes_raw is None:
        r["nodes"] = na(_why("node ls indisponível (não-swarm)"))
    else:
        for n in _jlines(nodes_raw):
            nid = n.get("ID") or n.get("Hostname")
            insp = _first(_run(["docker", "node", "inspect", nid])) or {}
            desc = insp.get("Description", {}) or {}
            res = desc.get("Resources", {}) or {}
            plat = desc.get("Platform", {}) or {}
            mgr = insp.get("ManagerStatus") or {}
            # tasks deste nó (do índice montado numa única chamada)
            tasks = tasks_by_node.get(n.get("Hostname"), [])
            running = sum(1 for t in tasks if _state(t) == "Running")
            failed = [t for t in tasks if _state(t) in ("Failed", "Rejected") and _is_recent(t)]
            r["nodes"].append({
                "hostname": n.get("Hostname"), "role": n.get("ManagerStatus") or "worker",
                "availability": n.get("Availability"), "state": n.get("Status"),
                "leader": bool(mgr.get("Leader", False)),
                "reachability": mgr.get("Reachability"),
                "engine": (desc.get("Engine", {}) or {}).get("EngineVersion"),
                "platform": f'{plat.get("OS", "")}/{plat.get("Architecture", "")}'.strip("/"),
                "capacity": {"nano_cpus": res.get("NanoCPUs"), "mem_bytes": res.get("MemoryBytes")},
                "tasks_running": running if tasks_ok else None,
                "tasks_failed": len(failed) if tasks_ok else None,
                "failed_examples": [f'{t.get("Name")}: {_task_err(t)}' for t in failed[:3]],
            })
        r["not_collected"].append({"what": USO_POR_NO,
                                   "reason": "requer Prometheus/cAdvisor (capacidade é reportada)"})

    # --- disco (nó conectado): imagens/containers/volumes/cache e o que dá pra recuperar
    df_raw = _run(["docker", "system", "df", "--format", "{{json .}}"])
    df = _jlines(df_raw)
    if df:
        r["disk"] = [{"tipo": d.get("Type"), "total": d.get("TotalCount"), "ativo": d.get("Active"),
                      "tamanho": d.get("Size"), "recuperavel": d.get("Reclaimable")} for d in df]
    else:
        r["disk"] = na(_why("docker system df indisponível"))

    # --- services (cluster-wide — achados de segurança confiáveis)
    poderosos, mudos, abertas = [], [], []       # o que cada serviço pode sobre o servidor, os que não responderam e as portas
    svc_raw = _run(["docker", "service", "ls", "--format", "{{json .}}"])
    if svc_raw is None:
        r["services"] = na(_why("service ls indisponível (não-swarm)"))
    else:
        for s in _jlines(svc_raw):
            name = s.get("Name") or s.get("ID")
            insp = _first(_run(["docker", "service", "inspect", name]))
            if insp is None:
                mudos.append(name)
                continue
            red = redact_service(insp)
            img = split_image(red.get("image"))
            # tasks deste service (mesmo índice) — pega crash-loop que o "replicas ok" esconde
            tasks = tasks_by_service.get(name, [])
            failed = ([t for t in tasks if _state(t) in ("Failed", "Rejected") and _is_recent(t)]
                      if tasks_ok else [])
            completed_job = _completed_job(tasks)
            r["services"].append({
                "name": red.get("name"), "image": img["image"], "tag": img["tag"],
                "digest": img["digest"], "replicas": s.get("Replicas"), "ports": red.get("ports"),
                "env_keys": red.get("env_keys"),        # só CHAVES (seguro), útil no relatório
                "kind": detect_kind(red.get("image")),  # tipo detectado (traefik/fila/banco/…)
                "routing_labels": red.get("routing_labels") or {},
                "limits": red.get("limits"), "reservations": red.get("reservations"),
                "has_healthcheck": red.get("has_healthcheck"),
                "constraints": red.get("constraints"), "updated_at": red.get("updated_at"),
                # tipo/origem/destino apenas (redact_service já filtra) — o storage do ACME
                # do ingress é o que decide se ele pode ou não ser escalado
                "mounts": red.get("mounts"),
                "mode": red.get("mode"),
                "tasks_failed": len(failed) if tasks_ok else None, "completed_job": completed_job,
                "nodes": sorted({t.get("Node") for t in tasks
                                 if _state(t) == "Running" and t.get("Node")}),
                "failed_reason": _task_err(failed[0]) if failed else None,
            })
            poderosos.append((red["name"] or name, acesso_novo.poderes_do_container(red["privileged"], "", red["cap_add"], red["mounts"]), "", ""))
            abertas += [(red["name"] or name, porta) for porta in red["tcp_ports"]]
            r["findings"].extend(findings_for_workload({**red, **img}, scope="cluster-wide"))

    # --- quem é cada exporter de nó: o que liga a série do Prometheus ao hostname
    def _sem_ligacao(servico, no, saida):
        # o erro desta chamada é o último da lista, e `_why` devolveria o primeiro da coleta
        motivo = ((errs[-1]["reason"] if errs else "inspect indisponível") if saida is None
                  else "o inspect não devolveu o id do container")
        r["not_collected"].append({"what": f"ligação de {servico} ao nó {no}", "reason": motivo})

    exporter, sem_listagem = _exporter_por_container(r["services"], _run, _sem_ligacao)
    if exporter:
        r["exporter_por_container"] = exporter
    for nome in sem_listagem:
        r["not_collected"].append({"what": f"tasks de {nome}",
                                   "reason": _why("service ps indisponível")})

    # --- containers (SÓ o nó conectado — escopo anotado em scope)
    soltos, soltos_mudos = [], []
    conhecidos = {s["name"] for s in r["services"]} | set(mudos) if svc_raw is not None else set()
    ps_raw = _run(["docker", "ps", "--format", "{{json .}}"])
    if ps_raw is None:
        r["not_collected"].append({"what": "containers (docker ps)", "reason": _why("indisponível")})
    for c in _jlines(ps_raw):
        insp = _first(_run(["docker", "container", "inspect", c.get("ID") or c.get("Names")]))
        nome = c.get("Names") or c.get("ID")
        servico = next((x.partition("=")[2] for x in str(c.get("Labels") or "").split(",")
                        if x.startswith("com.docker.swarm.service.name=")), "")
        # sem a lista de serviços, não dá para saber se o container é de um deles
        solto, incerto = servico not in conhecidos, bool(servico) and svc_raw is None
        if solto and (incerto or insp is None):
            soltos_mudos.append(nome)
        if insp is None:
            continue
        red = redact_container(insp)
        if solto and not incerto:
            soltos.append((nome, acesso_novo.poderes_do_container(red["privileged"], red["pid_mode"], red["cap_add"], red["mounts"]),
                           str(c.get("Ports") or ""), ""))
        img = split_image(red.get("image"))
        red["name"] = c.get("Names") or c.get("ID")
        r["findings"].extend(findings_for_workload({**red, **img}, scope=connected_node))

    r["acesso_novo"] = _acesso(r, info, svc_raw, (poderosos, mudos), abertas, ps_raw, (soltos, soltos_mudos))

    # --- networks
    net_raw = _run(["docker", "network", "ls", "--format", "{{json .}}"])
    for n in _jlines(net_raw):
        r["networks"].append({"name": n.get("Name"), "driver": n.get("Driver"), "scope": n.get("Scope")})

    # --- secrets / configs (NOMES only)
    r["secrets"] = [{"name": s.get("Name")} for s in _jlines(_run(["docker", "secret", "ls", "--format", "{{json .}}"]))]
    r["configs"] = [{"name": c.get("Name")} for c in _jlines(_run(["docker", "config", "ls", "--format", "{{json .}}"]))]

    # --- counts + verdict
    r["health"]["counts"] = {
        "nodes": len(r["nodes"]) if isinstance(r["nodes"], list) else 0,
        "services": len(r["services"]) if isinstance(r["services"], list) else 0,
        "findings": len(r["findings"]),
    }
    # achados OPERACIONAIS (nó fora, réplica não convergida) — é o que define a saúde
    r["findings"].extend(findings_operational(r))
    # validade dos certificados TLS do context (só as datas; nunca a chave privada)
    try:
        tls = cert.check(context)
    except OSError:
        tls = None
    r["tls"] = tls if tls else na("context não usa TLS (ssh:// ou socket local)")
    r["findings"].extend(findings_from_cert(tls, context))
    # uma população só, antes de qualquer contagem: métricas e lista do relatório têm de
    # enxergar exatamente os mesmos achados
    r["findings"] = deduplicar_findings(r["findings"])
    m = metrics.compute(r)                 # métricas determinísticas por dimensão + top ofensores
    r["dimensions"] = m["dimensions"]
    r["top_offenders"] = m["top_offenders"]
    r["health"]["verdict"] = metrics.verdict(m["dimensions"])   # saúde = só falha ativa
    r["impact_points"] = impact.build(r)                        # risco/pendência (cenário → consequência)
    r["health"]["counts"]["findings"] = len(r["findings"])
    if errs:
        r["collection_errors"] = errs[:10]
        r["findings"].extend(findings_from_errors(errs, context))
        r["findings"] = deduplicar_findings(r["findings"])
        m = metrics.compute(r)
        r["dimensions"], r["top_offenders"] = m["dimensions"], m["top_offenders"]
        r["health"]["verdict"] = metrics.verdict(m["dimensions"])
    return r


def host_from_context(ctx, timeout):
    """Descobre o host do cluster pelo endpoint do context (pra propor URLs de métricas)."""
    out = run(["docker", "context", "inspect", ctx], timeout, context=ctx)
    try:
        data = json.loads(out)[0] if out else {}
        endpoint = ((data.get("Endpoints") or {}).get("docker") or {}).get("Host")
    except (ValueError, IndexError, AttributeError, TypeError):
        return None
    return discover.host_from_context_endpoint(endpoint)


# o miolo v1 fala green/yellow/red/unknown; o relatório v2 fala no vocabulário do inventário
SAUDE_POR_VEREDITO = {"green": "🟢", "yellow": "🟡", "red": "🔴", "unknown": "sem dados"}
# o v1 fala crit/high/med/low; o relatório v2 usa o vocabulário do coletor http também
SEVERIDADE_POR_V1 = {"crit": "critical", "critical": "critical", "high": "high",
                     "med": "medium", "medium": "medium", "low": "low", "info": "info"}


def coletar(alvo, contexto):
    """Traduz o alvo docker para o bloco do report v2.

    A URL de métricas vem do ALVO, nunca de descoberta: a descoberta alcançaria host que o usuário
    não declarou, e isso quebraria a regra de egress. Aqui ela nem é chamada — vive no modo
    configurar, como sugestão para você colar no alvos.toml.
    """
    from lib import report as report_mod
    from lib import http_get
    from lib.runner import run

    nao_coletado = []
    def rodar(cmd, timeout, errors=None):
        """Todo comando deste alvo vai para o context DELE — e só para ele."""
        return run(cmd, timeout, errors, context=alvo["context"])

    bruto = assemble_report(run_fn=rodar, timeout=contexto["timeout"], context=alvo["context"],
                            generated_at=contexto.get("at", ""), connected_node=None)

    url = alvo.get("metricas_url")
    if not url:
        nao_coletado.append(report_mod.na(
            "métricas: o alvo não declara `metricas_url` — rode `configurar.py alvos --sugerir` "
            "para ver candidatos e colar um no alvos.toml"))
    # Sem `else`: a sonda e a nota de fonte morta moram no passe de identificação
    # (`collect.identificar`), que faz UMA sonda por fonte, curto-circuita as consultas de
    # família quando ela falha, e devolve as mortas para `coletar_alvo` registrar. Sondar aqui
    # também era a segunda chamada ao mesmo endereço, e furava o teto da restrição nº 1.

    achados = _para_achados_do_relatorio(bruto.get("findings", []), alvo["nome"])
    # `stacks` não vem do coletor bruto: é derivado aqui, agrupando os services pelo prefixo
    # `<stack>_<service>` do Swarm. É o que permite o relatório mostrar cada aplicação junta,
    # com as rotas do Traefik — a pergunta "como o traefik está roteando pro app X".
    if isinstance(bruto.get("services"), list):
        bruto["stacks"] = stacks.group(bruto)

    fatos = {chave: bruto.get(chave) for chave in
             ("nodes", "services", "networks", "secrets", "configs", "stacks", "tls", "scope",
              "impact_points", "disk", "exporter_por_container", "acesso_novo")
             if bruto.get(chave) is not None}

    # cada serviço vira um componente: é o papel dele que decide quais perguntas ele recebe.
    # O que o alvo declarou vence o que a imagem sugere — imagem mente (fork, tag genérica).
    from lib.papel import papel_de

    declarados = {c["nome"]: c for c in alvo.get("componente", [])}
    componentes = []
    # alvo não-Swarm devolve `services` como aviso ({"status": "n/a"}): iterar nisso percorreria
    # as CHAVES do dicionário e quebraria no `.get` do primeiro item.
    servicos = bruto.get("services")
    for servico in (servicos if isinstance(servicos, list) else []):
        nome = servico.get("name")
        if not nome:
            continue
        declarado = declarados.get(nome, {})
        papel_da_imagem = papel_de(detect_kind(servico.get("image")), None)
        componente = report_mod.novo_componente(
            nome, papel_de(detect_kind(servico.get("image")), declarado.get("papel")))
        # De onde veio o papel. Toda medida carrega a fonte que respondeu; o papel carrega a
        # dele pelo mesmo motivo. `padrão` é "ninguém reconheceu"; `imagem` é palpite do
        # `produtos.toml`; `declarado` vence tudo, e o passe não o sobrescreve.
        componente["papel_origem"] = ("declarado" if declarado.get("papel")
                                      else "imagem" if papel_da_imagem != "app"
                                      else "padrão")
        # Guardado para o relatório poder dizer "a imagem sugeria X" quando a evidência
        # contradisser o palpite (D3).
        componente["papel_da_imagem"] = papel_da_imagem
        # D4: quem OBSERVA outros nunca recebe papel provado pela série que só retransmite. A
        # imagem é o sinal forte aqui — `novo_componente` não a guarda, e pelo nome do serviço
        # um `monitoring_agent` rodando um exporter escaparia.
        componente["exportador"] = produtos.e_exportador(
            f"{servico.get('image') or ''} {nome}")
        # Só o que veio da imagem abre o `exec` de leitura: `papel` declarado não basta.
        componente["produto"] = produtos.nome_do_caminho(servico.get("image"))
        endereco = declarado.get("metricas_url") or alvo.get("metricas_url")
        if endereco:
            componente["metricas_url"] = endereco
        if declarado.get("admin_url"):
            componente["admin_url"] = declarado["admin_url"]
        if declarado.get("senha_env"):
            componente["senha_env"] = declarado["senha_env"]
        if declarado.get("usuario"):
            componente["usuario"] = declarado["usuario"]
        componentes.append(componente)

    # Declaração que não casou com serviço nenhum é dita. No Swarm o serviço se chama
    # `<stack>_<serviço>`, e declarar `rabbitmq` para `infra_rabbitmq` fazia a declaração sumir
    # calada — a seção de pendências mandava declarar `admin_url` a quem já tinha declarado.
    existentes = sorted(s.get("name") for s in (servicos if isinstance(servicos, list) else [])
                        if s.get("name"))
    for nome in sorted(set(declarados) - set(existentes)):
        parecidos = [s for s in existentes if s.endswith(f"_{nome}") or nome in s]
        dica = (f" — talvez `{parecidos[0]}`; no Swarm o nome é `<stack>_<serviço>`"
                if parecidos else "")
        nao_coletado.append(report_mod.na(
            f"o componente declarado {nome!r} não corresponde a nenhum serviço{dica}"))

    # o que o miolo não conseguiu ver precisa chegar ao relatório, senão "sem achados" mente
    for item in bruto.get("not_collected", []):
        nao_coletado.append(report_mod.na(f"{item.get('what')}: {item.get('reason')}"))
    for erro in bruto.get("collection_errors", []):
        if isinstance(erro, dict):                 # {"cmd": ..., "reason": ...}
            nao_coletado.append(report_mod.na(f"{erro.get('cmd')}: {erro.get('reason')}"))
        else:
            nao_coletado.append(report_mod.na(str(erro)))

    return {"saude": SAUDE_POR_VEREDITO.get((bruto.get("health") or {}).get("verdict"), "sem dados"),
            "dimensoes": bruto.get("dimensions", {}),
            "fatos": fatos, "achados": achados, "componentes": componentes,
            "nao_coletado": nao_coletado}


# O sufixo de task do Swarm tem DUAS formas, e a segunda custou caro:
#   replicado: `loja_api.1.vsf7k2m9xq3b`              -> `.<slot>.<id da task>`
#   global   : `portainer_agent.k3j9x2mq8p1w.n7h4b2…` -> `.<id do nó>.<id da task>`
# Exigir dígitos no meio deixava passar justamente os agentes de infraestrutura — portainer,
# cadvisor, node-exporter, promtail —, que rodam em modo global por natureza.
_SUFIXO_DE_TASK = re.compile(r"\.(?:\d+|[a-z0-9]{10,})\.[a-z0-9]{10,}$")


def _servico_do_objeto(objeto):
    """O serviço dono do objeto. Task volta ao serviço; o resto passa intacto."""
    return _SUFIXO_DE_TASK.sub("", str(objeto)) if objeto else objeto


def deduplicar_findings(brutos):
    """Uma ocorrência por (regra, serviço), ANTES de qualquer contagem.

    O coletor varre serviços e containers; um container herda a configuração do serviço, e o
    mesmo problema nascia duas vezes. Deduplicar só na conversão para o relatório fazia
    `metrics.compute` (que roda sobre `findings`) e a lista do relatório verem populações
    diferentes — e a caixa de divergência passava a acusar uma contradição que a própria
    skill tinha criado. Uma população só, desde o começo.
    """
    limpos, vistos = [], set()
    for f in brutos:
        chave = (f.get("rule_id"), _servico_do_objeto(f.get("object")))
        if chave in vistos:
            continue
        vistos.add(chave)
        limpos.append({**f, "object": _servico_do_objeto(f.get("object"))})
    return limpos


def _para_achados_do_relatorio(brutos, alvo=None):
    """Do achado do detector (`lib/rules.py`) para o do relatório.

    A marca `expected` ATRAVESSA, virando `esperada`. Ela se perdia aqui: o detector marcava
    o que descreve o normal — o proxy que monta o `docker.sock` porque é assim que ele
    funciona, o job de migração concluído — e a conversão descartava a chave. Numa rodada
    real, 19 achados de 212 deveriam estar marcados e zero estava, então a cascata imprimia
    "nenhum esperado" duas linhas abaixo da dimensão dizendo "12 esperados".

    Só repassa `esperada` quando é verdadeira: chave `False` em todo achado é ruído no
    `report.json` e no diff entre rodadas.
    """
    achados, vistos = [], {}
    for f in brutos:
        objeto = _servico_do_objeto(f.get("object"))
        chave = (f.get("rule_id"), objeto)
        if chave in vistos:
            # mesma regra, mesmo serviço: é o mesmo problema visto de outro nível (ou em
            # outra réplica). A remediação é idêntica — conserta-se o SERVIÇO —, então
            # contar de novo só infla o número que a pessoa lê primeiro.
            continue
        achado = {"regra": f.get("rule_id"), "objeto": objeto,
                  "severidade": SEVERIDADE_POR_V1.get(f.get("severity"), "info"),
                  "detalhe": f.get("evidence")}
        if alvo is not None:
            achado["alvo"] = alvo
        if f.get("expected"):
            achado["esperada"] = True
        vistos[chave] = achado
        achados.append(achado)
    return achados

def _first_json(out):
    return json.loads(out) if out else None
