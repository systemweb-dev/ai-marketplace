# Blocos reutilizáveis da apostila

**Vocabulário:** **Tema** (o assunto, ex.: Go) → **Módulo** (uma *fase* que agrupa, ex.: "Fundamentos")
→ **Tópico** (cada item de estudo da trilha, ex.: "Setup + primeiro programa"). O **tópico é a unidade
de conteúdo** — cada um tem seu fragmento e vira uma página/section. Os tópicos são numerados
globalmente na ordem (1..N); o fragmento de cada tópico é `topicos/<seq>.html` (ex.: `topicos/01.html`).
Na página do tópico, a barra lateral mostra o módulo atual como cabeçalho e os tópicos dele numerados; a Trilha do painel mostra todos os módulos.

Uso de `<h3>` por modo: na **apostila** (Aprender) são subseções de leitura dentro do tópico (não entram na barra lateral). Nas **fichas** (Explicar) cada `<h3>` é uma **seção da explicação** e vira um item do **índice lateral** (que aparece quando há 2+ seções) — por isso, no modo Explicar, estruture a explicação em `<h3>`.

Estes são os "componentes" do template. Use-os ao escrever cada `topicos/NN.html`
(que contém só o **miolo** do tópico — o cabeçalho com eyebrow do módulo, título e meta é
injetado automaticamente pelo `build_study_page.py` a partir do `meta.json`, então **não**
repita `<h2>` do título do tópico no fragmento).

Todos são HTML puro estilizado pelo CSS do template. Mantenha a semântica e as classes exatas.

## Code block com label de arquivo
Use quando o código pertence a um arquivo nomeado (dá contexto de "onde isso mora").
```html
<div class="codeblock">
  <div class="codeblock__file">main.go</div>
  <pre><code class="language-go">package main

func main() {
    // ...
}</code></pre>
</div>
```
Para um trecho solto sem arquivo, um `<pre><code class="language-xxx">…</code></pre>` simples basta.

## Callout (nota / aviso / dica)
Variantes: padrão (nota), `.warning`, `.tip`.
```html
<div class="callout">
  <span class="callout__label">Nota</span>
  <p>Texto da observação.</p>
</div>

<div class="callout warning">
  <span class="callout__label">Cuidado</span>
  <p>Armadilha comum que pega quem está aprendendo.</p>
</div>

<div class="callout tip">
  <span class="callout__label">Dica</span>
  <p>Atalho prático, ex.: rodar via Docker sem instalar nada.</p>
</div>
```

## Conceito-chave
Para a definição central do módulo — destaque editorial em itálico.
```html
<div class="keyconcept">
  <span class="label">Conceito-chave</span>
  <p>Em Go, o ponto de entrada é sempre <code>package main</code> + <code>func main()</code>.</p>
</div>
```

## Comparação lado-a-lado
Ótimo pra contrastar a linguagem nova com o que a pessoa já sabe (ex.: PHP ↔ Go).
Marque o lado "novo" com `is-accent`.
```html
<div class="compare">
  <div class="compare__side">
    <div class="compare__head">PHP</div>
    <div class="compare__body">
      <pre><code class="language-php">echo "olá";</code></pre>
    </div>
  </div>
  <div class="compare__side is-accent">
    <div class="compare__head">Go</div>
    <div class="compare__body">
      <pre><code class="language-go">fmt.Println("olá")</code></pre>
    </div>
  </div>
</div>
```

## Tabela e macete

**Tabela** para dado comparado em colunas: escreva `<table>` com `<thead>` (os `<th>` viram o nome de cada dado no
celular, onde cada linha vira um bloco). O build põe a tabela num cartão; não escreva estilo.

```html
<table>
  <thead><tr><th>Nível</th><th>Lê sujo?</th><th>Quando usar</th></tr></thead>
  <tbody>
    <tr><td>READ COMMITTED</td><td>não</td><td>padrão da maioria dos bancos</td></tr>
    <tr><td>REPEATABLE READ</td><td>não</td><td>padrão do InnoDB; relatório que lê duas vezes</td></tr>
  </tbody>
</table>
```

**Macete** quando cada linha é uma ideia para decorar (uma letra de sigla, uma pergunta de entrevista e a resposta):
um cartão por ideia, com o selo da letra e a palavra inteira ao lado.

```html
<div class="macete">
  <div class="macete-item"><b><span class="selo">A</span>Atomicidade</b>
    <p class="pergunta">"Compra em 3 tabelas falha no meio — como não deixar lixo?"</p>
    <p>tudo entre <code>BEGIN</code> e <code>COMMIT</code> ou acontece ou é desfeito pelo <b>undo log</b></p></div>
  <div class="macete-item"><b><span class="selo">D</span>Durabilidade</b>
    <p class="pergunta">"Caiu a energia depois do 'compra confirmada' — perdeu?"</p>
    <p><b>redo log</b> em disco (fsync) <i>antes</i> de responder o <code>COMMIT</code></p></div>
</div>
```

## Card de exercício
Fecha o módulo com prática. O enunciado vai aqui; a resolução acontece no chat.
```html
<div class="exercise">
  <span class="exercise__tag">Exercício</span>
  <h4>Título curto do desafio</h4>
  <p>Enunciado. Peça pra pessoa tentar antes de revelar a resposta.</p>
</div>
```

## Dica em spoiler (modo Praticar)
Esconde a dica até a pessoa clicar — preserva o esforço produtivo. Usado nas fichas de prática.
```html
<details class="hint">
  <summary>Dica</summary>
  <div class="body">
    <p>A pista vai aqui. Pode dar uma escada: <code>&lt;details&gt;</code> separados pra dica 1, dica 2…</p>
  </div>
</details>
```

## Card de quiz
Perguntas conceituais. Opções com `<ol class="options">` ganham marcadores A, B, C…
```html
<div class="quiz">
  <span class="quiz__tag">Quiz</span>
  <h4>O que acontece se você omitir <code>func main()</code>?</h4>
  <ol class="options">
    <li>Compila e roda normalmente</li>
    <li>Erro de compilação: falta o ponto de entrada</li>
    <li>Roda, mas não imprime nada</li>
  </ol>
</div>
```

> Lembre: a página é material de leitura. A correção de exercícios/quiz e o vai-e-volta
> socrático acontecem **no chat**, não na página (HTML não escuta a resposta).

---

## Cena (ilustração livre)

SVG desenhado por você, no estilo das figuras, quando há uma metáfora boa. Regras do kit:
- `viewBox` obrigatório, largura até ~360 (no celular a figura tem ~300 px úteis e a letra de 11 não pode cair
  abaixo de 9 px; a figura nunca é ampliada, então letra menor que 9 no `viewBox` reprova sempre);
- dentro da figura da cena vai só o `<svg>`; a legenda vai em `data-legenda`, nunca num `<figcaption>`;
- cores só por papel: `var(--r-in)`, `var(--r-proc)`, `var(--r-out)`, `var(--r-dado)`; em zona, título e nota,
  passe a cor por `style="--cor:var(--r-in)"`;
- classes: `rotulo` (15, negrito), `sub` (12), `nota` (11, na `--cor`), `titulo-zona` (11, caixa alta, na
  `--cor`), `mono` (código), `zona` (área com borda da `--cor`), `cartao`, `seta`;
- ícones da figura por `<use href="#ic-<nome>" x y width="22" height="22" style="color:var(--r-in)"/>`; pontas
  `marker-end="url(#ponta)"` ou `url(#ponta-in)`; sombra `filter="url(#sombra)"`. O build injeta só o que você usar;
- todo texto dentro da caixa onde começa (`rect`, `circle`, `ellipse` ou `polygon`; `path` não conta como caixa),
  sem encostar em outro texto: a linha seguinte vai pelo menos 14 px abaixo (rótulo 15 e sub 12).
- passo a passo (opcional): `data-passo="1"`, `"2"`… em cada elemento e `data-passos='["…"]'` na figure, uma frase
  por passo, de 1 a N sem pular número;

```html
<figure data-cena data-legenda="Event loop: garçom, cozinha e balcão" data-passos='["O garçom (a pilha) atende uma chamada por vez.","O que demora vai para a cozinha e o garçom segue.","Pronto, o callback espera no balcão até a pilha esvaziar."]'><svg viewBox="0 0 350 300">
  <rect data-passo="1" x="10" y="10" width="150" height="170" class="zona" style="--cor:var(--r-in)" filter="url(#sombra)"/>
  <text data-passo="1" x="22" y="32" class="titulo-zona" style="--cor:var(--r-in)">PILHA · O GARÇOM</text>
  <rect data-passo="1" x="28" y="50" width="114" height="30" rx="8" class="cartao"/><text data-passo="1" x="85" y="70" text-anchor="middle" class="mono">log()</text>
  <rect data-passo="1" x="28" y="88" width="114" height="30" rx="8" class="cartao"/><text data-passo="1" x="85" y="108" text-anchor="middle" class="mono">main()</text>
  <text data-passo="1" x="22" y="168" class="sub">1 coisa por vez</text>
  <rect data-passo="2" x="180" y="10" width="160" height="170" class="zona" style="--cor:var(--r-dado)" filter="url(#sombra)"/>
  <text data-passo="2" x="192" y="32" class="titulo-zona" style="--cor:var(--r-dado)">COZINHA · LIBUV</text>
  <use data-passo="2" href="#ic-relogio" x="192" y="50" width="22" height="22" style="color:var(--r-dado)"/>
  <text data-passo="2" x="220" y="66" class="mono">setTimeout</text>
  <use data-passo="2" href="#ic-nuvem" x="192" y="90" width="22" height="22" style="color:var(--r-dado)"/>
  <text data-passo="2" x="220" y="106" class="mono">fetch()</text>
  <path data-passo="2" d="M152 70H176" class="seta" marker-end="url(#ponta)"/>
  <rect data-passo="3" x="10" y="210" width="330" height="80" class="zona" style="--cor:var(--r-out)" filter="url(#sombra)"/>
  <text data-passo="3" x="22" y="232" class="titulo-zona" style="--cor:var(--r-out)">BALCÃO · FILA DE CALLBACKS</text>
  <text data-passo="3" x="22" y="270" class="mono">cb timer → cb fetch</text>
  <path data-passo="3" d="M260 182V206" class="seta" marker-end="url(#ponta)"/>
</svg></figure>
```

## Figura (fluxo, memória, camadas e os formatos novos)

Marcador no fragmento; o build troca pelo SVG no estilo livro ilustrado. JSON em aspas simples no atributo (apóstrofo
no texto vira `&#39;`). `legenda` é opcional e vira o `<figcaption>`; `destaque` (o `rotulo` de um item) ganha borda
grossa.

**Passo a passo.** Toda figura ganha "▶ passo a passo" na página: cada nó (fluxo, camadas, linha do tempo, ciclo,
árvore), mensagem (sequência), variável (memória), item na ordem em que entrou (pilha) ou coluna (comparação) é um
passo. `"passos":["…"]` dá a frase de cada um, na ordem; sem ela, a frase é o rótulo e o `sub`. Na impressão e no PDF,
a figura sai inteira.

Cada item é um texto curto ou um objeto:
- `rotulo` (obrigatório, até ~18 caracteres por linha; mais quebra em 2);
- `sub`: uma linha menor embaixo ("chega do navegador");
- `icone`: carta, escudo, codigo, ok, erro, banco, caixa, etiqueta, usuario, servidor, relogio, cadeado, nuvem,
  arquivo, engrenagem, fila, raio, chave, olho, lixo;
- `papel`: entrada, processo, saida ou dado (a cor do item);
- `nota` (só no fluxo): o detalhe ao lado, em até 2 linhas ("sem token? 401").

Fluxo (2 a 6 passos, numerados, de cima para baixo):
```html
<figure data-figura='{"tipo":"fluxo","legenda":"Request até a resposta","destaque":"Middleware","passos":["A request chega pela rota GET /pedidos.","O middleware confere o login antes de tudo.","O controller busca os pedidos.","A resposta volta em JSON."],"nos":[{"rotulo":"Request","sub":"chega do navegador","icone":"carta","papel":"entrada","nota":"GET /pedidos"},{"rotulo":"Middleware","sub":"confere o login","icone":"escudo","papel":"processo","nota":"sem token? 401"},{"rotulo":"Controller","icone":"codigo","papel":"processo"},{"rotulo":"Resposta","sub":"volta em JSON","icone":"ok","papel":"saida"}]}'></figure>
```

Memória (1 a 6 variáveis apontando para 1 a 6 valores; o valor apontado por mais de uma ganha o selo "N referências"):
```html
<figure data-figura='{"tipo":"memoria","legenda":"a e b apontam pro mesmo objeto","variaveis":{"a":"obj1","b":"obj1"},"valores":{"obj1":"{nome: &#39;Ana&#39;}"}}'></figure>
```

Camadas (2 a 7, de cima para baixo):
```html
<figure data-figura='{"tipo":"camadas","legenda":"Camadas da API","destaque":"Service","camadas":[{"rotulo":"Rota","icone":"chave","papel":"entrada"},{"rotulo":"Controller","icone":"codigo","papel":"processo"},{"rotulo":"Service","sub":"regra de negócio","icone":"engrenagem","papel":"processo"},{"rotulo":"Model","icone":"arquivo","papel":"dado"},{"rotulo":"Banco","icone":"banco","papel":"dado"}]}'></figure>
```

Sequência entre atores (2 a 3 atores, 1 a 8 mensagens; `de` e `para` são a posição do ator, a partir de 0;
`volta` desenha a resposta tracejada; o ator mostra só o `rotulo`):
```html
<figure data-figura='{"tipo":"sequencia","legenda":"Login com sessão","atores":[{"rotulo":"Navegador","papel":"entrada"},{"rotulo":"API","papel":"processo"},{"rotulo":"Banco","papel":"dado"}],"mensagens":[{"de":0,"para":1,"rotulo":"POST /login"},{"de":1,"para":2,"rotulo":"busca usuário"},{"de":2,"para":1,"rotulo":"linha","volta":true},{"de":1,"para":0,"rotulo":"cookie","volta":true}]}'></figure>
```

Ciclo (3 a 6 itens no sentido horário; `centro` opcional, até ~10 caracteres):
```html
<figure data-figura='{"tipo":"ciclo","legenda":"Fases do event loop","centro":"o loop","itens":[{"rotulo":"timers","icone":"relogio"},{"rotulo":"I/O","icone":"arquivo"},{"rotulo":"check","icone":"ok"},{"rotulo":"close","icone":"lixo"}]}'></figure>
```

Linha do tempo (2 a 8 marcos; `quando` até 10 caracteres):
```html
<figure data-figura='{"tipo":"linha-do-tempo","legenda":"Como o JavaScript ganhou async","itens":[{"quando":"2009","rotulo":"Callbacks","papel":"entrada"},{"quando":"2015","rotulo":"Promise","sub":"ES2015","papel":"processo"},{"quando":"2017","rotulo":"async/await","sub":"ES2017","papel":"saida"}]}'></figure>
```

Pilha ou fila (1 a 7 itens; o primeiro é o topo na pilha e a frente na fila):
```html
<figure data-figura='{"tipo":"pilha","modo":"pilha","legenda":"Pilha de chamadas","itens":[{"rotulo":"log()","icone":"codigo"},{"rotulo":"soma()","icone":"codigo"},{"rotulo":"main()","icone":"codigo"}]}'></figure>
```

Comparação (2 colunas, 1 a 6 itens cada, com a seta de antes → depois; para 3 ou mais, o bloco "Comparação lado-a-lado"):
```html
<figure data-figura='{"tipo":"comparacao","legenda":"Antes e depois do await","colunas":[{"titulo":"Antes","papel":"entrada","itens":["then encadeado","erro no catch"]},{"titulo":"Depois","papel":"saida","itens":["await em linha","try/catch comum"]}]}'></figure>
```

Árvore (até 3 níveis abaixo da raiz e 12 nós; `filhos` em qualquer item):
```html
<figure data-figura='{"tipo":"arvore","legenda":"Pastas do projeto","raiz":{"rotulo":"src/","icone":"arquivo","filhos":[{"rotulo":"app/","filhos":["main.py","rotas.py"]},{"rotulo":"tests/","filhos":["test_rotas.py"]}]}}'></figure>
```

## Blocos dos modos de retenção (fichas `--kind` novos)

### Flashcard (ficha `--kind flashcards`, em `revisoes/`)
Pergunta no `<summary>`, resposta no flip — a pessoa tenta antes de revelar (esforço
produtivo). Vários cards viram uma grade automaticamente:
```html
<div class="flashcards">
  <details class="flashcard">
    <summary>O que acontece se eu omitir a <code>func main()</code> em um binário Go?</summary>
    <div class="body"><p>Erro de compilação: falta o ponto de entrada.</p></div>
  </details>
  <details class="flashcard">
    <summary>Por que a interface em Go é implícita (sem <code>implements</code>)?</summary>
    <div class="body"><p>Qualquer tipo que tem os métodos satisfaz — o acoplamento é no
      consumidor, não no produtor.</p></div>
  </details>
</div>
```
Cards bons: "o que acontece se…", diferença entre dois conceitos, falsos amigos. 5–10 por módulo.

### Placar + lista de prova (ficha `--kind exame`, em `exames/`)
Placar em destaque + cada item marcado ok/errado (o "porquê" do erro no `<small>`):
```html
<div class="exam-score"><b>4/5</b><span>prova do módulo 1 · fundamentos</span></div>
<ul class="exam-list">
  <li class="ok">Pacotes e importação — acertou</li>
  <li class="miss">Ordem de drop em escopo<small>confundiu LIFO com ordem de declaração</small></li>
  <li class="ok">Slices: fundo vs. capacidade</li>
  <li class="ok">Estruturas e métodos</li>
  <li class="ok">Interfaces implícitas</li>
</ul>
```
Errados também entram em `fracos` via `review.py --action exam --missed …`.

### Glossário (ficha `--kind glossario`, em `glossario/`)
Não tem fragmento: o script lê `<dir>/glossario.json` e gera a página (nome fixo
`glossario.html`, que aparece no Material do painel):
```json
[
  {"termo": "goroutine", "def": "Thread leve gerenciada pelo runtime Go; começa com ~2KB e escala.", "topico": 4},
  {"termo": "channel", "def": "Tubo tipado pra comunicação entre goroutines (CSP).", "topico": 5}
]
```
`termo` + `def` são obrigatórios; `topico` (número) é opcional e vira etiqueta.

### Mapa do módulo (ficha `--kind mapa`, em `mapas/`)
SVG **inline** com 5–12 nós (os conceitos do módulo) e arestas de dependência
("X precisa de Y"). Use os **tokens do tema** nos fills/strokes — assim o mapa segue
light/dark automaticamente:
```html
<svg viewBox="0 0 760 360" xmlns="http://www.w3.org/2000/svg">
  <line x1="120" y1="80" x2="360" y2="80" stroke="var(--line)" stroke-width="2"/>
  <rect x="40" y="50" width="160" height="60" rx="12" fill="var(--tint)" stroke="var(--accent)"/>
  <text x="120" y="85" text-anchor="middle" fill="var(--ink)" font-family="Plus Jakarta Sans" font-size="15" font-weight="600">Pacotes</text>
  <rect x="360" y="50" width="180" height="60" rx="12" fill="var(--accent-wash)" stroke="var(--accent)"/>
  <text x="450" y="85" text-anchor="middle" fill="var(--accent-dk)" font-family="Plus Jakarta Sans" font-size="15" font-weight="700">Goroutines</text>
</svg>
```
Regras: nós do centro pra fora (base → avançado), arestas finas `var(--line)`, nó
destacado com `var(--accent-wash)` + borda `var(--accent)`, `viewBox` larga (≥720 de
largura) — o `min-width` do SVG já vem do CSS (`.map`).
