---
name: sw-seo-tracking
description: >-
  Confere e padroniza SEO e tracking de marketing de qualquer aplicação web, pelo código. SEO: título, descrição e
  canonical de cada página, Open Graph, texto alternativo, robots.txt, sitemap, noindex, dado estruturado (schema.org
  em JSON-LD ou microdata), robôs de busca de IA e llms.txt, com relatório em dois níveis (problema com fonte oficial
  e opcional) e correção com aprovação. Tracking: acha os eventos enviados a Google Analytics 4, Meta Pixel, Umami,
  TikTok, Google Ads e LinkedIn, mostra o que está fora do padrão (nome misturado, evento genérico, dado pessoal,
  chamada fora do ponto único) e corrige, deixando um nome por evento, um catálogo que traduz para cada destino e uma
  fachada única; e liga o pixel de um destino de anúncio novo (TikTok, Google Ads ou LinkedIn) no projeto, pedindo
  só o identificador público. Use SEMPRE que
  o pedido for sobre SEO ou eventos de marketing no código — "faz uma varredura de SEO", "analisa os títulos e as
  descrições", "confere o schema", "o site aparece nas buscas de IA?", "cria o llms.txt", "o robots.txt está certo?",
  "falta página no sitemap?", "audit the SEO", "padroniza o tracking", "os eventos estão misturados", "que eventos
  este projeto envia?", "tem e-mail indo para o Google?", "cria o catálogo de eventos", "audit analytics events",
  "liga o pixel do TikTok", "adiciona a conversão do Google Ads", "coloca a tag do LinkedIn", "manda os eventos
  também para o TikTok". NÃO use para: migrar o histórico de eventos nem ligar Plausible, PostHog ou Matomo (ainda
  não faz), envio pelo servidor, consentimento de cookies, criar campanha ou configurar o painel das plataformas,
  medir velocidade, pesquisar palavras-chave, reescrever o conteúdo das páginas nem abrir o site no ar. Interação em
  português, toda decisão via AskUserQuestion.
---

# SEO e tracking

Duas partes, para qualquer aplicação web: **tracking** (um nome por evento, traduzido para cada destino, sem dado
pessoal) e **SEO** (o que o buscador e as buscas por IA precisam em cada página). Siga o jeito do projeto, não um
framework.

**Comece perguntando** o que conferir: **Tracking** / **SEO** / **Ambos**. Pule a pergunta quando o pedido já disser
(quem pede "confere o schema" quer SEO). Tracking são os passos 1 a 6; SEO é a Parte 2, no fim. Em **Ambos**, faça
tracking inteiro e depois SEO.

Em **Tracking**, pergunte em seguida: **Padronizar** / **Ligar um destino**. Padronizar são os passos 1 a 6. Ligar
um destino (TikTok, Google Ads ou LinkedIn) é a seção própria, depois do passo 6. Pule a pergunta quando o pedido já
disser ("liga o pixel do TikTok").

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

Devolve em JSON: `destinos` (GA4, Meta, Umami, TikTok, Google Ads e LinkedIn, com os arquivos e os identificadores),
`nao_tratados` (destinos que esta versão só avisa), `fachadas` (o arquivo que repassa o evento a dois destinos ou
mais, as funções de entrada e quem só repassa para ela), `eventos` (nome, arquivo, linha, origem, parâmetros) e
`pessoais` (chave com dado pessoal).

- `origem` diz por onde o evento sai: `ga4`, `meta`, `umami`, `tiktok` ou `linkedin` (chamada direta ao destino),
  `fachada` (passa pelo ponto único) ou `atributo` (nome escrito num atributo do HTML, como `data-umami-event` ou o
  `data-*` que a fachada lê). Conversão direta do Google Ads aparece como `ga4` com o nome `conversion`; a do
  LinkedIn traz o número da conversão no lugar do nome.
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
[`umami.md`](references/destinos/umami.md), [`tiktok.md`](references/destinos/tiktok.md),
[`google-ads.md`](references/destinos/google-ads.md), [`linkedin.md`](references/destinos/linkedin.md)); leia a ficha
dos destinos que o projeto usa.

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
   e um destino bloqueado ou com erro não impede os outros nem quebra a tela. Ao copiar o molde, apague de
   `senders` os destinos que o projeto não usa.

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
   Não mexa no carregamento dos destinos ao padronizar (isso é **Ligar um destino**) nem em destino de
   `nao_tratados`.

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

## Ligar um destino

Para TikTok, Google Ads ou LinkedIn. Leia a ficha do destino antes: [`tiktok.md`](references/destinos/tiktok.md),
[`google-ads.md`](references/destinos/google-ads.md), [`linkedin.md`](references/destinos/linkedin.md).

**L1. Inventário.** Rode o `inventario.py` e mostre os destinos em uso: os que têm identificador (`ids`) ou estão
em `destinations` do catálogo. Destino que aparece só no arquivo do ponto único, sem identificador, é sobra do molde,
não uso; e `ga4` sem identificador num site que só tem `AW-…` é o Google Ads. Sem catálogo ou sem ponto único: diga
que é preciso padronizar antes e ofereça (**Padronizar agora** / **Parar**). Pergunte qual destino ligar. Mais de um
destino no mesmo pedido: faça L2 e L3 para cada um e mostre uma tabela só.

**L2. Carregamento.** Ache onde o projeto já carrega os outros destinos (layout, componente de cabeçalho); mais de
um lugar ou nenhum: pergunte.

- **Google Ads:** peça o id `AW-…`. A linha `gtag('config', 'AW-…')` sozinha só serve quando a página já define a
  função (`function gtag(){dataLayer.push(arguments);}`); ter só o `<script src="…/gtag/js">` não basta, e a linha
  daria erro no navegador. Sem a definição, use o molde inteiro da ficha, sem repetir o `<script src>` que já existe.
- **TikTok e LinkedIn:** peça que o dono cole o trecho que o painel gerou. Grave o trecho numa pasta temporária
  (`mktemp -d`, ou a pasta temporária que o ambiente permitir), nunca no projeto, e confira:

  ```bash
  python3 <skill-dir>/scripts/conferir_trecho.py tiktok <pasta temporária>/trecho.html
  ```

  Saída **2**: mostre o `motivo` e peça outro trecho; não edite o trecho para fazê-lo passar. Recusado por segredo:
  avise que o token ficou exposto na conversa e que vale trocar no painel. Saída **0**: coloque o trecho como veio
  (ajustar o recuo pode; o conteúdo não). O do LinkedIn vai antes do fim do `<body>`; o do TikTok, onde o painel
  indicar ou, na falta, junto dos outros destinos.

  Sem o trecho, não ligue o destino: não escreva o carregamento de memória nem grave nada dele; diga o que o dono
  precisa trazer do painel. Com o trecho do LinkedIn e nenhuma conversão criada, pergunte se carrega só a marca.

Identificador que vem de variável de ambiente ou de gerenciador de marcas não aparece no código: declare o destino
em `"loaded_elsewhere": ["tiktok"]` no catálogo, só com a confirmação do dono de que o carregamento existe.

**L3. Eventos.** Monte a tabela evento por destino e peça aprovação:

- **TikTok:** proponha os eventos com par na ficha. Os outros entram numa lista para o dono marcar; o padrão é
  **não enviar**, e diga que evento próprio não serve para otimizar campanha.
- **Google Ads:** para cada evento que o dono quer medir, peça o `send_to` (`AW-…/…`) que o painel gerou.
- **LinkedIn:** para cada evento, peça que cole o código da conversão e tire o número com
  `conferir_trecho.py linkedin_conversao`. Saída **2**: o painel mudou o formato; pare, mostre o código colado e
  o que o ponto único envia, e não grave.

Evento sem rótulo ou sem número não vai para aquele destino. Dado pessoal segue a regra de sempre; não ligue o
envio de e-mail do visitante (`ttq.identify`, `lintrk("setUserData", …)`), que a conferência acusa como
`dado_pessoal`.

**L4. Gravar.** Acrescente o destino em `destinations` dos eventos aprovados e, em `senders` do ponto único, o
envio só dos destinos ligados agora (o do molde [`assets/fachada.js`](assets/fachada.js)).

**L5. Conferir.** Rode o `checar.py` até sair 0. `destino_sem_carregamento`: o catálogo cita um destino, ou uma
conta do Google Ads, cujo identificador não está no projeto. `destino_sem_envio`: o catálogo cita um destino que o
ponto único não envia. Depois rode o build e os testes do projeto, se existirem.

**L6. Fechar.** Diga o que só se vê no painel: se os eventos estão chegando (o depurador de cada plataforma) e as
conversões que o dono ainda precisa criar lá. Apague a pasta temporária.

# Parte 2: SEO

Leia a ficha do grupo antes de julgar ou corrigir cada coisa: [`references/seo/pagina.md`](references/seo/pagina.md),
[`references/seo/rastreamento.md`](references/seo/rastreamento.md),
[`references/seo/busca-por-ia.md`](references/seo/busca-por-ia.md) e
[`references/seo/dado-estruturado.md`](references/seo/dado-estruturado.md). O nível e a fonte de cada regra estão em
[`references/seo/regras.json`](references/seo/regras.json). A skill não grava nada seu no projeto: o relatório fica
no chat e a lista de páginas numa pasta temporária do sistema.

## S1. Inventário

```bash
python3 <skill-dir>/scripts/seo_inventario.py <raiz do projeto>
```

Devolve fatos, sem opinar: por arquivo, `titles`, `metas`, `canonical`, `og`, `h1`, `lang`, imagens sem `alt`, links
sem `href`, blocos `jsonld` e `microdata`; e o que leu de `robots.txt`, sitemap e `llms.txt`. Valor montado pelo
código vem como a expressão (`{{ title }}`). Rode na pasta da aplicação.

## S2. Descobrir o padrão e montar a lista de páginas

Descubra como o projeto define título, descrição e canonical (layout com blocos, componente de cabeçalho, metadados
na rota) e quais rotas são públicas. O valor pode vir do código do servidor (um auxiliar chamado pelo controlador),
e sitemap, `robots.txt` e `noindex` podem ser gerados por rota ou enviados por cabeçalho: o inventário não vê isso,
procure no código. Projeto sem padrão: recomende um, conforme a tecnologia dele. Nenhuma página pública achada:
pare e pergunte onde ficam.

Grave a lista numa pasta temporária do sistema (`mktemp -d`), nunca no projeto:

```json
{
  "pages": [{ "route": "/precos", "file": "templates/precos.html", "public": true,
              "title": "Preços | Site", "description": "Compare os planos.", "canonical": "https://exemplo.com/precos",
              "set_in_code": [] }],
  "shared": ["templates/base.html"],
  "not_pages": ["templates/emails/aviso.html"],
  "noindex_ok": []
}
```

`title`, `description` e `canonical` são o valor final de cada rota, depois de seguir a expressão até a origem; o que
não deu para resolver fica vazio e vai para o relatório como "não deu para conferir". `shared` são layouts e
parciais. `not_pages` são arquivos com cara de página que não são página (e-mail, página de erro). Rota com
parâmetro: `/blog/:slug`. `"public": false` é para a rota que o dono não quer na busca (login, painel).
`set_in_code` lista os campos que o código escreve sem marca no arquivo, e `noindex_ok` os arquivos com `noindex` de
propósito, só com a resposta do dono: as fichas de página e de rastreamento explicam os dois.

## S3. Conferir e mostrar

```bash
python3 <skill-dir>/scripts/seo_checar.py <raiz do projeto> --paginas <pasta temporária>/paginas.json
```

Sai **0** sem problema e **2** com problema, em duas listas: `problemas` e `opcionais`. Saída 2 sem JSON, com `uso:`
no erro, é chamada errada. Some ao resultado o que só você confere: as regras com `"confere": "agente"`, os campos
que ficaram vazios na lista e as rotas de `nao_conferidos` (para cada uma, o arquivo e a linha do código que define o
valor).

**O 0 prova o que o script leu nos arquivos**, não o valor que você escreveu na lista para uma variável: a ficha de
página diz o que ele cruza.

Mostre no chat, por grupo, com arquivo e linha (achado do site inteiro vem sem linha): primeiro **Problemas**, cada um com a fonte; depois **Opcionais**,
dizendo que são costume do mercado e não contam como erro. Algumas regras são problema por **regra da casa**
(`"casa": true` no arquivo de regras: `llms.txt`, página sem descrição, página sem canonical e sitemap fora de
sincronia): ao mostrar cada uma, diga que é regra da casa e o que a fonte oficial declara. Depois pergunte:
**Corrigir tudo** (todos os problemas; opcional não entra) / **Revisar item a item** / **Só o relatório**.

## S4. Corrigir

- Siga o padrão do projeto; não crie um segundo jeito de definir título ou descrição.
- **Texto novo** (título, descrição, `llms.txt`) vai numa lista para aprovar ou editar antes de gravar. Texto que
  existe não é reescrito.
- Dado estruturado novo é JSON-LD. Microdata que funciona fica.
- `noindex`, `nosnippet` e bloqueio no `robots.txt` só mudam item a item, com a linha na pergunta.
- Opcional só é corrigido se o dono pedir.
- `llms.txt` e sitemap novos vão para a pasta pública do projeto: são arquivos do site, não da skill.

## S5. Conferir de novo

Atualize a lista de páginas com os valores novos e rode o `seo_checar.py`. Só diga que terminou com saída **0**, ou
dizendo quais problemas o dono escolheu manter. `lista_de_paginas_invalida` e `pagina_fora_da_lista` se resolvem na
lista, não no projeto. Havendo build ou testes no projeto, rode; quebrou, desfaça o lote.

## S6. Fechar

Diga o que mudou e o que só se vê com o site no ar: como o Google mostra cada página (Search Console, inspeção de
URL), o teste de resultados enriquecidos do Google para o dado estruturado e o depurador de compartilhamento de cada
rede. Apague a pasta temporária.

## Não faz

Ligar destino que não seja TikTok, Google Ads ou LinkedIn; criar conversão no painel; migrar o histórico; envio pelo
servidor e qualquer token; consentimento de cookies; mexer no painel das plataformas; trocar a tecnologia de tracking
do projeto; abrir o site no ar; medir velocidade; pesquisar palavras-chave; reescrever texto que já existe; converter
microdata em JSON-LD sem pedido; gravar relatório ou lista de páginas no projeto.