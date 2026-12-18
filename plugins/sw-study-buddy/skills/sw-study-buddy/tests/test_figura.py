# tests/test_figura.py
import html
import re

import figura

FLUXO = """<p>antes</p><figure data-figura='{"tipo":"fluxo","legenda":"Request até a resposta",
"nos":["Request","Middleware","Controller","Resposta"],"destaque":"Middleware"}'></figure><p>depois</p>"""


def _caixas(svg):
    return re.findall(r'<rect x="([\d.]+)" y="[\d.]+" width="([\d.]+)" height="[\d.]+" rx="12" fill="([^"]+)"', svg)


def test_fluxo_vira_figura_com_rotulos_legenda_e_setas():
    # Act
    saida, avisos = figura.expandir(FLUXO)
    # Assert
    assert avisos == []
    assert saida.startswith("<p>antes</p><figure class=\"fig\"><svg") and saida.endswith("<p>depois</p>")
    for r in ("Request", "Middleware", "Controller", "Resposta"):
        assert f">{r}</tspan>" in saida
    assert "<figcaption>Request até a resposta</figcaption>" in saida
    assert saida.count("<polygon") == 3


def test_destaque_muda_so_o_no_destacado():
    # Act
    saida, _ = figura.expandir(FLUXO)
    # Assert
    fills = [f for _, _, f in _caixas(saida)]
    assert fills == ["var(--tint)", "var(--accent-wash)", "var(--tint)", "var(--tint)"]


def test_rotulo_longo_quebra_em_duas_linhas_e_cabe_na_caixa():
    # Arrange
    texto = ("<figure data-figura='{\"tipo\":\"fluxo\",\"nos\":[\"Autenticação com token JWT\",\"OK\"]}'></figure>")
    # Act
    saida, _ = figura.expandir(texto)
    # Assert
    assert ">Autenticação com</tspan>" in saida and ">token JWT</tspan>" in saida
    _, largura, _ = _caixas(saida)[0]
    assert float(largura) >= len("Autenticação com") * figura.CHAR_W * figura.FONTE + 2 * figura.PAD


def test_fluxo_curto_fica_em_linha_sem_sobrepor():
    # Act
    saida, _ = figura.expandir("<figure data-figura='{\"tipo\":\"fluxo\",\"nos\":[\"Entrada\",\"Regra\",\"Saída\"]}'></figure>")
    # Assert
    caixas = [(float(x), float(w)) for x, w, _ in _caixas(saida)]
    for (x1, w1), (x2, _) in zip(caixas, caixas[1:]):
        assert x1 + w1 < x2


def test_fluxo_sem_cor_literal():
    # Act
    saida, _ = figura.expandir(FLUXO)
    # Assert
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b|rgb\(", saida)


def test_apostrofo_escapado_no_rotulo_funciona():
    # Arrange
    texto = "<figure data-figura='{\"tipo\":\"fluxo\",\"nos\":[\"it&#39;s\",\"ok\"]}'></figure>"
    # Act
    saida, avisos = figura.expandir(texto)
    # Assert
    assert avisos == [] and ">it&#x27;s</tspan>" in saida


def test_marcador_invalido_vira_aviso_na_pagina_e_na_lista():
    # Arrange
    casos = {
        "<figure data-figura='{quebrado'></figure>": "JSON inválido",
        "<figure data-figura='{\"tipo\":\"pizza\"}'></figure>": "tipo desconhecido: pizza",
        "<figure data-figura='{\"tipo\":\"fluxo\"}'></figure>": "falta o campo 'nos'",
        "<figure data-figura='{\"tipo\":\"fluxo\",\"nos\":[\"a\",\"b\",\"c\",\"d\",\"e\",\"f\",\"g\"]}'></figure>": "fluxo aceita de 2 a 6 nós",
    }
    for marcador, motivo in casos.items():
        # Act
        saida, avisos = figura.expandir(marcador)
        # Assert
        assert saida.startswith('<div class="fig-erro">figura inválida: ') and html.escape(motivo) in saida, motivo
        assert len(avisos) == 1 and motivo in avisos[0]


def test_texto_sem_marcador_volta_igual():
    # Arrange
    texto = "<h3>Dono</h3><figure><img src='x.png'></figure>"
    # Act / Assert
    assert figura.expandir(texto) == (texto, [])


MEMORIA = ("<figure data-figura='{\"tipo\":\"memoria\",\"legenda\":\"a e b apontam pro mesmo objeto\","
           "\"variaveis\":{\"a\":\"obj1\",\"b\":\"obj1\",\"c\":\"obj2\"},"
           "\"valores\":{\"obj1\":\"{nome: &#39;Ana&#39;}\",\"obj2\":\"42\"}}'></figure>")


def test_memoria_liga_cada_variavel_ao_seu_valor():
    # Act
    saida, avisos = figura.expandir(MEMORIA)
    # Assert
    assert avisos == []
    for r in (">a</tspan>", ">b</tspan>", ">c</tspan>", ">42</tspan>", ">{nome: &#x27;Ana&#x27;}</tspan>"):
        assert r in saida
    assert saida.count("<polygon") == 3
    assert "<figcaption>a e b apontam pro mesmo objeto</figcaption>" in saida
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b|rgb\(", saida)


def test_memoria_com_variavel_apontando_para_valor_que_nao_existe_avisa():
    # Arrange
    texto = "<figure data-figura='{\"tipo\":\"memoria\",\"variaveis\":{\"a\":\"x\"},\"valores\":{\"y\":\"1\"}}'></figure>"
    # Act
    saida, avisos = figura.expandir(texto)
    # Assert
    assert "a aponta para x, que não está em valores" in avisos[0] and "fig-erro" in saida


CAMADAS = ("<figure data-figura='{\"tipo\":\"camadas\",\"legenda\":\"Camadas da API\","
           "\"camadas\":[\"Rota\",\"Controller\",\"Service\",\"Model\",\"Banco\"],\"destaque\":\"Service\"}'></figure>")


def test_camadas_empilha_de_cima_para_baixo_com_a_mesma_largura():
    # Act
    saida, avisos = figura.expandir(CAMADAS)
    # Assert
    assert avisos == []
    ys = [float(y) for y in re.findall(r'<rect x="[\d.]+" y="([\d.]+)"', saida)]
    assert ys == sorted(ys) and len(ys) == 5
    assert len({w for _, w, _ in _caixas(saida)}) == 1
    assert [f for _, _, f in _caixas(saida)].index("var(--accent-wash)") == 2
    assert not re.search(r"#[0-9a-fA-F]{3,6}\b|rgb\(", saida)


def test_camadas_com_uma_so_avisa():
    # Act
    _, avisos = figura.expandir("<figure data-figura='{\"tipo\":\"camadas\",\"camadas\":[\"so\"]}'></figure>")
    # Assert
    assert avisos == ["camadas aceita de 2 a 7 faixas"]


def test_tema_tem_estilo_da_figura_e_do_aviso():
    # Arrange
    import theme
    # Assert
    assert ".fig{" in theme.BLOCKS and ".fig figcaption{" in theme.BLOCKS and ".fig-erro{" in theme.BLOCKS


def test_fluxo_largo_empilha_na_vertical_para_caber_no_celular():
    # Act
    saida, _ = figura.expandir(FLUXO)
    # Assert
    pos = re.findall(r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"', saida)
    assert len({x for x, _, _, _ in pos}) == 1
    for (_, y1, _, h1), (_, y2, _, _) in zip(pos, pos[1:]):
        assert float(y1) + float(h1) < float(y2)
    assert int(re.search(r'viewBox="0 0 (\d+)', saida).group(1)) <= figura.LARGURA_MAX


def test_json_com_formato_errado_vira_aviso_sem_derrubar_o_build():
    # Arrange
    casos = [
        "[1,2]",
        '"x"',
        '{"tipo":"fluxo","nos":["a","b"],"legenda":2026}',
        '{"tipo":"memoria","variaveis":["a"],"valores":{"x":"1"}}',
        '{"tipo":"memoria","variaveis":{"a":["x"]},"valores":{"x":"1"}}',
        '{"tipo":["fluxo"]}',
    ]
    for bruto in casos:
        # Act
        saida, avisos = figura.expandir(f"<figure data-figura='{bruto}'></figure>")
        # Assert
        assert saida.startswith('<div class="fig-erro">figura inválida: '), bruto
        assert len(avisos) == 1, bruto


def test_marcador_fora_do_formato_avisa_em_vez_de_sumir():
    # Arrange
    casos = [
        '<figure data-figura="{&quot;tipo&quot;:&quot;fluxo&quot;,&quot;nos&quot;:[&quot;a&quot;,&quot;b&quot;]}"></figure>',
        "<figure class='x' data-figura='{\"tipo\":\"fluxo\",\"nos\":[\"a\",\"b\"]}'></figure>",
    ]
    for marcador in casos:
        # Act
        saida, avisos = figura.expandir(marcador)
        # Assert
        assert saida == marcador
        assert avisos == ["marcador fora do formato: use <figure data-figura='{…}'></figure>, com aspas simples e nada mais na tag"]
