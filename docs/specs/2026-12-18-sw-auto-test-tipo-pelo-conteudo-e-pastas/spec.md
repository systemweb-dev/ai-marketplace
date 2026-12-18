---
titulo: sw-auto-test tipo pelo conteúdo e pastas
slug: 2026-12-18-sw-auto-test-tipo-pelo-conteudo-e-pastas
criado: 2026-12-18
estado: concluido
mapa: 2026-12-18-sw-auto-test-melhorias-de-diagnostico-e-apoio
fatia: 3
---

# sw-auto-test tipo pelo conteúdo e pastas

> Fatia 3 do [mapa](../2026-12-18-sw-auto-test-melhorias-de-diagnostico-e-apoio/spec.md).

## Objetivo & outcome

Hoje o tipo de um teste sai só do nome da pasta [visto: plugins/sw-auto-test/skills/sw-auto-test/scripts/lib/inventario.py:26]:
num `tests/` plano tudo é "desconhecida", e até `tests/Http` de um projeto real do dono caiu assim. Outcome: todo
arquivo recebe um tipo com a origem da decisão, e o relatório sugere separar por pasta quando os tipos estão misturados.

## Arquitetura

Módulo novo `scripts/lib/tipo.py`, usado pelo `inventario.varrer`. A primeira fonte que responder decide:

1. **config do runner**: `phpunit.xml`/`phpunit.xml.dist`, `<testsuite name>` com `<directory>` [usuário] (é como o
   framework do dono declara Unit, Integration e Http);
2. **pasta**: o mapa atual [visto: plugins/sw-auto-test/skills/sw-auto-test/scripts/lib/inventario.py:13] mais `http`
   e `api` (integração);
3. **marcador no arquivo**: `->group('integration')`, `@group integration`, `pytest.mark.integration`,
   `//go:build integration`, `@Tag("e2e")`, `Category", "Integration"`;
4. **conteúdo**: navegador (`@playwright/test`, `cy.visit(`, `page.goto(`, selenium, puppeteer, `$this->browse(`) é
   e2e; banco ou app de verdade (`RefreshDatabase`, `TestClient(`, supertest, testcontainers, `MockMvc`,
   `@SpringBootTest`, `httptest.NewServer`, `django_db`, `DB::`, `$this->getJson(`) é integração;
5. **nada disso**: unit [usuário], a regra do framework do dono (unit = sem dependência externa).

Cada item da `lista` ganha `origem` (`config`, `pasta`, `marcador`, `conteudo`, `padrao`) e `motivo` (o trecho ou a
regra). `inventario` ganha `organizacao`: numa pasta com dois ou mais tipos em que a pasta não decidiu, cada arquivo
decidido por marcador, conteúdo ou padrão vira `{"caminho", "suite", "destino", "motivo"}`. O destino é a pasta que o
projeto já usa para aquele tipo (com a mesma grafia); sem nenhuma, `<pasta>/unit`, `<pasta>/integration` ou
`<pasta>/e2e`.

`report.montar` acrescenta, depois dos achados, `## Organização` [usuário] com uma linha por arquivo e a frase "nada
foi movido". Mover fica para a correção guiada, só com o sim do usuário.

## Erro

`phpunit.xml` ilegível é ignorado (cai para a pasta). Arquivo sem permissão já é pulado hoje.

## Testes

pytest da skill: cada uma das 5 fontes em `tests/test_tipo.py`; config vence pasta; `tests/Http` vira integração;
pasta misturada gera `organizacao` com destino na pasta existente; pasta separada não gera; o relatório mostra a seção
só quando há sugestão.

## Não-objetivos

Ler config de jest/vitest/pytest (fica para quando aparecer caso real); mover arquivo sozinho; julgar se o tipo
declarado pelo projeto está certo.

## Restrição de simplicidade

Regex e `xml.etree` da stdlib; nenhuma dependência.

## Appetite

Duas horas.

## Decisões

- **Sem sinal é unit** [usuário], pela regra do framework do dono. Descartado: manter "desconhecida". Consequência:
  liga `rede_em_unit` e o limite de lento de unit nesses arquivos; a origem `padrao` deixa claro no fatos que foi
  dedução.
- **Seção no relatório** [usuário]. Descartado: aviso de uma linha; não sugerir.
- **Config do runner antes da pasta**: é o projeto quem declara.

## Restrições verificáveis

- Nenhum arquivo do projeto é criado, movido ou alterado pelo diagnóstico (`git status --porcelain` vazio).

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| Sinais de conteúdo não confundem unit com mock com integração | unit vira integração e some o sinal de rede | rodar nas suítes das skills e num backend PHP real e conferir a distribuição |

## Decisões da execução

- **Sinal só vale no código**: conteúdo e import na máscara completa, marcador na máscara só de strings (comentário
  vale: `@group`, `//go:build`). A suíte da própria skill virava integração por fixtures.
- **Pasta mais próxima decide**; `http`, `api`, `feature` e `functional` só contam dentro de `tests/`, `test/`,
  `__tests__/` ou `spec/` (code review: `apps/api/tests/unit` virava integração).
- **`phpunit.xml`**: vale a pasta mais específica e o `<exclude>` devolve a decisão para as outras fontes.
- **Destino** na mesma árvore do arquivo, a pasta mais próxima; no empate, o nome genérico (`Integration` antes de
  `Http`). **Go e teste ao lado do código não recebem sugestão** de pasta.
- `diagnose.py` passou a levar `organizacao` para o `fatos.json` (só copiava algumas chaves).
