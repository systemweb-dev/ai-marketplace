---
titulo: sw-auto-test bibliotecas de apoio
slug: 2026-12-18-sw-auto-test-bibliotecas-de-apoio
criado: 2026-12-18
estado: concluido
mapa: 2026-12-18-sw-auto-test-melhorias-de-diagnostico-e-apoio
fatia: 5
---

# sw-auto-test bibliotecas de apoio

> Fatia 5 do [mapa](../2026-12-18-sw-auto-test-melhorias-de-diagnostico-e-apoio/spec.md).

## Objetivo & outcome

O diagnóstico aponta relógio real, espera fixa, aleatório sem semente e rede em teste unitário
[visto: plugins/sw-auto-test/skills/sw-auto-test/scripts/lib/sinais.py:10], mas não diz com o que resolver. Outcome:
o relatório diz, para cada um desses achados, a biblioteca da stack que resolve, como usar e como instalar, e o agente
oferece instalar só com o sim do usuário.

## Arquitetura

- **`lib/apoio.py`** (novo): catálogo `(linguagem, sinal) -> (biblioteca, pacote, uso)` para Python, JS/TS, PHP, Go,
  Java e C#, com variante pelo que o projeto usa (`httpx` → respx; Carbon no `composer.json` → `Carbon::setTestNow`).
  O que já vem na stack (fake timers do Vitest/Jest, `httptest`, `java.time.Clock`, Guzzle `MockHandler`) não tem
  pacote. `sugerir(escopo, sinais)` agrupa por linguagem e necessidade, conta os sinais e guarda um exemplo
  `arquivo:linha`; pacote já declarado num manifesto sai como "já instalada". `instalar()` monta o comando pela
  ferramenta do lockfile (uv, poetry, pip; pnpm, yarn, bun, npm; composer; dotnet).
- **`diagnose.apurar`** grava `apoio` no `fatos.json` [visto: plugins/sw-auto-test/skills/sw-auto-test/scripts/diagnose.py:27];
  `escopos.juntar` concatena com o escopo e o exemplo relativo ao repositório.
- **`report.montar`**: seção `## Bibliotecas de apoio`, com "Nada foi instalado".
- **SKILL.md, passo 6**: com `apoio` no fatos, o menu oferece instalar, nunca sem o sim [usuário].

## Erro

Manifesto ilegível conta como vazio (sugere instalar; o sim do usuário é a trava).

## Testes

pytest da skill: sem sinal, sem sugestão; agrupamento e contagem; o que vem na stack sem comando; já declarado no
manifesto; variantes; comando pelo lockfile; `apoio` no fatos de um e de vários escopos; seção no relatório só quando há.

## Não-objetivos

Instalar qualquer coisa; kit básico sem achado [usuário]; versão do pacote; Ruby e Rust.

## Restrição de simplicidade

Catálogo num dicionário; nenhuma consulta de rede.

## Appetite

Uma hora e meia.

## Decisões

- **Só quando um achado pede** [usuário]. Descartado: listar o kit básico da stack.
- **Relatório e menu no fim** [usuário]: o agente oferece instalar, só com o sim. Descartado: só relatório.
- **O que vem na stack primeiro**: não instala o que o runner já tem.

## Restrições verificáveis

- Nenhum comando de instalação é executado pelos scripts (`grep -n "subprocess\|os.system" scripts/lib/apoio.py` vazio).

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| Nome do pacote no texto do manifesto basta para dizer "já instalada" | sugere instalar o que já existe | teste com `composer.json` declarando o pacote e conferência num backend PHP real |

## Decisões da execução

- **Escolha pela evidência**, não só pela linguagem: a chamada que o teste faz decide a biblioteca (rede em PHP por
  `curl_exec` pede isolar atrás de interface + Mockery; Guzzle `MockHandler` saiu).
- **Manifesto e lockfile do pacote até a raiz** do repositório, e "já instalada" lê só a dependência declarada da
  própria linguagem (não texto solto).
- **Só o que um achado confirmado pede** entra no relatório: sinal descartado pelo agente não vira oferta de instalar.
- **O que vem na stack primeiro** também no aleatório (`random.seed`, `mt_srand`, `vi.spyOn(Math, 'random')`) e no
  relógio do e2e (`page.clock`, `cy.clock`). Faker com semente só quando o teste já usa Faker.
- **Espera fixa sem biblioteca** em Python, PHP, Go e C#: lá a saída é esperar pela condição no código, sem sugestão.
  Java recebe Awaitility. Java só diz o que **declarar** no build; .NET aponta o `.csproj`.
- `$stmt->fetch()` do PDO deixou de ser sinal de rede.
