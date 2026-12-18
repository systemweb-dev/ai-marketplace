# Catálogo de regras do diagnóstico

Ids estáveis: é por eles que um achado do agente se liga a um fato do script.

| Id | O que é | Dimensão | Confiança |
|---|---|---|---|
| `runner_ausente` | o runner do projeto não está instalado; a suíte não foi executada nesta rodada | ambiente | alta |
| `marcado_para_pular` | `skip`, `xfail`, `only`, `@Ignore`, `markTestSkipped` | confiabilidade | alta |
| `sem_assercao_aparente` | nenhuma asserção reconhecível no corpo | confiabilidade | média |
| `nao_descoberto` | arquivo de teste que o runner não coleta | confiabilidade | alta |
| `espera_fixa` | `sleep`, `setTimeout`, `waitForTimeout` — **atraso zero não conta**: `setTimeout(r, 0)` drena promessas | isolamento | alta |
| `relogio_real` | data/hora real sem congelar | isolamento | média |
| `aleatorio_sem_semente` | aleatório sem semente fixa | isolamento | média |
| `rede_em_unit` | chamada de rede em suíte unitária | isolamento | alta |
| `nome_duplicado` | dois testes com o mesmo nome no arquivo | legibilidade | alta |
| `lento_para_o_tipo` | acima do limite do tipo (unit 1s, integração 10s, e2e 60s) | velocidade | alta |
| `execucao_estourou` | a suíte passou do timeout | velocidade | alta |
| `saida_ilegivel` | não deu para ler a saída do runner | — | alta |

**Confiança média nunca entra em lote automático.** Helper de asserção, matcher custom e `expect`
encadeado fazem `sem_assercao_aparente` errar — por isso ele só vira alta quando um plugin de lint
da stack apontar.

## Inventário e execução contam coisas diferentes

O inventário conta **declarações** de teste; a execução conta **casos**. Num projeto com testes
parametrizados a execução dá um número maior — 127 declarações que viram 181 casos, por exemplo.
Não é erro de contagem: diga qual dos dois você está citando.

## O que o agente julga (sem sinal do script)

Asserção tautológica ou frouxa · mock do próprio sujeito · tudo mockado · asserção em detalhe
interno · nome que não descreve comportamento · teste que testa o framework · vários comportamentos
num teste · caminho crítico sem teste.

## Tipo de cada arquivo

O inventário decide o tipo (unit, integração, e2e) pela primeira fonte que responder: a config do runner
(`<testsuite>` do `phpunit.xml`), o nome da pasta, um marcador no arquivo (`->group('integration')`,
`pytest.mark.integration`, `//go:build integration`, `@Tag("e2e")` e os equivalentes de C#, Java e PHP 8), o
conteúdo (navegador é e2e; banco ou app de verdade é integração) e, sem nada disso, unit. Na pasta, vale a mais
próxima do arquivo, e `http`, `api` e `feature` só contam dentro de uma pasta de testes. Cada arquivo traz `origem` e `motivo` no `fatos.json`: tipo com origem
`conteudo` ou `padrao` é dedução, diga isso ao citar.

Pasta que mistura tipos gera `inventario.organizacao` e a seção "Organização" do relatório. Mover arquivo é correção
como qualquer outra: só com o sim do usuário, em lote, com a suíte rodando depois. Go e teste ao lado do código ficam
fora da sugestão: em Go o idioma é a build tag, e mover o teste do lado do código quebra os imports relativos.

## Bibliotecas de apoio

Relógio real, espera fixa, aleatório sem semente e rede em teste unitário vêm, no `fatos.apoio`, com a biblioteca da
stack que resolve, escolhida pela chamada que o teste faz (httpx, requests, `Carbon::`, `curl_exec`…), o uso e o
comando de instalação pela ferramenta do lockfile, procurado do pacote até a raiz do repositório. O que já vem na
stack sai como "não precisa instalar"; o que o manifesto ou o lockfile da linguagem já declara, como "já instalada";
Java só diz o que declarar no build. No relatório entra só o que um achado confirmado pede. Os scripts nunca
instalam: o agente oferece no menu do passo 6 e só roda o comando com o sim do usuário, no pacote certo, e depois
roda a suíte.

## Onde fica o relatório

`test-health-report.md` vai para a pasta de trabalho (`<git-dir>/sw-auto-test` ou `<temp>/sw-auto-test-<hash>`), ao
lado do `fatos.json` e do `achados.json`. Nada do diagnóstico é gravado no projeto. Um relatório antigo na raiz, de
versão anterior, só gera aviso: apague se não for seu.
