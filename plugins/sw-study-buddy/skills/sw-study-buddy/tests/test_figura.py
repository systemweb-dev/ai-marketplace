# tests/test_figura.py
import html
import re

import figura

FLUXO = """<p>antes</p><figure data-figura='{"tipo":"fluxo","legenda":"Request até a resposta",
"nos":["Request","Middleware","Controller","Resposta"],"destaque":"Middleware"}'></figure><p>depois</p>"""


FLUXO_NOVO = ("<figure data-figura='{\"tipo\":\"fluxo\",\"destaque\":\"Middleware\",\"nos\":["
              "{\"rotulo\":\"Request\",\"sub\":\"chega do navegador\",\"icone\":\"carta\",\"papel\":\"entrada\",\"nota\":\"GET /pedidos\"},"
              "{\"rotulo\":\"Middleware\",\"icone\":\"escudo\",\"papel\":\"processo\",\"nota\":\"sem token? volta 401 e para aqui\"},"
              "\"Controller\"]}'></figure>")
COR_LITERAL = re.compile(r"#[0-9a-fA-F]{3,6}\b|rgb\(\d")


def _cartoes(svg):
    """(papel, destacado, x, y, largura, altura) de cada cartão, na ordem."""
    return [(p, bool(d), float(x), float(y), float(w), float(h)) for p, d, x, y, w, h in re.findall(
        r'<g class="fig-no" data-papel="([a-z]*)"( data-destaque="1")?><rect x="([\d.]+)" y="([\d.]+)" '
        r'width="([\d.]+)" height="([\d.]+)"', svg)]


def test_fluxo_vira_figura_com_rotulos_legenda_e_setas():
    # Act
    saida, avisos = figura.expandir(FLUXO)
    # Assert
    assert avisos == []
    assert re.match(r'<p>antes</p><figure class="fig"[^>]*><svg', saida) and saida.endswith("<p>depois</p>")
    for r in ("Request", "Middleware", "Controller", "Resposta"):
        assert f">{r}</tspan>" in saida
    assert "<figcaption>Request até a resposta</figcaption>" in saida
    assert saida.count('class="fig-seta"') == 3


def test_no_em_objeto_traz_numero_icone_cor_do_papel_e_nota():
    # Act
    saida, avisos = figura.expandir(FLUXO_NOVO)
    # Assert
    assert avisos == []
    for n in ("1", "2", "3"):
        assert f">{n}</tspan>" in saida
    assert saida.count('class="fig-icone"') == 2
    assert [(p, d) for p, d, *_ in _cartoes(saida)] == [("entrada", False), ("processo", True), ("", False)]
    assert "var(--r-in)" in saida and "var(--r-proc)" in saida
    assert ">chega do navegador</tspan>" in saida and ">GET /pedidos</tspan>" in saida


def test_destaque_muda_so_o_no_destacado():
    # Act
    saida, _ = figura.expandir(FLUXO)
    # Assert
    assert [d for _, d, *_ in _cartoes(saida)] == [False, True, False, False]


def test_rotulo_longo_quebra_em_duas_linhas_e_cabe_no_cartao():
    # Arrange
    texto = "<figure data-figura='{\"tipo\":\"fluxo\",\"nos\":[\"Autenticação com token JWT\",\"OK\"]}'></figure>"
    # Act
    saida, _ = figura.expandir(texto)
    # Assert
    assert ">Autenticação com</tspan>" in saida and ">token JWT</tspan>" in saida
    _, _, _, _, largura, _ = _cartoes(saida)[0]
    assert largura >= len("Autenticação com") * figura.CHAR_W * figura.FONTE + 18


def test_nota_longa_quebra_em_duas_linhas_e_cabe_no_desenho():
    # Act
    saida, _ = figura.expandir(FLUXO_NOVO)
    # Assert
    x = float(re.search(r'<tspan x="([\d.]+)" dy="0">sem token\? volta</tspan>', saida).group(1))
    assert ">401 e para aqui</tspan>" in saida
    largura = float(re.search(r'viewBox="0 0 ([\d.]+)', saida).group(1))
    assert x + len("sem token? volta") * figura.CHAR_W * figura.FONTE_NOTA <= largura


def test_fluxo_empilha_cartoes_na_vertical_sem_sobrepor():
    # Act
    saida, _ = figura.expandir(FLUXO)
    # Assert
    cartoes = _cartoes(saida)
    assert len({x for _, _, x, *_ in cartoes}) == 1
    for (*_, y1, _, h1), (*_, y2, _, _) in zip(cartoes, cartoes[1:]):
        assert y1 + h1 < y2


def test_fluxo_sem_cor_literal():
    # Act
    saida, _ = figura.expandir(FLUXO_NOVO)
    # Assert
    assert not COR_LITERAL.search(saida)


def test_icone_ou_papel_desconhecido_avisa_e_a_figura_sai():
    # Arrange
    texto = ("<figure data-figura='{\"tipo\":\"fluxo\",\"nos\":[{\"rotulo\":\"A\",\"icone\":\"foguete\","
             "\"papel\":\"x\"},\"B\"]}'></figure>")
    # Act
    saida, avisos = figura.expandir(texto)
    # Assert
    assert re.match(r'<figure class="fig"[^>]*><svg', saida) and "fig-icone" not in saida
    assert [a.split(" (")[0] for a in avisos] == ["ícone desconhecido: foguete", "papel desconhecido: x"]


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
    assert saida.count('class="fig-seta"') == 3
    assert "<figcaption>a e b apontam pro mesmo objeto</figcaption>" in saida
    assert not COR_LITERAL.search(saida)


def test_memoria_poe_selo_so_no_valor_compartilhado():
    # Act
    saida, _ = figura.expandir(MEMORIA)
    # Assert
    assert saida.count('class="fig-selo"') == 1 and ">2 referências</tspan>" in saida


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
    cartoes = _cartoes(saida)
    ys = [y for *_, y, _, _ in cartoes]
    assert ys == sorted(ys) and len(ys) == 5
    assert len({w for *_, w, _ in cartoes}) == 1
    assert [d for _, d, *_ in cartoes].index(True) == 2
    assert not COR_LITERAL.search(saida)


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


def test_tema_tem_as_cores_de_papel_no_claro_e_no_escuro():
    # Arrange
    import theme
    # Assert
    for token in ("--r-in:", "--r-proc:", "--r-out:", "--r-dado:"):
        assert theme.TOKENS.count(token) == 2, token


TEXTO = re.compile(r'<text y="[\d.]+" text-anchor="start" fill="[^"]+" font-size="(\d+)" font-weight="\d+">(.*?)</text>')


def _textos_cabem(svg):
    """Toda linha de texto alinhada à esquerda termina antes da borda do viewBox."""
    largura = float(re.search(r'viewBox="0 0 ([\d.]+)', svg).group(1))
    for fonte, spans in TEXTO.findall(svg):
        for x, linha in re.findall(r'<tspan x="([\d.]+)" dy="\d+">(.*?)</tspan>', spans):
            if float(x) + figura._medida(html.unescape(linha)) * int(fonte) > largura:
                return False
    return True


def test_valor_que_nao_e_texto_continua_valendo_como_antes():
    # Arrange
    texto = ("<figure data-figura='{\"tipo\":\"memoria\",\"variaveis\":{\"x\":\"v\"},\"valores\":{\"v\":42}}'></figure>"
             "<figure data-figura='{\"tipo\":\"fluxo\",\"nos\":[1,2]}'></figure>")
    # Act
    saida, avisos = figura.expandir(texto)
    # Assert
    assert avisos == [] and "fig-erro" not in saida
    assert ">42</tspan>" in saida and ">1</tspan>" in saida


def test_cada_figura_tem_a_propria_ponta_e_sombra():
    # Act
    saida, _ = figura.expandir(FLUXO + MEMORIA)
    # Assert
    svgs = re.findall(r"<svg.*?</svg>", saida)
    ids = [i for s in svgs for i in re.findall(r' id="([^"]+)"', s)]
    assert len(ids) == len(set(ids)) and len(svgs) == 2
    for s in svgs:
        assert set(re.findall(r'url\(#([^)]+)\)', s)) <= set(re.findall(r' id="([^"]+)"', s))


def test_seta_da_memoria_tem_a_ponta_da_mesma_cor():
    # Act
    saida, _ = figura.expandir(MEMORIA)
    # Assert
    seta = re.search(r'class="fig-seta" d="[^"]+" fill="none" stroke="([^"]+)"[^>]*marker-end="url\(#([^)]+)\)"', saida)
    cor_ponta = re.search(rf'<marker id="{re.escape(seta.group(2))}".*?fill="([^"]+)"', saida).group(1)
    assert seta.group(1) == cor_ponta == "var(--r-in)"


def test_texto_longo_e_cortado_e_a_figura_cabe_no_celular():
    # Arrange
    longa = "o middleware confere o token JWT e devolve 401 quando expirou"
    texto = ("<figure data-figura='{\"tipo\":\"fluxo\",\"nos\":[{\"rotulo\":\"Autenticação com token JWT renovado sempre\","
             f"\"sub\":\"um subtítulo comprido demais para caber num cartão\",\"nota\":\"{longa}\"}},"
             "{\"rotulo\":\"B\",\"nota\":\"/api/v1/pedidos/123456789/itens\"}]}'></figure>")
    # Act
    saida, avisos = figura.expandir(texto)
    # Assert
    assert float(re.search(r'viewBox="0 0 ([\d.]+)', saida).group(1)) <= 560
    assert _textos_cabem(saida)
    assert "…</tspan>" in saida and any("cortad" in a for a in avisos)


def test_sigla_em_maiusculas_cabe_no_cartao():
    # Act
    saida, _ = figura.expandir("<figure data-figura='{\"tipo\":\"camadas\",\"camadas\":[\"JWT CORS CSRF\",\"HTTP GET\"]}'></figure>")
    # Assert
    assert _textos_cabem(saida)
    _, _, x, _, largura, _ = _cartoes(saida)[0]
    assert largura - 18 - 16 >= sum(0.8 if c.isupper() else 0.62 for c in "JWT CORS CSRF") * figura.FONTE


def test_aviso_repetido_sai_uma_vez_e_campo_estranho_avisa():
    # Arrange
    texto = ("<figure data-figura='{\"tipo\":\"fluxo\",\"nos\":[{\"rotulo\":\"A\",\"icone\":\"seta\"},"
             "{\"rotulo\":\"B\",\"icone\":\"seta\",\"sub\":0}]}'></figure>"
             "<figure data-figura='{\"tipo\":\"camadas\",\"camadas\":[{\"rotulo\":\"A\",\"nota\":\"x\"},\"B\"]}'></figure>")
    # Act
    _, avisos = figura.expandir(texto)
    # Assert
    assert [a.split(" (")[0].split(":")[0] for a in avisos] == ["ícone desconhecido", "sub precisa ser texto",
                                                               "nota só vale no fluxo"]


def test_figura_expande_cena_e_tema_tem_o_kit(monkeypatch):
    # Arrange
    import cena
    import theme
    monkeypatch.setattr(cena, "checar_svg", lambda svg: [])
    # Act
    saida, avisos = figura.expandir('<figure data-cena><svg viewBox="0 0 10 10"><text class="rotulo">a</text></svg></figure>')
    # Assert
    assert avisos == [] and saida.startswith('<figure class="fig fig-cena"><svg')
    for classe in (".rotulo", ".sub", ".nota", ".titulo-zona", ".mono", ".zona", ".cartao", ".seta"):
        assert f".fig-cena {classe}{{" in theme.BLOCKS, classe
