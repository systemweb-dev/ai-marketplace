---
titulo: sw-infra-audit: arquivo secreto nos sites
slug: 2026-12-31-sw-infra-audit-arquivo-secreto-nos-sites
criado: 2026-12-31
estado: concluido
mapa: 2026-12-30-sw-infra-audit-estao-tentando-entrar
fatia: 2
---

# sw-infra-audit: arquivo secreto nos sites

> Dossiê deste trabalho. `spec.md` é a fonte da verdade do design; `plan.md` é o passo a
> passo de execução; `referencias/` guarda o material de apoio (prints, PDFs, diagramas).

## Objetivo & outcome

A parte "Invasão" passa a cobrir os sites: diz se algum entregou um arquivo secreto (`/.env`, `/.git`, chave, cópia de banco) a quem pediu, e o que fazer. O resultado esperado: o dono descobre o vazamento na auditoria, nunca lê "tudo certo" sobre um log que não foi lido, e a auditoria não derruba o Loki dele.

## Exploração & decisões

Vem do mapa, da conversa e de uma leitura autorizada num Loki real. Fechado pelo dono `[usuário]`:
- só vira item o que parece ter sido entregue; quem só procurou entra na contagem da frase;
- o vazamento é julgado só pelo log: a skill não acessa o site;
- na dúvida, um item "confira", que não baixa a nota; com evidência forte, a nota fica em no máximo 59;
- os sites dele passam, na maioria, por um serviço como o Cloudflare;
- login suspeito saiu desta fatia: o log não diz, em todo sistema, se a senha estava certa. Virou a fatia 4 do mapa, e o relatório diz que não é verificado.

O que a leitura real ensinou: a maior parte das respostas 200 a arquivo secreto era página padrão do site, com tamanho que varia alguns bytes. O Loki registra as próprias consultas sob o mesmo rótulo do Traefik. E consultas grandes, de 7 dias, derrubaram um Loki com 512 MB.

## O que aparece no relatório

A parte, o menu e o quadro do Início são os que já existem. A frase é uma só, para servidores e sites, e vale a primeira que casar:

| Situação | Frase | Estado |
|---|---|---|
| entrada suspeita ou arquivo entregue em aberto | "Alguém pode ter entrado em 1 servidor." e/ou "1 site pode ter entregado um arquivo secreto." | agir |
| servidor atacado aceita senha, ou item "confira" | as contagens, mais "1 servidor precisa fechar a senha." e/ou "Confira 1 site." | atenção |
| nada foi lido | As tentativas de invasão não foram verificadas. | sem medida |
| algo não lido ou lido em parte | as contagens, "no que foi lido" | sem medida |
| tudo lido, sem saber se um servidor atacado aceita senha | a frase de hoje, com as contagens | sem medida |
| tudo lido, nada em aberto | "1.240 tentativas nos servidores e 430 pedidos de arquivo secreto nos sites. Nada suspeito em aberto." | ok |

Havendo leitura faltando, toda frase termina com o que faltou: "Faltou verificar 1 servidor e os sites de 1 cluster." As duas contagens nunca são somadas. A ressalva da parte ganha: "Login nos sites não é verificado."

**Itens**, com os cinco campos já usados pela parte, um por site e tipo de arquivo, por mais robôs que tenham pedido:
1. `arquivo_exposto`, crítica, sempre "agora". Quem foi: o endereço da primeira entrega e "mais N endereços". O que aconteceu: tipo do arquivo, quantas entregas, a primeira e a última. Como resolver, nesta ordem: trocar as senhas e chaves do arquivo, bloquear o caminho, tirar o arquivo da pasta pública. Como conferir: abrir o endereço numa janela anônima e esperar "não encontrado".
2. `arquivo_a_conferir`, baixa: mesmo formato; o primeiro passo é abrir e ver se é o arquivo ou uma página comum. A IA não pode marcá-lo como "agora".

O caminho recebido nunca é mostrado. Sai o nome fixo do tipo ("arquivo .env") e se estava na raiz ou numa subpasta, e o site só se tiver forma de domínio: letras, números e hífen, com ponto, sem ser IP. A regra de hoje é frouxa, aceita qualquer palavra `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/agregacao_urls.py:18]`, então esta é nova. Fora dela, "site não identificado". Os itens "confira" vêm do mais pedido ao menos; depois de 10, o resto vira uma linha com a contagem: quem inventa nomes de site não enche o relatório.

## Como lê

Só com `logs_url` no alvo docker. As consultas são fixas, por `GET`, na rota `query_range`, e terminam em `line_format`. A única parte variável é o nome do site na última, que vem do log: só entra se passar na regra de domínio, em comparação exata.

| Consulta | Quantas | Traz |
|---|---|---|
| prova | 1, últimas 24 h, 1 linha | um `GET` com status 200 e tamanho legível |
| linha de acesso mais antiga | 1, nos 7 dias, `direction=forward`, 1 linha | desde quando há log |
| pedidos de arquivo secreto | 1 por dia, até 1.000 linhas | horário, site, caminho, método, status, tamanho, `ClientAddr`, `request_Cf-Connecting-Ip` |
| entregues, só se a do dia bateu o limite | até 1 por dia | as mesmas, só com status 200 ou 206 |
| página inicial do site | 1 por site em dúvida, até 4 sites (os com mais entregas), no dia da entrega | tamanhos das respostas 200 a `GET /` |

- **O filtro é ancorado no valor de `RequestPath`**, para não casar com outro cabeçalho. Cada letra do nome aceita a forma literal, maiúscula ou codificada: `/.e%6ev` também entrega o `.env`. Linha que não é acesso em JSON não conta, o que exclui os registros do próprio Loki.
- **Tipos de arquivo**, em lista fixa num arquivo da skill (`references/arquivos-secretos.toml`), por segmento inteiro do caminho:

| Tipo | Entra | Não entra |
|---|---|---|
| arquivo .env | `.env`, `.env.<ambiente>`, `.env` com `.bak`, `.old` ou `~` | `.env.example`, `.env.sample`, `.env.dist` |
| pasta .git | `.git/config`, `.git/HEAD`, `.git/index`, `.git/logs/…`, `.git/objects/…` | `projeto.git/…`, `.gitignore`, `.github` |
| credencial da AWS | `.aws/credentials`, `.aws/config` | o resto |
| chave SSH | `id_rsa`, `id_ed25519`, `id_ecdsa`, dentro ou fora de `.ssh/` | os mesmos com `.pub` |
| configuração do WordPress | `wp-config.php` e as cópias `.bak`, `.old`, `.save`, `.txt`, `~` | `wp-config-sample.php` |
| cópia de banco | `dump`, `backup`, `database`, `db` ou `mysql` com `.sql`, `.sql.gz` ou `.sql.zip` | outro nome `.sql`, que pode ser download legítimo |

- **Proteção do Loki.** Um pedido por vez, sem repetir. Qualquer erro, demora ou resposta grande demais encerra a leitura e tranca aquele `logs_url` até o fim da rodada. A leitura de URLs, que hoje só para depois de duas quedas seguidas `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/adaptadores/logql.py:27]`, passa a obedecer à mesma tranca e roda antes desta: é a mais leve, e no fim da fila sumiria sempre que a memória chegasse ao limite.
- **Memória do Loki.** A leitura vai do dia mais novo para o mais antigo. Antes de cada consulta, e uma vez antes das URLs mais acessadas de cada alvo, um `GET` em `/metrics` lê `process_resident_memory_bytes`. Passou de 70% do limite do Loki: tranca, e o resto fica como não lido. O limite é o `logs_memoria_mb` do alvo no `alvos.toml`; sem ele, 512 MB. Se o Loki não informa a memória, lê só os 2 dias mais novos e diz por quê.
- **Dois alvos com o mesmo `logs_url`:** lê uma vez; o segundo diz "mesmo Loki de X" e não repete itens.
- **Prazo próprio** de 150 s, sem tirar tempo do resto do alvo. O dia que não couber fica como não lido.
- **O catálogo atual recusa essas consultas**: a forma só aceita quatro campos `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/catalogo_logs.py:17]` e a leitura de URLs usa a primeira família `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/adaptadores/logql.py:162]`. As consultas novas são constantes em `scripts/lib/leitura_acessos.py`, que reusa a rota e o seletor da família. A forma atual do catálogo não afrouxa.

## Como interpreta

Módulo novo e puro, `scripts/lib/acessos.py`: linhas entram, fatos saem.

- **Normaliza antes de julgar:** corta a consulta (`?`), decodifica, resolve `.` e `..`, junta barras repetidas e ignora maiúsculas. `/.env`, `/.env?a` e `//.ENV` são o mesmo arquivo.
- **Entrega:** `GET`, status 200 ou 206, tamanho maior que zero. `wp-config.php` executado responde vazio e não conta. Tamanho ausente não é zero: vira "confira".
- **Página padrão, sem item:** só para status 200. O tamanho fica a até 5% do de entregas de **dois outros tipos** no mesmo site (nunca entre sites não identificados), ou de qualquer tamanho lido da página inicial. Repetir o mesmo tipo nunca prova nada: seria o atacante apagando o próprio aviso.
- **Resposta 206 (pedaço):** quem pede escolhe o tamanho. Nunca serve de comparação, não escolhe o dia da página inicial, nunca é absolvida, e vai no máximo a "confira". O achado não guarda o tamanho dela: só "já tratei" a cobre.
- **Evidência forte (`arquivo_exposto`), com as três condições:** o tamanho da página inicial é conhecido **no dia daquela entrega** e fica fora da faixa; o site respondeu 404 ou 410 a **outro caminho do mesmo tipo**, prova de que distingue o que existe; e nenhum outro caminho do tipo recebeu tamanho parecido.
- **Dúvida (`arquivo_a_conferir`):** toda entrega que sobra, inclusive em site além do limite de 4.
- **Quem foi:** vale `ClientAddr`, o endereço da conexão. `ClientHost` não é usado, porque o Traefik o troca pelo `X-Forwarded-For` sem conferir `[doc: https://raw.githubusercontent.com/traefik/traefik/master/pkg/middlewares/accesslog/logger.go · master · 2026-12-31]`. Se ele é da rede do Cloudflare, o visitante é o `Cf-Connecting-Ip` `[doc: https://developers.cloudflare.com/fundamentals/reference/http-headers/ · sem versão · 2026-12-31]`; se é outro público, é ele mesmo, dito como "endereço da conexão", porque pode ser outro serviço intermediário (o do cabeçalho sai como "endereço informado pelo Cloudflare"); se é privado, ou falta o cabeçalho, "não dá para saber quem". As redes do Cloudflare ficam num arquivo da skill, com a data.
- **Lido inteiro** exige: a prova, a linha mais antiga nas primeiras 24 h do período e os 7 dias lidos. Sem a prova, os sites ficam "não verificados": o Traefik pode guardar só erros, omitir o tamanho ou ter parado de enviar o log. Com linha mais antiga posterior, dia não lido ou limite atingido também em "entregues", é "lido em parte", com a data de início.
- Limite atingido só na primeira consulta não esconde entrega: a contagem sai como "mais de N". Buraco no meio do período não é visível, e a ressalva diz isso.

## Encaixe

- **Fatos:** o alvo docker ganha `fatos.acessos`, e a rodada, o marcador `opcoes.dias_de_acessos`. Relatório antigo sem ele continua só com SSH, sem dizer que os sites falharam.
- **Cluster sem `logs_url`:** "faltou verificar os sites", com a linha a pôr no `alvos.toml`.
- **`objeto`:** `<site> · <tipo do arquivo>`. O achado leva a primeira entrega e, para cada tamanho distinto, a última. Acima de 10 tamanhos, guarda os 10 mais recentes e marca "variável".
- **Um item por `objeto`:** havendo evidência forte, ela absorve a dúvida. Um `arquivo_exposto` aberto não vira "confira" numa rodada seguinte.
- **Fica aberto:** `trazer_entradas_abertas` só olha servidor `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/historico.py:52]`; passa a trazer também `arquivo_exposto` de alvo docker. Se o `objeto` já existe na rodada, junta os dois: a primeira data mais antiga e todos os tamanhos. `arquivo_a_conferir` some quando sai dos 7 dias.
- **Resposta do dono:** o aceite casa só pelo `objeto` `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/aceites.py:30]`, e `desde` só tem o dia. Para as duas regras novas, que o aceite trata como uma só, ele exige `objeto` e um destes campos, gravados por `configurar.py aceitar`:
  - "já tratei" grava `tratado_em`, com data e hora, nunca no futuro: cobre se **todas** as últimas entregas forem até ali;
  - "alarme falso" grava `tamanhos`: cobre se **todos** os do achado estiverem a até 5% de um deles. É recusado para "site não identificado" e para tamanho "variável".
  - Os dois se somam no mesmo caso: juntos, têm de cobrir todas as respostas.
  - Os dois são definitivos: sem `revisar_em` e nunca obsoletos. A lista de campos aceitos no `config.toml` ganha os dois novos.
- **Uma lista só, `REGRAS_DE_INVASAO`** em `lib/regras.py`, com `entrada_suspeita` e `arquivo_exposto`, no lugar do nome fixo em nota, saúde, urgência, histórico e aceite. A nota já limita a 59 por invasão `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/nota.py:113]`; a capa diz se a causa é servidor ou site.
- **Histórico:** item que sumiu porque o log não foi lido não é "resolvido".
- **Registros:** regras, textos, duas fichas em `references/remediacao/`, `SKILL.md` e `references/what-to-collect.md`.

## Erros

Falha do Loki vira motivo em "O que faltou verificar", sem derrubar a auditoria nem citar texto do log. Dias já lidos valem, e a parte fica "lida em parte". Resposta sem nenhuma linha de acesso nos 7 dias é "não verificado", nunca zero.

## Testes

Loki falso e linhas inventadas, com IPs de documentação: vazamento; mesma página para tudo, com tamanho variando; site que bloqueia `.git` e devolve o aplicativo em `/.env`; `Range` em três tipos expostos; cada linha da tabela de tipos; o mesmo arquivo com `?a` e `?b`; `/.e%6ev`, `%2e` e maiúsculas; `wp-config.php` vazio; `HEAD`; página inicial desconhecida; `ClientHost` e `Cf-Connecting-Ip` forjados; conexão privada; Loki reiniciado há 2 dias; log só com erros; log sem tamanho; log parado há 3 dias; nome de site com aspas e chaves; dezenas de sites inventados; limite atingido num dia; erro 500, demora e resposta grande no meio; dois alvos no mesmo Loki; linha do próprio Loki; "já tratei" seguido de nova entrega; "alarme falso" com outro tamanho e com dois tamanhos no mesmo item; vazamento que sai dos 7 dias; relatório da versão anterior; cada linha da tabela de frases. A suíte inteira e as folhas do PDF continuam passando.

## Não-objetivos

Login nos sites; varredura como item; acessar o site para conferir; `phpinfo` e painéis expostos; log lido fora do Loki; proxy que não seja o Traefik; bloquear endereço; consertar o Loki do dono.

## Restrição de simplicidade

Um módulo puro e um que lê o Loki, com as consultas nele. Limites fixos no código, menos o de memória do Loki. Sem interface comum para as próximas fatias.

## Appetite

Médio: cerca de 11 tasks. Se apertar, sai primeiro a consulta da página inicial: sem ela, a entrega que seria "exposto" vira "confira".

## Decisões

| Contexto | Decisão | Descartado | Consequência |
|---|---|---|---|
| Quem filtra | O Loki filtra, a skill julga | Ler todos os acessos (pesado); agregar no Loki (teto de 500 séries) | Só vê os tipos da lista |
| 200 não prova vazamento | Comparar com outros tipos, com a página inicial e com o 404 do mesmo tipo | Mesmo tamanho em vários caminhos (o atacante forja); acessar o site | Sobra um grupo "confira" |
| Loki pequeno pode cair | Parar no primeiro erro e trancar a rodada | Repetir; tolerar duas quedas | Um erro passageiro deixa a leitura parcial |
| "Já tratei" não pode calar vazamento novo | Aceite com hora ou tamanho | Aceite só pelo `objeto` | Dois campos novos no aceite |
| Vazamento real pedido num só caminho | Sai como "confira" | Tratar como forte (derruba a nota com página comum) | O dono precisa abrir e ver |

## Restrições verificáveis

- Nenhum caminho recebido aparece em `report.json`, HTML, PDF nem stdout (teste com marcador).
- Depois do primeiro erro, nenhum outro pedido vai àquele `logs_url` na rodada (o Loki falso conta os pedidos).
- No máximo 20 consultas de log por `logs_url` nesta leitura, nunca duas ao mesmo tempo.
- Com a memória acima de 70% do limite do Loki, nenhuma consulta de log é feita depois da medição (Loki falso que informa memória crescente).
- Sem a prova e os 7 dias lidos, a parte nunca sai com estado `ok`.
- `Cookie` e `Authorization` não aparecem em nenhuma consulta.

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| Um dia filtrado cabe na memória de um Loki pequeno | A auditoria derruba o Loki | **Medido em 2026-12-31**, numa cópia isolada com 512 MB: até 15 s por dia, e a memória soma a cada dia diferente. 2,7 dias levaram a cópia a cerca de 80% do limite. Por isso a parada por memória |
| Página padrão varia até 5% | Alarme falso ou vazamento escondido | **Medido no mesmo log:** 33 respostas, 31 reconhecidas como página comum, 2 "confira", nenhuma evidência forte |
| Parar em 70% do limite dá folga para um dia inteiro | Um dia muito cheio ainda derruba o Loki | Na auditoria real, com autorização do dono, olhando a memória. Loki menor que 512 MB precisa declarar o limite |
| A página inicial e o arquivo secreto são registrados com a mesma compressão | Alarme crítico falso num site que devolve o aplicativo em `/.env` e 404 em outro caminho | Na auditoria real, olhando os itens críticos. Limite conhecido |

## Rollout

Versão menor nova da skill, sem migração. Quem não declara `logs_url` só ganha a linha em "faltou verificar".

## Revisões do spec

- **2026-12-31** — Medição numa cópia isolada do Loki, antes do plano: a memória soma a cada dia lido. O dono escolheu parar pela memória (350 MB e o dobro do início). Prazo de 90 para 150 s, e as páginas mais acessadas passam a ser lidas antes.
- **2026-12-31** — O código testado na cópia, antes do plano, mudou cinco pontos: as consultas ficam no código, e não no catálogo; a memória é medida antes de toda consulta, e não só de cada dia; "já tratei" e "alarme falso" se somam no mesmo caso; o item diz se o arquivo estava na raiz ou numa subpasta; e o item "confira" nunca vira só uma contagem, como os outros de gravidade baixa num relatório grande.
- **2026-12-31** — Revisor do plano, nove problemas corrigidos. O dono trocou a regra de memória: parar em 70% do limite do Loki, com `logs_memoria_mb` opcional e 512 MB como padrão, porque o dobro do início não protegia um Loki que já começasse cheio. O resto: caminho com `.` e `..`, TAB no cabeçalho e sites sem nome não escondem mais um vazamento; a página inicial de um dia não acusa a entrega de outro; resposta malformada também tranca, e o nosso próprio prazo não. Limite conhecido: pedidos com caminho enorme podem estourar os 8 MB da resposta; o relatório diz que não leu.
- **2026-12-31** — Code review, oito problemas corrigidos. Pedir um pedaço do arquivo não rebaixa mais um vazamento; `tratado_em` só vale no formato exato e nunca no futuro, também quando escrito à mão; dia cheio interrompido guarda o que já leu; erro ou demora em `/metrics` tranca o Loki.
