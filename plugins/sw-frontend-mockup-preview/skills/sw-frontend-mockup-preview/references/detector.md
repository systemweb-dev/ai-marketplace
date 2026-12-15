# O detector anti-slop

Como ler e tratar a saída do `scripts/detectar.py` (passo 4b).

- **Falha**: conserte antes de servir. Não entregue um mockup com falha do detector.
- **Aviso**: decida olhando o brief (três colunas iguais podem ser a resposta certa para uma
  tabela de preços).
- **Exceção que o brief justifica** (um mundo neobrutalista pede sombra dura) é declarada no
  próprio HTML, e o detector a relata como **ignorada**, nunca a cala:
  `<!-- detector: ignorar sombra-dura -->`. Ignorar para ficar verde é o mesmo que não rodar.

Ele só olha o **design**: a marcação dentro de cada elemento `.variation` (incluindo
`placeholder`, `aria-label` e as classes utilitárias, como as do Tailwind) e o CSS fora da
casca do harness — tokens incluídos. A casca nunca gera achado. Um knob declarado que nenhum
CSS usa também aparece (`knob-sem-efeito`). Rode de novo depois de mudanças grandes no passo 6.

A exceção vale para o arquivo inteiro; a justificativa vai depois da lista, entre parênteses:
`<!-- detector: ignorar sombra-dura (mundo neobrutalista) -->`. Os achados suprimidos continuam
listados, com linha, sob **IGNORADAS**. Saída **1** = o detector não conseguiu rodar (arquivo
ilegível, ou a declaração cita uma regra que não existe).
