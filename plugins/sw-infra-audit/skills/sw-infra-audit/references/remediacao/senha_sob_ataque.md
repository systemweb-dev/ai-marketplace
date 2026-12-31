---
regra: senha_sob_ataque
titulo: Servidor aceita senha e está sendo atacado
severidade_padrao: medium
---

## Por que importa

Programas testam senhas o dia inteiro. Enquanto o servidor aceitar senha, uma senha fraca ou vazada em
outro lugar basta para alguém entrar. Com chave, adivinhar não funciona.

## Como resolver

1. Teste a entrada com chave numa segunda janela, sem fechar a primeira:
   `ssh -o PasswordAuthentication=no -o KbdInteractiveAuthentication=no usuario@servidor`.
2. Só se ela funcionar, ponha no `/etc/ssh/sshd_config` (ou num arquivo de `/etc/ssh/sshd_config.d/`):
   `PasswordAuthentication no` e `KbdInteractiveAuthentication no`.
3. Confira o arquivo com `sshd -t` e recarregue: `systemctl reload ssh` (em algumas distribuições, `sshd`).
4. Se possível, deixe o SSH acessível só pela VPN.

## Como confirmar

`sshd -T`, como root, mostra `passwordauthentication no` e `kbdinteractiveauthentication no`, e a entrada
com chave continua funcionando numa janela nova.

## Quando NÃO fazer

Não desligue a senha antes de testar a chave: você pode ficar trancado do lado de fora. Se alguém da
equipe ainda entra por senha, cadastre a chave dessa pessoa primeiro.
