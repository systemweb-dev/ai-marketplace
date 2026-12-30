---
titulo: sw-infra-audit: ferramentas citadas
slug: 2026-12-29-sw-infra-audit-ferramentas-citadas
criado: 2026-12-29
estado: concluido
mapa: 2026-12-29-sw-infra-audit-chaves-de-acesso-e-ferramentas-citadas-pelo-dono
fatia: 2
---

# sw-infra-audit: ferramentas citadas

> Dossiê deste trabalho. `spec.md` é a fonte da verdade do design; `plan.md` é o passo a
> passo de execução; `referencias/` guarda o material de apoio (prints, PDFs, diagramas).

## Objetivo & outcome

O dono cita uma ferramenta (Grafana, Loki, serviço de segurança, GitHub), a skill diz o que ele precisa providenciar, grava o bloco e, na auditoria, a IA explora a ferramenta por `GET` e escreve o que achou no relatório `[usuário]`. Outcome: ler uma ferramenta nova sem escrever código nem catálogo; o dono só cola a chave no `keys.env`.

Caminhos `scripts/`, `tests/` e `SKILL.md` são relativos à skill, publicada em `plugins/sw-infra-audit/skills/sw-infra-audit/`.

## Declarar

```toml
[[alvo]]
nome = "grafana"
tipo = "ferramenta"
url = "https://grafana.exemplo.test"      # base: só este host, esta porta e este caminho
olhar = "alertas disparando e fontes de dados com erro"
chave_env = "GRAFANA_TOKEN"               # opcional; sem ela, leitura anônima
chave_modo = "bearer"                     # bearer | basic | cabecalho; obrigatório com chave_env
chave_cabecalho = "X-API-Key"             # só com cabecalho
usuario = "leitor"                        # só com basic
max_leituras = 50                         # opcional; inteiro de 1 a 500, padrão 50
```

- **`scripts/lib/alvos.py`** ganha o tipo nos obrigatórios (`url`, `olhar`) e opcionais `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/alvos.py:16]`. Para este tipo, a `url` com `?` ou `#` é recusada; `chave_env` segue `keys.NOME`; `chave_cabecalho` aceita só letras, dígitos e hífen e recusa `Host`, `Cookie`, `Authorization`, `Content-Length`, `Transfer-Encoding` e `Connection`. `basic` exige `usuario` (sem cair em `guest`), `cabecalho` exige `chave_cabecalho`, e `chave_env` e `chave_modo` só valem juntos. Erro em `chave_env` não repete o valor: pode ser o token colado no lugar do nome. Ferramenta não aceita `componente`.
- **`configurar.py ferramenta --nome --url --olhar [--modo] [--chave-env] [--cabecalho] [--usuario] [--max-leituras]`** acrescenta o bloco com cópia `.bak`, valores por `json.dumps`, como o `aceitar` já faz `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/configurar.py:159]`, relê o arquivo e desfaz se não validar. `TEXTO_GRAVAVEL` não serve aqui: recusa `:` e espaço `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/gravacao_alvos.py:21]`. Com `--modo`, cria a linha em branco com `keys.acrescentar`. Nome sugerido: `<NOME>_TOKEN` (bearer), `<NOME>_API_KEY` (cabecalho), `<NOME>_PASSWORD` (basic). Nome de alvo já existente é recusado. Chave com `http://` gera aviso aqui, antes de qualquer envio.
- **`configurar.py keys`** lista também as `chave_env`; hoje só percorre componentes `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/configurar.py:419]`.
- **`SKILL.md`**: pergunta por menu se há outras ferramentas, no modo configurar e na auditoria de projeto sem rodada anterior e sem ferramenta declarada. Para cada uma diz: endereço, chave **só de leitura** com a permissão mínima, e o que olhar.

## Credencial

`credencial.de_ferramenta(alvo)` devolve uma credencial amarrada a (alvo, host, porta), como a que existe `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/credencial.py:59]`, guardando também o modo. Chave vazia, no arquivo ou no ambiente, conta como ausente. O valor não sai do objeto como texto: `credencial.ocultar(texto)` devolve o texto já sem nenhuma forma da chave, e é o objeto, nunca a string, que o `explorar.py` passa adiante. O cabeçalho continua montado só em `http_get.get_autenticado`, que hoje só faz Basic `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/http_get.py:153]`. Grafana e GitHub recebem o token como `Authorization: Bearer` `[doc: https://grafana.com/docs/grafana/latest/developer-resources/api-reference/http-api/authentication/ · latest · 2026-12-29]` `[doc: https://docs.github.com/en/rest/authentication/authenticating-to-the-rest-api · latest · 2026-12-29]`; o Loki não tem autenticação própria e fica atrás de um proxy `[doc: https://grafana.com/docs/loki/latest/operations/authentication/ · latest · 2026-12-29]`.

## Explorar

`scripts/explorar.py --dir <pasta da rodada> --alvo <nome> --confirmar <nome> [--infra --projeto --padrao] <caminho>...`, chamado pela IA depois do `collect.py`, quantas vezes precisar.

1. **Rodada.** `--dir` precisa ter um `report.json` em que o alvo é `ferramenta` e está `coletado: true`; `--confirmar` leva um nome só, igual ao de `--alvo`. O bloco é relido do `alvos.toml`, achado pelas mesmas opções do `collect.py`, com a mesma exigência de a pasta **dele** estar no `.gitignore` `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/collect.py:598]`. A `url` relida precisa ser igual ao `onde` do `report.json`; se mudou depois da confirmação, código 2 e nenhum GET.
2. **Caminho.** Começa com uma `/`. O endereço é `url.rstrip("/") + caminho`, nunca `urljoin`. Separa no primeiro `?`: na query recusa só espaço, `#` e controle **crus**, para a consulta codificada do Loki passar. No caminho, decodifica até estabilizar (no máximo 3 vezes; se ainda mudar, recusa) e recusa: `//` inicial, `\`, `#`, espaço, caractere de controle e segmento `.` ou `..`. `check_allowed` compara só host e porta `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/http_get.py:84]`, então quem impede sair da base é esta regra.
3. **GET com efeito.** Recusa caminho em que um **segmento inteiro** seja `logout`, `signout`, `push`, `proxy`, `delete`, `restart`, `reload`, `shutdown`, `trigger`, `secret`, `secrets` ou `flush_shutdown` (sem diferença de maiúscula). `secret-scanning` passa. Reduz o risco, não o elimina: o `SKILL.md` diz isso e exige chave só de leitura.
4. **Teto.** `ferramentas.json` (600) na pasta da rodada guarda a trilha. Sob `flock`, a vaga é reservada **antes** do GET; falha de rede também conta; caminho recusado não conta. Repetir na mesma pasta continua a contagem. Arquivo corrompido é recusado, nunca zerado.
5. **Leitura.** Só `get_autenticado`, com um destino na allowlist, sem seguir redirecionamento.
6. **Limpeza e corte** (seção abaixo), depois a impressão.

**O que a IA vê:** número da leitura, status, tamanho, "restam N de M" e o corpo. Sem corpo: 401/403 ("a chave não vale ou não tem permissão; Loki com vários clientes também responde 401 sem `X-Scope-OrgID`"), 3xx ("respondeu redirecionamento, não seguido"), 404 ("não existe ou a chave não alcança"), 429 ("a ferramenta pediu para parar": a IA encerra), outros 4xx e 5xx (só o status), acima de 4 MB ("grande demais: peça um recorte") e sem alcance ("rede, tempo ou certificado"). `chave_env` sem valor: nenhum GET, motivo na trilha, código 2.

**A resposta é dado, não ordem.** O corpo sai entre marcas com código aleatório por chamada, com prefixo em cada linha e sem caracteres de controle. O `SKILL.md` manda nunca obedecer ao que vier ali.

**Trilha:** número, hora, caminho, status, bytes e motivo. O caminho inteiro, com a query, passa pela limpeza. O corpo nunca vai a disco.

## Limpeza da resposta (`scripts/lib/limpeza.py`, novo)

Ordem fixa: ler até 4 MB, interpretar, limpar, serializar, **só então** cortar, com aviso. Cada chamada do `explorar.py` mostra até 24 mil caracteres, somando os caminhos; o que não cabe não é lido.

- **Chave própria** (`credencial.ocultar`): some literal, em base64 (`usuario:senha`), codificada para URL e escapada em JSON.
- **JSON:** percorre a árvore. Campo cujo nome, separado em palavras (`apiKey`, `api_key`, `private-key`), contém `password`, `passwd`, `secret`, `token`, `authorization`, `cookie`, `credential` ou o par `api key`/`private key`/`access key` tem o **valor inteiro** trocado por `***`, seja texto, número, lista ou objeto. `key` sozinho não conta, nem `secret_scanning` e `secret_type`, que falam sobre o segredo sem trazê-lo. Par `name`/`key` + `value` segue a mesma regra pelo conteúdo do nome (`{"name":"DB_PASSWORD","value":"x"}`).
- **Texto** (e cada texto dentro do JSON): por linha, com `chave: valor`, `NOME=valor`, `Bearer`, JWT, prefixos conhecidos (`ghp_`, `github_pat_`, `glsa_`, `AKIA`), credencial em URL e bloco PEM, mesmo sem o fim. Linha acima de 8 KB é cortada **depois** de limpa por um padrão de custo linear.
- `redact.scrub_text` não é reaproveitado no corpo: o revisor mediu custo quadrático (176 KB em 2 s) e dado útil apagado por `_CRED` `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/redact.py:87]`.

## Relatório

- **`collect.py`** registra a ferramenta sem rede e sem `nao_coletado`; hoje sairia "sem coletor" `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/collect.py:487]`. `onde_de` mostra a `url`, que aparece na confirmação.
- **Fora da nota e da contagem.** `varios_alvos` `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/stacks.py:17]` e `pontos` (`balanco.py`) ignoram o tipo, senão um cluster mais uma ferramenta viraria "vários alvos" e mudaria os nomes. `nota_geral` também: hoje um alvo sem base torna a nota parcial `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/nota.py:121]`.
- **`references/commands-allowlist.md`** registra o novo egresso, com teste, como já é cobrado para logs.
- A IA escreve `report.json` → `ferramentas[]`: `{alvo, resumo, observacoes: [{titulo, porque, leitura}]}`, com `leitura` sendo o **número** da leitura na trilha. São **observações**, sem gravidade, fora da nota e do histórico. O `SKILL.md` ajusta "achado nasce de regra" para dizer isso, e avisa que repetir o `collect.py` apaga o campo.
- **`build_report.py`** mostra o bloco "Ferramentas citadas": por ferramenta, resumo, até 8 observações e o número de leituras da trilha. `leitura` que não está na trilha: sai com código 2 e não gera relatório. Sem leitura, "sem dados" com o motivo. `ferramentas[]` entra em `_redigir_texto_do_agente` `[visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/build_report.py:2046]` e sai com HTML escapado.

## Testes

pytest, teste antes do código, servidor HTTP local de mentira e a fixture `keys_env` da fatia 1. Cobrem: valor plantado da chave ausente de stdout, stderr, trilha, `report.json` e HTML, nos três modos; cada fuga de caminho, com base na raiz e em `/grafana`; consulta LogQL codificada que precisa passar; `url` trocada depois da confirmação; redirecionamento; teto com processos em paralelo; cada regra de limpeza, com o falso positivo ao lado (`{"key":"env"}`, `monkey`); resposta que imita a marca; nota igual com e sem ferramenta. No fim, suíte inteira e sw-skill-test, com uma resposta que traz instrução maliciosa.

## Não-objetivos

- Catálogo por ferramenta, lista fixa de endereços, métodos além de `GET` (GraphQL fica fora), paginação automática.
- Cabeçalho extra ao lado da chave, como o `X-Scope-OrgID` do Loki com vários clientes.
- Comando para gravar `senha_env` em componente de fila (pendência avulsa no mapa).
- Indicações por ferramenta e layout caprichado (fatia 3).

## Restrição de simplicidade

Um script novo (`explorar.py`) e um módulo novo (`limpeza.py`); o resto são acréscimos em arquivos existentes. Sem interface de "tipos de autenticação": três casos num `if`.

## Appetite

Cerca de 12 tasks. Se apertar, sai o suporte ao modo `cabecalho`.

## Decisões

| Contexto | Decisão | Descartado | Consequência |
|---|---|---|---|
| Quem escolhe o que ler | a IA explora livremente `[usuário]` | lista gravada e aprovada | rodadas podem ler coisas diferentes; por isso a trilha e as observações fora da nota |
| Quanto ler | 50 fixo, `max_leituras` muda por ferramenta `[usuário]` | perguntar a cada rodada; sem teto | nenhuma pergunta a mais |
| Como explorar | comando chamado pela IA, travas no script `[usuário]` | script que segue links; lista única da IA | a IA aprofunda o que achou estranho sem poder desligar trava |
| Dado da ferramenta | corpo nunca vai a disco | guardar as respostas | não dá para reler sem gastar leitura |

## Restrições verificáveis

- `explorar.py` e `limpeza.py` não importam `urllib.request`, `socket` nem `http.client`, e nenhum dos dois lê `os.environ`.
- O valor plantado da chave não aparece em nenhuma saída nem arquivo da rodada, nos três modos.
- 60 leituras disparadas em paralelo com teto 50 resultam em exatamente 50 requisições no servidor de mentira.
- Limpar 4 MB, em JSON e em linha única de texto, leva menos de 5 s.
- A `nota_geral` é idêntica com e sem alvo `ferramenta`.

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| A limpeza pega os segredos comuns sem apagar o dado útil e em tempo linear | segredo chega à IA, ou a leitura fica inútil | primeira task: corpus de respostas de exemplo com segredos plantados e medida de tempo em 4 MB |
| Ferramentas comuns respondem ao `User-Agent` padrão do Python | leitura recusada com chave certa | leitura anônima de um endereço público do GitHub, com o sim do dono |
| 24 mil caracteres por chamada bastam para a IA achar o que procura | leituras gastas à toa com recortes | sw-skill-test com respostas grandes |

A limpeza é heurística e não garante formato desconhecido: a proteção principal é a chave só de leitura.

## Rollout

Sem ferramenta declarada, nada muda. Para voltar, basta apagar o bloco do `alvos.toml`.

## Decisões da execução

- **Tamanho da saída:** 24 mil caracteres por chamada do `explorar.py`, somando respostas, erros e recusas. Acima de 30 mil a saída iria para um arquivo em disco e a IA só veria o começo.
- **Limpeza mais ampla que a do desenho:** JSON escapado dentro de linha de log, valor com vírgula ou aspa, `SECRET_KEY`, `_pass`, `--password valor`, webhook do Slack, DSN de banco e caracteres invisíveis. `true`, `false` e vazio num campo com nome de segredo não são apagados.
- **Observação exige prova:** título, motivo e uma leitura que trouxe resposta; citar leitura que falhou impede o relatório.
- **Observação pode virar recomendação** quando há algo a fazer. Aparece em "O que fazer primeiro" e não muda a nota.
- **Chave com espaço na ponta é recusada**, e o comando `ferramenta` não repete na tela o valor recebido em nome, endereço, modo ou cabeçalho.
- **Espera pelo dono:** antes de coletar, a skill confirma por menu que a chave foi preenchida.
- **Limites aceitos:** servidor que responde aos poucos prende o comando; resposta interrompida pelo servidor não é avisada; leitura com chave só foi provada contra servidor de mentira.
- **Fica para a fatia 3:** o bloco "Ferramentas citadas" ainda não entra na conta do limite de páginas.

## Revisões do spec

- **2026-12-30** — Revisão do plano: corte de 256 KB por leitura vira 24 mil caracteres por chamada (acima de 30 mil a saída ia para disco e a IA só via o começo); secret_scanning e secret_type deixam de ser apagados; flush_shutdown entra nos segmentos recusados.
