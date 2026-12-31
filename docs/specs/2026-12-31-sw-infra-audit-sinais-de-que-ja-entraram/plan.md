# Plano de implementação — sinais de que já entraram

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [x]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** a parte "Invasão" avisa quando surge, entre uma auditoria e outra, chave, tarefa agendada, porta ou container que dá poder sobre o servidor.

**Arquitetura:** a leitura fica nos coletores (SSH e Docker) e grava impressões digitais em `fatos.acesso_novo`. O módulo puro `lib/acesso_novo.py` interpreta e compara; `lib/historico.py` busca a última rodada que leu cada fonte e carrega o que segue aberto. O relatório só mostra.

**Stack:** Python só com biblioteca padrão e pytest. Os caminhos são relativos à raiz da skill `sw-infra-audit`, na pasta de skills do usuário, fora do git. O repositório só recebe por `make sync`.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Conteúdo de tarefa, opção de chave e nome fora do padrão não saem em lugar nenhum | Task 5, Step 1 (`test_texto_de_estranho_nao_entra_no_resultado`) e Task 8, Step 1 (`test_texto_do_invasor.py`: JSON, HTML, página do PDF, stdout e stderr) |
| Escopo não lido nunca gera "novo", "sumiu" nem `ok` | Task 3, Step 1 (`test_fecha_so_quando_some_de_uma_leitura_inteira`, `test_o_que_nao_respondeu_ontem_nao_e_novo_hoje`, `test_porta_alta_sem_programa_nao_fecha_a_de_ninguem`), Task 5, Step 1 (cada falha) e Task 7, Step 1 (estado `sem_medida`) |
| Duas auditorias seguidas, com um deploy no meio, não geram item novo | Task 3, Step 1 (`test_deploy_no_swarm_nao_gera_novidade`, porta sorteada), Task 6, Step 1 e Task 10, Step 3 (duas rodadas reais seguidas) |
| `acesso_novo.py` não importa `runner`, `subprocess` nem rede | Task 3, Step 1 (`test_o_modulo_nao_fala_com_servidor`) |
| As leituras cabem em 60 s ou viram não verificado | Task 5, Step 1 (relógio falso) |

**Diferença do spec:** o dado fica em `fatos.acesso_novo`, e não em `fatos.acesso`, que já existe no servidor e guarda uma frase sobre a identidade SSH.

**Limite conhecido:** um container solto com a etiqueta de um serviço que existe no cluster passa como sendo dele, sem aviso. A etiqueta de um serviço que não existe é tratada como solta.

---

### Task 1 (spike): o que cada comando lê num servidor real

**Arquivos:**
- Alterar: `docs/specs/2026-12-31-sw-infra-audit-sinais-de-que-ja-entraram/spec.md`

**Depende de:** nada

- [x] **Step 1: medir, só leitura, com a autorização do dono**

Feito em 2026-12-31, como root, num servidor: todos os comandos leram tudo, e cada conexão custou cerca de 2,8 s. Por isso as leituras vão em lote. O resultado está em "Revisões do spec".

- [x] **Step 2: decidir**

Deu certo: o plano segue. Falta provar em servidor real o caso sem root e o de container solto; os dois ficam cobertos por teste com a saída de erro gravada, e texto de erro desconhecido vira "não verificado".

---

### Task 2: ler o que o comando escreveu antes de falhar

**Arquivos:**
- Alterar: `scripts/lib/runner.py`
- Alterar: `scripts/lib/catalogo_host.py`
- Alterar: `scripts/lib/vagas.py`
- Alterar: `references/host/linux.toml`
- Teste: `tests/apoio_host.py`
- Teste: `tests/test_runner_ssh.py`
- Teste: `tests/test_vagas.py`
- Teste: `tests/test_catalogo_host.py`
- Teste: `tests/test_catalogo_host_moldes.py`

**Depende de:** nada

**Contrato que esta task publica:** `run_ssh(..., parcial=None)`: com uma lista, devolve a saída de quem saiu com erro e põe o stderr nela (255 continua `None`); comandos `maquina`, `contas`, `tarefas_cron`, `tarefas_systemd`, `containers_soltos`; moldes `chaves_linhas {arquivos_de_chaves}`, `chaves_impressoes {arquivo_de_chaves}`, `containers_poderes {containers}`; em `tests/apoio_host.py`, `Parcial(saida, erro)`

- [x] **Step 1: escrever o teste que falha**

Aplique em `tests/apoio_host.py`:

````diff
--- a/tests/apoio_host.py
+++ b/tests/apoio_host.py
@@ -15,6 +15,13 @@
     codigo: int = 1
 
 
+class Parcial(NamedTuple):
+    """Comando que falhou no meio: escreveu parte da saída e o motivo no stderr."""
+    saida: str
+    erro: str
+    codigo: int = 1
+
+
 def runner_falso(saidas, conexao=True, chamadas=None, registro=None):
     catalogo = catalogo_host.carregar()
     por_texto = {v: k for k, v in catalogo["comandos"].items()}
@@ -25,9 +32,10 @@
             return por_texto[comando]
         if "sql" in vagas:
             return vagas["sql"].replace("{colecao}", str(vagas.get("colecao", "{colecao}")))
-        return f"{por_molde[comando]}:{next(iter(vagas.values()))}"
+        valor = next(iter(vagas.values()))
+        return f"{por_molde[comando]}:{' '.join(valor) if isinstance(valor, list) else valor}"
 
-    def run_ssh(destino, porta, comando, timeout, errors=None, vagas=None, entrada=None, nova=False, avisos=None):
+    def run_ssh(destino, porta, comando, timeout, errors=None, vagas=None, entrada=None, nova=False, avisos=None, parcial=None):
         chave = _chave(comando, vagas)
         if chamadas is not None:
             chamadas.append(chave)
@@ -41,6 +49,11 @@
         saida = saidas.get(chave)
         if callable(saida):
             saida = saida(nova)
+        if isinstance(saida, Parcial):
+            if parcial is not None:
+                parcial += [saida.erro, saida.codigo]
+                return saida.saida
+            saida = Falha(saida.erro)
         if saida is None or isinstance(saida, Falha):
             if errors is not None:
                 falha = saida if isinstance(saida, Falha) else Falha(f"{chave} falhou")
````

Aplique em `tests/test_runner_ssh.py`:

````diff
--- a/tests/test_runner_ssh.py
+++ b/tests/test_runner_ssh.py
@@ -65,3 +65,24 @@
 
     assert "ControlMaster=no" in m.call_args[0][0] and "ControlPath=none" in m.call_args[0][0]
     assert (saida, avisos) == ("root\n", ["Hint: aviso"])
+
+
+@pytest.mark.parametrize("codigo, devolve", [(1, "a\n"), (127, "a\n"), (0, "a\n"), (255, None)])
+def test_so_quem_pede_a_saida_pela_metade_a_recebe(codigo, devolve):
+    parcial = []
+    with mock.patch("lib.runner.subprocess.run", return_value=_ok("a\n", codigo, "find: 'x': Permission denied\n")) as m:
+        pedindo = runner.run_ssh("usuario@srv", None, "id -un", timeout=20, errors=[], parcial=parcial)
+        sem_pedir = runner.run_ssh("usuario@srv", None, "id -un", timeout=20, errors=[])
+
+    assert ["LogLevel=ERROR" in c[0][0] for c in m.call_args_list] == [True, False]      # sem o aviso de boas-vindas
+    assert pedindo == devolve and sem_pedir == ("a\n" if codigo == 0 else None)
+    assert parcial == (["find: 'x': Permission denied\n", codigo] if codigo in (1, 127) else [])
+
+
+def test_byte_invalido_na_saida_nao_derruba_a_leitura(tmp_path, monkeypatch):
+    ssh = tmp_path / "ssh"
+    ssh.write_text("#!/bin/sh\nprintf 'a\\377b\\n'\n")
+    ssh.chmod(0o755)
+    monkeypatch.setenv("PATH", f"{tmp_path}:/usr/bin:/bin")
+
+    assert runner.run_ssh("usuario@srv", None, "id -un", timeout=20) == "a\\xffb\n"
````

Aplique em `tests/test_vagas.py`:

````diff
--- a/tests/test_vagas.py
+++ b/tests/test_vagas.py
@@ -1,6 +1,6 @@
 import pytest
 
-from lib import vagas
+from lib import catalogo_host, vagas
 
 
 def test_vaga_e_nome_entre_uma_chave_e_o_formato_do_docker_nao_e():
@@ -29,3 +29,18 @@
                             "information_schema.tables GROUP BY table_schema") is True
     assert vagas.sql_valido("SELECT count(*), current_setting('max_connections') "
                             "FROM pg_stat_activity") is True
+
+
+@pytest.mark.parametrize("molde, valor, aceita", [
+    ("chaves_impressoes", "/root/.ssh/authorized_keys", True), ("chaves_impressoes", "/root/a b", False),
+    ("chaves_linhas", ["/a", "/b"], True), ("chaves_linhas", ["/a", "/b;id"], False), ("chaves_linhas", [], False),
+    ("containers_poderes", ["a" * 64], True), ("containers_poderes", ["a" * 64, "--format"], False),
+    ("containers_poderes", "a" * 64, False)])
+def test_vagas_da_leitura_de_acesso(molde, valor, aceita):
+    texto = catalogo_host.carregar()["moldes"][molde]
+    [vaga] = vagas.nomes(texto)
+    if aceita:
+        assert vagas.preencher(texto, {vaga: valor}).endswith(" " + (" ".join(valor) if isinstance(valor, list) else valor))
+    else:
+        with pytest.raises(vagas.VagaInvalida, match=vaga):
+            vagas.preencher(texto, {vaga: valor})
````

Aplique em `tests/test_catalogo_host.py`:

````diff
--- a/tests/test_catalogo_host.py
+++ b/tests/test_catalogo_host.py
@@ -4,7 +4,8 @@
 
 CHAVES = {"usuario", "kernel", "sistema", "disco", "memoria", "carga", "cpus", "boot",
           "servicos", "portas", "containers", "processos",
-          "ssh_hora", "ssh_registro", "ssh_entradas", "ssh_cobertura", "ssh_inicio", "ssh_config"}
+          "ssh_hora", "ssh_registro", "ssh_entradas", "ssh_cobertura", "ssh_inicio", "ssh_config",
+          "maquina", "contas", "tarefas_cron", "tarefas_systemd", "containers_soltos"}
 
 
 def test_o_catalogo_da_skill_traz_todos_os_comandos_e_a_lista_ignorar():
````

Aplique em `tests/test_catalogo_host_moldes.py`:

````diff
--- a/tests/test_catalogo_host_moldes.py
+++ b/tests/test_catalogo_host_moldes.py
@@ -6,7 +6,8 @@
 def test_o_catalogo_traz_os_moldes_da_camada_comum_e_o_ps_literal():
     catalogo = catalogo_host.carregar()
     assert set(catalogo["moldes"]) == {"servico_unidade", "servico_container",
-                                       "memoria_container", "backup"}
+                                       "memoria_container", "backup", "chaves_linhas", "chaves_impressoes",
+                                       "containers_poderes"}
     assert catalogo["moldes"]["backup"] == "ls -l --time-style=full-iso {backup_pasta}"
     assert catalogo["comandos"]["processos"] == "ps -e -o comm=,rss=,etimes="
 
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_runner_ssh.py tests/test_vagas.py tests/test_catalogo_host.py tests/test_catalogo_host_moldes.py`
Esperado: FALHA, porque `run_ssh` não conhece `parcial`, e o catálogo não tem os comandos (`15 failed, 44 passed`)

- [x] **Step 3: escrever o código**

Aplique em `scripts/lib/runner.py`:

````diff
--- a/scripts/lib/runner.py
+++ b/scripts/lib/runner.py
@@ -94,7 +94,7 @@
             *(["-p", str(porta)] if porta else []), destino, comando]
 
 
-def run_ssh(destino, porta, comando, timeout, errors=None, vagas=None, entrada=None, nova=False, avisos=None):
+def run_ssh(destino, porta, comando, timeout, errors=None, vagas=None, entrada=None, nova=False, avisos=None, parcial=None):
     """Roda UM comando de host. Sem `vagas`, o comando é um texto literal do catálogo de host; com
     `vagas`, é um molde dos catálogos, e `lib/vagas.py` o preenche com valores validados. Destino,
     porta e comando são conferidos ANTES do subprocesso; fora do permitido é bug de dev e levanta
@@ -103,7 +103,8 @@
     `entrada` vai pelo stdin do ssh (o arquivo de opções com a senha do banco) e nunca pelo argv. Sem
     ela, o stdin é fechado: herdado da skill, um comando remoto poderia ler o terminal de quem audita.
 
-    `avisos` recebe o que o comando que deu certo escreveu no stderr.
+    `avisos` recebe o que o comando que deu certo escreveu no stderr. `parcial`, o do que falhou no meio, e o código: com
+    ela, a saída já escrita é devolvida, e quem chama decide o que faltou.
     """
     from lib import vagas as vagas_mod
     from lib.alvos import DESTINO
@@ -126,9 +127,12 @@
         raise NotAllowed("a entrada do comando remoto precisa ser texto")
     label = f"ssh {destino}"
     cmd = argv_ssh(destino, porta, remoto, conexao=max(1, min(10, int(timeout))), nova=nova)
+    if parcial is not None:            # o aviso de boas-vindas do servidor sai no stderr e se misturaria aos erros
+        cmd[1:1] = ["-o", "LogLevel=ERROR"]
     kwargs = {"input": entrada} if entrada is not None else {"stdin": subprocess.DEVNULL}
     try:
-        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, shell=False,
+        # nome de arquivo pode ter byte inválido: vira `\\xNN`, e a leitura do servidor continua
+        p = subprocess.run(cmd, capture_output=True, text=True, errors="backslashreplace", timeout=timeout, shell=False,
                            env=ambiente(None), **kwargs)
     except subprocess.TimeoutExpired:
         _err(errors, label, f"timeout após {timeout}s")
@@ -141,6 +145,9 @@
                             f"{_clean(p.stderr)}")
         _codigo(errors, 255)
         return None
+    if p.returncode != 0 and parcial is not None:
+        parcial += [p.stderr, p.returncode]
+        return p.stdout
     if p.returncode != 0:
         _err(errors, label, _clean(p.stderr) or f"saiu com código {p.returncode}")
         _codigo(errors, p.returncode)
````

Aplique em `scripts/lib/catalogo_host.py`:

````diff
--- a/scripts/lib/catalogo_host.py
+++ b/scripts/lib/catalogo_host.py
@@ -12,7 +12,7 @@
 
 ARQUIVO = Path(__file__).resolve().parent.parent.parent / "references" / "host" / "linux.toml"
 PROIBIDOS = set(";|&$`<>%\n\r")
-VAGAS_DO_MOLDE = {"unidade", "container", "backup_pasta"}
+VAGAS_DO_MOLDE = {"unidade", "container", "backup_pasta", "arquivos_de_chaves", "arquivo_de_chaves", "containers"}
 
 
 class CatalogoInvalido(Exception):
````

Aplique em `scripts/lib/vagas.py`:

````diff
--- a/scripts/lib/vagas.py
+++ b/scripts/lib/vagas.py
@@ -12,6 +12,7 @@
 # o mesmo alfabeto do que vem depois de `tipo:` em `alvos.ORIGEM`; começa por letra ou número, então
 # nunca vira opção do comando
 NOME_DE_ORIGEM = re.compile(r"[A-Za-z0-9][A-Za-z0-9._@:-]{0,127}")
+ID_DE_CONTAINER = re.compile(r"[0-9a-f]{12,64}")
 COLECAO = re.compile(r"[A-Za-z0-9_-]{1,64}")
 PASTA = re.compile(r"/[A-Za-z0-9._/-]{0,254}")
 # Dentro de aspas duplas o shell ainda interpreta `$`, crase e `\`, e `"` fecharia as aspas. `%`, `<`
@@ -45,6 +46,12 @@
         ok = isinstance(valor, str) and bool(COLECAO.fullmatch(valor))
     elif nome == "backup_pasta":
         ok = pasta_valida(valor)
+    elif nome == "arquivo_de_chaves":
+        ok = pasta_valida(valor)
+    elif nome == "arquivos_de_chaves":
+        ok = isinstance(valor, list) and bool(valor) and all(pasta_valida(v) for v in valor)
+    elif nome == "containers":
+        ok = isinstance(valor, list) and bool(valor) and all(isinstance(v, str) and ID_DE_CONTAINER.fullmatch(v) for v in valor)
     elif nome == "sql":
         ok = sql_valido(valor) and valor in sqls
     else:
@@ -98,5 +105,6 @@
         raise VagaInvalida("as vagas preenchidas não são as que o molde pede")
     for nome in sorted(pedidas):
         _validar(nome, vagas[nome], ())
-        texto = texto.replace("{" + nome + "}", str(vagas[nome]))
+        valor = vagas[nome]
+        texto = texto.replace("{" + nome + "}", " ".join(valor) if isinstance(valor, list) else str(valor))
     return texto
````

Aplique em `references/host/linux.toml`:

````diff
--- a/references/host/linux.toml
+++ b/references/host/linux.toml
@@ -36,10 +36,22 @@
 ssh_inicio = "journalctl --system --lines=+1 --output=short-unix --no-pager"
 ssh_config = "/usr/sbin/sshd -T"
 
+# O que dá poder sobre o servidor. `LC_ALL=C`: "não existe" e "sem permissão" só se distinguem pelo texto do erro. Das
+# tarefas sai só o hash do conteúdo; dos containers soltos, nada de ambiente nem de comando.
+maquina = "uname -n"
+contas = "getent passwd"
+tarefas_cron = "env LC_ALL=C find /etc/crontab /etc/anacrontab /etc/cron.d /etc/cron.hourly /etc/cron.daily /etc/cron.weekly /etc/cron.monthly /var/spool/cron -type f,l -exec sha256sum {} +"
+tarefas_systemd = "env LC_ALL=C find /etc/systemd/system -type f '(' -name '*.timer' -o -name '*.service' -o -name '*.conf' ')' -exec sha256sum {} +"
+containers_soltos = '''docker ps --no-trunc --format '{{.ID}}\t{{.Names}}\t{{.Ports}}\t{{json (.Label "com.docker.swarm.service.name")}}' '''
+
 # Moldes: comando com VAGA. Cada vaga tem validador em lib/vagas.py, e o runner monta o comando antes
 # do subprocesso. Os caracteres proibidos são os mesmos dos comandos literais.
 [molde]
 servico_unidade = "systemctl show {unidade} --property=ActiveState,ActiveEnterTimestampMonotonic,NRestarts,MemoryCurrent --no-pager"
 servico_container = '''docker inspect --format '{{.RestartCount}} {{json .State}}' {container}'''
 memoria_container = '''docker stats --no-stream --format '{{.MemUsage}}' {container}'''
+# quantas linhas de chave cada arquivo tem: o `ssh-keygen` pula calado a que não entende
+chaves_linhas = "env LC_ALL=C grep -cH '^[[:space:]]*[^#[:space:]]' {arquivos_de_chaves}"
+chaves_impressoes = "env LC_ALL=C ssh-keygen -l -f {arquivo_de_chaves}"
+containers_poderes = '''docker inspect --type container --format '{{.Id}}{{"\t"}}{{.HostConfig.Privileged}}{{"\t"}}{{.HostConfig.PidMode}}{{"\t"}}{{json .HostConfig.CapAdd}}{{"\t"}}{{json .Mounts}}' {containers}'''
 backup = "ls -l --time-style=full-iso {backup_pasta}"
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_runner_ssh.py tests/test_vagas.py tests/test_catalogo_host.py tests/test_catalogo_host_moldes.py`
Esperado: PASSA (`59 passed`)

---

### Task 3: interpretar e comparar o que dá poder

**Arquivos:**
- Criar: `scripts/lib/acesso_novo.py`
- Teste: `tests/test_acesso_novo.py`

**Depende de:** nada

**Contrato que esta task publica:** `contas`, `identificar`, `onde_ficam_as_chaves`, `caminho_das_chaves`, `erros_por_caminho`, `impressoes`, `tarefas`, `portas(saida, publicadas)`, `publicadas(texto)`, `poderes_do_container`, `juntar_containers`, `escopo`, `codigo`, `exibir`, `repartir(alvos)`, `comparar(alvo, agora, base, contas_antes, abertos, em)`, `faltas(lido)`, `PASTAS`, `SEM_PERMISSAO`, `REGRAS_PRODUZIDAS`

O módulo é puro: recebe texto e dicionário, e não importa runner nem rede. O primeiro teste garante isso.

- [x] **Step 1: escrever o teste que falha**

Crie `tests/test_acesso_novo.py`:

````python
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
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_acesso_novo.py`
Esperado: FALHA, porque `lib.acesso_novo` não existe (`1 error`)

- [x] **Step 3: escrever o código**

Crie `scripts/lib/acesso_novo.py`:

````python
"""O que dá poder sobre o servidor (chave, tarefa, porta, container) e o que surgiu entre duas auditorias. Puro.

O nome de cada coisa é escolhido por quem a criou, e pode ser um invasor. Por isso a comparação usa um código, e o nome só
serve para exibir, depois de filtrado. Conteúdo de tarefa e opção de chave não passam por aqui: só o hash.

`fatos.acesso_novo` é `{"maquina", "faltas": [motivo], "contas": [conta] | None, "fontes": {fonte: {escopo: Escopo}}}`, e o Escopo é
`{"lido": "sim" | "parte" | "nao", "motivo", "itens": {código: {"nome", "valor", …}}, "sem_ler": [código]}`.
"""
import hashlib
import re

from lib.html_comum import plural

REGRA_DA_FONTE = {"chaves": "chave_nova", "tarefas": "tarefa_nova", "portas": "porta_nova", "containers": "container_com_poder"}
REGRAS_PRODUZIDAS = {*REGRA_DA_FONTE.values(), "acesso_inicial"}
ALTA_SEM_PROGRAMA = "alta sem programa"
PORTA_ALTA = 32768                    # daqui em diante, o sistema sorteia
FORA_DO_PADRAO = "nome fora do padrão"
SEM_PERMISSAO = "sem permissão de leitura; entrando como root, a skill lê"
PASTAS = ("/etc/crontab", "/etc/anacrontab", "/etc/cron.d", "/etc/cron.hourly", "/etc/cron.daily", "/etc/cron.weekly",
          "/etc/cron.monthly", "/var/spool/cron/crontabs", "/var/spool/cron", "/etc/systemd/system")
# Comparação exata, e não por prefixo: `/etc/localtime` não dá poder nenhum.
PASTAS_COM_PODER = {"/", "/etc", "/etc/ssh", "/etc/systemd", "/etc/cron.d", "/root", "/root/.ssh", "/home", "/var", "/run", "/var/run",
                    "/var/lib/docker", "/var/spool/cron"}
SOCKETS = {"/var/run/docker.sock", "/run/docker.sock"}
CAPACIDADES = {"ALL", "SYS_ADMIN", "SYS_PTRACE", "SYS_MODULE"}
# sem comentário, o `ssh-keygen -l` escreve as opções da chave no lugar do nome
OPCOES_DE_CHAVE = {"agent-forwarding", "cert-authority", "no-agent-forwarding", "no-port-forwarding", "no-pty", "no-user-rc",
                   "no-x11-forwarding", "port-forwarding", "pty", "restrict", "user-rc", "verify-required", "no-touch-required",
                   "x11-forwarding"}
NOME = re.compile(r"[A-Za-z0-9._@/-]+")
CAMINHO = re.compile(r"/[A-Za-z0-9._/-]{0,254}")
IMPRESSAO = re.compile(r"\d+ (SHA256:[A-Za-z0-9+/]{43}) (.*) \([A-Z0-9-]+\)")
SOMA = re.compile(r"\\?([0-9a-f]{64})  (.+)")
ERRO = re.compile(r"(?:grep|find|bfs: error|sha256sum): '?(/.*?)'?: (No such file or directory|Permission denied|Is a directory)\.?")
PUBLICADA = re.compile(r"(\S*):(\d+)(?:-(\d+))?->(\d+)(?:-\d+)?/tcp")


def linhas(texto):
    """Só a quebra de verdade separa: `splitlines` também quebra em caractere que cabe num nome de arquivo."""
    return [linha for linha in (texto or "").split("\n") if linha]


def codigo(*partes):
    return hashlib.sha256("\0".join(partes).encode("utf-8", "surrogateescape")).hexdigest()[:16]


def exibir(nome):
    return nome[:60] if NOME.fullmatch(nome or "") else FORA_DO_PADRAO


def identificar(nome):
    """Nome de conta e de máquina também é escolhido por quem o criou: fora do padrão, o relatório guarda só o código."""
    return nome if NOME.fullmatch(nome) and len(nome) <= 60 else f"{FORA_DO_PADRAO} {codigo(nome)}"


def escopo(lido="sim", motivo=None, itens=None, sem_ler=()):
    return {"lido": lido, "motivo": motivo, "itens": itens or {}, "sem_ler": sorted(sem_ler)}


def erros_por_caminho(stderr):
    """({caminho: "ausente" | "negado" | "pasta"}, entendi). Mensagem desconhecida não pode passar por leitura completa."""
    casadas = [ERRO.fullmatch(linha.strip()) for linha in linhas(stderr) if linha.strip()]
    return ({m[1]: {"N": "ausente", "P": "negado", "I": "pasta"}[m[2][0]] for m in casadas if m}, all(casadas))


# ---------------------------------------------------------------- interpretar o servidor
def contas(saida):
    """[(conta, pasta)] de quem pode abrir uma sessão."""
    campos = [linha.split(":") for linha in linhas(saida)]
    return [(c[0], c[5]) for c in campos if len(c) == 7 and not c[6].endswith(("/nologin", "/false", "/sync", "/halt", "/shutdown"))]


def onde_ficam_as_chaves(config):
    """(modelos de caminho, faltas) a partir do `sshd -T`, ou do padrão do OpenSSH se ele não respondeu."""
    opcoes = dict(linha.split(" ", 1) for linha in linhas(config) if " " in linha)
    if "authorizedkeysfile" not in opcoes:
        return [".ssh/authorized_keys", ".ssh/authorized_keys2"], ["não deu para confirmar onde o SSH guarda as chaves (`sshd -T` não respondeu)"]
    faltas = [f"o SSH também aceita acesso por `{nome}`, que a skill não lê" for chave, nome in
              (("authorizedkeyscommand", "AuthorizedKeysCommand"), ("trustedusercakeys", "TrustedUserCAKeys"))
              if opcoes.get(chave, "none") != "none"]
    return [m for m in opcoes["authorizedkeysfile"].split() if m != "none"], faltas


def caminho_das_chaves(modelo, conta, pasta):
    """O caminho pronto, ou None se ele não puder ir num comando."""
    texto = re.sub(r"%([%hu])", lambda m: {"%": "%", "h": pasta, "u": conta}[m[1]], modelo)
    texto = texto if texto.startswith("/") else f"{pasta.rstrip('/')}/{texto}"
    return texto if CAMINHO.fullmatch(texto) and ".." not in texto.split("/") else None


def impressoes(saida):
    itens = {}
    for linha in linhas(saida):
        if m := IMPRESSAO.fullmatch(linha):
            sem_nome = m[2] == "no comment" or m[2].lower() in OPCOES_DE_CHAVE
            itens[m[1]] = {"nome": "sem nome" if sem_nome else exibir(m[2]), "valor": ""}
    return itens


def tarefas(saida, stderr, falhou, pastas, motivo):
    """{pasta: Escopo}. Pasta que não existe foi lida e está vazia; a negada não foi lida. Com `falhou` e sem erro
    reconhecido, ou com linha estranha, nada foi lido, pelo `motivo`."""
    erros, entendi = erros_por_caminho(stderr)
    somas = [SOMA.fullmatch(linha) for linha in linhas(saida)]
    if not entendi or falhou and not erros or not all(somas):
        return {p: escopo("nao", motivo) for p in pastas}

    def dona(caminho):
        return next((p for p in pastas if caminho == p or caminho.startswith(p + "/")), None)

    saida_por_pasta = {p: escopo() for p in pastas}
    for m in somas:
        if pasta := dona(m[2]):
            saida_por_pasta[pasta]["itens"][codigo(m[2])] = {"nome": exibir(m[2]), "valor": m[1][:16]}
    for caminho, tipo in erros.items():
        if tipo == "negado":                         # a pasta negada esconde também as que estão dentro dela
            for pasta in {dona(caminho), *(p for p in pastas if p.startswith(caminho + "/"))} - {None}:
                saida_por_pasta[pasta] = escopo("nao", SEM_PERMISSAO)
    return saida_por_pasta


def _so_da_maquina(endereco):
    return endereco.strip("[]").removeprefix("::ffff:").startswith("127.") or endereco == "[::1]"


def portas(saida, publicadas):
    """Escopo das portas abertas para fora. `publicadas`: as que o Docker disse publicar, que ficam para o container; None se
    ele não respondeu. O nome `docker-proxy` não prova nada: qualquer programa pode usá-lo."""
    itens, sem_ler = {}, []
    for linha in linhas(saida):
        partes = linha.split()
        endereco, _, porta = partes[3].rpartition(":") if len(partes) > 3 else ("", "", "")
        if not porta.isdigit() or _so_da_maquina(endereco):
            continue
        programas = sorted(set(re.findall(r'\("((?:[^"\\]|\\.)*)",pid=', linha)))
        do_docker = "docker-proxy" in programas or not programas
        if do_docker and int(porta) in (publicadas or ()):
            continue
        alta = int(porta) >= PORTA_ALTA
        chave = f"tcp/{porta}" if not alta else codigo("programa", *programas) if programas else ALTA_SEM_PROGRAMA
        if do_docker and publicadas is None or chave == ALTA_SEM_PROGRAMA:
            sem_ler.append(chave)
            continue
        itens[chave] = {"nome": f"porta {porta}" + (f" ({exibir(programas[0])})" if programas else ""), "valor": "", "porta": int(porta),
                        "do_swarm": "dockerd" in programas, "sem_programa": not programas}
    return escopo(itens=itens, sem_ler=set(sem_ler), motivo="não dá para saber que programa as abriu; entrando como root, a skill lê" if sem_ler else None)


def poderes_do_container(privilegiado, pid, capacidades, montagens):
    """Os poderes sobre o servidor, em texto, ou "" se não tem nenhum."""
    origens = {(m.get("source") or "").rstrip("/") or "/" for m in montagens or [] if m.get("type") == "bind" and m.get("source")}
    lista = ["modo privilegiado"] * bool(privilegiado) + ["vê os programas do servidor"] * (pid == "host")
    lista += [f"capacidade {c}" for c in {str(c).upper().removeprefix("CAP_") for c in capacidades or []} & CAPACIDADES]
    lista += ["controla o Docker"] * bool(origens & SOCKETS) + [f"pasta {o} montada" for o in origens & PASTAS_COM_PODER]
    return ", ".join(sorted(lista))


def publicadas(texto):
    """[(porta, porta interna)] TCP abertas para fora, do texto do `docker ps`, que junta as seguidas numa faixa."""
    lista = []
    for endereco, porta, fim, interna in PUBLICADA.findall(texto or ""):
        if not _so_da_maquina(endereco):
            lista += [(p, int(interna) + p - int(porta)) for p in range(int(porta), int(fim or porta) + 1)]
    return lista


def portas_do_container(nome, texto):
    """{código: item}. A porta sorteada vale pela interna."""
    return {codigo(nome, f"interna {interna}" if porta >= PORTA_ALTA else str(porta)): {
        "nome": f"porta {porta} (container {exibir(nome)})", "valor": "", "porta": porta} for porta, interna in publicadas(texto)}


def juntar_containers(lista, sem_ler=()):
    """(Escopo dos containers com poder, Escopo das portas) de `[(nome, poderes, portas, serviço do Swarm)]`."""
    # do serviço vai só o código: a etiqueta é texto livre
    com_poder = {codigo(n): {"nome": exibir(n), "valor": p, "servico": s and codigo(s)} for n, p, _, s in lista if p}
    publicadas = {c: {**item, "servico": s and codigo(s)} for n, _, texto, s in lista for c, item in portas_do_container(n, texto).items()}
    return escopo(itens=com_poder, sem_ler=[codigo(n) for n in sem_ler]), escopo(itens=publicadas)


# ---------------------------------------------------------------- um dono só para cada coisa
def repartir(alvos):
    """Tira do servidor só o que um cluster lido nesta rodada já cobriu; o resto do Swarm vira falta."""
    dockers = [(a["fatos"]["acesso_novo"], a["fatos"]) for a in alvos if a.get("tipo") == "docker" and (a.get("fatos") or {}).get("acesso_novo")]
    for alvo in alvos:
        lido = (alvo.get("fatos") or {}).get("acesso_novo")
        if alvo.get("tipo") != "host" or not lido:
            continue
        clusters = [(acesso, fatos) for acesso, fatos in dockers if isinstance(fatos.get("services"), list) and isinstance(fatos.get("nodes"), list)
                    and lido["maquina"] in {identificar(n.get("hostname") or "") for n in fatos["nodes"]}]
        servicos = {codigo(s["name"]) for _, fatos in clusters for s in fatos["services"]}
        das_portas = [acesso["fontes"]["portas"].get("servicos", escopo("nao")) for acesso, _ in clusters]
        publicadas_por_servico = {i["porta"] for e in das_portas for i in e["itens"].values()}
        # com serviço que não respondeu, o que sobra pode ser dele
        inteiros = bool(clusters) and all(e["lido"] == "sim" for e in das_portas)
        for fonte in ("containers", "portas"):
            # duas máquinas podem ter o mesmo nome: só cede o que o Docker viu mesmo
            vistos = [acesso["fontes"][fonte].get(f"maquina {lido['maquina']}", escopo()) for acesso, _ in dockers]
            soltos = {c for e in vistos for c in (*e["itens"], *e["sem_ler"])}
            for dados in lido["fontes"].get(fonte, {}).values():
                ficam, orfas, cedidos = {}, [], []
                for chave, item in dados["itens"].items():
                    da_porta = (item.get("do_swarm") or item.get("sem_programa")) and item["porta"] in publicadas_por_servico
                    # a etiqueta de serviço pode ser posta à mão: só vale se o cluster conhece o serviço
                    if da_porta or item.get("servico") in servicos or chave in soltos:
                        cedidos.append(chave)
                    elif (item.get("do_swarm") or item.get("servico")) and not inteiros:
                        orfas.append(chave)
                    else:
                        ficam[chave] = item
                dados["itens"], dados["cedidos"] = ficam, sorted(cedidos)
                if orfas:
                    dados["sem_ler"] = sorted({*dados["sem_ler"], *orfas})
                    dados["motivo"] = "são do Swarm, e nenhum cluster lido por inteiro nesta rodada tem esta máquina"


# ---------------------------------------------------------------- comparar
def _dia(quando):
    return f"{quando[8:10]}/{quando[5:7]}/{quando[:4]}"


def _achado(alvo, regra, nome, objeto, quem, aconteceu, **campos):
    return {"regra": regra, "severidade": "low", "alvo": alvo, "objeto": objeto, "onde": f"{alvo} · {nome}" if nome else alvo,
            "quem": quem, "aconteceu": aconteceu, **campos}


def _novidade(alvo, fonte, onde, chave, item, em, antes, valor_antes):
    regra, nome = REGRA_DA_FONTE[fonte], item["nome"]
    quem = "A leitura não mostra quem fez."
    if fonte == "chaves":
        quem += f' A chave é da conta {exibir(onde)}, chama-se "{nome}" e tem o código {chave}. O nome é escrito por quem criou a chave, e pode ser falso.'
    periodo = f"entre a auditoria de {_dia(antes)} e a de {_dia(em)}"
    if fonte == "tarefas" and valor_antes is not None:
        aconteceu = f"O conteúdo de {nome} mudou {periodo}."
    elif fonte == "containers":
        aconteceu = f"{nome} passou a ter poder sobre o servidor {periodo}: {item['valor']}."
    else:
        aconteceu = f"{nome[0].upper() + nome[1:] if fonte != 'chaves' else 'A chave'} apareceu {periodo}."
    return _achado(alvo, regra, nome, f"{codigo(fonte, onde, chave, item['valor'])} visto em {em}", quem, aconteceu, fonte=fonte,
                   escopo=onde, codigo=chave, valor=item["valor"], antes=antes, valor_antes=valor_antes)


def _conferir(alvo, novos, motivo):
    """Um item só, com tudo o que não tem com o que comparar."""
    if not novos:
        return []
    rotulos = (("chaves", "chave de acesso", "chaves de acesso"), ("tarefas", "tarefa agendada", "tarefas agendadas"),
               ("portas", "porta aberta", "portas abertas"),
               ("containers", "container com poder sobre o servidor", "containers com poder sobre o servidor"))
    lista, contagens = [], []
    for fonte, um, varios in rotulos:
        da_fonte = [(onde, chave, item) for f, onde, chave, item in novos if f == fonte]
        if da_fonte:
            contagens.append(plural(len(da_fonte), um, varios))
        for onde, chave, item in da_fonte:
            extra = f" da conta {exibir(onde)}, código {chave}" if fonte == "chaves" else f": {item['valor']}" if fonte == "containers" else ""
            nome = item["nome"] if fonte != "portas" else item["nome"].removeprefix("porta ")
            lista.append(f"{um[0].upper() + um[1:].split(' com ')[0]} {nome}{extra}")
    marca = codigo(*sorted(f"{f} {onde} {chave} {item['valor']}" for f, onde, chave, item in novos))
    return [_achado(alvo, "acesso_inicial", None, f"ponto de partida {marca}", "A leitura não mostra quem criou.",
                    f"{motivo}: {', '.join(contagens)}.", lista=lista)]


def comparar(alvo, agora, base, contas_antes, abertos, em):
    """Os achados desta rodada: o que surgiu, mais o que segue aberto.

    `base` é `{(fonte, escopo): [(Escopo, data)]}`, da rodada mais nova até a última que leu tudo; `contas_antes`,
    `(contas, data)` ou None; `abertos`, os achados da rodada mais nova com este alvo.
    """
    agora = agora or {"fontes": {}, "contas": None}
    pendentes = {(a["fonte"], a["escopo"], a["codigo"]): a for a in abertos if a["regra"] != "acesso_inicial"}
    achados, primeiros, duvidas = [], [], []
    for fonte, escopos in agora["fontes"].items():
        for onde, lido in escopos.items():
            leituras = base.get((fonte, onde), [])
            if fonte == "chaves" and contas_antes and onde not in contas_antes[0]:
                leituras = [(escopo(), contas_antes[1])]         # a conta é nova, então a chave também é
            for chave, item in (leituras[0][0]["itens"] if leituras else {}).items():
                if _nao_lido(lido, chave):                       # nem novo nem sumiu: vale o último que se leu
                    lido["itens"].setdefault(chave, item)
            for chave, item in lido["itens"].items():
                aberto = pendentes.pop((fonte, onde, chave), None)
                if aberto:
                    achados += _seguir(alvo, fonte, onde, chave, item, em, aberto)
                    continue
                # a rodada que não leu este item não diz se ele existia
                antes, quando = next(((e, q) for e, q in leituras if chave in e["itens"] or not _nao_lido(e, chave)), (None, None))
                velho = antes and antes["itens"].get(chave)
                if antes is None:
                    (duvidas if leituras else primeiros).append((fonte, onde, chave, item))
                elif velho is None or _mudou(fonte, velho["valor"], item["valor"]):
                    achados.append(_novidade(alvo, fonte, onde, chave, item, em, quando, velho and velho["valor"]))
    for (fonte, onde, chave), aberto in pendentes.items():
        lido = agora["fontes"].get(fonte, {}).get(onde)
        sumiu = lido and not _nao_lido(lido, chave)
        conta_apagada = fonte == "chaves" and lido is None and agora["contas"] is not None
        if not sumiu and not conta_apagada:
            achados.append(aberto)
    achados += _conferir(alvo, [n for n in primeiros if n[0] != "portas"], "Primeira leitura, sem auditoria anterior para comparar")
    achados += _conferir(alvo, duvidas, "As auditorias anteriores não conseguiram ler isto, então não dá para dizer se surgiu agora")
    return achados + [a for a in abertos if a["regra"] == "acesso_inicial"]


def _seguir(alvo, fonte, onde, chave, item, em, aberto):
    """O que o item em aberto vira: nada, se voltou ao que era antes; ele mesmo; ou outro, se mudou de novo."""
    if aberto["valor_antes"] is not None and not _mudou(fonte, aberto["valor_antes"], item["valor"]):
        return []
    if aberto["valor"] == item["valor"]:
        return [aberto]
    if _mudou(fonte, aberto["valor"], item["valor"]):
        return [_novidade(alvo, fonte, onde, chave, item, em, aberto["antes"], aberto["valor_antes"])]
    # só perdeu poder: o texto acompanha, e o "fui eu" já dado continua valendo
    surgiu = aberto["objeto"].rsplit(" ", 1)[1]
    return [{**_novidade(alvo, fonte, onde, chave, item, surgiu, aberto["antes"], aberto["valor_antes"]), "objeto": aberto["objeto"]}]


def _nao_lido(lido, chave):
    """O escopo não diz se este item existe. Porta alta sem programa pode ser a de qualquer programa."""
    return (lido["lido"] != "sim" or chave in lido["sem_ler"] or chave in lido.get("cedidos", ())
            or ALTA_SEM_PROGRAMA in lido["sem_ler"] and not chave.startswith("tcp/"))


def _mudou(fonte, antes, agora):
    if fonte == "containers":                        # perder poder não é novidade
        return bool(set(agora.split(", ")) - set(antes.split(", ")))
    return antes != agora


def faltas(lido):
    """Os motivos do que não foi lido, para o relatório."""
    nomes = {"chaves": "as chaves da conta {}", "tarefas": "as tarefas em {}", "portas": "as portas", "containers": "os containers"}
    por_motivo = {}
    for fonte, escopos in lido["fontes"].items():
        for onde, dados in escopos.items():
            if dados["lido"] != "sim" or dados["sem_ler"]:
                motivo = dados["motivo"] or f"{plural(len(dados['sem_ler']), 'não respondeu', 'não responderam')} à leitura"
                por_motivo.setdefault(motivo, []).append(nomes[fonte].format(exibir(onde)))
    return [f"não deu para ver {', '.join(dict.fromkeys(oque))} ({motivo})" for motivo, oque in por_motivo.items()] + lido["faltas"]
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_acesso_novo.py`
Esperado: PASSA (`69 passed`)

---

### Task 4: as cinco regras e as fichas de como resolver

**Arquivos:**
- Alterar: `scripts/lib/regras.py`
- Alterar: `scripts/lib/rule_meta.py`
- Alterar: `scripts/lib/urgencia.py`
- Criar: `references/remediacao/chave_nova.md`
- Criar: `references/remediacao/tarefa_nova.md`
- Criar: `references/remediacao/porta_nova.md`
- Criar: `references/remediacao/container_com_poder.md`
- Criar: `references/remediacao/acesso_inicial.md`
- Teste: `tests/test_regras.py`

**Depende de:** Task 3

**Contrato que esta task publica:** `regras.REGRAS_DE_NOVIDADE`, na parte `invasao`, `low`, nunca "agora"

- [x] **Step 1: escrever o teste que falha**

Aplique em `tests/test_regras.py`:

````diff
--- a/tests/test_regras.py
+++ b/tests/test_regras.py
@@ -2,7 +2,7 @@
 import json
 
 import collect
-from lib import acessos, capacidade, limites_produto, logins, perguntas, rules
+from lib import acesso_novo, acessos, capacidade, limites_produto, logins, perguntas, rules
 from lib.coletores import host as coletor_host
 from lib.coletores import http as coletor_http
 from lib.regras import REGRAS, esperada, exigem_remediacao, severidade
@@ -31,7 +31,7 @@
     produzidas = (rules.REGRAS_PRODUZIDAS | coletor_http.REGRAS_PRODUZIDAS
                   | perguntas.REGRAS_PRODUZIDAS | capacidade.REGRAS_PRODUZIDAS
                   | coletor_host.REGRAS_PRODUZIDAS | limites_produto.REGRAS_PRODUZIDAS
-                  | logins.REGRAS_PRODUZIDAS | acessos.REGRAS_PRODUZIDAS)
+                  | logins.REGRAS_PRODUZIDAS | acessos.REGRAS_PRODUZIDAS | acesso_novo.REGRAS_PRODUZIDAS)
     assert set(REGRAS) == produzidas, sorted(set(REGRAS) ^ produzidas)
 
 
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_regras.py`
Esperado: FALHA, porque `lib.acesso_novo` produz regras que o registro não tem (`1 failed, 8 passed`)

- [x] **Step 3: escrever o código**

Aplique em `scripts/lib/regras.py`:

````diff
--- a/scripts/lib/regras.py
+++ b/scripts/lib/regras.py
@@ -60,18 +60,26 @@
     # --- site que entregou arquivo secreto (lib/acessos.py)
     "arquivo_exposto":          {"severidade_padrao": "critical", "origem": "acessos", "esperada": False},
     "arquivo_a_conferir":       {"severidade_padrao": "low",     "origem": "acessos", "esperada": False},
+    # --- o que passou a dar poder sobre o servidor (lib/acesso_novo.py)
+    "chave_nova":               {"severidade_padrao": "low",     "origem": "acesso", "esperada": False},
+    "tarefa_nova":              {"severidade_padrao": "low",     "origem": "acesso", "esperada": False},
+    "porta_nova":               {"severidade_padrao": "low",     "origem": "acesso", "esperada": False},
+    "container_com_poder":      {"severidade_padrao": "low",     "origem": "acesso", "esperada": False},
+    "acesso_inicial":           {"severidade_padrao": "low",     "origem": "acesso", "esperada": False},
 }
 
 # Fica aberta até o dono responder, limita a nota a 59 e deixa o alvo vermelho.
 REGRAS_DE_INVASAO = ("entrada_suspeita", "arquivo_exposto")
 # Para o aceite, as duas são o mesmo caso: a evidência pode ficar mais forte de uma rodada para a outra.
 REGRAS_DE_ARQUIVO = ("arquivo_exposto", "arquivo_a_conferir")
+# Pode ter sido o dono: fica aberta até ele responder, mas não mexe na nota nem na saúde.
+REGRAS_DE_NOVIDADE = ("chave_nova", "tarefa_nova", "porta_nova", "container_com_poder", "acesso_inicial")
 
 
 # Em que parte do relatório o problema é explicado. Lista fechada, sem padrão: regra nova sem parte
 # quebra o teste, em vez de cair calada num assunto qualquer.
 PARTE_DA_REGRA = {regra: parte for parte, regras in {
-    "invasao": ("entrada_suspeita", "senha_sob_ataque", *REGRAS_DE_ARQUIVO),
+    "invasao": ("entrada_suspeita", "senha_sob_ataque", *REGRAS_DE_ARQUIVO, *REGRAS_DE_NOVIDADE),
     "seguranca": ("SEC_PRIVILEGED", "SEC_DOCKER_SOCK", "SEC_DOCKER_SOCK_EXPECTED", "SEC_PORT_EXPOSED",
                   "SEC_IMAGE_UNPINNED", "SEC_USER_ROOT", "SEC_BIND_ALL_INTERFACES"),
     "dados": ("fila_sem_consumidor", "backup_atrasado", "conexoes_no_limite"),
````

Aplique em `scripts/lib/rule_meta.py`:

````diff
--- a/scripts/lib/rule_meta.py
+++ b/scripts/lib/rule_meta.py
@@ -65,6 +65,31 @@
         "what": "O site respondeu com sucesso a um pedido de arquivo secreto, e o log não prova se era o arquivo.",
         "why": "Pode ser só uma página comum. Se for o arquivo, as senhas e chaves dele vazaram.",
     },
+    "chave_nova": {
+        "label": "Chave de acesso nova no servidor",
+        "what": "Uma chave de acesso apareceu numa conta desde a última auditoria.",
+        "why": "Quem tem a chave entra no servidor sem senha, quando quiser.",
+    },
+    "tarefa_nova": {
+        "label": "Tarefa agendada nova ou alterada",
+        "what": "Um arquivo de tarefa agendada surgiu ou mudou desde a última auditoria.",
+        "why": "O servidor roda a tarefa sozinho, muitas vezes com poder total.",
+    },
+    "porta_nova": {
+        "label": "Porta nova aberta para fora",
+        "what": "Uma porta que não estava aberta na última auditoria agora aceita conexão de outras máquinas.",
+        "why": "Pode ser um programa seu, ou uma entrada deixada por um invasor.",
+    },
+    "container_com_poder": {
+        "label": "Container ganhou poder sobre o servidor",
+        "what": "Um container ou serviço passou a poder mexer no servidor desde a última auditoria.",
+        "why": "Quem controla o container controla o servidor inteiro.",
+    },
+    "acesso_inicial": {
+        "label": "Confira quem já tem acesso",
+        "what": "É a primeira leitura: não há auditoria anterior para dizer o que é novo.",
+        "why": "Se alguém entrou antes desta auditoria, a porta de volta está nesta lista.",
+    },
     "backup_atrasado": {
         "label": "Backup do banco atrasado",
         "what": "O backup mais novo da pasta declarada é mais velho que o limite do banco.",
````

Aplique em `scripts/lib/urgencia.py`:

````diff
--- a/scripts/lib/urgencia.py
+++ b/scripts/lib/urgencia.py
@@ -3,7 +3,7 @@
 Quem diz é a IA, que conhece a rodada; calada, vale a gravidade. Não mexe na nota nem na gravidade.
 """
 from lib.capa import _problemas_prioritarios
-from lib.regras import PARTE_DA_REGRA, REGRAS_DE_INVASAO
+from lib.regras import PARTE_DA_REGRA, REGRAS_DE_INVASAO, REGRAS_DE_NOVIDADE
 
 URGENCIAS = ("agora", "semana", "depois")
 DO_IMPACTO = {"crítico": "agora", "critico": "agora", "alto": "agora", "baixo": "depois"}
@@ -12,7 +12,7 @@
 def urgencia(item):
     if item.get("regra") in REGRAS_DE_INVASAO:
         return "agora"                # a IA não rebaixa uma possível invasão
-    if item.get("regra") == "arquivo_a_conferir":
+    if item.get("regra") in ("arquivo_a_conferir", *REGRAS_DE_NOVIDADE):
         return "semana"               # nem transforma uma dúvida em urgência
     return item.get("urgencia") or DO_IMPACTO.get(str(item.get("impacto") or "").strip().lower(), "semana")
 
````

Crie `references/remediacao/chave_nova.md`:

````markdown
---
regra: chave_nova
titulo: Chave de acesso nova no servidor
severidade_padrao: low
---

## Por que importa

Quem tem a chave entra no servidor sem senha, quando quiser. Deixar uma chave é o jeito mais comum de um invasor garantir a volta.

## Como resolver

1. Pergunte a quem cuida do servidor se alguém incluiu esta chave.
2. Se foi alguém seu, conte à skill que foi você: ela para de avisar.
3. Se ninguém reconhece, apague a linha da chave no arquivo de chaves da conta, troque as senhas do servidor e procure
   outras mudanças da mesma época.

## Como confirmar

Rode `ssh-keygen -l -f ~/.ssh/authorized_keys` na conta: o código da chave não aparece mais.

## Quando NÃO fazer

Não apague a chave sem conferir se é a que você mesmo usa: você perderia o acesso ao servidor.
````

Crie `references/remediacao/tarefa_nova.md`:

````markdown
---
regra: tarefa_nova
titulo: Tarefa agendada nova ou alterada
severidade_padrao: low
---

## Por que importa

O servidor roda este arquivo sozinho, muitas vezes com poder total. Um invasor usa isso para voltar mesmo depois de a
senha ser trocada. Atualização do sistema também muda estes arquivos.

## Como resolver

1. Abra o arquivo no servidor e veja que programa ele roda.
2. Se foi você, ou uma atualização do sistema, conte à skill: ela para de avisar.
3. Se ninguém reconhece, guarde uma cópia, tire o arquivo do lugar e olhe também o programa que ele chamava.

## Como confirmar

O arquivo não está mais na pasta, ou voltou ao conteúdo de antes. O aviso some na auditoria seguinte.

## Quando NÃO fazer

Não apague o arquivo sem guardar uma cópia: ela mostra o que o invasor fez.
````

Crie `references/remediacao/porta_nova.md`:

````markdown
---
regra: porta_nova
titulo: Porta nova aberta para fora
severidade_padrao: low
---

## Por que importa

Uma porta aberta aceita conexão de outras máquinas. Pode ser um programa seu, ou uma entrada deixada por um invasor. O
firewall pode estar barrando a porta por fora: a leitura não vê isso.

## Como resolver

1. Veja que programa abriu a porta, com `ss -ltnp` como root.
2. Se é um programa seu, conte à skill que foi você. Se ele não precisa ser acessado de fora, deixe-o só na rede interna.
3. Se ninguém reconhece, pare o programa e descubra quem o instalou.

## Como confirmar

Rode `ss -ltnp`: a porta não aparece mais, ou aparece só em `127.0.0.1`.

## Quando NÃO fazer

Não feche a porta 22 nem a do seu acesso remoto sem ter outra forma de entrar.
````

Crie `references/remediacao/container_com_poder.md`:

````markdown
---
regra: container_com_poder
titulo: Container ganhou poder sobre o servidor
severidade_padrao: low
---

## Por que importa

Quem controla este container controla o servidor inteiro. Ferramenta de monitoramento e proxy costumam pedir isso; um
programa comum, não.

## Como resolver

1. Confira quem publicou este container e se ele precisa mesmo deste poder.
2. Se foi você, conte à skill: ela para de avisar.
3. Se ninguém reconhece, pare o container, guarde a imagem para análise e troque as senhas que estavam no servidor.

## Como confirmar

O container não existe mais, ou roda sem o poder listado acima.

## Quando NÃO fazer

Não remova sem saber o que é: o proxy de entrada pode depender disso, e os sites sairiam do ar.
````

Crie `references/remediacao/acesso_inicial.md`:

````markdown
---
regra: acesso_inicial
titulo: Confira quem já tem acesso
severidade_padrao: low
---

## Por que importa

A partir de agora a skill avisa o que mudar. Mas se alguém entrou antes desta auditoria, a porta de volta já está nesta
lista, e só você sabe o que é seu.

## Como resolver

1. Leia a lista e veja se reconhece cada chave, tarefa e container.
2. Se reconhece tudo, conte à skill que conferiu: este aviso não volta.
3. O que ninguém reconhece, investigue antes de confirmar.

## Como confirmar

Cada item da lista tem um dono conhecido.

## Quando NÃO fazer

Não confirme sem ler: a skill deixa de perguntar por estes itens.
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_regras.py`
Esperado: PASSA (`9 passed`)

---

### Task 5: ler no servidor

**Arquivos:**
- Criar: `scripts/lib/coletores/acesso_host.py`
- Alterar: `scripts/lib/coletores/host.py`
- Teste: `tests/test_coletor_acesso.py`

**Depende de:** Tasks 2 e 3

**Contrato que esta task publica:** `acesso_host.ler(alvo, contexto) -> {"maquina", "faltas", "contas", "fontes"}`, gravado em `fatos.acesso_novo`

Só quatro comandos podem devolver saída pela metade. Nos outros, falha continua sendo falha.

- [x] **Step 1: escrever o teste que falha**

Crie `tests/test_coletor_acesso.py`:

````python
# tests/test_coletor_acesso.py
"""A leitura do que dá poder sobre o servidor: o que não foi lido aparece como falta, com o motivo."""
import json

import pytest

from apoio_host import Falha, Parcial, runner_falso
from lib import acesso_novo
from lib.coletores import acesso_host
from lib.orcamento import Prazo

IMPRESSAO = "SHA256:" + "b" * 43
RAIZ, OUTRO = "/root/.ssh/authorized_keys", "/root/.ssh/authorized_keys2"
ID = "c" * 64
SAIDAS = {
    "maquina": "no-1\n", "contas": "root:x:0:0:root:/root:/bin/bash\n",
    "ssh_config": "authorizedkeysfile .ssh/authorized_keys .ssh/authorized_keys2\n",
    f"chaves_linhas:{RAIZ} {OUTRO}": Parcial(f"{RAIZ}:1\n", f"grep: {OUTRO}: No such file or directory\n"),
    f"chaves_impressoes:{RAIZ}": f"256 {IMPRESSAO} ana@casa (ED25519)\n",
    "tarefas_cron": Parcial("a" * 64 + "  /etc/cron.d/limpa\n", "find: '/etc/anacrontab': No such file or directory\n"),
    "tarefas_systemd": "", "portas": 'LISTEN 0 128 0.0.0.0:22 0.0.0.0:* users:(("sshd",pid=1,fd=3))\n',
    "containers_soltos": f"{ID}\tproxy\t0.0.0.0:80->80/tcp\t\"\"\n",
    f"containers_poderes:{ID}": f'{ID}\tfalse\t\tnull\t[{{"Type":"bind","Source":"/var/run/docker.sock"}}]\n',
}
CONTEXTO = {"timeout": 20}


def ler(monkeypatch, alvo=(), chamadas=None, **trocas):
    trocas = {{"linhas": f"chaves_linhas:{RAIZ} {OUTRO}", "impressoes": f"chaves_impressoes:{RAIZ}",
               "inspect": f"containers_poderes:{ID}"}.get(k, k): v for k, v in trocas.items()}
    monkeypatch.setattr("lib.runner.run_ssh", runner_falso({**SAIDAS, **trocas}, chamadas=chamadas))
    return acesso_host.ler({"ssh_destino": "root@srv", **dict(alvo)}, CONTEXTO)


def estados(lido, fonte):
    return {e["lido"] for e in lido["fontes"][fonte].values()}


def test_servidor_lido_por_inteiro(monkeypatch):
    chamadas = []
    lido = ler(monkeypatch, chamadas=chamadas)

    assert acesso_novo.faltas(lido) == [] and lido["maquina"] == "no-1" and lido["contas"] == ["root"]
    assert lido["fontes"]["chaves"]["root"]["itens"] == {IMPRESSAO: {"nome": "ana@casa", "valor": ""}}
    assert [i["valor"] for i in lido["fontes"]["containers"]["containers"]["itens"].values()] == ["controla o Docker"]
    assert [i["nome"] for i in lido["fontes"]["portas"]["containers"]["itens"].values()] == ["porta 80 (container proxy)"]
    assert len(chamadas) == 10                                 # cada conexão custa segundos


@pytest.mark.parametrize("linhas, impressoes, estado, com_chave", [
    (f"{RAIZ}:0\n{OUTRO}:0\n", None, "sim", False),                                              # vazio ou só comentário
    (f"{RAIZ}:2\n{OUTRO}:0\n", f"256 {IMPRESSAO} ana (ED25519)\n", "parte", True),               # o ssh-keygen pulou uma linha
    (f"{RAIZ}:1\n{OUTRO}:0\n", Falha("não abri a sessão", 255), "parte", False),
    (Parcial(f"{OUTRO}:0\n", f"grep: {RAIZ}: Permission denied\n"), None, "parte", False),
    (Parcial("", f"grep: {RAIZ}: Permission denied\ngrep: {OUTRO}: Permission denied\n"), None, "nao", False),
    (Parcial("", "grep: coisa que ninguém conhece\n"), None, "nao", False), (Falha("tempo"), None, "nao", False),
], ids=["vazio", "linha-pulada", "formato", "um-negado", "negados", "erro-novo", "falhou"])
def test_arquivo_de_chaves(monkeypatch, linhas, impressoes, estado, com_chave):
    lido = ler(monkeypatch, linhas=linhas, impressoes=impressoes)

    assert estados(lido, "chaves") == {estado} and bool(lido["fontes"]["chaves"]["root"]["itens"]) is com_chave
    assert bool(acesso_novo.faltas(lido)) is (estado != "sim")


@pytest.mark.parametrize("trocas, fonte, texto", [
    ({"contas": Falha("x")}, "chaves", "chaves de acesso"), ({"maquina": Falha("x")}, "containers", "nome do servidor"), ({"tarefas_cron": Falha("x")}, "tarefas", "/etc/cron.d"),
    ({"tarefas_systemd": Parcial("", "find: '/etc/systemd/system': Permission denied\n")}, "tarefas", "root"),
    ({"portas": Falha("x")}, "portas", "as portas"), ({"containers_soltos": Falha("permission denied")}, "containers", "os containers"),
    ({"inspect": Falha("x")}, "containers", "não respondeu"),
    ({"portas": "LISTEN 0 1 *:40000 *:*\n"}, "portas", "que programa"),
    ({"containers_soltos": f"{ID}\tproxy\t\n"}, "containers", "não conhece"),
])
def test_cada_falha_vira_falta_com_motivo(monkeypatch, trocas, fonte, texto):
    assert any(texto in falta for falta in acesso_novo.faltas(ler(monkeypatch, **trocas)))


def test_servidor_sem_docker_foi_lido_e_nao_tem_container(monkeypatch):
    lido = ler(monkeypatch, containers_soltos=Falha("command not found", 127))

    assert estados(lido, "containers") == {"sim"} and acesso_novo.faltas(lido) == []


def test_acesso_restrito_diz_o_que_liberar(monkeypatch):
    lido = ler(monkeypatch, alvo={"acesso_restrito": True}, tarefas_cron=Falha("x"))

    assert any("libere" in falta for falta in acesso_novo.faltas(lido))
    recusado = ler(monkeypatch, alvo={"acesso_restrito": True}, tarefas_cron=Parcial("", "comando recusado\n"))
    assert any("libere" in falta for falta in acesso_novo.faltas(recusado))


def test_depois_do_prazo_nada_mais_e_pedido_e_tudo_vira_falta(monkeypatch):
    agora = [0]

    def relogio():
        agora[0] += 9
        return agora[0]

    monkeypatch.setattr(acesso_host, "Prazo", lambda segundos: Prazo(segundos, relogio))
    chamadas = []
    lido = ler(monkeypatch, chamadas=chamadas)

    assert len(chamadas) < 10 and any("60 segundos" in falta for falta in acesso_novo.faltas(lido))


def test_texto_de_estranho_nao_entra_no_resultado(monkeypatch):
    lido = ler(monkeypatch, maquina="MARCADOR <b>\n", contas="MARCADOR<b>:x:0:0:MARCADOR:/root:/bin/bash\n",
               impressoes=f"256 {IMPRESSAO} MARCADOR <b> (ED25519)\n", tarefas_cron="a" * 64 + "  /etc/cron.d/MARCADOR <b>\n",
               portas='LISTEN 0 1 *:99 *:* users:(("MARCADOR <b>",pid=1,fd=3))\n',
               containers_soltos=f"{ID}\tproxy\t\t\"MARCADOR <b>\"\n")

    assert "MARCADOR" not in json.dumps(lido) and len(lido["contas"]) == 1


def test_erro_inesperado_nao_leva_junto_o_resto_do_servidor(monkeypatch):
    from tests.test_coletor_logins import coletar
    monkeypatch.setattr(acesso_host, "ler", lambda *_: 1 / 0)
    fatos = coletar(monkeypatch)["fatos"]

    assert fatos["logins"]["lido"] is True and acesso_novo.faltas(fatos["acesso_novo"])


def test_porta_publicada_fica_so_com_o_container_com_ou_sem_root(monkeypatch):
    for programa in ('users:(("docker-proxy",pid=1,fd=3))', ""):
        lido = ler(monkeypatch, portas=f"LISTEN 0 1 0.0.0.0:80 0.0.0.0:* {programa}\n")

        assert lido["fontes"]["portas"]["servidor"]["itens"] == {} and acesso_novo.faltas(lido) == []
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_coletor_acesso.py`
Esperado: FALHA, porque `lib.coletores.acesso_host` não existe (`1 error`)

- [x] **Step 3: escrever o código**

Crie `scripts/lib/coletores/acesso_host.py`:

````python
"""Lê num servidor, por SSH, o que dá poder sobre ele: chaves, tarefas agendadas, portas e containers.

Cada conexão custa segundos, então o que dá para juntar vai num comando só. O conteúdo das tarefas nunca sai do servidor.
"""
import json

from lib import acesso_novo, catalogo_host, runner
from lib.orcamento import Prazo

# só nestes a saída pela metade vale: o resto do stderr diz o que faltou
PELA_METADE = {"chaves_linhas", "tarefas_cron", "tarefas_systemd", "containers_poderes"}
PRAZO = 60          # segundos para o servidor inteiro, à parte do prazo dos logins
DESCONHECIDO = "o servidor respondeu algo que a skill não conhece"
RESTRITO = "a chave só executa o script do servidor: libere nele esta leitura"


def ler(alvo, contexto):
    catalogo = catalogo_host.carregar()
    prazo = Prazo(PRAZO)

    def rodar(chave, **vagas):
        """(saída ou None, stderr, código, motivo se a leitura não servir)."""
        if prazo.esgotado():
            return None, "", None, f"a leitura passou de {PRAZO} segundos"
        erros, parcial = [], []
        comando = catalogo["moldes" if vagas else "comandos"][chave]
        saida = runner.run_ssh(alvo["ssh_destino"], alvo.get("porta"), comando, prazo.timeout(contexto["timeout"]), erros,
                               vagas=vagas or None, parcial=parcial if chave in PELA_METADE else None)
        if saida is None:
            codigo = erros[-1].get("codigo") if erros else None
            return None, "", codigo, RESTRITO if alvo.get("acesso_restrito") else "o comando falhou ou demorou demais"
        erro, codigo = parcial or ("", 0)
        return saida, erro, codigo, (RESTRITO if alvo.get("acesso_restrito") else DESCONHECIDO) if chave in PELA_METADE else None

    maquina = (rodar("maquina")[0] or "").strip()
    lido = {"maquina": acesso_novo.identificar(maquina) if maquina else None, "faltas": [], "contas": None, "fontes": {}}
    if not maquina:
        lido["faltas"].append("não deu para ver o nome do servidor, que diz quais containers são do cluster")
    _chaves(rodar, lido)
    lido["fontes"]["tarefas"] = _tarefas(rodar)
    lido["fontes"]["portas"], lido["fontes"]["containers"] = _portas_e_containers(rodar)
    return lido


def _chaves(rodar, lido):
    lidas = lido["fontes"]["chaves"] = {}
    saida, _, _, falha = rodar("contas")
    if saida is None:
        lido["faltas"].append(f"não deu para ver as chaves de acesso ({falha})")
        return
    contas = acesso_novo.contas(saida)
    lido["contas"] = sorted(acesso_novo.identificar(conta) for conta, _ in contas)
    modelos, faltas = acesso_novo.onde_ficam_as_chaves(rodar("ssh_config")[0])
    lido["faltas"] += faltas
    arquivos = {acesso_novo.identificar(conta): [acesso_novo.caminho_das_chaves(m, conta, pasta) for m in modelos] for conta, pasta in contas}
    todos = sorted({a for lista in arquivos.values() for a in lista if a})
    if not todos:
        lidas |= {conta: acesso_novo.escopo("nao", "caminho das chaves fora do padrão") if lista else acesso_novo.escopo()
                  for conta, lista in arquivos.items()}
        return
    saida, stderr, _, falha = rodar("chaves_linhas", arquivos_de_chaves=todos)
    erros, entendi = acesso_novo.erros_por_caminho(stderr)
    linhas = {a: int(n) for a, _, n in (linha.rpartition(":") for linha in acesso_novo.linhas(saida)) if n.isdigit()}
    por_arquivo = {}
    for arquivo in todos:
        if saida is None or not entendi:
            por_arquivo[arquivo] = ("nao", falha, {})
        elif arquivo not in linhas:
            por_arquivo[arquivo] = ("sim", None, {}) if erros.get(arquivo) == "ausente" else ("nao", acesso_novo.SEM_PERMISSAO, {})
        elif not linhas[arquivo]:
            por_arquivo[arquivo] = ("sim", None, {})
        else:
            texto, _, codigo, falha_da_chave = rodar("chaves_impressoes", arquivo_de_chaves=arquivo)
            itens = acesso_novo.impressoes(texto)
            if texto is None or not itens:
                por_arquivo[arquivo] = ("nao", "formato não reconhecido" if codigo == 255 else falha_da_chave or "formato não reconhecido", {})
            else:
                # a chave repetida no arquivo sai em duas linhas, então conta linha, e não item
                inteiro = len(acesso_novo.linhas(texto)) >= linhas[arquivo]
                por_arquivo[arquivo] = ("sim" if inteiro else "parte", None if inteiro else "uma linha do arquivo não é uma chave que a skill conheça", itens)
    for conta, lista in arquivos.items():
        partes = [por_arquivo[a] if a else ("nao", "caminho das chaves fora do padrão", {}) for a in lista]
        estados = {estado for estado, _, _ in partes}
        lidas[conta] = acesso_novo.escopo(estados.pop() if len(estados) == 1 else "parte" if estados else "sim",
                                      next((motivo for _, motivo, _ in partes if motivo), None),
                                      {c: i for _, _, itens in partes for c, i in itens.items()})


def _tarefas(rodar):
    lidas = {}
    for chave, pastas in (("tarefas_cron", acesso_novo.PASTAS[:-1]), ("tarefas_systemd", acesso_novo.PASTAS[-1:])):
        saida, stderr, codigo, falha = rodar(chave)
        lidas |= acesso_novo.tarefas(saida, stderr, saida is None or codigo != 0, pastas, falha)
    return lidas


def _portas_e_containers(rodar):
    abertas, _, _, falha_das_portas = rodar("portas")
    saida, _, codigo, falha = rodar("containers_soltos")
    linhas = [linha.split("\t") for linha in acesso_novo.linhas(saida)]
    if saida is not None and any(len(linha) != 4 for linha in linhas):
        saida, falha = None, DESCONHECIDO
    if saida is None:
        # 127: o servidor não tem Docker, e aí não há container para ver
        sem_docker = codigo == 127
        com_poder = dos_containers = acesso_novo.escopo() if sem_docker else acesso_novo.escopo("nao", falha)
        publicadas = set() if sem_docker else None
    else:
        vistos = _poderes(rodar, [linha[0] for linha in linhas]) if linhas else {}
        com_poder, dos_containers = acesso_novo.juntar_containers(
            [(nome, vistos.get(i, ""), texto, json.loads(servico)) for i, nome, texto, servico in linhas],
            [nome for i, nome, _, _ in linhas if i not in vistos])
        publicadas = {porta for _, _, texto, _ in linhas for porta, _ in acesso_novo.publicadas(texto)}
    servidor = acesso_novo.escopo("nao", falha_das_portas) if abertas is None else acesso_novo.portas(abertas, publicadas)
    return {"servidor": servidor, "containers": dos_containers}, {"containers": com_poder}


def _poderes(rodar, ids):
    vistos = {}
    for linha in acesso_novo.linhas(rodar("containers_poderes", containers=ids)[0]):
        i, privilegiado, pid, capacidades, montagens = linha.split("\t", 4)
        montagens = [{"type": m.get("Type"), "source": m.get("Source")} for m in json.loads(montagens) or []]
        vistos[i] = acesso_novo.poderes_do_container(privilegiado == "true", pid, json.loads(capacidades), montagens)
    return vistos
````

Aplique em `scripts/lib/coletores/host.py`:

````diff
--- a/scripts/lib/coletores/host.py
+++ b/scripts/lib/coletores/host.py
@@ -5,6 +5,7 @@
 """
 from lib import catalogo_host, descoberta, leitura_host, logins, produtos, redact, runner
 from lib import report as report_mod
+from lib.coletores import acesso_host
 from lib.orcamento import Prazo
 
 ACESSO = ("Acesso com a identidade SSH de quem executou a auditoria ({usuario}). "
@@ -148,5 +149,10 @@
     if descobertos:
         fatos["descobertos"] = descobertos
     fatos["logins"], achados = _logins(alvo, contexto, usuario)
+    try:
+        fatos["acesso_novo"] = acesso_host.ler(alvo, contexto)
+    except Exception:                 # resposta que ninguém previu não pode levar junto o resto do servidor
+        fatos["acesso_novo"] = {"maquina": None, "contas": None, "fontes": {},
+                                "faltas": ["não deu para ver chaves, tarefas, portas e containers (a leitura parou num erro interno)"]}
     return {"saude": "🟢", "fatos": fatos, "componentes": [maquina, *declarados], "achados": achados,
             "nao_coletado": notas}
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_coletor_acesso.py`
Esperado: PASSA (`23 passed`)

---

### Task 6: ler no cluster

**Arquivos:**
- Alterar: `scripts/lib/redact.py`
- Alterar: `scripts/lib/coletores/docker.py`
- Teste: `tests/test_acesso_no_cluster.py`

**Depende de:** Task 3

**Contrato que esta task publica:** `fatos.acesso_novo` no alvo docker, com os escopos `servicos` e `maquina <nome>`

Container de serviço que não respondeu nunca conta como solto: viraria novidade falsa a cada deploy.

- [x] **Step 1: escrever o teste que falha**

Crie `tests/test_acesso_no_cluster.py`:

````python
# tests/test_acesso_no_cluster.py
"""O que o cluster mostra: poderes e portas dos serviços, e os containers soltos da máquina conectada."""
import json

import pytest

from lib import acesso_novo
from lib.coletores import docker

SERVICO = {"Spec": {"Name": "loja", "TaskTemplate": {"ContainerSpec": {
    "Image": "loja:1", "CapabilityAdd": ["CAP_SYS_ADMIN"], "Mounts": [{"Type": "bind", "Source": "/etc/localtime", "Target": "/x"}]}},
    "EndpointSpec": {"Ports": [{"PublishedPort": 8443, "TargetPort": 443, "Protocol": "tcp"},
                               {"PublishedPort": 53, "TargetPort": 53, "Protocol": "udp"}]}}}


def solto(nome, **host):
    return {"Name": f"/{nome}", "Config": {"Image": "x:1"}, "HostConfig": host, "Mounts": [], "State": {"Status": "running"}}


def ler(servicos=("loja",), inspecionados=("loja",), info=True, soltos=None):
    soltos = soltos or {"espiao": ("", solto("espiao", PidMode="host")), "loja.1": ("com.docker.swarm.service.name=loja", solto("loja.1", Privileged=True)),
                        "falso": ("com.docker.swarm.service.name=nada", solto("falso", Privileged=True))}

    def run(cmd, timeout):
        if cmd[:2] == ["docker", "info"]:
            return json.dumps({"Name": "no-1", "ServerVersion": "25", "Swarm": {"LocalNodeState": "active"}}) if info else None
        if cmd[:3] == ["docker", "service", "ls"]:
            return None if servicos is None else "\n".join(json.dumps({"Name": s, "Replicas": "1/1"}) for s in servicos)
        if cmd[:3] == ["docker", "service", "inspect"]:
            return json.dumps([SERVICO]) if cmd[-1] in inspecionados else None
        if cmd[:2] == ["docker", "ps"]:
            return "\n".join(json.dumps({"ID": n, "Names": n, "Labels": etiqueta, "Ports": ""}) for n, (etiqueta, _) in soltos.items())
        if cmd[:3] == ["docker", "container", "inspect"] and cmd[-1] in soltos:
            return json.dumps([soltos[cmd[-1]][1]]) if soltos[cmd[-1]][1] else None
        return ""
    return docker.assemble_report(run, timeout=5, context="c", generated_at="2026-12-31T00:00:00Z", connected_node=None)["acesso_novo"]


def poderes(lido, onde):
    return {i["nome"]: i["valor"] for i in lido["fontes"]["containers"][onde]["itens"].values()}


def test_servico_com_poder_porta_e_container_solto():
    lido = ler()

    assert poderes(lido, "servicos") == {"loja": "capacidade SYS_ADMIN"}
    assert [i["nome"] for i in lido["fontes"]["portas"]["servicos"]["itens"].values()] == ["porta 8443 (serviço loja)"]
    assert poderes(lido, "maquina no-1") == {"espiao": "vê os programas do servidor", "falso": "modo privilegiado"}
    assert acesso_novo.faltas(lido) == []


def test_servico_que_nao_responde_e_falta_e_nao_some():
    lido = ler(servicos=("loja", "mudo"))

    assert lido["fontes"]["containers"]["servicos"]["sem_ler"] == [acesso_novo.codigo("mudo")]
    assert lido["fontes"]["portas"]["servicos"]["lido"] == "parte" and acesso_novo.faltas(lido)


@pytest.mark.parametrize("caso", [{"inspecionados": ()}, {"servicos": None}], ids=["servico-mudo", "sem-lista"])
def test_container_de_servico_que_nao_foi_lido_nao_vira_solto(caso):
    lido = ler(soltos={"loja.1": ("com.docker.swarm.service.name=loja", solto("loja.1", Privileged=True))}, **caso)

    assert poderes(lido, "maquina no-1") == {} and acesso_novo.faltas(lido)


def test_container_solto_que_nao_responde_e_falta():
    lido = ler(soltos={"espiao": ("", None)})

    assert lido["fontes"]["containers"]["maquina no-1"]["sem_ler"] == [acesso_novo.codigo("espiao")]


def test_sem_lista_de_servicos_nem_nome_da_maquina_e_dito():
    lido = ler(servicos=None, info=False)

    assert len(lido["faltas"]) == 2 and lido["fontes"] == {"portas": {}, "containers": {}}
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_acesso_no_cluster.py`
Esperado: FALHA, porque o relatório do cluster não tem `acesso_novo` (`6 failed`)

- [x] **Step 3: escrever o código**

Aplique em `scripts/lib/redact.py`:

````diff
--- a/scripts/lib/redact.py
+++ b/scripts/lib/redact.py
@@ -33,6 +33,7 @@
         "env_keys": _env_keys(c.get("Env")),
         "privileged": bool(h.get("Privileged", False)),
         "cap_add": h.get("CapAdd") or [],
+        "pid_mode": h.get("PidMode") or "",
         "mounts": [{"type": m.get("Type"), "source": m.get("Source"), "target": m.get("Destination")}
                    for m in (insp.get("Mounts") or [])],
         "ports": _container_ports(insp),
@@ -77,7 +78,9 @@
         "privileged": bool((cs.get("Privileges", {}) or {}).get("Privileged") or False),
         "mounts": [{"type": m.get("Type"), "source": m.get("Source"), "target": m.get("Target")}
                    for m in (cs.get("Mounts") or [])],
+        "cap_add": list(cs.get("CapabilityAdd") or []),
         "ports": [p.get("PublishedPort") for p in (ep.get("Ports") or [])],
+        "tcp_ports": [p["PublishedPort"] for p in (ep.get("Ports") or []) if p.get("PublishedPort") and p.get("Protocol", "tcp") == "tcp"],
         "routing_labels": redact_labels(spec.get("Labels")),   # só prefixo declarado; valor sensível redigido
     }
 
````

Aplique em `scripts/lib/coletores/docker.py`:

````diff
--- a/scripts/lib/coletores/docker.py
+++ b/scripts/lib/coletores/docker.py
@@ -10,7 +10,7 @@
 from lib.runner import run
 import inspect
 import json
-from lib import cert, discover, impact, metrics, produtos, stacks
+from lib import acesso_novo, cert, discover, impact, metrics, produtos, stacks
 from lib.coletores.docker_allowlist import ID_DE_TASK, inspect_de_task
 from lib.coletores.docker_report import na, new_report, split_image
 
@@ -122,6 +122,27 @@
     return mapa, falhas
 
 
+def _acesso(r, info, svc_raw, servicos, abertas, ps_raw, soltos):
+    """O que dá poder sobre as máquinas do cluster. Container solto só se vê na máquina a que o Docker conecta."""
+    maquina = acesso_novo.identificar(info["Name"]) if (info or {}).get("Name") else None
+    lido = {"maquina": maquina, "faltas": [], "contas": None, "fontes": {"portas": {}, "containers": {}}}
+    fontes = lido["fontes"]
+    if svc_raw is not None:
+        fontes["containers"]["servicos"] = acesso_novo.juntar_containers(*servicos)[0]
+        fontes["portas"]["servicos"] = acesso_novo.escopo(
+            itens={acesso_novo.codigo(nome, str(p)): {"nome": f"porta {p} (serviço {acesso_novo.exibir(nome)})", "valor": "", "porta": p}
+                   for nome, p in abertas},
+            # sem o serviço, não se sabe quais portas dele sumiram: a leitura das portas não vale para fechar nada
+            lido="parte" if servicos[1] else "sim", motivo="um serviço não respondeu" if servicos[1] else None)
+    elif info is None or r["cluster"]["swarm"]:
+        lido["faltas"].append("os serviços do cluster não foram lidos")
+    if maquina and ps_raw is not None:
+        fontes["containers"][f"maquina {maquina}"], fontes["portas"][f"maquina {maquina}"] = acesso_novo.juntar_containers(*soltos)
+    else:
+        lido["faltas"].append("os containers soltos da máquina conectada não foram lidos")
+    return lido
+
+
 def assemble_report(run_fn, timeout, context, generated_at, connected_node):
     """Monta o report.json a partir de comandos read-only.
 
@@ -240,6 +261,7 @@
         r["disk"] = na(_why("docker system df indisponível"))
 
     # --- services (cluster-wide — achados de segurança confiáveis)
+    poderosos, mudos, abertas = [], [], []       # o que cada serviço pode sobre o servidor, os que não responderam e as portas
     svc_raw = _run(["docker", "service", "ls", "--format", "{{json .}}"])
     if svc_raw is None:
         r["services"] = na(_why("service ls indisponível (não-swarm)"))
@@ -248,6 +270,7 @@
             name = s.get("Name") or s.get("ID")
             insp = _first(_run(["docker", "service", "inspect", name]))
             if insp is None:
+                mudos.append(name)
                 continue
             red = redact_service(insp)
             img = split_image(red.get("image"))
@@ -274,6 +297,8 @@
                                  if _state(t) == "Running" and t.get("Node")}),
                 "failed_reason": _task_err(failed[0]) if failed else None,
             })
+            poderosos.append((red["name"] or name, acesso_novo.poderes_do_container(red["privileged"], "", red["cap_add"], red["mounts"]), "", ""))
+            abertas += [(red["name"] or name, porta) for porta in red["tcp_ports"]]
             r["findings"].extend(findings_for_workload({**red, **img}, scope="cluster-wide"))
 
     # --- quem é cada exporter de nó: o que liga a série do Prometheus ao hostname
@@ -291,18 +316,32 @@
                                    "reason": _why("service ps indisponível")})
 
     # --- containers (SÓ o nó conectado — escopo anotado em scope)
+    soltos, soltos_mudos = [], []
+    conhecidos = {s["name"] for s in r["services"]} | set(mudos) if svc_raw is not None else set()
     ps_raw = _run(["docker", "ps", "--format", "{{json .}}"])
     if ps_raw is None:
         r["not_collected"].append({"what": "containers (docker ps)", "reason": _why("indisponível")})
     for c in _jlines(ps_raw):
         insp = _first(_run(["docker", "container", "inspect", c.get("ID") or c.get("Names")]))
+        nome = c.get("Names") or c.get("ID")
+        servico = next((x.partition("=")[2] for x in str(c.get("Labels") or "").split(",")
+                        if x.startswith("com.docker.swarm.service.name=")), "")
+        # sem a lista de serviços, não dá para saber se o container é de um deles
+        solto, incerto = servico not in conhecidos, bool(servico) and svc_raw is None
+        if solto and (incerto or insp is None):
+            soltos_mudos.append(nome)
         if insp is None:
             continue
         red = redact_container(insp)
+        if solto and not incerto:
+            soltos.append((nome, acesso_novo.poderes_do_container(red["privileged"], red["pid_mode"], red["cap_add"], red["mounts"]),
+                           str(c.get("Ports") or ""), ""))
         img = split_image(red.get("image"))
         red["name"] = c.get("Names") or c.get("ID")
         r["findings"].extend(findings_for_workload({**red, **img}, scope=connected_node))
 
+    r["acesso_novo"] = _acesso(r, info, svc_raw, (poderosos, mudos), abertas, ps_raw, (soltos, soltos_mudos))
+
     # --- networks
     net_raw = _run(["docker", "network", "ls", "--format", "{{json .}}"])
     for n in _jlines(net_raw):
@@ -402,7 +441,7 @@
 
     fatos = {chave: bruto.get(chave) for chave in
              ("nodes", "services", "networks", "secrets", "configs", "stacks", "tls", "scope",
-              "impact_points", "disk", "exporter_por_container")
+              "impact_points", "disk", "exporter_por_container", "acesso_novo")
              if bruto.get(chave) is not None}
 
     # cada serviço vira um componente: é o papel dele que decide quais perguntas ele recebe.
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_acesso_no_cluster.py`
Esperado: PASSA (`6 passed`)

---

### Task 7: a novidade na parte "Invasão"

**Arquivos:**
- Alterar: `scripts/lib/frases.py`
- Alterar: `scripts/lib/partes.py`
- Alterar: `scripts/lib/termos.py`
- Alterar: `scripts/build_report.py`
- Teste: `tests/test_novidades_no_relatorio.py`

**Depende de:** Tasks 3 e 4

**Contrato que esta task publica:** `ctx["logins"]` ganha `acesso: [(nome, fatos.acesso_novo)]` e `faltou_clusters`; `frases.invasao(..., novidades=None)`

Vem antes da comparação entre rodadas porque o teste dela confere a página pronta.

- [x] **Step 1: escrever o teste que falha**

Crie `tests/test_novidades_no_relatorio.py`:

````python
# tests/test_novidades_no_relatorio.py
"""A novidade na parte "Invasão": pede para conferir, não mexe na nota e nunca cala o que não foi lido."""
import html

import pytest

import build_report as br
from lib import acesso_novo as an, remediacao
from lib.nota import nota_geral
from tests.test_parte_invasao import MUDO, cabeca, cluster, partes_de, relatorio, servidor, suspeita

NOVA = {"regra": "chave_nova", "severidade": "low", "objeto": "abc visto em 2026-12-30T10:00:00Z", "onde": "banco-01 · volta",
        "quem": "A leitura não mostra quem fez.", "aconteceu": "A chave apareceu entre a auditoria de 20/12/2026 e a de 30/12/2026."}
INICIAL = {"regra": "acesso_inicial", "severidade": "low", "objeto": "ponto de partida x", "onde": "banco-01", "quem": "Quem já tinha acesso.",
           "aconteceu": "Primeira leitura.", "lista": [f"Chave de acesso c{n}" for n in range(30)]}
INTEIRO = {"maquina": "m", "faltas": [], "contas": [], "fontes": {"tarefas": {"/etc/cron.d": an.escopo()}}}
FALTA = {**INTEIRO, "fontes": {"tarefas": {"/etc/cron.d": an.escopo("nao", an.SEM_PERMISSAO)}}}


def com(alvo, acesso=INTEIRO, achados=()):
    alvo["fatos"]["acesso_novo"] = acesso
    alvo["achados"] += [dict(a, alvo=alvo["nome"], como_resolver=remediacao.para(a["regra"])) for a in achados]
    return alvo


@pytest.mark.parametrize("alvos, estado, frase", [
    (lambda: [com(servidor(tentativas=9), achados=[NOVA, NOVA])], "atencao", "9 tentativas. Confira 2 novidades em 1 servidor."),
    (lambda: [com(servidor(tentativas=9), achados=[INICIAL])], "atencao", "9 tentativas. Confira quem tem acesso a 1 servidor."),
    (lambda: [com(servidor(tentativas=9), FALTA, [NOVA])], "atencao", "9 tentativas. Confira 1 novidade em 1 servidor. Faltou verificar 1 servidor."),
    (lambda: [com(servidor(tentativas=9), FALTA)], "sem_medida", "9 tentativas no que foi lido. Faltou verificar 1 servidor."),
    (lambda: [com(servidor(achados=[suspeita()], tentativas=9), achados=[NOVA])], "agir", "Alguém pode ter entrado em 1 servidor."),
    (lambda: [com(cluster(), achados=[NOVA])], "atencao", "Confira 1 novidade em 1 cluster. As tentativas de entrar não foram verificadas."),
    (lambda: [servidor(tentativas=9), com(cluster("m"), FALTA)], "sem_medida", "9 tentativas no que foi lido. Faltou verificar 1 cluster."),
    (lambda: [com(servidor(tentativas=9))], "ok", "9 tentativas. Nenhuma entrada suspeita em aberto."),
])
def test_frase_e_estado(alvos, estado, frase):
    assert cabeca(partes_de(relatorio(*alvos()))["invasao"]) == (estado, frase)


def test_bloco_com_os_cinco_campos_a_lista_inteira_e_a_ressalva():
    parte = html.unescape(partes_de(relatorio(com(servidor(), achados=[NOVA, INICIAL])))["invasao"])

    for campo in ("Quem foi", "O que aconteceu", "O que pode acontecer", "Como resolver", "Como conferir"):
        assert parte.count(f"<h4>{campo}</h4>") == 2
    assert all(f"<li>Chave de acesso c{n}</li>" in parte for n in range(30))
    assert parte.index("Chave de acesso nova no servidor") < parte.index("Confira quem já tem acesso")
    assert "banco-01 · volta" in parte and "pode apagar os próprios rastros" in parte


def test_o_que_faltou_traz_o_motivo_e_o_que_fazer():
    parte = html.unescape(partes_de(relatorio(com(servidor(), FALTA)))["invasao"])

    assert f"banco-01: não deu para ver as tarefas em /etc/cron.d ({an.SEM_PERMISSAO})." in parte


def test_novidade_nao_mexe_na_nota_e_a_ia_nao_a_torna_urgente():
    com_ela, sem = (nota_geral([cluster(), com(servidor(), achados=a)], [])["valor"] for a in ([NOVA], []))
    r = relatorio(com(servidor(), achados=[NOVA]), recomendacoes=[
        {"regra": "chave_nova", "titulo": "Ver", "porque": "x", "urgencia": "agora", "conferir": "y"}])

    assert com_ela == sem and "agora." not in cabeca(partes_de(r)["fazer"])[1]
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_novidades_no_relatorio.py`
Esperado: FALHA, porque a parte não conhece as cinco regras (`8 failed, 3 passed`)

- [x] **Step 3: escrever o código**

Aplique em `scripts/lib/frases.py`:

````diff
--- a/scripts/lib/frases.py
+++ b/scripts/lib/frases.py
@@ -116,11 +116,15 @@
     return "Nenhuma falha no que foi lido. Parte da rodada não foi lida." if parcial else "Nenhuma falha encontrada."
 
 
-def invasao(com_entrada, com_senha, tentativas, lidos, faltou, a_confirmar, sites=None):
+def invasao(com_entrada, com_senha, tentativas, lidos, faltou, a_confirmar, sites=None, novidades=None):
     """Contagens de servidores, menos `tentativas`. `sites` traz as dos sites, ou None se a rodada não os leu nem devia.
+    `novidades`, o que surgiu desde a última auditoria: {"novas", "onde", "iniciais", "faltou"}.
     Vale a primeira que casar."""
     s = sites or {"clusters": 0, "lidos": 0, "faltou": 0, "pedidos": 0, "piso": False, "expostos": 0, "a_conferir": 0}
+    n = novidades or {"novas": 0, "iniciais": "", "faltou": 0}
     faltas = [plural(faltou, "servidor", "servidores")] if faltou else []
+    if n["faltou"]:
+        faltas.append(plural(n["faltou"], "cluster", "clusters"))
     if s["faltou"]:
         faltas.append(f'os sites de {plural(s["faltou"], "cluster", "clusters")}')
     falta = f" Faltou verificar {' e '.join(faltas)}." if faltas else ""
@@ -136,6 +140,12 @@
     pedem = [f"{plural(com_senha, 'servidor precisa', 'servidores precisam')} fechar a senha."] if com_senha else []
     if s["a_conferir"]:
         pedem.append(f'Confira {plural(s["a_conferir"], "site", "sites")}.')
+    if n["novas"]:
+        pedem.append(f'Confira {plural(n["novas"], "novidade", "novidades")} em {n["onde"]}.')
+    if n["iniciais"]:
+        pedem.append(f'Confira quem tem acesso a {n["iniciais"]}.')
+    if pedem and not lidos and not s["lidos"]:
+        return f"{' '.join(pedem)} As tentativas de entrar não foram verificadas.{falta}"
     if pedem:
         return f"{houve}. {' '.join(pedem)}{falta}"
     if not lidos and not s["lidos"]:
````

Aplique em `scripts/lib/partes.py`:

````diff
--- a/scripts/lib/partes.py
+++ b/scripts/lib/partes.py
@@ -1,6 +1,6 @@
 """As partes do relatório, na ordem do menu. Cada fato é explicado em uma parte só: o Início e "O que
 fazer" resumem e apontam."""
-from lib import acessos, capa, frases, logins
+from lib import acesso_novo, acessos, capa, frases, logins
 from lib.blocos import render_bloco
 from lib.blocos.fila import _estado as estado_da_fila
 from lib.coletores.http import DIAS_DE_ALERTA
@@ -8,7 +8,7 @@
 from lib.html_comum import _e, inteiro, medido, nao_medido, painel, percentual, plural
 from lib.pagina import selo
 from lib.limites_produto import LIMITE_DE_CONEXOES
-from lib.regras import PARTE_DA_REGRA, REGRAS_DE_ARQUIVO
+from lib.regras import PARTE_DA_REGRA, REGRAS_DE_ARQUIVO, REGRAS_DE_NOVIDADE
 
 COLUNAS = (("agora", "Agora"), ("semana", "Esta semana"), ("depois", "Quando der"))
 CARTOES_POR_COLUNA = 3
@@ -220,6 +220,7 @@
     if d["nos"]:
         linhas.append(f'{plural(len(d["nos"]), "máquina do cluster ficou", "máquinas do cluster ficaram")} de fora: '
                       f'{", ".join(d["nos"])}. Declare no alvos.toml, como host, a que ainda não estiver lá com outro nome.')
+    linhas += [f"{nome}: {falta}." for nome, lido in d["acesso"] for falta in acesso_novo.faltas(lido)]
     for nome, lido in d["sites"]:
         if lido.get("junto_com"):
             linhas.append(f'Sites de {nome}: o log é o mesmo de {lido["junto_com"]}, e não é lido de novo.')
@@ -242,6 +243,20 @@
             "piso": any(x["piso"] for x in lidos), "expostos": len(expostos), "a_conferir": len(a_conferir)}
 
 
+def _novidades(ctx):
+    """O que surgiu e o que é a primeira leitura, com o lugar em palavras."""
+    servidores = {nome for nome, _ in ctx["logins"]["servidores"]}
+
+    def onde(regras):
+        alvos = {a.get("alvo") for a in ctx["achados"] if a.get("regra") in regras}
+        contagens = ((len(alvos & servidores), "servidor", "servidores"), (len(alvos - servidores), "cluster", "clusters"))
+        return " e ".join(plural(n, um, varios) for n, um, varios in contagens if n)
+
+    novas = [r for r in REGRAS_DE_NOVIDADE if r != "acesso_inicial"]
+    return {"novas": sum(a.get("regra") in novas for a in ctx["achados"]), "onde": onde(novas), "iniciais": onde(["acesso_inicial"]),
+            "faltou": ctx["logins"]["faltou_clusters"]}
+
+
 def _invasao(ctx):
     d = ctx["logins"]
     lidos = [lido for _, lido in d["servidores"] if lido["lido"]]
@@ -249,7 +264,7 @@
     faltou, a_confirmar = d["faltou"], d["a_confirmar"]
     com_entrada, com_senha = (len({a.get("alvo") for a in ctx["achados"] if a.get("regra") == regra})
                               for regra in ("entrada_suspeita", "senha_sob_ataque"))
-    sites = _sites_da_invasao(ctx)
+    sites, novidades = _sites_da_invasao(ctx), _novidades(ctx)
     falta = "".join(f"<li>{_e(linha)}</li>" for linha in _falta_verificar(d))
     numero, legenda = "—", "não verificado"
     if lidos:
@@ -261,14 +276,17 @@
     ressalva = "Quem entra com senha ou chave roubada, sem errar antes, não aparece aqui."
     if sites:
         ressalva += " Login nos sites não é verificado, e um período sem log no meio dos 7 dias não é percebido."
+    if d["acesso"]:
+        ressalva += " Quem entrou como administrador pode apagar os próprios rastros."
     return _parte("invasao", "Estão tentando entrar?",
-                  frases.invasao(com_entrada, com_senha, tentativas, len(lidos), faltou, a_confirmar, sites),
+                  frases.invasao(com_entrada, com_senha, tentativas, len(lidos), faltou, a_confirmar, sites, novidades),
                   frases.estado(_urgencias(ctx, "invasao"), fora=bool(com_entrada or sites and sites["expostos"]),
-                                alerta=bool(com_senha or sites and sites["a_conferir"]),
-                                medida=not faltou and not a_confirmar and not d["faltou_sites"]),
+                                alerta=bool(com_senha or novidades["novas"] or novidades["iniciais"] or sites and sites["a_conferir"]),
+                                medida=not faltou and not a_confirmar and not d["faltou_sites"] and not d["faltou_clusters"]),
                   [*ctx["problemas"]["invasao"],
                    f'<div class="rl-cx" data-divide><h3>O que faltou verificar</h3><ul class="bl-baixos">{falta}</ul></div>' if falta else ""],
-                  ressalva, "registro do SSH de cada servidor" + (" e log de acesso dos sites" if sites else ""),
+                  ressalva, "registro do SSH de cada servidor" + (" e log de acesso dos sites" if sites else "")
+                  + ("; chaves, tarefas, portas e containers comparados com a auditoria anterior" if d["acesso"] else ""),
                   ("Quem tentou entrar nos servidores" if lidos or not sites else "Arquivos secretos nos sites", numero, legenda, ""))
 
 
````

Aplique em `scripts/lib/termos.py`:

````diff
--- a/scripts/lib/termos.py
+++ b/scripts/lib/termos.py
@@ -10,7 +10,7 @@
     "sites": "Os endereços que as pessoas acessam e o que aconteceu com cada acesso.",
     "dados": "Onde as tarefas esperam e onde os dados ficam guardados.",
     "cair": "O que para de funcionar se uma peça cair.",
-    "invasao": "Quem tentou entrar nos servidores ou pegar arquivo secreto nos sites nos últimos 7 dias, e o que fazer.",
+    "invasao": "Quem tentou entrar nos servidores ou pegar arquivo secreto nos sites nos últimos 7 dias, o que passou a dar acesso a eles e o que fazer.",
     "seguranca": "Configurações que facilitam uma invasão ou aumentam o estrago dela.",
     "ferramentas": "O que foi visto nas ferramentas que você citou. Não entra na nota.",
     "registro": "Os riscos que você aceitou e o que a auditoria não conseguiu ver.",
@@ -34,7 +34,9 @@
     "cair": (("Ponto único de falha", r"\w", "Peça sem reserva."),),
     "invasao": (("SSH", r"\bSSH\b", "A porta por onde se administra um servidor."),
                 ("Endereço IP", r"endereço|\d+\.\d+\.\d+\.\d+", "O número que identifica quem se conectou."),
-                ("Chave", r"\bchave", "Arquivo que substitui a senha e não dá para adivinhar.")),
+                ("Chave", r"\bchave", "Arquivo que substitui a senha e não dá para adivinhar."),
+                ("Tarefa agendada", r"tarefas? agendada", "Programa que o servidor roda sozinho, na hora marcada."),
+                ("Porta", r"\bporta\b", "Entrada de rede do servidor.")),
     "seguranca": (("Container", r"container", "A caixa onde cada programa roda isolado."),
                   ("Root", r"\broot\b", "Usuário com poder total."),
                   ("Imagem", r"\bimage[mn]", "O pacote de onde o programa é iniciado."),
````

Aplique em `scripts/build_report.py`:

````diff
--- a/scripts/build_report.py
+++ b/scripts/build_report.py
@@ -1576,7 +1576,9 @@
         itens, sobra = itens[:MAXIMO_A_CONFERIR], itens[MAXIMO_A_CONFERIR:]
     for n, a in enumerate(itens):
         cr = a.get("como_resolver") or {}
-        campos = (("Quem foi", f'<p>{_e(a.get("quem"))}</p>'), ("O que aconteceu", f'<p>{_e(a.get("aconteceu"))}</p>'),
+        lista = "".join(f"<li>{_e(linha)}</li>" for linha in a.get("lista") or ())
+        lista = f'<ul class="bl-baixos">{lista}</ul>' if lista else ""
+        campos = (("Quem foi", f'<p>{_e(a.get("quem"))}</p>'), ("O que aconteceu", f'<p>{_e(a.get("aconteceu"))}</p>' + lista),
                   ("O que pode acontecer", _rich(cr.get("por_que_importa"))),
                   ("Quando não fazer", _rich(cr.get("quando_nao_fazer"))))
         esquerda = "".join(f"<h4>{titulo}</h4>{corpo}" for titulo, corpo in campos)
@@ -1586,7 +1588,7 @@
         blocos.append(
             f'<article class="rl-problema rl-g-{TOM_DA_SEVERIDADE.get(a.get("severidade"), "ok")}"{ancora} data-divide>'
             f'<h3><span class="bl-nivel">{_e(ROTULO_SEVERIDADE.get(a.get("severidade"), a.get("severidade")))}</span>'
-            f'{_e(cr.get("titulo") or rule_meta(regra).get("label", regra))}: {_e(a["objeto"] if a.get("site") else a.get("alvo"))}</h3>'
+            f'{_e(cr.get("titulo") or rule_meta(regra).get("label", regra))}: {_e(a["objeto"] if a.get("site") else a.get("onde") or a.get("alvo"))}</h3>'
             f'<div class="rl-par" data-colunas><div class="rl-prob" data-divide>{esquerda}</div>'
             f'<div class="rl-faz" data-divide><h4>Como resolver</h4>{_comandos(recs)}{_rich(cr.get("como_resolver"))}'
             f'<h4>Como conferir</h4>{conferir}</div></div></article>')
@@ -1917,7 +1919,8 @@
 def _problemas(achados, recomendacoes, corte):
     """{parte: [blocos]}: cada problema na parte do seu assunto."""
     por_parte, baixos = {p: [] for p in dict.fromkeys(PARTE_DA_REGRA.values())}, {}
-    for regra, itens in _agrupar_por_regra(_a_cobrar(achados)):
+    # o que surgiu agora vem antes da lista de quem já tinha acesso
+    for regra, itens in sorted(_agrupar_por_regra(_a_cobrar(achados)), key=lambda grupo: grupo[0] == "acesso_inicial"):
         parte = PARTE_DA_REGRA.get(regra, "sistemas")
         if _so_em_contagem(itens, corte):
             baixos.setdefault(parte, []).append(
@@ -2111,7 +2114,7 @@
 def _logins_da_rodada(r, alvos):
     """Servidores lidos ou não, máquinas de cluster que nenhum deles cobre e clusters sem lista de máquinas.
     None: rodada de antes desta leitura."""
-    from lib import acessos
+    from lib import acesso_novo, acessos
     from lib.logins import a_confirmar, em_parte
     opcoes = r.get("opcoes") or {}
     if not opcoes.get("dias_de_logins"):
@@ -2131,9 +2134,12 @@
     # rodada de antes da leitura dos sites não a promete: a parte continua só com os servidores
     sites = [(a.get("nome"), (a.get("fatos") or {}).get("acessos") or {"lido": False, "motivo": motivo(a)})
              for a in alvos if a.get("tipo") == "docker"] if opcoes.get("dias_de_acessos") else []
-    return {"servidores": servidores, "nos": nos, "clusters": clusters, "sites": sites,
+    acesso = [(a.get("nome"), lido) for a in _da_rodada(alvos) if (lido := (a.get("fatos") or {}).get("acesso_novo"))]
+    com_falta = {nome for nome, lido in acesso if acesso_novo.faltas(lido)}
+    return {"acesso": acesso, "faltou_clusters": len(com_falta - {nome for nome, _ in [*servidores, *clusters]}),
+            "servidores": servidores, "nos": nos, "clusters": clusters, "sites": sites,
             "faltou_sites": sum(not lido.get("junto_com") and (not lido["lido"] or acessos.em_parte(lido)) for _, lido in sites),
-            "faltou": len(nos) + len(clusters) + sum(not lido["lido"] or em_parte(lido) for _, lido in servidores),
+            "faltou": len(nos) + len(clusters) + sum(not lido["lido"] or em_parte(lido) or nome in com_falta for nome, lido in servidores),
             "a_confirmar": sum(a_confirmar(lido) for _, lido in servidores)}
 
 
@@ -2221,9 +2227,9 @@
         mediu_falhas=any("impact_points" in (a.get("fatos") or {}) and a.get("nome") not in _clusters_mudos(alvos)
                          for a in alvos),
         nao_se_aplica=_nao_se_aplica(alvos, papeis, ferramentas, cobrados, logins),
-        logins=logins or {"servidores": [], "nos": [], "clusters": [], "sites": [], "faltou": 0, "faltou_sites": 0, "a_confirmar": 0}, clusters_mudos=_clusters_mudos(alvos),
+        logins=logins or {"acesso": [], "faltou_clusters": 0, "servidores": [], "nos": [], "clusters": [], "sites": [], "faltou": 0, "faltou_sites": 0, "a_confirmar": 0}, clusters_mudos=_clusters_mudos(alvos),
         parcial=bool(_clusters_mudos(alvos)) or any(a.get("tipo") == "host" and not a.get("fatos") for a in _da_rodada(alvos))
-        or bool(logins and (logins["faltou"] or logins["faltou_sites"] or logins["a_confirmar"])),
+        or bool(logins and (logins["faltou"] or logins["faltou_sites"] or logins["faltou_clusters"] or logins["a_confirmar"])),
         html={"saude": saude_por_sistema(alvos, ctx["aceites"], corte["juntar_online"], medidas_por_stack(alvos)),
               "outros": _outros_papeis(alvos), "faixa_de_resposta": _faixa_de_resposta(alvos), "balanco": balanco,
               "aceites": _aceites_novo(ctx["aceites"]) or '<p class="bl-mini">Nenhum risco aceito.</p>',
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_novidades_no_relatorio.py`
Esperado: PASSA (`11 passed`)

---

### Task 8: rodada após rodada, até o dono responder

**Arquivos:**
- Alterar: `scripts/lib/historico.py`
- Alterar: `scripts/lib/aceites.py`
- Alterar: `scripts/collect.py`
- Alterar: `scripts/configurar.py`
- Teste: `tests/test_acesso_em_rodadas.py`
- Teste: `tests/test_texto_do_invasor.py`

**Depende de:** Tasks 4 a 7

**Contrato que esta task publica:** `historico.comparar_acesso(pasta_atual, alvos, em)`; `opcoes.acesso_novo`; aceite das cinco regras exige `objeto`, é definitivo e nunca fica obsoleto

- [x] **Step 1: escrever o teste que falha**

Crie `tests/test_acesso_em_rodadas.py`:

````python
# tests/test_acesso_em_rodadas.py
"""Rodada após rodada, com a coleta de verdade: a novidade fica até o dono responder ou o item sumir."""
import copy
import json

import pytest

import build_report as br
import collect
import configurar
from lib import aceites, acesso_novo as an
from tests.test_parte_invasao import LIDO

CHAVE = {"k1": {"nome": "ana@casa", "valor": ""}}
INTRUSA = {**CHAVE, "k2": {"nome": "volta", "valor": ""}}


@pytest.fixture
def rodar(tmp_path):
    (tmp_path / "default.toml").write_text('[relatorio]\npasta = "docs/infra"\n[historico]\ncomparar_com_anterior = true\n', encoding="utf-8")
    (tmp_path / "alvos.toml").write_text('[[alvo]]\nnome = "srv"\ntipo = "host"\nssh_destino = "root@srv"\n'
                                         '[[alvo]]\nnome = "outro"\ntipo = "host"\nssh_destino = "root@outro"\n', encoding="utf-8")
    (tmp_path / "config.toml").write_text('alvos = ["srv", "outro"]\n', encoding="utf-8")

    def rodada(dia, chaves=(), lido="sim", confirmar="srv", hora="10", **fontes):
        fontes = {"chaves": {"root": an.escopo(lido, None if lido == "sim" else "x", copy.deepcopy(dict(chaves)))}, **fontes}

        def coletor(alvo, contexto):
            acesso = {"maquina": "m", "faltas": [], "contas": ["root"], "fontes": copy.deepcopy(fontes)}
            return {"saude": "🟢", "fatos": {"logins": LIDO, "acesso_novo": acesso}, "componentes": [], "achados": [], "nao_coletado": []}
        pasta = tmp_path / "saida" / f"2026-12-{dia:02d}_1000"
        assert collect.main(["--padrao", str(tmp_path / "default.toml"), "--infra", str(tmp_path / "alvos.toml"),
                             "--projeto", str(tmp_path / "config.toml"), "--out", str(pasta), "--at", f"2026-12-{dia:02d}T{hora}:00:00Z",
                             "--confirmar", confirmar], coletores={"host": coletor}) == 0
        relatorio = json.loads((pasta / "report.json").read_text(encoding="utf-8"))
        return relatorio, next(a for a in relatorio["alvos"] if a["nome"] == "srv")

    def aceitar(achado):
        return configurar.main(["aceitar", "--projeto", str(tmp_path / "config.toml"), "--alvo", "srv", "--regra", achado["regra"],
                                "--objeto", achado["objeto"], "--motivo", "fui eu"])

    rodada.aceitar, rodada.projeto = aceitar, tmp_path / "config.toml"
    return rodada


def regras(alvo):
    return [a["regra"] for a in alvo["achados"]]


def test_estreia_pede_para_conferir_ate_o_dono_responder(rodar):
    _, alvo = rodar(1, CHAVE)
    assert regras(alvo) == ["acesso_inicial"] and alvo["saude"] == "🟢"
    assert regras(rodar(2, CHAVE)[1]) == ["acesso_inicial"]

    assert rodar.aceitar(alvo["achados"][0]) == 0
    assert regras(rodar(3, CHAVE)[1]) == []


@pytest.mark.parametrize("depois", [{"chaves": INTRUSA}, {"lido": "nao"}, {"confirmar": "outro"}], ids=["igual", "nao-lido", "fora"])
def test_chave_nova_continua_aberta(rodar, depois):
    rodar.aceitar(rodar(1, CHAVE)[1]["achados"][0])
    [nova] = rodar(2, INTRUSA)[1]["achados"]
    rodar(3, **depois)
    _, alvo = rodar(4, **depois)

    assert nova["regra"] == "chave_nova" and "01/12/2026" in nova["aconteceu"] and "02/12/2026" in nova["aconteceu"]
    assert [a["objeto"] for a in alvo["achados"]] == [nova["objeto"]]


def test_fui_eu_vale_para_sempre_e_a_chave_que_volta_avisa_de_novo(rodar):
    rodar.aceitar(rodar(1, CHAVE)[1]["achados"][0])
    rodar.aceitar(rodar(2, INTRUSA)[1]["achados"][0])

    relatorio, alvo = rodar(3, INTRUSA)
    assert regras(alvo) == [] and not any(a.get("obsoleto") for a in relatorio["aceites"])
    rodar(4, CHAVE)
    assert regras(rodar(5, INTRUSA)[1]) == ["chave_nova"]


def test_refazer_a_mesma_pasta_nao_perde_nem_repete(rodar):
    rodar.aceitar(rodar(1, CHAVE)[1]["achados"][0])
    [nova] = rodar(2, INTRUSA)[1]["achados"]
    assert [a["objeto"] for a in rodar(2, INTRUSA, hora="12")[1]["achados"]] == [nova["objeto"]]

    rodar.aceitar(nova)
    rodar(2, INTRUSA, hora="13")
    assert regras(rodar(2, INTRUSA, hora="14")[1]) == []


def test_aceita_ou_sumida_nao_sai_como_resolvida(rodar):
    rodar.aceitar(rodar(1, CHAVE)[1]["achados"][0])
    rodar.aceitar(rodar(2, INTRUSA)[1]["achados"][0])

    assert rodar(3, INTRUSA)[0]["historico"]["resolvidos"] == []


def test_aceite_sem_objeto_e_recusado(rodar, capsys):
    assert configurar.main(["aceitar", "--projeto", str(rodar.projeto), "--alvo", "srv", "--regra", "chave_nova", "--motivo", "x"]) != 0
    assert "--objeto" in capsys.readouterr().err


def test_aceite_escrito_a_mao_sem_objeto_para_a_auditoria():
    with pytest.raises(ValueError, match="sem objeto"):
        aceites.aplicar([], [{"alvo": "srv", "regra": "chave_nova", "motivo": "x"}], "2026-12-31")


def test_o_relatorio_mostra_a_novidade_e_nao_o_codigo_de_estranho(rodar):
    rodar.aceitar(rodar(1, CHAVE)[1]["achados"][0])
    relatorio, _ = rodar(2, INTRUSA)
    pagina = br.render_html_v3(relatorio)

    assert "Confira 1 novidade em 1 servidor." in pagina and "Chave de acesso nova no servidor: srv · volta" in pagina


def test_porta_que_surge_depois_de_uma_leitura_em_parte_e_avisada(rodar):
    def portas(*numeros, lido="sim"):
        return {"portas": {"servicos": an.escopo(lido, None, {f"tcp/{n}": {"nome": f"porta {n}", "valor": ""} for n in numeros})}}

    rodar(1, **portas(80))
    rodar(2, **portas(80, lido="parte"))
    _, alvo = rodar(3, **portas(80, 4444))

    assert [a["onde"] for a in alvo["achados"] if a["regra"] == "porta_nova"] == ["srv · porta 4444"]
````

Aplique em `tests/test_texto_do_invasor.py`:

````diff
--- a/tests/test_texto_do_invasor.py
+++ b/tests/test_texto_do_invasor.py
@@ -17,7 +17,14 @@
     from email.utils import formatdate
     monkeypatch.setattr("lib.runner.run_ssh", runner_falso({
         **SAIDAS_PADRAO, "ssh_hora": formatdate(AGORA).replace("-0000", "+0000"), "ssh_config": COM_SENHA,
-        "ssh_registro": VENENO + ERROS + ENTROU + prova, "ssh_cobertura": Falha("x"), "ssh_inicio": Falha("x")}))
+        "ssh_registro": VENENO + ERROS + ENTROU + prova, "ssh_cobertura": Falha("x"), "ssh_inicio": Falha("x"),
+        "maquina": "MARCADOR <b>\n", "contas": "MARCADOR<b>:x:0:0:MARCADOR:/root:/bin/bash\n",
+        "chaves_linhas:/root/.ssh/authorized_keys /root/.ssh/authorized_keys2": "/root/.ssh/authorized_keys:1\n/root/.ssh/authorized_keys2:0\n",
+        "chaves_impressoes:/root/.ssh/authorized_keys": f"256 SHA256:{'b' * 43} MARCADOR <b> (ED25519)\n",
+        "tarefas_cron": "a" * 64 + "  /etc/cron.d/MARCADOR <b>\n", "tarefas_systemd": "",
+        "portas": 'LISTEN 0 1 *:99 *:* users:(("MARCADOR <b>",pid=1,fd=3))\n',
+        "containers_soltos": f"{'c' * 64}\tMARCADOR <b>\t0.0.0.0:81->81/tcp\t\"MARCADOR\"\n",
+        f"containers_poderes:{'c' * 64}": f"{'c' * 64}\ttrue\t\tnull\tnull\n"}))
     (tmp_path / "default.toml").write_text('[relatorio]\npasta = "docs/infra"\n', encoding="utf-8")
     (tmp_path / "alvos.toml").write_text('[[alvo]]\nnome = "banco-01"\ntipo = "host"\nssh_destino = "root@banco-01"\n', encoding="utf-8")
     (tmp_path / "config.toml").write_text('alvos = ["banco-01"]\n', encoding="utf-8")
@@ -29,5 +36,6 @@
     relatorio, terminal = json.loads(bruto), capsys.readouterr()
 
     assert codigo == 0 and relatorio["alvos"][0]["fatos"]["logins"]["lido"] is bool(prova)
+    assert [a["regra"] for a in relatorio["alvos"][0]["achados"]].count("acesso_inicial") == 1
     saidas = [bruto, terminal.out, terminal.err, *(br._pagina(*br._montar(relatorio, {}), folhas=f) for f in (False, True))]
     assert not any("MARCADOR" in saida or "192.0.2.1" in saida for saida in saidas)
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_acesso_em_rodadas.py tests/test_texto_do_invasor.py`
Esperado: FALHA, porque a coleta não compara com a rodada anterior (`13 failed`)

- [x] **Step 3: escrever o código**

Aplique em `scripts/lib/historico.py`:

````diff
--- a/scripts/lib/historico.py
+++ b/scripts/lib/historico.py
@@ -4,8 +4,8 @@
 import json
 from pathlib import Path
 
-from lib import acessos
-from lib.regras import REGRAS_DE_INVASAO
+from lib import acesso_novo, acessos
+from lib.regras import REGRAS_DE_INVASAO, REGRAS_DE_NOVIDADE
 
 # o v2 não tinha componentes; comparar com ele vale, desde que o relatório diga a ressalva.
 # Recusar em silêncio faria a seção "desde a auditoria anterior" mentir por omissão.
@@ -76,6 +76,40 @@
             return
 
 
+def _acesso(alvo):
+    return (alvo.get("fatos") or {}).get("acesso_novo") or {"fontes": {}, "contas": None}
+
+
+def comparar_acesso(pasta_atual, alvos, em):
+    """Acrescenta a cada alvo o que surgiu desde a última rodada que leu cada coisa, e o que segue aberto.
+
+    A própria pasta conta como rodada anterior: refazer nela não pode apagar nem repetir o que ela achou.
+    """
+    acesso_novo.repartir(alvos)
+    memoria = {a["nome"]: {"base": {}, "contas": None, "abertos": None} for a in alvos if a.get("tipo") in ("host", "docker")}
+    for _, relatorio in _anteriores(pasta_atual, com_a_atual=True) if memoria else ():
+        for antigo in relatorio.get("alvos", []):
+            m = memoria.get(antigo.get("nome"))
+            if m is None or not (relatorio.get("opcoes") or {}).get("acesso_novo"):
+                continue
+            if m["abertos"] is None:                  # toda rodada carrega o que está aberto: basta a mais nova
+                m["abertos"] = [a for a in antigo.get("achados") or [] if a.get("regra") in REGRAS_DE_NOVIDADE]
+            lido = _acesso(antigo)
+            for fonte, escopos in lido["fontes"].items():
+                for onde, dados in escopos.items():
+                    leituras = m["base"].setdefault((fonte, onde), [])
+                    # uma leitura inteira encerra a busca; a que leu em parte não diz o que faltou nela
+                    if dados["lido"] != "nao" and not (leituras and leituras[-1][0]["lido"] == "sim" and not leituras[-1][0]["sem_ler"]
+                                                       and not leituras[-1][0].get("cedidos")):
+                        leituras.append((dados, relatorio["generated_at"]))
+            if m["contas"] is None and lido["contas"] is not None:
+                m["contas"] = (lido["contas"], relatorio["generated_at"])
+    for alvo in alvos:
+        if m := memoria.get(alvo["nome"]):
+            alvo["achados"] += acesso_novo.comparar(alvo["nome"], (alvo.get("fatos") or {}).get("acesso_novo"), m["base"], m["contas"],
+                                                m["abertos"] or [], em)
+
+
 def _chaves(relatorio, com_componente=True):
     """A chave inclui o COMPONENTE: duas filas com o mesmo problema no mesmo alvo são dois
     achados distintos, e o histórico precisa distinguir 'resolveu uma' de 'resolveu as duas'.
@@ -105,8 +139,9 @@
     lidos = {a.get("nome") for a in atual.get("alvos", [])
              if _logins(a).get("lido") and _logins(a).get("aceita_senha") != "nao_sei"}
     # e a dúvida que saiu dos 7 dias não foi resolvida por ninguém
+    # e a novidade some também quando o dono a aceita, ou quando muda de novo
     resolvidos = {c for c in antes - agora
-                  if c[2] != "arquivo_a_conferir" and (c[2] != "senha_sob_ataque" or c[0] in lidos)}
+                  if c[2] not in ("arquivo_a_conferir", *REGRAS_DE_NOVIDADE) and (c[2] != "senha_sob_ataque" or c[0] in lidos)}
     saida = {"vs": nome_anterior,
              "resolvidos": _formatar(resolvidos),
              "novos": _formatar(agora - antes),
````

Aplique em `scripts/lib/aceites.py`:

````diff
--- a/scripts/lib/aceites.py
+++ b/scripts/lib/aceites.py
@@ -8,7 +8,7 @@
 from datetime import date, datetime, timezone
 
 from lib.acessos import SEM_SITE, perto
-from lib.regras import REGRAS_DE_ARQUIVO
+from lib.regras import REGRAS_DE_ARQUIVO, REGRAS_DE_NOVIDADE
 
 PRECEDENCIA = {"infra": 0, "projeto": 1}     # o mais específico vence
 
@@ -104,8 +104,8 @@
     for aceite in aceites:
         if not aceite.get("alvo") or not aceite.get("regra"):
             raise ValueError(f"aceite sem alvo ou regra: {aceite}")
-        if aceite["regra"] == "entrada_suspeita" and not aceite.get("objeto"):
-            raise ValueError(f"aceite de entrada_suspeita em {aceite['alvo']} sem objeto: ele calaria qualquer invasão futura")
+        if aceite["regra"] in ("entrada_suspeita", *REGRAS_DE_NOVIDADE) and not aceite.get("objeto"):
+            raise ValueError(f"aceite de {aceite['regra']} em {aceite['alvo']} sem objeto: ele calaria qualquer invasão futura")
         if aceite["regra"] in REGRAS_DE_ARQUIVO:
             conferir_arquivo(aceite)
         # "já tratei" e "alarme falso" do mesmo caso convivem: um não substitui o outro
@@ -137,5 +137,5 @@
         saida.append({**aceite, "vencido": vencido,
                       # "era eu" vale para sempre: a entrada sai da janela, e a decisão continua certa
                       "obsoleto": not casou and aceite["alvo"] in coletados
-                                  and aceite["regra"] not in ("entrada_suspeita", *REGRAS_DE_ARQUIVO)})
+                                  and aceite["regra"] not in ("entrada_suspeita", *REGRAS_DE_ARQUIVO, *REGRAS_DE_NOVIDADE)})
     return sorted(saida, key=lambda a: (a.get("alvo") or "", a.get("regra") or ""))
````

Aplique em `scripts/collect.py`:

````diff
--- a/scripts/collect.py
+++ b/scripts/collect.py
@@ -665,7 +665,7 @@
     relatorio = report_mod.novo(generated_at=args.at)
     relatorio["opcoes"] = {"janela": contexto["janela"], "orcamento": contexto["orcamento"],
                            "orcamento_urls": contexto["orcamento_urls"], "top": top, "dias_de_logins": logins.DIAS,
-                           "dias_de_acessos": acessos.DIAS}
+                           "dias_de_acessos": acessos.DIAS, "acesso_novo": True}
     for alvo in escolhidos:
         if alvo["nome"] not in confirmados:
             registro = report_mod.novo_alvo(alvo["nome"], alvo["tipo"], onde_de(alvo))
@@ -681,6 +681,7 @@
     from lib import historico as hist
     # antes dos aceites, para o "era eu" valer também para o que veio de outra rodada
     hist.trazer_entradas_abertas(Path(args.out), relatorio["alvos"])
+    hist.comparar_acesso(Path(args.out), relatorio["alvos"], args.at)
     try:
         relatorio["aceites"] = aceites_mod.aplicar(relatorio["alvos"], cfg.aceites(),
                                                    hoje=args.at[:10])
````

Aplique em `scripts/configurar.py`:

````diff
--- a/scripts/configurar.py
+++ b/scripts/configurar.py
@@ -13,7 +13,7 @@
 from lib.aceites import conferir_arquivo
 from lib.config import (ARQUIVO_DO_PROJETO, ConfigInvalida, caminho_do_projeto,
                         caminho_dos_alvos, carregar, exigir_pasta_protegida)
-from lib.regras import REGRAS_DE_ARQUIVO
+from lib.regras import REGRAS_DE_ARQUIVO, REGRAS_DE_NOVIDADE
 
 EXIT_OK, EXIT_ERRO = 0, 2
 
@@ -147,7 +147,7 @@
         print("aceitar exige --motivo: aceite sem justificativa é achado escondido.", file=sys.stderr)
         return EXIT_ERRO
     de_arquivo = args.regra in REGRAS_DE_ARQUIVO
-    definitivo = args.regra == "entrada_suspeita" or de_arquivo
+    definitivo = de_arquivo or args.regra in ("entrada_suspeita", *REGRAS_DE_NOVIDADE)
     if (args.tratado_em or args.tamanhos) and not de_arquivo:
         print(f"--tratado-em e --tamanhos só valem para {' e '.join(REGRAS_DE_ARQUIVO)}.", file=sys.stderr)
         return EXIT_ERRO
@@ -160,7 +160,7 @@
             print(erro, file=sys.stderr)
             return EXIT_ERRO
     if definitivo and not args.objeto:
-        print("entrada_suspeita exige --objeto, com o endereço e o horário que estão no report.json: sem ele, "
+        print(f"{args.regra} exige --objeto, igual ao que está no report.json: sem ele, "
               "o aceite calaria qualquer invasão futura neste servidor.", file=sys.stderr)
         return EXIT_ERRO
     projeto = caminho_do_projeto(args.projeto)
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_acesso_em_rodadas.py tests/test_texto_do_invasor.py`
Esperado: PASSA (`13 passed`)

---

### Task 9: os textos da skill

**Arquivos:**
- Alterar: `SKILL.md`
- Alterar: `references/what-to-collect.md`
- Alterar: `references/commands-allowlist.md`

**Depende de:** Task 8

- [x] **Step 1: atualizar os textos**

Aplique em `SKILL.md`:

````diff
--- a/SKILL.md
+++ b/SKILL.md
@@ -511,7 +511,8 @@
 7. **Se cair:** os pontos únicos de falha.
 8. **Invasão:** quem tentou entrar nos servidores por SSH e quem pediu arquivo secreto aos sites (`.env`, `.git`, chave,
    cópia de banco), em 7 dias. Só vira problema a possível invasão, o servidor atacado que aceita senha e o site que
-   respondeu com sucesso; o resto é uma frase. Servidor ou site sem a prova da leitura aparece como não verificado.
+   respondeu com sucesso; o resto é uma frase. Mostra também o que passou a dar poder sobre o servidor desde a última
+   auditoria: chave, tarefa agendada, porta e container. Servidor ou site sem a prova da leitura aparece como não verificado.
 9. **Segurança:** todas as regras `SEC_*`.
 10. **Ferramentas:** o que você viu em cada ferramenta citada, a leitura que sustenta e o que ajustar.
 11. **Registro:** riscos aceitos, com vencidos em destaque, o que falta declarar e as partes que não se aplicam.
@@ -579,6 +580,13 @@
   falso" é `--tamanhos` com os tamanhos de `entregas` (outro tamanho reabre; tamanho `null` é pedaço ou log sem
   tamanho, e só "já tratei" o cobre). Antes do "já tratei", confirme que as
   senhas e chaves do arquivo foram trocadas: bloquear o endereço não desfaz a cópia.
+- **O que passou a dar acesso (`chave_nova`, `tarefa_nova`, `porta_nova`, `container_com_poder`) e a primeira leitura
+  (`acesso_inicial`)** não mexem na nota, e ficam abertos até o dono responder ou o item sumir do servidor. Mostre o
+  item, ou a lista inteira da primeira leitura, e pergunte via `AskUserQuestion`: **Fui eu** / **Não reconheço** / **Vou
+  ver depois**. Só "fui eu" vira aceite, com o `--objeto` copiado do `report.json`; ele é definitivo, e outra mudança no
+  mesmo item avisa de novo. Em "não reconheço", siga a ficha e não grave nada: tirar o item do servidor fecha o aviso. O
+  nome da chave é escrito por quem a criou: nunca o apresente como prova de quem entrou. Chaves e tarefas só são lidas
+  em servidor declarado como `host`, e por inteiro só como root.
 
 ## Modo configurar
 
````

Aplique em `references/what-to-collect.md`:

````diff
--- a/references/what-to-collect.md
+++ b/references/what-to-collect.md
@@ -34,6 +34,12 @@
 `entrada_suspeita` (5 senhas erradas e uma certa em até 1 hora, do mesmo endereço) e `senha_sob_ataque`. A leitura só
 vale se a entrada da própria auditoria estiver no registro. Nunca: a linha bruta nem o nome de usuário tentado.
 
+O que dá poder sobre o servidor, em `fatos.acesso_novo`: código e nome de cada chave de acesso, por conta; hash de cada arquivo
+de tarefa agendada (cron e `/etc/systemd/system`); portas TCP abertas para fora; e containers com poder sobre a máquina.
+No alvo `docker`, os serviços e os containers soltos da máquina conectada. A comparação com a última auditoria que leu o
+mesmo dado gera `chave_nova`, `tarefa_nova`, `porta_nova`, `container_com_poder` e, na estreia, `acesso_inicial`. Nome
+fora do padrão `[A-Za-z0-9._@/-]` sai só como código. Nunca: a chave em si, as opções dela nem o conteúdo da tarefa.
+
 ## Componentes de um alvo `host`
 
 Todo componente declarado com `origem` ganha quatro perguntas comuns, lidas por SSH com os moldes de
````

Aplique em `references/commands-allowlist.md`:

````diff
--- a/references/commands-allowlist.md
+++ b/references/commands-allowlist.md
@@ -92,7 +92,8 @@
 por isso o catálogo proíbe `;`, `|`, `&`, `$`, crase, `<`, `>`, `%` e quebra de linha.
 
 A leitura do registro de entradas acrescenta `-o ControlMaster=no -o ControlPath=none`: ela precisa de uma conexão
-nova, porque é a entrada dela no registro que prova que a leitura funcionou.
+nova, porque é a entrada dela no registro que prova que a leitura funcionou. As leituras de chaves, tarefas e containers
+acrescentam `-o LogLevel=ERROR`, para o aviso de boas-vindas do servidor não se misturar aos erros do comando.
 
 ## Moldes e vagas (alvo host)
 
@@ -107,6 +108,8 @@
 | `{unidade}` `{container}` | `origem` do componente, sem o `tipo:` | `[A-Za-z0-9][A-Za-z0-9._@:-]{0,127}` |
 | `{porta}` | `portas` do componente ou `porta_padrao` do catálogo | inteiro de 1 a 65535 |
 | `{colecao}` | resposta do Qdrant | `[A-Za-z0-9_-]{1,64}`; fora disso o item é pulado e dito |
+| `{arquivos_de_chaves}` `{arquivo_de_chaves}` | `sshd -T` e a lista de contas do servidor | a mesma de `{backup_pasta}`, em cada caminho |
+| `{containers}` | ids do `docker ps` | `[0-9a-f]{12,64}`, em cada um |
 | `{backup_pasta}` | `alvos.toml` | absoluto, `[A-Za-z0-9._/-]`, sem `..` |
 
 O processo não tem vaga: `ps -e -o comm=,rss=,etimes=` é literal e o filtro pelo nome é feito na skill.
````

- [x] **Step 2: rodar os testes que leem esses textos**

Rode: `python3 -m pytest -q $(grep -lE 'SKILL.md|allowlist.md' tests/*.py)`
Esperado: PASSA

---

### Task 10: conferir tudo e publicar

**Arquivos:**
- Alterar: `CHANGELOG.md`

**Depende de:** Tasks 2 a 9

- [x] **Step 1: rodar a suíte inteira**

Rode, da raiz da skill: `python3 -m pytest -q`
Esperado: PASSA (3249 testes). `test_limpeza[jwt]` mede tempo e às vezes falha nesta máquina, desde antes desta fatia: rode-o sozinho de novo

- [x] **Step 2: pedir a autorização do dono para a auditoria real**

A autorização da medição já foi usada. Pergunte de novo, dizendo o servidor, o usuário e que é só leitura. Use o endereço interno. O servidor vai num arquivo de alvos temporário, fora do repositório: o do dono não é alterado.

- [x] **Step 3: rodar duas auditorias seguidas do mesmo servidor**

Esperado: a primeira traz 1 `acesso_inicial` por alvo; a segunda traz o mesmo item e nenhum outro das cinco regras. Mostre o relatório ao dono. Nenhum arquivo dessas rodadas entra no repositório.

- [x] **Step 4: publicar no repositório local**

```bash
make sync SKILL=sw-infra-audit BUMP=minor
```

Em `CHANGELOG.md`, em `## [Não publicado]`, na seção `### Alterado`:

```markdown
- **sw-infra-audit** 0.28.0: a parte "Invasão" avisa o que passou a dar poder sobre o servidor desde a última auditoria: chave de acesso, tarefa agendada, porta aberta e container. Na estreia, pede para conferir quem já tem acesso. Não mexe na nota.
```

- [x] **Step 5: gate de segurança**

Rode: `make check`
Esperado: nenhum achado. Commit e push só com o sim do dono, cada um.

## Ajustes durante a execução

- **2026-12-31** — Base da revisão final: 9d0c5c693ff5ef411fd0392f1360831f514dfe1d. A fonte da skill está fora do git: o diff da revisão é contra a 0.27.0 publicada nesse commit.
- **2026-12-31** — Tasks 2 a 9 aplicadas. O code review final achou 8 problemas, e o dono mandou corrigir todos; o código das tasks acima já é o corrigido. Mudou: cada item é comparado com a última rodada que o leu de verdade, e não com a última que respondeu; o que nenhuma leu vira "confira", inclusive porta; comando que falha calado não conta como lido; o aviso de boas-vindas do SSH não atrapalha a leitura; o aviso de container acompanha o poder que ele perde, e fecha se voltar ao que era; o servidor só cede ao cluster o container que o cluster viu, e guarda o código do que cedeu; sem o nome da máquina, o que é do Swarm fica não verificado; só a quebra de linha de verdade separa os nomes.
- **2026-12-31** — Duas auditorias reais seguidas de um servidor e do cluster dele, como root e só leitura: tudo lido, nenhuma falta, um `acesso_inicial` por alvo e nenhum item novo na segunda. Os containers com poder vistos no servidor foram todos cedidos ao cluster. Não provado em servidor real: usuário sem root e container solto.
