# tests/test_cena.py
import re

import pytest

import cena

COM_CHROME = pytest.mark.skipif(cena.CHROME is None, reason="sem Chrome na máquina")
SVG = '<svg viewBox="0 0 {} 120" xmlns="http://www.w3.org/2000/svg">{}</svg>'
BOA = SVG.format(300, '<rect x="10" y="10" width="200" height="50"/><text x="20" y="40" font-size="15">dentro da '
                      'caixa</text><text x="20" y="100" font-size="15">outra linha</text>')
# Casos que não podem reprovar: linhas do kit a 14 px, escondido, conteúdo de pattern.
BOAS = {
    "linhas do kit a 14 px": SVG.format(300, '<text x="20" y="40" class="rotulo">Garçom</text>'
                                             '<text x="20" y="54" class="sub">anota o pedido</text>'),
    "escondido e pattern": SVG.format(300, '<defs><pattern id="p" width="8" height="8"><rect width="900" height="4"/>'
                                           '</pattern></defs><text x="400" y="40" display="none">fora</text>'
                                           '<rect x="10" y="10" width="50" height="50" fill="url(#p)"/>'),
}
RUINS = {
    "sobrepõe": SVG.format(300, '<text x="20" y="40" font-size="15">primeiro texto</text>'
                                '<text x="60" y="44" font-size="15">segundo texto</text>'),
    "passa da caixa": SVG.format(300, '<rect x="10" y="10" width="80" height="50"/>'
                                      '<text x="20" y="40" font-size="15">texto comprido demais</text>'),
    "passa da caixa (círculo)": SVG.format(300, '<circle cx="40" cy="40" r="20"/>'
                                                '<text x="30" y="45" font-size="15">texto que sai do círculo</text>'),
    "fora da figura": SVG.format(300, '<text x="200" y="40" font-size="15">sai pela direita da figura</text>'),
    "letra pequena": SVG.format(900, '<text x="20" y="40" font-size="12">miúdo no celular</text>'),
    "letra pequena (sem ampliar)": SVG.format(200, '<text x="20" y="40" font-size="6">miúdo</text>'),
    "letra pequena (transform)": SVG.format(300, '<text x="20" y="40" font-size="15" transform="scale(.4)">miúdo</text>'),
}


@pytest.fixture(autouse=True)
def cache_isolado(tmp_path, monkeypatch):
    monkeypatch.setattr(cena, "CACHE", tmp_path / "cenas")


@COM_CHROME
@pytest.mark.parametrize("svg", [BOA, *BOAS.values()], ids=["boa", *BOAS])
def test_cena_boa_passa(svg):
    # Act / Assert
    assert cena.checar_svg(svg) == []


@COM_CHROME
@pytest.mark.parametrize("defeito", RUINS)
def test_cada_defeito_reprova_com_o_motivo(defeito):
    # Act
    motivos = cena.checar_svg(RUINS[defeito])
    # Assert
    assert motivos and any(defeito.split(" (")[0] in m for m in motivos), motivos


def _chrome_falso(monkeypatch, motivos=("x: sobrepõe",)):
    chamadas = []
    monkeypatch.setattr(cena, "CHROME", "chrome-falso")
    monkeypatch.setattr(cena, "_rodar_chrome", lambda pagina: chamadas.append(1) or (list(motivos), True))
    return chamadas


def test_checagem_guarda_o_resultado_por_hash(monkeypatch):
    # Arrange
    chamadas = _chrome_falso(monkeypatch)
    # Act
    primeiro, segundo = cena.checar_svg(BOA), cena.checar_svg(BOA)
    # Assert
    assert primeiro == segundo == ["x: sobrepõe"] and len(chamadas) == 1


def test_mudar_o_medidor_ou_o_kit_invalida_o_resultado_guardado(monkeypatch):
    # Arrange
    chamadas = _chrome_falso(monkeypatch)
    cena.checar_svg(BOA)
    # Act
    monkeypatch.setattr(cena, "MEDIR", cena.MEDIR + "//v2")
    cena.checar_svg(BOA)
    monkeypatch.setattr(cena.theme, "BLOCKS", cena.theme.BLOCKS + ".x{}")
    cena.checar_svg(BOA)
    # Assert
    assert len(chamadas) == 3


def test_sem_a_fonte_do_tema_o_resultado_nao_e_guardado(monkeypatch):
    # Arrange
    chamadas = []
    monkeypatch.setattr(cena, "CHROME", "chrome-falso")
    monkeypatch.setattr(cena, "_rodar_chrome", lambda pagina: chamadas.append(1) or ([], False))
    # Act
    cena.checar_svg(BOA), cena.checar_svg(BOA)
    # Assert
    assert len(chamadas) == 2


def test_resultado_guardado_ilegivel_e_refeito(monkeypatch):
    # Arrange
    chamadas = _chrome_falso(monkeypatch, motivos=())
    cena.checar_svg(BOA)
    (arquivo,) = cena.CACHE.glob("*.json")
    arquivo.write_text("[", encoding="utf-8")
    # Act
    motivos = cena.checar_svg(BOA)
    # Assert
    assert motivos == [] and len(chamadas) == 2 and arquivo.read_text(encoding="utf-8") == "[]"


def test_chrome_que_falha_reprova_a_cena_e_nao_guarda(monkeypatch):
    # Arrange
    monkeypatch.setattr(cena, "CHROME", "false")
    # Act
    motivos = cena.checar_svg(BOA)
    # Assert
    assert len(motivos) == 1 and motivos[0].startswith("checagem falhou: o Chrome não devolveu resultado")
    assert not cena.CACHE.exists()


def test_sem_chrome_nao_ha_checagem(monkeypatch):
    # Arrange
    monkeypatch.setattr(cena, "CHROME", None)
    # Act / Assert
    assert cena.checar_svg(BOA) is None


CENA = ('<figure data-cena data-legenda="Garçom &amp; cozinha"><svg viewBox="0 0 300 120">'
        '<marker id="minha"><path d="M0 0"/></marker>'
        '<use href="#ic-caixa" x="10" y="10" width="22" height="22" style="color:var(--r-dado)"/>'
        '<path d="M40 20H90" class="seta" marker-end="url(#ponta)"/>'
        '<path d="M40 40H90" marker-end="url(#minha)"/><text x="20" y="80" class="rotulo">ok</text></svg></figure>')


def _passa(svg):
    return []


def test_cena_injeta_so_o_kit_usado_e_poe_a_legenda():
    # Act
    avisos = []
    saida = cena.expandir(CENA, avisos, checar=_passa)
    # Assert
    assert avisos == [] and saida.startswith('<figure class="fig fig-cena"><svg')
    assert 'id="ic-caixa-c' in saida and "ic-carta" not in saida
    assert '<marker id="ponta-c' in saida and "ponta-in" not in saida
    assert 'role="img" aria-label="Garçom &amp; cozinha"' in saida and "<figcaption>Garçom &amp; cozinha</figcaption>" in saida
    assert 'width="300"' in saida


def test_ids_e_referencias_sao_unicos_entre_cenas():
    # Act
    saida = cena.expandir(CENA + CENA, [], checar=_passa)
    # Assert
    ids = re.findall(r' id="([^"]+)"', saida)
    assert len(ids) == len(set(ids)) == 6
    for svg in re.findall(r"<svg.*?</svg>", saida):
        assert set(re.findall(r'(?:url\(#|href="#)([^)"]+)', svg)) <= set(re.findall(r' id="([^"]+)"', svg))


def test_cena_reprovada_vira_aviso_e_nao_entra():
    # Act
    avisos = []
    saida = cena.expandir(CENA, avisos, checar=lambda svg: ['"ok": passa da caixa em (90,10)'])
    # Assert
    assert saida == '<div class="fig-erro">cena inválida: &quot;ok&quot;: passa da caixa em (90,10)</div>'
    assert avisos == ['cena inválida: "ok": passa da caixa em (90,10)']


def test_sem_checagem_a_cena_entra_com_aviso():
    # Act
    avisos = []
    saida = cena.expandir(CENA, avisos, checar=lambda svg: None)
    # Assert
    assert saida.startswith('<figure class="fig fig-cena">') and avisos == ["cena sem checagem (Chrome não encontrado)"]


def test_cor_literal_e_referencia_sem_definicao_avisam():
    # Arrange
    texto = ('<figure data-cena><svg viewBox="0 0 100 50"><rect x="1" y="1" width="9" height="9" fill="#ff0000"/>'
             '<use href="#ic-foguete" x="1" y="1"/></svg></figure>')
    # Act
    avisos = []
    cena.expandir(texto, avisos, checar=_passa)
    # Assert
    assert avisos == ["cor literal na cena (#ff0000): use as cores de papel, var(--r-in) e afins",
                      "referência sem definição na cena: #ic-foguete"]


def test_marcador_sem_viewbox_vira_erro():
    # Act
    avisos = []
    saida = cena.expandir('<figure data-cena><svg><text>x</text></svg></figure>', avisos, checar=_passa)
    # Assert
    assert saida.startswith('<div class="fig-erro">cena inválida: ') and avisos == ["cena inválida: o <svg> precisa de viewBox"]


def test_checagem_recebe_o_mesmo_svg_a_cada_build():
    # Arrange
    vistos = []
    # Act
    cena.expandir(CENA + CENA, [], checar=lambda svg: vistos.append(svg) or [])
    # Assert
    assert len(vistos) == 2 and vistos[0] == vistos[1]


def test_marcador_com_atributos_em_qualquer_ordem_e_aspas():
    # Arrange
    variantes = ["<figure data-legenda='Garçom' data-cena>", '<figure class="x" data-cena data-legenda="Garçom">']
    for abre in variantes:
        # Act
        avisos = []
        saida = cena.expandir(f'{abre}<svg viewBox="0 0 10 10"><text>a</text></svg></figure>', avisos, checar=_passa)
        # Assert
        assert avisos == [] and saida.startswith('<figure class="fig fig-cena">'), abre
        assert "<figcaption>Garçom</figcaption>" in saida


def test_cena_fora_do_formato_nao_engole_a_seguinte():
    # Arrange
    torta = '<figure data-cena><svg viewBox="0 0 10 10"></svg><figcaption>x</figcaption></figure>'
    # Act
    avisos = []
    saida = cena.expandir(torta + "<p>meio</p>" + CENA, avisos, checar=_passa)
    # Assert
    assert saida.startswith('<div class="fig-erro">cena inválida: dentro da &lt;figure data-cena&gt; vai só o')
    assert "<p>meio</p>" in saida and saida.count('<figure class="fig fig-cena">') == 1 and "<figure data-cena" not in saida


def test_marcador_sem_fechamento_avisa():
    # Act
    avisos = []
    cena.expandir('<figure data-cena><svg viewBox="0 0 10 10"></svg>', avisos, checar=_passa)
    # Assert
    assert avisos == ["cena inválida: <figure data-cena> sem </figure> ou com outra <figure> dentro"]


def test_referencias_com_aspas_simples_e_ids_com_ponto():
    # Arrange
    texto = ("<figure data-cena><svg viewBox='0 0 100 50'><use href='#ic-caixa' x='1' y='1'/>"
             '<linearGradient id="a.b"/><rect x="1" y="1" width="9" height="9" fill="url(\'#a.b\')"/></svg></figure>')
    # Act
    avisos = []
    saida = cena.expandir(texto + texto, avisos, checar=_passa)
    # Assert
    ids = re.findall(r' id="([^"]+)"', saida)
    assert avisos == [] and len(ids) == len(set(ids)) == 4 and saida.count("<symbol") == 2
    for svg in re.findall(r"<svg.*?</svg>", saida):
        assert set(re.findall(r"""(?:url\('#|href='#)([^)'"]+)""", svg)) <= set(re.findall(r' id="([^"]+)"', svg))


def test_abertura_do_svg_lida_por_atributo():
    # Arrange
    texto = ('<figure data-cena data-legenda="L"><svg role="presentation" aria-label="a > b"\nwidth="200" '
             'viewBox="0 0 300 120"><text>a</text></svg></figure>')
    # Act
    saida = cena.expandir(texto, [], checar=_passa)
    # Assert
    abre = re.match(r'<figure class="fig fig-cena">(<svg\b(?:[^>"]|"[^"]*")*>)', saida).group(1)
    assert abre.count("role=") == abre.count("aria-label=") == abre.count("width=") == 1
    assert 'aria-label="a > b"' in abre and 'xmlns="http://www.w3.org/2000/svg"' in abre
