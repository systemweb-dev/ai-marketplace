---
titulo: sw-infra-audit: sinais de que já entraram
slug: 2026-12-31-sw-infra-audit-sinais-de-que-ja-entraram
criado: 2026-12-31
estado: concluido
mapa: 2026-12-30-sw-infra-audit-estao-tentando-entrar
fatia: 3
---

# sw-infra-audit: sinais de que já entraram

> Dossiê deste trabalho. `spec.md` é a fonte da verdade do design; `plan.md` é o passo a
> passo de execução; `referencias/` guarda o material de apoio (prints, PDFs, diagramas).

## Objetivo & outcome

A parte "Invasão" passa a avisar quando surge, entre uma auditoria e outra, algo que dá poder sobre o servidor: chave de acesso, tarefa agendada, porta aberta para fora ou container com acesso à máquina. O resultado esperado: o dono descobre uma porta de volta deixada por um invasor, e nunca lê "nada novo" sobre o que não foi lido.

## Exploração & decisões

Vem do mapa. Fechado pelo dono `[usuário]`:
- só avisa o que dá poder sobre o servidor; serviço comum novo não avisa;
- tudo é "confira": não baixa a nota e fica aberto até ele dizer "fui eu" ou o item sumir do servidor;
- a primeira leitura pede para conferir uma vez quem tem acesso hoje;
- compara impressões digitais com a última auditoria que leu a mesma fonte;
- o usuário do SSH varia: completo como root, parcial e avisado com os outros.

## O que aparece no relatório

Um bloco por novidade, sem corte, com os cinco campos da parte. "Quem foi" diz que a leitura não mostra o autor, com a conta e o nome escrito na chave, que pode ser falso. "O que aconteceu" traz a data da última auditoria sem o item e a da primeira com ele.

| Regra (todas `low`, estado atenção) | Avisa quando |
|---|---|
| `chave_nova` | impressão digital nova numa conta |
| `tarefa_nova` | arquivo de cron ou do systemd do administrador novo ou alterado |
| `porta_nova` | porta TCP nova fora do loopback, ou porta nova publicada por serviço do cluster |
| `container_com_poder` | container ou serviço que passou a ter um poder da lista, novo ou antigo |
| `acesso_inicial` | primeira leitura de uma fonte: um item por alvo, com a lista de chaves, tarefas e containers com poder |

- **Frase:** entra no lugar de "Confira 1 site", somando: "Confira 2 novidades em 1 servidor." e "Confira quem tem acesso a 1 servidor.". Entrada suspeita e arquivo entregue continuam vindo antes.
- **Faltou verificar:** cada fonte ou pasta não lida entra na conta e na lista, com o motivo e o que fazer. Com falta, a frase nunca termina em "Nada suspeito em aberto".
- **Ressalva:** quem entrou como administrador pode apagar os próprios rastros.
- **Sem repetir:** o risco de um container com poder continua em Segurança; o item daqui diz só que é novidade.
- As portas da primeira leitura são guardadas sem virar lista.

## Como lê

Os comandos são literais ou moldes com vaga validada `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/catalogo_host.py:14]`, com `env LC_ALL=C`: a diferença entre "não existe" e "sem permissão" só aparece no texto do erro, que muda com o idioma. Medido em 2026-12-31, numa máquina local.

| Fonte | Servidor (SSH) | Cluster (Docker) |
|---|---|---|
| Chaves | `sshd -T`, que já está no catálogo, diz onde ficam; `getent passwd` dá as contas com shell; um só `grep -cH '^[[:space:]]*[^#[:space:]]'` com todos os arquivos e, por arquivo com linha, `ssh-keygen -l -f` | não lê: precisa do servidor declarado |
| Tarefas | `find … -type f,l -exec sha256sum {} +` (o link vale pelo arquivo que ele aponta) em `/etc/crontab`, `/etc/anacrontab`, `/etc/cron.d`, `/etc/cron.hourly`, `daily`, `weekly`, `monthly` e `/var/spool/cron`; outro, só `-type f`, para `.timer`, `.service` e `.conf` em `/etc/systemd/system` | não lê |
| Portas | `ss -ltnpH`, que já roda e é descartado `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/coletores/host.py:22]` | portas publicadas dos serviços |
| Containers | `docker ps` sem as tasks do Swarm e um só `docker inspect` de campos fixos com todos os ids | serviços, e containers soltos da máquina conectada (`docker info` dá o nome dela) |

- **Arquivo de chaves:** contagem 0 é lido e sem chaves; inexistente também; sem permissão é não lido. Só se chama `ssh-keygen` com linha para ler, porque ele sai com 255 em arquivo vazio e o runner entende 255 como sessão que não abriu `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/runner.py:139]`. Se ainda assim sair 255, é "formato não reconhecido", não lido. Menos impressões que linhas é "lido em parte": o `ssh-keygen` pula a linha que não entende e sai com 0.
- **Onde ficam as chaves:** sem `sshd -T`, usa `.ssh/authorized_keys` e `.ssh/authorized_keys2`, e diz que não confirmou. `AuthorizedKeysCommand` configurado, `TrustedUserCAKeys` configurado, ou caminho que o validador recuse, é não verificado.
- **Leitura parcial:** `run_ssh` descarta a saída quando o código não é 0 `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/runner.py:144]`. Ganha um modo opcional que devolve saída, erro e código; os outros chamadores não mudam. Pasta inexistente conta como lida e vazia; "Permission denied" marca aquela pasta; mensagem desconhecida invalida o comando inteiro. `docker` inexistente (código 127) é lido e sem containers; sem permissão no socket é não lido.
- **Falha de `inspect`:** hoje o serviço ou o container solto some calado `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/coletores/docker.py:250]`; passa a ser registrado como não lido, e herda na base o último valor conhecido: nem "novo" nem "sumiu" vale para ele.
- **Máquina conectada:** guarda o nome que o `docker info` dá, hoje desconhecido `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/coletores/docker.py:384]`. Containers soltos só se comparam com os da mesma máquina.
- **Prazo:** 60 s por servidor, à parte do prazo dos logins, na ordem chaves, tarefas, portas, containers. Cada conexão custou cerca de 2,8 s no servidor medido (2026-12-31), então o que dá para juntar vai num comando só.

## Identidade

O nome vem de quem criou o item, e um invasor escolhe o que quiser. A chave de comparação é sempre um código; o nome só serve para exibir, e só sai se casar com `[A-Za-z0-9._@/-]`, cortado em 60 caracteres. Fora disso: "nome fora do padrão". Chave sem comentário sai como "sem nome": o `ssh-keygen -l` escreve `no comment` ou, no lugar do nome, as opções da chave, como `no-pty`; por isso nome igual a uma opção conhecida do OpenSSH também vira "sem nome".

| Item | Identidade | Conteúdo que, mudando, avisa |
|---|---|---|
| Chave | conta + SHA256 da chave | — |
| Tarefa | hash do caminho | hash do arquivo |
| Porta fixa | número | — |
| Porta de 32768 em diante | programa; sem programa visível, não verificada | — |
| Porta de container | nome do container + número; de 32768 em diante, nome + porta interna | — |
| Container ou serviço | nome; no Swarm, o do serviço, sem o id da task | lista de poderes ganhos |

**Poderes:** modo privilegiado; `pid` do servidor; capacidades `ALL`, `SYS_ADMIN`, `SYS_PTRACE` e `SYS_MODULE`; e pasta montada entre `/`, `/etc`, `/root`, `/home`, `/var/lib/docker`, `/var/spool/cron`, `/etc/ssh`, `/etc/systemd`, `/etc/cron.d` ou o socket do Docker. A comparação é exata, com `/var`, `/var/run`, `/run` e `/root/.ssh` também na lista. A lista da regra de Segurança não serve: ela pega tudo abaixo de `/etc`, inclusive `/etc/localtime` `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/rules.py:23]`.

**Cada item tem um dono só.** O servidor deixa para o cluster só o que um cluster **lido nesta rodada** cobriu: task cujo serviço está na lista dele, porta que ele publica, e os containers soltos quando a máquina conectada é este servidor (`uname -n`, comando novo). Task ou porta do `dockerd` que nenhum cluster lido cobriu vira "containers e portas do Swarm não verificados"; container com etiqueta de serviço que o cluster lido não conhece é tratado como solto, porque a etiqueta pode ser posta à mão. A lista `ignorar` do catálogo não vale aqui, porque ela esconde um segundo `sshd`.

## Compara e mantém aberto

`report.json` guarda `fatos.acesso_novo`: por fonte e escopo (conta, pasta ou máquina), os itens com código e nome de exibição, ou o motivo de não ter lido. Três peças: a leitura fica no coletor; `scripts/lib/acesso_novo.py`, puro, compara; o transporte entre rodadas fica em `historico.py`.

- **Novo** é o que está agora e não estava na última rodada que leu aquele escopo. Escopo nunca lido vai para `acesso_inicial`, junto com os outros da mesma rodada. Exceção: se a lista de contas já tinha sido lida, a chave de uma conta que não estava nela é `chave_nova`.
- **Continua aberto:** na rodada seguinte o item já está na base, e sem transporte sumiria. O de hoje só leva invasões e julga o alvo inteiro `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/historico.py:54]`; este leva as cinco regras e julga por escopo. A própria pasta conta, como hoje.
- **Fecha** por aceite, ou por ausência num escopo lido. Escopo não lido mantém o item. Tarefa alterada de novo substitui o item pelo conteúdo atual; se voltou ao conteúdo de antes da novidade, o item fecha.
- **`acesso_inicial`** congela a lista da primeira leitura e só fecha por aceite; depois, novidade é item próprio.
- **"Fui eu":** o `objeto` leva o código do conteúdo e a data em que apareceu, então outra mudança, ou a mesma chave que volta depois de apagada, avisa de novo. É definitivo e exige `objeto`, como a entrada suspeita `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/configurar.py:150]`, e nunca é marcado obsoleto `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/aceites.py:139]`. Para o que não é dele, não se registra nada: remover fecha o item.
- **Desde a auditoria anterior:** item aceito, ou substituído por outra alteração, não sai como "resolvido".
- As cinco regras ficam fora de `REGRAS_DE_INVASAO`: não limitam a nota nem deixam o alvo vermelho.

## Erros

Fonte que falha vira motivo e não derruba a auditoria. Com `acesso_restrito`, a parte diz o que liberar no script do servidor. Rodada antiga sem `fatos.acesso_novo` não serve de base e não conta como lida.

## Testes

Servidores inventados: item novo, alterado, sumido e que volta; rodada com falha no meio; pasta lida pela primeira vez; mesma pasta refeita; arquivo de chaves vazio, só com comentário, inexistente e sem permissão; dois nomes fora do padrão; nome com quebra de linha; deploy no Swarm; container antigo que ganha poder; `/etc/localtime`; troca de máquina conectada; `inspect` que falha; com e sem root; porta alta com e sem programa; aceite e nova alteração; conta nova com chave; linha de chave inválida; chave sem comentário, em que o `ssh-keygen` mostra as opções no lugar do nome; link no cron; servidor sem Docker; Swarm sem cluster lido; porta sorteada pelo Docker; `inspect` que falha só na rodada do meio; tarefa alterada e restaurada. A suíte inteira e as folhas do PDF continuam passando.

## Não-objetivos

Usuário novo, programa gastando CPU, arquivo de sistema trocado, porta UDP, timer de usuário, link simbólico do systemd, `AuthorizedKeysFile` dentro de bloco `Match` e o script que a tarefa chama. Opção trocada numa chave que já existia, que o `ssh-keygen -l` não mostra. Bloquear, apagar ou alarmar. Usar `sudo`.

## Restrição de simplicidade

Sem lista de itens esperados no `alvos.toml`, sem limite configurável e sem consultar o gerenciador de pacotes: atualização que muda uma tarefa também vira "confira".

## Appetite

Médio: cerca de 12 tasks. Se apertar, saem primeiro os containers soltos do servidor.

## Decisões

| Contexto | Decisão | Descartado | Consequência |
|---|---|---|---|
| Como saber que é novo | Impressão digital contra a última leitura da fonte | Data do arquivo (dá para falsificar); conteúdo (traz senha) | Diz qual arquivo mudou, não o quê |
| Novidade pode ser do dono | "Confira", sem mexer na nota | Tratar como invasão | Pode ser ignorado; por isso não some sozinho |
| Invasor anterior à primeira leitura | Conferir uma vez | Só guardar | Um item a mais na estreia |
| Mesmo item visto por duas fontes | Fica com o cluster lido na rodada; senão, com o servidor | Juntar os dois num item só, que trocaria de dono e perderia o "fui eu" | Se o cluster falhar numa rodada, um container solto pode aparecer também pelo servidor |

## Restrições verificáveis

- Conteúdo de tarefa, opção de chave e nome fora do padrão não aparecem em `report.json`, HTML, página do PDF nem stdout (teste com marcador).
- Escopo não lido nunca gera "novo", "sumiu" nem estado `ok` (teste para cada causa).
- Duas auditorias seguidas do mesmo servidor, com um deploy no meio, não geram item novo.
- `acesso_novo.py` não importa `runner`, `subprocess` nem módulo de rede.
- As leituras de um servidor cabem em 60 s ou viram não verificado (teste com relógio falso).

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| Em pelo menos parte dos servidores a auditoria entra como root | A parte vira "faltou verificar" em quase tudo | Spike: contar o que cada comando lê num servidor real, só leitura, com autorização do dono na hora |
| Os comandos se comportam igual nas distribuições do dono | Pasta negada passaria por lida, ou o contrário | Spike: conferir código e texto do erro, sem guardar conteúdo |
| Contas com chave são poucas: só o `ssh-keygen` é um comando por arquivo | As últimas contas nunca são lidas | Medido num servidor: 1 conta, e a leitura inteira em cerca de 30 s |
| Arquivos em `/etc/systemd/system` mudam pouco sozinhos | "Confira" a cada atualização automática, como a do snap | Spike: ver se há unidades geradas; se houver, tratar só elas |

## Rollout

Versão menor nova, sem migração. A primeira rodada abre um `acesso_inicial` por alvo.

## Revisões do spec

- **2026-12-31** — Spike num servidor real, como root e só leitura: todos os comandos leram tudo, nenhuma pasta negada, só `/etc/anacrontab` ou pasta equivalente inexistente, com o texto de erro esperado; nenhuma unidade gerada pelo snap. Leitura em lote, porque o custo é a conexão. Falta provar em servidor real o caso sem root.
- **2026-12-31** — O dado passa a se chamar `fatos.acesso_novo`: `fatos.acesso` já existe no servidor, com uma frase sobre a identidade SSH, e seria sobrescrito.
- **2026-12-31** — Revisão do plano: programa chamado `docker-proxy` só é descartado se o Docker confirma a porta; pasta negada nega as de dentro; porta alta sem programa não fecha item; conta recriada com a mesma chave avisa; o servidor só cede os containers a quem os leu; o nome da máquina também é filtrado. Limite aceito no plano: container solto com a etiqueta de um serviço real passa sem aviso.
