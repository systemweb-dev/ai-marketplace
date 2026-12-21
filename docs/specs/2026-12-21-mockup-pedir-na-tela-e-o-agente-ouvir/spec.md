---
titulo: Mockup: pedir na tela e o agente ouvir
slug: 2026-12-21-mockup-pedir-na-tela-e-o-agente-ouvir
criado: 2026-12-21
estado: concluido
---

# sw-frontend-mockup-preview — pedir na tela e o agente ouvir

## Objetivo & outcome

O usuário marca na tela do preview as partes de que não gosta (Refazer, Remover ou um pedido escrito), clica em
**Aplicar tudo** e vê o mockup mudar, sem voltar ao chat [usuário]. Funciona em qualquer terminal (Claude Code,
OpenCode ou outro) [usuário]. Opcional: um revisor de fora olha o primeiro render antes de a URL ser entregue [usuário].

## Exploração & decisões

Hoje o comentário já existe na tela (modo Comentar, aba Notas) e no servidor (`/__comentarios`)
[visto: scripts/serve.py:154], mas o agente só o lê quando o usuário escreve no chat [visto: SKILL.md:261]. Acordar o
agente quando um comando em segundo plano termina não é universal: no OpenCode, só com o plugin `opencode-pty`
(`notifyOnExit`) [doc: https://github.com/JosXa/opencode-pty · 2026-12-21]; a API de sessão dele também é só dele
[doc: https://opencode.ai/docs/server/ · 2026-12-21]. O que toda ferramenta tem é rodar um comando e esperar o fim:
a escuta é isso.

## Arquitetura

**Tela (`assets/harness.html`, modo Comentar [visto: assets/harness.html:1046]):** ao clicar numa parte, o balão
oferece **Refazer**, **Remover** e o campo de texto [usuário]. Cada pedido entra em Notas com estado `fila`. Rodapé da
aba Notas: **Aplicar tudo (n)**, o selo **● ouvindo** / **○ ninguém ouvindo · escreva "aplica" no chat**, e
**Parar de ouvir**. Estados por pedido: `fila → enviado → feito`. Ao fim do lote: aviso "n pedidos aplicados" e
**Desfazer**, que volta o último lote [usuário]. Com pedido `enviado` pendente, o selo diz **aplicando…** e o
Aplicar tudo fica desligado. Os pedidos `feito` ficam em Notas com ✓ até o usuário clicar em Resolver (que apaga,
como hoje). A tela consulta o estado a cada 2 s enquanto há lote em andamento.

**Servidor (`scripts/serve.py`):** o comentário ganha `acao` (`refazer` | `remover` | `texto`) e `estado`.
- `POST /__aplicar`: marca os `fila` como `enviado` e copia `index.html` para `.mockup/antes.html`. Com pedido
  `enviado` ainda não `feito`, responde 409 (nada de lote sobre lote, e a cópia do Desfazer nunca pega edição pela
  metade).
- `GET /__esperar?prazo=<s>`: devolve na hora os pedidos `enviado` que ainda não estão `feito` (um lote só sai quando
  cada pedido é marcado `feito`, então um `esperar` cortado não perde nada); sem eles, segura até haver lote, até o
  prazo (devolve `[]`) ou até **Parar de ouvir** (devolve `{"parar": true}`). Um `esperar` novo substitui o anterior
  (o antigo recebe `[]`), sem 409. `GET /__ouvindo` diz `true` enquanto há um `esperar` aberto.
- `POST /__comentarios/feito {id}`: marca `feito`. `POST /__desfazer`: restaura `antes.html` (o live-reload recarrega).
- `POST /__parar`: libera quem espera.

**Agente:** `scripts/esperar.py <dir> [--prazo 90]` (90 s fica abaixo do limite padrão de comando do Claude Code,
120 s, e do que as outras ferramentas costumam usar) chama `/__esperar` e imprime o lote em JSON. No passo 6 do
SKILL.md: depois de entregar a URL, rode-o; lote → aplique cada pedido, marque `feito` e rode de novo; `[]` → rode de
novo; 30 min sem lote ou `parar` → pare e avise no chat. Sem escuta (o usuário escreveu no chat), "aplica" lê os pedidos em
`fila` do `comentarios.json` e os marca `feito` do mesmo jeito; `references/iterar.md` deixa de mandar apagar o
comentário aplicado.

**Revisor do primeiro render:** no menu do passo 3 [visto: SKILL.md:125], a pergunta **Revisão do mockup antes de
te mostrar?** (Não, o padrão / Sim). Com Sim, depois do passe de polimento [visto: SKILL.md:228] e antes de apagar as fotos dele, um subagente recebe só
o pedido, a leitura do pedido e as fotos, e devolve até 8 problemas; o agente corrige e entrega a URL. Sem subagente na
ferramenta, pula. O prompt fica em `references/revisor.md`.

## Erro

Servidor fora do ar: `esperar.py` sai com 2 e diz para subir o `serve.py`. Desfazer sem `antes.html`: 409 e a tela
diz "nada para desfazer". Aplicar sem pedidos na fila: 400; com lote pendente: 409.

## Testes

unittest, como a skill já usa: rotas novas do `serve.py` (esperar vence o prazo com `[]`, aplicar entrega o lote ao
esperar e grava `antes.html`, aplicar com lote pendente dá 409, esperar cortado e refeito recebe o mesmo lote, esperar
novo libera o antigo, feito tira o pedido do lote, desfazer restaura e sem cópia dá 409, parar libera);
`esperar.py` imprime o lote e sai 2 sem servidor; harness (balão com Refazer/Remover, Aplicar tudo, selo) nos testes
de harness existentes; SKILL.md cita o ciclo de escuta e a pergunta do revisor.

## Não-objetivos

Desfazer pedido por pedido; 2-3 opções no Refazer; acordar o agente pela API de uma ferramenta; revisor a cada
ajuste; mudar o detector, o `checar.py` ou o passe de polimento.

## Restrição de simplicidade

Sem dependência nova (Python padrão e o harness atual); um script novo (`esperar.py`) e uma reference nova
(`revisor.md`).

## Appetite

Um dia; tamanho M.

## Decisões

- **O servidor segura a espera** (abordagem A) [usuário]: o selo "ouvindo" é real. Descartados: o script vigiar o
  arquivo (ouvindo vira palpite) e a API de uma ferramenta (não vale em qualquer terminal).
- **Aplicar em lote, pelo botão** [usuário]: o usuário junta os pedidos e manda de uma vez.
- **Refazer e Remover de um clique** [usuário]; **Refazer = 1 versão nova + Desfazer** [usuário].
- **Desfazer volta o último lote** [usuário]: uma cópia só.
- **Revisor opcional, só no primeiro render** [usuário].
- **Sempre 3 variações, sem perguntar** [usuário, 2026-12-21]: o menu do passo 3 fica com o tema e o revisor; sai a
  pergunta "quantas variações" e o texto que trata de 1 ou 5 variações no SKILL.md e nas references.

## Restrições verificáveis

| Restrição | Como checar |
|---|---|
| Sem dependência nova | `esperar.py` e `serve.py` importam só a biblioteca padrão (teste lê os imports) |
| Escuta não trava o servidor | teste: com um `esperar` aberto, `GET /` e o live-reload respondem |

## Suposições

| Suposição | Risco | Como validar |
|---|---|---|
| O prazo da ferramenta para um comando é maior que 90 s | comando cortado antes do prazo; o lote não se perde, o próximo `esperar` o recebe | `--prazo` configurável; no Claude Code o padrão é 120 s; validar no OpenCode numa rodada real |
| O agente roda `esperar.py` de novo sem o usuário pedir | escuta morre depois do primeiro lote | rodada real com o dono |

## Decisões da execução

- `esperar.py` recebe a URL do preview (traz a porta), não a pasta.
- `/__ouvindo` também diz `entregue`: se um `esperar` levou o lote atual. Sem isso, a tela não distingue "o agente
  está aplicando" de "ninguém ouviu; escreva aplica no chat", porque o reload apaga o que ela sabia.
- Parar clicado sem ninguém esperando vale para o próximo `esperar`; um Aplicar novo o cancela.
- A tela consulta a cada 2 s, mas só redesenha a lista quando ela muda (não tira o foco de quem usa o teclado).
- Fica como está: se o agente morre, o selo "ouvindo" leva até o prazo (90 s) para cair; nenhum pedido se perde.
