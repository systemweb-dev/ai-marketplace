# Plano de implementação — vários pacotes numa rodada

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [x]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** o diagnóstico cobre vários pacotes numa rodada, num `fatos.json` e num relatório só.

**Arquitetura:** `lib/escopos.py` acha os pacotes e junta os fatos de cada escopo; `diagnose.py` ganha `--pacotes` e
`--escopo` repetível; `report.py` mostra a seção "Por pacote".

**Stack:** Python 3 stdlib, pytest. Trabalho em `~/.claude/skills/sw-auto-test` (abaixo, `AT`).

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Um escopo só não ganha `escopos` e a suíte existente passa | Task 2, `test_um_escopo_so_nao_ganha_escopos`; Task 4, suíte inteira |

Suposição de risco (a pasta de saída comum mistura pacotes): a Task 2 prova com runner falso, contagem por pacote.

---

### Task 1: `lib/escopos.py`

**Arquivos:**
- Criar: `AT/scripts/lib/escopos.py`
- Teste: `AT/tests/test_escopos.py`

**Depende de:** nada

**Contrato que esta task publica:** `pacotes(raiz) -> list[dict]`, `juntar(partes: list, raizes: list) -> dict`

- [x] **Step 1: escrever os testes que falham**

```python
# tests/test_escopos.py
from lib import escopos


def test_pacotes_acha_as_pastas_com_manifesto_e_teste(repo):
    # Arrange
    repo.escrever({
        "api/pyproject.toml": "[project]\nname = 'api'\n",
        "api/tests/test_a.py": "def test_a():\n    assert 1\n",
        "web/package.json": "{}\n",
        "web/src/soma.test.ts": "it('soma', () => { expect(1).toBe(1) })\n",
        "docs/package.json": "{}\n",
        "web/node_modules/lib/package.json": "{}\n",
        "web/node_modules/lib/x.test.js": "it('x', () => {})\n",
        "tests/test_raiz.py": "def test_r():\n    assert 1\n",
    })
    # Act
    achados = escopos.pacotes(repo.path)
    # Assert
    assert achados == [{"raiz": "api", "manifesto": "pyproject.toml", "arquivos": 1, "testes": 1},
                       {"raiz": "web", "manifesto": "package.json", "arquivos": 1, "testes": 1}]


def _fatos(caminho, execucao):
    return {"versao": 1, "repo": {"toplevel": "/r", "branch": "master", "head": "h"},
            "escopo": {"tipo": "pacote", "raiz": "x"},
            "stacks": [{"linguagem": "python", "runner": "pytest", "nativo": True, "config": None}],
            "ambiente": {"banco": []},
            "inventario": {"arquivos": 1, "testes": 2, "por_suite": {"unit": 2},
                           "lista": [{"caminho": caminho, "testes": 2, "suite": "unit", "origem": "padrao",
                                      "motivo": "m"}],
                           "organizacao": [{"caminho": caminho, "suite": "unit", "destino": "tests/unit",
                                            "motivo": "m"}]},
            "execucao": execucao,
            "cobertura": {"disponivel": False, "ferramenta": None, "por_arquivo": []},
            "sinais": [{"regra": "espera_fixa", "caminho": caminho, "linha": 3, "evidencia": "sleep(", "teste": "t"},
                       {"regra": "execucao_estourou", "caminho": ".", "linha": 1, "evidencia": "e", "teste": ""}],
            "suspeitos": [caminho]}


def _execucao(verde, passou, faixa, rodou=True):
    return {"rodou": rodou, "comando": "pytest" if rodou else None, "verde": verde, "timeout": False,
            "passou": passou, "falhou": 0 if verde else 1, "pulado": 0, "duracao_faixa": faixa,
            "lentos": [{"teste": "t_lento", "faixa": faixa}] if rodou else []}


def test_juntar_prefixa_os_caminhos_e_soma_a_execucao():
    # Arrange
    a = _fatos("tests/test_a.py", _execucao(True, 2, "<1s"))
    b = _fatos("tests/test_b.py", _execucao(False, 3, "10-60s"))
    # Act
    junto = escopos.juntar([a, b], ["api", "web"])
    # Assert
    assert junto["escopo"] == {"tipo": "varios", "raiz": ".", "raizes": ["api", "web"]}
    assert [i["caminho"] for i in junto["inventario"]["lista"]] == ["api/tests/test_a.py", "web/tests/test_b.py"]
    assert [o["destino"] for o in junto["inventario"]["organizacao"]] == ["api/tests/unit", "web/tests/unit"]
    assert [s["caminho"] for s in junto["sinais"]] == ["api/tests/test_a.py", "api", "web/tests/test_b.py", "web"]
    assert junto["suspeitos"] == ["api/tests/test_a.py", "web/tests/test_b.py"]
    assert (junto["inventario"]["testes"], junto["inventario"]["por_suite"]) == (4, {"unit": 4})
    assert (junto["execucao"]["passou"], junto["execucao"]["falhou"]) == (5, 1)
    assert junto["execucao"]["verde"] is False
    assert junto["execucao"]["duracao_faixa"] == "10-60s"
    assert [lento["escopo"] for lento in junto["execucao"]["lentos"]] == ["api", "web"]
    assert [e["raiz"] for e in junto["escopos"]] == ["api", "web"]


def test_verde_so_quando_todas_que_rodaram_sao_verdes_e_sem_leitura_contamina():
    # Arrange
    verdes = [_fatos("a.py", _execucao(True, 1, "<1s")), _fatos("b.py", _execucao(True, 1, "<1s"))]
    sem_leitura = [_fatos("a.py", _execucao(True, 1, "<1s")), _fatos("b.py", _execucao(None, 0, None))]
    nada = [_fatos("a.py", _execucao(None, 0, None, rodou=False)), _fatos("b.py", _execucao(None, 0, None, rodou=False))]
    # Act
    resultados = [escopos.juntar(p, ["a", "b"])["execucao"]["verde"] for p in (verdes, sem_leitura, nada)]
    # Assert
    assert resultados == [True, None, None]
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_escopos.py`
Esperado: FALHA na coleta com `ImportError: cannot import name 'escopos'`.

- [x] **Step 3: escrever o mínimo que faz passar**

```python
"""Vários escopos numa rodada: achar os pacotes com teste e juntar os fatos de cada um num só."""
import os
from pathlib import Path

from lib import inventario
from lib.stacks import base as stacks_base

MANIFESTOS = ("package.json", "composer.json", "pyproject.toml", "setup.py", "setup.cfg", "go.mod",
              "Cargo.toml", "pom.xml", "build.gradle", "build.gradle.kts", "Gemfile")
PROFUNDIDADE = 3
_ORDEM_DAS_FAIXAS = [nome for _, nome in stacks_base.FAIXAS]


def pacotes(raiz) -> list:
    """Pastas até 3 níveis abaixo da raiz com manifesto e algum arquivo de teste."""
    raiz = Path(raiz)
    saida = []
    for pasta, subpastas, arquivos in os.walk(raiz):
        atual = Path(pasta)
        nivel = len(atual.relative_to(raiz).parts)
        subpastas[:] = [] if nivel >= PROFUNDIDADE else sorted(
            s for s in subpastas if s not in inventario.IGNORAR and not s.startswith("."))
        if nivel == 0:
            continue
        manifesto = (next((m for m in MANIFESTOS if m in arquivos), None)
                     or next((a for a in sorted(arquivos) if a.endswith(".csproj")), None))
        if manifesto is None:
            continue
        dados = inventario.varrer(atual)
        if dados["arquivos"]:
            saida.append({"raiz": atual.relative_to(raiz).as_posix(), "manifesto": manifesto,
                          "arquivos": dados["arquivos"], "testes": dados["testes"]})
    return saida


def _no_repo(raiz: str, caminho: str) -> str:
    if raiz in (".", ""):
        return caminho
    return raiz if caminho in (".", "") else f"{raiz}/{caminho}"


def _somar_execucao(execucoes: list) -> dict:
    """Passou/falhou/pulado somam; verde só se todas as que rodaram forem verdes; a faixa é a mais lenta."""
    rodaram = [e for e in execucoes if e.get("rodou")]
    verdes = [e.get("verde") for e in rodaram]
    faixas = [e["duracao_faixa"] for e in rodaram if e.get("duracao_faixa")]
    return {"rodou": bool(rodaram),
            "comando": " ; ".join(e["comando"] for e in rodaram if e.get("comando")) or None,
            "verde": None if not rodaram or None in verdes else all(verdes),
            "timeout": any(e.get("timeout") for e in execucoes),
            "passou": sum(e.get("passou", 0) for e in execucoes),
            "falhou": sum(e.get("falhou", 0) for e in execucoes),
            "pulado": sum(e.get("pulado", 0) for e in execucoes),
            "duracao_faixa": max(faixas, key=_ORDEM_DAS_FAIXAS.index, default=None), "lentos": []}


def juntar(partes: list, raizes: list) -> dict:
    """Um fatos só a partir dos fatos de cada escopo; os caminhos passam a ser relativos ao repositório."""
    inv_junto = {"arquivos": 0, "testes": 0, "por_suite": {}, "lista": [], "organizacao": []}
    sinais, suspeitos, stacks, banco, por_arquivo, resumo = [], set(), [], [], [], []
    execucao = _somar_execucao([fatos["execucao"] for fatos in partes])
    for raiz, fatos in zip(raizes, partes):
        inv = fatos["inventario"]
        inv_junto["arquivos"] += inv["arquivos"]
        inv_junto["testes"] += inv["testes"]
        for suite, quantos in inv["por_suite"].items():
            inv_junto["por_suite"][suite] = inv_junto["por_suite"].get(suite, 0) + quantos
        inv_junto["lista"] += [dict(a, caminho=_no_repo(raiz, a["caminho"])) for a in inv["lista"]]
        inv_junto["organizacao"] += [dict(o, caminho=_no_repo(raiz, o["caminho"]),
                                          destino=_no_repo(raiz, o["destino"]))
                                     for o in inv.get("organizacao", [])]
        sinais += [dict(s, caminho=_no_repo(raiz, s["caminho"])) for s in fatos["sinais"]]
        suspeitos.update(_no_repo(raiz, c) for c in fatos["suspeitos"])
        stacks += [dict(s, escopo=raiz) for s in fatos["stacks"]]
        banco += [f"{raiz}: {marca}" for marca in fatos["ambiente"]["banco"]]
        por_arquivo += [dict(c, caminho=_no_repo(raiz, c["caminho"]))
                        for c in fatos["cobertura"].get("por_arquivo") or []]
        execucao["lentos"] += [dict(lento, escopo=raiz) for lento in fatos["execucao"].get("lentos", [])]
        resumo.append({"raiz": raiz, "arquivos": inv["arquivos"], "testes": inv["testes"],
                       "por_suite": inv["por_suite"], "runners": [s["runner"] for s in fatos["stacks"]],
                       "execucao": fatos["execucao"]})
    ferramentas = sorted({f["cobertura"]["ferramenta"] for f in partes if f["cobertura"].get("ferramenta")})
    return {"versao": partes[0]["versao"], "repo": partes[0]["repo"],
            "escopo": {"tipo": "varios", "raiz": ".", "raizes": list(raizes)},
            "stacks": stacks, "ambiente": {"banco": banco}, "inventario": inv_junto, "execucao": execucao,
            "cobertura": {"disponivel": bool(por_arquivo), "ferramenta": ", ".join(ferramentas) or None,
                          "por_arquivo": por_arquivo},
            "sinais": sinais, "suspeitos": sorted(suspeitos), "escopos": resumo}
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_escopos.py`
Esperado: 3 passed.

### Task 2: `diagnose.py` com `--pacotes` e `--escopo` repetível

**Arquivos:**
- Alterar: `AT/scripts/diagnose.py:132-185` (`main`)
- Teste: `AT/tests/test_diagnose_estatico.py`, `AT/tests/test_diagnose_executar.py`

**Depende de:** Task 1

- [x] **Step 1: escrever os testes que falham**

No fim de `tests/test_diagnose_estatico.py`:

```python
def _dois_pacotes(repo):
    repo.escrever({
        "api/pyproject.toml": "[tool.pytest.ini_options]\ntestpaths = ['tests']\n",
        "api/tests/test_a.py": "def test_a():\n    assert 1\n",
        "web/pyproject.toml": "[tool.pytest.ini_options]\ntestpaths = ['tests']\n",
        "web/tests/test_b.py": "import time\n\ndef test_b():\n    time.sleep(1)\n    assert 1\n",
    })
    repo.commit("chore: dois pacotes")


def test_varios_escopos_viram_um_fatos_so(repo):
    # Arrange
    _dois_pacotes(repo)
    # Act
    codigo = rodar(repo, "--escopo", "api", "--escopo", "web", "--escopo", "api/")
    # Assert
    assert codigo == 0
    fatos = json.loads(pastas.fatos(repo.path).read_text(encoding="utf-8"))
    assert fatos["escopo"] == {"tipo": "varios", "raiz": ".", "raizes": ["api", "web"]}
    assert [a["caminho"] for a in fatos["inventario"]["lista"]] == ["api/tests/test_a.py", "web/tests/test_b.py"]
    assert [(s["regra"], s["caminho"]) for s in fatos["sinais"]] == [("espera_fixa", "web/tests/test_b.py")]
    assert [e["raiz"] for e in fatos["escopos"]] == ["api", "web"]


def test_um_escopo_so_nao_ganha_escopos(repo):
    # Arrange
    _dois_pacotes(repo)
    # Act
    assert rodar(repo, "--escopo", "api") == 0
    # Assert
    fatos = json.loads(pastas.fatos(repo.path).read_text(encoding="utf-8"))
    assert "escopos" not in fatos
    assert fatos["escopo"] == {"tipo": "pacote", "raiz": "api"}


def test_pacotes_lista_e_sai_sem_gravar_fatos(repo, capsys):
    # Arrange
    _dois_pacotes(repo)
    # Act
    codigo = rodar(repo, "--pacotes")
    # Assert
    assert codigo == 0
    assert capsys.readouterr().out.splitlines() == [
        "api\tpyproject.toml\t1 arquivo(s) · 1 teste(s)", "web\tpyproject.toml\t1 arquivo(s) · 1 teste(s)"]
    assert not pastas.fatos(repo.path).exists()
```

No fim de `tests/test_diagnose_executar.py`:

```python
def _dois_pacotes_pytest(repo):
    repo.escrever({
        "api/pyproject.toml": "[tool.pytest.ini_options]\ntestpaths = ['tests']\n",
        "api/tests/test_a.py": "def test_a():\n    assert 1\n",
        "web/pyproject.toml": "[tool.pytest.ini_options]\ntestpaths = ['tests']\n",
        "web/tests/test_b.py": "def test_b():\n    assert 1\n",
    })
    repo.commit("chore: dois pacotes")


def test_varios_escopos_executam_cada_um_e_somam(repo, tmp_path, monkeypatch):
    # Arrange
    _dois_pacotes_pytest(repo)
    registro = pytest_falso(tmp_path, monkeypatch)
    # Act
    assert rodar(repo, "--executar", "--escopo", "api", "--escopo", "web") == 0
    # Assert
    fatos = fatos_de(repo)
    assert [c.split()[1] for c in chamadas(registro)] == ["--collect-only", "-q", "--collect-only", "-q"]
    assert [(e["raiz"], e["execucao"]["passou"]) for e in fatos["escopos"]] == [("api", 2), ("web", 2)]
    assert (fatos["execucao"]["passou"], fatos["execucao"]["verde"]) == (4, True)


def test_banco_em_qualquer_escopo_barra_antes_de_executar_os_outros(repo, tmp_path, monkeypatch, capsys):
    # Arrange
    _dois_pacotes_pytest(repo)
    repo.escrever({"web/.env.testing": "DB_HOST=localhost\n"})
    registro = pytest_falso(tmp_path, monkeypatch)
    # Act
    codigo = rodar(repo, "--executar", "--escopo", "api", "--escopo", "web")
    # Assert
    assert codigo == 2
    assert chamadas(registro) == []
    assert "--banco-ok" in capsys.readouterr().err
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_diagnose_estatico.py tests/test_diagnose_executar.py -k "escopo or pacotes"`
Esperado: FALHA (o argparse guarda só o último `--escopo`; `--pacotes` não existe).

- [x] **Step 3: escrever o mínimo que faz passar**

Em `main`, troque o argumento e acrescente o novo:

```python
    ap.add_argument("--escopo", action="append", default=None,
                    help="subpasta a diagnosticar; repita para várias numa rodada (monorepo)")
    ap.add_argument("--pacotes", action="store_true", help="lista os pacotes com teste e sai")
```

Depois de `raiz = raiz.resolve()`, no lugar do bloco que resolve e valida um `escopo`:

```python
    if args.pacotes:
        achados = escopos.pacotes(raiz)
        for pacote in achados:
            print(f"{pacote['raiz']}\t{pacote['manifesto']}\t"
                  f"{pacote['arquivos']} arquivo(s) · {pacote['testes']} teste(s)")
        if not achados:
            print("nenhum pacote com manifesto e teste abaixo da raiz")
        return EXIT_OK
    alvos = []
    for pedido in args.escopo or [None]:
        escopo = (raiz / pedido).resolve() if pedido else raiz
        if not escopo.is_dir():
            print(f"--escopo {escopo} não existe.", file=sys.stderr)
            return EXIT_PARADA
        if not escopo.is_relative_to(raiz):
            print(f"--escopo precisa estar dentro de --repo ({raiz}).", file=sys.stderr)
            return EXIT_PARADA
        if escopo not in alvos:
            alvos.append(escopo)
```

No lugar de `fatos = apurar(raiz, escopo)` e do bloco `if args.executar:`:

```python
    partes = [apurar(raiz, escopo) for escopo in alvos]
    if args.executar:
        marcas = list(dict.fromkeys(m for escopo in alvos for m in execucao.banco_a_vista(escopo)))
        if marcas and not args.banco_ok:
            print("Banco configurado no ambiente de teste: " + ", ".join(marcas) + ".\n"
                  "A coleta já importa conftest/bootstrap e pode conectar ou truncar banco. "
                  "Confirme com --banco-ok se este ambiente for descartável.", file=sys.stderr)
            return EXIT_PARADA
        for parte, escopo in zip(partes, alvos):
            parte["execucao"]["timeout"] = False
            executar(parte, raiz, escopo, args.cobertura, args.timeout)
    fatos = partes[0] if len(partes) == 1 else escopos.juntar(partes, [p["escopo"]["raiz"] for p in partes])
```

No `import` de `lib`, acrescente `escopos`. Na linha que imprime o escopo, use
`", ".join(fatos["escopo"].get("raizes") or [fatos["escopo"]["raiz"]])`.

- [x] **Step 4: rodar os testes da área**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_diagnose_estatico.py tests/test_diagnose_executar.py tests/test_escopos.py`
Esperado: tudo passa.

### Task 3: relatório com "Por pacote", SKILL.md e CHANGELOG

**Arquivos:**
- Alterar: `AT/scripts/report.py:176-200` (`montar`)
- Alterar: `AT/SKILL.md:125-133` (passos 1 e 2)
- Alterar: `CHANGELOG.md` (repo)
- Teste: `AT/tests/test_report_montar.py`

**Depende de:** Task 2

- [x] **Step 1: escrever o teste que falha**

```python
def test_relatorio_de_varios_escopos_tem_a_secao_por_pacote():
    # Arrange
    nao_rodou = {"rodou": False, "verde": None, "timeout": False, "passou": 0, "falhou": 0}
    vermelha = {"rodou": True, "verde": False, "timeout": False, "passou": 3, "falhou": 1}
    fatos = dict(FATOS, escopo={"tipo": "varios", "raiz": ".", "raizes": ["api", "web"]},
                 escopos=[{"raiz": "api", "arquivos": 2, "testes": 5, "por_suite": {"unit": 5}, "execucao": nao_rodou},
                          {"raiz": "web", "arquivos": 1, "testes": 4, "por_suite": {"e2e": 4}, "execucao": vermelha}])
    # Act
    texto = report.montar(fatos, {"versao": 1, "achados": [], "nao_e_problema": []}, "2026-12-18")
    # Assert
    assert texto.startswith("# Saúde dos testes — api, web\n")
    assert "| `api` | 2 | 5 | unit 5 | não executada |" in texto
    assert "| `web` | 1 | 4 | e2e 4 | VERMELHA: 3 passaram, 1 falharam |" in texto
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_report_montar.py -k por_pacote`
Esperado: FALHA no título.

- [x] **Step 3: escrever o mínimo que faz passar**

Em `report.py`, antes de `montar`:

```python
def _execucao_curta(execucao: dict) -> str:
    if not execucao.get("rodou"):
        return "não executada"
    if execucao.get("timeout"):
        return "estourou o tempo"
    if execucao.get("verde") is None:
        return "sem leitura"
    estado = "verde" if execucao["verde"] else "VERMELHA"
    return f"{estado}: {execucao.get('passou', 0)} passaram, {execucao.get('falhou', 0)} falharam"
```

Em `montar`, o título vira:

```python
    alvo = ", ".join(fatos["escopo"].get("raizes") or [fatos["escopo"]["raiz"]])
    linhas = [f"# Saúde dos testes — {alvo}", ""]
```

e, antes de `linhas += ["## Notas por dimensão", ...]`:

```python
    if fatos.get("escopos"):
        linhas += ["## Por pacote", "", "| Pacote | Arquivos | Testes | Tipos | Execução |", "|---|---|---|---|---|"]
        for item in fatos["escopos"]:
            tipos = " · ".join(f"{suite} {qtd}" for suite, qtd in sorted(item["por_suite"].items()))
            linhas.append(f"| `{uma_linha(item['raiz'])}` | {item['arquivos']} | {item['testes']} | {tipos} | "
                          f"{_execucao_curta(item['execucao'])} |")
        linhas.append("")
```

No SKILL.md, o passo 1 vira (mesmo número de linhas):

```markdown
Em monorepo, rode `diagnose.py --pacotes` e ofereça os pacotes num `AskUserQuestion` multiSelect, com o que o
usuário apontou marcado; vários viram `--escopo a --escopo b`, numa rodada e num relatório só.
```

e o comando do passo 2 vira `python3 <skill-dir>/scripts/diagnose.py [--escopo <pacote> ...]`.

No `CHANGELOG.md`, primeira linha de "### Alterado" sob "## [Não publicado]":

```markdown
- sw-auto-test 0.4.0: vários pacotes numa rodada. `diagnose.py --pacotes` lista os pacotes com teste, `--escopo` pode se repetir, e a rodada sai num `fatos.json` e num relatório só, com a seção "Por pacote"; cada pacote executa o próprio runner e o resultado é somado.
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_report_montar.py tests/test_skill_md.py`
Esperado: tudo passa.

### Task 4: suíte inteira e rodada real

**Arquivos:**
- Criar: `<scratchpad>/multi-real/` (descartável)
- Teste: `AT/tests/` (suíte inteira)

**Depende de:** Task 3

- [x] **Step 1: suíte e rodada real**

```bash
cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests | tail -1
G=<scratchpad>/multi-real; rm -rf $G; mkdir -p $G/api/tests $G/web/tests && cd $G && git init -q
printf '[project]\nname = "api"\n' > api/pyproject.toml; printf 'def test_a():\n    assert 1\n' > api/tests/test_a.py
printf '{}\n' > web/package.json; printf "it('b', () => { expect(1).toBe(1) })\n" > web/tests/b.test.js
git add -A && git -c user.email=t@t -c user.name=t commit -qm init && cd -
AT=~/.claude/skills/sw-auto-test/scripts
python3 $AT/diagnose.py --repo $G --pacotes
python3 $AT/diagnose.py --repo $G --escopo api --escopo web
echo '{"versao":1,"achados":[],"nao_e_problema":[]}' > $G/.git/sw-auto-test/achados.json
python3 $AT/report.py --repo $G && sed -n '1,20p' $G/.git/sw-auto-test/test-health-report.md
git -C $G status --porcelain
```

Esperado: suíte verde; `--pacotes` lista `api` e `web`; o relatório abre com "api, web" e tem a tabela "Por pacote";
`status` vazio. Rode também `--pacotes` (só leitura) num monorepo real e registre o resultado. Apague
`<scratchpad>/multi-real` ao fim.

---

## Ajustes durante a execução
- **2026-12-18** — Base da revisão final: cópia da skill antes da execução em <scratchpad>/at-base.
- **2026-12-18** — Task 4: `--pacotes` num monorepo real listou `frontend`, `frontend/android` e `frontend/android/app` com os mesmos testes. `pacotes` para de descer ao achar um pacote, e `diagnose` descarta, com aviso, escopo dentro de outro da mesma rodada. 2 testes novos; suíte 186 verdes. Rodada real: relatório com "api, web" e a tabela "Por pacote", `git status` vazio.
- **2026-12-18** — code review [HIGH], a suposição de risco do spec: a pasta de saída comum deixava o pacote cujo runner não grava resultado ler o junit e a cobertura do anterior (também afetava rodada anterior com um escopo só). `executar` esvazia a pasta antes de rodar; teste com runner falso que só grava dentro de `api`. Suíte 187 verdes.
