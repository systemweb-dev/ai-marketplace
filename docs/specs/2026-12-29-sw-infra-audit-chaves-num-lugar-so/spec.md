---
titulo: sw-infra-audit: chaves num lugar só
slug: 2026-12-29-sw-infra-audit-chaves-num-lugar-so
criado: 2026-12-29
estado: concluido
mapa: 2026-12-29-sw-infra-audit-chaves-de-acesso-e-ferramentas-citadas-pelo-dono
fatia: 1
---

# sw-infra-audit: chaves num lugar só

> Dossiê deste trabalho. `spec.md` é a fonte da verdade do design; `plan.md` é o passo a
> passo de execução; `referencias/` guarda o material de apoio (prints, PDFs, diagramas).

Fatia 1 do mapa [chaves de acesso e ferramentas citadas pelo dono](../2026-12-29-sw-infra-audit-chaves-de-acesso-e-ferramentas-citadas-pelo-dono/spec.md). Alvo: a skill publicada `sw-infra-audit` 0.22.0 (fonte fora do git, publicada por `make sync`).

## Objetivo & outcome

Rodar a auditoria sem exportar variável: as chaves moram em `~/.config/sw-infra-audit/keys.env`, a skill lê dali e diz quais faltam, sem nunca mostrar um valor. Hoje a senha só vem do ambiente e a mensagem de falta manda exportar [visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/credencial.py:86] [usuário].

## Exploração & decisões

Veio da sw-explore-ideas (documento pessoal do dono, fora do repositório). Decidido por menu: arquivo único na pasta do usuário, fora de todo projeto; nome em inglês; padrão de nome `ALVO_COMPONENTE_TIPO`; arquivo primeiro, ambiente de reserva; revisor só no spec [usuário]. Referência do desenho: o cliente do Postgres ignora o arquivo de senhas com permissão mais aberta que 0600 [doc: https://www.postgresql.org/docs/17/libpq-pgpass.html · 17 · 2026-12-29].

## Arquitetura e componentes

- **O arquivo.** `~/.config/sw-infra-audit/keys.env`. A pasta já é conhecida da skill só como lugar do `alvos.toml` antigo [visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/configurar.py:23]; para chaves é uso novo. Caminho fixo a partir da pasta do usuário, sem variável de ambiente no meio.
- **Formato.** Uma linha por chave, `NOME=valor`. Ignoradas: linha vazia e linha iniciada por `#`. BOM inicial e `\r\n` são removidos; espaços em volta do nome são removidos; o valor é literal, tudo depois do primeiro `=`, sem aspas nem expansão. Valor vazio conta como chave ausente. Recusados, citando só o número da linha: linha sem `=`, prefixo `export `, nome fora de `[A-Z_][A-Z0-9_]{0,63}` (a regra de `NOME_DE_VARIAVEL` [visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/configurar.py:319]), nome repetido e arquivo que não decodifica em UTF-8 (a exceção original é descartada com `from None`, porque carrega o conteúdo).
- **`scripts/lib/keys.py` (novo).** `ler(caminho=None) -> dict[str, str]` e `acrescentar(nomes, caminho=None)`. Abre com `os.open(..., O_RDONLY | O_NOFOLLOW)` e confere pelo descritor (`fstat`), antes de qualquer `read`: arquivo regular, dono igual ao usuário efetivo, nenhum bit de grupo ou de outros. Falhou, levanta `ArquivoDeChavesRecusado` com o caminho e o comando `chmod 600`. Arquivo ausente devolve `{}`. O módulo não lê variável de ambiente.
- **`ArquivoDeChavesRecusado`** mora em `credencial.py` como subclasse de `CredencialFaltando`, porque os adaptadores só capturam essa família [visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/adaptadores/admin_http.py:150] [visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/adaptadores/produto_ssh.py:183].
- **Ligação dentro de `credencial.py`.** `de_componente` e `de_componente_ssh`, quando recebem `ambiente=None` [visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/credencial.py:82], passam a montar a fonte como ambiente do processo sobreposto pelo arquivo (o arquivo vence). Os adaptadores não mudam e nunca recebem o dicionário de chaves [visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/adaptadores/admin_http.py:149] [visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/adaptadores/produto_ssh.py:175]. Arquivo recusado é recusa total: o ambiente não vale como reserva nessa rodada, e o motivo é um só.
- **`credencial.situacao(nomes) -> dict[str, str]` (novo).** Para cada nome: `no arquivo`, `no ambiente` ou `faltando`. Fica em `credencial.py` porque um teste existente proíbe ler o ambiente fora dele e do `runner` [visto: plugins/sw-infra-audit/skills/sw-infra-audit/tests/test_seguranca_batch6.py:128].
- **`configurar.py keys` (novo).** Acha o arquivo de alvos pelas mesmas opções dos outros subcomandos e imprime a situação de cada nome citado em `senha_env`; avisa nome que está no arquivo e nenhum componente cita. Com `--criar`: cria a pasta com 700 e o arquivo com `os.open(O_CREAT | O_EXCL | O_NOFOLLOW, 0o600)`; se já existe, confere dono e modo antes, garante quebra de linha no fim e acrescenta `NOME=` para cada nome faltando. Nunca altera linha existente.
- **Sugestão de nome.** No comando `leitura`, `--senha-env` deixa de ser obrigatório no modo `senha` [visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/configurar.py:332]: sem ele, grava `<ALVO>_<COMPONENTE>_PASSWORD`, em maiúsculas, com o que não for letra ASCII ou dígito trocado por `_`. Se o resultado não passar em `NOME_DE_VARIAVEL`, o comando para e pede `--senha-env`.
- **Mensagens.** As duas mensagens de falta [visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/credencial.py:86] [visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/lib/credencial.py:158] mantêm o trecho "não está no ambiente" (um teste o exige [visto: plugins/sw-infra-audit/skills/sw-infra-audit/tests/test_adaptador_produto_ssh.py:110]) e trocam "exporte-a" por "nem no keys.env" com o caminho e o comando `configurar.py keys --criar`. O rótulo curto do relatório passa de "falta a senha no ambiente" para "falta a chave de acesso" [visto: plugins/sw-infra-audit/skills/sw-infra-audit/scripts/build_report.py:1741]; é a única expectativa de teste existente que muda [visto: plugins/sw-infra-audit/skills/sw-infra-audit/tests/test_capa_da_rodada_sem_agente.py:123].
- **Textos.** Docstring do topo de `credencial.py` e os trechos do `SKILL.md` que mandam exportar a variável ou dizem que a senha vem só do ambiente (busca por "ambiente" e "export"), mais um parágrafo novo: onde ficam as chaves, o padrão de nome, o comando, e a regra de que chave nunca é pedida nem colada no chat.

## Fluxo de dados

`keys.env` → `keys.ler()` (memória, dentro de `credencial.py`) → `Credencial` / `CredencialSsh` → header de autenticação ou stdin do ssh, só para o destino amarrado. O valor não passa por adaptador, `alvos.toml`, argv, processo filho, log, `report.json`, HTML nem PDF.

## Erros

Arquivo ausente: vale o ambiente. Arquivo recusado: todo componente que declara `senha_env` sai `sem dados` com o motivo da recusa, e a auditoria segue. Nenhuma mensagem cita conteúdo de linha.

## Testes

Unidade, com o teste antes do código, em `tests/` da skill (Python, `pytest` já em uso). Uma fixture automática em `tests/conftest.py` aponta o caminho padrão do `keys.env` para uma pasta vazia, para a suíte nunca ler o arquivo real de quem desenvolve. Casos: recusa por modo, por dono, por symlink e por arquivo não regular, sempre antes de ler; cada recusa de formato cita a linha e nunca o valor; valor vazio conta como ausente; arquivo vence o ambiente; arquivo recusado não cai para o ambiente; `keys` não imprime valor; `--criar` gera 600, não sobrescreve, é idempotente e não cola na última linha sem quebra; nome sugerido inválido pede `--senha-env`; valor plantado não aparece em stdout, stderr, exceção nem `report.json`. No fim, a suíte inteira e uma rodada da `sw-skill-test`.

## Não-objetivos

Cofre de senhas; chave digitada no chat; Redis com senha e Qdrant com chave de API; renomear `senha_env`; ferramentas novas (fatia 2); migrar nomes antigos como `SENHA_BROKER`, que seguem valendo; proteger contra outro processo do mesmo usuário, que sempre consegue ler o arquivo.

## Restrição de simplicidade

Um módulo novo e um subcomando. Sem biblioteca de `.env`, sem aspas, sem expansão, sem vários arquivos, sem cache em disco.

## Appetite

Pequeno para médio: cerca de 8 tasks, uma sessão.

## Decisões

| Contexto | Decisão | Alternativas descartadas | Consequência |
|---|---|---|---|
| De onde vem o valor | arquivo primeiro, ambiente de reserva | só o arquivo (quebra quem usa `export`); carregar no ambiente do processo (espalha a senha) | dois lugares possíveis; `keys` mostra de qual veio |
| Arquivo legível por outros | recusar, sem ler | avisar e seguir | primeira rodada pode parar até o `chmod 600` |
| Formato | `NOME=valor` literal | sintaxe de shell com aspas | senha com aspas funciona sem escape; não dá para usar `source` em valor com espaço |

## Restrições verificáveis

| Restrição | Medida |
|---|---|
| Adaptador não vê o dicionário de chaves | nenhum arquivo em `scripts/lib/adaptadores/` cita `keys` nem passa `ambiente=` |
| Só `credencial.py` e `runner.py` leem o ambiente | o teste existente de `environ|getenv` segue passando sem mudar a lista de permitidos |
| Valor nunca sai | teste planta um valor único e o procura em stdout, stderr, exceções e `report.json`: zero ocorrências |
| Arquivo fora da regra não é lido | com modo 644, dono diferente ou symlink, `ler()` levanta antes de qualquer `read` |
| Nada do que existe quebra | a suíte atual passa mudando só a expectativa do rótulo curto |

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| Nenhum caminho de erro existente imprime o dicionário de ambiente | o valor vazaria num traceback | teste do valor plantado forçando cada exceção de credencial |
| `O_NOFOLLOW` e a conferência de dono existem onde a skill roda | a recusa por symlink ou dono não funcionaria | teste no diretório temporário; onde a plataforma não tiver, dizer que não foi conferido |
| O modo do arquivo é confiável onde a skill roda (Linux e macOS) | a recusa por permissão não protegeria | teste com `os.chmod` no diretório temporário; fora de POSIX, dizer que não foi conferido |

## Rollout

Liga direto: sem `keys.env` o comportamento é o de hoje. Para voltar, basta apagar o arquivo.

## Revisor

Revisão independente do spec em 2026-12-29: 13 pontos, todos incorporados (recusa como subclasse de `CredencialFaltando`, leitura do ambiente só em `credencial.py`, adaptadores sem acesso ao dicionário, abertura por descritor com conferência de dono e symlink, criação atômica com 600, valor vazio como ausente, casos de formato, suíte isolada do arquivo real, textos a atualizar).

## Decisões da execução

- **`keys` mostra só a contagem dos nomes que nenhum componente cita.** O spec previa listar os nomes; um "nome" que ninguém pediu pode ser a chave colada sem `NOME=`, e imprimi-lo seria vazar o valor.
- **`senha_env` fora do padrão não entra no `keys.env` nem aparece na tela.** O `keys` diz só em qual componente ele está. Nome antigo em maiúsculas segue valendo; com minúscula ou símbolo, vale apenas pelo ambiente.
- **A pasta da skill é fechada em 700 mesmo quando já existia.** O spec pedia só "cria a pasta com 700"; numa pasta aberta outro usuário apagaria o arquivo e a rodada cairia para o ambiente sem aviso.
- **Erro do sistema ao gravar vira frase com o rótulo `~/.config/...`**, sem o caminho real da pasta do usuário.
- **`keys --criar` confirma o que criou** e não cria arquivo quando nada falta ou quando não há `alvos.toml`.
- **`ler`, `nomes` e `acrescentar` não recebem caminho:** leem `keys.CAMINHO`, que os testes trocam por uma pasta temporária.
- **Senha colada na conversa não é gravada**, nem no `keys.env`: a skill deixa a linha em branco e recomenda trocar a senha. Decisão nascida do teste da skill, em que o agente sem a skill gravou o valor.
- **Componente de fila continua sem comando** para gravar o `senha_env` (linha escrita à mão no `alvos.toml`); o comando fica para a fatia 2.
