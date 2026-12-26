# Dado estruturado

O nível e a fonte de cada regra estão em `regras.json`, pelo `id`.

## O vocabulário e os dois jeitos de escrever

Schema.org é o vocabulário (`Product`, `Article`, `name`). JSON-LD e microdata são dois jeitos de escrever as mesmas
palavras na página. O Google recomenda JSON-LD. Leia os dois; ao criar, escreva JSON-LD. Microdata que funciona fica
como está, a não ser que o dono peça para converter.

## Regras

| Regra | O que é | Certo | Errado |
|---|---|---|---|
| `jsonld_invalido` | o bloco não é um JSON válido | abre com `json.loads` | vírgula sobrando |
| `jsonld_campo_obrigatorio` | falta campo obrigatório do tipo | `Product` com `name` | `Product` só com preço |
| `conteudo_invisivel` | marca o que não aparece na tela | o preço do bloco é o da página | avaliação que a página não mostra |
| `tipo_aposentado` | tipo que o Google deixou de destacar | (não é erro) | esperar destaque de `FAQPage` |
| `sem_dado_estruturado` | o site não tem nenhum | o tipo que cabe na página | nenhum |

## O que é seu

- `conteudo_invisivel`: compare cada valor do bloco com o que a página mostra.
- Bloco montado pelo código (`"name": "{{ produto.nome }}"`), ou escrito inteiro por uma função
  (`{JSON.stringify(schema)}`, `{!! json_encode($schema) !!}`): o script não cobra campo nem acusa JSON inválido.
  Leia a origem e confira à mão, inclusive avaliação (`aggregateRating`) e busca (`SearchAction`) que a página não tem.
- `obrigatorios` de `oficiais.json` cobre só os tipos mais comuns. Para outro tipo, abra a página dele na
  documentação do Google antes de afirmar que falta algo.

## Sugerir um tipo

Só sugira tipo que a página sustenta: `Organization` na inicial; `BreadcrumbList` onde há trilha de navegação;
`Article` em notícia e post; `Product` em página de produto com preço; `LocalBusiness` em negócio com endereço.
Tipo aposentado não entra em sugestão. Dado estruturado não é exigido para as respostas de IA do Google.
