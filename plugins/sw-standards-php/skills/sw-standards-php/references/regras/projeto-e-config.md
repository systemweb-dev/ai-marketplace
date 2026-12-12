# Projeto e config

## Regra
1. **`config/Config.php`:** o `sw_config` junta `both` e o ambiente com `array_merge` raso (não recursivo), então
   a diferença por ambiente é por **chave de topo**:
   - o que não muda fica em `both`;
   - quando um bloco (ex.: `queue`) muda no ambiente, ele vai **inteiro** no bloco do ambiente, nunca parcial: o
     bloco parcial apaga as outras chaves dele;
   - o que só muda de valor por ambiente vem, de preferência, do `.env` por `sw_env` dentro de `both`.
2. **`config/Env.php`:**
   - sem sobras do esqueleto: `application` certo e hosts reais;
   - com `date_default_timezone_set('America/Sao_Paulo')` antes do `return`.
   O tema padrão não fica aqui: o core lê o `theme_default` de `config/Themes.php`, e esse tema tem de existir em
   `app/`.
3. **Script de terminal:**
   - fica em `bin/<verbo>-<coisa>.php`, e a pasta só existe quando há script;
   - lê os argumentos por `sw_argv`, chama a regra pelo service (como a rota e o job);
   - imprime o uso e sai com `exit(1)` quando falta argumento.
4. **`AGENTS.md` no molde do projeto, sem as regras gerais**, que vivem na skill. O `CLAUDE.md` só aponta para o
   `AGENTS.md`, e só se já existir. O `CHANGELOG.md` existe quando a API é consumida por terceiros.

## Por quê
Config repetida por ambiente diverge na primeira mudança, e o bloco parcial some com as chaves que não repetiu
(em prod, a fila fica sem host). Sem o fuso, cada servidor grava a hora no fuso dele.
Script com SQL próprio refaz a regra do service e diverge dela. Regra geral copiada no `AGENTS.md` envelhece
e contradiz a skill.

## Certo
```php
// config/Config.php
return [
    'both' => [
        'queue' => [
            'host' => sw_env('RABBITMQ_HOST'),
            'user' => sw_env('RABBITMQ_USER'),
            'password' => sw_env('RABBITMQ_PASSWORD'),
            'heartbeat' => 120,   // job mais longo: InvoicePdfJob, ~40 s
        ],
    ],
    'prod' => [],
];
```

```php
// config/Env.php
date_default_timezone_set('America/Sao_Paulo');

return [
    'application' => 'api',
    'prod' => ['env' => 'api.acme.com.br'],
    'dev' => ['env' => 'localhost:8008'],
];
```

```php
// config/Themes.php: o tema padrão existe em app/Api
return [
    'theme_default' => 'Api',
    'themes' => [],
];
```

```php
// bin/create-company.php: php bin/create-company.php env=dev cnpj=12345678000190 name="Acme Ltda"
include_once __DIR__ . '/../vendor/autoload.php';

$cnpj = sw_argv('cnpj');
$name = sw_argv('name');

if(!$cnpj || !$name){
    fwrite(STDERR, "Uso: php bin/create-company.php env=dev cnpj=<cnpj> name=<razão social>\n");
    exit(1);
}

$result = CompanyService::create(new CompanyCreateDto(
    cnpj: $cnpj,
    legalName: $name,
));

if(is_array($result) && isset($result['error'])){
    fwrite(STDERR, "Erro: {$result['message']}\n");
    exit(1);
}

echo "Empresa criada: {$result->cnpj}\n";
```

Molde do `AGENTS.md`:

```markdown
# AGENTS.md — <nome do projeto>

Este projeto segue a sw-standards-php. Antes de escrever ou alterar PHP, carregue a skill.

## O que é
<uma ou duas frases>

## Leia nesta ordem
1. Este arquivo.
2. `docs/sw-standards/config.md` — as escolhas deste projeto.
3. `app/<Tema>/Rotas.php` — o mapa das rotas.

## Comandos
- Subir: `docker compose up -d`
- Testes: `vendor/bin/pest`
- Formatar: peça à skill `sw-standards-php` (o projeto não guarda o formatador)

## Armadilhas deste projeto
- <o que nenhum teste pega>

## Dívida aberta
- <ver `docs/sw-standards/andamento.md`>

## O que NÃO fazer sem pedir
- <ex.: rodar migration em produção>
```

## Errado
```php
// config/Config.php: bloco parcial no ambiente
return [
    'both' => [
        'queue' => [
            'host' => sw_env('RABBITMQ_HOST'),
            'user' => sw_env('RABBITMQ_USER'),
            'password' => sw_env('RABBITMQ_PASSWORD'),
            'heartbeat' => 120,
        ],
    ],
    'prod' => ['queue' => ['heartbeat' => 500]],   // em prod, sw_config('queue') vira só ['heartbeat' => 500]
];

// config/Env.php: sobra do esqueleto e sem fuso
return [
    'application' => 'website',      // é uma API
    'test' => ['env' => 'test.your-domain.com.br'],
];

// config/Themes.php
return ['theme_default' => 'Site', 'themes' => []];   // não existe app/Site

// scripts/createCompany.php: $argv à mão e SQL próprio
$cnpj = $argv[2] ?? null;
DB::query('INSERT INTO company (cnpj) VALUES (:cnpj)', ['cnpj' => $cnpj])->get();
```

## Como reconhecer
- Bloco igual repetido em dois ou mais ambientes do `Config.php`.
- Bloco de ambiente que repete só parte de uma chave de topo de `both`.
- `Env.php` sem `date_default_timezone_set` ou com host de exemplo (`your-domain`, `example`).
- `theme_default` do `config/Themes.php` apontando para tema que não existe em `app/`.
- Script fora de `bin/`, com nome que não é `<verbo>-<coisa>.php`, que lê `$argv` direto, que faz query ou regra
  sem passar pelo service, ou que não sai com `exit(1)` no erro.
- `AGENTS.md` com regra geral de código (validação, controller, estilo), com título de esqueleto, ou sem a linha
  da skill.

## Como corrigir
1. Junte o que é comum em `both`. O que só muda de valor vai para o `.env` e é lido por `sw_env` em `both`; o bloco
   que muda de forma vai inteiro no ambiente, nunca parcial.
2. Acerte `application` e hosts e ponha o fuso antes do `return` do `Env.php`; aponte o `theme_default` do
   `config/Themes.php` para um tema que existe em `app/`.
3. Mova o script para `bin/<verbo>-<coisa>.php`, troque `$argv` por `sw_argv` e a query pelo service.
4. Reescreva o `AGENTS.md` no molde, com aprovação, tirando as regras gerais.
