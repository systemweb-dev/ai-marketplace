import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from pronuncia import extenso, falada  # noqa: E402


def test_extenso_cobre_dezenas_centenas_e_milhar():
    assert [extenso(n) for n in (1, 21, 100, 115, 1000, 1234, 2005)] == [
        'um', 'vinte e um', 'cem', 'cento e quinze', 'mil', 'mil duzentos e trinta e quatro', 'dois mil e cinco']


def test_sigla_e_real_viram_forma_falada():
    assert falada('CNPJ R$ 12,50') == 'cê ene pê jota doze reais e cinquenta centavos'
    assert falada('Custa R$ 1,00.') == 'Custa um real.'


def test_porcentagem_termo_em_ingles_e_simbolo():
    assert falada('100% no dashboard') == 'cem por cento no déchbord'
    assert falada('Faça o upload e/ou o download') == 'Faça o âploud e ou o dáunloud'


def test_sigla_que_se_le_como_palavra_e_texto_comum_ficam_iguais():
    assert falada('Pague com PIX e informe o CEP.') == 'Pague com PIX e informe o CEP.'
    assert falada('Abrimos o menu Clientes.') == 'Abrimos o menu Clientes.'


def test_login_e_email_soam_em_portugues():
    assert falada('Faça o login com seu e-mail.') == 'Faça o lóguin com seu i-mêil.'
    assert falada('Confira os e-mails.') == 'Confira os i-mêils.'


def test_barra_entre_palavras_vira_ou_mas_rota_e_data_ficam():
    assert falada('Veja o Status/Situação.') == 'Veja o Status ou Situação.'
    assert falada('Abrimos /clientes/novo em 05/12.') == 'Abrimos /clientes/novo em 05/12.'
    assert falada('Acesse http://localhost/painel/vendas.') == 'Acesse http://localhost/painel/vendas.'


def test_caixa_alta_comum_nao_e_sigla_mas_sigla_conhecida_e_soletrada():
    assert falada('Clique em NOVO e depois em OK.') == 'Clique em NOVO e depois em OK.'
    assert falada('Baixe o PDF pela API.') == 'Baixe o pê dê efe pela a pê i.'
    assert falada('Informe o ID e a UF.') == 'Informe o i dê e a u efe.'


def test_romano_de_capitulo_vira_numero():
    assert falada('Capítulo II: Pedidos') == 'Capítulo dois: Pedidos'
    assert falada('Parte IV e Fase XX.') == 'Parte quatro e Fase vinte.'


def test_centavo_de_um_digito_e_dezena():
    assert falada('R$ 2,5') == 'dois reais e cinquenta centavos'


def test_extenso_e_reais_em_milhoes():
    assert extenso(1_000_000) == 'um milhão'
    assert extenso(2_500_000) == 'dois milhões e quinhentos mil'
    assert extenso(1_234_567) == 'um milhão duzentos e trinta e quatro mil quinhentos e sessenta e sete'
    assert falada('R$ 1.500.000,00') == 'um milhão e quinhentos mil reais'
    assert falada('R$ 2.000.000,00') == 'dois milhões de reais'


import pytest  # noqa: E402
from pronuncia import silabavel  # noqa: E402


@pytest.mark.parametrize('palavra', ['OK', 'WEB', 'APP', 'LOG', 'NOVO', 'SAIR', 'TAG', 'BOT'])
def test_palavra_em_caixa_alta_que_se_le_como_palavra_e_silabavel(palavra):
    assert silabavel(palavra)


@pytest.mark.parametrize('sigla', ['XKQ', 'PRTB', 'BCDF', 'MVPQ'])
def test_sigla_inventada_sem_silaba_possivel_nao_e_silabavel(sigla):
    assert not silabavel(sigla)


def test_sigla_inventada_sem_silaba_e_soletrada_e_palavra_fica():
    assert falada('Abra o XKQ e clique em APP.') == 'Abra o xis cá quê e clique em APP.'


def test_plural_minusculo_de_sigla_soletra_a_base_e_mantem_o_s():
    assert falada('Baixe os PDFs.') == 'Baixe os pê dê efes.'
    assert falada('Veja os APPs.') == 'Veja os APPs.'


def test_caixa_alta_com_acento_fica_intocada():
    assert falada('NÃO salve agora.') == 'NÃO salve agora.'


from pronuncia import analisar, ler_glossario  # noqa: E402


def test_glossario_vence_a_lista_e_a_regra_e_casa_so_termo_inteiro():
    g = {'API': 'ápi', 'ZQX': 'zéquis'}
    assert falada('Use a API, o ZQX e a APIX.', g) == 'Use a ápi, o zéquis e a APIX.'


def test_glossario_aceita_hifen_e_varias_palavras_e_respeita_maiusculas():
    g = {'NF-e': 'nota fiscal eletrônica', 'Painel Geral': 'painel jeral'}
    assert falada('Emita a NF-e no Painel Geral, não no painel geral.', g) == \
        'Emita a nota fiscal eletrônica no painel jeral, não no painel geral.'


def test_texto_trocado_pelo_glossario_nao_e_reprocessado():
    assert falada('Veja a XYZ.', {'XYZ': 'NR sete e/ou PDF'}) == 'Veja a NR sete e/ou PDF.'


def test_analisar_devolve_cada_troca_uma_vez_com_a_origem():
    falado, trocas = analisar('O XKQ e o PDF. De novo o PDF, no dashboard.', {'XKQ': 'xiquê'})
    assert falado == 'O xiquê e o pê dê efe. De novo o pê dê efe, no déchbord.'
    assert trocas == [{'termo': 'XKQ', 'dito': 'xiquê', 'origem': 'glossario'},
                      {'termo': 'PDF', 'dito': 'pê dê efe', 'origem': 'lista'},
                      {'termo': 'dashboard', 'dito': 'déchbord', 'origem': 'termo'}]


def test_analisar_marca_a_sigla_soletrada_pela_regra_de_silaba():
    assert analisar('Abra o BCDF.')[1] == [{'termo': 'BCDF', 'dito': 'bê cê dê efe', 'origem': 'silaba'}]


def test_ler_glossario_mantem_texto_puro_e_ignora_comentario():
    g = ler_glossario('# termos do sistema\nNO: nó\nON: ón\n007: zero zero sete\n\nXKQ: "xiquê"\n')
    assert g == {'NO': 'nó', 'ON': 'ón', '007': 'zero zero sete', 'XKQ': 'xiquê'}


def test_ler_glossario_acusa_a_linha_sem_dois_pontos():
    with pytest.raises(ValueError, match='linha 2'):
        ler_glossario('XKQ: xiquê\nsem separador\n')


from pronuncia import candidatos  # noqa: E402


def test_candidatos_pega_caixa_alta_camel_digito_hifen_e_termo_ingles_sem_repetir():
    texto = 'Abra o ZQX no iPainel e no WhatsApp. Emita a NF-e, veja o B2B e o dashboard. ZQX de novo, OK.'
    assert candidatos(texto, {}) == ['ZQX', 'iPainel', 'WhatsApp', 'NF-e', 'B2B', 'dashboard', 'OK']


def test_candidatos_ignora_o_que_ja_esta_no_glossario_e_numero_puro():
    assert candidatos('O ZQX custa 150 e o XKQ também.', {'ZQX': 'zéquis'}) == ['XKQ']
