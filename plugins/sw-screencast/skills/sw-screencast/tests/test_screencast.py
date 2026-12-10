import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from screencast import preparar, ler_env, host_permitido, carregar_config, ConfigInvalida


def test_preparar_cria_config_e_poe_docs_demos_no_gitignore_sem_duplicar(tmp_path):
    (tmp_path / '.gitignore').write_text('vendor/\n')
    preparar(tmp_path)
    preparar(tmp_path)
    assert (tmp_path / 'docs/demos/config.yml').exists()
    assert (tmp_path / '.gitignore').read_text().count('docs/demos/') == 1


def test_ler_env_devolve_so_as_variaveis_pedidas(tmp_path):
    (tmp_path / '.env').write_text('DEMO_USER=demo@exemplo.com\nDEMO_PASS="s3gr3do"\nDB_PASS=nao\n# x=y\n')
    assert ler_env(tmp_path, ['DEMO_USER', 'DEMO_PASS']) == {'DEMO_USER': 'demo@exemplo.com', 'DEMO_PASS': 's3gr3do'}


def test_ler_env_acusa_variavel_ausente_sem_mostrar_valores(tmp_path):
    (tmp_path / '.env').write_text('DEMO_USER=demo\n')
    with pytest.raises(ConfigInvalida, match='DEMO_PASS') as e:
        ler_env(tmp_path, ['DEMO_USER', 'DEMO_PASS'])
    assert 'demo' not in str(e.value).replace('DEMO_', '')


@pytest.mark.parametrize('url,ok', [
    ('http://localhost:8080/x', True), ('http://127.0.0.1:3000', True),
    ('https://homolog.exemplo.com/login', True), ('https://app.exemplo.com', False),
    ('file:///tmp/fixture/index.html', True)])
def test_host_permitido_so_libera_local_e_os_declarados(url, ok):
    assert host_permitido(url, ['homolog.exemplo.com']) is ok


def test_config_sem_alvo_url_e_recusada(tmp_path):
    (tmp_path / 'docs/demos').mkdir(parents=True)
    (tmp_path / 'docs/demos/config.yml').write_text('voz: { motor: fake }\n')
    with pytest.raises(ConfigInvalida, match='alvo.url'):
        carregar_config(tmp_path)


def test_sessao_salva_tem_prioridade_e_nao_refaz_login(tmp_path):
    from screencast import sessao
    cfg = {'alvo': {'url': 'http://localhost:8080', 'login': {'usuario_env': 'U', 'senha_env': 'S'}}}
    salvo = tmp_path / 'docs/demos/.auth/localhost.json'
    salvo.parent.mkdir(parents=True)
    salvo.write_text('{"cookies": [], "origins": []}')
    assert sessao(tmp_path, cfg) == salvo


def test_sem_login_e_sem_sessao_grava_sem_storage_state(tmp_path):
    from screencast import sessao
    assert sessao(tmp_path, {'alvo': {'url': 'http://localhost:8080'}}) is None


def test_escolher_voz_aplica_o_preset_por_cima_do_config():
    from screencast import escolher_voz
    cfg = {'motor': 'edge-tts', 'nome': 'pt-BR-AntonioNeural', 'amostra': '~/x.wav'}
    assert escolher_voz(cfg, None) == cfg
    assert escolher_voz(cfg, 'thalita')['nome'] == 'pt-BR-ThalitaMultilingualNeural'
    calmo = escolher_voz(cfg, 'antonio-calmo')
    assert (calmo['nome'], calmo['velocidade'], calmo['tom']) == ('pt-BR-AntonioNeural', '-8%', '-2Hz')
    clonada = escolher_voz(cfg, 'clonada')
    assert (clonada['motor'], clonada['amostra']) == ('chatterbox', '~/x.wav')


def test_ritmo_ajusta_velocidade_e_tom_da_voz_escolhida():
    from screencast import escolher_voz
    cfg = {'motor': 'edge-tts', 'nome': 'pt-BR-FranciscaNeural', 'amostra': '~/x.wav'}
    agil = escolher_voz(cfg, 'francisca', 'agil')
    assert (agil['velocidade'], agil['tom']) == ('+8%', '+2Hz')
    normal = escolher_voz(cfg, 'antonio', 'normal')
    assert normal['velocidade'] == '+0%' and 'tom' not in normal
    assert [escolher_voz(cfg, 'clonada', r)['ritmo'] for r in ('lento', 'normal', 'agil')] == [1.03, 1.15, 1.25]
    assert escolher_voz(cfg, 'thalita', 'agil')['velocidade'] == '+7%'
    assert escolher_voz(cfg, 'francisca') == {**escolher_voz(cfg, 'francisca', 'lento')}


def test_ritmo_desconhecido_e_recusado():
    from screencast import escolher_voz
    with pytest.raises(ConfigInvalida, match='lento'):
        escolher_voz({'motor': 'edge-tts'}, 'francisca', 'rapidinho')


def test_escolher_voz_recusa_preset_desconhecido():
    from screencast import escolher_voz
    with pytest.raises(ConfigInvalida, match='thalita'):
        escolher_voz({'motor': 'edge-tts'}, 'robo')


def test_resolver_estilo_comando_vence_roteiro_que_vence_o_publico():
    from screencast import resolver_estilo
    assert resolver_estilo(None, None, 'interno') == 'conversa'
    assert resolver_estilo(None, None, 'cliente') == 'tutorial'
    assert resolver_estilo(None, None, 'apresentacao') == 'apresentacao'
    assert resolver_estilo(None, 'direto', 'cliente') == 'direto'
    assert resolver_estilo('tutorial', 'direto', 'interno') == 'tutorial'


def test_estilo_define_pausa_juncao_ritmo_e_emocao_da_clonada():
    from screencast import voz_da_demo
    cfg = {'voz': {'motor': 'edge-tts', 'amostra': '~/x.wav'}}

    clonada = voz_da_demo(cfg, 'clonada', None, 'conversa')
    francisca = voz_da_demo(cfg, 'francisca', None, 'tutorial')

    assert (clonada['ritmo'], clonada['emocao'], clonada['pausa_ponto'], clonada['juntar']) == (1.15, 0.45, 0.2, 130)
    assert (francisca['velocidade'], francisca['pausa_ponto'], francisca['juntar']) == ('-5%', 0.5, 0)
    assert 'emocao' not in francisca


def test_estilo_vence_o_preset_mas_perde_para_o_config_e_para_o_ritmo_pedido():
    from screencast import voz_da_demo
    cfg_escrito = {'voz': {'motor': 'chatterbox', 'ritmo': 1.1, 'emocao': 0.4}}

    preset = voz_da_demo({'voz': {'motor': 'edge-tts'}}, 'francisca', None, 'direto')
    escrito = voz_da_demo(cfg_escrito, None, None, 'apresentacao')
    pedido = voz_da_demo(cfg_escrito, None, 'lento', 'apresentacao')

    assert preset['velocidade'] == '+8%'
    assert (escrito['ritmo'], escrito['emocao'], escrito['pausa_ponto']) == (1.1, 0.4, 0.3)
    assert pedido['ritmo'] == 1.03


def test_estilo_desconhecido_e_recusado_com_a_lista():
    from screencast import voz_da_demo
    with pytest.raises(ConfigInvalida, match='conversa, tutorial, apresentacao, direto'):
        voz_da_demo({'voz': {'motor': 'edge-tts'}}, None, None, 'poetico')

import subprocess
import screencast


def test_voz_clonada_escolhida_na_hora_mantem_o_ajuste_fino_do_config():
    from screencast import voz_da_demo
    cfg = {'voz': {'motor': 'chatterbox', 'amostra': 'a.wav', 'cfg': 0.3, 'emocao': 0.4, 'ritmo': 1.1}}

    voz = voz_da_demo(cfg, 'clonada', None, 'apresentacao')

    assert (voz['cfg'], voz['emocao'], voz['ritmo'], voz['amostra']) == (0.3, 0.4, 1.1, 'a.wav')
    assert voz['pausa_ponto'] == 0.3


def test_tom_escrito_sozinho_nao_bloqueia_a_velocidade_do_estilo():
    from screencast import voz_da_demo
    cfg = {'voz': {'motor': 'edge-tts', 'nome': 'pt-BR-FranciscaNeural', 'tom': '+1Hz'}}

    voz = voz_da_demo(cfg, None, None, 'tutorial')

    assert (voz['velocidade'], voz['tom']) == ('-5%', '+1Hz')

class Registro:
    def __init__(self, codigo=1):
        self.chamadas, self.codigo = [], codigo

    def __call__(self, cmd, *a, **k):
        self.chamadas.append(cmd)
        return subprocess.CompletedProcess(cmd, self.codigo)


def test_preparar_instala_o_que_falta_mesmo_com_o_venv_ja_criado(tmp_path, monkeypatch):
    cache = tmp_path / 'cache'
    (cache / 'venv/bin').mkdir(parents=True)
    (cache / 'venv/bin/python').write_text('')
    (cache / 'node/node_modules/playwright').mkdir(parents=True)
    monkeypatch.setattr(screencast, 'CACHE', cache)
    monkeypatch.setattr(screencast, 'NODE_MODULES', cache / 'node/node_modules')
    reg = Registro(codigo=1)
    monkeypatch.setattr(screencast.subprocess, 'run', reg)
    preparar(tmp_path / 'proj')
    assert not any('venv' in c for c in reg.chamadas if c[:2] == [sys.executable, '-m'])
    pip = [c for c in reg.chamadas if c[0].endswith('pip')]
    assert len(pip) == 1 and {'edge-tts', 'pytest', 'pyyaml'} <= set(pip[0])


def projeto(tmp_path, url='http://localhost:8080', extra=''):
    (tmp_path / 'docs/demos/demo').mkdir(parents=True)
    (tmp_path / 'docs/demos/config.yml').write_text(f'alvo:\n  url: {url}\n{extra}voz: {{ motor: fake }}\n'
                                                    'antes_de_gravar: "touch seed-rodou"\n')
    roteiro = tmp_path / 'docs/demos/demo/roteiro.yml'
    roteiro.write_text('titulo: X\npassos: [ { fala: "a", acao: { clicar: "#a" } } ]\n')
    (tmp_path / '.env').write_text('U=demo\nS=s3gr3do\n')
    return roteiro


LOGIN = '  login: { url: /login, campos: { usuario: "#u", senha: "#s", entrar: "#e" }, usuario_env: U, senha_env: S }\n'


def test_login_que_continua_na_tela_de_login_falha_sem_deixar_sessao(tmp_path, monkeypatch):
    projeto(tmp_path, extra=LOGIN)
    cfg = carregar_config(tmp_path)
    destino = screencast.sessao_path(tmp_path, cfg)

    def node_falso(cmd, *a, **k):
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text('{}')
        return subprocess.CompletedProcess(cmd, 2)
    monkeypatch.setattr(screencast.subprocess, 'run', node_falso)
    with pytest.raises(ConfigInvalida, match='login falhou: continua na tela de login'):
        screencast.login(tmp_path, cfg)
    assert not destino.exists()


def test_login_recusa_host_fora_da_lista_antes_de_abrir_o_browser(tmp_path, monkeypatch):
    reg = Registro()
    monkeypatch.setattr(screencast.subprocess, 'run', reg)
    projeto(tmp_path, url='https://app.exemplo.com', extra=LOGIN)
    with pytest.raises(ConfigInvalida, match='nao esta em localhost nem em alvo.hosts_permitidos'):
        screencast.login(tmp_path, carregar_config(tmp_path))
    projeto_ok = tmp_path / 'b'
    projeto(projeto_ok, extra=LOGIN.replace('url: /login', 'url: "https://sso.exemplo.com/login"'))
    with pytest.raises(ConfigInvalida, match='sso.exemplo.com/login nao esta em localhost'):
        screencast.login(projeto_ok, carregar_config(projeto_ok))
    assert reg.chamadas == []


def test_login_apaga_o_plano_com_a_senha_mesmo_se_o_node_falhar_antes(tmp_path, monkeypatch):
    projeto(tmp_path, extra=LOGIN)
    vistos = []

    def node_quebrado(cmd, *a, **k):
        vistos.append(Path(cmd[-1]).read_text())
        return subprocess.CompletedProcess(cmd, 1)
    monkeypatch.setattr(screencast.subprocess, 'run', node_quebrado)
    with pytest.raises(ConfigInvalida):
        screencast.login(tmp_path, carregar_config(tmp_path))
    assert 's3gr3do' in vistos[0]
    assert not list((tmp_path / 'docs/demos/.tmp').glob('*.json'))


@pytest.mark.parametrize('comando', ['gravar', 'ensaiar'])
def test_host_proibido_para_antes_da_voz_e_do_seed(tmp_path, monkeypatch, comando):
    roteiro = projeto(tmp_path, url='https://app.exemplo.com')
    vozes, reg = [], Registro(codigo=0)
    monkeypatch.setattr(screencast, 'gerar_voz', lambda *a, **k: vozes.append(a) or 1.0)
    monkeypatch.setattr(screencast.subprocess, 'run', reg)
    with pytest.raises(ConfigInvalida, match='hosts_permitidos'):
        getattr(screencast, comando)(tmp_path, roteiro)
    assert vozes == [] and reg.chamadas == []


def test_plano_leva_os_hosts_permitidos_com_os_locais(tmp_path):
    roteiro = projeto(tmp_path, extra='  hosts_permitidos: [homolog.exemplo.com]\n')
    cfg = carregar_config(tmp_path)
    plano = screencast._plano_base(tmp_path, cfg, screencast.carregar(roteiro), 'ensaio', tmp_path, {})
    assert set(plano['hosts_permitidos']) == {'localhost', '127.0.0.1', '::1', 'homolog.exemplo.com'}


def gravacao_falsa(monkeypatch, codigo=0):
    monkeypatch.setattr(screencast, 'gerar_voz', lambda motor, texto, saida, opcoes: saida.write_bytes(b'x') and 1.0)
    monkeypatch.setattr('storyboard.duracao', lambda wav: 1.0)
    monkeypatch.setattr(screencast, 'montar_demo', lambda *a, **k: None)

    def node(script, plano, dir_plano):
        dir_plano.mkdir(parents=True, exist_ok=True)
        (dir_plano / 'gravar.json').write_text(str(dir_plano))
        if codigo == 0:
            (dir_plano / 'tempos.json').write_text('{"passos": [{"id": "01", "inicio_ms": 0, "fim_ms": 1000}]}')
            (dir_plano / 'tela.json').write_text('{"client_width": 1920, "largura": 1920}')
        return codigo
    monkeypatch.setattr(screencast, '_node', node)


def test_gravar_com_sucesso_apaga_o_tmp_que_tem_caminhos_da_maquina(tmp_path, monkeypatch):
    roteiro = projeto(tmp_path)
    gravacao_falsa(monkeypatch)
    screencast.gravar(tmp_path, roteiro)
    assert not (roteiro.parent / '.tmp').exists()
    screencast.gravar(tmp_path, roteiro, manter_tmp=True)
    assert (roteiro.parent / '.tmp/tempos.json').exists()


def test_gravar_que_falha_mantem_o_tmp_para_remontar(tmp_path, monkeypatch):
    roteiro = projeto(tmp_path)
    gravacao_falsa(monkeypatch, codigo=2)
    (roteiro.parent / '.tmp').mkdir()
    with pytest.raises(screencast.GravacaoFalhou):
        screencast.gravar(tmp_path, roteiro)
    assert (roteiro.parent / '.tmp/gravar.json').exists()


def test_main_sem_erro_json_explica_em_vez_de_estourar(tmp_path, monkeypatch, capsys):
    roteiro = projeto(tmp_path)
    gravacao_falsa(monkeypatch, codigo=1)
    assert screencast.main(['gravar', '--raiz', str(tmp_path), '--roteiro', str(roteiro)]) == 2
    assert 'a gravacao falhou sem relatorio: veja a saida acima' in capsys.readouterr().err


@pytest.mark.parametrize('erro', [__import__('voz').VozIndisponivel('sem edge-tts'), __import__('roteiro').RoteiroInvalido('sem edge-tts')])
def test_main_trata_voz_e_roteiro_com_mensagem_e_codigo_2(tmp_path, monkeypatch, capsys, erro):
    roteiro = projeto(tmp_path)

    def explode(*a, **k):
        raise erro
    monkeypatch.setattr(screencast, 'gravar', explode)
    assert screencast.main(['gravar', '--raiz', str(tmp_path), '--roteiro', str(roteiro)]) == 2
    assert 'erro: sem edge-tts' in capsys.readouterr().err


@pytest.mark.parametrize('comando', ['ensaiar', 'gravar', 'montar', 'documentar'])
def test_main_exige_roteiro(comando, capsys):
    with pytest.raises(SystemExit):
        screencast.main([comando])
    assert f'--roteiro e obrigatorio para {comando}' in capsys.readouterr().err


def _demo_storyboard(tmp_path, monkeypatch, gerar):
    import json
    import screencast
    raiz = tmp_path
    (raiz / 'docs/demos').mkdir(parents=True)
    (raiz / 'docs/demos/config.yml').write_text('alvo: { url: "http://127.0.0.1:9" }\nvoz: { motor: fake }\n', encoding='utf-8')
    demo = raiz / 'docs/demos/d'; demo.mkdir()
    (demo / 'roteiro.yml').write_text('titulo: T\npassos:\n  - { fala: "Abrimos.", acao: { clicar: "#a" } }\n'
                                      '  - { fala: "Salvamos.", acao: { clicar: "#b" } }\n', encoding='utf-8')

    def ensaio_falso(r, p):
        ens = p.parent / '.tmp/ensaio'; ens.mkdir(parents=True, exist_ok=True)
        (ens / 'tempos.json').write_text(json.dumps({'passos': [{'id': '01', 'inicio_ms': 0, 'fim_ms': 400},
                                                                {'id': '02', 'inicio_ms': 400, 'fim_ms': 5400}]}))
        return 0
    monkeypatch.setattr(screencast, 'ensaiar', ensaio_falso)
    monkeypatch.setattr(screencast, 'gerar_voz', gerar)
    monkeypatch.setattr(screencast, 'gerar_pngs', lambda demo, r, ritmo, rot, **k: [demo / 'storyboard-01.png'])
    return screencast, raiz, demo


def test_storyboard_grava_ritmo_com_alerta_e_reaproveita_voz(tmp_path, monkeypatch):
    import json
    chamadas = []

    def gerar(motor, texto, saida, opcoes):
        chamadas.append(texto)
        saida.parent.mkdir(parents=True, exist_ok=True); saida.write_bytes(b'x')
        return 1.0
    sc, raiz, demo = _demo_storyboard(tmp_path, monkeypatch, gerar)
    monkeypatch.setattr('storyboard.duracao', lambda wav: 1.0)

    sc.storyboard(raiz, demo / 'roteiro.yml')
    sc.storyboard(raiz, demo / 'roteiro.yml')

    ritmo = json.loads((demo / 'ritmo.json').read_text())
    assert [r['alerta'] for r in ritmo] == [None, 'silencio']
    assert chamadas == ['Abrimos.', 'Salvamos.']
    assert len(list((demo / '.vozes').glob('*.wav'))) == 2


def test_storyboard_sem_voz_estima_pelo_texto_e_avisa(tmp_path, monkeypatch, capsys):
    import json
    from voz import VozIndisponivel

    def gerar(motor, texto, saida, opcoes):
        raise VozIndisponivel('edge-tts falhou (sem internet?)')
    sc, raiz, demo = _demo_storyboard(tmp_path, monkeypatch, gerar)

    sc.storyboard(raiz, demo / 'roteiro.yml')

    ritmo = json.loads((demo / 'ritmo.json').read_text())
    assert all(r['estimado'] for r in ritmo)
    assert ritmo[0]['fala_s'] == round(len('Abrimos.') / 14, 2)
    assert 'estimados pelo texto' in capsys.readouterr().err


def test_storyboard_para_se_o_ensaio_quebra(tmp_path, monkeypatch):
    sc, raiz, demo = _demo_storyboard(tmp_path, monkeypatch, lambda *a: 1.0)
    monkeypatch.setattr(sc, 'ensaiar', lambda r, p: 2)
    with pytest.raises(sc.GravacaoFalhou, match='ensaio quebrou'):
        sc.storyboard(raiz, demo / 'roteiro.yml')


def test_storyboard_manda_para_a_voz_o_texto_falado_e_avisa_voz_multilingue(tmp_path, monkeypatch, capsys):
    textos = []

    def gerar(motor, texto, saida, opcoes):
        textos.append(texto)
        saida.parent.mkdir(parents=True, exist_ok=True); saida.write_bytes(b'x')
        return 1.0
    sc, raiz, demo = _demo_storyboard(tmp_path, monkeypatch, gerar)
    (demo / 'roteiro.yml').write_text('titulo: T\npassos:\n  - { fala: "Digite o CNPJ.", acao: { clicar: "#a" } }\n'
                                      '  - { fala: "Salvamos.", acao: { clicar: "#b" } }\n', encoding='utf-8')

    sc.storyboard(raiz, demo / 'roteiro.yml', 'thalita')

    assert textos == ['Digite o cê ene pê jota.', 'Salvamos.']
    assert 'multilingue' in capsys.readouterr().err


def test_config_inicial_usa_voz_so_pt_br():
    import screencast
    assert 'pt-BR-FranciscaNeural' in screencast.CONFIG_INICIAL


def test_documentar_sem_guia_nao_gera_guia_nem_pdf_e_registra_a_demo(tmp_path, monkeypatch):
    import json
    import screencast
    demo = tmp_path / 'docs/demos/funcionalidades/clientes/x'
    (demo / '.tmp').mkdir(parents=True)
    (demo / '.tmp/atrasos.json').write_text(json.dumps({'01': 0.4}))
    (demo / 'demo.mp4').write_bytes(b'x')
    (demo / 'roteiro.yml').write_text('titulo: X\npassos:\n  - { fala: "a", acao: { clicar: "#a" } }\n', encoding='utf-8')
    chamadas = []
    monkeypatch.setattr(screencast, 'gerar_guia', lambda *a: chamadas.append('guia'))
    monkeypatch.setattr(screencast, 'gerar_pdf', lambda *a: chamadas.append('pdf'))

    screencast.documentar_demo(demo / 'roteiro.yml', guia=False)

    assert chamadas == []
    dados = json.loads((tmp_path / 'docs/demos/demos.json').read_text(encoding='utf-8'))
    assert dados[0]['caminho'] == 'funcionalidades/clientes/x'
    assert 'clientes/x/demo.mp4' in (tmp_path / 'docs/demos/index.html').read_text(encoding='utf-8')


def _demo_documentar(tmp_path):
    import json
    demo = tmp_path / 'docs/demos/funcionalidades/clientes/x'
    (demo / '.tmp').mkdir(parents=True)
    (demo / '.tmp/atrasos.json').write_text(json.dumps({'01': 0.4}))
    (demo / 'demo.mp4').write_bytes(b'x')
    (demo / 'roteiro.yml').write_text('titulo: X\npassos:\n  - { fala: "a", acao: { clicar: "#a" } }\n', encoding='utf-8')
    return demo


def test_documentar_com_manifesto_corrompido_para_sem_index_na_pasta_do_modulo(tmp_path, monkeypatch, capsys):
    demo = _demo_documentar(tmp_path)
    (tmp_path / 'docs/demos/demos.json').write_text('{', encoding='utf-8')

    with pytest.raises(screencast.ManifestoCorrompido):
        screencast.documentar_demo(demo / 'roteiro.yml', guia=False)
    assert not (demo.parent / 'index.html').exists()
    assert screencast.main(['documentar', '--raiz', str(tmp_path), '--roteiro', str(demo / 'roteiro.yml'),
                            '--sem-guia']) == 1
    assert 'demos.json está corrompido: corrija ou apague' in capsys.readouterr().err


def test_documentar_le_a_entrega_sem_guia_gravada_pelo_gravar(tmp_path, monkeypatch):
    demo = _demo_documentar(tmp_path)
    (demo / '.tmp/entrega.json').write_text('{"guia": false}')
    chamadas = []
    monkeypatch.setattr(screencast, 'gerar_guia', lambda *a: chamadas.append('guia'))
    monkeypatch.setattr(screencast, 'gerar_pdf', lambda *a: chamadas.append('pdf'))

    screencast.documentar_demo(demo / 'roteiro.yml')

    assert chamadas == []


@pytest.mark.parametrize('comando', ['montar', 'documentar'])
def test_main_repassa_sem_guia_para_montar_e_documentar(tmp_path, monkeypatch, comando):
    vistos = []
    alvo = 'montar_demo' if comando == 'montar' else 'documentar_demo'
    monkeypatch.setattr(screencast, alvo, lambda p, *a, **k: vistos.append(k.get('guia')) or p.parent)
    roteiro = tmp_path / 'docs/demos/d/roteiro.yml'
    screencast.main([comando, '--raiz', str(tmp_path), '--roteiro', str(roteiro), '--sem-guia'])
    screencast.main([comando, '--raiz', str(tmp_path), '--roteiro', str(roteiro)])
    assert vistos == [False, None]


def test_gravar_sem_guia_deixa_a_entrega_no_tmp(tmp_path, monkeypatch):
    import json
    roteiro = projeto(tmp_path)
    gravacao_falsa(monkeypatch)
    screencast.gravar(tmp_path, roteiro, manter_tmp=True, guia=False)
    assert json.loads((roteiro.parent / '.tmp/entrega.json').read_text()) == {'guia': False}


def test_gravar_depois_do_storyboard_nao_gera_voz_de_novo(tmp_path, monkeypatch):
    chamadas = []

    def gerar(motor, texto, saida, opcoes):
        chamadas.append(texto)
        saida.parent.mkdir(parents=True, exist_ok=True); saida.write_bytes(b'x')
        return 1.0
    sc, raiz, demo = _demo_storyboard(tmp_path, monkeypatch, gerar)
    gravacao_falsa(monkeypatch)
    monkeypatch.setattr(sc, 'gerar_voz', gerar)

    sc.storyboard(raiz, demo / 'roteiro.yml')
    antes = list(chamadas)
    sc.gravar(raiz, demo / 'roteiro.yml')

    assert antes == ['Abrimos.', 'Salvamos.']
    assert chamadas == antes


def test_glossario_do_projeto_chega_na_voz_e_linha_invalida_para_com_o_numero(tmp_path, monkeypatch):
    textos = []

    def gerar(motor, texto, saida, opcoes):
        textos.append(texto)
        saida.parent.mkdir(parents=True, exist_ok=True); saida.write_bytes(b'x')
        return 1.0
    sc, raiz, demo = _demo_storyboard(tmp_path, monkeypatch, gerar)
    (demo / 'roteiro.yml').write_text('titulo: T\npassos:\n  - { fala: "Abra o ZQX.", acao: { clicar: "#a" } }\n'
                                      '  - { fala: "Salvamos.", acao: { clicar: "#b" } }\n', encoding='utf-8')
    (raiz / 'docs/demos/pronuncia.yml').write_text('ZQX: zéquis\n', encoding='utf-8')

    sc.storyboard(raiz, demo / 'roteiro.yml')

    assert textos[0] == 'Abra o zéquis.'
    (raiz / 'docs/demos/pronuncia.yml').write_text('ZQX: zéquis\nquebrada\n', encoding='utf-8')
    with pytest.raises(sc.ConfigInvalida, match='pronuncia.yml.*linha 2'):
        sc.carregar_glossario(raiz)


def test_acrescentar_glossario_so_anexa_e_valida_antes(tmp_path):
    from screencast import acrescentar_glossario, carregar_glossario
    arq = tmp_path / 'docs/demos/pronuncia.yml'
    arq.parent.mkdir(parents=True)
    arq.write_text('# meus termos\nZQX: zéquis', encoding='utf-8')

    acrescentar_glossario(tmp_path, ['XKQ: xiquê'])

    assert arq.read_text(encoding='utf-8') == '# meus termos\nZQX: zéquis\nXKQ: xiquê\n'
    with pytest.raises(ConfigInvalida):
        acrescentar_glossario(tmp_path, ['sem separador'])
    assert carregar_glossario(tmp_path) == {'ZQX': 'zéquis', 'XKQ': 'xiquê'}


def test_sem_glossario_o_projeto_segue_com_dicionario_vazio(tmp_path):
    from screencast import carregar_glossario
    assert carregar_glossario(tmp_path) == {}


def test_comando_termos_mostra_como_sai_hoje_e_grava_o_aprovado(tmp_path, capsys):
    from screencast import main
    demo = tmp_path / 'docs/demos/d'; demo.mkdir(parents=True)
    (tmp_path / 'docs/demos/config.yml').write_text('alvo: { url: "http://127.0.0.1:9" }\nvoz: { motor: fake }\n')
    (demo / 'roteiro.yml').write_text('titulo: T\npassos:\n  - { fala: "Abra o XKQ e o ZQX.", acao: { clicar: "#a" } }\n',
                                      encoding='utf-8')
    (tmp_path / 'docs/demos/pronuncia.yml').write_text('ZQX: zéquis\n', encoding='utf-8')

    assert main(['termos', '--raiz', str(tmp_path), '--roteiro', str(demo / 'roteiro.yml')]) == 0
    assert capsys.readouterr().out.strip() == 'XKQ → xis cá quê (silaba)'

    assert main(['termos', '--raiz', str(tmp_path), '--roteiro', str(demo / 'roteiro.yml'),
                 '--adicionar', 'XKQ: xiquê']) == 0
    assert (tmp_path / 'docs/demos/pronuncia.yml').read_text(encoding='utf-8') == 'ZQX: zéquis\nXKQ: xiquê\n'
    assert 'nenhum termo novo' in capsys.readouterr().out


def test_ouvir_passa_pelo_glossario_e_entrega_mp3(tmp_path, monkeypatch, capsys):
    import screencast
    textos = []

    def gerar(motor, texto, saida, opcoes):
        textos.append(texto)
        import subprocess
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=duration=1',
                        '-ac', '1', '-ar', '24000', str(saida)], check=True)
        return 1.0
    (tmp_path / 'docs/demos').mkdir(parents=True)
    (tmp_path / 'docs/demos/config.yml').write_text('alvo: { url: "http://127.0.0.1:9" }\nvoz: { motor: fake }\n')
    (tmp_path / 'docs/demos/pronuncia.yml').write_text('ZQX: zéquis\n', encoding='utf-8')
    monkeypatch.setattr(screencast, 'gerar_voz', gerar)

    assert screencast.main(['ouvir', '--raiz', str(tmp_path), '--frase', 'Abra o ZQX.']) == 0

    mp3 = tmp_path / 'docs/demos/.ouvir/ouvir-config-conversa-normal.mp3'
    assert textos == ['Abra o zéquis.']
    assert mp3.stat().st_size > 0 and capsys.readouterr().out.strip() == 'docs/demos/.ouvir/ouvir-config-conversa-normal.mp3'


def test_ouvir_cada_voz_e_ritmo_ganha_o_proprio_mp3(tmp_path, monkeypatch, capsys):
    import screencast
    def gerar(motor, texto, saida, opcoes):
        import subprocess
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=duration=1',
                        '-ac', '1', '-ar', '24000', str(saida)], check=True)
        return 1.0
    (tmp_path / 'docs/demos').mkdir(parents=True)
    (tmp_path / 'docs/demos/config.yml').write_text('alvo: { url: "http://127.0.0.1:9" }\nvoz: { motor: fake }\n')
    monkeypatch.setattr(screencast, 'gerar_voz', gerar)

    a = screencast.ouvir(tmp_path, 'Oi.', 'francisca', 'agil')
    b = screencast.ouvir(tmp_path, 'Oi.', 'antonio', 'lento')

    assert (a.name, b.name) == ('ouvir-francisca-conversa-agil.mp3', 'ouvir-antonio-conversa-lento.mp3')
    assert a.exists() and b.exists()


def test_ouvir_sem_estilo_usa_o_publico_padrao_e_cada_estilo_tem_seu_mp3(tmp_path, monkeypatch):
    import screencast
    opcoes = []

    def gerar(motor, texto, saida, op):
        opcoes.append(op)
        import subprocess
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=duration=1',
                        '-ac', '1', '-ar', '24000', str(saida)], check=True)
        return 1.0
    (tmp_path / 'docs/demos').mkdir(parents=True)
    (tmp_path / 'docs/demos/config.yml').write_text('alvo: { url: "http://127.0.0.1:9" }\n'
                                                     'publico_padrao: cliente\nvoz: { motor: fake }\n')
    monkeypatch.setattr(screencast, 'gerar_voz', gerar)

    padrao = screencast.ouvir(tmp_path, 'Oi.')
    direto = screencast.ouvir(tmp_path, 'Oi.', estilo='direto')

    assert (padrao.name, direto.name) == ('ouvir-config-tutorial-lento.mp3', 'ouvir-config-direto-agil.mp3')
    assert [o['pausa_ponto'] for o in opcoes] == [0.5, 0.25]


def test_ouvir_com_ritmo_escrito_no_config_nomeia_o_mp3_pelo_config(tmp_path, monkeypatch):
    import screencast

    def gerar(motor, texto, saida, op):
        import subprocess
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=duration=1',
                        '-ac', '1', '-ar', '24000', str(saida)], check=True)
        return 1.0
    (tmp_path / 'docs/demos').mkdir(parents=True)
    (tmp_path / 'docs/demos/config.yml').write_text('alvo: { url: "http://127.0.0.1:9" }\n'
                                                     'voz: { motor: chatterbox, ritmo: 1.1 }\n')
    monkeypatch.setattr(screencast, 'gerar_voz', gerar)

    mp3 = screencast.ouvir(tmp_path, 'Oi.', estilo='apresentacao')

    assert mp3.name == 'ouvir-config-apresentacao-config.mp3'

def test_storyboard_usa_o_estilo_do_roteiro_e_o_comando_passa_por_cima(tmp_path, monkeypatch):
    opcoes = []

    def gerar(motor, texto, saida, op):
        opcoes.append(op)
        saida.parent.mkdir(parents=True, exist_ok=True); saida.write_bytes(b'x')
        return 1.0
    sc, raiz, demo = _demo_storyboard(tmp_path, monkeypatch, gerar)
    monkeypatch.setattr('storyboard.duracao', lambda wav: 1.0)
    roteiro = demo / 'roteiro.yml'
    roteiro.write_text('estilo: tutorial\n' + roteiro.read_text(encoding='utf-8'), encoding='utf-8')

    sc.storyboard(raiz, roteiro)
    sc.storyboard(raiz, roteiro, estilo='direto')

    assert [o['pausa_ponto'] for o in opcoes] == [0.5, 0.5, 0.25, 0.25]

def test_termos_olha_a_frase_inteira_e_nao_lista_o_que_outra_regra_ja_fala_certo(tmp_path, capsys):
    from screencast import main
    demo = tmp_path / 'docs/demos/d'; demo.mkdir(parents=True)
    (tmp_path / 'docs/demos/config.yml').write_text('alvo: { url: "http://127.0.0.1:9" }\nvoz: { motor: fake }\n')
    (demo / 'roteiro.yml').write_text('titulo: T\npassos:\n'
                                      '  - { fala: "No Capítulo IV abra o XKQ no Painel BI e clique em OK.", acao: { clicar: "#a" } }\n',
                                      encoding='utf-8')
    (tmp_path / 'docs/demos/pronuncia.yml').write_text('Painel BI: painel bê i\n', encoding='utf-8')

    assert main(['termos', '--raiz', str(tmp_path), '--roteiro', str(demo / 'roteiro.yml')]) == 0

    assert capsys.readouterr().out.strip().splitlines() == ['XKQ → xis cá quê (silaba)', 'OK → OK (igual)']


def test_storyboard_recusa_estilo_errado_antes_de_ensaiar(tmp_path, monkeypatch):
    sc, raiz, demo = _demo_storyboard(tmp_path, monkeypatch, lambda *a: 1.0)
    ensaios = []
    monkeypatch.setattr(sc, 'ensaiar', lambda r, p: ensaios.append(p) or 0)
    roteiro = demo / 'roteiro.yml'
    roteiro.write_text('estilo: poetico\n' + roteiro.read_text(encoding='utf-8'), encoding='utf-8')

    with pytest.raises(sc.ConfigInvalida, match='poetico'):
        sc.storyboard(raiz, roteiro)
    assert ensaios == []

def test_storyboard_entrega_as_trocas_de_cada_passo_para_a_faixa(tmp_path, monkeypatch):
    def gerar(motor, texto, saida, opcoes):
        saida.parent.mkdir(parents=True, exist_ok=True); saida.write_bytes(b'x')
        return 1.0
    sc, raiz, demo = _demo_storyboard(tmp_path, monkeypatch, gerar)
    (demo / 'roteiro.yml').write_text('titulo: T\npassos:\n  - { fala: "Abra o ZQX.", acao: { clicar: "#a" } }\n'
                                      '  - { fala: "Salvamos.", acao: { clicar: "#b" } }\n', encoding='utf-8')
    (raiz / 'docs/demos/pronuncia.yml').write_text('ZQX: zéquis\n', encoding='utf-8')
    recebido = {}
    monkeypatch.setattr(sc, 'gerar_pngs', lambda demo, r, ritmo, rot, trocas=None: recebido.update(trocas or {}) or [])

    sc.storyboard(raiz, demo / 'roteiro.yml')

    assert recebido == {'01': [{'termo': 'ZQX', 'dito': 'zéquis', 'origem': 'glossario'}], '02': []}
