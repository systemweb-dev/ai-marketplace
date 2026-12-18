---
titulo: sw-auto-test menos falso positivo
slug: 2026-12-18-sw-auto-test-menos-falso-positivo
criado: 2026-12-18
estado: concluido
mapa: 2026-12-18-sw-auto-test-melhorias-de-diagnostico-e-apoio
fatia: 2
---

# sw-auto-test menos falso positivo

> Fatia 2 do [mapa](../2026-12-18-sw-auto-test-melhorias-de-diagnostico-e-apoio/spec.md).

## Objetivo & outcome

O diagnóstico deixa de errar em dois casos vistos numa rodada real: `def test_` dentro de uma string de exemplo
contava como teste (o inventário deu 20, a execução 19), e `@unittest.skipUnless(...)` virava "teste desligado".
Outcome: nenhum dos dois aparece como sinal ou na contagem.

## Arquitetura

- `blocos(texto)` continua achando as declarações no texto cru (no JS o nome mora entre aspas: `it('soma', …)`),
  mas descarta a declaração cujo primeiro caractere não-branco cai em string ou comentário no `_mascarar(texto)`
  [visto: plugins/sw-auto-test/skills/sw-auto-test/scripts/lib/sinais.py:98]. O inventário usa o mesmo `blocos`.
- `_mascarar` reconhece aspas triplas do Python (`"""…"""`, `'''…'''`) até o fecho triplo
  [visto: plugins/sw-auto-test/skills/sw-auto-test/scripts/lib/sinais.py:52].
- `_PULAR`: `@unittest.skip` e `@pytest.mark.skip|xfail` só casam sem letra em seguida; `skipIf`, `skipUnless` e
  `skipif` deixam de ser sinal [usuário] [visto: plugins/sw-auto-test/skills/sw-auto-test/scripts/lib/sinais.py:32].
  O teste condicional segue para os outros sinais.

## Erro

Nada novo: string sem fecho continua mascarada até o fim do arquivo, como hoje.

## Testes

pytest da skill (`tests/test_sinais.py`): string de uma linha e de várias linhas com `def test_` não conta; teste
comentado não conta; `it('…')` do JS continua contando; `skipIf`/`skipUnless`/`skipif` sem sinal e `skip` puro com
sinal; teste condicional sem asserção ainda tem `sem_assercao_aparente`.

## Não-objetivos

`pytest.skip()` e `markTestSkipped()` dentro de `if` (exige entender o fluxo); parser de verdade por linguagem.

## Restrição de simplicidade

Só regex e a máscara que já existe; nenhum parser.

## Appetite

Uma hora.

## Decisões

- **Pulo condicional não é sinal** [usuário]. Descartado: sinal fraco "verificar". Consequência: o "pulado" da
  execução continua mostrando se ele pulou de fato.
- **Descartar pela posição na máscara**, não procurar no texto mascarado: mascarar apagaria o nome do teste JS.

## Restrições verificáveis

- Nenhum teste existente da skill muda de resultado (suíte inteira verde).

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| O primeiro caractere da declaração basta para saber se ela está em string | teste real descartado | rodar o diagnóstico nas suítes das skills deste repo antes e depois e comparar a contagem |

## Decisões da execução

- **String de `'` e `"` fecha na quebra de linha** (crase e aspas triplas seguem multilinha). Achado do code review:
  apóstrofo solto em JSX, regex do JS ou heredoc do PHP mascarava até a próxima aspa e, com o descarte por posição,
  sumia com os testes seguintes. A comparação de contagem do plano só cobria suítes em Python.
- Custo aceito: string de várias linhas com `'` ou `"` em PHP deixa de ser mascarada depois da primeira linha.
