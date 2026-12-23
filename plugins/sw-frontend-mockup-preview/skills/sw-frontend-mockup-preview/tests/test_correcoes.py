"""Carimbo, validação e bloco de correções: funções puras, sem servidor."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))

import correcoes  # noqa: E402

PAGINA = """<html><body>
<section class="variation is-active" data-title="V1">
  <div class="card"><p>um</p></div>
  <div class="card destaque"><p>dois</p></div>
</section>
<section class="variation" data-title="V2">
  <template><div class="card">molde</div></template>
  <div class="card"><p>três</p></div>
  <img src="a.png"/>
  <div
     class="card"><p>quatro</p></div>
  <svg><linearGradient id="g"></linearGradient></svg>
</section>
</body></html>"""


class Carimbar(unittest.TestCase):
    def test_carimba_o_segundo_cartao_da_primeira_variacao(self):
        novo, carimbo = correcoes.carimbar(PAGINA, 1, "div", 2, 2, ["card", "destaque"], "h7")

        self.assertEqual(carimbo, "h7")
        self.assertIn('<div data-hz="h7" class="card destaque"><p>dois</p>', novo)
        self.assertEqual(novo.replace(' data-hz="h7"', ""), PAGINA)

    def test_carimba_a_celula_certa_de_uma_tabela(self):
        tabela = PAGINA.replace('<div class="card"><p>um</p></div>',
                                "<table><tr><td>a</td><td>b</td></tr><tr><td>c</td><td>d</td></tr></table>", 1)

        novo, _ = correcoes.carimbar(tabela, 1, "td", 3, 4, [], "h9")

        self.assertIn('<td data-hz="h9">c</td>', novo)

    def test_conta_por_variacao_e_ignora_o_template(self):
        novo, _ = correcoes.carimbar(PAGINA, 2, "div", 1, 2, ["card"], "h8")

        self.assertIn('<div data-hz="h8" class="card"><p>três</p>', novo)
        self.assertNotIn('data-hz="h8" class="card">molde', novo)

    def test_atributo_em_varias_linhas_recebe_o_carimbo_logo_depois_da_tag(self):
        novo, _ = correcoes.carimbar(PAGINA, 2, "div", 2, 2, ["card"], "h9")

        self.assertIn('<div data-hz="h9"\n     class="card"><p>quatro</p>', novo)

    def test_tag_de_svg_e_comparada_em_minusculas(self):
        novo, _ = correcoes.carimbar(PAGINA, 2, "lineargradient", 1, 1, [], "h10")

        self.assertIn('<linearGradient data-hz="h10" id="g">', novo)

    def test_ordem_zero_carimba_a_propria_variacao(self):
        novo, _ = correcoes.carimbar(PAGINA, 2, "section", 0, 0, [], "h11")

        self.assertIn('<section data-hz="h11" class="variation" data-title="V2">', novo)

    def test_total_diferente_e_recusado(self):
        with self.assertRaises(correcoes.Conflito):
            correcoes.carimbar(PAGINA, 1, "div", 2, 3, ["card", "destaque"], "h7")

    def test_classe_do_arquivo_que_a_tela_nao_mandou_e_recusada(self):
        with self.assertRaises(correcoes.Conflito):
            correcoes.carimbar(PAGINA, 1, "div", 2, 2, ["card"], "h7")

    def test_classe_a_mais_na_tela_nao_impede(self):
        novo, _ = correcoes.carimbar(PAGINA, 1, "div", 1, 2, ["card", "is-active"], "h7")

        self.assertIn('<div data-hz="h7" class="card"><p>um</p>', novo)

    def test_elemento_ja_carimbado_reaproveita_o_carimbo(self):
        uma_vez, _ = correcoes.carimbar(PAGINA, 1, "div", 1, 2, ["card"], "h7")

        duas_vezes, carimbo = correcoes.carimbar(uma_vez, 1, "div", 1, 2, ["card"], "h99")

        self.assertEqual((carimbo, duas_vezes), ("h7", uma_vez))

    def test_crlf_fica_como_estava(self):
        pagina = PAGINA.replace("\n", "\r\n")

        novo, _ = correcoes.carimbar(pagina, 1, "div", 2, 2, ["card", "destaque"], "h7")

        self.assertEqual(novo.replace(' data-hz="h7"', ""), pagina)

    def test_lista_os_carimbos_que_estao_no_arquivo(self):
        novo, _ = correcoes.carimbar(PAGINA, 1, "div", 1, 2, ["card"], "h7")

        self.assertEqual(correcoes.carimbos(novo), {"h7"})


PEDIDO = {"variacao": 1, "titulo": "V1", "trecho": "dois", "tecnica": "Respiro",
          "tag": "div", "ordem": 2, "total": 2, "classes": ["card", "destaque"],
          "regras": [{"sufixo": "", "declaracoes": {"padding": "24px min(32px, 8vw)", "gap": "16px"}},
                     {"sufixo": " > *", "declaracoes": {"border-color": "transparent"}}]}


def correcao(numero=7, **troca):
    limpa = correcoes.validar(dict(PEDIDO, **troca))
    limpa.pop("tela")
    return {"id": numero, "alvo": f"h{numero}", "perdida": False, **limpa}


class Validar(unittest.TestCase):
    def test_pedido_valido_volta_limpo_com_os_dados_da_tela_separados(self):
        limpa = correcoes.validar(dict(PEDIDO, intruso="x"))

        self.assertEqual(limpa["tela"], {"tag": "div", "ordem": 2, "total": 2, "classes": ["card", "destaque"]})
        self.assertEqual(limpa["regras"][0]["declaracoes"]["gap"], "16px")
        self.assertNotIn("intruso", limpa)

    def test_propriedade_fora_da_lista_e_recusada(self):
        regras = [{"sufixo": "", "declaracoes": {"position": "fixed"}}]

        with self.assertRaisesRegex(ValueError, "position"):
            correcoes.validar(dict(PEDIDO, regras=regras))

    def test_valor_que_fecha_a_regra_e_recusado(self):
        for valor in ("1px; } body { display: none", "1px } x {", "red /* x", "url(<x>)"):
            with self.subTest(valor=valor), self.assertRaises(ValueError):
                correcoes.validar(dict(PEDIDO, regras=[{"sufixo": "", "declaracoes": {"padding": valor}}]))

    def test_sufixo_livre_e_recusado(self):
        regras = [{"sufixo": " > div:nth-of-type(2)", "declaracoes": {"gap": "8px"}}]

        with self.assertRaisesRegex(ValueError, "sufixo"):
            correcoes.validar(dict(PEDIDO, regras=regras))

    def test_nome_de_tecnica_que_fecharia_o_comentario_e_recusado(self):
        with self.assertRaises(ValueError):
            correcoes.validar(dict(PEDIDO, tecnica="x */ body{display:none} /*"))

    def test_cor_relativa_e_sombra_com_barra_sao_aceitas(self):
        regras = [{"sufixo": "", "declaracoes": {
            "background-color": "color-mix(in srgb, currentColor 7%, transparent)",
            "box-shadow": "0 6px 18px rgb(0 0 0 / .12)"}}]

        self.assertEqual(len(correcoes.validar(dict(PEDIDO, regras=regras))["regras"]), 1)


class Bloco(unittest.TestCase):
    def test_bloco_so_tem_seletor_de_carimbo(self):
        html = correcoes.reescrever_bloco(PAGINA, [correcao()])

        css = html[html.index("<style data-hz-correcoes>"):html.index("</style>", html.index("data-hz-correcoes"))]
        seletores = [linha.split(" {")[0] for linha in css.splitlines() if "{" in linha]
        self.assertEqual(seletores, ['[data-hz="h7"]', '[data-hz="h7"] > *'])
        self.assertIn("padding: 24px min(32px, 8vw) !important;", css)
        self.assertIn("/* c7 · Respiro · variação 1 */", css)

    def test_bloco_entra_antes_do_fim_do_body(self):
        html = correcoes.reescrever_bloco(PAGINA, [correcao()])

        self.assertTrue(html.endswith("</style>\n</body></html>"))

    def test_gravar_e_apagar_devolve_o_arquivo_original(self):
        com_bloco = correcoes.reescrever_bloco(PAGINA, [correcao()])

        self.assertEqual(correcoes.reescrever_bloco(com_bloco, []), PAGINA)

    def test_reescrever_troca_o_bloco_em_vez_de_empilhar(self):
        uma = correcoes.reescrever_bloco(PAGINA, [correcao(7)])

        duas = correcoes.reescrever_bloco(uma, [correcao(7), correcao(8, tecnica="Sombra direcional")])

        self.assertEqual(duas.count("<style data-hz-correcoes>"), 1)
        self.assertIn('[data-hz="h8"]', duas)

    def test_correcao_que_perdeu_o_alvo_sai_do_bloco(self):
        html = correcoes.reescrever_bloco(PAGINA, [dict(correcao(), perdida=True)])

        self.assertEqual(html, PAGINA)


if __name__ == "__main__":
    unittest.main()
