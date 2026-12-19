import re
import json
import os
import subprocess
import sys

import build_ficha

FRAG = "<h3>Ideia</h3><p>Um texto.</p><h3>Código</h3><pre><code>x = 1</code></pre>"
SCRIPT = os.path.join(os.path.dirname(build_ficha.__file__), "build_ficha.py")


def _ler(d, sub, nome):
    return (d / sub / nome).read_text(encoding="utf-8")


def _accent(tema, cor):
    meta = json.loads((tema / "meta.json").read_text(encoding="utf-8"))
    meta["accent"] = cor
    (tema / "meta.json").write_text(json.dumps(meta), encoding="utf-8")


def test_ficha_do_tema_usa_cor_e_nome_do_tema_com_material_ativo(tema):
    # Arrange
    _accent(tema, "#6d5ce7")
    # Act
    build_ficha.build("explicar", "O que é X?", FRAG, str(tema), "", "#2f6bf0")
    # Assert
    p = _ler(tema, "explicacoes", "o-que-e-x.html")
    assert "accent-base:#6d5ce7;" in p
    assert '<aside class="casca">' in p and "Rust do zero" in p
    assert 'data-ir="material" aria-current="page"' in p and 'href="../estudo.html#trilha"' in p


def test_prova_marca_provas_no_menu(tema):
    # Act
    build_ficha.build("exame", "Prova do módulo 1", '<div class="exam-score"><b>8/10</b></div>', str(tema), "", "#2f6bf0")
    # Assert
    assert 'data-ir="provas" aria-current="page"' in _ler(tema, "exames", "prova-do-modulo-1.html")


def test_sem_meta_sai_a_casca_enxuta_com_tema_e_cor_do_pedido(tmp_path):
    # Act
    build_ficha.build("explicar", "O que é X?", FRAG, str(tmp_path), "JavaScript", "#e0a24a")
    # Assert
    p = _ler(tmp_path, "explicacoes", "o-que-e-x.html")
    assert '<aside class="casca enxuta">' in p and 'class="c-m"' not in p
    assert "JavaScript" in p and "accent-base:#e0a24a;" in p


def test_duas_secoes_viram_o_indice_da_lateral(tmp_path):
    # Act
    build_ficha.build("explicar", "O que é X?", FRAG, str(tmp_path), "", "#2f6bf0")
    # Assert
    p = _ler(tmp_path, "explicacoes", "o-que-e-x.html")
    assert "Nesta página" in p and 'class="c-ix" href="#sec-1"' in p and 'class="c-ix" href="#sec-2"' in p


def test_reescrever_mantem_a_data_de_criacao(tmp_path):
    # Arrange
    (tmp_path / "explicacoes").mkdir()
    out = tmp_path / "explicacoes" / "o-que-e-x.html"
    out.write_text('<meta name="sb-ficha" content="{&quot;titulo&quot;: &quot;velho&quot;, &quot;criado&quot;: &quot;2026-03-01&quot;}">',
                   encoding="utf-8")
    # Act
    build_ficha.build("explicar", "O que é X?", FRAG, str(tmp_path), "", "#2f6bf0")
    # Assert
    assert build_ficha.ler_meta(out.read_text(encoding="utf-8"), str(out)) == {"titulo": "O que é X?", "criado": "2026-03-01"}


def test_nome_reescreve_o_mesmo_arquivo(tmp_path):
    # Act
    build_ficha.build("explicar", "O que é X?", FRAG, str(tmp_path), "", "#2f6bf0", nome="nome-antigo.html")
    # Assert
    assert sorted(os.listdir(tmp_path / "explicacoes")) == ["nome-antigo.html"]


def test_glossario_ganha_busca(tema):
    # Arrange
    (tema / "glossario.json").write_text(json.dumps([{"termo": "Ownership", "def": "Quem é o dono.", "topico": 1}]),
                                         encoding="utf-8")
    # Act
    build_ficha.build("glossario", "Glossário", build_ficha._glossario(str(tema)), str(tema), "", "#2f6bf0")
    # Assert
    p = _ler(tema, "glossario", "glossario.html")
    assert "data-glo-busca" in p and "Ownership" in p


def test_cli_no_tema_regera_o_painel_com_a_ficha_no_material(tema, tmp_path):
    # Arrange
    frag = tmp_path / "frag.html"
    frag.write_text(FRAG, encoding="utf-8")
    # Act
    subprocess.run([sys.executable, SCRIPT, "--kind", "explicar", "--title", "O que é X?", "--content", str(frag),
                    "--dir", str(tema)], check=True, capture_output=True)
    # Assert
    assert "explicacoes/o-que-e-x.html" in (tema / "estudo.html").read_text(encoding="utf-8")


def test_cli_com_meta_json_quebrado_grava_a_ficha_e_sai_sem_erro(tmp_path):
    # Arrange
    d = tmp_path / "inv"
    d.mkdir()
    (d / "meta.json").write_text("{quebrado", encoding="utf-8")
    frag = tmp_path / "frag.html"
    frag.write_text(FRAG, encoding="utf-8")
    # Act
    r = subprocess.run([sys.executable, SCRIPT, "--kind", "explicar", "--title", "X", "--content", str(frag),
                        "--dir", str(d)], capture_output=True, text=True)
    # Assert
    assert r.returncode == 0, r.stderr
    assert '<aside class="casca enxuta">' in _ler(d, "explicacoes", "x.html")


def test_ficha_com_marcador_sai_com_a_figura_e_aviso_no_stderr(tmp_path, capsys):
    # Arrange
    frag = ("<h3>A</h3><figure data-figura='{\"tipo\":\"fluxo\",\"nos\":[\"A\",\"B\"]}'></figure>"
            "<figure data-figura='{\"tipo\":\"pizza\"}'></figure>")
    # Act
    build_ficha.build("explicar", "Fluxo", frag, str(tmp_path), "", "#2f6bf0")
    # Assert
    p = _ler(tmp_path, "explicacoes", "fluxo.html")
    assert re.search(r'<figure class="fig"[^>]*><svg', p) and "figura inválida: tipo desconhecido: pizza" in p
    assert "figura: tipo desconhecido: pizza" in capsys.readouterr().err


def test_ficha_com_tabela_sai_no_cartao_com_o_nome_das_colunas(tmp_path):
    # Arrange
    frag = "<h3>A</h3><table><thead><tr><th>Letra</th></tr></thead><tbody><tr><td>A</td></tr></tbody></table>"
    # Act
    build_ficha.build("explicar", "Tabela", frag, str(tmp_path), "", "#2f6bf0")
    # Assert
    p = _ler(tmp_path, "explicacoes", "tabela.html")
    assert '<div class="tab"><table>' in p and '<td data-label="Letra">A</td>' in p and ".tab table{" in p
