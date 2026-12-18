# Plano de implementação — sw-auto-test com menos falso positivo

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [x]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** declaração de teste dentro de string/comentário não conta, e pulo condicional não é sinal.

**Arquitetura:** `blocos()` descarta a declaração cujo primeiro caractere cai em string ou comentário na máscara;
`_mascarar` entende aspas triplas; `_PULAR` exige que `skip`/`xfail` não sejam seguidos de letra.

**Stack:** Python 3 stdlib, pytest. Trabalho em `~/.claude/skills/sw-auto-test` (abaixo, `AT`).

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Nenhum teste existente muda de resultado | Task 3, suíte inteira |

Suposição de risco (o primeiro caractere basta): contagem de referência tirada antes, em
`<scratchpad>/contagem-antes.txt`; a Task 3 compara.

---

### Task 1: declaração em string ou comentário não conta

**Arquivos:**
- Alterar: `AT/scripts/lib/sinais.py:52-87` (`_mascarar`) e `AT/scripts/lib/sinais.py:90-114` (`blocos`)
- Teste: `AT/tests/test_sinais.py`

**Depende de:** nada

- [x] **Step 1: escrever os testes que falham**

```python
EXEMPLO_EM_STRING = '''import unittest

PLANO = """
```python
def test_cobra_uma_vez():
    assert cobrar("id") == cobrar("id")
```
"""
UMA_LINHA = "def test_falso(): pass"


# def test_comentado():
#     assert False


def test_de_verdade():
    assert PLANO
'''


def test_declaracao_em_string_ou_comentario_nao_conta():
    # Act
    nomes = [nome for nome, *_ in sinais.blocos(EXEMPLO_EM_STRING)]
    # Assert
    assert nomes == ["test_de_verdade"]


def test_teste_js_com_nome_entre_aspas_continua_contando():
    # Arrange
    texto = "it('soma dois números', () => {\n  expect(1 + 1).toBe(2)\n})\n"
    # Act
    nomes = [nome for nome, *_ in sinais.blocos(texto)]
    # Assert
    assert nomes == ["soma dois números"]


def test_mascara_entende_aspas_triplas_com_aspas_dentro():
    # Arrange
    texto = 'x = """ele disse "oi" e saiu"""\ny = 1\n'
    # Act
    mascarado = sinais._mascarar(texto)
    # Assert
    assert mascarado.splitlines()[0].strip() == "x ="
    assert mascarado.splitlines()[1] == "y = 1"
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_sinais.py -k "string or aspas or js_com"`
Esperado: FALHA em `test_declaracao_em_string_ou_comentario_nao_conta` (nomes inclui `test_cobra_uma_vez`) e na
máscara (aspas internas quebram a máscara); o de JS já passa.

- [x] **Step 3: escrever o mínimo que faz passar**

Em `_mascarar`, antes do `if literais and letra in "'\"`":`:

```python
        if literais and texto.startswith(('"""', "'''"), posicao):
            fecho = texto.find(texto[posicao:posicao + 3], posicao + 3)
            fim = tamanho if fecho == -1 else fecho + 3
            for indice in range(posicao, fim):
                if saida[indice] != "\n":
                    saida[indice] = " "
            posicao = fim
            continue
```

Em `blocos`, troque o laço das declarações:

```python
    mascarado = _mascarar(texto)
    for achado in _DECLARACAO.finditer(texto):
        primeiro = achado.start() + len(achado.group(0)) - len(achado.group(0).lstrip())
        if mascarado[primeiro] == " ":
            continue                      # dentro de string ou comentário: é exemplo, não teste
        nome = next(valor for valor in achado.groupdict().values() if valor)
```

(mantendo o resto do corpo do laço como está).

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_sinais.py tests/test_inventario.py`
Esperado: tudo passa.

### Task 2: pulo condicional não é sinal

**Arquivos:**
- Alterar: `AT/scripts/lib/sinais.py:32-34` (`_PULAR`)
- Teste: `AT/tests/test_sinais.py`

**Depende de:** Task 1

- [x] **Step 1: escrever os testes que falham**

```python
CONDICIONAIS = '''import sys, unittest, pytest


@unittest.skipUnless(sys.platform == "linux", "só linux")
def test_a():
    assert 1


@unittest.skipIf(sys.platform == "win32", "não roda no windows")
def test_b():
    assert 1


@pytest.mark.skipif(sys.version_info < (3, 10), reason="precisa 3.10")
def test_c():
    pass


@unittest.skip("desligado")
def test_d():
    assert 1


@pytest.mark.skip(reason="quebrado")
def test_e():
    assert 1
'''


def test_pulo_condicional_nao_e_sinal_e_o_teste_segue_analisado():
    # Act
    achados = sinais.varrer(Path("tests/test_x.py"), CONDICIONAIS, "unit")
    # Assert
    pulados = sorted(a["teste"] for a in achados if a["regra"] == "marcado_para_pular")
    assert pulados == ["test_d", "test_e"]
    assert [a["teste"] for a in achados if a["regra"] == "sem_assercao_aparente"] == ["test_c"]
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_sinais.py -k condicional`
Esperado: FALHA (`pulados` traz `test_a`, `test_b`, `test_c` também).

- [x] **Step 3: escrever o mínimo que faz passar**

```python
_PULAR = re.compile(r"@pytest\.mark\.(skip|xfail)(?![A-Za-z])|pytest\.skip\(|@unittest\.skip(?![A-Za-z])|"
```

(as duas linhas seguintes do regex ficam como estão).

- [x] **Step 4: rodar e confirmar que passa**

Rode: `cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests/test_sinais.py`
Esperado: tudo passa.

### Task 3: suíte inteira, contagem nas skills e CHANGELOG

**Arquivos:**
- Alterar: `CHANGELOG.md` (repo)
- Teste: `AT/tests/` (suíte inteira)

**Depende de:** Task 2

- [x] **Step 1: suíte e contagem comparada**

```bash
cd ~/.claude/skills/sw-auto-test && python3 -m pytest -q tests | tail -1
cd scripts && for k in ~/.claude/skills/sw-*/; do [ -d $k/tests ] || continue; python3 -c "
import sys; sys.path.insert(0,'.')
from lib import inventario
print('$(basename $k)', inventario.varrer('$k')['testes'])"; done > <scratchpad>/contagem-depois.txt
diff <scratchpad>/contagem-antes.txt <scratchpad>/contagem-depois.txt
```

Esperado: suíte verde. No `diff`, só caem skills cujos testes têm `def test_` dentro de string (a sw-plan vai de 20
para 19, que é o que a execução conta). Para cada skill que mudou, confira com
`python3 -m pytest --collect-only -q <skill>/tests | tail -1` que a contagem nova está mais perto da real. Registre
em "Ajustes durante a execução".

- [x] **Step 2: CHANGELOG**

Primeira linha de "### Alterado" sob "## [Não publicado]":

```markdown
- sw-auto-test 0.2.1: o diagnóstico não conta mais `def test_` escrito dentro de string ou comentário (exemplo em fixture virava teste), entende aspas triplas, e pulo condicional (`skipIf`, `skipUnless`, `pytest.mark.skipif`) deixa de ser "teste desligado".
```

---

## Ajustes durante a execução
- **2026-12-18** — Task 3: suíte 155 verdes. Contagem do inventário antes → depois: sw-plan 20 → 19 (= pytest), sw-auto-test 151 → 155 (+4 testes novos, = pytest); as demais iguais. Suposição validada.
- **2026-12-18** — code review [HIGH]: apóstrofo solto (JSX, regex, heredoc PHP) mascarava até a próxima aspa e escondia os testes seguintes. String de ' e " agora fecha na quebra de linha; teste novo com os 3 casos. Suíte 156 verdes; contagem nas skills igual à anterior.
