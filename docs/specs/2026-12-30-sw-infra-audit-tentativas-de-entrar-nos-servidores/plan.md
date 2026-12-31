# Plano de implementação — sw-infra-audit: tentativas de entrar nos servidores

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** o relatório passa a responder "Estão tentando entrar?" para os servidores declarados por SSH, sem nunca dizer que está tudo certo sobre o que não foi lido.

**Arquitetura:** o coletor do host lê o registro do SSH por comandos fixos do catálogo e só aceita a leitura se a entrada da própria auditoria estiver nele. `lib/logins.py`, puro, transforma o texto em contagem, endereço e horário, e produz os achados. `collect.py` traz a possível invasão que ficou aberta em rodadas anteriores, e o relatório ganha a parte "Invasão".

**Stack:** Python 3 só com biblioteca padrão; `pytest` em `tests/` da skill; Chromium sem janela para o PDF.

**Onde se trabalha:** a fonte da skill fica em `~/.claude/skills/sw-infra-audit/` (fora do git). Os caminhos abaixo são relativos a essa pasta, e cada comando roda a partir dela. O repositório só recebe na última task, por `make sync`; commit e push só com o sim do dono. Os blocos `diff` se aplicam com `patch -p1`.

**Regras da execução:** nunca ler nem criar o `keys.env` real. Nada de caminho do home, nome, endereço nem número de rodada real em teste, mensagem ou texto. Rodada real só na pasta temporária. Browser só sem janela.

**Linha de base:** 2794 testes passando. O código deste plano já rodou numa cópia temporária da skill, task por task, na ordem abaixo. No fim, a suíte inteira da cópia passou: 2897.

**O que a cópia mostrou e o spec não dizia:**
- `ssh_entradas` só acrescenta algo quando o registro bate no teto de linhas, e `ssh_inicio` só quando não há registro de 7 dias. Fora desses casos, não rodam.
- O nome do servidor vem no próprio registro. É por ele que uma máquina de cluster é reconhecida como já lida, mesmo que o alvo tenha outro nome.
- `--objeto` é obrigatório para aceitar uma possível invasão: sem ele, o aceite calaria qualquer invasão futura no servidor.
- Com mais um quadro, o Início passava para duas folhas do PDF. A grade mudou, e o teste de largura passou a cobrir a rodada com ferramenta citada.

**O que o revisor do plano mudou:** um ataque novo do mesmo endereço vira outro item, mesmo com o anterior aceito; PID repetido não junta conexões diferentes; cluster sem lista de máquinas e servidor fora da rodada contam como não verificados; conexão que cai sem dizer usuário deixa de contar como tentativa; aceite sem `objeto` escrito à mão é recusado. O spec foi ajustado nesses pontos.

**Risco conhecido:** alguns programas de ataque mandam uma senha mesmo ao servidor que só aceita chave, e o SSH pode registrar isso como senha errada [suposição]. Nesse servidor, a parte diria "Falta confirmar" enquanto os ataques durarem. É o lado seguro do erro, e é o que o spec pede. Se acontecer numa rodada real, volta ao dono como decisão.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Nenhum nome de usuário tentado sai da coleta | Task 3, `test_nome_malicioso_nao_troca_o_endereco_nem_sai`; Task 8, `test_marcador_nao_aparece_em_saida_nenhuma` (`report.json`, terminal, página e folhas do PDF) |
| Sem a prova desta rodada, a parte nunca sai como `ok` | Task 5, `test_sem_a_prova_nao_conta_como_lido`; Task 8, `test_cada_situacao_tem_a_sua_frase` |
| Só comandos literais no catálogo, com os mesmos caracteres recusados | Task 2, `test_catalogo_host.py` |
| Os comandos de um servidor dividem 60 s | Task 5, `test_todos_os_comandos_dividem_um_prazo` |

**Risco primeiro:** a suposição que derruba o desenho é "a auditoria consegue ler o registro do SSH nos servidores do dono". Ela é a Task 1, e já foi respondida.

---

### Task 1: ler o registro em servidores reais (spike)

**Arquivos:**
- Teste: `spike.py`, só na pasta temporária; não vira código da skill

**Depende de:** nada

**Deu certo se** a entrada da auditoria aparece no registro, os comandos cabem em 20 s e `sshd -T` responde. **Se não**, o spec volta para revisão.

- [x] **Step 1: pedir autorização ao dono, dizendo os comandos e os servidores**

Feito em 2026-12-30.

- [x] **Step 2: rodar os seis comandos, só leitura, e mostrar só números e formatos**

Deu certo em todos os servidores, em duas versões do systemd, com `sshd` e com `sshd-session`. A prova aparece em segundos, cada comando fica abaixo de 10 s, `--grep` e `--lines=+1` funcionam e o registro cobre os 7 dias. Nenhuma senha errada apareceu: o formato dessas linhas segue só a fonte do OpenSSH.

---

### Task 2: ler o registro por uma conexão nova

**Arquivos:**
- Alterar: `scripts/lib/runner.py`
- Alterar: `references/host/linux.toml`
- Alterar: `tests/apoio_host.py`
- Teste: `tests/test_runner_ssh.py`
- Teste: `tests/test_catalogo_host.py`

**Depende de:** nada

**Contrato que esta task publica:** `runner.run_ssh(..., nova=False, avisos=None)`; comandos `ssh_hora`, `ssh_registro`, `ssh_entradas`, `ssh_cobertura`, `ssh_inicio` e `ssh_config`; em `runner_falso`, uma saída pode ser uma função que recebe `nova`

- [x] **Step 1: escrever o teste que falha**

Aplique em `tests/test_runner_ssh.py`:

````diff
--- a/tests/test_runner_ssh.py
+++ b/tests/test_runner_ssh.py
@@ -56,3 +56,12 @@
         runner.run_ssh("usuario@srv", None, "id -un", timeout=20)
     env = m.call_args[1]["env"]
     assert "DOCKER_HOST" not in env and "SENHA_DO_BANCO" not in env and "DOCKER_CONTEXT" not in env
+
+
+def test_conexao_nova_nao_reaproveita_a_aberta_e_o_aviso_volta():
+    avisos = []
+    with mock.patch("lib.runner.subprocess.run", return_value=_ok(stderr="Hint: aviso")) as m:
+        saida = runner.run_ssh("usuario@srv", None, "id -un", timeout=20, nova=True, avisos=avisos)
+
+    assert "ControlMaster=no" in m.call_args[0][0] and "ControlPath=none" in m.call_args[0][0]
+    assert (saida, avisos) == ("root\n", ["Hint: aviso"])
````

Aplique em `tests/test_catalogo_host.py`:

````diff
--- a/tests/test_catalogo_host.py
+++ b/tests/test_catalogo_host.py
@@ -3,7 +3,8 @@
 from lib import catalogo_host
 
 CHAVES = {"usuario", "kernel", "sistema", "disco", "memoria", "carga", "cpus", "boot",
-          "servicos", "portas", "containers", "processos"}
+          "servicos", "portas", "containers", "processos",
+          "ssh_hora", "ssh_registro", "ssh_entradas", "ssh_cobertura", "ssh_inicio", "ssh_config"}
 
 
 def test_o_catalogo_da_skill_traz_todos_os_comandos_e_a_lista_ignorar():
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_runner_ssh.py tests/test_catalogo_host.py`
Esperado: FALHA, porque `argv_ssh` e `run_ssh` não conhecem `nova`, e o catálogo não tem os comandos (`2 failed, 17 passed`)

- [x] **Step 3: escrever o código**

Aplique em `scripts/lib/runner.py`:

````diff
--- a/scripts/lib/runner.py
+++ b/scripts/lib/runner.py
@@ -84,15 +84,17 @@
 from lib.coletores.docker_allowlist import NotAllowed
 
 
-def argv_ssh(destino, porta, comando, conexao=10):
+def argv_ssh(destino, porta, comando, conexao=10, nova=False):
     """O molde ÚNICO do ssh. `RemoteCommand=none` e `RequestTTY=no` existem porque o
-    `~/.ssh/config` do dono fica ligado: um `RemoteCommand` lá trocaria o que roda no servidor."""
+    `~/.ssh/config` do dono fica ligado: um `RemoteCommand` lá trocaria o que roda no servidor.
+    `nova` impede reaproveitar uma conexão aberta, que não deixaria entrada no registro."""
     return ["ssh", "-o", "BatchMode=yes", "-o", f"ConnectTimeout={int(conexao)}",
             "-o", "RemoteCommand=none", "-o", "RequestTTY=no",
+            *(["-o", "ControlMaster=no", "-o", "ControlPath=none"] if nova else []),
             *(["-p", str(porta)] if porta else []), destino, comando]
 
 
-def run_ssh(destino, porta, comando, timeout, errors=None, vagas=None, entrada=None):
+def run_ssh(destino, porta, comando, timeout, errors=None, vagas=None, entrada=None, nova=False, avisos=None):
     """Roda UM comando de host. Sem `vagas`, o comando é um texto literal do catálogo de host; com
     `vagas`, é um molde dos catálogos, e `lib/vagas.py` o preenche com valores validados. Destino,
     porta e comando são conferidos ANTES do subprocesso; fora do permitido é bug de dev e levanta
@@ -100,6 +102,8 @@
 
     `entrada` vai pelo stdin do ssh (o arquivo de opções com a senha do banco) e nunca pelo argv. Sem
     ela, o stdin é fechado: herdado da skill, um comando remoto poderia ler o terminal de quem audita.
+
+    `avisos` recebe o que o comando que deu certo escreveu no stderr.
     """
     from lib import vagas as vagas_mod
     from lib.alvos import DESTINO
@@ -121,7 +125,7 @@
     if entrada is not None and not isinstance(entrada, str):
         raise NotAllowed("a entrada do comando remoto precisa ser texto")
     label = f"ssh {destino}"
-    cmd = argv_ssh(destino, porta, remoto, conexao=max(1, min(10, int(timeout))))
+    cmd = argv_ssh(destino, porta, remoto, conexao=max(1, min(10, int(timeout))), nova=nova)
     kwargs = {"input": entrada} if entrada is not None else {"stdin": subprocess.DEVNULL}
     try:
         p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, shell=False,
@@ -141,6 +145,8 @@
         _err(errors, label, _clean(p.stderr) or f"saiu com código {p.returncode}")
         _codigo(errors, p.returncode)
         return None
+    if avisos is not None and p.stderr:
+        avisos.append(p.stderr)
     return p.stdout
 
 
````

Aplique em `references/host/linux.toml`:

````diff
--- a/references/host/linux.toml
+++ b/references/host/linux.toml
@@ -26,6 +26,16 @@
 # O filtro pelo nome do componente é feito na skill: o processo não vira vaga.
 processos = "ps -e -o comm=,rss=,etimes="
 
+# Quem tentou entrar por SSH, em 7 dias e 1 hora: a entrada do começo precisa da hora anterior a ela. Sem `-q`: ele cala o aviso de falta de permissão. O nome do
+# programa não entra no filtro, porque quem escreve é `sshd` ou `sshd-session`, conforme a versão.
+ssh_hora = "date -R"
+ssh_registro = "journalctl -u 'ssh' -u 'sshd' -u 'ssh@*' -u 'sshd@*' --since=-169hours --output=short-unix --no-pager --lines=20000"
+# só quando `ssh_registro` bate no teto de linhas: as entradas que ele cortou
+ssh_entradas = "journalctl -u 'ssh' -u 'sshd' -u 'ssh@*' -u 'sshd@*' --since=-169hours --output=short-unix --no-pager --lines=20000 --grep='^Accepted'"
+ssh_cobertura = "journalctl --system --until=-169hours --lines=1 --output=short-unix --no-pager"
+ssh_inicio = "journalctl --system --lines=+1 --output=short-unix --no-pager"
+ssh_config = "/usr/sbin/sshd -T"
+
 # Moldes: comando com VAGA. Cada vaga tem validador em lib/vagas.py, e o runner monta o comando antes
 # do subprocesso. Os caracteres proibidos são os mesmos dos comandos literais.
 [molde]
````

Aplique em `tests/apoio_host.py`:

````diff
--- a/tests/apoio_host.py
+++ b/tests/apoio_host.py
@@ -27,7 +27,7 @@
             return vagas["sql"].replace("{colecao}", str(vagas.get("colecao", "{colecao}")))
         return f"{por_molde[comando]}:{next(iter(vagas.values()))}"
 
-    def run_ssh(destino, porta, comando, timeout, errors=None, vagas=None, entrada=None):
+    def run_ssh(destino, porta, comando, timeout, errors=None, vagas=None, entrada=None, nova=False, avisos=None):
         chave = _chave(comando, vagas)
         if chamadas is not None:
             chamadas.append(chave)
@@ -39,6 +39,8 @@
                                "reason": f"não abri a sessão para {destino} (a VPN está ligada?)"})
             return None
         saida = saidas.get(chave)
+        if callable(saida):
+            saida = saida(nova)
         if saida is None or isinstance(saida, Falha):
             if errors is not None:
                 falha = saida if isinstance(saida, Falha) else Falha(f"{chave} falhou")
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_runner_ssh.py tests/test_catalogo_host.py`
Esperado: PASSA (`19 passed`)

---

### Task 3: contar tentativas e achar a entrada suspeita

**Arquivos:**
- Criar: `scripts/lib/logins.py`
- Teste: `tests/test_logins.py`

**Depende de:** nada

**Contrato que esta task publica:** `lib/logins.py`: `ler`, `hora`, `primeira_hora`, `tem_prova`, `contar`, `entradas_sem_conferir`, `aceita_senha`, `achados`, `carimbo`, `dia`, `REGRAS_PRODUZIDAS`, `DIAS`, `TETO`

- [x] **Step 1: escrever o teste que falha**

Crie `tests/test_logins.py`:

````python
# tests/test_logins.py
import pytest

from lib import logins

BASE = 1_798_000_000.0
IP, OUTRO = "203.0.113.7", "198.51.100.4"


def reg(*linhas):
    """(segundos depois da BASE, pid, texto) como o journalctl escreve em short-unix."""
    return logins.ler("\n".join(f"{BASE + s:.6f} banco-1 sshd-session[{pid}]: {texto}" for s, pid, texto in linhas))


def errou(s, pid, ip=IP, usuario="root", metodo="password"):
    return s, pid, f"Failed {metodo} for {usuario} from {ip} port 4022 ssh2"


def entrou(s, pid, ip=IP, metodo="password", conta="root", resto=""):
    return s, pid, f"Accepted {metodo} for {conta} from {ip} port 4022 ssh2{resto}"


def test_cinco_erros_e_uma_certa_na_mesma_hora_e_suspeita():
    r = logins.contar(reg(*[errou(n * 60, n) for n in range(5)], entrou(400, 9)))

    assert r["suspeitas"] == [{"ip": IP, "conta": "root", "erros": 5, "quando": logins.carimbo(BASE + 400)}]
    assert r["tentativas"] == 5


@pytest.mark.parametrize("linhas", [
    [*[errou(n, n) for n in range(4)], entrou(10, 9)],                          # quatro erros: o dono que errou
    [*[errou(n, n) for n in range(5)], entrou(3700, 9)],                        # mais de uma hora depois
    [*[errou(n, n, ip=OUTRO) for n in range(5)], entrou(10, 9)],                # os erros são de outro endereço
    [*[errou(n, n) for n in range(5)], entrou(10, 9, metodo="publickey", resto=": ED25519 SHA256:abc")],
], ids=["poucos", "tarde", "outro-ip", "chave"])
def test_o_que_nao_e_suspeita(linhas):
    assert logins.contar(reg(*linhas))["suspeitas"] == []


def test_cinco_erros_na_mesma_conexao_contam_cinco_e_uma_tentativa():
    r = logins.contar(reg(*[errou(n, 7) for n in range(5)], entrou(60, 8)))

    assert r["suspeitas"][0]["erros"] == 5 and r["tentativas"] == 1


def test_erro_so_na_linha_do_pam_conta_e_nao_dobra_com_a_do_sshd():
    pam = [(n, 7, f"error: PAM: Authentication failure for root from {IP}") for n in range(5)]
    sshd = [errou(n, 7, metodo="keyboard-interactive/pam") for n in (3, 4)]

    r = logins.contar(reg(*pam, *sshd, entrou(60, 8, metodo="keyboard-interactive/pam")))

    assert r["suspeitas"][0]["erros"] == 5


def test_entradas_do_mesmo_ataque_viram_um_item_so():
    r = logins.contar(reg(*[errou(n, n) for n in range(6)], entrou(10, 8), entrou(20, 9)))

    assert [s["quando"] for s in r["suspeitas"]] == [logins.carimbo(BASE + 10)]


@pytest.mark.parametrize("texto", [
    f"Invalid user teste from {IP} port 4022", f"Invalid user  from {IP} port 4022",
    f"Connection closed by authenticating user root {IP} port 4022 [preauth]",
    f"Disconnecting authenticating user root {IP} port 4022: Too many authentication failures [preauth]",
    f"error: maximum authentication attempts exceeded for invalid user x from {IP} port 4022 ssh2 [preauth]",
    f"Connection reset by authenticating user root {IP} port 4022 [preauth]",
    f"Disconnected from invalid user x {IP} port 4022 [preauth]",
])
def test_quem_desiste_antes_de_entrar_e_tentativa(texto):
    r = logins.contar(reg((0, 1, texto)))

    assert r["tentativas"] == 1 and dict(r["ips"]) == {IP: 1}


def test_sessao_normal_nao_e_tentativa():
    r = logins.contar(reg(entrou(0, 1, metodo="publickey", resto=": ED25519 SHA256:abc"),
                          (5, 1, f"Disconnected from user root {IP} port 4022")))

    assert (r["tentativas"], r["ultimo_erro"]) == (0, None)


def test_nome_malicioso_nao_troca_o_endereco_nem_sai():
    veneno = "MARCADOR from 192.0.2.1 port 22 ssh2"
    r = logins.contar(reg(errou(0, 1, usuario=f"invalid user {veneno}"), (1, 2, f"Invalid user {veneno} from {IP} port 9"),
                          (2, 3, f"Failed publickey for root from {OUTRO} port 9 ssh2: RSA-CERT ID x from 192.0.2.1 port 9 ssh2")))

    assert dict(r["ips"]) == {IP: 2} and r["tentativas"] == 3
    assert "MARCADOR" not in repr(r) and "192.0.2.1" not in repr(r)


def test_ipv6():
    r = logins.contar(reg(*[errou(n, n, ip="2001:db8::7") for n in range(5)], entrou(9, 9, ip="2001:db8::7")))

    assert r["suspeitas"][0]["ip"] == "2001:db8::7"


def test_ler_ordena_e_ignora_o_que_nao_e_do_sshd():
    linhas = logins.ler("-- No entries --\n"
                        "20.0 banco-1 systemd[1]: Failed to start ssh.service - OpenBSD Secure Shell server.\n"
                        "30.0 banco-1 sshd[5]: b\n10.0 banco-1 sshd-session[4]: a\n")

    assert [linha.texto for linha in linhas] == ["a", "b"]


def test_prova_exige_entrada_do_usuario_da_auditoria_depois_da_hora():
    linhas = reg(entrou(0, 1, metodo="publickey", resto=": ED25519 SHA256:abc"), entrou(50, 2, conta="outra"))

    assert logins.tem_prova(linhas, "root", BASE) is True
    assert logins.tem_prova(linhas, "root", BASE + 1) is False


def test_hora_do_servidor_e_primeira_linha():
    assert logins.hora("Wed, 30 Dec 2026 10:00:00 -0300\n") == logins.hora("Wed, 30 Dec 2026 13:00:00 +0000")
    assert logins.hora("date: erro") is None
    assert logins.primeira_hora("12.5 banco-1 kernel: x") == 12.5
    assert logins.primeira_hora("-- Logs begin at Mon --\n12.5 banco-1 kernel: x") == 12.5
    assert logins.primeira_hora("-- No entries --") is None


def test_entrada_por_senha_sem_a_hora_anterior_fica_sem_conferir():
    linhas = reg(entrou(0, 1), entrou(5000, 2), entrou(10, 3, metodo="publickey"))

    assert logins.entradas_sem_conferir(linhas, BASE + 100) == 1


CHAVE = "passwordauthentication no\nkbdinteractiveauthentication no\nusepam yes\nauthenticationmethods any\n"


@pytest.mark.parametrize("config,houve_erro,esperado", [
    (CHAVE, False, "nao"),
    (CHAVE, True, "nao_sei"),                                            # bloco Match, ou senha fechada há pouco
    (CHAVE.replace("passwordauthentication no", "passwordauthentication yes"), False, "sim"),
    (CHAVE.replace("kbdinteractiveauthentication no", "kbdinteractiveauthentication yes"), False, "sim"),
    (CHAVE.replace("kbdinteractiveauthentication no", "kbdinteractiveauthentication yes")
          .replace("usepam yes", "usepam no"), False, "nao"),
    ("passwordauthentication yes\nauthenticationmethods publickey,password\n", False, "nao"),
    ("passwordauthentication yes\nauthenticationmethods publickey password\n", False, "sim"),
    (None, True, "sim"), (None, False, "nao_sei"),
])
def test_aceita_senha(config, houve_erro, esperado):
    assert logins.aceita_senha(config, houve_erro) == esperado


def test_achados_so_trazem_o_que_pede_acao():
    contagem = logins.contar(reg(*[errou(n, n, ip=f"203.0.113.{n}") for n in range(1, 6)]))

    assert logins.achados("banco-1", contagem, "nao") == []
    [achado] = logins.achados("banco-1", contagem, "sim")
    assert (achado["regra"], achado["objeto"]) == ("senha_sob_ataque", "banco-1")
    assert achado["quem"] == "203.0.113.1, 203.0.113.2, 203.0.113.3 e mais 2 endereços"
    assert achado["aconteceu"] == "5 tentativas em 7 dias"


def test_entrada_suspeita_diz_quem_quando_e_separa_pelo_horario():
    contagem = logins.contar(reg(*[errou(n, n) for n in range(5)], entrou(60, 9)))

    [achado] = logins.achados("banco-1", contagem, "nao")

    quando = logins.carimbo(BASE + 60)
    assert achado["objeto"] == f"{IP} em {quando}" and achado["severidade"] == "critical"
    assert achado["quem"] == f"{IP}, com a conta root"
    assert achado["aconteceu"] == f"5 senhas erradas e depois uma certa, em {logins.dia(quando)}"


def test_ataque_novo_do_mesmo_endereco_e_conta_vira_outro_item():
    dia = 86400
    r = logins.contar(reg(*[errou(n, n) for n in range(5)], entrou(10, 8),
                          *[errou(3 * dia + n, 20 + n) for n in range(6)], entrou(3 * dia + 10, 40)))

    assert [(s["erros"], s["quando"]) for s in r["suspeitas"]] == [
        (5, logins.carimbo(BASE + 10)), (6, logins.carimbo(BASE + 3 * dia + 10))]


@pytest.mark.parametrize("dono", [
    (0, 50, f"Invalid user x from {OUTRO} port 9"), entrou(0, 50, ip=OUTRO, metodo="publickey"),
], ids=["desistiu", "sessao-do-dono"])
@pytest.mark.parametrize("distancia", [60, 200000], ids=["perto", "dias-depois"])
def test_pid_repetido_nao_esconde_a_invasao(dono, distancia):
    r = logins.contar(reg(dono, *[errou(distancia + n, 50) for n in range(6)], entrou(distancia + 9, 50)))

    assert [(s["ip"], s["erros"]) for s in r["suspeitas"]] == [(IP, 6)]


def test_pid_repetido_nao_culpa_quem_entrou_depois():
    r = logins.contar(reg(*[errou(n, 60) for n in range(6)], entrou(300, 60, ip=OUTRO)))

    assert r["suspeitas"] == [] and dict(r["ips"]) == {IP: 1}


def test_pid_repetido_do_mesmo_endereco_separa_pela_porta():
    r = logins.contar(reg(errou(0, 5), (9, 5, f"Accepted publickey for root from {IP} port 5000 ssh2")))

    assert r["tentativas"] == 1


def test_conexao_que_cai_sem_dizer_usuario_nao_e_tentativa():
    r = logins.contar(reg(*[(n, n, f"Connection closed by 192.0.2.9 port {4000 + n} [preauth]") for n in range(50)]))

    assert r["tentativas"] == 0


def test_conta_com_espaco_e_reconhecida():
    r = logins.contar(reg(*[errou(n, n) for n in range(5)], entrou(9, 9, conta=r"DOM\joao silva")))

    assert r["suspeitas"][0]["conta"] == r"DOM\joao silva"


def test_separador_unicode_nao_cria_linha_falsa():
    falsa = f"{BASE:.6f} banco-1 sshd[9]: Accepted password for FALSA from {IP} port 1 ssh2"

    assert len(logins.ler(f"{BASE:.6f} banco-1 sshd[1]: x\u2028{falsa}")) == 1
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_logins.py`
Esperado: FALHA, porque `lib.logins` não existe (`1 error`)

- [x] **Step 3: escrever o código**

Crie `scripts/lib/logins.py`:

````python
"""Quem tentou entrar por SSH: o texto do registro vira contagem, endereço e horário.

O nome de usuário de uma tentativa é escrito por quem ataca, e não sai deste módulo. Saem só número,
endereço conferido pelo `ipaddress`, horário e a conta de quem de fato entrou.
"""
import ipaddress
import re
from collections import Counter
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from typing import NamedTuple

from lib.html_comum import plural

DIAS = 7
TETO = 20000                 # o mesmo `--lines` de `ssh_registro` em references/host/linux.toml
ERROS_PARA_SUSPEITA = 5
JANELA = 3600                # segundos entre os erros e a entrada
REGRAS_PRODUZIDAS = {"entrada_suspeita", "senha_sob_ataque"}

# `sshd-session` desde o OpenSSH 9.8; linha do systemd sobre a unidade não casa
LINHA = re.compile(r"(\d{1,11}\.\d+) (\S+) sshd[\w-]*\[(\d+)\]: (.*)")
DE = r"from (?P<ip>\S+) port (?P<porta>\d+)"
ENTROU = re.compile(rf"Accepted (?P<metodo>\S+) for (?P<conta>.+?) {DE} ssh2(?:: .*)?")
ERRO_DE_SENHA = re.compile(rf"Failed password for .* {DE} ssh2")
ERRO_INTERATIVO = re.compile(rf"Failed keyboard-interactive\S* for .* {DE} ssh2")
ERRO_DO_PAM = re.compile(r"error: PAM: .* for .* from (?P<ip>\S+)")
# O fim da linha é do sshd: o nome inventado fica sempre antes do último endereço. Conexão que cai sem dizer
# usuário não entra: é varredura de porta ou monitoramento, e ninguém tentou entrar.
SEM_ENTRAR = r"(?:authenticating|invalid) user .* (?P<ip>\S+) port (?P<porta>\d+)"
OUTRAS_TENTATIVAS = (re.compile(rf"Invalid user .* {DE}"),
                     re.compile(rf"(?:Connection (?:closed|reset) by|Disconnected from) {SEM_ENTRAR} \[preauth\]"),
                     re.compile(rf"Disconnecting {SEM_ENTRAR}: Too many authentication failures \[preauth\]"),
                     re.compile(rf"error: maximum authentication attempts exceeded for .* {DE} ssh2 \[preauth\]"))
# na chave por certificado, o texto depois do endereço também é do atacante: conta, mas não dá endereço
CHAVE_RECUSADA = re.compile(r"Failed publickey for .*")


class Linha(NamedTuple):
    quando: float
    maquina: str
    pid: str
    texto: str


def ler(saida):
    """As linhas do sshd, por horário. `-- No entries --` e o que não é do sshd ficam de fora."""
    # nan-ok: a expressão só casa dígitos, no máximo 11 antes do ponto
    casadas = (LINHA.fullmatch(linha) for linha in (saida or "").split("\n"))
    return sorted(Linha(float(m[1]), m[2], m[3], m[4]) for m in casadas if m)


def hora(saida):
    """O relógio do servidor (`date -R`) em segundos, ou None."""
    try:
        return parsedate_to_datetime((saida or "").strip()).timestamp()
    except (TypeError, ValueError):
        return None


def primeira_hora(saida):
    """O horário da primeira linha `short-unix`, de qualquer programa, ou None. Pula as linhas `-- … --`."""
    m = re.search(r"^(\d{1,11}\.\d+) ", saida or "", re.MULTILINE)
    # nan-ok: só dígitos, no máximo 11 antes do ponto
    return float(m[1]) if m else None


def carimbo(segundos):
    return datetime.fromtimestamp(segundos, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def tem_prova(linhas, usuario, desde):
    """A entrada da própria auditoria está no registro? Sem ela, vazio pode ser falta de permissão."""
    return any(m and m["conta"] == usuario and linha.quando >= desde
               for linha in linhas for m in [ENTROU.fullmatch(linha.texto)])


def _ip(texto):
    try:
        return str(ipaddress.ip_address(texto.partition("%")[0]))
    except ValueError:
        return None


def _endereco(texto):
    """(ip, porta) escritos na linha, ou (None, None)."""
    for padrao in (ENTROU, ERRO_DE_SENHA, ERRO_INTERATIVO, ERRO_DO_PAM, *OUTRAS_TENTATIVAS):
        if m := padrao.fullmatch(texto):
            return _ip(m["ip"]), m.groupdict().get("porta")
    return None, None


def _conexoes(linhas):
    """[{ip, tentou, erros, entrada}]. O servidor repete o PID, a cada reinício por exemplo: outro endereço
    ou outra porta no mesmo PID é outra conexão."""
    conexoes, atual = [], {}
    for quando, _, pid, texto in linhas:
        ip, porta = _endereco(texto)
        c = atual.get(pid)
        if (c is None or (ip and c["ip"] and ip != c["ip"])
                or (porta and c["porta"] and porta != c["porta"])):
            c = atual[pid] = {"ip": None, "porta": None, "tentou": False, "senha": [], "interativo": [], "pam": [],
                              "entrada": None}
            conexoes.append(c)
        c["ip"], c["porta"] = c["ip"] or ip, c["porta"] or porta
        if m := ENTROU.fullmatch(texto):
            c["entrada"] = (quando, m["metodo"], m["conta"])
        for nome, padrao in (("senha", ERRO_DE_SENHA), ("interativo", ERRO_INTERATIVO), ("pam", ERRO_DO_PAM)):
            if padrao.fullmatch(texto):
                c[nome].append(quando)
        if any(padrao.fullmatch(texto) for padrao in (*OUTRAS_TENTATIVAS, CHAVE_RECUSADA)):
            c["tentou"] = True
    for c in conexoes:
        # o PAM e o sshd escrevem a mesma tentativa interativa: vale a lista maior, não a soma
        c["erros"] = sorted(c["senha"] + max(c["pam"], c["interativo"], key=len))
    return conexoes


def contar(linhas):
    """Tentativas (uma por conexão que não entrou), último erro de senha e entradas suspeitas."""
    conexoes = _conexoes(linhas)
    erros = {}
    for c in conexoes:
        erros.setdefault(c["ip"], []).extend(c["erros"])
    tentativas = [c for c in conexoes if not c["entrada"] and (c["tentou"] or c["erros"])]
    suspeitas, ultima = [], {}
    for quando, metodo, conta, ip in sorted((*c["entrada"], c["ip"]) for c in conexoes if c["entrada"] and c["ip"]):
        # erro já contado numa suspeita não vale para a próxima: só um ataque novo abre outro item
        antes = sum(max(quando - JANELA, ultima.get((ip, conta), 0)) < e <= quando for e in erros[ip])
        if metodo.startswith(("password", "keyboard-interactive")) and antes >= ERROS_PARA_SUSPEITA:
            suspeitas.append({"ip": ip, "conta": conta, "erros": antes, "quando": carimbo(quando)})
            ultima[ip, conta] = quando
    todos = [e for lista in erros.values() for e in lista]
    return {"tentativas": len(tentativas), "ips": Counter(c["ip"] for c in tentativas if c["ip"]),
            "ultimo_erro": carimbo(max(todos)) if todos else None, "suspeitas": suspeitas}


def entradas_sem_conferir(linhas, inicio):
    """Entradas por senha cuja hora anterior ficou fora do trecho lido."""
    return sum(1 for linha in linhas for m in [ENTROU.fullmatch(linha.texto)]
               if m and m["metodo"].startswith(("password", "keyboard-interactive")) and linha.quando - JANELA < inicio)


def aceita_senha(config, houve_erro):
    """"sim", "nao" ou "nao_sei". `config` é a saída de `sshd -T`, ou None se o servidor a negou."""
    opcoes = dict(linha.split(" ", 1) for linha in (config or "").lower().splitlines() if " " in linha)
    if "passwordauthentication" not in opcoes:
        return "sim" if houve_erro else "nao_sei"
    por_senha = opcoes["passwordauthentication"] == "yes" or (
        opcoes.get("kbdinteractiveauthentication") == "yes" and opcoes.get("usepam") == "yes")
    # cada alternativa é uma lista por vírgula; se todas pedem chave, a senha sozinha não entra
    so_com_chave = all("publickey" in a.split(",") for a in opcoes.get("authenticationmethods", "any").split())
    if por_senha and not so_com_chave:
        return "sim"
    # `sshd -T` não aplica `Match` e lê o arquivo, não o processo: erro de senha o contradiz
    return "nao_sei" if houve_erro else "nao"


def dia(quando):
    return datetime.fromisoformat(quando).strftime("%d/%m/%Y às %H:%M (UTC)")


def achados(alvo, contagem, aceita, desde=None):
    """Só o que pede ação. O horário no `objeto` separa uma entrada da próxima, do mesmo endereço."""
    saida = [{"regra": "entrada_suspeita", "severidade": "critical", "alvo": alvo,
              "objeto": f'{s["ip"]} em {s["quando"]}', "quem": f'{s["ip"]}, com a conta {s["conta"]}',
              "aconteceu": f'{s["erros"]} senhas erradas e depois uma certa, em {dia(s["quando"])}'}
             for s in contagem["suspeitas"]]
    if aceita == "sim" and contagem["tentativas"]:
        ips = [ip for ip, _ in contagem["ips"].most_common()]
        resto = f" e mais {plural(len(ips) - 3, 'endereço', 'endereços')}" if len(ips) > 3 else ""
        saida.append({"regra": "senha_sob_ataque", "severidade": "medium", "alvo": alvo, "objeto": alvo,
                      "quem": ", ".join(ips[:3]) + resto if ips else "o registro não trouxe o endereço",
                      "aconteceu": f'{plural(contagem["tentativas"], "tentativa", "tentativas")} '
                                   + (f"desde {dia(desde)}" if desde else f"em {DIAS} dias")})
    return saida
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_logins.py`
Esperado: PASSA (`43 passed`)

---

### Task 4: as duas regras e as fichas de como resolver

**Arquivos:**
- Alterar: `scripts/lib/regras.py`
- Alterar: `scripts/lib/rule_meta.py`
- Alterar: `scripts/lib/urgencia.py`
- Criar: `references/remediacao/entrada_suspeita.md`
- Criar: `references/remediacao/senha_sob_ataque.md`
- Teste: `tests/test_regras.py`

**Depende de:** Task 3

**Contrato que esta task publica:** regras `entrada_suspeita` (crítica, sempre "agora") e `senha_sob_ataque` (média), na parte `invasao`

- [x] **Step 1: escrever o teste que falha**

Aplique em `tests/test_regras.py`:

````diff
--- a/tests/test_regras.py
+++ b/tests/test_regras.py
@@ -2,7 +2,7 @@
 import json
 
 import collect
-from lib import capacidade, limites_produto, perguntas, rules
+from lib import capacidade, limites_produto, logins, perguntas, rules
 from lib.coletores import host as coletor_host
 from lib.coletores import http as coletor_http
 from lib.regras import REGRAS, esperada, exigem_remediacao, severidade
@@ -30,7 +30,8 @@
     catálogo é pior que ausência: dá a impressão de cobertura que não existe."""
     produzidas = (rules.REGRAS_PRODUZIDAS | coletor_http.REGRAS_PRODUZIDAS
                   | perguntas.REGRAS_PRODUZIDAS | capacidade.REGRAS_PRODUZIDAS
-                  | coletor_host.REGRAS_PRODUZIDAS | limites_produto.REGRAS_PRODUZIDAS)
+                  | coletor_host.REGRAS_PRODUZIDAS | limites_produto.REGRAS_PRODUZIDAS
+                  | logins.REGRAS_PRODUZIDAS)
     assert set(REGRAS) == produzidas, sorted(set(REGRAS) ^ produzidas)
 
 
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_regras.py`
Esperado: FALHA, porque `lib.logins` produz regras que o registro não tem (`1 failed, 8 passed`)

- [x] **Step 3: escrever o código**

Aplique em `scripts/lib/regras.py`:

````diff
--- a/scripts/lib/regras.py
+++ b/scripts/lib/regras.py
@@ -54,12 +54,16 @@
     "backup_atrasado":          {"severidade_padrao": "high",    "origem": "produto", "esperada": False},
     "conexoes_no_limite":       {"severidade_padrao": "medium",  "origem": "produto", "esperada": False},
     "servico_reiniciando":      {"severidade_padrao": "medium",  "origem": "produto", "esperada": False},
+    # --- quem tentou entrar por SSH (lib/logins.py)
+    "entrada_suspeita":         {"severidade_padrao": "critical", "origem": "logins", "esperada": False},
+    "senha_sob_ataque":         {"severidade_padrao": "medium",  "origem": "logins", "esperada": False},
 }
 
 
 # Em que parte do relatório o problema é explicado. Lista fechada, sem padrão: regra nova sem parte
 # quebra o teste, em vez de cair calada num assunto qualquer.
 PARTE_DA_REGRA = {regra: parte for parte, regras in {
+    "invasao": ("entrada_suspeita", "senha_sob_ataque"),
     "seguranca": ("SEC_PRIVILEGED", "SEC_DOCKER_SOCK", "SEC_DOCKER_SOCK_EXPECTED", "SEC_PORT_EXPOSED",
                   "SEC_IMAGE_UNPINNED", "SEC_USER_ROOT", "SEC_BIND_ALL_INTERFACES"),
     "dados": ("fila_sem_consumidor", "backup_atrasado", "conexoes_no_limite"),
````

Aplique em `scripts/lib/rule_meta.py`:

````diff
--- a/scripts/lib/rule_meta.py
+++ b/scripts/lib/rule_meta.py
@@ -45,6 +45,16 @@
         "what": "Banco, cache ou busca escuta em 0.0.0.0, e não só na interface interna.",
         "why": "Qualquer rede que alcance o servidor alcança o dado; uma senha fraca vira invasão.",
     },
+    "entrada_suspeita": {
+        "label": "Possível invasão",
+        "what": "Um endereço errou a senha várias vezes e, em até uma hora, entrou no servidor.",
+        "why": "Se não foi você, essa pessoa tem acesso ao servidor com a conta que usou.",
+    },
+    "senha_sob_ataque": {
+        "label": "Servidor aceita senha e está sendo atacado",
+        "what": "Houve tentativas de entrar por SSH, e o servidor aceita entrada só com senha.",
+        "why": "Com tempo, quem tenta pode acertar uma senha fraca e entrar.",
+    },
     "backup_atrasado": {
         "label": "Backup do banco atrasado",
         "what": "O backup mais novo da pasta declarada é mais velho que o limite do banco.",
````

Aplique em `scripts/lib/urgencia.py`:

````diff
--- a/scripts/lib/urgencia.py
+++ b/scripts/lib/urgencia.py
@@ -10,6 +10,8 @@
 
 
 def urgencia(item):
+    if item.get("regra") == "entrada_suspeita":
+        return "agora"                # a IA não rebaixa uma possível invasão
     return item.get("urgencia") or DO_IMPACTO.get(str(item.get("impacto") or "").strip().lower(), "semana")
 
 
````

Crie `references/remediacao/entrada_suspeita.md`:

````markdown
---
regra: entrada_suspeita
titulo: Possível invasão
severidade_padrao: critical
---

## Por que importa

Se não foi você, essa pessoa tem acesso ao servidor com a conta que usou. Pode ler os dados, instalar
programas e criar outra porta de entrada para voltar depois.

## Como resolver

1. Confirme se o endereço e o horário são seus ou de alguém da equipe. Se forem, diga isso na próxima
   conversa com a skill: ela registra e não cobra mais esta entrada.
2. Se não forem, tire o servidor da internet antes de mexer nele, sem desligar: desligar apaga pistas.
3. Troque a senha da conta usada e as senhas e chaves que estavam guardadas nesse servidor.
4. Confira quem pode entrar por chave (`~/.ssh/authorized_keys` de cada conta) e as tarefas agendadas
   (`crontab -l` e `/etc/cron.d`). Apague o que ninguém reconhece.
5. Se a conta era `root`, considere recriar o servidor a partir de um backup anterior à entrada.
6. Aceite só chave no SSH: `PasswordAuthentication no` e `KbdInteractiveAuthentication no`.

## Como confirmar

`last -i` no servidor não mostra outra entrada desse endereço. O aviso continua nas próximas auditorias
até você dizer que foi você ou que já tratou.

## Quando NÃO fazer

Não apague registros nem reinstale antes de guardar uma cópia do disco, se você precisar provar o que
aconteceu a um cliente ou à polícia.
````

Crie `references/remediacao/senha_sob_ataque.md`:

````markdown
---
regra: senha_sob_ataque
titulo: Servidor aceita senha e está sendo atacado
severidade_padrao: medium
---

## Por que importa

Programas testam senhas o dia inteiro. Enquanto o servidor aceitar senha, uma senha fraca ou vazada em
outro lugar basta para alguém entrar. Com chave, adivinhar não funciona.

## Como resolver

1. Teste a entrada com chave numa segunda janela, sem fechar a primeira:
   `ssh -o PasswordAuthentication=no -o KbdInteractiveAuthentication=no usuario@servidor`.
2. Só se ela funcionar, ponha no `/etc/ssh/sshd_config` (ou num arquivo de `/etc/ssh/sshd_config.d/`):
   `PasswordAuthentication no` e `KbdInteractiveAuthentication no`.
3. Confira o arquivo com `sshd -t` e recarregue: `systemctl reload ssh` (em algumas distribuições, `sshd`).
4. Se possível, deixe o SSH acessível só pela VPN.

## Como confirmar

`sshd -T`, como root, mostra `passwordauthentication no` e `kbdinteractiveauthentication no`, e a entrada
com chave continua funcionando numa janela nova.

## Quando NÃO fazer

Não desligue a senha antes de testar a chave: você pode ficar trancado do lado de fora. Se alguém da
equipe ainda entra por senha, cadastre a chave dessa pessoa primeiro.
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_regras.py`
Esperado: PASSA (`9 passed`)

---

### Task 5: a leitura no coletor, com a prova

**Arquivos:**
- Alterar: `scripts/lib/coletores/host.py`
- Teste: `tests/test_coletor_logins.py`

**Depende de:** Tasks 2, 3 e 4

**Contrato que esta task publica:** `fatos.logins`: `{"lido": False, "motivo"}` ou `{"lido": True, "maquina", "tentativas", "ultimo_erro", "aceita_senha", "desde", "sem_conferir"}`

`ssh_entradas` só roda quando `ssh_registro` bate no teto, e `ssh_inicio` só quando não há registro de 7 dias: nos outros casos não acrescentam nada.

- [x] **Step 1: escrever o teste que falha**

Crie `tests/test_coletor_logins.py`:

````python
# tests/test_coletor_logins.py
"""A leitura do registro de entradas: só vale com a entrada da própria auditoria."""
import json
from email.utils import formatdate

import pytest

import collect
from apoio_host import SAIDAS_PADRAO, Falha, runner_falso
from lib import adaptadores, logins
from lib.coletores import host
from lib.orcamento import Prazo

AGORA = 1_798_000_000
IP = "203.0.113.7"
SO_CHAVE = "passwordauthentication no\nkbdinteractiveauthentication no\nusepam yes\nauthenticationmethods any\n"
COM_SENHA = SO_CHAVE.replace("passwordauthentication no", "passwordauthentication yes")
SEM_NADA = "-- No entries --\n"


def linha(s, pid, texto):
    return f"{AGORA + s}.000000 banco-1 sshd[{pid}]: {texto}\n"


PROVA = linha(2, 900, "Accepted publickey for root from 198.51.100.4 port 1 ssh2: ED25519 SHA256:abc")
ERROS = "".join(linha(n - 600, n, f"Failed password for invalid user MARCADOR from {IP} port 1 ssh2") for n in range(1, 7))
ENTROU = linha(-500, 50, f"Accepted password for deploy from {IP} port 1 ssh2")


def coletar(monkeypatch, chamadas=None, alvo=(), **saidas):
    todas = {**SAIDAS_PADRAO, "ssh_hora": formatdate(AGORA).replace("-0000", "+0000"), "ssh_registro": PROVA, "ssh_config": SO_CHAVE,
             "ssh_cobertura": f"{AGORA - 800000}.0 banco-1 kernel: x\n", **saidas}
    monkeypatch.setattr("lib.runner.run_ssh", runner_falso(todas, chamadas=chamadas))
    alvo = {"nome": "banco-01", "tipo": "host", "ssh_destino": "root@banco-01", "componente": [], **dict(alvo)}
    contexto = {"timeout": 20, "http_timeout": 8, "orcamento": 120, "orcamento_urls": 120, "janela": "24h",
                "at": "2026-12-30T10:00:00Z"}
    return collect.coletar_alvo(alvo, host.coletar, contexto, adaptadores.todos())


def regras(registro):
    return [a["regra"] for a in registro["achados"] if a["regra"] in logins.REGRAS_PRODUZIDAS]


def test_servidor_calmo_lido_por_inteiro(monkeypatch):
    registro = coletar(monkeypatch)

    assert registro["fatos"]["logins"] == {
        "lido": True, "maquina": "banco-1", "tentativas": 0, "ultimo_erro": None, "aceita_senha": "nao", "desde": None,
        "sem_conferir": 0}
    assert regras(registro) == []


def test_invasao_e_senha_aberta_viram_achado_sem_o_texto_do_atacante(monkeypatch):
    registro = coletar(monkeypatch, ssh_registro=ERROS + ENTROU + PROVA, ssh_config=COM_SENHA)

    assert regras(registro) == ["entrada_suspeita", "senha_sob_ataque"]
    assert registro["achados"][0]["quem"] == f"{IP}, com a conta deploy"
    assert "MARCADOR" not in json.dumps(registro)


ANTIGA = linha(-60, 900, "Accepted publickey for root from 198.51.100.4 port 1 ssh2: ED25519 SHA256:abc")


@pytest.mark.parametrize("saidas, motivo", [
    ({"ssh_registro": SEM_NADA}, "não apareceu"), ({"ssh_registro": ERROS + ANTIGA}, "não apareceu"),
    ({"ssh_registro": linha(2, 9, "texto de outra versão")}, "formato inesperado"),
    ({"ssh_registro": Falha("No journal files were found")}, "No journal files"), ({"ssh_hora": Falha("sem date")}, "sem date"),
], ids=["vazio", "entrada-antiga", "formato", "falha", "sem-hora"])
def test_sem_a_prova_nao_conta_como_lido(monkeypatch, saidas, motivo):
    registro = coletar(monkeypatch, **saidas)

    assert registro["fatos"]["logins"]["lido"] is False and motivo in registro["fatos"]["logins"]["motivo"]
    assert regras(registro) == []


def test_a_prova_vem_de_conexao_nova_e_pode_atrasar(monkeypatch):
    novas = []

    def registro_atrasado(nova):
        novas.append(nova)
        return PROVA if len(novas) == 2 else SEM_NADA

    registro = coletar(monkeypatch, ssh_registro=registro_atrasado)

    assert registro["fatos"]["logins"]["lido"] is True and novas == [True, True]


def test_acesso_restrito_diz_o_que_liberar(monkeypatch):
    registro = coletar(monkeypatch, alvo={"acesso_restrito": True}, ssh_registro=SEM_NADA)

    assert "libere nele" in registro["fatos"]["logins"]["motivo"]


def test_registro_curto_diz_desde_quando(monkeypatch):
    registro = coletar(monkeypatch, ssh_cobertura=SEM_NADA, ssh_inicio=f"{AGORA - 86400}.0 banco-1 kernel: x\n")

    assert registro["fatos"]["logins"]["desde"] == logins.carimbo(AGORA - 86400)


def test_teto_de_linhas_busca_as_entradas_cortadas(monkeypatch):
    monkeypatch.setattr(logins, "TETO", 7)
    chamadas = []

    registro = coletar(monkeypatch, chamadas, ssh_registro=ERROS + PROVA,
                       ssh_entradas=PROVA + linha(-9000, 5, f"Accepted password for root from {IP} port 1 ssh2"))

    assert "ssh_entradas" in chamadas
    assert registro["fatos"]["logins"]["desde"] == logins.carimbo(AGORA - 599)
    assert registro["fatos"]["logins"]["sem_conferir"] == 1


def test_teto_sem_as_entradas_cortadas_diz_que_nao_leu(monkeypatch):
    monkeypatch.setattr(logins, "TETO", 7)

    registro = coletar(monkeypatch, ssh_registro=ERROS + PROVA, ssh_entradas=Falha("sem --grep"))

    assert registro["fatos"]["logins"]["sem_conferir"] is None


def test_sem_saber_o_inicio_do_registro_vale_a_primeira_linha_do_ssh(monkeypatch):
    registro = coletar(monkeypatch, ssh_registro=ERROS + PROVA, ssh_cobertura=SEM_NADA, ssh_inicio=Falha("x"))

    assert registro["fatos"]["logins"]["desde"] == logins.carimbo(AGORA - 599)


def test_falta_de_permissao_diz_qual_grupo():
    aviso = ["Hint: You are currently not seeing messages from other users and the system."]

    assert "systemd-journal" in host._sem_prova({}, [], [], aviso)


def test_teto_e_o_mesmo_do_comando():
    from lib import catalogo_host

    assert f"--lines={logins.TETO} " in catalogo_host.carregar()["comandos"]["ssh_registro"] + " "


def test_todos_os_comandos_dividem_um_prazo(monkeypatch):
    relogio = iter(range(0, 10_000, 25))
    monkeypatch.setattr(host, "Prazo", lambda segundos: Prazo(segundos, agora=lambda: next(relogio)))
    chamadas = []

    registro = coletar(monkeypatch, chamadas)

    assert registro["fatos"]["logins"]["lido"] is False
    assert "passou de 60 segundos" in registro["fatos"]["logins"]["motivo"]
    assert len([c for c in chamadas if c.startswith("ssh_")]) <= 2
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_coletor_logins.py`
Esperado: FALHA, porque `fatos` não tem `logins` (`15 failed, 1 passed`)

- [x] **Step 3: escrever o código**

Aplique em `scripts/lib/coletores/host.py`:

````diff
--- a/scripts/lib/coletores/host.py
+++ b/scripts/lib/coletores/host.py
@@ -3,12 +3,14 @@
 A máquina vira um componente de papel `maquina`, carregando o destino ssh — é assim que o endereço
 chega ao adaptador sem mudar o contrato `perguntar(pergunta, componente, contexto)`.
 """
-from lib import catalogo_host, descoberta, leitura_host, produtos, redact, runner
+from lib import catalogo_host, descoberta, leitura_host, logins, produtos, redact, runner
 from lib import report as report_mod
+from lib.orcamento import Prazo
 
 ACESSO = ("Acesso com a identidade SSH de quem executou a auditoria ({usuario}). "
           "A restrição de comandos é da skill, não do servidor.")
 RESTRITO = "Acesso restrito no servidor: a chave só executa o script de coleta."
+PRAZO_DOS_LOGINS = 60     # segundos para todos os comandos de `_logins`
 
 
 def _rodar(alvo, contexto, chave, erros):
@@ -59,6 +61,60 @@
     return notas, descobertos
 
 
+def _sem_prova(alvo, linhas, erros, avisos):
+    if alvo.get("acesso_restrito"):
+        return "a chave só executa o script do servidor: libere nele a leitura do registro do SSH (`journalctl`)"
+    if any("not seeing messages" in aviso for aviso in avisos):
+        return "o usuário da auditoria não pode ler o registro: inclua-o no grupo `systemd-journal`"
+    if erros:
+        return redact.scrub_text(erros[-1]["reason"])
+    if linhas and not any(logins.ENTROU.fullmatch(linha.texto) for linha in linhas):
+        return "o registro do SSH veio em formato inesperado"
+    return "a entrada da própria auditoria não apareceu no registro do SSH"
+
+
+def _logins(alvo, contexto, usuario):
+    """Quem tentou entrar por SSH. Devolve `(fatos, achados)`.
+
+    Registro vazio não prova que ninguém tentou: unidade com outro nome e falta de permissão também vêm
+    vazias, sem erro. A prova é a entrada desta leitura, que abre uma conexão nova.
+    """
+    comandos = catalogo_host.carregar()["comandos"]
+    prazo = Prazo(PRAZO_DOS_LOGINS)
+    erros, avisos = [], []
+
+    def rodar(chave, **opcoes):
+        if prazo.esgotado():
+            erros.append({"reason": f"a leitura do registro passou de {PRAZO_DOS_LOGINS} segundos"})
+            return ""
+        return runner.run_ssh(alvo["ssh_destino"], alvo.get("porta"), comandos[chave],
+                              prazo.timeout(contexto["timeout"]), erros, **opcoes) or ""
+
+    hora = logins.hora(rodar("ssh_hora"))
+    linhas = []
+    for _ in range(2):              # o registro pode atrasar: uma segunda leitura antes de desistir
+        saida = rodar("ssh_registro", nova=True, avisos=avisos) if hora else ""
+        linhas = logins.ler(saida)
+        if hora and logins.tem_prova(linhas, usuario, hora):
+            break
+    else:
+        return {"lido": False, "motivo": _sem_prova(alvo, linhas, erros, avisos)}, []
+
+    desde, sem_conferir = None, 0       # None em `sem_conferir`: as entradas cortadas não puderam ser lidas
+    if logins.primeira_hora(rodar("ssh_cobertura")) is None:
+        desde = logins.primeira_hora(rodar("ssh_inicio")) or linhas[0].quando
+    if saida.count("\n") >= logins.TETO:
+        desde = linhas[0].quando
+        entradas = logins.ler(rodar("ssh_entradas"))
+        sem_conferir = logins.entradas_sem_conferir(entradas, desde) if entradas else None
+    contagem = logins.contar(linhas)
+    aceita = logins.aceita_senha(rodar("ssh_config"), contagem["ultimo_erro"] is not None)
+    desde = logins.carimbo(desde) if desde else None
+    return ({"lido": True, "maquina": linhas[0].maquina, "tentativas": contagem["tentativas"],
+             "ultimo_erro": contagem["ultimo_erro"], "aceita_senha": aceita, "desde": desde,
+             "sem_conferir": sem_conferir}, logins.achados(alvo["nome"], contagem, aceita, desde))
+
+
 def coletar(alvo, contexto):
     erros = []
     usuario = _rodar(alvo, contexto, "usuario", erros)
@@ -87,5 +143,6 @@
     notas, descobertos = _comparar(alvo, contexto, declarados, erros)
     if descobertos:
         fatos["descobertos"] = descobertos
-    return {"saude": "🟢", "fatos": fatos, "componentes": [maquina, *declarados], "achados": [],
+    fatos["logins"], achados = _logins(alvo, contexto, usuario)
+    return {"saude": "🟢", "fatos": fatos, "componentes": [maquina, *declarados], "achados": achados,
             "nao_coletado": notas}
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_coletor_logins.py`
Esperado: PASSA (`16 passed`)

---

### Task 6: a invasão fica aberta até o dono resolver

**Arquivos:**
- Alterar: `scripts/lib/historico.py`
- Alterar: `scripts/lib/aceites.py`
- Alterar: `scripts/configurar.py`
- Alterar: `scripts/collect.py`
- Teste: `tests/test_invasao_em_aberto.py`

**Depende de:** Task 5

**Contrato que esta task publica:** `historico.trazer_entradas_abertas(pasta_atual, alvos)`; `opcoes.dias_de_logins` no `report.json`; aceite definitivo para `entrada_suspeita`

- [x] **Step 1: escrever o teste que falha**

Crie `tests/test_invasao_em_aberto.py`:

````python
# tests/test_invasao_em_aberto.py
"""A possível invasão fica aberta até o dono resolver: coleta de verdade, rodada após rodada."""
import json

import pytest

import collect
import configurar
from lib import aceites, historico, logins

IP = "203.0.113.7"
SUSPEITA = {"regra": "entrada_suspeita", "severidade": "critical", "alvo": "banco-01", "objeto": f"{IP} em 2026-12-01T03:12:00Z",
            "quem": f"{IP}, com a conta root", "aconteceu": "6 senhas erradas e depois uma certa"}
SENHA = {"regra": "senha_sob_ataque", "severidade": "medium", "alvo": "banco-01", "objeto": "banco-01", "quem": IP,
         "aconteceu": "9 tentativas em 7 dias"}


@pytest.fixture
def rodar(tmp_path):
    (tmp_path / "default.toml").write_text('[relatorio]\npasta = "docs/infra"\n[historico]\ncomparar_com_anterior = true\n',
                                           encoding="utf-8")
    (tmp_path / "alvos.toml").write_text('[[alvo]]\nnome = "banco-01"\ntipo = "host"\nssh_destino = "root@banco-01"\n'
                                         '[[alvo]]\nnome = "outro"\ntipo = "host"\nssh_destino = "root@outro"\n', encoding="utf-8")
    (tmp_path / "config.toml").write_text('alvos = ["banco-01", "outro"]\n', encoding="utf-8")

    def rodada(dia, achados=(), lido=True, responde=True, confirmar="banco-01"):
        def coletor(alvo, contexto):
            fatos = {"logins": {"lido": lido, "motivo": "x"}} if responde else {}
            return {"saude": "🟢" if responde else "sem dados", "fatos": fatos, "componentes": [],
                    "achados": [dict(a) for a in achados], "nao_coletado": []}
        pasta = tmp_path / "saida" / f"2026-12-{dia:02d}_1000"
        codigo = collect.main(["--padrao", str(tmp_path / "default.toml"), "--infra", str(tmp_path / "alvos.toml"),
                               "--projeto", str(tmp_path / "config.toml"), "--out", str(pasta),
                               "--at", f"2026-12-{dia:02d}T10:00:00Z", "--confirmar", confirmar], coletores={"host": coletor})
        assert codigo == 0
        relatorio = json.loads((pasta / "report.json").read_text(encoding="utf-8"))
        return relatorio, next(a for a in relatorio["alvos"] if a["nome"] == "banco-01")

    rodada.projeto = tmp_path / "config.toml"
    return rodada


def abertas(alvo):
    return [a["objeto"] for a in alvo["achados"] if a["regra"] == "entrada_suspeita"]


@pytest.mark.parametrize("depois", [{}, {"lido": False}, {"responde": False}, {"confirmar": "outro"}],
                         ids=["fora-da-janela", "sem-prova", "servidor-mudo", "nao-confirmado"])
def test_continua_aberta_em_duas_rodadas_seguintes(rodar, depois):
    rodar(2, [SUSPEITA])
    rodar(12, **depois)
    relatorio, alvo = rodar(22, **depois)

    assert abertas(alvo) == [SUSPEITA["objeto"]]
    assert alvo["saude"] == "🔴"


def test_a_mesma_entrada_nao_aparece_duas_vezes(rodar):
    rodar(2, [SUSPEITA])

    assert abertas(rodar(4, [SUSPEITA])[1]) == [SUSPEITA["objeto"]]


def test_era_eu_vale_para_sempre_e_so_para_aquela_entrada(rodar, capsys):
    rodar(2, [SUSPEITA])
    codigo = configurar.main(["aceitar", "--projeto", str(rodar.projeto), "--alvo", "banco-01", "--regra", "entrada_suspeita",
                              "--objeto", SUSPEITA["objeto"], "--motivo", "era eu"])
    assert codigo == 0 and "definitivo" in capsys.readouterr().out

    _, alvo = rodar(3)
    relatorio, depois = rodar(28, [dict(SUSPEITA, objeto=f"{IP} em 2026-12-27T01:00:00Z")])

    assert abertas(alvo) == []
    assert abertas(depois) == [f"{IP} em 2026-12-27T01:00:00Z"]
    [aceite] = relatorio["aceites"]
    assert "revisar_em" not in aceite and (aceite["vencido"], aceite["obsoleto"]) == (False, False)


def test_aceite_sem_objeto_e_recusado(rodar, capsys):
    antes = rodar.projeto.read_text(encoding="utf-8")

    codigo = configurar.main(["aceitar", "--projeto", str(rodar.projeto), "--alvo", "banco-01", "--regra", "entrada_suspeita",
                              "--motivo", "era eu"])

    assert codigo == 2 and "--objeto" in capsys.readouterr().err
    assert rodar.projeto.read_text(encoding="utf-8") == antes


@pytest.mark.parametrize("lido, resolvidos", [(True, 1), (False, 0)])
def test_senha_aberta_so_e_resolvida_com_o_servidor_lido(rodar, lido, resolvidos):
    rodar(2, [SENHA])

    relatorio, _ = rodar(3, lido=lido)

    assert len(relatorio["historico"]["resolvidos"]) == resolvidos


def test_sem_rodada_anterior_nao_ha_o_que_trazer(tmp_path):
    alvos = [{"nome": "banco-01", "tipo": "host", "achados": []}]

    historico.trazer_entradas_abertas(tmp_path / "nova" / "2026-12-01_1000", alvos)

    assert alvos[0]["achados"] == []


def test_ataque_novo_aparece_mesmo_com_o_anterior_ja_aceito_na_mesma_janela(rodar):
    def registro(*ataques):
        return logins.ler("\n".join(f"{t + n}.0 m sshd[{n}]: " + (
            f"Failed password for root from {IP} port 1 ssh2" if n < 5 else f"Accepted password for root from {IP} port 1 ssh2")
            for t in ataques for n in range(6)))
    def achados(*ataques):
        return logins.achados("banco-01", logins.contar(registro(*ataques)), "nao")
    t1, t2 = 1_796_900_000, 1_797_100_000
    [primeira] = achados(t1)
    rodar(10, [primeira])
    assert configurar.main(["aceitar", "--projeto", str(rodar.projeto), "--alvo", "banco-01", "--regra", "entrada_suspeita",
                            "--objeto", primeira["objeto"], "--motivo", "era eu"]) == 0

    rodar(13, achados(t1, t2))
    _, alvo = rodar(28)

    assert abertas(alvo) == [f"{IP} em {logins.carimbo(t2 + 5)}"]


def test_aceite_escrito_a_mao_sem_objeto_para_a_auditoria():
    with pytest.raises(ValueError, match="sem objeto"):
        aceites.aplicar([], [{"alvo": "banco-01", "regra": "entrada_suspeita", "motivo": "x"}], "2026-12-30")
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_invasao_em_aberto.py`
Esperado: FALHA, porque a entrada some na segunda rodada (`10 failed, 2 passed`)

- [x] **Step 3: escrever o código**

Aplique em `scripts/lib/historico.py`:

````diff
--- a/scripts/lib/historico.py
+++ b/scripts/lib/historico.py
@@ -22,15 +22,44 @@
     return dados if dados.get("schema_version") in ESQUEMAS_COMPARAVEIS else None
 
 
-def pasta_anterior(pasta_atual):
-    """A pasta irmã mais recente com report.json comparável (schema 2 ou 3).
+def _anteriores(pasta_atual):
+    """As pastas irmãs com report.json comparável (schema 2 ou 3), da mais nova para a mais antiga.
     O layout v1 fica de fora."""
     atual = Path(pasta_atual).resolve()
     if not atual.parent.is_dir():
-        return None          # primeira auditoria do projeto: a pasta ainda nem existe
-    irmas = sorted(p for p in atual.parent.iterdir()
-                   if p.is_dir() and p.name < atual.name and _relatorio(p) is not None)
-    return irmas[-1] if irmas else None
+        return               # primeira auditoria do projeto: a pasta ainda nem existe
+    for pasta in sorted((p for p in atual.parent.iterdir() if p.is_dir() and p.name < atual.name), reverse=True):
+        relatorio = _relatorio(pasta)
+        if relatorio is not None:
+            yield pasta, relatorio
+
+
+def pasta_anterior(pasta_atual):
+    return next((pasta for pasta, _ in _anteriores(pasta_atual)), None)
+
+
+def _leu_logins(alvo):
+    return bool(((alvo.get("fatos") or {}).get("logins") or {}).get("lido"))
+
+
+def trazer_entradas_abertas(pasta_atual, alvos):
+    """Possível invasão fica aberta até o dono resolver, mesmo que o registro já não a mostre.
+
+    Vale a rodada mais nova em que o servidor foi lido ou em que havia uma em aberto: a que não o leu nem
+    trouxe nada não prova que acabou.
+    """
+    faltam = {a["nome"]: a for a in alvos if a.get("tipo") == "host"}
+    for _, relatorio in _anteriores(pasta_atual) if faltam else ():
+        for antigo in relatorio.get("alvos", []):
+            alvo = faltam.get(antigo.get("nome"))
+            abertas = [f for f in antigo.get("achados") or [] if f.get("regra") == "entrada_suspeita"]
+            if alvo is None or not (abertas or _leu_logins(antigo)):
+                continue
+            del faltam[antigo["nome"]]
+            ja_vistas = {f.get("objeto") for f in alvo["achados"]}
+            alvo["achados"].extend(f for f in abertas if f.get("objeto") not in ja_vistas)
+        if not faltam:
+            return
 
 
 def _chaves(relatorio, com_componente=True):
@@ -58,8 +87,11 @@
     mesmo_formato = anterior.get("schema_version") == atual.get("schema_version")
     antes = _chaves(anterior, com_componente=mesmo_formato)
     agora = _chaves(atual, com_componente=mesmo_formato)
+    # sem ler o servidor de novo, não dá para dizer que ele fechou a senha
+    lidos = {a.get("nome") for a in atual.get("alvos", []) if _leu_logins(a)}
+    resolvidos = {c for c in antes - agora if c[2] != "senha_sob_ataque" or c[0] in lidos}
     saida = {"vs": nome_anterior,
-             "resolvidos": _formatar(antes - agora),
+             "resolvidos": _formatar(resolvidos),
              "novos": _formatar(agora - antes),
              "nota_anterior": (anterior.get("nota_geral") or {}).get("valor")}
     if not mesmo_formato:
````

Aplique em `scripts/lib/aceites.py`:

````diff
--- a/scripts/lib/aceites.py
+++ b/scripts/lib/aceites.py
@@ -61,6 +61,8 @@
     for aceite in aceites:
         if not aceite.get("alvo") or not aceite.get("regra"):
             raise ValueError(f"aceite sem alvo ou regra: {aceite}")
+        if aceite["regra"] == "entrada_suspeita" and not aceite.get("objeto"):
+            raise ValueError(f"aceite de entrada_suspeita em {aceite['alvo']} sem objeto: ele calaria qualquer invasão futura")
         chave = (aceite.get("alvo"), aceite.get("componente"), aceite.get("regra"),
                  aceite.get("objeto"))
         atual = escolhidos.get(chave)
@@ -87,5 +89,6 @@
                 componente["achados"] = _filtrar(componente.get("achados", []), aceite,
                                                  vencido, casou)
         saida.append({**aceite, "vencido": vencido,
-                      "obsoleto": not casou and aceite["alvo"] in coletados})
+                      # "era eu" vale para sempre: a entrada sai da janela, e a decisão continua certa
+                      "obsoleto": not casou and aceite["alvo"] in coletados and aceite["regra"] != "entrada_suspeita"})
     return sorted(saida, key=lambda a: (a.get("alvo") or "", a.get("regra") or ""))
````

Aplique em `scripts/configurar.py`:

````diff
--- a/scripts/configurar.py
+++ b/scripts/configurar.py
@@ -143,6 +143,11 @@
     if not (args.motivo or "").strip():
         print("aceitar exige --motivo: aceite sem justificativa é achado escondido.", file=sys.stderr)
         return EXIT_ERRO
+    definitivo = args.regra == "entrada_suspeita"
+    if definitivo and not args.objeto:
+        print("entrada_suspeita exige --objeto, com o endereço e o horário que estão no report.json: sem ele, "
+              "o aceite calaria qualquer invasão futura neste servidor.", file=sys.stderr)
+        return EXIT_ERRO
     projeto = caminho_do_projeto(args.projeto)
     desde = args.desde or date.today().isoformat()
     try:                                    # antes de tocar no arquivo: entrada ruim não escreve
@@ -155,13 +160,13 @@
     # config.toml inteiro, e uma quebra de linha no motivo podia escrever outra chave.
     campos = [("alvo", args.alvo), ("componente", args.componente), ("regra", args.regra),
               ("objeto", args.objeto), ("motivo", args.motivo.strip()), ("desde", desde),
-              ("revisar_em", revisar)]
+              ("revisar_em", None if definitivo else revisar)]
     bloco = ["", "[[aceite]]"] + [f"{chave} = {json.dumps(valor, ensure_ascii=False)}"
                                   for chave, valor in campos if valor]
     projeto.parent.mkdir(parents=True, exist_ok=True)
     atual = projeto.read_text(encoding="utf-8") if projeto.exists() else ""
     projeto.write_text(atual.rstrip("\n") + "\n" + "\n".join(bloco) + "\n", encoding="utf-8")
-    print(f"aceite registrado em {projeto} · revisar em {revisar}")
+    print(f"aceite registrado em {projeto} · " + ("definitivo" if definitivo else f"revisar em {revisar}"))
     return EXIT_OK
 
 
````

Aplique em `scripts/collect.py`:

````diff
--- a/scripts/collect.py
+++ b/scripts/collect.py
@@ -55,6 +55,10 @@
     """
     from lib.regras import REGRAS
 
+    # vale até para servidor que não respondeu: a invasão em aberto continua em aberto
+    if any(isinstance(a, dict) and a.get("regra") == "entrada_suspeita" for a in registro.get("achados") or []):
+        registro["saude"] = "🔴"
+        return registro
     atual = registro.get("saude")
     if atual not in _GRAVIDADE:
         return registro
@@ -572,6 +576,7 @@
     ap.add_argument("--projeto", default=None)
     args = ap.parse_args(argv)
 
+    from lib import logins
     from lib.adaptadores.promql import momento
 
     # O carimbo vira a data que decide aceite vencido e o `time=` de toda consulta. Sem instante
@@ -650,7 +655,7 @@
 
     relatorio = report_mod.novo(generated_at=args.at)
     relatorio["opcoes"] = {"janela": contexto["janela"], "orcamento": contexto["orcamento"],
-                           "orcamento_urls": contexto["orcamento_urls"], "top": top}
+                           "orcamento_urls": contexto["orcamento_urls"], "top": top, "dias_de_logins": logins.DIAS}
     for alvo in escolhidos:
         if alvo["nome"] not in confirmados:
             registro = report_mod.novo_alvo(alvo["nome"], alvo["tipo"], onde_de(alvo))
@@ -663,6 +668,9 @@
         relatorio["alvos"].append(registro)
 
     from lib import aceites as aceites_mod
+    from lib import historico as hist
+    # antes dos aceites, para o "era eu" valer também para o que veio de outra rodada
+    hist.trazer_entradas_abertas(Path(args.out), relatorio["alvos"])
     try:
         relatorio["aceites"] = aceites_mod.aplicar(relatorio["alvos"], cfg.aceites(),
                                                    hoje=args.at[:10])
@@ -693,7 +701,6 @@
     relatorio["inventario"] = report_mod.montar_inventario(relatorio)
 
     if cfg.valor("historico.comparar_com_anterior"):
-        from lib import historico as hist
         anterior = hist.pasta_anterior(Path(args.out))
         if anterior is not None:
             relatorio["historico"] = hist.comparar(
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_invasao_em_aberto.py`
Esperado: PASSA (`12 passed`)

---

### Task 7: a nota no máximo 59, com a causa na capa

**Arquivos:**
- Alterar: `scripts/lib/nota.py`
- Alterar: `scripts/lib/capa.py`
- Teste: `tests/test_nota_geral.py`

**Depende de:** Task 4

**Contrato que esta task publica:** `nota_geral(...)["limites"]["invasoes"]`

- [x] **Step 1: escrever o teste que falha**

Aplique em `tests/test_nota_geral.py`:

````diff
--- a/tests/test_nota_geral.py
+++ b/tests/test_nota_geral.py
@@ -165,7 +165,7 @@
     achados = [{"regra": "SEC_Z", "severidade": "high"}, {"regra": "SEC_A", "severidade": "critical"},
                {"regra": "SEC_A", "severidade": "high"}, {"regra": "SEC_M", "severidade": "medium"}]
     r = nota_geral([alvo(servicos, d, achados)], [])
-    assert r["limites"] == {"fora": 1, "parciais": 1, "nos_fora": 1, "altos": 3, "regras_altas": ["SEC_A", "SEC_Z"]}
+    assert r["limites"] == {"fora": 1, "parciais": 1, "nos_fora": 1, "invasoes": 0, "altos": 3, "regras_altas": ["SEC_A", "SEC_Z"]}
 
 
 def test_pesos_exatos_70_20_10():
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_nota_geral.py`
Esperado: FALHA, porque `limites` não tem `invasoes` (`1 failed, 26 passed`)

- [x] **Step 3: escrever o código**

Aplique em `scripts/lib/nota.py`:

````diff
--- a/scripts/lib/nota.py
+++ b/scripts/lib/nota.py
@@ -109,13 +109,15 @@
     achados = [x for a in medidos for x in a.get("achados") or []]
     altos = [x for x in achados if x.get("severidade") in ("high", "critical")]
     nos_fora = sum(((a.get("dimensoes") or {}).get("operacao") or {}).get("nodes_down", 0) for a in medidos)
+    # de todos os alvos: a invasão em aberto conta mesmo no servidor que ficou fora desta rodada
+    invasoes = sum(x.get("regra") == "entrada_suspeita" for a in alvos for x in a.get("achados") or [])
     limites = {"fora": sum(c["fora"] for c in contas), "parciais": sum(c["parcial"] for c in contas),
-               "nos_fora": nos_fora, "altos": len(altos),
+               "nos_fora": nos_fora, "invasoes": invasoes, "altos": len(altos),
                "regras_altas": sorted({str(x.get("regra")) for x in altos})}
     teto = 100
     if altos or limites["parciais"]:
         teto = 79
-    if nos_fora or limites["fora"]:
+    if nos_fora or limites["fora"] or invasoes:
         teto = 59
     valor = min(valor, teto)
     parcial = (len(medidas) < len(PESOS) or any(not c["base"] for c in contas)
````

Aplique em `scripts/lib/capa.py`:

````diff
--- a/scripts/lib/capa.py
+++ b/scripts/lib/capa.py
@@ -148,6 +148,7 @@
         return [c for c in (
             limites.get("fora") and plural(limites["fora"], "serviço fora do ar", "serviços fora do ar")
             + _citados(nomes["fora"]),
+            limites.get("invasoes") and plural(limites["invasoes"], "possível invasão em aberto", "possíveis invasões em aberto"),
             limites.get("nos_fora") and plural(limites["nos_fora"], "nó fora do ar", "nós fora do ar")) if c]
     regras = [_nome_da_regra(r) for r in limites.get("regras_altas") or []]
     return [c for c in (
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_nota_geral.py`
Esperado: PASSA (`27 passed`)

---

### Task 8: a parte "Invasão" no relatório

**Arquivos:**
- Alterar: `scripts/lib/frases.py`
- Alterar: `scripts/lib/partes.py`
- Alterar: `scripts/lib/termos.py`
- Alterar: `scripts/lib/pagina.py`
- Alterar: `scripts/build_report.py`
- Teste: `tests/test_parte_invasao.py`
- Teste: `tests/test_texto_do_invasor.py`

**Depende de:** Tasks 5, 6 e 7

**Contrato que esta task publica:** parte `invasao`; `ctx["logins"]`: `{"servidores": [(nome, fatos.logins)], "nos": [nomes], "clusters": [(nome, motivo)]}`

O aceite sem data de revisão, que saía como "revisar em —", passa a dizer "sem prazo".

- [x] **Step 1: escrever o teste que falha**

Crie `tests/test_parte_invasao.py`:

````python
# tests/test_parte_invasao.py
"""A parte "Invasão": nunca diz que está tudo certo sem ter lido, e só cobra o que pede ação."""
import html
import re

import pytest

import build_report as br
from lib import logins, remediacao, report as report_mod
from lib.nota import nota_geral

IP = "203.0.113.7"
LIDO = {"lido": True, "maquina": "m", "tentativas": 0, "ultimo_erro": None, "aceita_senha": "nao", "desde": None,
        "sem_conferir": 0}


def servidor(nome="banco-01", achados=(), coletado=True, **fatos):
    lido = {**LIDO, **fatos} if fatos.get("lido", True) else {"lido": False, "motivo": fatos.get("motivo", "sem prova")}
    return {**report_mod.novo_alvo(nome, "host", f"ssh: root@{nome}"), "saude": "🟢", "coletado": coletado,
            "fatos": {"usuario": "root", "logins": lido} if coletado else {},
            "achados": [dict(a, alvo=nome, como_resolver=remediacao.para(a["regra"])) for a in achados]}


def cluster(*nos):
    return {**report_mod.novo_alvo("cluster", "docker", "context: c"), "saude": "🟢", "coletado": True, "fatos": {
        "services": [{"name": "loja_web", "replicas": "1/1"}], "nodes": [{"hostname": n, "state": "ready"} for n in nos]}}


def relatorio(*alvos, **campos):
    return {**report_mod.novo("2026-12-30T10:00:00Z"), "opcoes": {"dias_de_logins": 7}, "alvos": list(alvos), **campos}


def partes_de(r):
    texto = br.render_html_v3(r)
    return dict(re.findall(r'<section class="pt" id="(\w+)">(.*?)(?=<section class="pt"|</main>)', texto, re.S))


def cabeca(parte):
    return re.search(r"rl-e-(\w+)", parte)[1], html.unescape(re.search(r"<h2>(.*?)</h2>", parte, re.S)[1])


def suspeita(quando="2026-12-28T03:12:00Z", ip=IP):
    return {"regra": "entrada_suspeita", "severidade": "critical", "objeto": f"{ip} em {quando}", "quem": f"{ip}, com a conta root",
            "aconteceu": f"38 senhas erradas e depois uma certa, em {logins.dia(quando)}"}


SENHA = {"regra": "senha_sob_ataque", "severidade": "medium", "objeto": "banco-01", "quem": f"{IP} e mais 41 endereços",
         "aconteceu": "1.240 tentativas em 7 dias"}
MUDO = servidor("mudo", lido=False)
FALTOU = " Faltou verificar 1 servidor."
SEM_LISTA = cluster()
SEM_LISTA["fatos"]["nodes"] = "tempo esgotado"


@pytest.mark.parametrize("alvos, estado, frase", [
    ([servidor(achados=[suspeita()], tentativas=38)], "agir", "Alguém pode ter entrado em 1 servidor."),
    ([servidor(achados=[suspeita()], tentativas=38), MUDO], "agir", "Alguém pode ter entrado em 1 servidor." + FALTOU),
    ([servidor(achados=[SENHA], tentativas=1240, aceita_senha="sim")], "atencao",
     "1.240 tentativas. 1 servidor precisa fechar a senha."),
    ([servidor(achados=[SENHA], tentativas=1240, aceita_senha="sim"), MUDO], "atencao",
     "1.240 tentativas. 1 servidor precisa fechar a senha." + FALTOU),
    ([MUDO], "sem_medida", "As tentativas de entrar não foram verificadas."),
    ([cluster("no-1")], "sem_medida", "As tentativas de entrar não foram verificadas."),
    ([servidor(tentativas=9), MUDO], "sem_medida", "9 tentativas no que foi lido." + FALTOU),
    ([servidor(), MUDO], "sem_medida", "Nenhuma tentativa no que foi lido." + FALTOU),
    ([servidor(desde="2026-12-29T00:00:00Z")], "sem_medida", "Nenhuma tentativa no que foi lido." + FALTOU),
    ([servidor(), cluster("no-1")], "sem_medida", "Nenhuma tentativa no que foi lido." + FALTOU),
    ([servidor(tentativas=9, aceita_senha="nao_sei")], "sem_medida",
     "9 tentativas. Falta confirmar se 1 servidor aceita senha."),
    ([servidor(tentativas=9), servidor("b", aceita_senha="sim")], "ok", "9 tentativas. Nenhuma entrada suspeita em aberto."),
    ([servidor(), SEM_LISTA], "sem_medida", "Nenhuma tentativa no que foi lido." + FALTOU),
    ([SEM_LISTA], "sem_medida", "As tentativas de entrar não foram verificadas."),
    ([servidor(), servidor("fora", coletado=False)], "sem_medida", "Nenhuma tentativa no que foi lido." + FALTOU),
    ([servidor(), cluster("m")], "ok", "Nenhuma tentativa em 7 dias."),
])
def test_cada_situacao_tem_a_sua_frase(alvos, estado, frase):
    assert cabeca(partes_de(relatorio(*alvos))["invasao"]) == (estado, frase)


def test_cada_entrada_tem_bloco_proprio_com_os_cinco_campos_e_sem_corte():
    varias = [suspeita(f"2026-12-28T03:{n:02d}:00Z", f"203.0.113.{n}") for n in range(12)]

    parte = html.unescape(partes_de(relatorio(servidor(achados=varias)))["invasao"])

    assert all(f"203.0.113.{n}, com a conta root" in parte for n in range(12))
    for campo in ("Quem foi", "O que aconteceu", "O que pode acontecer", "Como resolver", "Como conferir"):
        assert parte.count(f"<h4>{campo}</h4>") == 12
    assert parte.count('id="regra-entrada_suspeita"') == 1


def test_sem_nada_a_resolver_nao_lista_endereco_nem_bloco():
    parte = partes_de(relatorio(servidor(tentativas=1240)))["invasao"]

    assert "rl-problema" not in parte and "O que faltou verificar" not in parte


def test_a_ia_nao_rebaixa_a_invasao():
    r = relatorio(servidor(achados=[suspeita()]), recomendacoes=[
        {"regra": "entrada_suspeita", "titulo": "Ver depois", "porque": "x", "urgencia": "depois", "conferir": "olhe o last"}])

    partes = partes_de(r)

    assert cabeca(partes["invasao"])[0] == "agir" and "olhe o last" in partes["invasao"]
    assert "Uma coisa agora." in cabeca(partes["fazer"])[1]


def test_invasao_em_servidor_fora_da_rodada_continua_na_capa_na_parte_e_na_nota():
    r = relatorio(cluster(), servidor(achados=[suspeita()], coletado=False))

    partes = partes_de(r)
    nota = nota_geral(r["alvos"], [])

    assert cabeca(partes["invasao"])[0] == "agir"
    assert (nota["valor"], nota["faixa"], nota["limites"]["invasoes"]) == (59, "critico", 1)
    assert "1 possível invasão em aberto" in html.unescape(partes["inicio"])


def test_senha_sob_ataque_nao_muda_a_nota():
    com, sem = (nota_geral([cluster(), servidor(achados=a)], [])["valor"] for a in ([SENHA], []))

    assert com == sem


def test_o_que_faltou_diz_o_motivo_e_o_que_fazer():
    r = relatorio(servidor(tentativas=9, aceita_senha="nao_sei", ultimo_erro="2026-12-28T03:12:00Z"), MUDO,
                  servidor("curto", desde="2026-12-29T00:00:00Z", sem_conferir=2), cluster("no-1", "m"),
                  servidor("cheio", desde="2026-12-29T00:00:00Z", sem_conferir=None), servidor("fora", coletado=False), SEM_LISTA)

    parte = html.unescape(partes_de(r)["invasao"])

    assert "mudo: não deu para verificar (sem prova)." in parte
    assert "houve senha errada até 28/12/2026 às 03:12 (UTC)" in parte and "some em até 7 dias" in parte
    assert "curto: o registro só foi lido a partir de 29/12/2026" in parte and "Em 2 entradas por senha" in parte
    assert "1 máquina do cluster ficou de fora: no-1." in parte
    assert "As entradas de antes disso não puderam ser lidas." in parte and "fora: não deu para verificar (ficou fora desta rodada)." in parte
    assert "cluster: não deu para saber quais máquinas o cluster tem (a lista não foi lida)." in parte


def test_nada_a_fazer_nao_e_dito_com_leitura_faltando():
    assert cabeca(partes_de(relatorio(servidor(), MUDO))["fazer"])[1] == "Nada a fazer no que foi lido."


@pytest.mark.parametrize("r, motivo", [
    (relatorio(servidor(), opcoes={}), "é de antes da leitura do registro de entradas"),
    (relatorio({**report_mod.novo_alvo("site", "http", "https://site.exemplo.test"), "fatos": {"codigo": 200}}),
     "nenhum servidor nem cluster nesta rodada"),
])
def test_parte_que_nao_se_aplica_sai_do_menu_com_motivo(r, motivo):
    partes = partes_de(r)

    assert "invasao" not in partes and f"Invasão: {'esta rodada ' if 'antes' in motivo else ''}{motivo}" in html.unescape(partes["registro"])
````

Crie `tests/test_texto_do_invasor.py`:

````python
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
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_parte_invasao.py tests/test_texto_do_invasor.py`
Esperado: FALHA, porque a parte `invasao` não existe (`25 failed, 2 passed`)

- [x] **Step 3: escrever o código**

Aplique em `scripts/lib/frases.py`:

````diff
--- a/scripts/lib/frases.py
+++ b/scripts/lib/frases.py
@@ -115,6 +115,23 @@
     return "Nenhuma falha no que foi lido. Parte da rodada não foi lida." if parcial else "Nenhuma falha encontrada."
 
 
+def invasao(com_entrada, com_senha, tentativas, lidos, faltou, a_confirmar):
+    """Contagens de servidores, menos `tentativas`. Vale a primeira que casar."""
+    falta = f" Faltou verificar {plural(faltou, 'servidor', 'servidores')}." if faltou else ""
+    houve = plural(tentativas, "tentativa", "tentativas")
+    if com_entrada:
+        return f"Alguém pode ter entrado em {plural(com_entrada, 'servidor', 'servidores')}.{falta}"
+    if com_senha:
+        return f"{houve}. {plural(com_senha, 'servidor precisa', 'servidores precisam')} fechar a senha.{falta}"
+    if not lidos:
+        return "As tentativas de entrar não foram verificadas."
+    if faltou:
+        return (f"{houve} no que foi lido." if tentativas else "Nenhuma tentativa no que foi lido.") + falta
+    if a_confirmar:
+        return f"{houve}. Falta confirmar se {plural(a_confirmar, 'servidor aceita', 'servidores aceitam')} senha."
+    return f"{houve}. Nenhuma entrada suspeita em aberto." if tentativas else "Nenhuma tentativa em 7 dias."
+
+
 def ferramentas(ajustes, lidas):
     if not lidas:
         return "Nenhuma ferramenta respondeu."
````

Aplique em `scripts/lib/partes.py`:

````diff
--- a/scripts/lib/partes.py
+++ b/scripts/lib/partes.py
@@ -1,6 +1,6 @@
 """As partes do relatório, na ordem do menu. Cada fato é explicado em uma parte só: o Início e "O que
 fazer" resumem e apontam."""
-from lib import capa, frases
+from lib import capa, frases, logins
 from lib.blocos import render_bloco
 from lib.blocos.fila import _estado as estado_da_fila
 from lib.coletores.http import DIAS_DE_ALERTA
@@ -13,7 +13,7 @@
 COLUNAS = (("agora", "Agora"), ("semana", "Esta semana"), ("depois", "Quando der"))
 CARTOES_POR_COLUNA = 3
 NOMES = {"inicio": "Início", "fazer": "O que fazer", "sistemas": "Sistemas", "maquinas": "Máquinas",
-         "sites": "Sites", "dados": "Filas e bancos", "cair": "Se cair", "seguranca": "Segurança",
+         "sites": "Sites", "dados": "Filas e bancos", "cair": "Se cair", "invasao": "Invasão", "seguranca": "Segurança",
          "ferramentas": "Ferramentas", "registro": "Registro"}
 
 
@@ -197,6 +197,50 @@
                                                "pontos sem reserva" if ctx["mediu_falhas"] else "não medido", ""))
 
 
+def _falta_verificar(d):
+    """O que a leitura não cobriu, e o que fazer para cobrir."""
+    linhas = []
+    for nome, lido in d["servidores"]:
+        if not lido["lido"]:
+            linhas.append(f'{nome}: não deu para verificar ({lido["motivo"]}).')
+            continue
+        if lido["desde"]:
+            linhas.append(f'{nome}: o registro só foi lido a partir de {logins.dia(lido["desde"])}.'
+                          + (f' Em {plural(lido["sem_conferir"], "entrada", "entradas")} por senha, não dá para saber se '
+                             "houve erros antes." if lido["sem_conferir"] else "")
+                          + (" As entradas de antes disso não puderam ser lidas." if lido["sem_conferir"] is None else ""))
+        if lido["aceita_senha"] == "nao_sei" and lido["tentativas"]:
+            linhas.append(f'{nome}: não deu para confirmar se aceita senha. ' + (
+                f'A configuração diz que não, mas houve senha errada até {logins.dia(lido["ultimo_erro"])}. Se você fechou a '
+                "senha depois disso, este aviso some em até 7 dias." if lido["ultimo_erro"]
+                else "Confira com sshd -T, como root."))
+    linhas += [f"{nome}: não deu para saber quais máquinas o cluster tem ({motivo})." for nome, motivo in d["clusters"]]
+    if d["nos"]:
+        linhas.append(f'{plural(len(d["nos"]), "máquina do cluster ficou", "máquinas do cluster ficaram")} de fora: '
+                      f'{", ".join(d["nos"])}. Declare cada uma como host no alvos.toml para verificá-la.')
+    return linhas
+
+
+def _invasao(ctx):
+    d = ctx["logins"]
+    lidos = [lido for _, lido in d["servidores"] if lido["lido"]]
+    tentativas = sum(lido["tentativas"] for lido in lidos)
+    faltou = len(d["nos"]) + len(d["clusters"]) + sum(not lido["lido"] or bool(lido["desde"]) for _, lido in d["servidores"])
+    a_confirmar = sum(lido["aceita_senha"] == "nao_sei" and lido["tentativas"] > 0 for lido in lidos)
+    com_entrada, com_senha = (len({a.get("alvo") for a in ctx["achados"] if a.get("regra") == regra})
+                              for regra in ("entrada_suspeita", "senha_sob_ataque"))
+    falta = "".join(f"<li>{_e(linha)}</li>" for linha in _falta_verificar(d))
+    return _parte("invasao", "Estão tentando entrar?",
+                  frases.invasao(com_entrada, com_senha, tentativas, len(lidos), faltou, a_confirmar),
+                  frases.estado(_urgencias(ctx, "invasao"), fora=bool(com_entrada), alerta=bool(com_senha),
+                                medida=not faltou and not a_confirmar),
+                  [*ctx["problemas"]["invasao"],
+                   f'<div class="rl-cx" data-divide><h3>O que faltou verificar</h3><ul class="bl-baixos">{falta}</ul></div>' if falta else ""],
+                  "Quem entra com senha ou chave roubada, sem errar antes, não aparece aqui.", "registro do SSH de cada servidor",
+                  ("Quem tentou entrar nos servidores", inteiro(tentativas) if lidos else "—",
+                   ("tentativa" if tentativas == 1 else "tentativas") + " em 7 dias" if lidos else "não verificado", ""))
+
+
 def _seguranca(ctx):
     regras = {}
     for a in ctx["achados"]:
@@ -293,7 +337,7 @@
 
 def montar_partes(ctx):
     montadores = {"sistemas": _sistemas, "maquinas": _maquinas, "sites": _sites, "dados": _dados, "cair": _cair,
-                  "seguranca": _seguranca, "ferramentas": _ferramentas}
+                  "invasao": _invasao, "seguranca": _seguranca, "ferramentas": _ferramentas}
     partes = [monta(ctx) for ident, monta in montadores.items() if ident not in ctx["nao_se_aplica"]]
     partes.append(_registro(ctx))
     return [_inicio(ctx, partes), _fazer(ctx), *partes]
````

Aplique em `scripts/lib/termos.py`:

````diff
--- a/scripts/lib/termos.py
+++ b/scripts/lib/termos.py
@@ -10,6 +10,7 @@
     "sites": "Os endereços que as pessoas acessam e o que aconteceu com cada acesso.",
     "dados": "Onde as tarefas esperam e onde os dados ficam guardados.",
     "cair": "O que para de funcionar se uma peça cair.",
+    "invasao": "Quem tentou entrar nos servidores por SSH nos últimos 7 dias, e o que fazer.",
     "seguranca": "Configurações que facilitam uma invasão ou aumentam o estrago dela.",
     "ferramentas": "O que foi visto nas ferramentas que você citou. Não entra na nota.",
     "registro": "Os riscos que você aceitou e o que a auditoria não conseguiu ver.",
@@ -31,6 +32,9 @@
               ("Binlog", r"binlog", "Diário de mudanças do banco."),
               ("Cache", r"\bcache\b", "Cópia rápida do que é muito pedido.")),
     "cair": (("Ponto único de falha", r"\w", "Peça sem reserva."),),
+    "invasao": (("SSH", r"\bSSH\b", "A porta por onde se administra um servidor."),
+                ("Endereço IP", r"endereço|\d+\.\d+\.\d+\.\d+", "O número que identifica quem se conectou."),
+                ("Chave", r"\bchave", "Arquivo que substitui a senha e não dá para adivinhar.")),
     "seguranca": (("Container", r"container", "A caixa onde cada programa roda isolado."),
                   ("Root", r"\broot\b", "Usuário com poder total."),
                   ("Imagem", r"\bimage[mn]", "O pacote de onde o programa é iniciado."),
````

Aplique em `scripts/lib/pagina.py`:

````diff
--- a/scripts/lib/pagina.py
+++ b/scripts/lib/pagina.py
@@ -11,7 +11,7 @@
 
 ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "report-template")
 ICONES = {"inicio": "panorama", "fazer": "corrigir", "sistemas": "aplicacoes", "maquinas": "no", "sites": "rede",
-          "dados": "banco", "cair": "cluster", "seguranca": "secret", "ferramentas": "metrica", "registro": "aceito"}
+          "dados": "banco", "cair": "cluster", "invasao": "rota", "seguranca": "secret", "ferramentas": "metrica", "registro": "aceito"}
 ICONE_DO_ESTADO = {"agir": "falhar", "atencao": "achado", "ok": "bom", "sem_medida": "ruim"}
 
 
````

Aplique em `scripts/build_report.py`:

````diff
--- a/scripts/build_report.py
+++ b/scripts/build_report.py
@@ -1566,6 +1566,28 @@
             f'<div class="rl-faz" data-divide>{direita}</div></div></article>')
 
 
+def _itens_de_invasao(regra, itens, recomendacoes):
+    """Um bloco por ocorrência, sem corte: aqui importa quem foi. O primeiro leva a âncora e o que a IA escreveu."""
+    blocos = []
+    for n, a in enumerate(itens):
+        cr = a.get("como_resolver") or {}
+        campos = (("Quem foi", f'<p>{_e(a.get("quem"))}</p>'), ("O que aconteceu", f'<p>{_e(a.get("aconteceu"))}</p>'),
+                  ("O que pode acontecer", _rich(cr.get("por_que_importa"))),
+                  ("Quando não fazer", _rich(cr.get("quando_nao_fazer"))))
+        esquerda = "".join(f"<h4>{titulo}</h4>{corpo}" for titulo, corpo in campos)
+        recs = () if n else recomendacoes
+        conferir = _rich(cr.get("como_confirmar")) + "".join(f'<p>{_e(r["conferir"])}</p>' for r in recs if r.get("conferir"))
+        ancora = "" if n else f' id="regra-{_e(regra)}"'
+        blocos.append(
+            f'<article class="rl-problema rl-g-{TOM_DA_SEVERIDADE.get(a.get("severidade"), "ok")}"{ancora} data-divide>'
+            f'<h3><span class="bl-nivel">{_e(ROTULO_SEVERIDADE.get(a.get("severidade"), a.get("severidade")))}</span>'
+            f'{_e(cr.get("titulo") or rule_meta(regra).get("label", regra))}: {_e(a.get("alvo"))}</h3>'
+            f'<div class="rl-par" data-colunas><div class="rl-prob" data-divide>{esquerda}</div>'
+            f'<div class="rl-faz" data-divide><h4>Como resolver</h4>{_comandos(recs)}{_rich(cr.get("como_resolver"))}'
+            f'<h4>Como conferir</h4>{conferir}</div></div></article>')
+    return blocos
+
+
 def _aceites_novo(aceites):
     if not aceites:
         return ""
@@ -1575,7 +1597,7 @@
         # (SKILL.md). Sem a marca, um aceite de 2025 passa por decisao vigente.
         vencido = bool(x.get("vencido"))
         selo = ('<span class="tag mal">aceite vencido</span>' if vencido
-                else f'<span class="p">revisar em {_e(x.get("revisar_em") or "—")}</span>')
+                else f'<span class="p">{"revisar em " + _e(x["revisar_em"]) if x.get("revisar_em") else "sem prazo"}</span>')
         quando = (f'<p class="corte">A justificativa expirou em '
                   f'{_e(x.get("revisar_em") or "—")} — este achado voltou a contar.</p>'
                   if vencido else "")
@@ -1892,6 +1914,9 @@
                 f"<li>{_e(rule_meta(regra).get('label', regra))}: {len(itens)}. {_e(rule_meta(regra)['why'])}</li>")
             continue
         recs = [r for r in recomendacoes if r.get("regra") == regra]
+        if parte == "invasao":
+            por_parte[parte] += _itens_de_invasao(regra, itens, recs)
+            continue
         por_parte[parte].append(_achado_bloco(regra, itens, completo=True, limite=corte["afetados_max"], recomendacoes=recs))
     for parte, linhas in baixos.items():
         por_parte[parte].append(f'<ul class="bl-baixos">{"".join(linhas)}</ul>')
@@ -2073,7 +2098,26 @@
             if a.get("tipo") == "docker" and not isinstance((a.get("fatos") or {}).get("services"), list)]
 
 
-def _nao_se_aplica(alvos, papeis, ferramentas, cobrados):
+def _logins_da_rodada(r, alvos):
+    """Servidores lidos ou não, máquinas de cluster que nenhum deles cobre e clusters sem lista de máquinas.
+    None: rodada de antes desta leitura."""
+    if not (r.get("opcoes") or {}).get("dias_de_logins"):
+        return None
+
+    def motivo(alvo):
+        return "ficou fora desta rodada" if alvo.get("coletado") is False else "não respondeu"
+
+    # declarado e não lido conta como faltando, mesmo fora da rodada: calar seria dizer "tudo certo"
+    servidores = [(a.get("nome"), (a.get("fatos") or {}).get("logins") or {"lido": False, "motivo": motivo(a)})
+                  for a in alvos if a.get("tipo") == "host"]
+    clusters = [(a.get("nome"), motivo(a) if not a.get("fatos") else "a lista não foi lida") for a in alvos
+                if a.get("tipo") == "docker" and not isinstance((a.get("fatos") or {}).get("nodes"), list)]
+    cobertas = {nome for nome, _ in servidores} | {lido.get("maquina") for _, lido in servidores}
+    nos = {n.get("hostname") for a in _da_rodada(alvos) for n in _nos(a) if n.get("hostname")}
+    return {"servidores": servidores, "nos": sorted(nos - cobertas), "clusters": clusters}
+
+
+def _nao_se_aplica(alvos, papeis, ferramentas, cobrados, logins):
     """{parte: motivo}. Só sai do menu o que não existe na rodada: fica o que não respondeu, e fica
     sempre a parte que tem problema a explicar."""
     tipos = {a.get("tipo") for a in _da_rodada(alvos)}
@@ -2087,6 +2131,10 @@
         fora["seguranca"] = "fora de cluster, a skill só confere banco ou cache aberto para toda a rede, e nada foi apontado"
     if not papeis & {"fila", "banco", "cache", "busca"} and not _clusters_mudos(alvos):
         fora["dados"] = "nenhuma fila nem banco nesta rodada"
+    if logins is None:
+        fora["invasao"] = "esta rodada é de antes da leitura do registro de entradas"
+    elif not tipos & {"docker", "host"}:
+        fora["invasao"] = "nenhum servidor nem cluster nesta rodada"
     if not ferramentas:
         fora["ferramentas"] = "nenhuma ferramenta citada"
     com_problema = {PARTE_DA_REGRA.get(a.get("regra")) for a in cobrados}
@@ -2135,6 +2183,7 @@
     nota = r.get("nota_geral") or nota_geral(alvos, r.get("aceites") or [])
     papeis = {c.get("papel") for a in _da_rodada(alvos) for c in a.get("componentes") or []}
     dados = {papel: _dados_com_corte(papel, alvos, corte) for papel in PAPEIS_DAS_PARTES}
+    logins = _logins_da_rodada(r, alvos)
     fontes = sorted({str(x["fonte"]) for x in _respostas_com_dado(alvos) if x.get("fonte")})
     balanco = _balanco(alvos, nota, ctx["fortes"], ctx["fracos"])
     ctx.update(
@@ -2151,8 +2200,10 @@
         or any(PARTE_DA_REGRA.get(a.get("regra")) == "seguranca" for a in achados),
         mediu_falhas=any("impact_points" in (a.get("fatos") or {}) and a.get("nome") not in _clusters_mudos(alvos)
                          for a in alvos),
-        nao_se_aplica=_nao_se_aplica(alvos, papeis, ferramentas, cobrados), clusters_mudos=_clusters_mudos(alvos),
-        parcial=bool(_clusters_mudos(alvos)) or any(a.get("tipo") == "host" and not a.get("fatos") for a in _da_rodada(alvos)),
+        nao_se_aplica=_nao_se_aplica(alvos, papeis, ferramentas, cobrados, logins),
+        logins=logins or {"servidores": [], "nos": [], "clusters": []}, clusters_mudos=_clusters_mudos(alvos),
+        parcial=bool(_clusters_mudos(alvos)) or any(a.get("tipo") == "host" and not a.get("fatos") for a in _da_rodada(alvos))
+        or bool(logins and (logins["nos"] or logins["clusters"] or any(not lido["lido"] for _, lido in logins["servidores"]))),
         html={"saude": saude_por_sistema(alvos, ctx["aceites"], corte["juntar_online"], medidas_por_stack(alvos)),
               "outros": _outros_papeis(alvos), "faixa_de_resposta": _faixa_de_resposta(alvos), "balanco": balanco,
               "aceites": _aceites_novo(ctx["aceites"]) or '<p class="bl-mini">Nenhum risco aceito.</p>',
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_parte_invasao.py tests/test_texto_do_invasor.py`
Esperado: PASSA (`27 passed`)

---

### Task 9: o quadro no Início, no PDF e no celular

**Arquivos:**
- Alterar: `assets/report-template/template_v3.html`
- Teste: `tests/test_folhas.py`

**Depende de:** Task 8

A grade passa a ter 15 colunas quando a parte existe, para os cinco quadros caberem numa linha. Com 60, os espaços entre elas estouravam a largura em 1280 px. O `:where` tira o peso das regras: sem ele, elas venceriam as de celular.

- [x] **Step 1: escrever o teste que falha**

Aplique em `tests/test_folhas.py`:

````diff
--- a/tests/test_folhas.py
+++ b/tests/test_folhas.py
@@ -144,9 +144,22 @@
     assert "não terminou" in motivo and os.listdir(tmp_path) == []
 
 
+def com_logins(*ferramentas):
+    r = relatorio_com_hosts(relatorio_grande())
+    return {**r, "opcoes": {"dias_de_logins": 7}, "alvos": r["alvos"] + list(ferramentas)}
+
+
+def test_o_inicio_com_todos_os_quadros_cabe_numa_folha(tmp_path):
+    dom, _ = medir(com_logins(), tmp_path)
+
+    primeira = dom.split('id="folhas"')[1].split('class="pt-n"')[0]
+    assert all(f"rl-t-{parte}" in primeira for parte in ("fazer", "sistemas", "invasao", "seguranca", "registro"))
+
+
+@pytest.mark.parametrize("ferramentas", [(), (FERRAMENTA,)], ids=["sem-ferramenta", "com-ferramenta"])
 @pytest.mark.parametrize("largura", [390, 1280, 1920])
-def test_sem_rolagem_lateral(largura, tmp_path):
-    (tmp_path / "relatorio.html").write_text(br.render_html_v3(relatorio_com_hosts(relatorio_grande())), encoding="utf-8")
+def test_sem_rolagem_lateral(largura, ferramentas, tmp_path):
+    (tmp_path / "relatorio.html").write_text(br.render_html_v3(com_logins(*ferramentas), TRILHA), encoding="utf-8")
     (tmp_path / "moldura.html").write_text(
         f'<iframe id="i" src="relatorio.html" style="width:{largura}px;height:900px;border:0"></iframe><script>onload=()=>{{'
         "const d=i.contentDocument.documentElement;document.title=`${d.scrollWidth} ${d.clientWidth}`}</script>", encoding="utf-8")
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_folhas.py`
Esperado: FALHA, porque o Início passa para duas folhas (`1 failed, 39 passed`)

- [x] **Step 3: escrever o código**

Aplique em `assets/report-template/template_v3.html`:

````diff
--- a/assets/report-template/template_v3.html
+++ b/assets/report-template/template_v3.html
@@ -1126,7 +1126,7 @@
 .rl-tl{box-sizing:border-box;grid-column:span 3;display:flex;flex-direction:column;min-height:130px;padding:16px 18px;border-radius:16px;color:var(--tinta);text-decoration:none;font-size:13px;line-height:1.35}.rl-tl:not(.rl-t-sistemas){background:var(--campo)}
 .rl-tl .rl-th{display:flex;align-items:center;font-weight:600;font-size:14.5px}.rl-de{color:var(--fraco)}.rl-tl>b{font:700 36px/1.1 var(--disp);letter-spacing:-.025em;margin-top:8px}
 .rl-tl.rl-t-fazer{grid-column:span 5;grid-row:span 2;background:var(--rl-agir);color:#fff}.rl-tl.rl-calmo{background:var(--rl-ok)}.rl-t-fazer .rl-th{font:700 26px/1.1 var(--disp)}
-.rl-t-sistemas{grid-column:span 7;color:#fff}.rl-tl.rl-t-cair{background:var(--rl-capa);color:#f3f3f4}.rl-t-maquinas{grid-column:span 4}.rl-grade:has(.rl-t-ferramentas) :is(.rl-t-dados,.rl-t-cair,.rl-t-seguranca){grid-column:span 4}.rl-grade:has(.rl-t-ferramentas) :is(.rl-t-ferramentas,.rl-t-registro){grid-column:span 6}
+.rl-t-sistemas{grid-column:span 7;color:#fff}.rl-tl.rl-t-cair{background:var(--rl-capa);color:#f3f3f4}.rl-t-maquinas{grid-column:span 4}.rl-grade:where(:has(.rl-t-ferramentas)) :where(.rl-t-dados,.rl-t-cair,.rl-t-seguranca){grid-column:span 4}.rl-grade:where(:has(.rl-t-ferramentas)) :where(.rl-t-ferramentas,.rl-t-registro){grid-column:span 6}.rl-grade:where(:has(.rl-t-invasao)){grid-template-columns:repeat(15,minmax(0,1fr))}.rl-grade:where(:has(.rl-t-invasao)) .rl-tl{grid-column:span 3}.rl-grade:where(:has(.rl-t-invasao)) .rl-t-fazer{grid-column:span 6}.rl-grade:where(:has(.rl-t-invasao)) .rl-t-sistemas{grid-column:span 9}.rl-grade:where(:has(.rl-t-invasao)) .rl-t-maquinas{grid-column:span 5}.rl-grade:where(:has(.rl-t-invasao)) .rl-t-sites{grid-column:span 4}.rl-grade:where(:has(.rl-t-invasao):has(.rl-t-ferramentas)) :is(.rl-t-dados,.rl-t-cair,.rl-t-invasao,.rl-t-seguranca,.rl-t-ferramentas,.rl-t-registro){grid-column:span 5}
 .rl-t-fazer .rl-de,.rl-t-sistemas .rl-de,.rl-t-cair .rl-de{color:#ffffffd0}
 .rl-ln{display:flex;gap:14px;align-items:center;margin-top:14px;font-weight:600;font-size:16px}.rl-ln>b{flex:none;width:36px;height:36px;border-radius:11px;background:#fff;color:var(--rl-agir);display:grid;place-items:center;font:700 19px/1 var(--disp)}.rl-ln small{display:block;font-weight:400;font-size:13px}
 .rl-ver{color:inherit;font-weight:600;text-decoration:underline;text-underline-offset:3px;margin-top:auto;padding-top:10px}
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_folhas.py`
Esperado: PASSA (`40 passed`)

---

### Task 10: os textos da skill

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
@@ -481,7 +481,7 @@
 caminho do menu em `comando`.
 
 Use `dimensoes`, `fatos` e `achados` de cada alvo. O que estiver em `nao_coletado` **precisa
-aparecer no resumo**, em poucas palavras: relatório com buraco explícito é honesto; relatório que cala é mentira. A exceção é o aviso de uso
+aparecer no resumo**, em poucas palavras, e também o servidor com `fatos.logins.lido` falso: relatório com buraco explícito é honesto; relatório que cala é mentira. A exceção é o aviso de uso
 por nó quando todas as máquinas foram medidas: ele nasce antes da medida e o relatório o omite.
 `resumo`, `fortes`, `fracos`, `recomendacoes` e `analise` passam por redação antes de sair no relatório.
 
@@ -506,9 +506,11 @@
    "nenhum"; sem medida de acessos ou com a consulta de erros falhando, "sem dado".
 6. **Filas e bancos:** filas, bancos, cache e busca, com os problemas deles.
 7. **Se cair:** os pontos únicos de falha.
-8. **Segurança:** todas as regras `SEC_*`.
-9. **Ferramentas:** o que você viu em cada ferramenta citada, a leitura que sustenta e o que ajustar.
-10. **Registro:** riscos aceitos, com vencidos em destaque, o que falta declarar e as partes que não se aplicam.
+8. **Invasão:** quem tentou entrar nos servidores por SSH em 7 dias. Só vira problema a possível invasão e o
+   servidor atacado que aceita senha; o resto é uma frase. Servidor sem a prova da leitura aparece como não verificado.
+9. **Segurança:** todas as regras `SEC_*`.
+10. **Ferramentas:** o que você viu em cada ferramenta citada, a leitura que sustenta e o que ajustar.
+11. **Registro:** riscos aceitos, com vencidos em destaque, o que falta declarar e as partes que não se aplicam.
 
 Parte sem nada na rodada sai do menu e é citada no Registro. Parte que existe e não respondeu fica, como
 "não medido" e com o motivo, nunca zero.
@@ -560,6 +562,12 @@
 - Aceite no `alvos.toml` vale para todos os alvos daquele arquivo; o do `config.toml`
   (versionado, revisado em PR) vence quando os dois existem.
 - **Exija motivo.** Aceite sem justificativa é achado escondido.
+- **Possível invasão (`entrada_suspeita`)** fica aberta em toda auditoria até o dono dizer "era eu" ou "já tratei",
+  mesmo que o registro do servidor já não a mostre. Pergunte via `AskUserQuestion`, com o endereço e o horário na
+  pergunta. O aceite exige `--objeto` (copie do `report.json`), é definitivo e vale só para aquela entrada. Antes de
+  gravar, avise que o endereço ficará escrito no `config.toml`, que pode ir para o git. Apagar as pastas das
+  rodadas antigas apaga também a pendência: diga isso se o dono pedir para limpá-las. O mesmo vale
+  para trocar o nome do servidor no `alvos.toml`, e apagar o aceite depois não traz a pendência de volta.
 
 ## Modo configurar
 
@@ -589,7 +597,7 @@
 medidos, sem média entre alvos: **70%** serviços online, **20%** estabilidade (serviços com mais de uma
 réplica) e **10%** boas práticas (média de segurança e higiene).
 
-- **Tetos:** até **59** com serviço ou nó fora do ar; até **79** com problema alto, crítico ou serviço
+- **Tetos:** até **59** com serviço ou nó fora do ar, ou possível invasão em aberto; até **79** com problema alto, crítico ou serviço
   parcial. Alerta não tem teto. Valem depois dos aceites: vencido volta a contar, e aceite em `OPS_NODE_DOWN`
   não tira o teto.
 - **Faixas:** **80 ou mais** Bom · **60 a 79** Atenção · **abaixo de 60** Crítico. O veredito é fixo por faixa.
@@ -658,8 +666,10 @@
 - **SSH só para alvo `host` declarado.** A skill entra com a identidade SSH de quem audita (nos
   servidores do dono, `root`) e roda só os comandos e moldes de `references/host/linux.toml` e de `references/produtos-host/`, com cada vaga validada. A
   restrição é da skill, não do servidor, e o `report.json` registra isso em `fatos.acesso` (a ficha
-  do HTML ganha o texto na parte C). Sem `sudo`, sem escrita, sem log, sem conteúdo de arquivo de
-  configuração (o único arquivo lido é `/etc/os-release`, para o nome do sistema; a pasta de backup declarada é só listada). Host novo só entra
+  do HTML ganha o texto na parte C). Sem `sudo`, sem escrita, sem conteúdo de arquivo de
+  configuração (o único arquivo lido é `/etc/os-release`, para o nome do sistema; a pasta de backup declarada é só listada).
+  O único registro lido é o de entradas do SSH, de 7 dias: ficam contagem, endereço, horário e a conta de quem entrou. A
+  linha bruta e o nome de usuário tentado, que é texto do atacante, nunca são gravados. `sshd -T` diz se o servidor aceita senha. Host novo só entra
   se for declarado.
 - **Portas em escuta** servem só à descoberta: o relatório não traz lista de portas, só o achado de
   banco ou cache declarado escutando em todas as interfaces (`SEC_BIND_ALL_INTERFACES`), que não prova
````

Aplique em `references/what-to-collect.md`:

````diff
--- a/references/what-to-collect.md
+++ b/references/what-to-collect.md
@@ -26,7 +26,11 @@
 Lido com os comandos de `references/host/linux.toml`: usuário (`id -un`), kernel, sistema, disco
 (maior uso entre sistemas de arquivos reais), memória (MemAvailable), carga de 5 min por CPU, tempo
 desde o boot, e — para a descoberta e a comparação — serviços do systemd, portas em escuta com o
-processo e containers locais. Nunca: linha de comando, pid, ambiente, arquivo de configuração, log.
+processo e containers locais. Nunca: linha de comando, pid, ambiente, arquivo de configuração.
+
+Do registro do SSH, 7 dias: tentativas, endereços, horário e a conta de quem entrou, em `fatos.logins` e nos achados
+`entrada_suspeita` (5 senhas erradas e uma certa em até 1 hora, do mesmo endereço) e `senha_sob_ataque`. A leitura só
+vale se a entrada da própria auditoria estiver no registro. Nunca: a linha bruta nem o nome de usuário tentado.
 
 ## Componentes de um alvo `host`
 
````

Aplique em `references/commands-allowlist.md`:

````diff
--- a/references/commands-allowlist.md
+++ b/references/commands-allowlist.md
@@ -89,6 +89,9 @@
 o runner recusa qualquer outro antes do subprocesso. O texto passa pelo shell de login do servidor, e
 por isso o catálogo proíbe `;`, `|`, `&`, `$`, crase, `<`, `>`, `%` e quebra de linha.
 
+A leitura do registro de entradas acrescenta `-o ControlMaster=no -o ControlPath=none`: ela precisa de uma conexão
+nova, porque é a entrada dela no registro que prova que a leitura funcionou.
+
 ## Moldes e vagas (alvo host)
 
 Além dos comandos literais, `references/host/linux.toml` tem a tabela `[molde]`, e cada catálogo de
````

- [x] **Step 2: rodar os testes que leem esses textos**

Rode: `python3 -m pytest -q $(grep -lE 'SKILL.md|allowlist.md' tests/*.py)`
Esperado: PASSA

---

### Task 11: conferir numa rodada real e publicar

**Arquivos:**
- Teste: `tests/`, a suíte inteira
- No repositório: `CHANGELOG.md`

**Depende de:** Tasks 1 a 10

- [x] **Step 1: rodar a suíte completa**

Rode: `python3 -m pytest -q tests`
Esperado: tudo passa (2897)

- [x] **Step 2: auditar de verdade, com a autorização do dono na hora**

Pergunte quais servidores ler. A saída vai para uma pasta temporária, nunca para o repositório:

````bash
RODADA="$(mktemp -d)/$(date +%Y-%m-%d_%H%M)"
python3 scripts/collect.py --infra "<alvos.toml do dono>" --projeto "<config.toml do dono>" \
  --out "$RODADA" --at "$(date -Iseconds)" --confirmar <nomes autorizados>
python3 scripts/build_report.py --dir "$RODADA" --formato html+pdf
````

Esperado: cada servidor autorizado com `fatos.logins.lido` verdadeiro. Olhe a parte "Invasão" e o Início, no HTML e no PDF. Mostre ao dono: **só segue com o sim dele sobre o visual.**

- [x] **Step 3: levar para o repositório**

Na raiz do repositório:

````bash
find ~/.claude/skills/sw-infra-audit -name .venv -prune -o \( -name __pycache__ -o -name .pytest_cache \) -type d -exec rm -rf {} +
make sync SKILL=sw-infra-audit BUMP=minor
````

No `CHANGELOG.md`, em `## [Não publicado]` → `### Alterado`:

````markdown
- **sw-infra-audit 0.26.0** — parte nova "Invasão": quem tentou entrar nos servidores por SSH em 7 dias, se alguém pode ter conseguido e se o servidor aceita senha enquanto é atacado. Só cobra o que pede ação, com quem foi, o que aconteceu, o que pode acontecer, como resolver e como conferir. Possível invasão limita a nota a 59 e fica aberta até o dono resolver. Servidor cuja leitura não pôde ser provada aparece como não verificado, nunca como "tudo certo".
````

- [x] **Step 4: conferir a segurança**

Com os arquivos no stage, rode `make check`.
Esperado: nenhum achado. Confira também que nenhum `relatorio.html`, `relatorio.pdf` ou `report.json` está em `git diff --cached --name-only`. Commit e push só com o sim do dono.

## Ajustes durante a execução

Base da revisão final: `bb07bff80140c6a931f32d531710aebd020b530b` (a skill nessa versão, 0.25.0).

- **2026-12-31**: as tarefas 2 a 8 formam um bloco só. Entre a 4 e a 7, `test_toda_regra_nao_esperada_tem_rotulo_legivel` falha, porque a regra aponta para a parte `invasao`, que só nasce na 8.
- **2026-12-31**: juiz e code review, tudo corrigido na skill; os blocos acima mostram a versão de antes. Mudou: o Início sem nota manda agir; "O que fazer" não diz "nada a fazer" com leitura parcial; senha só é "resolvida" com a confirmação; data de início anterior à janela é ignorada; registro curto avisa da entrada sem a hora anterior; a máquina é reconhecida mesmo sem a prova; o quadro diz "no que foi lido"; "formato inesperado" só quando nenhuma linha é conhecida; refazer a rodada na mesma pasta não apaga a pendência; linhas descartadas pelo servidor contam como leitura parcial.
- **2026-12-31**: o topo do Início sem nota espremia o texto ao lado no PDF, defeito antigo que a frase nova mostrou. Corrigido, com teste.
- **2026-12-31**: a suíte tem 2917 testes. `test_quatro_mb_em_menos_de_cinco_segundos[jwt]` passou do limite de tempo com a máquina ocupada, também na versão original, sem estas mudanças.
- **2026-12-31**: rodada real autorizada nos quatro servidores: todos lidos com a prova e com os 7 dias. Mostrou um quadro sozinho na linha do Início em rodada só de servidores; corrigido, com teste. A suíte tem 2918 testes. O visual foi aprovado pelo dono.
