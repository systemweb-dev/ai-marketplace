# O detector anti-slop

Como ler e tratar a saída do `scripts/detectar.py` (passo 4b).

- **Falha**: conserte antes de servir. Não entregue um mockup com falha do detector.
- **Aviso**: decida olhando o brief (três colunas iguais podem ser a resposta certa para uma
  tabela de preços).

Ele só olha o **design**: a marcação dentro de cada elemento `.variation` (incluindo
`placeholder`, `aria-label` e as classes utilitárias, como as do Tailwind) e o CSS fora da
casca do harness — tokens incluídos. A casca nunca gera achado. Um knob declarado que nenhum
CSS usa também aparece (`knob-sem-efeito`). Rode de novo depois de mudanças grandes no passo 6.

**Exceção que o brief justifica** (um mundo neobrutalista pede sombra dura; uma tabela de preços em três
planos pede três colunas): declare no próprio HTML, com a justificativa depois da lista, entre parênteses:
`<!-- detector: ignorar sombra-dura (mundo neobrutalista) -->`. Vale para o arquivo inteiro, e os achados
suprimidos continuam listados, com linha, sob **IGNORADAS**. Ignorar para ficar verde é o mesmo que não rodar.

Saída **1** = o detector não conseguiu rodar (arquivo
ilegível, ou a declaração cita uma regra que não existe).
