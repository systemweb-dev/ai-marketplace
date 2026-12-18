"""O dossiê: a pasta do trabalho, o estado e o índice.

Por que testar um script pequeno: ele existe justamente para o índice e o estado nunca
mentirem. Se o `estado` não gravar, ou o índice for regenerado por fora dos marcadores, a
skill inteira passa a informar errado — e ninguém percebe, porque nada quebra na hora.

Biblioteca padrão (`python3 -m unittest discover -s tests`): a skill roda na máquina de quem
a instala, sem dependência nova.
"""
import json
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SCRIPT = RAIZ / "scripts" / "dossie.py"
sys.path.insert(0, str(RAIZ / "scripts"))

from dossie import ESTADOS, ler_frontmatter, marcar_fatia, progresso_do_mapa, slugify  # noqa: E402

HOJE = date.today().isoformat()


class Slug(unittest.TestCase):
    def test_tira_acento_pontuacao_e_caixa(self):
        self.assertEqual(slugify("Relatório de Cobrança: v2"), "relatorio-de-cobranca-v2")

    def test_titulo_sem_nada_aproveitavel_ainda_vira_pasta(self):
        self.assertEqual(slugify("··· !!! ···"), "sem-titulo")


MAPA = """# Mapa

## Fatias

| # | Fatia | Entrega | Depende de | Estado | Dossiê | Impacto |
|---|---|---|---|---|---|---|
| 1 | Pedido | criar pedido | — | a fazer | — | |
| 2 | Carrinho | vários itens | 1 | a fazer | — | |

## Fora do mapa
"""


class MarcarFatia(unittest.TestCase):
    def test_escreve_na_coluna_certa_da_linha_certa(self):
        novo = marcar_fatia(MAPA, 2, "Estado", "concluido")

        self.assertIn("| 2 | Carrinho | vários itens | 1 | concluido | — | |", novo)
        self.assertIn("| 1 | Pedido | criar pedido | — | a fazer | — | |", novo)

    def test_acha_a_coluna_pelo_nome_com_colunas_reordenadas_e_uma_a_mais(self):
        txt = ("## Fatias\n\n| Estado | Nota | # | Fatia |\n|---|---|---|---|\n"
               "| a fazer | x | 1 | Pedido |\n")

        novo = marcar_fatia(txt, 1, "Estado", "aprovado")

        self.assertIn("| aprovado | x | 1 | Pedido |", novo)

    def test_linha_com_celulas_faltando_e_completada(self):
        txt = "## Fatias\n\n| # | Fatia | Estado |\n|---|---|---|\n| 1 | Pedido |\n"

        self.assertIn("| 1 | Pedido | concluido |", marcar_fatia(txt, 1, "Estado", "concluido"))

    def test_fatia_que_nao_existe_da_erro_claro(self):
        with self.assertRaisesRegex(ValueError, "fatia 9"):
            marcar_fatia(MAPA, 9, "Estado", "x")

    def test_coluna_que_nao_existe_da_erro_claro(self):
        with self.assertRaisesRegex(ValueError, "coluna 'Prazo'"):
            marcar_fatia(MAPA, 1, "Prazo", "x")

    def test_mapa_sem_tabela_de_fatias_da_erro_claro(self):
        with self.assertRaisesRegex(ValueError, "## Fatias"):
            marcar_fatia("# sem tabela\n", 1, "Estado", "x")

    def test_barra_escapada_na_celula_nao_desloca_as_colunas(self):
        txt = "## Fatias\n\n| # | Entrega | Estado |\n|---|---|---|\n| 1 | usa a \\| b | a fazer |\n"

        self.assertIn("| 1 | usa a \\| b | concluido |", marcar_fatia(txt, 1, "Estado", "concluido"))

    def test_tabela_sem_coluna_numero_diz_que_falta_o_numero(self):
        with self.assertRaisesRegex(ValueError, "coluna '#'"):
            marcar_fatia("## Fatias\n\n| Fatia | Estado |\n|---|---|\n", 1, "Estado", "x")

    def test_progresso_conta_as_fatias_concluidas(self):
        caminho = Path(tempfile.mkdtemp()) / "spec.md"
        caminho.write_text(marcar_fatia(MAPA, 1, "Estado", "concluido"), encoding="utf-8")

        self.assertEqual(progresso_do_mapa(str(caminho)), [1, 2])


class Cli(unittest.TestCase):
    def setUp(self):
        self.raiz = Path(tempfile.mkdtemp()) / "specs"

    def rodar(self, *args, raiz_antes=True):
        cmd = [sys.executable, str(SCRIPT)]
        cmd += (["--raiz", str(self.raiz), *args] if raiz_antes else [*args, "--raiz", str(self.raiz)])
        return subprocess.run(cmd, capture_output=True, text=True, timeout=30)

    def novo(self, titulo="Auditoria de cluster"):
        r = self.rodar("novo", "--titulo", titulo)
        self.assertEqual(r.returncode, 0, r.stderr)
        return Path(r.stdout.strip())

    def mapa_com_fatias(self, n=3):
        r = self.rodar("novo", "--titulo", "Sistema de pedidos", "--mapa")
        self.assertEqual(r.returncode, 0, r.stderr)
        mapa = Path(r.stdout.strip())
        spec = mapa / "spec.md"
        sep = "|---|---|---|---|---|---|---|"
        linhas = "".join(f"\n| {i} | F{i} | entrega {i} | — | a fazer | — | |" for i in range(1, n + 1))
        spec.write_text(spec.read_text(encoding="utf-8").replace(sep, sep + linhas, 1), encoding="utf-8")
        return mapa

    def fatia(self, mapa, n=1, titulo="Pedido simples"):
        r = self.rodar("novo", "--titulo", titulo, "--mapa-de", mapa.name, "--fatia", str(n))
        self.assertEqual(r.returncode, 0, r.stderr)
        return Path(r.stdout.strip())

    def test_novo_mapa_tem_tipo_mapa_e_a_tabela_de_fatias(self):
        mapa = self.mapa_com_fatias(0)

        spec = (mapa / "spec.md").read_text(encoding="utf-8")
        self.assertEqual(ler_frontmatter(str(mapa / "spec.md"))["tipo"], "mapa")
        self.assertIn("| # | Fatia | Entrega | Depende de | Estado | Dossiê | Impacto |", spec)
        self.assertIn("## Decisões que valem para todas as fatias", spec)
        self.assertIn("## Fora do mapa", spec)

    def test_fatia_nova_aponta_para_o_mapa_e_preenche_a_linha(self):
        mapa = self.mapa_com_fatias()

        r = self.rodar("novo", "--titulo", "Pedido simples", "--mapa-de", mapa.name, "--fatia", "1")

        self.assertEqual(r.returncode, 0, r.stderr)
        fatia = Path(r.stdout.strip())
        fm = ler_frontmatter(str(fatia / "spec.md"))
        self.assertEqual((fm["mapa"], fm["fatia"]), (mapa.name, "1"))
        linha = f"| 1 | F1 | entrega 1 | — | rascunho | [{fatia.name}](../{fatia.name}/spec.md) | |"
        self.assertIn(linha, (mapa / "spec.md").read_text(encoding="utf-8"))

    def test_fatia_fora_da_tabela_falha_sem_criar_pasta(self):
        mapa = self.mapa_com_fatias(1)

        r = self.rodar("novo", "--titulo", "Nota fiscal", "--mapa-de", mapa.name, "--fatia", "4")

        self.assertNotEqual(r.returncode, 0)
        self.assertIn("fatia 4", r.stderr)
        self.assertFalse((self.raiz / f"{HOJE}-nota-fiscal").exists())

    def test_estado_da_fatia_atualiza_a_linha_do_mapa(self):
        mapa = self.mapa_com_fatias()
        fatia = self.fatia(mapa)

        r = self.rodar("estado", fatia.name, "concluido")

        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("| 1 | F1 | entrega 1 | — | concluido |", (mapa / "spec.md").read_text(encoding="utf-8"))

    def test_listar_mostra_o_andamento_do_mapa_e_a_fatia_embaixo(self):
        mapa = self.mapa_com_fatias()
        fatia = self.fatia(mapa)
        self.assertEqual(self.rodar("estado", fatia.name, "concluido").returncode, 0)

        saida = self.rodar("listar").stdout.splitlines()

        linha_mapa = next(i for i, l in enumerate(saida) if mapa.name in l)
        self.assertIn("mapa 1/3", saida[linha_mapa])
        self.assertIn(fatia.name, saida[linha_mapa + 1])
        self.assertTrue(saida[linha_mapa + 1].startswith("    ↳"))
        self.assertEqual(sum(fatia.name in l for l in saida), 1)
        self.assertIn("mapa 1/3", (self.raiz / "README.md").read_text(encoding="utf-8"))

    def test_segunda_fatia_com_o_mesmo_numero_falha(self):
        mapa = self.mapa_com_fatias()
        self.fatia(mapa, 2, "Fatia B")

        r = self.rodar("novo", "--titulo", "Fatia B2", "--mapa-de", mapa.name, "--fatia", "2")

        self.assertNotEqual(r.returncode, 0)
        self.assertIn("já tem dossiê", r.stderr)
        self.assertFalse((self.raiz / f"{HOJE}-fatia-b2").exists())

    def test_mapa_nao_pode_ser_fatia_de_outro_mapa(self):
        mapa = self.mapa_com_fatias()

        r = self.rodar("novo", "--titulo", "Sub", "--mapa", "--mapa-de", mapa.name, "--fatia", "1")

        self.assertNotEqual(r.returncode, 0)
        self.assertIn("um mapa não é fatia de outro", r.stderr)
        self.assertFalse((self.raiz / f"{HOJE}-sub").exists())
        self.assertNotIn("Sub", (mapa / "spec.md").read_text(encoding="utf-8").split("## Fatias")[1])

    def test_estado_de_fatia_sem_numero_so_avisa(self):
        mapa = self.mapa_com_fatias()
        fatia = self.fatia(mapa, titulo="Fatia A")
        spec = fatia / "spec.md"
        spec.write_text(spec.read_text(encoding="utf-8").replace("fatia: 1\n", ""), encoding="utf-8")

        r = self.rodar("estado", fatia.name, "aprovado")

        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("AVISO", r.stderr)
        self.assertEqual(ler_frontmatter(str(spec))["estado"], "aprovado")
        self.assertIn("| 1 | F1 | entrega 1 | — | rascunho |", (mapa / "spec.md").read_text(encoding="utf-8"))

    def test_listar_aguenta_fatia_que_nao_e_numero(self):
        mapa = self.mapa_com_fatias()
        fatia = self.fatia(mapa, titulo="Fatia A")
        spec = fatia / "spec.md"
        spec.write_text(spec.read_text(encoding="utf-8").replace("fatia: 1\n", "fatia: 1a\n"), encoding="utf-8")

        r = self.rodar("listar")

        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(fatia.name, r.stdout)

    def test_novo_cria_a_pasta_com_spec_frontmatter_e_referencias(self):
        pasta = self.novo()

        fm = ler_frontmatter(str(pasta / "spec.md"))
        self.assertEqual(pasta.name, f"{HOJE}-auditoria-de-cluster")
        self.assertEqual(fm["titulo"], "Auditoria de cluster")
        self.assertEqual(fm["estado"], "rascunho")
        self.assertEqual(fm["criado"], HOJE)
        self.assertTrue((pasta / "referencias" / ".gitkeep").is_file())

    def test_anotar_cria_revisoes_no_fim_e_depois_so_acrescenta(self):
        pasta = self.novo()

        self.assertEqual(self.rodar("anotar", pasta.name, "--texto", "v0.2.1: corrige o ensaio").returncode, 0)
        r = self.rodar("anotar", pasta.name, "--texto", "v0.3.0: ritmo da fala")

        self.assertEqual(r.returncode, 0, r.stderr)
        spec = (pasta / "spec.md").read_text(encoding="utf-8")
        self.assertEqual(spec.count("## Revisões do spec"), 1)
        self.assertTrue(spec.endswith(f"- **{HOJE}** — v0.2.1: corrige o ensaio\n- **{HOJE}** — v0.3.0: ritmo da fala\n"))

    def test_anotar_dossie_inexistente_sugere_o_slug_certo(self):
        pasta = self.novo()

        r = self.rodar("anotar", "auditoria-de-cluster", "--texto", "x")

        self.assertNotEqual(r.returncode, 0)
        self.assertIn(pasta.name, r.stderr)

    def test_raiz_funciona_depois_do_subcomando(self):
        """`novo --titulo X --raiz Y` é a ordem natural de quem digita, e é a que o SKILL.md
        sugere logo depois do exemplo. Antes ela morria em 'unrecognized arguments'."""
        r = self.rodar("novo", "--titulo", "Ordem natural", raiz_antes=False)

        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue((self.raiz / f"{HOJE}-ordem-natural" / "spec.md").is_file())

    def test_titulo_repetido_no_mesmo_dia_e_recusado_com_saida(self):
        self.novo()

        r = self.rodar("novo", "--titulo", "Auditoria de cluster")

        self.assertNotEqual(r.returncode, 0)
        self.assertIn("já existe", r.stderr)
        self.assertIn("listar", r.stderr, "o erro precisa dizer como continuar o existente")

    def test_estado_grava_no_frontmatter_e_no_indice(self):
        pasta = self.novo()

        r = self.rodar("estado", pasta.name, "em-execucao")

        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(ler_frontmatter(str(pasta / "spec.md"))["estado"], "em-execucao")
        self.assertIn("em execução", (self.raiz / "README.md").read_text(encoding="utf-8"))

    def test_estado_desconhecido_e_recusado_dizendo_os_validos(self):
        pasta = self.novo()

        r = self.rodar("estado", pasta.name, "publicado")

        self.assertNotEqual(r.returncode, 0)
        for estado in ESTADOS:
            self.assertIn(estado, r.stderr)
        self.assertEqual(ler_frontmatter(str(pasta / "spec.md"))["estado"], "rascunho")

    def test_slug_parcial_sugere_o_dossie_certo(self):
        """Esquecer o prefixo de data é o erro natural: o script precisa dizer qual era o slug."""
        pasta = self.novo("Auditoria de cluster")

        r = self.rodar("estado", "auditoria-de-cluster", "aprovado")

        self.assertNotEqual(r.returncode, 0)
        self.assertIn(pasta.name, r.stderr, "sem a sugestão, o agente fica adivinhando")
        self.assertEqual(ler_frontmatter(str(pasta / "spec.md"))["estado"], "rascunho")

    def test_slug_que_nao_existe_de_jeito_nenhum_falha_sem_sugestao_falsa(self):
        self.novo("Auditoria de cluster")

        r = self.rodar("estado", "coisa-que-nao-existe", "aprovado")

        self.assertNotEqual(r.returncode, 0)
        self.assertNotIn("auditoria-de-cluster", r.stderr)

    def test_listar_em_json_traz_o_que_o_agente_precisa(self):
        self.novo()

        r = self.rodar("listar", "--json")

        item = json.loads(r.stdout)[0]
        self.assertEqual(item["estado"], "rascunho")
        self.assertEqual(item["titulo"], "Auditoria de cluster")
        self.assertFalse(item["tem_plano"])
        self.assertEqual(item["referencias"], [], ".gitkeep não conta como referência")

    def test_listar_sem_dossie_nao_finge_que_existe(self):
        r = self.rodar("listar")

        self.assertIn("nenhum dossiê", r.stdout)

    def test_listar_nao_deixa_espaco_sobrando_no_fim_da_linha(self):
        self.novo()

        r = self.rodar("listar")

        self.assertTrue(r.stdout.strip(), "a listagem não pode vir vazia")
        for linha in r.stdout.splitlines():
            self.assertEqual(linha, linha.rstrip(), "linha com espaço sobrando no fim")

    def test_indice_e_regenerado_entre_os_marcadores_preservando_o_resto(self):
        pasta = self.novo()
        readme = self.raiz / "README.md"
        texto = readme.read_text(encoding="utf-8").replace(
            "# Specs", "# Specs\n\nAnotação minha que não pode sumir.")
        readme.write_text(texto, encoding="utf-8")

        (pasta / "plan.md").write_text("plano", encoding="utf-8")
        self.rodar("indice")

        final = readme.read_text(encoding="utf-8")
        self.assertIn("Anotação minha que não pode sumir.", final)
        self.assertIn("plano", final.split("<!-- DOSSIES:START -->")[1])
        self.assertEqual(final.count("<!-- DOSSIES:START -->"), 1)

    def test_indice_mostra_o_progresso_das_tasks_do_plano(self):
        """'tem plano' não diz nada. O índice existe para não mentir: se 3 de 7 tasks estão
        feitas, é isso que ele mostra."""
        pasta = self.novo()
        (pasta / "plan.md").write_text(
            "### Task 1: a\n- [x] **Step 1: x**\n- [x] **Step 2: y**\n"
            "### Task 2: b\n- [x] **Step 1: x**\n- [ ] **Step 2: y**\n"
            "### Task 3: c\n- [ ] **Step 1: x**\n", encoding="utf-8")

        self.rodar("indice")

        self.assertIn("plano 1/3", (self.raiz / "README.md").read_text(encoding="utf-8"))

    def test_plano_todo_marcado_aparece_como_completo(self):
        pasta = self.novo()
        (pasta / "plan.md").write_text("### Task 1: a\n- [x] **Step 1: x**\n", encoding="utf-8")

        self.rodar("indice")

        self.assertIn("plano 1/1", (self.raiz / "README.md").read_text(encoding="utf-8"))

    def test_plano_sem_task_ainda_conta_como_plano(self):
        pasta = self.novo()
        (pasta / "plan.md").write_text("rascunho de plano, sem tasks ainda\n", encoding="utf-8")

        self.rodar("indice")

        texto = (self.raiz / "README.md").read_text(encoding="utf-8")
        self.assertIn("plano", texto)
        self.assertNotIn("plano 0/0", texto)

    def test_progresso_tambem_sai_no_json(self):
        pasta = self.novo()
        (pasta / "plan.md").write_text(
            "### Task 1: a\n- [x] **Step 1: x**\n### Task 2: b\n- [ ] **Step 1: x**\n",
            encoding="utf-8")

        item = json.loads(self.rodar("listar", "--json").stdout)[0]

        self.assertEqual(item["progresso"], [1, 2])

    def test_indice_aponta_para_o_spec_de_cada_dossie(self):
        pasta = self.novo()

        self.rodar("indice")

        self.assertIn(f"]({pasta.name}/spec.md)", (self.raiz / "README.md").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
