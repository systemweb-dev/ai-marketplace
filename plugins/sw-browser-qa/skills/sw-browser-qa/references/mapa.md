# `docs/e2e/mapa.md` — o mapa do sistema

Você escreve a partir do que o `QA telas` imprimiu.

```markdown
# Mapa do sistema
> feito em 2026-12-21 · commit a1b2c3d · alvo http://localhost:8080

| Tela | O que faz | Ações | Abriu | Fluxo |
|---|---|---|---|---|
| /clientes | lista e busca clientes | Novo cliente, Buscar | ✓ | Cadastro de cliente |
| /clientes/{id} | detalhe e edição do cliente | Salvar, Excluir | ✓ (via /clientes/7) | — |
| /pedidos/{id} | — | — | ✗ precisa de id | — |
```

- **Cabeçalho:** a data, o commit (`git rev-parse --short HEAD`) e o alvo conferido.
- **Tela:** a rota como está no código, com `{id}`.
- **O que faz:** uma frase a partir do título, dos botões e dos campos. Sem inventar regra de negócio; na dúvida, `—`.
- **Ações:** os botões que fazem algo (não "Fechar" nem "Voltar").
- **Abriu:** `✓`, `✓ (via <url usada no {id}>)` ou `✗ <motivo>`. `redirecionou para /login` em várias telas é falta de
  login: configure o `login` do `fluxos.yml` e rode de novo, em vez de mapear a tela de login.
- **Fluxo:** o nome do fluxo do `fluxos.yml` que passa por essa tela (`abrir` ou navegação até ela); `—` quando
  nenhum: é o que falta testar.
