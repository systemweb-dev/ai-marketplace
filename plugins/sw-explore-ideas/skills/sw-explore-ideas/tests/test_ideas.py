"""O script do documento de ideias: new, list, status e handoff."""
import datetime
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "ideas.py"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.home = self.tmp / "home"
        self.repo = self.tmp / "repo"
        self.home.mkdir()
        (self.repo / ".git").mkdir(parents=True)

    def rodar(self, *args, cwd=None):
        env = dict(os.environ, HOME=str(self.home))
        return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=cwd or self.repo, env=env,
                              capture_output=True, text=True)


class Novo(Base):
    def test_projeto_grava_em_docs_ideas_do_repositorio_com_data_e_slug(self):
        # Act
        r = self.rodar("new", "--title", "Estudo em Dupla", "--onde", "projeto")
        # Assert
        hoje = datetime.date.today().isoformat()
        esperado = self.repo / "docs" / "ideas" / f"{hoje}-estudo-em-dupla.md"
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), str(esperado))
        texto = esperado.read_text(encoding="utf-8")
        self.assertIn("## Ideia: Estudo em Dupla\n- **Estado:** explorando\n", texto)

    def test_pessoal_grava_fora_do_repositorio_mesmo_dentro_de_um(self):
        # Act
        r = self.rodar("new", "--title", "Café por assinatura", "--onde", "pessoal")
        # Assert
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.strip().startswith(str(self.home / "ideas") + "/"))
        self.assertFalse((self.repo / "docs").exists())

    def test_projeto_fora_de_repositorio_sai_com_2_e_sugere_pessoal(self):
        # Act
        r = self.rodar("new", "--title", "X", "--onde", "projeto", cwd=self.home)
        # Assert
        self.assertEqual(r.returncode, 2)
        self.assertIn("--onde pessoal", r.stderr)

    def test_mesmo_titulo_no_mesmo_dia_nao_sobrescreve(self):
        # Arrange
        self.rodar("new", "--title", "X", "--onde", "pessoal")
        # Act
        r = self.rodar("new", "--title", "X", "--onde", "pessoal")
        # Assert
        self.assertEqual(r.returncode, 2)
        self.assertIn("já existe", r.stderr)


class Listar(Base):
    def test_lista_os_dois_lugares_com_o_estado_de_cada_ideia(self):
        # Arrange
        self.rodar("new", "--title", "Do projeto", "--onde", "projeto")
        self.rodar("new", "--title", "Solta", "--onde", "pessoal")
        # Act
        r = self.rodar("list")
        # Assert
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("do-projeto.md", r.stdout)
        self.assertIn("solta.md", r.stdout)
        self.assertIn("  - Do projeto: explorando", r.stdout)

    def test_sem_exploracao_avisa(self):
        # Act
        r = self.rodar("list", cwd=self.home)
        # Assert
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), "nenhuma exploração ainda")


DOC = """# Explorar

## Ideia: Estudo em dupla
- **Estado:** explorando
- **Por que pode dar certo:** revisão cruzada

## Ideia: Café por assinatura
- **Estado:** explorando
"""


class ComDocumento(Base):
    def setUp(self):
        super().setUp()
        self.doc = self.home / "ideas" / "2026-12-19-explorar.md"
        self.doc.parent.mkdir()
        self.doc.write_text(DOC, encoding="utf-8")


class Estado(ComDocumento):
    def test_status_muda_so_a_ideia_pedida(self):
        # Act
        r = self.rodar("status", "explorar", "cafe-por-assinatura", "guardada")
        # Assert
        self.assertEqual(r.returncode, 0, r.stderr)
        texto = self.doc.read_text(encoding="utf-8")
        self.assertIn("## Ideia: Estudo em dupla\n- **Estado:** explorando", texto)
        self.assertIn("## Ideia: Café por assinatura\n- **Estado:** guardada", texto)

    def test_estado_invalido_lista_os_validos(self):
        # Act
        r = self.rodar("status", "explorar", "estudo-em-dupla", "feita")
        # Assert
        self.assertEqual(r.returncode, 2)
        self.assertIn("explorando, pronta, guardada, descartada, passou", r.stderr)

    def test_ideia_que_nao_existe_diz_as_que_existem(self):
        # Act
        r = self.rodar("status", "explorar", "pizza", "pronta")
        # Assert
        self.assertEqual(r.returncode, 2)
        self.assertIn("estudo-em-dupla, cafe-por-assinatura", r.stderr)

    def test_handoff_imprime_a_secao_e_marca_passou(self):
        # Act
        r = self.rodar("handoff", "2026-12-19-explorar", "estudo-em-dupla")
        # Assert
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"Documento: {self.doc}", r.stdout)
        self.assertIn("- **Por que pode dar certo:** revisão cruzada", r.stdout)
        self.assertNotIn("Café por assinatura", r.stdout)
        self.assertIn("## Ideia: Estudo em dupla\n- **Estado:** passou", self.doc.read_text(encoding="utf-8"))

    def test_documento_nos_dois_lugares_pede_raiz(self):
        # Arrange
        copia = self.repo / "docs" / "ideas" / self.doc.name
        copia.parent.mkdir(parents=True)
        copia.write_text(DOC, encoding="utf-8")
        # Act
        r = self.rodar("status", "explorar", "estudo-em-dupla", "pronta")
        # Assert
        self.assertEqual(r.returncode, 2)
        self.assertIn("--raiz", r.stderr)

    def test_documento_que_nao_existe_sai_com_2(self):
        # Act
        r = self.rodar("handoff", "nada", "x")
        # Assert
        self.assertEqual(r.returncode, 2)
        self.assertIn("2026-12-19-explorar", r.stderr)


class Bordas(ComDocumento):
    def test_status_aceita_anotacao_na_linha_de_estado(self):
        # Arrange
        texto = self.doc.read_text(encoding="utf-8").replace(
            "## Ideia: Estudo em dupla\n- **Estado:** explorando", "## Ideia: Estudo em dupla\n- **Estado:** explorando (falta preço) ")
        self.doc.write_text(texto, encoding="utf-8")
        # Act
        r = self.rodar("status", "explorar", "estudo-em-dupla", "pronta")
        # Assert
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("## Ideia: Estudo em dupla\n- **Estado:** pronta\n", self.doc.read_text(encoding="utf-8"))

    def test_secao_sem_linha_de_estado_sai_com_2(self):
        # Arrange
        self.doc.write_text("## Ideia: Solta\n- **Em aberto:** tudo\n", encoding="utf-8")
        # Act
        r = self.rodar("status", "explorar", "solta", "pronta")
        # Assert
        self.assertEqual(r.returncode, 2)
        self.assertIn("Estado", r.stderr)

    def test_aceita_caminho_do_documento_e_nome_da_ideia(self):
        # Act
        r = self.rodar("status", str(self.doc), "Café por assinatura", "guardada")
        # Assert
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("## Ideia: Café por assinatura\n- **Estado:** guardada", self.doc.read_text(encoding="utf-8"))

    def test_handoff_da_ultima_ideia_nao_leva_o_ranking(self):
        # Arrange
        self.doc.write_text(DOC + "\n## Ranking\n1. Estudo em dupla — mais barato\n", encoding="utf-8")
        # Act
        r = self.rodar("handoff", "explorar", "cafe-por-assinatura")
        # Assert
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("Ranking", r.stdout)
        self.assertIn("## Ranking\n1. Estudo em dupla", self.doc.read_text(encoding="utf-8"))


class TituloVazio(Base):
    def test_titulo_sem_letras_sai_com_2(self):
        # Act
        r = self.rodar("new", "--title", "!!!", "--onde", "pessoal")
        # Assert
        self.assertEqual(r.returncode, 2)
        self.assertFalse((self.home / "ideas").exists())
