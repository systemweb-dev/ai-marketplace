import tabela

TABELA = ("<table><thead><tr><th>A pergunta</th><th>A <b>letra</b></th></tr></thead>"
          "<tbody><tr><td>Compra falha?</td><td>Atomicidade</td></tr><tr><td>Estoque?</td><td>Consistência</td></tr></tbody></table>")


def test_tabela_ganha_o_nome_da_coluna_em_cada_celula_e_o_cartao():
    # Act
    saida = tabela.rotular(f"<p>antes</p>{TABELA}<p>depois</p>")
    # Assert
    assert saida.startswith('<p>antes</p><div class="tab"><table>') and saida.endswith("</table></div><p>depois</p>")
    assert saida.count('<td data-label="A pergunta">') == 2 and saida.count('<td data-label="A letra">') == 2


def test_tabela_sem_cabecalho_so_ganha_o_cartao():
    # Arrange
    crua = "<table><tr><td>a</td><td>b</td></tr></table>"
    # Act
    saida = tabela.rotular(crua)
    # Assert
    assert saida == f'<div class="tab">{crua}</div>'


def test_celula_com_atributo_e_nome_com_aspas_sao_preservados():
    # Arrange
    crua = ('<table><thead><tr><th>"Pergunta"</th></tr></thead>'
            '<tbody><tr><td class="x">a</td></tr></tbody></table>')
    # Act
    saida = tabela.rotular(crua)
    # Assert
    assert '<td data-label="&quot;Pergunta&quot;" class="x">a</td>' in saida


def test_texto_sem_tabela_nao_muda():
    # Arrange
    texto = "<p>sem tabela</p>"
    # Act / Assert
    assert tabela.rotular(texto) == texto
