"""Vários escopos numa rodada: achar os pacotes com teste e juntar os fatos de cada um num só."""
import os
from pathlib import Path

from lib import inventario
from lib.stacks import base as stacks_base

MANIFESTOS = ("package.json", "composer.json", "pyproject.toml", "setup.py", "setup.cfg", "go.mod",
              "Cargo.toml", "pom.xml", "build.gradle", "build.gradle.kts", "Gemfile")
PROFUNDIDADE = 3
_ORDEM_DAS_FAIXAS = [nome for _, nome in stacks_base.FAIXAS]


def pacotes(raiz) -> list:
    """Pastas até 3 níveis abaixo da raiz com manifesto e algum arquivo de teste; pacote dentro de pacote não repete."""
    raiz = Path(raiz)
    saida = []
    for pasta, subpastas, arquivos in os.walk(raiz):
        atual = Path(pasta)
        nivel = len(atual.relative_to(raiz).parts)
        subpastas[:] = [] if nivel >= PROFUNDIDADE else sorted(
            s for s in subpastas if s not in inventario.IGNORAR and not s.startswith("."))
        if nivel == 0:
            continue
        manifesto = (next((m for m in MANIFESTOS if m in arquivos), None)
                     or next((a for a in sorted(arquivos) if a.endswith(".csproj")), None))
        if manifesto is None:
            continue
        subpastas[:] = []                 # o que está dentro do pacote já conta nele
        dados = inventario.varrer(atual)
        if dados["arquivos"]:
            saida.append({"raiz": atual.relative_to(raiz).as_posix(), "manifesto": manifesto,
                          "arquivos": dados["arquivos"], "testes": dados["testes"]})
    return saida


def _no_repo(raiz: str, caminho: str) -> str:
    if raiz in (".", ""):
        return caminho
    return raiz if caminho in (".", "") else f"{raiz}/{caminho}"


def _somar_execucao(execucoes: list) -> dict:
    """Passou/falhou/pulado somam; verde só se todas as que rodaram forem verdes; a faixa é a mais lenta."""
    rodaram = [e for e in execucoes if e.get("rodou")]
    verdes = [e.get("verde") for e in rodaram]
    faixas = [e["duracao_faixa"] for e in rodaram if e.get("duracao_faixa")]
    return {"rodou": bool(rodaram),
            "comando": " ; ".join(e["comando"] for e in rodaram if e.get("comando")) or None,
            "verde": None if not rodaram or None in verdes else all(verdes),
            "timeout": any(e.get("timeout") for e in execucoes),
            "passou": sum(e.get("passou", 0) for e in execucoes),
            "falhou": sum(e.get("falhou", 0) for e in execucoes),
            "pulado": sum(e.get("pulado", 0) for e in execucoes),
            "duracao_faixa": max(faixas, key=_ORDEM_DAS_FAIXAS.index, default=None), "lentos": []}


def juntar(partes: list, raizes: list) -> dict:
    """Um fatos só a partir dos fatos de cada escopo; os caminhos passam a ser relativos ao repositório."""
    inv_junto = {"arquivos": 0, "testes": 0, "por_suite": {}, "lista": [], "organizacao": []}
    sinais, suspeitos, stacks, banco, por_arquivo, resumo, apoio_junto = [], set(), [], [], [], [], []
    execucao = _somar_execucao([fatos["execucao"] for fatos in partes])
    for raiz, fatos in zip(raizes, partes):
        inv = fatos["inventario"]
        inv_junto["arquivos"] += inv["arquivos"]
        inv_junto["testes"] += inv["testes"]
        for suite, quantos in inv["por_suite"].items():
            inv_junto["por_suite"][suite] = inv_junto["por_suite"].get(suite, 0) + quantos
        inv_junto["lista"] += [dict(a, caminho=_no_repo(raiz, a["caminho"])) for a in inv["lista"]]
        inv_junto["organizacao"] += [dict(o, caminho=_no_repo(raiz, o["caminho"]),
                                          destino=_no_repo(raiz, o["destino"]))
                                     for o in inv.get("organizacao", [])]
        sinais += [dict(s, caminho=_no_repo(raiz, s["caminho"])) for s in fatos["sinais"]]
        suspeitos.update(_no_repo(raiz, c) for c in fatos["suspeitos"])
        stacks += [dict(s, escopo=raiz) for s in fatos["stacks"]]
        banco += [f"{raiz}: {marca}" for marca in fatos["ambiente"]["banco"]]
        por_arquivo += [dict(c, caminho=_no_repo(raiz, c["caminho"]))
                        for c in fatos["cobertura"].get("por_arquivo") or []]
        apoio_junto += [dict(a, escopo=raiz, exemplo=_no_repo(raiz, a["exemplo"])) for a in fatos.get("apoio", [])]
        execucao["lentos"] += [dict(lento, escopo=raiz) for lento in fatos["execucao"].get("lentos", [])]
        resumo.append({"raiz": raiz, "arquivos": inv["arquivos"], "testes": inv["testes"],
                       "por_suite": inv["por_suite"], "runners": [s["runner"] for s in fatos["stacks"]],
                       "execucao": fatos["execucao"]})
    ferramentas = sorted({f["cobertura"]["ferramenta"] for f in partes if f["cobertura"].get("ferramenta")})
    return {"versao": partes[0]["versao"], "repo": partes[0]["repo"],
            "escopo": {"tipo": "varios", "raiz": ".", "raizes": list(raizes)},
            "stacks": stacks, "ambiente": {"banco": banco}, "inventario": inv_junto, "execucao": execucao,
            "cobertura": {"disponivel": bool(por_arquivo), "ferramenta": ", ".join(ferramentas) or None,
                          "por_arquivo": por_arquivo},
            "sinais": sinais, "suspeitos": sorted(suspeitos), "escopos": resumo,
            "apoio": apoio_junto}
