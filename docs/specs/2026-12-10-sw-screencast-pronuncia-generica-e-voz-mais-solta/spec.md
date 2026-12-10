---
titulo: sw-screencast: pronúncia genérica e voz mais solta
slug: 2026-12-10-sw-screencast-pronuncia-generica-e-voz-mais-solta
criado: 2026-12-10
estado: concluido
---

# sw-screencast: pronúncia genérica e voz mais solta

> Dossiê deste trabalho. `spec.md` é a fonte da verdade do design; `plan.md` é o passo a
> passo de execução; `referencias/` guarda o material de apoio (prints, PDFs, diagramas).

## Objetivo & outcome

A narração soa travada e erra pronúncia [usuário]. Hoje uma sigla com vogal é lida como palavra
[visto: plugins/sw-screencast/skills/sw-screencast/scripts/pronuncia.py:70]. **Outcome:** o dono
confere cada termo arriscado antes de gravar e ouve a fala como aprovou. A voz clonada fica no
ritmo escolhido por amostra. **Nenhum termo de domínio fica fixo na skill** [usuário]: o exemplo
citado na conversa é só ilustração.

## Design

**1. Uma função de pronúncia, com origem.** `pronuncia.falada(texto, glossario=None)` passa a
usar `pronuncia.analisar(texto, glossario) -> (falado, trocas)`. Cada troca é
`{termo, dito, origem: glossario|lista|silaba|termo}`. A ordem é esta:

1. **Glossário do projeto.** Casa termo inteiro, respeitando maiúsculas, e aceita termo com hífen,
   número ou mais de uma palavra (fronteira por lookaround, não `\b`). O trecho trocado fica
   protegido: nenhum passo seguinte o reprocessa.
2. **Lista genérica atual** (`SIGLAS`/`SIGLAS_PALAVRA`/`TERMOS`), sem nenhum termo novo de domínio.
3. **Regra de sílaba ampliada**, no lugar de "tem vogal". Uma palavra em caixa alta só é lida como
   palavra se der para dividi-la em sílabas:
   - **ataque:** vazio, uma consoante (incluindo K, W e Y) ou encontro BR, PR, TR, CR, GR, DR, FR,
     VR, BL, PL, CL, GL, FL, CH, LH, NH;
   - **núcleo:** uma vogal;
   - **coda:** vazia ou uma de L M N R S X Z C P T K B D G; no fim da palavra aceita também a
     mesma consoante dobrada (PP, SS, LL).

   É um casamento da palavra inteira, `^(sílaba)+$` com backtracking, só nas palavras que a regex
   atual já pega (2 a 5 letras).

   Resultado: OK, WEB, APP e LOG continuam palavra; uma sigla com encontro impossível é soletrada.
   Sigla silabável que se soletra fica para o glossário (seção 2).
4. **Casos que hoje escapam da regex** [visto: plugins/sw-screencast/skills/sw-screencast/scripts/pronuncia.py:84]:
   - plural minúsculo (`PDFs`): a base segue a regra e ganha "s";
   - sufixo com hífen (`NF-e`): passa a ser candidato do glossário;
   - caixa alta com acento (`NÃO`): continua intocada, coberta por teste.

**2. Glossário `docs/demos/pronuncia.yml`.** Fica fora do git, porque `docs/demos/` já vai para o
`.gitignore` [visto: plugins/sw-screencast/skills/sw-screencast/scripts/screencast.py:72].
- **Formato:** uma linha `TERMO: como se fala`; `#` é comentário.
- **Leitura:** linha a linha, **sem `yaml.safe_load`**, que transforma NO, ON e 007 em booleano ou
  número.
- **Erro de formato:** `pronuncia.ler_glossario(texto) -> dict` levanta `ValueError` com o
  número da linha que não tem `:`. `screencast.py` lê o arquivo e converte esse erro em
  `ConfigInvalida`. Assim `pronuncia.py` não importa `screencast.py`, e não surge import circular.
- **Escrita:** só acrescenta linhas no fim, sem reescrever o arquivo.

**3. Comando `screencast.py termos --roteiro X`.** Lista os termos arriscados das falas que ainda
não estão no glossário:
- toda palavra em caixa alta;
- maiúscula no meio da palavra;
- palavra com dígito ou com hífen junto de sigla;
- palavra da lista `TERMOS`.

Cada termo sai com `dito` e `origem`, vindos de `analisar` (a mesma função que a voz usa). Na Fase 2,
a SKILL.md propõe a forma de cada termo em menus `AskUserQuestion` de até 4 termos (opções
prováveis + Other), e o aprovado é acrescentado ao glossário.

**4. Storyboard.** A imagem ganha a faixa "Pronúncia", com uma linha por troca:
`TERMO → dito (origem)`. O gate passa a ter a opção **"Corrigir pronúncia"**, que abre os menus
da seção 3. `gravar` e `storyboard` carregam o glossário e o passam a `falada`
[visto: plugins/sw-screencast/skills/sw-screencast/scripts/screencast.py:298]. A legenda continua
com o texto original.

**5. Voz.**
- **Clonada:** ritmo 1,03 / 1,15 / 1,25 (era 1,0 / 1,12 / 1,22)
  [visto: plugins/sw-screencast/skills/sw-screencast/scripts/screencast.py:249]. O
  `CLONADA_PADRAO['ritmo']` vai para 1,15
  [visto: plugins/sw-screencast/skills/sw-screencast/scripts/voz.py:76], e `references/voz.md`
  muda junto, nas linhas 43, 52 e 70. Um `config.yml` com `ritmo` explícito continua mandando, e isso fica documentado.
- **Respiro:** o corte de silêncio
  [visto: plugins/sw-screencast/skills/sw-screencast/scripts/voz.py:142] deixa cerca de 80 ms de
  respiro **só no fim** de cada frase. A chave do cache sobe de `frases-v1` para `frases-v2`
  [visto: plugins/sw-screencast/skills/sw-screencast/scripts/storyboard.py:25], e o README avisa
  que a primeira gravação depois disso gera todas as falas de novo.
- **Comando `ouvir --frase "…" [--voz X] [--ritmo Y] [--roteiro Z]`:** gera um mp3 de teste
  passando por `falada` com o glossário. A Fase 1 ganha a opção **"Ouvir antes"** na escolha da
  voz.

## Testes (pytest)

- **Regra de sílaba:** corpus com siglas inventadas que soletram (XKQ, PRTB) e palavras reais em
  caixa alta (OK, WEB, APP, LOG, NOVO, SAIR, NÃO); nenhum termo de domínio. Os casos atuais de
  `tests/test_pronuncia.py` continuam passando, como regressão.
- **Glossário:**
  - tem prioridade sobre a lista e a regra;
  - casa só termo inteiro;
  - aceita termo com hífen e com várias palavras;
  - o texto trocado não é reprocessado;
  - NO, ON e 007 continuam texto;
  - linha inválida gera erro com o número da linha.
- **Plural de sigla:** `PDFs` sai como plural falado.
- **`termos`:** lista só o que falta no glossário, com a origem certa.
- **Storyboard:** a faixa "Pronúncia" aparece; a legenda fica com o original.
- **Voz:** ritmos da clonada; respiro presente (a duração cresce cerca de 80 ms por frase). Este
  teste simula `gerar` com um motor que não seja o `fake`, porque o `fake` não passa pelo modo
  frase a frase.
- **Smoke:** a voz fake continua passando.

## Não-objetivos

- serviço pago;
- modelo de voz novo (o pacote pt-BR foi testado e rejeitado);
- fonemas/SSML;
- glossário compartilhado entre projetos;
- treinar a voz;
- trocar o modo frase a frase.

## Restrição de simplicidade e appetite

Sem dependência nova e sem classe nova. A regra de sílaba é uma regex; o glossário é um dicionário
lido linha a linha. Appetite: um plano médio, de 6 a 9 tasks.

## Decisões

- **Voz clonada.** Contexto: amostras A/B nesta sessão. Decisão: E-112 no modelo multilíngue a
  1,15× (amostra `I-clonada-E112-115`) [usuário]. Descartadas: o pacote pt-BR, com cfg de 0 a 0,7
  e emoção de 0,35 a 0,75, que soou "travado" e "seco"; o modo fala inteira e o ruído de ambiente,
  sem ganho audível. Consequência: nenhum download novo.
- **Siglas.** Decisão: regra de sílaba ampliada + menu de `termos` [usuário]. Descartadas:
  "tem vogal" (lê siglas como palavra) e "soletrar toda sigla" (erra OK e WEB). Consequência: uma
  sigla silabável (tipo ASO) só sai certa depois de passar pelo glossário.
- **Glossário por projeto, fora do git.** Decisão do usuário: a skill não carrega domínio
  [usuário].

## Restrições verificáveis

- `grep -rniE "pcmso|\baso\b|esocial" scripts/ SKILL.md references/` na skill não acha nada.
- Nenhum `yaml` importado em `pronuncia.py`.
- `analisar` é a única fonte do texto falado: `termos`, storyboard, `gravar` e `ouvir` chamam
  `falada`/`analisar` (grep).
- A suíte inteira passa (`pytest`, `node --test tests/*.test.mjs`).

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| O respiro de 80 ms no fim deixa a emenda menos seca sem soar como corte | a emenda continua travada e a mudança vira ruído | gerar a mesma fala com v1 e v2 e o dono ouvir (task 1 do plano) |
| O Chatterbox e o edge-tts leem bem a forma escrita do glossário ("pê cê ême") | o glossário não corrige a pronúncia | amostra P2 desta sessão já soletrou certo com Francisca; repetir com a clonada no `ouvir` |

## Decisões da execução

- **Respiro:** o dono ouviu v1 × v2 (Francisca e clonada) na task 1 e escolheu a v2.
- **`termos` lê a frase inteira:** analisar o termo sozinho listava, por exemplo, um romano de
  capítulo que a voz já diz por extenso; agora `dito` e `origem` vêm das trocas da fala, e termo
  que outra regra já trocou não aparece.
- **`ouvir` grava `ouvir-<voz>-<ritmo>.mp3`**, para comparar vozes sem sobrescrever; sem `--roteiro`
  (o glossário vem da `--raiz`).
- **Aviso de cache** no CHANGELOG e em `references/voz.md`, porque o README do marketplace é gerado.
- **Nenhum termo de domínio:** o grep da restrição pegou o nome de um sistema real num comentário e
  num teste; trocado por um nome inventado.

