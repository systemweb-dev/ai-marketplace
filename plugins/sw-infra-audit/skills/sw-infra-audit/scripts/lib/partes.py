"""As partes do relatório, na ordem do menu. Cada fato é explicado em uma parte só: o Início e "O que
fazer" resumem e apontam."""
from lib import acesso_novo, acessos, capa, frases, logins
from lib.blocos import render_bloco
from lib.blocos.fila import _estado as estado_da_fila
from lib.coletores.http import DIAS_DE_ALERTA
from lib.blocos.busca import STATUS
from lib.html_comum import _e, inteiro, medido, nao_medido, painel, percentual, plural
from lib.pagina import selo
from lib.limites_produto import LIMITE_DE_CONEXOES
from lib.regras import PARTE_DA_REGRA, REGRAS_DE_ARQUIVO, REGRAS_DE_NOVIDADE

COLUNAS = (("agora", "Agora"), ("semana", "Esta semana"), ("depois", "Quando der"))
CARTOES_POR_COLUNA = 3
NOMES = {"inicio": "Início", "fazer": "O que fazer", "sistemas": "Sistemas", "maquinas": "Máquinas",
         "sites": "Sites", "dados": "Filas e bancos", "cair": "Se cair", "invasao": "Invasão", "seguranca": "Segurança",
         "ferramentas": "Ferramentas", "registro": "Registro"}


def _parte(ident, pergunta, resposta, estado, blocos, apoio="", fonte="", resumo=None):
    """`resumo` é o quadro da parte no Início: (o que é, número, legenda, desenho)."""
    return {"id": ident, "nome": NOMES[ident], "pergunta": pergunta, "resposta": resposta, "estado": estado,
            "apoio": f"<p>{apoio}</p>" if apoio else "", "blocos": [b for b in blocos if b], "fonte": fonte,
            "resumo": resumo}


def _mudos(ctx):
    nomes = ctx["clusters_mudos"]
    return nao_medido(f"os serviços de {', '.join(nomes)} não foram lidos nesta rodada") if nomes else ""


def _urgencias(ctx, ident):
    return {a["urgencia"] for a in ctx["acoes"] if a["assunto"] == ident}


# ---------------------------------------------------------------- O que fazer
def _cartao(a):
    # o esforço de quem tem parte sai junto do comando, lá
    detalhe = " · ".join(x for x in (str(a.get("alvo") or ""), f'impacto {a["impacto"]}' if a.get("impacto") else "",
                                     f'esforço {a["esforco"]}' if a.get("esforco") and not a["parte"] else "") if x)
    if a["parte"]:
        fim = f'<a class="rl-ver" href="#{_e(a["ancora"])}">ver em {NOMES[a["parte"]]}</a>'
    else:
        fim = (f'<p>{_e(capa._legivel(a.get("porque")))}</p>'
               + (f'<pre>{_e(a["comando"])}</pre>' if a.get("comando") else "")
               + (f'<p><b>Como conferir:</b> {_e(a["conferir"])}</p>' if a.get("conferir") else ""))
    return (f'<li class="rl-cartao" data-inteiro><h4>{_e(capa._legivel(a.get("titulo")))}</h4>'
            f'<p class="bl-mini">{_e(detalhe)}</p>{fim}</li>')


def _coluna(chave, titulo, acoes):
    da_ia = [a for a in acoes if a["da_ia"]]
    problemas = [a for a in acoes if not a["da_ia"]]
    vagas = max(0, CARTOES_POR_COLUNA - len(da_ia))
    sobra = problemas[vagas:]
    mais = ""
    if sobra:
        onde = {}
        for a in sobra:
            onde[a["parte"]] = onde.get(a["parte"], 0) + 1
        links = ", ".join(f'<a href="#{p}">{n} em {NOMES[p]}</a>' for p, n in onde.items())
        mais = f'<li class="rl-mais">mais {len(sobra)}: {links}</li>'
    cartoes = "".join(_cartao(a) for a in da_ia + problemas[:vagas]) or '<li class="rl-mais">Nada aqui.</li>'
    return (f'<section class="rl-col rl-u-{chave}"><header data-cabeca><h3>{titulo}</h3><b>{len(acoes)}</b></header>'
            f'<ul>{cartoes}{mais}</ul></section>')


def _fazer(ctx):
    por = {chave: [a for a in ctx["acoes"] if a["urgencia"] == chave] for chave, _ in COLUNAS}
    colunas = "".join(_coluna(chave, titulo, por[chave]) for chave, titulo in COLUNAS)
    agora = len(por["agora"])
    return _parte("fazer", "O que fazer primeiro?", frases.fazer(agora, len(ctx["acoes"]) - agora, ctx["parcial"]),
                  frases.estado({a["urgencia"] for a in ctx["acoes"]}, medida=not ctx["parcial"]),
                  [f'<div class="rl-cols" data-colunas data-divide>{colunas}</div>'] if ctx["acoes"] else [],
                  "Cada ação leva à parte que explica o motivo e como fazer.", "auditoria")


# ---------------------------------------------------------------- os assuntos
def _sistemas(ctx):
    sistemas, _ = capa.sistemas_da_rodada(ctx["alvos"], ctx["aceites"])
    estados = [s[0] for servicos in sistemas.values() for s in servicos]
    lidos = any(e != "sem_dado" for e in estados)
    conta = capa.contar_estados(sistemas) if lidos else {}
    juntos = ctx["corte"]["juntar_online"]
    visiveis = {n: s for n, s in sistemas.items() if not (juntos and capa._pior(s) == "online")}
    ordem = sorted(visiveis, key=lambda n: (capa.ORDEM_ESTADO.index(capa._pior(sistemas[n])), n))
    quadros = "".join(f'<li class="rl-q-{capa.TOM_ESTADO[capa._pior(sistemas[n])]}"><b>{_e(n)}</b>'
                      + (f'<span>{capa.ROTULO_ESTADO[capa._pior(sistemas[n])]}</span>'
                         if capa._pior(sistemas[n]) != "online" else "") + "</li>" for n in ordem)
    mapa = (f'<div class="rl-cx"><p class="rl-leg"><span class="rl-q-ok">No ar</span><span class="rl-q-warn">Pede atenção'
            f'</span><span class="rl-q-crit">Fora do ar</span><span class="rl-q-neutro">Parado de propósito</span></p>'
            f'<ul class="rl-quadros" data-divide>{quadros}</ul></div>') if quadros else ""
    nota = ctx["nota"] or {}
    pontos = "".join(f'<i class="rl-q-{tom}"></i>' for tom in ("crit", "warn", "neutro", "ok")
                     for _ in range(conta.get(tom, 0)))
    if nota:
        online = f'{nota["online"]} de {nota["base"]}'
    else:
        online = f'{sum(e in ("online", "alerta") for e in estados)} de {len(estados)}' if lidos else "—"
    return _parte("sistemas", "Está tudo funcionando?", frases.sistemas(conta, bool(ctx["clusters_mudos"])),
                  frases.estado(_urgencias(ctx, "sistemas"), fora=bool(conta.get("crit")),
                                alerta=bool(conta.get("warn")), medida=lidos and not ctx["clusters_mudos"]),
                  [_mudos(ctx), mapa, ctx["html"]["saude"], render_bloco("consumo", ctx["dados"]["consumo"]),
                   *ctx["problemas"]["sistemas"], ctx["html"]["outros"]],
                  capa._nomes_da_barra(capa._nomes_por_estado(ctx)) if nota else "", "Disponibilidade dos últimos 7 dias",
                  ("Os programas que você mantém", online, "serviços no ar" if lidos else "não medido", f'<span class="rl-pontos">{pontos}</span>'))


def _pior_uso(item):
    return max((item[c] for c in ("memoria", "disco", "cpu") if item.get(c) is not None), default=-1)


def _maquinas(ctx):
    dados = ctx["dados"]["maquinas"]
    itens = sorted(dados.get("itens") or [], key=lambda i: (-_pior_uso(i), str(i.get("nome"))))
    medidas = [i for i in itens if _pior_uso(i) >= 0]
    usos = [_pior_uso(i) for i in medidas]
    fora = sum(str(n.get("estado") or "").lower() != "ready" for n in dados.get("nos") or [])
    barras = "".join(f'<i class="{"rl-alta" if u >= frases.USO_ALTO else ""}" style="height:{min(u, 100):.0f}%"></i>'
                     for u in usos[:12])
    resumo = ("Os servidores onde tudo roda", percentual(usos[0]), f'é o maior uso, em {medidas[0].get("nome")}',
              f'<span class="rl-barras">{barras}</span>') if usos else \
        ("Os servidores onde tudo roda", "—", "não medido", "")
    return _parte("maquinas", "Alguma máquina está cheia?", frases.maquinas(itens, fora),
                  frases.estado(_urgencias(ctx, "maquinas"), fora=bool(fora),
                                alerta=any(u >= frases.USO_DE_ATENCAO for u in usos), medida=bool(usos)),
                  [render_bloco("maquinas", dict(dados, itens=itens)), *ctx["problemas"]["maquinas"],
                   render_bloco("servidores", ctx["dados"]["servidores"])], "", ctx["fonte"], resumo)


def _parte_dos_acessos(itens, classes):
    """Percentual dos acessos que terminaram nestas classes de resposta; None sem medida."""
    status = [s for i in itens for s in i.get("status") or []]
    total = sum(s.get("valor") or 0 for s in status)
    return 100 * sum(s.get("valor") or 0 for s in status if str(s.get("chave"))[:1] in classes) / total if total else None


def _sites(ctx):
    itens = ctx["dados"]["entrada"].get("itens") or []
    urls = ctx["dados"]["urls"].get("geral") or []
    certo = _parte_dos_acessos(itens, "123")
    vencendo = sum(1 for c in ctx["certificados"] if c["dias"] is not None and c["dias"] <= DIAS_DE_ALERTA)
    fora = len(capa.enderecos_fora(ctx["alvos"], ctx["aceites"]))
    medidas = ([("erros", _parte_dos_acessos(itens, "5"))] + [("resposta", i.get("latencia")) for i in itens]
               + [("erros", u["pct_5xx"]) for u in urls] + [("resposta", u["p95_ms"]) for u in urls])
    fora_da_faixa = any(capa._tom_da_metrica(nome, v) != "ok" for nome, v in medidas if v is not None)
    faixa = ctx["html"]["faixa_de_resposta"]
    desenho = (f'<span class="rl-fita"><i style="flex:{certo:.1f}"></i><i style="flex:{100 - certo:.1f}"></i></span>'
               if certo is not None else "")
    if certo is not None:
        numero, legenda = percentual(certo), "dos acessos dão certo"
    elif urls:
        numero, legenda = inteiro(len(urls)), "URL medida" if len(urls) == 1 else "URLs medidas"
    else:
        numero, legenda = "—", "acessos não medidos"
    return _parte("sites", "As pessoas conseguem acessar?", frases.sites(certo, vencendo, fora, len(urls)),
                  frases.estado(_urgencias(ctx, "sites"), fora=bool(fora), alerta=bool(vencendo) or fora_da_faixa,
                                medida=bool(ctx["certificados"]) or any(v is not None for _, v in medidas)),
                  [render_bloco("entrada", ctx["dados"]["entrada"]), faixa, *ctx["problemas"]["sites"],
                   render_bloco("urls", ctx["dados"]["urls"]), capa._certificados(ctx["certificados"])], "", ctx["fonte"],
                  ("Endereços públicos", numero, legenda, desenho))


def _dados(ctx):
    filas = ctx["dados"]["fila"].get("filas") or []
    paradas = sum(1 for f in filas if estado_da_fila(f)[1] == "Parada")
    lentas = sum(1 for f in filas if estado_da_fila(f)[1] == "Lenta")
    bancos = ctx["dados"]["banco"].get("itens") or []
    buscas = [i for i in ctx["dados"]["busca"].get("itens") or [] if i.get("colecoes")]
    servicos = len(bancos) + len(ctx["dados"]["cache"].get("itens") or []) + len(buscas)
    fora_do_limite = (sum((b.get("uso") or 0) > LIMITE_DE_CONEXOES for b in bancos)
                      + sum((b.get("backup") or 0) > b.get("backup_max", 0) for b in bancos if b.get("backup") is not None)
                      + sum(STATUS.get(c.get("status"), ("ok",))[0] in ("warn", "crit") for i in buscas for c in i["colecoes"]))
    blocos = [render_bloco(p, ctx["dados"][p]) for p in ("fila", "banco", "cache", "busca") if p in ctx["papeis"]
              or ctx["dados"][p].get("itens")]
    if not any(blocos):
        blocos = [_mudos(ctx) or nao_medido("a skill não mede este tipo de sistema dentro do cluster")]
    if filas:
        numero, legenda = str(paradas), f"{'fila parada' if paradas == 1 else 'filas paradas'}, de {inteiro(len(filas))}"
    elif servicos:
        numero, legenda = str(servicos), "serviço de dados medido" if servicos == 1 else "serviços de dados medidos"
    else:
        numero, legenda = "—", "não medido"
    return _parte("dados", "As tarefas e os dados estão bem?", frases.dados(paradas, fora_do_limite, len(filas), servicos),
                  frases.estado(_urgencias(ctx, "dados"), alerta=bool(paradas or lentas or fora_do_limite),
                                medida=bool(filas or servicos)),
                  [*ctx["problemas"]["dados"], *blocos], "", ctx["fonte"], ("Tarefas e dados", numero, legenda, ""))


def _cair(ctx):
    itens = ctx["dados"]["falhas"].get("itens") or []
    return _parte("cair", "O que derruba mais coisas?", frases.cair(itens, ctx["mediu_falhas"], bool(ctx["clusters_mudos"])),
                  frases.estado(set(), alerta=bool(itens), medida=ctx["mediu_falhas"] and not ctx["clusters_mudos"]),
                  # calculado e vazio não é "não medido": aí a frase grande já diz tudo
                  [_mudos(ctx), render_bloco("falhas", ctx["dados"]["falhas"]) if itens or not ctx["mediu_falhas"] else ""],
                  "", "inventário da rodada", ("O estrago se uma peça cair", str(len(itens)) if ctx["mediu_falhas"] else "—",
                                               "pontos sem reserva" if ctx["mediu_falhas"] else "não medido", ""))


def _falta_verificar(d):
    """O que a leitura não cobriu, e o que fazer para cobrir."""
    linhas = []
    for nome, lido in d["servidores"]:
        if not lido["lido"]:
            linhas.append(f'{nome}: não deu para verificar ({lido["motivo"]}).')
            continue
        if lido["desde"]:
            linhas.append(f'{nome}: o registro só foi lido a partir de {logins.dia(lido["desde"])}.'
                          + (f' Em {plural(lido["sem_conferir"], "entrada", "entradas")} por senha, não dá para saber se '
                             "houve erros antes." if lido["sem_conferir"] else "")
                          + (" As entradas de antes disso não puderam ser lidas." if lido["sem_conferir"] is None else ""))
        if lido["descartou"]:
            linhas.append(f"{nome}: chegou mensagem demais, e o servidor descartou parte do registro.")
        if logins.a_confirmar(lido):
            linhas.append(f'{nome}: não deu para confirmar se aceita senha. ' + (
                f'A configuração diz que não, mas houve senha errada até {logins.dia(lido["ultimo_erro"])}. Se você fechou a '
                "senha depois disso, este aviso some em até 7 dias." if lido["ultimo_erro"]
                else "Confira com sshd -T, como root."))
    linhas += [f"{nome}: não deu para saber quais máquinas o cluster tem ({motivo})." for nome, motivo in d["clusters"]]
    if d["nos"]:
        linhas.append(f'{plural(len(d["nos"]), "máquina do cluster ficou", "máquinas do cluster ficaram")} de fora: '
                      f'{", ".join(d["nos"])}. Declare no alvos.toml, como host, a que ainda não estiver lá com outro nome.')
    linhas += [f"{nome}: {falta}." for nome, lido in d["acesso"] for falta in acesso_novo.faltas(lido)]
    for nome, lido in d["sites"]:
        if lido.get("junto_com"):
            linhas.append(f'Sites de {nome}: o log é o mesmo de {lido["junto_com"]}, e não é lido de novo.')
        elif not lido["lido"]:
            linhas.append(f'Sites de {nome}: não deu para verificar ({lido["motivo"]}).')
        elif acessos.em_parte(lido):
            desde = f' só foi lido a partir de {logins.dia(lido["desde"])}' if lido["desde"] else " foi lido em parte"
            linhas.append(f'Sites de {nome}: o log de acesso{desde}' + (f' ({"; ".join(lido["falta"])}).' if lido["falta"] else "."))
    return linhas


def _sites_da_invasao(ctx):
    """As contagens dos sites para a frase, ou None quando a rodada não os devia ler."""
    sites = ctx["logins"]["sites"]
    lidos = [lido for _, lido in sites if lido["lido"]]
    expostos, a_conferir = ({(a.get("alvo"), a["site"]) for a in ctx["achados"] if a.get("regra") == regra} for regra in REGRAS_DE_ARQUIVO)
    if not sites and not expostos:
        return None
    return {"clusters": len(sites), "lidos": len(lidos), "faltou": ctx["logins"]["faltou_sites"], "pedidos": sum(x["pedidos"] for x in lidos),
            "piso": any(x["piso"] for x in lidos), "expostos": len(expostos), "a_conferir": len(a_conferir)}


def _novidades(ctx):
    """O que surgiu e o que é a primeira leitura, com o lugar em palavras."""
    servidores = {nome for nome, _ in ctx["logins"]["servidores"]}

    def onde(regras):
        alvos = {a.get("alvo") for a in ctx["achados"] if a.get("regra") in regras}
        contagens = ((len(alvos & servidores), "servidor", "servidores"), (len(alvos - servidores), "cluster", "clusters"))
        return " e ".join(plural(n, um, varios) for n, um, varios in contagens if n)

    novas = [r for r in REGRAS_DE_NOVIDADE if r != "acesso_inicial"]
    return {"novas": sum(a.get("regra") in novas for a in ctx["achados"]), "onde": onde(novas), "iniciais": onde(["acesso_inicial"]),
            "faltou": ctx["logins"]["faltou_clusters"]}


def _invasao(ctx):
    d = ctx["logins"]
    lidos = [lido for _, lido in d["servidores"] if lido["lido"]]
    tentativas = sum(lido["tentativas"] for lido in lidos)
    faltou, a_confirmar = d["faltou"], d["a_confirmar"]
    com_entrada, com_senha = (len({a.get("alvo") for a in ctx["achados"] if a.get("regra") == regra})
                              for regra in ("entrada_suspeita", "senha_sob_ataque"))
    sites, novidades = _sites_da_invasao(ctx), _novidades(ctx)
    falta = "".join(f"<li>{_e(linha)}</li>" for linha in _falta_verificar(d))
    numero, legenda = "—", "não verificado"
    if lidos:
        numero = inteiro(tentativas)
        legenda = ("tentativa" if tentativas == 1 else "tentativas") + (" no que foi lido" if faltou else " em 7 dias")
    elif sites and sites["lidos"]:
        numero = inteiro(sites["pedidos"]) + ("+" if sites["piso"] else "")
        legenda = ("pedido" if sites["pedidos"] == 1 else "pedidos") + (" no que foi lido" if sites["faltou"] else " em 7 dias")
    ressalva = "Quem entra com senha ou chave roubada, sem errar antes, não aparece aqui."
    if sites:
        ressalva += " Login nos sites não é verificado, e um período sem log no meio dos 7 dias não é percebido."
    if d["acesso"]:
        ressalva += " Quem entrou como administrador pode apagar os próprios rastros."
    return _parte("invasao", "Estão tentando entrar?",
                  frases.invasao(com_entrada, com_senha, tentativas, len(lidos), faltou, a_confirmar, sites, novidades),
                  frases.estado(_urgencias(ctx, "invasao"), fora=bool(com_entrada or sites and sites["expostos"]),
                                alerta=bool(com_senha or novidades["novas"] or novidades["iniciais"] or sites and sites["a_conferir"]),
                                medida=not faltou and not a_confirmar and not d["faltou_sites"] and not d["faltou_clusters"]),
                  [*ctx["problemas"]["invasao"],
                   f'<div class="rl-cx" data-divide><h3>O que faltou verificar</h3><ul class="bl-baixos">{falta}</ul></div>' if falta else ""],
                  ressalva, "registro do SSH de cada servidor" + (" e log de acesso dos sites" if sites else "")
                  + ("; chaves, tarefas, portas e containers comparados com a auditoria anterior" if d["acesso"] else ""),
                  ("Quem tentou entrar nos servidores" if lidos or not sites else "Arquivos secretos nos sites", numero, legenda, ""))


def _seguranca(ctx):
    regras = {}
    for a in ctx["achados"]:
        if PARTE_DA_REGRA.get(a.get("regra")) == "seguranca":
            regras.setdefault(a["regra"], set()).add(a.get("severidade"))
    graves = sum(1 for s in regras.values() if s & {"critical", "high"})
    mediu, mudos = ctx["mediu_seguranca"], _mudos(ctx)
    return _parte("seguranca", "Alguém poderia entrar?", frases.seguranca(graves, len(regras) - graves, mediu, bool(mudos)),
                  frases.estado(_urgencias(ctx, "seguranca"), alerta=bool(regras), medida=mediu and not mudos),
                  [mudos, *ctx["problemas"]["seguranca"]] if mediu else [nao_medido("a configuração dos serviços não foi lida nesta rodada")],
                  "", "configuração dos serviços",
                  ("Configurações arriscadas", str(len(regras)) if mediu else "—",
                   f"{graves} de gravidade alta" if mediu else "não medido", ""))


# ---------------------------------------------------------------- ferramentas e registro
def _ferramenta(f):
    if f["sem_dados"]:
        return painel(f["nome"], plural(f["lidas"], "leitura", "leituras"),
                      f'<div class="bl-livre">{nao_medido(f["sem_dados"])}</div>', cheio=True)
    itens = ""
    for o in f["observacoes"]:
        direita = "".join(f"<h4>{titulo}</h4><p>{_e(o[campo])}</p>" for campo, titulo in
                          (("ajuste", "O que ajustar"), ("conferir", "Como conferir")) if o.get(campo))
        direita = f'<div class="rl-faz">{direita}</div>' if direita else ""
        itens += (f'<li class="rl-par{"" if direita else " rl-so"}" data-inteiro><div class="rl-prob"><h4>{_e(o["titulo"])}</h4>'
                  f'<p>{_e(o["porque"])}</p><p class="bl-mini">leitura {o["leitura"]}: {_e(o["caminho"])}</p></div>{direita}</li>')
    sobra = f'<p class="bl-mini">mais {f["sobra"]} no report.json</p>' if f["sobra"] else ""
    return painel(f["nome"], plural(f["lidas"], "leitura", "leituras"),
                  f'<div class="bl-livre" data-divide><p>{_e(f["resumo"])}</p><ul class="rl-pares">{itens}</ul>{sobra}</div>',
                  cheio=True)


def _ferramentas(ctx):
    todas = ctx["ferramentas"]
    ajustes = sum(1 for f in todas for o in f["observacoes"] if o.get("ajuste"))
    lidas = [f for f in todas if not f["sem_dados"]]
    return _parte("ferramentas", "O que as suas ferramentas mostram?", frases.ferramentas(ajustes, len(lidas)),
                  frases.estado(_urgencias(ctx, "ferramentas"), alerta=bool(ajustes), medida=bool(lidas)),
                  [_ferramenta(f) for f in todas], "", ", ".join(f["nome"] for f in todas),
                  ("O que você citou", str(ajustes), "ajustes sugeridos", ""))


def _registro(ctx):
    aceites = ctx["aceites"]
    vencidos = sum(1 for a in aceites if a.get("vencido"))
    h = ctx["html"]
    fora_do_menu = [f"<li>{NOMES[i]}: {_e(motivo)}</li>" for i, motivo in ctx["nao_se_aplica"].items()]
    return _parte("registro", "O que ficou combinado e o que faltou ver?", frases.registro(len(aceites), vencidos),
                  frases.estado(set(), alerta=bool(vencidos)),
                  [f'<div class="rl-cx" data-divide><h3 id="riscos-aceitos">Riscos aceitos</h3>{h["aceites"]}</div>',
                   f'<div class="rl-cx" data-divide><h3 id="o-que-falta-declarar">O que falta declarar</h3>{h["pendencias"]}</div>',
                   (f'<div class="rl-cx"><h3>Partes que não se aplicam</h3><ul class="bl-baixos">{"".join(fora_do_menu)}</ul></div>'
                    if fora_do_menu else ""),
                   h["divergencias"], h["alvos"], h["esperados"], h["papel"]], "", "alvos.toml e a rodada",
                  ("Decisões suas", str(len(aceites)), "riscos aceitos", ""))


# ---------------------------------------------------------------- Início
def _quadro(p):
    o_que_e, numero, legenda, desenho = p["resumo"]
    return (f'<a class="rl-tl rl-t-{p["id"]} rl-e-{p["estado"]}" href="#{p["id"]}" data-inteiro><span class="rl-th">{p["nome"]}{selo(p["estado"])}</span>'
            f'<span class="rl-de">{_e(o_que_e)}</span><b>{_e(numero)}</b><span>{_e(legenda)}</span>{desenho}</a>')


def _fazer_agora(ctx):
    agora = [a for a in ctx["acoes"] if a["urgencia"] == "agora"]
    linhas = "".join(f'<span class="rl-ln"><b>{n}</b><span>{_e(capa._legivel(a.get("titulo")))}'
                     f'<small>{_e(a.get("alvo"))}</small></span></span>' for n, a in enumerate(agora[:3], 1))
    resto = len(ctx["acoes"]) - len(agora[:3])
    return (f'<a class="rl-tl rl-t-fazer{"" if agora else " rl-calmo"}" href="#fazer" data-inteiro><span class="rl-th">Fazer agora</span>'
            f'<span class="rl-de">{"O que causa falha hoje" if agora else "Nada urgente nesta rodada"}</span>{linhas}'
            + (f'<span class="rl-ver">mais {resto} na lista</span>' if resto else "") + "</a>")


def _inicio(ctx, partes):
    nota = ctx["nota"]
    agora = sum(1 for a in ctx["acoes"] if a["urgencia"] == "agora")
    quadros = "".join(_quadro(p) for p in partes if p["resumo"])
    faltou = (capa._linha_do_que_faltou(ctx["faltou"], ctx["motivo_do_que_faltou"]) if ctx["faltou"] else "")
    avisos = f'<p class="bl-aviso">{_e(" ".join(ctx["corte"]["avisos"]))}</p>' if ctx["corte"]["avisos"] else ""
    porque = (capa._por_que(nota, capa._nomes_por_estado(ctx)) if nota
              else nao_medido("nenhum serviço foi medido nesta rodada"))
    mudou = capa._mudou(ctx["historico"] or {}, nota)
    p = _parte("inicio", "Como está a infraestrutura?", frases.inicio(nota, agora, bool(ctx["clusters_mudos"])),
               {"bom": "ok", "atencao": "atencao", "critico": "agir"}[nota["faixa"]] if nota
               else frases.estado({"agora"} if agora else (), medida=False),
               [capa._tendencias(ctx["tendencias"]), f'<div class="rl-grade" data-divide>{_fazer_agora(ctx)}{quadros}</div>',
                f'<div class="rl-cx rl-nota">{porque}{mudou}</div>', ctx["html"]["balanco"], avisos, ctx["html"]["fora"], faltou],
               "", "todas as fontes da rodada")
    p["apoio"] = ctx["resumo_html"] + capa._contexto(ctx)
    p["anel"] = capa._anel(nota) if nota else ""
    return p


def montar_partes(ctx):
    montadores = {"sistemas": _sistemas, "maquinas": _maquinas, "sites": _sites, "dados": _dados, "cair": _cair,
                  "invasao": _invasao, "seguranca": _seguranca, "ferramentas": _ferramentas}
    partes = [monta(ctx) for ident, monta in montadores.items() if ident not in ctx["nao_se_aplica"]]
    partes.append(_registro(ctx))
    return [_inicio(ctx, partes), _fazer(ctx), *partes]
