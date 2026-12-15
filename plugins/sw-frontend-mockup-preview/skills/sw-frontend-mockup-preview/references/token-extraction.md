# Extração de Design Tokens por Stack

Guia de referência para o passo 2 do workflow. O objetivo é montar um bloco de
CSS variables (light + dark) para injetar no harness, traduzindo o que o projeto
usar para esse formato comum. Leia só a seção do stack detectado.

> **Guia canônico de detecção de tokens das skills de design.** A skill irmã
> (`sw-frontend-component-kit`) aponta pra cá pra não duplicar a
> lógica — a detecção por stack (CSS vars / Tailwind / SCSS / fonte) vive aqui. Se você
> está nela e esta skill não estiver instalada, use o resumo inline que ela traz.

## Como detectar o stack

Verifique marcadores na raiz e em `src/`:

- `tailwind.config.{js,ts,cjs}` presente → **Tailwind**
- Arquivos `.scss`/`.sass` com `$variaveis` → **SCSS**
- Bloco `:root { --x: ... }` em CSS global → **CSS variables** (mais comum)

Um projeto pode misturar (ex.: Tailwind + CSS vars). Prefira a fonte que define
as cores semânticas reais usadas nos componentes.

## CSS variables (caso mais comum)

Procure o CSS global: `src/style.css`, `src/assets/*.css`, `app.css`,
`main.css`. Extraia de `:root` (tema claro) e do seletor de tema escuro
(`[data-theme="dark"]`, `.dark`, `@media (prefers-color-scheme: dark)`).

Pegue: backgrounds, textos, bordas, acentos, `--spacing-*`, `--radius-*`,
`--font-*`, sombras. Copie os valores **literalmente** para o harness — o harness é
**canvas único** com toggle de tema, então light vai em `:root` e dark no override
`[data-theme="dark"]` (não há mais painéis `.panel--light/dark` separados).

```
/* projeto */                    →   /* harness (canvas único) */
:root {                              :root {
  --bg-card: #ffffff;                  --bg-card: #ffffff;
  --text-primary: #0f172a;             --text-primary: #0f172a;
  --accent-primary: #3b82f6;           --accent-primary: #3b82f6;
}                                    }
[data-theme="dark"] {                [data-theme="dark"] {
  --bg-card: #1e293b;                  --bg-card: #1e293b;
  --text-primary: #f8fafc;             --text-primary: #f8fafc;
}                                    }
```

Cuidado com superfícies que no dark colapsam (ex.: `--bg-secondary` igual ao
`--bg-card`). Para zonas internas sutis, use tinta translúcida
(`rgba(148,163,184,0.07)`) que funciona sobre qualquer fundo.

## Tailwind

Leia `tailwind.config.{js,ts}` → `theme.extend`. Traduza para CSS vars no
harness:

- `colors` → `--cor-*` (mapeie os nomes semânticos: `primary`, `surface`, etc.)
- `spacing` → `--spacing-*` (ou use os próprios valores Tailwind)
- `borderRadius` → `--radius-*`
- `fontFamily` → `--font-sans`

Se o projeto usa dark mode do Tailwind (`darkMode: 'class'`), os valores dark
costumam estar nas mesmas escalas de cor (ex.: `slate-900` para fundo dark).
Espelhe a escolha real vista nos componentes.

```
// tailwind.config.js                →  harness
theme.extend.colors.primary['500']     --accent-primary: <valor hex correspondente>
theme.extend.borderRadius.lg           --radius-lg: <valor>
```

Dica: se preferir, em vez de traduzir, pode carregar o Tailwind via CDN no
harness e usar as classes direto — mas traduzir para vars mantém o mockup
alinhado ao resto do fluxo e independente de rede.

## SCSS / Sass

Procure `_variables.scss`, `_tokens.scss`, `_colors.scss`. Variáveis SCSS
(`$cor-primaria: #3b82f6;`) são resolvidas em build, então no mockup vire-as
CSS vars com o valor literal.

```
// _variables.scss          →   harness :root
$bg-card: #ffffff;              --bg-card: #ffffff;
$text-primary: #0f172a;         --text-primary: #0f172a;
$radius-lg: 12px;               --radius-lg: 12px;
```

Para temas em SCSS (mixins/mapas de tema), localize os dois conjuntos de valores
(claro/escuro) e distribua entre `:root` (claro) e `[data-theme="dark"]` (escuro).

## Fonte

Descubra a família real e replique no harness:

- **Google Fonts** — `<link>` no `index.html` ou `@import` no CSS. Copie o
  `<link>` para o harness e ajuste `--font-sans`.
- **Fonte local** — `@font-face` no CSS. No mockup pode-se cair para a família
  genérica equivalente (`system-ui`, serif, etc.) se o arquivo não for
  facilmente carregável; avise que a fonte é aproximada.
- **Tailwind** — `theme.fontFamily.sans`.

## Quando não encontrar nada

Use defaults neutros (já presentes no harness) e diga ao usuário que os tokens
não foram detectados — o mockup fica utilizável, porém menos fiel. Ofereça que
ele aponte o arquivo de tema se souber onde está.

**Projeto sem design system.** Os tokens que vêm no harness (slate, azul `#3b82f6`, Inter)
são **de exemplo** — um placeholder para o canvas funcionar, **nunca** um design. Usá-los como
estão é o visual "padrão de IA" mais reconhecível que existe, e o detector não tem como saber
que você não decidiu nada. Sem design system:

- As variações entram automaticamente no modo **nova direção** (passo 2b): cada uma parte de
  um referente concreto do mundo do assunto e traz **a própria paleta e o próprio par de
  fontes**, declarados na própria variação —
  `.variation.v2 { --bg-primary: …; --accent-primary: …; --font-sans: …; }` (e a versão
  escura em `[data-theme="dark"] .variation.v2 { … }`).
- Diga ao usuário, em uma linha, que o projeto não tem tokens e que a escolha da variação
  vai **definir** a direção.

- **CSS variables** — arquivo de estilo global (`src/style.css`, `app.css`,
  `:root {}`, blocos `[data-theme="dark"]`). Extraia cores, `--spacing-*`,
  `--radius-*`, `--font-*`, sombras. Pegue os dois temas (claro/escuro).
- **Tailwind** — `tailwind.config.{js,ts}` → `theme.extend` (colors, spacing,
  borderRadius, fontFamily). Traduza para CSS vars equivalentes no mockup.
- **SCSS/Sass** — arquivos `_variables.scss`/`_tokens.scss` com `$cor: ...`.
- **Fonte** — descubra a família real (link do Google Fonts no `index.html`,
  `font-family` no CSS, `fontFamily` no Tailwind). Ajuste o `<link>` e o
  `--font-sans` do harness se não for Inter.
