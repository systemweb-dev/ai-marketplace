# Cada página e o compartilhamento

O nível e a fonte de cada regra estão em `regras.json`, pelo `id`. Cite a fonte ao explicar um achado.

**Regras da casa.** `pagina_sem_descricao` e `canonical_ausente` contam como problema por regra da casa. Ao acusar
uma delas, diga isso e diga também que o Google não exige descrição em toda página nem exige canonical.

## Como achar de onde vem o valor

Título, descrição e canonical quase nunca estão escritos na página: vêm de um layout que recebe o valor. O inventário
devolve a expressão (`{{ title }}`, `{% block title %}`, `:content="meta.description"`). Siga a expressão até a origem
(a rota, o controlador, o front matter, o arquivo de traduções) e escreva na lista de páginas o valor final de cada
rota. O valor também pode ser definido no código do servidor, por um auxiliar que o controlador chama (por exemplo,
uma chamada encadeada que define título e canonical): procure no código onde a variável ou o auxiliar do layout é
alimentado. Não achou a origem: deixe o campo vazio na lista e diga no relatório "não deu para conferir", com o motivo.

Rota com parâmetro (`/blog/:slug`): escreva na lista a expressão que monta o valor (`{{ post.title }} | Site`); valor
com expressão não é comparado com o das outras rotas. O endereço base do canonical é o de produção: tire do
`README`, da configuração de produção ou do sitemap, nunca do ambiente local; não achou, pergunte.

## O que a saída 0 prova

O script confere a lista **contra os arquivos**, para a lista não virar promessa:

- Lista com título, descrição ou canonical, e nenhum arquivo da página (o dela e os de `shared`) com a marca: acusa a
  regra de ausência. Se quem escreve a marca é o código (um auxiliar do servidor, `useHead`, metadados da rota),
  declare o campo em `"set_in_code": ["title"]` na página. O script para de cobrar a marca e devolve a rota em
  `nao_conferidos`: no relatório, mostre para cada uma o arquivo e a linha do código que define o valor.
- Valor escrito no próprio arquivo da página diferente do da lista: `lista_diverge_do_arquivo`. Corrija a lista ou
  grave a mudança que faltou.

O que continua sendo palavra sua: o valor de cada rota quando ele vem de variável. Por isso só escreva na lista o que
você leu na origem.

Projeto sem padrão (cada página repete o `<head>` inteiro, ou nenhuma tem): recomende um ponto único, do jeito da
tecnologia do projeto: um layout com blocos, um componente de cabeçalho, ou os metadados na definição da rota.
Mostre o exemplo em código na pergunta e só crie com o sim.

## Regras

| Regra | O que é | Certo | Errado |
|---|---|---|---|
| `pagina_sem_titulo` | página pública sem `<title>` | `<title>Preços \| Loja</title>` | sem a marca, ou vazia |
| `titulo_repetido` | duas rotas com o mesmo título | um título por página | `Loja` em todas |
| `pagina_sem_descricao` | página pública sem `<meta name="description">` | uma frase que resume a página | sem a marca |
| `descricao_repetida` | a mesma descrição em rotas diferentes | uma por página | a do site em todas |
| `canonical_ausente` | página pública sem `<link rel="canonical">` | o endereço completo da própria página | sem a marca |
| `canonical_de_outra_pagina` | o canonical aponta para outra rota | `/precos` aponta para `/precos` | toda página aponta para a inicial |
| `canonical_duplicado` | dois canonicals no mesmo arquivo | um só | layout e página declarando |
| `viewport_ausente` | nenhum arquivo declara o viewport | `<meta name="viewport" content="width=device-width, initial-scale=1">` | sem a marca |
| `imagem_sem_alt` | `<img>` sem `alt` | `alt="Vitrine da loja"`; enfeite leva `alt=""` | sem o atributo |
| `link_sem_href` | `<a>` sem `href` | `<a href="/precos">` | `<a onclick="ir()">` |
| `pagina_fora_da_lista` | arquivo com cara de página fora da lista | entra em `pages`, `shared` ou `not_pages` | esquecido |
| `lista_de_paginas_invalida` | a lista não abre ou está fora do formato | o formato do passo S2 | `"shared": null`, arquivo que não existe |
| `lista_diverge_do_arquivo` | a lista diz um valor e o arquivo da página diz outro | lista igual ao arquivo | título anotado e não gravado |
| `arquivo_nao_lido` | arquivo acima de 2 MB, que o script não abre | conferir à mão, ou `not_pages` se não é página | ignorar |
| `og_incompleto` | faltam marcas obrigatórias do Open Graph | `og:title`, `og:type`, `og:image` e `og:url` | só o título |
| `h1_ausente_ou_repetido` | página sem `<h1>` ou com mais de um | um `<h1>` | nenhum, ou vários |
| `lang_ausente` | `<html>` sem `lang` | `<html lang="pt-BR">` | sem o atributo |
| `twitter_ausente` | sem `twitter:card` | `summary_large_image` | sem a marca |
| `tamanho_de_titulo_e_descricao` | texto muito curto ou muito longo | cabe numa linha de resultado | um parágrafo |

## Texto novo

Só para o que falta. Leia a página, proponha título e descrição e mostre tudo numa lista (rota, título, descrição)
para o dono aprovar ou editar antes de gravar. `alt` de imagem e `name` de dado estruturado novos também são texto
novo e entram na mesma lista. Título: o assunto da página e o nome do site. Descrição: o que a
pessoa encontra ali, sem promessa que a página não cumpre. Texto que já existe não é reescrito, mesmo fraco: se
estiver repetido, o achado é `titulo_repetido` e a pergunta é qual página fica com ele.

## Decisões que não são suas

- **Imagem do `og:image`:** use a que o projeto já tem para isso (capa, logotipo em tamanho grande). Não tem: pergunte
  qual usar; não invente endereço de imagem.
- **Destino de um `<a>` sem `href`:** leia a função que o clique chama. Se o destino é uma rota, proponha o `href`
  mantendo o clique; se não dá para saber, pergunte.
- **Página de erro (404, 500):** vai em `not_pages`.

## O que o script não vê

Imagem de 1 por 1 ponto ou com `display:none` (pixel de rastreamento) não é cobrada. `og:url` e as outras marcas
obrigatórias contam como ausentes quando o `content` está vazio no arquivo; valor que sai vazio só em algumas rotas
(variável sem valor) é conferência sua. Título herdado do layout sem a página definir o seu aparece como
`titulo_repetido`, desde que você escreva na lista o valor que cada rota realmente recebe.

`imagem_sem_alt` e `link_sem_href` pulam marca com atributos espalhados (`{...props}`, `v-bind="attrs"`). Viewport e
Open Graph são conferidos no projeto inteiro, não por página: se o site tem dois layouts e só um declara, confira à mão. `h1_ausente_ou_repetido` e `lang_ausente` só são conferidos em página que traz o próprio `<html>`; em página que estende um layout, confira à mão.
