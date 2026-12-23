"""A tela do harness: estado na URL, comparar, larguras, atalhos, fontes, direção, e a conversa
pela tela (comentários, escolha, achado que aponta o elemento).

Executa o JavaScript real do harness num Chrome headless. Uma "sonda" (script extra antes do
</body>) roda depois do harness, faz as perguntas e escreve a resposta em JSON num <pre>, que o
teste lê do `--dump-dom`. Os testes de conversa sobem o serve.py de verdade, em processo.
Pulam sozinhos quando não há Chrome na máquina.
"""
import html as html_mod
import json
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "scripts"))

import serve  # noqa: E402

CASCA = (RAIZ / "assets" / "harness.html").read_text(encoding="utf-8")
CHROME = next((c for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)),
              None)
KNOB = {"id": "acento", "tipo": "range", "min": 0, "max": 1, "passo": 0.1, "padrao": 0.5}


def pagina(*secoes, estilo=""):
    inicio = CASCA.index("      <section class=\"variation is-active\"")
    fim = CASCA.index("      <!-- Duplicate for more variations:")
    html = CASCA[:inicio] + "\n".join(secoes) + "\n" + CASCA[fim:]
    return html.replace("</style>", estilo + "\n</style>", 1) if estilo else html


def secao(n, corpo="<p>texto</p>", ativa=False, knobs=None):
    classe = "variation is-active" if ativa else "variation"
    atributo = f" data-knobs='{json.dumps(knobs)}'" if knobs else ""
    return f'      <section class="{classe}" data-title="V{n}" data-desc="d"{atributo}>{corpo}</section>'


TRES = [secao(1, "<h2>Título um</h2><p>corpo um</p>", ativa=True, knobs=[KNOB]),
        secao(2, "<h2>Título dois</h2><p>corpo dois</p>"),
        secao(3, "<h2>Título três</h2><p>corpo três</p>")]

ROTAS = secao(1, """
  <nav><button data-ir="lista">Lista</button><button data-ir="detalhe">Detalhe</button>
       <button data-ir="relatorio">Relatório</button><button data-abre="filtros">Filtros</button></nav>
  <div data-tela="lista"><p>lista</p></div>
  <div data-tela="detalhe" hidden><p>detalhe</p></div>
  <aside data-gaveta="filtros" hidden><p>filtros</p><button data-fecha>Fechar</button></aside>""", ativa=True)


def com_sonda(html, corpo_js, espera=600):
    sonda = ("<script>setTimeout(async () => { let r; try { r = await (async () => {"
             + corpo_js + "})(); } catch (e) { r = {erro: String(e)}; }"
             " const p = document.createElement('pre'); p.id = 'sonda';"
             " p.textContent = JSON.stringify(r); document.body.appendChild(p); }, "
             + str(espera) + ");</script>\n</body>")
    return html.replace("</body>", sonda, 1)


def resposta(dom):
    m = re.search(r'<pre id="sonda">(.*?)</pre>', dom, re.S)
    if not m:
        raise AssertionError("a sonda não respondeu:\n" + dom[-1500:])
    return json.loads(html_mod.unescape(m.group(1)))


@unittest.skipUnless(CHROME, "sem Chrome na máquina")
class Tela(unittest.TestCase):
    """Aberto como arquivo: tudo que não depende do servidor."""

    def sondar(self, html, corpo_js, consulta=""):
        pasta = Path(tempfile.mkdtemp())
        (pasta / "index.html").write_text(com_sonda(html, corpo_js), encoding="utf-8")
        r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
                            "--window-size=1400,900", "--virtual-time-budget=3000", "--dump-dom",
                            (pasta / "index.html").as_uri() + consulta],
                           capture_output=True, text=True, timeout=60)
        return resposta(r.stdout)

    def test_cada_clique_vai_para_a_url(self):
        """O live-reload recarrega a mesma URL: é assim que a tela não volta ao início a cada edição."""
        r = self.sondar(pagina(*TRES), "activate(1); setVw('mobile'); setTheme('dark'); return location.search;")

        self.assertIn("v=2", r)
        self.assertIn("vw=mobile", r)
        self.assertIn("theme=dark", r)

    def test_estado_inicial_da_url_nao_e_apagado_ao_carregar(self):
        r = self.sondar(pagina(*TRES), """return {url: location.search, ativa,
            vw: stage.dataset.vw, tema: frame.dataset.theme};""", "?v=2&vw=tablet&theme=dark")

        self.assertIn("v=2", r["url"])
        self.assertIn("vw=tablet", r["url"])
        self.assertIn("theme=dark", r["url"])
        self.assertEqual([r["ativa"], r["vw"], r["tema"]], [1, "tablet", "dark"])

    def test_knob_mudado_vai_para_a_url_e_o_padrao_nao(self):
        r = self.sondar(pagina(*TRES), """
            const antes = location.search;
            aplicarKnob(variations[0], lerKnobs(variations[0]).lista[0], 0.8);
            return [antes, location.search];""")

        self.assertNotIn("k=", r[0])
        self.assertIn("k=acento:0.8", r[1])

    def test_comparar_mostra_todas_e_nenhuma_aba_ativa(self):
        r = self.sondar(pagina(*TRES), """return {
            visiveis: variations.filter(v => getComputedStyle(v).display !== 'none').length,
            abasAtivas: document.querySelectorAll('.hz-tab.is-active').length,
            url: location.search};""", "?comparar=1")

        self.assertEqual(r["visiveis"], 3)
        self.assertEqual(r["abasAtivas"], 0)
        self.assertIn("comparar=1", r["url"])

    def test_clicar_numa_aba_sai_do_comparar(self):
        r = self.sondar(pagina(*TRES), """
            document.querySelectorAll('.hz-tab')[2].click();
            return {comparando: comparando(), visiveis: variations.filter(v => getComputedStyle(v).display !== 'none').length};""",
            "?comparar=1")

        self.assertEqual(r, {"comparando": False, "visiveis": 1})

    def test_painel_mostra_uma_aba_por_vez(self):
        r = self.sondar(pagina(*TRES), """
            const visiveis = () => Array.from(document.querySelectorAll('.hz-pane')).filter(p => !p.hidden).map(p => p.id);
            const antes = visiveis();
            $('hz-aba-direcao').click();
            return {antes, depois: visiveis(), marcada: $('hz-aba-direcao').getAttribute('aria-selected')};""")

        self.assertEqual(r, {"antes": ["hz-pane-ajustes"], "depois": ["hz-pane-direcao"], "marcada": "true"})

    def test_aba_ajustes_conta_os_knobs_da_variacao(self):
        r = self.sondar(pagina(*TRES), """const um = $('hz-conta-ajustes').textContent;
            activate(1); return [um, $('hz-conta-ajustes').textContent];""")

        self.assertEqual(r, ["1", ""])

    def test_selo_do_detector_abre_a_aba_do_detector(self):
        r = self.sondar(pagina(*TRES), "$('hz-detector-selo').click(); return !$('hz-pane-detector').hidden;")

        self.assertTrue(r)

    def test_no_comparar_o_painel_mostra_so_a_coluna_clicada(self):
        r = self.sondar(pagina(*TRES), """
            const antes = caption.textContent;
            variations[2].querySelector('p').dispatchEvent(new PointerEvent('pointerdown', {bubbles: true}));
            return {antes, depois: caption.textContent,
                    foco: variations.map(v => v.hasAttribute('data-foco')),
                    botoes: document.querySelectorAll('#hz-escolha button').length,
                    knobs: document.querySelectorAll('#hz-knobs .hz-knob').length,
                    comparando: comparando()};""", "?comparar=1")

        self.assertIn("V1", r["antes"])
        self.assertIn("V3", r["depois"])
        self.assertEqual(r["foco"], [False, False, True])
        self.assertEqual(r["botoes"], 1)
        self.assertEqual(r["knobs"], 0, "V3 não tem knobs; os de V1 não podem continuar ali")
        self.assertTrue(r["comparando"])

    def test_fora_do_comparar_nenhuma_coluna_fica_em_foco(self):
        r = self.sondar(pagina(*TRES), "setComparar(false); return variations.some(v => v.hasAttribute('data-foco'));",
                        "?comparar=1")

        self.assertFalse(r)

    def test_largura_total_nao_tem_margem_nem_moldura(self):
        js = """const f = getComputedStyle(frame), w = getComputedStyle(stage.parentElement);
                return [f.borderTopWidth, f.borderTopLeftRadius, w.paddingLeft, f.paddingLeft];"""

        self.assertEqual(self.sondar(pagina(*TRES), js, "?vw=full"), ["0px", "0px", "0px", "0px"])
        self.assertEqual(self.sondar(pagina(*TRES), js, "?vw=full&limpo=1"), ["0px", "0px", "0px", "0px"])
        self.assertNotEqual(self.sondar(pagina(*TRES), js, "?vw=desktop"), ["0px", "0px", "0px", "0px"])

    def test_largura_livre_pela_url_e_desliga_ao_escolher_uma_fixa(self):
        r = self.sondar(pagina(*TRES), """
            const ligado = {w: Math.round(stage.getBoundingClientRect().width), medida: $('hz-medida').textContent,
                            sw: $('hz-livre').checked, url: location.search};
            setVw('mobile');
            return {ligado, depois: {sw: $('hz-livre').checked, estilo: stage.style.width, vw: stage.dataset.vw}};""",
            "?vw=livre&w=700")

        self.assertEqual(r["ligado"]["w"], 700)
        self.assertEqual(r["ligado"]["medida"], "700px")
        self.assertTrue(r["ligado"]["sw"])
        self.assertIn("w=700", r["ligado"]["url"])
        self.assertEqual(r["depois"], {"sw": False, "estilo": "", "vw": "mobile"})

    def test_largura_livre_tem_limite_minimo(self):
        r = self.sondar(pagina(*TRES), "return Math.round(stage.getBoundingClientRect().width);", "?vw=livre&w=10")

        self.assertEqual(r, 280)

    def test_atalhos_e_campo_de_texto_nao_dispara_atalho(self):
        r = self.sondar(pagina(*TRES), """
            const tecla = (k, alvo = document.body) => alvo.dispatchEvent(new KeyboardEvent('keydown', {key: k, bubbles: true}));
            tecla('ArrowRight'); const aba = ativa;
            tecla('t'); const tema = frame.dataset.theme;
            tecla('2'); const vw = stage.dataset.vw;
            tecla('t', $('hz-fonte-corpo')); const temaDepoisDoCampo = frame.dataset.theme;
            tecla('c'); const comp = comparando();
            return {aba, tema, vw, temaDepoisDoCampo, comp};""")

        self.assertEqual(r, {"aba": 1, "tema": "dark", "vw": "tablet", "temaDepoisDoCampo": "dark", "comp": True})

    def test_restaurar_volta_os_knobs_ao_padrao(self):
        r = self.sondar(pagina(*TRES), """
            aplicarKnob(variations[0], lerKnobs(variations[0]).lista[0], 0.9);
            $('hz-knobs-restaurar').click();
            return {valor: variations[0].style.getPropertyValue('--k-acento'),
                    faixa: document.querySelector('#hz-knobs input[type=range]').value};""")

        self.assertEqual(r, {"valor": "0.5", "faixa": "0.5"})

    def test_restaurar_some_quando_nao_ha_knobs(self):
        r = self.sondar(pagina(*TRES), "activate(1); return $('hz-knobs-restaurar').hidden;")

        self.assertTrue(r)

    def test_fonte_de_titulo_muda_so_os_titulos(self):
        r = self.sondar(pagina(*TRES), """
            await aplicarFonte('titulo', 'system-ui');
            const s = variations[0];
            return {h2: getComputedStyle(s.querySelector('h2')).fontFamily,
                    p: getComputedStyle(s.querySelector('p')).fontFamily, url: location.search};""")

        self.assertIn("system-ui", r["h2"])
        self.assertNotIn("system-ui", r["p"].split(",")[0])
        self.assertIn("font-titulo=system-ui", r["url"])

    def test_fonte_de_corpo_nao_muda_os_titulos(self):
        r = self.sondar(pagina(*TRES), """
            await aplicarFonte('corpo', 'system-ui');
            const s = variations[0];
            return {h2: getComputedStyle(s.querySelector('h2')).fontFamily,
                    p: getComputedStyle(s.querySelector('p')).fontFamily};""")

        self.assertTrue(r["p"].startswith("system-ui"))
        self.assertFalse(r["h2"].startswith("system-ui"))

    def test_nome_de_fonte_invalido_e_recusado_sem_carregar_nada(self):
        r = self.sondar(pagina(*TRES), """
            let pedidos = 0;
            linkGoogle = () => { pedidos++; return Promise.resolve(); };   // sem rede no teste
            await aplicarFonte('corpo', "Inter'); @import url(x");
            return {erro: $('hz-fonte-estado').hasAttribute('data-erro'), pedidos,
                    marcado: frame.hasAttribute('data-fonte-corpo')};""")

        self.assertEqual(r, {"erro": True, "pedidos": 0, "marcado": False})

    def test_nome_de_fonte_valido_pede_ao_google_fonts(self):
        r = self.sondar(pagina(*TRES), """
            const pedidos = [];
            linkGoogle = familia => { pedidos.push(familia); return Promise.resolve(); };
            await aplicarFonte('titulo', 'Bricolage Grotesque');
            return {pedidos, marcado: frame.getAttribute('data-fonte-titulo'), url: location.search};""")

        self.assertEqual(r["pedidos"], ["Bricolage+Grotesque:wght@400;500;600;700;800"])
        self.assertEqual(r["marcado"], "Bricolage Grotesque")
        self.assertIn("font-titulo=Bricolage+Grotesque", r["url"])

    def test_familia_sem_os_pesos_cai_no_pedido_so_com_o_nome(self):
        r = self.sondar(pagina(*TRES), """
            const pedidos = [];
            linkGoogle = familia => { pedidos.push(familia);
              return familia.includes(':') ? Promise.reject() : Promise.resolve(); };
            await aplicarFonte('corpo', 'Instrument Serif');
            return {pedidos, marcado: frame.getAttribute('data-fonte-corpo')};""")

        self.assertEqual(r["pedidos"], ["Instrument+Serif:wght@400;500;600;700;800", "Instrument+Serif"])
        self.assertEqual(r["marcado"], "Instrument Serif")

    def test_fonte_que_nao_existe_avisa_e_nao_aplica(self):
        r = self.sondar(pagina(*TRES), """
            linkGoogle = () => Promise.reject();
            await aplicarFonte('corpo', 'Fonte Inventada');
            return {erro: $('hz-fonte-estado').textContent, marcado: frame.hasAttribute('data-fonte-corpo')};""")

        self.assertIn("não existe no Google Fonts", r["erro"])
        self.assertFalse(r["marcado"])

    def test_direcao_le_a_paleta_renderizada(self):
        corpo = '<div class="bloco"><p>texto</p></div>'
        estilo = ".bloco { background: #123456; } .bloco p { color: #fedcba; }"
        r = self.sondar(pagina(secao(1, corpo, ativa=True), estilo=estilo),
                        "return Array.from(document.querySelectorAll('#hz-direcao .hz-cor')).map(c => c.title);")

        self.assertIn("#123456", r)
        self.assertIn("#fedcba", r)

    def test_direcao_inclui_o_fundo_do_canvas_quando_a_variacao_nao_tem_fundo(self):
        r = self.sondar(pagina(secao(1, "<p>x</p>", ativa=True)),
                        "return Array.from(document.querySelectorAll('#hz-direcao .hz-cor')).map(c => c.title);")

        self.assertIn("#f8fafc", r)

    def test_direcao_ignora_cor_transparente(self):
        estilo = ".bloco { background: rgb(1 2 3 / 0.1); }"
        r = self.sondar(pagina(secao(1, '<div class="bloco">x</div>', ativa=True), estilo=estilo),
                        "return Array.from(document.querySelectorAll('#hz-direcao .hz-cor')).map(c => c.title);")

        self.assertNotIn("#010203", r)

    def test_sem_servidor_o_rodape_de_lote_some(self):
        r = self.sondar(pagina(*TRES), "return $('hz-lote').hidden;")
        self.assertTrue(r)

    def test_sem_servidor_comentar_e_escolher_ficam_desligados(self):
        r = self.sondar(pagina(*TRES), """return {comentar: $('hz-comentar').disabled,
            escolher: document.querySelector('#hz-escolha button').disabled};""")

        self.assertEqual(r, {"comentar": True, "escolher": True})

    def test_roteador_data_ir_troca_a_tela_da_variacao(self):
        r = self.sondar(pagina(ROTAS), """
            document.querySelector('[data-ir="detalhe"]').click();
            const aberta = n => !document.querySelector('[data-tela="' + n + '"]').hidden;
            return {lista: aberta('lista'), detalhe: aberta('detalhe'),
                    atual: document.querySelector('[data-ir="detalhe"]').getAttribute('aria-current'),
                    antiga: document.querySelector('[data-ir="lista"]').getAttribute('aria-current')};""")

        self.assertEqual(r, {"lista": False, "detalhe": True, "atual": "page", "antiga": None})

    def test_roteador_destino_que_nao_existe_vira_toast_de_proxima_tela(self):
        r = self.sondar(pagina(ROTAS), """
            document.querySelector('[data-ir="relatorio"]').click();
            return {texto: $('mk-toast').textContent, visivel: !$('mk-toast').hidden, conta: toastConta};""")

        self.assertEqual(r, {"texto": "próxima tela: Relatório", "visivel": True, "conta": 1})

    def test_roteador_data_abre_abre_a_gaveta_e_esc_fecha(self):
        r = self.sondar(pagina(ROTAS), """
            const g = document.querySelector('[data-gaveta="filtros"]');
            document.querySelector('[data-abre="filtros"]').click();
            const aberta = !g.hidden && !!document.querySelector('.mk-fundo');
            document.body.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));
            return {aberta, fechada: g.hidden && !document.querySelector('.mk-fundo')};""")

        self.assertEqual(r, {"aberta": True, "fechada": True})

    def test_roteador_fundo_e_data_fecha_fecham_a_gaveta(self):
        r = self.sondar(pagina(ROTAS), """
            const g = document.querySelector('[data-gaveta="filtros"]');
            const abrir = () => document.querySelector('[data-abre="filtros"]').click();
            abrir(); document.querySelector('.mk-fundo').click(); const peloFundo = g.hidden;
            abrir(); g.querySelector('[data-fecha]').click(); const peloBotao = g.hidden;
            return {peloFundo, peloBotao, fundos: document.querySelectorAll('.mk-fundo').length};""")

        self.assertEqual(r, {"peloFundo": True, "peloBotao": True, "fundos": 0})

    def test_roteador_hidden_vence_o_display_do_mockup(self):
        html = pagina(secao(1, """<style>.g { display: flex } .t { display: grid }</style>
          <div class="t" data-tela="a"><p>a</p></div><div class="t" data-tela="b" hidden><p>b</p></div>
          <aside class="g" data-gaveta="x" hidden><p>x</p></aside><div class="g" data-modal="y" hidden><p>y</p></div>""",
                                ativa=True))
        r = self.sondar(html, """
            const d = s => getComputedStyle(document.querySelector(s)).display;
            return [d('[data-tela="b"]'), d('[data-gaveta="x"]'), d('[data-modal="y"]'), d('[data-tela="a"]')];""")

        self.assertEqual(r, ["none", "none", "none", "grid"])

    def test_painel_pula_direto_para_cada_estado_do_fluxo(self):
        html = pagina(secao(1, """<button data-ir="login">Entrar</button>
          <div data-tela="login" data-nome="Login"><p>login</p></div>
          <div data-tela="erro" data-nome="Senha errada" hidden><p>erro</p></div>
          <div data-tela="ok" data-nome="Entrou" hidden><p>ok</p></div>""", ativa=True))
        r = self.sondar(html, """
            const botoes = [...document.querySelectorAll('#hz-knobs [data-ir-tela]')];
            const nome = b => b.querySelector('.hz-tela-nome').textContent;
            const rotulos = botoes.map(nome);
            botoes.find(b => nome(b) === 'Senha errada').click();
            const visiveis = [...document.querySelectorAll('[data-tela]')].filter(t => !t.hidden).map(t => t.dataset.tela);
            const marcado = botoes.filter(b => b.classList.contains('is-active')).map(nome);
            return {rotulos, visiveis, marcado};""")

        self.assertEqual(r, {"rotulos": ["Login", "Senha errada", "Entrou"], "visiveis": ["erro"], "marcado": ["Senha errada"]})

    def test_opcoes_do_painel_nao_quebram_o_texto_em_duas_linhas(self):
        telas = "".join(f'<div data-tela="t{i}" data-nome="{n}"{"" if i == 0 else " hidden"}><p>{n}</p></div>'
                        for i, n in enumerate(["Entrar", "Senha errada", "Conta bloqueada", "Esqueci a senha",
                                               "Link enviado", "Senha nova", "Entrou"]))
        knob = {"id": "marca", "tipo": "steps", "opcoes": ["discreta", "bem grande no fundo"], "padrao": "discreta"}
        r = self.sondar(pagina(secao(1, telas, ativa=True, knobs=[knob])), """
            setPainel(true);
            const alto = b => b.getBoundingClientRect().height;
            const quebrados = lista => { const linha = Math.min(...lista.map(alto)); return lista.filter(b => alto(b) > linha + 1).map(b => b.textContent); };
            const botoes = [...document.querySelectorAll('#hz-knobs .hz-seg button')];
            const nomes = [...document.querySelectorAll('#hz-knobs .hz-tela-nome')];
            return {quantos: botoes.length + nomes.length, quebrados: [...quebrados(botoes), ...quebrados(nomes)]};""")

        self.assertEqual(r, {"quantos": 9, "quebrados": []})

    def test_miniatura_da_tela_herda_o_tom_de_erro_ou_sucesso(self):
        html = pagina(secao(1, """<div data-tela="a"><p>a</p></div><div data-tela="b" data-tom="erro" hidden></div>
          <div data-tela="c" data-tom="ok" hidden></div>""", ativa=True))
        r = self.sondar(html, "return [...document.querySelectorAll('#hz-knobs [data-ir-tela]')].map(b => b.dataset.tom || '');")

        self.assertEqual(r, ["", "erro", "ok"])

    def test_variacao_com_uma_tela_so_nao_ganha_seletor(self):
        r = self.sondar(pagina(*TRES), "return document.querySelectorAll('#hz-knobs [data-ir-tela]').length;")

        self.assertEqual(r, 0)

    def test_gaveta_e_modal_abrem_na_area_visivel_mesmo_com_a_tela_rolada(self):
        html = pagina(secao(1, """<div style="height: 3000px">alto</div>
          <button data-abre="g">Gaveta</button><button data-abre="m">Modal</button>
          <aside data-gaveta="g" hidden><p>g</p></aside><div data-modal="m" hidden><p>m</p></div>""", ativa=True))
        r = self.sondar(html, """
            stage.parentElement.scrollTop = 1e6; window.scrollTo(0, 1e6);
            const dentro = s => { const t = document.querySelector(s).getBoundingClientRect().top;
                                  return t >= 0 && t < innerHeight; };
            document.querySelector('[data-abre="g"]').click(); const g = dentro('[data-gaveta="g"]');
            document.querySelector('[data-abre="m"]').click(); const m = dentro('[data-modal="m"]');
            return {g, m};""")

        self.assertEqual(r, {"g": True, "m": True})

    def test_erro_do_detector_tambem_marca_o_ponto_do_menu(self):
        r = self.sondar(pagina(*TRES), """
            mostrarDetector({achados: [{severidade: 'falha', regra: 'r', linha: 1, trecho: 'zz', dica: 'd'}], variacoes: 3});
            mostrarDetector({erro: 'o servidor caiu'});
            return [$('hz-ponto-mais').dataset.estado, $('hz-ponto-detector').dataset.estado];""")

        self.assertEqual(r, ["erro", "erro"])

    def test_abre_em_largura_total_com_o_painel_fechado(self):
        r = self.sondar(pagina(*TRES), "return {vw: stage.dataset.vw, painel: document.body.dataset.painel, url: location.search};")

        self.assertEqual(r, {"vw": "full", "painel": "fechado", "url": ""})

    def test_desligar_a_largura_livre_volta_para_total(self):
        r = self.sondar(pagina(*TRES), """
            livreSw.checked = false;
            livreSw.dispatchEvent(new Event('change'));
            return {vw: stage.dataset.vw, url: location.search};""", "?vw=livre&w=700")

        self.assertEqual(r, {"vw": "full", "url": ""})

    def test_menu_mais_guarda_os_quatro_controles_e_repete_o_detector(self):
        r = self.sondar(pagina(*TRES), """
            const menu = $('hz-menu');
            const dentro = ['hz-comparar', 'hz-livre', 'hz-comentar', 'hz-detector-selo'].map(id => menu.contains($(id)));
            const fechado = menu.hidden;
            $('hz-mais').click();
            const aberto = !menu.hidden;
            document.body.click();
            mostrarDetector({achados: [], variacoes: 3});
            return {dentro, fechado, aberto, fechaFora: menu.hidden, ponto: $('hz-ponto-mais').dataset.estado};""")

        self.assertEqual(r, {"dentro": [True, True, True, True], "fechado": True, "aberto": True,
                             "fechaFora": True, "ponto": "limpo"})


@unittest.skipUnless(CHROME, "sem Chrome na máquina")
class Conversa(unittest.TestCase):
    """Servido pelo serve.py: comentários, escolha e achado que aponta o elemento."""

    def setUp(self):
        # Sem o script do live-reload: a conexão dele nunca fecha e o tempo virtual do
        # Chrome headless não avançaria até a sonda.
        self._snippet, serve.RELOAD_SNIPPET = serve.RELOAD_SNIPPET, b""
        self.pasta = Path(tempfile.mkdtemp())
        self.servidor = serve.ThreadingServer(("127.0.0.1", 0), serve.make_handler(self.pasta))
        threading.Thread(target=self.servidor.serve_forever, daemon=True).start()
        self.base = f"http://127.0.0.1:{self.servidor.server_address[1]}/"

    def tearDown(self):
        self.servidor.shutdown()
        self.servidor.server_close()
        serve.RELOAD_SNIPPET = self._snippet

    def sondar(self, html, corpo_js, consulta=""):
        (self.pasta / "index.html").write_text(com_sonda(html, corpo_js, espera=1200), encoding="utf-8")
        r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
                            "--window-size=1400,900", "--virtual-time-budget=4000", "--dump-dom",
                            self.base + consulta], capture_output=True, text=True, timeout=60)
        return resposta(r.stdout)

    def test_janela_abre_no_clique_com_o_bloco_redesenhar(self):
        r = self.sondar(pagina(secao(1, '<p class="alvo">card</p>', ativa=True)), """
            setComentando(true);
            variations[0].querySelector('.alvo').click();
            return {aberta: !$('hz-balao').hidden,
                    redesenhar: [...$('hz-j-redesenhar').children].map(b => b.textContent),
                    versoes: $('hz-j-versoes').querySelector('.is-active').textContent,
                    rotulo: $('hz-comentar').textContent.trim(),
                    refazer: !!$('hz-balao-refazer')};""")

        self.assertEqual(r, {"aberta": True, "refazer": False, "versoes": "3", "rotulo": "Editar",
                             "redesenhar": ["Mudar a disposição", "Mudar o visual", "Mudar os dois"]})

    def test_redesenhar_vira_pedido_na_fila_com_modo_e_quantidade(self):
        r = self.sondar(pagina(secao(1, '<p class="alvo">card</p>', ativa=True)), """
            setComentando(true);
            variations[0].querySelector('.alvo').click();
            [...$('hz-j-versoes').children].find(b => b.textContent === '5').click();
            $('hz-j-redesenhar').children[1].click();
            await new Promise(ok => setTimeout(ok, 300));
            return {lista: $('hz-com-lista').textContent, fechou: $('hz-balao').hidden};""")

        gravado = json.loads((self.pasta / ".mockup" / "comentarios.json").read_text(encoding="utf-8"))
        self.assertEqual((gravado[0]["acao"], gravado[0]["modo"], gravado[0]["versoes"], gravado[0]["seletor"]),
                         ("redesenhar", "visual", 5, "p.alvo"))
        self.assertIn("Mudar o visual · 5 versões", r["lista"])
        self.assertTrue(r["fechou"])

    def test_corrigir_lista_os_11_incomodos_e_diz_quem_resolve(self):
        r = self.sondar(pagina(secao(1, '<p class="alvo">card</p>', ativa=True)), """
            const itens = [...$('hz-j-corrigir').children];
            return {total: itens.length, primeiro: itens[0].textContent,
                    naHora: itens.filter(b => b.textContent.endsWith('na hora')).length,
                    agente: itens.filter(b => b.textContent.endsWith('agente')).length};""")

        self.assertEqual(r, {"total": 11, "primeiro": "Tá apertado, coladona hora", "naHora": 5, "agente": 6})

    def test_incomodo_do_agente_mostra_a_tecnica_e_vira_pedido_com_os_passos(self):
        r = self.sondar(pagina(secao(1, '<div class="alvo"><h2>Vendas</h2><p>12</p></div>', ativa=True)), """
            setComentando(true);
            variations[0].querySelector('.alvo').click();
            [...$('hz-j-corrigir').children].find(b => b.textContent.startsWith('Tudo com o mesmo peso')).click();
            const cartao = $('hz-j-cartao').textContent;
            $('hz-j-usar').click();
            await new Promise(ok => setTimeout(ok, 300));
            return {cartao, lista: $('hz-com-lista').textContent};""")

        gravado = json.loads((self.pasta / ".mockup" / "comentarios.json").read_text(encoding="utf-8"))
        self.assertIn("Hierarquia visual (visual hierarchy)", r["cartao"])
        self.assertIn("Pedir ao agente", r["cartao"])
        self.assertEqual((gravado[0]["acao"], gravado[0]["tecnica"]), ("corrigir", "Hierarquia visual"))
        self.assertIn("1. Escolha o elemento mais importante", gravado[0]["passos"])
        self.assertIn("Corrigir: Hierarquia visual", r["lista"])

    def test_aplicar_tudo_envia_o_lote_e_mostra_aplicando(self):
        (self.pasta / ".mockup").mkdir()
        (self.pasta / ".mockup" / "comentarios.json").write_text(json.dumps(
            [{"id": 1, "variacao": 1, "acao": "texto", "texto": "maior", "estado": "fila"}]), encoding="utf-8")
        r = self.sondar(pagina(secao(1, ativa=True)), """
            const antes = $('hz-ouvindo').textContent;
            $('hz-aplicar').click();
            await new Promise(ok => setTimeout(ok, 300));
            return {antes, depois: $('hz-ouvindo').textContent, desligado: $('hz-aplicar').disabled};""")

        gravado = json.loads((self.pasta / ".mockup" / "comentarios.json").read_text(encoding="utf-8"))
        self.assertEqual(gravado[0]["estado"], "enviado")
        self.assertEqual(r, {"antes": '○ ninguém ouvindo · escreva "aplica" no chat',
                             "depois": 'enviado · escreva "aplica" no chat', "desligado": True})

    def test_consulta_sem_mudanca_nao_redesenha_a_lista(self):
        (self.pasta / ".mockup").mkdir()
        (self.pasta / ".mockup" / "comentarios.json").write_text(json.dumps(
            [{"id": 1, "variacao": 1, "acao": "refazer", "texto": "", "estado": "fila"}]), encoding="utf-8")
        r = self.sondar(pagina(secao(1, ativa=True)), """
            const antes = $('hz-com-lista').firstChild;
            await new Promise(ok => setTimeout(ok, 2200));
            return {mesmo: antes === $('hz-com-lista').firstChild, pino: $('hz-pinos').firstChild?.title ?? null};""")

        self.assertEqual(r, {"mesmo": True, "pino": "Refazer esta parte"})

    def test_comentario_feito_na_tela_chega_ao_arquivo_com_o_alvo_certo(self):
        corpo = '<div class="lista"><p>primeiro</p><p class="destaque">segundo</p></div>'
        r = self.sondar(pagina(secao(1, "<p>outra</p>", ativa=True), secao(2, corpo)), """
            activate(1);
            setComentando(true);
            variations[1].querySelector('.destaque').click();
            $('hz-balao-texto').value = 'Mais peso aqui';
            await salvarComentario();
            const lista = await api('/__comentarios');
            return {lista, achado: acharPorSeletor(variations[1], lista[0].seletor).textContent};""")

        gravado = json.loads((self.pasta / ".mockup" / "comentarios.json").read_text(encoding="utf-8"))
        self.assertEqual(gravado[0]["texto"], "Mais peso aqui")
        self.assertEqual(gravado[0]["variacao"], 2)
        self.assertEqual(gravado[0]["trecho"], "segundo")
        self.assertEqual(r["achado"], "segundo")

    def test_comentario_gravado_vira_pino_e_item_da_lista(self):
        (self.pasta / ".mockup").mkdir()
        (self.pasta / ".mockup" / "comentarios.json").write_text(json.dumps([
            {"id": 1, "variacao": 1, "titulo": "V1", "seletor": "h2", "trecho": "Título um", "texto": "maior"},
            {"id": 2, "variacao": 2, "titulo": "V2", "seletor": "h2", "trecho": "Título dois", "texto": "outro"}]),
            encoding="utf-8")

        r = self.sondar(pagina(*TRES), """return {
            pinos: document.querySelectorAll('.hz-pino').length,
            conta: $('hz-conta-comentarios').textContent,
            itens: Array.from(document.querySelectorAll('#hz-com-lista li')).map(li => li.textContent)};""")

        self.assertEqual(r["pinos"], 1, "só o comentário da variação visível tem pino")
        self.assertEqual(r["conta"], "2")
        self.assertEqual(len(r["itens"]), 2)
        self.assertIn("maior", r["itens"][0])

    def test_ligar_comentar_abre_a_aba_de_notas(self):
        r = self.sondar(pagina(*TRES), "setComentando(true); return !$('hz-pane-comentarios').hidden;")

        self.assertTrue(r)

    def test_seguir_com_esta_grava_a_escolha_com_os_knobs(self):
        self.sondar(pagina(*TRES), """
            aplicarKnob(variations[0], lerKnobs(variations[0]).lista[0], 0.7);
            await escolher(0);
            return true;""", "?vw=mobile")

        escolha = json.loads((self.pasta / ".mockup" / "escolha.json").read_text(encoding="utf-8"))
        self.assertEqual(escolha["variacao"], 1)
        self.assertEqual(escolha["titulo"], "V1")
        self.assertEqual(escolha["knobs"], {"acento": 0.7})
        self.assertEqual(escolha["vw"], "mobile")

    def test_achado_no_markup_aponta_o_elemento_da_linha(self):
        corpo = ('\n<div class="card">\n<p>Resumo do dia</p>\n'
                 '<button class="acao">Salvar — agora</button>\n</div>\n')
        r = self.sondar(pagina(secao(1, "<p>nada</p>", ativa=True), secao(2, corpo)), """
            const det = await api('/__detector');
            const a = det.achados.find(x => x.regra === 'travessao-na-interface');
            const alvo = localizarAchado(a);
            return {classe: alvo && alvo.className, variacao: alvo && variations.indexOf(alvo.closest('.variation'))};""")

        self.assertEqual(r, {"classe": "acao", "variacao": 1})

    def test_achado_no_css_aponta_o_elemento_do_seletor(self):
        corpo = '<div class="card">um</div><div class="caixa">dois</div>'
        estilo = "\n  .caixa {\n    box-shadow: 6px 6px 0 #222;\n  }"
        r = self.sondar(pagina(secao(1, corpo, ativa=True), estilo=estilo), """
            const det = await api('/__detector');
            const a = det.achados.find(x => x.regra === 'sombra-dura');
            const alvo = localizarAchado(a);
            return alvo && alvo.className;""")

        self.assertEqual(r, "caixa")

    def test_achado_que_aponta_fica_clicavel_na_lista(self):
        corpo = '<button>Salvar — agora</button>'
        r = self.sondar(pagina(secao(1, corpo, ativa=True)),
                        "return document.querySelectorAll('#hz-det-lista li[data-local]').length;")

        self.assertEqual(r, 1)


    CARTOES = secao(1, """
      <div class="grupo" style="display:flex;gap:8px;padding:8px">
        <div class="cartao" style="border:1px solid #999;padding:8px"><h3>Vendas</h3><p>R$ 1.204,50</p></div>
        <div class="cartao" style="border:1px solid #999;padding:8px"><h3>Pedidos</h3><p>87</p></div>
      </div>
      <p class="solto">sem título nem borda</p>""", ativa=True)

    GRAVADA = '<style data-hz-correcoes>\n[data-hz="h1"] { padding: 10px !important; }\n</style>\n'

    def com_correcao_gravada(self):
        html = pagina(self.CARTOES.replace('class="grupo"', 'class="grupo" data-hz="h1"'))
        return html.replace("</body>", self.GRAVADA + "</body>")

    def test_cada_tecnica_da_tela_devolve_a_regra_esperada(self):
        r = self.sondar(pagina(self.CARTOES), """
            const grupo = variations[0].querySelector('.grupo');
            return Object.fromEntries(Object.keys(MOTOR).map(id => [id, MOTOR[id](grupo)]));""")

        titulos = " :is(h1, h2, h3, h4, h5, h6, [data-titulo])"
        self.assertEqual(r["respiro"], [{"sufixo": "", "declaracoes": {"padding": "12px min(12px, 8vw)", "gap": "12px"}}])
        self.assertEqual(r["tom"], [{"sufixo": " > *", "declaracoes": {
            "border-color": "transparent", "background-color": "color-mix(in srgb, currentColor 7%, transparent)"}}])
        self.assertEqual(r["sombra"], [{"sufixo": "", "declaracoes": {"box-shadow": "0 6px 18px rgb(0 0 0 / .12)"}}])
        self.assertEqual(r["tipo"], [{"sufixo": titulos, "declaracoes": {
            "font-weight": "800", "letter-spacing": "-0.015em", "line-height": "1.15"}}])
        self.assertEqual(r["tabular"], [{"sufixo": "", "declaracoes": {"font-variant-numeric": "tabular-nums"}}])

    def test_motor_nao_grava_cor_fixa(self):
        r = self.sondar(pagina(self.CARTOES), """
            const grupo = variations[0].querySelector('.grupo');
            return Object.keys(MOTOR).flatMap(id => MOTOR[id](grupo));""")

        valores = " ".join(v for regra in r for v in regra["declaracoes"].values())
        self.assertNotIn("#", valores)
        self.assertNotRegex(valores, r"rgb\((?!0 0 0 /)")

    def test_correcao_repetida_parte_do_original_e_nao_da_ja_gravada(self):
        r = self.sondar(self.com_correcao_gravada(), """
            alvoBalao = variations[0].querySelector('.grupo');
            const comCorrecao = getComputedStyle(alvoBalao).paddingTop;
            return {comCorrecao, nova: regrasDe(TECNICAS[0])[0].declaracoes.padding};""")

        self.assertEqual(r, {"comCorrecao": "10px", "nova": "12px min(12px, 8vw)"})

    def test_previa_aparece_mesmo_em_parte_que_ja_tem_correcao_gravada(self):
        r = self.sondar(self.com_correcao_gravada(), """
            const grupo = variations[0].querySelector('.grupo');
            setComentando(true);
            grupo.click();
            [...$('hz-j-corrigir').children].find(b => b.textContent.startsWith('Tá apertado')).click();
            return getComputedStyle(grupo).paddingTop;""")

        self.assertEqual(r, "12px")

    def test_clicar_em_outra_parte_com_o_cartao_aberto_volta_ao_menu_e_tira_a_previa(self):
        r = self.sondar(pagina(self.CARTOES), """
            const grupo = variations[0].querySelector('.grupo');
            setComentando(true);
            grupo.click();
            [...$('hz-j-corrigir').children].find(b => b.textContent.startsWith('Tá apertado')).click();
            variations[0].querySelector('.solto').click();
            return {cartao: !$('hz-j-cartao').hidden, menu: !$('hz-j-menu').hidden,
                    grupo: getComputedStyle(grupo).paddingTop, alvo: alvoBalao.className};""")

        self.assertEqual(r, {"cartao": False, "menu": True, "grupo": "8px", "alvo": "solto hz-alvo"})

    def test_esc_fecha_a_janela_com_o_cartao_aberto(self):
        r = self.sondar(pagina(self.CARTOES), """
            const grupo = variations[0].querySelector('.grupo');
            setComentando(true);
            grupo.click();
            [...$('hz-j-corrigir').children].find(b => b.textContent.startsWith('Tá apertado')).click();
            $('hz-j-usar').focus();
            document.dispatchEvent(new KeyboardEvent('keydown', {key: 'Escape', bubbles: true}));
            return {aberta: !$('hz-balao').hidden, grupo: getComputedStyle(grupo).paddingTop};""")

        self.assertEqual(r, {"aberta": False, "grupo": "8px"})

    def test_tecnica_sem_efeito_na_parte_diz_que_nao_ha_o_que_mudar(self):
        r = self.sondar(pagina(self.CARTOES), """
            setComentando(true);
            variations[0].querySelector('.solto').click();
            [...$('hz-j-corrigir').children].find(b => b.textContent.startsWith('Cheio de borda')).click();
            return {texto: $('hz-j-cartao').textContent, usar: !!$('hz-j-usar')};""")

        self.assertIn("Nada para mudar aqui", r["texto"])
        self.assertFalse(r["usar"])

    def test_previa_muda_a_parte_na_hora_e_voltar_desfaz(self):
        r = self.sondar(pagina(self.CARTOES), """
            const grupo = variations[0].querySelector('.grupo');
            const medir = () => getComputedStyle(grupo).paddingTop;
            setComentando(true);
            grupo.click();
            const antes = medir();
            [...$('hz-j-corrigir').children].find(b => b.textContent.startsWith('Tá apertado')).click();
            const comPrevia = medir();
            [...$('hz-j-cartao').querySelectorAll('button')].find(b => b.textContent === 'Voltar').click();
            return {antes, comPrevia, depois: medir(), botoes: [...$('hz-j-cartao').querySelectorAll('button')].map(b => b.textContent)};""")

        self.assertEqual(r, {"antes": "8px", "comPrevia": "12px", "depois": "8px", "botoes": ["Voltar", "Usar esta"]})

    def test_usar_esta_carimba_o_cartao_clicado_e_grava_a_regra(self):
        r = self.sondar(pagina(self.CARTOES), """
            setComentando(true);
            variations[0].querySelectorAll('.cartao')[1].click();
            [...$('hz-j-corrigir').children].find(b => b.textContent.startsWith('Tá apertado')).click();
            $('hz-j-usar').click();
            await new Promise(ok => setTimeout(ok, 400));
            return {fechou: $('hz-balao').hidden, previa: !!document.getElementById('hz-previa')};""")

        html = (self.pasta / "index.html").read_text(encoding="utf-8")
        gravado = json.loads((self.pasta / ".mockup" / "correcoes.json").read_text(encoding="utf-8"))
        self.assertEqual(r, {"fechou": True, "previa": False})
        self.assertEqual((gravado[0]["tecnica"], gravado[0]["variacao"]), ("Respiro", 1))
        self.assertRegex(html, r'<div data-hz="h\d+" class="cartao"[^>]*><h3>Pedidos</h3>')
        self.assertIn('{ padding: 12px min(12px, 8vw) !important; }', html)

    def test_gaveta_aberta_nao_atrapalha_o_carimbo(self):
        corpo = """<div class="cartao"><p>um</p></div><button data-abre="f">Filtros</button>
                   <aside data-gaveta="f" hidden><div class="cartao"><p>dentro</p></div></aside>
                   <div class="cartao"><p>ultimo</p></div>"""
        r = self.sondar(pagina(secao(1, corpo, ativa=True)), """
            variations[0].querySelector('[data-abre]').click();
            const alvo = [...variations[0].querySelectorAll('.cartao')].pop();
            return contagem(alvo, variations[0]);""")

        self.assertEqual(r, {"tag": "div", "ordem": 3, "total": 3, "classes": ["cartao"]})

    def test_recusa_do_servidor_aparece_no_cartao_e_nada_e_gravado(self):
        r = self.sondar(pagina(self.CARTOES), """
            setComentando(true);
            const alvo = variations[0].querySelector('.grupo');
            alvo.click();
            [...$('hz-j-corrigir').children].find(b => b.textContent.startsWith('Tá chapado')).click();
            alvo.insertAdjacentHTML('afterend', '<div class="extra">criado por script</div>');
            $('hz-j-usar').click();
            await new Promise(ok => setTimeout(ok, 400));
            return {aberta: !$('hz-balao').hidden, texto: $('hz-j-cartao').textContent};""")

        self.assertTrue(r["aberta"])
        self.assertIn("Não consegui gravar aqui", r["texto"])
        self.assertFalse((self.pasta / ".mockup" / "correcoes.json").exists())

    VERSOES = secao(1, """
      <header class="topo" data-parte="p7" data-versao="1"><b>Painel original</b></header>
      <header class="topo" data-parte="p7" data-versao="2" hidden><b>Painel novo</b></header>
      <header class="topo" data-parte="p7" data-versao="3" hidden><b>Painel outro</b></header>
      <p>resto</p>""", ativa=True)

    def test_versao_escondida_nao_aparece_mesmo_com_display_do_mockup(self):
        r = self.sondar(pagina(self.VERSOES, estilo=".topo { display: flex; }"), """
            await carregarPartes();
            return [...variations[0].querySelectorAll('.topo')].map(n => getComputedStyle(n).display);""")

        self.assertEqual(r, ["none", "flex", "none"])

    def test_versoes_novas_sem_escolha_ja_aparecem_e_abrem_a_aba_partes(self):
        r = self.sondar(pagina(self.VERSOES), """
            await carregarPartes();
            return {visivel: [...variations[0].querySelectorAll('.topo')].find(n => !n.hidden).textContent,
                    painel: document.body.dataset.painel, aba: $('hz-pane-partes').hidden,
                    botao: $('hz-partes-lista').querySelector('.hz-link').textContent};""", "?painel=0")

        self.assertEqual(r, {"visivel": "Painel novo", "painel": "aberto", "aba": False, "botao": "Usar esta"})

    def test_aba_partes_troca_a_versao_no_lugar_e_grava_a_escolhida(self):
        r = self.sondar(pagina(self.VERSOES), """
            await carregarPartes();
            const visivel = () => [...variations[0].querySelectorAll('.topo')].find(n => !n.hidden).textContent;
            const linha = $('hz-partes-lista').children[0];
            const antes = {visivel: visivel(), rotulo: linha.querySelector('.hz-li-topo').textContent,
                           botoes: [...linha.querySelectorAll('.hz-seg button')].map(b => b.textContent)};
            linha.querySelectorAll('.hz-seg button')[2].click();
            const trocou = visivel();
            [...$('hz-partes-lista').querySelectorAll('.hz-link')].find(b => b.textContent === 'Usar esta').click();
            await new Promise(ok => setTimeout(ok, 300));
            return {antes, trocou, conta: $('hz-conta-partes').textContent,
                    estado: $('hz-partes-lista').querySelector('.hz-link').textContent};""")

        self.assertEqual(r["antes"], {"visivel": "Painel novo", "rotulo": "Painel original", "botoes": ["1", "2", "3"]})
        self.assertEqual((r["trocou"], r["conta"], r["estado"]), ("Painel outro", "1", "✓ em uso"))
        self.assertEqual(json.loads((self.pasta / ".mockup" / "partes.json").read_text(encoding="utf-8")), {"p7": 3})

    def test_versao_escolhida_volta_depois_de_recarregar(self):
        (self.pasta / ".mockup").mkdir()
        (self.pasta / ".mockup" / "partes.json").write_text('{"p7": 3}', encoding="utf-8")

        r = self.sondar(pagina(self.VERSOES), """
            await carregarPartes();
            return [...variations[0].querySelectorAll('.topo')].find(n => !n.hidden).textContent;""")

        self.assertEqual(r, "Painel outro")


    def test_correcao_gravada_aparece_em_partes_e_o_desfazer_tira_a_regra(self):
        r = self.sondar(pagina(self.CARTOES), """
            setComentando(true);
            variations[0].querySelector('.grupo').click();
            [...$('hz-j-corrigir').children].find(b => b.textContent.startsWith('Tá chapado')).click();
            $('hz-j-usar').click();
            await new Promise(ok => setTimeout(ok, 300));
            await carregarPartes();
            const linha = $('hz-partes-lista').children[0];
            const texto = linha.textContent;
            [...linha.querySelectorAll('.hz-link')].find(b => b.textContent === 'Desfazer').click();
            await new Promise(ok => setTimeout(ok, 300));
            return {texto, sobrou: $('hz-partes-lista').children.length};""")

        html = (self.pasta / "index.html").read_text(encoding="utf-8")
        self.assertIn("Sombra direcional", r["texto"])
        self.assertEqual(r["sobrou"], 0)
        self.assertNotIn("<style data-hz-correcoes>", html)

    def test_correcao_sem_alvo_avisa_e_oferece_apagar(self):
        (self.pasta / ".mockup").mkdir()
        (self.pasta / ".mockup" / "correcoes.json").write_text(json.dumps([
            {"id": 4, "variacao": 1, "titulo": "V1", "trecho": "Vendas", "tecnica": "Respiro",
             "alvo": "h4", "perdida": False, "regras": [{"sufixo": "", "declaracoes": {"gap": "16px"}}]}]),
            encoding="utf-8")

        r = self.sondar(pagina(self.CARTOES), """
            await carregarPartes();
            const linha = $('hz-partes-lista').children[0];
            return {texto: linha.textContent, botoes: [...linha.querySelectorAll('.hz-link')].map(b => b.textContent)};""")

        self.assertIn("perdeu o alvo", r["texto"])
        self.assertEqual(r["botoes"], ["Apagar"])

    def test_tela_toda_redesenha_a_variacao_inteira(self):
        r = self.sondar(pagina(self.CARTOES), """
            setComentando(true);
            variations[0].querySelector('.cartao').click();
            $('hz-j-tela').click();
            const alvo = $('hz-balao-alvo').textContent, remover = $('hz-balao-remover').hidden;
            $('hz-j-redesenhar').children[2].click();
            await new Promise(ok => setTimeout(ok, 300));
            return {alvo, remover};""")

        gravado = json.loads((self.pasta / ".mockup" / "comentarios.json").read_text(encoding="utf-8"))
        self.assertEqual(r, {"alvo": "V1 · tela toda", "remover": True})
        self.assertEqual((gravado[0]["acao"], gravado[0]["modo"], gravado[0]["seletor"]), ("redesenhar", "tudo", ""))

    def test_tela_toda_corrigida_carimba_a_propria_variacao(self):
        self.sondar(pagina(self.CARTOES), """
            setComentando(true);
            variations[0].querySelector('.cartao').click();
            $('hz-j-tela').click();
            [...$('hz-j-corrigir').children].find(b => b.textContent.startsWith('Números bagunçados')).click();
            $('hz-j-usar').click();
            await new Promise(ok => setTimeout(ok, 400));
            return true;""")

        html = (self.pasta / "index.html").read_text(encoding="utf-8")
        self.assertRegex(html, r'<section data-hz="h\d+" class="variation is-active"')
        self.assertIn("font-variant-numeric: tabular-nums !important;", html)

    def test_mockup_com_as_cinco_correcoes_passa_no_checar(self):
        corpo = """<div class="grupo" style="display:flex;flex-wrap:wrap;gap:8px;padding:8px">
          <div class="cartao" style="border:1px solid #999;padding:8px;flex:1 1 140px"><h3>Vendas</h3><p>R$ 1.204,50</p></div>
          <div class="cartao" style="border:1px solid #999;padding:8px;flex:1 1 140px"><h3>Pedidos</h3><p>87</p></div></div>"""
        gravadas = self.sondar(pagina(secao(1, corpo, ativa=True)), """
            const grupo = variations[0].querySelector('.grupo');
            for (const t of TECNICAS.filter(x => x.tela)) {
              alvoBalao = grupo;
              regrasAtuais = regrasDe(t);
              await usarCorrecao(t);
            }
            return (await api('/__correcoes')).length;""")
        limpo = re.sub(r"<script>setTimeout\(async.*?</script>\n", "", (self.pasta / "index.html").read_text(encoding="utf-8"), flags=re.S)
        (self.pasta / "index.html").write_text(limpo, encoding="utf-8")

        r = subprocess.run([sys.executable, str(RAIZ / "scripts" / "checar.py"), str(self.pasta / "index.html")],
                           capture_output=True, text=True, timeout=120)

        self.assertEqual(gravadas, 5)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
