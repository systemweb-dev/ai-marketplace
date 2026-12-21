# `resumo.json` — o texto do relatório por público

Fica na pasta da rodada, ao lado do `resultado.json`. O script monta os formatos; o texto é seu.

```json
{ "publico": "gestor", "veredito": "nao liberar", "recomendacao": "Corrigir o checkout antes de liberar.",
  "achados": [{ "titulo": "Pagamento não conclui no mobile", "impacto": "o cliente não consegue pagar",
                "fluxo": "Checkout", "tela": "mobile" }] }
```

| Campo | Valores |
|---|---|
| `publico` | `gestor` (quem decide), `cliente`, `tecnico` (equipe técnica) |
| `veredito` | `liberar`, `liberar com ressalvas`, `nao liberar` |
| `recomendacao` | uma frase: o próximo passo |
| `achados` | lista (pode ser vazia) de `titulo` e `impacto`; `fluxo` e `tela` puxam o print da falha |

**Como escrever.** Para `gestor` e `cliente`, sem jargão: nada de seletor, status HTTP, console ou nome de arquivo;
o impacto é o que a pessoa perde ("o cliente não consegue pagar"). Um achado por problema, do mais grave para o
menor. Para `tecnico`, pode citar o motivo, o erro e a URL; console, rede e largura entram sozinhos. Falha por "a
tela mudou" não é achado de sistema: diga isso na recomendação ("ajustar o teste do cadastro").
