"""Site que entregou arquivo secreto: as linhas do log de acesso viram contagem, tipo, endereço e horário.

O caminho e o nome do site são escritos por quem ataca. Daqui só saem o nome fixo do tipo de arquivo, o site com
forma de domínio, o endereço conferido pelo `ipaddress`, tamanho e horário.
"""
import ipaddress
import posixpath
import re
import tomllib
from pathlib import Path
from typing import NamedTuple
from urllib.parse import unquote

from lib.html_comum import plural
from lib.logins import carimbo, dia

DIAS = 7
MEIO_DIA = 43200
FAIXA = 0.05                 # a página comum muda alguns bytes por pedido
MAXIMO_DE_TAMANHOS = 10
MAXIMO_A_CONFERIR = 10
REGRAS_PRODUZIDAS = {"arquivo_exposto", "arquivo_a_conferir"}
SEM_SITE = "site não identificado"

_REFERENCIAS = Path(__file__).resolve().parents[2] / "references"
TIPOS = tomllib.loads((_REFERENCIAS / "arquivos-secretos.toml").read_text(encoding="utf-8"))["tipo"]
_FORMAS = tuple((tipo["nome"], re.compile(rf"/(?:{tipo['forma']})\Z")) for tipo in TIPOS)
_DOMINIO = re.compile(r"(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,61}[a-z0-9]")
_REDES = tuple(ipaddress.ip_network(linha) for linha in
               (_REFERENCIAS / "redes" / "cloudflare.txt").read_text(encoding="utf-8").splitlines() if linha and not linha.startswith("#"))


class Acesso(NamedTuple):
    quando: float
    site: str | None
    tipo: str | None
    caminho: str             # só para comparar: nunca sai deste módulo
    metodo: str
    status: int
    tamanho: int | None
    quem: str | None


def _site(cru):
    nome = re.sub(r":\d+$", "", cru.strip().lower()).removesuffix(".")
    return nome if _DOMINIO.fullmatch(nome) else None


def _caminho(cru):
    """O arquivo que o servidor abriria: `/.git/./config` e `/x/../.git/config` são o mesmo."""
    caminho = re.sub(r"/{2,}", "/", unquote(cru.split("?", 1)[0], errors="replace")).lower()
    return posixpath.normpath(caminho) + ("/" if caminho.endswith("/") else "")


def _tipo(caminho):
    return next((nome for nome, forma in _FORMAS if forma.search(caminho)), None)


def _ip(texto):
    try:
        return ipaddress.ip_address(texto.strip("[]").partition("%")[0])
    except ValueError:
        return None


def _quem(conexao, informado):
    """O endereço da conexão é o único que o visitante não escreve. O do cabeçalho só vale vindo do Cloudflare."""
    ip = _ip(re.sub(r":\d+$", "", conexao))
    if ip is None:
        return None
    if any(ip in rede for rede in _REDES if rede.version == ip.version):
        visitante = _ip(informado)
        return f"{visitante} (endereço informado pelo Cloudflare)" if visitante else None
    return f"{ip} (endereço da conexão)" if ip.is_global else None


def ler(linhas):
    """[(segundos, texto)] do `line_format` em [Acesso]. Linha sem os sete campos não é a da consulta."""
    acessos = []
    for quando, texto in linhas:
        campos = texto.split("\t", 6)           # o último é um cabeçalho, e quem pede pode pôr um TAB nele
        if len(campos) != 7 or not re.fullmatch(r"\d{3}", campos[3]):
            continue
        site, cru, metodo, status, tamanho, conexao, informado = campos
        caminho = _caminho(cru)
        acessos.append(Acesso(quando, _site(site), _tipo(caminho), caminho, metodo, int(status),
                              int(tamanho) if re.fullmatch(r"\d{1,15}", tamanho) else None, _quem(conexao, informado)))
    return acessos


def perto(a, b):
    return abs(a - b) <= FAIXA * max(a, b)


def _entregas(acessos):
    return [a for a in acessos if a.tipo and a.metodo == "GET" and a.status in (200, 206) and a.tamanho != 0]


def _de_outros_tipos(entrega, entregas):
    """Só dentro de um site conhecido: os sem nome podem ser sites diferentes. Dois outros tipos com quase o mesmo tamanho: o site devolve uma página para tudo. Pedaço (206) não conta,
    porque quem pede escolhe o tamanho."""
    return entrega.site is not None and len({o.tipo for o in entregas if o.site == entrega.site and o.tipo != entrega.tipo and o.status == 200
                and o.tamanho is not None and perto(entrega.tamanho, o.tamanho)}) >= 2


def _comum(entrega, entregas, paginas):
    return (entrega.status == 200 and entrega.tamanho is not None
            and (_de_outros_tipos(entrega, entregas) or any(perto(entrega.tamanho, p) for p in _pagina(entrega, paginas)[0])))


def _pagina(entrega, paginas):
    return paginas.get(entrega.site, ((), 0))


def em_duvida(acessos):
    """[(site, horário da última entrega)] que só a página inicial resolve, do site com mais entregas ao com menos.
    A entrega inteira vale mais que o pedaço (206): senão, pedir um pedaço depois mudaria o dia comparado."""
    entregas = _entregas(acessos)
    sites = {}
    for e in entregas:
        if e.site and not _comum(e, entregas, {}):
            sites.setdefault(e.site, []).append((e.status == 200, e.quando))
    return [(site, max(horas)[1]) for site, horas in sorted(sites.items(), key=lambda s: (-len(s[1]), s[0]))]


def _forte(entrega, acessos, entregas, paginas):
    """O site distingue o que existe do que não existe, e esta resposta não se parece com nenhuma outra dele."""
    tamanhos, dia_da_pagina = _pagina(entrega, paginas)
    # a página muda quando o site é atualizado: a de um dia não acusa a entrega de outro
    if entrega.status != 200 or entrega.tamanho is None or not tamanhos or abs(entrega.quando - dia_da_pagina) > MEIO_DIA:
        return False
    do_tipo = [a for a in acessos if (a.site, a.tipo) == (entrega.site, entrega.tipo) and a.caminho != entrega.caminho]
    return (any(a.status in (404, 410) for a in do_tipo)
            and not any(a in entregas and a.status == 200 and a.tamanho is not None and perto(a.tamanho, entrega.tamanho) for a in do_tipo))


def descrever(achado):
    vezes = f', {plural(achado["vezes"], "vez", "vezes")} no que foi lido' if achado["vezes"] else ""
    ultima = max(e["ultima"] for e in achado["entregas"])
    quando = f'em {dia(ultima)}' if ultima == achado["primeira"] else f'a primeira em {dia(achado["primeira"])}, a última em {dia(ultima)}'
    verbo = "parece ter entregado" if achado["regra"] == "arquivo_exposto" else "respondeu com sucesso a pedidos de"
    return f'O site {verbo} {achado["tipo"]} {achado["onde"]}{vezes}: {quando}.'


def guardar_tamanhos(achado, entregas):
    """Um tamanho por resposta diferente, com a última vez. Acima do teto, o aceite por tamanho deixa de valer."""
    ultimas = {}
    for e in entregas:
        ultimas[e["tamanho"]] = max(e["ultima"], ultimas.get(e["tamanho"], ""))
    recentes = sorted(({"tamanho": t, "ultima": u} for t, u in ultimas.items()), key=lambda e: e["ultima"], reverse=True)
    achado["entregas"] = recentes[:MAXIMO_DE_TAMANHOS]
    achado["variavel"] = achado.get("variavel", False) or len(recentes) > MAXIMO_DE_TAMANHOS


def achados(alvo, acessos, paginas):
    """Um por site e tipo de arquivo. `paginas` é {site: (tamanhos da página inicial, meio do dia lido)}."""
    entregas, casos = _entregas(acessos), {}
    for e in entregas:
        if not _comum(e, entregas, paginas):
            casos.setdefault((e.site or SEM_SITE, e.tipo), []).append(e)
    saida = []
    for (site, tipo), lista in sorted(casos.items()):
        lista.sort(key=lambda e: e.quando)
        forte = any(_forte(e, acessos, entregas, paginas) for e in lista)
        quem = list(dict.fromkeys(e.quem for e in lista if e.quem))
        achado = {"regra": "arquivo_exposto" if forte else "arquivo_a_conferir", "severidade": "critical" if forte else "low",
                  "alvo": alvo, "objeto": f"{site} · {tipo}", "site": site, "tipo": tipo, "vezes": len(lista),
                  # o caminho é do atacante e não sai; onde procurar, sim
                  "onde": "na raiz" if any(m.start() == 0 for e in lista for _, f in _FORMAS for m in [f.search(e.caminho)] if m)
                          else "numa subpasta",
                  "primeira": carimbo(lista[0].quando),
                  "quem": (quem[0] + (f" e mais {plural(len(quem) - 1, 'endereço', 'endereços')}" if quem[1:] else ""))
                          if quem else "não dá para saber quem"}
        # o tamanho do pedaço quem escolhe é quem pede: sem ele, "alarme falso" não o cobre
        guardar_tamanhos(achado, [{"tamanho": e.tamanho if e.status == 200 else None, "ultima": carimbo(e.quando)} for e in lista])
        achado["aconteceu"] = descrever(achado)
        saida.append(achado)
    return saida


def juntar(novo, antigo):
    """O mesmo caso visto em duas rodadas: vale a evidência forte, a primeira data e todos os tamanhos."""
    novo.update(regra="arquivo_exposto", severidade="critical")
    if antigo["primeira"] < novo["primeira"]:
        novo.update(primeira=antigo["primeira"], quem=antigo["quem"])
    novo["variavel"] = novo["variavel"] or antigo["variavel"]
    guardar_tamanhos(novo, [*novo["entregas"], *antigo["entregas"]])
    novo["aconteceu"] = descrever(novo)


def em_parte(lido):
    return lido["lido"] and bool(lido["desde"] or lido["falta"])
