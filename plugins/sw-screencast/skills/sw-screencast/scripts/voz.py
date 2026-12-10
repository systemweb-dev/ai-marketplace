"""Gera a fala de um passo. Um adaptador por motor, mesma interface."""
from __future__ import annotations

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

MOTORES = ('edge-tts', 'piper', 'chatterbox', 'fake')
_TAXA = '24000'
AMOSTRA_PADRAO = Path.home() / '.config/sw-screencast/voz/amostra.wav'


class VozIndisponivel(Exception):
    pass


def duracao(arquivo: Path) -> float:
    saida = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
                            '-of', 'csv=p=0', str(arquivo)], capture_output=True, text=True, check=True)
    return float(saida.stdout.strip())


def caminho_amostra(opcoes: dict) -> Path:
    return Path(opcoes.get('amostra') or AMOSTRA_PADRAO).expanduser()


def _para_wav(origem: Path, saida: Path, filtro: str = '') -> None:
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(origem), *(['-af', filtro] if filtro else []),
                    '-ac', '1', '-ar', _TAXA, str(saida)], check=True)


def _fake(texto: str, saida: Path, opcoes: dict) -> None:
    segundos = max(1.0, round(len(texto) * 0.06, 2))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i',
                    f'sine=frequency=440:duration={segundos}', '-ac', '1', '-ar', _TAXA, str(saida)], check=True)


def _executavel(nome: str, instalar: str = 'screencast.py preparar') -> str:
    venv_bin = Path.home() / '.cache/sw-screencast/venv/bin' / nome
    caminho = str(venv_bin) if venv_bin.exists() else shutil.which(nome)
    if not caminho:
        raise VozIndisponivel(f'{nome} nao esta instalado; rode: {instalar}')
    return caminho


def _edge(texto: str, saida: Path, opcoes: dict) -> None:
    with tempfile.TemporaryDirectory() as tmp:
        mp3 = Path(tmp) / 'f.mp3'
        ajustes = [f'--rate={opcoes["velocidade"]}'] if opcoes.get('velocidade') else []
        ajustes += [f'--pitch={opcoes["tom"]}'] if opcoes.get('tom') else []
        r = subprocess.run([_executavel('edge-tts'), '--voice', opcoes.get('nome', 'pt-BR-AntonioNeural'), *ajustes,
                            '--text', texto, '--write-media', str(mp3)], capture_output=True, text=True)
        if r.returncode != 0:
            raise VozIndisponivel(f'edge-tts falhou (sem internet?): {r.stderr.strip()[-200:]}')
        _para_wav(mp3, saida)


def _piper(texto: str, saida: Path, opcoes: dict) -> None:
    modelo = opcoes.get('modelo')
    if not modelo:
        raise VozIndisponivel('piper precisa de voz.modelo (.onnx) no config.yml')
    with tempfile.TemporaryDirectory() as tmp:
        bruto = Path(tmp) / 'f.wav'
        piper = _executavel('piper', '~/.cache/sw-screencast/venv/bin/pip install piper-tts')
        subprocess.run([piper, '--model', str(Path(modelo).expanduser()), '--output_file', str(bruto)],
                       input=texto, text=True, check=True, capture_output=True)
        _para_wav(bruto, saida)


_CHATTERBOX = None

# Ajuste escolhido de ouvido pelo dono: cfg e emocao baixos seguem mais a amostra (menos sotaque do
# modelo, que puxa para o portugues europeu); o ritmo acelera depois, sem mudar o tom (atempo).
CLONADA_PADRAO = {'cfg': 0.25, 'emocao': 0.35, 'ritmo': 1.15}


def ajustes_clonada(opcoes: dict) -> dict:
    return {k: float(opcoes.get(k, v)) for k, v in CLONADA_PADRAO.items()}


def _chatterbox(texto: str, saida: Path, opcoes: dict) -> None:
    global _CHATTERBOX
    import os
    os.environ.setdefault('HF_HOME', str(Path.home() / '.cache/sw-screencast/hf'))   # cache do HF do sistema pode ser do root
    try:
        import torch
        import torchaudio
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
    except ImportError as e:
        raise VozIndisponivel('chatterbox nao instalado; rode: screencast.py preparar --voz-clonada') from e
    amostra = caminho_amostra(opcoes)
    if not amostra.exists():
        raise VozIndisponivel(f'amostra da voz nao encontrada em {amostra}')
    if _CHATTERBOX is None:
        gpu = torch.cuda.is_available()
        if not gpu:
            print('aviso: sem GPU, a voz clonada vai rodar na CPU (bem mais lenta)', file=sys.stderr)
        _CHATTERBOX = ChatterboxMultilingualTTS.from_pretrained(device='cuda' if gpu else 'cpu')
    aj = ajustes_clonada(opcoes)
    wav = _CHATTERBOX.generate(texto, language_id='pt', audio_prompt_path=str(amostra),
                               cfg_weight=aj['cfg'], exaggeration=aj['emocao'])
    with tempfile.TemporaryDirectory() as tmp:
        bruto = Path(tmp) / 'f.wav'
        torchaudio.save(str(bruto), wav, _CHATTERBOX.sr)
        _para_wav(bruto, saida, f"atempo={aj['ritmo']}" if aj['ritmo'] != 1 else '')


_ADAPTADORES = {'fake': _fake, 'edge-tts': _edge, 'piper': _piper, 'chatterbox': _chatterbox}


def dividir_frases(texto: str, pausa_ponto: float = 0.35, juntar: int = 0) -> list[tuple[str, float]]:
    """Quebra a fala em blocos, cada um com a pausa que vem depois dele (o último, 0). Com `juntar`,
    frases seguidas viram um bloco só enquanto couberem nesse tanto de caracteres: a voz faz a pausa
    de dentro sozinha e soa menos picotada. A pausa do bloco vem da pontuação da última frase."""
    import re
    pedacos = [p.strip() for p in re.findall(r'.+?(?:\.\.\.|…|[.!?]+)(?=\s|$)|.+$', texto.strip()) if p.strip()]
    blocos = []
    for f in pedacos:
        if juntar and blocos and len(blocos[-1]) + 1 + len(f) <= juntar:
            blocos[-1] += ' ' + f
        else:
            blocos.append(f)
    pausas = {'...': 0.15, '.': pausa_ponto, '!': pausa_ponto + 0.1, '?': pausa_ponto + 0.1}
    saida = []
    for i, b in enumerate(blocos):
        fim = '...' if b.endswith(('...', '…')) else b[-1]
        saida.append((b, 0.0 if i == len(blocos) - 1 else round(pausas.get(fim, 0.25), 2)))
    return saida


def gerar_fala(motor: str, texto: str, saida: Path, opcoes: dict) -> float:
    """Gera a fala em blocos de frases: corta o silêncio que cada motor deixa nas pontas, junta com a pausa
    da pontuação e iguala o volume (loudnorm), para todas as falas soarem da mesma sessão."""
    frases = dividir_frases(texto, float(opcoes.get('pausa_ponto', 0.35)), int(opcoes.get('juntar', 0)))
    if motor == 'fake' or not frases:
        return gerar(motor, texto, saida, opcoes)
    saida = Path(saida)
    with tempfile.TemporaryDirectory() as tmp:
        entradas, filtro, seq = [], '', ''
        for i, (frase, pausa) in enumerate(frases):
            p = Path(tmp) / f'{i}.wav'
            gerar(motor, frase, p, opcoes)
            entradas += ['-i', str(p)]
            corte = 'silenceremove=start_periods=1:start_threshold=-45dB'
            # no fim da frase guarda 80 ms do próprio áudio: a emenda respira em vez de cortar no osso
            filtro += f'[{i}]{corte},areverse,{corte}:start_silence=0.08,areverse[f{i}];'
            seq += f'[f{i}]'
            if pausa:
                filtro += f'aevalsrc=0:d={pausa}:s={_TAXA}[s{i}];'
                seq += f'[s{i}]'
        n = seq.count('[')
        saida.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', *entradas, '-filter_complex',
                        f'{filtro}{seq}concat=n={n}:v=0:a=1,loudnorm=I=-16:TP=-1.5[o]', '-map', '[o]',
                        '-ac', '1', '-ar', _TAXA, str(saida)], check=True)
    return duracao(saida)


def gerar(motor: str, texto: str, saida: Path, opcoes: dict) -> float:
    if motor not in _ADAPTADORES:
        raise VozIndisponivel(f'motor {motor} desconhecido; use um de: {", ".join(MOTORES)}')
    saida = Path(saida)
    saida.parent.mkdir(parents=True, exist_ok=True)
    _ADAPTADORES[motor](texto, saida, opcoes)
    return duracao(saida)
