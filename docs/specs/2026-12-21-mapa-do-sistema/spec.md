---
titulo: Mapa do sistema
slug: 2026-12-21-mapa-do-sistema
criado: 2026-12-21
estado: concluido
mapa: 2026-12-19-sw-browser-qa-testar-o-sistema-no-browser
fatia: 3
---

# sw-browser-qa — fatia 3: mapa do sistema

## Objetivo & outcome

Antes de propor ou escolher fluxos, a skill conhece o sistema: um `docs/e2e/mapa.md` lista cada tela, o que ela faz,
as ações, se abriu e se já tem fluxo. Os fluxos novos nascem do mapa, e a coluna Fluxo mostra o que está sem teste
[usuário]. Simples: o agente escreve o mapa; o script só abre as telas [usuário].

## Exploração & decisões

Veio da exploração de ideias de 2026-12-20. As ferramentas de QA com agente varrem o sistema, montam um mapa e só
depois geram testes [doc: https://qa.tech/ai-qa-testing · consultado 2026-12-20]. Decidido [usuário]: o mapa vem do
código, conferido navegando sem janela, fica em `docs/e2e/mapa.md` e só é atualizado quando o dono pede.

## Arquitetura

**Na conversa** (SKILL.md, seção "Mapa"): quando o dono pede ("faz o mapa", "atualiza o mapa") ou quando a skill vai
propor fluxos e o mapa não existe (oferece fazer). Passos: (1) as URLs das telas: com `docs/project/inventory.json` (sw-codebase-guide), a seção
`superficie` aponta os arquivos de rota e o agente lê só esses para tirar as URLs; sem ele, procura as rotas no código
(backend e páginas do front) [usuário];
(2) `QA telas`; (3) escrever o mapa no formato de `references/mapa.md`. Ao usar o mapa, dizer a data e quantos commits
ele tem de atraso; nunca atualizar sozinho. A seção 2 ("Os fluxos") passa a dizer: sem fluxos, parta do mapa (ou
ofereça fazê-lo) em vez de ler as rotas por conta própria.

**Comando:** `qa.mjs telas --raiz . --alvo <url> --rotas /clientes,/clientes/{id}`. Abre cada rota headless no
desktop. Login e `tempo` vêm do `fluxos.yml` quando ele existe: o comando lê só esses dois blocos (um YAML só com
`login`, ainda sem fluxos, vale para o `telas`; o `rodar` continua exigindo fluxos), com a mesma escolha do `rodar`
(sessão, `.env`, ou sai com 2 mostrando o codegen). Sem `fluxos.yml`, abre sem login e com `tempo` 10. Rota com `{…}`: abre a parte antes do primeiro `{` (`/clientes`) e segue o
primeiro link cujo caminho casa com o padrão [usuário]; sem lista ou sem link, sai `abriu: false` com
`motivo: "precisa de id"`. Imprime um JSON (lista) por rota: `rota`, `url` (a URL aberta, inclusive a resolvida pelo `{id}`), `abriu`,
`status` (`null` quando a página nem respondeu), `titulo`, `botoes`
(até 20), `links` internos (até 30), `campos` (rótulo, nome ou placeholder; até 20), `motivo` quando não abriu. Nada
é gravado no projeto além da sessão de login (`docs/e2e/.auth/`, já fora do git), como no `rodar`.

**O mapa:** cabeçalho com data, commit e alvo, e uma tabela `Tela · O que faz · Ações · Abriu · Fluxo`; o formato
completo, com exemplo, fica só em `references/mapa.md`.

**Arquivos:** `scripts/telas.mjs` (novo: resolver a rota e ler a tela), comando em `qa.mjs`, `references/mapa.md`,
seção "Mapa" no SKILL.md.

## Erro

Sem `--alvo`, alvo sem http ou sem `--rotas`: sai com 2. Login a resolver: sai com 2, como no `rodar`. Tela que não
abre (erro de rede, 4xx/5xx, tempo) não para o comando: sai `abriu: false` com o motivo, e o comando termina com 0.

## Testes

`node --test` com o servidor de teste (ganha `/clientes`, com link para `/clientes/7`, e `/clientes/7`): a tela abre e
lista botões, links e campos; `{id}` é resolvido pela lista; rota com `{id}` sem lista sai `precisa de id`; rota que
responde 404 sai `abriu: false` com `status: 404`; YAML só com `login` faz o login e abre a área logada; sem `--rotas` sai com 2. Os 48 atuais continuam verdes.

## Não-objetivos

Clicar nas ações ou descobrir telas sozinho (fatia 4); atualizar o mapa sem pedido; gravar o mapa pelo script; mapa
no mobile.

## Restrição de simplicidade

Um comando e um arquivo pequeno; sem dependência nova; o mapa é uma tabela Markdown escrita pelo agente.

## Appetite

Meio dia; tamanho M.

## Decisões

- **Comando `telas` + mapa escrito pelo agente** [usuário: abordagem A]. Descartados: só código (não confere nada) e
  varredura por cliques (pesada e é a fatia 4).
- **Reaproveitar `docs/project/`** quando existir [usuário]: menos leitura; sem ele, lê o código.
- **`{id}` pela lista** [usuário]: segue o primeiro link que casa; sem lista, marca e segue.
- **Cobertura na coluna Fluxo** [usuário]: o agente cruza com o `abrir` dos fluxos do YAML.

## Restrições verificáveis

| Restrição | Como checar |
|---|---|
| Só grava a sessão de login | teste: sem login, a raiz do projeto de teste não ganha arquivo; com `login.env`, só `docs/e2e/.auth/<host>.json` |
| Sem dependência nova | `VERSOES` em `deps.mjs` continua com `playwright` e `yaml` |

## Suposições

| Suposição | Risco | Como validar |
|---|---|---|
| A lista de uma rota com `{id}` tem link `<a href>` para o detalhe | SPA que navega por clique sem `href` fica "precisa de id" | rodada real num projeto do dono; se acontecer, vira caso da fatia 4 |
| Ler botões, links e campos do DOM basta para o agente dizer o que a tela faz | mapa raso | primeiro mapa num projeto real |

## Decisões da execução

- **Página de erro sem corpo:** o Chrome lança erro em vez de devolver o status; o `telas.mjs` guarda o status da navegação (`ir`) e só relança sem resposta nenhuma. Tela que estoura o tempo depois de a resposta chegar conta como aberta.
- **Redirect:** tela cujo caminho final difere do pedido sai `abriu: false` com `motivo: "redirecionou para <caminho>"` (o caso típico é rodar sem login). A referência do mapa diz para configurar o login e rodar de novo.
- **Ficou de fora:** rota sem `/` inicial com alvo em subcaminho não resolve o `{id}`; o SKILL.md ensina a rota com barra.
