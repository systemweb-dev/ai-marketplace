"""Coletor do alvo `host`: a máquina por SSH, mais os componentes declarados nela.

A máquina vira um componente de papel `maquina`, carregando o destino ssh — é assim que o endereço
chega ao adaptador sem mudar o contrato `perguntar(pergunta, componente, contexto)`.
"""
from lib import catalogo_host, descoberta, leitura_host, logins, produtos, redact, runner
from lib import report as report_mod
from lib.coletores import acesso_host
from lib.orcamento import Prazo

ACESSO = ("Acesso com a identidade SSH de quem executou a auditoria ({usuario}). "
          "A restrição de comandos é da skill, não do servidor.")
RESTRITO = "Acesso restrito no servidor: a chave só executa o script de coleta."
PRAZO_DOS_LOGINS = 60     # segundos para todos os comandos de `_logins`


def _rodar(alvo, contexto, chave, erros):
    comando = catalogo_host.carregar()["comandos"][chave]
    return runner.run_ssh(alvo["ssh_destino"], alvo.get("porta"), comando, contexto["timeout"], erros)


REGRAS_PRODUZIDAS = {"servico_declarado_ausente", "SEC_BIND_ALL_INTERFACES"}
FONTE_DA_ORIGEM = {"unidade": "servicos", "processo": "portas", "container": "containers"}
PAPEIS_COM_DADO = {"banco", "cache", "busca", "fila"}


def _comparar(alvo, contexto, declarados, erros):
    """Declarado × encontrado, por `origem`. Devolve (notas, descobertos).

    Ausência só vira achado se a fonte de origem respondeu.
    """
    saidas = {chave: _rodar(alvo, contexto, chave, erros) for chave in FONTE_DA_ORIGEM.values()}
    resultado = descoberta.descobrir(saidas, produtos.carregar(),
                                     catalogo_host.carregar()["ignorar"])
    encontrados = {c["origem"]: c for c in resultado["candidatos"]}
    notas = []
    for comp in declarados:
        origem = comp.get("origem")
        if not origem:
            continue
        fonte = FONTE_DA_ORIGEM[origem.split(":", 1)[0]]
        visto = encontrados.get(origem)
        if visto is None and saidas[fonte] is None:
            notas.append(report_mod.na(f"{comp['nome']}: não medido — a leitura de {fonte} falhou"))
        elif visto is None:
            comp["achados"].append({"regra": "servico_declarado_ausente", "objeto": comp["nome"],
                                    "severidade": "high"})
        elif visto["todas_interfaces"] and comp.get("papel") in PAPEIS_COM_DADO:
            comp["achados"].append({"regra": "SEC_BIND_ALL_INTERFACES", "severidade": "medium",
                                    "objeto": f"{comp['nome']}:{','.join(map(str, visto['portas']))}"})
    declaradas = {c.get("origem") for c in declarados}
    descobertos = []
    # pela LISTA, não pelo dicionário: candidatos não graváveis compartilham a origem
    # "(não gravável)" e colapsariam numa chave só, perdendo a nota.
    for visto in resultado["candidatos"]:
        origem = visto["origem"]
        if visto["reconhecido"] and origem not in declaradas:
            descobertos.append({"produto": visto["produto"], "origem": origem})
            notas.append(report_mod.na(f"descoberto e não declarado: {visto['produto']} "
                                       f"({origem}) — rode `configurar.py descobrir --alvo "
                                       f"{alvo['nome']}`"))
    return notas, descobertos


def _sem_prova(alvo, linhas, erros, avisos):
    if alvo.get("acesso_restrito"):
        return "a chave só executa o script do servidor: libere nele a leitura do registro do SSH (`journalctl`)"
    if any("not seeing messages" in aviso for aviso in avisos):
        return "o usuário da auditoria não pode ler o registro: inclua-o no grupo `systemd-journal`"
    if erros:
        return redact.scrub_text(erros[-1]["reason"])
    if linhas and not logins.formato_conhecido(linhas):
        return "o registro do SSH veio em formato inesperado"
    return "a entrada da própria auditoria não apareceu no registro do SSH"


def _logins(alvo, contexto, usuario):
    """Quem tentou entrar por SSH. Devolve `(fatos, achados)`.

    Registro vazio não prova que ninguém tentou: unidade com outro nome e falta de permissão também vêm
    vazias, sem erro. A prova é a entrada desta leitura, que abre uma conexão nova.
    """
    comandos = catalogo_host.carregar()["comandos"]
    prazo = Prazo(PRAZO_DOS_LOGINS)
    erros, avisos = [], []

    def rodar(chave, **opcoes):
        if prazo.esgotado():
            erros.append({"reason": f"a leitura do registro passou de {PRAZO_DOS_LOGINS} segundos"})
            return ""
        return runner.run_ssh(alvo["ssh_destino"], alvo.get("porta"), comandos[chave],
                              prazo.timeout(contexto["timeout"]), erros, **opcoes) or ""

    hora = logins.hora(rodar("ssh_hora"))
    linhas = []
    for _ in range(2):              # o registro pode atrasar: uma segunda leitura antes de desistir
        saida = rodar("ssh_registro", nova=True, avisos=avisos) if hora else ""
        linhas = logins.ler(saida)
        if hora and logins.tem_prova(linhas, usuario, hora):
            break
    else:
        return {"lido": False, "motivo": _sem_prova(alvo, linhas, erros, avisos),
                "maquina": linhas[0].maquina if linhas else None}, []

    desde, sem_conferir = None, 0       # None em `sem_conferir`: as entradas cortadas não puderam ser lidas
    if logins.primeira_hora(rodar("ssh_cobertura")) is None:
        inicio = logins.primeira_hora(rodar("ssh_inicio")) or linhas[0].quando
        if inicio > hora - logins.DIAS * 86400 - logins.JANELA:      # senão, o registro cobre a janela
            desde, sem_conferir = inicio, logins.entradas_sem_conferir(linhas, inicio)
    if saida.count("\n") >= logins.TETO:
        desde = linhas[0].quando
        entradas = logins.ler(rodar("ssh_entradas"))
        sem_conferir = logins.entradas_sem_conferir(entradas, desde) if entradas else None
    contagem = logins.contar(linhas)
    aceita = logins.aceita_senha(rodar("ssh_config"), contagem["ultimo_erro"] is not None)
    desde = logins.carimbo(desde) if desde else None
    return ({"lido": True, "maquina": linhas[0].maquina, "tentativas": contagem["tentativas"],
             "ultimo_erro": contagem["ultimo_erro"], "aceita_senha": aceita, "desde": desde,
             "sem_conferir": sem_conferir,
             "descartou": bool(logins.DESCARTE.search(saida))}, logins.achados(alvo["nome"], contagem, aceita, desde))


def coletar(alvo, contexto):
    erros = []
    usuario = _rodar(alvo, contexto, "usuario", erros)
    if usuario is None:
        motivo = redact.scrub_text(erros[0]["reason"]) if erros else "o ssh falhou sem detalhe"
        return {"saude": "sem dados", "fatos": {}, "componentes": [], "achados": [],
                "nao_coletado": [report_mod.na(motivo)]}
    usuario = usuario.strip()
    fatos = {"usuario": usuario,
             "acesso": RESTRITO if alvo.get("acesso_restrito") else ACESSO.format(usuario=usuario)}
    kernel = _rodar(alvo, contexto, "kernel", erros)
    if kernel:
        fatos["kernel"] = kernel.strip()
    sistema = leitura_host.sistema(_rodar(alvo, contexto, "sistema", erros) or "")
    if sistema:
        fatos["sistema"] = sistema
    maquina = {"nome": alvo["nome"], "papel": "maquina", "papel_origem": "declarado",
               "ssh_destino": alvo["ssh_destino"], "porta": alvo.get("porta"),
               "respostas": [], "achados": []}
    if alvo.get("metricas_url"):
        maquina["metricas_url"] = alvo["metricas_url"]
    # o destino ssh vai junto: é por ele que as perguntas comuns e as de produto chegam ao servidor
    declarados = [{**c, "papel_origem": "declarado", "ssh_destino": alvo["ssh_destino"],
                   "porta": alvo.get("porta"), "respostas": [], "achados": []}
                  for c in alvo.get("componente", []) if c.get("nome") != alvo["nome"]]
    notas, descobertos = _comparar(alvo, contexto, declarados, erros)
    if descobertos:
        fatos["descobertos"] = descobertos
    fatos["logins"], achados = _logins(alvo, contexto, usuario)
    try:
        fatos["acesso_novo"] = acesso_host.ler(alvo, contexto)
    except Exception:                 # resposta que ninguém previu não pode levar junto o resto do servidor
        fatos["acesso_novo"] = {"maquina": None, "contas": None, "fontes": {},
                                "faltas": ["não deu para ver chaves, tarefas, portas e containers (a leitura parou num erro interno)"]}
    return {"saude": "🟢", "fatos": fatos, "componentes": [maquina, *declarados], "achados": achados,
            "nao_coletado": notas}
