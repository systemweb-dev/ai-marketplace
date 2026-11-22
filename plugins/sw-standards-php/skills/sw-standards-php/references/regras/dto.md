# Dto

## Regra
Dto é uma `final readonly class` com sufixo `Dto`, em `app/LogicApp/Dto/<mesmo nome da pasta de quem cria>/`
(`Dto/Acme/` para o `Integrations/Acme/`, `Dto/Billing/` para o `Services/Billing/`). Entra em cinco casos, e no
resto o dado anda em array:
1. resposta de fornecedor, que o client devolve;
2. resultado de regra lido em 2 ou mais lugares, com 4 ou mais campos, que o service devolve;
3. resposta da IA, convertida no service que chama o agente;
4. webhook recebido, que o middleware traduz e repassa por `Request::share`;
5. entrada que chega por várias portas (API, script em `bin/`, importação).

Construtor promovido, um parâmetro por linha, vírgula final, opcional por último com `= null`, `{}` na linha do
`)`. Quem cria usa `new` com argumentos nomeados, um por linha. Métodos só respondem sobre os próprios campos: sem
banco, service, chamada externa ou formatação de tela. Sem `toArray()`/`fromArray()` por padrão: fila e cache
montam o próprio payload, só com o necessário (na fila, só ids).

## Por quê
Com array, uma chave errada (`$data['legal_nme']`) vira `null` calado e só aparece em produção. Com Dto, ela
quebra na hora. O formato de fora (fornecedor, IA, webhook) é traduzido num lugar só, e o service não conhece
o JSON de ninguém. Pasta central e sufixo deixam claro, só pelo nome, o que é Dto. O payload de fila
carrega só ids porque o dado envelhece até o job rodar.

## Certo
```php
// app/LogicApp/Dto/Acme/AcmeCompanyDto.php
final readonly class AcmeCompanyDto
{
    public function __construct(
        public string $legalName,
        public bool $active,
        public ?string $email = null,
    ) {}

    public function canInvoice(): bool
    {
        return $this->active && $this->email !== null;
    }
}
```

```php
// app/LogicApp/Integrations/Acme/AcmeClient.php: o client traduz o JSON do fornecedor
public function findCompany(string $cnpj): AcmeCompanyDto
{
    $data = json_decode($this->curl->getRawResponse(), true, 512, JSON_THROW_ON_ERROR);

    return new AcmeCompanyDto(
        legalName: $data['razao_social'],
        active: $data['situacao'] === 'ATIVA',
        email: $data['email'] ?: null,
    );
}
```

```php
// app/LogicApp/Services/Company/CompanyService.php: quem recebe lê as propriedades e os métodos
$company = AcmeClient::instance()->findCompany($cnpj);

if(!$company->canInvoice()){
    return ['error' => 'company_cannot_invoice', 'message' => 'Company cannot invoice', 'status' => 422];
}
```

```php
// resultado de regra lido na API, no PDF e no e-mail
final readonly class InvoiceTotalsDto
{
    public function __construct(
        public int $subtotalInCents,
        public int $discountInCents,
        public int $taxInCents,
        public int $totalInCents,
    ) {}

    public function hasDiscount(): bool
    {
        return $this->discountInCents > 0;
    }
}
```

```php
// fila: payload próprio, só com ids, nunca o Dto inteiro
Queue::send(EQueue::SEND_RECEIPT->queue(), ['id_invoice' => $invoice->id]);
```

Fica em array: a entrada de uma rota só (`Request::share('invoiceData', [...])`), o erro do service e a saída da
API (`Api::returnAttributes`).

## Errado
```php
final class AcmeCompany                       // sem sufixo, sem readonly, fora de Dto/
{
    public function __construct(public string $legalName, public bool $active, public ?string $email = null) {}

    public function toArray(): array { return ['legal_name' => $this->legalName]; }

    public function customer(): Customer
    {
        return Customer::find($this->idCustomer);   // banco dentro do Dto
    }

    public function priceLabel(): string
    {
        return 'R$ ' . number_format($this->totalInCents / 100, 2, ',', '.');   // formatação de tela
    }
}

Queue::send(EQueue::SEND_RECEIPT->queue(), $totals->toArray());   // Dto inteiro na fila
$data = new InvoiceCreateDto($id, $desc, $amount);                // entrada de uma rota só, posicional
```

## Como reconhecer
- Classe em `Dto/` sem o sufixo `Dto`, ou classe `*Dto` fora de `app/LogicApp/Dto/`.
- Classe `*DTO`, `*Data` ou `*Payload` em outra pasta, fazendo papel de Dto.
- Dto que não é `final readonly`, ou construtor com vários parâmetros numa linha.
- Dto com `toArray()`/`fromArray()`, ou com chamada a model, service, `Queue`, `Cache`, `DB` ou cliente HTTP.
- `Queue::send` ou `Cache::set` recebendo `$dto->toArray()` ou o Dto serializado.
- `new <Nome>Dto(` com argumentos posicionais.
- Dto criado para um caso fora dos cinco, como a entrada de uma rota só.
- Service que navega no JSON de fornecedor, IA ou webhook (`$data['data']['object']['id']`), num dos casos 1, 3
  ou 4, sem Dto.

## Como corrigir
1. Mova a classe para `app/LogicApp/Dto/<pasta de quem cria>/`, renomeie com o sufixo `Dto` e torne-a
   `final readonly`.
2. Quebre o construtor em um parâmetro por linha, com o opcional por último e `= null`.
3. Troque a criação posicional por argumentos nomeados.
4. Leve banco, service e formatação para o service ou para o website; no Dto fica só o que lê os próprios
   campos.
5. Apague o `toArray()`/`fromArray()`. A fila recebe um array montado no ponto da publicação, só com ids, e o job
   busca o resto.
6. Dto fora dos cinco casos volta a ser array.
