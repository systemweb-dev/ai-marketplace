"""Deixa a fala em português do Brasil antes da voz: siglas, valores, porcentagens e termos."""
from __future__ import annotations

import re

UNIDADES = ['zero', 'um', 'dois', 'três', 'quatro', 'cinco', 'seis', 'sete', 'oito', 'nove', 'dez', 'onze',
            'doze', 'treze', 'catorze', 'quinze', 'dezesseis', 'dezessete', 'dezoito', 'dezenove']
DEZENAS = ['', '', 'vinte', 'trinta', 'quarenta', 'cinquenta', 'sessenta', 'setenta', 'oitenta', 'noventa']
CENTENAS = ['', 'cento', 'duzentos', 'trezentos', 'quatrocentos', 'quinhentos', 'seiscentos', 'setecentos',
            'oitocentos', 'novecentos']
LETRAS = dict(zip('ABCDEFGHIJKLMNOPQRSTUVWXYZ',
                  ['a', 'bê', 'cê', 'dê', 'é', 'efe', 'gê', 'agá', 'i', 'jota', 'cá', 'ele', 'eme', 'ene', 'ó',
                   'pê', 'quê', 'erre', 'esse', 'tê', 'u', 'vê', 'dáblio', 'xis', 'ípsilon', 'zê']))
SIGLAS_PALAVRA = {'PIX', 'CEP'}
SIGLAS = {'CNPJ', 'CPF', 'URL', 'PDF', 'API', 'HTML', 'CSV', 'SMS', 'ID', 'RG', 'NF', 'NFE', 'UF', 'QR', 'TI',
          'ERP', 'CRM', 'SQL', 'XML', 'IA', 'UI', 'UX', 'USB', 'OS', 'CNH', 'IE', 'DDD'}
_ATAQUE = r'(?:[BCDFGPTV]R|[BCFGP]L|CH|LH|NH|[BCDFGHJKLMNPQRSTVWXYZ])?'
_CODA = '[LMNRSXZCPTKBDG]'
_SILABAVEL = re.compile(rf'^(?:{_ATAQUE}[AEIOU]{_CODA}?)+(?:({_CODA})\1)?$')
ROMANOS = {r: i for i, r in enumerate(['', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI', 'XII',
                                        'XIII', 'XIV', 'XV', 'XVI', 'XVII', 'XVIII', 'XIX', 'XX']) if r}
TERMOS = {'dashboard': 'déchbord', 'upload': 'âploud', 'download': 'dáunloud', 'feedback': 'fídbéque',
          'software': 'sóftuer', 'deploy': 'diplói', 'login': 'lóguin', 'e-mail': 'i-mêil', 'email': 'i-mêil'}


def extenso(n: int) -> str:
    if n < 20:
        return UNIDADES[n]
    if n < 100:
        d, u = divmod(n, 10)
        return DEZENAS[d] + ('' if u == 0 else ' e ' + UNIDADES[u])
    if n == 100:
        return 'cem'
    if n < 1000:
        c, r = divmod(n, 100)
        return CENTENAS[c] + ('' if r == 0 else ' e ' + extenso(r))
    if n < 1_000_000:
        m, r = divmod(n, 1000)
        milhar = 'mil' if m == 1 else extenso(m) + ' mil'
        if r == 0:
            return milhar
        return milhar + (' e ' if r < 100 or r % 100 == 0 else ' ') + extenso(r)
    if n < 1_000_000_000:
        m, r = divmod(n, 1_000_000)
        milhao = 'um milhão' if m == 1 else extenso(m) + ' milhões'
        if r == 0:
            return milhao
        redondo = r < 100 or (r < 1000 and r % 100 == 0) or (r % 1000 == 0 and (r // 1000 < 100 or r // 1000 % 100 == 0))
        return milhao + (' e ' if redondo else ' ') + extenso(r)
    return str(n)


def _real(m: re.Match) -> str:
    reais = int(m.group(1).replace('.', ''))
    centavos = int((m.group(2) or '0').ljust(2, '0'))
    partes = []
    if reais or not centavos:
        de = ' de' if reais and reais % 1_000_000 == 0 else ''
        partes.append(f'{extenso(reais)}{de} {"real" if reais == 1 else "reais"}')
    if centavos:
        partes.append(f'{extenso(centavos)} {"centavo" if centavos == 1 else "centavos"}')
    return ' e '.join(partes)


def _porcento(m: re.Match) -> str:
    inteiro = extenso(int(m.group(1)))
    return f'{inteiro} vírgula {extenso(int(m.group(2)))} por cento' if m.group(2) else f'{inteiro} por cento'


def silabavel(palavra: str) -> bool:
    """Dá para dividir em sílabas do português (ataque + vogal + coda)? Então se lê como palavra."""
    return bool(_SILABAVEL.match(palavra))


def soletrar(sigla: str) -> str:
    return ' '.join(LETRAS[c] for c in sigla)


def _sigla_falada(s: str) -> tuple[str, str | None]:
    """Como a sigla é dita e a origem da troca (None quando fica igual)."""
    if s in SIGLAS_PALAVRA:
        return s, None
    if s in SIGLAS:
        return soletrar(s), 'lista'
    if silabavel(s):
        return s, None
    return soletrar(s), 'silaba'


def _romano(m: re.Match) -> str:
    n = ROMANOS.get(m.group(2))
    return f'{m.group(1)} {extenso(n)}' if n else m.group(0)


_MARCA = '\ue000'   # caractere de uso privado: não é letra, dígito nem pontuação para as regex abaixo
_BASE = 0xE100


def ler_glossario(texto: str) -> dict[str, str]:
    """Lê o pronuncia.yml linha a linha (sem yaml: NO, ON e 007 continuam texto)."""
    glossario = {}
    for n, linha in enumerate(texto.splitlines(), 1):
        limpa = linha.strip()
        if not limpa or limpa.startswith('#'):
            continue
        termo, sep, dito = limpa.partition(':')
        termo, dito = termo.strip(), dito.strip().strip('"\'')
        if not sep or not termo or not dito:
            raise ValueError(f'linha {n}: use "TERMO: como se fala"')
        glossario[termo] = dito
    return glossario


def analisar(texto: str, glossario: dict[str, str] | None = None) -> tuple[str, list[dict]]:
    """Texto como a voz deve falar e as trocas feitas, cada uma com a origem."""
    trocas: list[dict] = []
    guardados: list[str] = []

    def anotar(termo: str, dito: str, origem: str) -> None:
        troca = {'termo': termo, 'dito': dito, 'origem': origem}
        if troca not in trocas:
            trocas.append(troca)

    def guardar(termo: str, dito: str):
        def troca(m: re.Match) -> str:
            anotar(termo, dito, 'glossario')
            guardados.append(dito)
            return f'{_MARCA}{chr(_BASE + len(guardados) - 1)}{_MARCA}'
        return troca

    def sigla(m: re.Match) -> str:
        dito, origem = _sigla_falada(m.group(1))
        if origem:
            anotar(m.group(0), dito + m.group(2), origem)
        return dito + m.group(2)

    def termo_comum(dito: str):
        def troca(m: re.Match) -> str:
            anotar(m.group(0), dito + m.group(1), 'termo')
            return dito + m.group(1)
        return troca

    t = texto
    for termo in sorted(glossario or {}, key=len, reverse=True):
        t = re.sub(rf'(?<![\w-]){re.escape(termo)}(?![\w-])', guardar(termo, glossario[termo]), t)
    t = re.sub(r'R\$\s?(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{1,2})\b)?', _real, t)
    t = re.sub(r'(\d+)(?:,(\d+))?\s?%', _porcento, t)
    t = re.sub(r'\b((?i:capítulo|parte|fase))\s+([IVX]+)\b', _romano, t)
    t = re.sub(r'\b([A-Z]{2,5})(s?)\b', sigla, t)
    t = re.sub(r'\be/ou\b', 'e ou', t)
    t = re.sub(r'(?<![\w/.:])([^\W\d_]{2,})/([^\W\d_]{2,})(?![\w/])', r'\1 ou \2', t)
    t = t.replace(' & ', ' e ').replace('@', ' arroba ')
    for termo, dito in TERMOS.items():
        t = re.sub(rf'\b{re.escape(termo)}(s?)\b', termo_comum(dito), t, flags=re.IGNORECASE)
    t = re.sub(rf'{_MARCA}(.){_MARCA}', lambda m: guardados[ord(m.group(1)) - _BASE], t)
    return t, trocas


def falada(texto: str, glossario: dict[str, str] | None = None) -> str:
    return analisar(texto, glossario)[0]


_CANDIDATOS = re.compile(
    r'(?<![\w-])(?:[A-Z]{2,}-\w+|\w+-[A-Z]{2,})(?![\w-])'      # hífen junto de sigla: NF-e
    r'|(?<![\w-])[A-Z]{2,}s?(?![\w-])'                          # caixa alta: ZQX, PDFs, OK
    r'|\b[a-zà-ú]+[A-Z]\w*\b|\b[A-Z][a-zà-ú]+[A-Z]\w*\b'         # maiúscula no meio: iPainel, WhatsApp
    r'|\b(?=\w*\d)(?=\w*[A-Za-z])\w+\b')                         # letra e dígito juntos: B2B
_INGLES = re.compile(rf'\b(?:{"|".join(map(re.escape, TERMOS))})s?\b', re.IGNORECASE)


def candidatos(texto: str, glossario: dict[str, str]) -> list[str]:
    """Termos das falas que podem sair errados e ainda não estão no glossário, na ordem em que aparecem."""
    achados = sorted([(m.start(), m.group(0)) for m in _CANDIDATOS.finditer(texto)] +
                     [(m.start(), m.group(0)) for m in _INGLES.finditer(texto)])
    vistos: list[str] = []
    for _, termo in achados:
        if termo not in glossario and termo not in vistos:
            vistos.append(termo)
    return vistos
