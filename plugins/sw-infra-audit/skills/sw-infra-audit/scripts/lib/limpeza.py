"""Tira segredo da resposta de uma ferramenta antes de a IA ler.

É heurística: pega os formatos comuns e não garante os desconhecidos. A proteção principal é a
chave só de leitura. Recebe sempre a resposta INTEIRA, e quem chama corta depois: cortar antes
partiria um segredo ao meio e o pedaço não casaria com padrão nenhum.

Não reaproveita `redact.scrub_text`, feito para frases curtas: num corpo de 4 MB o custo dele é
quadrático. Aqui toda repetição que pode falhar tem limite.
"""
import json
import re
from itertools import groupby

# C0, C1, separadores e invisíveis: mexem no terminal, quebram linha onde a marca não alcança ou
# escondem do dono um texto que a IA lê.
_CONTROLES = {c: None for c in (*range(0x20), *range(0x7F, 0xA0), *range(0x200B, 0x2010), *range(0x2028, 0x202F),
                                *range(0x2060, 0x2070), 0xFEFF, *range(0xE0000, 0xE0080)) if c not in (0x09, 0x0A)}

_NOMES = ("password", "passwords", "passwd", "passphrase", "senha", "secret", "secrets", "token", "authorization",
          "cookie", "cookies", "credential", "credentials", "apikey", "privatekey", "accesskey")
_CHAVES = {(a, b) for a in ("api", "private", "access") for b in ("key", "keys")}
# Dizem que tipo de segredo foi achado, ou se a busca está ligada; o valor não é segredo.
_SOBRE_SEGREDO = re.compile(r"secret[ _-]?(?:scanning|type)", re.I)
_EM_TEXTO = (r"(?:password|passwd|passphrase|senha|secrets?|token|credentials?|[_-](?:pass|pwd)"
             r"|(?:api|private|access|secret)[_-]?key)")

_PEM = re.compile(r"-----BEGIN [A-Z ]{0,30}PRIVATE KEY-----.*?(?:-----END [A-Z ]{0,30}-----|\Z)", re.S)
# Num log, o JSON costuma vir como texto, com barra antes da aspa: uma por camada, dobrando a cada uma.
_ASPA = r"\\{0,7}[\"']?"
# Valor entre aspas vai até a aspa da MESMA camada, ou até o fim da linha quando ela não fecha.
_ENTRE_ASPAS = (r"(\\{1,7})\"[^\n]*?(?:(?<!\\)\2\"|$)|\"(?:\\.|[^\"\\\n])*(?:\"|$)|'(?:\\.|[^'\\\n])*(?:'|$)")
_OUTRO_CAMPO = rf"[ \t]{{0,3}}{_ASPA}[\w.-]{{1,40}}{_ASPA}[ \t]{{0,3}}[:=]"
_PADROES = (
    (re.compile(rf"(\b(?:authorization|(?:set-)?cookie){_ASPA}[ \t]{{0,3}}[:=][ \t]{{0,3}}).+", re.I), r"\1***"),
    # Depois de `:` a senha pode ter espaço e vírgula, e acaba no campo seguinte; depois de `=` ela acaba no espaço ou no `&` da URL.
    (re.compile(rf"({_EM_TEXTO}{_ASPA}[ \t]{{0,3}}:[ \t]{{0,3}})(?:{_ENTRE_ASPAS}|(?:[^,\n]|,(?!{_OUTRO_CAMPO}))+)", re.I | re.M), r"\1***"),
    (re.compile(rf"({_EM_TEXTO}{_ASPA}[ \t]{{0,3}}=[ \t]{{0,3}})(?:{_ENTRE_ASPAS}|[^\s&]+)", re.I | re.M), r"\1***"),
    (re.compile(rf"(--{_EM_TEXTO}[ \t]{{1,3}})[^\s-]\S*", re.I), r"\1***"),
    (re.compile(r"\b(Bearer|Basic)\s{1,3}[\w.~+/=-]{16,}", re.I), r"\1 ***"),
    (re.compile(r"\beyJ[\w-]{8,500}\.[\w.-]+|\beyJrIjoi[\w+/=-]{20,}"), "***"),
    (re.compile(r"(hooks\.slack\.com/services/)[\w/-]+"), r"\1***"),
    (re.compile(r"(?<![\w.-])([\w.-]{1,64}:)[^\s@]{1,128}(?=@tcp\()"), r"\1***"),
    (re.compile(r"(?:gh[pousr]_|github_pat_|glpat-|gls?[ac]_|xox[abprs]-|sk_live_|AIza)[\w-]{10,}|AKIA[0-9A-Z]{16}"), "***"),
    # Só número depois do `:` é porta, e aí o `@` adiante é do caminho.
    (re.compile(r"(://[^/\s@:\"'<>]{0,128}:)(?!\d{1,5}(?:[/?#\s\"',]|$))[^\s\"'<>]{1,128}@"), r"\1***@"),
)


def _e_segredo(nome):
    """`apiKey`, `api_key` e `private-key` são segredo; `key` sozinho e `monkey` não."""
    separado = re.sub(r"([a-z0-9])([A-Z])|([A-Z])([A-Z][a-z])", r"\1\3 \2\4", nome)
    palavras = [p.rstrip("0123456789") for p in re.findall(r"[a-z0-9]+", _SOBRE_SEGREDO.sub(" ", separado).lower())]
    if len(palavras) > 1 and palavras[-1] in ("pass", "pwd"):
        return True
    return any(p.endswith(_NOMES) for p in palavras) or any(p in _CHAVES for p in zip(palavras, palavras[1:]))


def _no(valor, ocultar):
    if isinstance(valor, str):
        return texto(valor, ocultar)
    if isinstance(valor, list):
        return [_no(v, ocultar) for v in valor]
    if not isinstance(valor, dict):       # número também pode ser a chave da ferramenta, repetida
        return valor if ocultar(str(valor)) == str(valor) else "***"
    minusculos = {k.lower(): v for k, v in valor.items()}
    rotulos = [minusculos.get("name"), minusculos.get("key")]
    par_secreto = any(isinstance(r, str) and _e_segredo(r) for r in rotulos)
    saida = {}
    for nome, v in valor.items():
        secreto = _e_segredo(nome) or (par_secreto and nome.lower() == "value")
        # true, false e null dizem se há segredo, não qual é
        esconder = secreto and v is not None and not isinstance(v, bool)
        saida[ocultar(nome)] = "***" if esconder else _no(v, ocultar)
    return saida


def _por_padrao(cru):
    for padrao, troca in _PADROES:
        cru = padrao.sub(troca, cru)
    return cru


def _parece_json(linha):
    return len(linha) > 8 and linha.lstrip()[:1] in ("{", "[")


def texto(cru, ocultar):
    """`cru` sem segredo. JSON é limpo pela estrutura, inteiro ou uma linha por vez; o resto, por padrão."""
    if _parece_json(cru):
        try:
            return json.dumps(_no(json.loads(cru), ocultar), ensure_ascii=False)
        except (ValueError, RecursionError):
            pass                      # não é JSON, ou é fundo demais: cai no texto
    cru = _PEM.sub("***", ocultar(cru))
    if "\n" in cru:
        partes = []
        for json_por_linha, linhas in groupby(cru.split("\n"), _parece_json):
            partes += [texto(linha, ocultar) for linha in linhas] if json_por_linha else [_por_padrao("\n".join(linhas))]
        return "\n".join(partes)
    return _por_padrao(cru)


def limpar(corpo, ocultar):
    """O corpo sem segredo e sem caractere que engane o terminal. `ocultar` tira a chave da própria ferramenta."""
    limpo = texto(corpo.translate(_CONTROLES), ocultar).translate(_CONTROLES)
    return limpo.encode("utf-8", "replace").decode("utf-8")
