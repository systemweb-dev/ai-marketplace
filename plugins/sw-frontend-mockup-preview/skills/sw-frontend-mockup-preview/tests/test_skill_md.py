"""A SKILL.md fica enxuta e não aponta para reference que não existe."""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SKILL = (RAIZ / "SKILL.md").read_text(encoding="utf-8")


class SkillMd(unittest.TestCase):
    def test_skill_md_cabe_em_320_linhas(self):
        self.assertLessEqual(SKILL.count("\n"), 320)

    def test_toda_reference_citada_existe(self):
        citadas = set(re.findall(r"references/[a-z0-9-]+\.md", SKILL))

        faltando = [c for c in sorted(citadas) if not (RAIZ / c).exists()]
        self.assertEqual(faltando, [])

    def test_abertura_sempre_3_com_revisor_e_a_escuta_da_tela(self):
        raiz = Path(__file__).resolve().parent.parent
        plano = lambda nome: " ".join((raiz / nome).read_text(encoding="utf-8").split())
        skill, iterar, revisor = plano("SKILL.md"), plano("references/iterar.md"), plano("references/revisor.md")

        self.assertNotIn("Quantas variações", skill)
        for trecho in ("sempre **3 variações**", "Revisão do mockup antes de te mostrar?", "references/revisor.md",
                       "scripts/esperar.py", "Aplicar tudo"):
            self.assertIn(trecho, skill, trecho)
        for trecho in ("__comentarios/feito", "Preview no ar é agente ouvindo", "__aplicar"):
            self.assertIn(trecho, iterar, trecho)
        self.assertNotIn("__comentarios/apagar", iterar)
        self.assertIn("no máximo 8 problemas", revisor)

    def test_nivel_de_mudanca_e_visual_moderno(self):
        raiz = Path(__file__).resolve().parent.parent
        plano = lambda nome: " ".join((raiz / nome).read_text(encoding="utf-8").split())
        skill, direcao, moderno = plano("SKILL.md"), plano("references/direcao.md"), plano("references/visual-moderno.md")

        for nivel in ("**Manter o padrão**", "**Modernizar mantendo a marca**", "**Direção nova**"):
            self.assertIn(nivel, skill, nivel)
        self.assertIn('"faz diferente"', direcao)
        self.assertIn("references/visual-moderno.md", skill)
        self.assertFalse((raiz / "references/esteticas-2025.md").exists())
        self.assertNotIn("esteticas-2025", skill + direcao)
        self.assertNotIn("verde-ácido", skill)
        for trecho in ("24 px", "Separe por tom", "destaque visual"):
            self.assertIn(trecho, moderno, trecho)

    def test_pedidos_do_editor_da_tela_tem_instrucao_propria(self):
        iterar = (RAIZ / "references" / "iterar.md").read_text(encoding="utf-8")
        editor = " ".join((RAIZ / "references" / "editor-da-tela.md").read_text(encoding="utf-8").split())

        self.assertIn("references/editor-da-tela.md", iterar)
        for trecho in ('data-parte="p<id>"', 'data-versao="1"', "hidden", "data-hz-correcoes",
                       "não copie `data-hz`", "só dentro do `seletor`"):
            self.assertIn(trecho, editor, trecho)
        self.assertNotIn("Por que importa:", editor)
        self.assertEqual(len(SKILL.splitlines()), 320)

    def test_documentos_falam_do_editor_e_das_correcoes(self):
        tela = " ".join((RAIZ / "references" / "tela-do-preview.md").read_text(encoding="utf-8").split())
        aplicar = " ".join((RAIZ / "references" / "aplicar-e-fidelidade.md").read_text(encoding="utf-8").split())

        for trecho in ("**Editar**", "**Redesenhar**", "**Corrigir**", "aba **Partes**", "correção já aplicada no lugar"):
            self.assertIn(trecho, tela, trecho)
        self.assertNotIn("balão do **Comentar**", tela)
        for trecho in (".mockup/partes.json", "data-hz-correcoes", "references/editor-da-tela.md"):
            self.assertIn(trecho, aplicar, trecho)
