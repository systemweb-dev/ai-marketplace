# tests/test_skill_md.py
import re
from pathlib import Path

SKILL = (Path(__file__).resolve().parent.parent / "SKILL.md").read_text(encoding="utf-8")


def test_nada_da_skill_e_gravado_no_projeto():
    # Act
    citados = re.findall(r"`([^`\s]*(?:dead-code-report\.md|escolhas\.json))`", SKILL)
    # Assert: todo arquivo que a skill grava mora na pasta de trabalho, fora da árvore do projeto
    assert citados and all(c.startswith("$PASTA/") for c in citados)
    assert "git rev-parse --path-format=absolute --git-path sw-dead-code-scan" in SKILL
    assert "na raiz do projeto" not in SKILL
