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
        for trecho in ("__comentarios/feito", '{"parar": true}', "30 minutos", "__aplicar"):
            self.assertIn(trecho, iterar, trecho)
        self.assertNotIn("__comentarios/apagar", iterar)
        self.assertIn("no máximo 8 problemas", revisor)
