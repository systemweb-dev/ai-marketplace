"""Os blocos do documento humano, e o HTML deles.

É um EMISSOR, irmão do `build.py`: as duas saídas vêm do mesmo `inventory.json`
e da mesma `interpretation.toml`, e nenhuma delas é conversão da outra. O HTML
não nasce do Markdown de propósito — hierarquia de três níveis, barras, cartões e
etiqueta de confiança não cabem em Markdown, e converter perderia exatamente o que
faz o documento ser lido em vez de folheado.

**O desenho foi decidido vendo, não descrevendo** (mockup aprovado em 07/10), e
cada peça resolve um problema de leitura medido ali:

- **três níveis de bloco** (`n1` espinha · `n2` decide · `n3` apoio) — antes todo
  bloco era uma caixa igual com um título minúsculo em cinza, e o olho não tinha
  onde pousar primeiro;
- **uma pergunta sob cada título** — o rótulo nomeia, a pergunta orienta. "Quem
  mais depende disto" vira útil quando vem seguido de *o que quebra se você mudar
  uma coluna*;
- **legenda dos níveis de confiança** — a etiqueta era a coisa menor da página,
  sendo o dispositivo mais importante dela;
- **mapa de leitura por intenção**, não sumário — *vai mexer? vai estimar? vai
  conversar com quem conhece?*

Nenhum valor de segredo passa por aqui: o inventário já carrega só as CHAVES do
ambiente, extraídas na origem.
"""
import html as _html
import re

from lib import changes
from lib import judge as _judge
from lib import questions as _questions
from lib.estrutura import camadas_da_matriz
from lib import resolution as _resolution
from lib import trail as _trail
from lib.tree import ATIVOS, NAO_E_CODIGO, eh_codigo  # noqa: F401
from collections import Counter
from pathlib import Path

NIVEIS = {
    'fato': 'medido',
    'declarado': 'citado',
    'deducao': 'deduzido',
    'lacuna': 'não apurado',
}

# extensão que não é código: contá-las junto fazia "2.036 arquivos" se ler como
# dois mil arquivos de código, num projeto em que metade eram PNG e SVG


def e(t) -> str:
    """Escapa para HTML. Tudo que vem do projeto lido passa por aqui."""
    return _html.escape(str(t), quote=True)


def citacao(t) -> str:
    """Escapa e DEPOIS renderiza o negrito e o código do Markdown.

    O trecho literal vem de um `.md`, então `**single-tenant**` chegava cru à
    tela. Escapar primeiro é o que impede HTML da fonte virar HTML da página;
    renderizar depois é o que faz a citação se parecer com o que está escrito lá.
    """
    t = e(t)
    t = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', t)
    return re.sub(r'`([^`]+)`', r'<code>\1</code>', t)


def _tag(nivel: str) -> str:
    return f'<span class="tag" data-n="{nivel}">{NIVEIS.get(nivel, nivel)}</span>'


def _bloco(titulo, nivel_conf, pergunta, corpo, classe='n2', largo=False, rodape='',
           ident=''):
    largura = ' largo' if largo else ''
    etiqueta = f' {_tag(nivel_conf)}' if nivel_conf else ''
    sub = f'<p class="sub">{pergunta}</p>' if pergunta else ''
    pe = f'<p class="leg">{rodape}</p>' if rodape else ''
    ide = f' id="{ident}"' if ident else ''
    return (f'<section class="bloco{largura} {classe}"{ide}>'
            f'<h2>{titulo}{etiqueta}</h2>{sub}{corpo}{pe}</section>')


def _barras(itens, unidade=''):
    """Lista de (rótulo, valor), proporcional ao maior."""
    if not itens:
        return ''
    maior = max(v for _, v in itens) or 1
    linhas = ''.join(
        f'<li><span>{e(r)}</span><i style="--p:{round(v * 100 / maior)}"></i>'
        f'<b>{e(v)}{unidade}</b></li>' for r, v in itens)
    return f'<ul class="barras">{linhas}</ul>'


# ───────────────────────────── os blocos ─────────────────────────────

def bloco_retrato(inv: dict) -> str:
    r = inv.get('retrato') or {}
    arvore = inv.get('arvore') or []
    # A condição olha para a MEDIDA, não para a existência de lacuna: num monorepo o
    # retrato tem números e uma lacuna, que ali não é ausência e sim procedência — "a
    # soma de 4 sub-repositórios". Carimbar NÃO APURADO sobre seis autores e 782
    # commits medidos é o mesmo erro de sinal, na direção contrária.
    if r.get('autores') is None:
        # NUNCA zero no lugar de "não sei": `0 autores` se lê como "ninguém mexe
        # nisso", e `1` se lê como "uma pessoa só" — a diferença é todo o valor
        motivo = r.get('lacuna') or 'sem histórico'
        corpo = f'<p class="aviso">Não apurado: {e(motivo)}.</p>'
        return _bloco('Retrato do projeto', 'lacuna',
                      'Se vale pegar este projeto, e com quanto cuidado.',
                      corpo, classe='n1 retrato', largo=True,
                      rodape='Sem o histórico, o fator ônibus e a idade do código '
                             'ficam sem resposta. É pergunta para quem entregou o projeto.')

    # o retrato é do PROJETO, não da área — autores e commits já eram. O
    # percentual saía da árvore RECORTADA, e uma área sem teste virava
    # "0% é teste · mexer aqui não tem rede" num projeto com 44% de cobertura.
    # Quem decide o que é teste é o `judge`, e é UM lugar só: havia aqui uma
    # segunda definição byte a byte igual à dele. Duas cópias da mesma regra
    # divergem na primeira mudança, e aí o documento imprime um percentual que o
    # julgamento ao lado não reconhece.
    cobertura = _judge.cobertura_de_teste(inv) or {}
    testes, codigo_total = cobertura.get('testes', 0), cobertura.get('codigo', 0)
    pct = cobertura.get('pct', 0)
    cartoes = [
        (r['autores'], 'pessoa commitou' if r['autores'] == 1 else 'pessoas commitaram',
         f'{r["commits"]} commits. ' + (
             'Quem conhece este código é uma pessoa só: se ela não estiver '
             'disponível, não há segunda fonte.' if r['autores'] == 1 else
             'Há mais de uma fonte sobre como o código funciona.'), False),
        (f'{pct}%', 'é teste',
         f'{testes} dos {codigo_total} arquivos de código do projeto. ' + (
             'É um projeto com rede de segurança: mexer nele é menos arriscado do '
             'que o tamanho sugere.' if pct >= 20 else
             'Mexer aqui não tem rede: a verificação é manual.'), pct < 20),
        (r['semanas_de_vida'], 'semanas de vida',
         f'Primeiro commit em {_data(r["primeiro_commit"])}, último em '
         f'{_data(r["ultimo_commit"])}.', False),
        (r['semanas_parado'], 'semanas parado',
         'Nenhum arquivo foi tocado desde então. Pode ser entrega concluída ou '
         'abandono: o código não distingue os dois.' if r['semanas_parado'] >= 3 else
         'Está sendo mexido agora.', r['semanas_parado'] >= 3),
    ]
    cartoes_html = ''.join(
        f'<div class="r{" alerta" if alerta else ""}"><b>{e(n)}</b>'
        f'<span>{e(rotulo)}</span><p>{e(texto)}</p></div>'
        for n, rotulo, texto, alerta in cartoes)
    return _bloco('Retrato do projeto', 'fato',
                  'Se vale pegar este projeto, e com quanto cuidado. Quatro números.',
                  f'<div class="retratos">{cartoes_html}</div>',
                  classe='n1 retrato', largo=True,
                  rodape=(f'De onde vêm estes números: {e(r["lacuna"])}.'
                          if r.get('lacuna') else ''))


def _data(iso: str) -> str:
    return f'{iso[8:10]}/{iso[5:7]}/{iso[:4]}' if iso and len(iso) >= 10 else '?'


def bloco_onde_mora(inv: dict) -> str:
    por_pasta = Counter()
    for a in inv.get('arvore') or []:
        partes = a['caminho'].split('/')
        por_pasta['/'.join(partes[:2]) if len(partes) > 2 else partes[0]] += 1
    itens = por_pasta.most_common(8)
    if not itens:
        return ''
    return _bloco('Onde o código mora', 'fato', 'Em que pastas o trabalho acontece.',
                  _barras(itens))


def bloco_do_que_e_feito(inv: dict) -> str:
    por_lingua = Counter(a['linguagem'] for a in (inv.get('arvore') or [])
                         if a['linguagem'] not in ATIVOS and not a['gerado'])
    itens = por_lingua.most_common(6)
    if not itens:
        return ''
    return _bloco('Do que é feito', 'fato', 'Em que linguagens o trabalho está escrito.',
                  _barras(itens), classe='n3')


def bloco_arquivos_maiores(inv: dict) -> str:
    # `gerado` fora: `package-lock.json` e `tsconfig.tsbuildinfo` apareciam no topo
    # da lista, e "onde está a massa do código" passava a responder outra pergunta
    maiores = sorted((a for a in (inv.get('arvore') or [])
                      if a['linguagem'] not in ATIVOS
                      and a['linguagem'] not in NAO_E_CODIGO
                      and not a['gerado']),
                     key=lambda a: -a['bytes'])[:5]
    if not maiores:
        return ''
    itens = [(_encurtar(a['caminho']), round(a['bytes'] / 1024)) for a in maiores]
    return _bloco('Arquivos maiores', 'fato', 'Onde está a massa do código.',
                  _barras(itens, ' KB'), classe='n3')


def _encurtar(caminho: str, teto: int = 32) -> str:
    """Encurta pela PASTA, nunca no meio do nome do arquivo.

    Cortar por caractere produzia `…afbad8760d14-179103…` e
    `…e/migrations/0001_core_tables.sql`: o leitor perde a única parte que
    identifica o arquivo. O nome final é o que importa; o caminho até ele é
    contexto, e é ele que cede.
    """
    if len(caminho) <= teto:
        return caminho
    partes = caminho.split('/')
    nome = partes[-1]
    if len(nome) >= teto:
        return '…/' + nome
    sobra = teto - len(nome) - 2
    prefixo = ''
    for parte in partes[:-1]:
        if len(prefixo) + len(parte) + 1 > sobra:
            break
        prefixo += parte + '/'
    return f'{prefixo}…/{nome}' if prefixo else f'…/{nome}' 


def bloco_ambiente(inv: dict) -> str:
    ambiente = inv.get('ambiente') or {}
    if not ambiente:
        return ''
    partes = []
    for arquivo, chaves in ambiente.items():
        nomes = ''.join(f'<code>{e(c)}</code>' for c in chaves)
        partes.append(f'<p class="leg"><code>{e(arquivo)}</code> declara '
                      f'{len(chaves)} variáveis</p><div class="chaves">{nomes}</div>')
    return _bloco('Variáveis que o ambiente precisa', 'fato',
                  'O que você precisa ter em mãos antes de subir.',
                  ''.join(partes), largo=True,
                  rodape='<b>Só os nomes.</b> O valor nunca é lido para dentro do '
                         'inventário, então não existe caminho pelo qual ele chegue aqui.')


def bloco_como_rodar(inv: dict) -> str:
    """Como subir isto — serviços, portas e o comando que parece subir.

    O gêmeo mora na seção "Como entrar" do `guide.md`. Aqui ganha a forma de
    cartão porque porta e imagem lado a lado é o que o olho procura primeiro.
    """
    ex = inv.get('execucao') or {}
    if not any(ex.get(k) for k in ('composicoes', 'comandos', 'alvos', 'containers')):
        return ''
    partes, deducao = [], False
    for c in ex.get('composicoes') or []:
        if c['lacuna']:
            partes.append(f'<p class="aviso"><code>{e(c["caminho"])}</code> existe e não '
                          f'foi lido: {e(c["lacuna"])}.</p>')
            continue
        itens = []
        for s in c['servicos']:
            como = s['imagem'] or ('constrói aqui' if s['constroi'] else 'sem imagem')
            portas = ''.join(f'<em>{e(x)}</em>' for x in s['portas'])
            itens.append(f'<li><code>{e(s["nome"])}</code><span>{e(como)}</span>'
                         f'{portas}</li>')
        sobrou = (f'<p class="leg">e outros {c["omitidos"]} serviços</p>'
                  if c['omitidos'] else '')
        partes.append(f'<p class="leg"><code>{e(c["caminho"])}</code> — '
                      f'{len(c["servicos"]) + c["omitidos"]} serviços</p>'
                      f'<ul class="servicos">{"".join(itens)}</ul>{sobrou}')
    if len(ex.get('composicoes') or []) > 1:
        partes.append('<p class="aviso">Há mais de um arquivo de composição. Qual '
                      'deles sobe hoje não está no código — a pergunta está no fim.</p>')
    for c in ex.get('comandos') or []:
        if c['lacuna']:
            partes.append(f'<p class="aviso"><code>{e(c["caminho"])}</code>: '
                          f'{e(c["lacuna"])}.</p>')
            continue
        for script in c['candidatos']:
            deducao = True
            pasta = str(Path(c['caminho']).parent)
            prefixo = f'cd {pasta} && ' if pasta != '.' else ''
            partes.append(f'<p class="comando"><code>{e(prefixo + c["executor"])} '
                          f'{e(script)}</code></p>')
        nomes = ''.join(f'<code>{e(s)}</code>' for s in c['scripts'])
        sobrou = f' e outros {c["omitidos"]}' if c['omitidos'] else ''
        partes.append(f'<p class="leg"><code>{e(c["caminho"])}</code> declara '
                      f'{len(c["scripts"]) + c["omitidos"]} scripts{sobrou}</p>'
                      f'<div class="chaves">{nomes}</div>')
    for a in ex.get('alvos') or []:
        nomes = ''.join(f'<code>{e(a["executor"])} {e(x)}</code>' for x in a['alvos'])
        partes.append(f'<p class="leg"><code>{e(a["caminho"])}</code></p>'
                      f'<div class="chaves">{nomes}</div>')
    if ex.get('containers'):
        n = len(ex['containers'])
        partes.append(f'<p class="leg">{n} Dockerfile{"s" if n > 1 else ""} no projeto: '
                      f'há imagem para construir, mas Dockerfile não diz como rodar.</p>')
    nivel = 'deducao' if deducao else 'fato'
    rodape = ('O comando em destaque é <b>dedução</b>: o nome do script casa a '
              'convenção (<code>start</code>, <code>dev</code>, <code>serve</code>), '
              'o que é indício e não prova. A lista inteira está aí para discordar.'
              if deducao else '')
    return _bloco('Como rodar', nivel, 'Como eu subo isto na minha máquina?',
                  ''.join(partes), largo=True, rodape=rodape, ident='como-rodar')

def _nomes(item: dict) -> str:
    """Os nomes de um item de mudança. O par é unido por « e », nunca por « + »:
    o sinal que abre a linha JÁ é um `+`, e a tela mostrava três sinais iguais na
    mesma linha com dois significados diferentes. O `guide.md` usa ` + ` porque lá
    o sinal é a palavra «entrou» — cada emissor segue a convenção que ele já tem."""
    return ' e '.join(f'<code>{e(n)}</code>' for n in item['nomes'])


def bloco_o_que_mudou(inv: dict, anterior: dict | None) -> str:
    """O que mudou desde a rodada anterior. Gêmeo da seção de mesmo nome no `guide.md`.

    É o primeiro cartão da página porque é o único que o leitor de volta precisa —
    o resto ele já leu. Na primeira rodada diz uma linha e sai do caminho.
    """
    c = changes.comparar(inv, anterior)
    pergunta = 'O que mexeu desde a última vez que eu li isto?'
    if not c['houve_rodada_anterior']:
        return _bloco('O que mudou', 'fato', pergunta,
                      '<p class="leg">Esta é a primeira rodada: não há inventário '
                      'anterior para comparar — a próxima dirá o que mudou em '
                      'relação a esta.</p>')
    if c['lacuna']:
        return _bloco('O que mudou', 'lacuna', pergunta,
                      f'<p class="aviso">Não comparado: {e(c["lacuna"])}.</p>')
    partes = []
    abertura = [x for x in c['numeros'] if x['posicao'] == 'abertura']
    if abertura:
        partes.append('<ul class="mudou">' + ''.join(
            f'<li><span>{e(changes.frase_do_numero(n))}</span></li>'
            for n in abertura) + '</ul>')
    if c['nada_mudou']:
        partes.append('<p class="leg">Nada mudou no que esta seção acompanha.</p>')
    for grupo in c['listas']:
        itens = []
        for item in grupo['entrou']:
            itens.append(f'<li data-sinal="entrou">{_nomes(item)}'
                         f'<em>{e(item["detalhe"])}</em></li>')
        if grupo['entrou_omitidos']:
            itens.append(f'<li class="leg">e mais {grupo["entrou_omitidos"]} '
                         f'que entraram</li>')
        for item in grupo['saiu']:
            itens.append(f'<li data-sinal="saiu">{_nomes(item)}'
                         f'<em>era {e(item["detalhe"])}</em></li>')
        if grupo['saiu_omitidos']:
            itens.append(f'<li class="leg">e mais {grupo["saiu_omitidos"]} '
                         f'que saíram</li>')
        corte = (f'<p class="aviso">Saída não apurada: '
                 f'{e(grupo["saida_nao_apurada"])}, e quem sai dela pode ter sido '
                 f'empurrado para fora por quem cresceu.</p>'
                 if grupo['saida_nao_apurada'] else '')
        partes.append(f'<p class="leg">{e(changes.ROTULOS[grupo["chave"]])}</p>'
                      f'<ul class="mudou">{"".join(itens)}</ul>{corte}')
    fecho = [x for x in c['numeros'] if x['posicao'] == 'fecho']
    if fecho:
        partes.append('<p class="leg">volume</p><ul class="mudou">' + ''.join(
            f'<li><span>{e(changes.frase_do_numero(n))}</span></li>'
            for n in fecho) + '</ul>')
    for item in c['nao_comparado']:
        partes.append(f'<p class="aviso">{e(changes.ROTULOS[item["chave"]])}: não '
                      f'comparado — {e(item["motivo"])}.</p>')
    return _bloco('O que mudou', 'fato', pergunta, ''.join(partes), largo=True)


def bloco_muda_junto(inv: dict) -> str:
    h = inv.get('historia') or {}
    area = (inv.get('escopo') or {}).get('area')
    if not h.get('co_mudanca'):
        motivo = h.get('lacuna') or 'não há pares suficientes para formar sinal'
        return _bloco('O que muda junto', 'lacuna',
                      'Quais arquivos exigem ser mexidos em par.',
                      f'<p class="aviso">Não apurado: {e(motivo)}.</p>', largo=True)
    linhas = []
    for c in h['co_mudanca'][:14]:
        marcados = []
        for caminho in c['arquivos']:
            fora = area and not (caminho == area or caminho.startswith(f'{area}/'))
            marcados.append(f'<code>{e(_encurtar(caminho, 40))}</code>'
                            + ('<em>fora</em>' if fora else ''))
        linhas.append(f'<li><b>{c["vezes"]}×</b>{marcados[0]} e {marcados[1]}</li>')
    de_onde = ' do projeto todo' if area else ''
    rodape = (f'De {h.get("commits", 0)} commits{de_onde}. '
              + ('A ponta marcada <em>fora</em> está fora do recorte: é ela que diz '
                 '"para mexer nesta área você mexe lá fora".' if area else
                 'Página costuma andar com o seu componente.'))
    return _bloco('O que muda junto', 'fato',
                  'Quais arquivos exigem ser mexidos em par, segundo o histórico.',
                  f'<ul class="duplas">{"".join(linhas)}</ul>', largo=True, rodape=rodape)


def bloco_superficie(inv: dict) -> str:
    sup = inv.get('superficie') or []
    if not sup:
        return ''
    por_tipo = Counter(s['tipo'] for s in sup)
    partes = []
    for tipo, n in por_tipo.most_common():
        exemplos = [x for x in sup if x['tipo'] == tipo][:3]
        amostra = ' · '.join(f'<code>{e(_encurtar(x["caminho"], 34))}</code>'
                             for x in exemplos)
        resto = f' <em>e mais {n - len(exemplos)}</em>' if n > len(exemplos) else ''
        partes.append(f'<dt>{e(n)} {e(tipo)}</dt><dd>{amostra}{resto}</dd>')
    itens = ''.join(partes)
    corpo = f'<dl class="superficie">{itens}</dl>' + _por_onde_comecar(inv)
    return _bloco('Superfície pública', 'deducao', 'Por onde o mundo de fora entra.',
                  corpo,
                  rodape='Reconhecida por <b>convenção de caminho</b>: é indício, não '
                         'prova. O que a convenção não nomeia não aparece aqui.')


def _por_onde_comecar(inv: dict) -> str:
    """Os candidatos a percurso, no documento humano.

    Gêmeo do `_candidatos_a_percurso` do `build.py`. A contagem das entradas
    que não alcançam nada entra junto: quem lê a lista precisa saber de quanto
    do sistema ela NÃO fala antes de confiar nela para rastrear.
    """
    p = inv.get('percursos') or {}
    candidatos = p.get('candidatos') or []
    if not candidatos:
        return ''
    linhas = ''.join(
        f'<li><code>{e(c["entrada"])}</code>'
        + (f' <b>{e(c["termo"])}</b>' if c.get('termo') else '')
        + f' — alcança {c["alcanca"]} arquivos em {len(c["papeis"])} papéis'
        + f'<span class="fonte">{e(" · ".join(c["papeis"]))}</span></li>'
        for c in candidatos)
    cego = ''
    if p.get('entradas_sem_alcance'):
        cego = (f'<p class="aviso">{p["entradas_sem_alcance"]} das {p["entradas"]} '
                f'entradas não alcançam nenhum arquivo pelo import — quem as liga ao '
                f'resto faz por um caminho que o grafo não vê.</p>')
    return (f'<p class="leg"><b>Por onde começar a rastrear:</b> as entradas que mais '
            f'exercitam o sistema.</p><ul class="regras">{linhas}</ul>{cego}'
            f'<p class="leg">{e(p["limite"])}.</p>')


def bloco_afirmacoes(afirmacoes: list, secao: str, titulo: str, pergunta: str,
                     classe='n1', nivel_bloco='declarado') -> str:
    delas = [a for a in afirmacoes if a.get('secao') == secao and a.get('nivel') != 'lacuna']
    if not delas:
        return ''
    itens = []
    for a in delas:
        fontes = ''.join(f'<em>{e(ev)}</em>' for ev in (a.get('evidencia') or []))
        itens.append(f'<li>{_tag(a.get("nivel", "deducao"))} {citacao(a["texto"])}{fontes}</li>')
    return _bloco(titulo, nivel_bloco, pergunta,
                  f'<ul class="regras">{"".join(itens)}</ul>', classe=classe, largo=True)


def bloco_lacunas(afirmacoes: list, derivadas: list | None = None) -> str:
    """A pauta da conversa — a do agente e a que os números sustentam.

    As derivadas precisam sair AQUI também, e não só no relatório técnico: este
    bloco já se anunciava como "a pauta da conversa com quem conhece o sistema",
    e entregava metade dela. Quem lê o documento humano é justamente quem vai
    levar as perguntas para a reunião.
    """
    lacunas = [a for a in afirmacoes if a.get('nivel') == 'lacuna']
    itens = [f'<li><b>{citacao(a["texto"])}</b> — <em>{citacao(a.get("motivo", ""))}</em></li>'
             for a in lacunas]
    # o motivo idêntico em todas as ocorrências descreve o molde, não a ocorrência
    for porque, perguntas in _questions.agrupar(derivadas or []):
        if len(perguntas) == 1:
            itens.append(f'<li><b>{citacao(perguntas[0])}</b> — '
                         f'<em>{citacao(porque)}</em></li>')
            continue
        dentro = ''.join(f'<li>{citacao(q)}</li>' for q in perguntas)
        itens.append(f'<li><em>{citacao(porque)}</em> — {len(perguntas)} perguntas'
                     f'<ul class="molde">{dentro}</ul></li>')
    corpo = ''.join(itens) or '<li>Nenhuma lacuna foi registrada na interpretação.</li>'
    return _bloco('O que ficou sem resposta', 'lacuna',
                  'O que o código não respondeu. É a pauta da conversa com quem '
                  'conhece o sistema.',
                  f'<ul class="abertas">{corpo}</ul>',
                  classe='n1 lacuna', largo=True, ident='perguntas')


# ───────────────── as quatro partes da narrativa, em HTML ─────────────────
#
# O `readme.md` existe para versionar e dar diff; quem vai LER de ponta a ponta
# abre isto. Mesma fonte, mesmas guardas — só a vestimenta muda.

def _por_parte(narrativa: list, parte: str) -> list:
    return sorted((b for b in narrativa if b.get('parte') == parte),
                  key=lambda b: b.get('ordem', 0))


def bloco_o_que_e(narrativa: list) -> str:
    blocos = _por_parte(narrativa, 'o-que-e')
    if not blocos:
        return ''
    partes = []
    for b in blocos:
        # o literal ao lado da paráfrase: é assim que o leitor confere, e é a
        # única coisa que impede prosa fluente, verdadeira e vazia. Só o primeiro
        # bloco precisa citar — os seguintes podem vir de evidência convergente de
        # código, e aí não há literal nenhum para pôr aqui.
        partes.append(f'<p>{citacao(b["texto"])}</p>')
        if b.get('trecho'):
            partes.append(f'<blockquote>{citacao(b["trecho"])}'
                          f'<cite>{e(b.get("fonte", ""))}</cite></blockquote>')
    return _bloco('O que o produto faz', 'declarado',
                  'O que está escrito por quem construiu, com a citação ao lado.',
                  ''.join(partes), classe='n1', largo=True, ident='o-que-e')


def bloco_fatia(inv: dict) -> str:
    """O que é só desta funcionalidade, e o que é de todo mundo.

    Irmão do `_fatia` do `build.py`: mesmos números, documento diferente. É o
    que paga o recorte — medindo um cadastro real, o arquivo mais importante da
    fatia era também o mais compartilhado (o helper onde mora a regra, com 29
    importadores de fora), e esconder a conta faria o leitor mudá-lo achando que
    mexia só na fatia.
    """
    escopo = inv.get('escopo') or {}
    if escopo.get('tipo') != 'funcionalidade':
        return ''
    numeros = [(escopo['nucleo'], 'levam o nome'),
               (escopo['alcance'], 'só o núcleo importa'),
               (escopo['usada_por'], 'de fora usam a fatia')]
    corpo = ('<div class="numeros">'
             + ''.join(f'<div><b>{n}</b><span>{e(r)}</span></div>' for n, r in numeros)
             + '</div>')
    if escopo.get('eh_area'):
        corpo += (f'<p class="aviso">Isto é uma área, não uma funcionalidade: o termo '
                  f'<code>{e(escopo["funcionalidade"])}</code> leva '
                  f'{escopo["nucleo"]} arquivos no nome. Recorte mais fino.</p>')
    compartilhado = escopo.get('compartilhado') or []
    if compartilhado:
        linhas = ''.join(
            f'<li><code>{e(c["caminho"])}</code> '
            f'<b>{c["importadores"]}</b> de fora o importam</li>'
            for c in compartilhado[:10])
        resto = (f'<p class="leg">… e mais {len(compartilhado) - 10}.</p>'
                 if len(compartilhado) > 10 else '')
        corpo += (f'<p>Estes a funcionalidade usa, mas são <b>de todo mundo</b> — '
                  f'mexer neles sai do recorte:</p><ul class="regras">{linhas}</ul>{resto}')
    elif escopo['alcance']:
        corpo += ('<p class="leg">Nada do que a fatia importa é compartilhado com o '
                  'resto do sistema.</p>')
    else:
        # zero nos dois é um fato maior que "nada compartilhado": o núcleo não
        # importa nada fora de si
        corpo += '<p class="leg">O núcleo não importa nada fora de si.</p>'
    return _bloco('O que é desta funcionalidade', 'fato',
                  'O que muda só aqui, e o que mexer alcança o sistema todo.',
                  corpo, classe='n1', largo=True)


def bloco_percurso(narrativa: list) -> str:
    """A trilha: um passo por nó, a camada no chip, o arquivo em mono embaixo.

    Desenho escolhido vendo (mockup de 07/10, variação "Trilha"). Duas decisões
    que o preview decidiu e a prosa não decidiria:

    - **a fronteira interrompe o fio.** Atravessar aplicação é o evento mais caro
      para quem acabou de receber o projeto, e era justamente o que a prosa
      escondia melhor — ficava numa oração subordinada no meio do parágrafo.
    - **o salto fica NO passo**, não numa nota de rodapé. É a mesma regra de
      antes, e continua valendo: salto escondido é o erro mais caro que este
      documento pode cometer.
    """
    blocos = _por_parte(narrativa, 'percurso')
    if not blocos:
        # vazia some daqui e entra em "Falta escrever" — o mesmo nos dois
        # documentos, que é o que a paridade exige
        return ''
    passos = _trail.em_passos(blocos)
    itens = []
    for i, p in enumerate(passos, 1):
        if p['atravessa']:
            de, para = p['atravessa']
            itens.append(
                f'<li class="pc-fronteira"><span class="pc-f-marca">↳ fronteira</span>'
                f'<span class="pc-f-txt">{e(de)} → {e(para)}</span></li>')
        ev = ''.join(f'<span class="pc-ev">{e(x)}</span>' for x in p['evidencia'])
        saltos = ''.join(f'<li>{citacao(s)}</li>' for s in p['saltos'])
        corpo = (f'<div class="pc-topo"><span class="pc-chip">{e(p["onde"])}</span>'
                 f'<span class="pc-ord">passo {i}</span></div>'
                 f'<p>{citacao(p["texto"])}</p>'
                 f'<div class="pc-evs">{ev}</div>')
        if saltos:
            corpo += f'<ul class="saltos">{saltos}</ul>'
        glifo = _trail.GLIFO.get(p['onde'], '•')
        itens.append(
            f'<li class="pc-passo" data-onde="{e(p["onde"])}">'
            f'<span class="pc-no" aria-hidden="true">{glifo}</span>'
            f'<div class="pc-corpo">{corpo}</div></li>')
    corpo = f'<ol class="percurso">{"".join(itens)}</ol>'
    # "sem buraco" é afirmação sobre a JORNADA, não sobre o passo: saía sob cada
    # bloco, e num percurso de três a página negava buraco duas vezes antes de
    # mostrar dois.
    rodape = ''
    if not any(p['saltos'] for p in passos):
        rodape = ('<b>Sem saltos:</b> o percurso foi seguido do começo ao fim, '
                  'sem buraco.')
    quantas = _trail.travessias(passos)
    camadas = _trail.camadas_usadas(passos)
    pergunta = (f'O que acontece de ponta a ponta — {len(passos)} passos, '
                f'{len(camadas)} camadas, {quantas} '
                f'{"fronteira" if quantas == 1 else "fronteiras"} — '
                f'e onde a leitura parou.')
    return _bloco('O percurso de uma funcionalidade', 'deducao', pergunta,
                  corpo, classe='n1', largo=True, rodape=rodape, ident='percurso')


def bloco_orientacoes(narrativa: list) -> str:
    blocos = _por_parte(narrativa, 'orientacoes')
    if not blocos:
        # vazia some daqui e entra em "Falta escrever" — o mesmo nos dois
        # documentos, que é o que a paridade exige
        return ''
    return _bloco('Para mexer', 'deducao',
                  'O que saber antes de abrir o editor.',
                  ''.join(f'<p>{citacao(b["texto"])}</p>' for b in blocos),
                  classe='n1', largo=True, ident='orientacoes')


def bloco_resolucao(inv: dict) -> str:
    """Quanto do grafo foi de fato medido, em números absolutos.

    O percentual sozinho esconde a decisão que o produz: é o resolvedor que decide
    o que é `externo`, e inflar aquele balde infla a fração. Num projeto medido a
    diferença entre duas rotulagens plausíveis era 85,5% e 75,7% — o veredito sairia
    da rotulagem, não do resolvedor.
    """
    resolucao = (inv.get('imports') or {}).get('resolucao') or {}
    if not resolucao:
        return ''
    linhas = []
    for linguagem, c in sorted(resolucao.items()):
        resolvidos, denominador = _resolution.taxa(c)
        quanto = (f'{_resolution.pct_honesto(resolvidos, denominador)}%'
                  if denominador else '—')
        detalhe = (f'{resolvidos} de {denominador} imports internos. '
                   f'{c["externos"]} externos, {c["ambiguos"]} ambíguos, '
                   f'{c["pendurados"]} pendurados.' if denominador
                   else 'Nenhum import interno: não medido, que não é zero.')
        linhas.append(
            f'<div class="r{"" if denominador else " alerta"}"><b>{e(quanto)}</b>'
            f'<span>{e(linguagem)}</span><p>{e(detalhe)}</p></div>')
    return _bloco('Quanto disto foi medido', 'fato',
                  'O quanto confiar na seção de dependências.',
                  f'<div class="retratos">{"".join(linhas)}</div>',
                  classe='n2', largo=True,
                  rodape='O que não resolveu está contado, não escondido: import que o '
                         'resolvedor não casou com arquivo nenhum não vira aresta.')


def bloco_perigo(inv: dict) -> str:
    """Onde é mais caro errar — os três sinais juntos, nunca isolados."""
    perigo = (inv.get('julgamento') or {}).get('perigo') or []
    if not perigo:
        return ''
    itens = ''.join(
        f'<li><code>{e(_encurtar(a["caminho"], 44))}</code>'
        f'<span class="leg">{a["dependentes"]} dependentes · {a["mudancas"]} commits '
        f'· sem teste</span></li>' for a in perigo[:10])
    sobra = (f'<p class="leg">… e mais {len(perigo) - 10}.</p>'
             if len(perigo) > 10 else '')
    return _bloco('Onde é mais caro errar', 'deducao',
                  'Muita gente depende, muda com frequência, e não tem rede.',
                  f'<ul class="saltos">{itens}</ul>{sobra}', classe='n1', largo=True,
                  rodape='Os três sinais JUNTOS. Isoladamente nenhum diz nada: arquivo '
                         'muito importado pode estar estável há anos, e arquivo que muda '
                         'toda semana pode não ter dependente nenhum.')


def bloco_risco(inv: dict) -> str:
    """O que se vê sem rede e sem executar nada."""
    risco = (inv.get('julgamento') or {}).get('risco') or []
    if not risco:
        return ''
    itens = ''.join(f'<li><code>{e(_encurtar(r["onde"], 36))}</code>'
                    f'<span class="leg">{e(r["o_que"])}</span></li>' for r in risco)
    return _bloco('Risco visível', 'fato',
                  'O que dá para ver sem rede e sem executar nada.',
                  f'<ul class="saltos">{itens}</ul>', classe='n2', largo=True,
                  rodape='O valor de uma variável nunca é lido: estes achados falam de '
                         'nome de arquivo e nome de chave.')


def bloco_sem_alcance(inv: dict) -> str:
    """Candidatos a código sem uso — como PERGUNTA, nunca como veredito."""
    sem = (inv.get('julgamento') or {}).get('sem_alcance') or []
    if not sem:
        return ''
    itens = ''.join(f'<li><code>{e(_encurtar(a["caminho"], 44))}</code>'
                    f'<span class="leg">{a["dias_parado"]} dias sem mudança</span></li>'
                    for a in sem[:10])
    sobra = f'<p class="leg">… e mais {len(sem) - 10}.</p>' if len(sem) > 10 else ''
    return _bloco('Ninguém parece usar — ainda é usado?', 'deducao',
                  'Para levar a quem conhece o sistema, não para apagar.',
                  f'<ul class="saltos">{itens}</ul>{sobra}', classe='n2', largo=True,
                  rodape='São PERGUNTAS. Nenhum import alcança estes arquivos e ninguém '
                         'os toca há mais de um ano — mas o grafo não vê injeção de '
                         'dependência, rota como string nem reflexão, e o papel que o '
                         'framework instancia por convenção já ficou de fora da lista.')


def bloco_respondido(respostas: list) -> str:
    """O que gente respondeu — o único bloco cujo lastro é uma pessoa.

    Por isso ele nunca aparece sem nome e data: é isso que o separa de uma frase
    solta no documento, e é o que dá a quem discorda a quem perguntar.
    """
    if not respostas:
        return ''
    itens = []
    for r in respostas:
        aviso = ('' if not r.get('mudou_depois') else
                 f'<span class="leg alerta"> O arquivo mudou em '
                 f'{e(r["mudou_depois"])}, depois desta resposta.</span>')
        itens.append(
            f'<li><code>{e(_encurtar(r["sobre"], 40))}</code>'
            f'<span class="leg"><i>{e(r["pergunta"])}</i> {e(r["resposta"])} '
            f'— <b>{e(r["quem"])}</b>, {e(r["quando"])}</span>{aviso}</li>')
    return _bloco('Já perguntamos', 'declarado',
                  'O que alguém respondeu, e que o código não diz.',
                  f'<ul class="saltos">{"".join(itens)}</ul>', classe='n2', largo=True,
                  rodape='Isto sobrevive à regeração: é o único arquivo da skill que não '
                         'se refaz sozinho. A resposta volta a ser destacada se o arquivo '
                         'mudar depois dela — invalidação por evidência, não por prazo.')


# ─────────── a estrutura: organização, conexões, padrões, fichas ───────────

PAPEIS = (('entrada', 'Por onde o sistema é chamado',
           'Recebem a requisição, o job ou o comando. Quem mais as usa aparece no cartão.'),
          ('coracao', 'O coração',
           'Usadas por 15% ou mais dos arquivos que importam algo. Mudança aqui se espalha.'),
          ('meio', 'No meio do caminho', 'Usam outras partes e também são usadas.'))


def _ver(tipo: str, chave: str) -> str:
    return f'data-ver="{tipo}:{e(chave)}" tabindex="0"'


def _cartao_pasta(c: dict, maximo: int, amostra: list) -> str:
    barra = '' if c['papel'] == 'entrada' else (
        f'<div class="p-medida"><span>usada por</span><em><i style="width:'
        f'{max(4 if c["usada_por"] else 0, 100 * c["usada_por"] // max(maximo, 1))}%"></i>'
        f'</em><b>{c["usada_por"]}</b></div>')
    usa = ''.join(f'<span class="chip"><code>{e(b)}</code><small>{n}</small></span>'
                  for b, n in c['usa'][:3])
    return (f'<article class="pasta cx ver" {_ver("camada", c["nome"])} '
            f'style="--cor:var(--c-{c["papel"]})"><header><span class="p-nome">'
            f'{e(c["nome"])}/</span><span class="p-qtd">{c["arquivos"]} arq.</span></header>'
            f'{barra}' + (f'<p class="p-usa"><span>usa</span>{usa}</p>' if usa else '')
            + '<p class="p-arqs">' + ''.join(f'<span>{e(Path(f).name)}</span>' for f in amostra)
            + '</p></article>')


def bloco_organizacao(inv: dict, narrativa: list) -> str:
    est = inv.get('estrutura') or {}
    if not est.get('aplicacoes'):
        return ''
    dependentes = Counter(a['para'] for a in (inv.get('imports') or {}).get('arestas', []))
    camada_de = est.get('camada_de') or {}
    partes = []
    for app in est['aplicacoes']:
        maximo = max((c['usada_por'] for c in app['camadas']), default=1)
        if len(est['aplicacoes']) > 1:
            partes.append(f'<h3 class="app">{e(app["raiz"])}</h3>')
        for papel, titulo, regra in PAPEIS:
            cs = [c for c in app['camadas'] if c['papel'] == papel]
            if not cs:
                continue
            cards = ''.join(_cartao_pasta(c, maximo, sorted(
                (f for f, k in camada_de.items() if k == c['nome']),
                key=lambda f: (-dependentes[f], f))[:3]) for c in cs)
            partes.append(f'<div class="grupo"><div class="g-topo"><h3><i style="background:'
                          f'var(--c-{papel})"></i>{titulo}<span>{len(cs)}</span></h3>'
                          f'<p>{regra}</p></div><div class="pastas">{cards}</div></div>')
        fora = [c for c in app['camadas'] if c['papel'] == 'fora']
        if fora:
            partes.append('<p class="fora">Fora do grafo, sem import ligando ao resto: '
                          + ', '.join(f'<code class="ver" {_ver("camada", c["nome"])}>'
                                      f'{e(c["nome"])}/</code> ({c["arquivos"]})' for c in fora)
                          + '.</p>')
    soltos = est.get('fora_de_aplicacao') or []
    if soltos:
        partes.append(f'<p class="fora">Fora de qualquer aplicação ({len(soltos)}): '
                      + ', '.join(f'<code>{e(c)}</code>' for c in soltos[:8])
                      + (f' e mais {len(soltos) - 8}' if len(soltos) > 8 else '') + '.</p>')
    nota = ''.join(f'<div class="nota"><p class="autor">Onde ficam as coisas · nota do agente</p>'
                   f'{citacao(b["texto"])}</div>' for b in _por_parte(narrativa, 'mapa'))
    return (f'<section class="sec" id="organizacao"><h2>Como está organizado</h2>'
            f'<p class="regra">Cada pasta ganha um papel pelo jeito que é usada. Clique em '
            f'qualquer uma para ver o que ela faz.</p>{"".join(partes)}{nota}</section>')


def bloco_conexoes(inv: dict) -> str:
    est = inv.get('estrutura') or {}
    if not est.get('aplicacoes'):
        return ''
    tabelas = []
    for app in est['aplicacoes']:
        nomes, omitidas = camadas_da_matriz(app)
        par = {(a, b): n for a, b, n in app['ligacoes']}
        ciclo = {tuple(x) for x in app['ciclos']} | {(b, a) for a, b in app['ciclos']}
        # só linha que usa alguém e só coluna que é usada: o resto seria tabela vazia
        cols = [b for b in nomes if any((a, b) in par for a in nomes)]
        rows = [a for a in nomes if any((a, b) in par for b in nomes)]
        maior = max((par[(a, b)] for a in rows for b in cols if (a, b) in par), default=1)
        cab = ''.join(f'<th scope="col"><span>{e(n)}</span></th>' for n in cols)
        linhas = ''.join(
            f'<tr><th scope="row">{e(a)}</th>' + ''.join(
                (f'<td class="ver{" ciclo" if (a, b) in ciclo else ""}" '
                 f'style="--forca:{10 + 70 * par[(a, b)] // maior}%" '
                 f'{_ver("lig", a + "|" + b)}>{par[(a, b)]}</td>') if (a, b) in par
                else '<td class="vazia">·</td>' for b in cols) + '</tr>' for a in rows)
        tabelas.append((f'<h3 class="app">{e(app["raiz"])}</h3>' if len(est['aplicacoes']) > 1 else '')
                       + f'<div class="diag cx" data-diag data-app="{e(app["raiz"])}"></div>'
                       f'<div class="matriz-wrap cx"><table class="matriz"><thead><tr><th></th>'
                       f'{cab}</tr></thead><tbody>{linhas}</tbody></table></div>'
                       + (f'<p class="regra">A tabela fica com as {len(nomes)} pastas mais '
                          f'ligadas. De fora: {", ".join(e(n) for n in omitidas)}; a tabela '
                          f'inteira está no <code>readme.md</code>.</p>' if omitidas else ''))
    lacunas = ''.join(f'<p class="aviso">{e(l["linguagem"])}: {e(l["motivo"])}</p>'
                      for l in est.get('lacunas', []))
    return (f'<section class="sec" id="conexoes"><h2>Como as partes se conectam</h2>'
            f'<p class="regra">O desenho mostra só as 8 ligações mais fortes; a tabela, quem usa '
            f'quem entre as pastas. Números em destaque: as duas pastas se usam.</p>{"".join(tabelas)}{lacunas}'
            f'</section>')


def bloco_padroes(inv: dict, narrativa: list) -> str:
    padroes = (inv.get('estrutura') or {}).get('padroes') or []
    if not padroes:
        return ''
    texto = {b['padrao']: b['texto'] for b in _por_parte(narrativa, 'padroes')}
    cards = ''.join(
        f'<article class="padrao cx"><header><h3>{e(texto[p["id"]].split(":")[0]) if p["id"] in texto else e(p["evidencia"])}</h3>'
        f'<p class="evid">{e(p["evidencia"])}</p></header>'
        + (f'<p>{citacao(texto[p["id"]])}</p>' if p['id'] in texto else '')
        + '<div class="onde"><span>Onde ver</span>'
        + ''.join(f'<code class="ver" {_ver("arquivo", x)}>{e(x)}</code>' for x in p['exemplos'])
        + '</div></article>' for p in padroes)
    return (f'<section class="sec" id="padroes"><h2>Padrões do projeto</h2><p class="regra">O '
            f'jeito que este código costuma resolver as coisas, medido pela herança, pelo nome '
            f'e pela pasta.</p><div class="padroes">{cards}</div></section>')


def bloco_fichas(inv: dict) -> str:
    fichas = (inv.get('estrutura') or {}).get('fichas') or []
    if not fichas:
        return ''
    cards = []
    for f in fichas:
        maximo = f['por_camada'][0][1] if f['por_camada'] else 1
        barras = ''.join(f'<div><span>{e(c)}</span><em style="width:{100 * n // maximo}%"></em>'
                         f'<b>{n}</b></div>' for c, n in f['por_camada'][:4])
        cards.append(f'<article class="ficha cx ver" {_ver("arquivo", f["caminho"])} '
                     f'data-camada="{e(f["camada"])}"><h3>{e(Path(f["caminho"]).name)}</h3>'
                     f'<p class="mono">{e(f["caminho"])}</p><p>usada por <b>{f["usada_por"]}'
                     f'</b> arquivos · usa {len(f["usa"])}</p><div class="bar">{barras}</div>'
                     f'</article>')
    return (f'<section class="sec" id="classes"><h2>As classes centrais</h2><p class="regra">'
            f'As mais importadas e as do mapa de perigo.</p><div class="fichas">'
            f'{"".join(cards)}</div></section>')


def bloco_falta_escrever(narrativa: list, obrigatorias: tuple, titulos: dict) -> str:
    faltam = [p for p in obrigatorias if not _por_parte(narrativa, p)]
    if not faltam:
        return ''
    return ('<section class="sec" id="falta"><h2>Falta escrever</h2><ul>'
            + ''.join(f'<li><code>{p}</code> — {e(titulos[p])}</li>' for p in faltam)
            + '</ul></section>')


def sumario(html: str) -> str:
    itens = re.findall(r'<section class="(?:sec|bloco[^"]*)" id="([^"]+)"><h2>([^<]+)', html)
    return ('<nav class="sumario" aria-label="Sumário"><ol>'
            + ''.join(f'<li><a href="#{i}">{t}</a></li>' for i, t in ((i, t.strip()) for i, t in itens))
            + '<li><a href="#detalhe">Detalhe técnico</a></li></ol></nav>')
