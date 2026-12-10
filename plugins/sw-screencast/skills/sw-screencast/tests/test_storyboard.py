import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from storyboard import chave_voz, voz_em_cache, alerta, estimar, calcular_ritmo, paginas  # noqa: E402

VOZ = {'motor': 'edge-tts', 'nome': 'pt-BR-ThalitaMultilingualNeural'}


def _wav(caminho: Path, segundos: float) -> float:
    caminho.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(caminho), 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
        w.writeframes(b'\0\0' * int(24000 * segundos))
    return segundos


def test_chave_muda_com_a_fala_e_com_a_voz_e_se_repete_para_o_mesmo_par():
    assert chave_voz(VOZ, 'Salvamos.') == chave_voz(dict(VOZ), 'Salvamos.')
    assert chave_voz(VOZ, 'Salvamos.') != chave_voz(VOZ, 'Salvamos o cliente.')
    assert chave_voz(VOZ, 'Salvamos.') != chave_voz({**VOZ, 'velocidade': '-5%'}, 'Salvamos.')


def test_chave_muda_com_a_pausa_e_com_a_juncao_do_estilo():
    base = chave_voz(VOZ, 'Salvamos.')

    outra_pausa = chave_voz({**VOZ, 'pausa_ponto': 0.2}, 'Salvamos.')
    outra_juncao = chave_voz({**VOZ, 'juntar': 130}, 'Salvamos.')

    assert len({base, outra_pausa, outra_juncao}) == 3

def test_fala_ja_em_cache_nao_chama_o_gerador_de_novo(tmp_path):
    chamadas = []

    def gerar(motor, texto, saida, opcoes):
        chamadas.append(texto)
        return _wav(saida, 1.5)

    wav1, d1 = voz_em_cache(tmp_path / '.vozes', VOZ, 'Salvamos.', gerar)
    wav2, d2 = voz_em_cache(tmp_path / '.vozes', VOZ, 'Salvamos.', gerar)

    assert chamadas == ['Salvamos.']
    assert wav1 == wav2 and wav1.exists()
    assert d1 == 1.5 and abs(d2 - 1.5) < 0.01


def test_alerta_respeita_os_limites_de_2_e_4_segundos():
    assert alerta(fala_s=1.0, acao_s=3.0) is None
    assert alerta(fala_s=1.0, acao_s=3.1) == 'silencio'
    assert alerta(fala_s=8.0, acao_s=4.0) is None
    assert alerta(fala_s=8.1, acao_s=4.0) == 'tela_parada'


def test_estimar_usa_14_caracteres_por_segundo():
    assert estimar('x' * 28) == 2.0


def test_calcular_ritmo_junta_fala_acao_e_alerta_por_passo():
    tempos = {'passos': [{'id': '01', 'inicio_ms': 0, 'fim_ms': 500},
                         {'id': '02', 'inicio_ms': 500, 'fim_ms': 6500}]}

    ritmo = calcular_ritmo(tempos, {'01': 2.0, '02': 1.0}, estimado=False)

    assert ritmo == [
        {'id': '01', 'fala_s': 2.0, 'acao_s': 0.5, 'alerta': None, 'estimado': False},
        {'id': '02', 'fala_s': 1.0, 'acao_s': 6.0, 'alerta': 'silencio', 'estimado': False},
    ]


def test_nove_passos_viram_duas_paginas_de_ate_oito():
    grupos = paginas(list(range(9)))
    assert [len(g) for g in grupos] == [8, 1]


from roteiro import Roteiro, Capitulo, Passo  # noqa: E402
from storyboard import resumo_acao, gerar_html  # noqa: E402


def _roteiro():
    return Roteiro('Cadastro', 'interno', [], [Capitulo('Cadastro', [
        Passo('01', 'Abrimos <Clientes>.', {'clicar': '#menu-clientes'}),
        Passo('02', 'Ele aparece no pedido.', {'abrir': '/pedidos/novo'}, efeito=True),
    ])])


def test_resumo_acao_mostra_verbo_e_alvo_curto():
    assert resumo_acao({'clicar': '#menu-clientes'}) == 'clicar #menu-clientes'
    assert resumo_acao({'preencher': {'#nome': 'Padaria {{rodada}}'}}) == 'preencher #nome'
    assert resumo_acao({'destacar': {'alvo': '#lista li:last-child', 'texto': 'Novo cliente aqui'}}) == 'destacar #lista li:last-child'
    assert len(resumo_acao({'clicar': 'x' * 200})) <= 60


def test_html_do_storyboard_tem_quadro_tempos_selos_e_escapa_a_fala():
    ritmo = [{'id': '01', 'fala_s': 2.0, 'acao_s': 0.5, 'alerta': None, 'estimado': False},
             {'id': '02', 'fala_s': 1.0, 'acao_s': 6.0, 'alerta': 'silencio', 'estimado': False}]
    itens = [p for c in _roteiro().capitulos for p in c.passos]

    pagina = gerar_html(_roteiro(), ritmo, 'thalita', 1, 1, itens, 'ensaio/passos')

    assert 'ensaio/passos/01.png' in pagina and 'ensaio/passos/02.png' in pagina
    assert 'Abrimos &lt;Clientes&gt;.' in pagina
    assert 'fala 2,0 s · ação 0,5 s' in pagina
    assert 'efeito' in pagina and 'silêncio' in pagina
    assert '2 passos' in pagina and 'thalita' in pagina and '8,0 s' in pagina


def test_chave_muda_com_o_modelo_do_piper():
    piper = {'motor': 'piper'}
    assert chave_voz({**piper, 'modelo': 'a.onnx'}, 'Oi.') != chave_voz({**piper, 'modelo': 'b.onnx'}, 'Oi.')


def test_chave_do_chatterbox_muda_quando_a_amostra_e_regravada(tmp_path):
    amostra = tmp_path / 'amostra.wav'
    amostra.write_bytes(b'a' * 10)
    voz = {'motor': 'chatterbox', 'amostra': str(amostra)}
    antes = chave_voz(voz, 'Oi.')
    amostra.write_bytes(b'b' * 20)
    assert chave_voz(voz, 'Oi.') != antes


def test_chave_do_chatterbox_sem_amostra_usa_o_padrao_da_voz(tmp_path, monkeypatch):
    import voz as modulo_voz
    padrao = tmp_path / 'padrao.wav'
    padrao.write_bytes(b'a' * 10)
    monkeypatch.setattr(modulo_voz, 'AMOSTRA_PADRAO', padrao)
    antes = chave_voz({'motor': 'chatterbox'}, 'Oi.')
    padrao.write_bytes(b'b' * 20)
    assert chave_voz({'motor': 'chatterbox'}, 'Oi.') != antes


def test_wav_vazio_no_cache_e_regerado(tmp_path):
    chamadas = []

    def gerar(motor, texto, saida, opcoes):
        chamadas.append(texto)
        return _wav(saida, 1.0)

    vazio = tmp_path / '.vozes' / f'{chave_voz(VOZ, "Oi.")}.wav'
    vazio.parent.mkdir(parents=True)
    vazio.write_bytes(b'')

    wav, d = voz_em_cache(tmp_path / '.vozes', VOZ, 'Oi.', gerar)

    assert chamadas == ['Oi.'] and wav == vazio and wav.stat().st_size > 0 and d == 1.0


def test_gerador_que_falha_nao_deixa_arquivo_no_cache(tmp_path):
    import pytest

    def gerar(motor, texto, saida, opcoes):
        saida.write_bytes(b'meio')
        raise RuntimeError('caiu')

    with pytest.raises(RuntimeError):
        voz_em_cache(tmp_path / '.vozes', VOZ, 'Oi.', gerar)

    assert list((tmp_path / '.vozes').iterdir()) == []


def test_html_usa_o_print_com_zoom_quando_existe(tmp_path):
    ritmo = [{'id': '01', 'fala_s': 2.0, 'acao_s': 0.5, 'alerta': None, 'estimado': False},
             {'id': '02', 'fala_s': 1.0, 'acao_s': 6.0, 'alerta': None, 'estimado': False}]
    itens = [p for c in _roteiro().capitulos for p in c.passos]
    (tmp_path / 'ensaio/passos').mkdir(parents=True)
    (tmp_path / 'ensaio/passos/01-zoom.png').write_bytes(b'png')

    pagina = gerar_html(_roteiro(), ritmo, 'thalita', 1, 1, itens, 'ensaio/passos', raiz=tmp_path)

    assert 'ensaio/passos/01-zoom.png' in pagina and 'ensaio/passos/02.png' in pagina


def test_chave_do_chatterbox_muda_com_o_ajuste_da_voz(tmp_path):
    amostra = tmp_path / 'amostra.wav'
    amostra.write_bytes(b'a' * 10)
    voz = {'motor': 'chatterbox', 'amostra': str(amostra)}
    assert chave_voz(voz, 'Oi.') == chave_voz({**voz, 'ritmo': 1.15, 'cfg': 0.25}, 'Oi.')
    assert chave_voz(voz, 'Oi.') != chave_voz({**voz, 'ritmo': 1.0}, 'Oi.')


def test_html_mostra_a_faixa_de_pronuncia_da_pagina_sem_repetir_e_legenda_original():
    ritmo = [{'id': '01', 'fala_s': 2.0, 'acao_s': 0.5, 'alerta': None, 'estimado': False},
             {'id': '02', 'fala_s': 1.0, 'acao_s': 1.0, 'alerta': None, 'estimado': False}]
    itens = [p for c in _roteiro().capitulos for p in c.passos]
    troca = {'termo': 'XKQ', 'dito': 'xis cá quê', 'origem': 'silaba'}
    trocas = {'01': [troca, {'termo': 'ZQX', 'dito': 'zéquis', 'origem': 'glossario'}], '02': [troca]}

    pagina = gerar_html(_roteiro(), ritmo, 'thalita', 1, 1, itens, 'ensaio/passos', trocas=trocas)

    assert pagina.count('XKQ → xis cá quê (sílaba)') == 1
    assert 'ZQX → zéquis (glossário)' in pagina
    assert 'Abrimos &lt;Clientes&gt;.' in pagina


def test_html_sem_trocas_nao_mostra_a_faixa():
    ritmo = [{'id': '01', 'fala_s': 2.0, 'acao_s': 0.5, 'alerta': None, 'estimado': False},
             {'id': '02', 'fala_s': 1.0, 'acao_s': 1.0, 'alerta': None, 'estimado': False}]
    itens = [p for c in _roteiro().capitulos for p in c.passos]
    assert 'Pronúncia' not in gerar_html(_roteiro(), ritmo, 'thalita', 1, 1, itens, 'ensaio/passos')
