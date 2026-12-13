# Código inflado: o que a IA escreve a mais

> Cópia idêntica em `sw-plan` e `sw-refactor`. Mudou aqui, mude a outra.

Nove sinais de código a mais. Cada um tem o que fica no lugar e a exceção que o torna legítimo. Regra escrita do
projeto que pede o padrão vence a lista. O que **não tem uso** nenhum é da `sw-dead-code-scan`; aqui é o que existe
a mais para o que é usado. Comentário de IA também é da `sw-dead-code-scan`.

| # | Sinal | No lugar | Exceção (não é inflado) |
|---|---|---|---|
| 1 | interface, fábrica ou strategy com uma implementação | a classe direta | troca em teste (fake), contrato de pacote público, a 2ª implementação no mesmo trabalho, o idiomático do framework pede (injeção de dependência em Spring, .NET, Symfony) |
| 2 | função ou método que só repassa a chamada | chamar o destino | cumpre contrato do framework ou de interface, ou é a camada que o projeto exige no meio (o controller não pode chamar o model, então o service repassa) |
| 3 | parâmetro opcional que nenhum chamador passa | tirar o parâmetro | API pública de pacote |
| 4 | constante ou variável para valor usado uma vez e que não muda por ambiente | o valor no lugar | varia por ambiente, é segredo, é chave do arquivo de config do projeto, ou é valor fixo de domínio que o projeto guarda em enum |
| 5 | try/catch que só relança, ou loga e relança | tirar o bloco | traduz o erro para o domínio, faz rollback ou libera recurso |
| 6 | checar o que a borda já garantiu | confiar no tipo | dado de fora, sem validação |
| 7 | helper ou função privada usada uma vez, com poucas linhas | o código no lugar | o nome explica regra de negócio, ou tem teste próprio |
| 8 | arquivo ou classe nova para poucas linhas, com um usuário só | junto de quem usa | a convenção do projeto ou do framework pede (um handler por rota, um enum por arquivo) |
| 9 | camada que o projeto não tem (Repository, DTO, container de injeção) | o jeito do projeto | regra escrita do projeto pede a camada |

## Exemplos

```text
# 1 — fábrica de uma implementação
antes:  formatter = InvoiceFormatterFactory.make(); formatter.format(id)
depois: InvoiceFormatter.format(id)

# 2 — repasse
antes:  def total(items): return calculate_total(items)
depois: chamar calculate_total(items) direto

# 3 — opcional que ninguém passa
antes:  def send(to, body, retries=3)      # nenhum chamador passa retries
depois: def send(to, body)

# 4 — constante de um uso
antes:  ROUND_DIGITS = 2 ... round(value, ROUND_DIGITS)
depois: round(value, 2)

# 5 — catch que relança
antes:  try: save(order) except Error as e: raise e
depois: save(order)

# 6 — checagem repetida
antes:  validate(payload) ... if payload.id is None: raise ...
depois: a validação da borda já garante o id

# 7 — helper de um uso
antes:  def is_paid(o): return o.status == "paid"   # chamado uma vez
depois: if order.status == "paid": ...

# 8 — arquivo para três linhas
antes:  utils/money_rounding.py com uma função, usada em um lugar
depois: a função junto de quem usa

# 9 — camada que o projeto não tem
antes:  OrderRepository.find(id) num projeto que busca pelo model
depois: Order.find(id)
```

## Como usar

- **Antes de entregar código** (plano, task, correção): passe cada bloco pela tabela e encolha na hora.
- **Ao auditar código existente:** cada achado leva `arquivo:linha`, o número do sinal e a exceção conferida. Na
  dúvida entre o sinal e a exceção, aponte e pergunte; não corrija.
