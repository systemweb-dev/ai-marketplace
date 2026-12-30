"""As chaves de acesso do dono, lidas de um arquivo só dele.

`~/.config/sw-infra-audit/keys.env`, uma linha `NOME=valor` por chave. Este módulo lê e acrescenta
NOMES; quem transforma valor em credencial é `lib/credencial.py`, o único que chama `ler()`.

Nenhuma mensagem daqui cita conteúdo de linha: o erro de formato diz o número da linha, porque a
linha malformada pode ser justamente a senha colada sem o `NOME=`.
"""
import os
import re
import stat
from pathlib import Path

CAMINHO = Path.home() / ".config" / "sw-infra-audit" / "keys.env"
ROTULO = "~/.config/sw-infra-audit/keys.env"   # o que vai em mensagem: sem o caminho do home
NOME = re.compile(r"[A-Z_][A-Z0-9_]{0,63}")


class Recusado(Exception):
    """O arquivo existe e não pode ser usado. A mensagem nunca cita o conteúdo."""


def _bruto():
    """Os bytes do arquivo, ou None quando ele não existe.

    A conferência é pelo descritor já aberto (`fstat`), antes de ler: conferir o caminho e abrir
    depois deixaria trocar o arquivo no intervalo. `O_NOFOLLOW` recusa atalho; `O_NONBLOCK` evita
    ficar preso num FIFO posto no lugar."""
    try:
        fd = os.open(CAMINHO, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    except OSError:
        raise Recusado(f"arquivo de chaves recusado: {ROTULO} é um atalho (symlink) ou não abre "
                       f"para leitura") from None
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise Recusado(f"arquivo de chaves recusado: {ROTULO} não é um arquivo comum")
        if info.st_uid != os.geteuid():
            raise Recusado(f"arquivo de chaves recusado: {ROTULO} pertence a outro usuário")
        if stat.S_IMODE(info.st_mode) & 0o077:
            raise Recusado(f"arquivo de chaves recusado: outros usuários da máquina conseguem ler "
                           f"{ROTULO} — rode `chmod 600 {ROTULO}`")
        with open(fd, "rb", closefd=False) as arquivo:
            return arquivo.read()
    finally:
        os.close(fd)


def _interpretar(bruto):
    """{nome: valor} de todas as linhas, inclusive as de valor vazio."""
    try:
        texto = bruto.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = None   # a exceção original carrega os bytes do arquivo: não pode virar contexto
    if texto is None:
        raise Recusado(f"arquivo de chaves recusado: {ROTULO} não é texto UTF-8")
    chaves = {}
    for numero, linha in enumerate(texto.split("\n"), 1):
        linha = linha.rstrip("\r")
        if not linha.strip() or linha.lstrip().startswith("#"):
            continue
        nome, igual, valor = linha.partition("=")
        nome = nome.strip()
        if not igual or not NOME.fullmatch(nome):
            raise Recusado(f"arquivo de chaves recusado: a linha {numero} de {ROTULO} não está no "
                           f"formato NOME=valor (NOME em maiúsculas, sem `export`)")
        if nome in chaves:
            raise Recusado(f"arquivo de chaves recusado: a linha {numero} de {ROTULO} repete um "
                           f"nome que já apareceu")
        chaves[nome] = valor
    return chaves


def ler():
    """{nome: valor} das chaves preenchidas. Arquivo ausente = nenhuma; valor vazio = ausente."""
    bruto = _bruto()
    return {} if bruto is None else {n: v for n, v in _interpretar(bruto).items() if v}


def nomes():
    """Todo nome escrito no arquivo, preenchido ou não."""
    bruto = _bruto()
    return set() if bruto is None else set(_interpretar(bruto))


def acrescentar(novos):
    """Cria o arquivo (600) se não existe e acrescenta `NOME=` para cada nome ainda não escrito.

    Nunca altera linha existente. Devolve os nomes acrescentados. A criação é `O_EXCL` com o modo
    já no `open`: criar e dar `chmod` depois deixaria o arquivo aberto por um instante. A pasta é
    fechada (700) mesmo quando já existia: numa pasta aberta, outro usuário apagaria o arquivo e
    a rodada cairia para o ambiente sem aviso."""
    for nome in novos:
        if not NOME.fullmatch(nome):
            raise ValueError(f"{nome!r} não serve de nome de chave (maiúsculas, dígitos e _)")
    bruto = _bruto()
    escritos = set() if bruto is None else set(_interpretar(bruto))
    faltam = [n for n in dict.fromkeys(novos) if n not in escritos]
    if bruto is not None and not faltam:
        return []
    try:
        CAMINHO.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        CAMINHO.parent.chmod(0o700)
        if bruto is None:
            fd = os.open(CAMINHO, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
            inicio = ("# Chaves de acesso da sw-infra-audit. Uma por linha: NOME=valor, sem espaço "
                      "em volta do sinal de igual\n"
                      "# Este arquivo é só seu (permissão 600). Nunca o copie para um projeto.\n")
        else:
            fd = os.open(CAMINHO, os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW)
            inicio = "" if not bruto or bruto.endswith(b"\n") else "\n"
    except OSError as erro:   # sem o caminho real: a mensagem do sistema traria a pasta do usuário
        raise Recusado(f"não consegui gravar em {ROTULO} ({erro.strerror})") from None
    with open(fd, "w", encoding="utf-8") as arquivo:
        arquivo.write(inicio + "".join(f"{nome}=\n" for nome in faltam))
    return faltam
