# Banco no model

## Regra
Fora do model ninguém monta query: nada de `DB::`, `Model::where(...)` ou SQL em controller, middleware, service,
job ou helper. Todo filtro é um método estático com nome no model, com tipo de retorno: `findBy{Campo}()` (um ou
`null`), `listBy{Filtro}()` (lista), `countBy…()`, `existsBy…()` e verbo para ação em lote (`markAsPaid()`).
Dentro do model, o builder vem primeiro; `DB::query` só quando o builder não dá conta, com placeholder nomeado e
um comentário do motivo. Escrita pelo ORM: `find`, alterar e `save()`; `new` e `insert()`; `remove()` (só em tabela sem soft delete). O service
pode `find`, `new`, `save`, `insert` e `remove`; o controller não faz nem busca nem escrita. Nenhuma query nem
relação dentro de laço: traga tudo antes, por um método do model, e monte um mapa por id. Cada model tem os
próprios métodos: sem trait para filtro repetido.

**Dado de outra tabela: escolha o caminho pelo que a consulta precisa.** Join também é query, então mora no model.

| Situação | Caminho |
|---|---|
| Um registro e o dado ligado a ele | relação do model (`belongsTo`, `hasOne`, `hasMany`, `morphOne`, `morphMany`) |
| Uma lista e o dado ligado a cada item | dois métodos com nome e um mapa por id (relação no laço é N+1) |
| Filtrar ou ordenar pela outra tabela, ou trazer colunas das duas | join no model, pelo builder `DB::table()` |
| Soma, agrupamento ou SQL que o builder não monta | `DB::query` no model, com placeholder nomeado e o comentário do motivo |

O `Model::where()` do core não faz join: o join usa `DB::table('<tabela> <alias>')`, na ordem `select` → `innerJoin`
ou `leftJoin` → `where` → `orderBy` → `limit`, porque o core monta o SQL na ordem das chamadas. **A condição do join
entra no SQL sem parâmetro:** só coluna com coluna (`i.id_customer = c.id`); valor de fora vai no `where`, que usa
parâmetro. O resultado é array, e o método declara `array` como retorno.

**Soft delete só quando a tabela precisa.** A coluna é sempre `deleted_at`, todo método de busca do model filtra
`deleted_at IS NULL` (no builder, `'deleted_at' => 'IS NULL'`), apagar é marcar a data pelo ORM no service (nunca
`remove()`), sem trait. Tabela que não precisa usa exclusão normal.

**Timestamps são do banco.** A migration define `created_at ... DEFAULT CURRENT_TIMESTAMP` e
`updated_at ... DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP`, e o código não preenche essas colunas. A
exceção é a data com significado de negócio ou importada de outro sistema (a data original numa sincronização),
com o comentário do motivo.

## Por quê
Active Record com consulta nomeada: quem lê `Invoice::listOverdueByCompany()` sabe o que vem sem abrir SQL, a
mesma consulta não é reescrita em cinco lugares e o escopo por empresa fica num lugar só. Query em laço (N+1)
derruba o banco quando a lista cresce. Trait de filtro esconde de qual tabela a consulta é e quebra quando uma
tabela foge do formato.

## Certo
```php
namespace App\LogicApp\Models;

use App\LogicApp\Enums\EModelInvoiceStatus;
use SysWeb\Collection\Collection;
use SysWeb\Database\DB;
use SysWeb\Model\Model;

final class Invoice extends Model
{
    protected static $_table = 'invoice';

    public static function findByCompany(int $idCompany, int $id): ?self
    {
        return static::where(['id_company =' => $idCompany, 'AND' => ['id =' => $id]])->first();
    }

    public static function listByCompany(int $idCompany): Collection
    {
        return static::where(['id_company =' => $idCompany])->get();
    }

    public static function existsByNumber(int $idCompany, string $number): bool
    {
        $invoice = static::where(['id_company =' => $idCompany, 'AND' => ['number =' => $number]])->first();

        return (bool) $invoice;
    }

    public static function sumOpenByCompany(int $idCompany): int
    {
        // o builder do core não faz SUM
        $sql = 'SELECT COALESCE(SUM(amount_in_cents), 0) AS total FROM invoice WHERE id_company = :id_company AND status = :status';

        $row = DB::query($sql, ['id_company' => $idCompany, 'status' => EModelInvoiceStatus::OPEN->value])->get(true);

        return (int) $row['total'];
    }

    public function customer(): ?Customer
    {
        return $this->belongsTo(Customer::class, 'id_customer');
    }
}
```

Escrita no service, sempre pelo ORM:

```php
$invoice = new Invoice();
$invoice->id_company = $idCompany;
$invoice->id_customer = $invoiceData['id_customer'];
$invoice->amount_in_cents = $invoiceData['amount_in_cents'];
$invoice->status = EModelInvoiceStatus::OPEN->value;

$created = $invoice->insert();

$draft = Invoice::find($idDraft);
$draft->status = 'discarded';
$draft->save();
```

Lista com dado relacionado, sem N+1:

```php
$invoices = Invoice::listByCompany($idCompany);
$customerIds = array_unique($invoices->map(fn ($invoice) => $invoice->id_customer));
$customers = Customer::listByIds($customerIds);

$customersById = [];

foreach($customers as $customer){
    $customersById[$customer->id] = $customer;
}

foreach($invoices as $invoice){
    $invoice->customer_name = $customersById[$invoice->id_customer]->name;
}
```

Join quando a consulta depende da outra tabela (aqui, ordenar pelo vencimento só as faturas abertas, com o nome
do cliente), no model e com o valor no `where`:

```php
public static function listOpenWithCustomerByCompany(int $idCompany): array
{
    $rows = DB::table('invoice i')
        ->select('i.id, i.amount_in_cents, i.due_date, c.name AS customer_name')
        ->innerJoin('customer c', ['i.id_customer =' => 'c.id'])
        ->where(['i.id_company =' => $idCompany, 'AND' => ['i.status =' => EModelInvoiceStatus::OPEN->value]])
        ->orderBy('i.due_date', 'ASC')
        ->all();

    return $rows ?: [];
}
```

Tabela com soft delete: a busca filtra `deleted_at` e o service apaga marcando a data:

```php
public static function findByCompany(int $idCompany, int $idCustomer): ?self
{
    return static::where([
        'id_company =' => $idCompany,
        'AND' => ['id =' => $idCustomer, 'deleted_at' => 'IS NULL'],
    ])->first();
}
```

```php
// service: apagar é marcar a data
$customer->deleted_at = CarbonImmutable::now()->toDateTimeString();
$customer->save();
```

## Errado
```php
// no controller
$invoices = DB::query("SELECT * FROM invoice WHERE id_company = " . $this->company->id . " AND status = '" . $status . "'")->get();

// no service
$invoice = Invoice::where(['id =' => $id])->first();
DB::table('invoice')->update(['status' => 'paid'])->where(['id =' => $id])->result();

foreach ($invoices as $invoice) {
    $customer = $invoice->customer();
    $total = Payment::where(['id_invoice =' => $invoice->id])->get()->count();
}

// trait compartilhada por vários models
trait FilterByCompany
{
    public static function byCompany($id) { return static::where(['id_company =' => $id])->get(); }
}
```

```php
// no model: variável na condição do join, que entra no SQL sem parâmetro
DB::table('invoice i')
    ->innerJoin('customer c', ['i.id_customer =' => 'c.id', 'AND' => ['c.id_company =' => $idCompany]])
    ->all();
```

SQL concatenado fora do model, `where` no service, escrita sem ORM, duas queries por volta do laço, filtro
genérico num trait e variável na condição do join.

## Como reconhecer
- Fora de `app/LogicApp/Models/`: `DB::query(`, `DB::table(`, `DB::select(`, `::where(`, `::orderBy(`,
  `::limit(`, `->innerJoin(`, `SELECT `, `UPDATE `, `INSERT `, `DELETE `.
- Em controller e middleware, além disso: `::find(`, `->save(`, `->insert(`, `->remove(`, `new <Model>(`.
  A busca de middleware passa por método do model (`findByCompany`).
- `DB::table(...)->insert/update/delete` onde caberia `insert()`, `save()` ou `remove()` do model.
- `DB::query` com variável concatenada ou interpolada no SQL, com `?` ou sem o comentário do motivo.
- Método de model sem tipo de retorno ou com nome que não diz o que devolve (`get`, `buscar`, `filter`).
- `trait` em `Models/` com `where`.
- Em `->innerJoin(`, `->leftJoin(` ou `->rightJoin(`: variável (`$`) na condição; o valor vai no `where`.
- Método de model com join que declara retorno de model (`?self`, `Collection`): o join devolve array.
- Dentro de `foreach`/`while`/`map`: chamada a método de model, `::where(`, `::find(`, `DB::`, ou relação
  (`->customer()`, `->hasMany(`, `->belongsTo(`).
- Tabela com `deleted_at` e método de busca do model sem o filtro `'deleted_at' => 'IS NULL'` (ou com
  `'deleted_at =' => null`, que o core aceita e nunca acha nada).
- `remove()` em model que tem `deleted_at`, ou outra coluna de soft delete (`is_deleted`, `active` usado para
  apagar).
- `->created_at =` ou `->updated_at =` no código sem o comentário da exceção.
- **Exceção:** `tests/Support/` (`TestDatabase` e `Fixtures::truncate()`) é infraestrutura de teste e pode usar PDO e `DB::query` para recriar e limpar o banco, com o comentário da exceção no topo do arquivo. Não acuse.

## Como corrigir
1. Para cada consulta fora do model, crie no model o método com o nome do que devolve e mova a consulta para lá,
   com o builder. Use `DB::query` só se o builder não resolver (SUM, subquery complexa, UNION), com placeholder
   nomeado (`:id_company`) e o comentário do motivo.
2. Troque o uso de fora pela chamada ao método novo.
3. Troque escrita por `DB::table` pelo ORM: `find` + alterar + `save()`, `new` + `insert()`, `remove()`. Se a
   escrita está no controller, leve-a para o service (`controller-fino.md`).
4. Apague o trait de filtro e escreva o método em cada model que o usava.
5. Para N+1: junte os ids antes do laço, traga tudo com um método `listByIds` (com `IN`) e monte o mapa por id.
   Lista vazia não vai para o `IN`:

```php
public static function listByIds(array $ids): Collection
{
    if(!$ids){
        return new Collection();
    }

    return static::where(['id IN' => $ids])->get();
}
```
