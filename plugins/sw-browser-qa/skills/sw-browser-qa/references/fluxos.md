# `docs/e2e/fluxos.yml`

```yaml
alvos: { local: http://localhost:8080, homologacao: https://homolog.exemplo.com }
tela: ambas          # desktop (1920x1080, padrão; com --ver, a janela maximizada) | mobile (iPhone 15, 393 px) | ambas
tempo: 10            # segundos de espera por elemento (padrão 10)
login:               # opcional
  sessao: docs/e2e/.auth/{host}.json                   # padrão
  env:
    usuario: E2E_USUARIO                               # nomes das variáveis, nunca o valor
    senha: E2E_SENHA
    pagina: /login                                     # padrão /
    campos: { usuario: "#email", senha: "#senha", entrar: "text=Entrar" }
fluxos:
  - nome: Cadastro de cliente
    telas: ["/clientes"]                               # opcional; usado para "o que mudou"
    passos:
      - abrir: /clientes
      - clicar: "text=Novo cliente"
      - preencher: { "#nome": "Padaria {{rodada}}" }
      - clicar: "text=Salvar"
      - conferir: { texto: "Cliente salvo" }
```

Senha nunca entra no YAML: só o **nome** da variável. `{{rodada}}` vira um código aleatório por execução, para o dado
criado não colidir com o da rodada anterior.

## Verbos (um por passo)

| Verbo | Argumento | O que faz |
|---|---|---|
| `abrir` | caminho ou URL | navega; caminho é resolvido contra o alvo; resposta ≥ 400 falha com `navegacao` |
| `clicar` | seletor | espera o elemento visível e clica |
| `preencher` | `{ seletor: valor }` | limpa e preenche cada campo |
| `selecionar` | `{ seletor: valor }` | escolhe a opção num `<select>` |
| `esperar` | seletor ou segundos | espera o elemento aparecer ou o número de segundos |
| `tecla` | nome da tecla | `Enter`, `Tab`, `Escape`, `Control+A`… |
| `passar` | seletor | deixa o mouse em cima (menus de hover) |
| `rolar` | seletor ou pixels | rola até o elemento ou pelo número de pixels |
| `conferir` | um critério | falha com `conferir` se o critério não for atendido |

Critérios do `conferir`:

| Critério | Exemplo | Passa quando |
|---|---|---|
| `texto` | `{ texto: "Cliente salvo" }` | o texto aparece na página (trecho, sem diferenciar maiúscula) |
| `seletor` | `{ seletor: ".toast-sucesso" }` | o elemento aparece |
| `url` | `{ url: "/clientes/" }` | a URL passa a conter o trecho |
| `ausente` | `{ ausente: ".erro" }` | o elemento não está visível |

## Seletores

Prefira, nesta ordem: `text=Salvar` (o que o usuário lê), `role=button[name="Salvar"]`, `#id` estável,
`[data-testid=salvar]`. Para uma região, encadeie com `>>`: `nav >> text=Relatórios`. Vale o primeiro que casa.

## Um fluxo bom

Curto (até ~10 passos), um objetivo só, termina num `conferir` do resultado que importa para o negócio (não só "a
página abriu"). Não use ação destrutiva de verdade (excluir, pagar) fora de ambiente de teste.
