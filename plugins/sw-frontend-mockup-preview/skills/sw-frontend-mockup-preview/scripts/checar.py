#!/usr/bin/env python3
"""Passe de polimento: prova que toda ação do mockup leva a algum lugar e que nada passa da tela.

Abre o index.html no Chrome headless (sem janela) em 390, 1280 e 1920 px com ?checar=1. O harness clica em
tudo dentro de cada variação, mede a largura e grava o resultado em body[data-checagem]; este script lê o
--dump-dom e imprime uma linha por problema.

Saída 0 = sem falha (avisos não reprovam) · 2 = clique morto ou estouro · 1 = não conseguiu rodar.
"""
import html
import json
import re
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

LARGURAS = (390, 1280, 1920)
CHROME = next((c for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)), None)


def medir(url, largura):
    """Roda o harness em ?checar=1 numa janela de `largura` px e devolve o JSON que ele gravou.

    O Chrome headless não abre janela com menos de 500 px: em 390 o harness usa a própria moldura mobile
    (?vw=mobile) e mede contra ela."""
    junta = "&" if "?" in url else "?"
    r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--hide-scrollbars",
                        f"--window-size={largura},900", "--virtual-time-budget=180000", "--dump-dom",
                        f"{url}{junta}checar=1" + ("&vw=mobile" if largura == LARGURAS[0] else "")],
                       capture_output=True, text=True, timeout=120)
    m = re.search(r'data-checagem="([^"]*)"', r.stdout)
    if not m:
        raise RuntimeError(f"o harness não gravou a checagem em {largura}px "
                           "(o index.html é de um harness antigo, ou o arquivo não existe)")
    return json.loads(html.unescape(m.group(1)))


def url_de(alvo):
    """O index.html ou a pasta do mockup. A URL do serve.py não serve: o live-reload (SSE aberto) trava o
    tempo virtual do Chrome headless e o dump nunca sai."""
    if re.match(r"https?://", alvo):
        raise RuntimeError("passe o caminho do index.html, não a URL do serve.py (o live-reload trava a checagem)")
    caminho = Path(alvo).resolve()
    return (caminho / "index.html" if caminho.is_dir() else caminho).as_uri()


def relatorio(medidas):
    """[(largura, json)] -> (falhas, avisos): uma linha por problema, sem repetir o mesmo em outra largura."""
    falhas, avisos, nao_alcancado = {}, {}, {}
    for largura, r in medidas:
        for v in r["variacoes"]:
            nome = f"v{v['n']} · {v['titulo']}"
            for m in v["mortos"]:
                falhas.setdefault(("morto", nome, m["seletor"]),
                                  f'{nome}: clique morto — "{m["texto"]}" ({m["seletor"]})')
            for e in v["estouros"]:
                falhas.setdefault(("estouro", nome, e["seletor"]),
                                  f"{nome} · {largura}px: passa da tela em {e['seletor']} ({e['ate']}px > {e['largura']}px)")
            for n in v["naoAlcancados"]:
                nao_alcancado.setdefault((nome, n["seletor"]), [0, n["texto"]])[0] += 1
            if largura == LARGURAS[-1] and v["cobertura"] < 0.8:
                avisos[(nome, "largura")] = (f"aviso · {nome} · {largura}px: conteúdo usa "
                                             f"{round(v['cobertura'] * 100)}% da largura (mínimo 80%)")
    # não alcançado em uma largura e testado em outra (menu que só existe no mobile) não é aviso
    for (nome, seletor), (vezes, texto) in nao_alcancado.items():
        if vezes == len(medidas):
            avisos[(nome, seletor)] = f'aviso · {nome}: não alcançado — "{texto}" ({seletor})'
    return list(falhas.values()), list(avisos.values())


def main(argv):
    if len(argv) != 2:
        print("uso: checar.py <index.html | pasta do mockup>", file=sys.stderr)
        return 1
    if not CHROME:
        print("checar: sem Chrome ou Chromium na máquina; o passe de polimento ficou sem prova automática",
              file=sys.stderr)
        return 1
    try:
        url = url_de(argv[1])
        with ThreadPoolExecutor() as pool:
            medidas = list(zip(LARGURAS, pool.map(lambda w: medir(url, w), LARGURAS)))
    except (RuntimeError, subprocess.TimeoutExpired, json.JSONDecodeError) as e:
        print(f"checar: {e}", file=sys.stderr)
        return 1
    falhas, avisos = relatorio(medidas)
    cliques = max(sum(v.get("cliques", 0) for v in r["variacoes"]) for _, r in medidas)
    linhas = falhas + avisos
    if not falhas:   # aviso não reprova: o resumo sai sempre que passou
        linhas.append(f"checar: toda ação leva a algum lugar e nada passa da tela ({cliques} cliques testados)")
    print("\n".join(linhas))
    return 2 if falhas else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
