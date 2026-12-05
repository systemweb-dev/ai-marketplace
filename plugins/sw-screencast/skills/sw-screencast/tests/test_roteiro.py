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
