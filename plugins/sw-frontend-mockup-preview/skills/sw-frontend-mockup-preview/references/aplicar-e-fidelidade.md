# Aplicar no código e verificar a fidelidade

Passos 7 e 8. Leia antes de tocar em qualquer arquivo do projeto.

**Confirme antes de tocar no projeto.** Aprovar a variação no preview NÃO é
autorização para editar arquivos — o usuário pode estar só explorando ou testando
ideias. Antes de qualquer edição, pergunte explicitamente via `AskUserQuestion`
(ex.: "Aplico no `X.vue` agora, ou paramos no preview?"). Só prossiga com um sim
claro. Se o contexto for exploração/teste, encerre no passo 9 sem aplicar.

Com a confirmação dada, converta a variação em código de verdade — **aqui as
regras do projeto valem integralmente**:

- Leia `.claude/rules/` (se existir) e siga: nomenclatura de classes, uso de CSS
  vars, mobile-first, framework (Composition API no Vue, etc.).
- **Tokens novos vão primeiro para o arquivo de tema** (ex.: nova var no
  `style.css`, nos dois temas claro/escuro), e o componente referencia a var —
  nunca cor/valor hardcoded, nunca CSS condicional por tema dentro do componente.
- **Porte as interações com fidelidade ao framework**, não copie o JS vanilla do
  mockup. Conecte o comportamento ao que já existe (ex.: um toggle vira o
  handler/estado real do componente — no Vue um método/`ref`, no React um
  `state`/handler — e não um `addEventListener` solto). Eventos pela via idiomática
  do framework (emits/props/handlers).
- **Porte animações como classes CSS** (não inline), reusando/criando vars de
  tema, e **mantenha o guard `prefers-reduced-motion`** no código final.
- **Porte o responsivo**: os `@container` do mockup viram a abordagem do projeto
  (`@media` ou `@container`, conforme a convenção) — mantendo os mesmos breakpoints.
- Aplique no arquivo real do componente localizado no passo 1.
- Cuide das pontas: se remover algo, cheque referências órfãs antes.
- **O que o usuário fez pela tela vai junto.** Leia `.mockup/partes.json` e o bloco `<style data-hz-correcoes>` do
  `index.html`, e siga "Antes de levar ao código" em `references/editor-da-tela.md`: só a versão escolhida de cada
  parte vai para o código, com as correções gravadas nela.

### 8. Verificar fidelidade (não pule)

O risco nº1 ao aplicar é o resultado **não bater com o mockup aprovado** — em
geral porque se *retrofita* o mockup na estrutura antiga do componente em vez de
**reproduzir a estrutura do mockup**. Reproduza o mockup: se ele trocou facets
rotulados por chips simples, um link por um botão, ou adicionou uma toolbar de
busca/filtro, o componente real precisa refletir exatamente isso — não manter o
layout velho com um remendo.

Depois de aplicar, **compare lado a lado**: rode o app (ou reabra o preview) e
confira elemento a elemento contra o mockup — estrutura, ordem, chips, botões,
labels, seções e estados (carrosséis, abas, botões de ação, badges, overflow
"+N", estados vazios). Se algo divergir, corrija até bater. Só então:

- Rode o build do projeto e, se disponível, o sw-code-review, pra validar padrão e
  que nada quebrou. Não force — ofereça.

- [ ] **Confirmou via `AskUserQuestion`** que é pra aplicar (aprovar no preview ≠ autorização)?
- [ ] Vai **reproduzir a ESTRUTURA do mockup** no componente real (não retrofitar o mockup no layout velho)?
- [ ] Tokens novos vão pro **arquivo de tema** primeiro; interações/animações portadas no idioma do framework (não o JS vanilla cru)?
