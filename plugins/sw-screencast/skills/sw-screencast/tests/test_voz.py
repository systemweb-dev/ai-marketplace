import subprocess, sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from voz import gerar, duracao, VozIndisponivel


def test_motor_fake_gera_wav_com_duracao_proporcional_ao_texto(tmp_path):
    curto = gerar('fake', 'Abrimos o menu.', tmp_path / 'a.wav', {})
    longo = gerar('fake', 'Abrimos o menu e preenchemos o nome, o CNPJ e o e-mail do cliente.', tmp_path / 'b.wav', {})
    assert abs(duracao(tmp_path / 'a.wav') - curto) < 0.05
    assert longo > curto * 2
    canais = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'a:0', '-show_entries',
                             'stream=channels,sample_rate', '-of', 'csv=p=0', str(tmp_path / 'a.wav')],
                            capture_output=True, text=True).stdout.strip()
    assert canais == '24000,1'


def test_motor_fake_tem_duracao_minima_de_um_segundo(tmp_path):
    assert gerar('fake', 'Ok.', tmp_path / 'c.wav', {}) >= 1.0


def test_motor_desconhecido_avisa_quais_existem(tmp_path):
    with pytest.raises(VozIndisponivel, match='fake'):
        gerar('robo', 'x', tmp_path / 'd.wav', {})


def test_piper_ausente_aponta_o_pip_install(tmp_path, monkeypatch):
    import voz
    monkeypatch.setattr(voz.Path, 'home', lambda: tmp_path)
    monkeypatch.setattr(voz.shutil, 'which', lambda nome: None)
    with pytest.raises(VozIndisponivel, match='venv/bin/pip install piper-tts'):
        gerar('piper', 'x', tmp_path / 'e.wav', {'modelo': str(tmp_path / 'v.onnx')})


def test_chatterbox_sem_gpu_avisa_que_vai_para_a_cpu(tmp_path, monkeypatch, capsys):
    import types
    import voz
    pedidos = []

    class Parar(Exception):
        pass

    class Modelo:
        @staticmethod
        def from_pretrained(device):
            pedidos.append(device)
            raise Parar
    torch = types.SimpleNamespace(cuda=types.SimpleNamespace(is_available=lambda: False))
    mtl = types.SimpleNamespace(ChatterboxMultilingualTTS=Modelo)
    for nome, mod in {'torch': torch, 'torchaudio': types.SimpleNamespace(), 'chatterbox': types.SimpleNamespace(),
                      'chatterbox.mtl_tts': mtl}.items():
        monkeypatch.setitem(sys.modules, nome, mod)
    monkeypatch.setattr(voz, '_CHATTERBOX', None)
    monkeypatch.setenv('HF_HOME', str(tmp_path / 'hf'))
    amostra = tmp_path / 'amostra.wav'
    amostra.write_text('')
    with pytest.raises(Parar):
        gerar('chatterbox', 'x', tmp_path / 'f.wav', {'amostra': str(amostra)})
    assert pedidos == ['cpu']
    assert 'aviso: sem GPU, a voz clonada vai rodar na CPU (bem mais lenta)' in capsys.readouterr().err


def test_dividir_frases_da_a_pausa_pela_pontuacao():
    from voz import dividir_frases
    assert dividir_frases('Clica em Novo. Coloca o nome... e salva! Viu?') == [
        ('Clica em Novo.', 0.35), ('Coloca o nome...', 0.15), ('e salva!', 0.45), ('Viu?', 0.0)]


def test_dividir_frases_nao_quebra_numero_nem_rota():
    from voz import dividir_frases
    assert dividir_frases('Versão 1.5 em /clientes') == [('Versão 1.5 em /clientes', 0.0)]


def test_dividir_frases_junta_frases_seguidas_ate_o_limite_e_pausa_pela_ultima():
    from voz import dividir_frases
    texto = 'Clica em Novo. Coloca o nome e salva! Pronto, ele aparece na lista de clientes do sistema.'

    blocos = dividir_frases(texto, pausa_ponto=0.2, juntar=40)

    assert blocos == [('Clica em Novo. Coloca o nome e salva!', 0.3),
                      ('Pronto, ele aparece na lista de clientes do sistema.', 0.0)]


def test_dividir_frases_frase_maior_que_o_limite_fica_sozinha():
    from voz import dividir_frases
    longa = 'Esta frase sozinha já passa do limite de junção.'

    assert dividir_frases(f'Oi. {longa} Tchau.', pausa_ponto=0.5, juntar=20) == [
        ('Oi.', 0.5), (longa, 0.5), ('Tchau.', 0.0)]


def test_gerar_fala_junta_as_frases_conforme_as_opcoes(tmp_path, monkeypatch):
    import voz
    textos = []

    def gerar(motor, texto, saida, opcoes):
        textos.append(texto)
        import subprocess
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=duration=0.5',
                        '-ac', '1', '-ar', '24000', str(saida)], check=True)
        return 0.5
    monkeypatch.setattr(voz, 'gerar', gerar)

    voz.gerar_fala('edge-tts', 'Clica. Salva. Pronto.', tmp_path / 'f.wav', {'pausa_ponto': 0.2, 'juntar': 100})

    assert textos == ['Clica. Salva. Pronto.']

def test_gerar_fala_junta_as_frases_com_pausa(tmp_path, monkeypatch):
    import voz
    def falso(motor, texto, saida, opcoes):
        import subprocess
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=frequency=440:duration=1',
                        '-ac', '1', '-ar', '24000', str(saida)], check=True)
        return 1.0
    monkeypatch.setattr(voz, 'gerar', falso)
    segundos = voz.gerar_fala('edge-tts', 'Um. Dois!', tmp_path / 'f.wav', {})
    assert 2.3 < segundos < 2.5   # 1 s + 0,35 s de pausa + 1 s


def test_gerar_fala_guarda_80_ms_de_respiro_no_fim_de_cada_frase(tmp_path, monkeypatch):
    import voz
    def com_silencio(motor, texto, saida, opcoes):
        import subprocess
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=frequency=440:duration=1',
                        '-af', 'apad=pad_dur=0.5', '-ac', '1', '-ar', '24000', str(saida)], check=True)
        return 1.5
    monkeypatch.setattr(voz, 'gerar', com_silencio)

    segundos = voz.gerar_fala('edge-tts', 'Um. Dois!', tmp_path / 'f.wav', {})

    assert 2.45 < segundos < 2.60   # (1 s + 0,08 s) + 0,35 s de pausa + (1 s + 0,08 s); sem respiro dá ~2,35


def test_clonada_sem_ritmo_explicito_sai_a_1_15():
    from voz import ajustes_clonada
    assert ajustes_clonada({})['ritmo'] == 1.15
    assert ajustes_clonada({'ritmo': 1.12})['ritmo'] == 1.12   # config.yml antigo continua mandando
