---
titulo: sw-screencast: estilos de fala
slug: 2026-12-10-sw-screencast-estilos-de-fala
criado: 2026-12-10
estado: concluido
---

# sw-screencast: estilos de fala

> Dossiê deste trabalho. `spec.md` é a fonte da verdade do design; `plan.md` é o passo a
> passo de execução; `referencias/` guarda o material de apoio (prints, PDFs, diagramas).
> Trabalho anterior: [pronúncia genérica e voz mais solta](../2026-12-10-sw-screencast-pronuncia-generica-e-voz-mais-solta/spec.md).

## Objetivo & outcome

A fala "para meio robô" entre as frases, e falta um tom de conversa, de alguém explicando [usuário].
Hoje cada frase é gerada sozinha e leva uma pausa fixa conforme a pontuação
[visto: plugins/sw-screencast/skills/sw-screencast/scripts/voz.py:115]. **Outcome:** quem grava
escolhe entre 4 estilos de fala (Conversa, Tutorial, Apresentação e Direto), cada um com o jeito de
escrever, as pausas, a junção de frases, a expressividade e o ritmo, decididos de ouvido nas
amostras A a D desta sessão [usuário].

## Design

**1. Tabela de estilos** em `scripts/screencast.py`, com os valores das amostras aprovadas:

| Estilo | ritmo | emocao (clonada) | pausa_ponto | juntar (caracteres) |
|---|---|---|---|---|
| `conversa` | normal | 0,45 | 0,20 s | 130 |
| `tutorial` | lento | 0,35 | 0,50 s | 0 |
| `apresentacao` | agil | 0,55 | 0,30 s | 90 |
| `direto` | agil | 0,30 | 0,25 s | 0 |

- **Público → estilo:** `ESTILO_DO_PUBLICO = {interno: conversa, cliente: tutorial, apresentacao: apresentacao}`.
- **Ritmo:** vem do estilo, pela tabela de ritmo que já existe
  [visto: plugins/sw-screencast/skills/sw-screencast/scripts/screencast.py:313]. Na clonada, ágil é
  1,25×; a amostra C usou 1,2×, e a diferença foi aceita.
- **Expressividade:** `emocao` só vale para o motor chatterbox. As vozes edge-tts e piper usam só
  a pausa e a junção.

**2. Onde se escolhe.**
- **No roteiro:** `roteiro.yml` aceita `estilo:`, que é opcional. O valor fica num campo novo
  `estilo` do `Roteiro`, ao lado de `publico`
  [visto: plugins/sw-screencast/skills/sw-screencast/scripts/roteiro.py:79].
- **No comando:** `--estilo` no `storyboard`, no `gravar` e no `ouvir` passa por cima do roteiro.
- **Sem estilo:** vale o sugerido pelo `publico` do roteiro. No `ouvir`, que não tem roteiro, vale o
  `publico_padrao` do config.yml
  [visto: plugins/sw-screencast/skills/sw-screencast/scripts/screencast.py:159], e o mp3 vira
  `ouvir-<voz>-<estilo>-<ritmo>.mp3`, para não sobrescrever o de outro estilo.
- **Ordem de prioridade:** `--ritmo` > o que está escrito em `voz:` no config.yml > estilo > preset
  [usuário].
  - "Escrito no config.yml" é a chave (`ritmo`, `emocao`, `velocidade`, `tom`) que veio de
    `cfg['voz']` e continua na voz depois de `escolher_voz`.
  - Com `--voz <preset>`, `escolher_voz` só aproveita `amostra` do config, como hoje
    [visto: plugins/sw-screencast/skills/sw-screencast/scripts/screencast.py:327]. Nesse caso o
    estilo vence o preset: a Francisca deixa os -5% do preset e assume o ritmo do estilo.
- **Estilo inválido:** um estilo fora dos 4 gera `ConfigInvalida` com a lista dos válidos.
- **Na voz:** `aplicar_estilo(voz, estilo, ritmo, escritos)` fica em `scripts/screencast.py` e é
  chamada logo depois de `escolher_voz`, no lugar do `aplicar_ritmo` que ela faz hoje. Ela devolve a
  voz com `pausa_ponto`, `juntar`, `emocao` (só no chatterbox e só se não estiver escrita) e o
  ritmo resolvido pela ordem acima. `escritos` é o conjunto de chaves vindas do config.yml.

**3. Na voz** (`scripts/voz.py`):
- **Divisão em blocos:** `dividir_frases(texto, pausa_ponto=0.35, juntar=0)` quebra o texto por
  pontuação, como hoje [visto: plugins/sw-screencast/skills/sw-screencast/scripts/voz.py:118], e
  junta frases seguidas enquanto o bloco somado couber em `juntar`. Uma frase maior que `juntar`
  vira um bloco sozinha. Dentro do bloco, a pontuação fica no texto e a voz faz a pausa sozinha.
  A pausa depois de um bloco vem da pontuação da **última frase** dele.
- **Pausa depois de cada bloco:**
  - ponto: `pausa_ponto`;
  - "!" e "?": `pausa_ponto` + 0,1 s;
  - reticências: 0,15 s;
  - outra pontuação: 0,25 s, como hoje;
  - último bloco: 0.
- **Valores padrão:** com `pausa_ponto=0.35` e `juntar=0`, a saída é idêntica à de hoje.
- **Na geração:** `gerar_fala` lê os dois valores das opções da voz.
- **Cache:** a chave inclui `pausa_ponto` e `juntar` para todos os motores e sobe para `frases-v3`
  [visto: plugins/sw-screencast/skills/sw-screencast/scripts/storyboard.py:26]. O `emocao` e o
  `ritmo` da clonada já entram pela `ajustes_clonada`.

**4. No texto da skill.**
- **Fase 1 (SKILL.md):** a pergunta **Estilo**, com os 4 estilos, entra no lugar do papel do
  Público de mudar o tom. A opção sugerida pelo público vem marcada. O Ritmo vira um ajuste
  opcional, com "manter o do estilo" como padrão.
- **`references/roteiro.md`:** a seção "Falas por público" vira "Falas por estilo", com uma regra
  de escrita e um exemplo por estilo (os textos das amostras):
  - **Conversa:** "você", "olha" e "repara", frases encadeadas com vírgula;
  - **Tutorial:** "primeiro… depois… por último";
  - **Apresentação:** o ganho antes do clique;
  - **Direto:** a ação e o efeito, sem enfeite.
- **Storyboard:** o rótulo mostra o estilo ("clonada · conversa").

## Testes (pytest)

- **Junção:** `dividir_frases` junta frases dentro do limite e respeita a pausa de cada estilo. Com
  os valores padrão, a saída fica igual à de hoje (os testes atuais continuam valendo).
- **Prioridade:**
  - o público sugere o estilo;
  - o `--estilo` vence o roteiro;
  - o `--ritmo` vence tudo;
  - `ritmo` ou `emocao` escritos no config.yml vencem o estilo;
  - o estilo vence o preset (Francisca sem os -5%);
  - `emocao` só vale para o chatterbox.
- **`ouvir`:** usa o `publico_padrao` quando não recebe `--estilo`, e o nome do mp3 inclui o estilo.
- **Cache:** a chave muda com `pausa_ponto` e com `juntar`.
- **Erro:** um estilo desconhecido é recusado com a lista.
- **Roteiro:** um roteiro com `estilo:` carrega; sem o campo, fica `None`.
- **Smoke:** a voz fake continua passando.

## Não-objetivos

- estilo além dos 4;
- trocar a voz ou o modelo;
- reescrever sozinho as falas de roteiros já existentes;
- estilo diferente por capítulo ou por passo.

## Restrição de simplicidade e appetite

Uma tabela e uma função a mais, sem classe nova e sem dependência nova. Appetite: plano pequeno ou
médio, com 5 a 7 tasks.

## Decisões

- **Estilo assume o tom.** Contexto: Público e Ritmo já mexiam no tom e na velocidade, e três
  escolhas soltas permitiriam combinações que brigam (Tutorial com ritmo ágil). Decisão: o público
  só sugere o estilo, e o ritmo vira ajuste opcional [usuário]. Descartada: três perguntas
  independentes. Consequência: um roteiro antigo de público interno passa a soar como Conversa na
  próxima regravação.
- **Juntar frases curtas** em vez de gerar a fala inteira de uma vez. A amostra A (2 blocos) soou
  "solta" [usuário], e manter blocos limita o tamanho que vai para o motor.

- **Prioridade com o config.yml.** Decisão: o que o dono escreveu em `voz:` no config.yml vence o
  estilo, e o estilo vence o preset [usuário]. Descartada: o estilo vencer sempre, porque ignoraria o
  ajuste fino da voz clonada. Consequência: `references/voz.md` passa a explicar essa ordem.

## Restrições verificáveis

- Com `pausa_ponto=0.35` e `juntar=0`, `dividir_frases` devolve exatamente o mesmo que a versão
  atual para os casos de `tests/test_voz.py`.
- A suíte inteira passa (`pytest`, `node --test tests/*.test.mjs`, `tests/smoke.sh`).

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| Juntar frases também soa bem nas vozes edge-tts (Francisca, Antonio), não só na clonada | a Conversa só melhora na clonada | gerar a amostra A com Francisca e Antonio e o dono ouvir (task 1 do plano) |

## Decisões da execução

- **Junção em todas as vozes.** A suposição foi validada no spike (Task 1): o dono ouviu a Francisca e o Antonio, juntados e frase a frase, e escolheu juntar em todas.
- **Ajuste fino da clonada com `--voz clonada`.** O spec dizia que, com preset, só a `amostra` do config vale. Isso anulava a decisão "config.yml vence" no caminho que a skill usa. Agora, com o config em `motor: chatterbox`, o `cfg`, a `emocao` e o `ritmo` escritos continuam valendo com `--voz clonada` e com `--voz-clonada` (achado do code review).
- **Chaves de ritmo uma a uma.** Um `tom` escrito sozinho no config não impede mais a velocidade do estilo. Cada uma das chaves `ritmo`, `velocidade` e `tom` vale sozinha.
- **`ouvir`.** Quando o ritmo vem do config, o mp3 se chama `ouvir-<voz>-<estilo>-config.mp3`.
- **Ordem da Fase 1.** O Estilo vai na 1ª chamada, junto com Formato, Público e Voz, porque o "Ouvir antes" já precisa dele. A Tela foi para a 2ª chamada, junto com Ritmo e Entrega.
- **Storyboard.** Estilo e voz são validados antes do ensaio, para que um `estilo:` errado no roteiro dê erro na hora.
