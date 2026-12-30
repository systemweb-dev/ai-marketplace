# tests/test_keys_ponta_a_ponta.py
"""Uma rodada inteira com a senha vinda do keys.env: ela autentica e não sobra em arquivo nem
em tela. E o arquivo recusado tira só o componente, não a auditoria."""
import base64
import json

import build_report
import collect
from lib import adaptadores, http_get
from test_keys import VALOR, gravar

NOME = "P_BROKER_PASSWORD"


def rodar(tmp_path, monkeypatch):
    usadas = []

    def rede(url, permitidos, credencial, alvo=None, timeout=None):
        usadas.append(credencial.para(url, alvo))
        if url.split("?")[0].endswith("/api/overview"):
            return 200, json.dumps({"product_name": "X", "rabbitmq_version": "4.0"})
        return 200, json.dumps([{"name": "e", "vhost": "/", "messages_ready": 1, "consumers": 0}])

    monkeypatch.setattr(http_get, "get_autenticado", rede)

    def coletor(alvo, contexto):
        return {"saude": "🟢", "componentes": [
            {"nome": "broker", "papel": "fila", "admin_url": "http://exemplo.test:15672",
             "senha_env": NOME, "usuario": "leitor"}]}

    for nome, texto in (("default.toml", '[relatorio]\npasta = "x"\n'),
                        ("alvos.toml", '[[alvo]]\nnome = "p"\ntipo = "docker"\ncontext = "p"\n'),
                        ("config.toml", 'alvos = ["p"]\n')):
        (tmp_path / nome).write_text(texto, encoding="utf-8")
    collect.main(["--padrao", str(tmp_path / "default.toml"),
                  "--infra", str(tmp_path / "alvos.toml"),
                  "--projeto", str(tmp_path / "config.toml"), "--out", str(tmp_path / "saida"),
                  "--at", "2026-09-21T10:00:00Z", "--confirmar", "p"],
                 coletores={"docker": coletor}, adaptadores=adaptadores.todos())
    relatorio = json.loads((tmp_path / "saida" / "report.json").read_text(encoding="utf-8"))
    build_report.build(relatorio, tmp_path / "saida", formato="html")
    return usadas, "".join(a.read_text(encoding="utf-8", errors="replace")
                           for a in (tmp_path / "saida").iterdir() if a.is_file())


def test_senha_do_arquivo_autentica_e_nao_sobra_em_lugar_nenhum(tmp_path, monkeypatch, keys_env,
                                                                 capsys):
    gravar(keys_env, f"{NOME}={VALOR}\n")
    monkeypatch.delenv(NOME, raising=False)

    usadas, gravado = rodar(tmp_path, monkeypatch)

    tela = capsys.readouterr()
    assert ("leitor", VALOR) in usadas
    for proibido in (VALOR, base64.b64encode(VALOR.encode()).decode(),
                     base64.b64encode(f"leitor:{VALOR}".encode()).decode()):
        assert proibido not in gravado and proibido not in tela.out + tela.err


def test_arquivo_recusado_tira_o_componente_e_a_auditoria_segue(tmp_path, monkeypatch, keys_env):
    gravar(keys_env, f"{NOME}={VALOR}\n", 0o644)

    usadas, gravado = rodar(tmp_path, monkeypatch)

    assert usadas == [] and "arquivo de chaves recusado" in gravado and VALOR not in gravado


def test_rotulo_curto_do_arquivo_recusado():
    alvo_recusado = "arquivo de chaves recusado: outros usuários da máquina conseguem ler"

    assert build_report._motivo_curto(alvo_recusado) == "o arquivo de chaves foi recusado"
