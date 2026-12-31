# Allowlist de comandos (read-only)

Fonte da verdade no código: `scripts/lib/coletores/docker_allowlist.py` (o `runner` só executa o que passa aqui).
Match sobre os **dois primeiros tokens** após `docker` — par `(noun, verb)`.

## Permitidos `(noun, verb)`
`(context, ls)` · `(context, inspect)` · `(info, -)` · `(version, -)` · `(node, ls)` ·
`(node, inspect)` · `(node, ps)` · `(service, ls)` · `(service, ps)` · `(service, inspect)` · `(ps, -)` ·
`(container, inspect)` · `(network, ls)` · `(network, inspect)` · `(secret, ls)` ·
`(config, ls)` · `(image, ls)` · `(system, df)`

## Forma exata, fora dos pares
`docker inspect --type task --format '{{.Status.ContainerStatus.ContainerID}}' <id da task>`

É o que liga o container do exporter de nó ao hostname. O tipo e o formato são fixos, e só o id
varia. Qualquer outro `docker inspect` é recusado: outro `--type` lê config ou secret, e outro
`--format` devolveria o `Env` da task.

`docker exec <container> <comando do catálogo>`

É a leitura de filas sem senha, a última fonte depois da API e do exporter. O comando é uma forma
exata de `references/execs/<familia>.toml`, conferida token a token, com o id do container em
hexadecimal e nada entre `exec` e o id: sem flag, sem `-it`, sem `sh -c`, sem argumento livre. A
única vaga é o vhost, que vem da saída do próprio comando e passa por validação. Só serviço cujo
produto está no catálogo recebe `exec`, e catálogo inválido recusa todos. O id sai de
`docker ps --filter label=com.docker.swarm.service.name=<serviço> --format '{{.ID}}'`, com o
cluster escolhido por `DOCKER_CONTEXT`, e container em outro nó fica sem dados.

## Proibidos explicitamente (mesmo parecendo "leitura")
`logs`, `cp`, `export`, `save`, `events`, `stats` (streaming/só 1 nó), `exec` fora do catálogo,
**`config inspect`** (devolve o VALOR do config), `secret inspect`, `swarm join-token`
(vaza token de entrada no cluster), `inspect` genérico, e **todo verbo mutante**
(`rm`, `kill`, `restart`, `create`, `update`, `scale`, `prune`, `build`, `rmi`, `promote`, `demote`…).

## Regras de ouro
- **Nunca** `shell=True`; sempre args-array (sem injeção via nome de objeto).
- Seleção de cluster via **env `DOCKER_CONTEXT`** — a flag `--context`/`-H` é bloqueada (viraria "noun").
- Qualquer par fora da allowlist → exceção (não executa).

## Egresso HTTP autenticado (`admin_http`)

A única chamada de rede da skill que leva credencial. Tudo passa por
`lib/http_get.get_autenticado`, e nenhum outro módulo monta header de autenticação.

| O que | Como |
|---|---|
| Método | `GET`, sempre — fixado no código de `get_autenticado`, sem parâmetro que o troque |
| Destino | só `(host, porta)` da `admin_url` declarada e confirmada na rodada; outra porta do mesmo host é recusada |
| Caminhos | só os de `references/apis/<familia>.toml`. O carregador (`lib/catalogo_api.py`) recusa `//`, `..`, esquema absoluto, rota de escrita (`contents`, `purge`, `publish`, `actions`…), rota GET que devolve segredo (`definitions`, `users`, `permissions`, `parameters`, `connections`…) e qualquer parâmetro que não seja `columns` |
| Credencial | objeto `Credencial`, amarrado a (alvo, host, porta); `get_autenticado` chama `.para(url, alvo)` e recusa par solto ou string |
| Senha na URL | recusada em `check_allowed` (todas as funções de rede) e ao ler o `alvos.toml` |
| Origem da senha | `~/.config/sw-infra-audit/keys.env` (ou variável de ambiente), pelo **nome** que está em `senha_env`; o valor é lido só por `lib/credencial.py` |
| Redirect | não é seguido — o header não viaja para outro host |
| Resposta acima de 4 MB | recusada com o motivo dito, nunca cortada em silêncio |

## Egresso de logs (`logql`)

Anônimo, pelo mesmo `lib/http_get.py`, para as URLs mais acessadas e os pedidos de arquivo secreto.

| O que | Como |
|---|---|
| Método | `GET`, sempre |
| Destino | só `(host, porta)` da `logs_url` do alvo docker, declarada e confirmada na rodada |
| Caminho | só `/loki/api/v1/query_range`; o carregador (`lib/catalogo_logs.py`) recusa qualquer outra rota. E `/metrics`, só para a memória em uso |
| Consulta | a de `references/logs/<familia>.toml` e as fixas de `lib/leitura_acessos.py`, sempre terminadas em `line_format`; nada vem do `alvos.toml`. A única parte variável é o nome do site na página inicial, que só entra com forma de domínio |
| Parâmetros | `query`, `start`, `end`, `limit` (5000 nas URLs, até 1000 nos arquivos secretos) e `direction` |
| Primeiro erro, ou memória acima de 70% do limite | encerra a leitura e tranca aquele Loki até o fim da rodada |
| Quantidade | até 24 consultas para as URLs e até 20 para os arquivos secretos, uma por vez |
| Redirect | não é seguido |
| Resposta acima de 32 MB por janela (8 MB nos arquivos secretos) | recusada com o motivo dito, nunca cortada em silêncio |
| Linha bruta | nunca lida, gravada ou impressa; `Cookie` e `Authorization` não saem da consulta |

## Egresso das ferramentas citadas (`explorar.py`)

Alvo `tipo = "ferramenta"`: a IA escolhe o caminho, e o script decide se ele pode ser lido.

| O que | Como |
|---|---|
| Método | `GET`, sempre, por `lib/http_get.get_autenticado` |
| Destino | só `(host, porta)` e o caminho-base da `url` declarada, confirmada na rodada e igual ao `onde` do `report.json` |
| Caminhos recusados | os que sairiam da base (`..`, `//`, `\`, também codificados) e os que têm um segmento `logout`, `signout`, `push`, `proxy`, `delete`, `restart`, `reload`, `shutdown`, `trigger`, `secret`, `secrets` ou `flush_shutdown` |
| Quantidade | `max_leituras` por rodada (padrão 50, até 500), contada antes do `GET` em `ferramentas.json` |
| Credencial | `chave_env` no `keys.env`, amarrada a (alvo, host, porta); modos `bearer`, `basic` e `cabecalho` |
| Redirect | não é seguido |
| Resposta | até 4 MB lidos, limpos de segredo por `lib/limpeza.py` e cortados em 24 mil caracteres por chamada; o corpo nunca vai a disco |

## Perfil ssh

Molde único: `ssh -o BatchMode=yes -o ConnectTimeout=<n> -o RemoteCommand=none -o RequestTTY=no
[-p <porta>] <usuario@host> <comando>`. O comando é um texto literal de `references/host/linux.toml`;
o runner recusa qualquer outro antes do subprocesso. O texto passa pelo shell de login do servidor, e
por isso o catálogo proíbe `;`, `|`, `&`, `$`, crase, `<`, `>`, `%` e quebra de linha.

A leitura do registro de entradas acrescenta `-o ControlMaster=no -o ControlPath=none`: ela precisa de uma conexão
nova, porque é a entrada dela no registro que prova que a leitura funcionou. As leituras de chaves, tarefas e containers
acrescentam `-o LogLevel=ERROR`, para o aviso de boas-vindas do servidor não se misturar aos erros do comando.

## Moldes e vagas (alvo host)

Além dos comandos literais, `references/host/linux.toml` tem a tabela `[molde]`, e cada catálogo de
`references/produtos-host/` tem o `[cliente]` por modo de leitura. Molde é comando com vaga: o runner
recebe molde e vagas, confere que o molde está num catálogo e monta o comando com `lib/vagas.py`, antes
do subprocesso.

| Vaga | De onde vem | Validação |
|---|---|---|
| `{sql}` | literal de um catálogo de produto | precisa ser uma consulta de catálogo, sem `"`, `$`, crase, `\`, `%`, `<`, `>` ou quebra de linha; no molde, sempre entre aspas duplas |
| `{unidade}` `{container}` | `origem` do componente, sem o `tipo:` | `[A-Za-z0-9][A-Za-z0-9._@:-]{0,127}` |
| `{porta}` | `portas` do componente ou `porta_padrao` do catálogo | inteiro de 1 a 65535 |
| `{colecao}` | resposta do Qdrant | `[A-Za-z0-9_-]{1,64}`; fora disso o item é pulado e dito |
| `{arquivos_de_chaves}` `{arquivo_de_chaves}` | `sshd -T` e a lista de contas do servidor | a mesma de `{backup_pasta}`, em cada caminho |
| `{containers}` | ids do `docker ps` | `[0-9a-f]{12,64}`, em cada um |
| `{backup_pasta}` | `alvos.toml` | absoluto, `[A-Za-z0-9._/-]`, sem `..` |

O processo não tem vaga: `ps -e -o comm=,rss=,etimes=` é literal e o filtro pelo nome é feito na skill.
A senha do MariaDB/MySQL vai pelo stdin do ssh (`--defaults-extra-file=/dev/stdin`); sem ela, o stdin
do ssh é fechado (`/dev/null`).
