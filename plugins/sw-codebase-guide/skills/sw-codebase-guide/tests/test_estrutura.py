import builtins
from pathlib import Path

import pytest

from lib.estrutura import calcular


def inv_de(caminhos, arestas, stacks=None, superficie=(), resolucao=None, perigo=(),
           arquivos=None, linguagem='php'):
    return {
        'arvore': [{'caminho': c, 'linguagem': linguagem, 'gerado': False} for c in caminhos],
        'stacks': stacks or [{'caminho': '.', 'stack': 'php', 'manifesto': 'composer.json'}],
        'imports': {'arestas': [{'de': a, 'para': b, 'origem': 'sufixo_unico'} for a, b in arestas],
                    'resolucao': resolucao or {'php': {'sufixo_unico': len(arestas)}}},
        'superficie': [{'caminho': c, 'tipo': t, 'por': ''} for c, t in superficie],
        'julgamento': {'perigo': [{'caminho': c, 'dependentes': 0, 'mudancas': 0} for c in perigo]},
        'arquivos': arquivos or {},
    }


ADMIN = [f'app/Admin/A{i}.php' for i in range(3)]
MODELS = [f'app/Core/Models/M{i}.php' for i in range(8)]
HELPERS = [f'app/Core/Helpers/H{i}.php' for i in range(8)]
TODOS = ADMIN + MODELS + HELPERS + ['cfg/c.php']
LIGA = ([(ADMIN[0], MODELS[0])] + [(a, HELPERS[0]) for a in ADMIN]
        + [(m, HELPERS[0]) for m in MODELS])


def camadas(est):
    return {c['nome']: c for app in est['aplicacoes'] for c in app['camadas']}


def test_abre_pasta_grande_com_subpastas_ate_o_nivel_certo():
    # Act
    est = calcular(inv_de(TODOS, LIGA))
    # Assert
    assert set(camadas(est)) == {'app/Admin', 'app/Core/Models', 'app/Core/Helpers', 'cfg'}


def test_papel_entrada_coracao_meio_e_fora():
    # Act
    c = camadas(calcular(inv_de(TODOS, LIGA)))
    # Assert — 11 arquivos importam algo; Helpers recebe de 11, Models de 1 (9%)
    assert c['app/Admin']['papel'] == 'entrada'
    assert c['app/Core/Helpers']['papel'] == 'coracao'
    assert c['app/Core/Models']['papel'] == 'meio'
    assert c['cfg']['papel'] == 'fora'
    assert c['app/Core/Helpers']['usada_por'] == 11


def test_o_que_a_superficie_reconhece_e_sempre_entrada():
    # Act
    c = camadas(calcular(inv_de(TODOS, LIGA, superficie=[(MODELS[3], 'rota')])))
    # Assert
    assert c['app/Core/Models']['papel'] == 'entrada'
    assert c['app/Core/Models']['portas'] == {'rota': 1}


def test_papel_e_decidido_por_aplicacao_no_monorepo():
    # Arrange — no frontend, só 1 arquivo importa algo: com papel GLOBAL a `api`
    # receberia de 1 em 8 importadores (12%) e seria meio; por aplicação, é coração
    back = [f'backend/app/{p}/{p}{i}.php' for p in ('Http', 'Domain') for i in range(7)]
    front = [f'frontend/src/{p}/{p}{i}.js' for p in ('views', 'api') for i in range(7)]
    arestas = ([(f'backend/app/Http/Http{i}.php', 'backend/app/Domain/Domain0.php') for i in range(7)]
               + [('frontend/src/views/views0.js', 'frontend/src/api/api0.js')])
    stacks = [{'caminho': 'backend', 'stack': 'php', 'manifesto': 'composer.json'},
              {'caminho': 'frontend', 'stack': 'node', 'manifesto': 'package.json'}]
    # Act
    est = calcular(inv_de(back + front, arestas, stacks=stacks))
    # Assert
    assert [a['raiz'] for a in est['aplicacoes']] == ['backend', 'frontend']
    c = camadas(est)
    assert c['backend/app/Domain']['papel'] == 'coracao'
    assert c['frontend/src/api']['papel'] == 'coracao'
    assert c['frontend/src/views']['papel'] == 'entrada'


def test_ligacao_conta_o_par_de_arquivos_uma_vez_so_e_acha_ciclo():
    # Arrange — a mesma aresta duas vezes (origens diferentes) e A↔B
    inv = inv_de(['a/x.php', 'b/y.php'], [('a/x.php', 'b/y.php'), ('b/y.php', 'a/x.php')])
    inv['imports']['arestas'].append({'de': 'a/x.php', 'para': 'b/y.php', 'origem': 'mesmo_namespace'})
    # Act
    app = calcular(inv)['aplicacoes'][0]
    # Assert
    assert sorted(app['ligacoes']) == [['a', 'b', 1], ['b', 'a', 1]]
    assert app['ciclos'] == [['a', 'b']]


def test_linguagem_abaixo_de_70_por_cento_vira_lacuna():
    # Arrange
    inv = inv_de(TODOS, LIGA, resolucao={'php': {'sufixo_unico': 1, 'nao_resolvidos': 9}})
    # Act
    est = calcular(inv)
    # Assert
    assert [l['linguagem'] for l in est['lacunas']] == ['php']
    assert est['fichas'] == [] and all(a['ligacoes'] == [] for a in est['aplicacoes'])


def test_fichas_trazem_as_mais_importadas_e_as_do_perigo():
    # Act
    est = calcular(inv_de(TODOS, LIGA, perigo=['cfg/c.php']))
    # Assert
    primeira = est['fichas'][0]
    assert primeira['caminho'] == HELPERS[0] and primeira['usada_por'] == 11
    assert primeira['por_camada'] == [['app/Core/Models', 8], ['app/Admin', 3]]
    assert 'cfg/c.php' in [f['caminho'] for f in est['fichas']]


def test_padrao_por_heranca_so_a_partir_de_cinco():
    # Arrange
    arquivos = {f'c/C{i}.php': {'tipo': 'controller', 'extends': 'Controller', 'so_estaticos': False}
                for i in range(5)}
    arquivos.update({f'm/M{i}.php': {'tipo': 'model', 'extends': 'Model', 'so_estaticos': False}
                     for i in range(4)})
    # Act
    padroes = {p['id']: p for p in calcular(inv_de(list(arquivos), [], arquivos=arquivos))['padroes']}
    # Assert
    assert padroes['heranca:Controller']['n'] == 5
    assert padroes['heranca:Controller']['exemplos'] == ['c/C0.php', 'c/C1.php']
    assert 'heranca:Model' not in padroes
    assert 'tipo:controller' in padroes


def test_calcular_nao_toca_o_disco(monkeypatch):
    # Arrange
    def proibido(*a, **k):
        raise AssertionError('estrutura.calcular leu o disco')
    monkeypatch.setattr(builtins, 'open', proibido)
    monkeypatch.setattr(Path, 'read_text', proibido)
    # Act / Assert — não levanta
    calcular(inv_de(TODOS, LIGA))


def test_explicar_junta_centrais_perigo_exemplos_e_tres_entradas_por_pasta():
    # Arrange — 5 rotas na mesma pasta: só as 3 que mais importam entram
    rotas = [f'app/Admin/R{i}.php' for i in range(5)]
    caminhos = TODOS + rotas
    liga = LIGA + [(rotas[i], HELPERS[1]) for i in range(5)] + [(rotas[4], MODELS[1])] * 1
    sup = [(r, 'rota') for r in rotas]
    # Act
    est = calcular(inv_de(caminhos, liga, superficie=sup, perigo=['cfg/c.php'],
                          arquivos={c: {'tipo': 'arquivo'} for c in caminhos}))
    # Assert
    explicar = est['explicar']
    assert HELPERS[0] in explicar and 'cfg/c.php' in explicar
    assert len([r for r in explicar if r in rotas]) == 3
    assert rotas[4] in explicar          # a que mais importa vem primeiro
    assert explicar == sorted(explicar)
    assert MODELS[7] not in explicar     # arquivo comum fica com a frase calculada


def test_corrente_de_pasta_unica_desce_sem_gastar_nivel():
    # Arrange — `app/` só tem `Site/`; sem descer, tudo cairia numa camada `app`
    cs = ([f'app/Site/Controllers/C{i}.php' for i in range(8)]
          + [f'app/Site/Models/M{i}.php' for i in range(8)] + ['cfg/a.php'])
    # Act
    nomes = set(calcular(inv_de(cs, []))['camada_de'].values())
    # Assert
    assert {'app/Site/Controllers', 'app/Site/Models'} <= nomes and 'app' not in nomes


def test_subpasta_pequena_de_pasta_aberta_junta_em_outros():
    # Arrange — `src/` aberta: `views` tem 10, as pastinhas de componente têm 1 ou 2
    cs = ([f'src/views/V{i}.js' for i in range(10)] + ['src/a/A.js', 'src/b/B.js', 'src/b/B2.js',
          'src/c/C.js'] + ['cfg/x.js'])
    # Act
    camada = calcular(inv_de(cs, [], linguagem='javascript'))['camada_de']
    # Assert
    assert camada['src/views/V0.js'] == 'src/views'
    assert {camada[c] for c in ('src/a/A.js', 'src/b/B.js', 'src/c/C.js')} == {'src/(outros)'}


def test_padroes_estatico_prefixo_e_config_que_nao_e_padrao():
    # Arrange
    arq = {f'h/H{i}.php': {'tipo': 'arquivo', 'so_estaticos': True} for i in range(5)}
    arq |= {'i/IPedido.php': {'tipo': 'interface'}, 'i/IFatura.php': {'tipo': 'interface'},
            'i/Item.php': {'tipo': 'interface'}}
    arq |= {f'config/c{i}.php': {'tipo': 'config'} for i in range(6)}
    # Act
    ids = {p['id']: p['n'] for p in calcular(inv_de(sorted(arq), [], arquivos=arq))['padroes']}
    # Assert
    assert ids.get('estatico') == 5
    assert ids.get('prefixo:I') == 2          # `Item` começa com I mas não é prefixo
    assert 'tipo:config' not in ids


def test_matriz_fica_com_as_pastas_mais_ligadas_e_diz_quais_ficaram_de_fora():
    # Arrange
    from lib.estrutura import camadas_da_matriz
    app = {'camadas': [{'nome': f'p{i:02}', 'papel': 'meio'} for i in range(14)],
           'ligacoes': [['p00', f'p{i:02}', i] for i in range(1, 14)]}
    # Act
    nomes, omitidas = camadas_da_matriz(app, teto=12)
    # Assert — p01 e p02 são as menos ligadas; a ordem da aplicação se mantém
    assert omitidas == ['p01', 'p02']
    assert nomes == ['p00'] + [f'p{i:02}' for i in range(3, 14)]
