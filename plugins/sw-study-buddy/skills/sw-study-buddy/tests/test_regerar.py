import os
import re
from datetime import datetime

import build_ficha
import regerar

FRAG = ('<h3>Ideia</h3><p>Um texto.</p><div class="callout"><div class="body"><p>Aninhada</p></div></div>'
        '<details class="flashcard"><summary>Pergunta?</summary><div class="body"><p>Resposta.</p></div></details>'
        '<h3>Código</h3><pre><code>&lt;div&gt; não é tag</code></pre>')


def test_extrai_o_conteudo_inteiro_mesmo_com_divs_aninhadas(tmp_path):
    # Arrange
    build_ficha.build("explicar", "O que é X?", FRAG, str(tmp_path), "", "#2f6bf0")
    page = (tmp_path / "explicacoes" / "o-que-e-x.html").read_text(encoding="utf-8")
    # Act
    conteudo = regerar.extrair_top(page)
    # Assert
    assert conteudo == FRAG


def test_pagina_sem_top_devolve_none():
    # Act / Assert
    assert regerar.extrair_top("<main><h1>X</h1><p>sem miolo</p></main>") is None


def test_top_sem_fechamento_devolve_none():
    # Act / Assert
    assert regerar.extrair_top('<div class="top"><div><p>cortado</p>') is None


FRAG_IDS = ('<h3 id="sec-1">Ideia</h3><p>Um texto.</p><div class="callout"><div class="body"><p>Aninhada</p></div></div>'
            '<h3 id="sec-2">Código</h3><pre><code>x = 1</code></pre>')
TS = datetime(2026, 3, 1, 12).timestamp()


def _texto_top(page):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", regerar.extrair_top(page))).strip()


def _ficha_antiga(tema, nome, top=True):
    (tema / "explicacoes").mkdir(exist_ok=True)
    f = tema / "explicacoes" / nome
    miolo = f'<div class="top">{FRAG_IDS}</div>' if top else "<p>sem miolo</p>"
    f.write_text(f'<html><body><main class="wrap"><h1>O que é X?</h1>{miolo}</main></body></html>', encoding="utf-8")
    os.utime(f, (TS, TS))
    return f


def test_regerar_preserva_texto_nome_e_data(tema):
    # Arrange
    antiga = _ficha_antiga(tema, "nome-antigo.html")
    antes = _texto_top(antiga.read_text(encoding="utf-8"))
    # Act
    pulados = regerar.regerar(str(tema))
    # Assert
    depois = antiga.read_text(encoding="utf-8")
    assert pulados == []
    assert _texto_top(depois) == antes
    assert '<aside class="casca">' in depois and depois.count('id="sec-1"') == 1
    assert os.path.getmtime(antiga) == TS
    assert sorted(os.listdir(tema / "explicacoes")) == ["nome-antigo.html"]
    assert build_ficha.ler_meta(depois, str(antiga))["criado"] == "2026-03-01"


def test_regerar_prefere_o_src(tema):
    # Arrange
    antiga = _ficha_antiga(tema, "x.html")
    (tema / "explicacoes" / "x.src.html").write_text("<h3>Nova</h3><p>Do fonte.</p>", encoding="utf-8")
    # Act
    regerar.regerar(str(tema))
    # Assert
    assert _texto_top(antiga.read_text(encoding="utf-8")) == "Nova Do fonte."


def test_ficha_sem_top_nem_src_e_pulada_sem_mexer(tema):
    # Arrange
    sem = _ficha_antiga(tema, "sem.html", top=False)
    original = sem.read_bytes()
    # Act
    pulados = regerar.regerar(str(tema))
    # Assert
    assert pulados == [str(sem)] and sem.read_bytes() == original


def test_regerar_refaz_topicos_e_painel(tema):
    # Arrange
    (tema / "topicos").mkdir()
    (tema / "topicos" / "01.html").write_text("<p>texto</p>", encoding="utf-8")
    # Act
    regerar.regerar(str(tema))
    # Assert
    assert '<aside class="casca">' in (tema / "topico-1.html").read_text(encoding="utf-8")
    assert '<aside class="casca">' in (tema / "estudo.html").read_text(encoding="utf-8")


def test_regerar_avulsa_mantem_nome_e_cor(tmp_path):
    # Arrange
    build_ficha.build("explicar", "O que é closure?", FRAG_IDS, str(tmp_path), "JavaScript", "#6d5ce7")
    # Act
    regerar.regerar(str(tmp_path))
    # Assert
    page = (tmp_path / "explicacoes" / "o-que-e-closure.html").read_text(encoding="utf-8")
    assert "--accent-base:#6d5ce7" in page
    assert "<b>JavaScript</b>" in page


def test_glossario_sem_json_e_pulado_e_o_resto_segue(tema):
    # Arrange
    (tema / "glossario").mkdir()
    gl = tema / "glossario" / "glossario.html"
    gl.write_text("<html><body>antigo</body></html>", encoding="utf-8")
    antiga = _ficha_antiga(tema, "o-que-e-x.html")
    # Act
    pulados = regerar.regerar(str(tema))
    # Assert
    assert pulados == [str(gl)]
    assert "c-app" in antiga.read_text(encoding="utf-8")
