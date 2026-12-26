# Busca por IA

O nível e a fonte de cada regra estão em `regras.json`, pelo `id`. Os nomes dos robôs estão em `oficiais.json`.

## O que dizer ao dono, com franqueza

O Google declara que não há requisito extra para aparecer nas respostas de IA: basta a página ser indexável e ter o
trecho liberado. Ele também declara que não usa `llms.txt` e que o arquivo não ajuda nem atrapalha na busca dele.
Nesta skill o `llms.txt` é obrigatório por regra da casa: ao acusar a falta, diga as duas coisas.

## Regras

| Regra | O que é | Certo | Errado |
|---|---|---|---|
| `llms_ausente` | o site não tem `llms.txt` | arquivo na raiz pública | nenhum |
| `llms_sem_titulo` | a primeira linha não é `# Nome` | `# Loja Exemplo` | texto solto |
| `llms_item_sem_link` | item de lista sem link numa seção | `- [Preços](https://site/precos): planos` | `- Preços` |
| `llms_link_inexistente` | link do próprio site para rota que não existe | rota da lista de páginas | página removida |
| `robo_de_busca_ia_bloqueado` | robô de busca de IA com `Disallow: /` | robôs de busca livres | `User-agent: OAI-SearchBot` bloqueado |
| `robo_de_treino_bloqueado` | robô de treino bloqueado | escolha do dono | (não é erro) |

## Os três tipos de robô

- **Busca** (`OAI-SearchBot`, `Claude-SearchBot`, `PerplexityBot`): bloquear tira o site das respostas daquela IA.
- **Treino** (`GPTBot`, `ClaudeBot`, `Google-Extended`): bloquear só impede o uso do conteúdo para treinar. É decisão
  do dono; a skill informa e não muda. `Google-Extended` não afeta a busca do Google.
- **A pedido do usuário** (`ChatGPT-User`, `Claude-User`, `Perplexity-User`): a pessoa pediu para abrir a página.
  OpenAI e Perplexity avisam que o `robots.txt` pode não valer para eles.

O script só acusa o robô citado pelo nome com `Disallow: /`. Quando o bloqueio é de `User-agent: *`, o achado é
`robots_bloqueia_tudo`: diga que ele também tira o site das buscas de IA. Grupo com `Allow` ao lado do bloqueio não é
acusado; leia as regras e julgue.

## Criar o `llms.txt`

Parta de `assets/llms.txt`. Formato: `# Nome do site`, uma citação `>` com o resumo, e seções `##` com listas de
`- [nome](endereço): nota`. Só o título é obrigatório. Monte uma seção por área do site com as rotas públicas da
lista de páginas, usando o canonical de cada uma. Rota com parâmetro não entra, a não ser que o dono indique quais
endereços listar. Grave na pasta pública do projeto, a mesma do `robots.txt`. O texto (nome, resumo, notas) é texto
novo: vai para aprovação antes de gravar.
