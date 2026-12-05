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


def test_escolher_voz_recusa_preset_desconhecido():
    from screencast import escolher_voz
    with pytest.raises(ConfigInvalida, match='thalita'):
        escolher_voz({'motor': 'edge-tts'}, 'robo')


import subprocess
import screencast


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
    monkeypatch.setattr(screencast, 'gerar_voz', lambda *a, **k: 1.0)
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
