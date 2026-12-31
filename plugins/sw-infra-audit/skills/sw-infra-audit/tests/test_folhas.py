# tests/test_folhas.py
"""O PDF em folhas, medido no Chromium: nada some, nada passa da folha, nenhuma folha quase vazia."""
import html
import os
import re
import subprocess
from collections import Counter

import pytest

import build_report as br
from lib import report as report_mod
from tests.fixtures.relatorio_docker import relatorio_docker
from tests.fixtures.relatorio_grande import relatorio_grande
from tests.fixtures.relatorio_host import relatorio_com_hosts

CHROME = br.find_chromium()
pytestmark = pytest.mark.skipif(not CHROME, reason="sem Chromium nesta máquina")

MEDIDOR = """<script>addEventListener("load",()=>{const t=setInterval(()=>{
if(!/folhas$|incompleta:/.test(document.title))return;clearInterval(t);
const linhas=[...document.querySelectorAll("#folhas .pt")].map(f=>{const c=f.querySelector(".pt-c"),b=c.getBoundingClientRect();
let fundo=b.top;const w=document.createTreeWalker(c,NodeFilter.SHOW_TEXT);let n;
while(n=w.nextNode()){if(!n.data.trim())continue;const r=document.createRange();r.selectNodeContents(n);const q=r.getBoundingClientRect();
if(q.height)fundo=Math.max(fundo,q.bottom)}
const lado=[...c.querySelectorAll("*")].filter(x=>x.getBoundingClientRect().right>b.right+1).length;
return [f.querySelector("nav [aria-current]").hash,((fundo-b.top)/c.clientHeight).toFixed(3),lado].join(" ")});
const p=document.createElement("pre");p.id="medida";p.textContent=linhas.join("\\n");document.body.append(p)},50)})</script></body>"""


def medir(report, pasta):
    """(DOM final, [(parte, altura ocupada, elementos que passam do lado)])."""
    arquivo = pasta / "folhas.html"
    texto = br._pagina(*br._montar(report, TRILHA), folhas=True)
    arquivo.write_text(texto.replace("</body>", MEDIDOR), encoding="utf-8")
    dom = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--window-size=1123,794",
                          "--virtual-time-budget=30000", "--dump-dom", f"file://{arquivo}"],
                         capture_output=True, text=True, timeout=90).stdout
    medida = re.search(r'<pre id="medida">(.*?)</pre>', dom, re.S)[1]
    return dom, [(p, float(o), int(lado)) for p, o, lado in (linha.split() for linha in medida.splitlines())]


def palavras(texto):
    sem_codigo = re.sub(r"<(script|style)\b.*?</\1>", " ", texto, flags=re.S)
    return Counter(html.unescape(re.sub(r"<[^>]+>", " ", sem_codigo)).split())


SITE = {**report_mod.novo_alvo("site", "http", "https://site.exemplo.test"), "saude": "🟢", "fatos": {"codigo": 200}}
FERRAMENTA = report_mod.novo_alvo("grafana", "ferramenta", "https://grafana.exemplo.test")
TRILHA = {"grafana": {"motivo": None, "leituras": [{"n": 1, "caminho": "/api/alerts", "motivo": None}]}}
OBSERVACOES = [{"titulo": f"alerta {n}", "porque": "o disco enche em poucos dias " * 9, "leitura": 1,
                "ajuste": "criar um aviso em 80% " * 9, "conferir": "o alerta aparece na lista"} for n in range(8)]
VAZIO = report_mod.novo("2026-12-30T10:00:00Z")
RODADAS = {
    "cluster": relatorio_grande,
    "cluster e servidores": lambda: relatorio_com_hosts(relatorio_grande()),
    "pequena": relatorio_docker,
    "só servidores": relatorio_com_hosts,
    "só site": lambda: {**VAZIO, "alvos": [SITE]},
    "sem dados": lambda: {**VAZIO, "alvos": []},
    "com ferramenta": lambda: {**VAZIO, "alvos": [SITE, FERRAMENTA], "ferramentas": [
        {"alvo": "grafana", "resumo": "8 alertas ativos", "observacoes": OBSERVACOES}]},
}


@pytest.fixture(scope="module", params=RODADAS)
def rodada(request, tmp_path_factory):
    r = RODADAS[request.param]()
    dom, medidas = medir(r, tmp_path_factory.mktemp("folhas"))
    return r, dom, medidas


def test_toda_folha_tem_o_menu_com_links(rodada):
    _, dom, medidas = rodada
    menus = [re.findall(r'<a href="(#\w+)"', re.search(r"<nav.*?</nav>", f, re.S)[0]) for f in re.findall(
        r'<section class="pt folha.*?</nav>', dom, re.S)]

    assert len(menus) == len(medidas) and all(m == list(dict.fromkeys(p for p, _, _ in medidas)) for m in menus)


def test_primeira_folha_traz_as_medidas_e_todos_os_quadros(tmp_path):
    """Com o resumo no tamanho máximo, as cinco medidas e o nome de vários alvos, que é a rodada real."""
    r = relatorio_com_hosts(relatorio_grande())
    r["resumo"] = ("palavra " * 34).strip() + "."
    r["alvos"][0]["tendencias"] = {m: [40.0, 60.0, 50.0] for m in ("erros", "resposta", "cpu", "memoria", "disco")}
    dom, _ = medir(r, tmp_path)

    primeira = dom[dom.index('id="folhas"'):].split('<section class="pt folha', 2)[1]
    assert primeira.count('class="bl-met ') == 5 and 'href="#registro" data-inteiro' in primeira


def test_nenhuma_palavra_da_pagina_some_nas_folhas(rodada):
    r, dom, _ = rodada
    pagina = br.render_html_v3(r, TRILHA)
    conteudo = palavras(pagina[pagina.index("<main>"):pagina.index("</main>")])

    assert conteudo - palavras(dom[dom.index('id="folhas"'):]) == Counter()


def test_nada_passa_da_folha(rodada):
    assert [m for m in rodada[2] if m[1] > 1 or m[2]] == []


def test_nenhuma_folha_quase_vazia(rodada):
    por_parte = Counter(parte for parte, _, _ in rodada[2])

    assert [m for m in rodada[2] if por_parte[m[0]] > 1 and m[1] < 0.24] == []


def test_pdf_tem_as_folhas_que_o_titulo_promete_e_apaga_a_pagina_de_apoio(tmp_path):
    saida = br.build(relatorio_grande(), str(tmp_path))

    prometidas, paginas = br._folhas_do_pdf(saida["pdf"])
    assert prometidas == paginas <= 26
    assert sorted(os.listdir(tmp_path)) == ["relatorio.html", "relatorio.pdf"]


def test_comando_comprido_sem_espaco_nao_trava_as_folhas(tmp_path):
    r = relatorio_docker()
    comando = "x" * 9000
    r["recomendacoes"] = [{"titulo": "Reenviar", "porque": "a fila parou", "impacto": "alto", "comando": comando}]

    dom, medidas = medir(r, tmp_path)

    assert [m for m in medidas if m[1] > 1 or m[2]] == []
    assert dom[dom.index('id="folhas"'):].count("x" * 40) and sum(
        len(p) for p in re.findall(r"x{20,}", dom[dom.index('id="folhas"'):])) == 9000


def test_pdf_antigo_na_pasta_nao_passa_por_novo(tmp_path):
    antigo = tmp_path / "relatorio.pdf"
    br.build(relatorio_docker(), str(tmp_path))
    antes = antigo.read_bytes()

    assert br._gerar_pdf("/bin/true", "<p>x</p>", str(antigo)) is not None
    assert antigo.read_bytes() == antes and sorted(os.listdir(tmp_path)) == ["relatorio.html", "relatorio.pdf"]


def test_montagem_que_nao_termina_nao_entrega_pdf(tmp_path):
    pagina = br._pagina(*br._montar(relatorio_grande(), {}), folhas=True).replace("async () =>", "async () => { throw Error('x') }, () =>", 1)

    motivo = br._gerar_pdf(CHROME, pagina, str(tmp_path / "relatorio.pdf"))

    assert "não terminou" in motivo and os.listdir(tmp_path) == []


def com_logins(*ferramentas):
    r = relatorio_com_hosts(relatorio_grande())
    return {**r, "opcoes": {"dias_de_logins": 7}, "alvos": r["alvos"] + list(ferramentas)}


def test_o_inicio_com_todos_os_quadros_cabe_numa_folha(tmp_path):
    dom, _ = medir(com_logins(), tmp_path)

    primeira = dom.split('id="folhas"')[1].split('class="pt-n"')[0]
    assert all(f"rl-t-{parte}" in primeira for parte in ("fazer", "sistemas", "invasao", "seguranca", "registro"))


def test_o_inicio_so_com_sites_lidos_cabe_numa_folha(tmp_path):
    """Rodada só de cluster, com as medidas: a mais alta. O quadro da Invasão fala dos sites, e não pode passar de duas linhas."""
    r = relatorio_grande()
    r["opcoes"] = {"dias_de_logins": 7, "dias_de_acessos": 7}
    r["alvos"][0]["tendencias"] = {m: [40.0, 60.0, 50.0] for m in ("erros", "resposta", "cpu", "memoria", "disco")}
    r["alvos"][0]["fatos"]["acessos"] = {"lido": True, "pedidos": 481, "piso": False, "desde": "2026-12-31T05:58:18Z", "falta": []}

    dom, _ = medir(r, tmp_path)

    primeira = dom.split('id="folhas"')[1].split('class="pt-n"')[0]
    assert "rl-t-invasao" in primeira and "rl-t-registro" in primeira


def test_o_topo_do_inicio_sem_nota_nao_espreme_o_texto_ao_lado(tmp_path):
    achado = {"regra": "entrada_suspeita", "severidade": "critical", "alvo": "banco-01", "objeto": "x", "quem": "x", "aconteceu": "x"}
    alvo = {**report_mod.novo_alvo("banco-01", "host", "ssh: x"), "fatos": {"usuario": "root"}, "achados": [achado]}
    medida = MEDIDOR.replace('p.textContent=linhas.join("\\n")',
                             'const l=s=>document.querySelector("#folhas .rl-inicio "+s).getBoundingClientRect().width;'
                             'p.textContent=[l(""),l(".pt-a")].join(" ")')
    assert medida != MEDIDOR
    arquivo = tmp_path / "folhas.html"
    arquivo.write_text(br._pagina(*br._montar({**VAZIO, "alvos": [alvo]}, {}), folhas=True).replace("</body>", medida), encoding="utf-8")

    dom = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--window-size=1123,794",
                          "--virtual-time-budget=30000", "--dump-dom", f"file://{arquivo}"],
                         capture_output=True, text=True, timeout=90).stdout

    topo, texto = map(float, re.search(r'<pre id="medida">([\d. ]+)</pre>', dom)[1].split())
    assert texto > topo / 3


def test_rodada_so_de_servidores_nao_deixa_quadro_sozinho_na_linha(tmp_path):
    alvos = [{**report_mod.novo_alvo("banco-01", "host", "ssh: x"), "fatos": {"usuario": "root"}}]
    texto = br._pagina(*br._montar({**VAZIO, "opcoes": {"dias_de_logins": 7}, "alvos": alvos}, {}), folhas=False)
    medida = """<script>onload=()=>{document.title=["maquinas","invasao","registro"].map(
        x=>document.querySelector(".rl-tl.rl-t-"+x).offsetTop).join(" ")}</script></body>"""
    (tmp_path / "r.html").write_text(texto.replace("</body>", medida), encoding="utf-8")

    dom = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--window-size=1440,900", "--dump-dom",
                          f"file://{tmp_path / 'r.html'}"], capture_output=True, text=True, timeout=60).stdout

    assert len(set(re.search(r"<title>([\d ]+)</title>", dom)[1].split())) == 1


@pytest.mark.parametrize("ferramentas", [(), (FERRAMENTA,)], ids=["sem-ferramenta", "com-ferramenta"])
@pytest.mark.parametrize("largura", [390, 1280, 1920])
def test_sem_rolagem_lateral(largura, ferramentas, tmp_path):
    (tmp_path / "relatorio.html").write_text(br.render_html_v3(com_logins(*ferramentas), TRILHA), encoding="utf-8")
    (tmp_path / "moldura.html").write_text(
        f'<iframe id="i" src="relatorio.html" style="width:{largura}px;height:900px;border:0"></iframe><script>onload=()=>{{'
        "const d=i.contentDocument.documentElement;document.title=`${d.scrollWidth} ${d.clientWidth}`}</script>", encoding="utf-8")

    dom = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--allow-file-access-from-files",
                          "--window-size=2000,1000", "--dump-dom", f"file://{tmp_path / 'moldura.html'}"],
                         capture_output=True, text=True, timeout=60).stdout

    conteudo, tela = re.search(r"<title>(\d+) (\d+)</title>", dom).groups()
    assert int(conteudo) <= int(tela)
