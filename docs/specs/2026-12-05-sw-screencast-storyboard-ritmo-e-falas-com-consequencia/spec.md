---
titulo: sw-screencast storyboard, ritmo e falas com consequência
slug: 2026-12-05-sw-screencast-storyboard-ritmo-e-falas-com-consequencia
criado: 2026-12-05
estado: concluido
---

# sw-screencast: storyboard, ritmo e falas com consequência

Melhoria da `sw-screencast` v0.1.0 (dossiê anterior: `2026-12-04-sw-screencast-demo-narrada-em-video-com-guia-e-pdf`).

## Objetivo & outcome

Hoje o dono aprova um roteiro em texto antes de qualquer ensaio [visto: plugins/sw-screencast/skills/sw-screencast/SKILL.md:91] e só descobre ritmo ruim
ou fala robótica depois de gravar. Outcome: aprovar **vendo** a demo (prints reais + tempos) pelo chat, inclusive no
celular [usuário]; nenhum passo gravado com mais de 2 s de silêncio; falas que dizem o que fazer **e onde isso afeta o sistema** [usuário].

## Como funciona

1. **Roteiro com consequência (Fase 2).** Para cada passo que grava ou muda algo, a skill lê o código do sistema e acha o
   efeito: onde o dado aparece depois (menu, lista, select, relatório), o que dispara (e-mail, status, estoque) e a regra
   que vale (obrigatório, validação, permissão). A fala diz o que fazer + onde afeta, em até 2 frases, no tom do público.
   Só entra efeito achado no código; o roteiro guarda a origem em `origem:` (opcional, ignorado na narração).
   A consequência principal da demo vira passos extras marcados `efeito: true`, que navegam até lá e destacam o item [usuário].
2. **Storyboard (nova Fase 3).** `screencast.py storyboard --roteiro X [--voz P]`:
   - roda o ensaio (prints `passos/NN.png` e tempo da ação por passo, como hoje [visto: plugins/sw-screencast/skills/sw-screencast/scripts/gravar.mjs:108]);
   - gera a voz de cada fala em `<demo>/.vozes/<sha1(motor+nome+velocidade+tom+fala)>.wav`, reaproveitando o que já existe;
   - escreve `<demo>/ritmo.json` (`id, fala_s, acao_s, alerta`) e `storyboard-NN.png`.
3. **Alertas:** `silencio` se `acao_s - fala_s > 2`; `tela_parada` se `fala_s - acao_s > 4`; senão nenhum.
4. **Ajuste automático:** a skill reescreve só as falas com alerta (alonga ou encurta mantendo o sentido), roda o
   `storyboard` de novo — só essas vozes são regeradas — no máximo 2 rodadas. O que sobrar fica marcado no quadro.
5. **Chat:** envia os PNGs (até 8 passos cada, grade 4×2, 1600 px de largura; cabeçalho com título, passos, total
   estimado e voz; quadro com print, número, fala inteira, ação resumida, "fala X s · ação Y s", selos `efeito` e de alerta)
   e pergunta **Aprovar / Ajustar / Cancelar**. Em "Ajustar", o dono comenta livre ("corta o 3", "mostra o filtro antes");
   a skill edita o `roteiro.yml`, regera e manda a imagem nova com a lista do que mudou.
6. **Gravar** usa as vozes de `.vozes/` (gera só o que faltar). `.vozes/` não é apagada no fim (só WAV, sem caminho
   absoluto), o que acelera regravar. Hoje `gravar` apaga `.tmp` no início e no fim [visto: plugins/sw-screencast/skills/sw-screencast/scripts/screencast.py:255], por isso o cache fica fora dela.

## O que muda

- Novo `scripts/storyboard.py` (cache, ritmo, divisão em páginas) e `assets/storyboard.html`; render PNG pelo mesmo padrão do `scripts/pdf.mjs`.
- `scripts/screencast.py`: subcomando `storyboard`; `gravar` lê o cache.
- `scripts/roteiro.py`: aceita `origem` e `efeito` no passo (ignorados pela gravação).
- `SKILL.md`: Fase 2 ganha "falas com consequência" (substitui a regra da linha 86); Fases 3-4 viram storyboard + ajuste.
- `references/roteiro.md`: exemplos de fala com consequência por público e o formato de `efeito`/`origem`.

## Erros

- Ensaio quebra: mesmo relatório de hoje (passo, mensagem, print).
- Voz indisponível: storyboard sai com tempo estimado (`len(fala)/14`), selo "estimado", e avisa.
- Nenhum efeito achado no código: a fala fica só no "o que fazer"; não inventa.

## Testes

pytest: chave do cache muda com voz/fala e fala igual não regera; regras de alerta nos limites (2 s e 4 s); 9 passos
geram 2 páginas; `efeito`/`origem` aceitos e fora da narração. Smoke: `storyboard` no fixture gera PNG 1600 px e
`ritmo.json`, e o `gravar` seguinte não chama o gerador de voz.

## Não-objetivos

Edição arrastando no navegador; aprender preferências do dono; velocidade de voz por passo; storyboard sem ensaio.

## Restrição de simplicidade e appetite

Sem servidor nem página interativa: PNG no chat e comentário em texto. Appetite: uma sessão (~6 tasks).

## Decisões

- **Voz real + cache** — duração exata e o gravado bate com o aprovado; descartado: estimar pelo texto (erra 10-25%) [usuário].
- **Cache em `<demo>/.vozes/`** — sobrevive ao `gravar`; descartado: `.tmp/vozes` (apagado no início do gravar).
- **Consequência principal mostrada, demais narradas** — prova o efeito sem alongar demais; descartado: só narrar, perguntar a cada demo [usuário].
- **Ajuste automático limitado a 2 rodadas** — evita laço; o resto vai para o dono decidir.

## Restrições verificáveis

| Restrição | Como checar |
|---|---|
| storyboard legível no celular | PNG com 1600 px de largura e no máximo 8 quadros |
| gravado = aprovado | smoke: `gravar` depois do `storyboard` não gera nenhuma voz nova |
| sem caminho do home na demo | grep de `/home/` em `.vozes`, `ritmo.json` e PNGs vazio |

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| Duração da voz é determinística para o mesmo texto e voz | cache não garante o ritmo aprovado | gerar a mesma fala 2× no edge-tts e comparar duração |
| O código do sistema-alvo revela onde o dado aparece | falas com consequência ficam raras | testar no fixture e num projeto real do dono |

## Revisões do spec

- **2026-12-05** — o dono acrescentou três pedidos antes da execução [usuário]:

  1. **Destaque moderno (holofote + legenda).** `destacar` aceita string (como hoje) ou
     `{ alvo, texto }`. Escurece o resto da tela (~60%), recorta o elemento com cantos arredondados
     e um anel suave animado, e mostra um balão curto com `texto` perto do elemento; entra e sai
     com fade, dura 2,5 s. Substitui o contorno laranja de 4 px de hoje
     [visto: plugins/sw-screencast/skills/sw-screencast/scripts/gravar.mjs:69]. Os campos de
     `mascarar` continuam borrados sob o holofote.
  2. **Voz sempre em português do Brasil.** Antes de gerar a voz, o texto passa por
     `pronuncia.falada()`: siglas viram letras faladas (CNPJ → cê ene pê jota), valores em real e
     porcentagem viram extenso, símbolos comuns (@, /, &) e termos em inglês usuais (login, e-mail,
     dashboard, upload) viram a forma falada em pt-BR. A legenda e o guia mantêm o texto original;
     a chave do cache usa o texto falado. A voz padrão do `config.yml` novo vira
     `pt-BR-FranciscaNeural` (só pt-BR); escolher `thalita` (multilíngue) gera um aviso de que
     palavras estrangeiras podem sair com sotaque.
  3. **Pastas por tipo e módulo.** Demos novas vão para `docs/demos/fluxo-completo/<slug>/` ou
     `docs/demos/funcionalidades/<modulo>/<slug>/`; atualização de uma funcionalidade vai para
     `<pasta da funcionalidade>/atualizacoes/<AAAA-MM-DD>-<o-que-mudou>/`. Um manifesto
     `docs/demos/demos.json` registra cada demo (`caminho, tipo, modulo, titulo, rotas, gravado_em`,
     com `rotas` tiradas dos `abrir` do roteiro). Antes de criar uma demo, a skill procura no
     manifesto uma que cubra a mesma funcionalidade e, se achar, pergunta: gravar só o vídeo da
     atualização, regravar o principal, ou os dois. A galeria `index.html` agrupa por fluxo
     completo, funcionalidades por módulo e atualizações dentro de cada funcionalidade.
     Demos antigas por data continuam aparecendo na galeria, num grupo "sem categoria".

  Restrições verificáveis novas: holofote com o balão presente no DOM durante o `destacar` e
  removido depois (teste node); `falada('CNPJ R$ 12,50')` = `'cê ene pê jota doze reais e
  cinquenta centavos'` (pytest); galeria com os três grupos a partir de um `demos.json` de teste
  (pytest). Não entra: zoom de câmera, dicionário de pronúncia por projeto, pausas variáveis.
- **2026-12-05** — o dono pediu escolher a entrega [usuário]: na Fase 1 a skill pergunta **só vídeo**
  ou **vídeo + guia** (HTML e PDF). Só vídeo pula o guia e o PDF; a demo continua no `demos.json` e
  na galeria, com o link apontando para o `demo.mp4`. Verificável: galeria liga para `demo.mp4`
  quando não há `guia.html` (pytest).
- **2026-12-09** — v0.2.1 (feita em 2026-12-05, sem spec): o ensaio espera a página carregar depois de tecla ou clique que navega; o print com zoom não espera 30 s quando o site troca o elemento; o holofote não escurece os prints seguintes do storyboard. Achado no teste na Wikipédia.
- **2026-12-09** — v0.2.2 (2026-12-05, sem spec): voz clonada com cfg 0.25, emoção 0.35 e ritmo 1.12 (ajuste E-112, escolhido de ouvido pelo dono); preencher digita no campo com foco.
- **2026-12-09** — v0.3.0 (2026-12-06, sem spec, decidido por amostras): pergunta de ritmo lento/normal/ágil (--ritmo) e fala gerada frase a frase, com pausa pela pontuação e volume igualado; falas escritas como se fala.
