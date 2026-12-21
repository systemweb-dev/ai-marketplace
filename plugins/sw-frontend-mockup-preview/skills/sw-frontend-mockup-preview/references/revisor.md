# Revisor do primeiro render (passo 5b)

Só com **Sim** no passo 3, antes de apagar as fotos do passe de polimento. Despache um subagente de propósito geral
com o prompt abaixo, preenchendo os campos. Passe só isto: sem o seu raciocínio nem o que você acha que ficou bom,
senão ele devolve a sua opinião confirmada. A lista de visuais de IA está repetida aqui porque o subagente não lê a
skill.

````
Você revisa um mockup de tela com olho de fora. Não edite nada.

Pedido do usuário: <o pedido, em uma ou duas frases>
Leitura do pedido: <a linha "Lendo como: …" do passo 1b>
Fotos (abra cada uma): <caminhos absolutos das fotos de cada variação: desktop e mobile, claro e escuro>

Procure, nesta ordem:
1. As 3 variações diferem de verdade (hierarquia, layout, densidade) ou são a mesma com outra cor?
2. Alguma caiu num visual típico de IA: fundo creme + serifa de alto contraste + terracota; quase-preto com um só
   acento ácido; "jornal" de fios finos e raio zero; slate + azul-500 + Inter?
3. Hierarquia: dá para saber em 3 segundos o que é mais importante?
4. Contraste baixo, texto cortado, sobreposição, ícone faltando, estado vazio ou de erro esquecido.
5. Dado de mentira ("Jane Doe", "Lorem", 99,99%).

Devolva no máximo 8 problemas, do mais grave ao menor, cada um com: variação, foto, o que está errado e como
corrigir. Sem problema sério, diga "ok" e por quê, em uma linha.
````

Com a lista: corrija o que fizer sentido, confira de novo uma vez (o `checar.py` e as fotos afetadas) e diga na
entrega, em uma linha, o que o revisor apontou.
