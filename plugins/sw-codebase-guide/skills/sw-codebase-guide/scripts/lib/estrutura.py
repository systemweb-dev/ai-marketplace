"""A estrutura do projeto: aplicações, camadas, ligações, papel, fichas e padrões.

Função pura do inventário. Nada de disco: é o que deixa o número ser conferido sem
rodar o emissor, como o resto do `julgamento`. Os limiares estão aqui, com nome, e
foram conferidos em 3 projetos reais (spike da v0.17.0).
"""
from collections import Counter, defaultdict
from pathlib import PurePosixPath

from lib.judge import eh_teste
from lib.resolution import taxa
from lib.tree import eh_codigo

ABRE_FRACAO = 0.30     # pasta com mais disto da aplicação...
ABRE_MIN = 12          # ...e mais arquivos que isto...
ABRE_NIVEIS = 3        # ...é aberta nas subpastas, até este nível
MIN_CAMADA = 3         # subpasta aberta menor que isto junta em `(outros)`
CORACAO = 0.15         # recebe de 15% dos arquivos que importam algo: coração
PISO = 0.70            # abaixo disto a linguagem não tem ligação afirmada
TETO_FICHAS = 10
TETO_MATRIZ = 12         # pastas na tabela de quem usa quem; acima disso ela não cabe na A4
ENTRADAS_POR_PASTA = 3   # portas de entrada que o agente explica, por pasta
MIN_PADRAO = 5
MIN_PREFIXO = 2
# pasta de configuração tem muitos arquivos do mesmo tipo, mas isso não é padrão de código
SEM_PADRAO = frozenset({'config'})
TIPOS_DE_ENTRADA = frozenset({'rota', 'job', 'comando', 'agendado'})
DO_GRAFO = {'php': 'php', 'python': 'python', 'javascript': 'js',
            'typescript': 'js', 'vue': 'js'}


def _aplicacoes(inv: dict) -> list:
    raizes = sorted({s['caminho'] for s in inv.get('stacks') or []},
                    key=lambda r: (r.count('/'), r))
    apps = []
    for r in raizes:
        if r != '.' and any(a != '.' and r.startswith(a + '/') for a in apps):
            continue        # manifesto aninhado fica na aplicação de cima
        apps.append(r)
    return apps or ['.']


def _app_de(caminho: str, apps: list):
    for a in apps:
        if a != '.' and caminho.startswith(a + '/'):
            return a
    return '.' if '.' in apps else None


def _camadas(itens: list, total: int, nivel: int = 1, prefixo: str = '') -> dict:
    saida, grupos = {}, defaultdict(list)
    for partes, c in itens:
        grupos[None if len(partes) == 1 else partes[0]].append((partes[1:], c))
    for pasta, membros in grupos.items():
        if pasta is None:
            for _, c in membros:
                saida[c] = (prefixo + '(soltos)') if prefixo else '(raiz)'
            continue
        nome = prefixo + pasta
        # Corrente de pasta única (`app/Site/...`): desce sem gastar nível. Sem isto,
        # um `app/` com uma subpasta só nunca abria (medido no spike: 51% numa camada).
        while (all(len(p) > 1 for p, _ in membros)
               and len({p[0] for p, _ in membros}) == 1):
            nome += '/' + membros[0][0][0]
            membros = [(p[1:], c) for p, c in membros]
        sub = {p[0] for p, _ in membros if len(p) > 1}
        if (nivel < ABRE_NIVEIS and len(membros) > ABRE_MIN
                and len(membros) > ABRE_FRACAO * total and len(sub) > 1):
            filhos = _camadas(membros, total, nivel + 1, nome + '/')
            # Subpasta com menos de MIN_CAMADA arquivos vira `<pasta>/(outros)`: sem
            # isto, um frontend com 15 pastinhas de componente dava 24 a 28 camadas.
            tamanho = Counter(filhos.values())
            for c, k in filhos.items():
                saida[c] = (nome + '/(outros)') if tamanho[k] < MIN_CAMADA else k
        else:
            for _, c in membros:
                saida[c] = nome
    return saida


def _lacunas(inv: dict) -> tuple:
    lacunas, fracas = [], set()
    for ling, c in sorted(((inv.get('imports') or {}).get('resolucao') or {}).items()):
        resolvidos, denominador = taxa(c)
        if denominador and resolvidos / denominador < PISO:
            fracas.add(ling)
            lacunas.append({'linguagem': ling, 'motivo': (
                f'{round(100 * resolvidos / denominador)}% dos imports resolvidos, abaixo '
                f'de {round(100 * PISO)}%: ligações e fichas desta linguagem não são afirmadas')})
    return lacunas, fracas


def _padroes(arquivos: dict) -> list:
    saida = []

    def junta(pid, cs, evidencia, minimo=MIN_PADRAO):
        if len(cs) >= minimo:
            saida.append({'id': pid, 'n': len(cs), 'evidencia': evidencia,
                          'exemplos': sorted(cs)[:2]})

    por_base, por_tipo = defaultdict(list), defaultdict(list)
    for c, f in arquivos.items():
        if f.get('extends'):
            por_base[f['extends']].append(c)
        if f.get('tipo', 'arquivo') != 'arquivo':
            por_tipo[f['tipo']].append(c)
    for base, cs in sorted(por_base.items()):
        junta(f'heranca:{base}', cs, f'{len(cs)} classes herdam de {base}')
    for tipo, cs in sorted(por_tipo.items()):
        if tipo in SEM_PADRAO:
            continue
        junta(f'tipo:{tipo}', cs, f'{len(cs)} arquivos do tipo {tipo}')
    junta('estatico', [c for c, f in arquivos.items() if f.get('so_estaticos')],
          f'{sum(1 for f in arquivos.values() if f.get("so_estaticos"))} classes só com '
          f'métodos estáticos')
    for letra, tipo in (('I', 'interface'), ('T', 'trait')):
        cs = [c for c, f in arquivos.items() if f.get('tipo') == tipo
              and PurePosixPath(c).stem[:1] == letra and PurePosixPath(c).stem[1:2].isupper()]
        junta(f'prefixo:{letra}', cs, f'{len(cs)} {tipo}s com o prefixo {letra}', MIN_PREFIXO)
    return sorted(saida, key=lambda p: (-p['n'], p['id']))


def camadas_da_matriz(app: dict, teto: int = TETO_MATRIZ) -> tuple[list, list]:
    """(as pastas da tabela, as que ficaram de fora). Fica quem tem mais ligações,
    na ordem da aplicação; `fora` não entra porque não tem ligação nenhuma."""
    peso = Counter()
    for a, b, n in app['ligacoes']:
        peso[a] += n
        peso[b] += n
    nomes = [c['nome'] for c in app['camadas'] if c['papel'] != 'fora']
    ficam = set(sorted(nomes, key=lambda x: (-peso[x], x))[:teto])
    return [n for n in nomes if n in ficam], [n for n in nomes if n not in ficam]


def calcular(inv: dict) -> dict:
    ling = {a['caminho']: DO_GRAFO.get(a['linguagem']) for a in inv.get('arvore', [])}
    codigo = sorted(a['caminho'] for a in inv.get('arvore', [])
                    if not a.get('gerado') and eh_codigo(a['linguagem'])
                    and not eh_teste(a['caminho']))
    apps = _aplicacoes(inv)
    por_app, fora_de_app = defaultdict(list), []
    for c in codigo:
        a = _app_de(c, apps)
        (por_app[a] if a else fora_de_app).append(c)
    camada = {}
    for a, cs in por_app.items():
        rel = [(PurePosixPath(c if a == '.' else c[len(a) + 1:]).parts, c) for c in cs]
        for c, nome in _camadas(rel, len(cs)).items():
            camada[c] = nome if a == '.' else f'{a}/{nome}'

    lacunas, fracas = _lacunas(inv)
    arestas = sorted({(x['de'], x['para'])
                      for x in (inv.get('imports') or {}).get('arestas', [])
                      if x['de'] in camada and x['para'] in camada and x['de'] != x['para']
                      and ling.get(x['de']) not in fracas})
    portas = defaultdict(Counter)
    for s in inv.get('superficie') or []:
        if s['tipo'] in TIPOS_DE_ENTRADA and s['caminho'] in camada:
            portas[camada[s['caminho']]][s['tipo']] += 1

    aplicacoes = []
    for a in sorted(por_app):
        membros = set(por_app[a])
        doapp = [(d, p) for d, p in arestas if d in membros and p in membros]
        importadores = {d for d, _ in doapp}
        pares, origens = Counter(), defaultdict(set)
        for d, p in doapp:
            if camada[d] != camada[p]:
                pares[(camada[d], camada[p])] += 1
                origens[camada[p]].add(d)
        nomes = sorted({camada[c] for c in membros})
        contagem = Counter(camada[c] for c in membros)
        usa = {x for x, _ in pares}
        lista = []
        for n in nomes:
            if portas[n]:
                papel = 'entrada'
            elif n not in usa and n not in origens:
                papel = 'fora'
            elif n not in origens:
                papel = 'entrada'
            elif importadores and len(origens[n]) >= CORACAO * len(importadores):
                papel = 'coracao'
            else:
                papel = 'meio'
            lista.append({
                'nome': n, 'arquivos': contagem[n], 'papel': papel,
                'usada_por': len(origens[n]),
                'usa': sorted(([b, q] for (x, b), q in pares.items() if x == n),
                              key=lambda i: (-i[1], i[0])),
                'quem': sorted(([x, q] for (x, b), q in pares.items() if b == n),
                               key=lambda i: (-i[1], i[0])),
                'portas': dict(sorted(portas[n].items())),
            })
        aplicacoes.append({
            'raiz': a, 'camadas': lista,
            'ligacoes': sorted(([x, b, q] for (x, b), q in pares.items()),
                               key=lambda i: (-i[2], i[0], i[1])),
            'ciclos': sorted([x, b] for (x, b) in pares if x < b and (b, x) in pares),
        })

    dependentes = defaultdict(set)
    for d, p in arestas:
        dependentes[p].add(d)
    top = sorted(dependentes, key=lambda c: (-len(dependentes[c]), c))[:TETO_FICHAS]
    perigo = [p['caminho'] for p in (inv.get('julgamento') or {}).get('perigo', [])
              if p['caminho'] in camada and ling.get(p['caminho']) not in fracas]
    fichas = [{
        'caminho': c, 'camada': camada[c], 'usada_por': len(dependentes[c]),
        'por_camada': [[k, q] for k, q in sorted(
            Counter(camada[o] for o in dependentes[c]).items(), key=lambda i: (-i[1], i[0]))],
        'usa': sorted(p for d, p in arestas if d == c),
    } for c in dict.fromkeys(top + perigo)]

    padroes = _padroes(inv.get('arquivos') or {})
    return {'aplicacoes': aplicacoes, 'camada_de': dict(sorted(camada.items())),
            'fora_de_aplicacao': fora_de_app, 'lacunas': lacunas, 'fichas': fichas,
            'padroes': padroes, 'explicar': _explicar(inv, camada, arestas, fichas, padroes)}


def _explicar(inv: dict, camada: dict, arestas, fichas: list, padroes: list) -> list:
    """Os arquivos que o agente explica: classes centrais, mapa de perigo, exemplos de
    padrão e as portas de entrada que mais importam, até ENTRADAS_POR_PASTA por pasta.
    O resto fica com a frase calculada. Explicar todos custou ~3 s por arquivo, e
    passava de 15 min num projeto de 350 arquivos (medido na v0.17.0)."""
    arquivos = inv.get('arquivos') or {}
    usa = Counter(d for d, _ in arestas)
    portas = defaultdict(list)
    for s in inv.get('superficie') or []:
        if s['tipo'] in TIPOS_DE_ENTRADA and s['caminho'] in arquivos:
            portas[camada.get(s['caminho'])].append(s['caminho'])
    entradas = {c for cs in portas.values()
                for c in sorted(cs, key=lambda c: (-usa[c], c))[:ENTRADAS_POR_PASTA]}
    perigo = {p['caminho'] for p in (inv.get('julgamento') or {}).get('perigo', [])}
    exemplos = {x for p in padroes for x in p['exemplos']}
    return sorted(({f['caminho'] for f in fichas} | perigo | exemplos | entradas) & set(arquivos))
