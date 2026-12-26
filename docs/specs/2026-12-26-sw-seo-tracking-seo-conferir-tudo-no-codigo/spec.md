---
titulo: sw-seo-tracking: SEO conferir tudo no código
slug: 2026-12-26-sw-seo-tracking-seo-conferir-tudo-no-codigo
criado: 2026-12-26
estado: concluido
mapa: 2026-12-25-sw-seo-tracking-seo-e-tracking-de-marketing-padronizado
fatia: 4
---

# sw-seo-tracking: SEO conferir tudo no código

> Dossiê deste trabalho. `spec.md` é a fonte da verdade do design; `plan.md` é o passo a
> passo de execução; `referencias/` guarda o material de apoio (prints, PDFs, diagramas).

[Mapa](../2026-12-25-sw-seo-tracking-seo-e-tracking-de-marketing-padronizado/spec.md) · fatia 4 de 4. As "Decisões que valem para todas as fatias" do mapa estão fechadas e não se repetem aqui.

## Objetivo & outcome

Dar à `sw-seo-tracking` a segunda parte: num projeto web qualquer, conferir no código tudo o que o buscador e as buscas por IA precisam, mostrar o que falta em dois níveis e corrigir com o sim do dono. Resultado esperado: toda página pública com título, descrição e canonical próprios, rastreamento sem bloqueio acidental, `llms.txt` válido e dado estruturado correto.

A dor: quem usou a 0.1.0 reclamou que ela não analisa título, descrição nem schema `[usuário]`. A skill hoje declara que não faz SEO `[visto: plugins/sw-seo-tracking/skills/sw-seo-tracking/SKILL.md:12]`.

## O que ela confere

**Problema** tem fonte oficial (ou é regra da casa, dita como tal). **Opcional** é costume do mercado e nunca conta como erro. Cada regra fica em `references/seo/` com o link da fonte e a data da leitura; a que não for confirmada na fonte durante a construção cai para Opcional.

| Grupo | Problema | Opcional |
|---|---|---|
| Cada página | sem `<title>` ou título repetido; sem descrição ou descrição repetida; canonical ausente, duplicado ou apontando para outra página; sem viewport; imagem sem texto alternativo; link que não é `<a href>` | sem `<h1>` ou mais de um; sem `<html lang>`; tamanho de título e descrição |
| Compartilhamento | Open Graph incompleto (título, descrição, imagem, endereço) | marcas do X/Twitter |
| Rastreamento | `robots.txt` bloqueando o site ou arquivos de estilo e script; sitemap com rota inexistente ou rota pública fora dele; `noindex`/`nosnippet` em página pública (pergunta se é de propósito); `hreflang` sem a volta, quando o site usa idiomas | site sem sitemap; site sem `robots.txt` |
| Busca por IA | `llms.txt` ausente, fora do formato ou com link para rota inexistente (regra da casa); robô de busca de IA bloqueado | bloqueio de robô de treino: só informa |
| Dado estruturado | JSON-LD que não é JSON válido; campo obrigatório faltando no tipo usado; marcação de conteúdo que não aparece na tela | tipo fora da lista do Google (FAQ, HowTo); página sem dado estruturado, com sugestão de tipo |

Fatos lidos na fonte em 2026-12-26:

- O Google não usa `llms.txt` e diz que o arquivo não ajuda nem atrapalha; não há requisito extra para as respostas de IA além de página indexável com trecho liberado `[doc: https://developers.google.com/search/docs/fundamentals/ai-optimization-guide · 2026-12-26]`.
- `nosnippet` e `max-snippet` também tiram a página das respostas de IA; `noindex` tira de tudo; `Google-Extended` não afeta a busca `[doc: https://developers.google.com/search/docs/fundamentals/gen-ai-controls · 2026-12-26]`.
- Robôs: `OAI-SearchBot` (busca), `GPTBot` (treino), `ChatGPT-User` (a pedido) `[doc: https://developers.openai.com/api/docs/bots · 2026-12-26]`; `Claude-SearchBot`, `ClaudeBot`, `Claude-User` `[doc: https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler · 2026-12-26]`; `PerplexityBot` (busca), `Perplexity-User` `[doc: https://docs.perplexity.ai/guides/bots · 2026-12-26]`.
- Formato do `llms.txt`: Markdown na raiz; só o título `#` é obrigatório; depois resumo em citação, texto livre sem `#` nem `##`, e seções `##` com listas de `[nome](url): nota` `[doc: https://llmstxt.org/ · v2.1 · 2026-12-26]`.
- Dado estruturado: 25 tipos na galeria do Google, sem FAQ nem HowTo `[doc: https://developers.google.com/search/docs/appearance/structured-data/search-gallery · 2026-12-26]`; JSON-LD é o formato recomendado e não se marca o que não está visível `[doc: https://developers.google.com/search/docs/appearance/structured-data/sd-policies · 2026-12-26]`.

## Como a skill trabalha

1. **Pergunta inicial** (nova): tracking, SEO ou ambos. A parte de tracking não muda.
2. **Inventário** — `scripts/seo_inventario.py <raiz>` devolve fatos em JSON, sem opinar: por arquivo, `<title>`, descrição, canonical, robots, viewport, Open Graph, `<h1>`, `lang`, imagens sem `alt`, blocos JSON-LD e itens de microdata; e o conteúdo lido de `robots.txt`, sitemap e `llms.txt`. Ignora as mesmas pastas da parte de tracking.
3. **Julgar** — o agente descobre o padrão do projeto: qual arquivo é o layout, de onde vem o título de cada página, quais rotas são públicas. Sem padrão, recomenda um conforme a tecnologia do projeto. Monta a lista de páginas.
4. **Mostrar e decidir** — relatório no chat, em dois níveis, com arquivo e linha. Menu: corrigir tudo, revisar item a item ou só o relatório.
5. **Corrigir** — segue o padrão do projeto. Texto novo (título, descrição, `llms.txt`) vai numa lista para o dono aprovar ou editar antes de gravar; texto que existe não é reescrito. Dado estruturado novo é JSON-LD; microdata que funciona fica. Bloqueio de robô e `noindex` só mudam item a item.
6. **Conferir** — o agente grava a lista de páginas num arquivo da pasta temporária do sistema, fora do projeto. `scripts/seo_checar.py <raiz> --paginas <arquivo>` confere o que é exato e sai 0 ou 2. Arquivo com cara de página fora da lista também é acusado.
7. **Fechar** — o que só se vê com o site no ar fica como "conferir depois", com o endereço da ferramenta oficial.

Formato da lista de páginas (temporária):

```json
[{ "route": "/precos", "file": "templates/precos.html", "public": true,
   "title": "Preços | Site", "description": "Compare os planos.", "canonical": "https://exemplo.com/precos" }]
```

## Componentes (na pasta da skill)

| Arquivo | Papel |
|---|---|
| `SKILL.md` | pergunta inicial e os 7 passos de SEO; o corpo de tracking fica como está |
| `references/seo/pagina.md`, `rastreamento.md`, `busca-por-ia.md`, `dado-estruturado.md` | regras de cada grupo, nível, certo e errado, fonte e data |
| `references/seo/oficiais.json` | robôs de IA por função, tipos da galeria do Google e campos obrigatórios dos tipos mais comuns |
| `scripts/seo_inventario.py` | acha os fatos |
| `scripts/seo_checar.py` | confere; 0 sem problema, 2 com problema |
| `assets/llms.txt` | molde do arquivo |
| `tests/` | projetos de mentira com gabarito |

Python só com a biblioteca padrão. Os scripts de tracking não mudam.

## Erros e casos de borda

- Nenhuma página pública achada: para e pergunta onde ficam.
- `robots.txt`, sitemap ou JSON-LD ilegível: vira achado, não derruba a rodada.
- Valor montado pelo código (`{{ titulo }}`): o inventário devolve a expressão; o agente resolve lendo a origem e, se não conseguir, marca "não deu para conferir".
- Aplicação fechada por login: SEO só nas páginas públicas; se não houver, informa e para.
- Site sem idiomas: `hreflang` não é cobrado.

## Testes

Unidade, com `unittest`, sobre projetos de mentira: layout único com páginas que o estendem; páginas soltas em HTML; projeto corrigido; projeto vazio; `robots.txt`, sitemap, `llms.txt` e JSON-LD com defeito plantado. Depois, `sw-skill-test` (comportamento e disparo, incluindo que as frases de tracking continuam disparando).

## Não-objetivos

Abrir o site; medir velocidade; pesquisar palavras-chave; reescrever texto existente; converter microdata em JSON-LD; gerar imagem de compartilhamento; mexer no Search Console; gravar relatório ou qualquer arquivo da skill no projeto; fatias 2 e 3.

## Restrição de simplicidade

Busca por padrão de texto e `html.parser` da biblioteca padrão, sem navegador nem biblioteca externa. Campos obrigatórios só dos tipos de dado estruturado mais comuns (Article, Breadcrumb, Organization, Product, LocalBusiness); os demais só têm o tipo conferido. Nenhum conhecimento de framework dentro dos scripts.

## Appetite

12 a 14 tasks, em modo subagente. Primeiro corte, se estourar: `hreflang` e marcas do X/Twitter; segundo: campos obrigatórios por tipo.

## Decisões

- **Tudo numa fatia.** O dono preferiu a entrega inteira a três fatias `[usuário]`. Consequência: plano grande, execução por subagentes.
- **Dois níveis, com `llms.txt` como exceção.** Item sem fonte é Opcional; o `llms.txt` é Problema por regra da casa `[usuário]`. Descartado: cobrar tudo igual, que acusaria como erro o que o Google declara inútil.
- **Script acha, agente julga.** Descartado: só lista de conferência (sem prova e instável) e script que entende cada framework (deixa de ser agnóstica) `[usuário]`.
- **Nada da skill no projeto.** A lista de páginas vive em pasta temporária e o relatório só no chat `[usuário]`. Consequência: a conferência não se repete sozinha noutra sessão; o agente remonta a lista.
- **Texto novo só com aprovação.** A skill propõe o que falta e não mexe no que existe `[usuário]`.

## Restrições verificáveis

| Restrição | Medida |
|---|---|
| Inventário determinístico | duas execuções no mesmo fixture devolvem JSON idêntico |
| Regras aplicadas | no fixture corrigido `seo_checar.py` sai 0; em cada fixture com defeito sai 2 e lista o defeito do gabarito |
| Página esquecida | arquivo com `<html>` fora da lista de páginas faz `seo_checar.py` sair 2 |
| Nada no projeto | depois de inventário e conferência, o fixture não tem arquivo novo |
| Tracking intacto | os 61 testes Python e 6 JavaScript existentes continuam passando |
| Toda regra com fonte | teste falha se alguma regra de `references/seo/*.md` não tiver link e data, ou a marca "regra da casa" |
| Agnóstica | nenhum arquivo da skill cita framework ou nome de projeto da casa |

## Suposições

| Suposição | Risco se for falsa | Como validar |
|---|---|---|
| Busca por texto acha título, descrição e dado estruturado em páginas de servidor, HTML solto e aplicação de página única | o inventário devolve pouco e o agente trabalha no escuro | spike: protótipo do inventário em três projetos reais, só leitura, conferido à mão |
| Cada regra da coluna Problema tem fonte oficial que diz isso | a regra cai para Opcional e o relatório muda | na primeira task, ler a página oficial de cada regra e registrar link e data |
| O FAQ saiu dos resultados enriquecidos em 2026 | muda só o texto do aviso | conferir no registro de mudanças da documentação do Google |
| Os campos obrigatórios por tipo cabem num JSON pequeno e estável | o JSON envelhece e acusa errado | registrar a data da leitura e limitar a cinco tipos |

## Rollout

Bump `minor` da skill publicada (0.2.0) pelo `make sync` `[visto: CLAUDE.md:39]`, com linha no CHANGELOG. Nos projetos, toda mudança passa pelo sim do dono e fica no git do projeto.

## Decisões da execução

- **Lista de páginas é um objeto, não uma lista solta:** `{"pages": [...], "shared": [...], "not_pages": [...], "noindex_ok": [...]}`, e cada página pode trazer `set_in_code`. Motivo: o script precisa saber o que é layout, o que não é página e o que o dono declarou de propósito.
- **Leitura por expressão regular, não por analisador de HTML:** os arquivos são modelos (Twig, Blade, JSX), que um analisador de HTML não lê. Os casos que isso erra viraram teste.
- **Regras da casa além do `llms.txt`:** página sem descrição, página sem canonical e sitemap fora de sincronia contam como Problema por decisão do dono; o relatório diz que é regra da casa e o que a fonte oficial declara.
- **Rebaixadas a Opcional por falta de fonte oficial:** canonical duplicado e viewport ausente. Open Graph obrigatório ficou em título, tipo, imagem e endereço.
- **A saída 0 é cruzada com os arquivos:** valor na lista sem a marca em nenhum arquivo da página é acusado, e valor diferente do escrito no arquivo também. O que o código escreve é declarado e sai em `nao_conferidos`.
- **Arquivo ilegível:** acima de 2 MB vira o achado `arquivo_nao_lido`; codificação antiga e marca invisível no começo são lidas.

