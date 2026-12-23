# Estilo da casa

## Regra
Todo PHP do projeto segue o estilo da systemweb, aplicado pela skill com o `scripts/formatar.sh`, que roda o
`php-cs-fixer` do cache da máquina com a config e os fixers próprios da skill. O projeto não guarda nenhum dos dois:

- `if(`, `elseif(`, `foreach(`, `for(`, `while(`, `switch(`, `catch(` e `match(` sem espaço antes do parêntese, e
  `){` colado;
- `}else{`, `}elseif(cond){`, `}catch(...){` e `}finally{` juntos, só para o raro caso que sobrar (o `else` se evita,
  ver `guard-clause-sem-else.md`);
- linha em branco antes e depois de todo bloco (`if`, `foreach`, `for`, `while`, `switch`, `try`) e antes do
  `return`;
- chave de classe e de método na linha de baixo;
- 4 espaços, LF e nada de `if` sem chaves;
- **classe sempre no `use`, no topo do arquivo, e só o nome curto no código.** Nada de caminho completo no meio
  do código (`new \App\LogicApp\Services\Knowledge\WebKnowledgeSummaryHelper()`, `\SysWeb\Jobs::create()`,
  `\Middleware\XMiddleware::class`). Vale para as nativas do PHP (`use Throwable;`, `use RuntimeException;`) e
  para arquivo sem `namespace` (`jobs/job.php`, `config/Middleware.php`), onde só as nativas dispensam o `use`.
  Os `use` ficam em ordem alfabética.

Ninguém formata à mão: a skill roda o `formatar.sh` nos arquivos tocados e confere o resultado.

**Construtor promovido com mais de dois parâmetros:** um por linha, vírgula final, opcional por último, `{}` na
linha do `)` (o fixer mantém o `{}` com `single_line_empty_body`). No **Dto**, é sempre um parâmetro por linha,
mesmo com um ou dois (regra `dto`). **Chamada com argumentos nomeados:** um por
linha. O fixer não impõe o um-por-linha: a IA confere.

**Duas classes com o mesmo nome curto no arquivo** (`GuzzleHttp\Client` e `Predis\Client`): o fixer importa a
primeira e deixa a outra com o caminho completo. A IA resolve com apelido no `use`
(`use Predis\Client as PredisClient;`) e troca o uso; caminho completo não fica.

## Por quê
Um estilo só, aplicado por máquina, acaba com a discussão em review e com o diff de reformatação misturado ao de
lógica. O `php-cs-fixer` sozinho não chega neste estilo: ele garante um espaço depois de `if`, não cola `){` e não
põe a linha em branco depois do bloco. Por isso a systemweb tem três fixers próprios, testados por pares antes e
depois, que rodam junto com os nativos sem serem desfeitos. A linha em branco em volta do bloco separa os passos
do método e faz o desvio saltar aos olhos.

## Certo
```php
namespace App\LogicApp\Services\Billing;

use App\LogicApp\Models\Invoice;

final class InvoiceTotalService
{
    public static function total(Invoice $invoice, array $items): int
    {
        $total = 0;

        foreach($items as $item){
            $total += $item['amount_in_cents'] * $item['quantity'];
        }

        if($invoice->discount_in_cents){
            $total -= $invoice->discount_in_cents;
        }

        if($total < 0){
            return 0;
        }

        return $total;
    }
}
```

O que faz cada parte:

| Quem | Regra | O que faz |
|---|---|---|
| `Systemweb/no_space_after_control_keyword` | próprio | tira o espaço de `if (`, `foreach (`, `catch (`, `match (` |
| `Systemweb/no_space_before_control_brace` | próprio | cola `){`, `}else{`, `}catch(` |
| `Systemweb/blank_line_after_block` | próprio | linha em branco depois do `}` que fecha um bloco |
| `@PSR12` | nativo | chave de classe e de método embaixo, indentação, `use`, espaços |
| `fully_qualified_strict_types` (`import_symbols`) | nativo | leva `\App\...\Classe` do meio do código para o `use` |
| `global_namespace_import` (`import_classes`) | nativo | o mesmo para as nativas: `\Throwable` vira `use Throwable;` |
| `ordered_imports` (`alpha`) | nativo | `use` em ordem alfabética |
| `control_structure_braces` | nativo | põe chaves no `if` sem chaves |
| `blank_line_before_statement` | nativo | linha em branco antes de `if`, `foreach`, `for`, `while`, `switch`, `try` e `return` |
| `setIndent` e `setLineEnding` | config | 4 espaços e LF |

## Errado
```php
final class InvoiceTotalService {
    public static function total(Invoice $invoice, array $items): int {
        $total = 0;
        foreach ($items as $item) {
            $total += $item['amount_in_cents'] * $item['quantity'];
        }
        if ($invoice->discount_in_cents) $total -= $invoice->discount_in_cents;
        if ($total < 0) {
            return 0;
        }
        return $total;
    }
}
```

O estilo `if (x) {` aparece aqui de propósito: espaço depois da palavra-chave e antes da chave, chave de classe e
de método na mesma linha, `if` sem chaves e blocos colados sem linha em branco.

```php
$summary = (new \App\LogicApp\Services\Knowledge\WebKnowledgeSummaryHelper())->run($knowledge);
```

Caminho completo no meio do código. O certo é `use App\LogicApp\Services\Knowledge\WebKnowledgeSummaryHelper;`
no topo e `(new WebKnowledgeSummaryHelper())->run($knowledge)` na linha.

## Como reconhecer
- `bash $SKILL/scripts/formatar.sh --conferir` com saída diferente de vazia (código `8`).
- Pasta de PHP do projeto fora do `Finder` da config da skill (`assets/php-cs-fixer/config.php` pega tudo menos
  `vendor`, `node_modules`, `storage` e `tools`).
- Barra invertida antes de nome de classe fora das linhas de `use` e `namespace`: `grep -nE "[^A-Za-z0-9_'\"]\\\\[A-Z]" <arquivo>`.
  O que sobra depois do fixer é colisão de nome curto, e pede apelido.
- O que o fixer não decide e a IA confere: `}else{` que sobrou (é regra do `guard-clause-sem-else.md`), arquivo
  PHP que o fixer não alcança (fora do `Finder` ou com outra extensão) e código entregue sem passar pelo
  `formatar.sh`.
- Não ter `.php-cs-fixer.dist.php` nem `tools/php-cs-fixer/` no projeto é o certo, não violação.

## Como corrigir
1. Garanta o fixer no cache da máquina: o `formatar.sh` não pode sair com `3` (passo 2 da etapa 0).
2. No modo escrever, rode o `formatar.sh` só nos arquivos tocados, ao terminar.
3. Na auditoria, a primeira etapa de correção é só o formatador no projeto inteiro, num commit separado, porque ele
   não muda comportamento.
4. Rode de novo com `--conferir`: a segunda rodada não pode mudar nada.
5. Revise o diff à procura do que o fixer não decide (o `else` que sobrou) e corrija pela regra certa.

```bash
bash $SKILL/scripts/formatar.sh app/LogicApp/Services/Billing/InvoiceTotalService.php
bash $SKILL/scripts/formatar.sh
bash $SKILL/scripts/formatar.sh --conferir
```
