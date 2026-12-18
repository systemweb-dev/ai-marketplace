---
titulo: sw-auto-test relatorio fora do projeto
slug: 2026-12-18-sw-auto-test-relatorio-fora-do-projeto
criado: 2026-12-18
estado: concluido
mapa: 2026-12-18-sw-auto-test-melhorias-de-diagnostico-e-apoio
fatia: 1
---

# sw-auto-test relatorio fora do projeto

> Fatia 1 do [mapa](../2026-12-18-sw-auto-test-melhorias-de-diagnostico-e-apoio/spec.md).

## Objetivo & outcome

O `test-health-report.md` deixa de ser gravado na raiz do projeto. Hoje ele vai para lá
[visto: plugins/sw-auto-test/skills/sw-auto-test/scripts/report.py:231] e só fica protegido em repositório git, pelo
`.git/info/exclude`; fora do git (como a pasta de uma skill sincronizada para um repo público) ele pode vazar.
Outcome: nenhuma rodada do diagnóstico deixa arquivo na árvore do projeto.

## Arquitetura

- `report.gravar(raiz, texto)` grava em `pastas.base(raiz) / "test-health-report.md"`, a mesma pasta do
  `fatos.json` (`<git-dir>/sw-auto-test` ou `<temp>/sw-auto-test-<hash>`)
  [visto: plugins/sw-auto-test/skills/sw-auto-test/scripts/lib/pastas.py:11]. A lógica do exclude sai.
- Se existir `test-health-report.md` na raiz do escopo (de versão anterior), `gravar` devolve o aviso
  "relatório antigo em <caminho>: pode apagar" e não mexe nele (pode estar versionado).
- A recusa de link simbólico [visto: plugins/sw-auto-test/skills/sw-auto-test/scripts/report.py:298] passa a olhar o
  destino novo.
- SKILL.md (passo 5 e fechamento) e `references/diagnostico.md` dizem onde o relatório fica; o `main` continua
  imprimindo o caminho.

## Erro

Pasta de trabalho sem permissão de escrita: o `report.py` sai com o exit de ambiente (2) e a mensagem, como já faz
com outros problemas de ambiente.

## Testes

pytest da skill (`tests/test_report_montar.py`), substituindo os 3 testes de exclude:
- dentro de git e fora dele, o relatório vai para `pastas.base` e a raiz continua sem `test-health-report.md`;
- relatório antigo na raiz gera o aviso e continua lá, intacto;
- link simbólico no destino novo é recusado.

## Não-objetivos

Apagar relatórios antigos sozinho; flag `--saida`; mudar o conteúdo do relatório.

## Restrição de simplicidade

Só muda o destino e remove o exclude; nenhum módulo novo.

## Appetite

Uma hora.

## Decisões

- **Relatório junto dos fatos** [usuário]. Descartadas: raiz só em repo git (mantém dois comportamentos e o risco
  fora do git); flag `--saida` (YAGNI). Consequência: quem quer o relatório no projeto copia a partir do caminho
  impresso.
- **Aviso, não remoção, do relatório antigo**: ele pode estar commitado de propósito.

## Restrições verificáveis

- Depois de `report.py`, `git status --porcelain` do projeto de teste fica vazio e a raiz não tem `test-health-report.md`.
- `report.py` não escreve mais em `.git/info/exclude`.

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| Ninguém depende do relatório na raiz (CI, link em doc) | alguém procura o arquivo no lugar antigo | `grep -rn test-health-report` no repo e nas outras skills |

## Decisões da execução

- **Um relatório por repositório**, como o `fatos.json`: em monorepo, diagnosticar o pacote B sobrescreve o relatório
  do pacote A (antes cada pacote tinha o seu na própria raiz). Fica para a fatia 4 (várias pastas numa rodada).
  Achado do code review.
- **Pasta de trabalho sem permissão** sai com exit 2 e "não consegui gravar o relatório em …", com teste. Achado do
  code review: o caso estava no spec, mas não no plano.
- O teste antigo de monorepo fixava o relatório na pasta do pacote e foi reescrito; a constante `LINHA` do exclude saiu.
