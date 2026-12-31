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
