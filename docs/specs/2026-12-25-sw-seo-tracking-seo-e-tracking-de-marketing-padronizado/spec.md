---
titulo: sw-seo-tracking: SEO e tracking de marketing padronizado
slug: 2026-12-25-sw-seo-tracking-seo-e-tracking-de-marketing-padronizado
criado: 2026-12-25
estado: aprovado
tipo: mapa
---

# Mapa — sw-seo-tracking: SEO e tracking de marketing padronizado

**Objetivo geral:** uma skill, `sw-seo-tracking`, que deixa o tracking de marketing e o SEO de qualquer aplicação web no padrão: um nome por evento no código, traduzido para o nome oficial de cada destino, sem dado pessoal nos eventos; e as páginas com o que o buscador precisa para achar e entender cada uma. Ela confere o código e corrige com o sim do dono.

## Fatias

| # | Fatia | Entrega | Depende de | Estado | Dossiê | Impacto |
|---|---|---|---|---|---|---|
| 1 | Tracking: auditar e padronizar | a skill nasce: identifica os destinos do projeto (GA4, Meta, Umami), lista os eventos, acusa nome misturado e dado pessoal, e corrige com o sim: um nome no código e um arquivo que traduz para cada destino | nada | concluido | [2026-12-25-sw-seo-tracking-tracking-auditar-e-padronizar](../2026-12-25-sw-seo-tracking-tracking-auditar-e-padronizar/spec.md) | |
| 2 | Tracking: adicionar destinos | oferece ligar destinos novos (TikTok, LinkedIn, Google Ads e outros) na mesma fachada, pedindo o identificador público de cada um | 1 | a fazer | | o LinkedIn usa número de conversão em vez de nome: a tradução precisa aceitar "nome -> número" |
| 3 | Tracking: migrar o histórico | tabela "nome velho -> nome novo" e, no Umami auto-hospedado, o comando que renomeia o passado, com backup antes; nos outros destinos, o aviso do que ficou com o nome velho | 1 | a fazer | | |
| 4 | SEO: conferir o código | a segunda parte: acusa página sem título, descrição ou canonical, tela sem `<h1>`, rota pública fora do sitemap e falta de dado estruturado; a pergunta inicial "tracking, SEO ou ambos" passa a existir | 1 | a fazer | | |

## Decisões que valem para todas as fatias

Todas vieram do dono, na exploração de 2026-12-25 `[usuário]`:

- **Uma skill só**, com duas partes; no começo ela oferece tracking, SEO ou ambos.
- **Agnóstica:** vale para qualquer aplicação web. Nada depende de um framework específico; ela descobre como o projeto faz e segue o jeito dele.
- **Um nome no código, tradução por destino:** o código chama um nome só; um arquivo único diz o nome oficial em cada destino.
- **Só envio pelo navegador.** A skill lida apenas com identificadores públicos (ID de medição, ID do pixel). Nenhum token de servidor, nenhum segredo.
- **Dado pessoal fora dos eventos:** nos parâmetros só vão ids internos (id, uuid, id de pedido ou de fatura) e dados do negócio (valor, moeda, plano). E-mail, nome, telefone, documento e texto digitado pelo usuário não vão.
- **Histórico só onde dá:** renomear o passado apenas no Umami auto-hospedado, com backup. Nos outros destinos o nome muda daqui para frente e a skill avisa.
- **Só cobra o que tem fonte oficial.** Número de costume (como "descrição de até 160 caracteres") não vira regra.
- **Nada é alterado sem o sim do dono**, e toda decisão é por menu.

## Fora do mapa

- Envio de eventos pelo servidor (API de Conversões e equivalentes) e qualquer token secreto.
- Consentimento de cookies (LGPD) e o canal de e-mail embaralhado das plataformas de anúncio.
- Abrir o site no ar, medir velocidade, pesquisar palavras-chave e reescrever conteúdo.
- Configurar o painel das plataformas (criar propriedade, conversão ou campanha).
