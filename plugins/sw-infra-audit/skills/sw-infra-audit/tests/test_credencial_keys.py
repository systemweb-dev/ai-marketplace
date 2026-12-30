# tests/test_credencial_keys.py
"""O keys.env vira a fonte da senha, o ambiente fica de reserva e o adaptador não vê nada disso."""
import re
from pathlib import Path

import pytest

from lib import credencial
from test_keys import VALOR, gravar

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
NOME = "PRODUCAO_BROKER_PASSWORD"
URL = "http://exemplo.test:15672"
HTTP = {"nome": "broker", "admin_url": URL, "senha_env": NOME, "usuario": "leitor"}
SSH = {"nome": "mariadb", "leitura": "senha", "senha_env": NOME, "usuario": "leitor"}


def test_chave_do_arquivo_vira_credencial_http(keys_env):
    gravar(keys_env, f"{NOME}={VALOR}\n")

    cred = credencial.de_componente(HTTP, "producao")

    assert cred.para(URL, "producao") == ("leitor", VALOR)


def test_chave_do_arquivo_vira_credencial_ssh(keys_env):
    gravar(keys_env, f"{NOME}={VALOR}\n")

    cred = credencial.de_componente_ssh(SSH, "banco-01", "root@10.0.0.10", 22)

    assert 'password="' + VALOR + '"' in cred.entrada("banco-01", "root@10.0.0.10", 22, "mariadb")


def test_arquivo_vence_o_ambiente(keys_env, monkeypatch):
    gravar(keys_env, f"{NOME}={VALOR}\n")
    monkeypatch.setenv(NOME, "do-ambiente")

    assert credencial.de_componente(HTTP, "producao").para(URL, "producao") == ("leitor", VALOR)


@pytest.mark.parametrize("conteudo", ["", f"{NOME}=\n", "OUTRA=x\n"])
def test_ambiente_vale_quando_o_arquivo_nao_traz_o_valor(keys_env, monkeypatch, conteudo):
    gravar(keys_env, conteudo)
    monkeypatch.setenv(NOME, "do-ambiente")

    cred = credencial.de_componente(HTTP, "producao")

    assert cred.para(URL, "producao") == ("leitor", "do-ambiente")


def test_faltando_nos_dois_a_mensagem_diz_onde_colocar(monkeypatch):
    monkeypatch.delenv(NOME, raising=False)

    with pytest.raises(credencial.CredencialFaltando) as erro:
        credencial.de_componente(HTTP, "producao")

    for trecho in ("não está no ambiente", "~/.config/sw-infra-audit/keys.env", "keys --criar", NOME):
        assert trecho in str(erro.value)


@pytest.mark.parametrize("montar", [
    lambda: credencial.de_componente(HTTP, "producao"),
    lambda: credencial.de_componente_ssh(SSH, "banco-01", "root@10.0.0.10", 22)])
def test_arquivo_recusado_nao_cai_para_o_ambiente_nem_cita_o_valor(keys_env, monkeypatch, montar):
    gravar(keys_env, f"{NOME}={VALOR}\n", 0o644)
    monkeypatch.setenv(NOME, "do-ambiente")

    with pytest.raises(credencial.ArquivoDeChavesRecusado, match="chmod 600") as erro:
        montar()

    assert isinstance(erro.value, credencial.CredencialFaltando)
    assert VALOR not in str(erro.value) and "do-ambiente" not in str(erro.value)


def test_valor_do_arquivo_com_caractere_proibido_e_recusado_sem_ser_citado(keys_env):
    gravar(keys_env, f"{NOME}={VALOR}\0fim\n")

    with pytest.raises(credencial.CredencialRecusada) as erro:
        credencial.de_componente_ssh(SSH, "banco-01", "root@10.0.0.10", 22)

    assert VALOR not in str(erro.value)


def test_componente_sem_senha_nem_abre_o_arquivo(keys_env):
    gravar(keys_env, f"{NOME}={VALOR}\n", 0o644)

    assert credencial.de_componente({"nome": "aberto", "admin_url": URL}, "producao") is None


def test_adaptador_nao_recebe_o_dicionario_de_chaves():
    """A restrição do spec: só `credencial.py` chama `keys.ler`, e nenhum adaptador passa
    `ambiente=` nem importa o módulo de chaves."""
    fora = sorted(str(p.relative_to(SCRIPTS)) for p in SCRIPTS.rglob("*.py")
                  if "keys.ler(" in p.read_text(encoding="utf-8")
                  and str(p.relative_to(SCRIPTS)) not in ("lib/credencial.py", "lib/keys.py"))
    nos_adaptadores = sorted(p.name for p in (SCRIPTS / "lib" / "adaptadores").glob("*.py")
                             if re.search(r"import[^\n]*\bkeys\b|ambiente\s*=",
                                          p.read_text(encoding="utf-8")))

    assert (fora, nos_adaptadores) == ([], [])
