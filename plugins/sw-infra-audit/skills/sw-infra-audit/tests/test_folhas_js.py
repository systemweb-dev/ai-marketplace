# tests/test_folhas_js.py
"""O distribuidor sozinho, com o pior conteúdo: tabela de 120 linhas, comando enorme e coluna desigual."""
import html
import re
import subprocess
from pathlib import Path

import pytest

import build_report as br

CHROME = br.find_chromium()
JS = Path(__file__).resolve().parents[1] / "assets" / "report-template" / "folhas.js"
ESTILO = """<style>body{margin:0;width:297mm;font:15px/1.5 sans-serif}.pt{width:297mm;height:210mm;overflow:hidden;display:grid;
grid-template-rows:auto auto minmax(0,1fr) auto}.pt-c{grid-row:3;min-height:0;overflow:hidden}.par{display:grid;
grid-template-columns:1fr 1fr}p{margin:0 0 8px}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style>"""


@pytest.mark.skipif(not CHROME, reason="sem Chromium nesta máquina")
def test_conteudo_maior_que_a_folha_continua_na_seguinte_sem_perder_nada(tmp_path):
    linhas = "".join(f"<tr><td>linha{n}</td></tr>" for n in range(120))
    comando = " ".join(f"pedaco{n}" for n in range(900))
    longa = "".join(f"<p>esquerda{n}</p>" for n in range(40))
    pagina = (f'<!doctype html><meta charset="utf-8"><title>Auditoria incompleta</title>{ESTILO}<div id="origem">'
              f'<section class="pt" id="a"><header class="pt-f">A</header><dl class="pt-q"></dl><div class="pt-c">'
              f"<table><thead><tr><th>cabeca</th></tr></thead><tbody>{linhas}</tbody></table><pre>{comando}</pre>"
              f'<div class="par" data-divide data-colunas><div data-divide>{longa}</div><div data-divide><p>direita</p></div></div>'
              f'</div><footer><span class="pt-n"></span></footer></section></div><div id="folhas"></div>'
              f"<script>{JS.read_text(encoding='utf-8')}</script>")
    (tmp_path / "p.html").write_text(pagina, encoding="utf-8")

    dom = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--window-size=1123,794",
                          "--virtual-time-budget=20000", "--dump-dom", f"file://{tmp_path / 'p.html'}"],
                         capture_output=True, text=True, timeout=90).stdout

    folhas = html.unescape(dom[dom.index('id="folhas"'):dom.index("<script>")])
    total = folhas.count('class="pt folha')
    esperado = [f"linha{n}" for n in range(120)] + [f"pedaco{n}" for n in range(900)] + [f"esquerda{n}" for n in range(40)] + ["direita"]
    assert sorted(re.findall(r"\b(?:linha\d+|pedaco\d+|esquerda\d+|direita)\b", folhas)) == sorted(esperado)
    assert f"<title>Auditoria de infraestrutura, {total} folhas</title>" in dom and total > 3
    assert folhas.count("<th>cabeca</th>") > 1
