# tests/test_keys_acrescentar.py
"""Criar o arquivo já fechado e só acrescentar nomes: nenhuma linha existente muda."""
import os
import stat

import pytest

from lib import keys
from test_keys import VALOR, gravar


def modo(caminho):
    return stat.S_IMODE(os.stat(caminho).st_mode)


def test_cria_o_arquivo_600_na_pasta_700_mesmo_com_umask_aberta(keys_env):
    anterior = os.umask(0)
    try:
        acrescentados = keys.acrescentar(["PRODUCAO_BROKER_PASSWORD"])
    finally:
        os.umask(anterior)

    assert acrescentados == ["PRODUCAO_BROKER_PASSWORD"]
    assert modo(keys_env) == 0o600 and modo(keys_env.parent) == 0o700
    assert keys_env.read_text(encoding="utf-8").endswith("PRODUCAO_BROKER_PASSWORD=\n")
    assert keys.ler() == {} and keys.nomes() == {"PRODUCAO_BROKER_PASSWORD"}


def test_so_acrescenta_o_que_falta_e_nao_toca_no_que_existe(keys_env):
    original = f"# meu comentário\nA={VALOR}\n"
    gravar(keys_env, original)

    assert keys.acrescentar(["A", "B", "B"]) == ["B"]
    assert keys_env.read_text(encoding="utf-8") == original + "B=\n"


def test_segunda_chamada_nao_muda_nada(keys_env):
    keys.acrescentar(["A"])
    antes = keys_env.read_bytes()

    assert keys.acrescentar(["A"]) == [] and keys_env.read_bytes() == antes


def test_arquivo_sem_quebra_no_fim_nao_cola_o_nome_na_ultima_chave(keys_env):
    gravar(keys_env, f"A={VALOR}")

    keys.acrescentar(["B"])

    assert keys.ler() == {"A": VALOR} and keys.nomes() == {"A", "B"}


def test_arquivo_aberto_a_outros_nao_e_alterado(keys_env):
    gravar(keys_env, f"A={VALOR}\n", 0o644)
    antes = keys_env.read_bytes()

    with pytest.raises(keys.Recusado, match="chmod 600"):
        keys.acrescentar(["B"])

    assert keys_env.read_bytes() == antes


@pytest.mark.parametrize("nome", ["minusculo", "A B", "A\nB=x", "9A", ""])
def test_nome_fora_do_padrao_nao_cria_arquivo(keys_env, nome):
    with pytest.raises(ValueError, match="não serve de nome de chave"):
        keys.acrescentar([nome])

    assert not keys_env.exists()


def test_atalho_pendurado_nao_cria_arquivo_no_destino(keys_env, tmp_path):
    destino = tmp_path / "fora.env"
    keys_env.parent.mkdir(parents=True)
    keys_env.symlink_to(destino)

    with pytest.raises(keys.Recusado, match="atalho"):
        keys.acrescentar(["A"])

    assert not destino.exists()


@pytest.mark.parametrize("modo_da_pasta", [0o777, 0o775, 0o757])
def test_pasta_que_ja_existia_aberta_e_fechada(keys_env, modo_da_pasta):
    keys_env.parent.mkdir(parents=True)
    keys_env.parent.chmod(modo_da_pasta)

    keys.acrescentar(["A"])

    assert keys_env.parent.stat().st_mode & 0o777 == 0o700 and keys_env.exists()


def test_erro_do_sistema_ao_gravar_vira_recusa_sem_o_caminho_real(keys_env):
    keys_env.parent.mkdir(parents=True)
    keys_env.write_text("B=x\n", encoding="utf-8")
    keys_env.chmod(0o400)

    with pytest.raises(keys.Recusado, match="não consegui gravar em ~/.config") as erro:
        keys.acrescentar(["A"])

    assert str(keys_env.parent) not in str(erro.value)
