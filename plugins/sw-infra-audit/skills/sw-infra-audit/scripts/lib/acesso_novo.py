"""O que dá poder sobre o servidor (chave, tarefa, porta, container) e o que surgiu entre duas auditorias. Puro.

O nome de cada coisa é escolhido por quem a criou, e pode ser um invasor. Por isso a comparação usa um código, e o nome só
serve para exibir, depois de filtrado. Conteúdo de tarefa e opção de chave não passam por aqui: só o hash.

`fatos.acesso_novo` é `{"maquina", "faltas": [motivo], "contas": [conta] | None, "fontes": {fonte: {escopo: Escopo}}}`, e o Escopo é
`{"lido": "sim" | "parte" | "nao", "motivo", "itens": {código: {"nome", "valor", …}}, "sem_ler": [código]}`.
"""
import hashlib
import re

from lib.html_comum import plural

REGRA_DA_FONTE = {"chaves": "chave_nova", "tarefas": "tarefa_nova", "portas": "porta_nova", "containers": "container_com_poder"}
REGRAS_PRODUZIDAS = {*REGRA_DA_FONTE.values(), "acesso_inicial"}
ALTA_SEM_PROGRAMA = "alta sem programa"
PORTA_ALTA = 32768                    # daqui em diante, o sistema sorteia
FORA_DO_PADRAO = "nome fora do padrão"
SEM_PERMISSAO = "sem permissão de leitura; entrando como root, a skill lê"
PASTAS = ("/etc/crontab", "/etc/anacrontab", "/etc/cron.d", "/etc/cron.hourly", "/etc/cron.daily", "/etc/cron.weekly",
          "/etc/cron.monthly", "/var/spool/cron/crontabs", "/var/spool/cron", "/etc/systemd/system")
# Comparação exata, e não por prefixo: `/etc/localtime` não dá poder nenhum.
PASTAS_COM_PODER = {"/", "/etc", "/etc/ssh", "/etc/systemd", "/etc/cron.d", "/root", "/root/.ssh", "/home", "/var", "/run", "/var/run",
                    "/var/lib/docker", "/var/spool/cron"}
SOCKETS = {"/var/run/docker.sock", "/run/docker.sock"}
CAPACIDADES = {"ALL", "SYS_ADMIN", "SYS_PTRACE", "SYS_MODULE"}
# sem comentário, o `ssh-keygen -l` escreve as opções da chave no lugar do nome
OPCOES_DE_CHAVE = {"agent-forwarding", "cert-authority", "no-agent-forwarding", "no-port-forwarding", "no-pty", "no-user-rc",
                   "no-x11-forwarding", "port-forwarding", "pty", "restrict", "user-rc", "verify-required", "no-touch-required",
                   "x11-forwarding"}
NOME = re.compile(r"[A-Za-z0-9._@/-]+")
CAMINHO = re.compile(r"/[A-Za-z0-9._/-]{0,254}")
IMPRESSAO = re.compile(r"\d+ (SHA256:[A-Za-z0-9+/]{43}) (.*) \([A-Z0-9-]+\)")
SOMA = re.compile(r"\\?([0-9a-f]{64})  (.+)")
ERRO = re.compile(r"(?:grep|find|bfs: error|sha256sum): '?(/.*?)'?: (No such file or directory|Permission denied|Is a directory)\.?")
PUBLICADA = re.compile(r"(\S*):(\d+)(?:-(\d+))?->(\d+)(?:-\d+)?/tcp")


def linhas(texto):
    """Só a quebra de verdade separa: `splitlines` também quebra em caractere que cabe num nome de arquivo."""
    return [linha for linha in (texto or "").split("\n") if linha]


def codigo(*partes):
    return hashlib.sha256("\0".join(partes).encode("utf-8", "surrogateescape")).hexdigest()[:16]


def exibir(nome):
    return nome[:60] if NOME.fullmatch(nome or "") else FORA_DO_PADRAO


def identificar(nome):
    """Nome de conta e de máquina também é escolhido por quem o criou: fora do padrão, o relatório guarda só o código."""
    return nome if NOME.fullmatch(nome) and len(nome) <= 60 else f"{FORA_DO_PADRAO} {codigo(nome)}"


def escopo(lido="sim", motivo=None, itens=None, sem_ler=()):
    return {"lido": lido, "motivo": motivo, "itens": itens or {}, "sem_ler": sorted(sem_ler)}


def erros_por_caminho(stderr):
    """({caminho: "ausente" | "negado" | "pasta"}, entendi). Mensagem desconhecida não pode passar por leitura completa."""
    casadas = [ERRO.fullmatch(linha.strip()) for linha in linhas(stderr) if linha.strip()]
    return ({m[1]: {"N": "ausente", "P": "negado", "I": "pasta"}[m[2][0]] for m in casadas if m}, all(casadas))


# ---------------------------------------------------------------- interpretar o servidor
def contas(saida):
    """[(conta, pasta)] de quem pode abrir uma sessão."""
    campos = [linha.split(":") for linha in linhas(saida)]
    return [(c[0], c[5]) for c in campos if len(c) == 7 and not c[6].endswith(("/nologin", "/false", "/sync", "/halt", "/shutdown"))]


def onde_ficam_as_chaves(config):
    """(modelos de caminho, faltas) a partir do `sshd -T`, ou do padrão do OpenSSH se ele não respondeu."""
    opcoes = dict(linha.split(" ", 1) for linha in linhas(config) if " " in linha)
    if "authorizedkeysfile" not in opcoes:
        return [".ssh/authorized_keys", ".ssh/authorized_keys2"], ["não deu para confirmar onde o SSH guarda as chaves (`sshd -T` não respondeu)"]
    faltas = [f"o SSH também aceita acesso por `{nome}`, que a skill não lê" for chave, nome in
              (("authorizedkeyscommand", "AuthorizedKeysCommand"), ("trustedusercakeys", "TrustedUserCAKeys"))
              if opcoes.get(chave, "none") != "none"]
    return [m for m in opcoes["authorizedkeysfile"].split() if m != "none"], faltas


def caminho_das_chaves(modelo, conta, pasta):
    """O caminho pronto, ou None se ele não puder ir num comando."""
    texto = re.sub(r"%([%hu])", lambda m: {"%": "%", "h": pasta, "u": conta}[m[1]], modelo)
    texto = texto if texto.startswith("/") else f"{pasta.rstrip('/')}/{texto}"
    return texto if CAMINHO.fullmatch(texto) and ".." not in texto.split("/") else None


def impressoes(saida):
    itens = {}
    for linha in linhas(saida):
        if m := IMPRESSAO.fullmatch(linha):
            sem_nome = m[2] == "no comment" or m[2].lower() in OPCOES_DE_CHAVE
            itens[m[1]] = {"nome": "sem nome" if sem_nome else exibir(m[2]), "valor": ""}
    return itens


def tarefas(saida, stderr, falhou, pastas, motivo):
    """{pasta: Escopo}. Pasta que não existe foi lida e está vazia; a negada não foi lida. Com `falhou` e sem erro
    reconhecido, ou com linha estranha, nada foi lido, pelo `motivo`."""
    erros, entendi = erros_por_caminho(stderr)
    somas = [SOMA.fullmatch(linha) for linha in linhas(saida)]
    if not entendi or falhou and not erros or not all(somas):
        return {p: escopo("nao", motivo) for p in pastas}

    def dona(caminho):
        return next((p for p in pastas if caminho == p or caminho.startswith(p + "/")), None)

    saida_por_pasta = {p: escopo() for p in pastas}
    for m in somas:
        if pasta := dona(m[2]):
            saida_por_pasta[pasta]["itens"][codigo(m[2])] = {"nome": exibir(m[2]), "valor": m[1][:16]}
    for caminho, tipo in erros.items():
        if tipo == "negado":                         # a pasta negada esconde também as que estão dentro dela
            for pasta in {dona(caminho), *(p for p in pastas if p.startswith(caminho + "/"))} - {None}:
                saida_por_pasta[pasta] = escopo("nao", SEM_PERMISSAO)
    return saida_por_pasta


def _so_da_maquina(endereco):
    return endereco.strip("[]").removeprefix("::ffff:").startswith("127.") or endereco == "[::1]"


def portas(saida, publicadas):
    """Escopo das portas abertas para fora. `publicadas`: as que o Docker disse publicar, que ficam para o container; None se
    ele não respondeu. O nome `docker-proxy` não prova nada: qualquer programa pode usá-lo."""
    itens, sem_ler = {}, []
    for linha in linhas(saida):
        partes = linha.split()
        endereco, _, porta = partes[3].rpartition(":") if len(partes) > 3 else ("", "", "")
        if not porta.isdigit() or _so_da_maquina(endereco):
            continue
        programas = sorted(set(re.findall(r'\("((?:[^"\\]|\\.)*)",pid=', linha)))
        do_docker = "docker-proxy" in programas or not programas
        if do_docker and int(porta) in (publicadas or ()):
            continue
        alta = int(porta) >= PORTA_ALTA
        chave = f"tcp/{porta}" if not alta else codigo("programa", *programas) if programas else ALTA_SEM_PROGRAMA
        if do_docker and publicadas is None or chave == ALTA_SEM_PROGRAMA:
            sem_ler.append(chave)
            continue
        itens[chave] = {"nome": f"porta {porta}" + (f" ({exibir(programas[0])})" if programas else ""), "valor": "", "porta": int(porta),
                        "do_swarm": "dockerd" in programas, "sem_programa": not programas}
    return escopo(itens=itens, sem_ler=set(sem_ler), motivo="não dá para saber que programa as abriu; entrando como root, a skill lê" if sem_ler else None)


def poderes_do_container(privilegiado, pid, capacidades, montagens):
    """Os poderes sobre o servidor, em texto, ou "" se não tem nenhum."""
    origens = {(m.get("source") or "").rstrip("/") or "/" for m in montagens or [] if m.get("type") == "bind" and m.get("source")}
    lista = ["modo privilegiado"] * bool(privilegiado) + ["vê os programas do servidor"] * (pid == "host")
    lista += [f"capacidade {c}" for c in {str(c).upper().removeprefix("CAP_") for c in capacidades or []} & CAPACIDADES]
    lista += ["controla o Docker"] * bool(origens & SOCKETS) + [f"pasta {o} montada" for o in origens & PASTAS_COM_PODER]
    return ", ".join(sorted(lista))


def publicadas(texto):
    """[(porta, porta interna)] TCP abertas para fora, do texto do `docker ps`, que junta as seguidas numa faixa."""
    lista = []
    for endereco, porta, fim, interna in PUBLICADA.findall(texto or ""):
        if not _so_da_maquina(endereco):
            lista += [(p, int(interna) + p - int(porta)) for p in range(int(porta), int(fim or porta) + 1)]
    return lista


def portas_do_container(nome, texto):
    """{código: item}. A porta sorteada vale pela interna."""
    return {codigo(nome, f"interna {interna}" if porta >= PORTA_ALTA else str(porta)): {
        "nome": f"porta {porta} (container {exibir(nome)})", "valor": "", "porta": porta} for porta, interna in publicadas(texto)}


def juntar_containers(lista, sem_ler=()):
    """(Escopo dos containers com poder, Escopo das portas) de `[(nome, poderes, portas, serviço do Swarm)]`."""
    # do serviço vai só o código: a etiqueta é texto livre
    com_poder = {codigo(n): {"nome": exibir(n), "valor": p, "servico": s and codigo(s)} for n, p, _, s in lista if p}
    publicadas = {c: {**item, "servico": s and codigo(s)} for n, _, texto, s in lista for c, item in portas_do_container(n, texto).items()}
    return escopo(itens=com_poder, sem_ler=[codigo(n) for n in sem_ler]), escopo(itens=publicadas)


# ---------------------------------------------------------------- um dono só para cada coisa
def repartir(alvos):
    """Tira do servidor só o que um cluster lido nesta rodada já cobriu; o resto do Swarm vira falta."""
    dockers = [(a["fatos"]["acesso_novo"], a["fatos"]) for a in alvos if a.get("tipo") == "docker" and (a.get("fatos") or {}).get("acesso_novo")]
    for alvo in alvos:
        lido = (alvo.get("fatos") or {}).get("acesso_novo")
        if alvo.get("tipo") != "host" or not lido:
            continue
        clusters = [(acesso, fatos) for acesso, fatos in dockers if isinstance(fatos.get("services"), list) and isinstance(fatos.get("nodes"), list)
                    and lido["maquina"] in {identificar(n.get("hostname") or "") for n in fatos["nodes"]}]
        servicos = {codigo(s["name"]) for _, fatos in clusters for s in fatos["services"]}
        das_portas = [acesso["fontes"]["portas"].get("servicos", escopo("nao")) for acesso, _ in clusters]
        publicadas_por_servico = {i["porta"] for e in das_portas for i in e["itens"].values()}
        # com serviço que não respondeu, o que sobra pode ser dele
        inteiros = bool(clusters) and all(e["lido"] == "sim" for e in das_portas)
        for fonte in ("containers", "portas"):
            # duas máquinas podem ter o mesmo nome: só cede o que o Docker viu mesmo
            vistos = [acesso["fontes"][fonte].get(f"maquina {lido['maquina']}", escopo()) for acesso, _ in dockers]
            soltos = {c for e in vistos for c in (*e["itens"], *e["sem_ler"])}
            for dados in lido["fontes"].get(fonte, {}).values():
                ficam, orfas, cedidos = {}, [], []
                for chave, item in dados["itens"].items():
                    da_porta = (item.get("do_swarm") or item.get("sem_programa")) and item["porta"] in publicadas_por_servico
                    # a etiqueta de serviço pode ser posta à mão: só vale se o cluster conhece o serviço
                    if da_porta or item.get("servico") in servicos or chave in soltos:
                        cedidos.append(chave)
                    elif (item.get("do_swarm") or item.get("servico")) and not inteiros:
                        orfas.append(chave)
                    else:
                        ficam[chave] = item
                dados["itens"], dados["cedidos"] = ficam, sorted(cedidos)
                if orfas:
                    dados["sem_ler"] = sorted({*dados["sem_ler"], *orfas})
                    dados["motivo"] = "são do Swarm, e nenhum cluster lido por inteiro nesta rodada tem esta máquina"


# ---------------------------------------------------------------- comparar
def _dia(quando):
    return f"{quando[8:10]}/{quando[5:7]}/{quando[:4]}"


def _achado(alvo, regra, nome, objeto, quem, aconteceu, **campos):
    return {"regra": regra, "severidade": "low", "alvo": alvo, "objeto": objeto, "onde": f"{alvo} · {nome}" if nome else alvo,
            "quem": quem, "aconteceu": aconteceu, **campos}


def _novidade(alvo, fonte, onde, chave, item, em, antes, valor_antes):
    regra, nome = REGRA_DA_FONTE[fonte], item["nome"]
    quem = "A leitura não mostra quem fez."
    if fonte == "chaves":
        quem += f' A chave é da conta {exibir(onde)}, chama-se "{nome}" e tem o código {chave}. O nome é escrito por quem criou a chave, e pode ser falso.'
    periodo = f"entre a auditoria de {_dia(antes)} e a de {_dia(em)}"
    if fonte == "tarefas" and valor_antes is not None:
        aconteceu = f"O conteúdo de {nome} mudou {periodo}."
    elif fonte == "containers":
        aconteceu = f"{nome} passou a ter poder sobre o servidor {periodo}: {item['valor']}."
    else:
        aconteceu = f"{nome[0].upper() + nome[1:] if fonte != 'chaves' else 'A chave'} apareceu {periodo}."
    return _achado(alvo, regra, nome, f"{codigo(fonte, onde, chave, item['valor'])} visto em {em}", quem, aconteceu, fonte=fonte,
                   escopo=onde, codigo=chave, valor=item["valor"], antes=antes, valor_antes=valor_antes)


def _conferir(alvo, novos, motivo):
    """Um item só, com tudo o que não tem com o que comparar."""
    if not novos:
        return []
    rotulos = (("chaves", "chave de acesso", "chaves de acesso"), ("tarefas", "tarefa agendada", "tarefas agendadas"),
               ("portas", "porta aberta", "portas abertas"),
               ("containers", "container com poder sobre o servidor", "containers com poder sobre o servidor"))
    lista, contagens = [], []
    for fonte, um, varios in rotulos:
        da_fonte = [(onde, chave, item) for f, onde, chave, item in novos if f == fonte]
        if da_fonte:
            contagens.append(plural(len(da_fonte), um, varios))
        for onde, chave, item in da_fonte:
            extra = f" da conta {exibir(onde)}, código {chave}" if fonte == "chaves" else f": {item['valor']}" if fonte == "containers" else ""
            nome = item["nome"] if fonte != "portas" else item["nome"].removeprefix("porta ")
            lista.append(f"{um[0].upper() + um[1:].split(' com ')[0]} {nome}{extra}")
    marca = codigo(*sorted(f"{f} {onde} {chave} {item['valor']}" for f, onde, chave, item in novos))
    return [_achado(alvo, "acesso_inicial", None, f"ponto de partida {marca}", "A leitura não mostra quem criou.",
                    f"{motivo}: {', '.join(contagens)}.", lista=lista)]


def comparar(alvo, agora, base, contas_antes, abertos, em):
    """Os achados desta rodada: o que surgiu, mais o que segue aberto.

    `base` é `{(fonte, escopo): [(Escopo, data)]}`, da rodada mais nova até a última que leu tudo; `contas_antes`,
    `(contas, data)` ou None; `abertos`, os achados da rodada mais nova com este alvo.
    """
    agora = agora or {"fontes": {}, "contas": None}
    pendentes = {(a["fonte"], a["escopo"], a["codigo"]): a for a in abertos if a["regra"] != "acesso_inicial"}
    achados, primeiros, duvidas = [], [], []
    for fonte, escopos in agora["fontes"].items():
        for onde, lido in escopos.items():
            leituras = base.get((fonte, onde), [])
            if fonte == "chaves" and contas_antes and onde not in contas_antes[0]:
                leituras = [(escopo(), contas_antes[1])]         # a conta é nova, então a chave também é
            for chave, item in (leituras[0][0]["itens"] if leituras else {}).items():
                if _nao_lido(lido, chave):                       # nem novo nem sumiu: vale o último que se leu
                    lido["itens"].setdefault(chave, item)
            for chave, item in lido["itens"].items():
                aberto = pendentes.pop((fonte, onde, chave), None)
                if aberto:
                    achados += _seguir(alvo, fonte, onde, chave, item, em, aberto)
                    continue
                # a rodada que não leu este item não diz se ele existia
                antes, quando = next(((e, q) for e, q in leituras if chave in e["itens"] or not _nao_lido(e, chave)), (None, None))
                velho = antes and antes["itens"].get(chave)
                if antes is None:
                    (duvidas if leituras else primeiros).append((fonte, onde, chave, item))
                elif velho is None or _mudou(fonte, velho["valor"], item["valor"]):
                    achados.append(_novidade(alvo, fonte, onde, chave, item, em, quando, velho and velho["valor"]))
    for (fonte, onde, chave), aberto in pendentes.items():
        lido = agora["fontes"].get(fonte, {}).get(onde)
        sumiu = lido and not _nao_lido(lido, chave)
        conta_apagada = fonte == "chaves" and lido is None and agora["contas"] is not None
        if not sumiu and not conta_apagada:
            achados.append(aberto)
    achados += _conferir(alvo, [n for n in primeiros if n[0] != "portas"], "Primeira leitura, sem auditoria anterior para comparar")
    achados += _conferir(alvo, duvidas, "As auditorias anteriores não conseguiram ler isto, então não dá para dizer se surgiu agora")
    return achados + [a for a in abertos if a["regra"] == "acesso_inicial"]


def _seguir(alvo, fonte, onde, chave, item, em, aberto):
    """O que o item em aberto vira: nada, se voltou ao que era antes; ele mesmo; ou outro, se mudou de novo."""
    if aberto["valor_antes"] is not None and not _mudou(fonte, aberto["valor_antes"], item["valor"]):
        return []
    if aberto["valor"] == item["valor"]:
        return [aberto]
    if _mudou(fonte, aberto["valor"], item["valor"]):
        return [_novidade(alvo, fonte, onde, chave, item, em, aberto["antes"], aberto["valor_antes"])]
    # só perdeu poder: o texto acompanha, e o "fui eu" já dado continua valendo
    surgiu = aberto["objeto"].rsplit(" ", 1)[1]
    return [{**_novidade(alvo, fonte, onde, chave, item, surgiu, aberto["antes"], aberto["valor_antes"]), "objeto": aberto["objeto"]}]


def _nao_lido(lido, chave):
    """O escopo não diz se este item existe. Porta alta sem programa pode ser a de qualquer programa."""
    return (lido["lido"] != "sim" or chave in lido["sem_ler"] or chave in lido.get("cedidos", ())
            or ALTA_SEM_PROGRAMA in lido["sem_ler"] and not chave.startswith("tcp/"))


def _mudou(fonte, antes, agora):
    if fonte == "containers":                        # perder poder não é novidade
        return bool(set(agora.split(", ")) - set(antes.split(", ")))
    return antes != agora


def faltas(lido):
    """Os motivos do que não foi lido, para o relatório."""
    nomes = {"chaves": "as chaves da conta {}", "tarefas": "as tarefas em {}", "portas": "as portas", "containers": "os containers"}
    por_motivo = {}
    for fonte, escopos in lido["fontes"].items():
        for onde, dados in escopos.items():
            if dados["lido"] != "sim" or dados["sem_ler"]:
                motivo = dados["motivo"] or f"{plural(len(dados['sem_ler']), 'não respondeu', 'não responderam')} à leitura"
                por_motivo.setdefault(motivo, []).append(nomes[fonte].format(exibir(onde)))
    return [f"não deu para ver {', '.join(dict.fromkeys(oque))} ({motivo})" for motivo, oque in por_motivo.items()] + lido["faltas"]
