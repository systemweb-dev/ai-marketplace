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
# sob ataque forte o journald joga linhas fora, e avisa dentro da unidade
DESCARTE = re.compile(r"^\S+ \S+ systemd-journald\[\d+\]: Suppressed \d+ messages from ", re.MULTILINE)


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


def formato_conhecido(linhas):
    return any(_endereco(linha.texto)[0] or CHAVE_RECUSADA.fullmatch(linha.texto) for linha in linhas)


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


def em_parte(lido):
    """Foi lido, mas não os 7 dias inteiros."""
    return lido["lido"] and bool(lido["desde"] or lido["descartou"])


def a_confirmar(lido):
    """Houve tentativa, e não se sabe se o servidor aceita senha."""
    return lido["lido"] and lido["aceita_senha"] == "nao_sei" and lido["tentativas"] > 0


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
