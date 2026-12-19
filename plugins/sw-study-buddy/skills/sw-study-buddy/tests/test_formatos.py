# tests/test_formatos.py
import html
import json
import re

import pytest

import figura
import formatos

COR_LITERAL = re.compile(r"#[0-9a-fA-F]{3,6}\b|rgb\(\d")
LONGO = "Autenticação do usuário com token"


def _fig(spec):
    marcador = f"<figure data-figura='{html.escape(json.dumps(spec, ensure_ascii=False), quote=True)}'></figure>"
    return figura.expandir(marcador)


def _confere(svg):
    """Até formatos.LARGURA (400), sem cor literal, cartões sem sobrepor, texto dentro do cartão e da figura."""
    assert "fig-erro" not in svg, svg
    largura = float(re.search(r'viewBox="0 0 ([\d.]+)', svg).group(1))
    assert largura <= formatos.LARGURA and not COR_LITERAL.search(svg)
    rects = [tuple(map(float, r)) for r in re.findall(
        r'<g class="fig-no"[^>]*><rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"', svg)]
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            assert not (a[0] < b[0] + b[2] and b[0] < a[0] + a[2] and a[1] < b[1] + b[3] and b[1] < a[1] + a[3]), (a, b)
    for pedaco in svg.split('<g class="fig-no"')[1:]:
        x, w = map(float, re.search(r'<rect x="([\d.]+)" y="[\d.]+" width="([\d.]+)"', pedaco).groups())
        cartao = pedaco[:pedaco.index("</text></g>")]
        for fonte, spans in re.findall(r'font-size="(\d+)"[^>]*>(.*?)</text>', cartao + "</text>"):
            for tx, linha in re.findall(r'<tspan x="([\d.]+)"[^>]*>(.*?)</tspan>', spans):
                assert float(tx) + figura._medida(html.unescape(linha)) * int(fonte) <= x + w - 4, linha
    for grupo in re.findall(r'<g class="fig-(?:ator|quando)">.*?</g>', svg):  # nome do ator e pílula de data
        x, w = map(float, re.search(r'<rect x="([\d.]+)" y="[\d.]+" width="([\d.]+)"', grupo).groups())
        ancora, fonte = re.search(r'text-anchor="(\w+)" fill="[^"]*" font-size="(\d+)"', grupo).groups()
        tx, linha = re.search(r'<tspan x="([\d.]+)"[^>]*>(.*?)</tspan>', grupo).groups()
        medida = figura._medida(html.unescape(linha)) * int(fonte)
        inicio = float(tx) - (medida / 2 if ancora == "middle" else 0)
        assert x <= inicio and inicio + medida <= x + w, linha
    for ancora, fonte, spans in re.findall(r'text-anchor="(\w+)" fill="[^"]*" font-size="(\d+)"[^>]*>(.*?)</text>', svg):
        for tx, linha in re.findall(r'<tspan x="([\d.-]+)"[^>]*>(.*?)</tspan>', spans):
            medida = figura._medida(html.unescape(linha)) * int(fonte)
            inicio = float(tx) - {"start": 0, "middle": medida / 2, "end": medida}[ancora]
            assert inicio >= 0 and inicio + medida <= largura, linha


def _erro(spec):
    saida, avisos = _fig(spec)
    assert "fig-erro" in saida
    return avisos[-1]


SEQUENCIA = {"tipo": "sequencia", "legenda": "Login",
             "atores": ["Navegador do usuário", {"rotulo": "Servidor de aplicação", "papel": "processo"},
                        {"rotulo": "Banco de dados", "papel": "dado"}],
             "mensagens": [{"de": 0, "para": 1, "rotulo": "POST /login com senha"},
                           {"de": 1, "para": 2, "rotulo": "busca sessão antiga"},
                           {"de": 2, "para": 1, "rotulo": "não achou", "volta": True},
                           {"de": 1, "para": 2, "rotulo": "SELECT usuário por email"},
                           {"de": 2, "para": 1, "rotulo": "linha do usuário", "volta": True},
                           {"de": 1, "para": 2, "rotulo": "grava a sessão nova com validade de um dia inteiro"},
                           {"de": 1, "para": 0, "rotulo": "200 com cookie de sessão", "volta": True},
                           {"de": 0, "para": 2, "rotulo": "atravessa tudo"}]}


def test_sequencia_com_3_atores_e_8_mensagens_cabe():
    # Act
    svg, avisos = _fig(SEQUENCIA)
    # Assert
    _confere(svg)
    assert svg.count('class="fig-seta"') == 8 and svg.count('stroke-dasharray="6 5"') == 3
    assert svg.count('class="fig-ator"') == 3 and ">1. POST /login com senha</tspan>" in svg
    assert any(a.startswith("texto longo cortado com …") for a in avisos)


@pytest.mark.parametrize("mudanca, motivo", [
    ({"atores": ["a", "b", "c", "d"]}, "sequencia aceita de 2 a 3 atores"),
    ({"mensagens": [{"de": 0, "para": 7, "rotulo": "x"}]}, "mensagem 1: de e para são posições de 0 a 2 em atores"),
    ({"mensagens": [{"de": 1, "para": 1, "rotulo": "x"}]}, "mensagem 1: de e para são o mesmo ator"),
    ({"mensagens": ["x"]}, 'cada mensagem é um objeto com "de", "para" e "rotulo"'),
])
def test_sequencia_recusa_entrada_errada(mudanca, motivo):
    # Act / Assert
    assert _erro(dict(SEQUENCIA, **mudanca)) == motivo


def test_tipo_desconhecido_lista_os_tipos_novos():
    # Act / Assert
    assert "sequencia" in _erro({"tipo": "foguete"})


@pytest.mark.parametrize("n", [3, 4, 5, 6])
def test_ciclo_fecha_a_volta_e_cabe(n):
    # Arrange
    itens = [{"rotulo": f"{LONGO} {i}", "sub": "uma linha menor embaixo", "icone": "relogio"} for i in range(n)]
    # Act
    svg, _ = _fig({"tipo": "ciclo", "centro": "event loop do Node", "itens": itens})
    # Assert
    _confere(svg)
    assert svg.count('class="fig-seta"') == n and svg.count('class="fig-no"') == n


def test_ciclo_recusa_menos_de_3():
    # Act / Assert
    assert _erro({"tipo": "ciclo", "itens": ["a", "b"]}) == "ciclo aceita de 3 a 6 itens"


def test_linha_do_tempo_com_8_marcos_cabe_e_corta_a_data_longa():
    # Arrange
    itens = [{"quando": "Dezembro de 2026" if i == 0 else str(2009 + i), "rotulo": f"{LONGO} {i}",
              "sub": "o que mudou nesta versão do runtime", "icone": "servidor", "papel": "processo"} for i in range(8)]
    # Act
    svg, avisos = _fig({"tipo": "linha-do-tempo", "itens": itens})
    # Assert
    _confere(svg)
    assert svg.count('class="fig-quando"') == 8 and ">2010</tspan>" in svg and ">Dezembro de…</tspan>" in svg
    assert "texto longo cortado com … em Dezembro de 2026: encurte o texto" in avisos


def test_linha_do_tempo_exige_quando():
    # Act / Assert
    assert _erro({"tipo": "linha-do-tempo", "itens": ["a", "b"]}) == \
        'cada item da linha do tempo é um objeto com "quando" e "rotulo"'


@pytest.mark.parametrize("modo, marcas", [("pilha", (">push</tspan>", ">pop</tspan>")),
                                          ("fila", (">sai</tspan>", ">entra</tspan>"))])
def test_pilha_e_fila_com_7_itens_cabem_e_marcam_as_pontas(modo, marcas):
    # Arrange
    itens = [{"rotulo": f"{LONGO} {i}", "sub": "quadro da chamada", "icone": "fila"} for i in range(7)]
    # Act
    svg, _ = _fig({"tipo": "pilha", "modo": modo, "itens": itens})
    # Assert
    _confere(svg)
    assert all(m in svg for m in marcas) and svg.count('class="fig-no"') == 7


@pytest.mark.parametrize("spec, motivo", [
    ({"tipo": "pilha", "modo": "monte", "itens": ["a"]}, 'modo da pilha é "pilha" ou "fila"'),
    ({"tipo": "pilha", "itens": list("abcdefgh")}, "pilha aceita de 1 a 7 itens"),
])
def test_pilha_recusa_entrada_errada(spec, motivo):
    # Act / Assert
    assert _erro(spec) == motivo


def _coluna(titulo, papel):
    return {"titulo": titulo, "papel": papel,
            "itens": [{"rotulo": f"{LONGO} {i}", "sub": "detalhe que explica", "icone": "codigo"} for i in range(6)]}


def test_comparacao_de_2_colunas_cheias_cabe():
    # Act
    svg, _ = _fig({"tipo": "comparacao", "colunas": [_coluna("Callback", "entrada"), _coluna("Async/await com try", "saida")]})
    # Assert
    _confere(svg)
    assert svg.count('class="fig-no"') == 12 and svg.count('class="fig-seta"') == 1


def test_antes_e_depois_tem_seta_entre_as_colunas():
    # Act
    svg, avisos = _fig({"tipo": "comparacao", "colunas": [{"titulo": "Antes", "papel": "entrada", "itens": ["callback"]},
                                                          {"titulo": "Depois", "papel": "saida", "itens": ["await"]}]})
    # Assert
    _confere(svg)
    assert avisos == [] and svg.count('class="fig-seta"') == 1 and ">ANTES</tspan>" in svg


@pytest.mark.parametrize("colunas, motivo", [
    ([_coluna("a", "")] * 3, "comparacao aceita 2 colunas (para 3 ou mais, use o bloco de comparação lado a lado)"),
    ([{"itens": ["x"]}, _coluna("b", "")], 'cada coluna é um objeto com "titulo" e "itens"'),
    ([{"titulo": "a", "itens": []}, _coluna("b", "")], "cada coluna da comparacao aceita de 1 a 6 itens"),
])
def test_comparacao_recusa_entrada_errada(colunas, motivo):
    # Act / Assert
    assert _erro({"tipo": "comparacao", "colunas": colunas}) == motivo


def _ramo(nome, filhos):
    return {"rotulo": f"{nome} {LONGO}", "sub": "pasta do projeto", "icone": "arquivo", "filhos": filhos}


ARVORE = _ramo("raiz", [_ramo("a", [_ramo("a1", [f"folha {LONGO} {i}" for i in range(3)]), "a2"]),
                       _ramo("b", ["b1", "b2", "b3"]), "c"])


def test_arvore_de_3_niveis_e_12_nos_cabe_com_galhos():
    # Act
    svg, _ = _fig({"tipo": "arvore", "raiz": ARVORE})
    # Assert
    _confere(svg)
    assert svg.count('class="fig-no"') == 12 and svg.count('class="fig-galho"') == 11


@pytest.mark.parametrize("raiz, motivo", [
    ({"rotulo": "r", "filhos": [{"rotulo": "1", "filhos": [{"rotulo": "2", "filhos": [{"rotulo": "3", "filhos": ["4"]}]}]}]},
     "arvore aceita até 3 níveis abaixo da raiz"),
    ({"rotulo": "r", "filhos": [str(i) for i in range(12)]}, "arvore aceita até 12 nós"),
    ({"rotulo": "r", "filhos": "x"}, '"filhos" precisa ser uma lista'),
])
def test_arvore_recusa_entrada_errada(raiz, motivo):
    # Act / Assert
    assert _erro({"tipo": "arvore", "raiz": raiz}) == motivo


def test_duas_figuras_novas_na_mesma_pagina_tem_ids_unicos():
    # Arrange
    um = f"<figure data-figura='{json.dumps(SEQUENCIA, ensure_ascii=False)}'></figure>"
    # Act
    saida, _ = figura.expandir(um + um)
    # Assert
    ids = re.findall(r' id="([^"]+)"', saida)
    assert len(ids) == len(set(ids)) == 6


def test_cartao_estreito_quebra_o_rotulo_em_duas_linhas_antes_de_cortar():
    # Act
    svg, avisos = _fig({"tipo": "comparacao", "colunas": [{"titulo": "Antes", "itens": ["then encadeado"]},
                                                          {"titulo": "Depois", "itens": ["await em linha"]}]})
    # Assert
    _confere(svg)
    assert avisos == [] and ">then</tspan>" in svg and ">encadeado</tspan>" in svg


def _icones(svg):
    return svg.count('class="fig-icone"')


@pytest.mark.parametrize("spec, quantos", [
    ({"tipo": "arvore", "raiz": {"rotulo": "src/", "icone": "arquivo", "filhos": ["main.py"]}}, 1),
    ({"tipo": "ciclo", "itens": [{"rotulo": r, "icone": "relogio"} for r in ("timers", "I/O", "check")]}, 3),
    ({"tipo": "linha-do-tempo", "itens": [{"quando": "2020", "rotulo": "v1", "icone": "servidor"},
                                          {"quando": "2021", "rotulo": "v2", "icone": "servidor"}]}, 2),
    ({"tipo": "comparacao", "colunas": [{"titulo": "A", "itens": [{"rotulo": "x", "icone": "ok"}]},
                                        {"titulo": "B", "itens": [{"rotulo": "y", "icone": "erro"}]}]}, 2),
])
def test_icone_fica_quando_o_texto_cabe_com_ele(spec, quantos):
    # Act
    svg, avisos = _fig(spec)
    # Assert
    _confere(svg)
    assert avisos == [] and _icones(svg) == quantos


def test_icone_sai_com_aviso_so_quando_cortaria_o_texto():
    # Arrange
    itens = [{"rotulo": "Autenticar sessão", "icone": "chave"}, "b", "c"]
    # Act
    svg, avisos = _fig({"tipo": "ciclo", "centro": "o loop", "itens": itens})
    # Assert
    _confere(svg)
    assert _icones(svg) == 0 and avisos == ["ícone omitido em Autenticar sessão: o cartão ficou estreito"]
    assert ">Autenticar</tspan>" in svg and ">sessão</tspan>" in svg


def test_texto_que_cabe_no_cartao_largo_nao_avisa_nem_corta():
    # Arrange
    item = {"rotulo": "Autenticação do usuário com token JWT agora", "sub": "uma descrição que tem quarenta caracteres"}
    # Act
    svg, avisos = _fig({"tipo": "pilha", "itens": [item]})
    # Assert
    _confere(svg)
    assert avisos == [] and ">uma descrição que tem quarenta caracteres</tspan>" in svg


def test_aviso_de_corte_cita_o_texto_inteiro_uma_vez():
    # Arrange
    longo = "Autenticação do usuário com token JWT renovado a cada hora"
    # Act
    _, avisos = _fig({"tipo": "ciclo", "centro": "o loop", "itens": [longo, "b", "c"]})
    # Assert
    assert avisos == [f"texto longo cortado com … em {longo}: encurte o texto"]


def test_centro_longo_nao_espreme_os_cartoes():
    # Arrange
    itens = ["Autenticar sessão", "b", "c"]
    # Act
    svg, avisos = _fig({"tipo": "ciclo", "centro": "um centro com quarenta caracteres de texto", "itens": itens})
    # Assert
    _confere(svg)
    xs = sorted({float(x) for x in re.findall(r'<g class="fig-no"[^>]*><rect x="([\d.]+)"', svg)})
    w = float(re.search(r'<g class="fig-no"[^>]*><rect x="[\d.]+" y="[\d.]+" width="([\d.]+)"', svg).group(1))
    assert xs[1] - (xs[0] + w) == 104 and ">Autenticar</tspan>" in svg
    assert avisos == ["texto longo cortado com … em um centro com quarenta caracteres de texto: encurte o texto"]


def test_ator_avisa_que_sub_e_icone_nao_aparecem():
    # Arrange
    spec = dict(SEQUENCIA, atores=[{"rotulo": "a", "sub": "s", "icone": "ok"}, "b", "c"])
    # Act
    _, avisos = _fig(spec)
    # Assert
    assert "sub e ícone não aparecem no ator: a" in avisos


@pytest.mark.parametrize("spec, motivo", [
    (dict(SEQUENCIA, mensagens=[{"de": 0, "para": 1, "rotulo": {"a": 1}}]), "o rotulo da mensagem 1 precisa ser texto"),
    (dict(SEQUENCIA, mensagens=[{"de": False, "para": True, "rotulo": "x"}]),
     "mensagem 1: de e para são posições de 0 a 2 em atores"),
    (dict(SEQUENCIA, atores={"a": 1, "b": 2}), "sequencia aceita de 2 a 3 atores"),
    ({"tipo": "ciclo", "centro": {"a": 1}, "itens": ["a", "b", "c"]}, "centro precisa ser texto"),
    ({"tipo": "linha-do-tempo", "itens": [{"quando": None, "rotulo": "a"}, {"quando": 1, "rotulo": "b"}]},
     "quando precisa ser texto"),
    ({"tipo": "comparacao", "colunas": [{"titulo": {"a": 1}, "itens": ["x"]}, {"titulo": "b", "itens": ["y"]}]},
     "titulo da coluna precisa ser texto"),
    ({"tipo": "comparacao", "colunas": [{"titulo": "a", "papel": ["x"], "itens": ["x"]}, {"titulo": "b", "itens": ["y"]}]},
     "papel da coluna precisa ser texto"),
    ({"tipo": "arvore", "raiz": None}, 'cada item é um texto ou um objeto com "rotulo"'),
    ({"tipo": "arvore", "raiz": {"rotulo": "r", "filhos": [None]}}, 'cada item é um texto ou um objeto com "rotulo"'),
    ({"tipo": "pilha", "itens": [{"rotulo": None}]}, 'cada item é um texto ou um objeto com "rotulo"'),
])
def test_campo_de_tipo_errado_e_recusado_com_o_motivo(spec, motivo):
    # Act / Assert
    assert _erro(spec) == motivo

