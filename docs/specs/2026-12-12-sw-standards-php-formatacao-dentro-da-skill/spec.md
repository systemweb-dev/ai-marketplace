---
titulo: "sw-standards-php: formatação dentro da skill"
slug: 2026-12-12-sw-standards-php-formatacao-dentro-da-skill
criado: 2026-12-12
estado: concluido
---

# sw-standards-php: formatação dentro da skill

## Objetivo & outcome

O padrão de formatação mora na skill, não no projeto [usuário]. Depois da etapa 0, o projeto não tem
`.php-cs-fixer.dist.php`, `tools/php-cs-fixer/` nem `friendsofphp/php-cs-fixer` no `composer.json`, e o código
continua saindo no mesmo estilo de hoje (`if(`, `){`, linha em branco depois de bloco). A skill roda o
php-cs-fixer de um cache da máquina, com a config e os fixers dela.

## Contexto

- Hoje a etapa 0 instala o fixer como dependência de dev e copia a config e os fixers para o projeto
  [visto: plugins/sw-standards-php/skills/sw-standards-php/references/etapa-0.md:52]; o `SKILL.md` roda `vendor/bin/php-cs-fixer` no modo escrever, na
  varredura e no ciclo de correção [visto: plugins/sw-standards-php/skills/sw-standards-php/SKILL.md:82] [visto: plugins/sw-standards-php/skills/sw-standards-php/SKILL.md:132] [visto: plugins/sw-standards-php/skills/sw-standards-php/SKILL.md:150].
- O teste da skill já roda o fixer de fora do projeto: instala com composer em
  `~/.cache/sw-standards-php/php-cs-fixer`, versão `^3.95` [visto: plugins/sw-standards-php/skills/sw-standards-php/tests/testar_fixer.sh:7], e monta uma cópia
  da config numa pasta temporária [visto: plugins/sw-standards-php/skills/sw-standards-php/tests/testar_fixer.sh:15]. Nesta máquina ele está na 3.95.32.
- A config atual acha os arquivos e os fixers pelo `__DIR__` dela, que é a raiz do projeto
  [visto: plugins/sw-standards-php/skills/sw-standards-php/assets/php-cs-fixer/.php-cs-fixer.dist.php:3].

## Design

### `scripts/formatar.sh` (novo)

```bash
bash $SKILL/scripts/formatar.sh                       # projeto inteiro, a partir do diretório atual (etapa 1)
bash $SKILL/scripts/formatar.sh app/X.php app/Y.php   # só os arquivos tocados (modo escrever, ciclo de correção)
bash $SKILL/scripts/formatar.sh --conferir [arquivos] # só o diff, sem gravar (auditoria e segunda rodada)
```

- Procura o fixer em `${XDG_CACHE_HOME:-~/.cache}/sw-standards-php/php-cs-fixer/vendor/bin/php-cs-fixer`.
  Faltando, sai com código 3 e a mensagem "fixer não instalado"; **não instala sozinho**. A skill então pergunta
  (`AskUserQuestion`: **Instalar no cache** · **Seguir sem formatar**) e, com o sim, roda
  `formatar.sh --instalar`, que faz o `composer require --dev friendsofphp/php-cs-fixer:^3.95` no cache.
- Roda com `--config=$SKILL/assets/php-cs-fixer/config.php --using-cache=no`: nada é escrito no projeto, nem o
  `.php-cs-fixer.cache`.
- Códigos de saída repassados do fixer: `0` nada a mudar, `8` há o que formatar (no `--conferir`); `3` sem fixer;
  outro, erro de config.

### `assets/php-cs-fixer/config.php` (renomeado de `.php-cs-fixer.dist.php`)

Mesmas regras de hoje. Muda só de onde lê: os fixers vêm de `__DIR__ . '/Fixers.php'` (a pasta da skill) e o
`Finder` parte de `getcwd()` (a raiz do projeto), com os mesmos `exclude`. Com arquivos na linha de comando, o
fixer usa só eles. O `assets/php-cs-fixer/autoload.php` é apagado, e o `.php-cs-fixer.dist.php` do `assets/` vira
o `config.php` (não fica cópia com o nome antigo).

### Como se sabe que a formatação está pronta

Deixa de ser "o projeto tem a config": não ter config de formatação no projeto passa a ser o estado certo. A
formatação está pronta quando o `formatar.sh` não sai com `3` (fixer no cache da máquina), o que é da máquina, não
do projeto. Por isso:

- o modo escrever não pede mais a etapa 0 por falta de config [visto: plugins/sw-standards-php/skills/sw-standards-php/SKILL.md:86]; com saída `3`, pergunta
  **Instalar no cache** · **Seguir sem formatar** e segue;
- a etapa 0 tira o "fixer" da lista do que confere no projeto [visto: plugins/sw-standards-php/skills/sw-standards-php/SKILL.md:125];
- a regra `estilo` deixa de contar "projeto sem `.php-cs-fixer.dist.php` ou sem `tools/`" como violação
  [visto: plugins/sw-standards-php/skills/sw-standards-php/references/regras/estilo.md:93]; a violação passa a ser só o diff do `formatar.sh --conferir`.

### Onde a skill muda

| Arquivo | Antes | Depois |
|---|---|---|
| `SKILL.md` modo escrever (passo 4) | `vendor/bin/php-cs-fixer fix` nos tocados | `formatar.sh <tocados>` e `formatar.sh --conferir <tocados>` |
| `SKILL.md` varredura (passo 3) | estilo pelo `vendor/bin/php-cs-fixer --dry-run` | `formatar.sh --conferir` |
| `SKILL.md` ciclo de correção (5) | fixer nos tocados | `formatar.sh <tocados>` |
| `SKILL.md` tabela "o que a skill grava" | linha da config e do `tools/` | linha sai |
| `SKILL.md` modo escrever (passo 4, linhas 86-88) | sem config no projeto = pedir a etapa 0 | sem fixer no cache = **Instalar no cache** · **Seguir sem formatar** |
| `SKILL.md` auditoria (passo 2, linha 125) | etapa 0 inclui "fixer" | sai da lista |
| `SKILL.md` linha 182 (tabela "o que a skill grava") e 214 (resumo da regra `estilo`) | config e `tools/` no projeto | linha 182 sai; 214 diz "aplicado pela skill com o `formatar.sh`" |
| `references/etapa-0.md` passo 2 (linhas 44-66, inclusive a conferência da 65) | instala no projeto, copia e confere com `vendor/bin` | garante o fixer no cache e confere com `formatar.sh --conferir` (0 ou 8); o Pest continua no `require-dev` |
| `references/regras/estilo.md` (linhas 4-5, 16, 92-111) | "a etapa 0 instala", violação por falta de config, exemplos com `vendor/bin` | "a skill aplica com o `formatar.sh`", violação só pelo diff, exemplos com `formatar.sh` |
| `references/regras/projeto-e-config.md` (molde do `AGENTS.md`) | "Formatar: `vendor/bin/php-cs-fixer fix`" [visto: plugins/sw-standards-php/skills/sw-standards-php/references/regras/projeto-e-config.md:106] | "Formatar: peça à `sw-standards-php`" |
| `references/regras/guard-clause-sem-else.md`, `references/subagentes.md` | citam o fixer do projeto | citam o `formatar.sh` |
| `tests/testar_fixer.sh` | monta cópia da config | chama o `formatar.sh`; o modo com arquivos como argumento (diff), que o `checar_regras.py` usa, continua, por cima do `formatar.sh --conferir` |
| `tests/fixture` | config, `tools/`, php-cs-fixer no `composer.json` e no `composer.lock`, `.php-cs-fixer.cache` no `.gitignore` | perde todos; o `AGENTS.md` (linha 17) segue o molde novo |
| `tests/GABARITO.md` (linha 7) | "etapa 0 já feita (fixer, …)" | sem o fixer na lista |

### Projetos que já têm a versão antiga

O trecho mora no `SKILL.md`, seção 1 ("É um projeto do framework?"), porque vale para os dois modos; o
`etapa-0.md` só aponta para ele. Na próxima rodada, a skill acha `tools/php-cs-fixer/` ou um
`.php-cs-fixer.dist.php` que faz `require` de `tools/php-cs-fixer/autoload.php` (a marca da config da skill).
Config sem essa marca é do próprio projeto: a skill não oferece apagar, só avisa que usa a config dela. Com a
marca, mostra o que sai e pergunta (**Remover** · **Deixar**) [usuário]:

```bash
composer remove --dev friendsofphp/php-cs-fixer
rm -r .php-cs-fixer.dist.php tools/php-cs-fixer
```

mais a troca da linha "Formatar" no `AGENTS.md`. Com **Deixar**, a skill usa a config dela mesmo assim e não
pergunta de novo naquele projeto (anota no `docs/sw-standards/config.md`).

## Erro

- Sem PHP ou sem composer na máquina: `formatar.sh --instalar` sai com a mensagem do que falta; a skill escreve
  no estilo da regra `estilo` e avisa que não formatou.
- Config com erro (saída diferente de 0, 3 e 8): mostra a mensagem e para; não formata à mão.

## Testes

- `tests/testar_fixer.sh`: as fixtures de antes/depois e a idempotência passam pelo `formatar.sh`, rodado de uma
  pasta temporária como se fosse a raiz de um projeto.
- Teste novo no mesmo script: depois de `formatar.sh` numa pasta com um `.php`, `ls -A` não mostra nenhum arquivo
  novo (nem config, nem cache).
- `tests/checar_regras.py`: os exemplos "Certo" das regras continuam passando sem mudança.

## Não-objetivos

- Mudar as regras de estilo ou os fixers próprios.
- Trocar o php-cs-fixer por outra ferramenta, ou fazer a IA formatar sem ferramenta.
- Mexer no Pest e no resto da etapa 0.
- Dar a quem não usa o Claude Code um comando de formatar no projeto [usuário].

## Restrição de simplicidade

Um script e uma config. Sem wrapper em PHP, sem plugin do composer, sem baixar phar.

## Appetite

Meio dia de trabalho: a peça nova é o `formatar.sh`; o resto é troca de texto e o fixture.

## Decisões

| Contexto | Decisão | Alternativas descartadas | Consequência |
|---|---|---|---|
| O projeto não deve carregar a formatação [usuário] | ferramenta dentro da skill, rodada do cache da máquina | só a IA formatando, sem ferramenta | estilo exato e idempotente, mas precisa de PHP e composer na máquina |
| Como o fixer chega na máquina [usuário] | composer no cache, versão `^3.95`, com pergunta antes (~30 MB) | phar baixado | o teste e o uso real usam o mesmo fixer e a mesma versão |
| Projetos com a versão antiga [usuário] | oferecer remover, com aprovação | deixar como está; ignorar | uma pergunta a mais na primeira rodada desses projetos |

## Restrições verificáveis

| Restrição | Como medir |
|---|---|
| Nada de formatação no projeto | depois da etapa 0 no fixture, `git status` não lista `.php-cs-fixer*`, `tools/` nem mudança de `require-dev` por causa do fixer |
| Mesmo estilo de antes | `tests/testar_fixer.sh` verde, com as fixtures sem mudança |
| Rodar não suja o projeto | `ls -A` igual antes e depois do `formatar.sh` |
| Nenhuma referência sobrando | `grep -rn "vendor/bin/php-cs-fixer\|tools/php-cs-fixer\|.php-cs-fixer.dist\|friendsofphp" $SKILL` só acha o trecho de migração do `SKILL.md` seção 1, o `formatar.sh` e a linha da regra `estilo` que diz que não ter esses arquivos é o certo |
| Projeto migrado não vira violação | auditoria no `tests/fixture` sem config não acusa a regra `estilo` por falta de arquivo nem pede a etapa 0 |

## Suposições

| Suposição | Risco | Como validar |
|---|---|---|
| O php-cs-fixer roda com `--config` fora da raiz e com `Finder` em `getcwd()` acha os arquivos do projeto e respeita os `exclude` | alto: se não, o desenho muda | spike na task 1: rodar no `tests/fixture` e conferir a lista de arquivos e o `vendor/` fora |
| Com arquivos na linha de comando, o fixer usa só eles e ignora o `Finder` | médio | mesmo spike |
| `--using-cache=no` evita qualquer arquivo novo no projeto | baixo | `ls -A` antes e depois no spike |
| O PHP da máquina (8.4 aqui) formata código de projeto em PHP mais antigo sem quebrar | baixo | rodar no fixture e conferir que o diff é só de formatação |

## Rollout

Sai como v0.3.0 (`make sync SKILL=sw-standards-php BUMP=minor`), com entrada no CHANGELOG avisando que a etapa 0
deixou de instalar o fixer no projeto e que projetos antigos recebem a oferta de remover.

## Decisões da execução

- **Códigos de saída do `formatar.sh`:**
  - `0` ok, `8` há o que formatar, `3` fixer fora do cache, `2` falta PHP (ou composer, no `--instalar`);
  - o resto vem do php-cs-fixer: o bit 4 é arquivo com erro de sintaxe, e `16`, `32` e `64` são config ou exceção;
  - o design previa `4` para falta de PHP, mas ele colide com o código de erro de sintaxe do fixer.
- **Migração:** só a config com a marca da skill é apagada. Se a config é do projeto, sai só o `tools/`, e o
  pacote e o `.gitignore` ficam.
- **Fixer ausente:** é estado da máquina. **Seguir sem formatar** não bloqueia a correção, e a auditoria confere o
  fixer mesmo com a etapa 0 já feita.
