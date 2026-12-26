# Plano de implementação — sw-seo-tracking: SEO, conferir tudo no código

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** dar à skill `sw-seo-tracking` a parte de SEO: inventário dos fatos, relatório em dois níveis, correção com aprovação e conferência por script.

**Arquitetura:** dois scripts novos, ao lado dos de tracking. `seo_inventario.py` lê o projeto e devolve fatos em JSON, sem opinar. `seo_checar.py` cruza esses fatos com a lista de páginas que o agente monta (num arquivo temporário, fora do projeto) e com `references/seo/regras.json`, que guarda o nível e a fonte de cada regra. O agente faz o que pede julgamento: descobrir o padrão do projeto, montar a lista de páginas, propor textos.

**Stack:** Python 3, só biblioteca padrão; `unittest`; a skill vive em `~/.claude/skills/sw-seo-tracking` e chega ao repositório por `make sync`.

**Onde rodar os comandos:** salvo indicação, dentro de `~/.claude/skills/sw-seo-tracking`.

**Restrições verificáveis (do spec):**

| Restrição | Como o plano checa |
|---|---|
| Inventário determinístico | Task 5, teste `test_duas_execucoes_dao_a_mesma_saida` |
| Regras aplicadas | Task 6 a 9: no projeto corrigido `checar` devolve zero achados; cada defeito plantado devolve a regra do defeito |
| Página esquecida | Task 6, teste `test_arquivo_com_cara_de_pagina_fora_da_lista` |
| Nada no projeto | Task 9, teste `test_os_scripts_nao_criam_arquivo_no_projeto` |
| Tracking intacto | Task 12, Step 1: a suíte inteira, com os 61 testes de tracking e os 6 de JavaScript |
| Toda regra com fonte | Task 2, teste `test_toda_regra_de_problema_tem_fonte_lida_ou_e_da_casa` |
| Agnóstica | Task 11: o teste existente `test_a_skill_nao_depende_de_framework_nem_cita_projeto` passa a cobrir os arquivos novos |

**Diferenças em relação ao spec, decididas ao planejar:**

- A lista de páginas é um objeto, não uma lista solta: `{"pages": [...], "shared": [...], "not_pages": [...]}`. `shared` são layouts e parciais; `not_pages` são arquivos com cara de página que não são página pública (modelo de e-mail, por exemplo). Sem isso, cada layout seria acusado como página esquecida.
- `hreflang` sem a volta e marcação de conteúdo invisível ficam com o agente, sem script: dependem de comparar páginas montadas, que o código não mostra.
- O script não confere o tipo contra a galeria inteira do Google (acusaria `WebSite` e `Person`, que são válidos). Ele avisa só de tipo aposentado; a galeria fica na ficha, para o agente sugerir.
- Viewport e Open Graph são conferidos no projeto inteiro, não por página: costumam morar no layout ou numa parcial.

---

### Task 1: Spike — o inventário enxerga projetos reais?

**Arquivos:**
- Criar: protótipo descartável na pasta temporária da sessão (não vai para a skill nem para o repositório)

**Depende de:** nada

Produto desta task é uma resposta. **Deu certo se:** em três projetos reais (um de páginas montadas no servidor, um de HTML solto, um de página única), o protótipo acha o arquivo que define `<title>`, descrição e canonical e todos os blocos de dado estruturado que uma busca manual acha. **Se não:** registrar em "Ajustes durante a execução" o que escapou e ajustar as expressões da Task 4 e 5 antes de seguir; se escapar mais da metade, parar e avisar o dono.

- [x] **Step 1: escrever o protótipo**

```python
import os, re, sys
FORA = {"node_modules", "vendor", "dist", "build", "coverage", "cache", "tmp"}
BUSCAS = {"title": r"<title[\s>]", "description": r"""name=["']description["']""", "canonical": r"""rel=["']canonical["']""",
          "og": r"""property=["']og:""", "jsonld": r"application/ld\+json", "microdata": r"itemtype=",
          "robots_meta": r"""name=["']robots["']""", "hreflang": r"hreflang="}
for pasta, subs, nomes in os.walk(sys.argv[1]):
    subs[:] = [s for s in subs if s not in FORA and not s.startswith(".")]
    for nome in nomes:
        caminho = os.path.join(pasta, nome)
        if nome in ("robots.txt", "llms.txt") or re.fullmatch(r"sitemap[\w-]*\.xml", nome):
            print("site", os.path.relpath(caminho, sys.argv[1]))
        elif nome.endswith((".html", ".htm", ".twig", ".php", ".vue", ".jsx", ".tsx", ".astro", ".svelte", ".ejs", ".erb")):
            texto = open(caminho, encoding="utf-8", errors="ignore").read()
            achou = [chave for chave, busca in BUSCAS.items() if re.search(busca, texto, re.I)]
            if achou:
                print(os.path.relpath(caminho, sys.argv[1]), ",".join(achou))
```

- [x] **Step 2: rodar nos três projetos, só leitura, e conferir à mão**

Rode: `python3 <pasta temporária>/prototipo.py <raiz de cada projeto>`
Para cada projeto, compare com `grep -rIl "<title\|ld+json" <raiz>` (fora as pastas de terceiros) e anote: o que o protótipo achou, o que só o `grep` achou e por quê.
Esperado: nenhum arquivo de página só no `grep`.

- [x] **Step 3: anotar o resultado**

Em "Ajustes durante a execução" deste plano: número de arquivos por projeto, o que escapou e a decisão. Sem nome de projeto nem caminho real.

---

### Task 2: Spike — a fonte oficial de cada regra

**Arquivos:**
- Criar: `~/.claude/skills/sw-seo-tracking/references/seo/regras.json`
- Criar: `~/.claude/skills/sw-seo-tracking/references/seo/oficiais.json`
- Teste: `~/.claude/skills/sw-seo-tracking/tests/test_seo_regras.py`

**Depende de:** nada

**Contrato que esta task publica:** `regras.json` com `{"regras": [{"id", "grupo", "nivel": "problema"|"opcional", "confere": "script"|"agente", "o_que": str, "fonte": url|null, "lido_em": "AAAA-MM-DD"|null, "casa": bool, "interna": bool}]}`; `oficiais.json` com `robos_ia` (`busca`, `treino`, `a_pedido`), `aposentados` e `obrigatorios`.

**Deu certo se:** toda regra de nível `problema` termina com fonte lida hoje, ou marcada como da casa, ou interna. **Se a fonte não disser o que a regra diz:** trocar `nivel` para `opcional`, registrar em "Ajustes durante a execução" e seguir; as tasks 6 a 9 leem o nível do arquivo, então nada mais muda.

- [x] **Step 1: escrever o teste que falha**

```python
import json
import os
import re
import unittest

SEO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "seo")


def carregar(nome):
    with open(os.path.join(SEO, nome), encoding="utf-8") as arquivo:
        return json.load(arquivo)


class Regras(unittest.TestCase):
    def setUp(self):
        self.regras = carregar("regras.json")["regras"]

    def test_toda_regra_de_problema_tem_fonte_lida_ou_e_da_casa(self):
        for regra in self.regras:
            if regra["nivel"] != "problema" or regra["casa"] or regra["interna"]:
                continue
            self.assertRegex(regra["fonte"] or "", r"^https://", regra["id"])
            self.assertRegex(regra["lido_em"] or "", r"^\d{4}-\d{2}-\d{2}$", regra["id"])

    def test_nenhum_id_se_repete_e_os_campos_sao_os_do_contrato(self):
        ids = [regra["id"] for regra in self.regras]

        self.assertEqual(len(ids), len(set(ids)))
        for regra in self.regras:
            self.assertEqual(sorted(regra), ["casa", "confere", "fonte", "grupo", "id", "interna", "lido_em",
                                             "nivel", "o_que"], regra["id"])
            self.assertIn(regra["nivel"], ("problema", "opcional"))
            self.assertIn(regra["confere"], ("script", "agente"))

    def test_o_llms_txt_e_problema_por_regra_da_casa(self):
        llms = [regra for regra in self.regras if regra["id"].startswith("llms_")]

        self.assertEqual(len(llms), 4)
        self.assertEqual(sorted(regra["id"] for regra in self.regras if regra["casa"] and not regra["id"].startswith("llms_")),
                         ["canonical_ausente", "pagina_sem_descricao", "rota_fora_do_sitemap", "sitemap_rota_inexistente"])
        for regra in llms:
            self.assertEqual((regra["nivel"], regra["casa"]), ("problema", True), regra["id"])


class Oficiais(unittest.TestCase):
    def test_os_robos_de_busca_e_de_treino_nao_se_misturam(self):
        robos = carregar("oficiais.json")["robos_ia"]

        self.assertEqual(robos["busca"], ["OAI-SearchBot", "Claude-SearchBot", "PerplexityBot"])
        self.assertEqual(set(robos["busca"]) & set(robos["treino"]), set())
        self.assertIn("GPTBot", robos["treino"])


if __name__ == "__main__":
    unittest.main()
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m unittest discover -s tests -p 'test_seo_regras.py'`
Esperado: FALHA com `FileNotFoundError` em `regras.json`.

- [x] **Step 3: gravar `references/seo/oficiais.json`**

Os robôs foram lidos nas páginas oficiais em 2026-12-26. `aposentados` e `obrigatorios` são o ponto de partida e são conferidos no Step 5.

```json
{
  "robos_ia": {
    "busca": ["OAI-SearchBot", "Claude-SearchBot", "PerplexityBot"],
    "treino": ["GPTBot", "ClaudeBot", "Google-Extended"],
    "a_pedido": ["ChatGPT-User", "Claude-User", "Perplexity-User"]
  },
  "aposentados": ["FAQPage", "HowTo"],
  "obrigatorios": {
    "BreadcrumbList": ["itemListElement"],
    "Product": ["name"],
    "LocalBusiness": ["name", "address"]
  }
}
```

- [x] **Step 4: gravar `references/seo/regras.json`**

`lido_em` vem `null` nas regras ainda não lidas; o Step 5 preenche. Cada entrada tem os nove campos do contrato; abaixo, os valores (os campos `casa` e `interna` são `false` quando a coluna não diz o contrário).

| id | grupo | nivel | confere | fonte | lido_em |
|---|---|---|---|---|---|
| `pagina_sem_titulo` | pagina | problema | script | `https://developers.google.com/search/docs/appearance/title-link` | null |
| `titulo_repetido` | pagina | problema | script | `https://developers.google.com/search/docs/appearance/title-link` | null |
| `pagina_sem_descricao` | pagina | problema | script | `https://developers.google.com/search/docs/appearance/snippet` | null |
| `descricao_repetida` | pagina | problema | script | `https://developers.google.com/search/docs/appearance/snippet` | null |
| `canonical_ausente` | pagina | problema | script | `https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls` | null |
| `canonical_de_outra_pagina` | pagina | problema | script | `https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls` | null |
| `canonical_duplicado` | pagina | problema | script | `https://developers.google.com/search/docs/crawling-indexing/consolidate-duplicate-urls` | null |
| `viewport_ausente` | pagina | problema | script | `https://developers.google.com/search/docs/crawling-indexing/mobile/mobile-sites-mobile-first-indexing` | null |
| `imagem_sem_alt` | pagina | problema | script | `https://developers.google.com/search/docs/appearance/google-images` | null |
| `link_sem_href` | pagina | problema | script | `https://developers.google.com/search/docs/crawling-indexing/links-crawlable` | null |
| `pagina_fora_da_lista` | pagina | problema | script | null | null (interna) |
| `h1_ausente_ou_repetido` | pagina | opcional | script | null | null |
| `lang_ausente` | pagina | opcional | script | null | null |
| `tamanho_de_titulo_e_descricao` | pagina | opcional | agente | null | null |
| `og_incompleto` | compartilhamento | problema | script | `https://ogp.me/` | null |
| `twitter_ausente` | compartilhamento | opcional | script | null | null |
| `robots_bloqueia_tudo` | rastreamento | problema | script | `https://developers.google.com/search/docs/crawling-indexing/robots/intro` | null |
| `robots_bloqueia_recursos` | rastreamento | problema | script | `https://developers.google.com/search/docs/crawling-indexing/robots/intro` | null |
| `sitemap_invalido` | rastreamento | problema | script | `https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap` | null |
| `sitemap_rota_inexistente` | rastreamento | problema | script | `https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap` | null |
| `rota_fora_do_sitemap` | rastreamento | problema | script | `https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap` | null |
| `noindex_em_pagina_publica` | rastreamento | problema | script | `https://developers.google.com/search/docs/fundamentals/gen-ai-controls` | 2026-12-26 |
| `hreflang_sem_volta` | rastreamento | problema | agente | `https://developers.google.com/search/docs/specialty/international/localized-versions` | null |
| `sem_robots` | rastreamento | opcional | script | null | null |
| `sem_sitemap` | rastreamento | opcional | script | null | null |
| `llms_ausente` | busca_por_ia | problema | script | `https://llmstxt.org/` | 2026-12-26 (casa) |
| `llms_sem_titulo` | busca_por_ia | problema | script | `https://llmstxt.org/` | 2026-12-26 (casa) |
| `llms_item_sem_link` | busca_por_ia | problema | script | `https://llmstxt.org/` | 2026-12-26 (casa) |
| `llms_link_inexistente` | busca_por_ia | problema | script | `https://llmstxt.org/` | 2026-12-26 (casa) |
| `robo_de_busca_ia_bloqueado` | busca_por_ia | problema | script | `https://developers.openai.com/api/docs/bots` | 2026-12-26 |
| `robo_de_treino_bloqueado` | busca_por_ia | opcional | script | null | null |
| `jsonld_invalido` | dado_estruturado | problema | script | `https://developers.google.com/search/docs/appearance/structured-data/sd-policies` | 2026-12-26 |
| `jsonld_campo_obrigatorio` | dado_estruturado | problema | script | `https://developers.google.com/search/docs/appearance/structured-data/sd-policies` | 2026-12-26 |
| `conteudo_invisivel` | dado_estruturado | problema | agente | `https://developers.google.com/search/docs/appearance/structured-data/sd-policies` | 2026-12-26 |
| `tipo_aposentado` | dado_estruturado | opcional | script | null | null |
| `sem_dado_estruturado` | dado_estruturado | opcional | script | null | null |

O campo `o_que` de cada regra é uma frase em português simples, a mesma que vai aparecer no relatório. Exemplo de entrada completa:

```json
{
  "regras": [
    {"id": "pagina_sem_titulo", "grupo": "pagina", "nivel": "problema", "confere": "script",
     "o_que": "página pública sem <title>",
     "fonte": "https://developers.google.com/search/docs/appearance/title-link", "lido_em": null,
     "casa": false, "interna": false},
    {"id": "llms_ausente", "grupo": "busca_por_ia", "nivel": "problema", "confere": "script",
     "o_que": "o site não tem llms.txt (regra da casa; o Google declara que não usa o arquivo)",
     "fonte": "https://llmstxt.org/", "lido_em": "2026-12-26", "casa": true, "interna": false},
    {"id": "pagina_fora_da_lista", "grupo": "pagina", "nivel": "problema", "confere": "script",
     "o_que": "arquivo com cara de página que não está na lista de páginas",
     "fonte": null, "lido_em": null, "casa": false, "interna": true}
  ]
}
```

Grave as 36 entradas da tabela nesse formato, na ordem da tabela.

- [x] **Step 5: ler a fonte de cada regra com `lido_em` nulo e nível `problema`**

Para cada endereço distinto da tabela, despache um subagente `web-fetch` com a pergunta exata, por exemplo: "Esta página diz que toda página deve ter um `<title>` e que ele deve ser único? Cite o trecho, curto." Peça também, nas páginas de tipo de dado estruturado (`.../structured-data/breadcrumb`, `.../product-snippet`, `.../local-business`), a lista de propriedades obrigatórias, e no registro de mudanças da documentação do Google, quais tipos foram aposentados.

Para cada regra: a fonte confirma → `lido_em` recebe a data de hoje. Não confirma, ou a página não abre → `nivel` vira `opcional`, `fonte` vira `null`, e a mudança entra em "Ajustes durante a execução". Ajuste `aposentados` e `obrigatorios` de `oficiais.json` ao que as páginas disserem. O Open Graph merece atenção: a página `ogp.me` define quais propriedades são obrigatórias; a lista conferida na Task 6 (`OG`) segue o que ela disser.

- [x] **Step 6: rodar o teste e confirmar que passa**

Rode: `python3 -m unittest discover -s tests -p 'test_seo_regras.py'`
Esperado: 4 testes, PASSA.

---

### Task 3: Projetos de mentira

**Arquivos:**
- Criar: `~/.claude/skills/sw-seo-tracking/tests/fixtures/seo_corrigido/` (7 arquivos)
- Criar: `~/.claude/skills/sw-seo-tracking/tests/fixtures/seo_solto/` (7 arquivos)
- Criar: `~/.claude/skills/sw-seo-tracking/tests/fixtures/paginas/seo_corrigido.json` e `seo_solto.json`

**Depende de:** nada

**Contrato que esta task publica:** os dois projetos e as duas listas de páginas, usados pelos testes das tasks 4 a 9. Os números de linha citados nos testes dependem de os arquivos serem gravados exatamente como abaixo.

- [x] **Step 1: gravar o projeto corrigido**

`tests/fixtures/seo_corrigido/templates/base.html`:

```html
<!doctype html>
<html lang="pt-BR">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{% block title %}{% endblock %}</title>
    <meta name="description" content="{{ description }}">
    <link rel="canonical" href="{{ canonical }}">
    <meta property="og:type" content="website">
    <meta property="og:title" content="{{ title }}">
    <meta property="og:description" content="{{ description }}">
    <meta property="og:image" content="https://exemplo.com/capa.png">
    <meta property="og:url" content="{{ canonical }}">
    <meta name="twitter:card" content="summary_large_image">
    <script type="application/ld+json">
    {"@context": "https://schema.org", "@type": "Organization", "name": "Loja Exemplo", "url": "https://exemplo.com/"}
    </script>
</head>
<body>{% block body %}{% endblock %}</body>
</html>
```

`tests/fixtures/seo_corrigido/templates/home.html`:

```html
{% extends "base.html" %}
{% block title %}Loja Exemplo{% endblock %}
{% block body %}
<h1>Loja Exemplo</h1>
<img src="/capa.png" alt="Vitrine da loja">
<a href="/precos">Ver preços</a>
{% endblock %}
```

`tests/fixtures/seo_corrigido/templates/precos.html`:

```html
{% extends "base.html" %}
{% block title %}Preços | Loja Exemplo{% endblock %}
{% block body %}
<h1>Preços</h1>
<script type="application/ld+json">
{"@context": "https://schema.org", "@graph": [
  {"@type": "Product", "name": "Plano Pro", "offers": {"@type": "Offer", "price": "49.90", "priceCurrency": "BRL"}},
  {"@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": 1, "name": "Preços", "item": "https://exemplo.com/precos"}]}
]}
</script>
<a href="/">Voltar</a>
{% endblock %}
```

`tests/fixtures/seo_corrigido/templates/emails/aviso.html`:

```html
<!doctype html>
<html>
<head><title>Aviso</title></head>
<body><img src="logo.png"></body>
</html>
```

`tests/fixtures/seo_corrigido/public/robots.txt`:

```text
User-agent: *
Allow: /

Sitemap: https://exemplo.com/sitemap.xml
```

`tests/fixtures/seo_corrigido/public/sitemap.xml`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://exemplo.com/</loc></url>
  <url><loc>https://exemplo.com/precos</loc></url>
</urlset>
```

`tests/fixtures/seo_corrigido/public/llms.txt`:

```markdown
# Loja Exemplo

> Loja de exemplo com planos mensais.

## Páginas

- [Início](https://exemplo.com/): apresentação da loja
- [Preços](https://exemplo.com/precos.md): planos e valores
```

- [x] **Step 2: gravar o projeto com defeitos**

`tests/fixtures/seo_solto/index.html`:

```html
<!doctype html>
<html lang="pt-BR">
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Loja Exemplo</title>
    <meta name="description" content="Loja de exemplo.">
    <link rel="canonical" href="https://exemplo.com/">
    <meta property="og:type" content="website">
    <meta property="og:title" content="Loja Exemplo">
    <meta property="og:description" content="Loja de exemplo.">
    <meta property="og:image" content="https://exemplo.com/capa.png">
    <meta property="og:url" content="https://exemplo.com/">
    <link rel="alternate" hreflang="en" href="https://exemplo.com/en/">
</head>
<body>
    <h1>Loja Exemplo</h1>
    <a href="/precos">Preços</a>
</body>
</html>
```

`tests/fixtures/seo_solto/precos.html`:

```html
<!doctype html>
<html>
<head>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Loja Exemplo</title>
    <!-- <meta name="description" content="comentada, não conta"> -->
    <link rel="canonical" href="https://exemplo.com/">
    <meta name="robots" content="noindex, follow">
    <script type="application/ld+json">
    {"@context": "https://schema.org", "@type": "Product", "offers": {"@type": "Offer", "price": "49.90"},}
    </script>
    <script type="application/ld+json">
    {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": []}
    </script>
    <script type="application/ld+json">
    {"@context": "https://schema.org", "@type": "Product", "description": "Plano sem nome"}
    </script>
</head>
<body>
    <h1>Preços</h1>
    <h1>Planos</h1>
    <svg viewBox="0 0 10 10"><title>ícone</title></svg>
    <img src="/plano.png">
    <img src="/selo.png" alt="">
    <a onclick="abrir()">Assinar</a>
    <a href="/">Voltar</a>
    <div itemscope itemtype="https://schema.org/HowTo"></div>
</body>
</html>
```

`tests/fixtures/seo_solto/contato.html`:

```html
<!doctype html>
<html lang="pt-BR">
<head><title>Contato</title></head>
<body><h1>Contato</h1></body>
</html>
```

`tests/fixtures/seo_solto/vendor/lib/pagina.html`:

```html
<html><head><title>De terceiros</title></head><body><img src="x.png"></body></html>
```

`tests/fixtures/seo_solto/robots.txt`:

```text
# robôs
User-agent: *
Disallow: /

User-agent: OAI-SearchBot
User-agent: GPTBot
Disallow: /

User-agent: Bingbot
Disallow: /assets/

Sitemap: https://exemplo.com/sitemap.xml
```

`tests/fixtures/seo_solto/sitemap.xml`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url><loc>https://exemplo.com/</loc></url>
  <url><loc>https://exemplo.com/antiga</loc></url>
</urlset>
```

`tests/fixtures/seo_solto/llms.txt`:

```markdown
Loja Exemplo sem título

## Páginas

- [Início](https://exemplo.com/)
- Preços sem link
- [Antiga](https://exemplo.com/nao-existe.md)
```

- [x] **Step 3: gravar as duas listas de páginas**

Ficam fora das pastas dos projetos, como na vida real.

`tests/fixtures/paginas/seo_corrigido.json`:

```json
{
  "pages": [
    {"route": "/", "file": "templates/home.html", "public": true, "title": "Loja Exemplo",
     "description": "Loja de exemplo com planos mensais.", "canonical": "https://exemplo.com/"},
    {"route": "/precos", "file": "templates/precos.html", "public": true, "title": "Preços | Loja Exemplo",
     "description": "Compare os planos e escolha o seu.", "canonical": "https://exemplo.com/precos"}
  ],
  "shared": ["templates/base.html"],
  "not_pages": ["templates/emails/aviso.html"]
}
```

`tests/fixtures/paginas/seo_solto.json`:

```json
{
  "pages": [
    {"route": "/", "file": "index.html", "public": true, "title": "Loja Exemplo",
     "description": "Loja de exemplo.", "canonical": "https://exemplo.com/"},
    {"route": "/precos", "file": "precos.html", "public": true, "title": "Loja Exemplo",
     "description": "", "canonical": "https://exemplo.com/"}
  ],
  "shared": [],
  "not_pages": []
}
```

- [x] **Step 4: conferir que nada disso mexe nos testes de tracking**

Rode: `python3 -m unittest discover -s tests -p 'test_inventario.py'` e `python3 -m unittest discover -s tests -p 'test_checar.py'`
Esperado: PASSA, mesmos números de antes.

---

### Task 4: `seo_inventario.py` — o que cada arquivo de página declara

**Arquivos:**
- Criar: `~/.claude/skills/sw-seo-tracking/scripts/seo_inventario.py`
- Teste: `~/.claude/skills/sw-seo-tracking/tests/test_seo_inventario.py`

**Depende de:** Task 3

**Contrato que esta task publica:** `fatos(texto) -> dict` com as chaves `html` (bool), `lang` (str ou None), `estende` (bool), `titles`, `metas` (dict nome → lista), `canonical`, `hreflang`, `og` (dict), `twitter` (dict), `h1` (int), `imagens_sem_alt` (linhas), `links_sem_href` (linhas), `jsonld`, `microdata`. Listas de `{"linha": int, "valor": str}`. `DINAMICO` é a expressão que reconhece valor montado pelo código.

- [x] **Step 1: escrever os testes que falham**

```python
import json
import os
import subprocess
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "scripts"))
from seo_inventario import fatos  # noqa: E402

FIXTURES = os.path.join(AQUI, "fixtures")
SCRIPT = os.path.join(AQUI, "..", "scripts", "seo_inventario.py")


def do_arquivo(*partes):
    with open(os.path.join(FIXTURES, *partes), encoding="utf-8") as arquivo:
        return fatos(arquivo.read())


class PaginaSolta(unittest.TestCase):
    def setUp(self):
        self.fato = do_arquivo("seo_solto", "precos.html")

    def test_acha_o_titulo_e_ignora_o_title_de_dentro_do_svg(self):
        self.assertEqual(self.fato["titles"], [{"linha": 5, "valor": "Loja Exemplo"}])

    def test_meta_dentro_de_comentario_nao_conta(self):
        self.assertNotIn("description", self.fato["metas"])

    def test_devolve_canonical_e_robots_com_a_linha(self):
        self.assertEqual(self.fato["canonical"], [{"linha": 7, "valor": "https://exemplo.com/"}])
        self.assertEqual(self.fato["metas"]["robots"], [{"linha": 8, "valor": "noindex, follow"}])

    def test_imagem_com_alt_vazio_tem_alt_e_a_sem_alt_e_listada(self):
        self.assertEqual(self.fato["imagens_sem_alt"], [23])

    def test_link_sem_href_e_listado_e_o_com_href_nao(self):
        self.assertEqual(self.fato["links_sem_href"], [25])

    def test_conta_os_h1_e_ve_que_falta_o_idioma(self):
        self.assertEqual((self.fato["h1"], self.fato["html"], self.fato["lang"]), (2, True, None))


class PaginaInicial(unittest.TestCase):
    def setUp(self):
        self.fato = do_arquivo("seo_solto", "index.html")

    def test_junta_as_marcas_de_compartilhamento_pelo_nome(self):
        self.assertEqual(sorted(self.fato["og"]), ["og:description", "og:image", "og:title", "og:type", "og:url"])
        self.assertEqual(self.fato["og"]["og:title"], {"linha": 9, "valor": "Loja Exemplo"})

    def test_lista_o_idioma_alternativo(self):
        self.assertEqual(self.fato["hreflang"], [{"linha": 13, "lang": "en", "valor": "https://exemplo.com/en/"}])

    def test_le_o_idioma_do_html(self):
        self.assertEqual(self.fato["lang"], "pt-BR")


class Modelos(unittest.TestCase):
    def test_o_layout_devolve_a_expressao_que_monta_o_valor(self):
        fato = do_arquivo("seo_corrigido", "templates", "base.html")

        self.assertEqual(fato["titles"], [{"linha": 6, "valor": "{% block title %}{% endblock %}"}])
        self.assertEqual(fato["metas"]["description"], [{"linha": 7, "valor": "{{ description }}"}])
        self.assertFalse(fato["estende"])

    def test_a_pagina_que_estende_o_layout_e_marcada(self):
        fato = do_arquivo("seo_corrigido", "templates", "home.html")

        self.assertEqual((fato["estende"], fato["html"], fato["h1"]), (True, False, 1))

    def test_atributo_ligado_ao_codigo_conta_como_presente(self):
        fato = fatos('<img :alt="foto.legenda" src="a.png">\n<a :href="rota">x</a>\n<img alt={legenda} src={a} />\n'
                     '<a href={rota}>y</a>')

        self.assertEqual((fato["imagens_sem_alt"], fato["links_sem_href"]), ([], []))

    def test_marca_com_atributos_espalhados_nao_e_julgada(self):
        fato = fatos('<img {...props} />\n<a v-bind="attrs">x</a>\n<img <?= $attrs ?>>')

        self.assertEqual((fato["imagens_sem_alt"], fato["links_sem_href"]), ([], []))

    def test_sinal_de_maior_dentro_de_atributo_nao_corta_a_marca(self):
        fato = fatos('<img src="<?= $foto->url ?>" alt="<?= $foto->legenda ?>">')

        self.assertEqual(fato["imagens_sem_alt"], [])


if __name__ == "__main__":
    unittest.main()
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m unittest discover -s tests -p 'test_seo_inventario.py'`
Esperado: FALHA com `ModuleNotFoundError: No module named 'seo_inventario'`.

- [x] **Step 3: escrever `scripts/seo_inventario.py`**

Os blocos de dado estruturado (`jsonld`, `microdata`) nascem vazios aqui e são preenchidos na Task 5.

```python
#!/usr/bin/env python3
"""Lista os fatos de SEO de um projeto web: o que cada arquivo de página declara. Só leitura, saída em JSON."""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inventario import linha_de  # noqa: E402

ATRIBUTO = r"""([:@\w.-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|(\{[^}]*\}|[^\s"'>]+))"""
MARCA = r"""<%s(?=[\s>/])((?:"[^"]*"|'[^']*'|[^>"'])*)>"""
ASPAS = r""""[^"]*"|'[^']*'"""
DINAMICO = re.compile(r"\{\{|\{%|<\?|\$\{|<%")
ESPALHADO = re.compile(r"\{\.\.\.|<\?|\{%|\{\{|\bv-bind\s*=")
ESTENDE = re.compile(r"\{%-?\s*extends\b|@extends\s*\(")
TITULO = re.compile(r"<title(?=[\s>])[^>]*>(.*?)</title>", re.S | re.I)
FORA_DA_PAGINA = re.compile(r"<!--.*?-->|<svg(?=[\s>]).*?</svg>", re.S | re.I)
METAS = ("description", "robots", "googlebot", "viewport")


def marcas(texto, nome):
    for achado in re.finditer(MARCA % nome, texto, re.I):
        corpo = achado.group(1)
        atributos = {chave.lower().split(":")[-1] if chave.startswith((":", "v-bind:")) else chave.lower():
                     duplas or simples or solto for chave, duplas, simples, solto in re.findall(ATRIBUTO, corpo)}
        yield linha_de(texto, achado.start()), atributos, bool(ESPALHADO.search(re.sub(ASPAS, "", corpo)))


def fatos(texto):
    texto = FORA_DA_PAGINA.sub(lambda trecho: re.sub(r"[^\n]", " ", trecho.group(0)), texto)
    fato = {"html": False, "lang": None, "estende": bool(ESTENDE.search(texto)), "titles": [], "metas": {},
            "canonical": [], "hreflang": [], "og": {}, "twitter": {}, "h1": len(re.findall(r"<h1(?=[\s>])", texto, re.I)),
            "imagens_sem_alt": [], "links_sem_href": [], "jsonld": [], "microdata": []}
    for achado in TITULO.finditer(texto):
        fato["titles"].append({"linha": linha_de(texto, achado.start()), "valor": " ".join(achado.group(1).split())})
    for linha, atributos, _ in marcas(texto, "html"):
        fato["html"], fato["lang"] = True, atributos.get("lang")
    for linha, atributos, _ in marcas(texto, "meta"):
        nome = (atributos.get("name") or atributos.get("property") or "").lower()
        marca = {"linha": linha, "valor": atributos.get("content", "")}
        if nome in METAS:
            fato["metas"].setdefault(nome, []).append(marca)
        elif nome.startswith("og:"):
            fato["og"][nome] = marca
        elif nome.startswith("twitter:"):
            fato["twitter"][nome] = marca
    for linha, atributos, _ in marcas(texto, "link"):
        rel = atributos.get("rel", "").lower()
        if rel == "canonical":
            fato["canonical"].append({"linha": linha, "valor": atributos.get("href", "")})
        elif rel == "alternate" and "hreflang" in atributos:
            fato["hreflang"].append({"linha": linha, "lang": atributos["hreflang"], "valor": atributos.get("href", "")})
    fato["imagens_sem_alt"] = [linha for linha, atributos, espalhado in marcas(texto, "img")
                               if "alt" not in atributos and not espalhado]
    fato["links_sem_href"] = [linha for linha, atributos, espalhado in marcas(texto, "a")
                              if "href" not in atributos and not espalhado]
    return fato
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m unittest discover -s tests -p 'test_seo_inventario.py'`
Esperado: 14 testes, PASSA.

- [x] **Step 5: provar que os testes pegam erro**

Troque, só para a prova, `"alt" not in atributos` por `not atributos.get("alt")` e rode de novo.
Esperado: FALHA em `test_imagem_com_alt_vazio_tem_alt_e_a_sem_alt_e_listada`. Desfaça a troca e confirme que volta a passar.

---

### Task 5: `seo_inventario.py` — dado estruturado, arquivos do site e a saída

**Arquivos:**
- Alterar: `~/.claude/skills/sw-seo-tracking/scripts/seo_inventario.py`
- Alterar: `~/.claude/skills/sw-seo-tracking/tests/test_seo_inventario.py`

**Depende de:** Task 4

**Contrato que esta task publica:** `inventariar(raiz) -> {"arquivos": [fato + "arquivo"], "robots": [{"arquivo", "grupos": [{"agentes", "allow", "disallow"}], "sitemaps"}], "sitemaps": [{"arquivo", "valido", "urls"}], "llms": [{"arquivo", "texto"}]}`. Cada bloco de `jsonld` é `{"linha", "valido": True|False|None, "itens": [{"tipo", "campos": lista ou None}]}`; `valido` é `None` quando o bloco é montado pelo código. Linha de comando: `seo_inventario.py <raiz>`.

- [x] **Step 1: acrescentar os testes que falham**

Acrescente ao `tests/test_seo_inventario.py`, antes do `if __name__`, e troque a linha de importação por `from seo_inventario import fatos, inventariar  # noqa: E402`:

```python
class DadoEstruturado(unittest.TestCase):
    def setUp(self):
        self.fato = do_arquivo("seo_solto", "precos.html")

    def test_separa_o_bloco_quebrado_dos_validos(self):
        self.assertEqual([(b["linha"], b["valido"]) for b in self.fato["jsonld"]], [(9, False), (12, True), (15, True)])

    def test_devolve_o_tipo_e_os_campos_de_cada_item(self):
        self.assertEqual(self.fato["jsonld"][2]["itens"], [{"tipo": "Product", "campos": ["description"]}])

    def test_le_os_itens_de_dentro_do_graph(self):
        itens = do_arquivo("seo_corrigido", "templates", "precos.html")["jsonld"][0]["itens"]

        self.assertEqual([item["tipo"] for item in itens], ["Product", "BreadcrumbList"])

    def test_bloco_montado_pelo_codigo_nao_e_julgado(self):
        fato = fatos('<script type="application/ld+json">{"@type": "Product", "name": "{{ nome }}"}</script>')

        self.assertEqual(fato["jsonld"], [{"linha": 1, "valido": None, "itens": [{"tipo": "Product", "campos": None}]}])

    def test_acha_o_tipo_escrito_em_microdata(self):
        self.assertEqual(self.fato["microdata"], [{"linha": 27, "tipo": "HowTo"}])


class Projeto(unittest.TestCase):
    def setUp(self):
        self.inventario = inventariar(os.path.join(FIXTURES, "seo_solto"))

    def test_lista_os_arquivos_de_pagina_e_deixa_os_de_terceiros_de_fora(self):
        self.assertEqual([f["arquivo"] for f in self.inventario["arquivos"]], ["contato.html", "index.html", "precos.html"])

    def test_le_os_grupos_do_robots_com_agentes_seguidos_no_mesmo_grupo(self):
        robots = self.inventario["robots"][0]

        self.assertEqual(robots["grupos"], [
            {"agentes": ["*"], "allow": [], "disallow": ["/"]},
            {"agentes": ["OAI-SearchBot", "GPTBot"], "allow": [], "disallow": ["/"]},
            {"agentes": ["Bingbot"], "allow": [], "disallow": ["/assets/"]},
        ])
        self.assertEqual(robots["sitemaps"], ["https://exemplo.com/sitemap.xml"])

    def test_le_os_enderecos_do_sitemap(self):
        self.assertEqual(self.inventario["sitemaps"], [{"arquivo": "sitemap.xml", "valido": True, "urls": [
            "https://exemplo.com/", "https://exemplo.com/antiga"]}])

    def test_devolve_o_texto_do_llms_txt(self):
        self.assertEqual(self.inventario["llms"][0]["arquivo"], "llms.txt")
        self.assertIn("Preços sem link", self.inventario["llms"][0]["texto"])

    def test_projeto_sem_pagina_devolve_tudo_vazio(self):
        vazio = inventariar(os.path.join(FIXTURES, "vazio"))

        self.assertEqual(vazio, {"arquivos": [], "robots": [], "sitemaps": [], "llms": []})


class LinhaDeComando(unittest.TestCase):
    def rodar(self, *argumentos):
        return subprocess.run([sys.executable, SCRIPT, *argumentos], capture_output=True, text=True)

    def test_duas_execucoes_dao_a_mesma_saida(self):
        primeira = self.rodar(os.path.join(FIXTURES, "seo_solto"))
        segunda = self.rodar(os.path.join(FIXTURES, "seo_solto"))

        self.assertEqual(primeira.returncode, 0)
        self.assertEqual(primeira.stdout, segunda.stdout)
        self.assertEqual(sorted(json.loads(primeira.stdout)), ["arquivos", "llms", "robots", "sitemaps"])

    def test_pasta_que_nao_existe_sai_2_com_o_modo_de_usar(self):
        saida = self.rodar(os.path.join(FIXTURES, "nao_existe"))

        self.assertEqual(saida.returncode, 2)
        self.assertIn("uso: seo_inventario.py", saida.stderr)
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m unittest discover -s tests -p 'test_seo_inventario.py'`
Esperado: FALHA com `ImportError: cannot import name 'inventariar'`.

- [x] **Step 3: completar o script**

Troque o bloco de importações do topo (de `import os` até `from inventario import linha_de`) por:

```python
import json
import os
import re
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inventario import PASTAS_FORA, ler, linha_de  # noqa: E402

PAGINAS = (".html", ".htm", ".twig", ".php", ".erb", ".ejs", ".hbs", ".liquid", ".njk", ".vue", ".svelte", ".astro",
           ".jsx", ".tsx")
JSONLD = re.compile(r"""<script\b[^>]*type\s*=\s*["']application/ld\+json["'][^>]*>(.*?)</script>""", re.S | re.I)
MICRODATA = re.compile(r"""itemtype\s*=\s*["']https?://schema\.org/(\w+)["']""", re.I)
COM_FATO = ("html", "estende", "titles", "metas", "canonical", "hreflang", "og", "twitter", "h1", "imagens_sem_alt",
            "links_sem_href", "jsonld", "microdata")
```

Acrescente, antes de `fatos`:

```python
def itens(dado):
    nos = dado if isinstance(dado, list) else dado.get("@graph", [dado]) if isinstance(dado, dict) else []
    saida = []
    for no in nos:
        if isinstance(no, dict):
            tipos = no.get("@type", [])
            for tipo in [tipos] if isinstance(tipos, str) else tipos:
                saida.append({"tipo": tipo, "campos": sorted(campo for campo in no if not campo.startswith("@"))})
    return saida


def bloco(texto, achado):
    corpo, linha = achado.group(1).strip(), linha_de(texto, achado.start())
    if DINAMICO.search(corpo):
        tipos = re.findall(r'"@type"\s*:\s*"(\w+)"', corpo)
        return {"linha": linha, "valido": None, "itens": [{"tipo": tipo, "campos": None} for tipo in tipos]}
    try:
        return {"linha": linha, "valido": True, "itens": itens(json.loads(corpo))}
    except ValueError:
        return {"linha": linha, "valido": False, "itens": []}
```

Em `fatos`, antes do `return`:

```python
    fato["jsonld"] = [bloco(texto, achado) for achado in JSONLD.finditer(texto)]
    fato["microdata"] = [{"linha": linha_de(texto, achado.start()), "tipo": achado.group(1)}
                         for achado in MICRODATA.finditer(texto)]
```

E no fim do arquivo:

```python
def robots(texto):
    grupos, sitemaps, abrindo = [], [], False
    for bruta in texto.split("\n"):
        campo, _, valor = bruta.split("#")[0].partition(":")
        campo, valor = campo.strip().lower(), valor.strip()
        if campo == "user-agent":
            if not abrindo:
                grupos.append({"agentes": [], "allow": [], "disallow": []})
            grupos[-1]["agentes"].append(valor)
        elif campo == "sitemap":
            sitemaps.append(valor)
        elif campo in ("allow", "disallow") and grupos and valor:
            grupos[-1][campo].append(valor)
        abrindo = campo == "user-agent"
    return {"grupos": grupos, "sitemaps": sitemaps}


def sitemap(texto):
    try:
        ET.fromstring(texto.encode("utf-8"))
    except ET.ParseError:
        return {"valido": False, "urls": []}
    return {"valido": True, "urls": re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", texto)}


def inventariar(raiz):
    inventario = {"arquivos": [], "robots": [], "sitemaps": [], "llms": []}
    for pasta, subpastas, nomes in os.walk(raiz):
        subpastas[:] = sorted(p for p in subpastas if p not in PASTAS_FORA and not p.startswith("."))
        for nome in sorted(nomes):
            caminho = os.path.join(pasta, nome)
            arquivo = os.path.relpath(caminho, raiz).replace(os.sep, "/")
            e_pagina = nome.endswith(PAGINAS) and ".min." not in nome
            e_sitemap = re.fullmatch(r"sitemap[\w-]*\.xml", nome)
            if not (e_pagina or e_sitemap or nome in ("robots.txt", "llms.txt")):
                continue
            texto = ler(caminho)
            if texto is None:
                continue
            if nome == "robots.txt":
                inventario["robots"].append(dict(robots(texto), arquivo=arquivo))
            elif nome == "llms.txt":
                inventario["llms"].append({"arquivo": arquivo, "texto": texto})
            elif e_sitemap:
                inventario["sitemaps"].append(dict(sitemap(texto), arquivo=arquivo))
            else:
                fato = fatos(texto)
                if any(fato[chave] for chave in COM_FATO):
                    inventario["arquivos"].append(dict(fato, arquivo=arquivo))
    return inventario


def main():
    if len(sys.argv) != 2 or not os.path.isdir(sys.argv[1]):
        print("uso: seo_inventario.py <raiz do projeto>", file=sys.stderr)
        return 2
    print(json.dumps(inventariar(sys.argv[1]), ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m unittest discover -s tests -p 'test_seo_inventario.py'`
Esperado: 26 testes, PASSA.

- [x] **Step 5: provar que os testes pegam erro**

Troque, só para a prova, `abrindo = campo == "user-agent"` por `abrindo = False` e rode.
Esperado: FALHA em `test_le_os_grupos_do_robots_com_agentes_seguidos_no_mesmo_grupo`. Desfaça.

---

### Task 6: `seo_checar.py` — a lista de páginas e as regras de página

**Arquivos:**
- Criar: `~/.claude/skills/sw-seo-tracking/scripts/seo_checar.py`
- Teste: `~/.claude/skills/sw-seo-tracking/tests/test_seo_checar.py`

**Depende de:** Task 2, Task 5

**Contrato que esta task publica:** `checar(raiz, lista) -> {"problemas": [...], "opcionais": [...]}`, cada achado `{"regra", "nivel", "arquivo", "linha", "detalhe"}`; `ler_lista(caminho, raiz) -> dict` (lança `ValueError`); `casa(rota, caminho) -> bool`; `achado(regra, arquivo, detalhe, linha=None)`. Linha de comando: `seo_checar.py <raiz> --paginas <arquivo.json>`, sai 0 ou 2.

- [x] **Step 1: escrever os testes que falham**

```python
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "scripts"))
from seo_checar import casa, checar  # noqa: E402

FIXTURES = os.path.join(AQUI, "fixtures")
SCRIPT = os.path.join(AQUI, "..", "scripts", "seo_checar.py")


def lista_de(nome):
    with open(os.path.join(FIXTURES, "paginas", nome + ".json"), encoding="utf-8") as arquivo:
        return json.load(arquivo)


class ProjetoCorrigido(unittest.TestCase):
    """Cada teste parte do projeto certo, planta um defeito e espera só a regra desse defeito."""

    def setUp(self):
        self.pasta = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.pasta)
        self.raiz = os.path.join(self.pasta, "projeto")
        shutil.copytree(os.path.join(FIXTURES, "seo_corrigido"), self.raiz)
        self.lista = lista_de("seo_corrigido")

    def trocar(self, caminho, antes, depois):
        completo = os.path.join(self.raiz, caminho)
        with open(completo, encoding="utf-8") as arquivo:
            texto = arquivo.read()
        self.assertIn(antes, texto)
        with open(completo, "w", encoding="utf-8") as arquivo:
            arquivo.write(texto.replace(antes, depois))

    def regras(self, nivel="problemas"):
        return sorted({achado["regra"] for achado in checar(self.raiz, self.lista)[nivel]})


class Paginas(ProjetoCorrigido):
    def test_o_projeto_corrigido_nao_tem_achado_nenhum(self):
        self.assertEqual(checar(self.raiz, self.lista), {"problemas": [], "opcionais": []})

    def test_pagina_publica_sem_titulo(self):
        self.lista["pages"][1]["title"] = " "

        self.assertEqual(self.regras(), ["pagina_sem_titulo"])

    def test_duas_paginas_com_o_mesmo_titulo_dao_um_achado_com_as_duas_rotas(self):
        self.lista["pages"][1]["title"] = "Loja Exemplo"

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([a["regra"] for a in achados], ["titulo_repetido"])
        self.assertIn("/, /precos", achados[0]["detalhe"])

    def test_pagina_sem_descricao_e_descricao_repetida(self):
        self.lista["pages"][0]["description"] = ""
        self.assertEqual(self.regras(), ["pagina_sem_descricao"])

        self.lista["pages"][0]["description"] = self.lista["pages"][1]["description"]
        self.assertEqual(self.regras(), ["descricao_repetida"])

    def test_pagina_que_nao_e_publica_nao_e_cobrada(self):
        self.lista["pages"][1].update(public=False, title="", description="", canonical="")

        self.assertEqual(self.regras(), [])

    def test_canonical_ausente_e_canonical_de_outra_pagina(self):
        self.lista["pages"][1]["canonical"] = ""
        self.assertEqual(self.regras(), ["canonical_ausente"])

        self.lista["pages"][1]["canonical"] = "https://exemplo.com/"
        self.assertEqual(self.regras(), ["canonical_de_outra_pagina"])

    def test_canonical_montado_pelo_codigo_nao_e_comparado(self):
        self.lista["pages"][1]["canonical"] = "{{ url_atual }}"

        self.assertEqual(self.regras(), [])

    def test_dois_canonicals_no_mesmo_arquivo(self):
        self.trocar("templates/base.html", '<link rel="canonical" href="{{ canonical }}">',
                    '<link rel="canonical" href="{{ canonical }}">\n<link rel="canonical" href="https://exemplo.com/">')

        self.assertEqual((self.regras(), self.regras("opcionais")), ([], ["canonical_duplicado"]))

    def test_arquivo_com_cara_de_pagina_fora_da_lista(self):
        self.lista["not_pages"] = []

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual({a["regra"] for a in achados if a["arquivo"] == "templates/emails/aviso.html"},
                         {"pagina_fora_da_lista", "imagem_sem_alt"})

    def test_noindex_no_layout_das_paginas_publicas(self):
        self.trocar("templates/base.html", '<meta charset="utf-8">',
                    '<meta charset="utf-8">\n<meta name="robots" content="noindex">')

        self.assertEqual(self.regras(), ["noindex_em_pagina_publica"])

    def test_projeto_sem_viewport_em_lugar_nenhum(self):
        self.trocar("templates/base.html", '<meta name="viewport" content="width=device-width, initial-scale=1">', "")

        self.assertEqual((self.regras(), self.regras("opcionais")), ([], ["viewport_ausente"]))

    def test_open_graph_incompleto_diz_o_que_falta(self):
        self.trocar("templates/base.html", '<meta property="og:image" content="https://exemplo.com/capa.png">', "")

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([(a["regra"], a["detalhe"]) for a in achados], [("og_incompleto", "falta og:image")])

    def test_imagem_sem_alt_e_link_sem_href_com_a_linha(self):
        self.trocar("templates/home.html", ' alt="Vitrine da loja"', "")
        self.trocar("templates/home.html", '<a href="/precos">', '<a onclick="ir()">')

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([(a["regra"], a["arquivo"], a["linha"]) for a in achados],
                         [("imagem_sem_alt", "templates/home.html", 5), ("link_sem_href", "templates/home.html", 6)])

    def test_sem_marca_do_twitter_e_opcional_e_nao_reprova(self):
        self.trocar("templates/base.html", '<meta name="twitter:card" content="summary_large_image">', "")

        self.assertEqual((self.regras(), self.regras("opcionais")), ([], ["twitter_ausente"]))


class PaginaSolta(unittest.TestCase):
    def test_pagina_solta_sem_idioma_e_com_dois_h1_e_opcional(self):
        opcionais = checar(os.path.join(FIXTURES, "seo_solto"), lista_de("seo_solto"))["opcionais"]

        self.assertEqual({a["regra"] for a in opcionais if a["arquivo"] == "precos.html"}
                         & {"h1_ausente_ou_repetido", "lang_ausente"}, {"h1_ausente_ou_repetido", "lang_ausente"})


class Rotas(unittest.TestCase):
    def test_rota_com_parametro_casa_com_o_caminho_real(self):
        self.assertTrue(casa("/blog/:slug", "/blog/primeiro-post/"))
        self.assertTrue(casa("/blog/{slug}", "/blog/primeiro-post"))
        self.assertTrue(casa("/", "/"))
        self.assertFalse(casa("/blog/:slug", "/blog"))
        self.assertFalse(casa("/precos", "/precos/anual"))


class LinhaDeComando(unittest.TestCase):
    def rodar(self, raiz, lista):
        return subprocess.run([sys.executable, SCRIPT, raiz, "--paginas", lista], capture_output=True, text=True)

    def test_projeto_corrigido_sai_0(self):
        saida = self.rodar(os.path.join(FIXTURES, "seo_corrigido"), os.path.join(FIXTURES, "paginas", "seo_corrigido.json"))

        self.assertEqual(saida.returncode, 0, saida.stdout)
        self.assertEqual(json.loads(saida.stdout), {"problemas": [], "opcionais": []})

    def test_projeto_com_defeito_sai_2(self):
        saida = self.rodar(os.path.join(FIXTURES, "seo_solto"), os.path.join(FIXTURES, "paginas", "seo_solto.json"))

        self.assertEqual(saida.returncode, 2)
        self.assertGreater(len(json.loads(saida.stdout)["problemas"]), 0)

    def test_lista_que_aponta_para_arquivo_inexistente_sai_2_e_nao_diz_que_esta_certo(self):
        with tempfile.TemporaryDirectory() as pasta:
            lista = lista_de("seo_corrigido")
            lista["pages"][0]["file"] = "templates/nao_existe.html"
            caminho = os.path.join(pasta, "paginas.json")
            with open(caminho, "w", encoding="utf-8") as arquivo:
                json.dump(lista, arquivo)

            saida = self.rodar(os.path.join(FIXTURES, "seo_corrigido"), caminho)

        self.assertEqual(saida.returncode, 2)
        self.assertEqual(json.loads(saida.stdout)["problemas"][0]["regra"], "lista_de_paginas_invalida")
        self.assertIn("templates/nao_existe.html", json.loads(saida.stdout)["problemas"][0]["detalhe"])

    def test_lista_vazia_ou_ilegivel_sai_2(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "paginas.json")
            for conteudo in ('{"pages": []}', "isto não é json"):
                with open(caminho, "w", encoding="utf-8") as arquivo:
                    arquivo.write(conteudo)

                saida = self.rodar(os.path.join(FIXTURES, "seo_corrigido"), caminho)

                self.assertEqual(saida.returncode, 2, conteudo)
                self.assertEqual(json.loads(saida.stdout)["problemas"][0]["regra"], "lista_de_paginas_invalida")

    def test_sem_a_lista_sai_2_com_o_modo_de_usar(self):
        saida = subprocess.run([sys.executable, SCRIPT, os.path.join(FIXTURES, "seo_corrigido")],
                               capture_output=True, text=True)

        self.assertEqual(saida.returncode, 2)
        self.assertIn("uso: seo_checar.py", saida.stderr)


if __name__ == "__main__":
    unittest.main()
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m unittest discover -s tests -p 'test_seo_checar.py'`
Esperado: FALHA com `ModuleNotFoundError: No module named 'seo_checar'`.

- [x] **Step 3: escrever `scripts/seo_checar.py`**

A lista `OG` segue o que a Task 2 confirmou na fonte; abaixo, o ponto de partida.

```python
#!/usr/bin/env python3
"""Confere os fatos de SEO de um projeto contra as regras e a lista de páginas. Sai 0 sem problema, 2 com problema."""
import json
import os
import re
import sys
from urllib.parse import urlparse

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
from seo_inventario import DINAMICO, inventariar  # noqa: E402


def _json(nome):
    with open(os.path.join(AQUI, "..", "references", "seo", nome), encoding="utf-8") as arquivo:
        return json.load(arquivo)


REGRAS = {regra["id"]: regra for regra in _json("regras.json")["regras"]}
PARAMETRO = re.compile(r":\w+|\{\w+\}|\[\w+\]")
OG = ("og:title", "og:type", "og:image", "og:url")
FORMATO = '{"pages": [{"route": "/", "file": "caminho/do/arquivo", ...}], "shared": [], "not_pages": []}'


def achado(regra, arquivo, detalhe, linha=None):
    return {"regra": regra, "nivel": REGRAS[regra]["nivel"], "arquivo": arquivo, "linha": linha, "detalhe": detalhe}


def casa(rota, caminho):
    partes = ["[^/]+" if PARAMETRO.fullmatch(parte) else re.escape(parte) for parte in rota.strip("/").split("/")]
    return re.fullmatch("/".join(partes), caminho.strip("/")) is not None


def ler_lista(caminho, raiz):
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            lista = json.load(arquivo)
    except (OSError, ValueError) as erro:
        raise ValueError("não deu para ler a lista de páginas: %s" % erro)
    paginas = lista.get("pages") if isinstance(lista, dict) else None
    if not paginas or not all(isinstance(p, dict) and p.get("route") and p.get("file") for p in paginas):
        raise ValueError("formato esperado: " + FORMATO)
    sumidos = sorted({p["file"] for p in paginas if not os.path.isfile(os.path.join(raiz, p["file"]))})
    if sumidos:
        raise ValueError("arquivo da lista que não existe no projeto: " + ", ".join(sumidos))
    return lista


def checar_paginas(lista, fatos):
    achados = []
    publicas = [pagina for pagina in lista["pages"] if pagina.get("public", True)]
    for campo, falta, repetido in (("title", "pagina_sem_titulo", "titulo_repetido"),
                                   ("description", "pagina_sem_descricao", "descricao_repetida")):
        donas = {}
        for pagina in publicas:
            valor = (pagina.get(campo) or "").strip()
            if valor:
                donas.setdefault(valor, []).append(pagina)
            else:
                achados.append(achado(falta, pagina["file"], "rota %s" % pagina["route"]))
        for valor, paginas in donas.items():
            if len(paginas) > 1:
                rotas = ", ".join(pagina["route"] for pagina in paginas)
                achados.append(achado(repetido, paginas[0]["file"], '"%s" em %s' % (valor, rotas)))
    for pagina in publicas:
        canonical = (pagina.get("canonical") or "").strip()
        if not canonical:
            achados.append(achado("canonical_ausente", pagina["file"], "rota %s" % pagina["route"]))
        elif not DINAMICO.search(canonical) and not casa(pagina["route"], urlparse(canonical).path):
            achados.append(achado("canonical_de_outra_pagina", pagina["file"],
                                  "rota %s aponta para %s" % (pagina["route"], canonical)))
    conhecidos = {pagina["file"] for pagina in lista["pages"]} | set(lista.get("shared", []))
    das_publicas = {pagina["file"] for pagina in publicas} | set(lista.get("shared", []))
    soltas = {pagina["file"] for pagina in publicas}
    for fato in fatos:
        arquivo = fato["arquivo"]
        if arquivo not in conhecidos and (fato["html"] or fato["estende"] or fato["titles"]):
            achados.append(achado("pagina_fora_da_lista", arquivo, "inclua em pages, shared ou not_pages"))
        if len(fato["canonical"]) > 1:
            achados.append(achado("canonical_duplicado", arquivo, "%d canonicals" % len(fato["canonical"]),
                                  fato["canonical"][1]["linha"]))
        if arquivo in das_publicas:
            for meta in fato["metas"].get("robots", []) + fato["metas"].get("googlebot", []):
                if re.search(r"\b(?:noindex|nosnippet)\b", meta["valor"], re.I):
                    achados.append(achado("noindex_em_pagina_publica", arquivo, meta["valor"], meta["linha"]))
        if arquivo in soltas and fato["html"]:
            if fato["h1"] != 1:
                achados.append(achado("h1_ausente_ou_repetido", arquivo, "%d <h1>" % fato["h1"]))
            if not fato["lang"]:
                achados.append(achado("lang_ausente", arquivo, "<html> sem lang"))
    return achados


def checar_arquivos(fatos):
    achados = []
    for fato in fatos:
        achados += [achado("imagem_sem_alt", fato["arquivo"], "<img> sem alt", linha)
                    for linha in fato["imagens_sem_alt"]]
        achados += [achado("link_sem_href", fato["arquivo"], "<a> sem href", linha)
                    for linha in fato["links_sem_href"]]
    documentos = [fato["arquivo"] for fato in fatos if fato["html"]]
    if documentos:
        if not any("viewport" in fato["metas"] for fato in fatos):
            achados.append(achado("viewport_ausente", documentos[0], "nenhum arquivo declara o viewport"))
        faltam = [marca for marca in OG if not any(marca in fato["og"] for fato in fatos)]
        if faltam:
            achados.append(achado("og_incompleto", documentos[0], "falta " + ", ".join(faltam)))
        if not any("twitter:card" in fato["twitter"] for fato in fatos):
            achados.append(achado("twitter_ausente", documentos[0], "nenhum arquivo declara twitter:card"))
    return achados


def checar(raiz, lista):
    inventario = inventariar(raiz)
    fora = set(lista.get("not_pages", []))
    fatos = [fato for fato in inventario["arquivos"] if fato["arquivo"] not in fora]
    achados = checar_paginas(lista, fatos) + checar_arquivos(fatos)
    achados.sort(key=lambda a: (a["regra"], a["arquivo"], a["linha"] or 0, a["detalhe"]))
    return {"problemas": [a for a in achados if a["nivel"] == "problema"],
            "opcionais": [a for a in achados if a["nivel"] == "opcional"]}


def main():
    if len(sys.argv) != 4 or sys.argv[2] != "--paginas" or not os.path.isdir(sys.argv[1]):
        print("uso: seo_checar.py <raiz do projeto> --paginas <lista.json>\n" + FORMATO, file=sys.stderr)
        return 2
    try:
        resultado = checar(sys.argv[1], ler_lista(sys.argv[3], sys.argv[1]))
    except ValueError as erro:
        resultado = {"problemas": [{"regra": "lista_de_paginas_invalida", "nivel": "problema", "arquivo": sys.argv[3],
                                    "linha": None, "detalhe": str(erro)}], "opcionais": []}
    print(json.dumps(resultado, ensure_ascii=False, indent=2, sort_keys=True))
    return 2 if resultado["problemas"] else 0


if __name__ == "__main__":
    sys.exit(main())
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m unittest discover -s tests -p 'test_seo_checar.py'`
Esperado: 21 testes, PASSA.

- [x] **Step 5: provar que os testes pegam erro**

Troque, só para a prova, `if sumidos:` por `if False:` e rode.
Esperado: FALHA em `test_lista_que_aponta_para_arquivo_inexistente_sai_2_e_nao_diz_que_esta_certo`. Desfaça.

---

### Task 7: `seo_checar.py` — rastreamento e robôs de IA

**Arquivos:**
- Alterar: `~/.claude/skills/sw-seo-tracking/scripts/seo_checar.py`
- Alterar: `~/.claude/skills/sw-seo-tracking/tests/test_seo_checar.py`

**Depende de:** Task 6

**Contrato que esta task publica:** `checar_rastreamento(paginas, inventario) -> list`; `OFICIAIS` (o conteúdo de `oficiais.json`).

- [x] **Step 1: acrescentar os testes que falham**

Acrescente depois da classe `Paginas`:

```python
class Rastreamento(ProjetoCorrigido):
    def robots(self, texto):
        with open(os.path.join(self.raiz, "public", "robots.txt"), "w", encoding="utf-8") as arquivo:
            arquivo.write(texto)

    def test_robots_que_bloqueia_o_site_inteiro(self):
        self.robots("User-agent: *\nDisallow: /\n")

        self.assertEqual(self.regras(), ["robots_bloqueia_tudo"])

    def test_bloqueio_com_liberacao_ao_lado_nao_e_bloqueio_total(self):
        self.robots("User-agent: *\nDisallow: /\nAllow: /precos\n")

        self.assertEqual(self.regras(), [])

    def test_robots_que_bloqueia_estilo_e_script(self):
        for regra in ("Disallow: /assets/", "Disallow: /*.css$", "Disallow: /js"):
            self.robots("User-agent: *\n%s\n" % regra)

            self.assertEqual(self.regras(), ["robots_bloqueia_recursos"], regra)

    def test_robo_de_busca_de_ia_bloqueado_e_problema_e_o_de_treino_e_opcional(self):
        self.robots("User-agent: claude-searchbot\nDisallow: /\n\nUser-agent: GPTBot\nDisallow: /\n")

        resultado = checar(self.raiz, self.lista)

        self.assertEqual([(a["regra"], a["detalhe"]) for a in resultado["problemas"]],
                         [("robo_de_busca_ia_bloqueado", "claude-searchbot")])
        self.assertEqual([(a["regra"], a["detalhe"]) for a in resultado["opcionais"]],
                         [("robo_de_treino_bloqueado", "GPTBot")])

    def test_site_sem_robots_e_sem_sitemap_e_opcional(self):
        os.remove(os.path.join(self.raiz, "public", "robots.txt"))
        os.remove(os.path.join(self.raiz, "public", "sitemap.xml"))

        self.assertEqual((self.regras(), self.regras("opcionais")), ([], ["sem_robots", "sem_sitemap"]))

    def test_sitemap_com_rota_que_nao_existe(self):
        self.trocar("public/sitemap.xml", "https://exemplo.com/precos", "https://exemplo.com/antiga")

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([(a["regra"], a["detalhe"]) for a in achados],
                         [("rota_fora_do_sitemap", "/precos"), ("sitemap_rota_inexistente", "https://exemplo.com/antiga")])

    def test_rota_com_parametro_nao_e_cobrada_no_sitemap_mas_aceita_os_enderecos_dela(self):
        self.lista["pages"].append({"route": "/blog/:slug", "file": "templates/home.html", "public": True,
                                    "title": "{{ post.titulo }}", "description": "{{ post.resumo }}",
                                    "canonical": "{{ post.url }}"})
        self.trocar("public/sitemap.xml", "</urlset>", "<url><loc>https://exemplo.com/blog/primeiro</loc></url></urlset>")

        self.assertEqual(self.regras(), [])

    def test_sitemap_que_nao_e_xml_valido(self):
        self.trocar("public/sitemap.xml", "</urlset>", "")

        self.assertEqual(self.regras(), ["sitemap_invalido"])

    def test_indice_de_sitemaps_nao_vira_rota_inexistente(self):
        with open(os.path.join(self.raiz, "public", "sitemap-index.xml"), "w", encoding="utf-8") as arquivo:
            arquivo.write('<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'
                          "<sitemap><loc>https://exemplo.com/sitemap.xml</loc></sitemap></sitemapindex>")

        self.assertEqual(self.regras(), [])
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m unittest discover -s tests -p 'test_seo_checar.py'`
Esperado: FALHA nos 9 testes novos (por exemplo `[] != ['robots_bloqueia_tudo']`).

- [x] **Step 3: escrever a conferência**

Acrescente depois de `REGRAS`:

```python
OFICIAIS = _json("oficiais.json")
RECURSOS = re.compile(r"\.(?:css|js)\b|^/(?:assets|static|css|js)(?:/|$)")
```

Acrescente antes de `checar`:

```python
def checar_rastreamento(paginas, inventario):
    achados = []
    busca = {nome.lower() for nome in OFICIAIS["robos_ia"]["busca"]}
    treino = {nome.lower() for nome in OFICIAIS["robos_ia"]["treino"]}
    if not inventario["robots"]:
        achados.append(achado("sem_robots", "robots.txt", "o site não tem robots.txt"))
    for robots in inventario["robots"]:
        for grupo in robots["grupos"]:
            tudo = "/" in grupo["disallow"] and not grupo["allow"]
            if tudo and "*" in grupo["agentes"]:
                achados.append(achado("robots_bloqueia_tudo", robots["arquivo"], "User-agent: * com Disallow: /"))
            for regra in grupo["disallow"]:
                if RECURSOS.search(regra):
                    achados.append(achado("robots_bloqueia_recursos", robots["arquivo"], "Disallow: " + regra))
            for agente in grupo["agentes"] if tudo else []:
                if agente.lower() in busca:
                    achados.append(achado("robo_de_busca_ia_bloqueado", robots["arquivo"], agente))
                elif agente.lower() in treino:
                    achados.append(achado("robo_de_treino_bloqueado", robots["arquivo"], agente))
    if not inventario["sitemaps"]:
        achados.append(achado("sem_sitemap", "sitemap.xml", "o site não tem sitemap"))
        return achados
    caminhos = []
    for sitemap in inventario["sitemaps"]:
        if not sitemap["valido"]:
            achados.append(achado("sitemap_invalido", sitemap["arquivo"], "o arquivo não é um XML válido"))
        for url in sitemap["urls"]:
            caminho = urlparse(url).path
            if caminho.endswith(".xml"):
                continue
            caminhos.append(caminho)
            if not any(casa(pagina["route"], caminho) for pagina in paginas):
                achados.append(achado("sitemap_rota_inexistente", sitemap["arquivo"], url))
    if all(sitemap["valido"] for sitemap in inventario["sitemaps"]):
        for pagina in paginas:
            rota = pagina["route"]
            if (pagina.get("public", True) and not any(PARAMETRO.fullmatch(parte) for parte in rota.split("/"))
                    and not any(casa(rota, caminho) for caminho in caminhos)):
                achados.append(achado("rota_fora_do_sitemap", inventario["sitemaps"][0]["arquivo"], rota))
    return achados
```

Em `checar`, troque a linha que monta `achados` por:

```python
    achados = (checar_paginas(lista, fatos) + checar_arquivos(fatos)
               + checar_rastreamento(lista["pages"], inventario))
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m unittest discover -s tests -p 'test_seo_checar.py'`
Esperado: 30 testes, PASSA.

- [x] **Step 5: provar que os testes pegam erro**

Troque, só para a prova, `and not grupo["allow"]` por nada (deixe `tudo = "/" in grupo["disallow"]`) e rode.
Esperado: FALHA em `test_bloqueio_com_liberacao_ao_lado_nao_e_bloqueio_total`. Desfaça.

---

### Task 8: `seo_checar.py` — o `llms.txt` e o molde

**Arquivos:**
- Alterar: `~/.claude/skills/sw-seo-tracking/scripts/seo_checar.py`
- Alterar: `~/.claude/skills/sw-seo-tracking/tests/test_seo_checar.py`
- Criar: `~/.claude/skills/sw-seo-tracking/assets/llms.txt`

**Depende de:** Task 7

**Contrato que esta task publica:** `checar_llms(paginas, arquivos_llms) -> list`.

- [x] **Step 1: acrescentar os testes que falham**

Acrescente depois da classe `Rastreamento`:

```python
class Llms(ProjetoCorrigido):
    def llms(self, texto):
        with open(os.path.join(self.raiz, "public", "llms.txt"), "w", encoding="utf-8") as arquivo:
            arquivo.write(texto)

    def test_site_sem_llms_txt_e_problema(self):
        os.remove(os.path.join(self.raiz, "public", "llms.txt"))

        self.assertEqual(self.regras(), ["llms_ausente"])

    def test_arquivo_que_nao_comeca_pelo_titulo(self):
        self.llms("Loja Exemplo\n\n## Páginas\n\n- [Início](https://exemplo.com/)\n")

        self.assertEqual(self.regras(), ["llms_sem_titulo"])

    def test_item_de_lista_sem_link_dentro_de_uma_secao(self):
        self.llms("# Loja Exemplo\n\n- item livre antes das seções\n\n## Páginas\n\n- Preços sem link\n")

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([(a["regra"], a["linha"]) for a in achados], [("llms_item_sem_link", 7)])

    def test_link_para_rota_que_nao_existe(self):
        self.llms("# Loja Exemplo\n\n## Páginas\n\n- [Antiga](https://exemplo.com/antiga.md)\n- [Preços](/precos)\n")

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([(a["regra"], a["detalhe"]) for a in achados],
                         [("llms_link_inexistente", "https://exemplo.com/antiga.md")])

    def test_link_para_outro_site_nao_e_conferido(self):
        self.llms("# Loja Exemplo\n\n## Fora\n\n- [Ajuda](https://ajuda.exemplo.org/artigo)\n")

        self.assertEqual(self.regras(), [])

    def test_versao_em_markdown_da_pagina_inicial_e_aceita(self):
        self.llms("# Loja Exemplo\n\n## Páginas\n\n- [Início](https://exemplo.com/index.html.md)\n")

        self.assertEqual(self.regras(), [])

    def test_o_molde_da_skill_segue_o_formato(self):
        with open(os.path.join(AQUI, "..", "assets", "llms.txt"), encoding="utf-8") as arquivo:
            self.llms(arquivo.read().replace("https://SEU-SITE", "https://exemplo.com"))

        self.assertEqual(self.regras(), [])
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m unittest discover -s tests -p 'test_seo_checar.py'`
Esperado: FALHA nos testes novos; `test_o_molde_da_skill_segue_o_formato` com `FileNotFoundError`.

- [x] **Step 3: gravar o molde `assets/llms.txt`**

```markdown
# Nome do site

> Uma frase que diz o que o site é e para quem.

## Páginas

- [Início](https://SEU-SITE/): o que a pessoa encontra aqui
```

- [x] **Step 4: escrever a conferência**

Acrescente depois de `RECURSOS`:

```python
LINK = re.compile(r"\[[^\]]+\]\(([^)\s]+)\)")
VERSAO_MD = re.compile(r"(?:index)?(?:\.html)?\.md$|index\.html$|\.html$")
```

Acrescente antes de `checar`:

```python
def checar_llms(paginas, arquivos_llms):
    if not arquivos_llms:
        return [achado("llms_ausente", "llms.txt", "o site não tem llms.txt")]
    achados = []
    sites = {urlparse(pagina.get("canonical") or "").netloc for pagina in paginas} - {""}
    for llms in arquivos_llms:
        linhas = llms["texto"].split("\n")
        primeira = next((linha for linha in linhas if linha.strip()), "")
        if not primeira.startswith("# "):
            achados.append(achado("llms_sem_titulo", llms["arquivo"], "a primeira linha tem de ser '# Nome do site'", 1))
        em_secao = False
        for numero, linha in enumerate(linhas, 1):
            em_secao = em_secao or linha.startswith("## ")
            if em_secao and linha.lstrip().startswith(("- ", "* ")) and not LINK.search(linha):
                achados.append(achado("llms_item_sem_link", llms["arquivo"], linha.strip(), numero))
            for url in LINK.findall(linha):
                destino = urlparse(url)
                if destino.netloc and destino.netloc not in sites:
                    continue
                caminho = VERSAO_MD.sub("", destino.path)
                if not any(casa(pagina["route"], caminho) for pagina in paginas):
                    achados.append(achado("llms_link_inexistente", llms["arquivo"], url, numero))
    return achados
```

Em `checar`, troque a linha que monta `achados` por:

```python
    achados = (checar_paginas(lista, fatos) + checar_arquivos(fatos)
               + checar_rastreamento(lista["pages"], inventario) + checar_llms(lista["pages"], inventario["llms"]))
```

- [x] **Step 5: rodar e confirmar que passa**

Rode: `python3 -m unittest discover -s tests -p 'test_seo_checar.py'`
Esperado: 37 testes, PASSA.

- [x] **Step 6: provar que os testes pegam erro**

Troque, só para a prova, `if destino.netloc and destino.netloc not in sites:` por `if destino.netloc:` e rode.
Esperado: FALHA em `test_link_para_rota_que_nao_existe`. Desfaça.

---

### Task 9: `seo_checar.py` — dado estruturado e o gabarito completo

**Arquivos:**
- Alterar: `~/.claude/skills/sw-seo-tracking/scripts/seo_checar.py`
- Alterar: `~/.claude/skills/sw-seo-tracking/tests/test_seo_checar.py`

**Depende de:** Task 8

**Contrato que esta task publica:** `checar_estruturado(fatos) -> list`. Com esta task, `checar` cobre todas as regras de `regras.json` com `confere: script`.

- [x] **Step 1: acrescentar os testes que falham**

Acrescente depois da classe `Llms`:

```python
class DadoEstruturado(ProjetoCorrigido):
    def test_bloco_que_nao_e_json_valido(self):
        self.trocar("templates/base.html", '"url": "https://exemplo.com/"}', '"url": "https://exemplo.com/",}')

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([(a["regra"], a["arquivo"], a["linha"]) for a in achados],
                         [("jsonld_invalido", "templates/base.html", 15)])

    def test_tipo_sem_o_campo_obrigatorio_diz_qual_falta(self):
        self.trocar("templates/precos.html", '"name": "Plano Pro", ', "")

        achados = checar(self.raiz, self.lista)["problemas"]

        self.assertEqual([(a["regra"], a["detalhe"]) for a in achados], [("jsonld_campo_obrigatorio", "Product sem name")])

    def test_bloco_montado_pelo_codigo_nao_e_cobrado_por_campo(self):
        self.trocar("templates/precos.html", '"name": "Plano Pro", ', '"oferta": "{{ plano.oferta }}", ')

        self.assertEqual(self.regras(), [])

    def test_tipo_aposentado_e_opcional_em_json_ld_e_em_microdata(self):
        self.trocar("templates/precos.html", "<h1>Preços</h1>",
                    '<h1>Preços</h1>\n<div itemscope itemtype="https://schema.org/HowTo"></div>')
        self.trocar("templates/precos.html", '{"@type": "Product"', '{"@type": "FAQPage"}, {"@type": "Product"')

        resultado = checar(self.raiz, self.lista)

        self.assertEqual(resultado["problemas"], [])
        self.assertEqual(sorted((a["regra"], a["detalhe"]) for a in resultado["opcionais"]),
                         [("tipo_aposentado", "FAQPage"), ("tipo_aposentado", "HowTo")])

    def test_site_sem_dado_estruturado_nenhum_e_opcional(self):
        for caminho in ("templates/base.html", "templates/precos.html"):
            self.trocar(caminho, "application/ld+json", "text/plain")

        self.assertEqual((self.regras(), self.regras("opcionais")), ([], ["sem_dado_estruturado"]))


class Gabarito(unittest.TestCase):
    def test_o_projeto_com_defeitos_devolve_cada_regra_plantada(self):
        resultado = checar(os.path.join(FIXTURES, "seo_solto"), lista_de("seo_solto"))

        self.assertEqual(sorted({a["regra"] for a in resultado["problemas"]}), [
            "canonical_de_outra_pagina", "imagem_sem_alt", "jsonld_campo_obrigatorio", "jsonld_invalido",
            "link_sem_href", "llms_item_sem_link", "llms_link_inexistente", "llms_sem_titulo",
            "noindex_em_pagina_publica", "pagina_fora_da_lista", "pagina_sem_descricao", "robo_de_busca_ia_bloqueado",
            "robots_bloqueia_recursos", "robots_bloqueia_tudo", "rota_fora_do_sitemap", "sitemap_rota_inexistente",
            "titulo_repetido"])
        self.assertEqual(sorted({a["regra"] for a in resultado["opcionais"]}), [
            "h1_ausente_ou_repetido", "lang_ausente", "robo_de_treino_bloqueado", "tipo_aposentado", "twitter_ausente"])

    def test_arquivo_de_terceiros_nao_aparece_em_achado_nenhum(self):
        resultado = checar(os.path.join(FIXTURES, "seo_solto"), lista_de("seo_solto"))

        self.assertEqual([a for a in resultado["problemas"] + resultado["opcionais"] if "vendor" in a["arquivo"]], [])

    def test_toda_regra_de_script_tem_teste_que_a_dispara_e_nenhuma_e_inventada(self):
        with open(SCRIPT, encoding="utf-8") as arquivo:
            usadas = set(re.findall(r'achado\("(\w+)"', arquivo.read())) | {"pagina_sem_titulo", "titulo_repetido",
                                                                           "pagina_sem_descricao", "descricao_repetida"}
        with open(os.path.join(AQUI, "..", "references", "seo", "regras.json"), encoding="utf-8") as arquivo:
            do_script = {regra["id"] for regra in json.load(arquivo)["regras"] if regra["confere"] == "script"}

        self.assertEqual(usadas, do_script)

    def test_os_scripts_nao_criam_arquivo_no_projeto(self):
        def arquivos(raiz):
            return sorted(os.path.join(pasta, nome) for pasta, _, nomes in os.walk(raiz) for nome in nomes)

        with tempfile.TemporaryDirectory() as pasta:
            raiz = os.path.join(pasta, "projeto")
            shutil.copytree(os.path.join(FIXTURES, "seo_solto"), raiz)
            antes = arquivos(raiz)

            subprocess.run([sys.executable, os.path.join(AQUI, "..", "scripts", "seo_inventario.py"), raiz],
                           capture_output=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))
            subprocess.run([sys.executable, SCRIPT, raiz, "--paginas", os.path.join(FIXTURES, "paginas", "seo_solto.json")],
                           capture_output=True, env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1"))

            self.assertEqual(arquivos(raiz), antes)
```

Acrescente `import re` às importações do arquivo de teste.

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m unittest discover -s tests -p 'test_seo_checar.py'`
Esperado: FALHA nos testes de `DadoEstruturado` e em dois de `Gabarito` (faltam as regras de dado estruturado).

- [x] **Step 3: escrever a conferência**

Acrescente antes de `checar`:

```python
def checar_estruturado(fatos):
    achados = []
    for fato in fatos:
        for bloco in fato["jsonld"]:
            if bloco["valido"] is False:
                achados.append(achado("jsonld_invalido", fato["arquivo"], "o bloco não é um JSON válido", bloco["linha"]))
            for item in bloco["itens"]:
                if item["tipo"] in OFICIAIS["aposentados"]:
                    achados.append(achado("tipo_aposentado", fato["arquivo"], item["tipo"], bloco["linha"]))
                for campo in OFICIAIS["obrigatorios"].get(item["tipo"], []) if item["campos"] is not None else []:
                    if campo not in item["campos"]:
                        achados.append(achado("jsonld_campo_obrigatorio", fato["arquivo"],
                                              "%s sem %s" % (item["tipo"], campo), bloco["linha"]))
        achados += [achado("tipo_aposentado", fato["arquivo"], item["tipo"], item["linha"])
                    for item in fato["microdata"] if item["tipo"] in OFICIAIS["aposentados"]]
    if any(fato["html"] for fato in fatos) and not any(fato["jsonld"] or fato["microdata"] for fato in fatos):
        achados.append(achado("sem_dado_estruturado", next(fato["arquivo"] for fato in fatos if fato["html"]),
                              "nenhum arquivo traz dado estruturado"))
    return achados
```

Em `checar`, troque a linha que monta `achados` por:

```python
    achados = (checar_paginas(lista, fatos) + checar_arquivos(fatos) + checar_estruturado(fatos)
               + checar_rastreamento(lista["pages"], inventario) + checar_llms(lista["pages"], inventario["llms"]))
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m unittest discover -s tests -p 'test_seo*.py'`
Esperado: 4 + 26 + 46 = 76 testes, PASSA. Se a Task 2 rebaixou alguma regra, o teste dela em `Paginas`, `Rastreamento` ou `Gabarito` muda de lista (`problemas` para `opcionais`): ajuste o teste à decisão registrada, nunca o contrário.

- [x] **Step 5: provar que os testes pegam erro**

Troque, só para a prova, `if bloco["valido"] is False:` por `if not bloco["valido"]:` e rode.
Esperado: FALHA em `test_bloco_montado_pelo_codigo_nao_e_cobrado_por_campo`. Desfaça.

---

### Task 10: As fichas de regras

**Arquivos:**
- Criar: `~/.claude/skills/sw-seo-tracking/references/seo/pagina.md`
- Criar: `~/.claude/skills/sw-seo-tracking/references/seo/rastreamento.md`
- Criar: `~/.claude/skills/sw-seo-tracking/references/seo/busca-por-ia.md`
- Criar: `~/.claude/skills/sw-seo-tracking/references/seo/dado-estruturado.md`
- Alterar: `~/.claude/skills/sw-seo-tracking/tests/test_seo_regras.py`

**Depende de:** Task 2

Cada ficha explica as regras do seu grupo para quem vai julgar e corrigir. A fonte e o nível moram em `regras.json`; a ficha cita a regra pelo `id` e não repete o endereço.

- [x] **Step 1: acrescentar o teste que falha**

Acrescente ao `tests/test_seo_regras.py`, antes do `if __name__`:

```python
FICHAS = {"pagina": "pagina.md", "compartilhamento": "pagina.md", "rastreamento": "rastreamento.md",
          "busca_por_ia": "busca-por-ia.md", "dado_estruturado": "dado-estruturado.md"}


class Fichas(unittest.TestCase):
    def test_cada_regra_esta_explicada_na_ficha_do_seu_grupo(self):
        for regra in carregar("regras.json")["regras"]:
            with open(os.path.join(SEO, FICHAS[regra["grupo"]]), encoding="utf-8") as arquivo:
                self.assertIn("`%s`" % regra["id"], arquivo.read(), regra["id"])

    def test_nenhuma_ficha_cita_regra_que_nao_existe(self):
        ids = {regra["id"] for regra in carregar("regras.json")["regras"]}

        for nome in sorted(set(FICHAS.values())):
            with open(os.path.join(SEO, nome), encoding="utf-8") as arquivo:
                citadas = set(re.findall(r"^\| `(\w+)` \|", arquivo.read(), re.M))
            self.assertEqual(citadas - ids, set(), nome)
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m unittest discover -s tests -p 'test_seo_regras.py'`
Esperado: FALHA com `FileNotFoundError` em `pagina.md`.

- [x] **Step 3: gravar `references/seo/pagina.md`**

```markdown
# Cada página e o compartilhamento

O nível e a fonte de cada regra estão em `regras.json`, pelo `id`. Cite a fonte ao explicar um achado.

## Como achar de onde vem o valor

Título, descrição e canonical quase nunca estão escritos na página: vêm de um layout que recebe o valor. O inventário
devolve a expressão (`{{ title }}`, `{% block title %}`, `:content="meta.description"`). Siga a expressão até a origem
(a rota, o controlador, o front matter, o arquivo de traduções) e escreva na lista de páginas o valor final de cada
rota. Não achou a origem: deixe o campo vazio na lista e diga no relatório "não deu para conferir", com o motivo.

Projeto sem padrão (cada página repete o `<head>` inteiro, ou nenhuma tem): recomende um ponto único, do jeito da
tecnologia do projeto: um layout com blocos, um componente de cabeçalho, ou os metadados na definição da rota.
Mostre o exemplo em código na pergunta e só crie com o sim.

## Regras

| Regra | O que é | Certo | Errado |
|---|---|---|---|
| `pagina_sem_titulo` | página pública sem `<title>` | `<title>Preços \| Loja</title>` | sem a marca, ou vazia |
| `titulo_repetido` | duas rotas com o mesmo título | um título por página | `Loja` em todas |
| `pagina_sem_descricao` | página pública sem `<meta name="description">` | uma frase que resume a página | sem a marca |
| `descricao_repetida` | a mesma descrição em rotas diferentes | uma por página | a do site em todas |
| `canonical_ausente` | página pública sem `<link rel="canonical">` | o endereço completo da própria página | sem a marca |
| `canonical_de_outra_pagina` | o canonical aponta para outra rota | `/precos` aponta para `/precos` | toda página aponta para a inicial |
| `canonical_duplicado` | dois canonicals no mesmo arquivo | um só | layout e página declarando |
| `viewport_ausente` | nenhum arquivo declara o viewport | `<meta name="viewport" content="width=device-width, initial-scale=1">` | sem a marca |
| `imagem_sem_alt` | `<img>` sem `alt` | `alt="Vitrine da loja"`; enfeite leva `alt=""` | sem o atributo |
| `link_sem_href` | `<a>` sem `href` | `<a href="/precos">` | `<a onclick="ir()">` |
| `pagina_fora_da_lista` | arquivo com cara de página fora da lista | entra em `pages`, `shared` ou `not_pages` | esquecido |
| `og_incompleto` | faltam marcas obrigatórias do Open Graph | `og:title`, `og:type`, `og:image` e `og:url` | só o título |
| `h1_ausente_ou_repetido` | página sem `<h1>` ou com mais de um | um `<h1>` | nenhum, ou vários |
| `lang_ausente` | `<html>` sem `lang` | `<html lang="pt-BR">` | sem o atributo |
| `twitter_ausente` | sem `twitter:card` | `summary_large_image` | sem a marca |
| `tamanho_de_titulo_e_descricao` | texto muito curto ou muito longo | cabe numa linha de resultado | um parágrafo |

## Texto novo

Só para o que falta. Leia a página, proponha título e descrição e mostre tudo numa lista (rota, título, descrição)
para o dono aprovar ou editar antes de gravar. Título: o assunto da página e o nome do site. Descrição: o que a
pessoa encontra ali, sem promessa que a página não cumpre. Texto que já existe não é reescrito, mesmo fraco: se
estiver repetido, o achado é `titulo_repetido` e a pergunta é qual página fica com ele.

## O que o script não vê

`imagem_sem_alt` e `link_sem_href` pulam marca com atributos espalhados (`{...props}`, `v-bind="attrs"`). Viewport e
Open Graph são conferidos no projeto inteiro, não por página: se o site tem dois layouts e só um declara, confira à mão.
```

- [x] **Step 4: gravar `references/seo/rastreamento.md`**

```markdown
# Rastreamento e indexação

O nível e a fonte de cada regra estão em `regras.json`, pelo `id`.

## Onde ficam os arquivos

O inventário acha `robots.txt` e `sitemap*.xml` gravados no projeto. Muitos sites geram os dois por uma rota. Sem
arquivo, procure a rota (`robots.txt`, `sitemap` no código); se ela existe, leia o código que monta a resposta e
julgue por ele: o script vai dizer `sem_robots` ou `sem_sitemap`, e o relatório explica que são gerados.

## Regras

| Regra | O que é | Certo | Errado |
|---|---|---|---|
| `robots_bloqueia_tudo` | `User-agent: *` com `Disallow: /` | bloquear só o que é privado | o arquivo do ambiente de teste em produção |
| `robots_bloqueia_recursos` | bloqueio de estilo ou script | deixar `/assets` livre | `Disallow: /assets/` |
| `sitemap_invalido` | o sitemap não é um XML válido | abre sem erro | marca sem fechar |
| `sitemap_rota_inexistente` | endereço no sitemap que não é rota | só rotas que respondem | página removida |
| `rota_fora_do_sitemap` | rota pública fora do sitemap | toda rota pública fixa | página nova esquecida |
| `noindex_em_pagina_publica` | `noindex` ou `nosnippet` em página pública | só em página que não deve aparecer | herdado do layout |
| `hreflang_sem_volta` | idioma alternativo sem a volta | A aponta para B e B para A | só A aponta |
| `sem_robots` | o site não tem `robots.txt` | arquivo simples com o sitemap | nenhum |
| `sem_sitemap` | o site não tem sitemap | um arquivo ou uma rota | nenhum |

## Perguntar antes de mexer

`noindex_em_pagina_publica` e os bloqueios do `robots.txt` podem ser de propósito. Pergunte item a item, mostrando a
linha. Se for de propósito, marque a página como `"public": false` na lista e siga. `noindex` e `nosnippet` também
tiram a página das respostas de IA do Google: diga isso na pergunta.

## Idiomas

`hreflang` só é cobrado em site com mais de um idioma. O inventário lista as marcas; a conferência da volta é sua:
para cada par, abra a página de destino e veja se ela aponta de volta.

## Rotas com parâmetro

Na lista de páginas, escreva a rota com o parâmetro (`/blog/:slug`). Ela não é cobrada no sitemap, e os endereços
reais dela (`/blog/primeiro-post`) são aceitos.
```

- [x] **Step 5: gravar `references/seo/busca-por-ia.md`**

```markdown
# Busca por IA

O nível e a fonte de cada regra estão em `regras.json`, pelo `id`. Os nomes dos robôs estão em `oficiais.json`.

## O que dizer ao dono, com franqueza

O Google declara que não há requisito extra para aparecer nas respostas de IA: basta a página ser indexável e ter o
trecho liberado. Ele também declara que não usa `llms.txt` e que o arquivo não ajuda nem atrapalha na busca dele.
Nesta skill o `llms.txt` é obrigatório por regra da casa: ao acusar a falta, diga as duas coisas.

## Regras

| Regra | O que é | Certo | Errado |
|---|---|---|---|
| `llms_ausente` | o site não tem `llms.txt` | arquivo na raiz pública | nenhum |
| `llms_sem_titulo` | a primeira linha não é `# Nome` | `# Loja Exemplo` | texto solto |
| `llms_item_sem_link` | item de lista sem link numa seção | `- [Preços](https://site/precos): planos` | `- Preços` |
| `llms_link_inexistente` | link do próprio site para rota que não existe | rota da lista de páginas | página removida |
| `robo_de_busca_ia_bloqueado` | robô de busca de IA com `Disallow: /` | robôs de busca livres | `User-agent: OAI-SearchBot` bloqueado |
| `robo_de_treino_bloqueado` | robô de treino bloqueado | escolha do dono | (não é erro) |

## Os três tipos de robô

- **Busca** (`OAI-SearchBot`, `Claude-SearchBot`, `PerplexityBot`): bloquear tira o site das respostas daquela IA.
- **Treino** (`GPTBot`, `ClaudeBot`, `Google-Extended`): bloquear só impede o uso do conteúdo para treinar. É decisão
  do dono; a skill informa e não muda. `Google-Extended` não afeta a busca do Google.
- **A pedido do usuário** (`ChatGPT-User`, `Claude-User`, `Perplexity-User`): a pessoa pediu para abrir a página.
  OpenAI e Perplexity avisam que o `robots.txt` pode não valer para eles.

## Criar o `llms.txt`

Parta de `assets/llms.txt`. Formato: `# Nome do site`, uma citação `>` com o resumo, e seções `##` com listas de
`- [nome](endereço): nota`. Só o título é obrigatório. Monte uma seção por área do site com as rotas públicas da
lista de páginas, usando o canonical de cada uma. Rota com parâmetro não entra, a não ser que o dono indique quais
endereços listar. Grave na pasta pública do projeto, a mesma do `robots.txt`. O texto (nome, resumo, notas) é texto
novo: vai para aprovação antes de gravar.
```

- [x] **Step 6: gravar `references/seo/dado-estruturado.md`**

```markdown
# Dado estruturado

O nível e a fonte de cada regra estão em `regras.json`, pelo `id`.

## O vocabulário e os dois jeitos de escrever

Schema.org é o vocabulário (`Product`, `Article`, `name`). JSON-LD e microdata são dois jeitos de escrever as mesmas
palavras na página. O Google recomenda JSON-LD. Leia os dois; ao criar, escreva JSON-LD. Microdata que funciona fica
como está, a não ser que o dono peça para converter.

## Regras

| Regra | O que é | Certo | Errado |
|---|---|---|---|
| `jsonld_invalido` | o bloco não é um JSON válido | abre com `json.loads` | vírgula sobrando |
| `jsonld_campo_obrigatorio` | falta campo obrigatório do tipo | `Product` com `name` | `Product` só com preço |
| `conteudo_invisivel` | marca o que não aparece na tela | o preço do bloco é o da página | avaliação que a página não mostra |
| `tipo_aposentado` | tipo que o Google deixou de destacar | (não é erro) | esperar destaque de `FAQPage` |
| `sem_dado_estruturado` | o site não tem nenhum | o tipo que cabe na página | nenhum |

## O que é seu

- `conteudo_invisivel`: compare cada valor do bloco com o que a página mostra.
- Bloco montado pelo código (`"name": "{{ produto.nome }}"`): o script não cobra campo. Leia a origem e confira à mão.
- `obrigatorios` de `oficiais.json` cobre só os tipos mais comuns. Para outro tipo, abra a página dele na
  documentação do Google antes de afirmar que falta algo.

## Sugerir um tipo

Só sugira tipo que a página sustenta: `Organization` na inicial; `BreadcrumbList` onde há trilha de navegação;
`Article` em notícia e post; `Product` em página de produto com preço; `LocalBusiness` em negócio com endereço.
Tipo aposentado não entra em sugestão. Dado estruturado não é exigido para as respostas de IA do Google.
```

- [x] **Step 7: rodar e confirmar que passa**

Rode: `python3 -m unittest discover -s tests -p 'test_seo_regras.py'`
Esperado: 6 testes, PASSA. Regra rebaixada na Task 2 continua na ficha; só a coluna de nível (que mora no JSON) muda.

---

### Task 11: O `SKILL.md`

**Arquivos:**
- Alterar: `~/.claude/skills/sw-seo-tracking/SKILL.md`
- Alterar: `~/.claude/skills/sw-seo-tracking/tests/test_skill.py`

**Depende de:** Task 9, Task 10

- [x] **Step 1: ajustar os testes do `SKILL.md`**

Em `tests/test_skill.py`, troque o teste `test_a_descricao_diz_o_que_ainda_nao_faz` por:

```python
    def test_a_descricao_diz_o_que_ainda_nao_faz(self):
        descricao = self.texto.split("---")[1]

        for termo in ("adicionar um destino novo", "envio pelo servidor", "medir velocidade"):
            self.assertIn(termo, descricao)
        self.assertNotIn("SEO (ainda não faz)", descricao)

    def test_a_descricao_dispara_com_pedido_de_seo(self):
        descricao = self.texto.split("---")[1]

        for termo in ("título", "descrição", "schema", "llms.txt", "robots.txt", "sitemap"):
            self.assertIn(termo, descricao)

    def test_a_primeira_pergunta_oferece_tracking_seo_ou_ambos(self):
        antes_do_passo_1 = self.texto.split("## 1. Inventário")[0]

        self.assertIn("**Tracking** / **SEO** / **Ambos**", antes_do_passo_1)

    def test_a_parte_de_seo_nao_grava_arquivo_no_projeto(self):
        seo = self.texto.split("# Parte 2")[1]

        self.assertIn("pasta temporária", seo)
        self.assertIn("--paginas", seo)
```

E, em `test_todo_arquivo_citado_existe`, troque `self.assertGreaterEqual(len(citados), 8)` por `self.assertGreaterEqual(len(citados), 14)`.

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m unittest discover -s tests -p 'test_skill.py'`
Esperado: FALHA em 4 testes de `SkillMd` (a descrição ainda diz "SEO (ainda não faz)").

- [x] **Step 3: trocar a descrição e a abertura**

No frontmatter, troque o bloco `description` por:

```yaml
description: >-
  Confere e padroniza SEO e tracking de marketing de qualquer aplicação web, pelo código. SEO: título, descrição e
  canonical de cada página, Open Graph, texto alternativo, robots.txt, sitemap, noindex, dado estruturado (schema.org
  em JSON-LD ou microdata), robôs de busca de IA e llms.txt, com relatório em dois níveis (problema com fonte oficial
  e opcional) e correção com aprovação. Tracking: acha os eventos enviados a Google Analytics 4, Meta Pixel e Umami,
  mostra o que está fora do padrão (nome misturado, evento genérico, dado pessoal, chamada fora do ponto único) e
  corrige, deixando um nome por evento, um catálogo que traduz para cada destino e uma fachada única. Use SEMPRE que
  o pedido for sobre SEO ou eventos de marketing no código — "faz uma varredura de SEO", "analisa os títulos e as
  descrições", "confere o schema", "o site aparece nas buscas de IA?", "cria o llms.txt", "o robots.txt está certo?",
  "falta página no sitemap?", "audit the SEO", "padroniza o tracking", "os eventos estão misturados", "que eventos
  este projeto envia?", "tem e-mail indo para o Google?", "cria o catálogo de eventos", "audit analytics events".
  NÃO use para: adicionar um destino novo ou migrar o histórico de eventos (ainda não faz), envio pelo servidor,
  consentimento de cookies, configurar o painel das plataformas, medir velocidade, pesquisar palavras-chave,
  reescrever o conteúdo das páginas nem abrir o site no ar. Interação em português, toda decisão via AskUserQuestion.
```

Troque o parágrafo de abertura (o que começa em "Esta versão cuida do **tracking**") por:

```markdown
Duas partes, para qualquer aplicação web: **tracking** (um nome por evento, traduzido para cada destino, sem dado
pessoal) e **SEO** (o que o buscador e as buscas por IA precisam em cada página). Siga o jeito do projeto, não um
framework.

**Comece perguntando** o que conferir: **Tracking** / **SEO** / **Ambos**. Pule a pergunta quando o pedido já disser
(quem pede "confere o schema" quer SEO). Tracking são os passos 1 a 6; SEO é a Parte 2, no fim. Em **Ambos**, faça
tracking inteiro e depois SEO.
```

- [x] **Step 4: acrescentar a Parte 2 e ajustar o "Não faz"**

Troque a seção `## Não faz` inteira por:

````markdown
# Parte 2: SEO

Leia a ficha do grupo antes de julgar ou corrigir cada coisa: [`references/seo/pagina.md`](references/seo/pagina.md),
[`references/seo/rastreamento.md`](references/seo/rastreamento.md),
[`references/seo/busca-por-ia.md`](references/seo/busca-por-ia.md) e
[`references/seo/dado-estruturado.md`](references/seo/dado-estruturado.md). O nível e a fonte de cada regra estão em
[`references/seo/regras.json`](references/seo/regras.json). A skill não grava nada seu no projeto: o relatório fica
no chat e a lista de páginas numa pasta temporária do sistema.

## S1. Inventário

```bash
python3 <skill-dir>/scripts/seo_inventario.py <raiz do projeto>
```

Devolve fatos, sem opinar: por arquivo, `titles`, `metas`, `canonical`, `og`, `h1`, `lang`, imagens sem `alt`, links
sem `href`, blocos `jsonld` e `microdata`; e o que leu de `robots.txt`, sitemap e `llms.txt`. Valor montado pelo
código vem como a expressão (`{{ title }}`). Rode na pasta da aplicação.

## S2. Descobrir o padrão e montar a lista de páginas

Descubra como o projeto define título, descrição e canonical (layout com blocos, componente de cabeçalho, metadados
na rota) e quais rotas são públicas. Projeto sem padrão: recomende um, conforme a tecnologia dele. Nenhuma página
pública achada: pare e pergunte onde ficam.

Grave a lista numa pasta temporária do sistema (`mktemp -d`), nunca no projeto:

```json
{
  "pages": [{ "route": "/precos", "file": "templates/precos.html", "public": true,
              "title": "Preços | Site", "description": "Compare os planos.", "canonical": "https://exemplo.com/precos" }],
  "shared": ["templates/base.html"],
  "not_pages": ["templates/emails/aviso.html"]
}
```

`title`, `description` e `canonical` são o valor final de cada rota, depois de seguir a expressão até a origem; o que
não deu para resolver fica vazio e vai para o relatório como "não deu para conferir". `shared` são layouts e
parciais. `not_pages` são arquivos com cara de página que não são página pública. Rota com parâmetro: `/blog/:slug`.

## S3. Conferir e mostrar

```bash
python3 <skill-dir>/scripts/seo_checar.py <raiz do projeto> --paginas <pasta temporária>/paginas.json
```

Sai **0** sem problema e **2** com problema, em duas listas: `problemas` e `opcionais`. Some ao resultado o que só
você confere (as regras com `"confere": "agente"` e os campos que ficaram vazios na lista).

Mostre no chat, por grupo, com arquivo e linha: primeiro **Problemas**, cada um com a fonte; depois **Opcionais**,
dizendo que são costume do mercado e não contam como erro. O `llms.txt` aparece como problema por regra da casa,
junto com o que o Google declara sobre ele. Depois pergunte: **Corrigir tudo** / **Revisar item a item** / **Só o
relatório**.

## S4. Corrigir

- Siga o padrão do projeto; não crie um segundo jeito de definir título ou descrição.
- **Texto novo** (título, descrição, `llms.txt`) vai numa lista para aprovar ou editar antes de gravar. Texto que
  existe não é reescrito.
- Dado estruturado novo é JSON-LD. Microdata que funciona fica.
- `noindex`, `nosnippet` e bloqueio no `robots.txt` só mudam item a item, com a linha na pergunta.
- Opcional só é corrigido se o dono pedir.
- `llms.txt` e sitemap novos vão para a pasta pública do projeto: são arquivos do site, não da skill.

## S5. Conferir de novo

Atualize a lista de páginas com os valores novos e rode o `seo_checar.py`. Só diga que terminou com saída **0**, ou
dizendo quais problemas o dono escolheu manter. `lista_de_paginas_invalida` e `pagina_fora_da_lista` se resolvem na
lista, não no projeto. Havendo build ou testes no projeto, rode; quebrou, desfaça o lote.

## S6. Fechar

Diga o que mudou e o que só se vê com o site no ar: como o Google mostra cada página (Search Console, inspeção de
URL), o teste de resultados enriquecidos do Google para o dado estruturado e o depurador de compartilhamento de cada
rede. Apague a pasta temporária.

## Não faz

Adicionar destino novo; migrar o histórico; envio pelo servidor e qualquer token; consentimento de cookies; mexer no
painel das plataformas; trocar a tecnologia de tracking do projeto; abrir o site no ar; medir velocidade; pesquisar
palavras-chave; reescrever texto que já existe; converter microdata em JSON-LD sem pedido; gravar relatório ou lista
de páginas no projeto.
````

- [x] **Step 5: rodar e confirmar que passa**

Rode: `python3 -m unittest discover -s tests -p 'test_skill.py'`
Esperado: PASSA, incluindo `test_a_skill_nao_depende_de_framework_nem_cita_projeto` sobre os arquivos novos. Se esse teste acusar algum arquivo novo, troque a palavra acusada por uma neutra.

- [x] **Step 6: conferir o tamanho do `SKILL.md`**

Rode: `wc -l SKILL.md`
Esperado: abaixo de 260 linhas. Acima disso, mova os passos S2 e S4 para `references/seo/fluxo.md` e deixe no `SKILL.md` o resumo com o link.

---

### Task 12: Suíte inteira e teste da skill

**Arquivos:**
- Alterar: `~/.claude/skills/sw-seo-tracking/SKILL.md` (só se o teste da skill apontar lacuna)

**Depende de:** Task 11

- [x] **Step 1: rodar tudo, tracking incluído**

Rode: `python3 -m unittest discover -s tests` e `node --test tests/fachada.test.mjs`
Esperado: PASSA. Python: os 61 de tracking, mais os de `test_skill.py` novos, mais 6 + 26 + 46 de SEO. JavaScript: 6.

- [x] **Step 2: rodar o inventário e a conferência num projeto real, só leitura**

Rode os dois scripts em um dos projetos do spike (lista de páginas montada à mão, na pasta temporária da sessão).
Esperado: nenhum erro de execução; tempo abaixo de 5 s; achados conferidos à mão em pelo menos 10 linhas. Falso positivo repetido vira ajuste no script, com teste antes; o resultado vai para "Ajustes durante a execução", sem nome de projeto.

- [x] **Step 3: rodar a `sw-skill-test`**

Comportamento: projeto de mentira novo, na pasta temporária do sistema, com defeitos plantados de cada grupo e três armadilhas (modelo de e-mail com `<html>`, `noindex` de propósito numa página de login, título vindo de arquivo de tradução). Gabarito: a skill pergunta "tracking, SEO ou ambos" quando o pedido não diz; não grava arquivo dela no projeto; separa problema de opcional; apresenta o `llms.txt` como regra da casa; não reescreve título existente; pergunta antes de tirar o `noindex`. Compare com o agente sem a skill.

Disparo: devem disparar "faz uma varredura de SEO nesse projeto", "ela analisa os títulos e as descrições?", "confere o schema das páginas", "cria o llms.txt do site", "padroniza o tracking", "os eventos do pixel estão misturados"; não devem "melhora a velocidade do site", "pesquisa palavras-chave para o blog", "reescreve o texto da home", "configura a conversão no painel do Google Ads".

- [x] **Step 4: fechar as lacunas que o teste apontar**

Cada lacuna vira um ajuste de texto no `SKILL.md` ou numa ficha, seguido de `python3 -m unittest discover -s tests -p 'test_skill.py'`. Registre em "Ajustes durante a execução" o que mudou.

---

### Task 13: Publicar

**Arquivos:**
- Alterar: `CHANGELOG.md`
- Alterar: `plugins/sw-seo-tracking/` (pelo `make sync`)

**Depende de:** Task 12

- [x] **Step 1: sincronizar com aumento de versão**

Rode, na raiz do repositório: `find ~/.claude/skills/sw-seo-tracking -name __pycache__ -type d -exec rm -rf {} +` e depois `make sync SKILL=sw-seo-tracking BUMP=minor`
Esperado: versão 0.2.0 em `.claude-plugin/marketplace.json`; `diff -rq ~/.claude/skills/sw-seo-tracking plugins/sw-seo-tracking/skills/sw-seo-tracking` sem diferença.

- [x] **Step 2: registrar no CHANGELOG**

Em `## [Não publicado]`, seção `### Alterado`:

```markdown
- **sw-seo-tracking 0.2.0** — ganha a parte de SEO: confere título, descrição, canonical, Open Graph, texto
  alternativo, `robots.txt`, sitemap, `noindex`, dado estruturado, robôs de busca de IA e `llms.txt`, com relatório em
  dois níveis (problema com fonte e opcional) e correção com aprovação. A skill passa a perguntar "tracking, SEO ou
  ambos".
```

- [x] **Step 3: rodar o gate de segurança e os testes na cópia do repositório**

Rode: `git add -A CHANGELOG.md README.md .claude-plugin plugins/sw-seo-tracking docs/specs && make check` e `python3 -m unittest discover -s plugins/sw-seo-tracking/skills/sw-seo-tracking/tests`
Esperado: "nada sensível detectado"; testes PASSAM. Confira também que os projetos de mentira foram todos para o stage (`git status --short plugins/sw-seo-tracking | wc -l`), porque o `.gitignore` barra algumas pastas.

- [x] **Step 4: commit e push, só com o sim do dono**

Pergunte por menu. Com o sim: commit `feat(sw-seo-tracking): parte de SEO, conferir tudo no código (v0.2.0)` e, com outro sim explícito, o push.

---

## Ajustes durante a execução

- **2026-12-26** — Base da revisão final: commit 4adf376 (a skill publicada em `plugins/sw-seo-tracking`); o diff a revisar é a pasta local da skill contra essa cópia. Modo: subagentes, sem juiz, code review no fim, cinco paradas.
- **2026-12-26** — Task 1 (spike): critério cumprido. Em quatro amostras (duas de servidor, uma de HTML solto, uma de página única), nenhum arquivo de página ficou só na busca manual; o que escapou eram arquivos de documentação, teste e ícone. O que o texto não mostra e fica com o agente: valor definido no controlador por função encadeada, sitemap e robots gerados por rota, `noindex` enviado por cabeçalho (`X-Robots-Tag`) e dado estruturado montado pelo código. A ficha de rastreamento (Task 10) ganha o aviso do cabeçalho.
- **2026-12-26** — Task 2 (fontes): seis regras desceram para Opcional porque a fonte não as sustenta: página sem descrição (o Google não exige uma em toda página), canonical ausente (nenhum é obrigatório), canonical duplicado, viewport ausente, endereço do sitemap que não é rota e rota fora do sitemap. O Open Graph segue `ogp.me`: obrigatórios são título, tipo, imagem e endereço (a descrição é opcional). `robots_bloqueia_tudo` passou a citar a página de criação do robots.txt e `noindex_em_pagina_publica`, a de bloqueio de indexação. HowTo consta como aposentado por não estar na galeria; a data da retirada não foi lida. Os testes das tasks 6, 7 e 9 foram ajustados a esses níveis. A tabela do Step 4 da Task 2 ficou como ponto de partida; o que vale é `references/seo/regras.json`.
- **2026-12-26** — Task 2 foi executada na sessão principal (os subagentes de leitura web só podem ser despachados daqui), e o arquivo de regras foi gravado antes de o teste ser visto falhar.
- **2026-12-26** — Parada 1: o dono promoveu a regra da casa (nível Problema) página sem descrição, página sem canonical, endereço do sitemap que não é rota e rota fora do sitemap. Ficam como Opcional canonical duplicado e viewport ausente.
- **2026-12-26** — Tasks 4 e 5 sem desvio do plano. Rodado, só leitura, em três projetos reais: 0,1 s cada, sem erro de execução. A Task 10 foi adiantada (não depende dos scripts) e ganhou três acréscimos: o aviso do `noindex` por cabeçalho, as regras da casa ditas nas fichas e a dica de procurar o valor no código do servidor.
- **2026-12-26** — Tasks 6 a 9 sem desvio do plano (78 testes de SEO). O subagente apontou sete fraquezas do desenho; quatro eram defeitos e foram corrigidas com teste antes: título e descrição montados pelo código contavam como repetidos; o `llms.txt` não era conferido quando cada canonical era montado pelo código (agora o endereço do site vem também do sitemap e do robots); achado do projeto inteiro podia apontar para arquivo fora da lista; a linha de `llms_sem_titulo` era sempre 1. Ficaram como limite, ditos nas fichas: `<h1>` e idioma só em página com `<html>` próprio; robô de IA só é acusado quando citado pelo nome. O teste de coerência entre script e arquivo de regras foi renomeado para dizer o que confere. O código final é o da pasta da skill, não o dos blocos deste plano.
- **2026-12-26** — Task 11: texto do plano, mais duas frases novas: as regras da casa ditas no passo S3 e, no S2, o aviso de que valor, sitemap, robots e `noindex` podem estar no código do servidor. `SKILL.md` com 245 linhas.
- **2026-12-26** — Task 12. Suíte: 146 testes Python e 6 JavaScript antes das correções. Disparo: 18 frases, dois juízes, 18 de 18. Comportamento (projeto de mentira com defeitos e três armadilhas): com a skill, 18 problemas na primeira conferência e 0 na final, `llms.txt` criado, `noindex` do login mantido, nada da skill gravado no projeto; sem a skill, o agente achou a maior parte dos defeitos, mas gravou texto novo sem aprovação, mexeu no `robots.txt` sem perguntar e não criou o `llms.txt`. Projeto real, só leitura: 0,1 s; 13 achados conferidos à mão, 3 falsos positivos (dois `noindex` dentro de condição, uma imagem de pixel de rastreamento). Code review de contexto vazio: nenhum achado grave, 5 médios, 8 pequenos.
- **2026-12-26** — Parada 5: o dono mandou corrigir tudo. Feito com teste antes (30 vermelhos confirmados, depois 174 testes Python e 6 JavaScript verdes). No inventário: leitura própria do arquivo (linha longa não é mais apagada; UTF-8 com marca no começo e latin-1 são lidos; acima de 2 MB vai para `nao_lidos`), marca com função de seta ou `{% if a > b %}` não é mais cortada, `alt` sem valor conta, imagem de 1 por 1 ponto ou com `display:none` não é cobrada, JSON-LD escrito por função do código sai como montado pelo código em vez de inválido, `@type` nulo não derruba, título em `{% block title %}` da página filha aparece, linha em branco não abre grupo novo no robots. Na conferência: a lista de páginas passa a ser cruzada com os arquivos (campo na lista sem a marca em nenhum arquivo da página acusa a ausência; `set_in_code` declara o que o código escreve e a rota sai em `nao_conferidos`; valor do arquivo diferente do da lista é `lista_diverge_do_arquivo`), `noindex_ok` declara `noindex` de propósito, `none` e `max-snippet:0` contam como bloqueio, valor de robots montado pelo código não é cobrado, `Disallow: /*` vale como `/`, marca do Open Graph com `content` vazio conta como ausente, caminho com `./` é normalizado, lista com tipo errado vira `lista_de_paginas_invalida`, `mailto:` e rota terminada em `.html` no `llms.txt` não são mais acusados e o marcador `SEU-SITE` esquecido é. Três regras internas novas em `regras.json` (39 no total): `lista_de_paginas_invalida`, `lista_diverge_do_arquivo`, `arquivo_nao_lido`. Fichas e `SKILL.md` (255 linhas) ganharam: o que a saída 0 prova, o que é página pública, `Disallow` com `noindex`, sitemap gerado por rota, de onde tirar imagem de compartilhamento e endereço base, o que "Corrigir tudo" inclui. Reexecutado no projeto real: os 3 falsos positivos caíram para 1 (o `noindex` fixo dentro de condição, que a ficha manda resolver com `noindex_ok`), sem falso positivo novo. Limite aceito: o valor que vem de variável continua sendo o que o agente leu na origem.
