---
name: sw-seo-tracking
description: >-
  Padroniza o tracking de marketing de qualquer aplicação web: acha os eventos enviados a Google Analytics 4, Meta
  Pixel e Umami, mostra o que está fora do padrão (nome misturado, nome de um destino indo para outro, evento
  genérico, dado pessoal nos parâmetros, chamada fora do ponto único) e corrige com aprovação, deixando um nome por
  evento no código, um catálogo que traduz para o nome oficial de cada destino e uma fachada única. Use SEMPRE que o
  pedido for sobre eventos de marketing ou analytics no código — "padroniza o tracking", "os eventos estão
  misturados", "audita os eventos do analytics", "que eventos este projeto envia?", "o GA4 não reconhece a compra",
  "tem e-mail indo para o Google?", "organiza os eventos do pixel", "cria o catálogo de eventos", "standardize the
  tracking events", "audit analytics events". NÃO use para: adicionar um destino novo ou migrar o histórico (ainda
  não faz), SEO (ainda não faz), envio pelo servidor, consentimento de cookies, configurar o painel das plataformas
  nem montar relatório ou dashboard. Interação em português, toda decisão via AskUserQuestion.
---

# SEO e tracking

Esta versão cuida do **tracking**: um nome por evento no código, traduzido para o nome oficial de cada destino, sem
dado pessoal. Vale para qualquer aplicação web; siga o jeito do projeto, não um framework.

**Regras de trabalho**

- Toda pergunta ao usuário é via `AskUserQuestion`, em português. Nunca termine o turno com pergunta em texto.
- Nada é alterado sem o sim. O relatório vem antes da correção.
- Só leitura até o sim: os scripts não escrevem no projeto.
- Só identificador público (ID de medição, ID do pixel). Não peça, não leia e não grave token ou segredo.

## 1. Inventário

```bash
python3 <skill-dir>/scripts/inventario.py <raiz do projeto> [--catalogo caminho/events.json]
```

A raiz é a pasta da aplicação. Em repositório com várias aplicações, ou com mockups e documentação em HTML, rode
em cada aplicação: o script lê todo HTML e JavaScript que encontra. `--catalogo` (caminho relativo à raiz) só é
preciso quando o catálogo não está em `tracking/events.json`.

Devolve em JSON: `destinos` (GA4, Meta, Umami, com os arquivos e os identificadores), `nao_tratados` (destinos que
esta versão só avisa), `fachadas` (o arquivo que repassa o evento a dois destinos ou mais, as funções de entrada e
quem só repassa para ela), `eventos` (nome, arquivo, linha, origem, parâmetros) e `pessoais` (chave com dado
pessoal).

- `origem` diz por onde o evento sai: `ga4`, `meta` ou `umami` (chamada direta ao destino), `fachada` (passa pelo
  ponto único) ou `atributo` (nome escrito num atributo do HTML, como `data-umami-event` ou o `data-*` que a fachada
  lê).
- `nome: null` é nome montado na hora: mostre o `trecho` e pergunte, não deduza.
- `params_dinamicos: true` quer dizer que os parâmetros vêm de uma variável ou de um espalhamento (`...x`): o script
  não viu as chaves. Abra o arquivo e confira você, inclusive o dado pessoal.
- É busca por texto: uma chamada dentro de comentário também aparece. Confira a linha antes de acusar.

Sem destino e sem evento: diga que não há tracking para padronizar e pare.

## 2. Julgar

Leia [`references/padrao-de-nomes.md`](references/padrao-de-nomes.md) e
[`references/dado-pessoal.md`](references/dado-pessoal.md). Para cada evento, proponha o nome no padrão e marque o
problema. Os nomes oficiais e os limites de cada destino estão em `references/destinos/`
([`ga4.md`](references/destinos/ga4.md), [`meta.md`](references/destinos/meta.md),
[`umami.md`](references/destinos/umami.md)); leia a ficha dos destinos que o projeto usa.

| Problema | Como aparece no inventário |
|---|---|
| fora do formato | nome com maiúscula, espaço, hífen ou mais de 40 caracteres |
| nome de um destino indo para outro | `Purchase` passando pela fachada, que o repassa ao GA4 |
| genérico | `click`, `button_click`, `event` |
| área no nome | o mesmo prefixo em vários eventos (`help_search`, `help_source_click`) |
| o mesmo fato com dois nomes | `ReportModalOpen` e `report_open` |
| dado pessoal | item em `pessoais` |
| chamada fora do ponto único | `origem` igual a `ga4`, `meta` ou `umami` em arquivo que não é fachada |
| nome sem valor | `nome: null` |
| evento que o Google já nomeia | `checkout_started` onde existe `begin_checkout` |
| ação fora do passado | `report_modal_open`, `source_click` |

Evento com `origem: atributo` segue as mesmas regras de nome; só não leva parâmetro.

Evento genérico e nome montado na hora pedem pergunta: só o usuário sabe o que a ação significa.

## 3. Mostrar e decidir

Mostre os destinos achados e a tabela **hoje → padrão → problema**, com `arquivo:linha`. Destino em `nao_tratados`
entra numa linha de aviso: achado, não alterado. Depois pergunte: **Corrigir tudo** / **Revisar item a item** /
**Só o relatório**.

## 4. Corrigir

1. **Catálogo.** Grave `tracking/events.json` na raiz (pergunte a pasta se o projeto já tem lugar para isso):

   ```json
   {
     "facade": { "file": "src/tracking.js", "entries": ["track"] },
     "events": {
       "purchase": {
         "description": "pagamento confirmado",
         "params": ["value", "currency", "plan_slug"],
         "destinations": { "ga4": "purchase", "meta": "Purchase", "umami": "purchase" },
         "previous_names": ["Purchase"]
       }
     }
   }
   ```

   Chaves, eventos e parâmetros em inglês; `description` em português. `previous_names` guarda todo nome antigo
   daquele evento. `facade` diz qual arquivo é o ponto único e quais funções recebem o nome; é obrigatório, porque
   sem ele a conferência não sabe onde olhar. `params` lista o que as chamadas passam; o que a fachada acrescenta
   sozinha a todo evento não entra.

   `destinations` mantém os destinos que o evento já tinha. Um evento que ia só para a Meta continua só na Meta
   (`"destinations": { "meta": "Lead" }`); mandar a mais um destino é pergunta ao usuário, não decisão sua.
2. **Fachada.** Havendo uma, ajuste a do projeto para traduzir pelo catálogo, no estilo dele. Não havendo, copie
   [`assets/fachada.js`](assets/fachada.js). Nos dois casos a fachada precisa de três coisas que o molde mostra:
   evento fora do catálogo não é enviado; a Meta recebe `track` nos eventos padrão dela e `trackCustom` nos outros;
   e um destino bloqueado ou com erro não impede os outros nem quebra a tela.

   O catálogo é carregado do jeito que o projeto já carrega dados. Com empacotador, `import catalog from
   '…/events.json'`. Sem empacotador, o navegador não importa JSON assim: use `fetch` no início da página, ou
   `import … with { type: 'json' }` avisando que só navegador recente aceita. O arquivo `.json` continua sendo a
   fonte, porque é ele que a conferência lê.

   Duas fachadas no mesmo repositório: um catálogo só, com `"facade"` em lista
   (`[{ "file": "…", "entries": ["…"] }, { "file": "…", "entries": ["…"] }]`), e avise da duplicação; não unifique
   por conta própria.
3. **Chamadas.** Troque cada nome antigo pelo do catálogo, leve a área para o parâmetro `area`, tire o dado pessoal
   e passe pela fachada toda chamada direta. O disparo automático de visita (`page_view`, `PageView`) junto do
   carregamento do destino fica onde está. Evento em atributo do HTML continua no atributo, com o nome do catálogo.
   Não mexa no carregamento dos destinos nem em destino de `nao_tratados`: fora do pedido.

## 5. Conferir

```bash
python3 <skill-dir>/scripts/checar.py <raiz do projeto> [--catalogo caminho/events.json]
```

Sai com 0 sem problema e com 2 listando cada um (`regra`, `arquivo`, `detalhe`, e `linha` ou `evento` conforme o
caso). Corrija e rode de novo até sair 0. A regra `fachada` vem primeiro: enquanto o catálogo não apontar para o
arquivo certo, o resto da conferência não vale. Depois rode o build e os testes do projeto, se existirem; quebrou,
desfaça o lote e diga o que falhou.

O 0 prova o que o script enxerga: nome no catálogo, formato, tradução, chave com dado pessoal e parâmetro previsto.
Não prova a forma "objeto + ação no passado" nem o valor dos parâmetros; isso você conferiu no passo 2.

## 6. Fechar

Diga o que mudou, em linguagem simples, e liste o que o usuário precisa refazer **no painel** de cada destino:

- **GA4:** evento renomeado que era evento principal (conversão) perde a marca; marque o nome novo. O histórico fica
  com o nome antigo.
- **Meta:** conversão personalizada e público que usavam o nome antigo precisam apontar para o novo. Evento que
  ia como personalizado e passou a ir como padrão (`Purchase`, `Lead`) muda de tipo no painel: diga quais.
- **Umami:** relatórios e metas que filtram pelo nome antigo.

Entregue a tabela nome antigo → nome novo (ela sai de `previous_names`).

## Não faz

Adicionar destino novo; migrar o histórico; SEO; envio pelo servidor e qualquer token; consentimento de cookies;
mexer no painel das plataformas; trocar a tecnologia de tracking do projeto.
