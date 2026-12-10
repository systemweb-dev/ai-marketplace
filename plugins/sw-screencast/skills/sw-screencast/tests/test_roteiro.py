import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from roteiro import carregar, expandir, RoteiroInvalido


def escrever(tmp_path, texto):
    p = tmp_path / 'roteiro.yml'
    p.write_text(texto, encoding='utf-8')
    return p


def test_roteiro_sem_capitulos_vira_um_capitulo_com_ids_sequenciais(tmp_path):
    p = escrever(tmp_path, """
titulo: Cadastro
passos:
  - fala: "Abrimos o menu."
    acao: { clicar: "nav >> text=Clientes" }
  - fala: "Digitamos o nome."
    acao: { preencher: { "#nome": "Padaria {{rodada}}" } }
""")
    r = carregar(p)
    assert r.publico == 'interno'
    assert [c.titulo for c in r.capitulos] == ['Cadastro']
    assert [x.id for x in r.capitulos[0].passos] == ['01', '02']


def test_jornada_numera_passos_continuamente_entre_capitulos(tmp_path):
    p = escrever(tmp_path, """
titulo: Jornada
capitulos:
  - titulo: Cadastro
    passos: [ { fala: "a", acao: { abrir: "/clientes" } } ]
  - titulo: Pedido
    passos: [ { fala: "b", acao: { abrir: "/pedidos" } }, { fala: "c", acao: { tecla: "Enter" } } ]
""")
    r = carregar(p)
    assert [x.id for c in r.capitulos for x in c.passos] == ['01', '02', '03']


def test_acao_fora_do_vocabulario_e_recusada_com_o_numero_do_passo(tmp_path):
    p = escrever(tmp_path, """
titulo: X
passos: [ { fala: "a", acao: { executar_js: "alert(1)" } } ]
""")
    with pytest.raises(RoteiroInvalido, match=r"passo 01.*executar_js"):
        carregar(p)


def test_passo_sem_fala_e_recusado(tmp_path):
    p = escrever(tmp_path, "titulo: X\npassos: [ { acao: { pausa: 1 } } ]\n")
    with pytest.raises(RoteiroInvalido, match=r"passo 01.*fala"):
        carregar(p)


def test_expandir_troca_rodada_em_todas_as_strings_da_acao(tmp_path):
    p = escrever(tmp_path, """
titulo: X
passos: [ { fala: "Nome {{rodada}}", acao: { preencher: { "#nome": "Padaria {{rodada}}" } } } ]
""")
    r = expandir(carregar(p), '7f3a')
    passo = r.capitulos[0].passos[0]
    assert passo.acao == {'preencher': {'#nome': 'Padaria 7f3a'}}
    assert passo.fala == 'Nome {{rodada}}'


def test_capitulo_sem_passos_e_recusado_com_o_titulo(tmp_path):
    p = escrever(tmp_path, """
titulo: Jornada
capitulos:
  - titulo: Cadastro
    passos: [ { fala: "a", acao: { abrir: "/clientes" } } ]
  - titulo: Pedido
""")
    with pytest.raises(RoteiroInvalido, match='capitulo Pedido sem passos'):
        carregar(p)


def test_passo_de_efeito_guarda_a_origem_sem_mexer_na_fala(tmp_path):
    arq = tmp_path / 'roteiro.yml'
    arq.write_text(
        'titulo: T\n'
        'passos:\n'
        '  - { fala: "Salvamos.", acao: { clicar: "#salvar" } }\n'
        '  - { fala: "Ele aparece no pedido.", acao: { abrir: "/pedidos/novo" }, efeito: true,\n'
        '      origem: "app/Pedidos/Form.vue:42 lista clientes ativos" }\n', encoding='utf-8')

    r = carregar(arq)
    p1, p2 = r.capitulos[0].passos

    assert (p1.efeito, p1.origem) == (False, '')
    assert (p2.efeito, p2.origem, p2.fala) == (True, 'app/Pedidos/Form.vue:42 lista clientes ativos', 'Ele aparece no pedido.')


def test_efeito_que_nao_e_booleano_e_recusado(tmp_path):
    arq = tmp_path / 'roteiro.yml'
    arq.write_text('titulo: T\npassos:\n  - { fala: "x", acao: { clicar: "#a" }, efeito: "sim" }\n', encoding='utf-8')
    with pytest.raises(RoteiroInvalido, match='efeito precisa ser true ou false'):
        carregar(arq)


def test_destacar_aceita_seletor_ou_alvo_com_texto_e_recusa_sem_alvo(tmp_path):
    arq = tmp_path / 'roteiro.yml'
    arq.write_text('titulo: T\npassos:\n'
                   '  - { fala: "a", acao: { destacar: "#a" } }\n'
                   '  - { fala: "b", acao: { destacar: { alvo: "#b", texto: "Aqui" } } }\n', encoding='utf-8')
    assert [p.acao for p in carregar(arq).capitulos[0].passos] == [
        {'destacar': '#a'}, {'destacar': {'alvo': '#b', 'texto': 'Aqui'}}]

    arq.write_text('titulo: T\npassos:\n  - { fala: "c", acao: { destacar: { texto: "Aqui" } } }\n', encoding='utf-8')
    with pytest.raises(RoteiroInvalido, match='destacar precisa de um seletor ou de alvo'):
        carregar(arq)


def test_roteiro_le_o_estilo_quando_existe_e_fica_none_sem_ele(tmp_path):
    passos = 'passos:\n  - { fala: "Oi.", acao: { clicar: "#a" } }\n'
    com = escrever(tmp_path, 'titulo: T\nestilo: tutorial\n' + passos)
    assert carregar(com).estilo == 'tutorial'

    sem = escrever(tmp_path, 'titulo: T\n' + passos)
    assert carregar(sem).estilo is None
