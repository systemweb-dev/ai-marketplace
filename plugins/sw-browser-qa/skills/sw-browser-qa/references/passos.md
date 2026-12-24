# Os passos do `QA passo`

Um passo por chamada: `QA passo <verbo> <argumento> [--raiz .]`. A tela do desktop é 1920x1080 (com `--ver`, a
janela maximizada); a do mobile é o iPhone 15 (393 px).

## Verbos

| Verbo | Argumento | Exemplo | O que faz |
|---|---|---|---|
| `abrir` | caminho ou URL | `QA passo abrir /clientes` | navega; resposta ≥ 400 falha com `navegacao` |
| `clicar` | seletor | `QA passo clicar "text=Novo cliente"` | espera o elemento visível e clica |
| `preencher` | JSON `{ seletor: valor }` | `QA passo preencher '{"#nome":"Padaria {{rodada}}"}'` | limpa e preenche cada campo |
| `selecionar` | JSON `{ seletor: valor }` | `QA passo selecionar '{"#uf":"SP"}'` | escolhe a opção num `<select>` |
| `esperar` | seletor ou segundos | `QA passo esperar 2` | espera o elemento aparecer ou o número de segundos |
| `tecla` | nome da tecla | `QA passo tecla Enter` | `Enter`, `Tab`, `Escape`, `Control+A`… |
| `passar` | seletor | `QA passo passar "nav >> text=Relatórios"` | deixa o mouse em cima (menus de hover) |
| `rolar` | seletor ou pixels | `QA passo rolar 600` | rola até o elemento ou pelo número de pixels (negativo sobe) |
| `conferir` | JSON com um critério | `QA passo conferir '{"texto":"Cliente salvo"}'` | falha com `conferir` se o critério não for atendido |

Critérios do `conferir`: `texto` (o trecho aparece na página, sem diferenciar maiúscula), `seletor` (o elemento
aparece), `url` (a URL passa a conter o trecho), `ausente` (o elemento não está visível).

`{{rodada}}` vira um código aleatório por sessão, para o dado criado não colidir com o de outra rodada.
`{{env:E2E_NOME}}` vira o valor da variável (ambiente ou `.env` da raiz). Só variáveis que começam com `E2E_`. As que
têm `SENHA`, `PASS`, `PWD`, `SECRET`, `TOKEN` ou `KEY` no nome saem como `***` em toda resposta e relatório, inclusive
dentro de uma URL.

## Seletores

Prefira, nesta ordem: `text=Salvar` (o que o usuário lê e a resposta mostra em `botoes`), `role=button[name="Salvar"]`,
`#id` estável (do código), `[data-testid=salvar]`. Para uma região, encadeie com `>>`: `nav >> text=Relatórios`. Vale
o primeiro que casa.

## A resposta de cada passo

```json
{ "ok": true, "url": "http://localhost:8080/clientes/novo", "titulo": "Novo cliente",
  "botoes": ["Salvar", "Cancelar"], "links": ["/clientes"], "campos": ["Nome", "CPF"],
  "console": [], "rede": [], "estouro": null }
```

- `botoes` (até 20), `links` do mesmo site (até 30) e `campos` (até 20, pelo rótulo, `name` ou `id`): é daqui que sai
  o próximo passo. Lista cortada numa tela grande: use o seletor do código.
- `console` e `rede`: só os erros novos desde o passo anterior. São achados mesmo com `ok: true`.
- `estouro`: a página ficou mais larga que a tela neste passo (`largura` e `tela` em px); senão `null`.
- Na falha (`ok: false`, saída 1): `passo`, `motivo` (`seletor`, `conferir`, `navegacao`, `tempo`), `erro` e `print`
  (o caminho da imagem). A sessão continua aberta: corrija e mande o passo de novo.
- `pendente`: um `conferir` falhou e nenhum `conferir` passou depois. Outro verbo não apaga essa falha: o `fechar`
  vai sair com 1. Só mande um `conferir` diferente se o primeiro estava errado (texto que a tela não usa); se a tela
  é que não mostrou o esperado, é achado.

## Um teste bom

Curto (até ~10 passos), um objetivo só, termina num `conferir` do resultado que importa para o negócio (não só "a
página abriu"). Ação destrutiva de verdade (excluir, pagar) só em ambiente de teste e com o sim do usuário.
