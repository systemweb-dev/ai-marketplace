"""Os dois emissores do documento humano não podem divergir em silêncio.

`readme.md` (do `build.py`) e `readme.html` (do `render.py`) nascem do MESMO
material e **nenhum é conversão do outro** — é decisão de desenho, porque
hierarquia, cartão e etiqueta de confiança não cabem em Markdown. O preço é que
nada estrutural impede os dois de contarem histórias diferentes, e isso já
aconteceu duas vezes:

- a parte não escrita saía como *"a interpretação não escreveu esta parte"* no
  Markdown e era **omitida** no HTML — duas leituras do mesmo material, uma
  delas escondendo um buraco;
- o `Sem saltos` saía sob cada bloco em vez de uma vez por jornada.

Os dois vieram de olho humano, não de teste. Aqui a guarda é estrutural: bloco
novo num emissor **falha** até alguém declarar onde está o gêmeo dele — ou por
que ele não tem gêmeo.
"""
import ast
import json
import re
import subprocess
import sys
from pathlib import Path

RAIZ_SKILL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ_SKILL / 'scripts'))

FIXTURES = Path(__file__).parent / 'fixtures'

# Cada bloco do HTML, e onde está o gêmeo dele. `None` é exclusivo do HTML, e o
# motivo fica escrito: só se declara exclusivo o que não cabe em Markdown ou o
# que o `guide.md` já cobre melhor.
GEMEOS = {
    # as quatro partes da narrativa: o par que JÁ divergiu
    'bloco_o_que_e': 'readme.md',
    'bloco_percurso': 'readme.md',
    'bloco_orientacoes': 'readme.md',
    # a estrutura (v0.17.0): o readme.md traz as mesmas seções em Markdown
    'bloco_organizacao': 'readme.md',
    'bloco_conexoes': 'readme.md',
    'bloco_padroes': 'readme.md',
    'bloco_fichas': 'readme.md',
    'bloco_falta_escrever': 'readme.md',
    # medidos: o gêmeo é a seção do relatório técnico
    'bloco_fatia': 'guide.md',
    'bloco_retrato': 'guide.md',
    'bloco_onde_mora': 'guide.md',
    'bloco_muda_junto': 'guide.md',
    'bloco_superficie': 'guide.md',
    'bloco_perigo': 'guide.md',
    'bloco_risco': 'guide.md',
    'bloco_sem_alcance': 'guide.md',
    'bloco_respondido': 'guide.md',
    'bloco_resolucao': 'guide.md',
    'bloco_ambiente': 'guide.md',
    'bloco_como_rodar': 'guide.md',
    'bloco_o_que_mudou': 'guide.md',
    'bloco_afirmacoes': 'guide.md',
    'bloco_lacunas': 'guide.md',
    # exclusivos do HTML, com o motivo — não é isenção, é decisão declarada
    'bloco_do_que_e_feito': None,     # barras de proporção; em Markdown viraria tabela redundante
    'bloco_arquivos_maiores': None,   # apoio visual; o `guide.md` lista os mesmos caminhos
}


def _blocos_do_html() -> set:
    """Lê o CÓDIGO do emissor, não o módulo importado: o que esta guarda precisa
    pegar é alguém ACRESCENTAR um bloco, e um import não distingue o que é bloco
    de página do que é auxiliar."""
    fonte = (RAIZ_SKILL / 'scripts' / 'lib' / 'page.py').read_text()
    arvore = ast.parse(fonte)
    return {n.name for n in arvore.body
            if isinstance(n, ast.FunctionDef) and n.name.startswith('bloco_')}


def test_todo_bloco_do_html_declara_onde_esta_o_gemeo():
    # Act
    blocos = _blocos_do_html()
    # Assert
    nao_declarados = blocos - set(GEMEOS)
    assert not nao_declarados, (
        f'bloco novo no HTML sem gêmeo declarado: {sorted(nao_declarados)} — '
        f'diga em GEMEOS se ele sai também no `readme.md`, no `guide.md`, ou '
        f'`None` com o motivo de ser só do HTML')
    sumidos = set(GEMEOS) - blocos
    assert not sumidos, (
        f'GEMEOS declara bloco que não existe mais: {sorted(sumidos)}')


# ───────────────────────── paridade de comportamento ────────────────────────

def _projeto(tmp_path) -> Path:
    """Um projeto mínimo com fonte textual: a primeira parte da narrativa exige
    `trecho` + `fonte`, e a fixture compartilhada não tem README."""
    raiz = tmp_path / 'proj'
    (raiz / 'app').mkdir(parents=True)
    (raiz / 'README.md').write_text('# Loja\n\nSistema de pedidos para padarias.\n')
    (raiz / 'pyproject.toml').write_text('[project]\nname = "loja"')
    (raiz / 'rotas.py').write_text('from app import servico\n')
    # uma entrada reconhecida por convenção de caminho, que alcança alguém:
    # sem ela não há candidato a percurso e o teste de paridade mede o nada
    (raiz / 'app' / 'controllers').mkdir()
    (raiz / 'app' / 'controllers' / 'PedidoController.py').write_text(
        'from app import servico\n')
    (raiz / 'container.py').write_text('import rotas\n')
    (raiz / 'app' / 'servico.py').write_text('x = 1\n')
    (raiz / 'app' / 'user.py').write_text('y = 2\n')
    return raiz


def _gerar(tmp_path, interpretacao: str):
    """Os três documentos, do mesmo inventário e da mesma interpretação."""
    subprocess.run([sys.executable, str(RAIZ_SKILL / 'scripts' / 'scan.py'),
                    '--projeto', str(_projeto(tmp_path)),
                    '--out', str(tmp_path / 'out')], check=True, capture_output=True)
    tmp_path = tmp_path / 'out'
    (tmp_path / 'interpretation.toml').write_text(interpretacao)
    for script in ('build.py', 'render.py'):
        r = subprocess.run([sys.executable, str(RAIZ_SKILL / 'scripts' / script),
                            '--dir', str(tmp_path)], capture_output=True, text=True)
        assert r.returncode == 0, f'{script}: {r.stderr}'
    return ((tmp_path / 'readme.md').read_text(),
            (tmp_path / 'readme.html').read_text())


def _sem_marcacao(html: str) -> str:
    """O texto da página, para comparar com o do Markdown."""
    texto = re.sub(r'<[^>]+>', ' ', html)
    return ' '.join(texto.split())


COMPLETA = (
    '[[narrativa]]\nparte = "o-que-e"\nordem = 1\n'
    'texto = "É um sistema de pedidos"\ntrecho = "Sistema de pedidos"\n'
    'fonte = "README.md"\n'
    'evidencia = ["README.md"]\n\n'
    '[[narrativa]]\nparte = "percurso"\nordem = 1\nonde = "navegador"\n'
    'texto = "A tela chama"\nevidencia = ["rotas.py"]\nsaltos = []\n\n'
    '[[narrativa]]\nparte = "percurso"\nordem = 2\nonde = "banco"\n'
    'texto = "O serviço grava"\nevidencia = ["container.py"]\n'
    'saltos = ["o que o gatilho faz depois"]\n\n'
    '[[narrativa]]\nparte = "mapa"\nordem = 1\n'
    'texto = "Tudo mora em app"\nevidencia = ["app/"]\n\n'
    '[[narrativa]]\nparte = "orientacoes"\nordem = 1\n'
    'texto = "Mexa com cuidado"\nevidencia = ["app/"]\n')


def test_a_parte_nao_escrita_aparece_nos_dois_ou_em_nenhum(tmp_path):
    """O defeito histórico: o Markdown dizia "não foi escrita" e o HTML OMITIA —
    duas leituras do mesmo material, uma delas escondendo o buraco."""
    # Arrange — só `o-que-e`; as outras três ficam sem autor
    so_uma = ('[[narrativa]]\nparte = "o-que-e"\nordem = 1\n'
              'texto = "É um sistema de pedidos"\ntrecho = "Sistema de pedidos"\n'
              'fonte = "README.md"\nevidencia = ["README.md"]\n')
    # Act
    md, html = _gerar(tmp_path, so_uma)
    texto = _sem_marcacao(html)
    # Assert
    # as obrigatórias que faltam aparecem nos dois, em "Falta escrever"
    for titulo in ('O percurso de uma funcionalidade', 'Para mexer'):
        assert titulo in md, f'{titulo} sumiu do markdown'
        assert titulo in texto, f'{titulo} sumiu do html'
    # o `mapa` é opcional desde a v0.17.0: não escrito, some dos DOIS
    assert 'Onde ficam as coisas' not in md
    assert 'Onde ficam as coisas' not in texto
    assert md.count('não escreveu esta parte') == 0
    assert texto.count('não escreveu esta parte') == 0
    assert 'Falta escrever' in md and 'Falta escrever' in texto


def test_o_texto_de_cada_parte_sai_nos_dois(tmp_path):
    # Act
    md, html = _gerar(tmp_path, COMPLETA)
    texto = _sem_marcacao(html)
    # Assert
    for frase in ('É um sistema de pedidos', 'A tela chama', 'O serviço grava',
                  'Tudo mora em app', 'Mexa com cuidado'):
        assert frase in md, f'{frase!r} sumiu do markdown'
        assert frase in texto, f'{frase!r} sumiu do html'


def test_a_evidencia_do_percurso_sai_nos_dois(tmp_path):
    """Era o defeito da v0.6.0: validada contra o projeto e impressa em lugar
    nenhum. Ela não pode voltar a sumir de um dos dois."""
    # Act
    md, html = _gerar(tmp_path, COMPLETA)
    texto = _sem_marcacao(html)
    # Assert
    for caminho in ('rotas.py', 'container.py'):
        assert caminho in md
        assert caminho in texto


def test_o_salto_sai_nos_dois(tmp_path):
    """Salto escondido é o erro mais caro que este documento pode cometer — e
    escondê-lo em UM dos dois documentos é o mesmo erro, pela metade."""
    # Act
    md, html = _gerar(tmp_path, COMPLETA)
    texto = _sem_marcacao(html)
    # Assert
    assert 'o que o gatilho faz depois' in md
    assert 'o que o gatilho faz depois' in texto
    # e "sem saltos" não pode ser afirmado quando há um
    assert 'Sem saltos' not in md and 'Sem saltos' not in texto


def test_a_travessia_de_fronteira_sai_nos_dois(tmp_path):
    # Act
    md, html = _gerar(tmp_path, COMPLETA)
    texto = _sem_marcacao(html)
    # Assert
    assert 'navegador → banco' in md
    assert 'navegador → banco' in texto


def test_os_candidatos_a_percurso_saem_nos_dois(tmp_path):
    """Por onde começar a rastrear é a primeira pergunta de quem vai escrever o
    percurso — e quem lê o documento humano é justamente quem vai escrevê-lo."""
    # Act
    md_guia_html = _gerar(tmp_path, COMPLETA)
    guia = (tmp_path / 'out' / 'guide.md').read_text()
    texto = _sem_marcacao(md_guia_html[1])
    # Assert — a fixture tem rota e import, então há candidato
    assert 'Por onde começar a rastrear' in guia
    assert 'Por onde começar a rastrear' in texto


def test_a_frase_do_recorte_sai_nos_dois(tmp_path):
    """Três dos quatro lugares que escreviam esta frase só sabiam dizer "área":
    uma rodada por funcionalidade saía anunciando o projeto inteiro."""
    # Arrange
    raiz = _projeto(tmp_path)
    tmp_path = tmp_path / 'out'
    subprocess.run([sys.executable, str(RAIZ_SKILL / 'scripts' / 'scan.py'),
                    '--projeto', str(raiz),
                    '--funcionalidade', 'user', '--out', str(tmp_path)],
                   check=True, capture_output=True)
    escopo = json.loads((tmp_path / 'inventory.json').read_text())['escopo']
    assert escopo['tipo'] == 'funcionalidade'
    (tmp_path / 'interpretation.toml').write_text(COMPLETA)
    for script in ('build.py', 'render.py'):
        r = subprocess.run([sys.executable, str(RAIZ_SKILL / 'scripts' / script),
                            '--dir', str(tmp_path)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
    # Act
    md = (tmp_path / 'readme.md').read_text()
    guia = (tmp_path / 'guide.md').read_text()
    texto = _sem_marcacao((tmp_path / 'readme.html').read_text())
    # Assert
    assert 'a funcionalidade `user`' in md
    assert 'a funcionalidade `user`' in guia
    assert 'a funcionalidade user' in texto


def _tres_documentos(projeto: Path, saida: Path) -> tuple:
    """Os três documentos de um projeto JÁ preparado — o `_gerar` monta o seu."""
    subprocess.run([sys.executable, str(RAIZ_SKILL / 'scripts' / 'scan.py'),
                    '--projeto', str(projeto), '--out', str(saida)],
                   check=True, capture_output=True)
    (saida / 'interpretation.toml').write_text(COMPLETA)
    for script in ('build.py', 'render.py'):
        r = subprocess.run([sys.executable, str(RAIZ_SKILL / 'scripts' / script),
                            '--dir', str(saida)], capture_output=True, text=True)
        assert r.returncode == 0, f'{script}: {r.stderr}'
    return ((saida / 'guide.md').read_text('utf-8'),
            (saida / 'readme.html').read_text('utf-8'))


def test_como_rodar_chega_aos_dois_documentos(tmp_path):
    """O comando é a resposta da primeira pergunta de quem recebe um projeto. Se
    ele sair em um emissor e não no outro, metade dos leitores continua sem saber
    como subir — e foi assim que a parte não escrita divergiu duas vezes."""
    # Arrange
    projeto = _projeto(tmp_path)
    (projeto / 'docker-compose.yml').write_text(
        'services:\n  web:\n    image: nginx:1.27\n    ports:\n      - "8080:80"\n')
    (projeto / 'Makefile').write_text('subir:\n\tdocker compose up\n')
    # Act
    guia, html = _tres_documentos(projeto, tmp_path / 'out')
    # Assert
    for documento, texto in (('guide.md', guia), ('readme.html', html)):
        assert 'nginx:1.27' in texto, f'a imagem não chegou ao {documento}'
        assert '8080:80' in texto, f'a porta não chegou ao {documento}'
        assert 'make subir' in texto, f'o alvo do Makefile não chegou ao {documento}'


def test_o_comando_que_parece_subir_sai_marcado_como_deducao(tmp_path):
    """`start` é convenção, não prova. Sair como fato seria afirmar o que não foi
    medido — e o leitor não tem como discordar de um fato."""
    # Arrange
    projeto = _projeto(tmp_path)
    (projeto / 'composer.json').write_text(
        '{"scripts": {"start": "php -S localhost:8000"}}')
    # Act
    guia, html = _tres_documentos(projeto, tmp_path / 'out')
    # Assert
    assert 'composer run start' in guia and 'composer run start' in html
    linha = next(l for l in guia.splitlines() if 'composer run start' in l)
    assert '[deducao' in linha, f'o comando saiu sem a etiqueta de confiança: {linha}'
    assert 'convenção' in linha
