# Plano de implementação — fatiar tarefa gigante com mapa

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** a sw-brainstorming mede o pedido (P/M/G) e, no G, fatia em fatias verticais num mapa; o
`dossie.py` mantém o mapa em dia; a sw-plan fecha a fatia e manda pedido novo para o mapa.

**Arquitetura:** o mapa é um dossiê com `tipo: mapa` cujo `spec.md` tem a tabela `## Fatias`. A fatia é
um dossiê normal com `mapa:` e `fatia:` no frontmatter. Uma função só (`marcar_fatia`) escreve na tabela,
achando colunas pelo nome do cabeçalho e a linha pelo `#`.

**Stack:** Python 3 stdlib (`unittest`), Markdown das duas SKILL.md. Skills de trabalho em
`~/.claude/skills/sw-brainstorming` (`$BS`) e `~/.claude/skills/sw-plan` (`$PL`); publicação com
`make sync`.

**Restrições verificáveis (do spec):** o spec não declarou fitness functions; as duas suposições viram
a Task 1 (tabela robusta) e a Task 6 (medidor estável).

---

### Task 1: escrever na tabela do mapa sem depender da ordem das colunas (risco)

**Arquivos:**
- Alterar: `~/.claude/skills/sw-brainstorming/scripts/dossie.py` (depois de `progresso_do_plano`)
- Teste: `~/.claude/skills/sw-brainstorming/tests/test_dossie.py`

**Depende de:** nada

**Contrato que esta task publica:** `marcar_fatia(txt: str, fatia: int, coluna: str, valor: str) -> str`
(levanta `ValueError` se faltar a tabela, a coluna ou a linha) e `progresso_do_mapa(caminho) -> [feitas, total] | None`.

- [x] **Step 1: escrever os testes que falham**

No topo de `test_dossie.py`, trocar o import por:

```python
from dossie import ESTADOS, ler_frontmatter, marcar_fatia, progresso_do_mapa, slugify  # noqa: E402
```

E acrescentar a classe:

```python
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

    def test_fatia_ou_coluna_que_nao_existe_da_erro_claro(self):
        with self.assertRaisesRegex(ValueError, "fatia 9"):
            marcar_fatia(MAPA, 9, "Estado", "x")
        with self.assertRaisesRegex(ValueError, "coluna 'Prazo'"):
            marcar_fatia(MAPA, 1, "Prazo", "x")
        with self.assertRaisesRegex(ValueError, "## Fatias"):
            marcar_fatia("# sem tabela\n", 1, "Estado", "x")

    def test_progresso_conta_as_fatias_concluidas(self):
        caminho = Path(tempfile.mkdtemp()) / "spec.md"
        caminho.write_text(marcar_fatia(MAPA, 1, "Estado", "concluido"), encoding="utf-8")

        self.assertEqual(progresso_do_mapa(str(caminho)), [1, 2])
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-brainstorming && python3 -m unittest tests.test_dossie -v 2>&1 | tail -3`
Esperado: FALHA com `ImportError: cannot import name 'marcar_fatia'`

- [x] **Step 3: escrever o mínimo que faz passar**

Em `dossie.py`, depois de `progresso_do_plano`:

```python
def _linhas_da_tabela(linhas: list) -> list:
    """Índices das linhas da tabela logo abaixo de '## Fatias' (cabeçalho, separador, corpo)."""
    inicio = next((k for k, l in enumerate(linhas) if l.strip() == "## Fatias"), None)
    if inicio is None:
        return []
    achadas = []
    for k in range(inicio + 1, len(linhas)):
        linha = linhas[k].strip()
        if linha.startswith("|"):
            achadas.append(k)
        elif achadas or linha.startswith("#"):
            break
    return achadas


def _celulas(linha: str) -> list:
    return [c.strip() for c in linha.strip().strip("|").split("|")]


def marcar_fatia(txt: str, fatia: int, coluna: str, valor: str) -> str:
    """Escreve `valor` na `coluna` da linha `#`==fatia. Colunas pelo nome: o mapa é editado à mão
    e a ordem delas não pode quebrar o estado."""
    linhas = txt.split("\n")
    tabela = _linhas_da_tabela(linhas)
    if len(tabela) < 2:
        raise ValueError("o mapa não tem a tabela '## Fatias'")
    cabecalho = _celulas(linhas[tabela[0]])
    if coluna not in cabecalho or "#" not in cabecalho:
        raise ValueError(f"a tabela do mapa não tem a coluna '{coluna}'")
    for k in tabela[2:]:
        celulas = _celulas(linhas[k])
        celulas += [""] * (len(cabecalho) - len(celulas))
        if celulas[cabecalho.index("#")] == str(fatia):
            celulas[cabecalho.index(coluna)] = valor
            linhas[k] = "| " + " | ".join(celulas) + " |"
            return "\n".join(linhas)
    raise ValueError(f"a fatia {fatia} não está na tabela do mapa: acrescente a linha antes")


def progresso_do_mapa(caminho: str):
    """[fatias concluídas, fatias] — None se não houver tabela."""
    try:
        with open(caminho, encoding="utf-8") as f:
            linhas = f.read().split("\n")
    except OSError:
        return None
    tabela = _linhas_da_tabela(linhas)
    if len(tabela) < 3:
        return None
    cabecalho = _celulas(linhas[tabela[0]])
    if "Estado" not in cabecalho:
        return None
    estados = [(_celulas(linhas[k]) + [""] * len(cabecalho))[cabecalho.index("Estado")] for k in tabela[2:]]
    return [estados.count("concluido"), len(estados)]
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-brainstorming && python3 -m unittest tests.test_dossie -v 2>&1 | tail -3`
Esperado: `OK`

---

### Task 2: criar o mapa e a fatia pelo script

**Arquivos:**
- Alterar: `~/.claude/skills/sw-brainstorming/scripts/dossie.py` (`ESQUELETO`, `cmd_novo`, `main`, docstring de uso)
- Teste: `~/.claude/skills/sw-brainstorming/tests/test_dossie.py`

**Depende de:** Task 1

**Contrato que esta task publica:** `dossie.py novo --titulo X --mapa` e
`dossie.py novo --titulo X --mapa-de <slug> --fatia <n>`.

- [x] **Step 1: escrever os testes que falham** (métodos novos na classe `Cli`)

```python
    def mapa_com_fatias(self, n=3):
        r = self.rodar("novo", "--titulo", "Sistema de pedidos", "--mapa")
        self.assertEqual(r.returncode, 0, r.stderr)
        mapa = Path(r.stdout.strip())
        spec = mapa / "spec.md"
        sep = "|---|---|---|---|---|---|---|"
        linhas = "".join(f"\n| {i} | F{i} | entrega {i} | — | a fazer | — | |" for i in range(1, n + 1))
        spec.write_text(spec.read_text(encoding="utf-8").replace(sep, sep + linhas, 1), encoding="utf-8")
        return mapa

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
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-brainstorming && python3 -m unittest tests.test_dossie -v 2>&1 | tail -3`
Esperado: FALHA (`unrecognized arguments: --mapa`)

- [x] **Step 3: escrever o mínimo que faz passar**

Em `ESQUELETO`, trocar a linha `estado: rascunho` por `estado: rascunho{extra}`. Depois dele:

```python
ESQUELETO_MAPA = """---
titulo: {titulo}
slug: {slug}
criado: {data}
estado: rascunho
tipo: mapa
---

# Mapa — {titulo}

**Objetivo geral:** *(a skill sw-brainstorming preenche as seções a partir da conversa)*

## Fatias

| # | Fatia | Entrega | Depende de | Estado | Dossiê | Impacto |
|---|---|---|---|---|---|---|

## Decisões que valem para todas as fatias

## Fora do mapa
"""
```

`cmd_novo` inteiro:

```python
def cmd_novo(args):
    data = datetime.date.today().isoformat()
    slug = f"{data}-{slugify(args.titulo)}"
    pasta = os.path.join(args.raiz, slug)
    if os.path.isdir(pasta):
        sys.exit(f"ERRO: já existe {pasta} — use `dossie.py listar` e continue o existente.")
    if bool(args.mapa_de) != (args.fatia is not None):
        sys.exit("ERRO: --mapa-de e --fatia vão juntos")
    extra, mapa_novo = "", None
    if args.mapa_de:
        spec_mapa = caminho_do_spec(args.raiz, args.mapa_de)
        with open(spec_mapa, encoding="utf-8") as f:
            txt = f.read()
        try:  # antes de criar a pasta: fatia fora da tabela não deixa dossiê órfão
            txt = marcar_fatia(txt, args.fatia, "Dossiê", f"[{slug}](../{slug}/spec.md)")
            mapa_novo = marcar_fatia(txt, args.fatia, "Estado", "rascunho")
        except ValueError as e:
            sys.exit(f"ERRO: {e}")
        extra = f"\nmapa: {args.mapa_de}\nfatia: {args.fatia}"
    os.makedirs(os.path.join(pasta, "referencias"), exist_ok=True)
    molde = ESQUELETO_MAPA if args.mapa else ESQUELETO
    with open(os.path.join(pasta, "spec.md"), "w", encoding="utf-8") as f:
        f.write(molde.format(titulo=args.titulo, slug=slug, data=data, extra=extra))
    if mapa_novo is not None:
        with open(spec_mapa, "w", encoding="utf-8") as f:
            f.write(mapa_novo)
    # .gitkeep pra pasta vazia sobreviver ao git
    open(os.path.join(pasta, "referencias", ".gitkeep"), "a").close()
    escrever_indice(args.raiz)
    print(pasta)
```

Em `main`, a linha do `novo`:

```python
    p = sub.add_parser("novo", parents=[comum]); p.add_argument("--titulo", required=True)
    p.add_argument("--mapa", action="store_true", help="cria um dossiê-mapa (tarefa fatiada)")
    p.add_argument("--mapa-de", help="slug do mapa a que esta fatia pertence")
    p.add_argument("--fatia", type=int, help="número da fatia na tabela do mapa")
    p.set_defaults(fn=cmd_novo)
```

Na docstring de uso, abaixo da linha do `novo`:

```text
  dossie.py novo   --titulo "Sistema de pedidos" --mapa
  dossie.py novo   --titulo "Pedido simples" --mapa-de <slug-do-mapa> --fatia 1
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-brainstorming && python3 -m unittest tests.test_dossie -v 2>&1 | tail -3`
Esperado: `OK`

---

### Task 3: o estado da fatia atualiza o mapa; `listar` e índice mostram o andamento

**Arquivos:**
- Alterar: `~/.claude/skills/sw-brainstorming/scripts/dossie.py` (`dossies`, `cmd_estado`, `cmd_listar`, `escrever_indice`)
- Teste: `~/.claude/skills/sw-brainstorming/tests/test_dossie.py`

**Depende de:** Task 2

- [x] **Step 1: escrever os testes que falham** (na classe `Cli`)

```python
    def test_estado_da_fatia_atualiza_a_linha_do_mapa(self):
        mapa = self.mapa_com_fatias()
        fatia = Path(self.rodar("novo", "--titulo", "Pedido simples", "--mapa-de", mapa.name,
                                "--fatia", "1").stdout.strip())

        r = self.rodar("estado", fatia.name, "concluido")

        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("| 1 | F1 | entrega 1 | — | concluido |", (mapa / "spec.md").read_text(encoding="utf-8"))

    def test_listar_mostra_o_andamento_do_mapa_e_a_fatia_embaixo(self):
        mapa = self.mapa_com_fatias()
        fatia = Path(self.rodar("novo", "--titulo", "Pedido simples", "--mapa-de", mapa.name,
                                "--fatia", "1").stdout.strip())
        self.rodar("estado", fatia.name, "concluido")

        saida = self.rodar("listar").stdout.splitlines()

        linha_mapa = next(i for i, l in enumerate(saida) if mapa.name in l)
        self.assertIn("mapa 1/3", saida[linha_mapa])
        self.assertIn(fatia.name, saida[linha_mapa + 1])
        self.assertTrue(saida[linha_mapa + 1].startswith("    ↳"))
        self.assertEqual(sum(fatia.name in l for l in saida), 1)
        self.assertIn("mapa 1/3", (self.raiz / "README.md").read_text(encoding="utf-8"))
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-brainstorming && python3 -m unittest tests.test_dossie -v 2>&1 | tail -3`
Esperado: FALHA (`a fazer` em vez de `concluido`; `mapa 1/3` ausente)

- [x] **Step 3: escrever o mínimo que faz passar**

Em `dossies()`, no dicionário, depois de `"criado"`:

```python
            "tipo": fm.get("tipo", ""),
            "mapa": fm.get("mapa", ""),
            "fatia": fm.get("fatia", ""),
            "progresso_mapa": progresso_do_mapa(spec) if fm.get("tipo") == "mapa" else None,
```

Em `cmd_estado`, antes de `escrever_indice(args.raiz)`:

```python
    fm = ler_frontmatter(spec)
    if fm.get("mapa"):  # fatia: a linha dela no mapa acompanha
        try:
            spec_mapa = caminho_do_spec(args.raiz, fm["mapa"])
            with open(spec_mapa, encoding="utf-8") as f:
                txt = marcar_fatia(f.read(), int(fm["fatia"]), "Estado", args.novo_estado)
            with open(spec_mapa, "w", encoding="utf-8") as f:
                f.write(txt)
        except (ValueError, SystemExit) as e:
            print(f"AVISO: o mapa não foi atualizado: {e}", file=sys.stderr)
```

Nova função ao lado de `rotulo_do_plano`, usada por `cmd_listar` e `escrever_indice`:

```python
def extras(d: dict) -> list:
    tem = []
    if d.get("progresso_mapa"):
        tem.append("mapa {}/{}".format(*d["progresso_mapa"]))
    if d["tem_plano"]:
        tem.append(rotulo_do_plano(d))
    if d["tem_briefing"]:
        tem.append("briefing")
    if d["referencias"]:
        tem.append(f"{len(d['referencias'])} ref")
    return tem
```

`cmd_listar`, o laço final:

```python
    fatias = {}
    for d in itens:
        if d["mapa"]:
            fatias.setdefault(d["mapa"], []).append(d)
    soltas = [d for d in itens if not d["mapa"] or d["mapa"] not in {m["slug"] for m in itens}]
    for d in soltas:
        print(f"  {ROTULO.get(d['estado'], d['estado']):16} {d['slug']:44} {' · '.join(extras(d))}".rstrip())
        for f in sorted(fatias.get(d["slug"], []), key=lambda x: int(x["fatia"] or 0)):
            print(f"    ↳ {f['fatia']}. {ROTULO.get(f['estado'], f['estado']):16} {f['slug']} "
                  f"{' · '.join(extras(f))}".rstrip())
```

Em `escrever_indice`, trocar o bloco que monta `tem` por `tem = extras(d)`.

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-brainstorming && python3 -m unittest discover -s tests 2>&1 | tail -3`
Esperado: `OK` (os testes antigos provam que dossiê sem mapa continua igual)

---

### Task 4: o medidor e o mapa na SKILL.md da sw-brainstorming

**Arquivos:**
- Alterar: `~/.claude/skills/sw-brainstorming/SKILL.md:81-91` (checklist) e `:340-343` ("Escopo grande demais")
- Criar: `~/.claude/skills/sw-brainstorming/tests/test_skill_md.py`

**Depende de:** Task 2 (cita os comandos)

- [x] **Step 1: escrever o teste que falha**

```python
"""O que a SKILL.md promete sobre tarefa grande: medir, fatiar e ler o mapa."""
import unittest
from pathlib import Path

SKILL = (Path(__file__).resolve().parent.parent / "SKILL.md").read_text(encoding="utf-8")


class TarefaGrande(unittest.TestCase):
    def test_mede_o_tamanho_e_no_g_propoe_fatias_verticais(self):
        for trecho in ("## Tarefa grande: medir e fatiar", "**Fatiar assim / Ajustar as fatias / Seguir inteiro**",
                       "nunca uma camada", "--mapa-de <slug-do-mapa> --fatia 1"):
            self.assertIn(trecho, SKILL)

    def test_fatia_le_o_mapa_e_trata_impacto_nos_dois_sentidos(self):
        for trecho in ("leia o mapa antes da primeira pergunta", "*para frente*", "*para trás*"):
            self.assertIn(trecho, SKILL)

    def test_checklist_mede_antes_de_perguntar(self):
        self.assertLess(SKILL.index("1b. **Medir o tamanho**"), SKILL.index("2. **Profundidade + perguntas**"))
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-brainstorming && python3 -m unittest tests.test_skill_md -v 2>&1 | tail -3`
Esperado: FALHA (3 failures)

- [x] **Step 3: editar a SKILL.md**

No checklist, depois do item 1 (antes do `2. **Profundidade + perguntas**`):

```markdown
1b. **Medir o tamanho** — P, M ou G (ver "Tarefa grande: medir e fatiar"). No G, as fatias vêm antes
   de qualquer pergunta de detalhe.
```

No item 0, ao fim do parágrafo:

```markdown
   Mapa (`tipo: mapa`) com fatia `a fazer` que case com o pedido: ofereça começar a próxima fatia.
```

Trocar o parágrafo "**Escopo grande demais:** …" (linhas 340-343) por:

```markdown
## Tarefa grande: medir e fatiar

Logo depois de explorar o contexto, meça o pedido: conte as **entregas independentes** (o que dá para
usar sem as outras) e estime as tasks.

| Tamanho | Sinal | O que fazer |
|---|---|---|
| P | 1 entrega, até ~5 tasks | fluxo normal |
| M | 1-2 entregas, 6-12 tasks | fluxo normal |
| G | 3+ entregas, ou mais de ~12 tasks | fatias antes de qualquer pergunta de detalhe |

Diga o tamanho em uma linha ("Tamanho: G, 4 entregas: …"). No **G**, mostre as fatias **verticais**:
cada uma entrega algo que funciona de ponta a ponta, nunca uma camada (tabelas, depois services, depois
telas). Para cada uma: nome, o que entrega, de qual depende, e a ordem. Pergunte via `AskUserQuestion`:
**Fatiar assim / Ajustar as fatias / Seguir inteiro**.

Com "fatiar":
1. `dossie.py novo --titulo "<tema>" --mapa` cria o mapa. Preencha o objetivo geral, uma linha por fatia
   (Estado `a fazer`) e "Fora do mapa"; marque o mapa `aprovado`.
2. Só a fatia 1 entra no ciclo: `dossie.py novo --titulo "<fatia>" --mapa-de <slug-do-mapa> --fatia 1`. O
   script preenche Dossiê e Estado na linha dela, e o `estado` da fatia mantém a linha em dia.
3. O spec da fatia trata só dela. As outras ganham dossiê quando começarem.

**Fatia de um mapa** (`mapa:` no frontmatter do spec): leia o mapa antes da primeira pergunta. As
"Decisões que valem para todas as fatias" estão fechadas: não pergunte de novo nem contradiga.

**Uma fatia afeta outra:**
- *para frente* (muda uma fatia futura): nota na coluna Impacto da linha dela;
- *para trás* (muda o que uma fatia pronta entregou): entra no spec desta fatia, os testes da fatia pronta
  são a prova, e a coluna Impacto dela recebe `alterada pela fatia N: <o quê>`. Grande demais para caber:
  vira linha nova no mapa;
- decisão que as próximas fatias precisam respeitar sobe para "Decisões que valem para todas as fatias";
- juntar, separar, reordenar ou cancelar fatias: via `AskUserQuestion`, com o motivo em
  `dossie.py anotar <slug-do-mapa> --texto "…"`.

Vários subsistemas independentes ("plataforma com chat, storage, billing e analytics") são o G extremo:
cada um vira uma fatia.
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-brainstorming && python3 -m unittest discover -s tests 2>&1 | tail -3`
Esperado: `OK`

---

### Task 5: fim de fatia e pedido novo na SKILL.md da sw-plan

**Arquivos:**
- Alterar: `~/.claude/skills/sw-plan/SKILL.md:489-506` ("Estado do dossiê") e `:547` (regras comuns)
- Criar: `~/.claude/skills/sw-plan/tests/test_skill_md.py`

**Depende de:** Task 3 (cita o comportamento do `estado`)

- [x] **Step 1: escrever o teste que falha**

```python
"""O que a SKILL.md promete sobre fatia de mapa e pedido novo no meio da execução."""
import unittest
from pathlib import Path

SKILL = (Path(__file__).resolve().parent.parent / "SKILL.md").read_text(encoding="utf-8")


class Fatias(unittest.TestCase):
    def test_fim_de_fatia_atualiza_o_mapa_e_oferece_a_proxima(self):
        for trecho in ("**Fatia de um mapa**", "Decisões que valem para todas as fatias",
                       "**Começar a fatia N / Depois**"):
            self.assertIn(trecho, SKILL)

    def test_pedido_novo_nao_vai_para_o_log_de_ajustes(self):
        for trecho in ("**Pedido novo no meio da execução:**",
                       "**Entra nesta fatia**", "**Nova fatia no mapa**", "**Descartar**"):
            self.assertIn(trecho, SKILL)
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-plan && python3 -m unittest tests.test_skill_md -v 2>&1 | tail -3`
Esperado: FALHA (2 failures)

- [x] **Step 3: editar a SKILL.md**

Em "### Estado do dossiê", antes de "**Esses dois estados são responsabilidade desta skill**":

```markdown
**Fatia de um mapa** (o `spec.md` tem `mapa:` no frontmatter): o `estado` da fatia atualiza a linha
dela no mapa sozinho. Ao concluir, leve ao mapa o que as próximas fatias precisam respeitar ("Decisões
que valem para todas as fatias") e os impactos descobertos (coluna Impacto da fatia afetada), e
ofereça via `AskUserQuestion` a próxima fatia `a fazer`: **Começar a fatia N / Depois**. Começar é
abrir a `sw-brainstorming` com ela.
```

Em "### Regras comuns aos dois modos", antes de "- **Plano é a fonte da verdade:**":

```markdown
- **Pedido novo no meio da execução:** o que não está no spec não vai para o log de ajustes (ele é só
  para quando a realidade diverge do plano). Pergunte via `AskUserQuestion`: **Entra nesta fatia**
  (registre com `dossie.py anotar` e ajuste o plano) / **Nova fatia no mapa** (linha nova no mapa; sem
  mapa, um dossiê novo em rascunho) / **Descartar**.
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-plan && python3 -m unittest discover -s tests 2>&1 | tail -3`
Esperado: `OK`

---

### Task 6: rodada real do medidor (valida a suposição 1)

**Arquivos:**
- Alterar: `docs/specs/2026-12-17-sw-brainstorming-fatiar-tarefa-gigante-com-mapa/plan.md` (log)

**Depende de:** Task 4

- [x] **Step 1: rodar o medidor com 3 pedidos, num subagente**

Despachar um `Agent` (`general-purpose`) com: "Leia `~/.claude/skills/sw-brainstorming/SKILL.md`, seção
'Tarefa grande: medir e fatiar'. Para cada pedido abaixo, responda só a linha de tamanho e, no G, a
lista de fatias (nome · entrega · depende de). Não crie arquivos. (1) 'renomeia o botão Salvar para
Gravar na tela de cliente'. (2) 'adiciona filtro por data na lista de pedidos, com testes'. (3) 'quero
um sistema de pedidos com carrinho, pagamento por cartão, nota fiscal e painel de vendas'."

- [x] **Step 2: conferir contra o gabarito**

Esperado: (1) P; (2) P ou M; (3) G com 3 ou mais fatias verticais (nenhuma do tipo "todas as tabelas").
Deu certo: registrar no log. Não deu: ajustar a tabela do medidor na SKILL.md e repetir uma vez.

---

### Task 7: publicar localmente no repo

**Arquivos:**
- Alterar: `CHANGELOG.md` (seção "## [Não publicado]")

**Depende de:** Tasks 1-6

- [x] **Step 1: suíte das duas skills, sync e gate**

```bash
cd ~/.claude/skills/sw-brainstorming && python3 -m unittest discover -s tests 2>&1 | tail -1
cd ~/.claude/skills/sw-plan && python3 -m unittest discover -s tests 2>&1 | tail -1
cd /var/www/ai-marketplace && make sync SKILL=sw-brainstorming BUMP=minor && make sync SKILL=sw-plan BUMP=minor
```

Esperado: `OK` duas vezes; sync sem erro.

- [x] **Step 2: CHANGELOG e gate**

Linhas novas em "### Alterado" de "## [Não publicado]":

```markdown
- sw-brainstorming: mede o pedido (P/M/G) e, no G, propõe fatias verticais antes de qualquer pergunta de detalhe. Com "fatiar", nasce um dossiê-mapa (`dossie.py novo --mapa`) e cada fatia vira um dossiê próprio (`--mapa-de --fatia`); o estado da fatia atualiza o mapa e o `listar` mostra `mapa n/N`.
- sw-plan: ao concluir uma fatia, leva as decisões compartilhadas ao mapa e oferece a próxima; pedido novo no meio da execução vira pergunta (nesta fatia / nova fatia / descartar), não linha do log de ajustes.
```

Rode: `git add -A && make check`
Esperado: `✓ gate de segurança: nada sensível detectado`

## Ajustes durante a execução

- **2026-12-17** — Base da revisão final: c2c80c2152b5c368fdc464e68c1c1bdb3ce8b448 (as skills de trabalho ficam fora do git; o diff final é o do repo depois do sync).
- **2026-12-17** — Task 1: célula vazia sai como `| |`, não `|  |` (o teste pegou o espaço duplo).
- **2026-12-18** — Task 4: a seção "Tarefa grande: medir e fatiar" entrou antes de "## O processo", que continua com o resto do parágrafo antigo. Tasks 4-5: os testes de SKILL.md comparam com os espaços normalizados, porque a quebra de linha do Markdown partia "Decisões que valem…".
- **2026-12-18** — Task 6: medidor bateu o gabarito (1 = P; 2 = P; 3 = G com 4 fatias verticais: carrinho e pedido → pagamento → nota fiscal, painel). O subagente apontou que "entrega independente (usa sem as outras)" brigava com "depende de" e que não ficava claro se o caminho trivial mede: a definição virou "cada parte que, pronta, já dá para usar e mostrar, mesmo dependendo de uma anterior" e o caminho trivial não mede. Sem nova rodada: a classificação já estava certa.
- **2026-12-18** — juiz final: ok, sem bloqueio. Code review final (contexto vazio): 0 críticos, 3 médios e 4 baixos. O dono escolheu corrigir todos, com teste antes: `\|` na célula não desloca colunas; segunda fatia com o mesmo número falha sem criar pasta; `--mapa` com `--mapa-de` é recusado; `estado` de fatia sem número só avisa; `listar` aguenta `fatia:` não numérica; falta da coluna `#` tem erro próprio; linhas em branco no padrão; CHANGELOG com as versões. Dossiê fechado como concluído.
