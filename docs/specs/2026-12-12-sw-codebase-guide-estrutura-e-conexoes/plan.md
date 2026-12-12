# Plano de implementação — sw-codebase-guide: estrutura e conexões (v0.17.0)

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** o `readme.html` passa a mostrar, só com fatos medidos, a organização das pastas, as
ligações entre elas, os padrões e as classes centrais, num painel clicável com o código de cada
arquivo.

**Arquitetura:**
- `scan.py` passa a ler uma ficha por arquivo (`lib/arquivos.py`).
- `lib/estrutura.py`, uma função pura, calcula aplicações, camadas, ligações, papel, fichas e
  padrões, e grava a chave `estrutura` no inventário.
- `build.py` valida as partes novas do agente e escreve o `.md`.
- `render.py` monta o painel: o HTML estático vem do Python (`page.py`), e a interação vem de
  `assets/painel.js` e `assets/painel.css`, portados do mockup aprovado.

**Stack:** Python 3 (stdlib), pytest no `.venv` da skill, HTML, CSS e JS sem biblioteca.

**Onde roda:**
- Todos os caminhos são relativos à skill local `~/.claude/skills/sw-codebase-guide/`, a fonte da
  verdade. O repositório recebe a skill pelo `make sync`, na Task 12.
- `PY` = `~/.claude/skills/sw-codebase-guide/.venv/bin/python`.
- Os comandos rodam de dentro de `~/.claude/skills/sw-codebase-guide/`.
- Mockup aprovado (variação 1), fora do git: `~/.cache/sw-codebase-guide/mockup-painel/`
  (`conteudo.js`, `conteudo.css` e, nos tokens de tema, `index.html`).

**Restrições verificáveis (do spec):**

| Restrição | Como o plano checa |
|---|---|
| Interpretação vazia: o painel do projeto A tem 4 seções de fatos preenchidas | Task 10, Step 1 (`test_painel_com_interpretacao_vazia_traz_os_fatos`) e Task 12, Step 2 |
| Nenhum segredo literal no HTML; expressão de código intacta | Task 7 (testes do `mascarar_codigo`) e Task 10, Step 1 (`test_codigo_embutido_sem_segredo`) |
| `lib/estrutura.py` não lê arquivo do disco | Task 6, Step 1 (`test_calcular_nao_toca_o_disco`) |
| O HTML não tem caminho absoluto da máquina | Task 10, Step 1 (`test_html_sem_caminho_absoluto`) |
| Setas sem cruzar caixa nem número sobreposto | Task 12, Step 3 (screenshot dos projetos A e B) |

---

## Estrutura de arquivos

| Arquivo | Responsabilidade |
|---|---|
| `scripts/lib/resolution.py` | ganha `taxa(c)`, a fórmula única de resolução (hoje está em 4 cópias) |
| `scripts/lib/imports.py` | balde `mesmo_namespace` e a chamada a `implicitos` do PHP |
| `scripts/lib/languages/php.py` | `implicitos(texto)` |
| `scripts/lib/surface.py` | convenção `agendado` |
| `scripts/lib/arquivos.py` (novo) | ficha por arquivo: tipo, métodos com linha, comentário, `extends`, `implements`, só estáticos |
| `scripts/lib/estrutura.py` (novo) | aplicações, camadas, ligações, papel, ciclos, fichas, padrões, lacunas |
| `scripts/scan.py` | grava `arquivos` e `estrutura`; `VERSAO = 2` |
| `scripts/lib/redact.py` | `mascarar_codigo(texto) -> (texto, n)` |
| `scripts/build.py` | parte `padroes`, `mapa` opcional, `[[arquivo]]`, "Falta escrever", seções novas do `.md` |
| `scripts/lib/review.py` | partes obrigatórias sem `mapa`; achado "arquivos sem explicação" |
| `scripts/check.py` | passa os padrões e as `[[arquivo]]` para as guardas do build |
| `scripts/lib/page.py` | blocos estáticos: organização, conexões (matriz), padrões, fichas, sumário, falta escrever, anexo |
| `scripts/render.py` | `--raiz`, `--estilo claro\|escuro`, ordem nova, JSON de dados e de código, painel |
| `assets/painel.js` (novo) | painel lateral, modal de código, setas SVG, tema, exportar, filtro, editor |
| `assets/painel.css` (novo) | estilos do painel (do mockup) |
| `assets/style.css` | tokens `claro`/`escuro`; sai o bloco `.brutalista` |
| `SKILL.md` + `references/inventario.md` + `references/por-que-assim.md` | SKILL.md enxuto |

---

## Ordem: o risco primeiro

A suposição que derruba o plano é a regra de abertura das camadas: se ela não der camadas
legíveis, a organização, as setas, a matriz e o papel saem errados. Ela vira o spike da Task 1.
A suposição do custo de o agente explicar 300 arquivos é medida na Task 12, porque depende do
pipeline pronto. A máscara de segredo tem testes próprios na Task 7.

---

### Task 1: Spike — a regra de camadas em 3 projetos reais

**Arquivos:**
- Criar: `<scratchpad>/cbg/spike_camadas.py` (descartável, fora do git)

**Depende de:** nada

Deu certo se: em cada aplicação com 30 arquivos de código ou mais dos 3 projetos (A: PHP com
277 arquivos; B: monorepo PHP + Vue; C: outro monorepo PHP + Vue, com admin), o número de
camadas fica entre 5 e 20 e nenhuma camada tem mais de 40% dos arquivos da aplicação.

Se não der: ajuste `ABRE_FRACAO`, `ABRE_MIN` e `ABRE_NIVEIS` (Task 6) até passar, e registre
os valores em "Ajustes durante a execução". Se nenhum ajuste passar nos três, pare e leve ao
usuário: a regra adaptativa precisa ser outra.

- [x] **Step 1: gerar os inventários (fora do git)**

```bash
for p in A B C; do
  python3 scripts/scan.py --projeto /var/www/<projeto-$p> --out <scratchpad>/cbg/spike-$p
done
```

- [x] **Step 2: escrever o spike com a mesma regra da Task 6**

```python
# <scratchpad>/cbg/spike_camadas.py — descartável
import json, sys
from collections import Counter, defaultdict
from pathlib import PurePosixPath
sys.path.insert(0, str(__import__('pathlib').Path.home() / '.claude/skills/sw-codebase-guide/scripts'))
from lib.judge import eh_teste
from lib.tree import eh_codigo

ABRE_FRACAO, ABRE_MIN, ABRE_NIVEIS = 0.30, 12, 3

def camadas(itens, total, nivel=1, prefixo=''):
    saida, grupos = {}, defaultdict(list)
    for partes, c in itens:
        grupos[None if len(partes) == 1 else partes[0]].append((partes[1:], c))
    for pasta, membros in grupos.items():
        if pasta is None:
            for _, c in membros:
                saida[c] = (prefixo + '(soltos)') if prefixo else '(raiz)'
            continue
        nome = prefixo + pasta
        sub = {p[0] for p, _ in membros if len(p) > 1}
        if (nivel < ABRE_NIVEIS and len(membros) > ABRE_MIN
                and len(membros) > ABRE_FRACAO * total and len(sub) > 1):
            saida.update(camadas(membros, total, nivel + 1, nome + '/'))
        else:
            for _, c in membros:
                saida[c] = nome
    return saida

inv = json.load(open(sys.argv[1]))
apps = sorted({s['caminho'] for s in inv['stacks']}, key=lambda r: (r.count('/'), r))
codigo = [a['caminho'] for a in inv['arvore']
          if not a['gerado'] and eh_codigo(a['linguagem']) and not eh_teste(a['caminho'])]
por_app = defaultdict(list)
for c in codigo:
    app = next((a for a in apps if a != '.' and c.startswith(a + '/')),
               '.' if '.' in apps else None)
    if app:
        por_app[app].append(c)
for app, cs in sorted(por_app.items()):
    rel = [(PurePosixPath(c if app == '.' else c[len(app) + 1:]).parts, c) for c in cs]
    cont = Counter(camadas(rel, len(cs)).values())
    maior = max(cont.values()) / len(cs)
    print(f'{app}: {len(cont)} camadas, maior {maior:.0%}', 'OK' if 5 <= len(cont) <= 20 and maior <= .4 else 'FALHA')
    for n, q in cont.most_common():
        print(f'   {q:4} {n}')
```

- [x] **Step 3: rodar nos 3 e registrar**

Rode: `python3 <scratchpad>/cbg/spike_camadas.py <scratchpad>/cbg/spike-A/inventory.json` (e B, C)
Esperado: uma linha `OK` por aplicação. Registre os números em "Ajustes durante a execução", sem
o nome real dos projetos.

---

### Task 2: fórmula única da taxa, com o balde `mesmo_namespace`

**Arquivos:**
- Alterar: `scripts/lib/resolution.py` (nova função no fim)
- Alterar: `scripts/lib/imports.py:37-38` (`VAZIO`)
- Alterar: `scripts/lib/judge.py:135-140` (`_taxa`)
- Alterar: `scripts/build.py:493-503` (`_taxa`)
- Alterar: `scripts/lib/questions.py:185-187`
- Alterar: `scripts/lib/page.py:645-648`
- Teste: `tests/test_resolution.py`

**Depende de:** nada

**Contrato que esta task publica:** `resolution.taxa(c: dict) -> tuple[int, int]` devolve
(resolvidos, denominador). Ela aceita inventário antigo, sem o balde novo.

- [x] **Step 1: escrever o teste que falha**

```python
# fim de tests/test_resolution.py
from lib.resolution import taxa


def test_mesmo_namespace_conta_como_resolvido():
    # Arrange
    c = {'relativos': 1, 'sufixo_unico': 0, 'base_provada': 0, 'config_conferida': 0,
         'mesmo_namespace': 3, 'externos': 9, 'ambiguos': 1, 'pendurados': 0,
         'nao_resolvidos': 0}
    # Act
    resolvidos, denominador = taxa(c)
    # Assert — externos fica fora dos dois lados
    assert (resolvidos, denominador) == (4, 5)


def test_inventario_antigo_sem_o_balde_novo_nao_quebra():
    # Arrange
    c = {'relativos': 1, 'sufixo_unico': 0, 'base_provada': 0, 'config_conferida': 0,
         'externos': 0, 'ambiguos': 0, 'pendurados': 1, 'nao_resolvidos': 0}
    # Act / Assert
    assert taxa(c) == (1, 2)
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `$PY -m pytest tests/test_resolution.py -q -k "balde or mesmo_namespace"`
Esperado: FALHA com `ImportError: cannot import name 'taxa'`

- [x] **Step 3: implementar a fórmula e trocar as 4 cópias**

```python
# fim de scripts/lib/resolution.py
# A fórmula da taxa de resolução, escrita uma vez. Morava em 4 cópias (judge,
# build, questions, page), e um balde novo esquecido numa delas faria dois
# números diferentes para a mesma linguagem no mesmo documento.
RESOLVIDOS = ('relativos', 'sufixo_unico', 'base_provada', 'config_conferida',
              'mesmo_namespace')
NAO_RESOLVIDOS = ('ambiguos', 'pendurados', 'nao_resolvidos')


def taxa(c: dict) -> tuple[int, int]:
    """(resolvidos, denominador). `externos` fica fora dos dois lados."""
    resolvidos = sum(c.get(k, 0) for k in RESOLVIDOS)
    return resolvidos, resolvidos + sum(c.get(k, 0) for k in NAO_RESOLVIDOS)
```

```python
# scripts/lib/imports.py — VAZIO
VAZIO = {'relativos': 0, 'externos': 0, 'sufixo_unico': 0, 'base_provada': 0,
         'config_conferida': 0, 'mesmo_namespace': 0, 'ambiguos': 0, 'pendurados': 0,
         'nao_resolvidos': 0}
```

```python
# scripts/lib/judge.py — _taxa (adicione `from lib.resolution import taxa` nos imports)
def _taxa(c: dict) -> float:
    resolvidos, denominador = taxa(c)
    return resolvidos / denominador if denominador else 0.0
```

```python
# scripts/build.py — corpo de _taxa (mantenha a docstring; `resolution` já é importado
# ou adicione `from lib.resolution import taxa`)
def _taxa(c: dict):
    return taxa(c)
```

```python
# scripts/lib/questions.py:185 e scripts/lib/page.py:645 — troque as 4 linhas da soma por:
        resolvidos, denominador = _resolution.taxa(c)   # em page.py
        resolvidos, denominador = taxa(c)               # em questions.py (importe de lib.resolution)
```

- [x] **Step 4: rodar os testes da área**

Rode: `$PY -m pytest tests/test_resolution.py tests/test_judge.py tests/test_questions.py tests/test_build.py tests/test_render.py -q`
Esperado: PASSA (nenhum número muda, porque o balde novo ainda é zero)

---

### Task 3: PHP — referência do mesmo namespace sem `use`

**Arquivos:**
- Alterar: `scripts/lib/languages/php.py` (nova função depois de `extrair`)
- Alterar: `scripts/lib/imports.py:178-192` (laço por arquivo)
- Teste: `tests/test_languages.py`, `tests/test_imports.py`

**Depende de:** Task 2

**Contrato que esta task publica:** `php.implicitos(texto: str) -> list[str]` devolve os nomes
simples, ordenados. Arestas com `origem == 'mesmo_namespace'`.

- [x] **Step 1: escrever os testes que falham**

```python
# fim de tests/test_languages.py
from lib.languages import php as php_mod


def test_implicitos_ignora_self_static_parent_qualificado_e_o_que_veio_por_use():
    # Arrange
    texto = ('<?php\nnamespace App\\M;\nuse App\\Outro\\Pedido;\nuse App\\X\\Y as Apelido;\n'
             'class A extends Base implements Um, \\Global\\Dois {\n'
             '  function f() { self::x(); static::y(); parent::z(); Pedido::a();\n'
             '    Apelido::b(); \\Fora\\C::d(); Cliente::e(); return new Nota(); }\n}\n')
    # Act
    nomes = php_mod.implicitos(texto)
    # Assert
    assert nomes == ['Base', 'Cliente', 'Nota', 'Um']
```

```python
# fim de tests/test_imports.py
def test_php_mesmo_namespace_sem_use_vira_aresta_so_se_o_arquivo_existe(tmp_path):
    # Arrange
    (tmp_path / 'composer.json').write_text('{"autoload":{"psr-4":{"App\\\\":"app/"}}}')
    m = tmp_path / 'app' / 'Models'
    m.mkdir(parents=True)
    (m / 'Cliente.php').write_text('<?php\nnamespace App\\Models;\nclass Cliente {}\n')
    (m / 'Empresa.php').write_text(
        '<?php\nnamespace App\\Models;\nclass Empresa extends Model {\n'
        '  function c() { return Cliente::find(1); }\n'
        '  function d() { return new Cliente(); }\n}\n')
    stacks = [{'stack': 'php', 'caminho': '.', 'manifesto': 'composer.json'}]
    # Act
    g = grafo(tmp_path, stacks, arvore_de(tmp_path))
    # Assert — Model.php não existe: descartado, fora da taxa; Cliente uma vez só
    assert [(a['de'], a['para'], a['origem']) for a in g['arestas']] == [
        ('app/Models/Empresa.php', 'app/Models/Cliente.php', 'mesmo_namespace')]
    c = g['resolucao']['php']
    assert c['mesmo_namespace'] == 1 and c['nao_resolvidos'] == 0
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `$PY -m pytest tests/test_languages.py tests/test_imports.py -q -k "implicitos or mesmo_namespace"`
Esperado: FALHA com `AttributeError: ... has no attribute 'implicitos'`

- [x] **Step 3: implementar `implicitos`**

```python
# scripts/lib/languages/php.py — depois de `extrair`
# Classe do MESMO namespace não precisa de `use`: `Cliente::find()` dentro de
# `App\Models\Empresa` resolve sozinho. Sem isto, num projeto PHP real o model central
# aparecia sem ligação com os vizinhos de pasta. O `imports.py` só cria a aresta se o
# arquivo `<pasta da origem>/<Nome>.php` existir: nome que não casa é descartado.
IMPLICITO = re.compile(
    r'(?<![\\\w$])(?:new\s+|extends\s+)([A-Z]\w*)\b(?!\s*\\)'
    r'|(?<![\\\w$])([A-Z]\w*)::')
IMPLEMENTS = re.compile(r'\bimplements\s+([\w\s,\\]+?)\s*\{')
APELIDO = re.compile(r'^\s*use\s+[^;]*?\s+as\s+(\w+)\s*;', re.M | re.I)
RESERVADOS = frozenset({'self', 'static', 'parent'})


def implicitos(texto: str) -> list[str]:
    """Nomes simples usados sem `use` (`Nome::`, `new Nome`, `extends`, `implements`)."""
    ja = {alvo.rsplit('/', 1)[-1] for alvo in extrair(texto)}
    ja |= {m.group(1) for m in APELIDO.finditer(texto)}
    nomes = {m.group(1) or m.group(2) for m in IMPLICITO.finditer(texto)}
    for m in IMPLEMENTS.finditer(texto):
        nomes |= {n.strip() for n in m.group(1).split(',')
                  if n.strip() and '\\' not in n}
    return sorted(nomes - ja - RESERVADOS)
```

- [x] **Step 4: ligar em `imports.grafo`**

```python
# scripts/lib/imports.py — antes do `for nome, arquivos in sorted(por_linguagem.items())`
    existentes = set(caminhos)
```

```python
# scripts/lib/imports.py — dentro de `for caminho in arquivos:`, ANTES do `for alvo in ...`
            inicio = len(arestas)
```

```python
# scripts/lib/imports.py — DEPOIS do `for alvo in modulo.extrair(texto):` (mesma indentação dele)
            if hasattr(modulo, 'implicitos'):
                ja = {a['para'] for a in arestas[inicio:]}
                pasta = PurePosixPath(caminho).parent
                for nome_classe in modulo.implicitos(texto):
                    destino = (pasta / f'{nome_classe}.php').as_posix()
                    if destino in existentes and destino != caminho and destino not in ja:
                        cont['mesmo_namespace'] += 1
                        arestas.append({'de': caminho, 'para': destino,
                                        'origem': 'mesmo_namespace'})
                        ja.add(destino)
```

(Adicione `from pathlib import PurePosixPath` aos imports do `imports.py`.)

- [x] **Step 5: rodar os testes da área**

Rode: `$PY -m pytest tests/test_languages.py tests/test_imports.py tests/test_resolution.py -q`
Esperado: PASSA

---

### Task 4: `scheduler/` e `cron/` como porta de entrada

**Arquivos:**
- Alterar: `scripts/lib/surface.py:14-29` (`CONVENCOES`)
- Teste: `tests/test_surface.py`

**Depende de:** nada

- [x] **Step 1: escrever o teste que falha**

```python
# fim de tests/test_surface.py
from lib.surface import detectar


def test_scheduler_e_cron_viram_agendado(tmp_path):
    # Arrange
    for p in ('scheduler/Lembrete.php', 'app/cron/limpa.py', 'schedule/diario.js'):
        f = tmp_path / p
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text('x')
    # Act
    achados = {a['caminho']: a['tipo'] for a in detectar(tmp_path)}
    # Assert
    assert achados == {'scheduler/Lembrete.php': 'agendado',
                       'app/cron/limpa.py': 'agendado',
                       'schedule/diario.js': 'agendado'}
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `$PY -m pytest tests/test_surface.py -q -k agendado`
Esperado: FALHA (dicionário vazio)

- [x] **Step 3: acrescentar as convenções**

```python
# scripts/lib/surface.py — CONVENCOES, logo depois de ('workers', 'job'),
    ('scheduler', 'agendado'),
    ('schedule', 'agendado'),
    ('cron', 'agendado'),
    ('crons', 'agendado'),
```

- [x] **Step 4: rodar os testes da área**

Rode: `$PY -m pytest tests/test_surface.py tests/test_trail.py -q`
Esperado: PASSA

---

### Task 5: ficha por arquivo (`lib/arquivos.py`)

**Arquivos:**
- Criar: `scripts/lib/arquivos.py`
- Teste: `tests/test_arquivos.py`

**Depende de:** nada

**Contrato que esta task publica:** `arquivos.ler(projeto: Path, arvore: list) -> dict` devolve
`{caminho: {'tipo': str, 'metodos': [[nome, linha]], 'doc': str, 'extends': str,
'implements': [str], 'so_estaticos': bool}}`, só com arquivos de código fora de teste e de gerado.
`arquivos.tipo_de(caminho) -> str`.

- [x] **Step 1: escrever os testes que falham**

```python
# tests/test_arquivos.py
from lib.arquivos import ler, ler_um, tipo_de
from lib.tree import varrer


def test_php_le_heranca_comentario_e_metodos_publicos_com_linha():
    # Arrange
    texto = ('<?php\nnamespace App\\Models;\n\n/**\n * Empresa cliente do escritório.\n'
             ' * @package App\n */\nclass Empresa extends Model implements \\X\\Auditavel\n{\n'
             '    public function __construct() {}\n    public function cliente() {}\n'
             '    private function interno() {}\n    public static function buscar() {}\n}\n')
    # Act
    f = ler_um(texto, 'php')
    # Assert
    assert f['extends'] == 'Model' and f['implements'] == ['Auditavel']
    assert f['doc'] == 'Empresa cliente do escritório.'
    assert f['metodos'] == [['cliente', 11], ['buscar', 13]]
    assert f['so_estaticos'] is False


def test_classe_so_com_metodos_estaticos():
    # Arrange
    texto = '<?php\nclass Helper {\n public static function a() {}\n public static function b() {}\n}\n'
    # Act / Assert
    assert ler_um(texto, 'php')['so_estaticos'] is True


def test_tipo_pelo_sufixo_e_depois_pela_pasta():
    # Act / Assert
    assert tipo_de('app/Admin/Controllers/CompaniesController.php') == 'controller'
    assert tipo_de('middleware/Validator/X/EditMiddleware.php') == 'validador'
    assert tipo_de('app/Core/Models/Empresa.php') == 'model'
    assert tipo_de('src/util/formata.py') == 'arquivo'


def test_ler_pula_teste_e_gerado(tmp_path):
    # Arrange
    (tmp_path / 'app').mkdir()
    (tmp_path / 'app' / 'pedido.py').write_text('class Pedido:\n    """Um pedido."""\n    def total(self): pass\n')
    (tmp_path / 'tests').mkdir()
    (tmp_path / 'tests' / 'test_pedido.py').write_text('def test_x(): pass\n')
    (tmp_path / 'app' / 'bundle.min.js').write_text('x')
    # Act
    fichas = ler(tmp_path, varrer(tmp_path))
    # Assert
    assert list(fichas) == ['app/pedido.py']
    assert fichas['app/pedido.py']['doc'] == 'Um pedido.'
    assert fichas['app/pedido.py']['metodos'] == [['total', 3]]
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `$PY -m pytest tests/test_arquivos.py -q`
Esperado: FALHA com `ModuleNotFoundError: No module named 'lib.arquivos'`

- [x] **Step 3: implementar**

```python
# scripts/lib/arquivos.py
"""O que dá para ler de cada arquivo de código sem parser: tipo, métodos, comentário.

Regex de propósito (o spec pede: sem parser). Erra para menos: o método que a regex
não vê some da lista, e nunca aparece método inventado. É esta ficha que o agente lê
para escrever o que cada arquivo faz, e que o painel mostra ao clicar no arquivo.
"""
import re
from pathlib import Path

from lib.judge import eh_teste
from lib.tree import eh_codigo

SUFIXOS = (('Controller', 'controller'), ('Middleware', 'validador'),
           ('Scheduler', 'agendado'), ('Service', 'service'),
           ('Repository', 'repositorio'), ('Helper', 'helper'), ('Enum', 'enum'),
           ('Rule', 'regra'), ('Job', 'job'), ('Command', 'comando'))
PASTAS = (('controllers', 'controller'), ('middleware', 'validador'),
          ('scheduler', 'agendado'), ('services', 'service'),
          ('repository', 'repositorio'), ('repositories', 'repositorio'),
          ('helpers', 'helper'), ('enums', 'enum'), ('rules', 'regra'),
          ('models', 'model'), ('interface', 'interface'), ('interfaces', 'interface'),
          ('traits', 'trait'), ('jobs', 'job'), ('routes', 'rotas'),
          ('components', 'componente'), ('views', 'tela'), ('pages', 'tela'),
          ('stores', 'estado'), ('config', 'config'))
LIDAS = frozenset({'php', 'python', 'javascript', 'typescript', 'vue'})
TETO_DOC = 300

CLASSE_PHP = re.compile(
    r'^\s*(?:(?:abstract|final|readonly)\s+)*(?:class|interface|trait|enum)\s+\w+'
    r'(?:\s+extends\s+([\w\\]+))?(?:\s+implements\s+([\w\\,\s]+?))?\s*(?:\{|$)', re.M)
METODO_PHP = re.compile(
    r'^\s*(?:(?:abstract|final)\s+)*public\s+(static\s+)?function\s+(\w+)', re.M)
DOC_PHP = re.compile(
    r'/\*\*(.*?)\*/\s*(?:(?:abstract|final|readonly)\s+)*(?:class|interface|trait|enum)\s',
    re.S)
CLASSE_PY = re.compile(r'^class\s+\w+(?:\(([^)]*)\))?\s*:', re.M)
DOC_PY = re.compile(r'^class\s+\w+[^\n]*:\s*\n\s+(?:"""|\'\'\')(.*?)(?:"""|\'\'\')',
                    re.M | re.S)
METODO_PY = re.compile(r'^(?: {4})?def\s+([a-zA-Z]\w*)', re.M)
CLASSE_JS = re.compile(r'^\s*(?:export\s+(?:default\s+)?)?class\s+\w+(?:\s+extends\s+([\w.]+))?',
                       re.M)
METODO_JS = re.compile(
    r'^\s*(?:export\s+)?(?:async\s+)?function\s+(\w+)'
    r'|^\s*(?:export\s+)?const\s+(\w+)\s*=\s*(?:async\s*)?\(', re.M)


def _linha(texto: str, pos: int) -> int:
    return texto.count('\n', 0, pos) + 1


def _doc_limpo(bruto: str) -> str:
    linhas = [re.sub(r'^\s*\*\s?', '', l).strip() for l in bruto.splitlines()]
    return ' '.join(l for l in linhas if l and not l.startswith('@'))[:TETO_DOC]


def tipo_de(caminho: str) -> str:
    p = Path(caminho)
    for sufixo, tipo in SUFIXOS:
        if p.stem.endswith(sufixo) and p.stem != sufixo:
            return tipo
    for parte in reversed([x.lower() for x in p.parts[:-1]]):
        for pasta, tipo in PASTAS:
            if parte == pasta:
                return tipo
    return 'arquivo'


def ler_um(texto: str, linguagem: str) -> dict:
    f = {'metodos': [], 'doc': '', 'extends': '', 'implements': [], 'so_estaticos': False}
    if linguagem == 'php':
        if m := CLASSE_PHP.search(texto):
            f['extends'] = (m.group(1) or '').rsplit('\\', 1)[-1]
            f['implements'] = [x.strip().rsplit('\\', 1)[-1]
                               for x in (m.group(2) or '').split(',') if x.strip()]
        if d := DOC_PHP.search(texto):
            f['doc'] = _doc_limpo(d.group(1))
        achados = [(mm.group(2), _linha(texto, mm.start(2)), bool(mm.group(1)))
                   for mm in METODO_PHP.finditer(texto)]
        f['metodos'] = [[n, l] for n, l, _ in achados if n != '__construct']
        f['so_estaticos'] = bool(achados) and all(s for _, _, s in achados)
    elif linguagem == 'python':
        if (m := CLASSE_PY.search(texto)) and m.group(1):
            f['extends'] = m.group(1).split(',')[0].strip().rsplit('.', 1)[-1]
        if d := DOC_PY.search(texto):
            f['doc'] = ' '.join(d.group(1).split())[:TETO_DOC]
        f['metodos'] = [[mm.group(1), _linha(texto, mm.start(1))]
                        for mm in METODO_PY.finditer(texto)]
    else:
        if m := CLASSE_JS.search(texto):
            f['extends'] = (m.group(1) or '').rsplit('.', 1)[-1]
        f['metodos'] = [[mm.group(1) or mm.group(2), _linha(texto, mm.start())]
                        for mm in METODO_JS.finditer(texto)]
    return f


def ler(projeto, arvore: list) -> dict:
    fichas = {}
    for item in arvore:
        c = item['caminho']
        if item.get('gerado') or not eh_codigo(item['linguagem']) or eh_teste(c):
            continue
        ficha = {'tipo': tipo_de(c), 'metodos': [], 'doc': '', 'extends': '',
                 'implements': [], 'so_estaticos': False}
        if item['linguagem'] in LIDAS and not item.get('acima_do_teto'):
            try:
                texto = (Path(projeto) / c).read_text('utf-8', 'replace')
            except OSError:
                texto = ''
            ficha.update(ler_um(texto, item['linguagem']))
        fichas[c] = ficha
    return dict(sorted(fichas.items()))
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `$PY -m pytest tests/test_arquivos.py -q`
Esperado: PASSA

---

### Task 6: `lib/estrutura.py` e a ligação no `scan.py`

**Arquivos:**
- Criar: `scripts/lib/estrutura.py`
- Alterar: `scripts/scan.py:23` (`VERSAO = 2`) e `scripts/scan.py:133-140` (depois do `julgamento`)
- Teste: `tests/test_estrutura.py`

**Depende de:** Tasks 1, 2, 4 e 5

**Contrato que esta task publica:** `estrutura.calcular(inv: dict) -> dict` devolve:

```
{'aplicacoes': [{'raiz': str, 'camadas': [{'nome', 'arquivos', 'papel', 'usada_por',
                 'usa': [[camada, n]], 'quem': [[camada, n]], 'portas': {tipo: n}}],
                 'ligacoes': [[a, b, n]], 'ciclos': [[a, b]]}],
 'camada_de': {caminho: camada}, 'fora_de_aplicacao': [caminho],
 'lacunas': [{'linguagem', 'motivo'}],
 'fichas': [{'caminho', 'camada', 'usada_por', 'por_camada': [[camada, n]], 'usa': [caminho]}],
 'padroes': [{'id', 'n', 'evidencia', 'exemplos': [caminho, caminho]}]}
```

O papel é um de `entrada`, `coracao`, `meio` ou `fora`.

**Interpretação registrada:** quando há `stacks` na raiz (`.`) e em subpastas, a raiz não engole
as subpastas: cada manifesto que não está dentro de outra aplicação (fora a raiz) é uma
aplicação. A raiz fica com o que sobra. Sem isso, monorepo com `package.json` de workspaces na
raiz perderia a divisão por aplicação.

- [x] **Step 1: escrever os testes que falham**

```python
# tests/test_estrutura.py
import builtins
from pathlib import Path

import pytest

from lib.estrutura import calcular


def inv_de(caminhos, arestas, stacks=None, superficie=(), resolucao=None, perigo=(),
           arquivos=None, linguagem='php'):
    return {
        'arvore': [{'caminho': c, 'linguagem': linguagem, 'gerado': False} for c in caminhos],
        'stacks': stacks or [{'caminho': '.', 'stack': 'php', 'manifesto': 'composer.json'}],
        'imports': {'arestas': [{'de': a, 'para': b, 'origem': 'sufixo_unico'} for a, b in arestas],
                    'resolucao': resolucao or {'php': {'sufixo_unico': len(arestas)}}},
        'superficie': [{'caminho': c, 'tipo': t, 'por': ''} for c, t in superficie],
        'julgamento': {'perigo': [{'caminho': c, 'dependentes': 0, 'mudancas': 0} for c in perigo]},
        'arquivos': arquivos or {},
    }


ADMIN = [f'app/Admin/A{i}.php' for i in range(3)]
MODELS = [f'app/Core/Models/M{i}.php' for i in range(8)]
HELPERS = [f'app/Core/Helpers/H{i}.php' for i in range(8)]
TODOS = ADMIN + MODELS + HELPERS + ['cfg/c.php']
LIGA = ([(ADMIN[0], MODELS[0])] + [(a, HELPERS[0]) for a in ADMIN]
        + [(m, HELPERS[0]) for m in MODELS])


def camadas(est):
    return {c['nome']: c for app in est['aplicacoes'] for c in app['camadas']}


def test_abre_pasta_grande_com_subpastas_ate_o_nivel_certo():
    # Act
    est = calcular(inv_de(TODOS, LIGA))
    # Assert
    assert set(camadas(est)) == {'app/Admin', 'app/Core/Models', 'app/Core/Helpers', 'cfg'}


def test_papel_entrada_coracao_meio_e_fora():
    # Act
    c = camadas(calcular(inv_de(TODOS, LIGA)))
    # Assert — 11 arquivos importam algo; Helpers recebe de 11, Models de 1 (9%)
    assert c['app/Admin']['papel'] == 'entrada'
    assert c['app/Core/Helpers']['papel'] == 'coracao'
    assert c['app/Core/Models']['papel'] == 'meio'
    assert c['cfg']['papel'] == 'fora'
    assert c['app/Core/Helpers']['usada_por'] == 11


def test_o_que_a_superficie_reconhece_e_sempre_entrada():
    # Act
    c = camadas(calcular(inv_de(TODOS, LIGA, superficie=[(MODELS[3], 'rota')])))
    # Assert
    assert c['app/Core/Models']['papel'] == 'entrada'
    assert c['app/Core/Models']['portas'] == {'rota': 1}


def test_papel_e_decidido_por_aplicacao_no_monorepo():
    # Arrange — no frontend, só 1 arquivo importa algo: com papel GLOBAL a `api`
    # receberia de 1 em 8 importadores (12%) e seria meio; por aplicação, é coração
    back = [f'backend/app/{p}/{p}{i}.php' for p in ('Http', 'Domain') for i in range(7)]
    front = [f'frontend/src/{p}/{p}{i}.js' for p in ('views', 'api') for i in range(7)]
    arestas = ([(f'backend/app/Http/Http{i}.php', 'backend/app/Domain/Domain0.php') for i in range(7)]
               + [('frontend/src/views/views0.js', 'frontend/src/api/api0.js')])
    stacks = [{'caminho': 'backend', 'stack': 'php', 'manifesto': 'composer.json'},
              {'caminho': 'frontend', 'stack': 'node', 'manifesto': 'package.json'}]
    # Act
    est = calcular(inv_de(back + front, arestas, stacks=stacks))
    # Assert
    assert [a['raiz'] for a in est['aplicacoes']] == ['backend', 'frontend']
    c = camadas(est)
    assert c['backend/app/Domain']['papel'] == 'coracao'
    assert c['frontend/src/api']['papel'] == 'coracao'
    assert c['frontend/src/views']['papel'] == 'entrada'


def test_ligacao_conta_o_par_de_arquivos_uma_vez_so_e_acha_ciclo():
    # Arrange — a mesma aresta duas vezes (origens diferentes) e A↔B
    inv = inv_de(['a/x.php', 'b/y.php'], [('a/x.php', 'b/y.php'), ('b/y.php', 'a/x.php')])
    inv['imports']['arestas'].append({'de': 'a/x.php', 'para': 'b/y.php', 'origem': 'mesmo_namespace'})
    # Act
    app = calcular(inv)['aplicacoes'][0]
    # Assert
    assert sorted(app['ligacoes']) == [['a', 'b', 1], ['b', 'a', 1]]
    assert app['ciclos'] == [['a', 'b']]


def test_linguagem_abaixo_de_70_por_cento_vira_lacuna():
    # Arrange
    inv = inv_de(TODOS, LIGA, resolucao={'php': {'sufixo_unico': 1, 'nao_resolvidos': 9}})
    # Act
    est = calcular(inv)
    # Assert
    assert [l['linguagem'] for l in est['lacunas']] == ['php']
    assert est['fichas'] == [] and all(a['ligacoes'] == [] for a in est['aplicacoes'])


def test_fichas_trazem_as_mais_importadas_e_as_do_perigo():
    # Act
    est = calcular(inv_de(TODOS, LIGA, perigo=['cfg/c.php']))
    # Assert
    primeira = est['fichas'][0]
    assert primeira['caminho'] == HELPERS[0] and primeira['usada_por'] == 11
    assert primeira['por_camada'] == [['app/Core/Models', 8], ['app/Admin', 3]]
    assert 'cfg/c.php' in [f['caminho'] for f in est['fichas']]


def test_padrao_por_heranca_so_a_partir_de_cinco():
    # Arrange
    arquivos = {f'c/C{i}.php': {'tipo': 'controller', 'extends': 'Controller', 'so_estaticos': False}
                for i in range(5)}
    arquivos.update({f'm/M{i}.php': {'tipo': 'model', 'extends': 'Model', 'so_estaticos': False}
                     for i in range(4)})
    # Act
    padroes = {p['id']: p for p in calcular(inv_de(list(arquivos), [], arquivos=arquivos))['padroes']}
    # Assert
    assert padroes['heranca:Controller']['n'] == 5
    assert padroes['heranca:Controller']['exemplos'] == ['c/C0.php', 'c/C1.php']
    assert 'heranca:Model' not in padroes
    assert 'tipo:controller' in padroes


def test_calcular_nao_toca_o_disco(monkeypatch):
    # Arrange
    def proibido(*a, **k):
        raise AssertionError('estrutura.calcular leu o disco')
    monkeypatch.setattr(builtins, 'open', proibido)
    monkeypatch.setattr(Path, 'read_text', proibido)
    # Act / Assert — não levanta
    calcular(inv_de(TODOS, LIGA))
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `$PY -m pytest tests/test_estrutura.py -q`
Esperado: FALHA com `ModuleNotFoundError: No module named 'lib.estrutura'`

- [x] **Step 3: implementar `estrutura.py`**

```python
# scripts/lib/estrutura.py
"""A estrutura do projeto: aplicações, camadas, ligações, papel, fichas e padrões.

Função pura do inventário. Nada de disco: é o que deixa o número ser conferido sem
rodar o emissor, como o resto do `julgamento`. Os limiares estão aqui, com nome, e
foram conferidos em 3 projetos reais (spike da v0.17.0).
"""
from collections import Counter, defaultdict
from pathlib import PurePosixPath

from lib.judge import eh_teste
from lib.resolution import taxa
from lib.tree import eh_codigo

ABRE_FRACAO = 0.30     # pasta com mais disto da aplicação...
ABRE_MIN = 12          # ...e mais arquivos que isto...
ABRE_NIVEIS = 3        # ...é aberta nas subpastas, até este nível
MIN_CAMADA = 3         # subpasta aberta menor que isto junta em `(outros)`
CORACAO = 0.15         # recebe de 15% dos arquivos que importam algo: coração
PISO = 0.70            # abaixo disto a linguagem não tem ligação afirmada
TETO_FICHAS = 10
MIN_PADRAO = 5
MIN_PREFIXO = 2
TIPOS_DE_ENTRADA = frozenset({'rota', 'job', 'comando', 'agendado'})
DO_GRAFO = {'php': 'php', 'python': 'python', 'javascript': 'js',
            'typescript': 'js', 'vue': 'js'}


def _aplicacoes(inv: dict) -> list:
    raizes = sorted({s['caminho'] for s in inv.get('stacks') or []},
                    key=lambda r: (r.count('/'), r))
    apps = []
    for r in raizes:
        if r != '.' and any(a != '.' and r.startswith(a + '/') for a in apps):
            continue        # manifesto aninhado fica na aplicação de cima
        apps.append(r)
    return apps or ['.']


def _app_de(caminho: str, apps: list):
    for a in apps:
        if a != '.' and caminho.startswith(a + '/'):
            return a
    return '.' if '.' in apps else None


def _camadas(itens: list, total: int, nivel: int = 1, prefixo: str = '') -> dict:
    saida, grupos = {}, defaultdict(list)
    for partes, c in itens:
        grupos[None if len(partes) == 1 else partes[0]].append((partes[1:], c))
    for pasta, membros in grupos.items():
        if pasta is None:
            for _, c in membros:
                saida[c] = (prefixo + '(soltos)') if prefixo else '(raiz)'
            continue
        nome = prefixo + pasta
        # Corrente de pasta única (`app/Site/...`): desce sem gastar nível. Sem isto,
        # um `app/` com uma subpasta só nunca abria (medido no spike: 51% numa camada).
        while (all(len(p) > 1 for p, _ in membros)
               and len({p[0] for p, _ in membros}) == 1):
            nome += '/' + membros[0][0][0]
            membros = [(p[1:], c) for p, c in membros]
        sub = {p[0] for p, _ in membros if len(p) > 1}
        if (nivel < ABRE_NIVEIS and len(membros) > ABRE_MIN
                and len(membros) > ABRE_FRACAO * total and len(sub) > 1):
            filhos = _camadas(membros, total, nivel + 1, nome + '/')
            # Subpasta com menos de MIN_CAMADA arquivos vira `<pasta>/(outros)`: sem
            # isto, um frontend com 15 pastinhas de componente dava 24 a 28 camadas.
            tamanho = Counter(filhos.values())
            for c, k in filhos.items():
                saida[c] = (nome + '/(outros)') if tamanho[k] < MIN_CAMADA else k
        else:
            for _, c in membros:
                saida[c] = nome
    return saida


def _lacunas(inv: dict) -> tuple:
    lacunas, fracas = [], set()
    for ling, c in sorted(((inv.get('imports') or {}).get('resolucao') or {}).items()):
        resolvidos, denominador = taxa(c)
        if denominador and resolvidos / denominador < PISO:
            fracas.add(ling)
            lacunas.append({'linguagem': ling, 'motivo': (
                f'{round(100 * resolvidos / denominador)}% dos imports resolvidos, abaixo '
                f'de {round(100 * PISO)}%: ligações e fichas desta linguagem não são afirmadas')})
    return lacunas, fracas


def _padroes(arquivos: dict) -> list:
    saida = []

    def junta(pid, cs, evidencia, minimo=MIN_PADRAO):
        if len(cs) >= minimo:
            saida.append({'id': pid, 'n': len(cs), 'evidencia': evidencia,
                          'exemplos': sorted(cs)[:2]})

    por_base, por_tipo = defaultdict(list), defaultdict(list)
    for c, f in arquivos.items():
        if f.get('extends'):
            por_base[f['extends']].append(c)
        if f.get('tipo', 'arquivo') != 'arquivo':
            por_tipo[f['tipo']].append(c)
    for base, cs in sorted(por_base.items()):
        junta(f'heranca:{base}', cs, f'{len(cs)} classes herdam de {base}')
    for tipo, cs in sorted(por_tipo.items()):
        junta(f'tipo:{tipo}', cs, f'{len(cs)} arquivos do tipo {tipo}')
    junta('estatico', [c for c, f in arquivos.items() if f.get('so_estaticos')],
          f'{sum(1 for f in arquivos.values() if f.get("so_estaticos"))} classes só com '
          f'métodos estáticos')
    for letra, tipo in (('I', 'interface'), ('T', 'trait')):
        cs = [c for c, f in arquivos.items() if f.get('tipo') == tipo
              and PurePosixPath(c).stem[:1] == letra and PurePosixPath(c).stem[1:2].isupper()]
        junta(f'prefixo:{letra}', cs, f'{len(cs)} {tipo}s com o prefixo {letra}', MIN_PREFIXO)
    return sorted(saida, key=lambda p: (-p['n'], p['id']))


def calcular(inv: dict) -> dict:
    ling = {a['caminho']: DO_GRAFO.get(a['linguagem']) for a in inv.get('arvore', [])}
    codigo = sorted(a['caminho'] for a in inv.get('arvore', [])
                    if not a.get('gerado') and eh_codigo(a['linguagem'])
                    and not eh_teste(a['caminho']))
    apps = _aplicacoes(inv)
    por_app, fora_de_app = defaultdict(list), []
    for c in codigo:
        a = _app_de(c, apps)
        (por_app[a] if a else fora_de_app).append(c)
    camada = {}
    for a, cs in por_app.items():
        rel = [(PurePosixPath(c if a == '.' else c[len(a) + 1:]).parts, c) for c in cs]
        for c, nome in _camadas(rel, len(cs)).items():
            camada[c] = nome if a == '.' else f'{a}/{nome}'

    lacunas, fracas = _lacunas(inv)
    arestas = sorted({(x['de'], x['para'])
                      for x in (inv.get('imports') or {}).get('arestas', [])
                      if x['de'] in camada and x['para'] in camada and x['de'] != x['para']
                      and ling.get(x['de']) not in fracas})
    portas = defaultdict(Counter)
    for s in inv.get('superficie') or []:
        if s['tipo'] in TIPOS_DE_ENTRADA and s['caminho'] in camada:
            portas[camada[s['caminho']]][s['tipo']] += 1

    aplicacoes = []
    for a in sorted(por_app):
        membros = set(por_app[a])
        doapp = [(d, p) for d, p in arestas if d in membros and p in membros]
        importadores = {d for d, _ in doapp}
        pares, origens = Counter(), defaultdict(set)
        for d, p in doapp:
            if camada[d] != camada[p]:
                pares[(camada[d], camada[p])] += 1
                origens[camada[p]].add(d)
        nomes = sorted({camada[c] for c in membros})
        contagem = Counter(camada[c] for c in membros)
        usa = {x for x, _ in pares}
        lista = []
        for n in nomes:
            if portas[n]:
                papel = 'entrada'
            elif n not in usa and n not in origens:
                papel = 'fora'
            elif n not in origens:
                papel = 'entrada'
            elif importadores and len(origens[n]) >= CORACAO * len(importadores):
                papel = 'coracao'
            else:
                papel = 'meio'
            lista.append({
                'nome': n, 'arquivos': contagem[n], 'papel': papel,
                'usada_por': len(origens[n]),
                'usa': sorted(([b, q] for (x, b), q in pares.items() if x == n),
                              key=lambda i: (-i[1], i[0])),
                'quem': sorted(([x, q] for (x, b), q in pares.items() if b == n),
                               key=lambda i: (-i[1], i[0])),
                'portas': dict(sorted(portas[n].items())),
            })
        aplicacoes.append({
            'raiz': a, 'camadas': lista,
            'ligacoes': sorted(([x, b, q] for (x, b), q in pares.items()),
                               key=lambda i: (-i[2], i[0], i[1])),
            'ciclos': sorted([x, b] for (x, b) in pares if x < b and (b, x) in pares),
        })

    dependentes = defaultdict(set)
    for d, p in arestas:
        dependentes[p].add(d)
    top = sorted(dependentes, key=lambda c: (-len(dependentes[c]), c))[:TETO_FICHAS]
    perigo = [p['caminho'] for p in (inv.get('julgamento') or {}).get('perigo', [])
              if p['caminho'] in camada and ling.get(p['caminho']) not in fracas]
    fichas = [{
        'caminho': c, 'camada': camada[c], 'usada_por': len(dependentes[c]),
        'por_camada': [[k, q] for k, q in sorted(
            Counter(camada[o] for o in dependentes[c]).items(), key=lambda i: (-i[1], i[0]))],
        'usa': sorted(p for d, p in arestas if d == c),
    } for c in dict.fromkeys(top + perigo)]

    return {'aplicacoes': aplicacoes, 'camada_de': dict(sorted(camada.items())),
            'fora_de_aplicacao': fora_de_app, 'lacunas': lacunas, 'fichas': fichas,
            'padroes': _padroes(inv.get('arquivos') or {})}
```

- [x] **Step 4: ligar no `scan.py`**

```python
# scripts/scan.py — imports
from lib import arquivos as mod_arquivos
from lib import estrutura as mod_estrutura
```

```python
# scripts/scan.py:23
VERSAO = 2
```

```python
# scripts/scan.py — logo depois do bloco `inventario['julgamento'] = {...}`
    # `arquivos` lê o fonte (o scan já abre cada arquivo); `estrutura` é função pura
    # do que já está no inventário, e vem depois do perigo porque as fichas o usam
    inventario['arquivos'] = mod_arquivos.ler(projeto, arquivos)
    inventario['estrutura'] = mod_estrutura.calcular(inventario)
```

- [x] **Step 5: rodar os testes da área**

Rode: `$PY -m pytest tests/test_estrutura.py tests/test_scan.py tests/test_changes.py tests/test_build.py -q`
Esperado: PASSA. Se `test_changes` ou `test_build` comparar `gerado_em_versao`, a mudança de 1
para 2 é esperada: ajuste só o número no teste. **Vermelho esperado até a Task 12:** os testes de
`tests/test_skill_md.py` que conferem a lista de chaves do inventário (as chaves novas `arquivos`
e `estrutura` ainda não estão documentadas). Não mexa neles agora: a Task 12, Step 1 resolve.

---

### Task 7: máscara de segredo para código exibido

**Arquivos:**
- Alterar: `scripts/lib/redact.py` (nova função no fim)
- Teste: `tests/test_redact.py`

**Depende de:** nada

**Contrato que esta task publica:** `redact.mascarar_codigo(texto: str) -> tuple[str, int]`.

- [x] **Step 1: escrever os testes que falham**

```python
# fim de tests/test_redact.py
from lib.redact import mascarar_codigo


def test_literal_ligado_a_nome_de_segredo_e_mascarado():
    # Arrange
    texto = "private static $START_TOKEN = 'abc123def';\n$cfg = ['api_key' => \"zzz999\"];\n"
    # Act
    saida, n = mascarar_codigo(texto)
    # Assert
    assert 'abc123def' not in saida and 'zzz999' not in saida
    assert "$START_TOKEN = '••••••';" in saida and n == 2


def test_expressao_fica_intacta():
    # Arrange
    texto = "$password = $this->request->post('password');\nif ($token === null) {}\n"
    # Act
    saida, n = mascarar_codigo(texto)
    # Assert
    assert saida == texto and n == 0


def test_valor_com_forma_de_chave_e_mascarado_mesmo_com_nome_inocente():
    # Arrange
    texto = "$x = 'ghp_" + "a" * 36 + "';\n"
    # Act
    saida, n = mascarar_codigo(texto)
    # Assert
    assert 'ghp_' not in saida and n == 1
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `$PY -m pytest tests/test_redact.py -q -k "literal or expressao or forma_de_chave"`
Esperado: FALHA com `ImportError: cannot import name 'mascarar_codigo'`

- [x] **Step 3: implementar**

```python
# fim de scripts/lib/redact.py
# Código exibido no painel. `redigir` é para texto: aplicado a código, ele troca a
# expressão inteira depois do `=` e quebra a linha (`$password = ***>request->...`).
# Aqui só o VALOR LITERAL entre aspas some, e só quando o nome ao lado é de segredo
# ou o valor tem forma de chave. Falso positivo conhecido e aceito: regra de
# validação (`'password' => 'required|min:8'`) também é mascarada.
LITERAL_SECRETO = re.compile(
    r'''(?P<k>[\w$'"\]\[.-]*?(?:pass(?:word|wd)?|senha|secret|token|api[_-]?key'''
    r'''|private[_-]?key|credential)\w*['"]?\s*(?:=>|=|:)\s*)'''
    r'''(?P<q>['"])(?P<v>[^'"\n]{3,})(?P=q)''', re.I)
MASCARA_CODIGO = '••••••'


def mascarar_codigo(texto: str) -> tuple[str, int]:
    n = 0

    def literal(m):
        nonlocal n
        n += 1
        return f"{m['k']}{m['q']}{MASCARA_CODIGO}{m['q']}"

    def forma(m):
        nonlocal n
        n += 1
        return MASCARA_CODIGO

    texto = LITERAL_SECRETO.sub(literal, texto)
    return FORMAS.sub(forma, texto), n
```

- [x] **Step 4: rodar os testes da área**

Rode: `$PY -m pytest tests/test_redact.py -q`
Esperado: PASSA

---

### Task 8: build — `padroes`, `mapa` opcional, `[[arquivo]]` e "Falta escrever"

**Arquivos:**
- Alterar: `scripts/build.py:92-131` (`PARTES`, `OBRIGATORIOS`, `TITULOS`, `ORDEM_DAS_PARTES`, `ANCORA`)
- Alterar: `scripts/build.py:179-231` (`_ler_narrativa`) e `scripts/build.py:234-275` (`montar_leia_me`)
- Alterar: `scripts/build.py:969-1018` (`main`)
- Alterar: `scripts/check.py:28-45` (`recusa_do_build`)
- Teste: `tests/test_build.py`, `tests/test_parity.py`

**Depende de:** Task 6

**Contrato que esta task publica:**
- `build._ler_narrativa(dados, caminhos, textos, linhas=None, padroes=None) -> list`
- `build._ler_arquivos(dados: dict, caminhos: set) -> dict` → `{caminho: {'faz', 'quando', 'cuidado'}}`
- `build.montar_leia_me(inv, narrativa, explicacoes=None) -> str`
- `build.PARTES_OBRIGATORIAS = ('o-que-e', 'percurso', 'orientacoes')`

- [x] **Step 1: escrever os testes que falham**

```python
# fim de tests/test_build.py
import pytest
import build as mod_build


def test_parte_padroes_exige_um_padrao_que_existe():
    # Arrange
    dados = {'narrativa': [{'parte': 'padroes', 'texto': 'MVC', 'evidencia': ['a.py'],
                            'padrao': 'heranca:Inventado'}]}
    # Act / Assert
    with pytest.raises(ValueError, match='padrão inexistente'):
        mod_build._ler_narrativa(dados, {'a.py'}, {}, None, padroes={'heranca:Controller'})


def test_arquivo_com_caminho_fora_da_arvore_e_recusado():
    # Arrange
    dados = {'arquivo': [{'caminho': 'nao/existe.py', 'faz': 'x', 'quando': 'y', 'cuidado': 'z'}]}
    # Act / Assert
    with pytest.raises(ValueError, match='fora da árvore'):
        mod_build._ler_arquivos(dados, {'a.py'})


def test_arquivo_sem_campo_e_recusado():
    # Arrange
    dados = {'arquivo': [{'caminho': 'a.py', 'faz': 'x', 'quando': 'y'}]}
    # Act / Assert
    with pytest.raises(ValueError, match='cuidado'):
        mod_build._ler_arquivos(dados, {'a.py'})


def test_leia_me_sem_narrativa_lista_o_que_falta_e_traz_os_fatos():
    # Arrange
    inv = {'estrutura': {'aplicacoes': [{'raiz': '.', 'camadas': [
        {'nome': 'app', 'arquivos': 3, 'papel': 'entrada', 'usada_por': 0,
         'usa': [['lib', 2]], 'quem': [], 'portas': {}},
        {'nome': 'lib', 'arquivos': 2, 'papel': 'coracao', 'usada_por': 3,
         'usa': [], 'quem': [['app', 2]], 'portas': {}}],
        'ligacoes': [['app', 'lib', 2]], 'ciclos': []}],
        'camada_de': {}, 'fora_de_aplicacao': [], 'lacunas': [],
        'fichas': [{'caminho': 'lib/x.py', 'camada': 'lib', 'usada_por': 3,
                    'por_camada': [['app', 3]], 'usa': []}],
        'padroes': [{'id': 'tipo:model', 'n': 5, 'evidencia': '5 arquivos do tipo model',
                     'exemplos': ['lib/x.py', 'lib/y.py']}]}}
    # Act
    md = mod_build.montar_leia_me(inv, [])
    # Assert
    assert 'não escreveu esta parte' not in md
    assert '## Falta escrever' in md and '`percurso`' in md
    for titulo in ('## Como está organizado', '## Como as partes se conectam',
                   '## Padrões do projeto', '## As classes centrais'):
        assert titulo in md
    assert '| app | · | 2 |' in md
```

```python
# tests/test_parity.py:158-159 — troque as duas asserções por:
    assert md.count('não escreveu esta parte') == 0
    assert 'Falta escrever' in md and 'Falta escrever' in texto
```

(Os títulos "O percurso de uma funcionalidade", "Onde ficam as coisas" e "Para mexer" continuam
nos dois documentos quando a parte é escrita: o `mapa` vira o subtítulo `### Onde ficam as coisas`
dentro de "Como está organizado". O HTML ganha o "Falta escrever" na Task 10.)

```python
# tests/test_narrative.py — test_parte_ausente_diz_que_ninguem_escreveu: troque a asserção do
# texto antigo por
    assert 'não escreveu esta parte' not in doc
    assert '## Falta escrever' in doc
```

Os outros testes de `tests/test_narrative.py` continuam como estão, sem afrouxar nada:
- `test_as_quatro_partes_aparecem_na_ordem`: a ordem relativa o-que-e → mapa → percurso →
  orientacoes se mantém;
- `test_cada_parte_aponta_o_relatorio_tecnico`: `guide.md#` continua aparecendo 4 vezes com 4
  partes;
- `test_cada_ancora_existe_de_fato_no_relatorio` e `test_as_quatro_partes_apontam_secoes_diferentes`:
  as âncoras não mudaram para as 4 partes antigas. A âncora de `padroes` (`estrutura`) existe
  porque `_estrutura_guia` escreve `## Estrutura` no `guide.md` (Step 6).

- [x] **Step 2: rodar e confirmar que falha**

Rode: `$PY -m pytest tests/test_build.py -q -k "padroes or fora_da_arvore or sem_campo or falta"`
Esperado: FALHA (`_ler_arquivos` não existe; `padroes` é parte inválida)

- [x] **Step 3: constantes**

```python
# scripts/build.py — substitui PARTES, OBRIGATORIOS (acrescenta padroes), TITULOS,
# ORDEM_DAS_PARTES e ANCORA
PARTES = {'o-que-e', 'percurso', 'mapa', 'orientacoes', 'padroes'}
# `mapa` e `padroes` são opcionais: a organização e os padrões já saem dos fatos, e o
# texto do agente vira nota. As três abaixo, vazias, entram em "Falta escrever".
PARTES_OBRIGATORIAS = ('o-que-e', 'percurso', 'orientacoes')
OBRIGATORIOS = {
    'o-que-e': ('texto', 'evidencia'),
    'percurso': ('texto', 'evidencia', 'onde'),
    'mapa': ('texto', 'evidencia'),
    'orientacoes': ('texto', 'evidencia'),
    'padroes': ('texto', 'evidencia', 'padrao'),
}
TITULOS = {
    'o-que-e': 'O que o produto faz',
    'percurso': 'O percurso de uma funcionalidade',
    'mapa': 'Onde ficam as coisas',
    'orientacoes': 'Para mexer',
    'padroes': 'Padrões do projeto',
}
ORDEM_DAS_PARTES = ('o-que-e', 'mapa', 'padroes', 'percurso', 'orientacoes')
ANCORA = {'o-que-e': 'o-que-o-sistema-faz',
          'percurso': 'superfície-pública',
          'mapa': 'como-entrar',
          'orientacoes': 'o-que-depende-do-quê',
          'padroes': 'estrutura'}
CAMPOS_DO_ARQUIVO = ('caminho', 'faz', 'quando', 'cuidado')
```

- [x] **Step 4: guardas**

```python
# scripts/build.py — assinatura e trecho novo em _ler_narrativa
def _ler_narrativa(dados: dict, caminhos: set, textos: dict,
                   linhas: dict | None = None, padroes: set | None = None) -> list:
    ...
        # logo depois do laço `for campo in OBRIGATORIOS[parte]`
        if parte == 'padroes' and padroes is not None and b['padrao'] not in padroes:
            raise ValueError(
                f'padroes: padrão inexistente {b["padrao"]!r} — use um id de '
                f'`estrutura.padroes` no inventory.json')
```

```python
# scripts/build.py — depois de _ler_narrativa
def _ler_arquivos(dados: dict, caminhos: set) -> dict:
    """A explicação de cada arquivo. O caminho é a evidência: por isso ele tem que
    existir. Arquivo sem explicação não é recusa, é aviso do `check.py`."""
    saida = {}
    for a in dados.get('arquivo', []):
        for campo in CAMPOS_DO_ARQUIVO:
            if not a.get(campo):
                raise ValueError(f'arquivo: campo obrigatório ausente: {campo}')
        if a['caminho'] not in caminhos:
            raise ValueError(f'arquivo: caminho fora da árvore: {a["caminho"]!r}')
        saida[a['caminho']] = {k: a[k] for k in ('faz', 'quando', 'cuidado')}
    return saida
```

```python
# scripts/build.py — main: depois de `narrativa = _ler_narrativa(...)`, troque por
        ids = {p['id'] for p in (inv.get('estrutura') or {}).get('padroes', [])}
        narrativa = _ler_narrativa(dados, caminhos, inv.get('textos') or {}, linhas,
                                   padroes=ids)
        explicacoes = _ler_arquivos(dados, caminhos)
    ...
    texto_leia_me = montar_leia_me(inv, narrativa, explicacoes)
```

```python
# scripts/check.py — recusa_do_build, dentro do try
        ids = {p['id'] for p in (inv.get('estrutura') or {}).get('padroes', [])}
        build._ler_narrativa(dados, caminhos, inv.get('textos') or {}, linhas, padroes=ids)
        build._ler_arquivos(dados, caminhos)
```

- [x] **Step 5: `montar_leia_me` na ordem nova**

```python
# scripts/build.py — substitui montar_leia_me inteiro
def _blocos_md(A, parte: str, blocos: list) -> None:
    if parte == 'percurso':
        _percurso_md(A, blocos)
        return
    for b in blocos:
        A(b['texto'] + '\n')
        if b.get('trecho'):
            A(f'> {b["trecho"]}')
            A(f'> — `{b["fonte"]}`\n')
        for salto in b.get('saltos', []):
            A(f'- **Não rastreado:** {salto}')
        if b.get('saltos'):
            A('')


PAPEL = {'entrada': 'Por onde o sistema é chamado', 'coracao': 'O coração',
         'meio': 'No meio do caminho', 'fora': 'Fora do grafo'}


def _organizacao_md(A, est: dict) -> None:
    for app in est.get('aplicacoes', []):
        if len(est['aplicacoes']) > 1:
            A(f'### {app["raiz"]}\n')
        for papel, titulo in PAPEL.items():
            cs = [c for c in app['camadas'] if c['papel'] == papel]
            if not cs:
                continue
            A(f'**{titulo}**\n')
            for c in cs:
                usa = ', '.join(f'{b} ({n})' for b, n in c['usa'][:3])
                A(f'- `{c["nome"]}/` — {c["arquivos"]} arquivos'
                  + (f'; usa {usa}' if usa else '')
                  + (f'; usada por {c["usada_por"]}' if c['usada_por'] else ''))
            A('')


def _conexoes_md(A, est: dict) -> None:
    for app in est.get('aplicacoes', []):
        if not app['ligacoes']:
            continue
        A('As ligações mais fortes:\n')
        for a, b, n in app['ligacoes'][:8]:
            A(f'- `{a}` → `{b}`: {n}')
        nomes = [c['nome'] for c in app['camadas'] if c['papel'] != 'fora'][:12]
        par = {(a, b): n for a, b, n in app['ligacoes']}
        A('\n| quem usa ↓ / é usado → | ' + ' | '.join(nomes) + ' |')
        A('|---' * (len(nomes) + 1) + '|')
        for a in nomes:
            A(f'| {a} | ' + ' | '.join(str(par.get((a, b), '·')) for b in nomes) + ' |')
        if app['ciclos']:
            A('\nUma usa a outra e vice-versa: '
              + ', '.join(f'`{a}` ↔ `{b}`' for a, b in app['ciclos']) + '.')
        A('')
    for l in est.get('lacunas', []):
        A(f'- **{l["linguagem"]}:** {l["motivo"]}')


def montar_leia_me(inv: dict, narrativa: list, explicacoes: dict | None = None) -> str:
    """O documento humano, ao lado do relatório técnico. O `readme.html` sai do
    mesmo material pelo `render.py`."""
    L, explicacoes = [], explicacoes or {}
    A = L.append
    est = inv.get('estrutura') or {}
    A('# Guia para quem vai mexer\n')
    dito = mod_scope.frase(inv.get('escopo') or {})
    if dito:
        A(f'> Cobre {dito[1]} `{dito[0]}`, não o projeto inteiro.\n')
    A('> Documento escrito a partir do código. O relatório técnico, com a evidência')
    A('> de cada afirmação, está em [`guide.md`](guide.md).\n')
    por_parte = {}
    for b in narrativa:
        por_parte.setdefault(b['parte'], []).append(b)
    ordenado = {p: sorted(v, key=lambda b: b.get('ordem', 0)) for p, v in por_parte.items()}

    def evidencia(parte):
        # Toda parte escrita pelo agente aponta a evidência no relatório técnico
        # (o spec: "a ordem e a âncora continuam valendo quando ela vem").
        A(f'[→ a evidência, no relatório técnico](guide.md#{ANCORA[parte]})\n')

    if 'o-que-e' in ordenado:
        A(f'## {TITULOS["o-que-e"]}\n')
        evidencia('o-que-e')
        _blocos_md(A, 'o-que-e', ordenado['o-que-e'])
    if est.get('aplicacoes') or 'mapa' in ordenado:
        A('## Como está organizado\n')
        _organizacao_md(A, est)
        if 'mapa' in ordenado:
            A(f'### {TITULOS["mapa"]}\n')
            evidencia('mapa')
            _blocos_md(A, 'mapa', ordenado['mapa'])
    if est.get('aplicacoes'):
        A('## Como as partes se conectam\n')
        _conexoes_md(A, est)
    if est.get('padroes'):
        A('## Padrões do projeto\n')
        if 'padroes' in ordenado:
            evidencia('padroes')
        texto = {b['padrao']: b['texto'] for b in ordenado.get('padroes', [])}
        for p in est['padroes']:
            A(f'- **{p["evidencia"]}**' + (f': {texto[p["id"]]}' if p['id'] in texto else '')
              + f' (ex.: `{"`, `".join(p["exemplos"])}`)')
        A('')
    if est.get('fichas'):
        A('## As classes centrais\n')
        for f in est['fichas']:
            quem = ', '.join(f'{c} ({n})' for c, n in f['por_camada'][:3])
            A(f'- `{f["caminho"]}` ({f["camada"]}): usada por {f["usada_por"]} arquivos'
              + (f' — {quem}' if quem else ''))
        A('')
    for parte in ('percurso', 'orientacoes'):
        if parte in ordenado:
            A(f'## {TITULOS[parte]}\n')
            evidencia(parte)
            _blocos_md(A, parte, ordenado[parte])
    faltam = [p for p in PARTES_OBRIGATORIAS if p not in ordenado]
    if faltam:
        A('## Falta escrever\n')
        for p in faltam:
            A(f'- `{p}` — {TITULOS[p]}')
        A('')
    if explicacoes:
        A('## Anexo: o que cada arquivo faz\n')
        camada_de = est.get('camada_de') or {}
        for pasta in sorted({camada_de.get(c, str(Path(c).parent)) for c in explicacoes}):
            A(f'### {pasta}\n')
            for c in sorted(x for x in explicacoes if camada_de.get(x, str(Path(x).parent)) == pasta):
                e = explicacoes[c]
                A(f'- `{c}` — {e["faz"]} *Quando:* {e["quando"]} *Cuidado:* {e["cuidado"]}')
            A('')
    return '\n'.join(L)
```

- [x] **Step 6: seção `## Estrutura` no `guide.md`**

```python
# scripts/build.py — função nova, chamada dentro de `montar` logo antes da seção de
# dependências (procure o título "O que depende do quê" e chame antes dele)
def _estrutura_guia(A, inv: dict) -> None:
    est = inv.get('estrutura') or {}
    if not est.get('aplicacoes'):
        return
    A('## Estrutura\n')
    A('| aplicação | camada | papel | arquivos | usada por | usa |')
    A('|---|---|---|---|---|---|')
    for app in est['aplicacoes']:
        for c in app['camadas']:
            A(f'| {app["raiz"]} | `{c["nome"]}` | {c["papel"]} | {c["arquivos"]} | '
              f'{c["usada_por"]} | {", ".join(f"{b} ({n})" for b, n in c["usa"])} |')
    A('\n| de | para | imports |\n|---|---|---|')
    for app in est['aplicacoes']:
        for a, b, n in app['ligacoes']:
            A(f'| `{a}` | `{b}` | {n} |')
    A('\n**Padrões detectados**\n')
    for p in est.get('padroes', []):
        A(f'- `{p["id"]}` — {p["evidencia"]}')
    A('')
```

- [x] **Step 7: rodar os testes da área**

Rode: `$PY -m pytest tests/test_build.py tests/test_parity.py tests/test_narrative.py tests/test_constraints.py -q`
Esperado: os 4 testes novos e `tests/test_narrative.py` passam. O `test_parity` fica vermelho
só na asserção do HTML (`'Falta escrever' in texto`): a Task 10 resolve. Qualquer outro teste
vermelho aqui é bug desta task, não expectativa a ajustar: conserte o código. A exceção é a
mensagem de "quatro partes" em `test_review.py`, que é da Task 9.

---

### Task 9: review — partes obrigatórias e arquivos sem explicação

**Arquivos:**
- Alterar: `scripts/lib/review.py:58-65` (`PARTES`, `TITULO_DA_PARTE`), `:233-249` (`_partes_vazias`), `:354-379` (`CONFERENCIAS`, `ctx`)
- Teste: `tests/test_review.py`

**Depende de:** Task 8

- [x] **Step 1: escrever os testes que falham**

```python
# fim de tests/test_review.py
def test_mapa_ausente_nao_e_cobrado():
    # Arrange
    dados = {'afirmacao': [], 'narrativa': [
        bloco('o-que-e'), bloco('orientacoes'),
        bloco('percurso', onde='navegador', ordem=1), bloco('percurso', onde='servidor', ordem=2)]}
    # Act
    r = review.conferir(inv(), dados)
    # Assert
    assert achado(r, 'partes-vazias') is None


def test_arquivo_sem_explicacao_vira_aviso():
    # Arrange
    dados = completa()
    dados['arquivo'] = [{'caminho': 'app/pedido.py', 'faz': 'x', 'quando': 'y', 'cuidado': 'z'}]
    # Act
    r = review.conferir(inv(arquivos={'app/pedido.py': {}, 'app/fatura.py': {}}), dados)
    # Assert
    assert achado(r, 'arquivos-sem-explicacao')['itens'] == ['`app/fatura.py`']
```

(Os helpers `inv`, `bloco`, `completa` e `achado` já existem em `tests/test_review.py:37-90`.)

- [x] **Step 2: rodar e confirmar que falha**

Rode: `$PY -m pytest tests/test_review.py -q -k "mapa_ausente or sem_explicacao"`
Esperado: FALHA (`partes-vazias` cobra `mapa`; não existe o achado novo)

- [x] **Step 3: implementar**

```python
# scripts/lib/review.py
PARTES = ('o-que-e', 'percurso', 'orientacoes')      # `mapa` e `padroes` são opcionais
```

```python
# scripts/lib/review.py — _partes_vazias: troque "quatro" por "três" nos dois textos
                'itens': ['o `readme.md` e o `readme.html` saem sem as três partes'],
                'conserto': 'escreva as três partes: ' + ' · '.join(PARTES)}
    ...
        'titulo': f'{len(faltam)} das três partes obrigatórias sem bloco nenhum',
```

```python
# scripts/lib/review.py — conferência nova, antes de CONFERENCIAS
def _arquivos_sem_explicacao(ctx: dict) -> dict | None:
    """Arquivo de código que o agente não explicou. Aviso, não recusa: o painel
    mostra uma frase calculada no lugar, marcada como tal."""
    todos = sorted((ctx['inv'].get('arquivos') or {}))
    faltam = [c for c in todos if c not in ctx['explicados']]
    if not todos or not faltam:
        return None
    return {
        'chave': 'arquivos-sem-explicacao',
        'titulo': f'{len(faltam)} de {len(todos)} arquivos sem explicação',
        'itens': [f'`{c}`' for c in faltam[:TETO_DE_ITENS]],
        'conserto': ('escreva um [[arquivo]] com caminho, faz, quando e cuidado para '
                     'cada um, pasta por pasta'),
    }


CONFERENCIAS = (_saida_da_skill, _linha_sem_conteudo, _secoes_vazias,
                _partes_vazias, _percurso_plano, _perigo, _centro,
                _arquivos_sem_explicacao)
```

```python
# scripts/lib/review.py — conferir: no dicionário ctx, acrescente
        'explicados': {a.get('caminho') for a in dados.get('arquivo') or []},
```

- [x] **Step 4: rodar os testes da área**

Rode: `$PY -m pytest tests/test_review.py tests/test_build.py -q`
Esperado: PASSA. Testes antigos que contavam "quatro partes" ou exigiam `mapa`: ajuste a
expectativa e registre.

---

### Task 10: painel — HTML estático, tema, código embutido, sem caminho absoluto

**Arquivos:**
- Alterar: `scripts/lib/page.py` (blocos novos no fim)
- Alterar: `scripts/render.py:35` (`ESTILOS`), `:189-235` (`construir`), `:238-256` (`_ler_interpretacao`), `:259-312` (`main`)
- Alterar: `assets/style.css` (tokens `claro`/`escuro`; apagar o bloco `.brutalista`, a partir da linha 182)
- Criar: `assets/painel.js` e `assets/painel.css` provisórios (a Task 11 escreve o conteúdo)
- Teste: `tests/test_render.py`, `tests/test_parity.py`

**Depende de:** Tasks 6, 7, 8 e 9

**Contrato que esta task publica:**
- `render.construir(inv, afirmacoes, narrativa, estilo, respostas=None, anterior=None,
  explicacoes=None, codigo=None) -> str`
- `render.ler_codigo(raiz: Path, caminhos: list) -> dict`, que devolve
  `{caminho: {'texto': str, 'escondidos': int}}`.
- O HTML expõe estes nós para o `painel.js`:
  - `<script type="application/json" id="dados-painel">`
  - `<script type="application/json" id="codigo-json">`
  - `<aside class="gaveta" hidden>`
  - `data-ver="camada:<nome>"`, `data-ver="arquivo:<caminho>"`, `data-ver="lig:<a>|<b>"`
  - `[data-diag]`, onde entram as setas
  - `.sumario`

- [x] **Step 1: escrever os testes que falham**

```python
# fim de tests/test_render.py
def _projeto_php(raiz):
    """5 controllers herdando de Controller e usando o mesmo model: dá padrão
    (herança e tipo), ficha (o model) e organização — sem interpretação nenhuma."""
    (raiz / 'composer.json').write_text('{"autoload":{"psr-4":{"App\\\\":"app/"}}}')
    c = raiz / 'app' / 'Http' / 'Controllers'
    m = raiz / 'app' / 'Models'
    c.mkdir(parents=True)
    m.mkdir(parents=True)
    (m / 'Pedido.php').write_text('<?php\nnamespace App\\Models;\nclass Pedido {}\n')
    for i in range(5):
        (c / f'P{i}Controller.php').write_text(
            f'<?php\nnamespace App\\Http\\Controllers;\nuse App\\Models\\Pedido;\n'
            f'class P{i}Controller extends Controller {{\n public function index() {{ return Pedido::class; }}\n}}\n')
    return raiz


def _sem_interpretacao(tmp_path):
    proj = _projeto_php(tmp_path / 'proj')
    saida = tmp_path / 'out'
    varrer(proj, saida)
    return saida, proj


def test_painel_com_interpretacao_vazia_traz_os_fatos(tmp_path):
    # Arrange
    (tmp_path / 'proj').mkdir()
    base, proj = _sem_interpretacao(tmp_path)
    # Act
    r = imprimir(base, '--raiz', str(proj))
    html = (base / 'readme.html').read_text()
    # Assert — as 4 seções de fatos, sem o agente ter escrito nada
    assert r.returncode == 0, r.stderr
    for sid in ('organizacao', 'conexoes', 'padroes', 'classes'):
        assert f'id="{sid}"' in html, sid
    assert 'class="pasta' in html and 'id="dados-painel"' in html
    assert 'Falta escrever' in html


def test_html_sem_caminho_absoluto(tmp_path):
    # Arrange
    (tmp_path / 'proj').mkdir()
    base, raiz = _sem_interpretacao(tmp_path)
    # Act
    imprimir(base, '--raiz', str(raiz))
    html = (base / 'readme.html').read_text()
    # Assert
    assert str(raiz.resolve()) not in html
    assert '/home/' not in html and '/Users/' not in html


def test_codigo_embutido_sem_segredo(tmp_path):
    # Arrange — copia a fixture e planta um segredo literal num arquivo de código
    import shutil
    proj = tmp_path / 'proj'
    shutil.copytree(FIXTURES / 'polyglot_with_code', proj)
    alvo = next(p for p in proj.rglob('*.py') if 'test' not in p.name)
    alvo.write_text(alvo.read_text() + "\nAPI_TOKEN = 'segredo123xyz'\n")
    saida = tmp_path / 'out'
    varrer(proj, saida)
    # Act
    imprimir(saida, '--raiz', str(proj))
    html = (saida / 'readme.html').read_text()
    # Assert
    assert 'segredo123xyz' not in html
    assert "API_TOKEN = '••••••'" in html


def test_os_dois_temas_abrem_diferente(tmp_path):
    # Arrange
    preparar(tmp_path)
    # Act
    imprimir(tmp_path, '--estilo', 'claro')
    claro = (tmp_path / 'readme.html').read_text()
    imprimir(tmp_path, '--estilo', 'escuro')
    escuro = (tmp_path / 'readme.html').read_text()
    r = imprimir(tmp_path, '--estilo', 'brutalista')
    # Assert
    assert 'data-tema="claro"' in claro and 'data-tema="escuro"' in escuro
    assert r.returncode == 2
```

Apague `test_os_dois_estilos_saem_diferentes` (`tests/test_render.py:136-146`): o teste novo acima
o substitui. Em `imprimir_com_narrativa`, troque o padrão `estilo='escuro'` por `estilo='claro'`.

- [x] **Step 2: rodar e confirmar que falha**

Rode: `$PY -m pytest tests/test_render.py -q -k "painel or absoluto or segredo or temas"`
Esperado: FALHA (`--raiz` não existe; os ids não estão no HTML)

- [x] **Step 3a: criar os dois assets provisórios**

O `construir` lê os dois arquivos. Sem eles, cada teste de render dá `FileNotFoundError` antes da
Task 11:

```bash
printf '/* painel.css — conteúdo na Task 11 */\n' > assets/painel.css
printf '(() => {})();\n' > assets/painel.js
```

- [x] **Step 3: blocos estáticos em `page.py`**

Porte para Python, como funções que devolvem `str`, os geradores do mockup
`~/.cache/sw-codebase-guide/mockup-painel/conteudo.js`:
- `cartaoPasta` e `organizacao` → `bloco_organizacao`;
- `matriz` → a tabela de `bloco_conexoes`;
- `padroes` → `bloco_padroes`;
- `fichas` → `bloco_fichas`.

Use os dados de `inv['estrutura']` no lugar de `D`. O texto do agente entra assim:
- o `mapa` vira a nota da organização;
- o `padroes` vira o texto de cada padrão, casado pelo `padrao`.

O nome da camada aparece inteiro, sem o atalho `nm` do mockup.

```python
# scripts/lib/page.py — fim do arquivo
PAPEIS = (('entrada', 'Por onde o sistema é chamado',
           'Ninguém importa estas pastas: elas recebem a requisição, o job ou o comando.'),
          ('coracao', 'O coração',
           'Usadas por 15% ou mais dos arquivos que importam algo. Mudança aqui se espalha.'),
          ('meio', 'No meio do caminho', 'Usam outras partes e também são usadas.'))


def _ver(tipo: str, chave: str) -> str:
    return f'data-ver="{tipo}:{e(chave)}" tabindex="0"'


def _cartao_pasta(c: dict, maximo: int, amostra: list) -> str:
    barra = '' if c['papel'] == 'entrada' else (
        f'<div class="p-medida"><span>usada por</span><em><i style="width:'
        f'{max(4 if c["usada_por"] else 0, 100 * c["usada_por"] // max(maximo, 1))}%"></i>'
        f'</em><b>{c["usada_por"]}</b></div>')
    usa = ''.join(f'<span class="chip"><code>{e(b)}</code><small>{n}</small></span>'
                  for b, n in c['usa'][:3])
    return (f'<article class="pasta cx ver" {_ver("camada", c["nome"])} '
            f'style="--cor:var(--c-{c["papel"]})"><header><span class="p-nome">'
            f'{e(c["nome"])}/</span><span class="p-qtd">{c["arquivos"]} arq.</span></header>'
            f'{barra}' + (f'<p class="p-usa"><span>usa</span>{usa}</p>' if usa else '')
            + '<p class="p-arqs">' + ''.join(f'<span>{e(Path(f).name)}</span>' for f in amostra)
            + '</p></article>')


def bloco_organizacao(inv: dict, narrativa: list) -> str:
    est = inv.get('estrutura') or {}
    if not est.get('aplicacoes'):
        return ''
    dependentes = Counter(a['para'] for a in (inv.get('imports') or {}).get('arestas', []))
    camada_de = est.get('camada_de') or {}
    partes = []
    for app in est['aplicacoes']:
        maximo = max((c['usada_por'] for c in app['camadas']), default=1)
        if len(est['aplicacoes']) > 1:
            partes.append(f'<h3 class="app">{e(app["raiz"])}</h3>')
        for papel, titulo, regra in PAPEIS:
            cs = [c for c in app['camadas'] if c['papel'] == papel]
            if not cs:
                continue
            cards = ''.join(_cartao_pasta(c, maximo, sorted(
                (f for f, k in camada_de.items() if k == c['nome']),
                key=lambda f: (-dependentes[f], f))[:3]) for c in cs)
            partes.append(f'<div class="grupo"><div class="g-topo"><h3><i style="background:'
                          f'var(--c-{papel})"></i>{titulo}<span>{len(cs)}</span></h3>'
                          f'<p>{regra}</p></div><div class="pastas">{cards}</div></div>')
        fora = [c for c in app['camadas'] if c['papel'] == 'fora']
        if fora:
            partes.append('<p class="fora">Fora do grafo, sem import ligando ao resto: '
                          + ', '.join(f'<code class="ver" {_ver("camada", c["nome"])}>'
                                      f'{e(c["nome"])}/</code> ({c["arquivos"]})' for c in fora)
                          + '.</p>')
    nota = ''.join(f'<div class="nota"><p class="autor">nota do agente</p>{citacao(b["texto"])}</div>'
                   for b in _por_parte(narrativa, 'mapa'))
    return (f'<section class="sec" id="organizacao"><h2>Como está organizado</h2>'
            f'<p class="regra">Cada pasta ganha um papel pelo jeito que é usada. Clique em '
            f'qualquer uma para ver o que ela faz.</p>{"".join(partes)}{nota}</section>')


def bloco_conexoes(inv: dict) -> str:
    est = inv.get('estrutura') or {}
    if not est.get('aplicacoes'):
        return ''
    tabelas = []
    for app in est['aplicacoes']:
        nomes = [c['nome'] for c in app['camadas'] if c['papel'] != 'fora'][:12]
        par = {(a, b): n for a, b, n in app['ligacoes']}
        ciclo = {tuple(x) for x in app['ciclos']} | {(b, a) for a, b in app['ciclos']}
        cab = ''.join(f'<th scope="col"><span>{e(n)}</span></th>' for n in nomes)
        linhas = ''.join(
            f'<tr><th scope="row">{e(a)}</th>' + ''.join(
                (f'<td class="ver{" ciclo" if (a, b) in ciclo else ""}" '
                 f'{_ver("lig", a + "|" + b)}>{par[(a, b)]}</td>') if (a, b) in par
                else '<td class="vazia">·</td>' for b in nomes) + '</tr>' for a in nomes)
        tabelas.append((f'<h3 class="app">{e(app["raiz"])}</h3>' if len(est['aplicacoes']) > 1 else '')
                       + f'<div class="diag cx" data-diag data-app="{e(app["raiz"])}"></div>'
                       f'<div class="matriz-wrap cx"><table class="matriz"><thead><tr><th></th>'
                       f'{cab}</tr></thead><tbody>{linhas}</tbody></table></div>')
    lacunas = ''.join(f'<p class="aviso">{e(l["linguagem"])}: {e(l["motivo"])}</p>'
                      for l in est.get('lacunas', []))
    return (f'<section class="sec" id="conexoes"><h2>Como as partes se conectam</h2>'
            f'<p class="regra">O desenho mostra só as 8 ligações mais fortes; a tabela mostra '
            f'todas. Números em destaque: as duas pastas se usam.</p>{"".join(tabelas)}{lacunas}'
            f'</section>')


def bloco_padroes(inv: dict, narrativa: list) -> str:
    padroes = (inv.get('estrutura') or {}).get('padroes') or []
    if not padroes:
        return ''
    texto = {b['padrao']: b['texto'] for b in _por_parte(narrativa, 'padroes')}
    cards = ''.join(
        f'<article class="padrao cx"><header><h3>{e(texto[p["id"]].split(":")[0]) if p["id"] in texto else e(p["evidencia"])}</h3>'
        f'<p class="evid">{e(p["evidencia"])}</p></header>'
        + (f'<p>{citacao(texto[p["id"]])}</p>' if p['id'] in texto else '')
        + '<div class="onde"><span>Onde ver</span>'
        + ''.join(f'<code class="ver" {_ver("arquivo", x)}>{e(x)}</code>' for x in p['exemplos'])
        + '</div></article>' for p in padroes)
    return (f'<section class="sec" id="padroes"><h2>Padrões do projeto</h2><p class="regra">O '
            f'jeito que este código costuma resolver as coisas, medido pela herança, pelo nome '
            f'e pela pasta.</p><div class="padroes">{cards}</div></section>')


def bloco_fichas(inv: dict) -> str:
    fichas = (inv.get('estrutura') or {}).get('fichas') or []
    if not fichas:
        return ''
    cards = []
    for f in fichas:
        maximo = f['por_camada'][0][1] if f['por_camada'] else 1
        barras = ''.join(f'<div><span>{e(c)}</span><em style="width:{100 * n // maximo}%"></em>'
                         f'<b>{n}</b></div>' for c, n in f['por_camada'][:4])
        cards.append(f'<article class="ficha cx ver" {_ver("arquivo", f["caminho"])} '
                     f'data-camada="{e(f["camada"])}"><h3>{e(Path(f["caminho"]).name)}</h3>'
                     f'<p class="mono">{e(f["caminho"])}</p><p>usada por <b>{f["usada_por"]}'
                     f'</b> arquivos · usa {len(f["usa"])}</p><div class="barras">{barras}</div>'
                     f'</article>')
    return (f'<section class="sec" id="classes"><h2>As classes centrais</h2><p class="regra">'
            f'As mais importadas e as do mapa de perigo.</p><div class="fichas">'
            f'{"".join(cards)}</div></section>')


def bloco_falta_escrever(narrativa: list, obrigatorias: tuple, titulos: dict) -> str:
    faltam = [p for p in obrigatorias if not _por_parte(narrativa, p)]
    if not faltam:
        return ''
    return ('<section class="sec" id="falta"><h2>Falta escrever</h2><ul>'
            + ''.join(f'<li><code>{p}</code> — {e(titulos[p])}</li>' for p in faltam)
            + '</ul></section>')
```

Nos blocos `bloco_percurso`, `bloco_mapa`, `bloco_orientacoes` e `bloco_o_que_e`, a parte vazia
passa a devolver `''`, no lugar do bloco "A interpretação não escreveu esta parte". O
`bloco_mapa` sai de `construir`, porque o `mapa` virou a nota da organização. A nota leva o
título "Onde ficam as coisas", porque o `test_parity` procura esse texto no HTML:

```python
# scripts/lib/page.py — dentro de bloco_organizacao, a linha da `nota` vira
    nota = ''.join(f'<div class="nota"><p class="autor">Onde ficam as coisas · nota do agente</p>'
                   f'{citacao(b["texto"])}</div>' for b in _por_parte(narrativa, 'mapa'))
```

O sumário precisa de `id` nos blocos que já existem e entram no topo. O `_bloco` ganha o
parâmetro `ident`:

```python
# scripts/lib/page.py:70 — _bloco
def _bloco(titulo, nivel_conf, pergunta, corpo, classe='n2', largo=False, rodape='', ident=''):
    largura = ' largo' if largo else ''
    etiqueta = f' {_tag(nivel_conf)}' if nivel_conf else ''
    sub = f'<p class="sub">{pergunta}</p>' if pergunta else ''
    pe = f'<p class="leg">{rodape}</p>' if rodape else ''
    ide = f' id="{ident}"' if ident else ''
    return (f'<section class="bloco{largura} {classe}"{ide}>'
            f'<h2>{titulo}{etiqueta}</h2>{sub}{corpo}{pe}</section>')
```

Passe `ident=` na chamada do `_bloco` de cada um destes blocos:

| Bloco | `ident` |
|---|---|
| `bloco_o_que_e` | `o-que-e` |
| `bloco_percurso` | `percurso` |
| `bloco_orientacoes` | `orientacoes` |
| `bloco_como_rodar` | `como-rodar` |
| `bloco_lacunas` | `perguntas` |

Se algum desses não usa `_bloco`, ponha `id` direto no `<section>` dele.

- [x] **Step 4: `render.py` — ordem nova, tema, `--raiz`, dados e código**

```python
# scripts/render.py — imports: acrescente
import json
from lib import redact
```

```python
# scripts/render.py
ESTILOS = ('claro', 'escuro')
TETO_ARQUIVO = 200_000   # arquivo maior que isto não é embutido: o modal mostra só o aviso


def ler_codigo(raiz: Path, caminhos: list) -> dict:
    """O fonte de cada arquivo, já mascarado. É o render que lê, não o scan: o
    inventário nunca guarda a raiz nem o conteúdo."""
    saida = {}
    for c in caminhos:
        p = raiz / c
        try:
            if p.stat().st_size > TETO_ARQUIVO:
                continue
            texto, n = redact.mascarar_codigo(p.read_text('utf-8', 'replace'))
        except OSError:
            continue
        saida[c] = {'texto': texto, 'escondidos': n}
    return saida


def _json_no_html(dado) -> str:
    return json.dumps(dado, ensure_ascii=False).replace('</', '<\\/')


def dados_do_painel(inv: dict, explicacoes: dict) -> dict:
    est = inv.get('estrutura') or {}
    return {'camadas': {c['nome']: c for a in est.get('aplicacoes', []) for c in a['camadas']},
            'ligacoes': [l for a in est.get('aplicacoes', []) for l in a['ligacoes']],
            'ciclos': [c for a in est.get('aplicacoes', []) for c in a['ciclos']],
            'aplicacoes': [a['raiz'] for a in est.get('aplicacoes', [])],
            'camada_de': est.get('camada_de') or {},
            'arestas': [[x['de'], x['para']] for x in (inv.get('imports') or {}).get('arestas', [])],
            'arquivos': inv.get('arquivos') or {},
            'superficie': {s['caminho']: s['tipo'] for s in inv.get('superficie') or []},
            'perigo': {p['caminho']: p for p in (inv.get('julgamento') or {}).get('perigo', [])},
            # mudanças no ano só existem para os arquivos do perigo; o resto não mostra o número
            'mudancas': {p['caminho']: p['mudancas']
                         for p in (inv.get('julgamento') or {}).get('perigo', [])},
            'explicacoes': explicacoes}
```

```python
# scripts/render.py — construir: a ordem nova do corpo (substitui a lista atual)
def construir(inv, afirmacoes, narrativa, estilo, respostas=None, anterior=None,
              explicacoes=None, codigo=None) -> str:
    titulo = titulo_do_documento(inv, narrativa)
    explicacoes, codigo = explicacoes or {}, codigo or {}
    topo = ''.join(filter(None, [
        page.bloco_o_que_mudou(inv, anterior),
        page.bloco_o_que_e(narrativa),
        page.bloco_organizacao(inv, narrativa),
        page.bloco_conexoes(inv),
        page.bloco_padroes(inv, narrativa),
        page.bloco_fichas(inv),
        page.bloco_percurso(narrativa),
        page.bloco_orientacoes(narrativa),
        page.bloco_como_rodar(inv),
        page.bloco_lacunas(afirmacoes, questions.derivar(inv, judge.linguagens_confiaveis(inv))),
        page.bloco_falta_escrever(narrativa, build.PARTES_OBRIGATORIAS, build.TITULOS),
    ]))
    anexo = ''.join(filter(None, [
        page.bloco_retrato(inv), page.bloco_perigo(inv),
        page.bloco_afirmacoes(afirmacoes, 'o-que-faz', 'O que o sistema faz',
                              'O que mais o código disse sobre o produto.'),
        page.bloco_fatia(inv), page.bloco_onde_mora(inv), page.bloco_superficie(inv),
        page.bloco_muda_junto(inv), page.bloco_resolucao(inv), page.bloco_risco(inv),
        page.bloco_sem_alcance(inv), page.bloco_respondido(respostas or []),
        page.bloco_ambiente(inv),
        page.bloco_afirmacoes(afirmacoes, 'como-entrar', 'Como entrar',
                              'O que você precisa saber antes do primeiro comando.', classe='n2'),
        page.bloco_do_que_e_feito(inv), page.bloco_arquivos_maiores(inv),
    ]))
    css = (ASSETS / 'style.css').read_text('utf-8') + (ASSETS / 'painel.css').read_text('utf-8')
    js = (ASSETS / 'painel.js').read_text('utf-8')
    sumario = page.sumario(topo)
    return f'''<!doctype html>
<html lang="pt-BR"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{page.e(_titulo_da_aba(inv))}</title>
<style>
{_fontes_embutidas()}
{css}
</style></head>
<body data-tema="{estilo}"><div class="casca">{sumario}<main class="doc">
{_abertura(inv, narrativa)}
{topo}
<details class="tecnico cx" id="detalhe"><summary>Detalhe técnico</summary><div class="grade">{anexo}</div></details>
</main><aside class="gaveta cx" hidden aria-live="polite"></aside></div>
<script type="application/json" id="dados-painel">{_json_no_html(dados_do_painel(inv, explicacoes))}</script>
<script type="application/json" id="codigo-json">{_json_no_html(codigo)}</script>
<script>{js}</script>
</body></html>
'''
```

```python
# scripts/lib/page.py — sumário a partir dos <section id> do topo. Casa os dois formatos:
# `class="sec"` (blocos novos) e `class="bloco …"` (o `_bloco`, que pode ter <span class="tag">
# depois do título: `[^<]+` para antes dele)
def sumario(html: str) -> str:
    itens = re.findall(r'<section class="(?:sec|bloco[^"]*)" id="([^"]+)"><h2>([^<]+)', html)
    return ('<nav class="sumario" aria-label="Sumário"><ol>'
            + ''.join(f'<li><a href="#{i}">{t}</a></li>' for i, t in itens)
            + '<li><a href="#detalhe">Detalhe técnico</a></li></ol></nav>')
```

```python
# scripts/render.py — main: argumentos e leitura
    p.add_argument('--estilo', default='claro',
                   help=f'o tema em que o painel abre: {" ou ".join(ESTILOS)}')
    p.add_argument('--raiz', default='.',
                   help='a raiz do projeto, para embutir o código (padrão: diretório atual)')
    ...
    explicacoes = {a['caminho']: {k: a[k] for k in ('faz', 'quando', 'cuidado')}
                   for a in dados_toml.get('arquivo', [])
                   if all(a.get(k) for k in ('caminho', 'faz', 'quando', 'cuidado'))}
    codigo = ler_codigo(Path(args.raiz).resolve(), sorted(inv.get('arquivos') or {}))
    # `inv`, `afirmacoes`, `narrativa`, `respostas`, `anterior` e `destino` são as variáveis
    # que o main já monta hoje (render.py:259-312); só a chamada de `construir` muda
    destino.write_text(construir(inv, afirmacoes, narrativa, args.estilo, respostas,
                                 anterior, explicacoes, codigo), encoding='utf-8')
```

`_ler_interpretacao` passa a devolver também o dicionário TOML lido (`dados_toml`). Ajuste o
`return` e quem a chama. O PDF continua como está: o `@media print` do `painel.css` (Task 11)
força o tema claro e esconde o painel lateral e o modal. Os blocos de `page.py` que usam o
`<section class="sec">` precisam de `id`. Os existentes que entram no topo recebem `id`:
`o-que-e`, `percurso`, `orientacoes`, `como-rodar`, `perguntas`.

- [x] **Step 5: `style.css` com os dois temas**

Hoje `.escuro` não é só um bloco de tokens: são 44 seletores `.escuro <x>` com estrutura e cor
fixa. Sem a classe no `body`, tudo isso some. O trabalho tem três passos:

1. **Estrutura sai do tema.** Em cada regra `.escuro <x> { … }`, tire o prefixo `.escuro ` e
   mantenha a regra (fica valendo para os dois temas). Onde ela tem cor fixa, troque pelo token:
   - `#b9bbc1` → `var(--texto2)`;
   - outros hex → o token mais próximo (`--tinta`, `--fraco`, `--fio`, `--acento`).

   O bloco `.escuro { … }` vira `body { … }`, só com o que não é cor: fonte, tamanho,
   line-height e padding, mais `background: var(--papel); color: var(--tinta);`.
2. **Cores por tema.** Dois blocos de tokens, com os valores do mockup
   (`~/.cache/sw-codebase-guide/mockup-painel/index.html:66-80`):

```css
[data-tema="claro"] {
  --papel: #f6f6f3; --campo: #ffffff; --tinta: #17171a; --fraco: #5f6168; --fio: #e3e3e5;
  --texto2: #3d3f45; --acento: #15803d; --alerta: #b45309; --vazio: #efefec;
  --c-entrada: #2a5f86; --c-meio: #9a9ca3; --c-coracao: #15803d; --c-fora: #c4c5ca;
  --mono: 'JetBrains Mono', ui-monospace, monospace;
}
[data-tema="escuro"] {
  --papel: #0a0a0c; --campo: #131316; --tinta: #e8e8ea; --fraco: #8b8d94; --fio: #26262c;
  --texto2: #b9bbc1; --acento: #4ade80; --alerta: #f0a868; --vazio: #19191d;
  --c-entrada: #7fb6e0; --c-meio: #6b6d75; --c-coracao: #4ade80; --c-fora: #3a3a41;
  --mono: 'JetBrains Mono', ui-monospace, monospace;
}
```

   (`--c-fora` não existe no mockup: é o cinza mais fraco de cada tema, para as pastas fora do
   grafo.)
3. **Brutalista sai.** Apague o bloco `.brutalista` (linha 182 em diante) e qualquer seletor que
   cite `brutalista`. A largura da casca vai para 1680px: em `.doc`, `max-width: 1180px` vira
   `max-width: 1680px`.

Confira com `grep -c '\.escuro\|brutalista' assets/style.css` → esperado `0`.

- [x] **Step 6: rodar os testes da área**

Rode: `$PY -m pytest tests/test_render.py tests/test_parity.py tests/test_portrait.py tests/test_mentiras_medidas.py -q`
Esperado: os testes novos passam, e o `test_parity` volta a ficar verde. Testes que procuravam um
bloco antigo no topo agora o acham dentro de `<details class="tecnico">`: se a busca for por
texto, continua passando. Se for por posição, ajuste e registre.

---

### Task 11: `painel.js` e `painel.css` — painel lateral, modal, setas, tema e exportar

**Arquivos:**
- Criar: `assets/painel.js`
- Criar: `assets/painel.css`
- Teste: `tests/test_render.py` (sintaxe do JS) e conferência no navegador

**Depende de:** Task 10

O que portar de `~/.cache/sw-codebase-guide/mockup-painel/conteudo.js`, lendo os dados de
`JSON.parse(document.getElementById('dados-painel').textContent)` em vez de `window.DADOS`:

| Função do mockup | No `painel.js` | Adaptação |
|---|---|---|
| `abrir`, `fechar`, histórico, Esc, Enter | igual | sempre `.gaveta.larga`, sem `.lado` |
| `corpo`, `visaoCamada`, `cartaoArq`, `painelLig`, `barras`, `listaArq`, filtro | igual | `cam` = `D.camadas`; tipo do arquivo = `D.arquivos[f].tipo` |
| `visaoArquivo`, `miniMapa`, `descArquivo` | igual | o texto vem de `D.explicacoes[f]`; sem ela, do `doc` ou da frase calculada, rotulada "calculado" |
| `diagrama` (setas) | igual | por `[data-diag][data-app]`: 8 ligações mais fortes da aplicação, 3 colunas (entrada, meio, coração), só para frente, número na saída |
| `realcar`, `abrirCodigo`, `irLinha`, `fecharCodigo`, Copiar | igual | lê `codigo-json` no primeiro clique; aviso "N valores escondidos" de `escondidos` |
| botão tema | novo seletor | alterna `document.body.dataset.tema` entre `claro` e `escuro` |
| Exportar | igual | PDF = `window.print()`; PNG e SVG do primeiro `[data-diag] svg` (serializar o SVG; PNG via `<canvas>`) |
| Abrir no editor | novo | `vscode://file/` + raiz calculada de `location.pathname` (sobe `docs/project/`) + caminho + `:linha`; o botão só aparece em `file:` |

Mapeamento dos dados do mockup para o `dados-painel`:

| Mockup | `painel.js` |
|---|---|
| `D.arq[f][0]` (camada do arquivo) | `D.camada_de[f]` |
| `D.arq[f][2]` (mudanças) | `D.mudancas[f]` (ausente = não mostra) |
| `D.arq` como lista de arquivos | `Object.keys(D.camada_de)` |
| `D.info[f]` (tipo, métodos, doc) | `D.arquivos[f]` |
| `D.cam` | `D.camadas` |

O `<svg>` do `diagrama` sai **sem** `xmlns="http://www.w3.org/2000/svg"` (`conteudo.js:132`): SVG
inline em HTML não precisa dele, e o teste `test_html_e_self_contained` proíbe `http://` no
arquivo. O Exportar SVG usa `new XMLSerializer().serializeToString(svg)`, que acrescenta o
`xmlns` sozinho no arquivo baixado.

Tire do port tudo o que é texto do projeto do mockup: `DESC_ARQ`, `EXPL_CAMADA`, `PADROES`,
`oQueE`, `percurso`, `mexer`, `rodar`, `abertas` e `nm` com o nome real de pasta.

```js
// assets/painel.js — esqueleto obrigatório (o resto é o port da tabela acima)
(() => {
  const D = JSON.parse(document.getElementById('dados-painel').textContent);
  let CODIGO = null;
  const codigo = () => CODIGO || (CODIGO = JSON.parse(document.getElementById('codigo-json').textContent));
  const raizEditor = () => {
    if (location.protocol !== 'file:') return null;
    const p = decodeURIComponent(location.pathname).replace(/\/docs\/project\/[^/]*$/, '');
    return p === decodeURIComponent(location.pathname) ? null : p;
  };
  const linkEditor = (f, linha) => { const r = raizEditor(); return r ? `vscode://file${r}/${f}:${linha || 1}` : null; };
  // ... port: abrir/fechar/corpo/visaoCamada/visaoArquivo/diagrama/abrirCodigo/exportar/tema/filtro
  document.querySelectorAll('[data-diag]').forEach(el => { el.innerHTML = diagrama(el.dataset.app); });
})();
```

```css
/* assets/painel.css — além do port de conteudo.css (seletores .v1 viram globais): */
@media print {
  body { --papel: #fff; }
  .gaveta, .modal-fundo, .sumario, .acoes, .exportar { display: none !important; }
  details.tecnico { display: block; } details.tecnico > summary { display: none; }
  .casca { display: block; }
}
```

- [x] **Step 1: teste de sintaxe do JS e do PDF sem painel lateral nem modal**

```python
# fim de tests/test_render.py
import re as _re
import shutil as _shutil


def test_pdf_esconde_painel_lateral_e_modal():
    # Arrange
    css = (RAIZ_SKILL / 'assets' / 'painel.css').read_text()
    # Act
    impressao = ''.join(_re.findall(r'@media print\s*\{(.*?)\n\}', css, _re.S))
    # Assert
    assert '.gaveta' in impressao and '.modal-fundo' in impressao
    assert 'display: none' in impressao


def test_painel_js_tem_sintaxe_valida():
    # Arrange
    node = _shutil.which('node')
    if not node:
        import pytest
        pytest.skip('node não instalado')
    js = (RAIZ_SKILL / 'assets' / 'painel.js').read_text()
    # Act
    r = subprocess.run([node, '-e', 'new Function(require("fs").readFileSync(0, "utf8"))'],
                       input=js, capture_output=True, text=True)
    # Assert
    assert r.returncode == 0, r.stderr
```

- [x] **Step 2: portar `painel.js` e `painel.css` pela tabela acima**

O port vem de `conteudo.js` e `conteudo.css`, com as adaptações da tabela. Ao terminar, rode o
detector do mockup sobre um `readme.html` gerado:
`python3 ~/.claude/skills/sw-frontend-mockup-preview/scripts/detectar.py <saida>/readme.html`
Esperado: nenhuma falha (aviso de três colunas iguais nos números é aceitável).

- [x] **Step 3: rodar o teste de sintaxe e os da área**

Rode: `$PY -m pytest tests/test_render.py -q`
Esperado: PASSA (inclusive `test_html_e_self_contained`)

- [x] **Step 4: conferir no navegador, com a fixture `polyglot_with_code`**

Gere o painel (`scan.py`, `build.py`, `render.py --raiz <fixture>`) num diretório de saída fora
do git. Abra com o Playwright numa janela de 1440×900 (viewport igual à janela) e confira:
- clicar numa pasta abre o painel largo, com as abas Ligações e Arquivos, e o filtro funciona;
- clicar num número da matriz abre a ligação;
- clicar num arquivo mostra "O que faz" / "Quando entra em ação" / "Cuidado ao mexer";
- "Ver código" abre o modal, e clicar num método pula para a linha;
- o tema troca nos dois sentidos, e o padrão é claro;
- Exportar → SVG baixa um `.svg` que abre;
- o console não tem erro.

Apague `.playwright-mcp/` se ele aparecer no repositório.

---

### Task 12: SKILL.md enxuto, medição real, publicação

**Arquivos:**
- Alterar: `SKILL.md` (de 583 para cerca de 250 linhas)
- Criar: `references/inventario.md` e `references/por-que-assim.md`
- Alterar: `tests/test_skill_md.py:91-160` (os testes que conferem a lista de chaves e os numerais passam a ler `references/inventario.md`)

**Depende de:** Tasks 1 a 11

- [x] **Step 1: enxugar o SKILL.md**

O que muda:
- **Detalhe por chave do inventário:** vai, inteiro, para `references/inventario.md`. Inclui as
  chaves novas `arquivos` e `estrutura`, com os campos do contrato da Task 6.
- **Medições e histórico** ("medido em…", "a versão anterior…"): vão para
  `references/por-que-assim.md`.

O que o SKILL.md mantém:
- o fluxo: scan → interpretação → check → build → render;
- as regras de segurança;
- as partes do agente, com a tabela `[[arquivo]]` e a parte `padroes`;
- o "Falta escrever";
- `--estilo claro|escuro` e `--raiz`.

Também atualiza as menções a `escuro`/`brutalista` (hoje nas linhas 39, 490 e 508) e aponta
para as duas references.

```python
# tests/test_skill_md.py — nos testes das linhas 91-160, troque a leitura do SKILL.md por:
TEXTO_INVENTARIO = (RAIZ / 'references' / 'inventario.md').read_text()
```

(Use o nome da constante de raiz que o arquivo já define. Conserte os numerais: as conferências
do `review.py` passaram de 7 para 8.)

Rode: `$PY -m pytest tests/test_skill_md.py -q` — esperado: PASSA

- [x] **Step 2: medição real nos projetos A e B (saída fora do git)**

```bash
for p in A B; do
  O=<scratchpad>/cbg/real-$p
  python3 scripts/scan.py --projeto /var/www/<projeto-$p> --out $O
  python3 scripts/build.py --dir $O && python3 scripts/render.py --dir $O --raiz /var/www/<projeto-$p>
done
```

Confira no projeto A:
- `Empresa.php` tem aresta `mesmo_namespace` para `Cliente.php`;
- com a interpretação vazia, as 4 seções de fatos aparecem;
- o modal de um arquivo com token mostra o valor escondido.

Suposição 2, explicação pelo agente: escreva as `[[arquivo]]` de uma pasta de cerca de 30
arquivos do projeto A, meça o tempo e projete para o total. Se a projeção passar de 15 min,
registre e leve ao usuário a troca para "centrais pelo agente".

- [x] **Step 3: screenshot das setas (restrição 5)**

Abra os dois `readme.html` com o Playwright (1440×900) e tire o screenshot da seção
`#conexoes`. Esperado: nenhuma seta cruza uma caixa e nenhum número fica sobreposto. Se falhar,
corrija o `diagrama` do `painel.js` e repita só este step.

- [x] **Step 4: suíte completa (uma vez)**

Rode: `$PY -m pytest -q`
Esperado: todos verdes, com cerca de 527 testes mais os novos.

- [ ] **Step 5: publicar (só com o "sim" do usuário, no checkpoint)**

```bash
cd /var/www/ai-marketplace
make sync SKILL=sw-codebase-guide BUMP=minor   # 0.16.0 → 0.17.0
# CHANGELOG.md: entrada da v0.17.0 em "Não publicado"
make check
git diff --cached | grep -nE "/(home|Users)/|<scratchpad>|<e-mail pessoal>" || echo limpo
```

Nenhum `readme.html`, `inventory.json` ou mockup entra no commit (são dados de projeto real).

---

## Ajustes durante a execução

- **2026-12-12** — Base da revisão final: 9a8929ed1af02c6bd791f8c34b711faa6e856e7f (repo); a skill vive fora do git, então a base do diff é a cópia da v0.16.0 em `<scratchpad>/cbg/skill-antes` (= `plugins/sw-codebase-guide/skills/sw-codebase-guide` no repo).
- **2026-12-12** — Task 1 (spike): a regra do spec falhou em 5 de 8 aplicações, por dois motivos:
  1. um `app/` com uma subpasta só não abria (51% numa camada);
  2. um frontend com muitas pastinhas de componente dava de 21 a 28 camadas.

  Dois ajustes na regra, já levados à Task 6:
  - corrente de pasta única desce sem gastar nível;
  - subpasta aberta com menos de 3 arquivos junta em `<pasta>/(outros)`.

  Com eles, as 8 passam, entre 14 e 20 camadas, com a maior entre 14% e 30%. Aplicação com
  menos de 30 arquivos fica fora do critério (uma pasta de infra com 5 arquivos dava 60% em 2
  camadas, o que é correto).
- **2026-12-12** — Task 2: a fórmula da taxa e os testes entraram juntos (sem o passo vermelho, porque a troca das 4 cópias não muda número nenhum hoje). Também entrou `from lib.resolution import taxa` no `questions.py`, que não tinha import nenhum.
- **2026-12-12** — Task 3: a deduplicação ficou num conjunto `feitos` por arquivo, e não em `arestas[inicio:]`. Os nomes importados por `use` já saem em `implicitos`, e as arestas de `use` resolvidas por `base_provada` só entram depois do laço, então comparar com `arestas[inicio:]` não acharia todas.
- **2026-12-12** — Task 4: `agendado` entrou também na lista de tipos da superfície do `guide.md` (`build.py:902`). Sem isso, o tipo novo existia no inventário mas não aparecia no relatório técnico.
- **2026-12-12** — Task 5: o tipo `validador` virou `middleware`. O nome vinha do projeto A, onde todo middleware valida; em outro projeto, middleware é filtro HTTP, e o rótulo mentiria.
- **2026-12-12** — Task 6: `tipo:config` não entra em `padroes` (constante `SEM_PADRAO`), porque "6 arquivos de config" não é padrão de código. Medição real, com o scan em 0,6 s:
  - projeto A: 20 camadas e 37 arestas `mesmo_namespace` (entre elas `Empresa.php` → `Cliente.php`); `scheduler` é entrada com 10 agendados; 4 corações (Helpers, Models, Enums, Rules e Services, todos acima de 15%); 15 padrões;
  - projeto B: backend com 16 camadas, frontend com 18 e website com 14. No frontend, `src/views` sai como "meio", porque só o router a importa: é verdade no grafo, e o agente pode explicar isso na nota do `mapa`.
- **2026-12-12** — Task 8: dois testes mudaram de expectativa por decisão do spec, não por afrouxamento:
  - `test_as_quatro_partes_aparecem_na_ordem`: a ordem passou a ser o que é → onde ficam as coisas → percurso → para mexer. A organização vem antes do percurso, como o spec pede.
  - `test_a_parte_nao_escrita_aparece_nos_dois_ou_em_nenhum`: o `mapa` é opcional, então, não escrito, ele precisa sumir dos dois documentos. As partes obrigatórias que faltam continuam aparecendo nos dois, em "Falta escrever".

  Suíte com 551 verdes e 4 vermelhos, os esperados: a asserção do HTML no parity, que a Task 10 resolve, e 3 de `test_skill_md`, que a Task 12 resolve.
- **2026-12-12** — Task 10: o `style.css` virou estrutura comum + tokens em `[data-tema="claro"]` e `[data-tema="escuro"]` (o brutalista saiu, como o spec pede); tokens novos `--tinta2`, `--texto2`, `--vazio`, `--alerta-fio`, `--lacuna-*`, `--c-*`, `--mono`. `bloco_mapa` apagado (a nota do mapa mora em `bloco_organizacao`) e os gêmeos declarados em `test_parity`. `--raiz` do render tem padrão `.`.
- **2026-12-12** — Task 11: `.selo` e `.barras` do mockup colidiam com o `style.css`; no painel viraram `.pilula` e `.bar`. `dados-painel` ganhou `por_app` (camadas e ligações de cada aplicação) para o desenho por aplicação. A matriz mostra só linha que usa e coluna usada, com a cor pela força. As duas bordas laterais coloridas antigas do `style.css` (`.recorte`, `.bloco blockquote`) viraram fundo tingido, porque o detector as reprovava. A fixture `polyglot_with_code` não tem ligação entre camadas; a conferência no navegador foi feita no projeto A real (saída no scratchpad): pasta, filtro, ligação, arquivo, modal com salto de linha, tema nos dois sentidos e Exportar SVG ok; console sem erro além do favicon do servidor de teste.
- **2026-12-12** — Task 12, Step 1: SKILL.md de 583 para 289 linhas; detalhe por chave em `references/inventario.md` (agora **vinte** chaves, com `arquivos` e `estrutura`), medições em `references/por-que-assim.md`; os dois testes de lista e numeral de chaves passam a ler `references/inventario.md`.
- **2026-12-12** — Task 12, Step 2: no projeto A, `Empresa.php → Cliente.php` sai como `mesmo_namespace`, as 4 seções de fatos aparecem com interpretação vazia e um arquivo de token tem 1 valor escondido (17 valores em 11 arquivos). Projeto B: 3 aplicações (16, 18 e 14 camadas), scan+build 6,9 s, render 1,7 s, HTML de 5,4 MB. **Suposição 2 derrubada:** explicar 26 arquivos levou 78 s (~3 s cada), projeção de 18 min no A e 31 min no B. O dono escolheu "centrais pelo agente": nova chave `estrutura.explicar` (fichas, perigo, exemplos de padrão e até 3 portas de entrada por pasta; 52 arquivos no A, 47 no B) e o `check.py` só cobra esses.
- **2026-12-12** — Task 12, Step 3: a medição automática dos SVGs (bounding box) achou números sobrepostos nos 3 desenhos do projeto B (o rótulo tinha 14 px de passo e ~15 px de altura). Passo para 18 px; depois disso, 0 número sobre número, 0 número sobre caixa e 0 seta cruzando caixa nos 4 desenhos dos dois projetos.
- **2026-12-12** — Task 12, Step 4: suíte completa, 561 testes verdes.
- **2026-12-12** — Juiz e code review final: 13 achados, o dono mandou corrigir todos. (1) a máscara de código deixava passar `define('DB_PASSWORD', 'x')`, `$cfg['password'] = 'x'`, `env('K', 'x')`, `K: str = "x"` e `getenv("K", "x")`: virou duas formas explícitas (nome + atribuição + literal; constante MAIÚSCULA + vírgula + literal), com teste parametrizado e teste de que mensagem de erro e argumento de chamada continuam legíveis; (2) o PDF saía escuro com o tema escuro: o `render.py --pdf` imprime uma versão própria (clara, anexo aberto, sem código) e o `@media print` usa `body[data-tema]`, com todos os tokens; (3) o anexo sumia do PDF: o `<details>` sai aberto na versão de impressão e o `beforeprint` abre no navegador; (4) "Ninguém importa estas pastas" era falso para controllers importados por rotas: a frase sai pelo número; (5) o exemplo de `[[arquivo]]` da SKILL.md vinha de um projeto real: trocado por um fictício; (6) textos de `inventario.md` (nove números, `mesmo_namespace`, `agendado`); (7) a matriz fica com as 12 pastas mais ligadas e diz quais ficaram de fora, o `readme.md` leva a tabela inteira; (8) `fora_de_aplicacao` aparece em "Como está organizado"; (9) testes da corrente de pasta única, do `(outros)` e dos padrões estático, prefixo e config; (10) Exportar baixa um desenho por aplicação; (11) `render.py` avisa quando nenhum código foi lido; (12) o comentário de classe passa por `redigir`; (13) docstrings. Suíte: 580 verdes. Conferido no projeto A: painel escuro, PDF claro (brilho 248/255) com o anexo, 17 valores mascarados no código embutido.
