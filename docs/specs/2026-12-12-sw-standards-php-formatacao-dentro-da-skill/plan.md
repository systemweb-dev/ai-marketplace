# Plano de implementação — sw-standards-php: formatação dentro da skill

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** a skill formata o PHP com o php-cs-fixer do cache da máquina e a config dela, e o projeto deixa de
receber `.php-cs-fixer.dist.php`, `tools/php-cs-fixer/` e o fixer no `require-dev`.

**Arquitetura:** um script novo, `scripts/formatar.sh`, roda o fixer de `~/.cache/sw-standards-php/php-cs-fixer` com
`--config` apontando para `assets/php-cs-fixer/config.php` e `--using-cache=no`. A config acha os fixers pela pasta
dela e os arquivos pelo diretório atual. O `SKILL.md`, a etapa 0 e as regras trocam `vendor/bin/php-cs-fixer` pelo
script, e o projeto de teste perde a formatação copiada.

**Stack:** bash, PHP 8.4 da máquina, php-cs-fixer 3.95 (cache via composer), python 3 para o `checar_regras.py`.

**Onde mexer:** a skill de desenvolvimento, `~/.claude/skills/sw-standards-php` (`$SKILL` abaixo). Os caminhos das
tasks são relativos a ela. O repositório só recebe a skill no `make sync` do fim.

**Testes:** a skill não tem pytest; os testes dela são `tests/testar_fixer.sh` (fixtures antes/depois,
idempotência e, novo, "não suja o projeto" e "sem fixer sai com 3") e `tests/checar_regras.py --estilo` (os
exemplos das regras continuam no estilo). Os dois passam hoje: `fixer ok` e `25 regras, 0 problema(s)`.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Nada de formatação no projeto | Task 6, step 3 (fixture sem config, `tools/`, fixer no `require-dev` e no `.gitignore`) |
| Mesmo estilo de antes | Task 2, step 4 e Task 3, step 3 (`testar_fixer.sh` e `checar_regras.py --estilo` verdes, fixtures sem mudança) |
| Rodar não suja o projeto | Task 2, step 1 (teste "formatar não deixa arquivo") e Task 1, step 3 |
| Nenhuma referência sobrando | Task 7, step 1 (grep) |
| Projeto migrado não vira violação | Task 7, step 2 (`formatar.sh --conferir` no fixture sem config sai 0) e Task 5, step 2 (regra `estilo` sem a violação por falta de arquivo) |

**Risco primeiro:** a Task 1 é o spike da suposição de risco alto do spec (config fora da raiz, `Finder` em
`getcwd()`, arquivos na linha de comando). Se ela falhar, o plano muda: o `formatar.sh` passa a montar a lista de
arquivos com `find` e a passá-los sempre na linha de comando.

---

### Task 1: spike, a config da skill roda fora do projeto

**Arquivos:**
- Criar: `assets/php-cs-fixer/config.php`

**Depende de:** nada

**Contrato que esta task publica:** `assets/php-cs-fixer/config.php`, a config que acha os fixers por `__DIR__` e os
arquivos por `getcwd()`. Fica como produção se o spike passar.

- [x] **Step 1: escrever a config**

```php
<?php

// Config da skill: o projeto não guarda cópia. Os fixers vêm desta pasta; os arquivos, do diretório de onde o
// formatar.sh roda, que é a raiz do projeto.
require_once __DIR__ . '/Fixers.php';

$finder = PhpCsFixer\Finder::create()
    ->in(getcwd())
    ->exclude(['vendor', 'node_modules', 'storage', 'tools'])
    ->name('*.php');

return (new PhpCsFixer\Config())
    ->registerCustomFixers(Systemweb\CsFixer\Fixers::all())
    ->setLineEnding("\n")
    ->setIndent('    ')
    ->setRules([
        '@PSR12' => true,
        'control_structure_braces' => true,
        'single_line_empty_body' => true,
        'blank_line_before_statement' => ['statements' => ['if', 'foreach', 'for', 'while', 'switch', 'try', 'return']],
        'Systemweb/no_space_after_control_keyword' => true,
        'Systemweb/no_space_before_control_brace' => true,
        'Systemweb/blank_line_after_block' => true,
    ])
    ->setFinder($finder);
```

- [x] **Step 2: listar o que o fixer pega, rodando de dentro do fixture**

```bash
cd $SKILL/tests/fixture
F=~/.cache/sw-standards-php/php-cs-fixer/vendor/bin/php-cs-fixer
$F list-files --config=$SKILL/assets/php-cs-fixer/config.php | sort > /tmp/sw-lista.txt
grep -c . /tmp/sw-lista.txt; grep -E '^\./(vendor|tools|node_modules|storage)/' /tmp/sw-lista.txt | head
find . -name '*.php' -not -path './vendor/*' -not -path './tools/*' -not -path './node_modules/*' -not -path './storage/*' | sort | diff - /tmp/sw-lista.txt && echo "lista igual"
```

Deu certo se: o `grep` de pastas excluídas não imprime nada e sai `lista igual` (a lista do fixer tem o mesmo
formato `./caminho` do `find`; se o formato vier diferente, normalize antes de comparar).

- [x] **Step 3: arquivos na linha de comando, sem sujar o projeto**

```bash
cd $SKILL/tests/fixture
antes=$(ls -A | sort)
$F fix --dry-run --diff --config=$SKILL/assets/php-cs-fixer/config.php --using-cache=no -v app/LogicApp/Helpers/Money.php 2>&1 | tail -5
depois=$(ls -A | sort)
[ "$antes" = "$depois" ] && echo "nada novo no projeto"
```

Deu certo se: a saída só cita `app/LogicApp/Helpers/Money.php` (o fixer não varre o resto) e aparece `nada novo no
projeto`.

- [x] **Step 4: registrar a resposta**

Acrescente em "Ajustes durante a execução" deste plano uma linha com o resultado dos steps 2 e 3. Falhou: aplique a
saída descrita em "Risco primeiro" e ajuste a Task 2 antes de seguir.

### Task 2: `scripts/formatar.sh` e o teste que passa por ele

**Arquivos:**
- Criar: `scripts/formatar.sh`
- Alterar: `tests/testar_fixer.sh`

**Depende de:** Task 1

**Contrato que esta task publica:** `bash $SKILL/scripts/formatar.sh [--conferir] [arquivos...]` (sem arquivos,
formata o diretório atual); `bash $SKILL/scripts/formatar.sh --instalar`. Saída: `0` ok, `8` há o que formatar (só
com `--conferir`), `3` fixer fora do cache, `4` falta PHP ou composer. `SW_FIXER_CACHE` troca a pasta do cache (o
teste usa para simular "sem fixer").

- [x] **Step 1: escrever o teste novo (substitui o arquivo inteiro)**

```bash
#!/usr/bin/env bash
# Testa o fixer da systemweb pelo formatar.sh: as fixtures (antes/depois), a idempotência, que rodar não deixa
# arquivo nenhum no projeto e que, sem o fixer no cache, ele sai com 3. Com arquivos como argumento, mostra o diff
# deles e sai diferente de 0 quando algum está fora do estilo (o checar_regras.py usa esse modo).
set -euo pipefail
SKILL="$(cd "$(dirname "$0")/.." && pwd)"
FORMATAR="$SKILL/scripts/formatar.sh"
rc=0; bash "$FORMATAR" --conferir /dev/null >/dev/null 2>&1 || rc=$?
if [ "$rc" -eq 3 ]; then bash "$FORMATAR" --instalar; fi
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
mkdir -p "$WORK/src"
if [ "$#" -gt 0 ]; then
    # prefixo numérico: dois arquivos com o mesmo nome (Rotas.php de temas diferentes) não se sobrescrevem
    i=0
    for f in "$@"; do i=$((i + 1)); cp "$f" "$WORK/src/$i-$(basename "$f")"; done
    (cd "$WORK" && bash "$FORMATAR" --conferir 2>/dev/null)
    exit $?
fi
for entrada in "$SKILL"/assets/php-cs-fixer/fixtures/*.in.php; do
    nome="$(basename "$entrada" .in.php)"
    cp "$entrada" "$WORK/src/$nome.php"
done
falhas=0
antes="$(cd "$WORK" && find . | sort)"
(cd "$WORK" && bash "$FORMATAR" -q)
depois="$(cd "$WORK" && find . | sort)"
if [ "$antes" != "$depois" ]; then
    echo "FALHOU: o formatar.sh deixou arquivo no projeto"; diff <(echo "$antes") <(echo "$depois") || true
    falhas=$((falhas + 1))
fi
for entrada in "$SKILL"/assets/php-cs-fixer/fixtures/*.in.php; do
    nome="$(basename "$entrada" .in.php)"
    if ! diff -u "$SKILL/assets/php-cs-fixer/fixtures/$nome.out.php" "$WORK/src/$nome.php"; then
        echo "FALHOU: $nome"; falhas=$((falhas + 1))
    fi
done
if ! (cd "$WORK" && bash "$FORMATAR" --conferir -q); then
    echo "FALHOU: segunda rodada mudou arquivos (não é idempotente)"; falhas=$((falhas + 1))
fi
rc=0; (cd "$WORK" && SW_FIXER_CACHE="$WORK/sem-fixer" bash "$FORMATAR" -q >/dev/null 2>&1) || rc=$?
if [ "$rc" -ne 3 ]; then echo "FALHOU: sem fixer no cache, saiu com $rc em vez de 3"; falhas=$((falhas + 1)); fi
[ "$falhas" -eq 0 ] && echo "fixer ok" || { echo "$falhas falha(s)"; exit 1; }
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `bash $SKILL/tests/testar_fixer.sh`
Esperado: FALHA com `No such file or directory` para `scripts/formatar.sh`.

- [x] **Step 3: escrever o script**

```bash
#!/usr/bin/env bash
# Formata PHP no estilo da systemweb com o php-cs-fixer do cache da máquina e a config da skill.
# Roda da raiz do projeto. Nada de formatação fica no projeto: a config vem da skill e o cache do fixer é desligado.
#   formatar.sh [arquivos]             formata (sem arquivos: o projeto inteiro)
#   formatar.sh --conferir [arquivos]  só mostra o diff; sai 8 quando há o que formatar
#   formatar.sh --instalar             instala o fixer no cache (só com a aprovação do usuário)
# Saída: 0 ok · 8 há o que formatar · 3 fixer fora do cache · 4 falta PHP ou composer.
set -uo pipefail
SKILL="$(cd "$(dirname "$0")/.." && pwd)"
CACHE="${SW_FIXER_CACHE:-${XDG_CACHE_HOME:-$HOME/.cache}/sw-standards-php/php-cs-fixer}"
FIXER="$CACHE/vendor/bin/php-cs-fixer"
CONFIG="$SKILL/assets/php-cs-fixer/config.php"

if [ "${1:-}" = "--instalar" ]; then
    command -v php >/dev/null || { echo "falta o PHP na máquina"; exit 4; }
    command -v composer >/dev/null || { echo "falta o composer na máquina"; exit 4; }
    mkdir -p "$CACHE" && cd "$CACHE" || exit 4
    [ -f composer.json ] || composer init -n --name=sw/fixer-cache >/dev/null
    composer require -n --dev -q "friendsofphp/php-cs-fixer:^3.95" && echo "fixer instalado em $CACHE"
    exit $?
fi

if [ ! -x "$FIXER" ]; then
    echo "fixer não instalado: rode formatar.sh --instalar, com a aprovação do usuário"
    exit 3
fi

modo=(fix)
if [ "${1:-}" = "--conferir" ]; then
    shift
    modo=(fix --dry-run --diff)
fi
exec "$FIXER" "${modo[@]}" --config="$CONFIG" --using-cache=no "$@"
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `bash $SKILL/tests/testar_fixer.sh`
Esperado: `fixer ok`.

### Task 3: tirar a config antiga do `assets/`

**Arquivos:**
- Apagar: `assets/php-cs-fixer/autoload.php`, `assets/php-cs-fixer/.php-cs-fixer.dist.php`
- Teste: `tests/checar_regras.py` (sem mudança; usa o `testar_fixer.sh` com arquivos)

**Depende de:** Task 2

- [x] **Step 1: apagar os dois arquivos**

```bash
rm $SKILL/assets/php-cs-fixer/autoload.php $SKILL/assets/php-cs-fixer/.php-cs-fixer.dist.php
ls -A $SKILL/assets/php-cs-fixer
```

Esperado: `config.php  Fixers.php  fixtures`.

- [x] **Step 2: rodar o teste do fixer**

Rode: `bash $SKILL/tests/testar_fixer.sh`
Esperado: `fixer ok`.

- [x] **Step 3: rodar o teste das regras**

Rode: `python3 $SKILL/tests/checar_regras.py --estilo`
Esperado: `25 regras, 0 problema(s)`.

### Task 4: `SKILL.md`

**Arquivos:**
- Alterar: `SKILL.md:39`, `SKILL.md:52-58` (seção 1), `SKILL.md:79-88`, `SKILL.md:125`, `SKILL.md:131-132`,
  `SKILL.md:150`, `SKILL.md:182`, `SKILL.md:214`

**Depende de:** Task 2

- [x] **Step 1: princípio (linha 39)**

```markdown
- **A IA julga e o fixer formata.** Não formate na mão o que o fixer faz; não peça ao fixer o que é julgamento. O
  fixer roda sempre pelo `scripts/formatar.sh` da skill, nunca por um `vendor/bin` do projeto.
```

- [x] **Step 2: seção 1, novo item depois de "Config"**

```markdown
- **Formatação antiga no projeto:** até a v0.2.0, a etapa 0 copiava a formatação para o projeto. Se existe
  `tools/php-cs-fixer/` ou um `.php-cs-fixer.dist.php` que faz `require` de `tools/php-cs-fixer/autoload.php`, mostre
  o que sai e pergunte (**Remover** · **Deixar**). Com **Remover**: `composer remove --dev friendsofphp/php-cs-fixer`,
  `rm -r .php-cs-fixer.dist.php tools/php-cs-fixer`, a linha `.php-cs-fixer.cache` sai do `.gitignore` e a linha
  "Formatar" do `AGENTS.md` vira "peça à skill `sw-standards-php`". Com **Deixar**: anote no `config.md` e não
  pergunte de novo. Config sem essa marca é do próprio projeto: não ofereça apagar; avise que a skill formata com
  a config dela.
```

- [x] **Step 3: modo escrever, passo 4 (linhas 79-88, troca o passo inteiro)**

````markdown
4. **Ao terminar, formate só os arquivos tocados** com o script da skill e confira que a segunda rodada não muda
   nada:

   ```bash
   bash $SKILL/scripts/formatar.sh <arquivos tocados>
   bash $SKILL/scripts/formatar.sh --conferir <arquivos tocados>
   ```

   O script roda o php-cs-fixer do cache da máquina com a config da skill e não grava nada no projeto além dos
   arquivos formatados. Saiu com `3`: o fixer não está no cache. Pergunte (**Instalar no cache** · **Seguir sem
   formatar**) e, com o sim, rode `bash $SKILL/scripts/formatar.sh --instalar` (cerca de 30 MB em
   `~/.cache/sw-standards-php/`, fora do projeto). Saiu com `4`: falta PHP ou composer na máquina; escreva no
   estilo da regra `estilo` e avise que não formatou.
````

- [x] **Step 4: auditoria e ciclo de correção (linhas 125, 131-132 e 150)**

Linha 125, só o trecho da lista:

```markdown
   (core ≥ 1.10, fixer no cache da máquina, banco `_test`, `tests/Support/`, tratador global de exceção, regras velhas,
```

Linhas 131-132, a frase do estilo:

```markdown
   exceções do `config.md`, porque o subagente que só recebe o caminho pode não ler e acusar a exceção. O estilo
   não tem subagente: sai do `bash $SKILL/scripts/formatar.sh --conferir`. Família que não se
```

Linha 150:

```markdown
   5. **formatar** os arquivos tocados (`bash $SKILL/scripts/formatar.sh <arquivos>`);
```

- [x] **Step 5: tabelas (linhas 182 e 214)**

Apague a linha 182 (`| .php-cs-fixer.dist.php e tools/php-cs-fixer/ | sim | ... |`). Linha 214:

```markdown
| [`estilo`](references/regras/estilo.md) | estilo da casa (`if(`, `){`) aplicado pela skill com o `scripts/formatar.sh` e o fixer próprio |
```

- [x] **Step 6: conferir**

```bash
grep -n "vendor/bin/php-cs-fixer\|tools/php-cs-fixer\|php-cs-fixer.dist" $SKILL/SKILL.md
```

Esperado: só as linhas do item "Formatação antiga no projeto" da seção 1.

### Task 5: etapa 0 e regras

**Arquivos:**
- Alterar: `references/etapa-0.md:44-66`, `references/regras/estilo.md:4-5`, `references/regras/estilo.md:16`,
  `references/regras/estilo.md:91-111`, `references/regras/projeto-e-config.md:106`,
  `references/regras/guard-clause-sem-else.md:8`, `references/subagentes.md:7`

**Depende de:** Task 2

- [x] **Step 1: etapa 0, passo 2 (linhas 44 até antes do `## 3.`, troca a seção inteira)**

````markdown
## 2. O fixer no cache da máquina

A formatação não entra no projeto: a skill roda o php-cs-fixer de um cache da máquina, com a config dela
(`scripts/formatar.sh`). Este passo só garante que ele está lá. Projeto que ainda tem a formatação copiada pela
v0.2.0 é tratado na seção 1 do `SKILL.md`.

```bash
bash $SKILL/scripts/formatar.sh --conferir > /dev/null; echo $?
```

- `0` (nada a mudar) ou `8` (há o que formatar): pronto. **Não rode o `formatar.sh` sem `--conferir` aqui.**
  Formatar o projeto é a etapa 1, num commit separado.
- `3`: o fixer não está no cache. Pergunte (`AskUserQuestion`: **Instalar no cache** · **Seguir sem formatar**) e,
  com o sim, rode `bash $SKILL/scripts/formatar.sh --instalar` (cerca de 30 MB em `~/.cache/sw-standards-php/`,
  fora do projeto).
- `4`: falta PHP ou composer na máquina. Diga qual e siga sem formatar.
- Outro código: erro de config. Leia a mensagem e conserte na skill, não no projeto.

O Pest continua como dependência de dev do projeto (passo 4). Pergunte por ele aqui:

> `AskUserQuestion`: "Posso instalar `pestphp/pest` como dependência de dev, se faltar?" Opções: **Instalar** ·
> **Não instalar**.

````

- [x] **Step 2: regra `estilo`**

Linhas 4-5:

```markdown
Todo PHP do projeto segue o estilo da systemweb, aplicado pela skill com o `scripts/formatar.sh`, que roda o
`php-cs-fixer` do cache da máquina com a config e os fixers próprios da skill. O projeto não guarda nenhum dos dois:
```

Linha 16:

```markdown
Ninguém formata à mão: a skill roda o `formatar.sh` nos arquivos tocados e confere o resultado.
```

Seções "Como reconhecer" e "Como corrigir" inteiras (linhas 91 até o fim do bloco `bash`):

````markdown
## Como reconhecer
- `bash $SKILL/scripts/formatar.sh --conferir` com saída diferente de vazia (código `8`).
- Pasta de PHP do projeto fora do `Finder` da config da skill (`assets/php-cs-fixer/config.php` pega tudo menos
  `vendor`, `node_modules`, `storage` e `tools`).
- O que o fixer não decide e a IA confere: `}else{` que sobrou (é regra do `guard-clause-sem-else.md`), arquivo
  PHP que o fixer não alcança (fora do `Finder` ou com outra extensão) e código entregue sem passar pelo
  `formatar.sh`.
- Não ter `.php-cs-fixer.dist.php` nem `tools/php-cs-fixer/` no projeto é o certo, não violação.

## Como corrigir
1. Garanta o fixer no cache da máquina: o `formatar.sh` não pode sair com `3` (passo 2 da etapa 0).
2. No modo escrever, rode o `formatar.sh` só nos arquivos tocados, ao terminar.
3. Na auditoria, a primeira etapa de correção é só o formatador no projeto inteiro, num commit separado, porque ele
   não muda comportamento.
4. Rode de novo com `--conferir`: a segunda rodada não pode mudar nada.
5. Revise o diff à procura do que o fixer não decide (o `else` que sobrou) e corrija pela regra certa.

```bash
bash $SKILL/scripts/formatar.sh app/LogicApp/Services/Billing/InvoiceTotalService.php
bash $SKILL/scripts/formatar.sh
bash $SKILL/scripts/formatar.sh --conferir
```
````

- [x] **Step 3: as outras três**

`references/regras/projeto-e-config.md:106` (molde do `AGENTS.md`):

```markdown
- Formatar: peça à skill `sw-standards-php` (o projeto não guarda o formatador)
```

`references/regras/guard-clause-sem-else.md:8`, a última frase:

```markdown
O fixer da skill ainda formata `}else{` para o raro caso que sobrar, mas sobrar é exceção, não estilo.
```

`references/subagentes.md:7`:

```markdown
O estilo não tem subagente: ele sai do `bash $SKILL/scripts/formatar.sh --conferir`
```

- [x] **Step 4: rodar o teste das regras**

Rode: `python3 $SKILL/tests/checar_regras.py --estilo`
Esperado: `25 regras, 0 problema(s)`.

### Task 6: projeto de teste sem a formatação copiada

**Arquivos:**
- Apagar: `tests/fixture/.php-cs-fixer.dist.php`, `tests/fixture/tools/`
- Alterar: `tests/fixture/composer.json:14`, `tests/fixture/.gitignore:7`, `tests/fixture/AGENTS.md:17`,
  `tests/GABARITO.md:7`

**Depende de:** Task 3

- [x] **Step 1: apagar a config e o `tools/`**

```bash
rm -r $SKILL/tests/fixture/.php-cs-fixer.dist.php $SKILL/tests/fixture/tools
```

- [x] **Step 2: textos do fixture e do gabarito**

`tests/fixture/composer.json`, o `require-dev` fica:

```json
    "require-dev": {
        "pestphp/pest": "^3.5"
    },
```

`tests/fixture/.gitignore`: apague a linha `.php-cs-fixer.cache`. `tests/fixture/AGENTS.md:17`:

```markdown
- Formatar: peça à skill `sw-standards-php` (o projeto não guarda o formatador)
```

`tests/GABARITO.md:7`, o trecho da lista:

```markdown
com a etapa 0 já feita (`tests/Support/`, tratador global, `AGENTS.md`, `docs/sw-standards/`). Tem três
```

- [x] **Step 3: conferir**

```bash
cd $SKILL/tests/fixture
ls -A | grep -E 'php-cs-fixer|^tools$'; grep -n 'php-cs-fixer' composer.json composer.lock .gitignore AGENTS.md
```

Esperado: nenhuma saída.

### Task 7: verificação final

**Arquivos:**
- Teste: `tests/testar_fixer.sh`, `tests/checar_regras.py`, `tests/fixture/`

**Depende de:** Tasks 4, 5 e 6

- [x] **Step 1: nenhuma referência sobrando**

```bash
grep -rn "vendor/bin/php-cs-fixer\|tools/php-cs-fixer\|php-cs-fixer.dist\|friendsofphp\|php-cs-fixer/autoload" $SKILL
```

Esperado: só o item "Formatação antiga no projeto" do `SKILL.md`, o `scripts/formatar.sh` (caminho do fixer no cache e o `--instalar`) e a linha da regra `estilo` que diz que não ter esses arquivos é o certo.

- [x] **Step 2: projeto migrado não vira violação**

```bash
cd $SKILL/tests/fixture && antes=$(ls -A | sort)
bash $SKILL/scripts/formatar.sh --conferir > /dev/null; echo "saída $?"
[ "$antes" = "$(ls -A | sort)" ] && echo "nada novo no projeto"
```

Esperado: `saída 0` (o fixture já está no estilo, sem config própria) e `nada novo no projeto`.

- [x] **Step 3: os dois testes da skill**

Rode: `bash $SKILL/tests/testar_fixer.sh && python3 $SKILL/tests/checar_regras.py --estilo`
Esperado: `fixer ok` e `25 regras, 0 problema(s)`.

- [x] **Step 4: publicar (só com aprovação)**

```bash
cd /var/www/ai-marketplace && make sync SKILL=sw-standards-php BUMP=minor
```

Entrada no `CHANGELOG.md` em "Não publicado / Alterado", `make check`, grep de dados sensíveis no staged, commit e
push só com o sim do dono.

## Ajustes durante a execução

- **2026-12-12** — Base da revisão final: 1643e492dc60e7e96d21fd049e1819e64a14fabb (skill local copiada antes de mudar).
- **2026-12-12** — Task 1 (spike) passou: rodando de dentro do fixture com a config da skill, o fixer lista os 84 PHP do projeto e nenhum de vendor/tools/node_modules/storage (a lista vem entre aspas simples; a única diferença para o find é o próprio `.php-cs-fixer.dist.php`, porque o Finder ignora arquivo oculto). Com um arquivo na linha de comando, varre só ele ("0 of 1 files") e nada novo aparece no projeto.
- **2026-12-12** — Task 7: o grep final também acha a linha da regra `estilo` que diz que não ter a config é o certo, e o caminho `$CACHE/vendor/bin/php-cs-fixer` do `formatar.sh`; os dois são esperados, e o step 1 foi ajustado.
- **2026-12-12** — Juiz e code review, 5 achados, todos corrigidos com teste:
  - o `4` de "falta PHP ou composer" colidia com o bit 4 do php-cs-fixer (arquivo com erro de sintaxe). Passou a
    `2`, e o script confere o PHP antes de rodar; sem PHP saía 127. O `--instalar` com falha do composer sai `1`,
    com mensagem;
  - o **Remover** da migração apagava a config do próprio projeto quando só o `tools/` tinha a marca. Agora a config
    sem a marca, o pacote e o `.gitignore` ficam;
  - a auditoria não tratava o fixer ausente depois da etapa 0 `feito` (cache limpo, outra máquina). Agora ela
    confere o `formatar.sh`, e **Seguir sem formatar** não bloqueia a correção;
  - a sonda do teste usa um `.php` vazio, em vez do `/dev/null`;
  - testes novos: sem PHP sai `2`, e arquivo com erro de sintaxe sai com o bit 4.
