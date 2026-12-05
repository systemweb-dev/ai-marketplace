import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from montar import atrasos, gerar_vtt, detectar_flash, montar
from voz import gerar


def video_com_flash(destino: Path, branco_s=1.2, preto_s=0.4, depois_s=4.0):
    subprocess.run(['ffmpeg', '-v', 'error', '-y',
        '-f', 'lavfi', '-i', f'color=white:s=640x360:d={branco_s}:r=25',
        '-f', 'lavfi', '-i', f'color=black:s=640x360:d={preto_s}:r=25',
        '-f', 'lavfi', '-i', f'color=gray:s=640x360:d={depois_s}:r=25',
        '-filter_complex', '[0][1][2]concat=n=3:v=1', '-c:v', 'libvpx', '-b:v', '1M', str(destino)], check=True)


def test_atraso_da_fala_e_o_inicio_do_passo_menos_o_fim_do_flash():
    tempos = {'t0_ms': 1000, 'flash_ms': 400, 'passos': [
        {'id': '01', 'capitulo': 0, 'inicio_ms': 1450, 'fim_ms': 3000},
        {'id': '02', 'capitulo': 0, 'inicio_ms': 3000, 'fim_ms': 5000}]}
    assert atrasos(tempos) == {'01': 0.05, '02': 1.6}


def test_vtt_tem_cabecalho_e_tempos_no_formato_certo():
    vtt = gerar_vtt([(0.05, 2.3, 'Abrimos o menu.'), (61.5, 63.0, 'Salvamos.')])
    assert vtt.startswith('WEBVTT\n\n')
    assert '00:00:00.050 --> 00:00:02.300\nAbrimos o menu.' in vtt
    assert '00:01:01.500 --> 00:01:03.000\nSalvamos.' in vtt


def test_detecta_o_flash_preto_depois_da_abertura_branca(tmp_path):
    video_com_flash(tmp_path / 'v.webm')
    assert abs(detectar_flash(tmp_path / 'v.webm') - 1.2) < 0.08


def test_montar_gera_mp4_com_video_audio_e_legenda(tmp_path):
    video_com_flash(tmp_path / 'video.webm')
    tempos = {'t0_ms': 500, 'flash_ms': 400, 'passos': [
        {'id': '01', 'capitulo': 0, 'inicio_ms': 950, 'fim_ms': 2500},
        {'id': '02', 'capitulo': 0, 'inicio_ms': 2500, 'fim_ms': 4400}]}
    d1 = gerar('fake', 'Abrimos o menu.', tmp_path / '01.wav', {})
    d2 = gerar('fake', 'Salvamos o cliente.', tmp_path / '02.wav', {})
    falas = {'01': (tmp_path / '01.wav', d1, 'Abrimos o menu.'), '02': (tmp_path / '02.wav', d2, 'Salvamos o cliente.')}
    montar(tmp_path, tempos, falas, tmp_path / 'demo')
    info = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json',
                                      str(tmp_path / 'demo.mp4')], capture_output=True, text=True).stdout)
    assert sorted(s['codec_name'] for s in info['streams']) == ['aac', 'h264', 'mov_text']
    assert abs(float(info['format']['duration']) - 3.5) < 0.3
    assert (tmp_path / 'demo.vtt').read_text().count('-->') == 2


def test_cortar_capitulos_gera_um_mp4_por_capitulo_com_cues_deslocados(tmp_path):
    from montar import cortar_capitulos
    video_com_flash(tmp_path / 'video.webm')
    tempos = {'t0_ms': 500, 'flash_ms': 400, 'passos': [
        {'id': '01', 'capitulo': 0, 'inicio_ms': 950, 'fim_ms': 2500},
        {'id': '02', 'capitulo': 1, 'inicio_ms': 2500, 'fim_ms': 4400}]}
    d1 = gerar('fake', 'Abrimos o menu.', tmp_path / '01.wav', {})
    d2 = gerar('fake', 'Salvamos o cliente.', tmp_path / '02.wav', {})
    falas = {'01': (tmp_path / '01.wav', d1, 'Abrimos o menu.'), '02': (tmp_path / '02.wav', d2, 'Salvamos o cliente.')}
    at = montar(tmp_path, tempos, falas, tmp_path / 'demo')
    cues = [(at[i], at[i] + falas[i][1], falas[i][2]) for i in falas]
    feitos = cortar_capitulos(tmp_path / 'demo.mp4', cues, [('01', 0.0, at['02']), ('02', at['02'], 3.5)], tmp_path)
    assert [p.name for p in feitos] == ['01.mp4', '02.mp4']
    assert (tmp_path / '02.vtt').read_text().split('\n')[2].startswith('00:00:00.000 -->')
