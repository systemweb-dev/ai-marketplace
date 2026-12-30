# tests/test_keys.py
"""O arquivo de chaves só é lido quando é só do dono, e nenhum erro cita o que está nele."""
import os

import pytest

from lib import keys

VALOR = "v4l0r-plantado-9f3"


def gravar(caminho, conteudo, modo=0o600):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_bytes(conteudo if isinstance(conteudo, bytes) else conteudo.encode("utf-8"))
    caminho.chmod(modo)
    return caminho


def test_le_as_chaves_do_caminho_padrao(keys_env):
    gravar(keys_env, f"PRODUCAO_BROKER_PASSWORD={VALOR}\n")

    assert keys.ler() == {"PRODUCAO_BROKER_PASSWORD": VALOR}


def test_arquivo_ausente_nao_tem_chave_nenhuma(keys_env):
    assert keys.ler() == {} and keys.nomes() == set()


@pytest.mark.parametrize("modo", [0o640, 0o604, 0o644, 0o660])
def test_arquivo_que_outros_leem_e_recusado_antes_de_olhar_o_conteudo(keys_env, modo):
    gravar(keys_env, f"{VALOR}\n", modo)   # conteúdo malformado: se fosse lido, o erro seria de linha

    with pytest.raises(keys.Recusado, match="chmod 600") as erro:
        keys.ler()

    assert "linha" not in str(erro.value) and VALOR not in str(erro.value)


def test_atalho_para_outro_arquivo_e_recusado(keys_env, tmp_path):
    alvo = gravar(tmp_path / "outro.env", f"A={VALOR}\n")
    keys_env.parent.mkdir(parents=True)
    keys_env.symlink_to(alvo)

    with pytest.raises(keys.Recusado, match="atalho"):
        keys.ler()


def test_pasta_no_lugar_do_arquivo_e_recusada(keys_env):
    keys_env.mkdir(parents=True)
    keys_env.chmod(0o700)

    with pytest.raises(keys.Recusado, match="não é um arquivo comum"):
        keys.ler()


def test_arquivo_de_outro_dono_e_recusado(keys_env, monkeypatch):
    gravar(keys_env, f"A={VALOR}\n")
    monkeypatch.setattr(os, "geteuid", lambda: os.stat(keys_env).st_uid + 1)

    with pytest.raises(keys.Recusado, match="outro usuário") as erro:
        keys.ler()

    assert VALOR not in str(erro.value)


def test_formato_valor_literal_comentario_bom_e_fim_de_linha_do_windows(keys_env):
    gravar(keys_env, '\ufeff# comentário\r\n\r\n  A_B = x=1 "q" \r\nVAZIA=\r\nC=' + VALOR)

    assert keys.ler() == {"A_B": ' x=1 "q" ', "C": VALOR}
    assert keys.nomes() == {"A_B", "VAZIA", "C"}


@pytest.mark.parametrize("conteudo, linha", [
    (f"A=ok\n{VALOR}\n", 2),                 # sem o sinal de igual
    (f"export A={VALOR}\n", 1),              # sintaxe de shell
    (f"minusculo={VALOR}\n", 1),             # nome fora do padrão
    (f"A=ok\n\nA={VALOR}\n", 3),             # nome repetido
])
def test_linha_fora_do_formato_cita_o_numero_e_nunca_o_conteudo(keys_env, conteudo, linha):
    gravar(keys_env, conteudo)

    with pytest.raises(keys.Recusado, match=f"linha {linha} ") as erro:
        keys.ler()

    assert VALOR not in str(erro.value)


def test_arquivo_que_nao_e_utf8_e_recusado_sem_guardar_os_bytes(keys_env):
    gravar(keys_env, b"A=\xff\xfe" + VALOR.encode())

    with pytest.raises(keys.Recusado, match="UTF-8") as erro:
        keys.ler()

    assert erro.value.__context__ is None and erro.value.__cause__ is None
