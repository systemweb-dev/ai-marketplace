import build_study_page


def test_estudo_html_e_o_painel_mesmo_sem_conteudo(tema):
    # Act
    build_study_page.build(str(tema))
    # Assert
    pagina = (tema / "estudo.html").read_text(encoding="utf-8")
    assert 'id="dados"' in pagina
    assert "location.replace" not in pagina
