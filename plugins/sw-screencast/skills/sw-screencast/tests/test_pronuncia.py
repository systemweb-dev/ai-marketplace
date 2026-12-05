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
