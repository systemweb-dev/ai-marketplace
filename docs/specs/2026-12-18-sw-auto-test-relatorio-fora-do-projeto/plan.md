# Plano de implementação — relatório da sw-auto-test fora do projeto

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [x]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** o `report.py` grava o `test-health-report.md` na pasta de trabalho da skill (junto do `fatos.json`), nunca no projeto.

**Arquitetura:** `gravar(raiz, escopo, texto)` escreve em `pastas.base(raiz)`, sem exclude, e avisa se houver relatório
antigo em `escopo`. O `main` passa o `--repo` (mesma chave do `fatos.json`) e confere link simbólico no destino novo.

**Stack:** Python 3 stdlib, pytest. Trabalho em `~/.claude/skills/sw-auto-test` (abaixo, `AT`); publica com
`make sync SKILL=sw-auto-test BUMP=minor`.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Depois do `report.py`, `git status --porcelain` vazio e sem relatório na raiz | Task 1, `test_relatorio_vai_para_a_pasta_de_trabalho_e_o_projeto_fica_limpo`; Task 3, rodada real |
| `report.py` não escreve em `.git/info/exclude` | Task 1, mesmo teste (exclude sem a linha) |

Sem suposição arriscada: a única (ninguém depende do relatório na raiz) foi validada no brainstorming com `grep`.

---

### Task 1: `gravar` na pasta de trabalho, aviso do relatório antigo e link simbólico

**Arquivos:**
- Alterar: `AT/scripts/report.py:227-247` (`gravar`) e `AT/scripts/report.py:297-311` (`main`)
- Teste: `AT/tests/test_report_montar.py` (troca os 3 testes de exclude e o de link simbólico)

**Depende de:** nada

**Contrato que esta task publica:** `gravar(raiz: Path, escopo: Path, texto: str) -> tuple[Path, list[str]]`

- [x] **Step 1: escrever os testes que falham**

Apague `test_gravar_cria_o_arquivo_e_registra_no_exclude`, `test_gravar_duas_vezes_nao_duplica_a_linha_do_exclude`,
`test_relatorio_versionado_grava_e_avisa` e `test_relatorio_recusa_escrever_atraves_de_link_simbolico`, e ponha no
lugar:

```python
def _fatos_e_achados(raiz):
    pastas.criar(raiz)
    pastas.fatos(raiz).write_text(json.dumps(dict(FATOS, repo=dict(FATOS["repo"],
        toplevel=str(raiz), branch="master"))), encoding="utf-8")
    pastas.achados(raiz).write_text(json.dumps({"versao": 1, "achados": [], "nao_e_problema": []}),
                                    encoding="utf-8")


def test_relatorio_vai_para_a_pasta_de_trabalho_e_o_projeto_fica_limpo(repo):
    # Act
    destino, avisos = report.gravar(repo.path, repo.path, "# Saúde dos testes — .\n")
    # Assert
    assert destino == pastas.base(repo.path) / "test-health-report.md"
    assert destino.read_text(encoding="utf-8").startswith("# Saúde dos testes")
    assert not (repo.path / "test-health-report.md").exists()
    assert repo.git("status", "--porcelain").strip() == ""
    exclude = repo.path / ".git" / "info" / "exclude"
    assert not exclude.exists() or "test-health-report" not in exclude.read_text(encoding="utf-8")
    assert avisos == []


def test_fora_do_git_o_relatorio_tambem_fica_fora_do_projeto(tmp_path):
    # Arrange
    projeto = tmp_path / "skill"
    projeto.mkdir()
    # Act
    destino, _ = report.gravar(projeto, projeto, "x\n")
    # Assert
    assert destino == pastas.base(projeto) / "test-health-report.md"
    assert not destino.is_relative_to(projeto)
    assert list(projeto.iterdir()) == []


def test_relatorio_antigo_na_raiz_gera_aviso_e_fica_intacto(repo):
    # Arrange
    antigo = repo.path / "test-health-report.md"
    antigo.write_text("antigo\n", encoding="utf-8")
    # Act
    _, avisos = report.gravar(repo.path, repo.path, "novo\n")
    # Assert
    assert antigo.read_text(encoding="utf-8") == "antigo\n"
    assert avisos == [f"relatório antigo em {antigo}: pode apagar, o novo fica na pasta de trabalho"]


def test_relatorio_recusa_escrever_atraves_de_link_simbolico(repo, tmp_path):
    # Arrange
    fora = tmp_path / "fora.txt"
    fora.write_text("não pode ser sobrescrito\n", encoding="utf-8")
    _fatos_e_achados(repo.path)
    (pastas.base(repo.path) / "test-health-report.md").symlink_to(fora)
    # Act
    codigo = report.main(["--repo", str(repo.path), "--data", "2026-09-18"])
    # Assert
    assert codigo == 2
    assert fora.read_text(encoding="utf-8") == "não pode ser sobrescrito\n"
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_report_montar.py -k "relatorio or fora_do_git"`
Esperado: FALHA com `TypeError: gravar() takes 2 positional arguments but 3 were given` nos três primeiros; o do link
falha porque o `main` ainda olha a raiz do projeto (saída 0, arquivo de fora sobrescrito).

- [x] **Step 3: escrever o mínimo que faz passar**

Troque `gravar` inteira por:

```python
def gravar(raiz, escopo, texto: str):
    """Grava o relatório na pasta de trabalho da skill, nunca no projeto. Devolve (destino, avisos)."""
    destino = pastas.criar(raiz) / "test-health-report.md"
    destino.write_text(texto, encoding="utf-8")
    antigo = Path(escopo) / "test-health-report.md"
    avisos = [f"relatório antigo em {antigo}: pode apagar, o novo fica na pasta de trabalho"] if antigo.exists() else []
    return destino, avisos
```

No `main`, troque o bloco do link simbólico e a chamada:

```python
    if (pastas.base(raiz) / "test-health-report.md").is_symlink():
        # link apontando para fora faria o relatório sobrescrever arquivo de qualquer lugar
        return _ambiente("test-health-report.md é um link simbólico: não escrevo através dele. "
                         "Remova o link e rode de novo.")
```

```python
    destino, avisos = gravar(raiz, raiz_do_escopo(fatos), montar(fatos, achados, data))
```

e apague a linha `destino_raiz = raiz_do_escopo(fatos)`. Se `gitinfo` deixar de ser usado em `report.py` depois disso,
confira com `grep -n gitinfo scripts/report.py` (ele ainda é usado na checagem de branch do `main`, então fica).

- [x] **Step 4: rodar os testes da área**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_report_montar.py tests/test_report_validar.py tests/test_restricoes.py`
Esperado: tudo passa.

### Task 2: documentação e CHANGELOG

**Arquivos:**
- Alterar: `AT/SKILL.md:180-188` (passo 5)
- Alterar: `AT/references/diagnostico.md` (fim do arquivo)
- Alterar: `CHANGELOG.md` (repo)
- Teste: `AT/tests/test_skill_md.py`

**Depende de:** Task 1

- [x] **Step 1: escrever o teste que falha**

```python
def test_skill_md_diz_que_o_relatorio_fica_fora_do_projeto():
    # Arrange
    texto = " ".join(SKILL.read_text(encoding="utf-8").split())
    # Assert
    assert "O relatório fica na pasta de trabalho da skill" in texto
    assert "exclude" not in texto
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_skill_md.py`
Esperado: FALHA no primeiro assert.

- [x] **Step 3: escrever o texto**

No passo 5 do SKILL.md, logo depois do bloco ```` ```bash … report.py ``` ````, uma linha nova (a SKILL.md tem limite
de 220 linhas; hoje tem 218):

```markdown
O relatório fica na pasta de trabalho da skill, junto do `fatos.json`, nunca no projeto: o caminho sai no terminal.
```

No fim de `references/diagnostico.md`:

```markdown
## Onde fica o relatório

`test-health-report.md` vai para a pasta de trabalho (`<git-dir>/sw-auto-test` ou `<temp>/sw-auto-test-<hash>`), ao
lado do `fatos.json` e do `achados.json`. Nada do diagnóstico é gravado no projeto. Um relatório antigo na raiz, de
versão anterior, só gera aviso: apague se não for seu.
```

No `CHANGELOG.md`, primeira linha de "### Alterado" sob "## [Não publicado]":

```markdown
- sw-auto-test 0.2.0: o `test-health-report.md` passa a ficar na pasta de trabalho da skill, junto do `fatos.json`, e não na raiz do projeto (fora do git ele podia vazar para o repositório). Relatório antigo na raiz só gera aviso.
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_skill_md.py`
Esperado: tudo passa (inclusive `test_skill_md_cabe_no_limite`).

### Task 3: rodada real, dentro e fora do git

**Arquivos:**
- Criar: `<scratchpad>/at-real/` (descartável, fora do repo)

**Depende de:** Tasks 1 e 2

- [x] **Step 1: projeto fora do git**

```bash
P=<scratchpad>/at-real/semgit; rm -rf $P; mkdir -p $P/tests
printf 'def test_soma():\n    assert 1 + 1 == 2\n' > $P/tests/test_a.py
AT=~/.claude/skills/sw-auto-test/scripts
python3 $AT/diagnose.py --repo $P
D=$(python3 -c "import sys; sys.path.insert(0,'$AT'); from lib import pastas; print(pastas.base('$P'))")
echo '{"versao":1,"achados":[],"nao_e_problema":[]}' > $D/achados.json
python3 $AT/report.py --repo $P; ls -A $P
```

Esperado: `report.py` imprime um caminho dentro de `$D`; `ls -A $P` mostra só `tests`.

- [x] **Step 2: projeto git**

```bash
G=<scratchpad>/at-real/comgit; rm -rf $G; cp -r <scratchpad>/at-real/semgit $G
cd $G && git init -q && git add -A && git -c user.email=t@t -c user.name=t commit -qm init && cd -
python3 $AT/diagnose.py --repo $G
echo '{"versao":1,"achados":[],"nao_e_problema":[]}' > $G/.git/sw-auto-test/achados.json
python3 $AT/report.py --repo $G; git -C $G status --porcelain; grep -c test-health $G/.git/info/exclude
```

Esperado: caminho em `$G/.git/sw-auto-test/`, `status` vazio, `grep -c` dá 0. Apague `<scratchpad>/at-real` ao fim
e registre o resultado em "Ajustes durante a execução".

---

## Ajustes durante a execução
- **2026-12-18** — Base da revisão final: 4fe8b8d3885383ea1859650543bfb40b9cf1a96a (repo); cópia da skill antes da execução em <scratchpad>/at-base.
- **2026-12-18** — Task 1: o teste `test_em_monorepo_o_relatorio_vai_para_a_raiz_do_pacote` fixava o comportamento antigo; virou `..._nao_vai_nem_para_o_pacote_nem_para_a_raiz`. A constante `LINHA` do exclude ficou sem uso e saiu.
- **2026-12-18** — Task 2: a linha nova da SKILL.md entrou sem linha em branco antes (limite de 220 linhas; ficou em 219).
- **2026-12-18** — Task 3: fora do git o relatório foi para o temp e o projeto ficou só com `tests`; no git foi para `.git/sw-auto-test/`, exclude com 0 linhas, e o relatório antigo plantado na raiz gerou o aviso e ficou intacto.
- **2026-12-18** — code review: pasta sem permissão virou exit 2 com mensagem (teste novo); relatório único por repo anotado para a fatia 4. Suíte completa: 151 verdes.
