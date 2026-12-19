#!/usr/bin/env python3
"""Documento de exploração de ideias (sw-explore-ideas): new, list, status e handoff. Só stdlib.

Ideia de projeto mora em <repositório>/docs/ideas; ideia solta em ~/ideas, fora de qualquer repositório.
Erro sai com código 2, como o erro de uso do argparse.
"""
import argparse
import datetime
import re
import sys
import unicodedata
from pathlib import Path

IDEIA = re.compile(r"^## Ideia: (.+)$", re.M)
SECAO = re.compile(r"^## ", re.M)
ESTADO = re.compile(r"^- \*\*Estado:\*\*[ \t]*(\S+).*$", re.M)

MODELO = """---
titulo: {titulo}
criado: {data}
---

# {titulo}

> Exploração de ideias (sw-explore-ideas). Uma seção `## Ideia:` por ideia; o estado muda com `ideas.py status`.

## Ideia: {titulo}
- **Estado:** explorando
- **Por que pode dar certo:**
- **Por que pode não dar:**
- **O que a pesquisa achou:**
- **Em aberto:**
"""


def slugify(txt):
    txt = unicodedata.normalize("NFD", txt).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", txt.lower()).strip("-")


def erro(msg):
    print(f"ERRO: {msg}", file=sys.stderr)
    sys.exit(2)


def _repositorio():
    for pasta in (Path.cwd(), *Path.cwd().parents):
        if (pasta / ".git").exists():
            return pasta
    return None


def _raizes(args):
    if args.raiz:
        return [Path(args.raiz)]
    repo = _repositorio()
    return [r for r in (repo / "docs" / "ideas" if repo else None, Path.home() / "ideas") if r]


def cmd_new(args):
    if args.raiz:
        raiz = Path(args.raiz)
    elif args.onde == "pessoal":
        raiz = Path.home() / "ideas"
    else:
        repo = _repositorio() or erro("--onde projeto pede um repositório (.git); para ideia solta use --onde pessoal")
        raiz = repo / "docs" / "ideas"
    slug = slugify(args.title) or erro("o título precisa de ao menos uma letra ou número")
    hoje = datetime.date.today().isoformat()
    arquivo = raiz / f"{hoje}-{slug}.md"
    if arquivo.exists():
        erro(f"{arquivo} já existe: continue nele")
    raiz.mkdir(parents=True, exist_ok=True)
    arquivo.write_text(MODELO.format(titulo=args.title, data=hoje), encoding="utf-8")
    print(arquivo)


def _ideias(texto):
    """[(nome, estado)] na ordem do documento."""
    secoes = list(IDEIA.finditer(texto))
    saida = []
    for i, m in enumerate(secoes):
        fim = secoes[i + 1].start() if i + 1 < len(secoes) else len(texto)
        estado = ESTADO.search(texto, m.end(), fim)
        saida.append((m.group(1).strip(), estado.group(1) if estado else "?"))
    return saida


def cmd_list(args):
    documentos = [d for r in _raizes(args) if r.is_dir() for d in sorted(r.glob("*.md"))]
    if not documentos:
        print("nenhuma exploração ainda")
        return
    for doc in documentos:
        print(doc)
        for nome, estado in _ideias(doc.read_text(encoding="utf-8")):
            print(f"  - {nome}: {estado}")


ESTADOS = ("explorando", "pronta", "guardada", "descartada", "passou")


def _documento(args):
    if args.doc.endswith(".md") and Path(args.doc).is_file():
        return Path(args.doc)
    achados = [d for r in _raizes(args) if r.is_dir() for d in r.glob("*.md")
               if d.stem == args.doc or d.stem[11:] == args.doc]
    if len(achados) > 1:
        erro(f"{args.doc} existe em mais de um lugar ({', '.join(map(str, achados))}): escolha com --raiz")
    if not achados:
        existentes = [d.stem for r in _raizes(args) if r.is_dir() for d in sorted(r.glob("*.md"))]
        erro(f"documento {args.doc} não encontrado; existem: {', '.join(existentes) or 'nenhum'}")
    return achados[0]


def _secao(texto, slug):
    """(início, fim) da seção da ideia com esse slug (ou nome); a seção acaba no próximo título ##."""
    slug = slugify(slug)
    secoes = list(IDEIA.finditer(texto))
    for m in secoes:
        if slugify(m.group(1)) == slug:
            proxima = SECAO.search(texto, m.end())
            return m.start(), proxima.start() if proxima else len(texto)
    erro(f"ideia {slug} não encontrada; existem: {', '.join(slugify(m.group(1)) for m in secoes)}")


def _marcar(doc, texto, inicio, fim, estado):
    if not ESTADO.search(texto[inicio:fim]):
        erro("a seção da ideia não tem a linha `- **Estado:** …`; acrescente e rode de novo")
    secao = ESTADO.sub(f"- **Estado:** {estado}", texto[inicio:fim], count=1)
    doc.write_text(texto[:inicio] + secao + texto[fim:], encoding="utf-8")
    return secao


def cmd_status(args):
    if args.estado not in ESTADOS:
        erro(f"estado {args.estado} inválido; use: {', '.join(ESTADOS)}")
    doc = _documento(args)
    texto = doc.read_text(encoding="utf-8")
    _marcar(doc, texto, *_secao(texto, args.ideia), args.estado)
    print(f"{args.ideia} → {args.estado}")


def cmd_handoff(args):
    doc = _documento(args)
    texto = doc.read_text(encoding="utf-8")
    secao = _marcar(doc, texto, *_secao(texto, args.ideia), "passou")
    print(f"# Passagem para a sw-brainstorming\n\nDocumento: {doc}\n\n{secao.strip()}")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    novo = sub.add_parser("new")
    novo.add_argument("--title", required=True)
    novo.add_argument("--onde", choices=("projeto", "pessoal"), required=True)
    novo.add_argument("--raiz")
    lista = sub.add_parser("list")
    lista.add_argument("--raiz")
    for nome in ("status", "handoff"):
        s = sub.add_parser(nome)
        s.add_argument("doc")
        s.add_argument("ideia")
        if nome == "status":
            s.add_argument("estado")
        s.add_argument("--raiz")
    args = p.parse_args()
    {"new": cmd_new, "list": cmd_list, "status": cmd_status, "handoff": cmd_handoff}[args.cmd](args)


if __name__ == "__main__":
    main()
