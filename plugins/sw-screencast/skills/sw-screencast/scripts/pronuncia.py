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
VOGAIS = set('AEIOU')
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


def _sigla(m: re.Match) -> str:
    s = m.group(0)
    if s in SIGLAS_PALAVRA or (s not in SIGLAS and VOGAIS & set(s)):
        return s
    return ' '.join(LETRAS[c] for c in s)


def _romano(m: re.Match) -> str:
    n = ROMANOS.get(m.group(2))
    return f'{m.group(1)} {extenso(n)}' if n else m.group(0)


def falada(texto: str) -> str:
    t = re.sub(r'R\$\s?(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{1,2})\b)?', _real, texto)
    t = re.sub(r'(\d+)(?:,(\d+))?\s?%', _porcento, t)
    t = re.sub(r'\b((?i:capítulo|parte|fase))\s+([IVX]+)\b', _romano, t)
    t = re.sub(r'\b[A-Z]{2,5}\b', _sigla, t)
    t = re.sub(r'\be/ou\b', 'e ou', t)
    t = re.sub(r'(?<![\w/.:])([^\W\d_]{2,})/([^\W\d_]{2,})(?![\w/])', r'\1 ou \2', t)
    t = t.replace(' & ', ' e ').replace('@', ' arroba ')
    for termo, dito in TERMOS.items():
        t = re.sub(rf'\b{re.escape(termo)}(s?)\b', dito + r'\1', t, flags=re.IGNORECASE)
    return t
