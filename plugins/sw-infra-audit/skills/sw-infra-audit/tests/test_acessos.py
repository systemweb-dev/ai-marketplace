# tests/test_acessos.py
"""O que é entrega, o que é página comum e quem pediu: o julgamento, sem rede."""
import pytest

from apoio_loki import CLOUDFLARE, DIA, FIM, IP
from lib import acessos

SITE = "loja.exemplo.test"


def linha(caminho="/.env", status=200, tamanho=700, site=SITE, quando=FIM, metodo="GET", conexao=CLOUDFLARE, informado=IP):
    return quando, f"{site}\t{caminho}\t{metodo}\t{status}\t{tamanho}\t{conexao}\t{informado}"


def julgar(*linhas, paginas=None):
    return acessos.achados("cluster", acessos.ler(linhas), {SITE: ({5000}, FIM)} if paginas is None else paginas)


def regras(*linhas, **k):
    return [(a["regra"], a["objeto"]) for a in julgar(*linhas, **k)]


NEGADO = linha("/api/.env", 404, 19)
FORTE = [("arquivo_exposto", f"{SITE} · arquivo .env")]
DUVIDA = [("arquivo_a_conferir", f"{SITE} · arquivo .env")]


@pytest.mark.parametrize("caminho, tipo", [
    ("/.env", "arquivo .env"), ("/api/.env.production", "arquivo .env"), ("/.env.local.bak", "arquivo .env"), ("/.env~", "arquivo .env"),
    ("//.ENV?a=1", "arquivo .env"), ("/.e%6ev", "arquivo .env"), ("/%2eenv", "arquivo .env"),
    ("/.env.example", None), ("/.env.sample", None), ("/.env.dist", None), ("/.env.local.example", None), ("/.environment", None),
    ("/.git/config", "pasta .git"), ("/.git/./config", "pasta .git"), ("/.git/x/../config", "pasta .git"),
    ("/.env/../.env", "arquivo .env"), ("/.env/.env", "arquivo .env"), ("/x/%2e%2e/.env", "arquivo .env"), ("/.git/HEAD", "pasta .git"), ("/.git/objects/ab/cd", "pasta .git"),
    ("/org/projeto.git/info/refs", None), ("/.gitignore", None), ("/.github/workflows/x.yml", None),
    ("/.aws/credentials", "credencial da AWS"), ("/.aws/outro", None),
    ("/.ssh/id_rsa", "chave SSH"), ("/id_ed25519", "chave SSH"), ("/id_rsa.pub", None),
    ("/wp-config.php", "configuração do WordPress"), ("/wp-config.php.bak", "configuração do WordPress"), ("/wp-config-sample.php", None),
    ("/backup.sql", "cópia de banco"), ("/dump.sql.gz", "cópia de banco"), ("/aula-3.sql", None),
])
def test_cada_linha_da_tabela_de_tipos(caminho, tipo):
    [lido] = acessos.ler([linha(caminho)])

    assert lido.tipo == tipo


def test_evidencia_forte_traz_quem_quando_e_onde():
    [achado] = julgar(linha(quando=FIM - DIA), linha(quando=FIM, informado="198.51.100.9"), NEGADO)

    assert (achado["regra"], achado["severidade"]) == ("arquivo_exposto", "critical")
    assert achado["quem"] == f"{IP} (endereço informado pelo Cloudflare) e mais 1 endereço"
    assert achado["aconteceu"] == ("O site parece ter entregado arquivo .env na raiz, 2 vezes no que foi lido: "
                                   "a primeira em 30/12/2026 às 10:00 (UTC), a última em 31/12/2026 às 10:00 (UTC).")
    assert achado["entregas"] == [{"tamanho": 700, "ultima": "2026-12-31T10:00:00Z"}]


@pytest.mark.parametrize("linhas, paginas", [
    ([linha()], None),                                                   # nenhum 404 do mesmo tipo
    ([linha(), linha("/.git/config", 404, 19)], None),                   # o 404 é de outro tipo
    ([linha(), linha("/api/.env", 403, 19)], None),                      # recusar não prova que distingue
    ([linha(), NEGADO], {SITE: (set(), FIM)}),                           # foi pedida, e nunca respondeu 200
    ([linha(), NEGADO], {}),                                             # página inicial desconhecida
    ([linha(), NEGADO, linha("/app/.env", tamanho=710)], None),          # outro caminho com a mesma resposta
    ([linha(status=206), NEGADO], None),                                 # só um pedaço
    ([linha(tamanho=""), NEGADO], None),                                 # log sem o tamanho
], ids=["sem-404", "404-de-outro-tipo", "403", "pagina-inicial-sem-resposta", "sem-pagina-inicial", "resposta-repetida", "pedaco", "sem-tamanho"])
def test_sem_as_tres_condicoes_e_duvida(linhas, paginas):
    assert regras(*linhas, paginas=paginas) == DUVIDA


def test_mesma_pagina_para_tudo_nao_vira_item_mesmo_variando_alguns_bytes():
    assert regras(linha(tamanho=2299), linha("/.git/config", tamanho=2345), linha("/backup.sql", tamanho=2304), paginas={}) == []


def test_pagina_inicial_no_lugar_do_arquivo_nao_vira_item():
    assert regras(linha(tamanho=5100), linha("/.git/config", 404, 19), NEGADO) == []


def test_repetir_o_mesmo_arquivo_nao_apaga_o_aviso():
    assert regras(linha(), linha("/.env?a"), linha("//.env?b"), linha("/.%65nv"), NEGADO) == FORTE


def test_outro_jeito_de_escrever_o_caminho_nao_rebaixa_o_aviso():
    assert regras(linha(), linha("/./.env"), linha("/x/../.env"), NEGADO) == FORTE


def test_tab_no_cabecalho_nao_apaga_a_linha():
    assert regras(linha(conexao="8.8.4.4:1", informado="a\tb"), NEGADO) == FORTE


def test_sites_sem_nome_nao_absolvem_uns_aos_outros():
    outros = [linha("/.git/config", site="10.0.0.5", tamanho=705), linha("/dump.sql", site="10.0.0.5", tamanho=702)]

    assert len(julgar(linha(site="x"), *outros)) == 3
    assert regras(linha(site=SITE + "."), *outros)[0] == DUVIDA[0]


def test_pagina_inicial_de_um_dia_nao_acusa_a_entrega_de_outro():
    """O site foi atualizado no meio da semana, e a página mudou de tamanho."""
    assert regras(linha(tamanho=5000, quando=FIM - 5 * DIA), linha(tamanho=6000), NEGADO, paginas={SITE: ({6000}, FIM)}) == DUVIDA


def test_pedaco_do_mesmo_tamanho_em_varios_tipos_nao_apaga_o_aviso():
    pedacos = [linha(c, 206, 100) for c in ("/.env", "/.git/config", "/backup.sql")]

    assert len(julgar(*pedacos)) == 3
    assert FORTE[0] in regras(linha(tamanho=100), *pedacos[1:], NEGADO)


def test_pedir_um_pedaco_depois_nao_rebaixa_o_aviso():
    antes = linha(quando=FIM - 5 * DIA)

    assert acessos.em_duvida(acessos.ler([antes, linha(status=206, tamanho=10)])) == [(SITE, FIM - 5 * DIA)]
    assert regras(linha(), linha("/.env.production", 206, 700), NEGADO) == FORTE


def test_pedaco_sozinho_ainda_diz_o_dia():
    assert acessos.em_duvida(acessos.ler([linha(status=206)])) == [(SITE, FIM)]


def test_pedaco_do_tamanho_da_pagina_inicial_continua_em_duvida():
    assert regras(linha(status=206, tamanho=5000)) == DUVIDA


@pytest.mark.parametrize("nada", [linha("/wp-config.php", tamanho=0), linha(metodo="HEAD"), linha(metodo="POST"), linha(status=301),
                                  linha(status=403), linha("/produtos")])
def test_o_que_nao_e_entrega(nada):
    assert regras(nada) == []


@pytest.mark.parametrize("conexao, informado, quem", [
    (CLOUDFLARE, IP, f"{IP} (endereço informado pelo Cloudflare)"),
    ("[2606:4700::1]:443", "2001:4860::8", "2001:4860::8 (endereço informado pelo Cloudflare)"),
    ("8.8.4.4:5123", IP, "8.8.4.4 (endereço da conexão)"),               # o cabeçalho veio de fora do Cloudflare: forjado
    ("10.0.0.2:5123", IP, "não dá para saber quem"),
    (CLOUDFLARE, "", "não dá para saber quem"),
    (CLOUDFLARE, "<b>marcador</b>", "não dá para saber quem"),
    ("", "", "não dá para saber quem"),
])
def test_quem_foi_vem_so_do_que_o_visitante_nao_escreve(conexao, informado, quem):
    [achado] = julgar(linha(conexao=conexao, informado=informado))

    assert achado["quem"] == quem


@pytest.mark.parametrize("site", ["marcador", "203.0.113.9", '"} |= `x', "a" * 300 + ".test", "<b>.test", ""])
def test_site_sem_forma_de_dominio_nao_aparece_nem_vai_para_consulta(site):
    lidos = acessos.ler([linha(site=site)])

    assert acessos.achados("cluster", lidos, {})[0]["objeto"] == "site não identificado · arquivo .env"
    assert acessos.em_duvida(lidos) == []


def test_em_duvida_comeca_pelo_site_com_mais_entregas():
    lidos = acessos.ler([linha(site="b.test"), linha(site="a.test"), linha(site="a.test", quando=FIM - 5)])

    assert acessos.em_duvida(lidos) == [("a.test", FIM), ("b.test", FIM)]


def test_muitos_tamanhos_guarda_os_dez_mais_novos_e_diz_que_varia():
    [achado] = julgar(*(linha(tamanho=100 * 2 ** n, quando=FIM + n) for n in range(12)), paginas={})

    assert [e["tamanho"] for e in achado["entregas"]] == [100 * 2 ** n for n in range(11, 1, -1)]
    assert achado["variavel"] is True


def test_linha_fora_do_formato_e_ignorada():
    assert acessos.ler([(FIM, '{"RequestPath":"/.env"}'), (FIM, "a\tb"), (FIM, "s\t/.env\tGET\tok\t1\t\t")]) == []
