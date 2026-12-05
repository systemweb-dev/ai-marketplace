import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from roteiro import Roteiro, Capitulo, Passo
from documentar import gerar_guia, gerar_indice


def demo(tmp_path):
    d = tmp_path / '2026-12-04-cadastro'
    (d / 'passos').mkdir(parents=True)
    (d / 'demo.vtt').write_text('WEBVTT\n\n00:00:00.000 --> 00:00:01.000\nAbrimos o menu.\n')
    r = Roteiro('Cadastro de cliente', 'interno', [], [Capitulo('Cadastro', [
        Passo('01', 'Abrimos o menu.', {'clicar': '#m'}), Passo('02', 'Salvamos <já>.', {'clicar': '#s'})])])
    return d, r


def test_guia_lista_cada_passo_com_print_relativo_e_fala_escapada(tmp_path):
    d, r = demo(tmp_path)
    html = gerar_guia(d, r, {'01': 0.0, '02': 2.5}, []).read_text()
    assert 'src="passos/01.png"' in html and 'src="passos/02.png"' in html
    assert 'Salvamos &lt;já&gt;.' in html
    assert 'data-t="2.5"' in html
    assert str(tmp_path) not in html


def test_guia_embute_a_legenda_e_nao_aponta_para_arquivo_vtt(tmp_path):
    d, r = demo(tmp_path)
    html = gerar_guia(d, r, {'01': 0.0, '02': 2.5}, []).read_text()
    assert '<script type="text/vtt" id="legenda">WEBVTT' in html
    assert 'src="demo.vtt"' not in html


def test_indice_lista_as_demos_mais_recentes_primeiro(tmp_path):
    for nome in ['2026-12-01-login', '2026-12-04-cadastro']:
        (tmp_path / nome).mkdir()
        (tmp_path / nome / 'guia.html').write_text(f'<title>{nome}</title>')
    html = gerar_indice(tmp_path).read_text()
    assert html.index('2026-12-04-cadastro') < html.index('2026-12-01-login')
    assert 'href="2026-12-04-cadastro/guia.html"' in html
