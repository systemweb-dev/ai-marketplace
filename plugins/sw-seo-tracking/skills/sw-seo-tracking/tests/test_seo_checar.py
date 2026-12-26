import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "scripts"))
from seo_checar import casa, checar  # noqa: E402

FIXTURES = os.path.join(AQUI, "fixtures")
SCRIPT = os.path.join(AQUI, "..", "scripts", "seo_checar.py")


def lista_de(nome):
    with open(os.path.join(FIXTURES, "paginas", nome + ".json"), encoding="utf-8") as arquivo:
        return json.load(arquivo)


class ProjetoCorrigido(unittest.TestCase):
    """Cada teste parte do projeto certo, planta um defeito e espera só a regra desse defeito."""

    def setUp(self):
        self.pasta = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.pasta)
        self.raiz = os.path.join(self.pasta, "projeto")
        shutil.copytree(os.path.join(FIXTURES, "seo_corrigido"), self.raiz)
        self.lista = lista_de("seo_corrigido")

    def trocar(self, caminho, antes, depois):
        completo = os.path.join(self.raiz, caminho)
        with open(completo, encoding="utf-8") as arquivo:
            texto = arquivo.read()
        self.assertIn(antes, texto)
        with open(completo, "w", encoding="utf-8") as arquivo:
            arquivo.write(texto.replace(antes, depois))

    def regras(self, nivel="problemas"):
        return sorted({achado["regra"] for achado in checar(self.raiz, self.lista)[nivel]})


class Paginas(ProjetoCorrigido):
    def test_o_projeto_corrigido_nao_tem_achado_nenhum(self):
        self.assertEqual(checar(self.raiz, self.lista), {"problemas": [], "opcionais": [], "nao_conferidos": []})

    def test_pagina_publica_sem_titulo(self):
        self.lista["pages"][1]["title"] = " "

        self.assertEqual(self.regras(), ["pagina_sem_titulo"])

    def test_duas_paginas_com_o_mesmo_titulo_dao_um_achado_com_as_duas_rotas(self):
        self.lista["pages"][1]["title"] = "Loja Exemplo"

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([a["regra"] for a in achados], ["titulo_repetido"])
        self.assertIn("/, /precos", achados[0]["detalhe"])

    def test_pagina_sem_descricao_e_descricao_repetida(self):
        self.lista["pages"][0]["description"] = ""
        self.assertEqual(self.regras(), ["pagina_sem_descricao"])

        self.lista["pages"][0]["description"] = self.lista["pages"][1]["description"]
        self.assertEqual(self.regras(), ["descricao_repetida"])

    def test_titulo_e_descricao_montados_pelo_codigo_nao_contam_como_repetidos(self):
        for rota in ("/blog/:slug", "/noticias/:slug"):
            self.lista["pages"].append({"route": rota, "file": "templates/home.html", "public": True,
                                        "title": "{{ post.titulo }}", "description": "{{ post.resumo }}",
                                        "canonical": "{{ post.url }}"})

        self.assertEqual(self.regras(), [])

    def test_achado_do_projeto_inteiro_aponta_para_arquivo_da_lista(self):
        with open(os.path.join(self.raiz, "templates", "avulsa.html"), "w", encoding="utf-8") as arquivo:
            arquivo.write("<html><head><title>Avulsa</title></head><body></body></html>")
        self.trocar("templates/base.html", '<meta property="og:image" content="https://exemplo.com/capa.png">', "")

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([(a["regra"], a["arquivo"]) for a in achados],
                         [("og_incompleto", "templates/base.html"), ("pagina_fora_da_lista", "templates/avulsa.html")])

    def test_pagina_que_nao_e_publica_nao_e_cobrada(self):
        self.lista["pages"][1].update(public=False, title="", description="", canonical="")

        self.assertEqual(self.regras(), [])

    def test_canonical_ausente_e_canonical_de_outra_pagina(self):
        self.lista["pages"][1]["canonical"] = ""
        self.assertEqual(self.regras(), ["canonical_ausente"])

        self.lista["pages"][1]["canonical"] = "https://exemplo.com/"
        self.assertEqual(self.regras(), ["canonical_de_outra_pagina"])

    def test_canonical_montado_pelo_codigo_nao_e_comparado(self):
        self.lista["pages"][1]["canonical"] = "{{ url_atual }}"

        self.assertEqual(self.regras(), [])

    def test_dois_canonicals_no_mesmo_arquivo(self):
        self.trocar("templates/base.html", '<link rel="canonical" href="{{ canonical }}">',
                    '<link rel="canonical" href="{{ canonical }}">\n<link rel="canonical" href="https://exemplo.com/">')

        self.assertEqual((self.regras(), self.regras("opcionais")), ([], ["canonical_duplicado"]))

    def test_arquivo_com_cara_de_pagina_fora_da_lista(self):
        self.lista["not_pages"] = []

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual({a["regra"] for a in achados if a["arquivo"] == "templates/emails/aviso.html"},
                         {"pagina_fora_da_lista", "imagem_sem_alt"})

    def test_noindex_no_layout_das_paginas_publicas(self):
        self.trocar("templates/base.html", '<meta charset="utf-8">',
                    '<meta charset="utf-8">\n<meta name="robots" content="noindex">')

        self.assertEqual(self.regras(), ["noindex_em_pagina_publica"])

    def test_projeto_sem_viewport_em_lugar_nenhum(self):
        self.trocar("templates/base.html", '<meta name="viewport" content="width=device-width, initial-scale=1">', "")

        self.assertEqual((self.regras(), self.regras("opcionais")), ([], ["viewport_ausente"]))

    def test_open_graph_incompleto_diz_o_que_falta(self):
        self.trocar("templates/base.html", '<meta property="og:image" content="https://exemplo.com/capa.png">', "")

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([(a["regra"], a["detalhe"]) for a in achados], [("og_incompleto", "falta og:image")])

    def test_imagem_sem_alt_e_link_sem_href_com_a_linha(self):
        self.trocar("templates/home.html", ' alt="Vitrine da loja"', "")
        self.trocar("templates/home.html", '<a href="/precos">', '<a onclick="ir()">')

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([(a["regra"], a["arquivo"], a["linha"]) for a in achados],
                         [("imagem_sem_alt", "templates/home.html", 5), ("link_sem_href", "templates/home.html", 6)])

    def test_sem_marca_do_twitter_e_opcional_e_nao_reprova(self):
        self.trocar("templates/base.html", '<meta name="twitter:card" content="summary_large_image">', "")

        self.assertEqual((self.regras(), self.regras("opcionais")), ([], ["twitter_ausente"]))


class Rastreamento(ProjetoCorrigido):
    def robots(self, texto):
        with open(os.path.join(self.raiz, "public", "robots.txt"), "w", encoding="utf-8") as arquivo:
            arquivo.write(texto)

    def test_robots_que_bloqueia_o_site_inteiro(self):
        self.robots("User-agent: *\nDisallow: /\n")

        self.assertEqual(self.regras(), ["robots_bloqueia_tudo"])

    def test_bloqueio_com_liberacao_ao_lado_nao_e_bloqueio_total(self):
        self.robots("User-agent: *\nDisallow: /\nAllow: /precos\n")

        self.assertEqual(self.regras(), [])

    def test_robots_que_bloqueia_estilo_e_script(self):
        for regra in ("Disallow: /assets/", "Disallow: /*.css$", "Disallow: /js"):
            self.robots("User-agent: *\n%s\n" % regra)

            self.assertEqual(self.regras(), ["robots_bloqueia_recursos"], regra)

    def test_robo_de_busca_de_ia_bloqueado_e_problema_e_o_de_treino_e_opcional(self):
        self.robots("User-agent: claude-searchbot\nDisallow: /\n\nUser-agent: GPTBot\nDisallow: /\n")

        resultado = checar(self.raiz, self.lista)

        self.assertEqual([(a["regra"], a["detalhe"]) for a in resultado["problemas"]],
                         [("robo_de_busca_ia_bloqueado", "claude-searchbot")])
        self.assertEqual([(a["regra"], a["detalhe"]) for a in resultado["opcionais"]],
                         [("robo_de_treino_bloqueado", "GPTBot")])

    def test_site_sem_robots_e_sem_sitemap_e_opcional(self):
        os.remove(os.path.join(self.raiz, "public", "robots.txt"))
        os.remove(os.path.join(self.raiz, "public", "sitemap.xml"))

        self.assertEqual((self.regras(), self.regras("opcionais")), ([], ["sem_robots", "sem_sitemap"]))

    def test_sitemap_com_rota_que_nao_existe(self):
        self.trocar("public/sitemap.xml", "https://exemplo.com/precos", "https://exemplo.com/antiga")

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([(a["regra"], a["detalhe"]) for a in achados],
                         [("rota_fora_do_sitemap", "/precos"), ("sitemap_rota_inexistente", "https://exemplo.com/antiga")])

    def test_rota_com_parametro_nao_e_cobrada_no_sitemap_mas_aceita_os_enderecos_dela(self):
        self.lista["pages"].append({"route": "/blog/:slug", "file": "templates/home.html", "public": True,
                                    "title": "{{ post.titulo }}", "description": "{{ post.resumo }}",
                                    "canonical": "{{ post.url }}"})
        self.trocar("public/sitemap.xml", "</urlset>", "<url><loc>https://exemplo.com/blog/primeiro</loc></url></urlset>")

        self.assertEqual(self.regras(), [])

    def test_sitemap_que_nao_e_xml_valido(self):
        self.trocar("public/sitemap.xml", "</urlset>", "")

        self.assertEqual(self.regras(), ["sitemap_invalido"])

    def test_indice_de_sitemaps_nao_vira_rota_inexistente(self):
        with open(os.path.join(self.raiz, "public", "sitemap-index.xml"), "w", encoding="utf-8") as arquivo:
            arquivo.write('<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                          "<sitemap><loc>https://exemplo.com/sitemap.xml</loc></sitemap></sitemapindex>")

        self.assertEqual(self.regras(), [])


class Llms(ProjetoCorrigido):
    def llms(self, texto):
        with open(os.path.join(self.raiz, "public", "llms.txt"), "w", encoding="utf-8") as arquivo:
            arquivo.write(texto)

    def test_site_sem_llms_txt_e_problema(self):
        os.remove(os.path.join(self.raiz, "public", "llms.txt"))

        self.assertEqual(self.regras(), ["llms_ausente"])

    def test_arquivo_que_nao_comeca_pelo_titulo(self):
        self.llms("Loja Exemplo\n\n## Páginas\n\n- [Início](https://exemplo.com/)\n")

        self.assertEqual(self.regras(), ["llms_sem_titulo"])

    def test_item_de_lista_sem_link_dentro_de_uma_secao(self):
        self.llms("# Loja Exemplo\n\n- item livre antes das seções\n\n## Páginas\n\n- Preços sem link\n")

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([(a["regra"], a["linha"]) for a in achados], [("llms_item_sem_link", 7)])

    def test_link_para_rota_que_nao_existe(self):
        self.llms("# Loja Exemplo\n\n## Páginas\n\n- [Antiga](https://exemplo.com/antiga.md)\n- [Preços](/precos)\n")

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([(a["regra"], a["detalhe"]) for a in achados],
                         [("llms_link_inexistente", "https://exemplo.com/antiga.md")])

    def test_link_e_conferido_mesmo_quando_todo_canonical_e_montado_pelo_codigo(self):
        for pagina in self.lista["pages"]:
            pagina["canonical"] = "{{ canonical }}"
        self.llms("# Loja Exemplo\n\n## Páginas\n\n- [Antiga](https://exemplo.com/antiga)\n")

        self.assertEqual(self.regras(), ["llms_link_inexistente"])

    def test_a_linha_do_titulo_que_falta_e_a_da_primeira_linha_com_texto(self):
        self.llms("\n\nLoja Exemplo\n")

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([(a["regra"], a["linha"]) for a in achados], [("llms_sem_titulo", 3)])

    def test_link_para_outro_site_nao_e_conferido(self):
        self.llms("# Loja Exemplo\n\n## Fora\n\n- [Ajuda](https://ajuda.exemplo.org/artigo)\n")

        self.assertEqual(self.regras(), [])

    def test_versao_em_markdown_da_pagina_inicial_e_aceita(self):
        self.llms("# Loja Exemplo\n\n## Páginas\n\n- [Início](https://exemplo.com/index.html.md)\n")

        self.assertEqual(self.regras(), [])

    def test_o_molde_da_skill_segue_o_formato(self):
        with open(os.path.join(AQUI, "..", "assets", "llms.txt"), encoding="utf-8") as arquivo:
            self.llms(arquivo.read().replace("https://SEU-SITE", "https://exemplo.com"))

        self.assertEqual(self.regras(), [])


class DadoEstruturado(ProjetoCorrigido):
    def test_bloco_que_nao_e_json_valido(self):
        self.trocar("templates/base.html", '"url": "https://exemplo.com/"}', '"url": "https://exemplo.com/",}')

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([(a["regra"], a["arquivo"], a["linha"]) for a in achados],
                         [("jsonld_invalido", "templates/base.html", 15)])

    def test_tipo_sem_o_campo_obrigatorio_diz_qual_falta(self):
        self.trocar("templates/precos.html", '"name": "Plano Pro", ', "")

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([(a["regra"], a["detalhe"]) for a in achados], [("jsonld_campo_obrigatorio", "Product sem name")])

    def test_bloco_montado_pelo_codigo_nao_e_cobrado_por_campo(self):
        self.trocar("templates/precos.html", '"name": "Plano Pro", ', '"oferta": "{{ plano.oferta }}", ')

        self.assertEqual(self.regras(), [])

    def test_tipo_aposentado_e_opcional_em_json_ld_e_em_microdata(self):
        self.trocar("templates/precos.html", "<h1>Preços</h1>",
                    '<h1>Preços</h1>\n<div itemscope itemtype="https://schema.org/HowTo"></div>')
        self.trocar("templates/precos.html", '{"@type": "Product"', '{"@type": "FAQPage"}, {"@type": "Product"')

        resultado = checar(self.raiz, self.lista)

        self.assertEqual(resultado["problemas"], [])
        self.assertEqual(sorted((a["regra"], a["detalhe"]) for a in resultado["opcionais"]),
                         [("tipo_aposentado", "FAQPage"), ("tipo_aposentado", "HowTo")])

    def test_site_sem_dado_estruturado_nenhum_e_opcional(self):
        for caminho in ("templates/base.html", "templates/precos.html"):
            self.trocar(caminho, "application/ld+json", "text/plain")

        self.assertEqual((self.regras(), self.regras("opcionais")), ([], ["sem_dado_estruturado"]))


class Gabarito(unittest.TestCase):
    def test_o_projeto_com_defeitos_devolve_cada_regra_plantada(self):
        resultado = checar(os.path.join(FIXTURES, "seo_solto"), lista_de("seo_solto"))

        self.assertEqual(sorted({a["regra"] for a in resultado["problemas"]}), [
            "canonical_de_outra_pagina", "imagem_sem_alt", "jsonld_campo_obrigatorio", "jsonld_invalido",
            "link_sem_href", "llms_item_sem_link", "llms_link_inexistente", "llms_sem_titulo",
            "noindex_em_pagina_publica", "pagina_fora_da_lista", "pagina_sem_descricao", "robo_de_busca_ia_bloqueado",
            "robots_bloqueia_recursos", "robots_bloqueia_tudo", "rota_fora_do_sitemap", "sitemap_rota_inexistente",
            "titulo_repetido"])
        self.assertEqual(sorted({a["regra"] for a in resultado["opcionais"]}), [
            "h1_ausente_ou_repetido", "lang_ausente", "robo_de_treino_bloqueado", "tipo_aposentado", "twitter_ausente"])

    def test_arquivo_de_terceiros_nao_aparece_em_achado_nenhum(self):
        resultado = checar(os.path.join(FIXTURES, "seo_solto"), lista_de("seo_solto"))

        self.assertEqual([a for a in resultado["problemas"] + resultado["opcionais"] if "vendor" in a["arquivo"]], [])

    def test_toda_regra_usada_pelo_script_esta_no_arquivo_de_regras_e_vice_versa(self):
        with open(SCRIPT, encoding="utf-8") as arquivo:
            usadas = set(re.findall(r'achado\("(\w+)"', arquivo.read())) | {"pagina_sem_titulo", "titulo_repetido",
                                                                           "pagina_sem_descricao", "descricao_repetida", "canonical_ausente"}
        with open(os.path.join(AQUI, "..", "references", "seo", "regras.json"), encoding="utf-8") as arquivo:
            do_script = {regra["id"] for regra in json.load(arquivo)["regras"] if regra["confere"] == "script"}

        self.assertEqual(usadas, do_script)

    def test_os_scripts_nao_criam_arquivo_no_projeto(self):
        def arquivos(raiz):
            return sorted(os.path.join(pasta, nome) for pasta, _, nomes in os.walk(raiz) for nome in nomes)

        with tempfile.TemporaryDirectory() as pasta:
            raiz = os.path.join(pasta, "projeto")
            shutil.copytree(os.path.join(FIXTURES, "seo_solto"), raiz)
            antes = arquivos(raiz)

            subprocess.run([sys.executable, os.path.join(AQUI, "..", "scripts", "seo_inventario.py"), raiz],
                           capture_output=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
            subprocess.run([sys.executable, SCRIPT, raiz, "--paginas", os.path.join(FIXTURES, "paginas", "seo_solto.json")],
                           capture_output=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))

            self.assertEqual(arquivos(raiz), antes)


class PaginaSolta(unittest.TestCase):
    def test_pagina_solta_sem_idioma_e_com_dois_h1_e_opcional(self):
        opcionais = checar(os.path.join(FIXTURES, "seo_solto"), lista_de("seo_solto"))["opcionais"]

        self.assertEqual({a["regra"] for a in opcionais if a["arquivo"] == "precos.html"}
                         & {"h1_ausente_ou_repetido", "lang_ausente"}, {"h1_ausente_ou_repetido", "lang_ausente"})


class Rotas(unittest.TestCase):
    def test_rota_com_parametro_casa_com_o_caminho_real(self):
        self.assertTrue(casa("/blog/:slug", "/blog/primeiro-post/"))
        self.assertTrue(casa("/blog/{slug}", "/blog/primeiro-post"))
        self.assertTrue(casa("/", "/"))
        self.assertFalse(casa("/blog/:slug", "/blog"))
        self.assertFalse(casa("/precos", "/precos/anual"))


class LinhaDeComando(unittest.TestCase):
    def rodar(self, raiz, lista):
        return subprocess.run([sys.executable, SCRIPT, raiz, "--paginas", lista], capture_output=True, text=True)

    def test_projeto_corrigido_sai_0(self):
        saida = self.rodar(os.path.join(FIXTURES, "seo_corrigido"), os.path.join(FIXTURES, "paginas", "seo_corrigido.json"))

        self.assertEqual(saida.returncode, 0, saida.stdout)
        self.assertEqual(json.loads(saida.stdout), {"problemas": [], "opcionais": [], "nao_conferidos": []})

    def test_projeto_com_defeito_sai_2(self):
        saida = self.rodar(os.path.join(FIXTURES, "seo_solto"), os.path.join(FIXTURES, "paginas", "seo_solto.json"))

        self.assertEqual(saida.returncode, 2)
        self.assertGreater(len(json.loads(saida.stdout)["problemas"]), 0)

    def test_lista_que_aponta_para_arquivo_inexistente_sai_2_e_nao_diz_que_esta_certo(self):
        with tempfile.TemporaryDirectory() as pasta:
            lista = lista_de("seo_corrigido")
            lista["pages"][0]["file"] = "templates/nao_existe.html"
            caminho = os.path.join(pasta, "paginas.json")
            with open(caminho, "w", encoding="utf-8") as arquivo:
                json.dump(lista, arquivo)

            saida = self.rodar(os.path.join(FIXTURES, "seo_corrigido"), caminho)

        self.assertEqual(saida.returncode, 2)
        self.assertEqual(json.loads(saida.stdout)["problemas"][0]["regra"], "lista_de_paginas_invalida")
        self.assertIn("templates/nao_existe.html", json.loads(saida.stdout)["problemas"][0]["detalhe"])

    def test_lista_vazia_ou_ilegivel_sai_2(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "paginas.json")
            for conteudo in ('{"pages": []}', "isto não é json"):
                with open(caminho, "w", encoding="utf-8") as arquivo:
                    arquivo.write(conteudo)

                saida = self.rodar(os.path.join(FIXTURES, "seo_corrigido"), caminho)

                self.assertEqual(saida.returncode, 2, conteudo)
                self.assertEqual(json.loads(saida.stdout)["problemas"][0]["regra"], "lista_de_paginas_invalida")

    def test_sem_a_lista_sai_2_com_o_modo_de_usar(self):
        saida = subprocess.run([sys.executable, SCRIPT, os.path.join(FIXTURES, "seo_corrigido")],
                               capture_output=True, text=True)

        self.assertEqual(saida.returncode, 2)
        self.assertIn("uso: seo_checar.py", saida.stderr)


class ProvaContraOArquivo(ProjetoCorrigido):
    def test_lista_diz_canonical_mas_nenhum_arquivo_tem_a_marca(self):
        self.trocar("templates/base.html", '<link rel="canonical" href="{{ canonical }}">', "")

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual({a["regra"] for a in achados}, {"canonical_ausente"})
        self.assertIn("nenhum arquivo", achados[0]["detalhe"])

    def test_lista_diz_descricao_mas_nenhum_arquivo_tem_a_marca(self):
        self.trocar("templates/base.html", '<meta name="description" content="{{ description }}">', "")

        self.assertEqual(self.regras(), ["pagina_sem_descricao"])

    def test_lista_diz_titulo_mas_nenhum_arquivo_tem_a_marca(self):
        self.trocar("templates/base.html", "<title>{% block title %}{% endblock %}</title>", "")
        for pagina in ("home", "precos"):
            with open(os.path.join(self.raiz, "templates", pagina + ".html"), encoding="utf-8") as arquivo:
                linhas = [linha for linha in arquivo if "block title" not in linha]
            with open(os.path.join(self.raiz, "templates", pagina + ".html"), "w", encoding="utf-8") as arquivo:
                arquivo.writelines(linhas)

        self.assertEqual(self.regras(), ["pagina_sem_titulo"])

    def test_campo_definido_pelo_codigo_nao_e_cobrado_e_sai_como_nao_conferido(self):
        self.trocar("templates/base.html", '<link rel="canonical" href="{{ canonical }}">', "")
        for pagina in self.lista["pages"]:
            pagina["set_in_code"] = ["canonical"]

        resultado = checar(self.raiz, self.lista)

        self.assertEqual(resultado["problemas"], [])
        self.assertEqual(resultado["nao_conferidos"], [{"rota": "/", "campos": ["canonical"]},
                                                       {"rota": "/precos", "campos": ["canonical"]}])

    def test_valor_escrito_no_arquivo_diferente_do_da_lista(self):
        self.trocar("templates/home.html", "{% block title %}Loja Exemplo{% endblock %}", "{% block title %}Outro nome{% endblock %}")

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([(a["regra"], a["arquivo"], a["linha"]) for a in achados],
                         [("lista_diverge_do_arquivo", "templates/home.html", 2)])
        self.assertIn("Outro nome", achados[0]["detalhe"])

    def test_noindex_de_proposito_declarado_na_lista_nao_e_cobrado(self):
        self.trocar("templates/base.html", '<meta charset="utf-8">', '<meta charset="utf-8">\n<meta name="robots" content="noindex">')
        self.lista["noindex_ok"] = ["templates/base.html"]

        self.assertEqual(self.regras(), [])

    def test_robots_montado_pelo_codigo_nao_e_cobrado_e_none_e(self):
        self.trocar("templates/base.html", '<meta charset="utf-8">',
                    '<meta charset="utf-8">\n<meta name="robots" content="{{ filtro ? \'noindex\' : \'index\' }}">')
        self.assertEqual(self.regras(), [])

        self.trocar("templates/base.html", "{{ filtro ? 'noindex' : 'index' }}", "none")
        self.assertEqual(self.regras(), ["noindex_em_pagina_publica"])

    def test_endereco_de_compartilhamento_vazio_conta_como_ausente(self):
        self.trocar("templates/base.html", '<meta property="og:url" content="{{ canonical }}">', '<meta property="og:url" content="">')

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([(a["regra"], a["detalhe"]) for a in achados], [("og_incompleto", "falta og:url")])

    def test_caminho_com_ponto_barra_e_o_mesmo_arquivo(self):
        self.lista["pages"][0]["file"] = "./templates/home.html"
        self.lista["shared"] = ["./templates/base.html"]

        self.assertEqual(self.regras(), [])

    def test_arquivo_que_o_inventario_nao_leu_reprova(self):
        with open(os.path.join(self.raiz, "templates", "enorme.html"), "w", encoding="utf-8") as arquivo:
            arquivo.write("<html>" + "x" * 3_000_000 + "</html>")

        self.assertEqual(self.regras(), ["arquivo_nao_lido"])


class RastreamentoDaRevisao(ProjetoCorrigido):
    def test_disallow_com_asterisco_tambem_bloqueia_tudo(self):
        with open(os.path.join(self.raiz, "public", "robots.txt"), "w", encoding="utf-8") as arquivo:
            arquivo.write("User-agent: *\nDisallow: /*\n")

        self.assertEqual(self.regras(), ["robots_bloqueia_tudo"])

    def llms(self, linha):
        with open(os.path.join(self.raiz, "public", "llms.txt"), "w", encoding="utf-8") as arquivo:
            arquivo.write("# Loja Exemplo\n\n## Páginas\n\n%s\n" % linha)

    def test_link_de_email_no_llms_nao_e_rota(self):
        self.llms("- [Contato](mailto:oi@exemplo.com)")

        self.assertEqual(self.regras(), [])

    def test_rota_que_termina_em_html_e_aceita_no_llms(self):
        self.lista["pages"][1].update(route="/precos.html", canonical="https://exemplo.com/precos.html")
        self.trocar("public/sitemap.xml", "https://exemplo.com/precos", "https://exemplo.com/precos.html")
        self.llms("- [Preços](https://exemplo.com/precos.html)")

        self.assertEqual(self.regras(), [])

    def test_marcador_do_molde_esquecido_no_llms(self):
        self.llms("- [Início](https://SEU-SITE/)")

        self.assertEqual(self.regras(), ["llms_link_inexistente"])


class ListaMalformada(unittest.TestCase):
    def test_tipo_errado_na_lista_vira_achado_e_nao_derruba(self):
        for defeito in ({"shared": None}, {"not_pages": "a.html"}, {"noindex_ok": [1]}, {"pages": [{"route": "/", "file": ["a"]}]},
                        {"pages": [{"route": "/", "file": "templates/home.html", "set_in_code": "title"}]}):
            lista = dict(lista_de("seo_corrigido"), **defeito)
            with tempfile.TemporaryDirectory() as pasta:
                caminho = os.path.join(pasta, "paginas.json")
                with open(caminho, "w", encoding="utf-8") as arquivo:
                    json.dump(lista, arquivo)

                saida = subprocess.run([sys.executable, SCRIPT, os.path.join(FIXTURES, "seo_corrigido"), "--paginas", caminho],
                                       capture_output=True, text=True)

            self.assertEqual(saida.returncode, 2, (defeito, saida.stderr))
            self.assertEqual(json.loads(saida.stdout)["problemas"][0]["regra"], "lista_de_paginas_invalida", defeito)


if __name__ == "__main__":
    unittest.main()
