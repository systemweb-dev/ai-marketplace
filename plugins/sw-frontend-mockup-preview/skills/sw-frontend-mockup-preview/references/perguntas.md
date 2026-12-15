# Perguntas ao usuário

Os pontos de decisão da skill, todos via `AskUserQuestion`.

Vale para todos os pontos de decisão:

- **Escopo ambíguo** — qual componente/tela exatamente, quando o pedido é vago.
- **Sem print e estrutura incerta** — confirmar o layout base / pedir referência.
- **Tokens não detectados** — confirmar onde está o arquivo de tema.
- **Quantas variações e qual tema** (passo 3) — sempre menu.
- **Direção de design** — caminhos divergentes ("mais sóbrio" vs "mais ousado").
- **Escolher a variação vencedora** (passo 6b) — liste as variações como opções.
- **Aplicar no código** (passo 7) — SEMPRE confirmar antes de tocar em qualquer arquivo.

Para perguntas mais abertas (ex.: qual o componente), ofereça as opções mais prováveis e
conte com o campo **"Other"** do `AskUserQuestion` pra resposta livre. Dá pra juntar até 4
perguntas numa só chamada (ex.: variações + tema juntos) pra não perguntar duas vezes.

## Perguntas de leigo (o usuário não é designer)

Opções descrevem **o que a pessoa vê**, nunca a técnica: "letras maiores e mais espaço", não "escala tipográfica".
Sempre com "Other" para a resposta livre. Os modelos abaixo são o ponto de partida; adapte as opções à tela.

**1. Pedido vago ("deixa mais lindo", "melhora", "tá estranho"): o que incomoda?** Antes de gerar de novo.

```json
{"question": "O que mais te incomoda nessa tela?", "header": "Incomoda", "multiSelect": true,
 "options": [
  {"label": "Apertado ou bagunçado", "description": "Muita coisa junta, não dá respiro"},
  {"label": "Sem graça, cara de modelo", "description": "Parece qualquer site, sem personalidade"},
  {"label": "Não sei onde olhar", "description": "Tudo chama atenção igual, o principal se perde"},
  {"label": "Letra ou cor esquisita", "description": "Difícil de ler, ou as cores não combinam"}]}
```

**2. "Mais moderno", "mais bonito", "mais profissional": com que cara?** Compare com o que a pessoa conhece.

```json
{"question": "Quando você diz 'mais moderno', a tela deveria lembrar o quê?", "header": "Cara",
 "options": [
  {"label": "App de banco", "description": "Limpo, calmo, muito espaço em branco"},
  {"label": "App de delivery", "description": "Colorido, animado, fotos e botões grandes"},
  {"label": "Planilha de bolsa", "description": "Sério, cheio de números, cabe muita coisa"},
  {"label": "Site de hotel", "description": "Elegante, letras finas, foto grande"}]}
```

**3. Antes de mexer numa tela que já existe (ou depois da 1 e da 2): quanto mudar?**

```json
{"question": "Quanto você quer mudar?", "header": "Tamanho",
 "options": [
  {"label": "Só uns retoques", "description": "Mesmo jeito, só mais caprichado"},
  {"label": "Trocar o visual", "description": "Mesmas partes no mesmo lugar, com outra cor, letra e estilo"},
  {"label": "Refazer do zero", "description": "Pode mudar tudo, inclusive onde cada coisa fica"}]}
```

Retoque = refino na mesma identidade; trocar o visual = nova direção mantendo a topologia; do zero = nova direção.

**4. No começo, junto com variações e tema: quem usa e onde?**

```json
{"question": "Como essa tela vai ser usada no dia a dia?", "header": "Uso",
 "options": [
  {"label": "No computador, o dia todo", "description": "Quem trabalha nela quer ver muito de uma vez"},
  {"label": "No celular, rapidinho", "description": "Abre, resolve uma coisa e fecha"},
  {"label": "Cliente vendo pela 1ª vez", "description": "Precisa impressionar e explicar sozinha"}]}
```

Computador o dia todo = *operar*, densidade compacta; celular = mobile primeiro, ação principal no alcance do
polegar; cliente = *convencer*. Pule a pergunta quando o pedido já diz (um painel admin é o primeiro caso).

**5. Depois de mostrar as variações: misturar.** As opções saem do mockup, uma por traço que diferencia cada
variação, em palavras visíveis.

```json
{"question": "Do que você mais gostou em cada uma?", "header": "Misturar", "multiSelect": true,
 "options": [
  {"label": "As cores da 1", "description": "Verde de gramado com amarelo"},
  {"label": "O jeito de organizar da 2", "description": "A semana em calendário"},
  {"label": "As letras da 3", "description": "Cara de documento oficial"},
  {"label": "Nada, quero outra coisa", "description": "Descreva no campo Other"}]}
```

**6. Fluxo (login, cadastro, checkout): quais estados ver?** Liste os prováveis do fluxo pedido; o usuário marca.

```json
{"question": "Quais situações do login você quer ver?", "header": "Estados", "multiSelect": true,
 "options": [
  {"label": "Senha ou e-mail errado", "description": "A mensagem de erro e o que a pessoa faz depois"},
  {"label": "Entrou com sucesso", "description": "Para onde vai e o que vê primeiro"},
  {"label": "Conta bloqueada", "description": "Depois de várias tentativas erradas"},
  {"label": "Esqueci a senha", "description": "Pedir o link e criar a senha nova"}]}
```

Sempre entram, sem perguntar, o estado inicial e o "carregando" do botão. Outros comuns: campo vazio, sem internet,
e-mail não confirmado, entrar com Google. Cada estado vira um `data-tela` com `data-nome` ("Senha errada"); o painel
mostra **Ir para a tela** com todos eles, e o caminho real também leva a cada um.
