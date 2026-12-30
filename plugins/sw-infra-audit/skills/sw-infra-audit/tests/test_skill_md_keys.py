# tests/test_skill_md_keys.py
"""O que a SKILL.md promete sobre as chaves de acesso."""
from pathlib import Path

# Espaços normalizados: a quebra de linha do Markdown não pode reprovar o teste.
SKILL = " ".join((Path(__file__).resolve().parents[1] / "SKILL.md").read_text(encoding="utf-8").split())


def test_diz_onde_ficam_as_chaves_o_padrao_do_nome_e_o_comando():
    for trecho in ("### Chaves de acesso", "~/.config/sw-infra-audit/keys.env",
                   "ALVO_COMPONENTE_TIPO", "configurar.py keys --criar", "chmod 600",
                   "o arquivo vence o ambiente", "sem espaço em volta do `=`",
                   "que não foi você quem escreveu"):
        assert trecho in SKILL


def test_a_chave_nunca_passa_pelo_chat():
    assert "Nunca peça o valor de uma chave no chat" in SKILL


def test_nao_manda_mais_exportar_a_variavel():
    assert "exportá-la antes da auditoria" not in SKILL
    assert "| `keys [--criar]` |" in SKILL


def test_senha_ja_colada_no_chat_nao_e_gravada():
    for trecho in ("Se o dono já colou a senha na conversa", "não a grave em lugar nenhum",
                   "recomende trocar a senha"):
        assert trecho in SKILL


def test_fila_ganha_a_chave_por_uma_linha_no_alvos_toml():
    assert "Para componente de fila não há comando" in SKILL
    assert 'senha_env = "PRODUCAO_INFRA_RABBITMQ_PASSWORD"' in SKILL


def test_um_exemplo_de_nome_so():
    assert "SENHA_BROKER" not in SKILL and "PRODUCAO_BROKER_PASSWORD" not in SKILL
