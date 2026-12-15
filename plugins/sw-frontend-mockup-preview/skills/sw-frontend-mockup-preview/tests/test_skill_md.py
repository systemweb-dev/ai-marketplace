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
