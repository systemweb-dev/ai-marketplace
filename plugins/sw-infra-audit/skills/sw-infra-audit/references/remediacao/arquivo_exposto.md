---
regra: arquivo_exposto
titulo: Site entregou arquivo secreto
severidade_padrao: critical
---

## Por que importa

Esses arquivos guardam senhas de banco, chaves de serviços ou o código do site. Quem recebeu pode usar tudo
o que estava escrito nele, mesmo depois que o arquivo sair do ar.

## Como resolver

1. Troque primeiro as senhas e chaves que estavam no arquivo: banco, e-mail, pagamento, armazenamento. Bloquear o
   endereço não desfaz o que já foi copiado.
2. Bloqueie o endereço no site ou no proxy, para responder "não encontrado".
3. Tire o arquivo da pasta pública. No caso de `.git`, publique só o resultado do build, e não a pasta do código.
4. Procure uso estranho das contas e serviços daquele arquivo desde a primeira data acima.
5. Conte à skill que já tratou: ela registra o horário e só volta a avisar se o site entregar de novo.

## Como confirmar

Abra o endereço do arquivo no site, numa janela anônima. O esperado é "não encontrado". O aviso continua nas
próximas auditorias até você dizer que já tratou ou que foi alarme falso.

## Quando NÃO fazer

Não apague o arquivo sem antes anotar quais senhas e chaves estavam nele: é essa lista que diz o que trocar.
