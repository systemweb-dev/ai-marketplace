import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from catalogo import pasta_demo, registrar, raiz_demos  # noqa: E402
from documentar import gerar_indice  # noqa: E402
from roteiro import Roteiro, Capitulo, Passo  # noqa: E402


def _roteiro(titulo):
    return Roteiro(titulo, 'interno', [], [Capitulo(titulo, [
        Passo('01', 'a', {'abrir': '/clientes'}), Passo('02', 'b', {'clicar': '#salvar'}),
        Passo('03', 'c', {'abrir': '/pedidos/novo'})])])


def _demo(pasta: Path, titulo: str) -> Path:
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / 'guia.html').write_text(f'<title>{titulo}</title>', encoding='utf-8')
    return pasta


def test_pasta_demo_separa_fluxo_funcionalidade_e_atualizacao(tmp_path):
    func = pasta_demo(tmp_path, 'funcionalidade', 'cadastro-de-cliente', modulo='clientes')

    assert pasta_demo(tmp_path, 'fluxo-completo', 'jornada') == tmp_path / 'docs/demos/fluxo-completo/jornada'
    assert func == tmp_path / 'docs/demos/funcionalidades/clientes/cadastro-de-cliente'
    assert pasta_demo(tmp_path, 'atualizacao', 'campo-cnpj', de=func, hoje='2027-01-10') == \
        func / 'atualizacoes/2027-01-10-campo-cnpj'
    assert func.is_dir()


def test_pasta_demo_recusa_funcionalidade_sem_modulo_e_tipo_desconhecido(tmp_path):
    with pytest.raises(ValueError, match='modulo'):
        pasta_demo(tmp_path, 'funcionalidade', 'x')
    with pytest.raises(ValueError, match='tipo'):
        pasta_demo(tmp_path, 'outro', 'x')


def test_registrar_grava_tipo_modulo_e_rotas_e_atualiza_sem_duplicar(tmp_path):
    func = _demo(pasta_demo(tmp_path, 'funcionalidade', 'cadastro', modulo='clientes'), 'Cadastro')

    registrar(func, _roteiro('Cadastro'), hoje='2026-12-05')
    registrar(func, _roteiro('Cadastro de cliente'), hoje='2026-12-06')

    dados = json.loads((tmp_path / 'docs/demos/demos.json').read_text(encoding='utf-8'))
    assert dados == [{'caminho': 'funcionalidades/clientes/cadastro', 'tipo': 'funcionalidade',
                      'modulo': 'clientes', 'titulo': 'Cadastro de cliente',
                      'rotas': ['/clientes', '/pedidos/novo'], 'gravado_em': '2026-12-06', 'de': None}]


def test_galeria_agrupa_fluxo_modulos_atualizacoes_e_antigas(tmp_path):
    func = _demo(pasta_demo(tmp_path, 'funcionalidade', 'cadastro', modulo='clientes'), 'Cadastro')
    atu = _demo(pasta_demo(tmp_path, 'atualizacao', 'campo-cnpj', de=func, hoje='2027-01-10'), 'Campo CNPJ')
    jor = _demo(pasta_demo(tmp_path, 'fluxo-completo', 'jornada'), 'Jornada')
    _demo(tmp_path / 'docs/demos/2026-12-04-antiga', 'Antiga')
    for d, t in ((func, 'Cadastro'), (atu, 'Campo CNPJ'), (jor, 'Jornada')):
        registrar(d, _roteiro(t), hoje='2027-01-10')

    html = gerar_indice(raiz_demos(func)).read_text(encoding='utf-8')

    assert html.index('Fluxo completo') < html.index('Jornada') < html.index('Funcionalidades')
    assert 'clientes' in html and 'funcionalidades/clientes/cadastro/guia.html' in html
    assert 'funcionalidades/clientes/cadastro/atualizacoes/2027-01-10-campo-cnpj/guia.html' in html
    assert html.index('Cadastro') < html.index('Campo CNPJ')
    assert 'Sem categoria' in html and '2026-12-04-antiga/guia.html' in html


def test_galeria_liga_para_o_video_quando_a_demo_nao_tem_guia(tmp_path):
    func = pasta_demo(tmp_path, 'funcionalidade', 'so-video', modulo='clientes')
    (func / 'demo.mp4').write_bytes(b'x')
    registrar(func, _roteiro('Só vídeo'), hoje='2027-01-10')

    html = gerar_indice(raiz_demos(func)).read_text(encoding='utf-8')

    assert 'funcionalidades/clientes/so-video/demo.mp4' in html
    assert 'so-video/guia.html' not in html


def test_demo_antiga_regravada_continua_em_sem_categoria(tmp_path):
    antiga = _demo(tmp_path / 'docs/demos/2026-12-04-antiga', 'Antiga')

    item = registrar(antiga, _roteiro('Antiga'), hoje='2027-01-10')

    assert item['tipo'] is None
    assert not (tmp_path / 'docs/demos/demos.json').exists()
    html = gerar_indice(raiz_demos(antiga)).read_text(encoding='utf-8')
    assert html.index('Sem categoria') < html.index('2026-12-04-antiga/guia.html')


def test_manifesto_com_tipo_desconhecido_vai_para_sem_categoria(tmp_path):
    antiga = _demo(tmp_path / 'docs/demos/2026-12-04-antiga', 'Antiga')
    (tmp_path / 'docs/demos/demos.json').write_text(json.dumps([
        {'caminho': '2026-12-04-antiga', 'tipo': None, 'modulo': None, 'titulo': 'Antiga',
         'rotas': [], 'gravado_em': '2027-01-10', 'de': None}]), encoding='utf-8')

    html = gerar_indice(raiz_demos(antiga)).read_text(encoding='utf-8')

    assert html.index('Sem categoria') < html.index('2026-12-04-antiga/guia.html')


def test_atualizacao_de_fluxo_completo_aparece_sob_o_fluxo(tmp_path):
    jor = _demo(pasta_demo(tmp_path, 'fluxo-completo', 'jornada'), 'Jornada')
    atu = _demo(pasta_demo(tmp_path, 'atualizacao', 'novo-passo', de=jor, hoje='2027-01-10'), 'Novo passo')
    for d, t in ((jor, 'Jornada'), (atu, 'Novo passo')):
        registrar(d, _roteiro(t), hoje='2027-01-10')

    html = gerar_indice(raiz_demos(jor)).read_text(encoding='utf-8')

    sub = html.index('<ul class="atualizacoes">')
    assert html.index('Jornada') < sub < html.index('fluxo-completo/jornada/atualizacoes/2027-01-10-novo-passo/guia.html')
    assert 'Sem categoria' not in html


def test_atualizacao_sem_pai_na_galeria_vai_para_sem_categoria(tmp_path):
    func = pasta_demo(tmp_path, 'funcionalidade', 'cadastro', modulo='clientes')
    atu = _demo(pasta_demo(tmp_path, 'atualizacao', 'campo-cnpj', de=func, hoje='2027-01-10'), 'Campo CNPJ')
    registrar(atu, _roteiro('Campo CNPJ'), hoje='2027-01-10')

    html = gerar_indice(raiz_demos(atu)).read_text(encoding='utf-8')

    assert html.index('Sem categoria') < html.index('2027-01-10-campo-cnpj/guia.html')


def test_titulo_da_demo_antiga_nao_e_escapado_duas_vezes(tmp_path):
    antiga = _demo(tmp_path / 'docs/demos/2026-12-04-antiga', 'Clientes &amp; Pedidos')

    html = gerar_indice(raiz_demos(antiga)).read_text(encoding='utf-8')

    assert 'Clientes &amp; Pedidos' in html
    assert '&amp;amp;' not in html


def test_raiz_demos_fora_de_docs_demos_levanta_excecao_propria(tmp_path):
    from catalogo import ForaDeDemos
    with pytest.raises(ForaDeDemos):
        raiz_demos(tmp_path / 'outra')


def test_manifesto_corrompido_da_erro_claro(tmp_path):
    from catalogo import ManifestoCorrompido
    func = _demo(pasta_demo(tmp_path, 'funcionalidade', 'cadastro', modulo='clientes'), 'Cadastro')
    (tmp_path / 'docs/demos/demos.json').write_text('{', encoding='utf-8')

    with pytest.raises(ManifestoCorrompido, match='docs/demos/demos.json está corrompido: corrija ou apague'):
        registrar(func, _roteiro('Cadastro'))
    with pytest.raises(ManifestoCorrompido):
        gerar_indice(raiz_demos(func))
