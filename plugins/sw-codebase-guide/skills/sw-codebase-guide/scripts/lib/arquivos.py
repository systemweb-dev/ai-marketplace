"""O que dá para ler de cada arquivo de código sem parser: tipo, métodos, comentário.

Regex de propósito (o spec pede: sem parser). Erra para menos: o método que a regex
não vê some da lista, e nunca aparece método inventado. É esta ficha que o agente lê
para escrever o que cada arquivo faz, e que o painel mostra ao clicar no arquivo.
"""
import re
from pathlib import Path

from lib.judge import eh_teste
from lib.redact import redigir
from lib.tree import eh_codigo

SUFIXOS = (('Controller', 'controller'), ('Middleware', 'middleware'),
           ('Scheduler', 'agendado'), ('Service', 'service'),
           ('Repository', 'repositorio'), ('Helper', 'helper'), ('Enum', 'enum'),
           ('Rule', 'regra'), ('Job', 'job'), ('Command', 'comando'))
PASTAS = (('controllers', 'controller'), ('middleware', 'middleware'),
          ('scheduler', 'agendado'), ('services', 'service'),
          ('repository', 'repositorio'), ('repositories', 'repositorio'),
          ('helpers', 'helper'), ('enums', 'enum'), ('rules', 'regra'),
          ('models', 'model'), ('interface', 'interface'), ('interfaces', 'interface'),
          ('traits', 'trait'), ('jobs', 'job'), ('routes', 'rotas'),
          ('components', 'componente'), ('views', 'tela'), ('pages', 'tela'),
          ('stores', 'estado'), ('config', 'config'))
LIDAS = frozenset({'php', 'python', 'javascript', 'typescript', 'vue'})
TETO_DOC = 300

CLASSE_PHP = re.compile(
    r'^\s*(?:(?:abstract|final|readonly)\s+)*(?:class|interface|trait|enum)\s+\w+'
    r'(?:\s+extends\s+([\w\\]+))?(?:\s+implements\s+([\w\\,\s]+?))?\s*(?:\{|$)', re.M)
METODO_PHP = re.compile(
    r'^\s*(?:(?:abstract|final)\s+)*public\s+(static\s+)?function\s+(\w+)', re.M)
DOC_PHP = re.compile(
    r'/\*\*(.*?)\*/\s*(?:(?:abstract|final|readonly)\s+)*(?:class|interface|trait|enum)\s',
    re.S)
CLASSE_PY = re.compile(r'^class\s+\w+(?:\(([^)]*)\))?\s*:', re.M)
DOC_PY = re.compile(r'^class\s+\w+[^\n]*:\s*\n\s+(?:"""|\'\'\')(.*?)(?:"""|\'\'\')',
                    re.M | re.S)
METODO_PY = re.compile(r'^(?: {4})?def\s+([a-zA-Z]\w*)', re.M)
CLASSE_JS = re.compile(r'^\s*(?:export\s+(?:default\s+)?)?class\s+\w+(?:\s+extends\s+([\w.]+))?',
                       re.M)
METODO_JS = re.compile(
    r'^\s*(?:export\s+)?(?:async\s+)?function\s+(\w+)'
    r'|^\s*(?:export\s+)?const\s+(\w+)\s*=\s*(?:async\s*)?\(', re.M)


def _linha(texto: str, pos: int) -> int:
    return texto.count('\n', 0, pos) + 1


def _doc_limpo(bruto: str) -> str:
    linhas = [re.sub(r'^\s*\*\s?', '', l).strip() for l in bruto.splitlines()]
    # o comentário vai para o inventário e para o painel: passa pela mesma máscara do texto
    return redigir(' '.join(l for l in linhas if l and not l.startswith('@')))[:TETO_DOC]


def tipo_de(caminho: str) -> str:
    p = Path(caminho)
    for sufixo, tipo in SUFIXOS:
        if p.stem.endswith(sufixo) and p.stem != sufixo:
            return tipo
    for parte in reversed([x.lower() for x in p.parts[:-1]]):
        for pasta, tipo in PASTAS:
            if parte == pasta:
                return tipo
    return 'arquivo'


def ler_um(texto: str, linguagem: str) -> dict:
    f = {'metodos': [], 'doc': '', 'extends': '', 'implements': [], 'so_estaticos': False}
    if linguagem == 'php':
        if m := CLASSE_PHP.search(texto):
            f['extends'] = (m.group(1) or '').rsplit('\\', 1)[-1]
            f['implements'] = [x.strip().rsplit('\\', 1)[-1]
                               for x in (m.group(2) or '').split(',') if x.strip()]
        if d := DOC_PHP.search(texto):
            f['doc'] = _doc_limpo(d.group(1))
        achados = [(mm.group(2), _linha(texto, mm.start(2)), bool(mm.group(1)))
                   for mm in METODO_PHP.finditer(texto)]
        f['metodos'] = [[n, l] for n, l, _ in achados if n != '__construct']
        f['so_estaticos'] = bool(achados) and all(s for _, _, s in achados)
    elif linguagem == 'python':
        if (m := CLASSE_PY.search(texto)) and m.group(1):
            f['extends'] = m.group(1).split(',')[0].strip().rsplit('.', 1)[-1]
        if d := DOC_PY.search(texto):
            f['doc'] = redigir(' '.join(d.group(1).split()))[:TETO_DOC]
        f['metodos'] = [[mm.group(1), _linha(texto, mm.start(1))]
                        for mm in METODO_PY.finditer(texto)]
    else:
        if m := CLASSE_JS.search(texto):
            f['extends'] = (m.group(1) or '').rsplit('.', 1)[-1]
        f['metodos'] = [[mm.group(1) or mm.group(2), _linha(texto, mm.start())]
                        for mm in METODO_JS.finditer(texto)]
    return f


def ler(projeto, arvore: list) -> dict:
    fichas = {}
    for item in arvore:
        c = item['caminho']
        if item.get('gerado') or not eh_codigo(item['linguagem']) or eh_teste(c):
            continue
        ficha = {'tipo': tipo_de(c), 'metodos': [], 'doc': '', 'extends': '',
                 'implements': [], 'so_estaticos': False}
        if item['linguagem'] in LIDAS and not item.get('acima_do_teto'):
            try:
                texto = (Path(projeto) / c).read_text('utf-8', 'replace')
            except OSError:
                texto = ''
            ficha.update(ler_um(texto, item['linguagem']))
        fichas[c] = ficha
    return dict(sorted(fichas.items()))
