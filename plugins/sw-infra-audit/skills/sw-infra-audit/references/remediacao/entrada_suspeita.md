---
regra: entrada_suspeita
titulo: Possível invasão
severidade_padrao: critical
---

## Por que importa

Se não foi você, essa pessoa tem acesso ao servidor com a conta que usou. Pode ler os dados, instalar
programas e criar outra porta de entrada para voltar depois.

## Como resolver

1. Confirme se o endereço e o horário são seus ou de alguém da equipe. Se forem, diga isso na próxima
   conversa com a skill: ela registra e não cobra mais esta entrada.
2. Se não forem, tire o servidor da internet antes de mexer nele, sem desligar: desligar apaga pistas.
3. Troque a senha da conta usada e as senhas e chaves que estavam guardadas nesse servidor.
4. Confira quem pode entrar por chave (`~/.ssh/authorized_keys` de cada conta) e as tarefas agendadas
   (`crontab -l` e `/etc/cron.d`). Apague o que ninguém reconhece.
5. Se a conta era `root`, considere recriar o servidor a partir de um backup anterior à entrada.
6. Aceite só chave no SSH: `PasswordAuthentication no` e `KbdInteractiveAuthentication no`.

## Como confirmar

`last -i` no servidor não mostra outra entrada desse endereço. O aviso continua nas próximas auditorias
até você dizer que foi você ou que já tratou.

## Quando NÃO fazer

Não apague registros nem reinstale antes de guardar uma cópia do disco, se você precisar provar o que
aconteceu a um cliente ou à polícia.
