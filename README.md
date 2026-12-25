# ai-marketplace

**Marketplace de skills do [Claude Code](https://claude.com/claude-code) da systemweb** —
uma coleção curada de **skills personalizadas** para acelerar o desenvolvimento no dia a dia.
Cada skill é publicada como um plugin instalável **individualmente**: registre o marketplace
uma vez e instale só o que precisar, direto pelo Claude Code.

> Repositório: [`systemweb-dev/ai-marketplace`](https://github.com/systemweb-dev/ai-marketplace)
> Mantido pela **systemweb**. Documentação em PT-BR; cada skill mantém o idioma do seu `SKILL.md`.

---

## Como instalar

Dentro do Claude Code:

```text
# 1. Registrar este marketplace (uma vez por máquina)
/plugin marketplace add systemweb-dev/ai-marketplace

# 2. Instalar só as skills que você quer
/plugin install <skill>@ai-marketplace

# 3. Conferir / gerenciar
/plugin                      # abre o gerenciador de plugins
/plugin marketplace update ai-marketplace   # puxa atualizações deste repo
```

Cada linha da tabela abaixo já traz o comando exato de instalação.

---

## Skills disponíveis

<!-- SKILLS:START -->

| Skill | Categoria | O que faz | Instalar |
|-------|-----------|-----------|----------|
| [`sw-auto-test`](plugins/sw-auto-test/) | development | Automatically generates tests for any project, regardless of language or framework. | `/plugin install sw-auto-test@ai-marketplace` |
| [`sw-brainstorming`](plugins/sw-brainstorming/) | productivity | Transforma o que o usuário já decidiu construir em design e spec ANTES de implementar, por diálogo guiado: explora o contexto, faz perguntas uma a uma, propõe… | `/plugin install sw-brainstorming@ai-marketplace` |
| [`sw-browser-qa`](plugins/sw-browser-qa/) | development | Testa o sistema web no browser, sem janela ou numa janela para o usuário assistir: lê no código a tela que o usuário pediu, executa o passo a passo (abrir… | `/plugin install sw-browser-qa@ai-marketplace` |
| [`sw-code-review`](plugins/sw-code-review/) | development | Code review profundo com deteccao de autorizacao/RBAC ausente, information disclosure em erros, typos cross-file, coercao de tipos em boundaries, disciplina de… | `/plugin install sw-code-review@ai-marketplace` |
| [`sw-codebase-guide`](plugins/sw-codebase-guide/) | development | Lê um projeto que você acabou de receber e escreve a documentação dele em docs/project/ — como entrar, o que depende do quê e o que o sistema faz, com o nível… | `/plugin install sw-codebase-guide@ai-marketplace` |
| [`sw-dead-code-scan`](plugins/sw-dead-code-scan/) | development | Varre o projeto inteiro e identifica código não utilizado — imports/uses órfãos, variáveis e parâmetros mortos, funções/métodos/classes nunca chamados… | `/plugin install sw-dead-code-scan@ai-marketplace` |
| [`sw-explore-ideas`](plugins/sw-explore-ideas/) | productivity | Explora uma ideia A FUNDO enquanto ainda não existe algo definido para construir: conversa em rodadas, cada uma com pesquisa na web (quem já faz, como faz, o… | `/plugin install sw-explore-ideas@ai-marketplace` |
| [`sw-frontend-component-kit`](plugins/sw-frontend-component-kit/) | design | Gera o kit de componentes frontend de um projeto (Button, Input, Modal, Table, etc.) como código real de produção, seguindo o design system, os tokens e as… | `/plugin install sw-frontend-component-kit@ai-marketplace` |
| [`sw-frontend-mockup-preview`](plugins/sw-frontend-mockup-preview/) | design | Cria mockups HTML descartáveis de qualquer tela ou componente de UI usando os design tokens REAIS do projeto (cores, espaçamento, fonte), serve com live-reload… | `/plugin install sw-frontend-mockup-preview@ai-marketplace` |
| [`sw-git-commit`](plugins/sw-git-commit/) | development | Analyze uncommitted changes (staged, unstaged, untracked) and split them into multiple well-scoped Conventional Commits, each representing one logical concern. | `/plugin install sw-git-commit@ai-marketplace` |
| [`sw-infra-audit`](plugins/sw-infra-audit/) | development | Audita a infraestrutura de forma READ-ONLY e gera um relatório técnico (HTML + PDF opcional) com inventário, nota geral, problemas agrupados, blocos por tipo… | `/plugin install sw-infra-audit@ai-marketplace` |
| [`sw-plan`](plugins/sw-plan/) | productivity | Transforma um spec/requisitos em um plano de implementação detalhado (estrutura de arquivos + tasks bite-sized com código e comandos exatos, qualidade de… | `/plugin install sw-plan@ai-marketplace` |
| [`sw-pr-message`](plugins/sw-pr-message/) | development | Gera o PR-MESSAGE.md de uma branch — a descrição do pull request pronta para colar no GitHub, com as mudanças agrupadas por tipo (Novas funcionalidades… | `/plugin install sw-pr-message@ai-marketplace` |
| [`sw-refactor`](plugins/sw-refactor/) | development | Refatora seguindo os padrões do PRÓPRIO projeto: descobre como o código costuma resolver cada coisa (nomes, erros, validação, camadas, resposta, config… | `/plugin install sw-refactor@ai-marketplace` |
| [`sw-screencast`](plugins/sw-screencast/) | productivity | Grava uma demonstração narrada de um sistema web: abre o browser, executa o fluxo, grava a tela com cursor visível e narra cada passo, e entrega um vídeo MP4… | `/plugin install sw-screencast@ai-marketplace` |
| [`sw-seo-tracking`](plugins/sw-seo-tracking/) | development | Padroniza o tracking de marketing de qualquer aplicação web: acha os eventos enviados a Google Analytics 4, Meta Pixel e Umami, mostra o que está fora do… | `/plugin install sw-seo-tracking@ai-marketplace` |
| [`sw-skill-test`](plugins/sw-skill-test/) | development | Testa rápido se uma skill JÁ EXISTENTE funciona de verdade — sem navegador, sem benchmark pesado, sem API key. | `/plugin install sw-skill-test@ai-marketplace` |
| [`sw-standards-php`](plugins/sw-standards-php/) | development | Impõe os padrões da systemweb em projetos PHP do framework system-web-framework-core (API e website Twig): validação no middleware, controller fino, banco só… | `/plugin install sw-standards-php@ai-marketplace` |
| [`sw-study-buddy`](plugins/sw-study-buddy/) | productivity | Tutor de estudos para qualquer assunto de tecnologia — linguagens de programação, frameworks, bibliotecas, documentações, paradigmas (funcional, OO, reativo)… | `/plugin install sw-study-buddy@ai-marketplace` |

<!-- SKILLS:END -->

---

## Como sincronizar skills (local ↔ repositório)

As skills nascem e evoluem em `~/.claude/skills/` (onde o Claude Code as carrega e você
as edita). Este repositório é a **vitrine distribuível** delas. O fluxo tem dois sentidos:

```bash
# Ver o que existe localmente e o que já foi publicado
make list

# ── local → repo: publicar / atualizar uma skill ───────────────────
make sync SKILL=minha-skill
python3 scripts/sync_skill.py sync minha-skill --dry-run   # prévia, sem escrever

# ── repo → local: trazer uma skill publicada para EDITAR ───────────
make import SKILL=minha-skill            # copia para ~/.claude/skills/minha-skill
make import SKILL=minha-skill FORCE=1    # sobrescreve a versão local existente

# Remover uma skill do marketplace
make remove SKILL=minha-skill
```

O **sync** (`local → repo`) faz, de forma idempotente:

1. lê `~/.claude/skills/<skill>/SKILL.md` e valida o frontmatter (`name`, `description`);
2. avisa se houver caminho absoluto pessoal vazado no conteúdo;
3. espelha a skill (com `--delete`, ignorando `.venv/`, `node_modules/`, etc.) para
   `plugins/<skill>/skills/<skill>/`;
4. gera/atualiza `plugins/<skill>/.claude-plugin/plugin.json`;
5. registra a skill em `.claude-plugin/marketplace.json`;
6. regenera a tabela de skills deste README.

### Melhorar uma skill já publicada (ciclo completo)

Quando você instala uma skill via `/plugin install`, ela vai para o **cache de plugins**
do Claude Code — um local não editável. Para melhorá-la, traga-a de volta ao local padrão:

1. **Clone** este repositório (ou use o que você já tem).
2. **`make import SKILL=<nome>`** → copia a versão publicada para `~/.claude/skills/<nome>`,
   onde o Claude Code a carrega e você pode editar normalmente.
3. **Melhore** a skill em `~/.claude/skills/<nome>`.
4. **`make sync SKILL=<nome>`** → publica as melhorias de volta no repositório.
5. **Revise o diff, faça commit e push.**

> Nem o `sync` nem o `import` fazem commit ou push. Você revisa o diff e publica quando aprovar.
> O `import` se recusa a sobrescrever uma skill local existente sem `FORCE=1`, para não
> apagar trabalho não sincronizado.

Detalhes do formato e do fluxo em [`docs/estrutura.md`](docs/estrutura.md).

---

## Estrutura do repositório

```text
ai-marketplace/
├─ .claude-plugin/
│  └─ marketplace.json      # catálogo: lista todos os plugins/skills
├─ plugins/
│  └─ <skill>/
│     ├─ .claude-plugin/plugin.json
│     └─ skills/<skill>/SKILL.md   (+ references/, scripts/, assets/…)
├─ scripts/
│  ├─ sync_skill.py         # motor de sync local ↔ repo
│  └─ scan_secrets.py       # gate de segurança (segredos / dados pessoais)
├─ .githooks/               # pre-commit / pre-push (instala com `make hooks`)
├─ docs/estrutura.md        # formato oficial + decisões
├─ CLAUDE.md                # regras do projeto (segurança, fluxo)
├─ Makefile                 # atalhos: sync / import / check / hooks / …
├─ CHANGELOG.md
├─ CONTRIBUTING.md
└─ README.md
```

> **Segurança:** rode `make hooks` uma vez por máquina para ativar o gate que
> bloqueia commit/push com credenciais ou dados pessoais. Veja [`CLAUDE.md`](CLAUDE.md).

---

## Setup opcional por máquina

A skill **`sw-frontend-mockup-preview`** faz o passe de polimento (`scripts/checar.py` e as fotos)
no **Chrome ou Chromium headless** da máquina: nada de janela abrindo e nenhuma ferramenta do
Playwright para autorizar. Basta ter `google-chrome`, `chromium` ou `chromium-browser` no `PATH`.
Sem nenhum deles, o `checar.py` avisa e sai 1, e a skill diz que o passe ficou sem prova automática.

---

## Versionamento

- Cada plugin tem `version` (semver) em seu `plugin.json`. Atualize ao publicar
  mudanças: `make sync SKILL=<nome> BUMP=patch|minor|major`.
- Mudanças relevantes do repositório vão no [`CHANGELOG.md`](CHANGELOG.md).
- Releases do conjunto podem ser marcadas com tags git (`v1.0.0`, …) quando fizer sentido.

---

## Contribuir / adicionar uma skill nova

Veja [`CONTRIBUTING.md`](CONTRIBUTING.md) para o template de skill e o passo a passo.

## Créditos

A `sw-frontend-mockup-preview` adapta, com texto próprio, ideias de dois projetos públicos: o
[Impeccable](https://github.com/pbakaus/impeccable) (Apache-2.0) — piso de qualidade,
variações por eixo com trava de identidade, knobs e vocabulário de refino — e a
[Taste Skill](https://github.com/Leonxlnx/taste-skill) (MIT) — leitura do pedido e catálogo
de padrões de IA a evitar. Nenhum texto deles foi copiado para este repositório.

## Licença

[MIT](LICENSE) © 2026 systemweb-dev
