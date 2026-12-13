# Código mínimo

## Regra
Escreva só o código que o pedido precisa, no jeito da casa. A IA tende a acrescentar estrutura "por garantia"; cada
um destes nove sinais é código a mais, a não ser na exceção do próprio sinal:

1. **Interface, fábrica ou strategy com uma implementação só:** use a classe direto. Exceção: a interface da
   integração, com `instance()` e `fake()` (regra `services-e-integracoes`), e a segunda implementação no mesmo
   trabalho.
2. **Método que só repassa a chamada:** chame o destino. Exceção: a ação do controller que lê `shared()`, chama o
   service e responde, e o método de service que só chama o model, porque o controller não pode chamar o model
   (regra `controller-fino`).
3. **Parâmetro opcional que nenhum chamador passa:** tire o parâmetro.
4. **Constante de classe ou variável para valor usado uma vez e que não muda por ambiente:** o valor no lugar.
   Exceção: valor fixo de coluna vira enum (regra `nomes-e-enums`); chave de `config/Config.php` é decisão de config
   da casa, lida com `sw_config` (regra `seguranca-e-config`), e não entra aqui.
5. **`try/catch` que só relança, ou loga e relança:** tire o bloco. Exceção: o `catch` que faz `DB::roolback()` (a grafia do core) ou
   traduz o erro para o array de erro do service (regra `transacao-e-fila`).
6. **Checar o que a borda já garantiu:** é a regra `ruido-defensivo`; aplique a dela.
7. **Função ou método privado usado uma vez, com poucas linhas:** o código no lugar. Exceção: a função com teste
   próprio em `tests/`. Helper não tem regra de negócio na casa, então "o nome explica a regra" não salva um Helper
   usado uma vez.
8. **Arquivo ou classe nova para poucas linhas, com um usuário só:** junto de quem usa. Exceção: o service por ação
   em `Services/<Domínio>/`, o enum em arquivo próprio, o Dto nos casos da regra `dto` e o middleware de validação
   por rota.
9. **Camada que a casa não tem** (Repository, container de injeção, classe "Manager" ou "Handler" genérica): o jeito
   da casa (middleware, service, model, integração). Repository é proibido pela `services-e-integracoes`.

O que **não tem uso** nenhum é da `sw-dead-code-scan`; aqui é o que existe a mais para o que é usado. Achado que
outra regra já nomeia (o cast da `ruido-defensivo`, o método privado no controller da `controller-fino`) é dela:
não acuse de novo aqui. A pasta `tests/Support/` vem pronta da skill (`assets/tests-support/`) e fica de fora.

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
    private static ?AcmePayments $instance = null;

    public static function instance(): AcmePayments
    {
        return self::$instance ??= new AcmeHttpPayments(sw_config('acme')['api_key']);
    }

    public static function fake(AcmePayments $fake): void
    {
        self::$instance = $fake;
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
  da ação de controller e do método de service que só chama o model.
- Parâmetro com valor padrão que nenhuma chamada do projeto passa.
- `const` de classe lida em um lugar só, com valor que não muda por ambiente e não é valor de coluna.
- `catch` cujo corpo é só `throw $e;`, ou um log seguido de `throw $e;`.
- Método privado ou função de Helper chamado uma vez, com até 5 linhas e sem teste próprio.
- Classe nova de até 10 linhas com um usuário só, que não é service por ação, enum, Dto nem middleware.
- Pasta ou sufixo `Repository`, `Manager`, `Handler` genérico, ou container de injeção.

## Como corrigir
1. Confira a exceção do sinal antes de mexer: estrutura que outra regra da casa exige fica.
2. Leve o código para quem usa: a classe direta no lugar da interface e da fábrica, o valor no lugar da
   constante, o corpo no lugar do método que repassa.
3. Tire o parâmetro opcional e o `try/catch` que só relança.
4. Apague os arquivos que ficaram sem uso pela mudança e rode o `formatar.sh` nos arquivos tocados.
5. Na dúvida entre o sinal e a exceção, não corrija: aponte e pergunte.

Quem usava a fábrica passa a chamar o service direto, sem método no meio:

```php
$receipt = InvoiceNumberService::format($invoice->id) . ": {$invoice->description} - {$amountLabel}";
```
