---
titulo: sw-study-buddy ilustração livre com checagem
slug: 2026-12-18-sw-study-buddy-ilustracao-livre-com-checagem
criado: 2026-12-18
estado: concluido
mapa: 2026-12-18-sw-study-buddy-figuras-ricas-e-variadas
fatia: 2
---

# sw-study-buddy ilustração livre com checagem

> Fatia 2 do mapa [2026-12-18-sw-study-buddy-figuras-ricas-e-variadas](../2026-12-18-sw-study-buddy-figuras-ricas-e-variadas/spec.md).

## Objetivo & outcome

O dono quer imagens de referência feitas pela IA, além dos formatos prontos [usuário]. O agente desenha uma cena em
SVG livre, no estilo A, quando o conceito tem uma boa metáfora (o event loop como restaurante:
`referencias/amostra-cena-event-loop.png`). A primeira versão daquela amostra saiu com texto sobreposto e seta
invertida, corrigida só olhando a foto [usuário]: por isso a cena só entra na página depois de uma checagem
automática. Outcome: cena torta nunca chega a quem estuda.

## Arquitetura

**Marcador** no fragmento [usuário: formato A]:

```html
<figure data-cena data-legenda="Event loop: garçom, cozinha e balcão">
  <svg viewBox="0 0 350 372">
    <rect x="10" y="10" width="150" height="200" class="zona" style="--cor:var(--r-in)"/>
    <text x="22" y="30" class="titulo-zona" style="--cor:var(--r-in)">PILHA · O GARÇOM</text>
    <use href="#ic-caixa" x="196" y="50" width="22" height="22" style="color:var(--r-dado)"/>
    <text x="226" y="66" class="rotulo">setTimeout(100)</text>
    <path d="M152 112H186" class="seta" marker-end="url(#ponta)"/>
  </svg>
</figure>
```

**`scripts/cena.py`** (novo):
- `expandir(html, avisos, checar=checar_svg) -> html`: acha cada `<figure data-cena>`; injeta no `<defs>` só os
  ícones (`#ic-<nome>`, como `<symbol>` com `stroke="currentColor"`, a partir de `figura.ICONES`) e as peças
  (`#ponta`, `#ponta-in`, `#sombra`) que a cena referencia; numera todos os ids da cena e as referências
  (`url(#x)`, `href="#x"`), como a fatia 1 faz com os `<defs>`; põe `role="img"`, `aria-label` e o `<figcaption>`
  com a legenda; chama `checar`. Reprovada: `<div class="fig-erro">cena inválida: <motivos></div>`.
- `checar_svg(svg) -> list[str]`: monta um HTML com `theme.TOKENS` e o CSS do kit, abre no Chrome headless
  (mesma técnica de `--dump-dom` do `checar.py` da sw-frontend-mockup-preview, com o resultado gravado num atributo
  do `body`) e devolve um motivo por defeito, com a coordenada:
  1. caixa de um texto cruza a de outro (mais de 1 px);
  2. texto que começa dentro de um `rect` passa da borda dele;
  3. elemento fora do `viewBox`;
  4. letra menor que 9 px com a figura em 340 px de largura (`font-size × 340 / largura do viewBox`).
  Resultado guardado por hash do SVG em `<temp>/sw-study-buddy-cenas/`; Chrome ausente devolve o aviso
  "cena sem checagem (Chrome não encontrado)" e a cena entra.
- Cor literal (`#abc`, `rgb(`) no SVG da cena: aviso, a cena entra.
- `figura.expandir` chama `cena.expandir` antes dos marcadores de figura
  [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/figura.py:275]; o build não muda
  [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/build_study_page.py:130].
- **Kit de CSS** no `theme.py`, ao lado de `.fig` [visto: plugins/sw-study-buddy/skills/sw-study-buddy/scripts/theme.py:171]:
  `.fig-cena .rotulo` (15/800, `--ink`), `.sub` (12/500, `--ink-soft`), `.nota` (11/700, `--cor`), `.titulo-zona`
  (11/800, `--cor`), `.mono` (fonte de código), `.zona` (fundo `--surface`, borda da `--cor`, raio 16, sombra),
  `.cartao` (raio 14, borda `--line`), `.seta` (traço `--muted`, 2 px, sem preenchimento).
- **Regra na SKILL.md** (passo 4 do Aprender e passo 2 do Explicar): cena só com metáfora boa; no máximo uma por
  tópico, dentro do limite de uma figura por seção. O `references/blocos.md` ganha a seção "Cena" com o kit e o
  exemplo completo do restaurante [visto: plugins/sw-study-buddy/skills/sw-study-buddy/references/blocos.md:120].

## Erro

Cena reprovada: `fig-erro` com os motivos na página e no terminal; quem escreveu corrige e roda o build de novo.
Marcador sem `<svg>` ou SVG sem `viewBox`: `fig-erro` com o motivo. Chrome que trava: timeout de 30 s, vira aviso
"cena sem checagem" e a cena entra.

## Testes

- Unit (`tests/test_cena.py`, `checar` falso): só os ícones usados são injetados; ids e referências numerados e
  únicos entre duas cenas; legenda vira `figcaption`; cor literal avisa; reprovada vira `fig-erro` com o motivo.
- Integração com o Chrome real (`skipif` sem Chrome): 5 cenas de gabarito, uma boa e uma por defeito (sobreposição,
  texto fora da caixa, fora do `viewBox`, letra pequena); cada ruim reprova com o motivo certo e a boa passa.
- Build de tópico com cena (checar falso) sai com a figura; os testes da fatia 1 continuam verdes.

## Não-objetivos

Formatos novos (fatia 3), animação (fatia 4), imagem raster ou serviço externo, editor visual de cena, checar
contraste de cor.

## Restrição de simplicidade

Um módulo novo (`cena.py`), Python stdlib e o Chrome que a máquina já tem; nenhuma biblioteca.

## Appetite

Um dia; tamanho M.

## Decisões

- **SVG livre com kit** [usuário], entre: B, cena em JSON com peças (descartado: só desenha o que as peças cobrem) e
  C, JSON com escape para SVG (descartado: dois jeitos de fazer a mesma coisa).
- **Checagem no build, com cache por hash**, em vez de um script à parte que o agente precisaria lembrar de rodar.
  Consequência: o primeiro build com cena nova leva cerca de 1 s a mais.
- **Reprovada não entra**: a página mostra o motivo, não a imagem torta.
- **Ids numerados pelo build**, mesma decisão da fatia 1.

## Restrições verificáveis

| Restrição | Como checar |
|---|---|
| Cena com qualquer um dos 4 defeitos não entra na página | os 4 gabaritos ruins reprovam |
| Cena sem mudança não abre o Chrome de novo | teste com `checar` contando chamadas |

## Suposições

| Suposição | Risco | Como validar |
|---|---|---|
| `getBBox` com `getCTM` no Chrome headless dá a caixa real do texto com a fonte do tema carregada | falso positivo ou negativo | spike com a amostra do restaurante: a versão torta reprova, a corrigida passa |
| `<use href="#ic-x">` com `<symbol>` herda `color` para `stroke="currentColor"` | ícone sem cor | foto da cena no claro e no escuro |

## Decisões da execução

- **Resultado guardado em `~/.cache/sw-study-buddy/cenas`** (ou `$XDG_CACHE_HOME`), não no temp compartilhado: outro usuário não planta resultado nem bloqueia a pasta. O hash cobre a página de checagem inteira (medidor, CSS do kit, tokens) e o SVG antes de numerar os ids, então mudar a checagem invalida o que foi guardado e incluir uma cena num tópico não refaz as outras.
- **Falha do Chrome reprova a cena** ("checagem falhou: …"); só a ausência do Chrome deixa a cena entrar com aviso.
- **Letra medida como aparece**: `font-size × escala do transform × min(1, 300 / largura do viewBox)`, com 300 px úteis no celular (340 menos o respiro do `.fig`); a figura nunca é ampliada.
- **Folga de 3 px na vertical** na sobreposição: rótulo e sub a 14 px um do outro não se tocam de verdade. O `blocos.md` pede pelo menos 14 px.
- **Caixa** é `rect`, `circle`, `ellipse` ou `polygon`; `path` não conta. Elemento escondido e conteúdo de `pattern`/gradiente não são medidos.
- **Marcador lido por atributo** (qualquer ordem, aspas simples ou duplas); corpo da figura só com o `<svg>`, e marcador sem fechamento vira aviso.
