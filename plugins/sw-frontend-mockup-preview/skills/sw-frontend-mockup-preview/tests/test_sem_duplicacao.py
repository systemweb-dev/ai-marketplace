"""Cada regra mora num lugar só: as cópias que já se contradisseram não voltam."""
import re
import unittest
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DOCS = {p.relative_to(RAIZ).as_posix(): re.sub(r"\s+", " ", p.read_text(encoding="utf-8"))
        for p in [RAIZ / "SKILL.md", *sorted((RAIZ / "references").glob("*.md"))]}


def onde(trecho):
    return [nome for nome, texto in DOCS.items() if trecho in texto]


class UmLugarSo(unittest.TestCase):
    def test_regra_vive_so_no_lugar_canonico(self):
        casos = {
            "eu produziria isto": ["SKILL.md"],
            "Ignorar para ficar verde": ["references/detector.md"],
            "R$ 1.847,30": ["references/piso-e-recusas.md"],
            "Por que importa:": ["references/tecnicas-de-design.md"],
            "github.com/pbakaus/impeccable": ["references/piso-e-recusas.md"],
            "prefers-reduced-motion: reduce": ["references/animacoes.md"],
        }
        for trecho, esperado in casos.items():
            with self.subTest(trecho=trecho):
                self.assertEqual(onde(trecho), esperado)

    def test_nome_do_painel_bate_com_a_tela(self):
        harness = (RAIZ / "assets/harness.html").read_text(encoding="utf-8")
        self.assertIn("'Telas do fluxo'", harness)
        self.assertEqual(onde("Ir para a tela"), [])
        self.assertIn("references/tela-do-preview.md", onde("Telas do fluxo"))

    def test_sem_tokens_nao_manda_usar_os_defaults_do_harness(self):
        texto = DOCS["references/token-extraction.md"]
        self.assertNotIn("Use defaults neutros", texto)
        self.assertIn("os tokens do harness não viram o design", texto)


if __name__ == "__main__":
    unittest.main()
