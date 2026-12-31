# Changelog

Todas as mudanças relevantes deste marketplace são registradas aqui.
Formato baseado em [Keep a Changelog](https://keepachangelog.com/pt-BR/1.1.0/);
versões de cada skill seguem [SemVer](https://semver.org/lang/pt-BR/) no
`plugin.json` correspondente.

## [Não publicado]

### Adicionado
- **sw-seo-tracking 0.1.0** — skill nova, parte de tracking: acha os eventos enviados a GA4, Meta Pixel e Umami, mostra o que está fora do padrão (nome misturado, nome de um destino indo para outro, genérico, dado pessoal, chamada fora do ponto único) e corrige com aprovação, deixando um nome por evento no código, um catálogo `tracking/events.json` que traduz para o nome oficial de cada destino e uma fachada única. Vale para qualquer aplicação web. Adicionar destinos, migrar histórico e SEO vêm nas próximas versões.

### Alterado
- **sw-infra-audit 0.28.0** — a parte "Invasão" avisa o que passou a dar poder sobre o servidor desde a última auditoria: chave de acesso, tarefa agendada, porta aberta e container. Na estreia, pede para conferir quem já tem acesso. Não mexe na nota.
- **sw-infra-audit 0.27.0** — a parte "Invasão" passa a cobrir os sites: pelo log do Traefik no Loki, diz se algum site entregou arquivo secreto (`.env`, `.git`, chave, cópia de banco), a quem e o que fazer. Evidência forte limita a nota a 59 e fica aberta até o dono responder; na dúvida, pede para conferir sem baixar a nota. A leitura vai um dia por vez, para no primeiro erro e quando a memória do Loki passa de 70% do limite (`logs_memoria_mb`, ou 512 MB); as URLs mais acessadas também param no primeiro erro.
- **sw-infra-audit 0.26.0** — parte nova "Invasão": quem tentou entrar nos servidores por SSH em 7 dias, se alguém pode ter conseguido e se o servidor aceita senha enquanto é atacado. Só cobra o que pede ação, com quem foi, o que aconteceu, o que pode acontecer, como resolver e como conferir. Possível invasão limita a nota a 59 e fica aberta até o dono resolver. Servidor cuja leitura não pôde ser provada aparece como não verificado, nunca como "tudo certo".
- **sw-infra-audit 0.25.0** — relatório novo, por assunto: HTML em rolagem com menu ao lado e PDF em folhas A4 com o mesmo menu. Cada parte abre com uma pergunta e a resposta, e cada problema traz como fazer e como conferir. As ações vêm por urgência (agora, esta semana, quando der), e as ferramentas citadas ganham "o que ajustar". O que não respondeu aparece como não medido, nunca como "tudo certo", e o relatório passa a sair mesmo com o Docker fora do ar.
- **sw-infra-audit 0.24.0** — ferramentas citadas pelo dono: declare Grafana, Loki, GitHub ou outra ferramenta com API HTTP (`configurar.py ferramenta`), e a IA a explora na auditoria só com `GET`, com teto de leituras e segredos removidos da resposta. O relatório ganha o bloco "Ferramentas citadas", com a leitura que sustenta cada observação, fora da nota.
- **sw-infra-audit 0.23.0** — chaves de acesso num lugar só: as senhas que a auditoria usa passam a morar em `~/.config/sw-infra-audit/keys.env`, um arquivo só do dono, fora de todo projeto, com uma linha `NOME=valor` por chave. O `alvos.toml` continua guardando só o nome. O arquivo vence a variável de ambiente, que segue valendo como reserva. Arquivo que outro usuário consegue ler, atalho (symlink) ou arquivo de outro dono é recusado sem ser lido, com o conserto na mensagem. Comando novo `configurar.py keys [--criar]`: mostra onde está cada chave pedida e cria o arquivo já fechado (600) com os nomes em branco para o dono preencher. O `leitura` sugere o nome da chave no padrão `ALVO_COMPONENTE_PASSWORD`. O valor de uma chave não aparece em tela, log, relatório nem mensagem de erro, e a skill não grava senha colada na conversa.
- **sw-plan 0.10.0** — opção recomendada nos menus, a mesma regra da sw-brainstorming 0.12.0: quando a skill tem certeza de qual opção é a melhor para o caso, ela vem em primeiro, com "(Recomendado)" no nome e o motivo ligado ao caso em uma linha; no máximo uma por pergunta, e nenhuma quando não há certeza. Portões de aprovação (plano, task, batch) ficam sem marca. O juiz da execução deixa de ter "padrão" e "recomendado" fixos e passa a ser recomendado conforme o caso.
- **sw-brainstorming 0.12.0** — opção recomendada nos menus: quando a skill tem certeza de qual opção é a melhor para o caso, ela vem em primeiro, com "(Recomendado)" no nome e o motivo ligado ao caso em uma linha; no máximo uma por pergunta, e nenhuma quando não há certeza. Portões de aprovação (design, seção, spec) e escolha entre amostras ficam sem marca. O nível de revisor deixa de ter "padrão" e "recomendado" fixos e passa a ser recomendado conforme o porte do trabalho.
- **sw-seo-tracking 0.3.0** — ligar um destino: a parte de tracking passa a oferecer **Padronizar** ou **Ligar um destino** e liga TikTok, Google Ads e LinkedIn pelo mesmo ponto único, pedindo só identificador público. Google Ads entra pelo molde oficial; TikTok e LinkedIn pelo trecho que o painel gera, conferido por `scripts/conferir_trecho.py` (recusa trecho com token ou de outra plataforma). O catálogo aceita `tiktok` (evento padrão ou o nome da casa), `google_ads` (o `send_to` da conversão) e `linkedin` (o número da conversão); a conferência acusa valor fora do formato, nome reservado do TikTok, chamada fora do ponto único, envio de dado do visitante (`ttq.identify`, `setUserData`), destino sem carregamento no projeto (`destino_sem_carregamento`) e destino que o ponto único não envia (`destino_sem_envio`). Os três saem da lista de destinos que a skill só avisava.
- **sw-seo-tracking 0.2.0** — parte de SEO: a skill passa a perguntar **Tracking**, **SEO** ou **Ambos** e, no SEO, confere pelo código título, descrição e canonical de cada página, Open Graph, texto alternativo, links, `robots.txt`, sitemap, `noindex`, dado estruturado (schema.org em JSON-LD ou microdata), robôs de busca de IA e `llms.txt`. O relatório sai em dois níveis: **Problema** (com fonte oficial, ou regra da casa dita como tal: `llms.txt`, página sem descrição, página sem canonical e sitemap fora de sincronia) e **Opcional** (costume do mercado, não conta como erro). Corrige com aprovação, propõe o texto que falta sem reescrever o que existe, e não grava arquivo dela no projeto: a lista de páginas fica numa pasta temporária e é cruzada com os arquivos antes de a conferência sair 0. Novos `scripts/seo_inventario.py`, `scripts/seo_checar.py`, `references/seo/` e o molde `assets/llms.txt`.
- **sw-standards-php 0.5.3** — o que vem do middleware ou da request são as primeiras linhas do método: nenhuma chamada a service, model ou helper vem antes de um `$this->shared()`, `Request::post()`, `Request::get()` ou `Router::param()`. Antes a regra só pedia "antes do primeiro `if`", e a leitura atrasada sem `if` no caminho passava; a auditoria agora acusa esse caso.
- **sw-standards-php 0.5.2** — interface sempre com `I` na frente (`I{Nome}`), inclusive a de um fornecedor só em `Integrations/<Fornecedor>/` (`IAcmePayments`), e sem o sufixo `Interface`. A linha entra na tabela de nomes e a auditoria passa a acusar `interface` sem o prefixo.
- **sw-browser-qa 0.5.0** — deixa de guardar fluxos em `docs/e2e/fluxos.yml`: lê o código da tela pedida e executa um passo por vez numa sessão viva (`abrir`, `passo`, `fechar`), devolvendo botões, campos e erros a cada passo. Saem os comandos `validar` e `rodar`; o login passa a ser feito por passos, com usuário e senha vindos de `{{env:E2E_…}}` (só variáveis com esse prefixo; a senha sai mascarada). A sessão escuta só na própria máquina e exige um token por sessão. `conferir` que falhou só é limpo por outro `conferir` que passa.
- **sw-standards-php 0.5.1** — método auxiliar no middleware: o `__invoke` é o único método público; bloco de conferência com 6 linhas ou mais vira método privado (`_camelCase`, tipado, abaixo do `__invoke`) e o menor fica no lugar. Middleware é sempre `final class`, sem classe-base: o que dois têm em comum vira service. A auditoria passa a acusar método público ou `protected` além do `__invoke`, privado sem `_` e herança em `middleware/`.
- **sw-standards-php 0.5.0** — classe sempre no `use`: caminho completo no meio do código (`new \App\...\Classe()`, `\Throwable`) vai para o `use` do topo, em ordem alfabética, aplicado pelo formatador (colisão de nome curto pede apelido); exemplos "Certo" alinhados entre as regras (status por enum, job de e-mail no molde do job, paginação só em `api-listagem-e-resposta`, middleware termina em `return $next();`); auditoria: subagentes podem usar git só de leitura, família nova "Integrações e eventos" (dto, webhooks, e-mail/IA, SSE), segredo conferido também em `jobs/`, `scheduler/` e `bin/`, e sinais de listagem e de config no prompt de rotas.
- **sw-frontend-mockup-preview 0.12.0** — editor na tela: o botão Editar abre uma janela na parte clicada (ou na **Tela toda**) com **Redesenhar** (mudar a disposição, o visual ou os dois, em 1, 3 ou 5 versões) e **Corrigir** (11 incômodos em linguagem simples, cada um com o nome da técnica e o que ela faz; 5 a própria tela resolve na hora, sem modelo, e 6 viram pedido ao agente); a aba nova **Partes** troca as versões de cada parte no lugar, com "Usar esta", e lista as correções gravadas com Desfazer; versões novas já abrem visíveis; preview no ar é agente ouvindo (saiu o "Parar de ouvir" e o limite de 30 minutos); novo `scripts/correcoes.py`, `references/editor-da-tela.md` e rotas `/__correcoes` e `/__partes`.
- **sw-frontend-mockup-preview 0.11.0** — visual moderno: a abertura pergunta quanto mudar (Manter o padrão / Modernizar mantendo a marca / Direção nova) e "faz diferente" ou "mais moderno" oferece o Modernizar; novo `references/visual-moderno.md` (piso de respiro, um destaque visual por tela, separar por tom em vez de contorno, e catálogo por tipo de tela tirado de uma galeria de 50 estilos marcados), no lugar de `esteticas-2025.md`; fundo escuro com acento vivo deixa de ser recusado e texto em gradiente vira aviso no detector.
- **sw-frontend-mockup-preview 0.10.0** — pedir na tela: o balão do Comentar ganha Refazer e Remover de um clique; a aba Notas mostra o estado de cada pedido e tem Aplicar tudo, Desfazer (volta o último lote) e o selo "ouvindo"; o agente fica ouvindo com `scripts/esperar.py`, que funciona em qualquer terminal (é só um comando que espera). Revisor opcional do primeiro render por subagente (`references/revisor.md`). Sempre 3 variações, sem perguntar.
- **sw-frontend-mockup-preview 0.9.1** — limpeza: 11 regras repetidas entre o SKILL.md e as references passam a morar num lugar só (~67 linhas a menos) e 3 contradições corrigidas (o painel se chama "Telas do fluxo"; sem tokens, entra em nova direção em vez de usar os tokens de exemplo do harness; os 4 defaults de IA só no SKILL.md). Teste novo segura cada regra no lugar canônico. Sem mudança de comportamento.
- **sw-browser-qa 0.4.0** — mapa do sistema: comando `telas` abre as rotas sem janela (logado, se o `fluxos.yml` tiver `login`) e lista título, botões, links e campos, resolvendo `{id}` pela lista e marcando tela que redireciona; o agente escreve `docs/e2e/mapa.md` (o que cada tela faz e quais já têm fluxo), reaproveitando o `docs/project/` da sw-codebase-guide; só atualiza quando o dono pede.
- **sw-browser-qa 0.3.0** — relatório por público: no fim da rodada pergunta para quem é (quem decide, cliente, equipe técnica), o formato (Markdown, HTML, PDF, slides Marp) e a logomarca; o agente escreve o `resumo.json` e `qa.mjs relatorio` monta os arquivos, com o PDF impresso pelo Chrome headless. Limpeza das 7 duplicações (lista de telas, larguras, ordem do login, versão do Playwright, `mobile` × celular); o nome do print não troca mais acento por hífen.
- **sw-browser-qa 0.2.0** — opção de ver no browser: toda rodada pergunta se roda sem janela ou numa janela do Chrome (e em qual tela: desktop, celular ou ambos); com janela, os passos rodam devagar, o elemento ganha contorno antes de cada ação e o fluxo que falha fica parado no erro até o usuário fechar. Novas opções `--ver` e `--tela`.
- **sw-browser-qa 0.1.0** (nova) — testa o sistema no browser, headless e sem abrir janela: roda os fluxos de `docs/e2e/fluxos.yml` contra o ambiente escolhido (login por sessão salva ou `.env`) e devolve relatório com prints, erros de console, rede com erro e página mais larga que a tela, no desktop e no celular.
- **sw-auto-test 0.5.1** — fronteira com a sw-browser-qa: testar o sistema no browser agora vai para ela; aqui fica o arquivo de teste.
- **sw-explore-ideas 0.1.0** (nova) — explora uma ideia a fundo em rodadas com pesquisa na web e uma pergunta por vez, guarda tudo num documento (`docs/ideas/` no projeto ou `~/ideas/` para ideia solta) e passa para a sw-brainstorming quando vira algo para construir.
- **sw-brainstorming 0.11.0** — fronteira com a sw-explore-ideas: ideia solta vai para ela; ao receber o documento de ideia, não repete as perguntas.
- **sw-study-buddy 0.10.0** — tabela com estilo: toda `<table>` do conteúdo sai num cartão e, no celular, cada linha vira um bloco com o nome da coluna; bloco novo "macete" (um cartão por ideia, com o selo da letra) para siglas e pergunta/resposta.
- **sw-study-buddy 0.9.0** — figura passo a passo: toda figura (e a cena que o agente marcar) ganha "▶ passo a passo" com uma frase por passo, o futuro apagado e o atual em destaque, setas do teclado e leitor de tela; na impressão e no PDF a figura sai inteira.
- **sw-study-buddy 0.8.0** — seis formatos novos de figura, todos na vertical e legíveis no celular: sequência entre atores, ciclo, linha do tempo, pilha/fila, comparação antes/depois e árvore; o texto é quebrado e cortado pela largura real do cartão, com aviso.
- **sw-study-buddy 0.7.0** — ilustração livre: o agente desenha uma cena em SVG com o kit do estilo das figuras (`<figure data-cena>`), e o build só a põe na página depois de o Chrome sem janela conferir que não há texto sobreposto, fora da caixa, fora da borda ou pequeno no celular; cena reprovada mostra o motivo.
- sw-study-buddy (minor): figuras no estilo livro ilustrado. Fluxo em cartões numerados na vertical, com ícone, cor por papel (entrada, processo, saída, dado) e nota ao lado; memória com etiquetas e o selo "N referências"; camadas com ícone e subtítulo. Cada item pode ser texto ou objeto (`sub`, `icone`, `papel`, `nota`), 20 ícones próprios, texto longo cortado com aviso, e a regra passa de "no máximo 2 por página" para "no máximo uma por seção".
- sw-dead-code-scan: o relatório (`dead-code-report.md`) e a lista de escolhas deixam de ser gravados na raiz do projeto; vão para a pasta de trabalho dentro do `.git` (ou no temp, fora do git), para nunca irem para um commit.
- sw-auto-test 0.5.0: achados de relógio real, espera fixa, aleatório sem semente e rede em teste unitário vêm com a biblioteca que resolve (Python, JS/TS, PHP, Go, Java e C#), escolhida pela chamada que o teste faz, o uso e o comando de instalação pela ferramenta do lockfile (procurado até a raiz do monorepo); o que já vem na stack aparece primeiro, só entra o que um achado confirmado pede, e nada é instalado sem o sim. `$stmt->fetch()` do PDO deixa de ser acusado como rede.
- sw-auto-test 0.4.0: vários pacotes numa rodada. `diagnose.py --pacotes` lista os pacotes com teste, `--escopo` pode se repetir, e a rodada sai num `fatos.json` e num relatório só, com a seção "Por pacote"; cada pacote executa o próprio runner e o resultado é somado. A pasta de saída do runner é esvaziada antes de cada execução, para nenhum resultado antigo ser lido no lugar do novo.
- sw-auto-test 0.3.0: o tipo de cada teste sai da config do runner (`phpunit.xml`), da pasta (agora também `Http` e `Api`), de um marcador no arquivo ou do conteúdo (PHP, JS/TS, Python, Go, Java e C#), e sem sinal é unit; `fatos.json` diz a origem de cada um. Pasta que mistura tipos ganha a seção "Organização" no relatório, com o destino sugerido; nada é movido sem o sim.
- sw-auto-test 0.2.1: o diagnóstico não conta mais `def test_` escrito dentro de string ou comentário (exemplo em fixture virava teste), entende aspas triplas, e pulo condicional (`skipIf`, `skipUnless`, `pytest.mark.skipif`) deixa de ser "teste desligado". Apóstrofo solto (JSX, regex) não esconde mais os testes seguintes.
- sw-auto-test 0.2.0: o `test-health-report.md` passa a ficar na pasta de trabalho da skill, junto do `fatos.json`, e não na raiz do projeto (fora do git ele podia vazar para o repositório). Relatório antigo na raiz só gera aviso.
- sw-brainstorming 0.10.1: testes do mapa mais firmes (recusa de `--mapa` com `--mapa-de` confere que nenhuma pasta nasce; fatia sem número confere o estado gravado e o mapa intacto; erros de `marcar_fatia` em testes separados; helper `fatia()` confere o Arrange).
- sw-study-buddy 0.5.0: figuras nos tópicos e nas fichas. Um marcador `<figure data-figura='{…}'>` no fragmento vira SVG no build (`scripts/figura.py`), em três tipos: fluxo (vertical quando não cabe no celular), memória e camadas, com as cores do tema no claro e no escuro. A skill só põe figura quando o conceito tem ordem, referência ou estrutura, no máximo 2 por página.
- sw-brainstorming 0.10.0: mede o pedido (P/M/G) e, no G, propõe fatias verticais antes de qualquer pergunta de detalhe. Com "fatiar", nasce um dossiê-mapa (`dossie.py novo --mapa`) e cada fatia vira um dossiê próprio (`--mapa-de --fatia`); o estado da fatia atualiza o mapa e o `listar` mostra `mapa n/N`.
- sw-plan 0.9.0: ao concluir uma fatia, leva as decisões compartilhadas ao mapa e oferece a próxima; pedido novo no meio da execução vira pergunta (nesta fatia / nova fatia / descartar), não linha do log de ajustes.
- sw-refactor 0.3.0: não grava mais arquivo no projeto (`docs/sw-refactor/patterns.md`, `state.md` e a seção no `AGENTS.md`/`CLAUDE.md` saíram). Cada rodada redescobre o padrão no código; pendências, inflado liberado e etapas sem prova ficam no resumo final do chat.
- sw-code-review 0.1.5: deixa de procurar `docs/sw-refactor/patterns.md` entre as regras do projeto.
- sw-frontend-mockup-preview: perguntas para quem não é designer (o que incomoda, com que cara, quanto mudar, quem usa e onde, misturar variações) no lugar de adivinhar "deixa mais lindo"; fluxos (login, cadastro) mostram cada estado como uma tela, com **Ir para a tela** no painel para pular direto ao erro, ao sucesso e aos outros. Os botões de opção do painel não quebram mais o nome em duas linhas. Painel redesenhado ("inspetor"): abas com ícone e contador, telas do fluxo em miniaturas, ajustes em linhas e o Seguir com esta fixo no rodapé.
- sw-frontend-mockup-preview: o detector avisa moldura de enfeite (borda de 2px ou mais em volta de bloco, anel no card em destaque, tracejado decorativo), e a SKILL.md proíbe borda de enfeite no bloco anti-IA.
- `sw-frontend-mockup-preview` 0.9.0: o mockup sai pronto para ser julgado. A skill não manda mais "não
  caprichar": lista as ações de cada tela e dá destino a cada uma (tela, gaveta, modal ou aba, 1 nível; além disso,
  toast "próxima tela"), com um roteador por atributos no harness (`data-ir`, `data-abre`, `data-fecha`,
  `mkToast`); a gaveta e o modal abrem na parte visível da tela, mesmo rolada. O passo 5b virou o passe de
  polimento obrigatório: o novo `scripts/checar.py` clica em tudo em 390, 1280 e 1920 px no Chrome headless, sem
  janela, explorando o que cada clique abre (outras telas, gavetas, modais, linhas filtradas), e acusa clique morto,
  link de enfeite (`javascript:void(0)`, `href` vazio) e conteúdo passando da tela, em qualquer tela (saída 0/2/1,
  com o total de cliques testados). Na largura total o mockup vai de borda a borda, sem padding da moldura. O
  preview abre na largura total com o painel fechado, e Comparar, Largura livre, Comentar e Detector foram para o
  menu ⋯. A SKILL.md caiu para menos de 300 linhas; o detalhe foi para `references/`.
- `sw-study-buddy` 0.4.0: todas as páginas usam a mesma barra lateral do painel (`scripts/casca.py`): menu
  Painel, Trilha, Revisões, Provas, Diário, Glossário e o novo **Material**, que lista as fichas do tema por tipo e
  data, com busca. O tópico mostra a trilha do módulo na barra; a ficha usa a cor e o nome do tema e ganha layout por
  tipo (flashcards em grade, prova com nota, glossário com busca). A dúvida sem tema tem uma casca enxuta. O painel
  abre na vista do endereço (`estudo.html#material`) e o novo `scripts/regerar.py` passa as páginas antigas para o
  layout novo, mantendo data, nome e cor.
- `sw-standards-php` 0.4.1: a regra `banco-no-model` diz quando usar relação, mapa por id, join ou `DB::query`,
  traz o exemplo de join no model (`DB::table()->innerJoin()`, com a ordem das chamadas) e acusa variável na
  condição do join, que o core põe no SQL sem parâmetro.
- `sw-plan` 0.8.0: o código das tasks passa pela lista de 9 sinais de código inflado
  (`references/codigo-inflado.md`) no self-review, no juiz e no revisor do plano.
- `sw-refactor` 0.2.0: a lista de código inflado é regra fixa, fora do voto de 80%. Só uma regra escrita do
  projeto ou o idiomático do framework liberam um sinal. Os achados saem numa parte própria do relatório.
- `sw-standards-php` 0.4.0: regra nova `codigo-minimo` (26 regras), com as exceções da casa, usada ao escrever PHP
  e na família Código da auditoria.
- `sw-standards-php` 0.3.0: a formatação mora na skill. O `scripts/formatar.sh` roda o php-cs-fixer de um cache
  da máquina (`~/.cache/sw-standards-php/`) com a config da skill, e o projeto deixa de receber
  `.php-cs-fixer.dist.php`, `tools/php-cs-fixer/` e o fixer no `require-dev`. Projetos que já têm a formatação da
  v0.2.0 recebem a pergunta "Remover ou Deixar", e uma config que é do próprio projeto nunca é apagada. **Seguir sem
  formatar** não bloqueia a correção.
- `sw-study-buddy` v0.3.0: o `estudo.html` deixa de redirecionar e vira o painel do tema, com
  sete páginas (painel, trilha, revisões, provas, diário, glossário e tópico), menu lateral e
  claro/escuro. Mostra onde continuar, o progresso por módulo, as revisões vencidas no dia em que
  a página abre e os pontos fracos. As ações que mudam dados copiam um pedido pronto para colar no
  chat, e o `SKILL.md` diz ao tutor o que fazer com cada um. O `review.py` passa a gravar o
  histórico de cada dia (`log`) e a pergunta e a resposta dos cartões de revisão. Primeira suíte de
  testes da skill.
- `sw-codebase-guide` v0.17.0: o documento mostra a estrutura do projeto e a conexão entre as
  partes, pronto mesmo sem interpretação. As pastas viram cartões agrupados pelo papel (por
  onde o sistema é chamado, o coração, o meio), as conexões saem em setas com as 8 ligações
  mais fortes e numa tabela de quem usa quem, e entram os padrões do projeto e as fichas das
  classes centrais. O painel HTML abre cada pasta e cada arquivo num painel lateral (o que
  faz, quando entra em ação, cuidado ao mexer), mostra o código com segredo mascarado, tem
  tema claro e escuro e exporta PDF, PNG e SVG. O PHP passa a enxergar classe do mesmo
  namespace usada sem `use`, e `scheduler/` conta como porta de entrada. A SKILL.md caiu de
  583 para 289 linhas, com o detalhe em `references/`.

### Removido
- `sw-flow-diagram`: saiu do marketplace. As skills que a citavam como fronteira ou sugestão
  (`sw-brainstorming` v0.9.1, `sw-screencast` v0.5.1, `sw-frontend-mockup-preview` v0.8.2 e
  `sw-study-buddy` v0.2.1) não citam mais o nome; a `sw-brainstorming` passa a sugerir um diagrama
  em Mermaid no próprio spec ou uma imagem em `referencias/`.

### Adicionado
- `sw-screencast` (v0.5.0): **estilos de fala.** Quem grava escolhe entre **Conversa** (alguém do
  lado explicando, frases curtas juntas num fôlego só, pausa curta), **Tutorial** (passo a passo
  calmo), **Apresentação** (o ganho antes do clique, mais animada) e **Direto** (só ação e efeito).
  Cada estilo traz pausa depois do ponto, junção de frases, emoção da voz clonada e ritmo, com
  valores decididos de ouvido. O público sugere o estilo; `estilo:` no roteiro e `--estilo` nos
  comandos `storyboard`, `gravar` e `ouvir` escolhem. Ordem de quem vence: `--ritmo` > o que está
  escrito em `voz:` no config.yml > estilo > preset (o ajuste fino da clonada vale também com
  `--voz clonada`). O cache de vozes muda para `frases-v3` e as falas são geradas de novo.
- `sw-plan` (v0.7.3): **demo ao concluir.** Terminadas as tasks, se o trabalho mudou algo visível
  no sistema (tela, formulário, fluxo) e a `sw-screencast` estiver instalada, oferece gravar uma
  demo narrada, antes da mensagem de PR. Mudança só interna não pergunta; nada grava sem o "sim".

### Alterado
- `sw-screencast` (v0.4.0): **pronúncia conferível e sem domínio fixo.** Uma palavra em caixa alta
  só é lida como palavra quando dá para dividi-la em sílabas do português (OK, WEB, APP ficam;
  sigla sem sílaba possível é soletrada; `PDFs` vira "pê dê efes"). Cada projeto tem o próprio
  glossário em `docs/demos/pronuncia.yml` (`TERMO: como se fala`, fora do git), que vence tudo.
  O comando `termos` lista o que as falas têm de arriscado e ainda falta no glossário, com o que a
  voz diz hoje, e grava o aprovado com `--adicionar`; a skill propõe cada forma em menu. O
  storyboard ganha a faixa "Pronúncia" e a opção "Corrigir pronúncia". **Voz mais solta:** cada
  frase guarda 80 ms do próprio áudio no fim, em vez de cortar no osso; a clonada passa a 1,15×
  (lento 1,03×, ágil 1,25×). O comando `ouvir` gera uma fala de teste por voz e ritmo ("Ouvir antes"
  na Fase 1). A primeira gravação depois desta versão gera todas as falas de novo (cache
  `frases-v2`); na voz clonada isso demora.
- `sw-brainstorming` (v0.9.0): **avaliar uma proposta pronta** vira caminho próprio ("veja se essa
  solução é boa"): veredito, o que acerta, onde quebra, ajustes concretos e menu Aplicar com
  ajustes / Aplicar como está / Virar spec / Descartar, sem abrir dossiê. **Decisão de ouvido ou de
  olho** (voz, texto gerado, formato de relatório) se decide por 2-4 amostras com a mesma entrada.
  **Testar na máquina pede permissão:** nada de instalar pacote ou baixar modelo durante o
  brainstorming sem dizer o quê, quanto ocupa e onde fica. **Registro leve:** `dossie.py anotar`
  grava em "Revisões do spec" a mudança feita direto, para o dossiê não ficar desatualizado.
  Estrutura do spec, Resumo e Briefing saíram do SKILL.md para `references/` (611 → 499 linhas).

### Adicionado
- `sw-screencast` (v0.3.0): **ritmo da fala como escolha.** A Fase 1 pergunta Lento, Normal ou
  Ágil (`--ritmo lento|normal|agil` no `storyboard` e no `gravar`), que ajusta velocidade e tom da
  voz escolhida (na clonada, só a velocidade). **Fala humana:** toda fala é gerada frase a frase,
  com o silêncio das pontas cortado, pausa pela pontuação (ponto 0,35 s, exclamação e pergunta
  0,45 s, reticências 0,15 s) e volume igualado; a skill passa a escrever as falas como se fala
  ("clica em Novo", não "clicamos no botão Novo"). Preset `antonio` (o `antonio-calmo` continua
  valendo). O cache de vozes antigo é regerado uma vez.

### Alterado
- `sw-screencast` (v0.2.2): a voz clonada sai com o sotaque da amostra, não o europeu do modelo
  (`cfg: 0.25`, `emocao: 0.35`) e 12% mais rápida (`ritmo: 1.12`, sem mudar o tom); os três
  valores podem ser trocados no `config.yml` e entram na chave do cache. O `preencher` digita no
  campo com foco, o que funciona em sites que trocam o input ao focar (busca da Wikipédia).

### Corrigido
- `sw-screencast` (v0.2.1): o ensaio não quebra mais quando um Enter ou clique navega para outra
  página (espera a página carregar e repete o print); o print com zoom não espera mais 30 s quando
  o site troca o elemento alvo; o holofote de um passo não escurece mais os prints seguintes do
  storyboard. Achados num teste real na Wikipédia com a voz clonada.

### Adicionado
- `sw-plan` (v0.7.2): **suíte completa só no fim.** Durante as tasks e os batches rodam só os testes
  da área (arquivos alterados e quem os importa, com o filtro nativo da stack); o commit do
  checkpoint vale com eles. A suíte completa roda uma vez, depois do juiz e das correções do code
  review; se falhar, corrige e roda os que falharam + a área, repetindo a cheia só se a correção
  tocou código compartilhado. Exceções: suíte com menos de ~1 min roda sempre; task em código
  compartilhado roda a cheia. Plano não tem mais task "rodar a suíte inteira" no meio, e o juiz
  confere só os testes da área.
- `sw-screencast` (v0.2.0): **storyboard antes de gravar e falas que explicam.** Novo comando
  `storyboard`: ensaia, gera as vozes (com cache em `.vozes/`, reaproveitado pelo `gravar`) e manda
  imagens com print real (recortado em volta do elemento da ação), fala, ação e tempos de cada
  passo, para aprovar pelo chat. Ritmo ajustado sozinho (alerta de silêncio acima de 2 s e de tela
  parada acima de 4 s, até 2 rodadas) e ajuste por comentário ("corta o 3"). Falas dizem o que fazer
  e onde afeta o sistema, a partir do código; a consequência principal ganha passos `efeito: true`
  que mostram onde o dado aparece. Destaque novo com holofote e balão (`destacar: { alvo, texto }`).
  Voz sempre em pt-BR: siglas, valores em real, porcentagens, números romanos de capítulo e termos em
  inglês viram a forma falada antes da voz (a legenda fica igual), e a voz padrão passa a ser a
  Francisca. Demos organizadas por tipo e módulo (`fluxo-completo/`, `funcionalidades/<modulo>/`,
  `atualizacoes/` dentro de cada demo), com manifesto `demos.json` para achar o vídeo existente antes
  de gravar uma atualização, e galeria agrupada. Escolha da entrega: só vídeo (`--sem-guia`) ou
  vídeo + guia HTML e PDF. Fases do SKILL.md renumeradas (storyboard é a 3).
- `sw-screencast` (v0.1.0): **demo narrada em vídeo, guia HTML e PDF** de uma funcionalidade ou da
  jornada inteira de um sistema web, em capítulos. Roteiro regravável (`roteiro.yml`, vocabulário fechado
  de ações), ensaio antes de gravar, cursor visível, legenda embutida e `.vtt`, tela na proporção certa
  (desktop 1920x1080 ou mobile emulado) e aviso quando a página não ocupa a tela. Voz escolhida na hora:
  Thalita, Francisca, Antonio (edge-tts), Piper offline ou a voz do próprio usuário clonada com
  Chatterbox local. Login fora do vídeo (sessão salva, cobre 2FA), credencial só do `.env`, máscara de
  campos sensíveis e só hosts permitidos. Tudo em `docs/demos/`, fora do git. Medida com a sw-skill-test:
  disparo 14 de 14 e gabarito completo num app de teste.
- `sw-standards-php` (v0.1.0): **padrões da systemweb para PHP do framework** (API e website Twig). Dois modos:
  escrever (carrega só as regras do que está sendo escrito e formata com o fixer da casa) e auditar e corrigir
  (subagentes por família de regra, relatório e correção por domínio com teste antes). 19 regras com exemplo
  certo e errado: validação no middleware, controller fino, banco só no model, Services/Integrations, erro com
  status explícito, ruído defensivo, guard clause sem else, nomes, testes com banco próprio e mais. Etapa 0
  prepara o projeto (core ≥ 1.10, banco de teste, tests/Support, fixer, tratador de exceção). Fixer próprio do
  php-cs-fixer para `if(`/`){` e linha em branco depois de bloco (`make fixer-test`). Medida com a sw-skill-test
  num projeto de teste: 18 de 18 violações achadas e 0 de 5 armadilhas acusadas.
- `sw-infra-audit` (v0.22.0): **relatório com servidores host e dados por produto.** Bloco novo
  "Serviços dos servidores", com índice de problemas no topo e uma área por servidor (problemas e o que
  fazer, estado dos serviços com reinícios e memória, informativo com descobertos e não medidos). Bancos
  do cluster e do host no mesmo formato, com medidor de conexões contra o limite, tamanho por banco,
  lentas, binlog e idade do backup; bloco novo "Busca" com as coleções do Qdrant. Máquinas ganham carga,
  boot e barra com marca em 90%. Todo cartão de problema traz "O que fazer" com o primeiro passo da
  remediação. Gráficos em SVG inline, legíveis no claro, no escuro e no PDF. Regra nova
  `servico_reiniciando` (5 reinícios ou mais). A capa e a nota passam a contar os serviços do host.
- `sw-infra-audit` (v0.21.0): **coleta por produto em servidores host.** Todo componente descoberto num
  host ganha estado, tempo no ar, reinícios e memória (systemd, container ou processo). MariaDB, MySQL,
  Postgres, Redis e Qdrant trazem os dados do produto (tamanho por banco, conexões contra o limite,
  lentas, binlog, memória e descartes, coleções e pontos) pelo cliente do próprio servidor, a partir de
  catálogos em `references/produtos-host/` — produto novo é um arquivo. `configurar.py leitura` grava
  como cada componente é lido (socket, senha, container ou nenhum) e a pasta do backup; a senha, só no
  MariaDB/MySQL, vai pelo stdin do ssh. O catálogo de host passa a aceitar molde com vaga validada.
  Regras novas: `backup_atrasado`, `conexoes_no_limite`.
- `sw-infra-audit` (v0.20.0): **servidor fora do cluster.** Alvo `tipo = "host"` lido por SSH (disco,
  memória, carga, boot, kernel e sistema), com `configurar.py descobrir` para achar o que roda nele
  (systemd, portas, containers) e gravar os componentes confirmados no `alvos.toml`. Disco e memória
  acima de 90% viram achado também nos nós do cluster. Regras novas: `disco_quase_cheio`,
  `memoria_sem_folga`, `servico_declarado_ausente`, `SEC_BIND_ALL_INTERFACES`.
- `sw-refactor` (v0.1.0): **skill nova.** Descobre os padrões do próprio projeto com subagentes,
  aponta os desvios e refatora em etapas com testes verdes antes e depois. A primeira rodada passa
  pelo projeto inteiro e grava `docs/sw-refactor/patterns.md` e `state.md`, com aprovação.
- `sw-code-review` (v0.1.4): lê `docs/sw-refactor/patterns.md` no Step 0 e sugere a `sw-refactor`
  quando um desvio se repete em 3 ou mais arquivos.
- `sw-brainstorming` (v0.8.3): o resumo do spec vira a opção **Resumir** do gate de revisão, antes da
  aprovação, e sai em mensagem normal com títulos fixos e nomes concretos do spec. Ele não pode mais
  ir dentro do `AskUserQuestion`, onde virava poucas linhas.
- `sw-infra-audit` (v0.19.0): **relatório simples para leigos e técnicos.** Uma rodada real caiu de dezenas
  para cerca de 20 páginas. A capa traz nota geral, serviços online, tendências, resumo de até duas frases,
  prioridades e o que mudou. Depois vêm saúde por sistema, blocos próprios por tipo (máquinas, sites,
  filas, bancos, cache, consumo e pontos de falha), problemas agrupados e registro. A nota pesa 70%
  serviços online, 20% redundância e 10% práticas, com teto de 59 para queda e 79 para problema alto, e
  revoga a regra anterior contra nota única. A coleta ganhou node-exporter por nó, sites por rota com
  domínio, acerto de cache, disponibilidade e previsão de disco e tendências por `query_range`. O corte
  de páginas é por contagem, avisado no próprio relatório. Alvo fora da rodada vira uma linha.
  Filas podem ser lidas por dentro do container, sem senha, com comando de leitura fixo em catálogo por
  produto: é a única exceção à proibição de `exec`, sem shell nem argumento livre.
  Com `logs_url` no alvo, o adaptador `logql` lê o log de acesso do proxy, normaliza identificadores e
  mostra as URLs mais acessadas, com erros e lentidão. Só o host, o caminho, o status e a duração saem do Loki.
  Sites e URLs mostram o top 15. No PDF, painel não se parte entre folhas, comando não é cortado e cada
  problema começa em folha própria.
  A rodada pergunta sempre, com padrão, as horas de acessos, o top de sites e URLs e o tempo de coleta
  (`--janela-horas`, `--top`, `--orcamento`). "Pontos positivos e pontos de atenção" vem logo depois da
  saúde por sistema, montado das medidas; o que o agente escreve entra depois.
  Só segmento com cara de rota aparece nas URLs: o resto vira `:token`. Valor de cabeçalho em label do proxy
  é redigido, e a conexão ignora proxy do ambiente.

- `sw-brainstorming` (v0.8.2) e `sw-plan` (v0.7.1): o resumo do spec e o do plano passam de 15 para
  30 a 50 linhas, com fluxo, decisões, riscos e o que está em aberto.
- `sw-brainstorming` (v0.8.1): meta de até 80 linhas para o spec no modo Direto e o gatilho "vale a
  pena trocar X por Y" na descrição, as duas recomendações do teste da skill.
- `sw-brainstorming` (v0.8.0): **afirmação técnica sem origem não entra mais no design.** Toda
  afirmação carrega `[visto: arquivo:linha]`, `[usuário]`, `[doc: fonte · versão · data]` ou
  `[suposição]`, e o que não tem origem vira leitura ou pergunta. Biblioteca, API e serviço externo
  são conferidos na documentação da versão em uso, com busca na web quando a sessão tiver. Antes das
  abordagens entra o **mapa do que se sabe**, com critério de parada para as perguntas. Pedido que já
  chega como solução pronta recebe uma pergunta sobre a dor real, mesmo em Direto. O **revisor abre o
  código** e reprova citação que não se confirma; antes ele só lia o spec. Novo
  `scripts/spec_check.py` reprova seção faltando, placeholder, evidência inexistente e suposição sem
  validação. Depois do spec aprovado, a skill oferece um **resumo**.
- `sw-plan` (v0.7.0): opção **Resumir** no gate de aprovação e, quando a `sw-code-review` existe na
  máquina, a oferta de rodá-la **ao final num subagente de contexto vazio**, que recebe só o diff, o
  plano e o spec. Sem a skill, a pergunta não aparece.

- `sw-dead-code-scan` (v0.3.0): **o comentário que o assistente deixa atrás de si.** A v0.2.0
  pegava código comentado, repetição curta, divisória e scaffold — e **nada** dos três padrões
  que o dono apontou depois de ver o resultado: comentário comprido sem relação com o que a
  linha faz, comentário empilhado em cima de comentário, e narração cerimonial. Os três caíam
  em `prosa` ("não foi provado desnecessário") e não eram propostos; pior, o agrupador de
  linhas seguidas **fundia** a pilha e escondia justamente o segundo padrão.

  Três classes novas, mais uma:

  - **`narracao`** — o comentário conta o que o código faz em vez de dizer o que ele não diz.
    Reconhecida pela **abertura**, em lista versionada: primeira pessoa (`Agora vamos`,
    `Let's`), apresentação do símbolo (`Esta função é responsável por`), passo a passo
    (`Primeiro,`, `Em seguida`), observação que não observa (`Note que`), rótulo de categoria
    (`Helper para`), seção que a sintaxe já delimita (`# Imports`), camada (`Tratamento de
    erro`) e a forma verbo-genérico + objeto-genérico (`Retorna o resultado`). Sai em **alta**
    quando é curta, repete a assinatura ou é ≥70% vocabulário genérico **e não cita nada
    concreto**; em média quando cita, porque aí pode estar informando.
  - **`vago`** — 10 palavras ou mais e **nenhuma âncora**: sem número, sem identificador, com
    no máximo 30% de palavras fora do vocabulário genérico.
  - **`empilhado`** — dois ou mais comentários sobre a **mesma linha de código**, ou duas
    frases independentes no mesmo bloco. A ação é **fundir**, nunca remover: cada camada pode
    ter um pedaço da informação. A exceção é a camada que repete outra quase palavra por
    palavra, que sai.
  - **`autoria`** — `@author` e `@date` no docblock: o git guarda os dois com precisão, e em
    repositório público o carimbo é dado pessoal viajando dentro do arquivo.

  **A primeira especificação de `vago` estava errada, e foi a leitura do resultado que provou.**
  Ela media "o comentário fala de outra coisa que não a linha". Rodada na skill desta casa, ela
  acusou dez comentários e **os dez eram "porquê"** — sobreposição baixa é a assinatura do bom
  comentário de motivo, que fala da razão e não da mecânica. A medida passou a ser a **âncora**:
  número, identificador ou termo fora do vocabulário genérico. Quem tem o que dizer cita alguma
  coisa.

  **Oito falsos positivos corrigidos, todos achados lendo a saída, não a suíte:** `^next\b`
  casava `Next.js App Router` e saía em alta; `primeiro de todos:` era lido como passo de um
  passo a passo; com `re.M` a abertura de narração casava **qualquer linha**, então um
  comentário de três linhas que explicava um defeito medido virava narração porque a última
  começava com "Então"; `<!-- Step 2: Dados da Empresa -->` num formulário de sete passos eram
  nove achados de alta, quando `Step N: Título` rotula uma seção e só `Passo N: grava` narra
  (o título vem com maiúscula, a frase de ação não — e `re.I` anulava esse sinal); `Act /
  Assert` não era reconhecido como marcador; etiqueta curta (`noscan: fixture`) contava como
  camada de pilha; `Helper para … de AwsS3Image` saía em alta embora cite a classe; e apagar
  comentário com espaços levava embora as **quebras de linha** dele, dessincronizando a
  numeração.

  **E um defeito na metade protetora, que é o mais grave porque esconde achado:** `\w+ria`,
  usado para reconhecer verbo no condicional, casava "utilitária", "memória", "categoria" e
  "obrigatória" — 55 comentários de um projeto real estavam marcados como "porquê",
  **protegidos**, sem explicar nada. O condicional é lista fechada agora.

  **O teste também mentia:** o helper da suíte não agrupava as linhas nem calculava o bloco,
  isto é, exercitava um caminho que `apurar` nunca executa. Corrigido, e com ele quatro
  asserções que passavam por acidente.

  Medido: 113 travas. Num projeto de 1.291 arquivos, 33 candidatos de alta e 19 de média contra
  416 comentários protegidos; **nenhum candidato de alta** e 2 `empilhado` de média na skill desta
  casa cujos comentários são todos "porquê". Num arquivo com os padrões de IA, as cinco narrações
  saem, o `# noqa`, a declaração de encoding, a faixa de seção e o comentário que explica a regra
  do fisco ficam, e o arquivo continua Python válido.
- `sw-dead-code-scan` (v0.2.0): **comentário desnecessário virou a sexta categoria da
  varredura** — com uma assimetria deliberada, porque aqui errar é pior do que no resto da
  skill. Código apagado por engano volta do git, dos testes e do comportamento do sistema; o
  comentário que registrava **por que** a linha é daquele jeito é a **única cópia** dessa
  informação que existe.

  **Um analisador léxico, não `grep`.** `scripts/comentarios.py` lê o projeto por família de
  sintaxe (`//`, `/* */`, `#`, `--`, `<!-- -->`, `{{-- --}}`, `{# #}`, com as tags do PHP e as
  aspas triplas do Python) porque busca textual casa `//` dentro de `url(http://cdn/x.png)`,
  `#` dentro de `${#lista}` e `#` dentro de `"""docstring"""` — e cortar dali corta código
  vivo. Linhas de comentário seguidas formam **um** comentário: sem isso, o "porquê" da
  primeira linha não protegia as duas seguintes, e a limpeza deixava no arquivo uma explicação
  decapitada.

  **A lista do que fica é maior que a do que sai**, e está em `references/comentarios.md`:
  diretiva (o catálogo por ecossistema — `# type: ignore`, `// eslint-disable`, `//go:build`,
  `# frozen_string_literal`, `/*!40101 SET … */` de dump MySQL, e o docblock com `@ORM\Column`,
  que **é** o schema do banco), licença e atribuição, o porquê, a legenda de regex e de bits, o
  marcador `# Arrange/Act/Assert`, a pendência com conteúdo, e o doc de API quando o projeto é
  lib. Sai: código comentado, repetição do que a linha já diz, divisória, lixo de scaffold. O
  docblock que **mente** sobre a assinatura sai para **corrigir**, não para remover.

  **A remoção é por recorte com conferência de texto.** O `--aplicar` recusa cortar quando o
  arquivo não é mais, byte a byte, o que foi apurado, recusa qualquer item protegido mesmo se
  mandado por engano, e **preserva a quebra de linha**: num arquivo CRLF real de 280 linhas,
  reescrever com tradução de newline trouxe as 280 para o diff por causa de um comentário de
  uma linha.

  **O que a suíte não pega, e por que isto foi medido em três projetos reais.** Os 53 testes
  estavam verdes enquanto a primeira versão propunha apagar 943 comentários num projeto de
  1.291 arquivos. Lidos um a um, onze eram defeitos meus: `# Assert` saía como "repete a
  linha" (200 ocorrências — é o marcador AAA que outra skill desta casa exige); `// If done
  with making changes…` saía como código desativado por começar com `if`; `Função helper…`
  também, porque o separador cortava no `ç` e deixava o token `fun`; `Arquivos (apenas
  criação)` casava o formato de chamada de função; o bloco que **ensina a importar o módulo**
  era proposto inteiro porque tinha uma linha de código dentro; `# RabbitMQ` acima de
  `RABBITMQ_HOST=` era "repetição" em vez de rótulo de seção; `funil/page.tsx → (funil, page)`
  era acusado de citar arquivo inexistente, sendo um exemplo; `Generated by IcoMoon` era
  remoção segura, podendo ser a atribuição que a licença do ícone exige; e um comentário no
  rabo da linha **engolia** o da linha de baixo. Depois dos consertos: **29 candidatos de alta**
  no mesmo projeto, e zero de alta na skill cujos comentários são todos "porquê". Num ensaio de ponta a
  ponta com 14 comentários em 8 arquivos, 7 deles PHP, `php -l` passou em todos, com diffs de 1 a
  10 linhas.

  **O oráculo aqui é outro, e isso está escrito na skill:** teste nenhum lê comentário, então a
  suíte verde **não prova** que o comentário podia sair — quem denuncia diretiva removida por
  engano é lint, typecheck e build.

  **O que esta versão não faz:** docstring de Python e Ruby não são lidas (removê-las muda
  `__doc__` e pode quebrar doctest); heredoc de Ruby, regex de JS com `/*` dentro de classe de
  caractere e `.php` com HTML entremeado não são reconhecidos perfeitamente — o conferidor de
  texto do `--aplicar` faz o pior caso ser recusar, não corromper; `orfao` por texto é fraco e
  nunca sobe para alta; e a classe `prosa`, a maior de todas, é de propósito o que a skill
  **não** decide: ela significa "não foi provado desnecessário".
- `sw-infra-audit` (v0.17.0): **o relatório diz cada coisa uma vez — e o PDF voltou ao tamanho
  em que foi desenhado.** A rodada que motivou isto tem 61 serviços, 189 achados e 31 páginas.
  Lida com atenção, ela mostrou cinco coisas, e nenhuma delas era "o CSS está feio":

  - **O PDF inteiro saía a dois terços do tamanho.** Uma `<div class="tags">` com 68 nomes de
    secret emitia `<span>…</span><span>…</span>` **sem espaço entre as tags** — e sem espaço o
    navegador não tem ponto de quebra. A linha ficava com 13.007 px, o Chromium encolhia o
    documento todo para tentar encaixá-la, e ainda assim cortava as etiquetas a partir da
    terceira. Medido nos glifos da página 1: 9,75 pt contra os 14,62 pt do desenho. A regra de
    quebra agora vale para toda `.tags`, não só a de dentro do `.rec`.
  - **As recomendações do agente não apareciam.** Elas eram renderizadas dentro da faixa "Agir
    agora" e só quando ela tinha corpo. Numa rodada sem nenhum achado crítico — que é a rodada
    boa — as oito recomendações, com comando pronto, não saíam em nenhuma das 31 páginas. Agora
    abrem o relatório, em **"O que fazer primeiro"**.
  - **A mesma frase era impressa uma vez por linha.** Em 6 das 9 regras o `detalhe` era idêntico
    em todas as ocorrências: `container roda como root (user root/uid 0 ou USER ausente)` saía
    61 vezes, `sem HEALTHCHECK definido` 49, `sem limite de CPU/memória` 34 — 144 dos 189
    achados. O texto que vale para todas descreve a **regra**, não a ocorrência: subiu uma vez
    para o cabeçalho, e a lista ficou só com os nomes. O detalhe que **varia** (`4 task(s)
    falharam` contra `20 task(s)`) continua linha a linha — agrupar o que difere seria esconder.
    Mesmo tratamento para as 79 perguntas sem resposta, que carregavam **3** motivos.
  - **Trinta e cinco componentes respondiam dois números e ganhavam um cartão de 366 px cada.**
    Nove páginas para setenta números, e nenhuma forma de comparar o consumo entre eles — que é
    a única pergunta que alguém faz olhando essa lista. Viraram uma tabela; o worker de 609 MB
    agora salta aos olhos.
  - **Duas unidades no mesmo lugar.** Em "Se isto falhar", a coluna da direita trazia ou `alto`
    ou `8 serviços`, no mesmo corpo e na mesma cor. A gravidade é o eixo comum e ficou em cima,
    com cor por grau; o tamanho virou a legenda dela. Nas recomendações, `alto` e `medio` eram
    impacto e esforço sem rótulo nenhum: agora dizem qual é qual.

  Também: o índice do topo anuncia **as treze seções**, não só as três faixas de ação; e o alvo
  não confirmado aparece **com o nome**, em vez de três linhas idênticas sem sujeito.

  O PDF foi de 31 para 51 páginas, e isso é o conserto, não o custo: as 31 páginas eram o
  documento espremido a 2/3 e com conteúdo cortado fora. No tamanho em que foi desenhado, a
  mesma rodada daria ~70 páginas — as 51 são 27% a menos, **com** as recomendações e os 68
  nomes de secret que antes não cabiam. 13 testes novos (1.155 no total) seguram cada um dos
  cinco achados.

  **E o documento ganhou quatro movimentos, separados por cor:** `Decidir` (o que fazer, o que
  cai se falhar) · `Medir` (cluster, nós, aplicações, topologia) · `Consertar` (as faixas de
  achado, as práticas) · `Registrar` (pontos, riscos aceitos, o que falta, o histórico). Cada um
  pinta a lombada da seção e o título dela, e o índice os usa para agrupar — é ali que a lombada
  ganha legenda.

  A escada anda numa **matiz só**, a da marca, do azul fechado ao azul lavado. Não é escolha
  estética: a paleta já gasta matiz em **gravidade** (vermelho `alto`, âmbar `médio`, verde
  `ok`), e dar matiz também ao movimento põe as duas coisas disputando o mesmo sinal — num
  documento de cinquenta páginas quem perde a disputa é a gravidade, a única das duas que muda o
  que se faz hoje. Navegação anda na **intensidade**; gravidade fica com a **cor**. Um teste
  recusa `--crit`, `--warn` e `--ok` dentro do bloco dos movimentos, para isso não voltar por
  descuido. "Se isto falhar" subiu para junto de "O que fazer primeiro": era a seção mais
  parecida com uma decisão em todo o documento e estava no meio do bloco de medição.

  Três sistemas de cor foram desenhados sobre o documento inteiro e comparados lado a lado antes
  da escolha; a primeira versão do escolhido misturava acento com cinza em quatro proporções e os
  quatro tons saíram a um passo um do outro — indistinguíveis no índice. A rampa passou a andar
  no claro. 4 testes a mais (1.159 no total).

- `sw-codebase-guide` (v0.15.0): **a interpretação passou a ser conferida antes de montar o
  documento.** O `check.py` roda entre escrever o `interpretation.toml` e rodar o `build.py`:
  não escreve nada, não recusa nada, lista o que está fraco e devolve 1 quando achou algo. O
  `build.py` tem quatro recusas duras, e elas pegam o que é binário — afirmação sem evidência,
  lacuna sem motivo, caminho inventado, linha fora do intervalo. O que sobrava era julgamento,
  e recusar por julgamento transforma julgamento em burocracia.

  O gatilho foi o achado do agente limpo da v0.13.0 que não virou conserto na hora: **a guarda
  da linha confere o intervalo, não o conteúdo.** Ele citou uma linha em branco, a guarda teria
  aceitado, e ele só não caiu nisso porque conferiu as 60+ citações à mão antes de montar.

  **Medido antes de desenhado**, contra as três interpretações reais que existem em disco —
  escritas por agente contra projeto real, somando 80 afirmações, 46 blocos de narrativa e 198
  citações com número de linha. Cinco rodadas de medição, e quatro decisões contra a
  expectativa:

  - **A candidata mais óbvia foi descartada.** "Evidência genérica" — afirmação cuja evidência
    é só pasta, ou só arquivo sem linha — apontaria doze itens nas três interpretações, e
    lendo um por um quase todos estão **certos**: *"não é um projeto, são cinco repositórios
    git justapostos"* citando as cinco pastas é a evidência exata. Bronca injusta ensina a
    ignorar a ferramenta, e isso custa mais que o defeito que ela pegaria.
  - **Pasta citada endereça o arquivo, mas só até um tamanho.** Contar a pasta zerou a cobrança
    do mapa de perigo justamente no projeto onde ela é verdadeira: `backend/` cobre 430
    arquivos (41% do projeto) e a pasta de domínio dentro dele cobre 135 — nenhuma das duas é
    endereço de arquivo. A de 8 arquivos é. Daí o teto de 30, calibrado por esses números e
    passado por parâmetro em todo lugar.
  - **Classificar a linha citada por sintaxe não serve.** Comentário é a melhor evidência que
    existe quando o arquivo é um `CLAUDE.md` com os comandos de subida — e ` ```bash ` não é
    comentário, é delimitador que não prova nada. A pergunta ficou mais estreita: a linha tem
    conteúdo? Mediu **1 em 198**, e esse 1 é o caso real: `README.md:12` apontando a cerca de
    um bloco cuja primeira linha de comando está na 13.
  - **O agente cita a saída da própria skill.** Numa das três, duas afirmações sobre o projeto
    tinham `docs/project/inventory.json` como evidência. O leitor do documento é mandado
    conferir um arquivo que a skill escreveu, e a guarda do `build.py` aceita — porque o
    arquivo existe mesmo.

  São **sete conferências**: saída da própria skill · linha sem conteúdo · seção vazia · parte
  da narrativa vazia · percurso que não atravessa camada · arquivo do mapa de perigo sem uma
  frase · centro do grafo de import sem uma frase. Mais o relato da recusa dura do `build.py`,
  adiantada chamando a função dele — nunca uma cópia, para a guarda e o aviso envelhecerem
  juntos.

  Rodando no material real, **cinco defeitos do próprio relatório apareceram lendo a saída**,
  nenhum deles pego por teste: o percurso sem camada ganhava um segundo diagnóstico inventado
  («4 passos, todos em `?`») embaixo da recusa dura que já dizia a mesma coisa; o corte do
  texto em 58 caracteres fazia `"copiar .env."` parecer o fim da frase do agente; o arquivo
  mais importado era cobrado duas vezes, com números diferentes, quando também estava no mapa
  de perigo; a lista de cobrança não tinha teto; e o relatório mostrava a recusa com cabeçalho
  e os achados sem nenhum.

  E o limite, escrito no `SKILL.md` e na saída do próprio script: **"nada a apontar" não é
  "está certo"**. As sete olham citação, cobertura e estrutura — não olham se a frase diz algo
  que o leitor não saberia sozinho. Contra a frase fluente, verdadeira e inútil continua
  existindo uma guarda só, o `trecho` literal, e ela cobre uma parte do documento.

  510 testes · 21/21 mutações pegas.

- `sw-codebase-guide` (v0.14.0): **o documento diz o que mudou desde a rodada anterior.** Ele
  regenera do zero a cada execução, e por isso calava sobre a própria mudança: quem já tinha
  lido relia tudo para descobrir que um arquivo entrou no mapa de perigo. O `scan.py` passa a
  girar o inventário da rodada anterior (`inventory.prev.json`), e a comparação vive no
  emissor — o documento continua sendo função pura das suas entradas, agora três.

  **Medido antes de desenhado**, em duas varreduras de um projeto real com um mês e 63 commits
  entre elas. A medição produziu dez linhas, e elas contam uma história só: uma integração nova
  entrou — a rota dela, o controller acoplado ao middleware, o token novo no `.env.example` e o
  model que entrou no mapa de perigo —, mais "voltou a andar: estava parado há 5 semanas" e o
  volume. Três decisões vieram dela, e nenhuma era a que eu esperava:

  - **Número que se move em item que FICOU na lista é ruído.** Quatro arquivos perigosos
    tiveram `dependentes` subindo de 1 a 3 no mês medido; o mais importado foi de 59 para 62.
    Nada que o leitor faça muda — o arquivo já estava na lista. Só entrada e saída saem.
  - **De lista cortada, só a entrada é fato.** A co-mudança carrega 40 pares. Três "saíram" com
    3x e 4x, empurrados para fora do corte por pares que cresceram, e a linha dizia que um
    acoplamento tinha acabado sem ninguém ter tocado nele. Escrevi essa regra no próprio
    módulo e mandei a saída para a tela mesmo assim — **só apareceu lendo o documento
    gerado**. `perigo` e `sem_alcance` continuam reportando saída, porque entram por limiar e
    não por teto: sair delas é o arquivo que ganhou teste ou perdeu dependentes.
  - **Reordenação do topo não é mudança.** Com teto de 10, três pares "novos no topo" — dois
    deles mais um `Rotas.php + Middleware.php`, acoplamento que o documento já estampa na
    primeira linha. Só entra o par que entrou na lista inteira.

  E a trava que vale mais que as três: **rodadas de recortes diferentes não se comparam.** Uma
  rodada `--area` contra uma do projeto inteiro reportaria centenas de arquivos saindo. A
  comparação é recusada inteira, com o motivo escrito — linha de mudança errada afirma
  movimento no tempo, que é o que o leitor menos tem como conferir sozinho. Mesma recusa para
  versão diferente do inventário e para outro projeto.

  A invariante de sempre reaparece em forma nova: **lista vazia na rodada anterior tem duas
  causas opostas** — mediu e não achou, ou não pôde medir. Cada grupo declara o que a rodada
  anterior precisava ter (git, grafo de import, co-mudança); quem não cumpre vira "não
  comparado" com motivo, nunca "entrou tudo". Sem isso, a primeira rodada com grafo de import
  anunciaria oito arquivos perigosos novos quando o que entrou foi a medição.

  O giro **só acontece quando o conteúdo difere**: varrer duas vezes sem mudança no projeto
  giraria o anterior para cima de uma cópia de si mesmo, e quem roda o `scan.py` de novo — por
  ter errado a flag, por querer conferir — não teria como saber que pagou esse preço.

  A seção sai nos **dois** emissores, com a marcação de cada um: no `guide.md` o sinal é a
  palavra «entrou», no HTML é um `+` antes do nome, e por isso o par é unido por « e » lá —
  a primeira versão pôs três `+` na mesma linha com dois significados diferentes.

  **40 testes novos e 21 provas de mutação.** Três mutações escaparam na primeira rodada, e
  duas delas pelo mesmo motivo da rodada anterior: o teste dimensionava a fixture **pela
  constante de produção**, então um teto de 5.000 passava verde. A terceira mostrou que testar
  o giro por dentro não prova que o `main` o chama. Uma quarta escapou depois, no refactor que
  tirou o ida-e-volta por string do identificador de item: identificar o par de co-mudança por
  uma ponta só faz o acoplamento novo sumir em silêncio quando a outra ponta já estava lá.

### Alterado
- `sw-standards-php` (v0.2.0): **seis regras novas e acréscimos às existentes.**
  - **Regras novas:**
    - `dto`: cinco casos, pasta `Dto/` central com sufixo e `final readonly`, sem `toArray`;
    - `webhooks`: middleware que valida e faz `share`, evento gravado uma vez, fila e 200, e `hash_equals` quando
      há assinatura;
    - `email-ia-e-arquivos`: e-mail sempre por job, IA pelo `Agent` do core e arquivo privado conforme a config do
      projeto;
    - `api-listagem-e-resposta`: ISO 8601 com fuso, id público por recurso, `Help::pagination` e CORS por
      ambiente;
    - `sse`: SSE do core com closure, canal do usuário autenticado e `publish` depois do commit;
    - `projeto-e-config`: `both` com a diferença, `Env.php` com fuso, scripts em `bin/` e `AGENTS.md` no molde.
  - **Acréscimos:** worker por tópico e heartbeat; soft delete e timestamps do banco; `isValid`/`values` nos
    enums; senha pelo core; assets, sitemap e formatação do Twig (conferida pela IA); construtor de um parâmetro
    por linha.
  - **Revogado:** a proibição geral de DTO. O mapa de pastas fica em `services-e-integracoes`.
  - **Fixer:** passa a manter `{}` em corpo vazio (`single_line_empty_body`).
  - **Etapa 0:** reescreve o `AGENTS.md` no molde e faz as perguntas novas por projeto.
  - **Medição:** feita com a sw-skill-test numa fixture com 24 violações e 7 armadilhas. Achou 23 de 24, não
    acusou nenhuma das 7 armadilhas e acertou o disparo em 12 de 12.

### Corrigido
- `sw-infra-audit` (v0.19.1): as URLs mais acessadas têm orçamento próprio (`limites.orcamento_urls`,
  120 s). Antes rodavam com a sobra do orçamento do alvo e ficavam de fora em toda rodada real.
- `sw-infra-audit` (v0.19.0): serviço com réplicas parciais contava como online,
  a redação agora cobre senha em argumento, variável e cabeçalho, e o resumo longo é recusado.
- `sw-brainstorming` (v0.8.0): removido do plugin um dossiê vazio que ia publicado por engano.
- `sw-dead-code-scan` (v0.3.1): números errados no `SKILL.md` e nas entradas das v0.2.0 e v0.3.0. A
  skill de referência tem nenhum candidato de alta e 2 de média, não "zero candidatos"; o ensaio em
  PHP cobriu 14 comentários em 8 arquivos, 7 deles PHP; eram 53 testes na primeira versão; e o
  arquivo de exemplo preserva `# noqa` e a declaração de encoding, não `# type: ignore`.
- `sw-codebase-guide` (v0.16.0): **a skill parou de afirmar o que não mediu.** Dois agentes
  limpos, em dois projetos reais e sem contato entre si, chegaram à mesma conclusão: a varredura
  publicava números falsos com cara de medida. Cinco deles, e o encadeamento é o que importa —
  um dos agentes leu o percentual errado, deduziu dele uma frase sobre cobertura e a escreveu no
  documento humano. **Nenhuma das guardas pegou**, porque elas conferem procedência, não
  validade.

  - **`sem teste` em arquivos que têm teste** — o pior tipo de defeito, porque não é uma vagueza:
    é afirmação falsa no bloco que o documento apresenta como a lista do que mais importa, e o
    leitor age sobre ela. O casamento *teste → arquivo testado* tirava do nome só `.test` e
    `.spec`, isto é, **só a convenção com ponto do JavaScript**. `HelperTest.php` virava
    `helpertest` e nunca casava com `helper` — então todo projeto PHP, Python ou Go recebia "sem
    teste" em **todos** os arquivos, houvesse o que houvesse em `tests/`. Num dos projetos a
    lista tinha 4 itens e o certo era 1; no outro, 3 dos 8 tinham teste. Agora conhece
    `<Nome>Test`, `<Nome>Spec`, `test_<nome>`, `<nome>_test` e a do ponto, com a extensão ainda
    pareada para um `pedido.test.js` do painel não dar "tem teste" ao `Pedido.php` da API. E a
    coluna passou a dizer **"sem teste de mesmo nome"**, que é o que ela mede.
  - **O que contava como arquivo de teste era substring solta.** `'test' in caminho` casava
    `Testemunha.php` e `'spec' in caminho` casava `EAposentadoriaEspecial.php`: num sistema
    trabalhista em português, uma testemunha e três enums de aposentadoria especial entravam na
    cobertura, mais um `.conf` do Flyway e uma migration. O `contest not in` era remendo para UM
    caso de uma família inteira — `latest`, `protest`, `inspecao` casavam todos. Agora é por
    segmento de pasta e por nome de arquivo, com a caixa importando: `HelperTest` com T
    maiúsculo é convenção de PHPUnit, `latest` não.
  - **`14% é teste` dividia por 1.946 arquivos**, mil deles PNG e SVG — e o número saía impresso
    ao lado de "763 arquivos de código", onde só se pode ler como percentual deles. A conta
    certa dava 23%. Numerador e denominador agora estão no mesmo universo, o documento escreve o
    denominador por extenso, e **a regra do que é teste tem um dono só**: havia uma segunda
    definição no `page.py`, byte a byte igual à do `judge.py` — a que o julgamento usa para
    decidir o que é código vivo e a que o documento usa para imprimir a cobertura.
  - **`6 pessoas commitaram` num projeto de uma pessoa.** Eram seis e-mails do mesmo nome: gmail
    pessoal, dois `@example.com` de máquina nova e — notável — o rodapé de co-autoria do Claude
    Code, contado como integrante do time. "Há um time, alguém sabe disto" é exatamente o oposto
    do que o histórico dizia, e é a primeira informação que quem recebe um projeto lê. A união
    agora é por **evidência**: o mesmo e-mail é sempre a mesma pessoa; o mesmo nome só une
    quando tem duas partes, porque `admin`, `root` ou o nome do repositório são tão prováveis
    como login de máquina quanto como pessoa — essa trava veio de um teste que já existia e
    quebrou com a primeira versão da correção. Identidade de ferramenta sai da conta de pessoas
    (o commit continua contado), e o documento diz quantas identidades foram agrupadas.
  - **`100%` impresso ao lado de `764 de 767`** — a linha se contradizia em nove palavras e
    apagava as três resoluções que faltavam. Vale para o outro extremo: 0,1% não é 0%, que se lê
    como *nada foi resolvido*.
  - **O limiar escrito era outro que o aplicado.** O texto dizia "mais de 5 arquivos importando,
    mais de 10 commits" e o código é `>=`: três das oito linhas tinham exatamente 10 commits.
    Num documento cuja promessa central é mostrar o número que sustenta a opinião e o limiar que
    a decidiu, errar por um é caro.

  Também: o H1 do `guide.md` **nomeia o projeto** (um arquivo chamado `guide.md` com título
  "Guia do projeto" não sobrevive a ser anexado num e-mail); as perguntas derivadas deixaram de
  afirmar superlativo — `perigo` exige os dois sinais juntos, e o arquivo mais importado do
  projeto frequentemente não está lá porque é estável, então *"é onde o erro alcança mais
  gente"* saía sobre um arquivo de 19 dependentes enquanto o de 100 não recebia pergunta
  nenhuma — e o motivo idêntico em todas elas é escrito **uma vez**, com as perguntas embaixo,
  em vez de oito vezes com o nome do arquivo trocado. Pasta de configuração saiu de "ninguém
  parece usar": o framework carrega `config/*.php` por caminho, nunca por `use`, e os dois
  projetos trouxeram o mesmo falso positivo — num deles o arquivo que o documento sugeria
  remover é o mapa prefixo-de-URL → módulo, que faz as cinco superfícies HTTP existirem. E
  `--funcionalidade` deixou de varrer o projeto duas vezes: o recorte sempre foi um filtro no
  fim, então o grafo completo é construído uma vez e filtrado, no único modo que alguém usa
  justamente porque o projeto é grande.

  18 testes novos (528 no total). **O que os agentes acharam e esta versão não corrige**, porque
  é capacidade nova e não conserto: "Superfície pública" não imprime **uma única URL** — lista
  nome de arquivo de controller — enquanto os dois projetos têm a tabela de rotas pronta e
  legível em arquivos `Rotas.php` (108 e 70 declarações, com verbo, caminho e middleware); e a
  composição é reconhecida por **nome de arquivo**, então um `.swarm/production/*.yml` que é
  Compose v3.8 com três serviços, Traefik e 25 secrets ficou invisível na seção "Como rodar".

- `sw-codebase-guide` (v0.13.0): **cinco defeitos achados por um agente limpo**, que recebeu a
  skill e um projeto nunca documentado e não tinha nenhum contexto de quem a escreveu. É o
  mesmo teste que na v0.5.2 achou oito defeitos de contrato; desde então o contrato mudou sete
  vezes e ninguém o tinha exercitado de novo.

  - **Três numerais defasados no `SKILL.md`.** A lista de chaves do `inventory.json` nomeava
    quinze quando já eram dezessete — e o agente, lendo-a como exaustiva, quase perdeu a seção
    `execucao`, a que responde "como rodar isto". `imports.resolucao` dizia "sete números" e
    enumerava oito (o agente recontou duas vezes achando que tinha perdido um campo).
    "Três guardas recusam o `build.py`" vinha seguido de uma lista de quatro. **Os três agora
    têm teste:** o nome de cada chave já era conferido, o número escrito não era, e numeral em
    prosa envelhece em silêncio a cada seção nova.
  - **O teto de serviços engolia a porta de entrada.** Com 12, um compose real de 17 perdia
    `scheduler`, `frontend_app` e `website` — o relógio do sistema e as duas superfícies que
    servem o produto. Teto é 24, porque serviço é uma linha e o maior medido em sete projetos
    tem 17. O teste do teto passa o valor por parâmetro, então **não** provava que o padrão
    serve: entrou um segundo teste, dimensionado pelo tamanho que o mundo real tem.
  - **O `<title>` do HTML era a primeira frase da narrativa.** Num projeto real a aba ficou
    com *"O propósito que o próprio projeto declara é curto e é o único que tem fonte
    escrita."* — e esse texto vai para o nome do arquivo salvo e o cabeçalho de impressão. A
    manchete continua saindo da narrativa; a aba agora leva o nome do projeto, pela nova chave
    `projeto`. As duas exigências são distintas: a aba tem de ser **distinta** entre projetos
    **e** ser um nome. A primeira versão atendia só a primeira.
  - **Pergunta genérica pendurada sem dado.** *"Estas pastas ainda são usadas?"* saía logo
    abaixo de dez perguntas que nomeiam arquivo e número, porque `julgamento.sem_alcance` veio
    vazio — e o agente leu a linha como cabeçalho de lista, esperando itens que não vinham.
    Vazio tem duas causas opostas: a skill mediu e não achou, ou não pôde medir. A pergunta
    agora sai **só no segundo caso**. Pergunta sem número é a regra que as derivadas já
    seguiam.
  - **O contrato não tinha caminho não-interativo.** Cinco portões mandam usar
    `AskUserQuestion`, e nenhuma frase dizia o que fazer sem usuário — rodando como subagente
    ou em automação. Agora diz: decida, siga, e **registre a decisão e o motivo** no relato do
    fim, com os quatro padrões escritos.

  O que o agente **não** achou vale registrar: o pipeline é determinístico byte a byte (ele
  conferiu md5 de quatro artefatos em duas rodadas), nenhum valor de segredo vazou (ele extraiu
  uma chave de API real de um `.env` e procurou nos quatro arquivos: zero), nada foi escrito no
  projeto-alvo, e o `build.py` passou de primeira — nenhuma guarda o recusou.

  E um achado dele que não virou conserto, porque é item de backlog: **a guarda da linha
  confere o intervalo, não o conteúdo.** Ele citou uma linha em branco, a guarda teria aceitado,
  e ele só não caiu nisso porque conferiu as 60+ citações à mão antes de montar. É o custo que o
  contrato empurra para quem escreve a interpretação, e o argumento mais forte até agora para o
  `check.py`.

  425 testes · 5/5 mutações pegas.

### Adicionado
- `sw-codebase-guide` (v0.12.0): **a seção "Como entrar" passou a dizer como rodar.** Ela
  emitia stack, contagem de arquivos e nomes de variáveis de ambiente — e **nenhum comando**.
  "Como eu rodo isto?" é a primeira pergunta de quem recebe um projeto, e a resposta estava em
  arquivos que a skill nem abria. A nova seção `execucao` do inventário lê quatro fontes:
  serviços do `docker-compose` (imagem, se constrói na máquina e portas publicadas), os
  `scripts` de cada `package.json`/`composer.json`, os alvos de `Makefile`/`justfile` e a
  contagem de Dockerfiles.

  - **O bloco `environment:` do compose não é lido — nem os nomes.** Medido num projeto real:
    `environment: { SENHA_DO_BANCO: <valor literal> }`, senha literal em linha. Não abrir o bloco
    deixa a superfície de segredo deste módulo em **zero**, e a seção `ambiente` já extrai
    chave de `.env` na origem, que é o lugar certo. Conferido contra três projetos reais: nada
    parecido com senha, segredo ou token na saída.
  - **O gerenciador vem do lockfile.** `npm run` num repositório `pnpm` quebra a instalação de
    quem acabou de chegar. Com lockfile é fato (`composer.lock` prova `composer run`); sem
    lockfile, `npm` é suposição e o documento diz isso.
  - **O comando sai como `deducao`, nunca como fato** — `start`/`dev`/`serve` é convenção. E
    carrega a pasta: `cd api && composer run start`, porque num monorepo o comando na raiz não
    roda nada, e comando que não roda é pior que comando nenhum.
  - **Dois arquivos de composição não são desempatados.** Um monorepo real tem
    `infra/` (8 serviços) e `infra_v2/` (12). Os dois aparecem, e "qual sobe
    hoje?" entra nas perguntas em aberto — antes de qualquer outra, porque subir o errado é
    caro.
  - **O leitor de YAML é por indentação**, porque a skill é stdlib pura. Medido contra os
    arquivos de composição de sete projetos: todos lidos, nenhum no nível errado, conferidos à
    mão. Dois documentos no mesmo arquivo ou `services:` ausente viram lacuna **com o motivo**.

### Corrigido
- `sw-codebase-guide` (v0.12.0): quatro defeitos que **só apareceram rodando contra projeto
  real**, com a suíte verde — e um que escapou dela.

  - **A medição que fundamentava o desenho mentiu primeiro:** `'compose' in nome` casa com
    `composer.json`, então os cinco projetos PHP saíram com "0 scripts". A conclusão quase foi
    "composer não declara comando" — quando `composer.json` declara justamente `start`.
  - **Porta em estilo de fluxo** (`ports: ["127.0.0.1:3307:3306"]`) não era lida: um serviço
    que publica porta aparecia sem nenhuma. Silêncio no lugar de um fato.
  - **Serviço com corpo em linha** (`web: {image: nginx}`) desaparecia calado, e lista
    incompleta com cara de completa é pior que arquivo não lido.
  - **`webpack_dev` não era reconhecido** (a comparação era pelo nome inteiro) e `db:up` era —
    subir o banco não é subir a aplicação. A comparação virou por parte do nome, e `up` saiu da
    convenção.
  - **Uma mutação escapou da suíte:** o filtro de chave de compose não era exercitado por
    teste nenhum. O caso que o aciona é o erro de edição mais comum de YAML à mão — `volumes:`
    ganhando dois espaços e caindo dentro de `services:` —, que inventaria um serviço chamado
    `volumes`. Dois testes novos, mais o campo de extensão `x-`, que tem a mesma forma de um
    serviço.
  - **Duas classes de CSS usadas sem existir** no `style.css` (`.servicos`, `.comando`): o
    bloco saía no HTML sem estilo nenhum, e nenhum teste vê isso.

  422 testes · 15/15 mutações pegas.

### Alterado
- `sw-codebase-guide` (v0.11.0): **todo arquivo da skill passou a ter nome em inglês.**
  `varrer.py` → `scan.py`, `montar.py` → `build.py`, `imprimir.py` → `render.py`,
  `gravar.py` → `record.py`, e os treze módulos de `lib/` na mesma linha (`arvore` → `tree`,
  `percurso` → `trail`, `recorte` → `scope`, `julgar` → `judge`…). Os documentos gerados
  acompanham: `leia-me.md` e `leia-me.html` agora são `readme.md` e `readme.html` — ao lado de
  `guide.md`, `inventory.json`, `interpretation.toml` e `knowledge.toml`, que já eram inglês.

  - **Só o nome dos arquivos.** As chaves do `inventory.json` (`arvore`, `historia`,
    `superficie`, `textos`, `percursos`) e as flags (`--area`, `--funcionalidade`) continuam
    como estavam: trocá-las mudaria o **dado** e invalidaria todo inventário já gravado. A
    prosa, os comentários e os nomes de teste seguem em português, que é a língua do projeto.
  - **O conteúdo das fixtures também fica.** Elas simulam projeto de cliente — e projeto de
    cliente tem arquivo chamado `rotas.py` e pasta chamada `caixas/`. Três testes dependem
    disso: é o dado deles, não a nomenclatura da skill. Só o nome das três pastas de fixture
    virou inglês.
  - **Substituição cega de palavra era o jeito errado**, e isso não é teoria: `historia`,
    `resolucao` e `textos` são ao mesmo tempo nome de módulo, nome de variável local e chave do
    inventário. O renomeador por regra ancorada ainda assim quebrou três lugares, achados por
    uma conferência de AST — nome usado como módulo em arquivo que não o importa — antes de
    rodar teste nenhum.
  - **Um teste verde escondia um nome morto:** `leia-me.pdf` estava escrito à mão no
    `render.py`, e o teste que vigia "sem `--pdf` não há PDF" passava igual, porque passa tanto
    quando o PDF não é gerado quanto quando ele é gerado com outro nome. Encontrado lendo o
    código, não rodando a suíte.
  - Conferido ponta a ponta num monorepo real de 1.938 arquivos: `scan` → `build` → `render`
    com `--pdf`, os quatro arquivos no lugar e o CSS embutido. 393 testes.

### Corrigido
- `sw-codebase-guide` (v0.10.0): **a guarda de evidência conferia o arquivo citado e nunca a
  linha.** `app/Pedido.php:999999` num arquivo de 120 linhas atravessava intacto — e é o erro
  que o leitor não tem como pegar: ele abre o arquivo, não acha a frase e conclui que entendeu
  errado. A prova de que isso acontece estava na própria suíte da skill, que citava
  `rotas.py:3` num arquivo de **duas** linhas, em dois testes, verdes desde sempre.

  - A guarda passou a devolver o **motivo**, não um booleano: dizer "não existe no projeto"
    sobre um arquivo que existe e uma linha que não manda quem corrige procurar no lugar
    errado. A mensagem agora traz o total real de linhas.
  - A nova seção `linhas_por_arquivo` do inventário carrega a contagem. Mapa separado, e não um
    campo na `arvore`, porque a árvore vem **recortada** e a guarda precisa do projeto inteiro;
    dois lugares com o mesmo número divergiriam na primeira mudança.
  - **Onde o inventário não mediu, a linha passa sem conferência** — binário, arquivo acima do
    teto, fonte textual podada da árvore. "Não apurado ≠ não existe" vale para a própria
    guarda: recusar ali seria inventar a medida que o inventário declarou não ter.
  - Dois detalhes que só a medição decidiu. A contagem de `\n` **subestima em um** o arquivo
    que não termina em quebra, e o erro cai justamente na última linha, a mais citada quando
    alguém aponta o fim de uma função — recusar a citação correta é pior que não conferir. E o
    critério de exclusão não é "não é código", é "não é texto": reusar o conjunto `ATIVOS`
    deixava `.env.example` e 509 SVGs sem contagem num projeto real de 1.938 arquivos.
  - Custo medido em quatro projetos: 0,26 s para 1.938 arquivos com cache frio (0,05 s quente),
    e 4% a mais de `inventory.json`. Lê em blocos, não decodifica, e o pico de memória não se
    move.

### Adicionado
- `sw-codebase-guide` (v0.9.0): **a skill deixou de depender do agente adivinhar por onde
  começar a rastrear.** O `SKILL.md` declarava *"a skill não detecta entrypoint"* enquanto a
  seção `superficie` já listava rota, job, comando e migration. O que faltava era usá-los
  para **propor** — e escolher errado é caro, porque o percurso é a parte do documento que
  mais custa a escrever.

  - A nova seção `percursos` do inventário ordena as entradas pelo número de **papéis
    distintos** que alcançam, não pelo número de arquivos: uma entrada que toca
    `request · service · model · enum` é fatia vertical; uma que toca trinta modelos é
    listagem. Cada candidato vem com o `termo` da funcionalidade, ligando os dois eixos de
    recorte.
  - **Ranquear por "aplicações atravessadas" seria inútil, e isso foi medido antes de
    escrever o módulo:** nenhuma das 49 entradas de um monorepo real atravessava aplicação
    pelo import, porque a travessia é por HTTP. O limite sai impresso junto da lista, para o
    leitor não concluir que o caminho acaba ali.
  - **17 das 49 entradas não alcançam arquivo nenhum pelo import**, e esse número agora vai
    para o documento: é o tamanho do ponto cego, e quem lê precisa saber disso antes de
    confiar no grafo para rastrear.

### Corrigido
- **O harness de provas de mutação mentiu uma segunda vez, por outro motivo.** Dois arquivos
  de teste passados como uma string só viraram um caminho inexistente; o pytest saiu com
  erro de uso, a saída continha a palavra "error", e as oito mutações foram marcadas como
  pegas sem que um único teste tivesse rodado. Agora só o código de saída **1** (um teste
  falhou) ou um timeout contam como prova — erro de uso, erro de coleta e "nenhum teste
  coletado" saem como `INCONCLUSIVO`. As oito provas foram refeitas: 8/8, com a mutação do
  ciclo de import saindo em timeout, que é a prova certa.

### Adicionado
- `sw-codebase-guide` (v0.8.0): **as perguntas em aberto passam a sair do que foi medido.**
  A skill declara essa seção como o entregável de maior valor — é a pauta da conversa com
  quem conhece o sistema —, e ela eram **três strings fixas** mais as `lacuna` do agente,
  enquanto o `julgamento` já tinha medido um arquivo com 55 dependentes e nenhum teste, um
  `.env` versionado e um par que muda junto 38 vezes. Nenhum desses fatos virava pergunta.

  - *"`constants/index.js` tem 55 dependentes e mudou 35 vezes: quem mexe nele hoje, e como
    essa pessoa sabe que não quebrou nada?"* é pauta de reunião. *"Estas pastas ainda são
    usadas?"* é formulário — e esta agora só sai quando não há pergunta específica.
  - **O par que muda junto e não se importa.** Dois arquivos que o histórico mostra mudando
    no mesmo commit, acima de um piso, e sem nenhuma aresta de import entre eles: é o
    acoplamento que o grafo não vê — rota em string, injeção de dependência, reflexão,
    template. Num projeto real ele achou sozinho o par mais acoplado do projeto. A pergunta
    só nasce nas linguagens cuja resolução passou do piso: num grafo pela metade, "não há
    aresta" quer dizer "não medi", e a pergunta viria de uma cegueira da skill.
  - **Nenhuma pergunta afirma.** Há teste rodando a lista `PROIBIDAS` do `montar.py` contra
    toda pergunta derivada: quem lê de relance guarda a frase e esquece o ponto de
    interrogação, e a pergunta sobre arquivo parado é a mais fácil de errar.
  - As perguntas saem **nos dois documentos**. O bloco do HTML já se anunciava como "a pauta
    da conversa com quem conhece o sistema" e entregava metade dela.

- `sw-codebase-guide`: **guarda de paridade entre os dois emissores.** `leia-me.md` e
  `leia-me.html` nascem do mesmo material e nenhum é conversão do outro — é decisão de
  desenho, e o preço é que nada impedia os dois de contarem histórias diferentes. Já tinha
  acontecido duas vezes, as duas achadas por olho humano. Agora um registro declara, para
  cada um dos 19 blocos do HTML, onde está o gêmeo — ou `None` **com o motivo**. Bloco novo
  falha o teste até alguém declarar a decisão, e seis testes de comportamento comparam o
  conteúdo dos documentos gerados, com a divergência histórica reencenada como prova.

### Corrigido
- **O harness de provas de mutação podia marcar "pega" uma mutação que sobreviveu.** Python
  valida bytecode por (mtime em segundos, tamanho do fonte); duas mutações que removem a
  mesma substring produzem arquivos do mesmo tamanho, e rodando no mesmo segundo a segunda
  reusava o `.pyc` da primeira. O defeito escondia uma lacuna real de teste. O harness agora
  roda com `PYTHONDONTWRITEBYTECODE` **e** apaga os `__pycache__` antes de cada rodada, exige
  que o padrão da mutação seja único no arquivo, e restaura em `finally`. Todas as provas
  desta sessão foram refeitas com ele: 13/13, 6/6 e 4/4.

### Adicionado
- `sw-codebase-guide` (v0.7.0): **recorte por funcionalidade — dizer o *quê*, não o *onde*.**
  O `--area` recorta por caminho, e quem acabou de receber um projeto não pergunta por
  `src/app/(app)`: pergunta pelo cadastro, pelo faturamento, pelo funil. O nome dessas coisas
  já está escrito no código, só não estava reunido em lugar nenhum.

  - **A hipótese foi medida antes de virar código**, em quatro projetos reais (um monorepo
    PHP+Vue, um portal de notícias, um CRM Next.js e uma API PHP): *uma funcionalidade é um
    nome que aparece em mais de um papel*. A extração devolveu nomes que alguém reconhece —
    `cadastro`, `cobranca`, `funil`, `leads`, `relatorio` — e quatro defeitos, cada um virou
    uma regra: `[id]` de
    roteador não é nome; **teste não conta como papel** (é o espelho do arquivo, não uma
    segunda camada); `middleware` + `rotas` sozinhos declaram **área**, não funcionalidade; e
    `index` é barril.
  - **O recorte sai em três grupos** — núcleo (leva o nome), alcance (o núcleo importa e
    quase ninguém de fora usa) e **compartilhado** (o núcleo importa e o resto do sistema
    também). O terceiro é o que paga o recorte: medindo um cadastro real, o arquivo mais
    importante da fatia era o mais compartilhado — o helper onde mora a regra do formulário,
    com 29 importadores de fora. Deixá-lo de fora perderia a regra; chamá-lo de "parte da
    funcionalidade" seria mentira. Ele entra, e o documento imprime a conta.
  - **Termo que pega o projeto inteiro é declarado área.** O termo mais largo do projeto
    medido levava 148 de 760 arquivos; o documento diz isso em vez de entregar 197 arquivos
    chamando-os de uma funcionalidade.
  - **Os quatro filtros de recorte viraram um objeto só** (`lib/recorte.py`). Eram quatro
    comparações de prefixo escritas quatro vezes — uma delas comparava `area='api'` com
    `app/X.php` e zerava a co-mudança sem avisar —, e três das quatro só sabiam dizer "área",
    de modo que uma rodada por funcionalidade sairia anunciando o projeto inteiro.

### Corrigido
- `sw-codebase-guide` (v0.7.1): **a frase do recorte foi escrita supondo número positivo.**
  Rodando o recorte novo num framework de 46 arquivos que eu nunca tinha visto — com a suíte
  verde —, o bloco saiu dizendo *"**0** arquivos a mais o núcleo importa, e quase ninguém de
  fora usa"*. Além de absurdo, escondia o fato maior: zero nos dois grupos significa que o
  núcleo **não importa nada fora de si**, que é uma coisa a dizer, não uma a calar. Os três
  ramos agora têm frase própria e teste, com prova de mutação em cada um.

  Vale registrar o que o teste provou de passagem: num framework o menu saiu com **um**
  candidato, e é o certo — framework não tem funcionalidade de produto. O critério não
  enche a lista para parecer útil.
- `sw-codebase-guide`: **um teste que podia travar a máquina.** Os testes dos limiares
  dimensionavam a fixture pela constante de produção (`range(TETO_COMPARTILHADO + 1)`). Numa
  prova de mutação que levou o teto a `10**9`, o teste tentou alocar um bilhão de strings e
  derrubou a sessão duas vezes. Os limiares agora são parâmetro do `recortar`, com o padrão
  declarado no módulo: o limiar se prova com teto 2 e três arquivos. Dois testes continuam
  usando o teto real — é assim que provam que o padrão segue ligado — e uma guarda no módulo
  de teste falha em uma linha, em 0,05s, se alguém puser ali um número grande demais para
  dimensionar fixture.

### Adicionado
- `sw-codebase-guide` (v0.6.0): **o percurso virou trilha, e o arquivo de cada passo aparece
  na página.** O defeito era quieto: a `evidencia` do percurso era validada contra o projeto,
  caminho por caminho, e nenhum dos dois emissores a imprimia. Quem lia recebia a história de
  ponta a ponta e tinha que ir caçar os arquivos no relatório técnico — que é exatamente o
  trabalho que o documento existe para poupar.

  - **Um bloco de `percurso` deixou de ser parágrafo e virou PASSO.** Ele declara `onde` roda,
    numa lista fechada de cinco camadas — `navegador · servidor · fila · banco · externo`.
    Camada inventada é recusada com a lista na mensagem: camada livre reabriria a prosa pela
    porta dos fundos, e a trilha não teria onde pôr o passo.
  - **A travessia de fronteira não se declara: ela é derivada** de `onde` mudar entre dois
    passos consecutivos, e o documento imprime `navegador → servidor` entre eles. Declarar
    abriria a porta para afirmar uma travessia que os dados não mostram. Atravessar aplicação
    é o evento mais caro para quem acabou de receber o projeto, e era o que a prosa corrida
    escondia melhor — ficava numa oração subordinada no meio do parágrafo.
  - **O desenho foi escolhido vendo**, em preview com três variações que diferiam de verdade
    (trilha · camadas agrupadas · tabela densa). A trilha venceu porque é a única em que a
    fronteira *interrompe* o fio em vez de ser mais uma linha. Dois achados saíram do preview
    e não sairiam da descrição: a borda lateral grossa que eu usava para marcar fronteira é
    enfeite padrão de aviso (virou fio inteiro com fundo tingido), e no tema brutalista
    `--acento` e `--alerta` são a **mesma** tinta — lá a camada marca com o preto do fio, e o
    vermelho fica reservado para fronteira e lacuna, senão "servidor" e "externo" se liam
    igual.
  - **O salto continua no passo a que pertence.** A regra é velha e a mudança de layout não
    podia derrubá-la: salto escondido numa nota de rodapé é o erro mais caro que este
    documento pode cometer.
  - 13 testes novos em `tests/test_percurso.py`, com cinco provas de mutação — tirar a
    validação da camada, nunca derivar fronteira, marcá-la no primeiro passo, parar de
    imprimir o arquivo e ordenar as camadas por alfabeto. As cinco foram pegas.

### Corrigido
- `sw-codebase-guide` (v0.5.2): **oito defeitos achados por um agente que usou a skill lendo
  só o `SKILL.md`.** Era o teste que faltava: todas as execuções anteriores foram feitas por
  quem conhecia o código por dentro e preenchia de cabeça o que o documento não dissesse.
  Proibido de abrir os scripts, um agente seguiu o fluxo até o fim — e foi onde ele hesitou
  que apareceu o que importa.

  - **A skill lia `.claude/CLAUDE.md` e depois recusava citá-lo como evidência.** A pasta é
    podada da árvore, e a guarda só conhecia `caminhos_do_projeto` — então a mensagem dizia
    *"evidência não existe no projeto"* sobre um arquivo que o inventário tinha acabado de
    ler, e que constava nele duas vezes. Numa skill cujo valor é ler o `.claude/` "onde mora a
    única documentação de muitos projetos", isso é a regra brigando consigo mesma.
  - **O `SKILL.md` mandava não escrever o percurso em "o projeto todo"**, enquanto a tabela da
    narrativa o exige como uma das quatro partes. Obedecer produzia no documento a frase *"a
    interpretação não escreveu esta parte"* — o defeito que a skill avisa para evitar. Agora
    o percurso é obrigatório sempre; o que muda sem recorte é a ambição.
  - **"Leia os arquivos que o inventário aponta como centrais"** — e nenhum campo se chama
    central. O documento agora diz onde olhar, em ordem.
  - **A co-mudança citava 25 pares com arquivos que não existem mais**, porque o `git log`
    devolve caminho histórico. O leitor ia procurá-los. Agora o emissor filtra e **declara
    quantos** ficaram de fora; o inventário continua guardando o fato bruto.
  - **Caminho com acento saía em octal** (`"Documenta\303\247\303\243o.txt"`): faltava
    `core.quotepath=false` nas chamadas ao git.
  - **As afirmações eram reordenadas alfabeticamente**, e a frase mais importante de uma seção
    caiu em último lugar por começar com "É". Quem escreve a interpretação ordena por
    importância; o emissor não pode desfazer isso.
  - **HTML e Markdown discordavam** sobre a parte não escrita: um omitia, o outro avisava.
  - **O rótulo de confiança saía `[deducao]` em dois blocos e `[dedução]` num terceiro.**

- `sw-infra-audit` (v0.16.1): **o motivo com dois exporters se lia como um nome de produto.**
  Visto num relatório real: *"o exporter cadvisor, traefik não expõe o dado desta pergunta"* —
  correto no conteúdo, e lido como se `cadvisor, traefik` fosse um produto só. Agora o plural
  concorda e a lista é ligada por "e": *"os exporters cadvisor e traefik não expõem"*.

- `sw-codebase-guide` (v0.5.1): **seis defeitos achados rodando a skill num projeto que ela
  nunca tinha visto** — um monorepo de cinco repositórios git, com PHP, Node e um invólucro
  Android. Todos apareceram na primeira tela ou na leitura do documento; nenhum na suíte.

  - **O menu de escopo oferecia a pasta de documentação.** Oito das doze áreas eram subpastas
    de `docs/` — `docs/marketing`, `docs/product`, `docs/compliance` —, e `docs/product` tinha
    47 arquivos e **zero** código. O menu pergunta qual parte do SISTEMA documentar, então ele
    passou a pesar por arquivo de código: doze entradas viraram quatro.
  - **`require 'vendor/autoload.php'` contava como import pendurado.** São 62 ocorrências do
    mesmo autoloader num projeto, e `vendor/` é podado de propósito — indexá-lo custaria a
    varredura inteira. Isso é dependência externa, não falha de medição, e contá-lo errado
    derrubava a taxa de PHP de **99% para 91%**.
  - **Uma imagem aparecia entre os arquivos mais importados do JavaScript.** A aresta é real e
    fica no grafo, mas o ranking existe para mostrar acoplamento de código — e o `.png` ocupava
    uma das quinze vagas.
  - **O documento perguntava o propósito do sistema três parágrafos depois de respondê-lo.** A
    guarda que suprime a pergunta fixa contava só `fato` e `declarado`; foi escrita quando
    propósito só podia vir de fonte textual, regra que caiu no spike da v0.2.0. Hoje a resposta
    mais comum é uma dedução de evidências convergentes, ou a narrativa com a citação literal.
  - **"1 pessoa commitaram"** e "12 semanas parado" — concordância no bloco de decisão.

- `sw-codebase-guide` (v0.5.0): **o que alguém responde passa a sobreviver à regeração.** Até
  aqui os três artefatos eram descartáveis por desenho — o inventário se refaz, a
  interpretação se reescreve, o documento se monta de novo —, e com eles ia embora tudo que
  uma pessoa tivesse confirmado. Rodar a skill de novo em três meses fazia as mesmas perguntas
  que já tinham sido respondidas, que é exatamente como um documento gerado perde
  credibilidade.

  O `knowledge.toml` é o **único arquivo da skill que não se regenera**, e por isso tem o
  formato mais fechado de todos: quem grava é o `gravar.py`, com escrita **atômica** — o texto
  novo é montado, conferido como TOML em memória, e só então substitui o arquivo. Anexar e
  validar depois deixava um bloco quebrado dentro de um arquivo que ninguém pode refazer, e
  aí a informação de todo mundo fica inacessível por causa de uma resposta malformada.

  Isso cria o **quinto nível de confiança**. Os outros quatro — `fato`, `declarado`, `deducao`
  e `lacuna` — derivam do repositório; `confirmado` é o único cujo lastro é uma pessoa, e por
  isso ele nunca aparece sem o **nome dela e a data** ao lado. Resposta sem nome não dá para
  conferir depois.

  **A resposta envelhece por evidência, não por cronômetro.** O inventário passou a carregar a
  data da última mudança de cada arquivo: respondido em outubro, arquivo mexido em dezembro, a
  resposta aparece com aviso em vez de ser repetida como verdade. Ela não vira falsa — vira
  suspeita, e o documento diz isso.

  O que foi respondido **sai** da lista de perguntas e passa a constar em "já perguntamos". O
  documento melhora a cada rodada, e a resposta continua conferível.

  E a promessa mais forte da skill ganhou a sua formulação exata: **ela** nunca afirma ausência
  de dependentes, porque o grafo não pode provar isso; uma **pessoa** pode, porque sabe o que o
  grafo não vê. O que separa as duas é a atribuição, e há um teste que exige isso linha a
  linha: frase de ausência no documento só vale com nome e data ao lado.

- `sw-codebase-guide` (v0.4.0): **a skill passou a julgar** — e esta é a primeira versão em
  que ela opina sobre o projeto, não só o descreve. São as quatro perguntas de quem recebe
  código que ninguém da casa conhece, e cada uma tem uma forma só: **sinal medido, limiar
  escrito, e a frase do que ele não diz**. Nota não existe; número único vira meta, e meta
  vira teatro.

  **Onde é mais caro errar** — os três sinais *juntos*: mais de 5 arquivos importando, mais de
  10 commits de histórico, e nenhum teste de mesmo nome e mesma extensão. Isoladamente nenhum
  diz nada, e é a coincidência que descreve perigo. Num projeto real isso aponta
  `constants/index.js` com 55 dependentes e 35 commits, sem teste.

  **Risco visível** — só o que se vê sem rede e sem executar nada: `.env` **versionado** (a
  diferença entre "existe no disco", que é normal, e "está no git", que é credencial
  publicada, é uma consulta ao git) e variável com cara de credencial que o `.env.example` não
  declara. O valor nunca é lido: os achados falam de nome de arquivo e nome de chave.

  **Ninguém parece usar — ainda é usado?** Arquivo que import nenhum alcança e que ninguém
  toca há mais de um ano. Sai como **pergunta**, nunca como veredito, porque "está morto" é
  literalmente a frase que a skill promete não dizer. Três travas: só nas linguagens acima do
  piso de 70% de resolução, só acima de um ano parado, e sem os papéis que o framework
  instancia por convenção — num projeto real o terceiro candidato era um controller alcançado
  por rota-em-string, e lista cheia de controller é pior que lista nenhuma. Com as travas, o
  monorepo de calibração saiu de 14 candidatos para 2, e os dois foram conferidos à mão: um
  componente Vue que só aparece em comentários, e um arquivo de configuração que ninguém
  menciona.

  **Vale manter ou reescrever?** A skill **não responde**, e isso é desenho: a resposta depende
  de quanto custa reescrever e do que o negócio depende, e o código não contém nenhum dos dois.
  Ela põe a mesa — fator ônibus, idade, tempo parado, cobertura, tamanho, o que foi medido — e
  diz por escrito qual é o número que falta.

  O `inventory.json` ganhou a seção `julgamento`, calculada por último porque lê todas as
  outras, e o `historia.py` ganhou `por_arquivo` (data da última mudança e contagem de commits,
  numa passada só) e `rastreados` (o que o git controla).

### Corrigido
- `sw-codebase-guide` (v0.4.0): **o extrator de PHP passou a ler `require` e `include`** com
  caminho literal. Sem isso, todo arquivo carregado assim parecia não ter ninguém apontando
  para ele — e num projeto real o front controller (`www/index.php`) e o `config/Defines.php`
  apareciam como candidatos a código morto, que é o falso positivo mais caro que essa lista
  pode ter.

- `sw-codebase-guide` (v0.3.0): **o grafo de import passou a existir para PHP, JavaScript,
  TypeScript e Vue** — e a seção "o que depende do quê", que era lacuna nessas stacks, agora
  diz quem importa quem. Medido nos projetos de calibração: **98% a 100%** dos imports
  internos resolvidos em JS e PHP, com o grafo de Python **idêntico ao anterior**, aresta por
  aresta.

  A decisão que faz isso funcionar é não acreditar na configuração. Resolver a string do
  import em arquivo exigiria ler PSR-4, `tsconfig.paths` e o apelido do bundler — e num
  projeto real o apelido mora num `vue.config.js`, que é **JavaScript executando**, não dado.
  A skill resolve pelos **arquivos que existem**: casa o import contra o índice de sufixos do
  projeto, e sufixo único vira aresta. Numa segunda passada, as bases já provadas por cinco
  imports desempatam o que ficou ambíguo — e isso **redescobriu os quatro apelidos declarados**
  naquele `vue.config.js` sem abrir o arquivo. A configuração entra só como atalho, e só
  depois de conferida contra o disco: mapeamento que aponta para pasta inexistente é
  descartado.

  **Sintaxe é por linguagem, resolução é uma só.** Cada `lib/linguagens/<x>.py` devolve as
  strings de import, classifica cada uma em `relativo | qualificado | nome_puro` e declara o
  que a resolução precisa saber sem perguntar — extensões, builtins, arquivo de pasta, se nome
  puro pode ser interno, onde mora a configuração. Nenhuma dessas sete peças toca o disco, e
  um teste confere que o resolvedor não contém nome de linguagem nenhum: acrescentar uma
  linguagem custa um extrator pequeno.

  **Cada execução publica a própria taxa de resolução**, em sete números absolutos e não em
  percentual — é o resolvedor que decide o que é "externo", e inflar esse balde inflaria a
  fração. Abaixo de **70%** numa linguagem, a seção de dependências dela volta a ser lacuna,
  porque ranking sobre metade do grafo tem cara de fato.

### Corrigido
- `sw-codebase-guide` (v0.3.0): **a lista por símbolo saiu, e o ranking é por arquivo.** Ela
  vinha de `mencoes` e casava PALAVRA, o que numa base em português devolvia `banco` e
  `caminho` com centenas de menções; com aresta real, "quem importa quem" tem resposta direta.
  O grafo textual continua no `inventory.json` para quem quiser olhar à mão, e o documento diz
  onde ele está.

  Quatro defeitos achados medindo, não lendo:

  - **nome puro vira externo por regra**, não por coincidência: `import 'server-only'` casaria
    com `tests/helpers/server-only.ts` — oito arestas erradas num projeto real. Mas a regra é
    do JavaScript: em Python `from pedido import X` é módulo local, e aplicá-la lá apagaria o
    grafo que já funciona. Por isso a linguagem **declara** qual dos dois vale;
  - **dependência externa não é falha de medição.** `collections/Counter` e
    `use SysWeb\Controller` eram contados como não resolvidos — o primeiro é stdlib, o segundo
    mora em `vendor/`, e nome de pacote do composer não é namespace do PHP. Isso levava a taxa
    do Python a 33% e a do PHP a 57%, com as arestas todas certas;
  - **backtracking catastrófico** numa expressão que aceitava quebra de linha: `(?:[^'";]|\n)*?`
    é alternância ambígua, porque classe negada já casa `\n`. Medido 0,56 s com 18 linhas de
    miolo e **36 s com 24** — e o gatilho é uma `interface` TypeScript sem ponto e vírgula, o
    padrão do formatador em projeto Vue. Um arquivo desses estourava sozinho o orçamento de
    60 s da varredura;
  - **import quebrado em várias linhas** não casava, e é a forma padrão assim que a linha passa
    da largura: 40 imports internos sumiam, sem erro, só ausentes.

  O `inventory.json` voltou a ser determinístico entre processos: as arestas eram concatenadas
  num laço sobre um `set`, cuja ordem muda por processo, e passava por acidente porque só uma
  linguagem gerava aresta.

- `sw-codebase-guide` (v0.2.0): **um segundo documento, para gente, ao lado do relatório
  técnico** — e o escopo escolhido na entrada, porque num projeto de 1.900 arquivos
  "documentar o projeto" e "documentar o cadastro de cliente" são documentos diferentes.

  `varrer.py --areas` imprime o menu de escopo e **não grava nada**; `--area <caminho>`
  recorta. O recorte tem três regras, uma por seção: árvore e superfície por prefixo; stack e
  ambiente por prefixo **mais o que é herdado de cima, marcado como tal**; história e menções
  por **uma ponta dentro** — porque o par que cruza a fronteira é justamente o valor da seção
  ("para mexer no funil você quase sempre mexe num componente que mora fora daqui").

  O `montar.py` passa a emitir também o `leia-me.md`, em quatro partes: *o que o produto faz*,
  *o percurso de uma funcionalidade*, *onde ficam as coisas* e *para mexer*. O `imprimir.py`
  gera o `leia-me.html` — arquivo único, sem nenhuma requisição de rede, com as fontes
  embutidas — e o PDF sob demanda. Três guardas recusam o processo inteiro, e nenhum dos dois
  documentos é escrito quando uma delas fala: **frase de ausência** ("nada depende disso" não
  existe neste documento), **trecho literal** (a citação tem que aparecer de fato na fonte) e
  **caminho inventado** (toda evidência tem que existir no projeto).

  Novo no inventário: `retrato` — quantas pessoas commitaram, quantos commits, idade e semanas
  parado —, `textos` (a única seção que carrega conteúdo, e por isso redigida linha a linha),
  `escopo` e `caminhos_do_projeto`. **Nunca zero no lugar de "não sei"**: sem git, o retrato
  vem `None` com o motivo, porque `0 autores` se lê como *ninguém mexe nisso* e `1` como *uma
  pessoa só*.

### Corrigido
- `sw-codebase-guide` (v0.2.0): **dez defeitos achados rodando a skill em dois projetos que
  ela nunca tinha visto** — um monorepo por justaposição (quatro repositórios git, nenhum na
  raiz) e um projeto PHP. Nenhum deles aparecia na suíte verde, e cinco têm a mesma causa: a
  regra *"desça um nível quando a raiz não tem git"* fora escrita uma vez **por consumidor**,
  então cada consumidor novo esquecia dela. Agora é um `subrepos()` só.

  - **Fonte textual só valia na raiz.** Os padrões estavam ancorados em `^`, e num monorepo o
    README de cada aplicação mora em `admin/`, `api/`, `website/`: seis READMEs na árvore,
    **zero** lidos. Como "propósito só com fonte textual" é regra da skill, a frase mais
    valiosa do documento virava lacuna por causa de um acento circunflexo. No projeto PHP o
    caso era outro e pior: a única documentação morava em `.claude/`, que é podada da árvore —
    agora ela é procurada à parte, e aquele projeto passou de 0 para 15 fontes.
  - **A seção `textos` ganhou teto** (32 arquivos, 384 KB). Desancorar os padrões fez a
    varredura engolir os dossiês de trabalho: 68 fontes e **1,4 MB** num arquivo que é
    commitado, 60 delas `plan.md` e `spec.md` de tarefas já entregues. O que não cabe continua
    na lista com o motivo, para quem lê abrir à mão.
  - **O menu de escopo anunciava `0 commits` nas seis áreas de um monorepo vivo**, e ordenava
    pela maior aplicação em vez da mais mexida. Não medido agora é `null`; zero medido segue
    zero.
  - **O documento dizia "não há repositório git aqui" ao lado de 782 commits de co-mudança**,
    porque o `retrato` era o único que não descia nos sub-repositórios. E o bloco carimbava
    NÃO APURADO sobre seis autores medidos: a lacuna ali não é ausência, é procedência.
  - **`**Não rastreado:** Não rastreado:`** — o emissor põe o rótulo e quem escreve usa a mesma
    palavra, que é a frase natural. Junto: *"Sem saltos: o percurso foi seguido sem buraco"*
    saía sob **cada** parágrafo, então a página negava buraco duas vezes antes de mostrar dois.
  - **A aba do navegador dizia "Guia do projeto"** em todo documento, e a manchete saiu com 207
    caracteres num projeto cuja primeira frase separa as orações com `:` e vírgula.
  - **O mesmo documento chamava um `.md` de código no cabeçalho e de "não é código" no bloco de
    arquivos maiores** — duas definições na mesma página, com o conjunto `ATIVOS` existindo em
    três cópias.
  - **A crase da prosa aparecia na tela**: só a citação literal passava pelo renderizador, e
    `` `Helper::isMinor` `` chegava ao leitor com as crases.

  Mudança de contrato: **só o primeiro bloco de `o-que-e` precisa citar**. A guarda confere que
  a citação *existe* na fonte, nunca que ela *sustenta* a frase — e exigir citação de todo
  bloco empurra quem escreve a pendurar um trecho verdadeiro e sem relação embaixo do
  parágrafo, que na tela aparece com cara de evidência. Pior que não citar. A frase mais
  valiosa costuma ser dedução de evidências convergentes de código, e agora ela pode ser
  escrita como é.

  **30 provas por mutação**, e quatro delas só mataram depois de consertar o *fixture*. A
  suíte foi de 95 para 206 testes.

### Corrigido
- `sw-codebase-guide` (v0.1.1): **a seção "O que depende do quê" virava ruído ilegível quando
  não havia grafo de import.** Num projeto Next.js real ela saía com 142 linhas assim:
  `export — import não medido, 266 menções textuais`, `banco — 205 menções`,
  `caminho — 159 menções`. Nenhum desses é símbolo: são nomes de arquivo (`export.ts`,
  `banco.tsx`) que o grafo textual casa como PALAVRA — e numa base em português `banco` e
  `caminho` aparecem às centenas sem haver relação de código, inclusive dentro de arquivos
  de documentação.

  Sem aresta de import, a seção passa a ser uma **lacuna com motivo** em seis linhas: diz que
  o acoplamento não foi medido para aquela stack, explica por que o grafo textual sozinho não
  vira afirmação, e aponta o `inventory.json` para quem quiser olhar à mão. O documento do
  projeto real caiu de 336 para 116 linhas.

  A regra por trás, que vale para o resto da skill: **quando a medição não existe, o lugar
  dela é uma lacuna com motivo — não uma aproximação ruidosa com um aviso em cima.** O aviso
  já estava lá, correto, e perdia: ninguém lê uma ressalva e depois duvida de 142 linhas, uma
  a uma. De quebra, a mesma coisa estava sendo dita três vezes — as cinco cegueiras do grafo,
  a indisponibilidade da stack e a lacuna —, e três avisos empilhados comunicam menos que um.

### Adicionado
- `sw-codebase-guide` (v0.1.0): **lê um projeto que você acabou de receber e escreve a
  documentação dele** em `docs/project/` — como entrar, o que depende do quê e o que o sistema
  faz, cada afirmação com o nível de confiança e a evidência, fechando com as perguntas que a
  skill não conseguiu responder.

  A decisão fundante é não entrevistar: quem roda a skill é exatamente quem acabou de receber o
  projeto e não sabe responder. Um script determinístico apura os fatos num `inventory.json`,
  o agente escreve a interpretação num arquivo próprio e um segundo script monta o documento —
  três artefatos com um escritor cada, para o inventário continuar regenerável e o documento
  dar diff. **Propósito só é afirmado com fonte textual citada** (README, ADR, mensagem de
  commit); sem fonte, vira pergunta em aberto, porque deduzir propósito de rota e modelo produz
  prosa plausível que o consultor leva ao cliente como se fosse apurada.

  Duas garantias são estruturais, não boa intenção. **Nenhum segredo sai:** de cada `.env` o
  inventário carrega só os NOMES das variáveis, extraídos na origem — contra 15 credenciais
  reais de um projeto, nenhuma vazou, e as 93 chaves entraram, que é a informação útil para
  quem vai subir o ambiente. **Ausência de dependentes nunca é afirmada:** o grafo de import não
  enxerga injeção de dependência, rota como string nem template, então "nada depende disso" não
  existe no documento — sai "N por import, M menções textuais", com a lista do que o grafo não
  vê anexada, e um conjunto de frases proibidas é testado contra o texto gerado.

  Rodou em seis projetos reais da casa antes de ser publicada, e foi isso que achou os defeitos
  que fixture nenhuma acharia: 210 arquivos Python saindo como "sem stack" por não haver
  `pyproject.toml`, 243 imports locais virando zero arestas porque o módulo era ancorado na raiz
  em vez da source root, e 782 commits em quatro sub-repositórios sendo reportados como "não há
  repositório git aqui" — monorepo por justaposição, que é o formato de um terço dos projetos
  testados.

  Limites desta versão, escritos na própria skill: grafo de import só para Python (as outras
  stacks aparecem como indisponíveis **com motivo**), superfície por convenção de caminho, sem
  conhecimento humano persistido entre execuções, sem recorte por área, sem HTML nem PDF, e sem
  extração de regra de negócio.

### Alterado
- `sw-infra-audit` (v0.16.0): **o papel de um componente passou a ser provado pela série que
  ele publica, não adivinhado pelo nome da imagem.** Era a última coisa na skill a violar o
  princípio que ela mesma documenta — nome de imagem mente com fork e tag genérica —, e a mais
  consequente: o papel decide quais perguntas o componente recebe.
  Um fork de cache que o catálogo de produtos não conhece pelo nome entra como `app` e sai
  `cache`, identificado pelo exporter do produto original, que o reconhece pela série. O
  relatório diz de onde veio cada papel, e quando a evidência contradiz a imagem ele diz isso:
  *"papel confirmado pelo exporter redis-exporter; a imagem sugeria app"*.
  O `produtos.toml` foi rebaixado de autoridade a palpite, e o filtro por papel da v0.14.0 saiu
  — a proteção que ele dava virou casamento de etiqueta, que é evidência e não heurística. O
  custo CAIU: a identificação passou a ser uma consulta por família por fonte, em vez de uma por
  pergunta, e o cache que o docstring prometia desde a v0.12.4 passou a funcionar de fato.
  Duas travas existem porque sem elas o papel sai errado em direções opostas: a família declara
  se a série dela PROVA papel (o exporter de container casa todo componente, porque a etiqueta
  dele é o nome do serviço), e o produto declara se é um exportador (o container do
  `postgres-exporter` casava a própria família e virava `banco`, enquanto o banco de verdade
  ficava sem identidade — perfeitamente invertido).
  Componente sem papel provado passou a contar como lacuna de medição: papel errado faz a
  pergunta errada, e isso é cegueira tanto quanto pergunta sem resposta.

- `sw-infra-audit`: **o último nome de produto saiu do código.** A configuração de roteamento
  só era legível para um proxy — `("traefik.",)` cravado na redação, e `k.endswith(".rule")`
  escrito em mais dois módulos, que nem sabiam que aquilo era sintaxe de produto. Agora o
  produto declara `[produto.rotas]` com o prefixo que sobrevive à redação e o sufixo que
  identifica a regra; acrescentar um proxy é um bloco de dados. De quebra ficou mais estrito:
  `endswith(".rule")` solto contava como rota qualquer label de terceiro terminada assim.
- `sw-infra-audit`: o vocabulário de `kind` estava escrito **três vezes**, sob **dois nomes**
  (`metrics.CRITICAL_PATH` e `impact.INGRESS`), e a terceira cópia já tinha derivado: faltava
  `api-gateway`, então um gateway com réplica única não contava como ponto único de falha ali,
  embora contasse nos outros dois. Mora num lugar só, em `lib/papel.py`, que já era o dono do
  vocabulário.

### Corrigido
- `sw-infra-audit`: `kind_do_caminho` **pulava produto sem `kind`**, então o bloco do
  `postgres-exporter` nem era considerado e `postgres` casava por substring — o exporter entrava
  no inventário como um banco, alimentando `metrics.STATEFUL` e `impact.CRITICAL_PATH`.
- `sw-infra-audit`: quatro papéis compartilhavam o rótulo "guarda" e o relatório saía com duas
  seções numeradas com o mesmo nome. Era invisível enquanto um fork de cache caía em `app`.

### Alterado
- `sw-infra-audit` (v0.15.0): **o que a skill sabe por nome de imagem saiu do código.** Três
  tabelas chaveadas por imagem viviam espalhadas — o tipo do serviço (`coletores/docker.py`),
  quem monta o `docker.sock` por desenho (`rules.py`) e os candidatos a fonte de métrica do
  `--sugerir` (`discover.py`). Acrescentar um produto exigia editar três listas em dois
  arquivos, e quem não soubesse disso editava uma. Agora um produto é um bloco em
  `references/produtos.toml`. A skill já prometia que "acrescentar um produto é escrever um
  arquivo"; era verdade do caminho de métrica e mentira do resto.
  Uma trava lê a árvore sintática e recusa nome de produto em literal de código — frase dirigida
  a quem lê o relatório continua liberada, valor de tabela não. E a classificação de cada
  produto conhecido ficou fixada em teste: a ordem dos blocos decide o empate no casamento por
  trecho, e reordenar não pode mudar o inventário em silêncio.

### Corrigido
- `sw-infra-audit` (v0.14.1): **o relatório imprimia o valor em cima do nome.** Na lista de
  consumidores por fila saía `notas4`, `web2ooks`, `emai0s`. A causa não era CSS feio: o
  renderizador falava um vocabulário de classes que o template não conhece. `.rk` é uma grade
  de quatro colunas que espera `ordinal · nome · trilho · valor`, e o renderizador emitia
  `lb/vl/bar` — o nome caía na coluna de 20px do ordinal e transbordava por cima do número.
- `sw-infra-audit`: **o mostrador não existia.** `.med`, `.anel`, `.arco`, `.agulha` e `.eixo`
  não tinham regra nenhuma no template: cinco `div` vazios. E o `<p class="faixa">` de dentro
  dele herdava a regra da **faixa de triagem**, que em impressão força página nova — todo
  cartão com tolerância declarada partia ao meio numa quebra de página. `perguntas.py` promete
  que "só quem declara faixa vira mostrador no relatório"; a promessa não era cumprida.
- `sw-infra-audit`: **o arco do mostrador mentia.** Desenhado em três partes iguais, ele dizia
  que 1000 ms ainda era bom numa pergunta cujo `bom_ate` é 700. As marcas agora saem da
  tolerância declarada, nos dois sentidos — num relatório cuja regra é "número sem fonte não
  existe", faixa colorida sem tolerância é número com fonte inventada.
- `sw-infra-audit`: **as três bolinhas da legenda do mapa eram invisíveis.** O renderizador
  escrevia `var(--verde)`, `var(--ambar)` e `var(--vermelho)`; o template define `--ok`,
  `--warn` e `--crit`. Variável que não existe resolve para vazio e leva a propriedade junto.
- `sw-infra-audit`: a legenda das camadas saía **em quatro colunas, com um dois-pontos solto**
  — o parágrafo usava `.nota`, que é um bloco com ícone (`display:flex`), e cada `<b>` virava
  uma coluna. E o bloco "o que falta declarar" colava rótulo e número
  (`3 perguntas sem respostacobertura 70%`), pelo mesmo motivo das classes acima.
- `sw-infra-audit`: a identificação de família fazia **duas consultas onde uma basta**. A
  segunda confirmava `count(serie{etiqueta="<nome>"})` depois de a primeira já ter devolvido os
  valores que a etiqueta tem — mesma série, mesmo instante, mesma fonte. Voltando vazia, o
  adaptador caía no ramo de "nenhum valor casa com este componente" e o relatório afirmava o
  contrário do que a fonte tinha acabado de responder, com o valor exato na mão.

### Adicionado
- `sw-infra-audit`: duas travas na **junta entre o renderizador e o template**, que é onde todo
  defeito acima nasceu: nenhuma classe emitida pode ficar sem regra, e nenhuma variável CSS
  referenciada pode ficar sem definição. Trinta e seis classes estavam sem regra. A trava não
  alcança o caso em que a classe tem regra *noutro contexto* — esse só aparece renderizando e
  olhando, e foi assim que os desta rodada apareceram.

### Adicionado
- `sw-infra-audit` (v0.14.0): **o papel `fila` deixou de exigir credencial.** Até aqui a única
  fonte era a API de administração do broker, com usuário e senha; quem tem o exporter no
  Prometheus e não quer criar usuário ficava com `sem dados`. Uma pergunta em forma de lista
  passou a aceitar itens de **vários campos**, com uma consulta por campo, juntas pela etiqueta
  declarada em `chave` — é o que permite um limiar comparar dois campos do mesmo item
  (`consumidores == 0 e prontas > 0`), que uma consulta PromQL sozinha não consegue devolver.
  Com as duas fontes declaradas, a mais específica vence e a pergunta é respondida **uma vez**.
  O carregador recusa a família que responda pergunta com limiar **sem medir os campos que o
  limiar compara**: sem essa trava o achado nunca dispararia, com a suíte toda verde.

### Corrigido
- `sw-infra-audit`: **dois componentes recebiam o MESMO número, cada um carimbado como se fosse
  dele.** O adaptador supunha que o valor da etiqueta do seletor era o nome do serviço no
  Swarm — verdade para o exporter de container, quase nunca para `job`, que vale o que o scrape
  config disser. Agora os valores são **descobertos** e casados com o componente por igualdade
  ou por composição (`<stack>_<serviço>`), nunca por substring solta: `db` dentro de `mariadb`
  atribuiria a medida do banco errado. Não casando, com um valor só a resposta sai do exporter
  inteiro e a fonte **diz isso**; com vários, vira `sem dados`, porque o número sem filtro
  seria a soma de todos.
- `sw-infra-audit`: **um banco apontando para o mesmo Prometheus do proxy era identificado como
  o proxy.** A série do proxy existe naquele Prometheus, afinal. A família passou a só concorrer
  se responde pergunta **do papel** daquele componente — o prefixo do id da pergunta é o que
  liga família a papel, sem nome de produto no código.
- `sw-infra-audit`: **`inf` numa pontuação derrubava a capa inteira**, e `NaN` saía como a
  MELHOR nota possível. `round(inf)` levanta OverflowError, que o `except` da nota não pegava; e
  `min(100, nan)` devolve 100, porque toda comparação com NaN é falsa. Na mesma varredura:
  `timeout = nan` no `config.toml` — que é TOML válido — derrubava a coleta no meio, com uma
  mensagem que não citava configuração nenhuma. As duas foram achadas por um teste que percorre
  a árvore sintática do pacote e cobra filtro de NaN de **todo** `float()` que possa chegar ao
  relatório; é a terceira vez que um conversor novo sem filtro mata a gravação do `report.json`,
  e as duas primeiras só apareceram rodando contra infraestrutura real.

### Removido
- `sw-infra-audit`: **`lib/enrich.py` foi aposentado** — uma segunda coleta, com uma tabela de
  consultas escrita no código, falando com o MESMO Prometheus para obter os MESMOS números que
  o catálogo de famílias já obtém. Sobreviveu tanto tempo porque o único consumidor dela era o
  renderizador anterior, que `build()` recusa desde que o relatório virou v3: dois caminhos, um
  deles cego. As consultas viraram arquivo de família (o exporter de container e o do broker
  AMQP); a sonda do alvo passou a ser a do próprio adaptador. Com isso, `metricas_url` passou a
  ser **a API de um Prometheus**, e não um `/metrics` cru — as perguntas são consultas com
  janela, que um raspão instantâneo não tem onde avaliar.

### Corrigido
- `sw-infra-audit`: **o relatório assinava 🟢 num cluster que ele não conseguiu medir.** Numa
  rodada real o mesmo cluster passou de 🔴 para 🟢 sem nada ter melhorado: a variável com a
  senha do broker não estava no ambiente, a pergunta que produz `fila_sem_consumidor` não foi
  respondida, nenhum achado nasceu e não havia o que agravar. A skill prega "não consegui ver
  ≠ está ruim"; o inverso, **"não consegui ver ≠ está bom"**, estava desprotegido. Agora
  pergunta com `limiar` sem resposta impede o 🟢 (teto, nunca piso — cegueira não produz 🔴) e o
  relatório diz qual componente, qual pergunta e qual motivo. Lista vazia numa pergunta com
  limiar deixou de contar como resposta: era a mesma cegueira por outra porta.

### Adicionado
- `sw-infra-audit` (v0.11.0): **o relatório passou a ser organizado por AÇÃO, não por
  gravidade.** Quem recebia "107 médios" tinha de traduzir aquilo sozinho em "o que eu faço
  hoje"; agora a pergunta já vem respondida em três faixas — **Agir agora** (crítico e alto),
  **Programar** (médio) e **Registrar e seguir** (baixo e informativo) —, e a faixa é o título
  da seção. A capa abre com uma **nota de estabilidade** derivada das dimensões por regra, e
  não escrita pelo agente: título reinventado a cada rodada torna duas auditorias
  incomparáveis. A triagem e a nota vivem em `lib/triagem.py` e `lib/nota.py`, como lógica
  pura — ordenar e contar achado não precisa de HTML para ser verificado —, com 25 testes e
  prova por mutação em cada trava.
- `sw-infra-audit`: o relatório virou **A4 paisagem** (1070px de conteúdo, 44% mais largura
  que o retrato) com as três fontes embutidas em **base64** (96 KB), porque o PDF é gerado por
  um Chromium sem rede e `@font-face` apontando para fora sairia com a fonte do sistema. As
  três são variáveis e OFL 1.1; as licenças viajam junto em
  `assets/report-template/fontes/`. Faltando um arquivo, o relatório sai com fonte de sistema
  em vez de não sair.
- `sw-infra-audit`: **a higiene passou a ser a média das quatro práticas que ela mede**
  (fixadas, não-root, com limite, com healthcheck) em vez de só `nonroot_pct`. Uma dimensão de
  quatro medidas que exibe uma delas como nota não descreve a dimensão.

### Corrigido
- `sw-infra-audit`: **o índice prometia seção que não existia.** Faixa sem achado nenhum
  continuava listada com link, e no PDF o clique não levava a lugar nenhum. Agora só vira link
  a faixa que foi desenhada — e há uma trava que confere, no HTML gerado, que todo `href`
  interno tem destino e que nenhuma âncora se repete. A trava pegou o defeito na primeira
  execução.
- `sw-infra-audit`: **tabela dentro de cartão voltou a ter a primeira letra comida.** A regra
  genérica `table{}` dá raio e `overflow:hidden` a toda tabela, e o canto arredondado cortava o
  "N" de "NOME". É o mesmo defeito que já tinha teste; o CSS novo tinha nascido sem a regra que
  o anula.
- `sw-git-commit` (v0.1.1): a skill mandava usar **`git add -p`** para preparar hunks. Sem
  terminal esse comando **sai com código 0 e não põe nada em stage** (reproduzido num repo de
  teste): o commit seguinte saía vazio ou errado, sem aviso nenhum. O caminho padrão agora é
  `git apply --cached` com o patch escrito em arquivo. O `git reset` do passo 6, única ação
  destrutiva da skill, passou a ser anunciado no plano antes da aprovação.
- **Nomes reais de projeto tinham vazado para o plugin publicado.** `git grep` em `origin/master`
  achava codinomes internos de projeto e dois hosts internos em 8 arquivos da `sw-infra-audit` —
  duas docstrings de código de produção (`lib/enrich.py`, `lib/stacks.py`), duas fixtures de teste
  e quatro arquivos de teste. Todos trocados por nomes fictícios (`loja-api`, `exemplo.test`).
  O **gate de segurança não pegava**, e esse era o buraco de verdade: ele procurava credencial,
  IP público e caminho do home, e nome próprio de projeto não é nenhum dos três. Agora o
  `scan_secrets.py` também recusa os nomes dos **contexts do docker** da máquina e os termos de um
  `.scan-denylist` opcional — as duas fontes fora do git, porque publicar a lista de nomes
  proibidos é publicar o que ela protege. A regra foi verificada contra o conteúdo real do commit
  anterior, que ela acusa.
- `sw-infra-audit` (v0.10.2): `detect_kind` deduzia o tipo do serviço por substring na referência
  inteira da imagem, tag incluída. Isso **salvava** um caso real (bundle em que a ferramenta só
  aparece na tag, `…/template-swarm-monitoring:prometheus-v2.44.0`) e **errava** outro: uma
  aplicação com tag `postgresql-latest` virava `banco`, entrava em `metrics.STATEFUL` e saía no
  relatório como ponto único de falha **com estado** — risco inventado, não rótulo feio. A tag
  agora só decide quando nomeia o produto no primeiro segmento e **nunca** decide um tipo com
  estado; bundle que esconda um serviço com estado continua com a saída de sempre, declarar
  `papel` no `[[alvo.componente]]`.
- `sw-infra-audit` (v0.10.1): três defeitos que só apareceram ao rodar a skill contra um cluster
  de verdade. **(1)** `configurar.py alvos --sugerir` estourava `KeyError: 'por_que'` — o impressor
  lia uma chave que o `discover.propose` nunca produziu, então o comando morria em qualquer cluster
  que tivesse um Prometheus. Ele é justamente o que o SKILL.md manda oferecer quando um componente
  está calado. Os três testes que o cobriam **fabricavam o candidato à mão**, com a chave inventada,
  e assim validavam a própria invenção; agora passam pelo `propose` real e uma trava de contrato
  quebra se impressor e produtor se separarem de novo. **(2)** A dimensão de higiene e a regra
  `SEC_IMAGE_UNPINNED` tinham definições **diferentes** de "imagem fixada": a regra recusa
  `tag == latest`, a dimensão só olhava o digest. Como o Swarm resolve `app:latest` para
  `app:latest@sha256:…` no deploy, o mesmo serviço contava dos dois lados — um relatório real saiu
  com "96% das imagens fixadas" ao lado de 31 achados de imagem não fixada, sobre os mesmos
  serviços. As duas passaram a usar `rules.imagem_fixada`. **(3)** `discover.propose` caía na
  primeira porta publicada quando a porta do catálogo não estava: propunha
  `http://host:80/metrics` para o Traefik (entrypoint HTTP, a métrica é a 8080) e `:15672` para o
  RabbitMQ (UI de administração, a métrica é a 15692 do plugin). Agora a porta é sempre a do
  catálogo, e `published` diz se **essa** porta está publicada.
- `sw-infra-audit` (v0.10.0): auditar um alvo **não-Swarm** quebrava a coleta. O Docker devolve
  `services` como aviso (`{"status": "n/a"}`) nesse caso, e dois laços iteravam nisso como se
  fosse lista — percorrendo as *chaves* do dicionário e estourando no primeiro `.get`. Dois
  testes cobrem o caminho.
- `sw-infra-audit` (v0.9.1): o SKILL.md mandava rodar **`alvos.py --sugerir`**, script que não
  existe — o correto é `configurar.py alvos --sugerir --context <ctx>`. E o
  `references/finding-rules.md` afirmava que achado `high` pinta a saúde de vermelho, o
  **oposto** da regra da skill ("saúde é operação, não higiene"). Os dois corrigidos; a mesma
  referência agora diz que cobre só a família `SEC_*` e que o registro real são as 21 regras de
  `lib/regras.py`. A doc da allowlist voltou a bater com o código, incluindo `(system, df)` e
  `(node, ps)`, que faltavam.
- `sw-code-review` (v0.1.3): o `references/checklist.md` ainda ensinava o fluxo antigo de
  resposta por texto (`s/n/arquivo/todos/parar`) em três exemplos e numa tabela, enquanto o
  SKILL.md chama isso de proibido — e exemplo é o que o modelo copia. Todos passaram a apontar
  para o menu do `AskUserQuestion`.
- `sw-auto-test` (v0.1.1): o sinal `runner_ausente` era emitido pelo `diagnose.py` e **não
  existia** no catálogo que a skill manda consultar. Entrou no catálogo, e um teste novo casa
  todo sinal emitido com o seu verbete. O achado "caminho crítico sem teste" era **impossível
  de registrar**: o validador recusava qualquer caminho fora do inventário, que só lista
  arquivos de teste. A dimensão `cobertura` passou a aceitar arquivo de produção, desde que ele
  exista no projeto. Também saiu a contradição entre "nunca pule a pergunta do tipo de teste" e
  "pule a pergunta quando…".
- `sw-study-buddy` (v0.2.0): o bloco de callout documentava a classe `callout__label`, que não
  existia no tema — o rótulo saía sem estilo. E a variante `.tip`, anunciada na referência,
  não tinha CSS. As duas corrigidas.
- `sw-pr-message` (v0.1.1): comentário no `lib/coleta.py` apontava para
  `referencias/calibracao-do-diff.md`, arquivo que não viaja com a skill.
- `sw-frontend-component-kit` (v0.3.2): os catálogos citados no piso anti-genérico são da
  `sw-frontend-mockup-preview`, e o caminho estava escrito como se fossem da própria skill.

### Alterado
- **Fronteira de disparo nas 14 skills.** Seis descrições não diziam quando **não** disparar, o
  que é o que o roteador lê. Entraram fronteiras explícitas em `sw-auto-test` (não é
  sw-skill-test nem sw-code-review), `sw-code-review` (não é dead-code-scan, auto-test nem
  pr-message), `sw-git-commit` (não é pr-message, nem push/amend/rebase; dentro da sw-plan
  espera o checkpoint), `sw-frontend-mockup-preview` (não é component-kit nem flow-diagram) e
  `sw-study-buddy` (não é leitura do código deste projeto nem diagrama). Gatilhos que faltavam
  também entraram: flakiness e lentidão na auto-test, "acha bugs nisso" e "security review" na
  code-review.
- `sw-study-buddy` (v0.2.0): publicado o subsistema de **retenção** que estava pronto e parado
  na máquina — repetição espaçada com intervalos 1/2/4/8/16/30, pontos fracos, prova por módulo,
  flashcards, glossário, mapa mental, streak e XP (`scripts/review.py`,
  `references/retention.md`), mais cinco tipos novos de ficha e os chips na barra lateral.
- A `sw-cluster-audit`, substituída pela `sw-infra-audit` e já retirada do marketplace, **ainda
  vencia o disparo** de "analisa meu cluster" na máquina, porque a frase estava literal só na
  descrição dela. Os gatilhos passaram para a `sw-infra-audit` e, portadas as seções de
  relatório que só ela tinha (nós, disco, redes, secrets, certificados e o roteamento do
  Traefik por aplicação), a cópia local foi **apagada** — o código segue recuperável no
  commit `fca83bf`.

### Adicionado
- `sw-infra-audit` (v0.10.0): o relatório ganhou **Cluster** e **Por aplicação**, as duas seções
  que só existiam na skill substituída. A coleta já trazia nós, disco, redes, secrets e
  certificados desde sempre — o v3 guardava e não desenhava. Agora a tabela comparativa dos nós
  volta (engine, plataforma, capacidade, tasks), as falhas recentes aparecem **agrupadas por
  código de saída** com a pista do que aquele código significa, e cada stack vira um bloco com
  os seus serviços e as rotas do ingress — que é como se responde "como o Traefik está roteando
  pro app X" sem ler serviço por serviço. Alvo que não tem esses fatos (um endpoint HTTP) não
  ganha seção vazia, e TLS sem certificado legível não vira tabela só com cabeçalho.
- `sw-frontend-mockup-preview` (v0.8.0): três referências novas, para o movimento e a estrutura
  deixarem de ser chutados no dia. **`references/animacoes.md`** (escala de duração, curvas
  prontas, padrões de micro-interação, movimento de dashboard, CSS × biblioteca e o que não
  fazer), **`references/esteticas-2025.md`** (perfis de tokens de seis referentes — bento,
  vidro intencional, neo-brutalism, dark-first, soft minimal e editorial — com o que evitar e
  qual exceção declarar no detector) e **`references/layouts-dashboard.md`** (shells, linha de
  KPI com hierarquia, grade de gráficos, tabela data-dense, filtros e densidade). As três estão
  ligadas no fluxo e no checklist da skill.
- `sw-frontend-component-kit` (v0.3.1): o bootstrap aponta para o catálogo de estéticas, e o
  combo Dashboard passa a **compor** seguindo os padrões de painel, em vez de entregar as peças
  soltas.

### Corrigido
- `sw-frontend-mockup-preview` (v0.8.0): a descrição ganhou os gatilhos **"refaz do zero",
  "redesenha a tela" e "algo completamente diferente"** — o teste de disparo mostrou que essas
  frases empatavam entre juízes, apesar de serem exatamente as que a skill usa no corpo para
  definir o modo "nova direção".
- `sw-frontend-component-kit` (v0.3.1): o piso anti-genérico passa a dizer que **texto sobre
  variante colorida sai de token** (`--on-accent`, `--on-error`), nunca de hex direto — foi por
  aí que o "zero hardcode" vazou num teste real (dois literais, no Button e no Badge).
- `sw-frontend-mockup-preview` / `sw-frontend-component-kit`: a referência de dashboard prometia
  que o detector acusa "KPIs todos iguais"; ele só acusa **exatamente três** colunas iguais, e
  com 4 ou 5 fica calado. O texto agora diz isso. Itens de lista desencaixados nos dois
  `SKILL.md` voltaram para a indentação certa.

### Adicionado
- `sw-plan` (v0.6.0): **`scripts/plan_check.py`**, o lint determinístico do plano. Acusa task sem
  arquivos, step que mexe em código sem mostrar o código, placeholder (`TODO`, "adicionar
  validação", "igual à Task N"), checkbox torto, dependência para task que não existe e
  **arquivo de "Alterar" que não existe no projeto** — o typo de caminho que só apareceria no
  meio da execução. 17 testes de biblioteca padrão.
- `sw-plan` (v0.6.0): **ordem por risco (spikes-first)** — a primeira task passa a ser a que
  pode derrubar o plano, não a mais fácil; **retomada de execução** a partir da primeira task
  não marcada, com o log `## Ajustes durante a execução`; **menu de recuperação** quando um step
  falha (ajustar o plano, refazer o batch ou parar), com parada obrigatória na terceira falha
  seguida; **contratos acumulados** passados ao subagente, para a task seguinte encaixar na
  anterior; e **estimativa** (tasks, batches e porte) no resumo de aprovação.
- `sw-brainstorming` (v0.7.0): o spec ganhou a tabela de **Suposições** (`Suposição · Risco se
  for falsa · Como validar`), que é o que a `sw-plan` usa para ordenar as tasks pelo risco, e a
  seção **Rollout e reversibilidade** (feature flag, etapas, plano de volta, dados existentes),
  proporcional ao risco.
- `sw-brainstorming` (v0.7.0): **retomada com "onde paramos"** — ao continuar um dossiê, a skill
  resume o que já foi decidido, o que ficou em aberto e o próximo passo, em vez de mandar o
  usuário lembrar; e o **caminho oficial para mexer num spec já aprovado** (voltar o estado,
  discutir só o que mudou, registrar em `## Revisões do spec`).
- `sw-brainstorming` (v0.7.0): o **índice do dossiê mostra o andamento** (`plano 3/7`) lendo os
  checkboxes do `plan.md` — uma task só conta como feita quando todos os steps dela estão
  marcados.

### Corrigido
- `sw-plan` (v0.6.0): o template de task mandava **commitar dentro da task**, enquanto a regra
  dos checkpoints diz "nunca commite sem o sim". No modo Subagent isso fazia o subagente
  commitar sozinho. O step de commit saiu: commit é no checkpoint, com aprovação.
- `sw-plan` (v0.6.0): o `plan-document-reviewer-prompt.md` existia e **nenhum passo o usava**.
  Agora o revisor do plano é oferecido depois do self-review e antes do gate de aprovação.
- `sw-plan` (v0.6.0): a skill nunca mencionava as **fitness functions** que o spec da
  `sw-brainstorming` manda escrever. O cabeçalho do plano passa a ter a tabela
  `Restrição · Como o plano checa`, e o self-review cobra a que ficou sem verificação.
- `sw-plan` (v0.6.0): o cabeçalho obrigatório não tinha o **link do spec** que o próprio texto
  exigia; **Cancelar** no gate não tinha efeito definido (agora: não executa nada, o plano fica
  no dossiê e o estado não avança); o caminho do `dossie.py` era fixo em `~/.claude/skills/` e
  quebrava com a skill instalada como plugin (agora é procurado também no cache de plugins).
- `sw-plan` (v0.6.0): metade do arquivo estava em inglês herdado do original (inclusive "our
  codebase and questionable taste") e a Execution Handoff em português sem acento. Tudo em
  português, e o resíduo `superpowers:*` saiu.
- `sw-brainstorming` (v0.7.0): a skill citava a "Task tool", nome que não existe mais nesta
  versão do Claude Code — a ferramenta é a `Agent`.

### Corrigido
- `sw-brainstorming` (v0.6.2): **`--raiz` depois do subcomando não funcionava.**
  `dossie.py novo --titulo X --raiz Y` morria em `unrecognized arguments` — justamente a ordem
  que o próprio `SKILL.md` sugere no fallback. Agora vale nas duas posições, e o valor passado
  antes do subcomando não é mais sobrescrito pelo padrão.
- `sw-brainstorming` (v0.6.2): slug sem o prefixo de data dava erro seco; agora o script
  **sugere o dossiê certo** (`você quis dizer: 2026-09-25-...?`). Espaços sobrando no fim das
  linhas da listagem e do código também saíram.
- `sw-brainstorming` (v0.6.2): o prompt do revisor misturava inglês e português na mesma frase,
  a variante "spec" estava inteira em inglês (inclusive o formato da resposta) e apontava o
  caminho **de fallback** (`~/.claude/projects/...`) como se fosse o padrão, que é `docs/specs/`.
  O arquivo foi reescrito em português, com o caminho certo.

### Alterado
- `sw-brainstorming` (v0.6.2): o revisor do spec passa a cobrar o que o auto-review já cobrava e
  ele ignorava: **não-objetivos, restrição de simplicidade, appetite e corte MVP, decisões com
  alternativas descartadas e fitness functions que dê para checar**.
- `sw-brainstorming` (v0.6.2): o diagrama do fluxo ganhou o passo 0 (ver dossiês existentes e
  continuar um em vez de abrir outro), que só existia no checklist; o caminho trivial passa a
  dizer que **não é caso de disparar a skill**, alinhando com o frontmatter; a transição para a
  `sw-plan` ganhou saída quando ela não está instalada; e ficou escrito **quem marca cada
  estado** do dossiê (esta skill marca `aprovado`; `em-execucao` e `concluido` são da `sw-plan`).

### Adicionado
- `sw-brainstorming` (v0.6.2): `tests/` com 14 testes de biblioteca padrão para o `dossie.py`
  (slug com acento e pontuação, frontmatter, dossiê duplicado recusado, estado gravado e
  validado, sugestão de slug, índice regenerado entre os marcadores sem apagar o resto do
  README).

### Adicionado
- `sw-flow-diagram` (v0.2.2): **quatro exemplos novos**, um de cada arranjo, em `examples/`:
  `aprovacao-de-despesa` (vertical, fluxograma clássico com decisão, espera, recusa e junção),
  `jornada-de-assinatura` (vertical, jornada em fases com caminhos de recuperação),
  `camadas-saas` (faixas por camada) e `microservicos-pedido` (grafo, com ida e volta entre os
  mesmos dois serviços). O `SKILL.md` ganhou a tabela dos exemplos e a regra de escolha do
  arranjo: processo com decisões pede vertical; caminho de request pede horizontal.

### Corrigido
- `sw-flow-diagram` (v0.2.2): no arranjo **em faixas**, dois nós da mesma faixa que caíssem na
  mesma coluna eram desenhados **exatamente um sobre o outro** e sumiam do diagrama (o `y`
  dependia só da faixa). Agora eles empilham dentro da faixa, e a faixa cresce para caber a
  maior pilha.

### Adicionado
- `sw-flow-diagram` (v0.2.0): **o editor aguenta diagrama grande.** O `flow.json` ganhou um
  contrato validado antes de qualquer gravação, o salvar virou atômico com detecção de
  conflito, e o editor passou a ter organização, navegação e edição em lote.
  - **Contrato e salvar seguro:** `scripts/flow_contract.py` recusa id repetido, ponta de
    aresta inexistente, grupo desconhecido, cor e enum inválidos, sempre dizendo o campo
    (`nodes[2].id`). O `POST /save` compara o hash do arquivo em disco: mudou por fora, responde
    **409** e o editor oferece recarregar ou baixar `flow-conflict.json`. O build roda antes da
    troca, e a troca do `flow.json` e do `flow.html` é atômica: falha no meio restaura os dois.
  - **Organizar, alinhar e distribuir**, com layout determinístico — o mesmo documento cai
    sempre no mesmo desenho.
  - **Navegar:** minimapa, estrutura, filtro por grupo e **foco de caminho**, que acende o menor
    caminho dirigido entre dois nós e nunca inventa caminho indo contra a seta.
  - **Edição em lote:** grupo, formato e ícone para todos os nós selecionados, e traço e
    animação para as conexões internas à seleção. O painel diz quantos itens pegou e um
    Ctrl+Z desfaz o lote inteiro.
  - **Conexões paralelas** entre os mesmos dois nós abrem em leque, cada uma com o seu rótulo,
    em vez de se esconderem uma atrás da outra; com grupo recolhido, a linha que representa
    várias mostra o número.
  - **Acessibilidade:** nome falado em cada botão, foco visível, todo nó alcançável por Tab
    (Enter seleciona), resultado de salvar e erro de validação anunciados em texto, e o botão
    passa a dizer "Salvar alterações" quando há pendência, em vez de só mudar de cor.
  - **Telas estreitas:** abaixo de 900px a paleta e o painel viram gavetas sobre o canvas;
    abaixo de 640px, abrir o painel recolhe a paleta.
  - **Paleta de componentes:** categorias recolhíveis (a primeira aberta), formas em duas
    colunas, e o catálogo passou de 73 para **148 componentes em 11 categorias** — entram
    IA / ML e Negócio / Processo, além de mais itens em todas as outras. Oito ícones novos
    (`brain`, `chat`, `money`, `truck`, `key`, `flask`, `chart`, `team`) para esses tipos não
    nascerem todos com o mesmo desenho.

### Corrigido
- `sw-flow-diagram` (v0.2.0): a paleta **não minimizava ao clicar**. O CSS dava `display:flex`
  à grade, e isso vence o atributo `hidden` — o estado alternava e nada sumia da tela. As
  miniaturas também mentiam: com raio de canto fixo em 13px numa caixa de 26px, "Processo"
  saía igual a "Início / Fim". Agora o detalhe em pixel encolhe junto com a caixa.
- `sw-flow-diagram`: os testes em Python exigiam `pytest`. Foram portados para a biblioteca
  padrão (`python3 -m unittest`), como o resto do marketplace — a skill roda na máquina de quem
  instala, sem dependência nova.

### Removido
- `sw-design-studio`: saiu do marketplace. O papel dela — decidir a direção visual — foi absorvido
  pela `sw-frontend-mockup-preview`, que decide **vendo** as variações em vez de entrevistar eixo
  por eixo. O glossário de técnicas do modo didático foi junto. `sw-brainstorming` e
  `sw-frontend-component-kit` deixaram de citá-la (`sw-brainstorming` v0.6.1).

### Adicionado
- `sw-frontend-mockup-preview` (v0.7.0): **decide a direção e barra o visual genérico de IA.**
  Adaptado, com texto próprio, do Impeccable (Apache-2.0) e da Taste Skill (MIT).
  - **Leitura do pedido** em uma linha antes de gerar — tipo de tela, público, linguagem e o
    modo (convencer, operar, ler, experimentar) — e uma pergunta só, e só quando a leitura
    diverge.
  - **Variações que diferem de verdade:** cada uma num eixo primário diferente (hierarquia,
    topologia, tipografia, cor, densidade, decomposição), presa à identidade da tela ou, sem
    design system, partindo de um referente do mundo do assunto. Um teste do "olhar
    semicerrado" antes de servir, incluindo "eu produziria isto para qualquer pedido?".
  - **Detector anti-slop** (`scripts/detectar.py`): varredura determinística, sem LLM e sem
    rede, de 17 padrões — texto em gradiente, preto puro em qualquer grafia, borda colorida
    lateral, sombra dura, halo colorido, easing elástico, emoji como ícone, dados "Jane Doe"
    (inclusive em `placeholder`), travessão no texto de interface, rótulo numerado, três colunas
    iguais (inclusive `grid-cols-3`), knob que não faz nada... Só olha o design, nunca a casca
    do harness; exceção declarada no HTML é listada com linha, nunca calada.
  - **Knobs ao vivo:** cada variação declara até 4 ajustes (faixa, segmentado, liga/desliga) e
    o harness desenha os controles — o usuário ajusta sem gerar de novo. `?v=2&k=acento:0.8`
    abre direto num estado, e `?limpo=1` esconde a casca para o screenshot.
  - **Vocabulário de refino** depois do primeiro render: mais ousado, mais calmo, enxugar,
    polir, tipografia, cor, layout, movimento, adaptar — cada uma gerando variações em facetas
    diferentes da própria dimensão.
  - **Registro da direção** no `DESIGN.md` do projeto quando ela é nova (paleta, tipografia,
    densidade, movimento, profundidade, assinatura, o que evitar) — é o que a component-kit lê.
  - Conferência do render também pelo Chrome da linha de comando, sem depender do Playwright;
    rodada única, com teto.
  - **A tela do preview foi refeita:** barra de uma linha, painel lateral com a variação em foco
    no topo e abas com contador (Ajustes, Direção, Notas, Detector), **comparar lado a lado**
    (cada coluna é um container próprio e o painel mostra a coluna clicada), **largura livre**
    arrastando a borda, largura total sem moldura, atalhos de teclado, e o estado inteiro na URL
    (o live-reload não devolve mais a tela ao início a cada edição).
  - **O usuário fala com o agente pela tela:** **Comentar** num elemento grava o pedido com o
    caminho do elemento, e **Seguir com esta** grava a variação escolhida com os knobs, a largura
    e as fontes testadas. O `serve.py` guarda isso em `.mockup/` (fora do live-reload, só aceita
    JSON da própria página e limita o tamanho), e o agente lê a cada turno.
  - **Fontes do Google Fonts, quaisquer:** dois campos, Título e Corpo, carregam qualquer família
    na hora; trocar o corpo não mexe nos títulos. A aba Direção mostra a paleta e as fontes lidas
    do que está renderizado, e o selo do detector aponta no canvas o elemento de cada achado.
- `sw-frontend-component-kit` (v0.3.0): **a demo que ensina.** Cada tela de componente da página
  de demo passa a ter a barra de controles no conteúdo, um palco de estúdio com a peça viva,
  **todos os tipos** de uma vez (variantes × tamanhos e estados, e as formas extras), quando usar
  e quando não usar cada variante, e de 3 a 5 **exemplos em contexto** com o porquê, sem nenhum
  bloco de código. A referência visual aprovada vem junto (`assets/demo-estudio.html`) e o
  catálogo do que mostrar, componente por componente, está em `references/demo-que-ensina.md`.
  - A direção do kit é escolhida numa **amostra** (Button, Input, Card, Badges e uma linha de
    tabela) com variações em eixos diferentes, e não mais só no botão.
  - Bootstrap **sem visual genérico**: pergunta a cena de uso e o tom em vez de oferecer
    paletas prontas, fontes do Google Fonts escolhidas pelo tom, neutros tingidos, e o piso
    anti-genérico aplicado a cada componente.

### Corrigido
- `sw-frontend-mockup-preview` (v0.7.0): o que a revisão mostrou usando a skill como está
  escrita. O mais sério: **um projeto sem design system saía com os tokens de exemplo do
  harness** (slate, azul-500, Inter — o visual "padrão de IA" mais reconhecível), e o detector
  dava limpo. Agora esses tokens são marcados como exemplo, e sem design system cada variação
  traz a própria paleta. Também: variação montada em `<div>` não era analisada; declarar exceção
  com justificativa derrubava o detector; toggle com padrão `"false"` abria ligado; valor fora
  do mínimo e do máximo gravava na variável enquanto o slider mostrava outro número.
- `sw-frontend-component-kit` (v0.3.0): dizia "não invoque outras skills" e, na mesma fase,
  mandava oferecer a mockup. Agora diz o que faz: só **oferece** a mockup, pelo menu.

### Adicionado
- `sw-infra-audit` (v0.9.0): **as filas do broker respondem**. O papel `fila` deixa de ser mudo:
  o adaptador `admin_http` lê a API de administração e responde **filas** (mensagens prontas,
  não confirmadas e consumidores), **consumidores por fila** e **entrada × saída**. Fila com
  mensagem pronta e nenhum consumidor vira o achado `fila_sem_consumidor` (alto), um por fila,
  identificado como `nome@vhost`. É a primeira regra da skill que nasce de uma **medida**, e
  não de como o serviço está declarado — o campo `limiar` existia no registro de perguntas
  desde a v0.7 e nenhuma linha do código o lia.
  - O adaptador não sabe o que é o produto: a família é descrita em
    `references/apis/amqp-mgmt.toml` (o nome é do formato, não do produto) numa **linguagem
    fechada** — ponteiro JSON, campos, transformações e contas declaradas. Sem expressão
    arbitrária: o limiar tem parser próprio, nunca `eval`.
  - **A primeira porta autenticada da skill.** A senha vem do ambiente pelo nome declarado em
    `senha_env`, vai só em header, é amarrada a (alvo, host, porta) e não aparece no
    `alvos.toml`, no argv, no `report.json`, no HTML nem no PDF — um teste de ponta a ponta
    procura a senha em todo arquivo gerado. Senha escrita na própria URL é recusada ao ler a
    configuração.
  - **Só leitura, verificável:** `GET` fixado no código, catálogo que recusa rota de escrita e
    caminho que saia do host, e o único parâmetro de URL aceito é `columns`.
  - O relatório desenha lista de vários campos como **tabela** e mostra as 10 primeiras, dizendo
    quantas ficaram de fora; a lista inteira fica no `report.json`. O corte é de exibição: o
    limiar vê **todas** as filas. A lista de filas é ordenada pelo total **acumulado**
    (prontas + não confirmadas), então a fila travada — consumidor conectado que recebe e nunca
    confirma, o caso que a regra não vê — aparece no topo.
  - O carregador do catálogo recusa rota de escrita, rota GET que devolve segredo
    (`/api/definitions`, `/api/users`, `/api/parameters`, `/api/connections`...) e qualquer
    parâmetro de URL que não seja `columns`.
  - A SKILL.md orienta criar um usuário só para a auditoria, com a tag `monitoring` e **sem**
    permissão de configure ou write.
  - `configurar.py aceitar` ganhou `--componente`, e a SKILL.md orienta o aceite mais estreito
    possível (`--objeto emails@staging`).

### Corrigido
- `sw-infra-audit` (v0.9.0): o que a revisão por lote achou em seis rodadas, sempre reproduzido
  em teste antes da correção:
  - **senha no PDF**: `admin_url = "http://usuario:SENHA@host"` passava na validação e ia crua
    para o componente, o `report.json`, o HTML e o PDF. A guarda contra credencial na URL foi
    para `check_allowed`, por onde toda chamada de rede passa.
  - **300 filas órfãs davam zero achados**: com o corte no top 10 feito na extração, o limiar
    só via as filas mais cheias. O corte passou a ser do relatório.
  - **broker com estatísticas desligadas dava verde**: 300 filas sem contador, zero achados. Lista
    em que nenhum item traz os campos que a regra compara agora é `sem dados`, com esse motivo.
  - **alvo verde com achado crítico aberto**: a saúde era decidida antes das perguntas. E, ao
    corrigir isso, um achado aceito continuava deixando o alvo vermelho — a saúde passou a ser
    recalculada depois dos aceites, e só por achado nascido de limiar (a nota do coletor docker
    já conta os achados dele).
  - **ranking errado em silêncio**: um nome de campo errado em `transformar` deixava o número
    como texto, e "9" vinha antes de "42".
  - **um NaN abortava a gravação do relatório inteiro**; resposta acima de 4 MB era cortada e
    dita como "a API não respondeu"; o cache morria a cada pergunta (três downloads inteiros do
    broker); o timeout de comando era usado em HTTP; 403 e redirect viravam "não reconheci a
    família"; um adaptador com bug impedia o próximo de responder.
  - **senha no terminal**: colar `amqp://usuario:SENHA@host` na `admin_url` fazia a mensagem de
    recusa repetir a URL inteira. A credencial é checada antes do esquema, e nenhuma mensagem
    repete a URL.
  - três frases da própria documentação eram falsas no código (a fila travada "visível", o corte
    "dito em toda lista", o carregador "recusando rota de escrita"); a revisão as conferiu uma a
    uma, e o código passou a fazer o que o texto diz.
  - a remediação ensinava a pôr a senha no argv (`curl -u "$USUARIO:$SENHA"`); agora o `curl`
    pergunta, e uma trava varre todos os arquivos de remediação atrás do padrão.
  - o nó da topologia despejava a lista de filas inteira como texto cru — três páginas A4; e o
    canto arredondado das tabelas cortava a primeira letra da primeira coluna.

### Adicionado
- `sw-infra-audit` (v0.8.0): **o relatório aguenta volume**. Uma auditoria real trouxe 213
  achados e o PDF saiu com **121 páginas A4** — 75 deles eram a mesma regra, com um único
  detalhe distinto entre os 75, e cada ocorrência levava um cartão inteiro com o bloco de
  remediação repetido. Agora achado da mesma regra vira **um bloco com a remediação uma vez** e
  as ocorrências em **linha densa, três colunas na impressão**: 121 → 23 páginas, com todas as
  213 ocorrências ainda no relatório. Agrupar não é esconder — o que saiu foi a repetição.
  - A chave do agrupamento é `(regra, severidade)`, não a regra sozinha: um aceite rebaixa a
    severidade de UMA ocorrência, e fundir as duas faria o relatório anunciar gravidade que
    aquela ocorrência não tem.
  - Seção nova **"O que falta declarar"**, e o script `pendencias.py` que a alimenta: quando um
    componente não responde, o relatório passa a dizer **por quê** e o que escrever no
    `alvos.toml` para resolver. Sem isso, 57 componentes apareciam com nome, papel e silêncio, e
    quem lia concluía que a skill não funcionava.
  - A seção **Insights** deixa de imprimir um cartão por componente mudo: eram 57 repetições da
    frase "nenhuma pergunta para este papel nesta versão", seis páginas A4. Os que ficam de fora
    são contados, com link para a seção que explica cada um.
  - Passo **3b** no fluxo: antes de interpretar, checar o que ficou calado e **perguntar** se o
    `metricas_url` entra agora. Coletar com exit 0 não quer dizer que alguém respondeu alguma
    coisa.

### Corrigido
- `sw-infra-audit` (v0.8.0): a remediação é escrita em markdown e era impressa **achatada num
  parágrafo só**, com as crases e o "1." no meio do texto corrido. O template sempre teve CSS
  para `.fix ol` e `.fix pre` — o desenho contava com lista numerada e bloco de código, e o
  renderizador nunca gerava nenhum dos dois. Agora `_rich` entende parágrafo, lista (inclusive
  item que continua na linha seguinte, que é como os arquivos de 95 colunas quebram), bloco de
  código, negrito e código inline. Tudo continua escapado antes: o conteúdo vem de arquivo e
  nada nele abre tag.
- `sw-infra-audit` (v0.8.0): quando o PDF falhava, a mensagem era **"PDF não gerado (sem
  Chromium)" para qualquer causa** — numa máquina com Chromium instalado e uma conversão que
  estourou o tempo, ela mandava o operador procurar um navegador que já estava lá. Agora o
  motivo é o verdadeiro, e o limite de tempo subiu de 60s para 180s.
- `sw-infra-audit` (v0.8.0): o sumário lista as seções a partir de um registro separado do
  template — dois lugares para a mesma verdade. Seção acrescentada no HTML e esquecida no
  registro simplesmente não aparecia no sumário; removida do HTML e esquecida no registro
  deixava âncora morta no PDF. Nenhum dos dois quebrava teste. Agora quebra.
- `sw-infra-audit` (v0.8.0): a capa empurrava o sumário inteiro para a folha seguinte (ele era
  indivisível) e abria o relatório com meia página em branco.

### Adicionado
- `sw-infra-audit` (v0.7.1): **toda decisão da skill passa a ser menu clicável**
  (`AskUserQuestion`), com a tabela dos momentos em que perguntar: confirmar os alvos da rodada,
  criar o primeiro `alvos.toml`, acertar o `.gitignore`, propor `metricas_url`, registrar risco
  aceito, decidir o que fazer com aceite vencido e gerar o PDF no fim. Numa auditoria isso não é
  preferência de interface: quem responde está decidindo em que máquina de produção se vai
  tocar, e opção clicável com o alvo escrito por extenso erra menos que texto livre. Junto vem a
  contrapartida: **não perguntar o que a skill descobre sozinha** — pergunta serve para decisão
  e autorização, não para suprir leitura que o agente não fez.

- `sw-infra-audit` (v0.7.0): **relatório redesenhado**, com três seções novas e duas decisões de
  honestidade embutidas no desenho.
  - **Topologia**: os componentes aparecem em camadas — quem recebe o tráfego, quem processa,
    quem guarda —, cada um com quantos achados tem em aberto. A legenda diz, com todas as
    letras, que o agrupamento é por **papel** e **não é dependência medida**: a skill observa o
    papel de cada componente, não quem chama quem, e desenhar seta de dependência a partir
    disso seria afirmar o que ela não viu.
  - **Instrumentos**: mostrador com faixa de tolerância — mas **só para pergunta que declara a
    faixa**. Hoje isso é a latência p95 (bom até 700 ms, ruim a partir de 1.500). Volume de
    requisições não vira mostrador porque "bom" depende do serviço; agulha sem tolerância
    declarada sugere uma leitura que ninguém definiu, e um teste impede que apareça.
  - **Sumário que conta**: cada linha traz o que tem dentro e a contagem real (3 componentes,
    1 achado aberto, 2 saíram desde a rodada anterior). Continua sem número de página — e
    continua clicável no PDF, porque o Chromium converte as âncoras em link com destino de
    página.
  - Capa com o estado de cada alvo em palavra, achados com trilho de gravidade, e cor usada só
    onde significa alguma coisa.

- `sw-infra-audit` (v0.6.0): **insights por sistema e como resolver cada achado** — o plano 1 do
  dossiê `2026-09-19-insights-por-sistema-e-remediacao` está completo.
  - Cada componente do alvo recebe um **papel** e responde as **perguntas** daquele papel; quem
    responde é um **adaptador**, e toda resposta carimba a **fonte**. O que não foi respondido
    aparece com o motivo — nunca como zero.
  - **Catálogo de remediação**: um arquivo por regra (20 regras), com por que importa, como
    resolver com comando, **como confirmar que resolveu** e quando NÃO fazer. É versionado e
    revisado em pull request, em vez de gerado a cada rodada. Os comandos são para exibir;
    a auditoria nunca executa nada.
  - **Relatório novo**, com sumário no topo, seção de insights por componente e o bloco de
    remediação em cada achado. O `impact.py` (cenário → consequência) volta a aparecer depois
    de duas versões sendo calculado e descartado.
  - Sumário **sem número de página**: o Chromium não tem `target-counter`, e descobrir as
    páginas numa segunda passada dependeria de ferramenta externa — duas máquinas gerariam
    relatórios diferentes para a mesma entrada.

### Alterado
- `sw-infra-audit` (v0.4.0): **o alvo passa a ter componentes** — o esqueleto para interrogar
  cada peça da infraestrutura pelo papel dela. É a primeira metade do plano 1 do dossiê
  `2026-09-19-insights-por-sistema-e-remediacao`.
  - `report.json` **v3**: cada alvo carrega `componentes[]`, e cada componente guarda as
    respostas das perguntas do seu papel. O `build_report` recusa o v2 com mensagem — sem
    migração silenciosa; relatório antigo fica onde está.
  - **Registro explícito de regras** (`lib/regras.py`): as 22 regras que viram achado, cada uma
    com severidade, origem e a marca "esperada". Um teste cruza o registro com o que os
    produtores realmente emitem — divergência de severidade agora falha a suíte em vez de sair
    no relatório com a gravidade errada. Saiu também uma entrada morta de `rule_meta`.
  - **Papel do componente** (`lib/papel.py`) derivado do `kind` que já existia, com teste de
    consistência: `kind` novo sem papel falha a suíte em vez de virar `app` calado.
  - **Achado com endereço**: nasce no componente e sobe para o alvo carregando de onde veio.
    O aceite ganhou mira — duas filas com o mesmo problema, aceitar o risco de uma não silencia
    a outra. `[[aceite]]` e `[insights]` ganharam allowlist de chave: um `compomente` digitado
    errado viraria aceite do alvo inteiro, mais amplo do que o dono pediu.
  - **Histórico não some mais**: rodada anterior em v2 ainda gera diff, comparando sem o
    componente dos dois lados (senão o mesmo achado sairia como resolvido E como novo) e
    dizendo a ressalva no relatório.
  - `alvos.toml` aceita `[[alvo.componente]]` (nome, papel, admin_url, metricas_url,
    senha_env — o valor da senha nunca no arquivo) e o `config.toml`, `[insights]` e
    `relatorio.ip_completo`.

- `sw-infra-audit` (v0.3.0): **a configuração do projeto também vai para `docs/infra/`** — o que
  era `.sw-infra-audit.toml` na raiz agora é `docs/infra/config.toml`, e a skill passa a ter um
  lugar só: alvos, configuração e relatórios na mesma pasta. O arquivo antigo na raiz continua
  sendo lido enquanto o novo não existir.
  Ele segue **versionado** de propósito (escolha de alvos e riscos aceitos passam por revisão em
  PR), o que muda a forma do `.gitignore`: `docs/infra/*` mais `!docs/infra/config.toml`. A linha
  antiga (`docs/infra/`) ignora o diretório inteiro — nenhuma negação resgata um arquivo lá
  dentro —, então `configurar.py ignorar` a **substitui** quando a encontra.
- `sw-infra-audit` (v0.2.0): **o arquivo de alvos passa a morar no projeto**, em
  `docs/infra/alvos.toml` — a mesma pasta do relatório, que já fica fora do git. O
  `~/.config/sw-infra-audit/alvos.toml` deixa de ser lido; `configurar.py migrar` traz o conteúdo
  do antigo quando ele existe. Os alvos seguem `relatorio.pasta`: mudou a pasta, mudaram os dois
  (duas pastas seriam duas verdades).
  Como o arquivo guarda conexão e agora vive dentro da árvore do repositório, a skill **confere
  com `git check-ignore`** antes de ler ou escrever e **recusa** se a pasta não estiver ignorada —
  arquivo de conexão versionado é conexão publicada. O `migrar` acrescenta a linha ao `.gitignore`
  antes de criar o arquivo. Novo `lib/ignorado.py`, o único ponto que roda `git` (a restrição de
  "um único ponto de subprocesso" passou a listar os três pontos, cada um com seu binário).

### Corrigido
- `sw-infra-audit` (v0.3.1): duas travas que pareciam existir e não existiam — as duas com
  prova por mutação.
  - **Egress passa a exigir host E porta.** Confirmar um host autorizava qualquer porta dele;
    como a coleta vai passar a perguntar a componentes em portas de administração, isso viraria
    varredura de portas na máquina que o dono confirmou. Porta impossível no `alvos.toml`
    (erro de digitação) agora falha na leitura do arquivo, com mensagem de configuração, em vez
    de morrer dentro do coletor como "erro interno".
  - **O ambiente do processo filho virou base positiva.** Antes copiava o seu ambiente inteiro
    menos quatro variáveis — e lista de proibidos só protege do que alguém lembrou de escrever
    nela. Como a credencial de um alvo chega justamente pelo ambiente, a senha do banco viajaria
    dentro de todo comando docker. Agora o filho recebe só o mínimo (`PATH`, `HOME`, `LANG`,
    `LC_ALL`, `TZ`), os caminhos de que o cliente docker precisa (`SSH_AUTH_SOCK`,
    `DOCKER_CONFIG`, `XDG_RUNTIME_DIR`) e o que o chamador declarar.

- `sw-infra-audit` (v0.1.1): quatro achados do code review, todos com teste de regressão.
  - `DOCKER_HOST` herdado do shell anulava o `DOCKER_CONTEXT` do alvo (ele tem precedência no
    docker): a coleta falaria com outra máquina e o relatório assinaria com o nome do alvo
    confirmado. O ambiente do processo filho agora sai sem `DOCKER_HOST`, `DOCKER_CONTEXT`,
    `DOCKER_TLS_VERIFY` e `DOCKER_CERT_PATH`, e recebe só o context do alvo.
  - `configurar.py alvos --sugerir` estourava `TypeError` em toda execução (chamava
    `assemble_report` com um parâmetro inexistente) — e, depois disso, lia o daemon **local**
    em vez do context pedido. Agora todo comando da proposta leva o context, e o host vem do
    endpoint do próprio context.
  - `configurar.py aceitar` gravava data impossível quando o mês de destino é mais curto
    (31/03 + 6 meses virava "2026-09-31"), e a auditoria seguinte morria com traceback ao ler
    o aceite. A data gruda no último dia do mês, `--desde` inválido é recusado antes de escrever,
    e o `collect.py` para com mensagem — nunca com traceback — diante de aceite mal escrito.

### Removido
- `sw-cluster-audit` (era v0.10.1): substituída pela `sw-infra-audit`. O `report.json` v1 não é
  lido nem comparado pelo v2 — auditorias antigas ficam onde estão, como histórico.

### Alterado
- `sw-plan` (v0.5.0): ao concluir tasks que mexeram em teste, oferece o diagnóstico da
  `sw-auto-test`.
- `sw-code-review` (v0.1.2): passa a indicar a `sw-auto-test` para qualidade de teste.
- `sw-plan` (v0.4.0): ao concluir todas as tasks, oferece gerar a descrição do PR com a
  `sw-pr-message` quando a branch tem commits fora da base.
- `sw-code-review` (v0.1.1): passa a indicar a `sw-pr-message` para gerar a mensagem do PR.
- `sw-brainstorming` (v0.6.0) e `sw-plan` (v0.3.0): **spec, plano, briefing e referências passam
  a viver num dossiê único por trabalho** — `docs/specs/<data>-<slug>/` com `spec.md`, `plan.md`,
  `briefing.*` e `referencias/`. Antes o mesmo trabalho ficava partido entre `docs/specs/` e
  `docs/plans/`, com nomes diferentes e nada ligando os dois. `referencias/` é onde entra o
  material de apoio (print, PDF do cliente, export de diagrama) que o spec cita em vez de
  descrever de memória.
  Novo `scripts/dossie.py` (`novo`/`listar`/`estado`/`indice`): cria o dossiê, controla o estado
  (rascunho → aprovado → em-execucao → concluido) e regenera o índice em `docs/specs/README.md`.
  É script e não instrução porque um índice mantido à mão passa a mentir no primeiro esquecimento.
  A brainstorming agora **oferece continuar um dossiê existente** antes de abrir outro, e o
  auto-review passa a **apontar** fitness functions frouxas, referência citada mas ausente, e
  quando o design ganharia um diagrama — sugerindo, sem gerar por conta própria.
  O dossiê do `sw-cluster-audit` foi migrado com `git mv` (histórico preservado).

### Adicionado
- `sw-infra-audit` (v0.1.0): **a auditoria deixa de ser de um cluster e passa a ser por ALVOS**.
  Substitui a `sw-cluster-audit`, que sai do marketplace. Na v1 os alvos são cluster Docker e
  endpoint HTTP (saúde + validade do certificado); banco de dados é o próximo ciclo. O relatório
  (`report.json` v2) abre pelo **inventário** — o que existe, onde vive e em que estado —, tem nota
  por alvo e **nenhuma nota agregada**, porque número único de saúde vira meta e meta vira teatro.
  Configuração em três camadas: padrões da skill < `~/.config/sw-infra-audit/alvos.toml` (fora de
  qualquer repositório) < `.sw-infra-audit.toml` do projeto (versionado). **O arquivo versionado não
  define conexão**: host, porta, usuário e credencial só existem na máquina do dono — um arquivo
  vindo de pull request não redireciona conexão nem credencial. Toda execução exige confirmação
  explícita dos alvos, e alvo não confirmado não é tocado (mas aparece como `sem dados`, para o
  inventário não mentir por omissão). Risco já decidido vira **aceite** com justificativa e data de
  revisão: sai da nota, ganha seção própria, e volta a contar quando vence. Falha de acesso é
  `nao_coletado` com motivo, nunca achado. Quatro restrições com teste e provadas por mutação:
  auditar não escreve fora da pasta da execução, nada executa sem confirmação, nenhum segredo chega
  ao relatório, e mesmas entradas geram o mesmo relatório byte a byte.
- `sw-auto-test` (v0.1.0): **publicada, com um modo novo de diagnóstico da suíte de testes**.
  Além de gerar testes, ela agora avalia os que já existem: apura os fatos com a ferramenta nativa
  da stack (pytest, vitest/jest, phpunit), o agente julga só os arquivos suspeitos, e sai um
  `test-health-report.md` com notas por dimensão (confiabilidade, isolamento, cobertura,
  legibilidade, velocidade) e achados por confiança, seguido de correção guiada em lotes. Dimensão
  sem dado fica `⚪ sem dados` em vez de estimativa, e não existe nota agregada — número único vira
  meta, e meta de cobertura não mede teste bom. A execução da suíte é opt-in: descoberta primeiro,
  comando à vista antes de confirmar, e parada quando há banco no ambiente de teste (inclusive
  declarado no `phpunit.xml`). No modo gerar entraram baseline, **prova do vermelho** (quebra o
  código de propósito para confirmar que o teste acusa, com backup e varredura de resíduo abrindo
  toda execução), determinismo por padrão e a proibição de forçar verde. O `SKILL.md` caiu de 411
  para 219 linhas, com o resto em `references/`, e ganhou gatilhos em português. Quatro restrições
  com teste: escrita confinada, nada executa sem aprovação, restauração garantida por hash e
  relatório determinístico — as três primeiras provadas por mutação.
- `sw-pr-message` (v0.1.0): **gera o `PR-MESSAGE.md` de uma branch com as mudanças agrupadas por
  tipo** — Novas funcionalidades, Ajustes, Correções, Removido, Segurança, Interno, Como testar e,
  em hotfix, causa/impacto/rollback. Substitui a `sw-git-pr-generator`, que listava um item por
  commit, lia só o assunto e escolhia a base em ordem fixa `main → master → develop` (num caso
  medido, descreveria 205 commits em vez de 9). A base agora é o candidato com menos commits à
  frente, parando quando a branch já está contida num deles; os commits vêm sem merges e o diff a
  partir do merge-base. Script coleta e valida, agente interpreta: o render recusa commit esquecido
  e garante ordem, títulos, idioma e ausência de emoji. Os scripts só executam git de leitura (lista
  fechada, recusa por prefixo, `--end-of-options`), não acessam a rede e só escrevem no `git-path`,
  no `info/exclude` e no `PR-MESSAGE.md`, e o render é determinístico — as quatro restrições têm teste.
- `sw-flow-diagram` (v0.1.0): **publicada no marketplace**, com o editor de canvas reescrito.
  O `flow_editor.js` (281 linhas, 40 delas acima de 160 caracteres, variáveis de 1-2 letras)
  virou `scripts/editor/*.js` em módulos por responsabilidade, concatenados e **embutidos** no
  `flow.html` pelo build — o HTML gerado passou a ser um arquivo único, que abre até direto do
  disco (módulos ES não carregariam via `file://`).
  Novidades: **desfazer/refazer** por snapshot, **multi-seleção** (Shift, laço, Ctrl+A) com
  arrasto em grupo, **painel de propriedades**, **guias de alinhamento** magnéticas,
  **paleta lateral que se arrasta** pro diagrama, **21 formas de fluxograma** (decisão, banco,
  documento, subprocesso…), **4 portas de conexão por nó** (cima/baixo/lados, com o lado
  gravado na aresta), **busca de nó** (Ctrl+F), **grupos recolhíveis** que religam as arestas
  à caixa, e **modo apresentação** passo-a-passo em ordem topológica (`?present=N` abre direto).
  Corrigido o packet que piscava no canto: `animateMotion` soma translação sobre `cx`/`cy`, então
  o círculo fica em (0,0) e nasce invisível até a sua vez.

### Alterado
- **Segurança:** o gate (`scripts/scan_secrets.py`) passou a detectar **IP público** em conteúdo
  publicável, e `sw-cluster-audit` (v0.10.1) teve o IP real do cluster de produção — que havia
  ficado numa docstring e em fixtures de teste — trocado pelas faixas reservadas para
  documentação (RFC 5737). Num repositório público, o IP do host onde a API do Docker escuta na
  2376 é superfície de ataque, mesmo com mTLS. A regra ignora faixas privadas, loopback,
  link-local e as próprias faixas de documentação, então não gera ruído.
- `sw-cluster-audit` (v0.10.0): **nós do cluster viram tabela comparativa** (direção de design
  definida com a `sw-design-studio`). Em cards, cada rótulo se repetia uma vez por nó e metade
  dos valores era idêntica (`Ready`, `Active`, `linux/x86_64`) — a repetição consumia a largura
  que faltava aos valores, e "4 vCPU · 7.8 GB" quebrava no meio. Agora o rótulo aparece 1×, a
  leitura é horizontal (que é como se compara nó com nó) e **células que divergem da maioria são
  marcadas** em tom neutro — divergir não é sinônimo de risco, o manager ter mais CPU é normal.
  As falhas saíram de dentro das células e viraram lista agrupada **por código de saída**, com a
  pista do que cada código significa: revela que o mesmo `exit 137` em serviços não relacionados
  de vários nós é UM evento (um restart), não N problemas. A tabela quebra entre páginas com o
  cabeçalho repetido (`table-header-group`), senão a metade seguinte vira coluna de números sem
  dono. Removidos `_node_cards` e o CSS `.node`, agora órfãos.
- `sw-cluster-audit` (v0.9.0): **layout do PDF — mesmo conteúdo em 14 páginas em vez de 19**,
  com mais respiro. Margem do papel de 10mm→7mm nas laterais (+6mm de largura útil), padding e
  entrelinha maiores nos cards, e cards de nó em 4 colunas no papel (2 colunas deixavam a linha
  do grid alta demais e desperdiçavam página). O ganho maior veio da paginação: blocos de texto
  longo (impacto, recomendação, achados, stack) deixaram de ser indivisíveis — marcá-los assim
  empurrava o bloco inteiro e abandonava até 40% de papel em branco; agora fluem entre páginas e
  o que continua atômico é a unidade de leitura (um passo, um bloco de comando, uma linha de
  tabela). O plano perdeu o fundo preenchido: retângulo colorido cortado por quebra de página
  deixava faixa vazia no rodapé — virou régua lateral. Rodapé vazio médio: 9%, pior caso 16%.
  Corrigido também o rótulo colidindo com o número nos cards de dimensão.
- `sw-cluster-audit` (v0.8.0): **pontos de impacto passam a trazer plano de execução, não dica.**
  Cada ponto ganha uma lista ordenada de passos com comando pronto e o porquê da ordem, derivada
  dos fatos coletados: nº de managers reais (`docker node promote` já com os hostnames), storage
  do ACME do ingress (volume local vira passo bloqueante ANTES de escalar, senão o TLS quebra),
  e serviço com estado ganha passo próprio — nunca "suba 2 réplicas" para um banco, que daria
  duas instâncias brigando pelo mesmo volume. `mounts` passou a ser gravado por serviço para
  viabilizar a detecção do ACME.
- `scripts/sync_skill.py`: **o aviso de dado pessoal passou a respeitar os excludes do rsync.**
  Ele varria a origem inteira, incluindo `__pycache__`/`.ruff_cache`, e cuspia dezenas de avisos
  por sync sobre arquivos que nunca são publicados — gate que grita à toa é gate que se aprende
  a ignorar. Agora só olha o que de fato vai pro repo, e pula binário em vez de lê-lo com
  `errors="ignore"`. `.ruff_cache`/`.mypy_cache` entraram na lista de exclusão.
- `sw-cluster-audit` (v0.7.3): **saúde para de acusar migration como serviço caído.**
  `is_job_service` passa a aceitar task `Complete` em serviço cujo `kind` **não roda
  continuamente** — banco, fila, cache, busca e ingress ficam fora da exceção, então um postgres
  fora do ar continua sendo reportado. Certificado de cliente com validade > 3 anos virou
  **ponto de impacto** (credencial root-equivalente, sem revogação em `--tlsverify`; `ssh://`
  como saída para CI/CD), e a recomendação de **fechar a porta 2376 no firewall deixou de ser
  padrão** — quebra CI/CD hospedado e o mTLS já é a barreira. `completed_job` passou a exigir
  **nenhuma task ativa**: só `any(Complete)` isentava também worker que roda e reinicia saindo
  com 0, que ficaria mudo no dia em que caísse de verdade.
- `sw-brainstorming` (v0.5.0): **spec mais forte — anti-over-engineering + pronta pra execução**
  (baseado em pesquisa web 2025–26: Spec Kit/Kiro, *Building Evolutionary Architectures* 2ª ed.,
  Shape Up, context engineering da Anthropic). O spec passa a fechar com **Não-objetivos**,
  **Restrição de simplicidade** ("a menor solução que resolve"), **Appetite** e **MVP vs MLP**;
  ganha seção **Decisões (estilo ADR)** (contexto · decisão · alternativas descartadas ·
  consequências) e **2-4 fitness functions verificáveis** em specs substanciais (ex.: "p95 <
  200ms", "domínio sem import de infra"). Novo princípio "spec = contexto pro agente (altitude
  certa), não prosa" + item no auto-review cobrando não-objetivos/simplicidade/fitness-functions.
  Tudo proporcional ao tamanho (feature pequena leva versão enxuta).
- **Trio de design — quick wins + consolidação de tokens** (`sw-design-studio`,
  `sw-frontend-component-kit`, `sw-frontend-mockup-preview`):
  - **Tokens (fonte única):** `token-extraction.md` da mockup-preview vira o guia **canônico**
    (corrigido: usava seletores mortos `.panel--light/dark` → agora `[data-theme]`); studio e
    component-kit apontam pra ele em vez de duplicar a lógica.
  - **component-kit:** removida a contradição "autossuficiente, não invoque outras skills" (é um
    trio); nota **Stack-agnostic** (idioma por stack: Vue/React/Svelte/Angular/vanilla); consome a
    **Direção da design-studio/`DESIGN.md`** e pula a exploração via Button; corrigida a promessa
    do preview (a mockup-preview não ingere componentes reais → ver o kit é pela demo do projeto);
    `evals.json` com `skill_name` corrigido (pré-`sw-`) + **fixtures criadas** (eram inexistentes).
  - **design-studio:** Step 2 deixa de abrir menu de referência em **Autopilot** (contradição) e a
    referência entra junto de "tom & ousadia"; fallback de preview reaproveita o harness da irmã.
  - **mockup-preview:** ganha **consciência do arsenal** (oferece design-studio antes / component-kit
    depois); `serve.py` agora escuta em **`127.0.0.1`** por padrão (0.0.0.0 vira opt-in); notas sobre
    `?font` fora do mapa, `overflow` do frame no 5b e animação de entrada × troca de aba.
- `sw-brainstorming` (v0.4.0): **modo exploração ("Explorar a fundo")** — no passo 2, um loop
  divergente **opcional** de ideação por **lentes** (JTBD, divergir, desafiar suposições, flip de
  restrições, referências, riscos & bordas); a skill escolhe 2-3 conforme a ideia, pergunta uma a
  uma (com "Pular"/"Other") e oferece **convergir** a cada ~2 lentes (sem loop infinito). A síntese
  **"Exploração & decisões"** alimenta as abordagens, vira seção do spec e entra no Briefing.
  Catálogo em `references/exploration-lenses.md`. "Direto" continua o padrão (retrocompatível).
- **Rename:** `sw-writing-plans` → **`sw-plan`** (pipeline mais claro: brainstorming → plan → build).
  ⚠️ muda o comando de install (`/plugin install sw-plan@ai-marketplace`). Também: o plano salva
  em `docs/plans/` do projeto (versionável, fallback `~/.claude`); **revisor-juiz de execução
  escalonável** (Sem / por task-batch / no fim), consultivo, integrado nos dois modos; e nota
  **Stack-agnostic** (detecta linguagem/runner de teste reais; Python/pytest é só ilustração).
- `sw-brainstorming` (v0.3.0): o "resumo não-técnico" vira **"Briefing"**; o spec passa a salvar
  em **`docs/specs/`** do projeto (default, versionável) com fallback; nova seção **"Feature
  visual? Sugira as skills de design"** (arsenal: a skill analisa se é UI e sugere
  `sw-design-studio`/`sw-frontend-mockup-preview` via menu). Refs à `sw-plan` atualizadas.
- `sw-frontend-component-kit` (v0.2.0): na Fase 5, além da página de demo, **oferece via
  `AskUserQuestion` ver os componentes** — rodar a demo (`/dev/components`) ou um **preview
  isolado** via `sw-frontend-mockup-preview` (visualizar é o padrão).
- `sw-brainstorming` (v0.2.0): **revisor opcional escalonável** — no início do fluxo completo
  pergunta uma vez o nível de revisão (Sem revisor / Só no spec / Design + spec / Em cada
  checkpoint); um subagent revisor **consultivo** (não edita, não aprova) entra no design e/ou
  no spec conforme o nível. Novo template "design/checkpoint" no reviewer-prompt.
- `sw-frontend-mockup-preview` (v0.2.0): harness redesenhado — **variações em abas no topo**
  (uma tela por vez, sem empilhar) e **preview responsivo** (toggle 📱/💻/🖥/⛶) com
  responsividade real via `@container`; tema vira toggle ao vivo (canvas único). SKILL.md
  atualizado e verificado por screenshot (Playwright).
- `sw-frontend-mockup-preview` (v0.3.0): passo opcional de **auto-conferência do render**
  (passo 5b) — quando o Playwright está disponível, a skill oferece via `AskUserQuestion`
  tirar screenshot do mockup e conferir/consertar o óbvio antes de entregar a URL.
- `sw-frontend-mockup-preview` (v0.6.0): **seletor de fonte** no harness — dropdown na barra
  pra trocar a tipografia do mockup ao vivo (carrega o Google Font sob demanda; "Projeto" volta
  à fonte dos tokens) + URL param `?font=<nome>` pra screenshots. `autocomplete="off"` evita a
  restauração de formulário do Chrome sobrescrever o estado.
- `sw-frontend-mockup-preview` (v0.5.0): pergunta de **tema com 3 opções** (Claro/Escuro/Ambos)
  e orientação para usar **imagens de placeholder público** (Lorem Picsum, pravatar, placehold.co)
  quando o componente mostra foto — hotlink ou baixar pro dir do mockup.
- `sw-frontend-mockup-preview` (v0.4.1): a auto-conferência roda **sem interrupção**
  (ferramentas de leitura do Playwright pré-autorizadas, sem prompt a cada ação) e
  **fecha o browser** (`browser_close`) ao terminar.
- `sw-frontend-mockup-preview` (v0.4.0): auto-conferência mais **rápida** — harness aceita
  estado por URL (`?vw`/`?theme`/`?v`), então o 5b captura sem cliques (1 navigate + 1 shot),
  reusa o browser, usa `domcontentloaded` e screenshot do canvas (não fullPage). E **pergunta
  ao usuário quais telas** capturar em vez de fixar um número.
- **Convenção de nomes:** todas as skills passam a usar o prefixo `sw-` (systemweb) —
  evita colisão com skills de outros marketplaces. As 5 publicadas foram renomeadas:
  `frontend-component-kit`→`sw-frontend-component-kit`, `frontend-mockup-preview`→`sw-frontend-mockup-preview`,
  `git-commit`→`sw-git-commit`, `dead-code-scan`→`sw-dead-code-scan`, `skill-test`→`sw-skill-test`.
  ⚠️ Muda o comando de install (ex.: `/plugin install sw-git-commit@ai-marketplace`).
  Cross-references entre skills atualizadas; caminhos internos da `sw-study-buddy` corrigidos.
- `frontend-component-kit` (v0.1.1) e `frontend-mockup-preview` (v0.1.2): nova regra
  "toda pergunta via `AskUserQuestion`" (menu clicável, sem pergunta em texto solto).
- `scripts/sync_skill.py`: o sync agora **preserva a categoria** já registrada quando
  `CATEGORY=` não é informado (antes revertia para o default `development`).

### Adicionado
- `sw-cluster-audit` (v0.2.0): **relatório muito mais rico e amigável.** Além dos fatos, agora traz:
  **resumo executivo** (o agente explica *por que* o veredito), **notas por dimensão**
  (Segurança/Disponibilidade/Higiene, determinísticas), **recomendações priorizadas**
  (impacto/esforço), **pontos fortes × fracos**, **findings agrupados por regra e explicados**
  ("o que é / por que importa / como corrigir" em vez de tabela crua), **análise por componente**,
  **top ofensores** e **diff com a auditoria anterior** (resolvidos/novos). Template redesenhado
  (self-contained). +5 módulos/testes (métricas, rule_meta), 68 testes. Validado no cluster real.
- Skill publicada: **`sw-cluster-audit`** (v0.1.0, categoria `development`) — auditoria **READ-ONLY**
  de cluster Docker (context/Swarm) → relatório técnico **HTML + PDF** (opt-in) em `docs/infra/`.
  Coleta via **allowlist `(noun,verb)`**, **redação field-allowlist positiva** (zero valor de
  secret/env), **findings de segurança por regra determinística** (privileged, docker.sock, porta
  0.0.0.0, imagem sem digest, root), **análise por componente app-aware** (detecta Traefik/filas/
  bancos/cache e o agente analisa cada um — roteamento, HA, exposição), **degradação honesta** e
  `.gitignore` não-opcional. **7 fitness functions verificáveis**, 63 testes. Desenhada via
  `sw-brainstorming` → `sw-plan` (spec e plano em `docs/specs/` e `docs/plans/`).
- Estrutura inicial do marketplace (formato oficial de plugins do Claude Code).
- Script `scripts/sync_skill.py` + `Makefile`: sync `local → repo`, `import`
  (`repo → local`), `list`, `remove`, `readme`.
- Skills publicadas: `frontend-component-kit` e `frontend-mockup-preview` (categoria `design`).
- Skill publicada: `sw-study-buddy` (v0.1.0, categoria `productivity`) — tutor de estudos de
  tecnologia (modos Aprender/Explicar/Praticar, apostila viva em HTML, progresso). Ao iniciar,
  oferece buscar novidades/mudanças recentes do tema na internet (foco "o que mudou", datado).
- Skill publicada: `sw-design-studio` (v0.1.0, categoria `design`) — diretor de design
  interativo: decide a direção visual (8 eixos) fugindo dos clichês de IA, com modo de condução
  (guiado/autopilot/híbrido), modo didático (nomeia técnicas + glossário), e usa o design system
  existente como base. Combina só com skills de design (mockup-preview, component-kit).
- Skill publicada: `sw-code-review` (v0.1.0, categoria `development`) — review profundo
  language-agnostic com princípio "zero falso positivo": roda linters/typecheckers reais
  (Step 4c), verificação adversarial + nível de confiança (Step 5.5), supressão de FP, modo PR,
  RBAC/info-disclosure/typo-cross-file/cross-repo. Catálogo de patterns em references/patterns.md.
- Skills publicadas: `sw-brainstorming` e `sw-writing-plans` (v0.1.0, categoria `productivity`) —
  pipeline de design→plano: brainstorming (o quê, com resumo não-técnico opcional) e
  writing-plans (como + executar, com tipos/qualidade de teste, aprovação de plano e commit nos checkpoints).
- Skills publicadas: `dead-code-scan` e `skill-test` (v0.1.0, categoria `development`) —
  varredura de código morto com modelo de confiança; e teste leve de skills (comportamento + disparo).
- Skill publicada: `git-commit` (v0.1.0, categoria `development`) — split em Conventional
  Commits, com split por hunk (Rule E), fallback p/ repo sem histórico, tratamento de hook
  que reformata, `Co-Authored-By` conforme convenção e toda decisão via `AskUserQuestion`.
- Gate de segurança `scripts/scan_secrets.py` + git hooks `pre-commit`/`pre-push`
  (`make hooks` / `make check`): bloqueia commit/push com credenciais ou dados pessoais.
- `CLAUDE.md` com as regras do projeto.
- Documentação PT-BR: README, CONTRIBUTING e `docs/estrutura.md`.
