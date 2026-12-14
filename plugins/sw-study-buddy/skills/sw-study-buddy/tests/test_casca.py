import casca

TEMA = {"titulo": "Rust do zero", "nivel": "Iniciante", "accent": "#2f6bf0", "feitos": 1, "total": 3,
        "streak": 1, "xp": 10, "dues": ["2026-03-02"]}


def test_menu_tem_os_sete_itens_e_so_o_ativo_marcado():
    # Act
    barra = casca.barra(TEMA, "trilha", "", "")
    # Assert
    assert barra.count('class="c-m"') == 7
    assert barra.count('aria-current="page"') == 1
    assert 'data-ir="trilha" aria-current="page"' in barra


def test_links_do_menu_usam_a_raiz():
    # Act
    barra = casca.barra(TEMA, "material", "", "../")
    # Assert
    assert 'href="../estudo.html#material"' in barra and 'href="../estudo.html#painel"' in barra


def test_sem_ativo_sai_a_casca_enxuta():
    # Act
    barra = casca.barra({"titulo": "JavaScript", "nivel": "Explicação"}, None, "<p>índice</p>", "")
    # Assert
    assert '<aside class="casca enxuta">' in barra
    assert 'class="c-m"' not in barra and "XP" not in barra
    assert "<p>índice</p>" in barra and "data-tema" in barra and "JavaScript" in barra


def test_revisoes_levam_as_datas_para_o_js_contar():
    # Act
    barra = casca.barra(TEMA, "painel", "", "")
    # Assert
    assert 'data-venc="[&quot;2026-03-02&quot;]"' in barra
    assert "1 dia · 10 XP" in barra and "1/3" in barra


def test_titulo_do_tema_sai_escapado():
    # Act
    barra = casca.barra(dict(TEMA, titulo="<b>x</b>"), "painel", "", "")
    # Assert
    assert "&lt;b&gt;x&lt;/b&gt;" in barra and "<b>x</b>" not in barra


def test_tema_de_le_o_retrato_do_meta(tema):
    # Act
    t = casca.tema_de(str(tema))
    # Assert
    assert t == {"titulo": "Rust do zero", "nivel": "Iniciante", "accent": "#2f6bf0", "feitos": 1, "total": 3,
                 "streak": 1, "xp": 10, "dues": ["2026-03-02"]}


def test_tema_de_sem_meta_ou_quebrado_e_none(tmp_path):
    # Act / Assert
    assert casca.tema_de(str(tmp_path)) is None
    (tmp_path / "meta.json").write_text("{quebrado", encoding="utf-8")
    assert casca.tema_de(str(tmp_path)) is None


def test_cor_que_nao_e_hex_vira_a_padrao():
    # Act / Assert
    assert casca.cor("red;}body{") == casca.COR_PADRAO
    assert casca.cor("#6d5ce7") == "#6d5ce7"


def test_copiar_escapa_o_pedido():
    # Act
    botoes = casca.copiar([("Praticar", 'Me dá "exercícios" <já>')])
    # Assert
    assert botoes.count("<button") == 1
    assert "copiar pro chat" in botoes and "<já>" not in botoes
