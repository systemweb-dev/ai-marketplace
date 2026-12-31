"""Leitura e validação do alvos.toml — o arquivo que fica FORA do repositório.

Validação apertada de propósito: campo com erro de digitação (`metrica_url`) que passasse mudo
viraria "a skill não coleta métricas e não diz por quê". Tipo que o plano 1 ainda não implementa
é recusado aqui, com mensagem clara, em vez de chegar quebrado no coletor.
"""
import os
import re
import stat
import tomllib
from pathlib import Path
from urllib.parse import urlparse

from lib import keys
from lib.vagas import pasta_valida

OBRIGATORIOS = {
    "docker": ("context",),
    "http": ("url",),
    "host": ("ssh_destino",),
    "ferramenta": ("url", "olhar"),
}
OPCIONAIS = {
    "docker": ("metricas_url", "logs_url", "logs_memoria_mb", "rotulos"),
    "http": (),
    "host": ("porta", "metricas_url", "acesso_restrito"),
    "ferramenta": ("chave_env", "chave_modo", "chave_cabecalho", "usuario", "max_leituras"),
}
# Como a chave de uma ferramenta viaja: token no cabeçalho padrão, usuário e senha, ou cabeçalho próprio.
CHAVE_MODOS = ("bearer", "basic", "cabecalho")
# Os recusados mudariam o destino ou o corpo do pedido, ou repetiriam o que os outros modos já fazem.
CABECALHO_DE_CHAVE = re.compile(r"(?!(?:host|cookie|authorization|content-length|transfer-encoding|connection)$)"
                                r"[a-z0-9-]{1,64}", re.IGNORECASE)
# `usuario@host`, os DOIS lados começando por letra ou número. Sem a âncora no primeiro caractere,
# `-Jevil@host` passaria e viraria OPÇÃO do ssh — comando na máquina de quem audita. `fullmatch`,
# não `$`: `$` casa antes de um "\n" no fim.
DESTINO = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*@[A-Za-z0-9][A-Za-z0-9._-]*")
COMUNS = ("nome", "tipo", "componente")
# o que um [[alvo.componente]] pode declarar. A senha nunca vem aqui: `senha_env` guarda o
# NOME da chave no keys.env (ou da variável de ambiente) onde ela mora.
COMPONENTE_PERMITE = ("nome", "papel", "admin_url", "metricas_url", "senha_env",
                      "usuario", "produto", "portas", "origem",
                      "leitura", "backup_pasta", "backup_max_dias")
# Como a skill lê um componente de host. `senha` só funciona onde o catálogo do produto tem cliente
# com senha (MariaDB e MySQL): quem confere é o `configurar.py leitura` e o adaptador de produto.
LEITURAS = ("socket", "senha", "container", "nenhum")
# De onde veio o componente descoberto — chave de comparação entre rodadas. O texto vem do servidor
# (nome de unit, container ou processo), por isso o alfabeto é fechado: aspas, `\`, `[` ou quebra de
# linha injetariam TOML quando a skill grava o arquivo.
ORIGEM = re.compile(r"(unidade|container|processo):[A-Za-z0-9][A-Za-z0-9._@:-]{0,127}")
NOME_VALIDO = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")
ESQUEMAS = ("http", "https")


class AlvoInvalido(Exception):
    """Alvo que a skill se recusa a usar."""


def _checar_host(caminho, nome, bruto):
    destino = bruto.get("ssh_destino")
    if isinstance(destino, str) and ":" in destino:
        raise AlvoInvalido(f"{caminho.name}: alvo {nome!r}: ssh_destino não leva porta "
                           f"(`usuario@host:2222` o ssh não entende); declare `porta = 2222`")
    if not isinstance(destino, str) or not DESTINO.fullmatch(destino):
        raise AlvoInvalido(f"{caminho.name}: alvo {nome!r}: ssh_destino precisa ser usuario@host, "
                           f"os dois lados começando por letra ou número")
    porta = bruto.get("porta")
    if porta is not None and (type(porta) is not int or not 1 <= porta <= 65535):
        raise AlvoInvalido(f"{caminho.name}: alvo {nome!r}: porta precisa ser inteiro de 1 a 65535")
    restrito = bruto.get("acesso_restrito")
    if restrito is not None and type(restrito) is not bool:
        raise AlvoInvalido(f"{caminho.name}: alvo {nome!r}: acesso_restrito é true ou false")


def _checar_url(nome, campo, valor):
    partes = urlparse(str(valor))
    # A credencial embutida é checada ANTES de tudo, e nenhuma mensagem daqui repete o valor
    # cru: colar a string de conexão AMQP (`amqp://usuario:senha@host`) no lugar da admin_url é
    # o erro mais natural, e a checagem de esquema, que vinha primeiro, imprimia a URL inteira —
    # senha no terminal e na transcrição do agente.
    if "@" in partes.netloc:
        # Recusar aqui, e não na coleta: na coleta o valor cru já teria sido copiado para o
        # componente, e o componente vira report.json, HTML e PDF. A mensagem NÃO repete o
        # valor — imprimir a URL recusada colocaria a senha no terminal e no log.
        raise AlvoInvalido(
            f"alvo {nome!r}: {campo} traz credencial embutida na URL (`usuario:senha@`). "
            f"Tire-a de lá e declare `senha_env` com o NOME da chave do keys.env que "
            f"guarda a senha")
    if partes.scheme not in ESQUEMAS or not partes.hostname:
        raise AlvoInvalido(f"alvo {nome!r}: {campo} precisa ser http(s) com host — {valor!r} não é")
    try:                          # porta fora da faixa é erro de configuração, não de coleta
        partes.port
    except ValueError as erro:
        raise AlvoInvalido(f"alvo {nome!r}: porta inválida em {campo} — {erro}") from erro


def _checar_ferramenta(caminho, nome, bruto):
    def recusar(motivo):
        raise AlvoInvalido(f"{caminho.name}: ferramenta {nome!r}: {motivo}")

    if "?" in bruto["url"] or "#" in bruto["url"]:
        recusar("url é só a base, sem `?` nem `#`")
    if not isinstance(bruto["olhar"], str):
        recusar("olhar é um texto dizendo o que a IA deve procurar")
    if bruto.get("componente"):
        recusar("não tem componente; declare outro [[alvo]]")
    chave, modo = bruto.get("chave_env"), bruto.get("chave_modo")
    if bool(chave) != bool(modo):
        recusar("chave_env e chave_modo só valem juntos")
    if chave and not (isinstance(chave, str) and keys.NOME.fullmatch(chave)):
        # Sem repetir o valor: o erro natural é colar o próprio token aqui.
        recusar("chave_env precisa ser o NOME da chave no keys.env (maiúsculas, dígitos e _)")
    if modo and modo not in CHAVE_MODOS:
        recusar(f"chave_modo precisa ser um de: {', '.join(CHAVE_MODOS)}")
    for campo, do_modo in (("usuario", "basic"), ("chave_cabecalho", "cabecalho")):
        if modo == do_modo and not bruto.get(campo):
            recusar(f'chave_modo = "{do_modo}" exige {campo}')
        if modo != do_modo and campo in bruto:
            recusar(f'{campo} só vale com chave_modo = "{do_modo}"')
    if modo == "cabecalho" and not CABECALHO_DE_CHAVE.fullmatch(str(bruto["chave_cabecalho"])):
        recusar("chave_cabecalho aceita só letras, dígitos e hífen, e não pode ser um cabeçalho "
                "reservado como Host, Cookie ou Authorization")
    maximo = bruto.get("max_leituras", 50)
    if type(maximo) is not int or not 1 <= maximo <= 500:
        recusar("max_leituras precisa ser inteiro de 1 a 500")


SO_DE_HOST = ("origem", "leitura", "backup_pasta", "backup_max_dias")


def _checar_componentes(caminho, nome_do_alvo, brutos, tipo=None):
    """Valida os blocos `[[alvo.componente]]`.

    O papel declarado aqui vence o que a imagem sugere — quando um serviço chamado `worker`
    é na verdade um broker, quem sabe disso é o dono. Campo desconhecido é erro, como em todo
    o resto deste arquivo.
    """
    from lib.papel import PAPEIS

    if not isinstance(brutos, list) or not all(isinstance(c, dict) for c in brutos):
        raise AlvoInvalido(f"{caminho.name}: os componentes de {nome_do_alvo!r} são blocos "
                           f"[[alvo.componente]] (lista de tabelas)")
    saida, vistos = [], set()
    for bruto in brutos:
        desconhecidos = sorted(set(bruto) - set(COMPONENTE_PERMITE))
        if desconhecidos:
            raise AlvoInvalido(f"{caminho.name}: componente de {nome_do_alvo!r} tem campo que "
                               f"não existe: {', '.join(desconhecidos)}. Permitidos: "
                               f"{', '.join(COMPONENTE_PERMITE)}")
        nome = bruto.get("nome")
        if not isinstance(nome, str) or not NOME_VALIDO.fullmatch(nome):
            raise AlvoInvalido(f"{caminho.name}: componente de {nome_do_alvo!r} sem nome válido "
                               f"({nome!r})")
        de_host = [campo for campo in SO_DE_HOST if campo in bruto]
        if de_host and tipo != "host":
            raise AlvoInvalido(f"{caminho.name}: componente {nome!r} de {nome_do_alvo!r} ({tipo}): "
                               f"{', '.join(de_host)} só vale em alvo host")
        if nome.casefold() in vistos:
            raise AlvoInvalido(f"{caminho.name}: o componente {nome!r} de {nome_do_alvo!r} "
                               f"aparece duas vezes")
        vistos.add(nome.casefold())
        papel = bruto.get("papel")
        if papel is not None and papel not in PAPEIS:
            raise AlvoInvalido(f"{caminho.name}: componente {nome!r} tem papel {papel!r}; "
                               f"os papéis são {', '.join(PAPEIS)}")
        produto = bruto.get("produto")
        if produto is not None:
            from lib.produtos import carregar as carregar_produtos
            if produto not in {p["nome"] for p in carregar_produtos()}:
                raise AlvoInvalido(f"{caminho.name}: componente {nome!r} de {nome_do_alvo!r} tem "
                                   f"produto {produto!r}, que não está em references/produtos.toml")
        origem = bruto.get("origem")
        if origem is not None and (not isinstance(origem, str) or not ORIGEM.fullmatch(origem)):
            raise AlvoInvalido(f"{caminho.name}: componente {nome!r} de {nome_do_alvo!r} tem "
                               f"origem fora do formato unidade:|container:|processo:<nome>")
        portas = bruto.get("portas")
        if portas is not None and (not isinstance(portas, list) or not all(
                type(p) is int and 1 <= p <= 65535 for p in portas)):
            raise AlvoInvalido(f"{caminho.name}: componente {nome!r} de {nome_do_alvo!r}: portas "
                               f"é lista de inteiros de 1 a 65535")
        leitura = bruto.get("leitura")
        if leitura is not None and leitura not in LEITURAS:
            raise AlvoInvalido(f"{caminho.name}: componente {nome!r} de {nome_do_alvo!r}: leitura "
                               f"precisa ser uma de: {', '.join(LEITURAS)}")
        if leitura == "senha" and not (bruto.get("usuario") and bruto.get("senha_env")):
            raise AlvoInvalido(f"{caminho.name}: componente {nome!r} de {nome_do_alvo!r}: "
                               f'leitura = "senha" exige usuario e senha_env')
        pasta = bruto.get("backup_pasta")
        if pasta is not None and not pasta_valida(pasta):
            raise AlvoInvalido(f"{caminho.name}: componente {nome!r} de {nome_do_alvo!r}: "
                               f"backup_pasta precisa ser caminho absoluto só com letras, números, "
                               f"ponto, hífen, sublinhado e barra, sem `..`")
        dias = bruto.get("backup_max_dias")
        if dias is not None and (type(dias) is not int or not 1 <= dias <= 365):
            raise AlvoInvalido(f"{caminho.name}: componente {nome!r} de {nome_do_alvo!r}: "
                               f"backup_max_dias precisa ser inteiro de 1 a 365")
        if dias is not None and pasta is None:
            raise AlvoInvalido(f"{caminho.name}: componente {nome!r} de {nome_do_alvo!r}: "
                               f"backup_max_dias sem backup_pasta")
        for campo in ("admin_url", "metricas_url"):
            if bruto.get(campo):
                _checar_url(f"{nome_do_alvo}/{nome}", campo, bruto[campo])
        saida.append(dict(bruto))
    return saida


def ler(caminho):
    """Devolve (alvos, avisos). Arquivo ausente não é erro: é projeto ainda sem configurar."""
    caminho = Path(caminho)
    avisos = []
    if not caminho.exists():
        return [], [f"não encontrei {caminho} — rode `configurar.py migrar` para criar o primeiro"]

    modo = stat.S_IMODE(os.stat(caminho).st_mode)
    if modo & 0o077:
        avisos.append(f"permissão {oct(modo)} em {caminho.name}: outros usuários da máquina leem "
                      f"seus alvos. O recomendado é 600")

    try:
        with caminho.open("rb") as arquivo:
            dados = tomllib.load(arquivo)
    except tomllib.TOMLDecodeError as erro:
        raise AlvoInvalido(f"{caminho.name}: TOML inválido — {erro}") from erro
    except OSError as erro:
        raise AlvoInvalido(f"{caminho.name}: não consegui ler — {erro}") from erro

    brutos = dados.get("alvo", [])
    if not isinstance(brutos, list) or not all(isinstance(a, dict) for a in brutos):
        raise AlvoInvalido(f"{caminho.name}: cada alvo é um bloco [[alvo]] (lista de tabelas); "
                           f"[alvo.nome] não funciona")

    alvos, vistos = [], set()
    for bruto in brutos:
        nome = bruto.get("nome")
        if not isinstance(nome, str) or not NOME_VALIDO.fullmatch(nome):
            raise AlvoInvalido(f"{caminho.name}: nome de alvo inválido: {nome!r} — use letras, "
                               f"números, ponto, hífen ou sublinhado (o nome vira pasta e chave "
                               f"de histórico)")
        if nome.casefold() in vistos:
            raise AlvoInvalido(f"{caminho.name}: o alvo {nome!r} aparece duas vezes")
        vistos.add(nome.casefold())

        tipo = bruto.get("tipo")
        if tipo not in OBRIGATORIOS:
            extra = " (banco chega no plano 2)" if tipo in ("postgres", "mysql", "mariadb") else ""
            raise AlvoInvalido(f"{caminho.name}: alvo {nome!r} tem tipo {tipo!r}; os tipos desta "
                               f"versão são {', '.join(sorted(OBRIGATORIOS))}{extra}")

        permitidos = set(COMUNS) | set(OBRIGATORIOS[tipo]) | set(OPCIONAIS[tipo])
        desconhecidos = sorted(set(bruto) - permitidos)
        if desconhecidos:
            raise AlvoInvalido(f"{caminho.name}: alvo {nome!r} ({tipo}) tem campo que não existe: "
                               f"{', '.join(desconhecidos)}. Permitidos: {', '.join(sorted(permitidos))}")

        faltando = [campo for campo in OBRIGATORIOS[tipo] if not bruto.get(campo)]
        if faltando:
            raise AlvoInvalido(f"{caminho.name}: alvo {nome!r} ({tipo}) sem {', '.join(faltando)}")

        for campo in ("url", "metricas_url", "logs_url"):
            if bruto.get(campo):
                _checar_url(nome, campo, bruto[campo])
        if "logs_memoria_mb" in bruto and not (type(bruto["logs_memoria_mb"]) is int and bruto["logs_memoria_mb"] > 0):
            raise AlvoInvalido(f"{nome}: `logs_memoria_mb` é o limite de memória do Loki em MB, um número inteiro como 2048")
        if tipo == "host":
            _checar_host(caminho, nome, bruto)
        if tipo == "ferramenta":
            _checar_ferramenta(caminho, nome, bruto)

        rotulos = bruto.get("rotulos", {})
        if not isinstance(rotulos, dict) or not all(isinstance(v, str) for v in rotulos.values()):
            raise AlvoInvalido(f"{caminho.name}: alvo {nome!r}: rotulos é uma tabela "
                               f"stack = \"Nome do sistema\"")

        registro = dict(bruto)
        registro["componente"] = _checar_componentes(caminho, nome,
                                                     registro.pop("componente", []), tipo)
        alvos.append(registro)
    return alvos, avisos


def selecionar(alvos, escolhidos):
    """Filtra pelos nomes do arquivo do projeto, **na ordem em que ele declarou**.

    Lista vazia = todos. Nome inexistente é erro: silenciar viraria auditoria incompleta sem aviso.
    """
    if not escolhidos:
        return list(alvos)
    por_nome = {a["nome"]: a for a in alvos}
    faltando = [nome for nome in escolhidos if nome not in por_nome]
    if faltando:
        raise AlvoInvalido(f"alvo(s) {', '.join(faltando)} não existem no alvos.toml")
    return [por_nome[nome] for nome in escolhidos]
