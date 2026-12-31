# tests/test_texto_do_invasor.py
"""O nome que o invasor digita não sai da coleta: nem no JSON, nem no terminal, nem no relatório."""
import json

import pytest

import build_report as br
import collect
from apoio_host import SAIDAS_PADRAO, Falha, runner_falso
from tests.test_coletor_logins import AGORA, COM_SENHA, ENTROU, ERROS, IP, PROVA, linha

VENENO = linha(-900, 70, f"Invalid user MARCADOR<b> from 192.0.2.1 port 22 from {IP} port 9")


@pytest.mark.parametrize("prova", [PROVA, ""], ids=["lido", "sem-prova"])
def test_marcador_nao_aparece_em_saida_nenhuma(prova, tmp_path, monkeypatch, capsys):
    from email.utils import formatdate
    monkeypatch.setattr("lib.runner.run_ssh", runner_falso({
        **SAIDAS_PADRAO, "ssh_hora": formatdate(AGORA).replace("-0000", "+0000"), "ssh_config": COM_SENHA,
        "ssh_registro": VENENO + ERROS + ENTROU + prova, "ssh_cobertura": Falha("x"), "ssh_inicio": Falha("x")}))
    (tmp_path / "default.toml").write_text('[relatorio]\npasta = "docs/infra"\n', encoding="utf-8")
    (tmp_path / "alvos.toml").write_text('[[alvo]]\nnome = "banco-01"\ntipo = "host"\nssh_destino = "root@banco-01"\n', encoding="utf-8")
    (tmp_path / "config.toml").write_text('alvos = ["banco-01"]\n', encoding="utf-8")

    codigo = collect.main(["--padrao", str(tmp_path / "default.toml"), "--infra", str(tmp_path / "alvos.toml"),
                           "--projeto", str(tmp_path / "config.toml"), "--out", str(tmp_path / "2026-12-30_1000"),
                           "--at", "2026-12-30T10:00:00Z", "--confirmar", "banco-01"])
    bruto = (tmp_path / "2026-12-30_1000" / "report.json").read_text(encoding="utf-8")
    relatorio, terminal = json.loads(bruto), capsys.readouterr()

    assert codigo == 0 and relatorio["alvos"][0]["fatos"]["logins"]["lido"] is bool(prova)
    saidas = [bruto, terminal.out, terminal.err, *(br._pagina(*br._montar(relatorio, {}), folhas=f) for f in (False, True))]
    assert not any("MARCADOR" in saida or "192.0.2.1" in saida for saida in saidas)
