# Passe de polimento: como tratar cada achado e tirar as fotos

Detalhe do passo 5b.

## Como tratar cada achado do `checar.py`

- **Clique morto:** dê destino ("Ações e destinos", passo 4) ou, se for de propósito, `data-checar="ignorar"`.
- **Passa da tela:** o layout não reflui nessa largura; corrija com `@container`, `minmax`, `flex-wrap` ou
  rolagem própria (`overflow-x: auto`) no contêiner da tabela.
- **Aviso de largura (1920 px):** o conteúdo usa menos de 80% da tela. O padrão é ocupar a tela; coluna
  estreita só no modo *ler*.
- **Aviso de não alcançado:** o botão nunca ficou visível; confira se a tela dele tem caminho.

## As fotos

```bash
google-chrome --headless=new --disable-gpu --no-sandbox --hide-scrollbars \
  --window-size=1280,900 --virtual-time-budget=1500 \
  --screenshot=/tmp/mockup-preview/<slug>/v1-desk.png "file:///tmp/mockup-preview/<slug>/index.html?limpo=1&v=1"
# mobile: "&vw=mobile" (a janela mínima do headless é 500 px; a moldura fica em 390); escuro: "&theme=dark"; outra variação: "&v=2"
```

Olhe cada foto com o olho de quem vai usar: hierarquia clara, ritmo de espaçamento, alinhamento, contraste,
estados vazios e de erro, nenhum ícone faltando, nada cortado. Confira contra `references/piso-e-recusas.md`.
