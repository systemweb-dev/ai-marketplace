# Rastreamento e indexação

O nível e a fonte de cada regra estão em `regras.json`, pelo `id`.

## Onde ficam os arquivos

O inventário acha `robots.txt` e `sitemap*.xml` gravados no projeto. Muitos sites geram os dois por uma rota. Sem
arquivo, procure a rota (`robots.txt`, `sitemap` no código); se ela existe, leia o código que monta a resposta e
julgue por ele: o script vai dizer `sem_robots` ou `sem_sitemap`, e o relatório explica que são gerados. Com sitemap
gerado por rota, `sitemap_rota_inexistente` e `rota_fora_do_sitemap` passam a ser conferência sua: compare a lista de
rotas que o código do sitemap percorre com as rotas públicas da lista, e diga no relatório que foi à mão.

O `noindex` também pode ser enviado como cabeçalho HTTP (`X-Robots-Tag`), pelo código ou pela configuração do
servidor. O inventário não vê cabeçalho: procure `X-Robots-Tag` no código e julgue pela mesma regra da marca meta.

**Regras da casa.** `sitemap_rota_inexistente` e `rota_fora_do_sitemap` contam como problema por regra da casa. Ao
acusar uma delas, diga isso e diga também que o Google só orienta listar os endereços que você quer nos resultados.

## Regras

| Regra | O que é | Certo | Errado |
|---|---|---|---|
| `robots_bloqueia_tudo` | `User-agent: *` com `Disallow: /` | bloquear só o que é privado | o arquivo do ambiente de teste em produção |
| `robots_bloqueia_recursos` | bloqueio de estilo ou script | deixar `/assets` livre | `Disallow: /assets/` |
| `sitemap_invalido` | o sitemap não é um XML válido | abre sem erro | marca sem fechar |
| `sitemap_rota_inexistente` | endereço no sitemap que não é rota | só rotas que respondem | página removida |
| `rota_fora_do_sitemap` | rota pública fora do sitemap | toda rota pública fixa | página nova esquecida |
| `noindex_em_pagina_publica` | `noindex` ou `nosnippet` em página pública | só em página que não deve aparecer | herdado do layout |
| `hreflang_sem_volta` | idioma alternativo sem a volta | A aponta para B e B para A | só A aponta |
| `sem_robots` | o site não tem `robots.txt` | arquivo simples com o sitemap | nenhum |
| `sem_sitemap` | o site não tem sitemap | um arquivo ou uma rota | nenhum |

## O que é página pública

Pública é a rota que o dono quer nos resultados de busca. Login, painel, carrinho, página de agradecimento e landing
page de campanha com `noindex` de propósito não são: levam `"public": false`, e aí título, descrição, canonical e
sitemap deixam de ser cobrados nelas. Na dúvida, pergunte.

## Perguntar antes de mexer

`noindex_em_pagina_publica` e os bloqueios do `robots.txt` podem ser de propósito. Pergunte item a item, mostrando a
linha e as rotas que aquele arquivo atende (um `noindex` num layout vale para todas as páginas que o usam). `noindex`
e `nosnippet` também tiram a página das respostas de IA do Google: diga isso na pergunta.

Se for de propósito: página que não é pública leva `"public": false`; e o arquivo onde o `noindex` está escrito entra
em `"noindex_ok"` na lista, o que vale também para layout compartilhado. Só ponha um arquivo em `noindex_ok` com a
resposta do dono, e diga no relatório quais ficaram lá.

O script cobra `noindex`, `nosnippet`, `none` e `max-snippet:0` escritos na marca. Não cobra valor montado pelo
código (`content="{{ indexavel ? 'index' : 'noindex' }}"`): leia a condição e julgue. `noindex` fixo dentro de um
`{% if %}` é acusado como se valesse sempre: leia a condição; estando certa, o arquivo vai para `noindex_ok`.
Canonical e `noindex` na mesma resposta se contradizem (variação com filtro ou paginação): acuse à mão.

**`Disallow` e `noindex` na mesma página se anulam.** Bloqueada no `robots.txt`, a página não é lida e o `noindex`
dela nunca é visto: ela pode continuar aparecendo, sem descrição. Achou os dois na mesma rota: mostre o conflito e
pergunte qual fica (para sair da busca, fica o `noindex` e sai o `Disallow`).

## Idiomas

`hreflang` só é cobrado em site com mais de um idioma. O inventário lista as marcas; a conferência da volta é sua:
para cada par, abra a página de destino e veja se ela aponta de volta.

## Rotas com parâmetro

Na lista de páginas, escreva a rota com o parâmetro (`/blog/:slug`). Ela não é cobrada no sitemap, e os endereços
reais dela (`/blog/primeiro-post`) são aceitos. Variação por parâmetro de consulta (`?pagina=2`, `?cor=azul`) não
entra na lista: é a mesma rota.
