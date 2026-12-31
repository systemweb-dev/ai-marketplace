---
titulo: sw-infra-audit: tentativas de entrar nos servidores
slug: 2026-12-30-sw-infra-audit-tentativas-de-entrar-nos-servidores
criado: 2026-12-30
estado: concluido
mapa: 2026-12-30-sw-infra-audit-estao-tentando-entrar
fatia: 1
---

# sw-infra-audit: tentativas de entrar nos servidores

> Dossiê deste trabalho. `spec.md` é a fonte da verdade do design; `plan.md` é o passo a
> passo de execução; `referencias/` guarda o material de apoio (prints, PDFs, diagramas).

## Objetivo & outcome

O relatório passa a responder "Estão tentando entrar?" para os servidores declarados por SSH: quem tentou, se alguém pode ter conseguido e o que fazer. O resultado esperado: o dono descobre uma entrada suspeita na auditoria, e nunca lê "tudo certo" sobre um servidor que não foi verificado.

## Exploração & decisões

Vem da sw-explore-ideas e do mapa. Fechado pelo dono `[usuário]`:
- só vira item o que pede ação, com quem foi, o que aconteceu, o que pode acontecer, como resolver e como conferir;
- IP inteiro, só dentro de item; janela de 7 dias; servidor que aceita senha só vira item se houve tentativa;
- possível invasão fica aberta, com a data original, até ele registrar "era eu" ou "já tratei", e limita a nota a 59.

## O que aparece no relatório

Parte `invasao`, nome "Invasão", no menu logo antes de Segurança, com quadro no Início. Vale a primeira linha que casar:

| Situação | Frase | Estado |
|---|---|---|
| entrada suspeita em aberto | Alguém pode ter entrado em 1 servidor. | agir |
| um mesmo servidor aceita senha e teve tentativa | 1.240 tentativas. 1 servidor precisa fechar a senha. | atenção |
| nenhum servidor lido | As tentativas de entrar não foram verificadas. | sem medida |
| algum servidor não lido ou lido em parte | 1.240 tentativas no que foi lido. (Com zero: Nenhuma tentativa no que foi lido.) | sem medida |
| tudo lido, mas não se sabe se um servidor atacado aceita senha | 1.240 tentativas. Falta confirmar se 1 servidor aceita senha. | sem medida |
| tentativas, tudo lido, nenhum servidor atacado aceita senha | 1.240 tentativas. Nenhuma entrada suspeita em aberto. | ok |
| nenhuma tentativa, tudo lido | Nenhuma tentativa em 7 dias. | ok |

Havendo servidor não lido ou lido em parte, qualquer frase termina com "Faltou verificar 1 servidor.", inclusive as duas primeiras.

Abaixo dos itens, uma linha por servidor não verificado, com o motivo e o que fazer. Os nós de cluster sem servidor declarado saem juntos numa linha só; cluster que não deu a lista de máquinas tem linha própria. Servidor ou cluster declarado e não confirmado na rodada também conta como não verificado. Rodada sem servidor nem cluster confirmado: a parte sai do menu e o Registro diz por quê. "O que fazer" não diz "nada a fazer" com leitura faltando.

**Itens.** O bloco de problema atual agrupa por regra e corta a lista `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/build_report.py:1539]`; aqui cada ocorrência tem bloco próprio, com os cinco campos e sem corte.
1. `entrada_suspeita`, crítica: IP, conta que entrou, quantas senhas erradas antes, dia e hora. Sempre "agora": a urgência dada pela IA não rebaixa.
2. `senha_sob_ataque`, média: os 3 IPs mais insistentes e "mais N endereços", com o total. "Como resolver" manda testar a entrada com chave antes de desligar a senha, para o dono não se trancar do lado de fora. "Como conferir" usa `sshd -T` e um teste de entrada.

## Como lê

O catálogo de comandos do host é uma lista de textos literais que recusa `;|&$<>%`, crase e quebra de linha `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/catalogo_host.py:14]`. Entram seis:

| Chave | Comando | Para quê |
|---|---|---|
| `ssh_hora` | `date -R` | relógio do servidor, no início da leitura |
| `ssh_registro` | `journalctl` das unidades de SSH, 7 dias e 1 hora (a entrada do começo precisa da hora anterior), `--output=short-unix`, com teto de linhas | tentativas e entradas, na ordem |
| `ssh_entradas` | o mesmo, com `--grep='^Accepted'` (vem da mais nova para a mais antiga) | entradas que o teto tenha cortado |
| `ssh_cobertura` | `journalctl --system --until=-169hours --lines=1` | há registro com mais de 7 dias e 1 hora? |
| `ssh_inicio` | `journalctl --system --lines=+1`, a linha mais antiga | desde quando dá para ver, se for menos de 7 dias |
| `ssh_config` | `/usr/sbin/sshd -T` | formas de entrar com senha |

Unidades: `ssh`, `sshd`, `ssh@*` e `sshd@*`, entre aspas. Não se filtra pelo nome do programa: desde o OpenSSH 9.8 quem registra a entrada é `sshd-session` `[doc: https://en.wikibooks.org/wiki/OpenSSH/Logging · OpenSSH 9.8+ · 2026-12-30]`. Sem `-q`, que cala o aviso de falta de permissão. Só conta linha que começa com horário; `-- No entries --` e outras linhas `-- … --` são ignoradas. O módulo ordena tudo pelo horário.

**A leitura só vale com a prova.** Unidade inexistente e falta de permissão não trazem linha nenhuma e não dão erro (medido em systemd 257, 2026-12-30). A auditoria entra por SSH, então a entrada dela tem de estar no registro. A ordem é: `ssh_hora` lê o relógio; depois `ssh_registro` abre uma conexão nova (`ControlMaster=no`, `ControlPath=none`), e a prova é o `Accepted` dessa conexão, do usuário de `id -un`, com horário igual ou posterior a `ssh_hora`. O `Accepted` da conexão de `ssh_hora` costuma ser anterior ao relógio lido; se cair no mesmo segundo, serve também, porque prova o mesmo: o registro é legível e está em dia. Se a prova não aparece, a leitura é repetida uma vez, porque o registro pode atrasar. Continuou sem prova: "não deu para verificar", com o motivo.

**O runner muda em dois pontos**, sem alterar os outros chamadores: aceita pedir conexão nova, porque hoje respeita a configuração do dono, que pode reaproveitar conexão `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/runner.py:87]`; e devolve o stderr, que hoje se perde quando o comando sai com 0.

## Como interpreta

Módulo novo e puro, `scripts/lib/logins.py`: texto entra, fatos saem. Linha fora do formato não conta; se há linhas e nenhuma casa, é "formato inesperado", nunca zero.

- **Tentativa:** conexão com `Failed password`, `Failed keyboard-interactive`, `error: PAM: … from <IP>`, `Invalid user` ou encerrada antes de autenticar depois de dizer um usuário. Conexão que cai sem dizer usuário é varredura ou monitoramento, e não conta. Conta uma por conexão: mesmo PID, IP e porta, porque o servidor repete PID.
- **Erro de senha:** cada `Failed password`, `Failed keyboard-interactive` ou `error: PAM: … from <IP>`; aqui, 5 erros na mesma conexão são 5. A linha do PAM e a `Failed` da mesma tentativa contam uma vez. O PAM entra porque, para conta que existe, o sshd só escreve a `Failed keyboard-interactive` depois de algumas falhas na mesma conexão.
- **Entrada suspeita:** 5 ou mais erros de senha na hora anterior a uma entrada por senha ou keyboard-interactive, do mesmo IP. O 5 segue o texto do CrowdSec ("at least five") `[doc: https://www.crowdsec.net/blog/detecting-successful-ssh-brute-force · sem versão · 2026-12-30]`; a hora é escolha deste spec. Um item por ataque: outra entrada do mesmo IP e conta só abre item novo com 5 erros novos desde a anterior.
- **Aceita senha:** `passwordauthentication yes`, ou `kbdinteractiveauthentication yes` com `usepam yes`, salvo se `authenticationmethods` exigir chave. `sshd -T` ignora blocos `Match` e lê o arquivo, não o processo: se ele diz "só chave" e o registro tem erro de senha, o resultado é "não deu para confirmar", com a data do último erro e o aviso de que, se a senha foi fechada depois dela, isso some em até 7 dias. Sem permissão para `sshd -T`, o erro de senha no registro basta para dizer que aceita; sem ele, "não deu para saber".
- **Parcial:** teto atingido, registro com menos de 7 dias ou linhas descartadas pelo servidor por excesso de mensagens (`Suppressed N messages`). Diz desde quando viu e nunca sai como ok. Entrada por senha anterior ao trecho lido é "não verificada".

**Texto do invasor não sai do módulo.** O nome de usuário tentado é escrito por ele. Saem só contagem, IP validado com `ipaddress`, horário e a conta de quem de fato entrou. O IP é lido do fim da linha em cada formato; na entrada por chave, antes do sufixo da chave. De linha de certificado não se lê IP. O registro bruto não vai para o `report.json`, para o log nem para a IA.

## Encaixe

- **Achado:** nasce no coletor do host, que já devolve os achados do alvo. O `objeto` de `entrada_suspeita` é `<IP> em <data e hora em UTC, com segundos>`; o de `senha_sob_ataque` é o servidor, para não virar "novo" a cada rodada.
- **"Era eu" / "já tratei":** usa o risco aceito que já existe, que casa pelo `objeto` `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/aceites.py:29]`. Como ele tem data e hora, um ataque futuro do mesmo IP volta a aparecer. O aceite vai para um arquivo que o dono pode versionar `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/configurar.py:204]`: a skill avisa que o IP ficará escrito ali antes de gravar. Para esta regra, e só para ela, o aceite é definitivo: `configurar.py aceitar` grava sem `revisar_em` e ele nunca é marcado obsoleto. Aceite dela sem `objeto` é recusado: calaria qualquer invasão futura. Com o vencimento comum de hoje, o achado já teria saído da janela e nada voltaria.
- **Fica aberta:** `collect.py` traz a `entrada_suspeita` da rodada mais recente em que o servidor foi lido ou em que ela estava aberta, com a data original, antes de aplicar os aceites e sem repetir o mesmo `objeto`. Vale também para servidor que falhou ou não foi confirmado nesta rodada, e não depende de `historico.comparar_com_anterior`. A própria pasta conta, para refazer a rodada nela não apagar a pendência. `pasta_anterior` só devolve a última rodada, então é uma busca nova. Apagar as rodadas antigas apaga a pendência, e o `SKILL.md` diz isso.
- **Histórico:** ele compara conjuntos `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/historico.py:57]`; `senha_sob_ataque` que sumiu porque o servidor não foi lido, ou porque não se sabe se ele aceita senha, não é "resolvida".
- **Saúde:** hoje só achado de limiar agrava a saúde `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/collect.py:42]`; `entrada_suspeita` passa a deixar o servidor vermelho, mesmo que ele não tenha sido lido agora.
- **Nota:** `entrada_suspeita` limita a 59, junto de serviço fora do ar `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/nota.py:119]`. O limite vale também com o achado em servidor não lido, que a nota hoje ignora, e a capa diz que a causa é essa. `senha_sob_ataque` não muda a nota. Rodada sem nota: o Início fica em "agir agora" do mesmo jeito.
- **Registros:** regras, parte da regra, catálogo de textos, duas fichas em `references/remediacao/`, nome, ícone e termos da parte, `SKILL.md` e `references/commands-allowlist.md`.

## Erros

Cada comando que falha vira motivo, sem derrubar a auditoria. `ssh_entradas` sem resultado é sempre falha, porque com a prova presente existe ao menos uma entrada. `ssh_cobertura` só vale com uma linha com horário. Servidor com `acesso_restrito` recebe "não verificado" e o que liberar no script dele.

## Testes

Registros inventados, com IPs de documentação: invasão; tentativa sem sucesso; dono que erra duas vezes; prova ausente, antiga e com conexão reaproveitada; teto atingido; registro curto; keyboard-interactive; servidor só com chave; `Match`; `sshd -T` negado; linha "Failed to start"; usuário malicioso com ` from 192.0.2.1 port 22`; IPv6; invasão que sai da janela, com e sem aceite, e com o servidor sem resposta; servidor pulado numa rodada; `-- No entries --` em cada comando; erro só na linha do PAM; senha fechada há 2 dias; cada linha da tabela de situações, com e sem servidor faltando. As folhas do PDF e a suíte inteira continuam passando.

## Não-objetivos

Sites e sinais de que já entraram (fatias 2 e 3); bloquear IP, fail2ban, firewall; alarme em tempo real; ataque lento ou espalhado por muitos IPs; entrada com senha ou chave roubada sem erro antes. sshd fora das unidades listadas, como um dentro de container. A parte diz o que foi testado, e não que ninguém entrou.

## Restrição de simplicidade

Um módulo de leitura e um desenho de item. Sem limites configuráveis (5 erros, 1 hora e 7 dias são fixos), sem base de IPs, sem consulta a serviço externo sobre o IP e sem abstração para as fatias 2 e 3.

## Appetite

Médio: cerca de 13 tasks. Se apertar, sai primeiro a linha dos nós de cluster.

## Decisões

| Contexto | Decisão | Descartado | Consequência |
|---|---|---|---|
| Quem interpreta o registro | O programa, por regra fixa | IA lendo o registro (varia e lê texto do invasor); Loki (só vale para quem já envia) | Só detecta o que a regra descreve |
| Vazio pode ser falha | A entrada da própria auditoria é a prova | Confiar no código de saída | Uma conexão nova por servidor |
| Achado fora da janela | Fica aberto até o dono resolver | Mostrar mais uma vez; deixar sair | Lê rodadas anteriores |
| Nota com possível invasão | Teto 59 | 79, como outro problema grave; não mexer | A capa fica "Crítico" |

## Restrições verificáveis

- Nenhum nome de usuário tentado aparece em `report.json`, HTML, página do PDF nem stdout (teste com marcador).
- Sem a prova desta rodada, a parte nunca sai com estado `ok` (teste para cada causa de leitura vazia).
- Só entram comandos de leitura literais no catálogo; o carregador continua recusando os mesmos caracteres.
- Os seis comandos de um servidor dividem um prazo único de 60 s; o que não couber vira "não verificado" (teste com relógio falso). Cada comando segue limitado a 20 s `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/default.toml:15]`.

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| O usuário da auditoria lê o registro de entradas e a configuração do SSH | A parte fica "não verificada" na maioria dos servidores | Spike: rodar os comandos em servidores reais, só leitura, com autorização do dono na hora |
| 7 dias de registro cabem em 20 s por comando, com teto de linhas | Trocar o teto ou ler em pedaços por dia | Spike: medir tempo e linhas no servidor mais atacado |
| O texto das linhas é igual nas versões de OpenSSH do dono | Tentativas subcontadas ou "formato inesperado" | Spike: conferir só a forma das linhas, sem guardar o conteúdo |
| `--grep` e `--lines=+1` existem no systemd de todos | `ssh_entradas` falha e o teto pode esconder entrada; não se sabe desde quando dá para ver | Spike; sem eles, teto atingido vira "não verificado" e a data some da frase |
| A linha de entrada chega ao registro em segundos, dentro da unidade do SSH | A prova falha e tudo vira "não verificado" | Spike: medir o atraso e a unidade da linha |

## Rollout

Versão menor nova da skill, sem migração: rodada antiga sem esta leitura continua gerando relatório, com a parte fora do menu.

## Revisões do spec

- **2026-12-30** — Revisor do plano: um item por ataque, e não por IP e conta; conexão identificada por PID, IP e porta; conexão que cai sem dizer usuário não é tentativa; servidor ou cluster fora da rodada, ou cluster sem lista de máquinas, conta como não verificado; aceite de entrada suspeita exige objeto; leitura de 7 dias e 1 hora.
- **2026-12-31** — Juiz e code review: linhas descartadas pelo servidor contam como leitura parcial; senha só é resolvida com confirmação; a própria pasta da rodada conta para a pendência; prova no mesmo segundo é aceita.
