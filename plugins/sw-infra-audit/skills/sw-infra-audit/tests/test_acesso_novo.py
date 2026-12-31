# tests/test_acesso_novo.py
"""O que dá poder sobre o servidor: nome é texto de estranho, e o que não foi lido não vira novidade."""
import ast
import inspect

import pytest

from lib import acesso_novo as an

HASH = "a" * 64
IMPRESSAO = "SHA256:" + "b" * 43
CONFIG = "port 22\nauthorizedkeysfile .ssh/authorized_keys /etc/ssh/chaves/%u\nauthorizedkeyscommand none\ntrustedusercakeys none\n"


def test_o_modulo_nao_fala_com_servidor():
    arvore = ast.parse(inspect.getsource(an))
    importados = {n.name for no in ast.walk(arvore) if isinstance(no, ast.Import) for n in no.names}
    importados |= {f"{no.module}.{n.name}" for no in ast.walk(arvore) if isinstance(no, ast.ImportFrom) for n in no.names}

    assert importados == {"hashlib", "re", "lib.html_comum.plural"}


@pytest.mark.parametrize("nome, sai", [("deploy@casa", "deploy@casa"), ("a b", an.FORA_DO_PADRAO), ("x\ny", an.FORA_DO_PADRAO),
                                       ("<b>", an.FORA_DO_PADRAO), ("", an.FORA_DO_PADRAO), ("z" * 70, "z" * 60)])
def test_nome_so_sai_no_padrao(nome, sai):
    assert an.exibir(nome) == sai


def test_contas_sao_as_que_abrem_sessao():
    saida = "root:x:0:0:root:/root:/bin/bash\nwww:x:33:33::/var/www:/usr/sbin/nologin\nsync:x:4:4::/bin:/bin/sync\nana:x:9:9::/srv/ana:/bin/sh\n"

    assert an.contas(saida) == [("root", "/root"), ("ana", "/srv/ana")]


def test_conta_de_nome_estranho_vira_codigo():
    assert an.identificar("ana") == "ana"
    assert "<" not in an.identificar("<b>") and an.identificar("<b>") != an.identificar("<i>")


@pytest.mark.parametrize("config, modelos, faltas", [
    (CONFIG, [".ssh/authorized_keys", "/etc/ssh/chaves/%u"], []),
    (CONFIG.replace("command none", "command /usr/bin/busca"), [".ssh/authorized_keys", "/etc/ssh/chaves/%u"], ["AuthorizedKeysCommand"]),
    (CONFIG.replace("cakeys none", "cakeys /etc/ssh/ca.pub"), [".ssh/authorized_keys", "/etc/ssh/chaves/%u"], ["TrustedUserCAKeys"]),
    (None, [".ssh/authorized_keys", ".ssh/authorized_keys2"], ["sshd -T"]),
])
def test_onde_ficam_as_chaves(config, modelos, faltas):
    lidos, motivos = an.onde_ficam_as_chaves(config)

    assert lidos == modelos and len(motivos) == len(faltas) and all(f in m for f, m in zip(faltas, motivos))


@pytest.mark.parametrize("modelo, pasta, caminho", [
    (".ssh/authorized_keys", "/srv/ana", "/srv/ana/.ssh/authorized_keys"), ("/etc/ssh/%u", "/srv/ana", "/etc/ssh/ana"),
    ("%h/k", "/srv/ana", "/srv/ana/k"), ("/etc/../x", "/r", None), ("/etc/%U", "/r", None), ("k;id", "/r", None)])
def test_caminho_das_chaves(modelo, pasta, caminho):
    assert an.caminho_das_chaves(modelo, "ana", pasta) == caminho


@pytest.mark.parametrize("comentario, nome", [("ana@casa", "ana@casa"), ("no comment", "sem nome"), ("no-pty", "sem nome"),
                                              ("MARCADOR <b>", an.FORA_DO_PADRAO)])
def test_nome_da_chave(comentario, nome):
    assert an.impressoes(f"256 {IMPRESSAO} {comentario} (ED25519)\nlixo\n") == {IMPRESSAO: {"nome": nome, "valor": ""}}


def test_tarefas_por_pasta():
    erro = "find: '/etc/anacrontab': No such file or directory\nfind: '/var/spool/cron/crontabs': Permission denied\n"
    lidas = an.tarefas(f"{HASH}  /etc/cron.d/limpa\n\\{HASH}  /etc/cron.d/a\\nMARCADOR\n", erro, True, an.PASTAS[:-1], "m")

    assert [i["nome"] for i in lidas["/etc/cron.d"]["itens"].values()] == ["/etc/cron.d/limpa", an.FORA_DO_PADRAO]
    assert lidas["/etc/anacrontab"] == an.escopo()
    assert lidas["/var/spool/cron/crontabs"]["lido"] == "nao" and lidas["/var/spool/cron"]["lido"] == "sim"


def test_pasta_negada_nega_as_de_dentro_e_link_para_pasta_nao_atrapalha():
    lidas = an.tarefas("", "find: '/var/spool/cron': Permission denied\nsha256sum: /etc/cron.d/x: Is a directory\n", True, an.PASTAS, "m")

    assert {p for p, e in lidas.items() if e["lido"] == "nao"} == {"/var/spool/cron", "/var/spool/cron/crontabs"}


@pytest.mark.parametrize("saida, erro, falhou", [(None, "", True), ("", "find: erro que ninguém conhece\n", True), ("", "", True),
                                                 ("comando negado\n", "", False)], ids=["falhou", "erro-novo", "calado", "recusa-no-stdout"])
def test_tarefas_sem_resposta_reconhecida_nao_contam_como_lidas(saida, erro, falhou):
    lidas = an.tarefas(saida, erro, falhou, an.PASTAS, "o motivo")

    assert {(e["lido"], e["motivo"]) for e in lidas.values()} == {("nao", "o motivo")}


def test_nome_com_quebra_disfarcada_nao_esconde_a_tarefa():
    lida = an.tarefas(f"{HASH}  /etc/cron.d/a\x0bz\n{'c' * 64}  /etc/cron.d/a\n", "", False, an.PASTAS, "m")["/etc/cron.d"]

    assert [i["nome"] for i in lida["itens"].values()] == [an.FORA_DO_PADRAO, "/etc/cron.d/a"]


def ss(endereco, programa=None):
    return f"LISTEN 0 128 {endereco} 0.0.0.0:* " + (f'users:(("{programa}",pid=1,fd=3))' if programa else "") + "\n"


def test_portas():
    saida = (ss("0.0.0.0:22", "sshd") + ss("127.0.0.1:631", "cups") + ss("[::1]:631", "cups") + ss("127.0.0.53%lo:53", "resolve")
             + ss("[::ffff:127.0.0.1]:8005", "java") + ss("*:40001", "node") + ss("0.0.0.0:80", "docker-proxy") + ss("[::]:443", "dockerd")
             + ss("*:99", "a b") + ss("*:81"))
    lido = an.portas(saida, {80, 81})

    assert {i["nome"] for i in lido["itens"].values()} == {"porta 22 (sshd)", "porta 40001 (node)", "porta 443 (dockerd)",
                                                           f"porta 99 ({an.FORA_DO_PADRAO})"}
    assert lido["sem_ler"] == [] and set(an.portas(ss("*:45000", "node"), set())["itens"]) < set(lido["itens"])   # a sorteada vale pelo programa


def test_programa_que_se_diz_docker_proxy_aparece():
    assert [i["nome"] for i in an.portas(ss("0.0.0.0:4444", "docker-proxy"), {80})["itens"].values()] == ["porta 4444 (docker-proxy)"]
    assert an.portas(ss("0.0.0.0:4444", "docker-proxy") + ss("*:80"), None)["sem_ler"] == ["tcp/4444", "tcp/80"]


def test_porta_alta_sem_programa_nao_fecha_a_de_ninguem():
    antes = an.portas(ss("*:40001", "node") + ss("*:22", "sshd"), set())
    [aberto] = [a for a in rodar("portas", antes, an.escopo()) if "node" in a["onde"]]
    sem_root = an.portas(ss("*:40001") + ss("*:22"), set())

    assert rodar("portas", sem_root, antes, [aberto]) == [aberto]
    assert rodar("portas", an.portas(ss("*:40001", "node") + ss("*:22"), set()), sem_root, [aberto]) == [aberto]
    assert regras(rodar("portas", an.portas(ss("*:4444"), set()), sem_root)) == ["porta_nova"]


def test_faixa_de_portas_do_docker():
    itens = an.portas_do_container("fila", "0.0.0.0:9000-9001->9000-9001/tcp, [::]:9000-9001->9000-9001/tcp")

    assert sorted(i["porta"] for i in itens.values()) == [9000, 9001]


@pytest.mark.parametrize("args, poderes", [
    ((False, "", None, [{"type": "bind", "source": "/etc/localtime"}, {"type": "volume", "source": "/etc"}]), ""),
    ((True, "host", ["NET_ADMIN", "CAP_SYS_ADMIN"], []), "capacidade SYS_ADMIN, modo privilegiado, vê os programas do servidor"),
    ((False, "", [], [{"type": "bind", "source": "/run/docker.sock"}, {"type": "bind", "source": "/etc/"}]), "controla o Docker, pasta /etc montada"),
    ((False, "", [], [{"type": "bind", "source": "/"}]), "pasta / montada")])
def test_poderes_do_container(args, poderes):
    assert an.poderes_do_container(*args) == poderes


def test_porta_de_container_sorteada_vale_pela_interna():
    antes, depois = (set(an.portas_do_container("web", f"0.0.0.0:{p}->80/tcp, 127.0.0.1:9->9/tcp, 53/udp")) for p in (40001, 40002))

    assert antes == depois and len(antes) == 1


# ---------------------------------------------------------------- comparar
ONTEM, HOJE = "2026-12-01T10:00:00Z", "2026-12-08T10:00:00Z"


def item(nome="n", valor=""):
    return {"nome": nome, "valor": valor}


def rodar(fonte, agora, antes, abertos=(), contas=None, onde="x"):
    base = {(fonte, onde): [(antes, ONTEM)]} if antes else {}
    return an.comparar("srv", {"fontes": {fonte: {onde: agora}}, "contas": None}, base, contas, list(abertos), HOJE)


def regras(achados):
    return [a["regra"] for a in achados]


@pytest.mark.parametrize("fonte, antes, agora, espera", [
    ("chaves", {}, {"k": item()}, ["chave_nova"]), ("chaves", {"k": item()}, {"k": item()}, []),
    ("tarefas", {"t": item(valor="1")}, {"t": item(valor="2")}, ["tarefa_nova"]), ("portas", {}, {"tcp/9": item()}, ["porta_nova"]),
    ("containers", {"c": item(valor="a")}, {"c": item(valor="a, b")}, ["container_com_poder"]),
    ("containers", {"c": item(valor="a, b")}, {"c": item(valor="a")}, []), ("chaves", {"k": item()}, {}, []),
])
def test_o_que_e_novidade(fonte, antes, agora, espera):
    assert regras(rodar(fonte, an.escopo(itens=agora), an.escopo(itens=antes))) == espera


def test_primeira_leitura_junta_tudo_num_item_e_cala_as_portas():
    agora = {"contas": ["root"], "fontes": {"chaves": {"root": an.escopo(itens={"k": item("ana")})}, "portas": {"servidor": an.escopo(itens={"p": item()})},
                                            "containers": {"containers": an.escopo(itens={"c": item("web", "controla o Docker")})}}}
    [achado] = an.comparar("srv", agora, {}, None, [], HOJE)

    assert achado["regra"] == "acesso_inicial" and achado["severidade"] == "low"
    assert achado["lista"] == ["Chave de acesso ana da conta root, código k", "Container web: controla o Docker"]
    assert regras(rodar("portas", an.escopo(itens={"p": item()}), None)) == []


def test_conta_nova_com_chave_e_chave_nova():
    agora = an.escopo(itens={"k": item()})

    assert regras(rodar("chaves", agora, None, contas=(["root"], ONTEM), onde="ana")) == ["chave_nova"]
    assert regras(rodar("chaves", agora, None, contas=(["ana"], ONTEM), onde="ana")) == ["acesso_inicial"]
    # apagada e recriada com a mesma chave
    assert regras(rodar("chaves", agora, an.escopo(itens={"k": item()}), contas=(["root"], ONTEM), onde="ana")) == ["chave_nova"]


@pytest.mark.parametrize("agora, continua", [
    (an.escopo("nao", "x"), True), (an.escopo("parte", "x"), True), (an.escopo(sem_ler=["k"]), True), (an.escopo(), False),
    (an.escopo(itens={"k": item()}), True)], ids=["nao-lido", "em-parte", "nao-respondeu", "sumiu", "igual"])
def test_fecha_so_quando_some_de_uma_leitura_inteira(agora, continua):
    [aberto] = rodar("chaves", an.escopo(itens={"k": item()}), an.escopo())

    assert rodar("chaves", agora, an.escopo(itens={"k": item()}), [aberto]) == ([aberto] if continua else [])


@pytest.mark.parametrize("agora", [an.escopo("parte", "x"), an.escopo(sem_ler=["k"])], ids=["em-parte", "nao-respondeu"])
def test_leitura_incompleta_nao_fecha_nem_sem_a_base(agora):
    [aberto] = rodar("chaves", an.escopo(itens={"k": item()}), an.escopo())

    assert rodar("chaves", agora, an.escopo(), [aberto]) == [aberto]


def test_chave_que_volta_depois_de_apagada_avisa_de_novo():
    [primeira] = rodar("chaves", an.escopo(itens={"k": item()}), an.escopo())
    [segunda] = an.comparar("srv", {"fontes": {"chaves": {"x": an.escopo(itens={"k": item()})}}, "contas": None},
                            {("chaves", "x"): [(an.escopo(), HOJE)]}, None, [], "2026-12-15T10:00:00Z")

    assert primeira["objeto"] != segunda["objeto"]


def test_tarefa_alterada_de_novo_troca_o_item_e_restaurada_fecha():
    [aberto] = rodar("tarefas", an.escopo(itens={"t": item(valor="2")}), an.escopo(itens={"t": item(valor="1")}))
    base = an.escopo(itens={"t": item(valor="2")})

    [outro] = rodar("tarefas", an.escopo(itens={"t": item(valor="3")}), base, [aberto])
    assert outro["objeto"] != aberto["objeto"] and outro["valor_antes"] == "1"
    assert rodar("tarefas", an.escopo(itens={"t": item(valor="1")}), base, [aberto]) == []


def test_container_que_perde_poder():
    [aberto] = rodar("containers", an.escopo(itens={"c": item(valor="a, b, c")}), an.escopo(itens={"c": item(valor="a")}))
    base = an.escopo(itens={"c": item(valor="a, b, c")})

    [menor] = rodar("containers", an.escopo(itens={"c": item(valor="a, b")}), base, [aberto])
    assert menor["objeto"] == aberto["objeto"] and menor["aconteceu"].endswith(": a, b.")      # o "fui eu" continua valendo
    assert rodar("containers", an.escopo(itens={"c": item(valor="a")}), base, [aberto]) == []


def test_o_que_a_auditoria_anterior_nao_leu_nao_e_novo_nem_some():
    com = an.escopo(itens={"tcp/9": item("porta 9", "a")})
    for fonte, antes in (("containers", an.escopo(sem_ler=["tcp/9"])), ("portas", an.escopo("parte", "x")), ("chaves", an.escopo("parte", "x"))):
        [achado] = rodar(fonte, com, antes)
        assert achado["regra"] == "acesso_inicial" and "não conseguiram ler" in achado["aconteceu"] and len(achado["lista"]) == 1


def test_a_leitura_inteira_mais_antiga_responde_pelo_que_a_mais_nova_nao_leu():
    base = {("portas", "x"): [(an.escopo("parte", "x"), HOJE), (an.escopo(), ONTEM)]}
    [achado] = an.comparar("srv", {"fontes": {"portas": {"x": an.escopo(itens={"tcp/9": item("porta 9")})}}, "contas": None}, base, None, [], HOJE)

    assert achado["regra"] == "porta_nova" and "01/12/2026" in achado["aconteceu"]


def test_o_que_nao_respondeu_hoje_guarda_o_valor_para_amanha():
    agora = an.escopo(sem_ler=["c"])

    assert rodar("containers", agora, an.escopo(itens={"c": item(valor="a")})) == [] and agora["itens"]["c"]["valor"] == "a"


# ---------------------------------------------------------------- um dono só
def alvos(servicos=({"name": "web"},), portas_lidas="sim", soltos_do_cluster=(), ligado=True, swarm=True, solto="falso", maquina="no-1"):
    porta = {"nome": "p", "valor": "", "porta": 443, "do_swarm": True, "sem_programa": False}
    host = {"nome": "srv", "tipo": "host", "fatos": {"acesso_novo": {"maquina": maquina, "faltas": [], "fontes": {
        "containers": {"containers": an.juntar_containers([("web.1", "a", "", "web"), ("falso", "a", "", "MARCADOR")])[0]},
        "portas": {"servidor": an.escopo(itens={"tcp/443": porta, "tcp/2375": {**porta, "porta": 2375}})}}}}}
    do_cluster = {"portas": {"servicos": an.escopo(portas_lidas, itens={"x": {"nome": "p", "valor": "", "porta": 443}} if servicos else {})},
                  "containers": {f"maquina {m}": an.juntar_containers([(solto, "a", "", "")])[0] for m in soltos_do_cluster}}
    cluster = {"nome": "c", "tipo": "docker", "fatos": {"services": list(servicos) if swarm else "não é Swarm", "nodes": [{"hostname": "no-1"}],
                                                        "acesso_novo": {"maquina": "no-1", "fontes": do_cluster}}}
    an.repartir([host, cluster] if ligado else [host])
    return host["fatos"]["acesso_novo"]


def nomes(lido, fonte):
    return [i["nome"] for e in lido["fontes"][fonte].values() for i in e["itens"].values()]


def test_cluster_lido_fica_com_o_que_e_dele_e_so_com_isso():
    lido = alvos()

    assert nomes(lido, "containers") == ["falso"] and list(lido["fontes"]["portas"]["servidor"]["itens"]) == ["tcp/2375"]
    assert an.faltas(lido) == [] and "MARCADOR" not in str(lido)


@pytest.mark.parametrize("caso", [{"ligado": False}, {"servicos": (), "portas_lidas": "parte"}])
def test_swarm_sem_cluster_lido_por_inteiro_e_nao_verificado(caso):
    lido = alvos(**caso)

    assert nomes(lido, "containers") == [] and nomes(lido, "portas") == []
    assert any("Swarm" in falta for falta in an.faltas(lido))


@pytest.mark.parametrize("swarm", [True, False])
def test_so_cede_o_container_que_o_docker_viu_naquela_maquina(swarm):
    cedido = alvos(soltos_do_cluster=["no-1"], swarm=swarm)

    assert "falso" not in nomes(cedido, "containers") and an.codigo("falso") in cedido["fontes"]["containers"]["containers"]["cedidos"]
    assert "falso" in str(alvos(soltos_do_cluster=["no-2"], swarm=True))
    assert "falso" in nomes(alvos(soltos_do_cluster=["no-1"], solto="outro"), "containers")     # outra máquina com o mesmo nome


def test_aviso_do_servidor_fecha_quando_o_container_cedido_some():
    [aberto] = rodar("containers", an.escopo(itens={"c": item(valor="a")}), an.escopo())
    cedido = {**an.escopo(), "cedidos": ["c"]}

    assert rodar("containers", cedido, an.escopo(itens={"c": item(valor="a")}), [aberto]) == [aberto]
    assert rodar("containers", an.escopo(), cedido, [aberto]) == []
    assert "container_com_poder" not in regras(rodar("containers", an.escopo(itens={"z": item(valor="a")}), {**an.escopo(), "cedidos": ["z"]}))


def test_sem_o_nome_da_maquina_o_que_e_do_swarm_nao_e_verificado():
    lido = alvos(maquina=None)

    assert nomes(lido, "containers") == nomes(lido, "portas") == [] and any("Swarm" in f for f in an.faltas(lido))


def test_deploy_no_swarm_nao_gera_novidade():
    def rodada(task):
        lido = an.escopo(itens=an.juntar_containers([(f"web.1.{task}", "a", "", "web"), ("solto", "a", "", "")])[0]["itens"])
        host = {"tipo": "host", "fatos": {"acesso_novo": {"maquina": "no-1", "faltas": [], "contas": None, "fontes": {"containers": {"containers": lido}}}}}
        cluster = {"tipo": "docker", "fatos": {"services": [{"name": "web"}], "nodes": [{"hostname": "no-1"}], "acesso_novo": {
            "maquina": None, "fontes": {"portas": {"servicos": an.escopo()}, "containers": {}}}}}
        an.repartir([host, cluster])
        return host["fatos"]["acesso_novo"]

    antes, depois = rodada("aaa"), rodada("bbb")
    assert an.comparar("srv", depois, {("containers", "containers"): [(antes["fontes"]["containers"]["containers"], ONTEM)]}, None, [], HOJE) == []
