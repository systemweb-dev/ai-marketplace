# tests/test_review.py
import json
from datetime import date

import review


def rodar(monkeypatch, tema, dia, *args):
    monkeypatch.setattr(review, "hoje", lambda: dia)
    monkeypatch.setattr("sys.argv", ["review.py", "--dir", str(tema), *args])
    review.main()
    return json.loads((tema / "meta.json").read_text(encoding="utf-8"))


def test_acao_de_estudo_grava_evento_e_xp_no_dia(monkeypatch, tema, capsys):
    # Arrange
    dia = date(2026, 3, 2)
    # Act
    meta = rodar(monkeypatch, tema, dia, "--action", "ok", "--concept", "ownership")
    # Assert
    assert meta["log"] == [{"dia": "2026-03-02", "xp": 5, "eventos": ["revisou ownership: acertou"], "nota": ""}]


def test_duas_acoes_no_mesmo_dia_somam_numa_entrada(monkeypatch, tema, capsys):
    # Arrange
    dia = date(2026, 3, 2)
    rodar(monkeypatch, tema, dia, "--action", "ok", "--concept", "ownership")
    # Act
    meta = rodar(monkeypatch, tema, dia, "--action", "activity", "--xp", "10", "--nota", "Tópico 02 concluído")
    # Assert
    assert len(meta["log"]) == 1
    assert meta["log"][0]["xp"] == 15
    assert meta["log"][0]["nota"] == "Tópico 02 concluído"


def test_dia_novo_abre_entrada_nova(monkeypatch, tema, capsys):
    # Arrange
    rodar(monkeypatch, tema, date(2026, 3, 2), "--action", "fail", "--concept", "ownership")
    # Act
    meta = rodar(monkeypatch, tema, date(2026, 3, 3), "--action", "exam", "--module", "1",
                 "--score", "4", "--total", "5", "--missed", "lifetimes")
    # Assert
    assert [e["dia"] for e in meta["log"]] == ["2026-03-02", "2026-03-03"]
    assert meta["log"][1]["eventos"] == ["prova do módulo 1: 4/5"]
    assert meta["log"][1]["xp"] == 10


def test_add_grava_pergunta_e_resposta(monkeypatch, tema, capsys):
    # Act
    meta = rodar(monkeypatch, tema, date(2026, 3, 2), "--action", "add", "--topic", "2",
                 "--concept", "borrowing", "--pergunta", "O que é?", "--resposta", "Um empréstimo.")
    # Assert
    r = next(x for x in meta["reviews"] if x["concept"] == "borrowing")
    assert (r["pergunta"], r["resposta"]) == ("O que é?", "Um empréstimo.")


def test_texto_ausente_preserva_e_texto_novo_substitui(monkeypatch, tema, capsys):
    # Arrange
    dia = date(2026, 3, 2)
    rodar(monkeypatch, tema, dia, "--action", "add", "--topic", "1", "--concept", "ownership",
          "--pergunta", "P1", "--resposta", "R1")
    # Act
    meta = rodar(monkeypatch, tema, dia, "--action", "fail", "--concept", "ownership", "--resposta", "R2")
    # Assert
    r = next(x for x in meta["reviews"] if x["concept"] == "ownership")
    assert (r["pergunta"], r["resposta"]) == ("P1", "R2")


def test_chamada_antiga_sem_argumentos_novos_continua_funcionando(monkeypatch, tema, capsys):
    # Act
    meta = rodar(monkeypatch, tema, date(2026, 3, 2), "--action", "activity", "--xp", "10")
    # Assert
    assert meta["xp"] == 20
    assert meta["log"][0] == {"dia": "2026-03-02", "xp": 10, "eventos": [], "nota": ""}


def test_add_e_done_tambem_gravam_o_dia(monkeypatch, tema, capsys):
    # Arrange
    dia = date(2026, 3, 2)
    rodar(monkeypatch, tema, dia, "--action", "fail", "--concept", "borrow")
    # Act
    rodar(monkeypatch, tema, dia, "--action", "add", "--topic", "2", "--concept", "borrowing")
    meta = rodar(monkeypatch, tema, dia, "--action", "done", "--concept", "borrow")
    # Assert
    assert meta["log"][-1]["eventos"][-2:] == ["agendou revisão: borrowing", "superou o ponto fraco: borrow"]
