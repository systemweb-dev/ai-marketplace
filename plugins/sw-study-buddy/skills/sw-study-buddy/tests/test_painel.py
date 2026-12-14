# tests/test_painel.py
import json
import os
import re
from datetime import date, datetime

import painel

HOJE = date(2026, 3, 5)


def test_tema_parado_tem_atual_vencidas_e_feitos(tema):
    # Act
    d = painel.dados(str(tema), HOJE)
    # Assert
    topicos = [t for m in d["modulos"] for t in m["topicos"]]
    assert d["atual"] == 2
    assert [t["estado"] for t in topicos] == ["done", "current", "pending"]
    assert [r["vencida"] for r in d["revisoes"]] == [True]


def test_topico_sem_conteudo_nao_tem_apostila_nem_tempo(tema):
    # Act
    d = painel.dados(str(tema), HOJE)
    # Assert
    t3 = d["modulos"][1]["topicos"][0]
    assert (t3["apostila"], t3["min"], t3["secoes"]) == (False, None, [])


def test_topico_escrito_traz_tempo_e_subtitulos(tema):
    # Arrange
    (tema / "topicos").mkdir()
    (tema / "topicos" / "01.html").write_text(
        "<h3>Quem é o dono</h3><p>" + "palavra " * 400 + "</p><h3>Move &amp; cópia</h3>", encoding="utf-8")
    # Act
    t1 = painel.dados(str(tema), HOJE)["modulos"][0]["topicos"][0]
    # Assert
    assert t1["apostila"] is True
    assert t1["min"] == 2
    assert t1["secoes"] == ["Quem é o dono", "Move & cópia"]


def test_tema_antigo_sem_log_mostra_o_ultimo_dia(tema):
    # Act
    d = painel.dados(str(tema), HOJE)
    # Assert
    assert d["log"] == [{"dia": "2026-03-01", "xp": 0, "eventos": [], "nota": ""}]


def test_tema_vazio_nao_quebra(tmp_path):
    # Arrange
    (tmp_path / "meta.json").write_text(json.dumps({"title": "Go", "modules": []}), encoding="utf-8")
    # Act
    d = painel.dados(str(tmp_path), HOJE)
    # Assert
    assert (d["atual"], d["modulos"], d["log"], d["revisoes"]) == (None, [], [], [])


def test_glossario_entra_sem_html(tema):
    # Arrange
    (tema / "glossario.json").write_text(json.dumps(
        [{"termo": "Borrow", "def": "Empréstimo <b>temporário</b>", "topico": 2}]), encoding="utf-8")
    # Act
    g = painel.dados(str(tema), HOJE)["glossario"]
    # Assert
    assert g == [{"termo": "Borrow", "def": "Empréstimo temporário", "topico": 2}]


def test_texto_com_script_sai_escapado(tema):
    # Arrange
    meta = json.loads((tema / "meta.json").read_text(encoding="utf-8"))
    meta["title"] = "</script><script>alert(1)</script>"
    (tema / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    # Act
    pagina = painel.render(painel.dados(str(tema), HOJE), "#2f6bf0")
    # Assert
    assert "<script>alert(1)" not in pagina
    assert pagina.count("</script>") == pagina.count("<script")


def test_cor_invalida_cai_no_padrao(tema):
    # Act
    pagina = painel.render(painel.dados(str(tema), HOJE), "red;}body{display:none")
    # Assert
    assert "display:none" not in pagina
    assert "--accent-base:#2f6bf0" in pagina


def test_sem_recurso_externo_alem_da_fonte(tema):
    # Act
    pagina = painel.render(painel.dados(str(tema), HOJE), "#2f6bf0")
    # Assert
    externos = re.findall(r'(?:src|href)="(https?://[^"]+)"', pagina)
    assert externos and all(u.startswith(("https://fonts.googleapis.com", "https://fonts.gstatic.com")) for u in externos)


def test_painel_de_50_topicos_cabe_no_limite(tmp_path):
    # Arrange
    mods = [{"n": m, "title": f"Módulo {m} com um título comprido de verdade",
             "topics": [{"title": f"Tópico {m}.{t}: um título longo como os reais costumam ser", "status": "pending"}
                        for t in range(10)]} for m in range(1, 6)]
    (tmp_path / "meta.json").write_text(json.dumps({"title": "T", "modules": mods}), encoding="utf-8")
    # Act
    pagina = painel.render(painel.dados(str(tmp_path), HOJE), "#2f6bf0")
    # Assert
    assert len(pagina.encode("utf-8")) < 150_000


def test_js_e_css_do_painel_estao_na_pagina(tema):
    # Act
    pagina = painel.render(painel.dados(str(tema), HOJE), "#2f6bf0")
    # Assert
    assert "getElementById('dados')" in pagina
    assert ".b-grade" in pagina and ".c-app" in pagina and ".casca" in pagina
    assert "'Plus Jakarta Sans'" in pagina


def test_numeros_que_vem_como_texto_saem_como_numero(tema):
    # Arrange
    ataque = "<img src=x onerror=alert(1)>"
    meta = json.loads((tema / "meta.json").read_text(encoding="utf-8"))
    meta["modules"][0]["n"] = ataque
    meta["modules"][0]["topics"][0]["status"] = ataque
    meta["reviews"][0].update({"topic": ataque, "due": ataque})
    meta["fracos"] = [{"concept": "x", "topic": ataque, "fails": ataque}]
    meta["exams"] = [{"module": ataque, "date": ataque, "score": ataque, "total": ataque, "missed": [ataque]}]
    meta["streak"] = {"count": ataque, "best": ataque, "last": ataque}
    meta["xp"] = ataque
    meta["log"] = [{"dia": "2026-03-01", "xp": ataque, "eventos": [ataque], "nota": ataque}, {"dia": ataque}]
    (tema / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    (tema / "glossario.json").write_text(json.dumps([{"termo": "t", "def": "d", "topico": ataque}]), encoding="utf-8")
    # Act
    d = painel.dados(str(tema), HOJE)
    # Assert
    assert (d["modulos"][0]["n"], d["modulos"][0]["topicos"][0]["estado"]) == (1, "pending")
    assert (d["revisoes"][0]["topico"], d["revisoes"][0]["due"]) == (0, "")
    assert (d["fracos"][0]["topico"], d["fracos"][0]["falhas"]) == (0, 1)
    assert [d["provas"][0][k] for k in ("modulo", "data", "nota", "total")] == [0, "", 0, 0]
    assert (d["streak"], d["xp"]) == ({"count": 0, "best": 0, "last": None}, 0)
    assert [e["dia"] for e in d["log"]] == ["2026-03-01"] and d["log"][0]["xp"] == 0
    assert d["glossario"][0]["topico"] is None


def test_painel_le_pergunta_e_resposta_da_revisao(tema):
    # Arrange
    meta = json.loads((tema / "meta.json").read_text(encoding="utf-8"))
    meta["reviews"][0].update({"pergunta": "Quem é o dono?", "resposta": "Uma variável por vez."})
    (tema / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    # Act
    r = painel.dados(str(tema), HOJE)["revisoes"][0]
    # Assert
    assert (r["pergunta"], r["resposta"]) == ("Quem é o dono?", "Uma variável por vez.")


def test_marcador_no_titulo_nao_injeta_o_js_nos_dados(tema):
    # Arrange
    meta = json.loads((tema / "meta.json").read_text(encoding="utf-8"))
    meta["title"] = "Tema %%JS%% %%CSS%%"
    (tema / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
    # Act
    pagina = painel.render(painel.dados(str(tema), HOJE), "#2f6bf0")
    # Assert
    blob = re.search(r'id="dados">(.*?)</script>', pagina, re.S).group(1)
    assert json.loads(blob)["tema"]["titulo"] == "Tema %%JS%% %%CSS%%"
    assert "<title>Tema %%JS%% %%CSS%% · Study Buddy</title>" in pagina


def test_tema_vazio_gera_a_pagina(tmp_path):
    # Arrange
    (tmp_path / "meta.json").write_text(json.dumps({"title": "Go", "modules": []}), encoding="utf-8")
    # Act
    pagina = painel.render(painel.dados(str(tmp_path), HOJE), None)
    # Assert
    blob = json.loads(re.search(r'id="dados">(.*?)</script>', pagina, re.S).group(1))
    assert (blob["modulos"], blob["atual"]) == ([], None)


def test_js_calcula_hoje_e_vencidas_ao_abrir_e_recarrega_no_build():
    # Arrange
    import os
    js = open(os.path.join(os.path.dirname(painel.__file__), "painel", "painel.js"), encoding="utf-8").read()
    # Act / Assert
    assert "HOJE = D.hoje" not in js and "new Date()" in js
    assert "r.vencida = !!r.due && r.due <= HOJE" in js
    assert "Last-Modified" in js


def test_painel_vem_com_a_casca_e_painel_ativo(tema):
    # Act
    pagina = painel.render(painel.dados(str(tema), HOJE), "#2f6bf0")
    # Assert
    assert '<aside class="casca">' in pagina and 'class="c-app"' in pagina
    assert 'data-ir="painel" aria-current="page"' in pagina
    assert 'class="b-nav"' not in pagina


def test_material_lista_fichas_da_mais_nova_e_ignora_src(tema):
    # Arrange
    (tema / "explicacoes").mkdir()
    (tema / "explicacoes" / "x.html").write_text(
        '<meta name="sb-ficha" content="{&quot;titulo&quot;: &quot;O que é X?&quot;, &quot;criado&quot;: &quot;2026-03-04&quot;}"><h1>outro</h1>',
        encoding="utf-8")
    (tema / "explicacoes" / "x.src.html").write_text("<h3>fonte</h3>", encoding="utf-8")
    (tema / "praticas").mkdir()
    antiga = tema / "praticas" / "y.html"
    antiga.write_text("<h1>Treino &amp; prova</h1>", encoding="utf-8")
    ts = datetime(2026, 3, 1, 12).timestamp()
    os.utime(antiga, (ts, ts))
    # Act
    m = painel.dados(str(tema), HOJE)["material"]
    # Assert
    assert [(x["tipo"], x["rotulo"], x["titulo"], x["data"], x["href"]) for x in m] == [
        ("explicar", "Explicação", "O que é X?", "2026-03-04", "explicacoes/x.html"),
        ("praticar", "Prática", "Treino & prova", "2026-03-01", "praticas/y.html")]


def test_tema_sem_fichas_tem_material_vazio(tema):
    # Act / Assert
    assert painel.dados(str(tema), HOJE)["material"] == []


def test_js_navega_pelo_hash_e_tem_a_vista_material():
    # Arrange
    # Estrutural: o comportamento da navegação pelo hash é conferido no navegador (Task 7, Step 5).
    js = open(os.path.join(os.path.dirname(painel.__file__), "painel", "painel.js"), encoding="utf-8").read()
    # Act / Assert
    assert "location.hash" in js and "history.replaceState" in js and "hashchange" in js
    assert "material: pMaterial" in js
    assert "b-nav" not in js and "data-tema" not in js
