# E-mail, IA e arquivos

## Regra
**E-mail sempre por job.** Nunca sai dentro da requisição. O service publica na fila depois do commit, só com ids.
O job estende o `TemplateLoad` do esqueleto do projeto (`jobs/TemplateEmail/TemplateLoad.php`, não é do core), o
template Twig fica em `jobs/TemplateEmail/template/`, e o teste usa o envio falso. O pacote de envio é o da config
do projeto (SendGrid por padrão).

**IA pelo `SysWeb\Ai\Agent` do core, sempre.** Uma classe por tarefa em `app/LogicApp/Ai/Agents/<Domínio>/`, com
o prompt em `instructions()` e o formato em `schema()` quando a saída é estruturada. O timeout fica no config
(`sw_config('ai')['timeout']`). O service que chama o agente converte a resposta num Dto (regra `dto`) e tem
`fake()` para o teste. O agente nunca lê nem grava no banco. Nada de stack de IA própria no projeto.

**Arquivos: depende da aplicação.** A skill pergunta como o projeto entrega documento privado e grava no
`docs/sw-standards/config.md`. Ela sugere, sem obrigar:
- bucket privado com criptografia, e o documento sai pela API depois do escopo, ou por URL assinada curta;
- dompdf sem recurso remoto e com chroot;
- limpeza dos temporários.

URL pública de documento privado (`ObjectURL`, `public-read`) é apontada como risco no relatório.

## Por quê
SMTP ou API de e-mail lenta ou fora do ar não pode derrubar nem atrasar a resposta, e o job tenta de novo sem o
usuário esperar. Um agente por tarefa deixa o prompt versionado e testável, e o Agent do core dá timeout, schema e
fake iguais em todo projeto. Agente com banco mistura regra com prompt.

## Certo
```php
// service: publica depois do commit
DB::commit();
Queue::send(EQueue::SEND_WELCOME_EMAIL->queue(), ['id_customer' => $customer->id]);
```

```php
// jobs/SendWelcomeEmailJob.php
final class SendWelcomeEmailJob extends TemplateLoad implements IJobs
{
    public function __construct(public string $topic) {}

    public function handle($message): void
    {
        try{
            $data = json_decode($message->body, true, 512, JSON_THROW_ON_ERROR);
            $welcome = CustomerWelcomeEmailService::data($data['id_customer']);

            if(isset($welcome['error'])){
                $message->nack();

                return;
            }

            $this->send($welcome['email'], 'Bem-vindo', 'welcome.twig', ['name' => $welcome['name']]);
            $message->ack();
        }catch(Throwable $exception){
            DiscordLogger::setTitle('Job send-welcome-email failed');
            DiscordLogger::send("{$this->topic}: {$exception->getMessage()}", ELogger::ERROR);
            $message->nack();
        }
    }
}
```

O job segue o molde de `jobs-e-scheduler.md`: `try/catch`, `ack` ou `nack` em todo caminho e nenhuma busca no
banco. Quem busca o cliente é o service (`CustomerWelcomeEmailService::data` devolve `email` e `name`, ou o array
de erro); o job só envia, porque o `send` é do `TemplateLoad`.

```php
// app/LogicApp/Ai/Agents/Billing/InvoiceReaderAgent.php
final class InvoiceReaderAgent extends Agent
{
    public function instructions(): string
    {
        return 'Leia o texto da nota fiscal e devolva número, valor em centavos e data de emissão.';
    }

    public function schema(): array
    {
        return [
            'number' => ['type' => 'string', 'required' => true],
            'amount_in_cents' => ['type' => 'integer', 'required' => true],
            'issued_at' => ['type' => 'string', 'required' => true],
        ];
    }
}
```

```php
// app/LogicApp/Services/Billing/InvoiceReaderService.php: converte a resposta num Dto
public static function read(string $pdfText): InvoiceReadingDto
{
    $raw = (new InvoiceReaderAgent())->prompt($pdfText)->toArray();

    return new InvoiceReadingDto(
        number: $raw['number'],
        amountInCents: $raw['amount_in_cents'],
        issuedAt: CarbonImmutable::parse($raw['issued_at']),
    );
}
```

## Errado
```php
// e-mail na requisição
$customer->insert();
$sendGrid = new \SendGrid(sw_config('sendgrid')['key']);
$sendGrid->send($mail);

// IA própria, com prompt no service e banco no agente
$curl->post('https://api.openai.com/v1/chat/completions', ['messages' => [['role' => 'user', 'content' => "Leia: {$text}"]]]);

final class InvoiceReaderAgent extends Agent
{
    public function instructions(): string
    {
        $company = Company::find($this->idCompany);   // banco no agente

        return "Leia a nota da empresa {$company->name}";
    }
}

// documento privado com URL pública
return ['url' => $s3->getObjectUrl($bucket, "receipts/{$id}.pdf")];
```

## Como reconhecer
- `new \SendGrid`, `PHPMailer`, `mail(` ou o cliente de e-mail chamados fora de um job.
- Job de e-mail que não estende `TemplateLoad`, ou template de e-mail fora de `jobs/TemplateEmail/template/`.
- Chamada HTTP direta a provedor de IA (`openai`, `anthropic`, `generativelanguage`), ou SDK de IA no
  `composer.json` fora do core.
- Classe de agente fora de `Ai/Agents/<Domínio>/`, sem estender `SysWeb\Ai\Agent`, ou com model, `DB` ou service
  dentro.
- Prompt montado no service em vez de `instructions()`.
- Timeout de IA fixo no código em vez do config.
- `getObjectUrl`, `ObjectURL` ou ACL `public-read` em documento privado: risco no relatório, segundo o
  `config.md`.

## Como corrigir
1. Troque o envio direto por `Queue::send` depois do commit, com o id, e crie o job que estende `TemplateLoad`.
2. Mova o template para `jobs/TemplateEmail/template/`.
3. Crie o agente em `Ai/Agents/<Domínio>/` estendendo `SysWeb\Ai\Agent`, com o prompt em `instructions()` e o
   formato em `schema()`.
4. O que o agente buscava no banco vai como entrada, montada pelo service.
5. O service que chama o agente devolve um Dto e ganha `fake()`.
6. Para arquivo privado, siga a resposta do `config.md`.
