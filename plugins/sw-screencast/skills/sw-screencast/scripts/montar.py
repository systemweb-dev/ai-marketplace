"""Junta vídeo e falas: corta no flash T0, mistura o áudio e embute a legenda."""
from __future__ import annotations

import re
import subprocess
from pathlib import Path


def detectar_flash(video: Path) -> float:
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', str(video), '-vf', 'blackdetect=d=0.2:pix_th=0.05',
                        '-an', '-f', 'null', '-'], capture_output=True, text=True)
    achado = re.search(r'black_start:([0-9.]+)', r.stderr)
    if not achado:
        raise RuntimeError('flash T0 nao encontrado no video')
    return float(achado.group(1))


def atrasos(tempos: dict) -> dict[str, float]:
    fim_flash_node = (tempos['t0_ms'] + tempos['flash_ms']) / 1000
    return {p['id']: round(p['inicio_ms'] / 1000 - fim_flash_node, 3) for p in tempos['passos']}


def _ts(s: float) -> str:
    ms = round(s * 1000)
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    seg, ms = divmod(ms, 1000)
    return f'{h:02d}:{m:02d}:{seg:02d}.{ms:03d}'


def gerar_vtt(cues: list[tuple[float, float, str]]) -> str:
    blocos = [f'{_ts(a)} --> {_ts(b)}\n{texto}' for a, b, texto in cues]
    return 'WEBVTT\n\n' + '\n\n'.join(blocos) + '\n'


def montar(dir_tmp: Path, tempos: dict, falas: dict, saida: Path) -> dict[str, float]:
    video = Path(dir_tmp) / 'video.webm'
    flash = detectar_flash(video)
    corte = flash + tempos['flash_ms'] / 1000
    at = atrasos(tempos)
    ultimo = tempos['passos'][-1]
    total = ultimo['fim_ms'] / 1000 - (tempos['t0_ms'] + tempos['flash_ms']) / 1000
    cues = [(at[i], at[i] + dur, texto) for i, (_, dur, texto) in falas.items()]
    vtt = Path(f'{saida}.vtt')
    vtt.write_text(gerar_vtt(cues), encoding='utf-8')
    entradas, filtros = ['-ss', f'{corte:.3f}', '-t', f'{total:.3f}', '-i', str(video)], []
    for n, (i, (wav, _, _)) in enumerate(falas.items(), start=1):
        entradas += ['-i', str(wav)]
        ms = max(0, round(at[i] * 1000))
        filtros.append(f'[{n}:a]adelay={ms}|{ms}[a{n}]')
    k = len(falas)
    mix = ''.join(f'[a{n}]' for n in range(1, k + 1)) + f'amix=inputs={k}:normalize=0:duration=longest[aud]'
    entradas += ['-i', str(vtt)]
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *entradas, '-filter_complex', ';'.join(filtros + [mix]),
                    '-map', '0:v', '-map', '[aud]', '-map', f'{k + 1}:s', '-c:v', 'libx264', '-crf', '20',
                    '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-c:s', 'mov_text', '-metadata:s:s:0', 'language=por',
                    '-t', f'{total:.3f}', f'{saida}.mp4'], check=True)
    return at


def cortar_capitulos(mp4: Path, cues: list[tuple[float, float, str]], limites: list[tuple[str, float, float]],
                     dir_saida: Path) -> list[Path]:
    feitos = []
    for nome, ini, fim in limites:
        base = Path(dir_saida) / nome
        locais = [(a - ini, b - ini, t) for a, b, t in cues if ini <= a < fim]
        Path(f'{base}.vtt').write_text(gerar_vtt(locais), encoding='utf-8')
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', f'{ini:.3f}', '-to', f'{fim:.3f}', '-i', str(mp4),
                        '-i', f'{base}.vtt', '-map', '0:v', '-map', '0:a', '-map', '1:s', '-c:v', 'libx264',
                        '-crf', '20', '-c:a', 'aac', '-c:s', 'mov_text', f'{base}.mp4'], check=True)
        feitos.append(Path(f'{base}.mp4'))
    return feitos
