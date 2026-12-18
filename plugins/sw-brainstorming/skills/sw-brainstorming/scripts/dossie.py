#!/usr/bin/env python3
"""Dossiê de trabalho: uma pasta por iniciativa, com spec, plano, briefing e referências.

Por que um script e não instruções: o índice e o estado precisam estar sempre certos.
Deixar isso a cargo do agente significa que, no dia em que ele esquecer, o índice mente —
e um índice que mente é pior que nenhum.

Uso:
  dossie.py novo   --titulo "Auditoria de cluster"   [--raiz docs/specs]
  dossie.py novo   --titulo "Sistema de pedidos" --mapa
  dossie.py novo   --titulo "Pedido simples" --mapa-de <slug-do-mapa> --fatia 1
  dossie.py listar [--json]
  dossie.py estado <slug> <rascunho|aprovado|em-execucao|concluido>
  dossie.py indice
  dossie.py anotar <slug> --texto "v0.3.0: ritmo da fala como escolha (direto, sem spec)"
"""
import argparse
import datetime
import json
import os
import re
import sys
import unicodedata

RAIZ_PADRAO = os.path.join("docs", "specs")
ESTADOS = ["rascunho", "aprovado", "em-execucao", "concluido"]
ROTULO = {"rascunho": "🟡 rascunho", "aprovado": "🟢 aprovado",
          "em-execucao": "🔵 em execução", "concluido": "⚪ concluído"}
INICIO = "<!-- DOSSIES:START -->"
FIM = "<!-- DOSSIES:END -->"


def slugify(txt: str) -> str:
    txt = unicodedata.normalize("NFD", txt).encode("ascii", "ignore").decode()
    txt = re.sub(r"[^a-zA-Z0-9]+", "-", txt).strip("-").lower()
    return txt or "sem-titulo"


def ler_frontmatter(caminho: str) -> dict:
    """Frontmatter YAML simples (chave: valor). Evita dependência de PyYAML."""
    dados = {}
    try:
        with open(caminho, encoding="utf-8") as f:
            if f.readline().strip() != "---":
                return dados
            for linha in f:
                if linha.strip() == "---":
                    break
                if ":" in linha:
                    k, v = linha.split(":", 1)
                    dados[k.strip()] = v.strip().strip('"').strip("'")
    except OSError:
        pass
    return dados


TASK = re.compile(r"^#{2,4}\s*Task\s+\d+\s*:", re.I)
FEITO = re.compile(r"^\s*[-*]\s*\[x\]", re.I)
PENDENTE = re.compile(r"^\s*[-*]\s*\[ \]")


def progresso_do_plano(caminho: str):
    """(tasks feitas, total). Uma task está feita quando TODOS os seus steps estão marcados —
    'tem plano' não diz nada sobre andamento, e um índice que não diz a verdade é o que este
    script existe para evitar. Plano sem task ainda devolve None: não invente 0/0."""
    try:
        with open(caminho, encoding="utf-8") as f:
            linhas = f.read().split("\n")
    except OSError:
        return None
    tasks, atual = [], None
    for linha in linhas:
        if TASK.match(linha):
            atual = {"feitos": 0, "pendentes": 0}
            tasks.append(atual)
        elif atual is not None:
            if FEITO.match(linha):
                atual["feitos"] += 1
            elif PENDENTE.match(linha):
                atual["pendentes"] += 1
    if not tasks:
        return None
    feitas = sum(1 for t in tasks if t["feitos"] and not t["pendentes"])
    return [feitas, len(tasks)]


def _linhas_da_tabela(linhas: list) -> list:
    """Índices das linhas da tabela logo abaixo de '## Fatias' (cabeçalho, separador, corpo)."""
    inicio = next((k for k, l in enumerate(linhas) if l.strip() == "## Fatias"), None)
    if inicio is None:
        return []
    achadas = []
    for k in range(inicio + 1, len(linhas)):
        linha = linhas[k].strip()
        if linha.startswith("|"):
            achadas.append(k)
        elif achadas or linha.startswith("#"):
            break
    return achadas


def _celulas(linha: str) -> list:
    # `\|` é barra dentro da célula, não divisa de coluna
    return [c.strip() for c in re.split(r"(?<!\\)\|", linha.strip().strip("|"))]


def marcar_fatia(txt: str, fatia: int, coluna: str, valor: str) -> str:
    """Escreve `valor` na `coluna` da linha `#`==fatia. Colunas pelo nome: o mapa é editado à mão
    e a ordem delas não pode quebrar o estado."""
    linhas = txt.split("\n")
    tabela = _linhas_da_tabela(linhas)
    if len(tabela) < 2:
        raise ValueError("o mapa não tem a tabela '## Fatias'")
    cabecalho = _celulas(linhas[tabela[0]])
    for falta in ("#", coluna):
        if falta not in cabecalho:
            raise ValueError(f"a tabela do mapa não tem a coluna '{falta}'")
    for k in tabela[2:]:
        celulas = _celulas(linhas[k])
        celulas += [""] * (len(cabecalho) - len(celulas))
        if celulas[cabecalho.index("#")] == str(fatia):
            celulas[cabecalho.index(coluna)] = valor
            linhas[k] = "|" + "|".join(f" {c} " if c else " " for c in celulas) + "|"
            return "\n".join(linhas)
    raise ValueError(f"a fatia {fatia} não está na tabela do mapa: acrescente a linha antes")


def progresso_do_mapa(caminho: str):
    """[fatias concluídas, fatias] — None se não houver tabela."""
    try:
        with open(caminho, encoding="utf-8") as f:
            linhas = f.read().split("\n")
    except OSError:
        return None
    tabela = _linhas_da_tabela(linhas)
    if len(tabela) < 3:
        return None
    cabecalho = _celulas(linhas[tabela[0]])
    if "Estado" not in cabecalho:
        return None
    estados = [(_celulas(linhas[k]) + [""] * len(cabecalho))[cabecalho.index("Estado")] for k in tabela[2:]]
    return [estados.count("concluido"), len(estados)]


def dossies(raiz: str) -> list:
    if not os.path.isdir(raiz):
        return []
    out = []
    for nome in sorted(os.listdir(raiz), reverse=True):
        pasta = os.path.join(raiz, nome)
        spec = os.path.join(pasta, "spec.md")
        if not os.path.isdir(pasta) or not os.path.isfile(spec):
            continue
        fm = ler_frontmatter(spec)
        out.append({
            "slug": nome,
            "pasta": pasta,
            "titulo": fm.get("titulo") or nome,
            "estado": fm.get("estado", "rascunho"),
            "criado": fm.get("criado", nome[:10]),
            "tipo": fm.get("tipo", ""),
            "mapa": fm.get("mapa", ""),
            "fatia": fm.get("fatia", ""),
            "progresso_mapa": progresso_do_mapa(spec) if fm.get("tipo") == "mapa" else None,
            "tem_plano": os.path.isfile(os.path.join(pasta, "plan.md")),
            "progresso": progresso_do_plano(os.path.join(pasta, "plan.md")),
            "tem_briefing": any(os.path.isfile(os.path.join(pasta, f"briefing{e}"))
                                for e in (".md", ".html", ".pdf")),
            # ignora ocultos: .gitkeep existe só pra pasta vazia sobreviver ao git,
            # contá-lo faria o índice anunciar uma referência que não existe
            "referencias": sorted(f for f in os.listdir(os.path.join(pasta, "referencias"))
                                  if not f.startswith("."))
                           if os.path.isdir(os.path.join(pasta, "referencias")) else [],
        })
    return out


ESQUELETO = """---
titulo: {titulo}
slug: {slug}
criado: {data}
estado: rascunho{extra}
---

# {titulo}

> Dossiê deste trabalho. `spec.md` é a fonte da verdade do design; `plan.md` é o passo a
> passo de execução; `referencias/` guarda o material de apoio (prints, PDFs, diagramas).

*(a skill sw-brainstorming preenche as seções a partir da conversa)*
"""


ESQUELETO_MAPA = """---
titulo: {titulo}
slug: {slug}
criado: {data}
estado: rascunho
tipo: mapa
---

# Mapa — {titulo}

**Objetivo geral:** *(a skill sw-brainstorming preenche as seções a partir da conversa)*

## Fatias

| # | Fatia | Entrega | Depende de | Estado | Dossiê | Impacto |
|---|---|---|---|---|---|---|

## Decisões que valem para todas as fatias

## Fora do mapa
"""


def rotulo_do_plano(d: dict) -> str:
    p = d.get("progresso")
    return f"plano {p[0]}/{p[1]}" if p else "plano"


def extras(d: dict) -> list:
    tem = []
    if d.get("progresso_mapa"):
        tem.append("mapa {}/{}".format(*d["progresso_mapa"]))
    if d["tem_plano"]:
        tem.append(rotulo_do_plano(d))
    if d["tem_briefing"]:
        tem.append("briefing")
    if d["referencias"]:
        tem.append(f"{len(d['referencias'])} ref")
    return tem


def cmd_novo(args):
    data = datetime.date.today().isoformat()
    slug = f"{data}-{slugify(args.titulo)}"
    pasta = os.path.join(args.raiz, slug)
    if os.path.isdir(pasta):
        sys.exit(f"ERRO: já existe {pasta} — use `dossie.py listar` e continue o existente.")
    if bool(args.mapa_de) != (args.fatia is not None):
        sys.exit("ERRO: --mapa-de e --fatia vão juntos")
    if args.mapa and args.mapa_de:
        sys.exit("ERRO: --mapa não vai com --mapa-de: um mapa não é fatia de outro")
    extra, mapa_novo = "", None
    if args.mapa_de:
        spec_mapa = caminho_do_spec(args.raiz, args.mapa_de)
        with open(spec_mapa, encoding="utf-8") as f:
            txt = f.read()
        ja = [d["slug"] for d in dossies(args.raiz)
              if d["mapa"] == args.mapa_de and d["fatia"] == str(args.fatia)]
        if ja:
            sys.exit(f"ERRO: a fatia {args.fatia} já tem dossiê: {ja[0]}")
        try:  # antes de criar a pasta: fatia fora da tabela não deixa dossiê órfão
            txt = marcar_fatia(txt, args.fatia, "Dossiê", f"[{slug}](../{slug}/spec.md)")
            mapa_novo = marcar_fatia(txt, args.fatia, "Estado", "rascunho")
        except ValueError as e:
            sys.exit(f"ERRO: {e}")
        extra = f"\nmapa: {args.mapa_de}\nfatia: {args.fatia}"
    os.makedirs(os.path.join(pasta, "referencias"), exist_ok=True)
    molde = ESQUELETO_MAPA if args.mapa else ESQUELETO
    with open(os.path.join(pasta, "spec.md"), "w", encoding="utf-8") as f:
        f.write(molde.format(titulo=args.titulo, slug=slug, data=data, extra=extra))
    if mapa_novo is not None:
        with open(spec_mapa, "w", encoding="utf-8") as f:
            f.write(mapa_novo)
    # .gitkeep pra pasta vazia sobreviver ao git
    open(os.path.join(pasta, "referencias", ".gitkeep"), "a").close()
    escrever_indice(args.raiz)
    print(pasta)


def cmd_listar(args):
    itens = dossies(args.raiz)
    if args.json:
        print(json.dumps(itens, ensure_ascii=False, indent=1))
        return
    if not itens:
        print("(nenhum dossiê ainda)")
        return
    fatias = {}
    for d in itens:
        if d["mapa"]:
            fatias.setdefault(d["mapa"], []).append(d)
    soltas = [d for d in itens if not d["mapa"] or d["mapa"] not in {m["slug"] for m in itens}]
    for d in soltas:
        print(f"  {ROTULO.get(d['estado'], d['estado']):16} {d['slug']:44} {' · '.join(extras(d))}".rstrip())
        for f in sorted(fatias.get(d["slug"], []), key=lambda x: (not x["fatia"].isdigit(), int(x["fatia"]) if x["fatia"].isdigit() else 0, x["fatia"])):
            print(f"    ↳ {f['fatia']}. {ROTULO.get(f['estado'], f['estado']):16} {f['slug']} "
                  f"{' · '.join(extras(f))}".rstrip())


def caminho_do_spec(raiz: str, slug: str) -> str:
    spec = os.path.join(raiz, slug, "spec.md")
    if not os.path.isfile(spec):
        # Esquecer o prefixo de data é o erro natural; o script sabe o slug certo, então diz.
        parecidos = [d["slug"] for d in dossies(raiz) if slug in d["slug"]]
        dica = f" — você quis dizer: {', '.join(parecidos)}?" if parecidos else ""
        sys.exit(f"ERRO: dossiê '{slug}' não encontrado em {raiz}{dica}")
    return spec


def cmd_anotar(args):
    """Registra no fim do spec, em "Revisões do spec", uma mudança feita sem passar pelo fluxo.

    Sem isso o dossiê fica parado na versão em que o spec foi escrito, e quem lê depois acha
    que o sistema ainda é aquele."""
    texto = " ".join(args.texto.split())
    if not texto:
        sys.exit("ERRO: --texto vazio")
    spec = caminho_do_spec(args.raiz, args.slug)
    with open(spec, encoding="utf-8") as f:
        txt = f.read().rstrip("\n")
    linha = f"- **{datetime.date.today().isoformat()}** — {texto}"
    if not re.search(r"^## Revisões do spec\s*$", txt, flags=re.M):
        txt += "\n\n## Revisões do spec\n"
    with open(spec, "w", encoding="utf-8") as f:
        f.write(f"{txt}\n{linha}\n")
    print(f"{args.slug}: anotado")


def cmd_estado(args):
    if args.novo_estado not in ESTADOS:
        sys.exit(f"ERRO: estado deve ser um de {ESTADOS}")
    spec = caminho_do_spec(args.raiz, args.slug)
    with open(spec, encoding="utf-8") as f:
        txt = f.read()
    novo, n = re.subn(r"^estado:.*$", f"estado: {args.novo_estado}", txt, count=1, flags=re.M)
    if not n:  # spec sem frontmatter (spec antigo): põe um
        novo = f"---\nslug: {args.slug}\nestado: {args.novo_estado}\n---\n\n" + txt
    with open(spec, "w", encoding="utf-8") as f:
        f.write(novo)
    fm = ler_frontmatter(spec)
    if fm.get("mapa") and not fm.get("fatia", "").isdigit():
        print("AVISO: o mapa não foi atualizado: a fatia não tem número no frontmatter", file=sys.stderr)
    elif fm.get("mapa"):  # fatia: a linha dela no mapa acompanha
        try:
            spec_mapa = caminho_do_spec(args.raiz, fm["mapa"])
            with open(spec_mapa, encoding="utf-8") as f:
                txt = marcar_fatia(f.read(), int(fm["fatia"]), "Estado", args.novo_estado)
            with open(spec_mapa, "w", encoding="utf-8") as f:
                f.write(txt)
        except (ValueError, SystemExit) as e:
            print(f"AVISO: o mapa não foi atualizado: {e}", file=sys.stderr)
    escrever_indice(args.raiz)
    print(f"{args.slug} → {args.novo_estado}")


def escrever_indice(raiz: str):
    itens = dossies(raiz)
    linhas = ["| Trabalho | Estado | Criado | Tem |", "|---|---|---|---|"]
    for d in itens:
        tem = extras(d)
        linhas.append(f"| [{d['titulo']}]({d['slug']}/spec.md) | {ROTULO.get(d['estado'], d['estado'])} "
                      f"| {d['criado']} | {', '.join(tem) or '—'} |")
    tabela = "\n".join(linhas) if itens else "_(nenhum dossiê ainda)_"
    caminho = os.path.join(raiz, "README.md")
    cabecalho = ("# Specs\n\nUm diretório por trabalho: `spec.md` (design), `plan.md` (execução), "
                 "`briefing.*` (versão para negócio) e `referencias/`.\nTabela gerada por "
                 "`scripts/dossie.py indice` — não edite à mão.\n\n")
    corpo = f"{cabecalho}{INICIO}\n{tabela}\n{FIM}\n"
    if os.path.isfile(caminho):
        with open(caminho, encoding="utf-8") as f:
            atual = f.read()
        if INICIO in atual and FIM in atual:
            corpo = re.sub(re.escape(INICIO) + r".*?" + re.escape(FIM),
                           f"{INICIO}\n{tabela}\n{FIM}", atual, flags=re.S)
    os.makedirs(raiz, exist_ok=True)
    with open(caminho, "w", encoding="utf-8") as f:
        f.write(corpo)


def cmd_indice(args):
    escrever_indice(args.raiz)
    print(os.path.join(args.raiz, "README.md"))


def main():
    # `--raiz` vale antes OU depois do subcomando: `novo --titulo X --raiz Y` é a ordem que
    # sai naturalmente de quem digita, e morria em "unrecognized arguments".
    # default=SUPPRESS: sem isso o subcomando reaplica o padrão POR CIMA do valor que veio
    # antes dele, e `--raiz Y novo` passaria a gravar em docs/specs.
    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument("--raiz", default=argparse.SUPPRESS,
                       help=f"raiz dos dossiês (padrão: {RAIZ_PADRAO})")
    ap = argparse.ArgumentParser(description=__doc__, parents=[comum],
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("novo", parents=[comum]); p.add_argument("--titulo", required=True)
    p.add_argument("--mapa", action="store_true", help="cria um dossiê-mapa (tarefa fatiada)")
    p.add_argument("--mapa-de", help="slug do mapa a que esta fatia pertence")
    p.add_argument("--fatia", type=int, help="número da fatia na tabela do mapa")
    p.set_defaults(fn=cmd_novo)
    p = sub.add_parser("listar", parents=[comum]); p.add_argument("--json", action="store_true"); p.set_defaults(fn=cmd_listar)
    p = sub.add_parser("estado", parents=[comum]); p.add_argument("slug"); p.add_argument("novo_estado"); p.set_defaults(fn=cmd_estado)
    p = sub.add_parser("indice", parents=[comum]); p.set_defaults(fn=cmd_indice)
    p = sub.add_parser("anotar", parents=[comum]); p.add_argument("slug"); p.add_argument("--texto", required=True); p.set_defaults(fn=cmd_anotar)
    args = ap.parse_args()
    if not hasattr(args, "raiz"):
        args.raiz = RAIZ_PADRAO
    args.fn(args)


if __name__ == "__main__":
    main()
