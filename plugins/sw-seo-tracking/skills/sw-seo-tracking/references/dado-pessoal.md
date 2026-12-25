# Dado pessoal nos eventos

O que identifica a pessoa fora do sistema não vai em parâmetro de evento. O contrato do Google Analytics proíbe o
envio de dado pessoal, inclusive em URL, título, parâmetro e identificador de usuário
(<https://support.google.com/analytics/answer/6366371>, conferido em 2026-12-25).

| Vai | Não vai |
|---|---|
| id interno (`user_id`), uuid | e-mail, nome, apelido de login |
| id de pedido, de fatura, de assinatura | telefone, WhatsApp |
| valor, moeda, plano, cupom | CPF, RG, outro documento |
| página, área, posição do botão | endereço, data de nascimento |
| | senha, token |
| | texto que a pessoa digitou (busca, formulário), sem limpar |

## Chaves que denunciam

O inventário aponta a chave que contém `email`, `phone`, `telefone`, `celular`, `whatsapp`, `address`, `endereco`,
`birthdate`, `birthday`, `nascimento`, `password`, `senha` ou `documento` (em qualquer forma: `userEmail`,
`USER_EMAIL`, `emails`), a que tem `mail`, `cpf`, `rg`, `cnpj`, `token` ou `login` como palavra inteira, e o nome
de pessoa (`user_name`, `full_name`, `lastname`, `customer_name`, `nome_cliente`, `nome_completo`).

Passa a chave que é sim ou não ou que fala do dado sem carregá-lo: começa com `has_` ou `is_`, ou termina em
`_sent`, `_verified`, `_confirmed`, `_enabled`, `_count`, `_status` ou `_at`. `name` sozinho também passa.

Ele olha a chave, não o valor. Confira você:

- valor de campo de formulário indo como parâmetro (`{ query: input.value }`);
- URL completa como parâmetro quando ela carrega e-mail ou token;
- objeto de usuário inteiro espalhado no evento (`...user`).

## Como corrigir

Troque o dado pessoal pelo id interno: `{ user_email: user.email }` vira `{ user_id: user.uuid }`. Havendo uuid,
prefira-o ao id sequencial, que revela quantos usuários existem.

Texto digitado (`{ query: input.value }`): tire o parâmetro. Se o usuário disser que precisa do termo, pergunte
antes e só mantenha limpo (sem e-mail, sem número de documento, cortado em tamanho fixo); o script não vê isso. O que a fachada acrescenta a todo evento é o
primeiro lugar a olhar: um erro ali vai em todos.
