#!/usr/bin/env python3
"""Transforma o inventário e a interpretação num documento que se lê e se manda.

Markdown versiona bem e lê mal de ponta a ponta: não dá hierarquia visual, não
dá quebra de página, e não carrega a etiqueta de confiança de um jeito que o olho
registre. Esta skill existe para quem acabou de receber um projeto — a conversa
seguinte é com alguém, e Markdown não se imprime nem se manda.

**O HTML não é conversão do `guide.md`.** É um emissor irmão, sobre a mesma fonte:
converter perderia exatamente o que faz o documento ser lido em vez de folheado.

Self-contained de propósito: as três fontes vão em base64 e não há uma única
requisição de rede, então o PDF é gerado offline. A mecânica de impressão
(`@page`, `print-color-adjust`, `break-inside`) vem da `sw-infra-audit`, que já
resolveu o mesmo problema.

Sem Chromium na máquina, entrega o HTML e avisa: não é falha da skill.
"""
import argparse
import base64
import json
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import build
from lib import changes, knowledge, judge, page, questions, redact  # noqa: E402
from lib import scope as mod_scope  # noqa: E402

ASSETS = Path(__file__).resolve().parent.parent / 'assets'
ESTILOS = ('claro', 'escuro')
CHROMIUM = ('google-chrome', 'google-chrome-stable', 'chromium',
            'chromium-browser', 'chrome')

FONTES = [
    ('Figtree', 'figtree-latin.woff2', '400 700'),
    ('Bricolage Grotesque', 'bricolage-grotesque-latin.woff2', '600 800'),
    ('JetBrains Mono', 'jetbrains-mono-latin.woff2', '400 600'),
]


def achar_chromium():
    for nome in CHROMIUM:
        caminho = shutil.which(nome)
        if caminho:
            return caminho
    return None


def _fontes_embutidas() -> str:
    """As três fontes em base64. É o que faz o PDF sair sem rede."""
    regras = []
    for familia, arquivo, pesos in FONTES:
        caminho = ASSETS / arquivo
        if not caminho.exists():
            continue
        b64 = base64.b64encode(caminho.read_bytes()).decode('ascii')
        regras.append(
            f"@font-face{{font-family:'{familia}';font-style:normal;"
            f"font-weight:{pesos};font-display:swap;"
            f"src:url(data:font/woff2;base64,{b64}) format('woff2');}}")
    return '\n'.join(regras)


TETO_MANCHETE = 120     # acima disto não é manchete, é parágrafo


def _titulo_factual(codigo: int, nomes: list) -> str:
    return (f'Um projeto de {codigo} arquivos em '
            + (', '.join(nomes) if nomes else 'stack não reconhecida') + '.')


def _manchete(texto: str) -> str:
    """A primeira frase da narrativa, se couber numa manchete.

    Cortar só em `. ` não bastou: uma abertura real separava as orações com `:` e
    vírgula, e o `<h1>` saiu com 207 caracteres. Então o corte desce para a primeira
    oração — `:`, `;` ou travessão — e, se nem ela couber, devolve vazio e quem chama
    cai no título factual. Truncar no meio da ideia seria pior que não ter manchete.
    """
    frase = texto.split('. ')[0].strip().rstrip('.')
    if len(frase) <= TETO_MANCHETE:
        return frase + '.'
    for marca in (':', ';', ' — '):
        if marca in frase:
            oracao = frase.split(marca)[0].strip()
            if len(oracao) <= TETO_MANCHETE:
                return oracao + '.'
    return ''


def _titulo_da_aba(inv: dict) -> str:
    """O `<title>`, que é outra coisa que a manchete.

    A manchete é uma frase — é o que o agente escreveu sobre o que o sistema É —
    e como `<title>` ela virava uma aba de navegador ilegível e um nome de PDF
    pior ainda. A aba quer um NOME.
    """
    nome = inv.get('projeto')
    return f'{nome} — guia do projeto' if nome else 'Guia do projeto'


def titulo_do_documento(inv: dict, narrativa: list | None = None) -> str:
    """A manchete, que é também o `<title>` da aba.

    Sai da narrativa quando o agente escreveu uma: "um projeto de 630 arquivos em
    node" é verdadeiro e não diz nada. A primeira frase do bloco `o-que-e` é o que
    alguém escreveu sobre o que o sistema É.
    """
    arvore = inv.get('arvore') or []
    codigo = sum(1 for a in arvore if page.eh_codigo(a['linguagem']))
    nomes = sorted({s['stack'] for s in (inv.get('stacks') or [])})
    abertura = next((b for b in (narrativa or [])
                     if b.get('parte') == 'o-que-e'), None)
    if abertura:
        return _manchete(abertura['texto']) or _titulo_factual(codigo, nomes)
    return _titulo_factual(codigo, nomes)


def _abertura(inv: dict, narrativa: list | None = None) -> str:
    e = page.e
    arvore = inv.get('arvore') or []
    codigo = sum(1 for a in arvore if page.eh_codigo(a['linguagem']))
    ativos = len(arvore) - codigo
    retrato = inv.get('retrato') or {}
    escopo = inv.get('escopo') or {}
    stacks = inv.get('stacks') or []
    titulo = titulo_do_documento(inv, narrativa)

    numeros = [(codigo, 'arquivos de código')]
    if retrato.get('commits'):
        numeros.append((retrato['commits'], 'commits'))
    if stacks:
        numeros.append((len(stacks), 'stack' if len(stacks) == 1 else 'stacks'))
    if inv.get('ambiente'):
        numeros.append((sum(len(v) for v in inv['ambiente'].values()),
                        'variáveis de ambiente'))
    blocos_num = ''.join(f'<div><b>{e(n)}</b><span>{e(r)}</span></div>'
                         for n, r in numeros)

    recorte = ''
    dito = mod_scope.frase(escopo)
    if dito:
        rotulo, o_que, n = dito
        plural = '' if n == 1 else 's'
        recorte = (f'<p class="recorte"><b>Recorte:</b> este documento cobre {o_que} '
                   f'<code>{e(rotulo)}</code> ({n} arquivo{plural}), não o projeto '
                   f'inteiro.</p>')

    # mapa de leitura POR INTENÇÃO, não sumário: é o que orienta quem abre o
    # documento sem saber o que está procurando
    mapa = [
        ('Nunca viu este sistema?',
         'A abertura e <i>o que o sistema faz</i>: são as partes vindas de quem construiu.'),
        ('Vai decidir se pega o projeto?',
         'O <i>retrato</i>. Quatro números respondem se vale, e com que risco.'),
        ('Vai subir na sua máquina?',
         '<i>Variáveis de ambiente</i> e o que o projeto diz de si, nesta ordem.'),
        ('Vai conversar com quem conhece?',
         'As perguntas do fim. São a pauta.'),
    ]
    itens = ''.join(f'<li><b>{p}</b> {r}</li>' for p, r in mapa)

    legenda = ' · '.join(
        f'{page._tag(n)} {t}' for n, t in [
            ('fato', 'apurado pelo script'),
            ('declarado', 'escrito por quem construiu'),
            ('deducao', 'inferido, com a evidência ao lado'),
            ('lacuna', 'não consegui ver, e digo por quê')])

    ativos_txt = (f' e {ativos} de imagem, texto ou configuração' if ativos else '')
    return f'''<header class="abertura">
<p class="selo">Guia do projeto · gerado por leitura do código</p>
<h1>{e(titulo)}</h1>
<p class="lead">{codigo} arquivos de código{ativos_txt}, fora <code>vendor/</code>,
<code>node_modules/</code>, cache e gerados. Tudo que está escrito aqui carrega de onde veio.</p>
{recorte}
<div class="numeros">{blocos_num}</div>
<nav class="mapa"><p class="mapa-titulo">Por onde começar</p><ul>{itens}</ul></nav>
<p class="confianca">Cada bloco diz de onde veio: {legenda}.</p>
<p class="fonte">Nada aqui foi inventado: o que o código não respondeu está no fim, como pergunta.</p>
</header>'''


TETO_ARQUIVO = 200_000   # arquivo maior que isto não é embutido: o modal mostra só o aviso


def ler_codigo(raiz: Path, caminhos: list) -> dict:
    """O fonte de cada arquivo, já mascarado. É o render que lê, não o scan: o
    inventário nunca guarda a raiz nem o conteúdo."""
    saida = {}
    for c in caminhos:
        p = raiz / c
        try:
            if p.stat().st_size > TETO_ARQUIVO:
                continue
            texto, n = redact.mascarar_codigo(p.read_text('utf-8', 'replace'))
        except OSError:
            continue
        saida[c] = {'texto': texto, 'escondidos': n}
    return saida


def _json_no_html(dado) -> str:
    return json.dumps(dado, ensure_ascii=False).replace('</', '<\\/')


def dados_do_painel(inv: dict, explicacoes: dict) -> dict:
    est = inv.get('estrutura') or {}
    return {'camadas': {c['nome']: c for a in est.get('aplicacoes', []) for c in a['camadas']},
            'ligacoes': [l for a in est.get('aplicacoes', []) for l in a['ligacoes']],
            'ciclos': [c for a in est.get('aplicacoes', []) for c in a['ciclos']],
            'aplicacoes': [a['raiz'] for a in est.get('aplicacoes', [])],
            'por_app': {a['raiz']: {'camadas': [c['nome'] for c in a['camadas']],
                                    'ligacoes': a['ligacoes']} for a in est.get('aplicacoes', [])},
            'camada_de': est.get('camada_de') or {},
            'arestas': [[x['de'], x['para']] for x in (inv.get('imports') or {}).get('arestas', [])],
            'arquivos': inv.get('arquivos') or {},
            'superficie': {s['caminho']: s['tipo'] for s in inv.get('superficie') or []},
            'perigo': {p['caminho']: p for p in (inv.get('julgamento') or {}).get('perigo', [])},
            # mudanças no ano só existem para os arquivos do perigo; o resto não mostra o número
            'mudancas': {p['caminho']: p['mudancas']
                         for p in (inv.get('julgamento') or {}).get('perigo', [])},
            'explicacoes': explicacoes}


def construir(inv, afirmacoes, narrativa, estilo, respostas=None, anterior=None,
              explicacoes=None, codigo=None, para_impressao=False) -> str:
    """`para_impressao` monta a versão que vira PDF: sempre clara, com o detalhe técnico
    aberto (um `<details>` fechado não imprime o conteúdo) e sem o código embutido."""
    titulo = titulo_do_documento(inv, narrativa)
    explicacoes, codigo = explicacoes or {}, codigo or {}
    if para_impressao:
        estilo, codigo = 'claro', {}
    topo = ''.join(filter(None, [
        page.bloco_o_que_mudou(inv, anterior),
        page.bloco_o_que_e(narrativa),
        page.bloco_organizacao(inv, narrativa),
        page.bloco_conexoes(inv),
        page.bloco_padroes(inv, narrativa),
        page.bloco_fichas(inv),
        page.bloco_percurso(narrativa),
        page.bloco_orientacoes(narrativa),
        page.bloco_como_rodar(inv),
        page.bloco_lacunas(afirmacoes, questions.derivar(inv, judge.linguagens_confiaveis(inv))),
        page.bloco_falta_escrever(narrativa, build.PARTES_OBRIGATORIAS, build.TITULOS),
    ]))
    anexo = ''.join(filter(None, [
        page.bloco_retrato(inv), page.bloco_perigo(inv),
        page.bloco_afirmacoes(afirmacoes, 'o-que-faz', 'O que o sistema faz',
                              'O que mais o código disse sobre o produto.'),
        page.bloco_fatia(inv), page.bloco_onde_mora(inv), page.bloco_superficie(inv),
        page.bloco_muda_junto(inv), page.bloco_resolucao(inv), page.bloco_risco(inv),
        page.bloco_sem_alcance(inv), page.bloco_respondido(respostas or []),
        page.bloco_ambiente(inv),
        page.bloco_afirmacoes(afirmacoes, 'como-entrar', 'Como entrar',
                              'O que você precisa saber antes do primeiro comando.', classe='n2'),
        page.bloco_do_que_e_feito(inv), page.bloco_arquivos_maiores(inv),
    ]))
    css = (ASSETS / 'style.css').read_text('utf-8') + (ASSETS / 'painel.css').read_text('utf-8')
    js = (ASSETS / 'painel.js').read_text('utf-8')
    sumario = page.sumario(topo)
    return f'''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{page.e(_titulo_da_aba(inv))}</title>
<style>
{_fontes_embutidas()}
{css}
</style></head>
<body data-tema="{estilo}"><div class="casca">{sumario}<main class="doc">
{_abertura(inv, narrativa)}
{topo}
<details class="tecnico cx" id="detalhe"{' open' if para_impressao else ''}><summary>Detalhe técnico</summary><div class="grade">{anexo}</div></details>
</main><aside class="gaveta cx" hidden aria-live="polite"></aside></div>
<script type="application/json" id="dados-painel">{_json_no_html(dados_do_painel(inv, explicacoes))}</script>
<script type="application/json" id="codigo-json">{_json_no_html(codigo)}</script>
<script>{js}</script>
</body></html>
'''


def _ler_interpretacao(base: Path) -> tuple:
    """As afirmações e a narrativa. As guardas são do `build.py`: aqui a leitura
    é tolerante de propósito, porque o HTML é gerado DEPOIS dele — se o TOML fosse
    inválido, o `build.py` já teria parado e não haveria o que imprimir."""
    arquivo = base / 'interpretation.toml'
    if not arquivo.exists():
        return [], [], {}
    try:
        dados = tomllib.loads(arquivo.read_text('utf-8'))
    except tomllib.TOMLDecodeError as erro:
        print(f'interpretation.toml não é TOML válido: {erro}', file=sys.stderr)
        return [], [], {}
    narrativa = dados.get('narrativa', [])
    # a MESMA normalização do `build.py`: dois leitores do mesmo arquivo divergiram
    # uma vez, e a limpeza do rótulo do salto chegou só ao markdown
    for b in narrativa:
        if b.get('saltos'):
            b['saltos'] = [build.limpar_salto(s) for s in b['saltos']]
    return dados.get('afirmacao', []), narrativa, dados


def main() -> int:
    p = argparse.ArgumentParser(description='Gera o documento humano em HTML e PDF.')
    p.add_argument('--dir', required=True, help='o diretório com o inventory.json')
    p.add_argument('--estilo', default='claro',
                   help=f'o tema em que o painel abre: {" ou ".join(ESTILOS)}')
    p.add_argument('--raiz', default='.',
                   help='a raiz do projeto, para embutir o código (padrão: diretório atual)')
    p.add_argument('--pdf', action='store_true', help='gerar o PDF também')
    args = p.parse_args()

    if args.estilo not in ESTILOS:
        print(f'estilo desconhecido: {args.estilo} — use {" ou ".join(ESTILOS)}',
              file=sys.stderr)
        return 2

    base = Path(args.dir).resolve()
    inventario = base / 'inventory.json'
    if not inventario.exists():
        print(f'não achei {inventario} — rode scan.py antes', file=sys.stderr)
        return 2

    inv = json.loads(inventario.read_text('utf-8'))
    afirmacoes, narrativa, dados_toml = _ler_interpretacao(base)
    respostas = knowledge.envelhecidas(
        knowledge.ler(base),
        {c: {'ultima': d} for c, d in (inv.get('mudanca_por_arquivo') or {}).items()})
    destino = base / 'readme.html'
    explicacoes = {a['caminho']: {k: a[k] for k in ('faz', 'quando', 'cuidado')}
                   for a in dados_toml.get('arquivo', [])
                   if all(a.get(k) for k in ('caminho', 'faz', 'quando', 'cuidado'))}
    codigo = ler_codigo(Path(args.raiz).resolve(), sorted(inv.get('arquivos') or {}))
    if inv.get('arquivos') and not codigo:
        print(f'aviso: nenhum arquivo de código foi lido em {args.raiz} — o painel sai sem '
              f'o botão "Ver código". Rode da raiz do projeto ou passe --raiz.',
              file=sys.stderr)
    destino.write_text(construir(inv, afirmacoes, narrativa, args.estilo, respostas,
                                 changes.ler_anterior(base), explicacoes, codigo),
                       encoding='utf-8')
    print(destino)

    if not args.pdf:
        return 0

    navegador = achar_chromium()
    if not navegador:
        print('sem Chromium na máquina: o PDF não foi gerado, o HTML está pronto '
              'e abre em qualquer navegador')
        return 0

    pdf = base / 'readme.pdf'
    impressao = base / '.readme-impressao.html'
    impressao.write_text(construir(inv, afirmacoes, narrativa, 'claro', respostas,
                                   changes.ler_anterior(base), explicacoes,
                                   para_impressao=True), encoding='utf-8')
    try:
        subprocess.run([navegador, '--headless', '--disable-gpu', '--no-sandbox',
                        f'--print-to-pdf={pdf}', '--no-pdf-header-footer',
                        impressao.as_uri()], capture_output=True, timeout=180)
    except (subprocess.TimeoutExpired, OSError) as erro:
        print(f'o Chromium não terminou ({erro}): o HTML está pronto', file=sys.stderr)
        return 0
    finally:
        impressao.unlink(missing_ok=True)
    if pdf.exists():
        print(pdf)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
