import re
import json

import build_study_page


def test_estudo_html_e_o_painel_mesmo_sem_conteudo(tema):
    # Act
    build_study_page.build(str(tema))
    # Assert
    pagina = (tema / "estudo.html").read_text(encoding="utf-8")
    assert 'id="dados"' in pagina
    assert "location.replace" not in pagina


def _dois_topicos(tema):
    (tema / "topicos").mkdir()
    (tema / "topicos" / "01.html").write_text("<h3>Dono</h3><p>texto</p>", encoding="utf-8")
    (tema / "topicos" / "02.html").write_text("<p>outro</p>", encoding="utf-8")


def test_topico_usa_a_casca_com_trilha_ativa_e_o_modulo_na_lateral(tema):
    # Arrange
    _dois_topicos(tema)
    # Act
    build_study_page.build(str(tema))
    # Assert
    p = (tema / "topico-2.html").read_text(encoding="utf-8")
    assert '<aside class="casca">' in p
    assert 'data-ir="trilha" aria-current="page"' in p and 'href="estudo.html#painel"' in p
    assert 'class="c-tr done" href="topico-1.html"' in p and 'class="c-tr current atual" href="topico-2.html"' in p
    assert "Módulo 01: Fundamentos" in p and "Módulo 02" not in p
    assert "copiar pro chat" in p and "reader__bar" not in p


def test_topico_usa_a_cor_do_tema(tema):
    # Arrange
    meta = json.loads((tema / "meta.json").read_text(encoding="utf-8"))
    meta["accent"] = "#6d5ce7"
    (tema / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    _dois_topicos(tema)
    # Act
    build_study_page.build(str(tema))
    # Assert
    assert "accent-base:#6d5ce7;" in (tema / "topico-1.html").read_text(encoding="utf-8")


def test_topico_com_cor_invalida_no_meta_usa_a_cor_padrao(tema):
    # Arrange
    meta = json.loads((tema / "meta.json").read_text(encoding="utf-8"))
    meta["accent"] = "red;}</style><script>"
    (tema / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    _dois_topicos(tema)
    # Act
    build_study_page.build(str(tema))
    # Assert
    page = (tema / "topico-1.html").read_text(encoding="utf-8")
    assert "accent-base:#2f6bf0;" in page and "<script>;" not in page


FIG = "<figure data-figura='{\"tipo\":\"fluxo\",\"nos\":[\"A\",\"B\"]}'></figure>"


def test_topico_com_marcador_sai_com_a_figura(tema):
    # Arrange
    (tema / "topicos").mkdir()
    (tema / "topicos" / "01.html").write_text(f"<p>x</p>{FIG}", encoding="utf-8")
    # Act
    build_study_page.build(str(tema))
    # Assert
    p = (tema / "topico-1.html").read_text(encoding="utf-8")
    assert re.search(r'<figure class="fig"[^>]*><svg', p) and "data-figura" not in p


def test_sem_marcador_nada_muda(tema, monkeypatch):
    # Arrange
    _dois_topicos(tema)
    build_study_page.build(str(tema))
    com_figura = (tema / "topico-1.html").read_bytes()
    monkeypatch.setattr(build_study_page.figura, "expandir", lambda t: (t, []))
    # Act
    build_study_page.build(str(tema))
    # Assert
    assert (tema / "topico-1.html").read_bytes() == com_figura


def test_topico_com_cena_sai_com_a_ilustracao(tema, monkeypatch):
    # Arrange
    import cena
    monkeypatch.setattr(cena, "checar_svg", lambda svg: [])
    (tema / "topicos").mkdir()
    (tema / "topicos" / "01.html").write_text(
        '<figure data-cena data-legenda="x"><svg viewBox="0 0 10 10"><text>a</text></svg></figure>', encoding="utf-8")
    # Act
    build_study_page.build(str(tema))
    # Assert
    p = (tema / "topico-1.html").read_text(encoding="utf-8")
    assert '<figure class="fig fig-cena"><svg' in p and "data-cena" not in p


def test_pagina_gerada_traz_o_player_e_a_impressao_da_figura(tema):
    # Arrange
    (tema / "topicos").mkdir()
    (tema / "topicos" / "01.html").write_text(FIG, encoding="utf-8")
    # Act
    build_study_page.build(str(tema))
    # Assert
    p = (tema / "topico-1.html").read_text(encoding="utf-8")
    assert "data-passos=" in p and ".fig[data-passos]" in p and "@media print{.fig-passos{display:none;}" in p


def test_topico_com_tabela_sai_no_cartao_com_o_nome_das_colunas(tema):
    # Arrange
    (tema / "topicos").mkdir()
    (tema / "topicos" / "01.html").write_text(
        "<table><thead><tr><th>Letra</th></tr></thead><tbody><tr><td>A</td></tr></tbody></table>", encoding="utf-8")
    # Act
    build_study_page.build(str(tema))
    # Assert
    p = (tema / "topico-1.html").read_text(encoding="utf-8")
    assert '<div class="tab"><table>' in p and '<td data-label="Letra">A</td>' in p and ".tab table{" in p
    assert "@media(max-width:640px){.tab thead{display:none;}" in p
