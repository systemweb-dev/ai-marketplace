"""O passe de polimento: o modo ?checar=1 do harness e o scripts/checar.py.

Roda o harness de verdade no Chrome headless (sem janela). A página plantada tem um caso de cada: o que o
passe precisa acusar (botão morto, tabela que passa da tela) e o que ele não pode acusar (checkbox nativo,
aba já ativa, submit, botão escondido numa gaveta, botão marcado para ignorar).
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_harness_tela import CHROME, RAIZ, pagina, secao  # noqa: E402

sys.path.insert(0, str(RAIZ / "scripts"))
import checar  # noqa: E402

PLANTADA = pagina(secao(1, """
  <nav role="tablist"><button role="tab" aria-selected="true">Geral</button></nav>
  <button>Exportar</button>
  <button onclick="this.textContent = 'Salvo'">Salvar</button>
  <label><input type="checkbox"> Lembrar</label>
  <form><button type="submit">Enviar</button></form>
  <button data-checar="ignorar">Ajuda</button>
  <button data-abre="filtros">Filtros</button>
  <aside data-gaveta="filtros" hidden>
    <button onclick="this.classList.toggle('ligado')">Aplicar</button><button data-fecha>Fechar</button>
  </aside>
  <div class="tabela-larga" style="width: 1500px">tabela larga</div>""", ativa=True))

TELAS = pagina(secao(1, """
  <nav><button data-ir="pedidos" aria-current="page">Pedidos</button><button data-ir="produtos">Produtos</button></nav>
  <div data-tela="pedidos">
    <nav role="tablist"><button role="tab" aria-selected="true" onclick="filtrar(this, false)">Todos</button>
      <button role="tab" aria-selected="false" onclick="filtrar(this, true)">Pagos</button></nav>
    <button onclick="this.classList.toggle('x')">Exportar</button>
    <button data-abre="filtros">Filtros</button><button data-abre="novo">Novo</button>
    <aside data-gaveta="filtros" hidden><button onclick="this.classList.toggle('x')">Aplicar</button></aside>
    <div data-modal="novo" hidden><button onclick="this.classList.toggle('x')">Criar</button></div>
    <p class="linha"><button onclick="this.classList.toggle('x')">Abrir pedido</button></p>
  </div>
  <div data-tela="produtos" hidden><button onclick="this.classList.toggle('x')">Novo produto</button></div>
  <script>function filtrar(aba, so) {
    aba.parentElement.querySelectorAll('[role=tab]').forEach(b => b.setAttribute('aria-selected', String(b === aba)));
    document.querySelector('.linha').hidden = so; }</script>""", ativa=True))

ABAS = pagina(secao(1, """
  <nav role="tablist"><button role="tab" aria-selected="true" onclick="so(this, true)">Todos</button>
    <button role="tab" aria-selected="false" onclick="so(this, false)">Pagos</button>
    <button role="tab" aria-selected="false" onclick="so(this, false)">Enviados</button></nav>
  <p class="linha"><button data-abre="pedido">Pedido 1</button></p>
  <p class="linha"><button data-abre="pedido">Pedido 2</button></p>
  <aside data-gaveta="pedido" hidden><button data-fecha>Fechar</button></aside>
  <script>function so(aba, todas) {
    aba.parentElement.querySelectorAll('[role=tab]').forEach(b => b.setAttribute('aria-selected', String(b === aba)));
    document.querySelectorAll('.linha').forEach(l => { l.hidden = !todas; }); }</script>""", ativa=True))

LINKS = pagina(secao(1, """
  <a href="javascript:void(0)">Ver todos</a> <a href="">Vazio</a> <a href="#">Topo</a>
  <a href="/pedidos">Pedidos</a> <a href="#x" target="_blank">Nova aba</a>""", ativa=True))

LARGA_DEPOIS = pagina(secao(1, """
  <nav><button data-ir="a" aria-current="page">A</button><button data-ir="b">B</button>
    <button data-abre="g">Abrir</button></nav>
  <div data-tela="a"><p>a</p></div>
  <div data-tela="b" hidden><div class="larga-b" style="width: 1700px">b</div></div>
  <aside data-gaveta="g" hidden><div class="larga-g" style="width: 1700px">g</div></aside>""", ativa=True))

GAVETA_RADIOS = pagina(secao(1, """
  <p><button data-abre="membro" onclick="membro('Ana')">Ana</button> <button data-abre="membro" onclick="membro('Bia')">Bia</button>
    <button data-abre="plano">Mudar plano</button></p>
  <aside data-gaveta="membro" hidden></aside>
  <div data-modal="plano" hidden><button data-fecha>Fechar plano</button></div>
  <script>function membro(n) {
    document.querySelector('[data-gaveta]').innerHTML = '<label><input type="radio" name="p' + n + '" checked> Admin</label>'
      + '<label><input type="radio" name="p' + n + '"> Profissional</label>'
      + '<button onclick="this.classList.toggle(\\'x\\')">Remover ' + n + '</button><button data-fecha>Pronto</button>'; }</script>""", ativa=True))

SEM_DESTINO = pagina(secao(1, """
  <nav><button data-ir="a" aria-current="page">A</button><button data-ir="b">B</button><button data-ir="c">C</button></nav>
  <div data-tela="a"><p>a</p></div>
  <div data-tela="b" hidden><button data-abre="m">Mudar plano</button><button data-ir="cartao">Atualizar cartão</button></div>
  <div data-tela="c" hidden><p>c</p></div>
  <div data-modal="m" hidden><button onclick="this.classList.toggle('x')">Confirmar</button><button data-fecha>Cancelar</button></div>""", ativa=True))

CHEIA = pagina(secao(1, """<header style="display: flex; justify-content: space-between">
  <b>Marca</b><b>Conta</b></header>""", ativa=True))

ESTREITA = pagina(secao(1, """<main style="max-width: 760px; margin: 0 auto">
  <h1>Relatório</h1><p style="text-align: right">fim</p></main>""", ativa=True))


PASTA = tempfile.TemporaryDirectory()   # apagada ao sair do processo de teste


def arquivo(html):
    pasta = Path(tempfile.mkdtemp(dir=PASTA.name))
    (pasta / "index.html").write_text(html, encoding="utf-8")
    return pasta / "index.html"


@unittest.skipUnless(CHROME, "sem Chrome na máquina")
class Modo(unittest.TestCase):
    """O que o harness grava em body[data-checagem]."""

    def test_classifica_cada_clique_da_pagina_plantada(self):
        v = checar.medir(arquivo(PLANTADA).as_uri(), 1280)["variacoes"][0]

        self.assertEqual([m["texto"] for m in v["mortos"]], ["Exportar"])
        self.assertEqual(v["naoAlcancados"], [])
        self.assertEqual([e["seletor"] for e in v["estouros"]], ["div.tabela-larga"])

    def test_explora_gaveta_e_modal_volta_a_primeira_tela_e_reabre_o_que_um_filtro_escondeu(self):
        v = checar.medir(arquivo(TELAS).as_uri(), 1280)["variacoes"][0]

        self.assertEqual(v["mortos"], [])
        self.assertEqual(v["naoAlcancados"], [])

    def test_aba_que_filtra_nao_esconde_linha_ainda_nao_testada(self):
        v = checar.medir(arquivo(ABAS).as_uri(), 1280)["variacoes"][0]

        self.assertEqual(v["naoAlcancados"], [])

    def test_link_de_enfeite_e_morto_e_link_real_e_vivo(self):
        v = checar.medir(arquivo(LINKS).as_uri(), 1280)["variacoes"][0]

        self.assertEqual([m["texto"] for m in v["mortos"]], ["Ver todos", "Vazio", "Topo"])

    def test_mede_a_largura_tambem_nas_outras_telas_e_na_gaveta(self):
        v = checar.medir(arquivo(LARGA_DEPOIS).as_uri(), 1280)["variacoes"][0]

        self.assertEqual(sorted(e["seletor"].split(" > ")[-1] for e in v["estouros"]), ["div.larga-b", "div.larga-g"])

    def test_gaveta_aberta_e_explorada_antes_da_pagina_embaixo(self):
        v = checar.medir(arquivo(GAVETA_RADIOS).as_uri(), 1280)["variacoes"][0]

        self.assertEqual(v["naoAlcancados"], [])

    def test_data_ir_sem_tela_e_testado_antes_de_trocar_de_tela(self):
        v = checar.medir(arquivo(SEM_DESTINO).as_uri(), 1280)["variacoes"][0]

        self.assertEqual(v["naoAlcancados"], [])

    def test_largura_cheia_cobre_a_tela_e_coluna_estreita_nao(self):
        cheia = checar.medir(arquivo(CHEIA).as_uri(), 1920)["variacoes"][0]["cobertura"]
        estreita = checar.medir(arquivo(ESTREITA).as_uri(), 1920)["variacoes"][0]["cobertura"]

        self.assertGreaterEqual(cheia, 0.9)
        self.assertLess(estreita, 0.5)


@unittest.skipUnless(CHROME, "sem Chrome na máquina")
class Cli(unittest.TestCase):
    """O scripts/checar.py de ponta a ponta: 3 larguras, uma linha por problema, saída 0/2/1."""

    def rodar(self, alvo):
        return subprocess.run([sys.executable, str(RAIZ / "scripts" / "checar.py"), str(alvo)],
                              capture_output=True, text=True, timeout=300)

    def test_pagina_plantada_tem_exatamente_o_morto_e_o_estouro_como_falha(self):
        r = self.rodar(arquivo(PLANTADA))

        falhas = [linha for linha in r.stdout.splitlines() if not linha.startswith("aviso")]
        self.assertEqual(r.returncode, 2, r.stdout + r.stderr)
        self.assertEqual(len(falhas), 2, r.stdout)
        self.assertIn('v1 · V1: clique morto — "Exportar"', falhas[0])
        self.assertIn("v1 · V1 · 390px: passa da tela em div.tabela-larga", falhas[1])

    def test_conteudo_estreito_so_avisa_e_sai_zero(self):
        r = self.rodar(arquivo(ESTREITA))

        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertRegex(r.stdout, r"aviso · v1 · V1 · 1920px: conteúdo usa \d+% da largura \(mínimo 80%\)")

    def test_passe_limpo_diz_quantos_cliques_testou(self):
        r = self.rodar(arquivo(TELAS))

        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertRegex(r.stdout, r"(?m)^checar: toda ação leva a algum lugar e nada passa da tela \(\d+ cliques testados\)$")

    def test_pagina_sem_o_harness_de_checagem_sai_um(self):
        r = self.rodar(arquivo("<!doctype html><p>sem harness</p>"))

        self.assertEqual(r.returncode, 1)
        self.assertIn("não gravou a checagem", r.stderr)

    def test_url_do_servidor_e_recusada_com_o_motivo(self):
        r = self.rodar("http://localhost:8765/")

        self.assertEqual(r.returncode, 1)
        self.assertIn("passe o caminho do index.html", r.stderr)
