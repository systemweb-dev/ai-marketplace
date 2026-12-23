#!/usr/bin/env python3
"""Espera o usuário clicar em "Aplicar tudo" no preview e imprime os pedidos do lote (JSON).

Uso: esperar.py <url-do-preview> [--prazo 90]
Imprime a lista de pedidos ou [] (nada novo no prazo: rode de novo, a escuta dura enquanto o preview está no ar).
Saída 0 = respondeu · 2 = o preview não respondeu (suba o scripts/serve.py).
"""
import argparse
import sys
from urllib.error import HTTPError, URLError
from urllib.request import urlopen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--prazo", type=int, default=90)
    args = ap.parse_args()
    try:
        with urlopen(f"{args.url.rstrip('/')}/__esperar?prazo={args.prazo}", timeout=args.prazo + 15) as r:
            print(r.read().decode("utf-8"))
    except HTTPError as erro:
        print(f"esperar: o preview respondeu {erro.code} em {args.url}. Se for 404, o serve.py rodando é de uma versão "
              "antiga: pare-o e suba de novo.", file=sys.stderr)
        return 2
    except (URLError, OSError) as erro:
        print(f"esperar: o preview não respondeu em {args.url} ({erro}). Suba o scripts/serve.py.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
