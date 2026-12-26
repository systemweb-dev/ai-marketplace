#!/usr/bin/env python3
"""Confere o trecho que o usuário colou do painel de um destino. Só leitura; sai 0 se serve, 2 se não."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inventario import IDS  # noqa: E402

SEGREDO = re.compile(r"token|secret|api_?key|password|senha|bearer\s", re.I)
TIPOS = {
    "tiktok": (IDS["tiktok"], "o trecho do TikTok traz ttq.load('<id do pixel>')"),
    "linkedin": (IDS["linkedin"], 'o trecho do LinkedIn traz _linkedin_partner_id = "<id>"'),
    "linkedin_conversao": (r"\blintrk\(\s*['\"]track['\"]\s*,\s*\{\s*conversion_id\s*:\s*(\d+)\s*\}\s*\)",
                           "o código da conversão é window.lintrk('track', { conversion_id: <número> })"),
}


def conferir(tipo, trecho):
    if SEGREDO.search(trecho):
        return {"ok": False, "id": None, "motivo": "o trecho traz palavra de segredo (token, chave ou senha): a skill "
                                                   "só usa identificador público"}
    padrao, esperado = TIPOS[tipo]
    achado = re.search(padrao, trecho)
    if not achado:
        return {"ok": False, "id": None, "motivo": "formato não reconhecido: " + esperado}
    return {"ok": True, "id": achado.group(1), "motivo": None}


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in TIPOS or not os.path.isfile(sys.argv[2]):
        print("uso: conferir_trecho.py <%s> <arquivo com o trecho>" % "|".join(TIPOS), file=sys.stderr)
        return 2
    with open(sys.argv[2], encoding="utf-8", errors="replace") as arquivo:
        resultado = conferir(sys.argv[1], arquivo.read())
    print(json.dumps(resultado, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if resultado["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
