import json
import os
import subprocess
import tempfile
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "scripts"))
from seo_inventario import fatos, inventariar, robots  # noqa: E402

FIXTURES = os.path.join(AQUI, "fixtures")
SCRIPT = os.path.join(AQUI, "..", "scripts", "seo_inventario.py")


def do_arquivo(*partes):
    with open(os.path.join(FIXTURES, *partes), encoding="utf-8") as arquivo:
        return fatos(arquivo.read())


class PaginaSolta(unittest.TestCase):
    def setUp(self):
        self.fato = do_arquivo("seo_solto", "precos.html")

    def test_acha_o_titulo_e_ignora_o_title_de_dentro_do_svg(self):
        self.assertEqual(self.fato["titles"], [{"linha": 5, "valor": "Loja Exemplo"}])

    def test_meta_dentro_de_comentario_nao_conta(self):
        self.assertNotIn("description", self.fato["metas"])

    def test_devolve_canonical_e_robots_com_a_linha(self):
        self.assertEqual(self.fato["canonical"], [{"linha": 7, "valor": "https://exemplo.com/"}])
        self.assertEqual(self.fato["metas"]["robots"], [{"linha": 8, "valor": "noindex, follow"}])

    def test_imagem_com_alt_vazio_tem_alt_e_a_sem_alt_e_listada(self):
        self.assertEqual(self.fato["imagens_sem_alt"], [23])

    def test_link_sem_href_e_listado_e_o_com_href_nao(self):
        self.assertEqual(self.fato["links_sem_href"], [25])

    def test_conta_os_h1_e_ve_que_falta_o_idioma(self):
        self.assertEqual((self.fato["h1"], self.fato["html"], self.fato["lang"]), (2, True, None))


class PaginaInicial(unittest.TestCase):
    def setUp(self):
        self.fato = do_arquivo("seo_solto", "index.html")

    def test_junta_as_marcas_de_compartilhamento_pelo_nome(self):
        self.assertEqual(sorted(self.fato["og"]), ["og:description", "og:image", "og:title", "og:type", "og:url"])
        self.assertEqual(self.fato["og"]["og:title"], {"linha": 9, "valor": "Loja Exemplo"})

    def test_lista_o_idioma_alternativo(self):
        self.assertEqual(self.fato["hreflang"], [{"linha": 13, "lang": "en", "valor": "https://exemplo.com/en/"}])

    def test_le_o_idioma_do_html(self):
        self.assertEqual(self.fato["lang"], "pt-BR")


class Modelos(unittest.TestCase):
    def test_o_layout_devolve_a_expressao_que_monta_o_valor(self):
        fato = do_arquivo("seo_corrigido", "templates", "base.html")

        self.assertEqual(fato["titles"], [{"linha": 6, "valor": "{% block title %}{% endblock %}"}])
        self.assertEqual(fato["metas"]["description"], [{"linha": 7, "valor": "{{ description }}"}])
        self.assertFalse(fato["estende"])

    def test_a_pagina_que_estende_o_layout_e_marcada(self):
        fato = do_arquivo("seo_corrigido", "templates", "home.html")

        self.assertEqual((fato["estende"], fato["html"], fato["h1"]), (True, False, 1))

    def test_atributo_ligado_ao_codigo_conta_como_presente(self):
        fato = fatos('<img :alt="foto.legenda" src="a.png">\n<a :href="rota">x</a>\n<img alt={legenda} src={a} />\n'
                     '<a href={rota}>y</a>')

        self.assertEqual((fato["imagens_sem_alt"], fato["links_sem_href"]), ([], []))

    def test_marca_com_atributos_espalhados_nao_e_julgada(self):
        fato = fatos('<img {...props} />\n<a v-bind="attrs">x</a>\n<img <?= $attrs ?>>')

        self.assertEqual((fato["imagens_sem_alt"], fato["links_sem_href"]), ([], []))

    def test_sinal_de_maior_dentro_de_atributo_nao_corta_a_marca(self):
        fato = fatos('<img src="<?= $foto->url ?>" alt="<?= $foto->legenda ?>">')

        self.assertEqual(fato["imagens_sem_alt"], [])


class DadoEstruturado(unittest.TestCase):
    def setUp(self):
        self.fato = do_arquivo("seo_solto", "precos.html")

    def test_separa_o_bloco_quebrado_dos_validos(self):
        self.assertEqual([(b["linha"], b["valido"]) for b in self.fato["jsonld"]], [(9, False), (12, True), (15, True)])

    def test_devolve_o_tipo_e_os_campos_de_cada_item(self):
        self.assertEqual(self.fato["jsonld"][2]["itens"], [{"tipo": "Product", "campos": ["description"]}])

    def test_le_os_itens_de_dentro_do_graph(self):
        itens = do_arquivo("seo_corrigido", "templates", "precos.html")["jsonld"][0]["itens"]

        self.assertEqual([item["tipo"] for item in itens], ["Product", "BreadcrumbList"])

    def test_bloco_montado_pelo_codigo_nao_e_julgado(self):
        fato = fatos('<script type="application/ld+json">{"@type": "Product", "name": "{{ nome }}"}</script>')

        self.assertEqual(fato["jsonld"], [{"linha": 1, "valido": None, "itens": [{"tipo": "Product", "campos": None}]}])

    def test_acha_o_tipo_escrito_em_microdata(self):
        self.assertEqual(self.fato["microdata"], [{"linha": 27, "tipo": "HowTo"}])


class Projeto(unittest.TestCase):
    def setUp(self):
        self.inventario = inventariar(os.path.join(FIXTURES, "seo_solto"))

    def test_lista_os_arquivos_de_pagina_e_deixa_os_de_terceiros_de_fora(self):
        self.assertEqual([f["arquivo"] for f in self.inventario["arquivos"]], ["contato.html", "index.html", "precos.html"])

    def test_le_os_grupos_do_robots_com_agentes_seguidos_no_mesmo_grupo(self):
        robots = self.inventario["robots"][0]

        self.assertEqual(robots["grupos"], [
            {"agentes": ["*"], "allow": [], "disallow": ["/"]},
            {"agentes": ["OAI-SearchBot", "GPTBot"], "allow": [], "disallow": ["/"]},
            {"agentes": ["Bingbot"], "allow": [], "disallow": ["/assets/"]},
        ])
        self.assertEqual(robots["sitemaps"], ["https://exemplo.com/sitemap.xml"])

    def test_le_os_enderecos_do_sitemap(self):
        self.assertEqual(self.inventario["sitemaps"], [{"arquivo": "sitemap.xml", "valido": True, "urls": [
            "https://exemplo.com/", "https://exemplo.com/antiga"]}])

    def test_devolve_o_texto_do_llms_txt(self):
        self.assertEqual(self.inventario["llms"][0]["arquivo"], "llms.txt")
        self.assertIn("Preços sem link", self.inventario["llms"][0]["texto"])

    def test_projeto_sem_pagina_devolve_tudo_vazio(self):
        vazio = inventariar(os.path.join(FIXTURES, "vazio"))

        self.assertEqual(vazio, {"arquivos": [], "robots": [], "sitemaps": [], "llms": [], "nao_lidos": []})


class LinhaDeComando(unittest.TestCase):
    def rodar(self, *argumentos):
        return subprocess.run([sys.executable, SCRIPT, *argumentos], capture_output=True, text=True)

    def test_duas_execucoes_dao_a_mesma_saida(self):
        primeira = self.rodar(os.path.join(FIXTURES, "seo_solto"))
        segunda = self.rodar(os.path.join(FIXTURES, "seo_solto"))

        self.assertEqual(primeira.returncode, 0)
        self.assertEqual(primeira.stdout, segunda.stdout)
        self.assertEqual(sorted(json.loads(primeira.stdout)), ["arquivos", "llms", "nao_lidos", "robots", "sitemaps"])

    def test_pasta_que_nao_existe_sai_2_com_o_modo_de_usar(self):
        saida = self.rodar(os.path.join(FIXTURES, "nao_existe"))

        self.assertEqual(saida.returncode, 2)
        self.assertIn("uso: seo_inventario.py", saida.stderr)


class CasosDaRevisao(unittest.TestCase):
    def projeto(self, **arquivos):
        pasta = tempfile.mkdtemp()
        self.addCleanup(__import__("shutil").rmtree, pasta)
        for nome, conteudo in arquivos.items():
            with open(os.path.join(pasta, nome.replace("__", ".")), "wb") as arquivo:
                arquivo.write(conteudo if isinstance(conteudo, bytes) else conteudo.encode("utf-8"))
        return inventariar(pasta)

    def test_sitemap_valido_numa_linha_so_de_3000_caracteres(self):
        urls = "".join("<url><loc>https://exemplo.com/p%d</loc></url>" % n for n in range(80))
        inventario = self.projeto(sitemap__xml='<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">%s</urlset>' % urls)

        self.assertEqual((inventario["sitemaps"][0]["valido"], len(inventario["sitemaps"][0]["urls"])), (True, 80))

    def test_json_ld_valido_numa_linha_longa(self):
        dado = json.dumps({"@type": "Organization", "name": "x" * 2500})
        fato = fatos('<script type="application/ld+json">\n%s\n</script>' % dado)

        self.assertEqual([(b["valido"], b["itens"][0]["tipo"]) for b in fato["jsonld"]], [(True, "Organization")])

    def test_json_ld_escrito_por_funcao_do_codigo_nao_e_invalido(self):
        for corpo in ("{JSON.stringify(schema)}", "{!! json_encode($schema) !!}", "@json($schema)", ""):
            fato = fatos('<script type="application/ld+json">%s</script>' % corpo)

            self.assertEqual([b["valido"] for b in fato["jsonld"]], [None], corpo)

    def test_tipo_nulo_ou_numerico_nao_derruba(self):
        fato = fatos('<script type="application/ld+json">[{"@type": null}, {"@type": 3}, {"@type": ["Product", 1]}]</script>')

        self.assertEqual([item["tipo"] for item in fato["jsonld"][0]["itens"]], ["Product"])

    def test_funcao_com_seta_num_atributo_nao_corta_a_marca(self):
        fato = fatos('<a onClick={() => go()} href="/precos">x</a>\n<img onError={() => { go() }} alt="Vitrine" src="/v.png" />\n'
                     '<a {% if a > b %}class="x"{% endif %} href="/y">y</a>')

        self.assertEqual((fato["links_sem_href"], fato["imagens_sem_alt"]), ([], []))

    def test_alt_sem_valor_conta_como_alt_vazio(self):
        fato = fatos('<img src="a.png" alt>\n<img alt src="b.png">\n<img src="c.png" data-alt="x">')

        self.assertEqual(fato["imagens_sem_alt"], [3])

    def test_imagem_de_um_ponto_de_rastreamento_nao_e_cobrada(self):
        fato = fatos('<noscript><img height="1" width="1" style="display:none" src="https://rastreador.exemplo/tr"/></noscript>'
                     '\n<img width="100" height="1" src="fio.png">')

        self.assertEqual(fato["imagens_sem_alt"], [2])

    def test_titulo_definido_num_bloco_da_pagina_filha_aparece(self):
        fato = fatos('{% extends "base.html" %}\n{% block title %}Preços | Loja{% endblock %}')

        self.assertEqual(fato["titles"], [{"linha": 2, "valor": "Preços | Loja"}])

    def test_layout_com_title_e_bloco_devolve_um_titulo_so(self):
        fato = fatos("<title>{% block title %}Loja{% endblock %}</title>")

        self.assertEqual(len(fato["titles"]), 1)

    def test_linha_em_branco_entre_agentes_nao_abre_grupo_novo(self):
        grupos = robots("User-agent: OAI-SearchBot\n\n# busca\nUser-agent: *\nDisallow: /\n")["grupos"]

        self.assertEqual(grupos, [{"agentes": ["OAI-SearchBot", "*"], "allow": [], "disallow": ["/"]}])

    def test_robots_com_marca_invisivel_no_comeco_e_lido(self):
        inventario = self.projeto(robots__txt=b"\xef\xbb\xbfUser-agent: *\nDisallow: /\n")

        self.assertEqual(inventario["robots"][0]["grupos"], [{"agentes": ["*"], "allow": [], "disallow": ["/"]}])

    def test_pagina_em_codificacao_antiga_e_lida(self):
        inventario = self.projeto(legado__html="<html><head><title>Promoção</title></head><body><img src='a.png'></body></html>"
                                  .encode("latin-1"))

        self.assertEqual([(f["arquivo"], f["imagens_sem_alt"]) for f in inventario["arquivos"]], [("legado.html", [1])])

    def test_arquivo_grande_demais_vai_para_a_lista_de_nao_lidos(self):
        inventario = self.projeto(enorme__html="<html>" + "x" * 3_000_000 + "</html>")

        self.assertEqual((inventario["arquivos"], inventario["nao_lidos"]), ([], ["enorme.html"]))


if __name__ == "__main__":
    unittest.main()
