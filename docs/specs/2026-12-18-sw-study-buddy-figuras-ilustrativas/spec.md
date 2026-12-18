---
titulo: sw-study-buddy figuras ilustrativas
slug: 2026-12-18-sw-study-buddy-figuras-ilustrativas
criado: 2026-12-18
estado: concluido
---

# sw-study-buddy figuras ilustrativas

> Dossiê deste trabalho. `spec.md` é a fonte da verdade do design; `plan.md` é o passo a
> passo de execução; `referencias/` guarda o material de apoio (prints, PDFs, diagramas).

## Objetivo & outcome

Conceito com ordem, estado ou estrutura ganha uma figura no tópico ou na ficha, criada só quando ajuda
[usuário]. Hoje a única figura é o mapa do módulo, oferecido no fim do módulo [visto: plugins/sw-study-buddy/skills/sw-study-buddy/SKILL.md:173];
o tópico e a ficha de dúvida só têm texto, código, comparação e callout [visto: plugins/sw-study-buddy/skills/sw-study-buddy/references/blocos.md:165].
Outcome: quem estuda entende o fluxo, a referência ou as camadas olhando, sem montar a imagem de cabeça.

## Arquitetura

O fragmento leva um marcador com a descrição em JSON; o build troca o marcador pelo SVG.

```html
<figure data-figura='{"tipo":"fluxo","legenda":"Request até a resposta",
  "nos":["Request","Middleware","Controller","Resposta"],"destaque":"Middleware"}'></figure>
```

- `scripts/figura.py` (novo): `expandir(html: str) -> tuple[str, list[str]]` devolve o HTML com cada
  marcador trocado por `<figure class="fig"><svg …/><figcaption>legenda</figcaption></figure>` e a lista
  de avisos. Um renderizador por tipo:
  - `fluxo`: `nos` (2 a 6) em linha, setas entre eles, `destaque` opcional; acima de 560px de largura, empilha na vertical;
  - `memoria`: `variaveis` (nome → id do valor) à esquerda, `valores` (id → texto) à direita, uma seta por
    referência; duas variáveis no mesmo id mostram o compartilhamento;
  - `camadas`: `camadas` (2 a 7) empilhadas de cima para baixo, `destaque` opcional.
- Largura da caixa calculada pelo número de caracteres do rótulo; rótulo longo quebra em até 2 linhas.
  Cores só por tokens (`var(--accent)`, `var(--accent-wash)`, `var(--line)`, `var(--ink)`): segue claro e escuro
  como o mapa já faz [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/theme.py:167].
- `build_study_page.py` chama `expandir` no fragmento antes de montar a página
  [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/build_study_page.py:137]; `build_ficha.py`, antes das seções
  [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/build_ficha.py:170]. O `regerar.py` herda pelos dois.
- CSS `.fig` e `.fig-erro` no `theme.py`.
- Regra no SKILL.md (passo 4 do Aprender e passo 2 do Explicar) e um exemplo por tipo no `blocos.md`:
  entra figura quando o texto precisaria de "primeiro… depois…", "aponta para…" ou "fica dentro de…";
  não entra em definição simples nem repetindo o código. Máximo 2 por página.

## Erro

JSON inválido, tipo desconhecido, campo faltando ou acima do limite: o marcador vira
`<div class="fig-erro">figura inválida: <motivo></div>` na página e o motivo sai no stderr. O build não
para; quem escreveu corrige e roda de novo.

## Testes

Unit em `tests/test_figura.py` e integração nos testes de build já existentes (pytest):
- cada tipo gera SVG com todos os rótulos e a legenda;
- rótulo longo: a caixa é larga o bastante ou o texto quebra, nunca vaza;
- `destaque` muda o preenchimento só daquele nó;
- marcador inválido vira `fig-erro` com o motivo;
- build de tópico e de ficha expande o marcador; página sem marcador sai idêntica.

## Não-objetivos

Ilustração no chat (ASCII), linha do tempo, botão "Desenha isso", SVG à mão como escape, biblioteca JS
externa (Mermaid), mudar o mapa do módulo [usuário].

## Restrição de simplicidade

Três tipos, layout fixo por tipo (sem motor de layout genérico), Python stdlib.

## Appetite

Meio dia de trabalho; tamanho M.

## Decisões

- **Gerador em vez de SVG livre.** Contexto: SVG à mão sai torto e cada um com uma cara. Decisão: JSON curto
  vira SVG pelo `figura.py`. Descartadas: SVG livre com regras (risco de sobreposição), Mermaid (biblioteca
  externa). Consequência: só cabem os 3 formatos [usuário].
- **Marcador expandido no build, JSON no próprio fragmento.** Descartado: arquivo `.json` separado (dois
  arquivos para editar a mesma figura). Consequência: regerar refaz as figuras sozinho.
- **Quem decide é a regra da skill**, sem botão [usuário].

## Restrições verificáveis

- `figura.py` só importa stdlib (`grep import`).
- Página sem marcador: saída do build idêntica byte a byte à do mesmo build sem o `expandir` (o CSS `.fig` entra em toda página, de propósito).
- Nenhuma cor literal no SVG gerado, só `var(--…)`.

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| Largura por contagem de caracteres basta para o texto não vazar | figura com rótulo cortado | rótulos de 4 a 40 caracteres renderizados no Chrome headless, foto conferida |
| O modelo segue a regra e não põe figura em todo tópico | página poluída | rodar um tópico real com e sem conceito visual e ver se a figura só aparece no primeiro |

## Decisões da execução

- **Fluxo largo vira vertical** (`LARGURA_MAX = 560`): na foto de 390px o fluxo de 4 caixas encolhia até o texto
  sumir. Decisão do dono, entre vertical, rolagem lateral e deixar como estava.
- **`CHAR_W = 0.62` mantido**: o spike mediu 0,45 a 0,52 em rótulos comuns (o headless usou a fonte reserva);
  as fotos com a Plus Jakarta carregada não mostraram texto vazando.
- **Erro de formato não derruba o build**: além de JSON inválido, raiz que não é objeto, tipo de campo errado e
  marcador fora do formato (aspas duplas, outro atributo) viram aviso. Achado do code review.
- **Restrição "idêntica byte a byte"** passou a comparar o build com e sem o `expandir`, porque o CSS novo muda
  o cabeçalho de toda página.
- **Suposição "só quando ajuda" validada**: com a regra, um subagente pôs figura no tópico de middleware e não no
  de constante em Go.

