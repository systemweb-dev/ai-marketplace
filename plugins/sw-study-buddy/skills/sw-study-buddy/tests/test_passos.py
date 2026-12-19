import html
import json
import os
import re
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

import cena
import figura
import theme

FLUXO = {"tipo": "fluxo", "nos": [{"rotulo": "Request", "sub": "chega na API"},
                                  {"rotulo": "Middleware", "nota": "confere o login"}, "Controller"]}


def _marcador(spec):
    return f"<figure data-figura='{html.escape(json.dumps(spec, ensure_ascii=False), quote=True)}'></figure>"


def _expande(spec):
    """(frases do data-passos ou None, {passo: [<g> do passo]}, avisos, html de saída)."""
    saida, avisos = figura.expandir(_marcador(spec))
    m = re.search(r"""<figure class="fig"(?: data-passos='([^']*)')?>""", saida)
    frases = json.loads(html.unescape(m.group(1))) if m.group(1) else None
    svg = ET.fromstring(re.search(r"<svg\b.*</svg>", saida, re.S).group(0))
    grupos = {}
    for g in svg.iter():
        if "data-passo" in g.attrib:
            grupos.setdefault(int(g.attrib["data-passo"]), []).append(g)
    return frases, grupos, avisos, saida


def _texto(gs):
    return " ".join(t.strip() for g in gs for t in g.itertext() if t.strip())


def _setas(gs):
    return sum(1 for g in gs for e in g.iter() if "fig-seta" in e.attrib.get("class", ""))


def test_fluxo_tem_um_passo_por_no_com_a_seta_que_chega_nele():
    # Act
    frases, grupos, avisos, saida = _expande(FLUXO)
    # Assert
    assert frases == ["Request — chega na API", "Middleware", "Controller"] and avisos == []
    assert sorted(grupos) == [1, 2, 3] and "data-frase" not in saida
    assert "Request" in _texto(grupos[1]) and "chega na API" in _texto(grupos[1]) and _setas(grupos[1]) == 0
    assert "Middleware" in _texto(grupos[2]) and "confere o login" in _texto(grupos[2]) and _setas(grupos[2]) == 1
    assert "Request" not in _texto(grupos[2])


def test_passos_do_agente_trocam_a_reserva_e_o_que_falta_completa():
    # Act
    frases, _, avisos, _ = _expande(dict(FLUXO, passos=["a request's path chega"]))
    # Assert
    assert frases == ["a request's path chega", "Middleware", "Controller"]
    assert avisos == ["passos tem 1 e a figura tem 3 passos: o que falta usa a frase automática "
                      "e o que sobra fica de fora"]


def test_passos_a_mais_ficam_de_fora():
    # Act
    frases, _, _, _ = _expande(dict(FLUXO, passos=["a", "b", "c", "d"]))
    # Assert
    assert frases == ["a", "b", "c"]


def test_passos_que_nao_sao_lista_de_textos_avisam_e_usam_a_reserva():
    # Act
    frases, _, avisos, _ = _expande(dict(FLUXO, passos="a request chega"))
    # Assert
    assert frases == ["Request — chega na API", "Middleware", "Controller"]
    assert avisos == ["passos precisa ser uma lista de textos: usei as frases automáticas"]


ROTEIRO = """<script>
const f=document.querySelector('.fig'),q=s=>f.querySelector(s);
const op=()=>[...f.querySelectorAll('[data-passo]')].map(g=>getComputedStyle(g).opacity);
const tecla=k=>document.activeElement.dispatchEvent(new KeyboardEvent('keydown',{key:k,bubbles:true}));
const r={};q('.fp-ini').focus();q('.fp-ini').click();r.um=[op(),q('.fp-n').textContent,q('.fp-frase').textContent];
tecla('ArrowRight');r.dois=[op(),q('.fp-n').textContent];
q('.fp-prox').click();tecla('ArrowLeft');r.ponta=q('.fp-n').textContent;
q('.fp-sair').click();r.fim=[op(),q('.fp-ini').hidden,q('.fp-frase').textContent,document.activeElement.className];
document.body.dataset.r=JSON.stringify(r);</script>"""


def _no_chrome(corpo):
    estilo = theme.TOKENS.replace("%%ACCENT%%", "#2f6bf0") + theme.BLOCKS + "*{transition:none!important}"
    pagina = f'<!doctype html><meta charset="utf-8"><style>{estilo}</style><body>{corpo}{theme.JS}{ROTEIRO}</body>'
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(pagina)
    try:
        sandbox = [] if os.geteuid() else ["--no-sandbox"]
        r = subprocess.run([cena.CHROME, "--headless=new", "--disable-gpu", *sandbox, "--virtual-time-budget=3000",
                            "--dump-dom", f"file://{f.name}"], capture_output=True, text=True, timeout=30)
    finally:
        Path(f.name).unlink()
    return json.loads(html.unescape(re.search(r'data-r="([^"]*)"', r.stdout).group(1)))


def test_css_de_impressao_mostra_a_figura_inteira_sem_a_barra():
    # Assert
    assert "@media print{.fig-passos{display:none;}.fig .fp-futuro{opacity:1;}}" in theme.BLOCKS


@pytest.mark.skipif(not cena.CHROME, reason="sem Chrome na máquina")
def test_no_chrome_o_play_esmaece_o_futuro_avanca_e_o_x_mostra_tudo():
    # Arrange
    saida, _ = figura.expandir(_marcador(FLUXO))
    # Act
    r = _no_chrome(saida)
    # Assert
    assert r["um"] == [["1", "0.15", "0.15"], "1/3", "Request — chega na API"]
    assert r["dois"] == [["1", "1", "0.15"], "2/3"]
    assert r["ponta"] == "2/3"  # no último passo o ▶ fica desativado e as setas seguem valendo
    assert r["fim"] == [["1", "1", "1"], False, "", "fp-ini"]  # o ▶ volta a aparecer, com o foco nele


def test_memoria_tem_um_passo_por_variavel_e_os_valores_ficam_sempre():
    # Arrange
    spec = {"tipo": "memoria", "variaveis": {"a": "o1", "b": "o1"}, "valores": {"o1": "[1, 2]"}}
    # Act
    frases, grupos, _, _ = _expande(spec)
    # Assert
    assert frases == ["a aponta para [1, 2]", "b aponta para [1, 2]"]
    assert _texto(grupos[1]) == "a" and _setas(grupos[1]) == 1 and _texto(grupos[2]) == "b"
    assert all("[1, 2]" not in _texto(gs) for gs in grupos.values())


def test_camadas_tem_um_passo_por_faixa():
    # Act
    frases, grupos, _, _ = _expande({"tipo": "camadas", "camadas": [{"rotulo": "App", "sub": "seu código"}, "SO", "Hardware"]})
    # Assert
    assert frases == ["App — seu código", "SO", "Hardware"] and _texto(grupos[3]) == "Hardware"


SEQ = {"tipo": "sequencia", "atores": ["Navegador", "API"],
       "mensagens": [{"de": 0, "para": 1, "rotulo": "POST /login"}, {"de": 1, "para": 0, "rotulo": "cookie", "volta": True}]}


def test_sequencia_tem_um_passo_por_mensagem_e_atores_sempre_visiveis():
    # Act
    frases, grupos, _, _ = _expande(SEQ)
    # Assert
    assert frases == ["POST /login", "cookie"]
    assert _texto(grupos[1]) == "1. POST /login" and _setas(grupos[1]) == 1
    assert all("Navegador" not in _texto(gs) for gs in grupos.values())


def test_ciclo_tem_cada_cartao_com_a_seta_que_sai_dele():
    # Act
    frases, grupos, _, _ = _expande({"tipo": "ciclo", "centro": "o loop", "itens": ["timers", "I/O", "check"]})
    # Assert
    assert frases == ["timers", "I/O", "check"]
    assert all(_setas(grupos[n]) == 1 for n in (1, 2, 3)) and _texto(grupos[2]) == "I/O"


def test_linha_do_tempo_poe_data_ponto_e_cartao_no_mesmo_passo():
    # Act
    frases, grupos, _, _ = _expande({"tipo": "linha-do-tempo", "itens": [
        {"quando": "2015", "rotulo": "Promise", "sub": "ES2015"}, {"quando": "2017", "rotulo": "async"}]})
    # Assert
    assert frases == ["Promise — ES2015", "async"] and _texto(grupos[2]) == "2017 async"


def test_pilha_anda_na_ordem_em_que_os_itens_entraram():
    # Act
    pilha, gp, _, _ = _expande({"tipo": "pilha", "itens": ["log()", "soma()", "main()"]})
    fila, gf, _, _ = _expande({"tipo": "pilha", "modo": "fila", "itens": ["a", "b"]})
    # Assert
    assert pilha == ["push: main()", "push: soma()", "push: log()"] and _texto(gp[1]) == "main()"
    assert fila == ["entra: a", "entra: b"] and _texto(gf[1]) == "a"


def test_comparacao_tem_uma_coluna_por_passo_e_a_seta_vai_com_a_segunda():
    # Act
    frases, grupos, _, _ = _expande({"tipo": "comparacao", "colunas": [{"titulo": "Antes", "itens": ["then"]},
                                                                      {"titulo": "Depois", "itens": ["await"]}]})
    # Assert
    assert frases == ["Antes", "Depois"]
    assert _texto(grupos[1]) == "ANTES then" and _setas(grupos[1]) == 0 and _setas(grupos[2]) == 1


def test_arvore_tem_cada_no_com_o_seu_galho():
    # Act
    frases, grupos, _, _ = _expande({"tipo": "arvore", "raiz": {"rotulo": "src/", "filhos": ["main.py", "rotas.py"]}})
    # Assert
    assert frases == ["src/", "main.py", "rotas.py"]
    galhos = lambda gs: sum(1 for g in gs for e in g.iter() if "fig-galho" in e.attrib.get("class", ""))  # noqa: E731
    assert galhos(grupos[1]) == 0 and galhos(grupos[3]) == 1 and _texto(grupos[3]) == "rotas.py"


def _cena(abre, marcas=("1", "2")):
    corpo = "".join(f'<g data-passo="{m}"><rect x="10" y="{10 + 40 * i}" width="200" height="30" class="cartao"/>'
                    f'<text x="20" y="{30 + 40 * i}" class="sub">item {i}</text></g>' for i, m in enumerate(marcas))
    avisos = []
    saida = cena.expandir(f'{abre}<svg viewBox="0 0 300 100">{corpo}</svg></figure>', avisos, checar=lambda svg: [])
    m = re.search(r"""<figure class="fig fig-cena"(?: data-passos='([^']*)')?>""", saida)
    return (json.loads(html.unescape(m.group(1))) if m.group(1) else None), avisos


def test_cena_marcada_ganha_o_passo_a_passo():
    # Act
    frases, avisos = _cena("""<figure data-cena data-passos='["chega","sai"]'>""")
    # Assert
    assert frases == ["chega", "sai"] and avisos == []


def test_cena_sem_marcacao_fica_parada_sem_aviso():
    # Act
    frases, avisos = _cena("<figure data-cena>", marcas=())
    # Assert
    assert frases is None and avisos == []


@pytest.mark.parametrize("abre, marcas, achei", [
    ("""<figure data-cena data-passos='["a","b"]'>""", ("1", "3"), "achei 2 passos e 2 frases"),
    ("<figure data-cena>", ("1", "2"), "achei 2 passos e 0 frases"),
    ("""<figure data-cena data-passos='["a"]'>""", ("1", "2"), "achei 2 passos e 1 frases"),
])
def test_cena_mal_marcada_avisa_e_fica_parada(abre, marcas, achei):
    # Act
    frases, avisos = _cena(abre, marcas)
    # Assert
    assert frases is None
    assert avisos == ["cena sem passo a passo: marque data-passo de 1 a N e ponha em data-passos uma frase por "
                      f"passo ({achei})"]
