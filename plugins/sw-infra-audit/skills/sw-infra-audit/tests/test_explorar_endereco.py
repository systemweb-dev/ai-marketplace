# tests/test_explorar_endereco.py
"""O caminho que a IA pede nunca sai da base declarada nem chega a uma rota que age."""
import pytest

import explorar

RAIZ, SUBPASTA = "https://g.exemplo.test", "https://g.exemplo.test/grafana/"


@pytest.mark.parametrize("caminho", [
    "/", "/api/health", "/api/search?query=a%20b&limit=5", "/repos/x/y/secret-scanning/alerts",
    "/api/v4/projects/grupo%2Fprojeto", "/d/abc/meu-painel..velho", "/contents/a%C3%A7%C3%A3o.md",
    "/loki/api/v1/query_range?query=%7Bapp%3D%22x%22%7D%20%7C%3D%20%22erro%23%5C%22"])
def test_caminho_legitimo_e_somado_a_base(caminho):
    assert explorar.endereco(RAIZ, caminho) == RAIZ + caminho
    assert explorar.endereco(SUBPASTA, caminho) == "https://g.exemplo.test/grafana" + caminho


@pytest.mark.parametrize("caminho", [
    "api", "", "http://outro.test/x", "//outro.test/x", "/%2Foutro.test", "/\\outro.test", "/%5Coutro.test",
    "/../outro", "/..", "/a/./b", "/a/%2e%2e/%2e%2e/b", "/a/%252e%252e/b", "/a%2F..%2Fb", "/..;/admin", "/a#b",
    "/a b", "/a%20b", "/a%0d%0aX-Y: z", "/a\nb", "/a?b=c d", "/a?b=c#d", "/a?b=\x00", "/ação",
    "/%25252525252e", "/%EF%BC%8E%EF%BC%8E/x"])
def test_fuga_da_base_e_recusada(caminho):
    for base in (RAIZ, SUBPASTA):
        with pytest.raises(explorar.CaminhoRecusado):
            explorar.endereco(base, caminho)


@pytest.mark.parametrize("caminho", [
    "/logout", "/LogOut", "/api/push/abc", "/api/datasources/proxy/1/x", "/v1/secret/data/x", "/a/secrets",
    "/a/%72estart", "/a/delete;v=1", "/-/reload", "/ingester/flush_shutdown"])
def test_rota_que_age_ou_devolve_segredo_e_recusada(caminho):
    with pytest.raises(explorar.CaminhoRecusado, match="pode agir"):
        explorar.endereco(RAIZ, caminho)
