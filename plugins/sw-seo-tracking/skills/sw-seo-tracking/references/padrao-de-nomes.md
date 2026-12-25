# Padrão de nomes dos eventos

Um evento tem um nome só no código. O catálogo diz como ele se chama em cada destino.

## As regras

1. **Formato.** Minúsculas, números e `_`, começando por letra, em inglês, até 40 caracteres. É a regra do destino
   mais rígido (GA4), então o mesmo nome serve em todos.
2. **Evento que o Google já nomeia usa o nome do Google.** Compra é `purchase`, cadastro é `sign_up`, contato
   comercial é `generate_lead`. A lista está em [`destinos/ga4.md`](destinos/ga4.md).
3. **Evento próprio: objeto + ação no passado.** O objeto primeiro junta os eventos do mesmo assunto na lista; o
   passado diz que o fato já aconteceu.
4. **Área do sistema é parâmetro, não prefixo.** `track('search', { area: 'help' })`.
5. **Genérico é proibido.** `click`, `button_click`, `link_click`, `event`, `action`, `interaction`, `submit` e
   `view` não dizem o que aconteceu. Pergunte o que a ação significa.
6. **Parâmetro no mesmo formato.** `plan_slug`, `order_id`. Dinheiro vai em `value` + `currency`.
7. **Sem dado pessoal.** Ver [`dado-pessoal.md`](dado-pessoal.md).
8. **Idioma.** Evento, parâmetro e chave do catálogo em inglês; a `description` em português.

## Certo e errado

| Errado | Certo | Regra |
|---|---|---|
| `ReportModalOpen` | `report_modal_opened` | 1 e 3 |
| `open_report_modal` | `report_modal_opened` | 3 |
| `report_modal_open` | `report_modal_opened` | 3 |
| `Purchase` no código | `purchase` (a Meta recebe `Purchase` pelo catálogo) | 2 |
| `complete_registration` | `sign_up` | 2 |
| `order_completed` | `purchase` | 2 |
| `help_search` | `search` com `{ area: 'help' }` | 4 |
| `button_click` | `plan_selected`, `coupon_applied` | 5 |
| `checkout_started` | `begin_checkout` | 2 |
| `{ planSlug: 'pro' }` | `{ plan_slug: 'pro' }` | 6 |
| `{ price: 79.9 }` | `{ value: 79.9, currency: 'BRL' }` | 6 |

## Como escolher o objeto e a ação

- Antes de inventar um nome, veja na lista do Google se o fato já tem um (regra 2 vem antes da 3).
- O objeto é a coisa da tela ou do negócio: `report`, `plan`, `newsletter`, `coupon`, `source`.
- A ação é o que aconteceu com ela: `opened`, `closed`, `selected`, `subscribed`, `applied`, `clicked`, `shown`.
- Clique que tem consequência leva o nome da consequência: `plan_selected`, não `plan_button_clicked`.
- Dois eventos para o mesmo fato viram um só; os dois nomes antigos vão para `previous_names`.

## O que o script confere e o que é julgamento

`scripts/checar.py` acusa formato, tamanho, prefixo reservado, genérico, nome da Meta usado no lugar do nome do
Google, tradução, dado pessoal, evento fora do catálogo e parâmetro que o catálogo não prevê. A forma "objeto + ação no passado", a área no nome e o evento duplicado são
julgamento: ele não acusa, você confere.
