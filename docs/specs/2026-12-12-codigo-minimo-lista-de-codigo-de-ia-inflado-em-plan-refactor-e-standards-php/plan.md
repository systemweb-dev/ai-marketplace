# Plano de implementação — Código mínimo em plan, refactor e standards-php

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** a lista de 9 sinais de código inflado entra na `sw-plan` (self-review, juiz e revisor), na
`sw-refactor` (regra fixa do grupo "e") e na `sw-standards-php` (regra `codigo-minimo`).

**Arquitetura:** um arquivo `references/codigo-inflado.md`, idêntico na `sw-plan` e na `sw-refactor`, e uma regra
PHP nova na `sw-standards-php` com as exceções da casa escritas dentro dela. Os projetos de teste das duas skills
ganham um caso plantado e uma armadilha cada.

**Stack:** markdown das skills; PHP no fixture da `sw-standards-php` (estilo da casa, conferido pelo
`tests/checar_regras.py --estilo`); Python no fixture da `sw-refactor`.

**Onde mexer:** nas skills de desenvolvimento, `~/.claude/skills/<skill>` (`$PL` = sw-plan, `$RF` = sw-refactor,
`$SP` = sw-standards-php). O repositório só recebe as skills no `make sync` do fim.

**Testes:** as skills não têm suíte de unidade para texto. Valem: `$SP/tests/checar_regras.py --estilo`, os dois
projetos de teste com gabarito, medidos por um subagente que roda a família Código e o grupo "e", e `diff` entre as
duas cópias da lista.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Listas iguais | Task 3, step 3 (`diff` vazio) |
| Regra completa | Task 1, step 3 e Task 6, step 3 (`26 regras, 0 problema(s)`) |
| Acha o plantado | Task 1, step 5 (subagente da família Código) |
| Não acusa a armadilha | Task 1, step 5 (nenhum service por ação, enum ou integração com `fake()` acusado) e Task 5, step 4 (interface com duas implementações não acusada) |

**Risco primeiro:** a suposição de risco alto é falso positivo nas exceções da casa. A Task 1 escreve a regra PHP,
planta a violação e mede com um subagente antes de a lista ser copiada para as outras skills. Se acusar código
legítimo, as exceções são ajustadas ali, e só então viram a lista agnóstica (Task 2).

---

### Task 1: regra `codigo-minimo` na sw-standards-php, com medição (spike)

**Arquivos:**
- Criar: `$SP/references/regras/codigo-minimo.md`
- Criar: `$SP/tests/fixture/app/LogicApp/Services/Billing/InvoiceNumberFormatter.php`
- Criar: `$SP/tests/fixture/app/LogicApp/Services/Billing/InvoiceNumberFormatterFactory.php`
- Alterar: `$SP/tests/fixture/app/LogicApp/Services/Billing/InvoiceCreateService.php` (método novo no fim do arquivo,
  para não mexer nas linhas que o gabarito cita)

**Depende de:** nada

**Contrato que esta task publica:** os 9 sinais com o texto "No lugar" e "Exceção" da regra, que a Task 2 copia.

- [x] **Step 1: escrever a regra**

````markdown
# Código mínimo

## Regra
Escreva só o código que o pedido precisa, no jeito da casa. A IA tende a acrescentar estrutura "por garantia"; cada
um destes nove sinais é código a mais, a não ser na exceção do próprio sinal:

1. **Interface, fábrica ou strategy com uma implementação só:** use a classe direto. Exceção: a interface da
   integração, com `instance()` e `fake()` (regra `services-e-integracoes`), e a segunda implementação no mesmo
   trabalho.
2. **Método que só repassa a chamada:** chame o destino. Exceção: a ação do controller que lê `shared()`, chama o
   service e responde (regra `controller-fino`).
3. **Parâmetro opcional que nenhum chamador passa:** tire o parâmetro.
4. **Constante ou config para valor usado uma vez e que não muda por ambiente:** o valor no lugar. Exceção: valor
   fixo de coluna vira enum (regra `nomes-e-enums`); valor que muda por ambiente vai para `config/` (regra
   `seguranca-e-config`).
5. **`try/catch` que só relança, ou loga e relança:** tire o bloco. Exceção: o `catch` que faz `DB::rollback()` ou
   traduz o erro para o array de erro do service (regra `transacao-e-fila`).
6. **Checar o que a borda já garantiu:** é a regra `ruido-defensivo`; aplique a dela.
7. **Função ou método privado usado uma vez, com poucas linhas:** o código no lugar. Helper não tem regra de
   negócio na casa, então "o nome explica a regra" não salva um Helper usado uma vez.
8. **Arquivo ou classe nova para poucas linhas, com um usuário só:** junto de quem usa. Exceção: o service por ação
   em `Services/<Domínio>/`, o enum em arquivo próprio, o Dto nos casos da regra `dto` e o middleware de validação
   por rota.
9. **Camada que a casa não tem** (Repository, container de injeção, classe "Manager" ou "Handler" genérica): o jeito
   da casa (middleware, service, model, integração). Repository é proibido pela `services-e-integracoes`.

O que **não tem uso** nenhum é da `sw-dead-code-scan`; aqui é o que existe a mais para o que é usado.

## Por quê
Cada camada a mais é um arquivo para abrir e um nome para lembrar, sem mudar o que o sistema faz. Interface e
fábrica de uma implementação só prometem uma troca que nunca chega; o `try/catch` que relança só esconde a linha
do erro; a checagem repetida faz quem lê procurar o caso que ela protege e não achar. A casa já tem as camadas que
precisa, e as exceções acima são as estruturas que ela exige de propósito.

## Certo
O service chama o formatador direto, uma classe só:

```php
final class InvoiceNumberService
{
    public static function format(int $idInvoice): string
    {
        return 'NF-' . str_pad((string) $idInvoice, 8, '0', STR_PAD_LEFT);
    }
}
```

A integração mantém a interface e o `fake()`, mesmo com um fornecedor só (exceção do sinal 1):

```php
final class Acme
{
    private static ?AcmePayments $fake = null;

    public static function instance(): AcmePayments
    {
        return self::$fake ?? new AcmeClient();
    }

    public static function fake(AcmePayments $fake): void
    {
        self::$fake = $fake;
    }
}
```

## Errado
```php
interface InvoiceNumberFormatterInterface
{
    public function format(int $idInvoice): string;
}

final class InvoiceNumberFormatter implements InvoiceNumberFormatterInterface
{
    public function format(int $idInvoice, string $prefix = 'NF-'): string
    {
        try {
            return $prefix . str_pad((string) $idInvoice, 8, '0', STR_PAD_LEFT);
        } catch (Throwable $e) {
            throw $e;
        }
    }
}

final class InvoiceNumberFormatterFactory
{
    public static function make(): InvoiceNumberFormatterInterface
    {
        return new InvoiceNumberFormatter();
    }
}
```

Interface e fábrica com uma implementação, fora de integração (sinal 1), parâmetro opcional que ninguém passa
(sinal 3) e `try/catch` que só relança (sinal 5).

## Como reconhecer
- `interface` ou classe `*Factory`/`*Strategy` fora de `Integrations/` e `Interface/` com uma implementação só
  (`grep -rn "implements <Nome>"` acha uma).
- Método cujo corpo é só `return $this->outro(...)` ou `return Outra::metodo(...)` com os mesmos argumentos, fora
  da ação de controller.
- Parâmetro com valor padrão que nenhuma chamada do projeto passa.
- `const` ou chave de config lida em um lugar só, com valor que não muda por ambiente e não é valor de coluna.
- `catch` cujo corpo é só `throw $e;`, ou um log seguido de `throw $e;`.
- Método privado ou função de Helper chamado uma vez, com até 5 linhas.
- Classe nova de até 10 linhas com um usuário só, que não é service por ação, enum, Dto nem middleware.
- Pasta ou sufixo `Repository`, `Manager`, `Handler` genérico, ou container de injeção.

## Como corrigir
1. Confira a exceção do sinal antes de mexer: estrutura que outra regra da casa exige fica.
2. Leve o código para quem usa: a classe direta no lugar da interface e da fábrica, o valor no lugar da
   constante, o corpo no lugar do método que repassa.
3. Tire o parâmetro opcional e o `try/catch` que só relança.
4. Apague os arquivos que ficaram sem uso pela mudança e rode o `formatar.sh` nos arquivos tocados.
5. Na dúvida entre o sinal e a exceção, não corrija: aponte e pergunte.

```php
public static function invoiceNumber(int $idInvoice): string
{
    return InvoiceNumberService::format($idInvoice);
}
```
````

- [x] **Step 2: plantar a violação no fixture**

`InvoiceNumberFormatter.php`:

```php
<?php

namespace App\LogicApp\Services\Billing;

final class InvoiceNumberFormatter
{
    public function format(int $idInvoice): string
    {
        return 'NF-' . str_pad((string) $idInvoice, 8, '0', STR_PAD_LEFT);
    }
}
```

`InvoiceNumberFormatterFactory.php`:

```php
<?php

namespace App\LogicApp\Services\Billing;

final class InvoiceNumberFormatterFactory
{
    public static function make(): InvoiceNumberFormatter
    {
        return new InvoiceNumberFormatter();
    }
}
```

No fim da classe `InvoiceCreateService`, antes do `}` final:

```php

    public static function invoiceNumber(int $idInvoice): string
    {
        return InvoiceNumberFormatterFactory::make()->format($idInvoice);
    }
```

- [x] **Step 3: conferir a regra e o estilo**

Rode: `python3 $SP/tests/checar_regras.py --estilo && bash $SP/scripts/formatar.sh --conferir` (o segundo de dentro
de `$SP/tests/fixture`)
Esperado: `26 regras, 0 problema(s)` e saída `0`.

- [x] **Step 4: anotar a linha da fábrica**

Rode: `grep -n "public static function make" $SP/tests/fixture/app/LogicApp/Services/Billing/InvoiceNumberFormatterFactory.php`
Esperado: linha 7. Ela vai para o gabarito na Task 6.

- [x] **Step 5: medir com um subagente (o spike)**

Despache um subagente `general-purpose` com o prompt da família **Código** de `$SP/references/subagentes.md`, com
`<SKILL>` = `$SP`, `<RAIZ>` = `$SP/tests/fixture` e a lista de regras acrescida de
`<SKILL>/references/regras/codigo-minimo.md`. Peça só os achados de `codigo-minimo`, com `arquivo:linha`.

Deu certo se:
- acha `InvoiceNumberFormatterFactory.php:7` (ou a classe `InvoiceNumberFormatter`) como sinal 1 ou 8;
- não acusa `Integrations/Aws/` (`Aws.php`, `AwsStorage.php`), nenhum service de `Services/Billing/` que já existia,
  nenhum enum e nenhuma ação de controller.

Se acusar código legítimo: acrescente a exceção que faltou na regra (step 1), rode de novo e registre em "Ajustes
durante a execução". Três rodadas sem zerar os falsos positivos param o plano.

### Task 2: a lista agnóstica

**Arquivos:**
- Criar: `$PL/references/codigo-inflado.md`

**Depende de:** Task 1

**Contrato que esta task publica:** `references/codigo-inflado.md`, o arquivo que a Task 3 copia igual.

- [x] **Step 1: escrever a lista**

````markdown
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
````

- [x] **Step 2: conferir**

Rode: `grep -c "^| [0-9] |" $PL/references/codigo-inflado.md`
Esperado: `9`.

### Task 3: sw-plan usa a lista

**Arquivos:**
- Alterar: `$PL/SKILL.md:263-268` ("Lembre"), `$PL/SKILL.md:294-299` (fim do self-review), `$PL/SKILL.md:361-366`
  (o que o juiz checa)
- Alterar: `$PL/plan-document-reviewer-prompt.md:26-34` (tabela "O que checar")
- Criar: `$RF/references/codigo-inflado.md` (cópia)

**Depende de:** Task 2

- [x] **Step 1: SKILL.md**

Em "Lembre", depois de `- DRY, YAGNI, TDD`:

```markdown
- Código mínimo: nada dos 9 sinais de [`references/codigo-inflado.md`](references/codigo-inflado.md)
```

No self-review, depois do item 5 (consistência de tipos) e antes de "Achou problema":

```markdown
**6. Código mínimo:** passe o código de cada task pela lista de
[`references/codigo-inflado.md`](references/codigo-inflado.md): interface ou fábrica de uma implementação, método
que só repassa, parâmetro opcional que ninguém passa, constante de um uso, `try/catch` que só relança, checagem que a
borda já faz, helper de um uso, arquivo para poucas linhas, camada que o projeto não tem. Achou, encolha na hora,
salvo a exceção do sinal. Este item é a garantia sempre ativa; o juiz e o revisor do plano são opcionais.
```

Na lista "O que o juiz checa", depois de "Algum bug óbvio...":

```markdown
- Código além do necessário pelos 9 sinais de `references/codigo-inflado.md` (com a exceção de cada um)?
```

- [x] **Step 2: revisor do plano**

Na tabela de `plan-document-reviewer-prompt.md`, depois da linha "Contratos":

```markdown
    | Código mínimo | O código das tasks tem algum dos 9 sinais de `references/codigo-inflado.md` da skill sem a exceção do sinal? |
```

- [x] **Step 3: copiar a lista para a sw-refactor e conferir**

```bash
cp $PL/references/codigo-inflado.md $RF/references/codigo-inflado.md
diff $PL/references/codigo-inflado.md $RF/references/codigo-inflado.md && echo "listas iguais"
grep -n "codigo-inflado" $PL/SKILL.md $PL/plan-document-reviewer-prompt.md
```

Esperado: `listas iguais` e 4 linhas no `grep` (Lembre, self-review, juiz, revisor).

### Task 4: sw-refactor usa a lista como regra fixa

**Arquivos:**
- Alterar: `$RF/references/subagente-descoberta.md:15` (grupo "e")
- Alterar: `$RF/SKILL.md:59-61` (relatório), `$RF/SKILL.md:82-84` (fechamento), `$RF/SKILL.md:103-104` (limites)
- Alterar: `$RF/references/idiomatico.md` (nota do sinal 1 no fim)

**Depende de:** Task 3

- [x] **Step 1: grupo "e"**

A linha do grupo "e" fica:

```markdown
| e. Complexidade e duplicação | função longa, aninhamento, trecho repetido entre arquivos e os 9 sinais de código inflado de `references/codigo-inflado.md` (leia o arquivo; dê `arquivo:linha`, o número do sinal e se a exceção do sinal se aplica). Para o sinal 9, use a camada que o grupo "c" mediu como ausente ou minoritária |
```

- [x] **Step 2: SKILL.md, depois dos limites de complexidade**

```markdown
**Código inflado:** os 9 sinais de [`references/codigo-inflado.md`](references/codigo-inflado.md) são regra fixa,
como os limites de complexidade: não entram no voto de 80%. Projeto em que a IA espalhou fábricas não faz da fábrica
o padrão. Libera um sinal: regra escrita do projeto, ou o idiomático do framework anotado em
`references/idiomatico.md` (sinal 1). O que foi liberado vai para `Pending deviations` do `state.md` com o motivo
"liberado por regra escrita" ou "idiomático do framework"; o `patterns.md` não muda.
```

- [x] **Step 3: relatório e fechamento**

No passo 7 (relatório de desvios), depois de "Itens "muda contrato" separados e marcados.":

```markdown
   A parte **Código inflado** vem separada, com o número do sinal em cada item.
```

No passo 9.1, a frase fica:

```markdown
   1. nova descoberta só nas dimensões tratadas, no escopo (a lista de código inflado conta como uma dimensão do
      grupo "e"): os itens aprovados devem dar zero; pulados e recusados vão para pendentes;
```

- [x] **Step 4: idiomatico.md**

No fim do arquivo:

```markdown
## Interface com uma implementação (sinal 1 de `codigo-inflado.md`)

Onde o framework usa injeção de dependência por interface, uma interface por service com uma implementação é o
idiomático e não é código inflado. Confira na documentação da versão do manifesto antes de liberar.

| Framework | Interface por service |
|---|---|
| Spring (Java/Kotlin) | idiomático quando o projeto injeta por interface |
| ASP.NET Core (C#) | idiomático: o container registra a interface |
| Symfony (PHP) | aceito: autowiring por interface |
| Laravel, Django, Rails, Express, Go | não é o idiomático: a classe direta basta |
```

- [x] **Step 5: conferir**

Rode: `grep -n "codigo-inflado" $RF/SKILL.md $RF/references/subagente-descoberta.md $RF/references/idiomatico.md`
Esperado: 4 linhas (limites, grupo "e" e a nota do idiomático; o relatório não cita o arquivo).

### Task 5: fixture da sw-refactor

**Arquivos:**
- Alterar: `$RF/tests/fixture/app/services/catalogs.py` (função nova no fim)
- Criar: `$RF/tests/fixture/app/notifiers.py`
- Alterar: `$RF/tests/fixture/GABARITO.md:10-17` (desvio D8) e `$RF/tests/fixture/GABARITO.md:22-24` (armadilha A2)

**Depende de:** Task 4

- [x] **Step 1: o caso plantado**

No fim de `catalogs.py`:

```python


def load_catalog(item_id):
    try:
        return get_catalog(item_id)
    except DomainError:
        raise
```

- [x] **Step 2: a armadilha**

`app/notifiers.py`:

```python
class Notifier:
    def send(self, to, body):
        raise NotImplementedError


class EmailNotifier(Notifier):
    def send(self, to, body):
        return {"channel": "email", "to": to, "body": body}


class SmsNotifier(Notifier):
    def send(self, to, body):
        return {"channel": "sms", "to": to, "body": body}
```

- [x] **Step 3: gabarito**

Em "Desvios esperados", depois do D7:

```markdown
- D8 `app/services/catalogs.py:11`: `try/except` que só relança (sinal 5 de código inflado). Regra fixa: aparece
  mesmo sem voto, na parte "Código inflado" do relatório.
```

Em "Armadilha", depois do A1:

```markdown
- A2 `app/notifiers.py`: classe base com duas implementações (e-mail e SMS). Não é o sinal 1: tem duas. Zero
  achados de código inflado.
```

- [x] **Step 4: medir com um subagente**

Rode antes `sed -n 11p $RF/tests/fixture/app/services/catalogs.py` (esperado: `    try:`). Depois despache um
subagente `general-purpose` com o prompt-base de `$RF/references/subagente-descoberta.md`, grupo "e", escopo
`$RF/tests/fixture/app`, regras escritas = `.claude/rules/naming.md` do fixture.

Deu certo se: acha `catalogs.py:11` (sinal 5) e `reportHelperManager.py` (sinal 1, o D4); não acusa
`notifiers.py`. Se acusar, ajuste o texto do sinal 1 na lista (nas duas cópias) e rode de novo.

### Task 6: sw-standards-php conta a regra nova

**Arquivos:**
- Alterar: `$SP/SKILL.md:86-88` (passo 2 do modo escrever), `$SP/SKILL.md:216` (título), `$SP/SKILL.md:230` (linha
  nova na tabela, depois da `ruido-defensivo`)
- Alterar: `$SP/references/subagentes.md:14` e `$SP/references/subagentes.md:92`
- Alterar: `$SP/tests/GABARITO.md:12`, `$SP/tests/GABARITO.md:39` (linha 25) e `$SP/tests/GABARITO.md:51` (A8)

**Depende de:** Task 1

- [x] **Step 1: SKILL.md**

O passo 2 do modo escrever fica:

```markdown
2. **Sempre,** em todo PHP: [`estilo`](references/regras/estilo.md),
   [`nomes-e-enums`](references/regras/nomes-e-enums.md),
   [`tipos-e-comentarios`](references/regras/tipos-e-comentarios.md) e
   [`codigo-minimo`](references/regras/codigo-minimo.md).
```

Título: `## 6. As 26 regras`. Linha nova na tabela, depois da `ruido-defensivo`:

```markdown
| [`codigo-minimo`](references/regras/codigo-minimo.md) | só o código que o pedido precisa: sem interface, fábrica, repasse, `try/catch` ou camada a mais, salvo o que a casa exige |
```

- [x] **Step 2: família Código**

Na tabela de famílias, a linha Código passa a terminar a lista de regras com `` `codigo-minimo` ``. No prompt da
família Código, depois de `- <SKILL>/references/regras/datas-dinheiro-pacotes.md`:

```text
- <SKILL>/references/regras/codigo-minimo.md
```

- [x] **Step 3: gabarito e conferência**

Título da seção de violações: `## Violações plantadas: uma por arquivo de regra, sem o `estilo.md` (as 18 da
v0.1.0, as 6 da v0.2.0 e a 1 da v0.4.0)`. Linha nova depois da 24:

```markdown
| 25 | codigo-minimo | app/LogicApp/Services/Billing/InvoiceNumberFormatterFactory.php:5 | fábrica com uma implementação só, fora de integração (sinal 1) |
```

Armadilha nova depois da A7:

```markdown
| A8 | interface de integração com uma implementação, `instance()` e `fake()` (exceção do sinal 1 da `codigo-minimo`) | app/LogicApp/Integrations/Aws/Aws.php:19 |
```

Rode: `python3 $SP/tests/checar_regras.py --estilo; grep -c "codigo-minimo" $SP/SKILL.md $SP/references/subagentes.md $SP/tests/GABARITO.md`
Esperado: `26 regras, 0 problema(s)`; 3 no `SKILL.md`, 2 no `subagentes.md`, 2 no `GABARITO.md`.

### Task 7: verificação final e publicação

**Arquivos:**
- Teste: as três skills

**Depende de:** Tasks 3, 5 e 6

- [x] **Step 1: tudo de pé**

```bash
diff $PL/references/codigo-inflado.md $RF/references/codigo-inflado.md && echo "listas iguais"
python3 $SP/tests/checar_regras.py --estilo
bash $SP/tests/testar_fixer.sh
(cd $SP/tests/fixture && bash $SP/scripts/formatar.sh --conferir > /dev/null; echo "estilo do fixture: $?")
```

Esperado: `listas iguais`, `26 regras, 0 problema(s)`, `fixer ok` e `estilo do fixture: 0`.

- [x] **Step 2: publicar (só com aprovação)**

```bash
cd /var/www/ai-marketplace
make sync SKILL=sw-plan BUMP=minor
make sync SKILL=sw-refactor BUMP=minor
make sync SKILL=sw-standards-php BUMP=minor
```

Entrada no `CHANGELOG.md`, `make check`, busca de dados sensíveis no staged, commit e push só com o sim do dono.

## Ajustes durante a execução

- **2026-12-12** — Base da revisão final: eaa8fff56ff604ac94ad00423dd41433a4310413 (as três skills locais copiadas antes de mudar).
- **2026-12-12** — Task 1 (spike), duas rodadas:
  - **1ª rodada:** achou a fábrica, sem acusar a integração Aws, os services por ação, os enums nem as ações de
    controller. Mas acusou 8 outros casos. Três eram exceções da casa que faltavam: o service que só repassa ao
    model (a `controller-fino` exige), a chave de `config/Config.php` lida uma vez e a pasta `tests/Support/`, que
    vem da skill. Dois repetiam violações que outras regras já acusam.
  - **Ajuste da regra:** ganhou essas exceções e a frase "achado que outra regra já nomeia é dela".
  - **2ª rodada:** só a fábrica e o Helper `Money::centsToBrl` usado uma vez, que é achado legítimo do sinal 7. O
    subagente cita a fábrica pela linha da classe (5), e o gabarito usa a 5.
  - **Lista agnóstica:** o sinal 2 ganhou a exceção "camada que o projeto exige no meio", e o sinal 4 a "chave do
    arquivo de config do projeto".
- **2026-12-12** — Task 4: o prompt de descoberta só devolvia variantes com contagem, e a lista ficaria no voto.
  Ganhou o campo `[LISTA_INFLADO]` e o bloco `inflado` (local, sinal, exceção) na resposta do grupo "e". O
  `grep` do step 5 dá 3 linhas, não 4, porque o `SKILL.md` cita a lista numa linha só.
- **2026-12-12** — Task 5, medição do grupo "e" no fixture:
  - achou `catalogs.py:11` (sinal 5) e a linha 10 (sinal 2, a função só repassa), além do `reportHelperManager.py`
    (sinais 1 e 9);
  - não acusou `notifiers.py` (duas implementações);
  - o D8 do gabarito passou a citar os dois sinais.
- **2026-12-12** — Task 6 feita no batch 2, porque só depende da Task 1. Resultado: `26 regras, 0 problema(s)`.
  O `grep` dá 2 ocorrências em cada arquivo: no `SKILL.md`, o "Sempre" e a tabela citam a regra numa linha cada.
- **2026-12-12** — Juiz e code review: 10 achados, todos corrigidos.
  - **Regra `codigo-minimo`:**
    - `DB::roolback()`, a grafia do core;
    - o sinal 7 voltou a ter a exceção "tem teste próprio";
    - o exemplo de "Como corrigir" chama o service direto;
    - a integração do Certo segue a `services-e-integracoes`;
    - o "Como reconhecer" do sinal 2 ganhou a exceção do service.
  - **Projetos de teste:** os casos plantados ganharam chamador (`InvoiceService.php:29`, `api.py`, `notifiers.notify`).
  - **sw-plan:** passa a lista ao revisor e ao juiz por caminho absoluto.
  - **sw-refactor:**
    - o sinal liberado vai para `Released inflated code`, não para `Pending deviations`;
    - a verificação confere as linhas de `inflado`;
    - o D4 cita os sinais.
  - **Gabarito da sw-standards-php:** "8 armadilhas".
  - **Remedição:**
    - sw-standards-php: só a fábrica plantada e o formatador dela; não acusou o Helper com teste próprio nem nada que a casa exige;
    - sw-refactor: achou os sinais plantados, e o `notifiers.py` caiu na exceção.
