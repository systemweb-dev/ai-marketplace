# Privacidade nas demos

- **Alvo:** só `localhost`, `127.0.0.1` ou um host em `alvo.hosts_permitidos`. Fora disso, pare e pergunte.
  Produção nunca.
- **Credencial:** só no `.env` da raiz do projeto, lida por nome (`usuario_env`, `senha_env`). Nunca
  em `roteiro.yml`, fala, legenda, log ou mensagem.
- **Login fora do vídeo:** feito antes, num contexto sem gravação; a sessão fica em
  `docs/demos/.auth/<host>.json`. Para 2FA/SSO: `npx playwright@1.65.2 codegen --save-storage=docs/demos/.auth/<host>.json <url>` uma vez.
- **Dado real em homologação:** liste os seletores em `mascarar:` do roteiro (CPF, e-mail, nome de
  cliente); saem borrados no vídeo, nos prints e no PDF.
- **Dado fictício:** use `{{rodada}}` nos valores digitados, para não colidir entre gravações.
- **Git:** `docs/demos/` inteiro fica no `.gitignore` do projeto.
- **Voz:** a amostra fica em `~/.config/sw-screencast/voz/`, nunca dentro de uma demo que vai ser zipada.
- **edge-tts:** envia o texto das falas para a Microsoft; não use com falas que citem cliente ou codinome.
