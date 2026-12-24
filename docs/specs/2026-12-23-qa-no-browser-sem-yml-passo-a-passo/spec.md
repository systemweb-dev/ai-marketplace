---
titulo: QA no browser sem yml, passo a passo
slug: 2026-12-23-qa-no-browser-sem-yml-passo-a-passo
criado: 2026-12-23
estado: concluido
---

# QA no browser sem yml, passo a passo

> Dossiê deste trabalho. `spec.md` é a fonte da verdade do design; `plan.md` é o passo a
> passo de execução; `referencias/` guarda o material de apoio (prints, PDFs, diagramas).

**Relacionado:** muda de rumo o mapa [2026-12-19-sw-browser-qa-testar-o-sistema-no-browser](../2026-12-19-sw-browser-qa-testar-o-sistema-no-browser/spec.md): a decisão "fluxos em `docs/e2e/fluxos.yml`" cai e a fatia 4 deixa de existir na forma descrita lá.

## Objetivo & outcome

A `sw-browser-qa` se perde: ao ouvir "testa o cadastro", vai escrever e validar `fluxos.yml` em vez de testar, e erra nome de botão e de campo por não ler o código [usuário]. Depois desta mudança: pedido → lê o código da tela pedida → executa um passo por vez sem janela → mostra o resultado. Nenhum arquivo de fluxo é criado [usuário].

**Outcome:** zero arquivo novo no projeto por teste (fora a pasta de relatório, já ignorada pelo git) e passo corrigido pela resposta da tela, não por chute.

## Como funciona

1. **Ler o código do pedido**: só a rota, a tela e o que ela chama. Saem daí o endereço, os nomes de campos e botões e o sinal de sucesso. `docs/e2e/mapa.md`, se existir, é atalho para achar a tela.
2. **Roteiro no chat** em 3 a 6 linhas, e já começa. Pergunta antes só se: o alvo não é local e o teste cria dado, ou há ação destrutiva (excluir, remover, cancelar, pagar).
3. **Sessão viva**: um processo em segundo plano segura o browser e recebe um passo por vez.

   ```
   QA abrir --raiz . --alvo http://localhost:8080 --rota /clientes [--ver] [--tela desktop|mobile|ambas]
   QA passo clicar "text=Novo cliente"
   QA passo preencher '{"#nome":"Padaria {{rodada}}"}'
   QA passo conferir '{"texto":"Cliente salvo"}'
   QA fechar
   ```

   Cada `abrir` e `passo` imprime um JSON: `ok`, `url`, `titulo`, `botoes`, `links`, `campos`, `console`, `rede`, `estouro`; na falha, `motivo` (`seletor`, `conferir`, `navegacao`, `tempo`), `erro` e `print`.
4. **Passo que falha**: o agente lê a resposta e o código, corrige e repete; no máximo 2 correções por passo, depois para e reporta como achado.
5. **Mobile**: com `--tela ambas` (padrão), o `fechar` repete no iPhone 15 os passos que deram certo no desktop, sem o agente reenviar nada.
6. **Resultado**: o `fechar` grava a pasta de relatório de hoje (`resultado.json`, prints, `relatorio.html`). Leitura do resultado e relatório por público não mudam.

## Arquitetura e componentes

- `scripts/sessao.mjs` (novo): o processo da sessão. Guarda browser, página, lista de passos que passaram, console, rede e estouros. Escuta num socket local; o endereço e o PID ficam num arquivo em `~/.cache/sw-browser-qa/`. Morre sozinho após 10 minutos sem passo.
- `scripts/qa.mjs`: ganha `abrir`, `passo`, `fechar`; perde `validar` e `rodar`. `abrir` encerra sessão anterior que tenha ficado viva.
- `scripts/executor.mjs`: `executar` (um passo) é exportado e reaproveitado pela sessão [visto: plugins/sw-browser-qa/skills/sw-browser-qa/scripts/executor.mjs:48]; `rodarFluxo` continua, usado pelo `fechar` para repetir no mobile [visto: plugins/sw-browser-qa/skills/sw-browser-qa/scripts/executor.mjs:74].
- `scripts/telas.mjs`: a função `ler` (título, botões, links, campos) é exportada e vira a resposta de cada passo [visto: plugins/sw-browser-qa/skills/sw-browser-qa/scripts/telas.mjs:32].
- `scripts/fluxos.mjs`: sobra só a validação de um passo (verbos e critérios); sai a leitura do YAML. A dependência `yaml` sai de `deps.mjs` [visto: plugins/sw-browser-qa/skills/sw-browser-qa/scripts/deps.mjs:7].
- `scripts/login.mjs`: mantém a sessão salva em `docs/e2e/.auth/<host>.json`; sai o login por bloco do YAML.
- `SKILL.md`: seções "Os fluxos" e "Rodar" dão lugar a "Ler o código" e "Executar"; sai "proponha de 3 a 6 fluxos" [visto: plugins/sw-browser-qa/skills/sw-browser-qa/SKILL.md:35]. `references/fluxos.md` vira `references/passos.md` (verbos, critérios, seletores, formato da resposta).

## O que morava no YAML

- **Alvo**: perguntado sempre; as opções vêm do que o agente achar no projeto (`.env`, docker-compose) mais o "Other".
- **Login**: havendo sessão salva, usa. Sem sessão, o agente lê a tela de login no código e loga com passos normais; o valor `{{env:E2E_USUARIO}}` / `{{env:E2E_SENHA}}` é trocado pelo script (ambiente ou `.env` da raiz) e nunca aparece no comando nem na resposta. Login que deu certo grava a sessão. Sem variável: mostra o comando `codegen` para o usuário rodar, como hoje.
- **Tela e tempo**: viram `--tela` e `--tempo` do `abrir` (padrões: ambas, 10 s).
- **Mapa do sistema**: `QA telas` usa a sessão salva em vez do bloco `login`.

## Erros

Alvo fora do ar: `abrir` sai com 2 e nada mais roda. `passo` sem sessão viva: sai com 2 dizendo para rodar `abrir`. Verbo ou argumento inválido: sai com 2 sem tocar no browser. Variável `env:` ausente: sai com 2 com o nome dela.

## Testes

`node --test` contra o app de exemplo de `tests/app`: abrir e resposta com campos e botões; passo que passa e que falha (motivo e print); troca de `{{env:…}}` sem vazar o valor na saída; `fechar` repetindo no mobile e gravando `resultado.json`; sessão anterior encerrada no `abrir`; `skill.test.mjs` garantindo que `SKILL.md` e `references/` não citam `fluxos.yml`. Sem e2e com modelo.

## Não-objetivos

Guardar passos para repetir [usuário]; migrar `fluxos.yml` existente; gerar `.spec.ts`; exploração automática clicando em tudo; mudar o relatório por público ou o formato do mapa.

## Restrição de simplicidade

Um processo, um socket, um arquivo de estado. Sem fila de sessões, sem várias sessões ao mesmo tempo, sem formato novo de resultado: o `resultado.json` mantém os campos de hoje.

## Appetite

8 a 10 tasks. Primeiro corte, se apertar: a troca de `{{env:…}}` (o login fica só por sessão salva).

## Decisões

- **Sem arquivo de fluxo.** Contexto: o `.yml` virou o centro e a skill parou de testar. Decisão: nada é guardado. Descartadas: guardar a pedido, guardar sozinha [usuário]. Consequência: repetir um teste é reler o código.
- **Sessão viva, um passo por vez.** Contexto: nomes chutados falham. Decisão: cada passo devolve a tela. Descartadas: lista de passos de uma vez (só descobre o erro no fim), script novo a cada pedido (relatório sem padrão) [usuário]. Consequência: um processo em segundo plano que a skill precisa encerrar.
- **`fluxos.yml` existente é ignorado.** A skill avisa uma vez que pode ser apagado; não apaga.
- **"Testa o que mudou"** vira pedido normal: o agente lê o `git diff` e testa as telas tocadas. Substitui a fatia 4 do mapa.
- **Versão 0.5.0**, com a `description` reescrita sem citar `fluxos.yml`.

## Restrições verificáveis

| Restrição | Medida |
|---|---|
| Nenhum fluxo gravado | `grep -rn "fluxos.yml" SKILL.md references/ scripts/` não devolve nada, salvo o aviso de arquivo ignorado |
| Senha não vaza | no teste, a saída de `passo` e o `resultado.json` não contêm o valor da variável |
| Sessão não fica órfã | após `fechar`, o PID do arquivo de estado não existe mais |
| Resposta de cada passo | todo `passo` com `ok: true` traz `url`, `botoes` e `campos` |

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| Um processo destacado sobrevive entre duas chamadas de terminal do agente (Claude Code e OpenCode) | a sessão viva não existe; cai para repetir do início a cada passo (o script guarda a lista e reexecuta os anteriores) | spike: `abrir`, esperar 30 s, `passo` em chamadas separadas, nos dois agentes |
| Ler rota e componente basta para achar o primeiro passo | o agente abre a tela errada | rodar em 2 telas de um projeto real escolhidas pelo dono |
| A resposta com até 20 botões e 20 campos cabe e basta para telas grandes | o agente não vê o elemento certo | medir numa tela densa; se faltar, `passo olhar "<seletor>"` restringe a região |

## Rollout

Publicação pelo `make sync SKILL=sw-browser-qa BUMP=minor`, CHANGELOG e `make check`; commit e push só com o sim do dono. Volta: a 0.4.0 está no git.

## Decisões da execução

O que foi construído diferente do desenho acima, e por quê (o registro completo está em "Ajustes durante a execução" do [plan.md](plan.md)):

- **Estado por projeto.** Um arquivo de estado por projeto em `~/.cache/sw-browser-qa/sessoes/`, não um único: os testes da skill rodam sem derrubar uma sessão real. A sessão fala por HTTP em `127.0.0.1`, não por socket.
- **Token por sessão.** O arquivo de estado (modo 0600) guarda um token exigido em todo pedido: sem ele, qualquer programa da máquina mandaria passo para o browser.
- **`{{env:…}}` só para `E2E_*`.** Um passo não pode puxar outro segredo do ambiente para dentro da página. Só as variáveis com `SENHA`, `PASS`, `PWD`, `SECRET`, `TOKEN` ou `KEY` no nome são mascaradas (o usuário não é), e a máscara cobre a forma codificada em URL.
- **Regra do `conferir`.** Um `conferir` que falhou só é corrigido por outro `conferir` que passa; os demais verbos corrigem com qualquer passo seguinte. A resposta ganha `pendente` enquanto a falha está aberta.
- **Sessão antiga.** O `abrir` pede para a sessão esquecida sair pela porta dela; nunca mata pelo PID, que depois de uma queda pode ser de outro programa.
- **Login.** `QA fechar --login` grava a sessão sem gerar relatório, e sai com 1 sem gravar se o login não passou.
- **Mobile.** Com falha sem correção no desktop, o mobile não é repetido.
- **Mapa.** A coluna "Fluxo" saiu do formato de `references/mapa.md`.
- **Arquivo.** `scripts/fluxos.mjs` virou `scripts/passos.mjs`.
- **Suposição do processo destacado:** confirmada no Claude Code; no OpenCode fica para o teste real do dono.
