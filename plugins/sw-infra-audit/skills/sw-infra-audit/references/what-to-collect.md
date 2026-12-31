# O que coletar, por seção (read-only)

Implementado em `scripts/collect.py` (`assemble_report`). Tudo degrada pra `n/a` (com motivo) se
o comando falhar/timeout ou não se aplicar (ex.: não-Swarm).

- **Saúde/visão geral:** `docker info` (redigido — cred de registry-mirror é scrubbed), `node ls`,
  `service ls` (contagens), containers exited/unhealthy (do nó conectado).
- **Nodes:** `node ls` + `node inspect` → role, availability, estado, Leader, **CAPACIDADE**
  (NanoCPUs/MemoryBytes). **Uso real de CPU/mem/disco = `n/a`** (requer Prometheus/cAdvisor).
- **Services (cluster-wide):** `service ls` + `service inspect` → réplicas, imagem+tag+digest,
  portas, `env_keys` (só chaves), `kind` (tipo detectado), `routing_labels` (traefik.*, valores sensíveis redigidos).
- **Segurança (findings por REGRA — ver finding-rules.md):** derivados de `service inspect`
  (cluster-wide) de preferência; checagens de container (`ps`/`container inspect`) cobrem **só o nó conectado**.
- **Rede:** `network ls` (overlays, ingress). **Secrets/configs:** `secret ls` / `config ls` → só **NOMES**.

**Redação (field-allowlist POSITIVA):** os `inspect` só emitem campos whitelisted; `Env/Cmd/Args/
Labels`/valor de config **nunca** saem (env vira chaves). Labels de roteamento: só `traefik.*`, com
valores sensíveis (basicauth/token/cred em URL) redigidos.

## Logs de acesso (só com `logs_url`)

Do Loki declarado no alvo docker, por 24 janelas de 1 hora: host, caminho agregado, status e duração, sempre por `line_format`. Vão ao `report.json` só o top 50 por site, com acessos, % de 5xx e p95, e as janelas cobertas; a linha bruta nunca é gravada.

Dos últimos 7 dias, um dia por vez, os pedidos de arquivo secreto (`references/arquivos-secretos.toml`): horário, site, caminho, método, status, tamanho, endereço da conexão e o informado pelo Cloudflare. Vão ao `report.json` a contagem, em `fatos.acessos`, e os achados `arquivo_exposto` e `arquivo_a_conferir`, com o tipo do arquivo, o site, um endereço, tamanhos e horários. Nunca: o caminho pedido, que é texto do atacante.

## Alvo `host` (SSH)

Lido com os comandos de `references/host/linux.toml`: usuário (`id -un`), kernel, sistema, disco
(maior uso entre sistemas de arquivos reais), memória (MemAvailable), carga de 5 min por CPU, tempo
desde o boot, e — para a descoberta e a comparação — serviços do systemd, portas em escuta com o
processo e containers locais. Nunca: linha de comando, pid, ambiente, arquivo de configuração.

Do registro do SSH, 7 dias: tentativas, endereços, horário e a conta de quem entrou, em `fatos.logins` e nos achados
`entrada_suspeita` (5 senhas erradas e uma certa em até 1 hora, do mesmo endereço) e `senha_sob_ataque`. A leitura só
vale se a entrada da própria auditoria estiver no registro. Nunca: a linha bruta nem o nome de usuário tentado.

O que dá poder sobre o servidor, em `fatos.acesso_novo`: código e nome de cada chave de acesso, por conta; hash de cada arquivo
de tarefa agendada (cron e `/etc/systemd/system`); portas TCP abertas para fora; e containers com poder sobre a máquina.
No alvo `docker`, os serviços e os containers soltos da máquina conectada. A comparação com a última auditoria que leu o
mesmo dado gera `chave_nova`, `tarefa_nova`, `porta_nova`, `container_com_poder` e, na estreia, `acesso_inicial`. Nome
fora do padrão `[A-Za-z0-9._@/-]` sai só como código. Nunca: a chave em si, as opções dela nem o conteúdo da tarefa.

## Componentes de um alvo `host`

Todo componente declarado com `origem` ganha quatro perguntas comuns, lidas por SSH com os moldes de
`references/host/linux.toml`: estado, tempo no ar, reinícios e memória — de `systemctl show` (unit),
`docker inspect` e `docker stats` (container) ou `ps -e -o comm=,rss=,etimes=` (processo; a memória é a
do processo mais antigo, nunca a soma dos workers). Banco com `backup_pasta` ganha a idade do backup
mais novo, pela data no nome do arquivo (`AAAA-MM-DD` ou `AAAAMMDD`) ou, sem data, pelo mtime da
listagem.

Com `leitura` declarada, o catálogo do produto (`references/produtos-host/<produto>.toml`) acrescenta
os dados dele, pelo cliente instalado no servidor: MariaDB/MySQL (tamanho, tamanho por banco, conexões e
uso contra `max_connections`, consultas lentas, binlog), Postgres (tamanho, por banco, conexões e uso),
Redis (memória, descartes, taxa de acerto) e Qdrant (coleções, pontos, status). Nunca: conteúdo de
tabela, valor de variável que não seja contador ou limite, linha de comando, ambiente.
