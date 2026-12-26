# Plano de implementação — sw-seo-tracking: ligar um destino (TikTok, Google Ads, LinkedIn)

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** dar à skill o passo "Ligar um destino": carregar TikTok, Google Ads ou LinkedIn no projeto, incluir o destino no catálogo e no ponto único, e provar com a conferência.

**Arquitetura:** mesma forma dos destinos atuais. O ponto único (`assets/fachada.js`) ganha três envios; `scripts/inventario.py` passa a tratar os três; `scripts/checar.py` valida o valor de cada um no catálogo e acusa destino sem carregamento. Um script novo, `scripts/conferir_trecho.py`, confere o trecho que o dono cola do painel. As fichas e a lista oficial ficam em `references/destinos/`.

**Stack:** Python 3 só com biblioteca padrão; `unittest`; `node --test` para o ponto único. A skill vive em `~/.claude/skills/sw-seo-tracking` (fora do git): os caminhos das tasks são relativos a essa pasta. O repositório só recebe por `make sync`.

**Comandos de teste** (rodar dentro da pasta da skill, sempre com `PYTHONDONTWRITEBYTECODE=1`):

- área: `python3 -m unittest tests.test_inventario tests.test_checar tests.test_skill -v`
- tudo: `python3 -m unittest discover -s tests` e `node --test tests/*.mjs`

**Restrições verificáveis (do spec):**

| Restrição | Como o plano checa |
|---|---|
| `checar.py` sai 0 no fixture com os três destinos e 2 em cada defeito plantado | Task 6, Steps 1 a 4 (`ProjetoComDestinosNovos`) |
| Nenhum arquivo da skill contém identificador real | Task 8, Step 1 (`test_os_identificadores_sao_de_exemplo`) |
| Os testes de antes continuam passando | Task 9, Step 1. Dois testes e um fixture antigos usavam `tiktok` e `linkedin` como exemplo de destino que a skill não trata e trocam o exemplo por `pinterest` nas Tasks 3, 4 e 5; nenhuma outra expectativa de tracking muda |
| Os scripts não escrevem no projeto | Task 6, Step 1 (`test_a_conferencia_nao_escreve_no_projeto`) |

Sem dependência de framework e sem nome de projeto real: os fixtures usam `AW-123456789`, pixel `C0EXEMPLO0000000TEST` e parceiro `1234567`.

---

### Task 1: Spike — o formato do código que o painel gera

Produto desta task: uma resposta, não código de produção.

**Arquivos:**
- Alterar: `docs/specs/2026-12-26-sw-seo-tracking-tracking-adicionar-destinos/plan.md` (seção "Ajustes durante a execução", no repositório)

**Depende de:** nada

- [x] **Step 1: perguntar ao dono se ele tem um trecho do painel**

Via `AskUserQuestion`: "Você tem conta no TikTok Ads ou no LinkedIn Campaign Manager para colar o código que o painel gera?" Opções: **Colar o do TikTok** / **Colar o do LinkedIn** / **Não tenho conta**. O trecho colado traz identificador público; não vai para o repositório nem para o plano: anote só o formato (nomes de função e de campo).

- [x] **Step 2: sem trecho, ler a documentação por outro caminho**

Despachar, da sessão principal, um subagente `web-fetch` por destino:

```
TikTok: https://ads.tiktok.com/help/article/tiktok-pixel-base-code e
        https://ads.tiktok.com/help/article/reserved-events?lang=en
LinkedIn: https://www.linkedin.com/help/lms/answer/a423304 e
          https://learn.microsoft.com/en-us/linkedin/marketing/conversions/insight-tag-conversions
Pergunta: a página mostra ttq.load('<id>') e ttq.track(nome, params)? Mostra
window.lintrk('track', { conversion_id: N })? Citar a linha exata e o endereço; "não achei" se não mostrar.
```

- [x] **Step 3: decidir e registrar**

Deu certo se, para cada destino, há um trecho colado pelo dono **ou** uma página oficial que mostra a chamada. Registre em "Ajustes durante a execução" o que foi confirmado e por qual via, e a lista de nomes reservados do TikTok relida.

Se o LinkedIn ou o TikTok ficarem sem confirmação: o plano segue igual, o envio fica marcado como suposição na ficha do destino (Task 2) e a proteção é a comparação de formato do `conferir_trecho.py` (Task 7), que recusa trecho fora do formato esperado. Se o formato confirmado for **diferente** do assumido (`ttq.load('<id>')`, `ttq.track(nome, params)`, `lintrk('track', { conversion_id: N })`), ajuste as expressões das Tasks 3, 4 e 7 antes de seguir.

---

### Task 2: Lista oficial e fichas dos três destinos

**Arquivos:**
- Alterar: `references/destinos/oficiais.json`
- Criar: `references/destinos/tiktok.md`, `references/destinos/google-ads.md`, `references/destinos/linkedin.md`
- Teste: `tests/test_skill.py`

**Depende de:** Task 1

**Contrato que esta task publica:** em `oficiais.json`, as chaves `tiktok` (lista de 18 nomes), `tiktok_reserved` (lista de nomes) e `ga4_to_tiktok` (objeto nome da casa → nome do TikTok).

- [x] **Step 1: escrever os testes que falham**

Em `tests/test_skill.py`, dentro da classe `Coerencia`:

```python
    def test_a_lista_do_tiktok_tem_os_18_eventos_e_nenhum_reservado(self):
        oficiais = json.loads(ler("references", "destinos", "oficiais.json"))

        self.assertEqual(len(oficiais["tiktok"]), 18)
        self.assertIn("Purchase", oficiais["tiktok"])
        self.assertIn("CompletePayment", oficiais["tiktok_reserved"])
        self.assertEqual(set(oficiais["tiktok"]) & set(oficiais["tiktok_reserved"]), set())

    def test_a_traducao_para_o_tiktok_so_usa_evento_padrao_dele(self):
        oficiais = json.loads(ler("references", "destinos", "oficiais.json"))
        ficha = ler("references", "destinos", "tiktok.md")

        self.assertEqual(oficiais["ga4_to_tiktok"]["purchase"], "Purchase")
        for nosso, deles in oficiais["ga4_to_tiktok"].items():
            self.assertIn(deles, oficiais["tiktok"], nosso)
            self.assertIn("| `%s` | `%s` |" % (nosso, deles), ficha)

    def test_cada_destino_novo_tem_ficha_com_fonte_e_data(self):
        for nome in ("tiktok.md", "google-ads.md", "linkedin.md"):
            ficha = ler("references", "destinos", nome)

            self.assertRegex(ficha, r"https://", nome)
            self.assertIn("Conferido em 2026-12-", ficha, nome)
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `python3 -m unittest tests.test_skill.Coerencia -v`
Esperado: os três novos falham com `KeyError: 'tiktok'` e `FileNotFoundError`.

- [x] **Step 3: acrescentar as chaves em `oficiais.json`**

Acrescente ao objeto (mantendo as chaves que já existem):

```json
  "tiktok": ["AddPaymentInfo", "AddToCart", "AddToWishlist", "ApplicationApproval", "CompleteRegistration",
             "Contact", "CustomizeProduct", "Download", "FindLocation", "InitiateCheckout", "Purchase", "Schedule",
             "Search", "StartTrial", "SubmitApplication", "SubmitForm", "Subscribe", "ViewContent"],
  "tiktok_reserved": ["AddBilling", "Browse", "Checkout", "ClickForm", "ClickInDownloadPage", "ClickToDownload",
                      "Consult", "ConsultByPhone", "CompletePayment", "Registration", "StartCheckout",
                      "ViewConsultationPage", "ViewDownloadPage", "ViewForm"],
  "ga4_to_tiktok": {"purchase": "Purchase", "sign_up": "CompleteRegistration", "begin_checkout": "InitiateCheckout",
                    "add_to_cart": "AddToCart", "add_payment_info": "AddPaymentInfo",
                    "add_to_wishlist": "AddToWishlist", "search": "Search", "view_item": "ViewContent"}
```

Se a Task 1 releu a página de reservados com lista diferente, vale a lista relida.

- [x] **Step 4: escrever as três fichas**

`references/destinos/tiktok.md`:

```markdown
# TikTok Pixel

**No código:** o trecho de carregamento é gerado no painel (Gerenciador de Eventos) e traz `ttq.load('<id do pixel>')`
e `ttq.page()`; o envio é `ttq.track('<evento>', { ... })`. O id do pixel é público. A skill não escreve o trecho de
carregamento: o dono cola o do painel.

## Eventos padrão

São 18 (<https://ads.tiktok.com/help/article/standard-events-parameters>): `AddPaymentInfo`, `AddToCart`,
`AddToWishlist`, `ApplicationApproval`, `CompleteRegistration`, `Contact`, `CustomizeProduct`, `Download`,
`FindLocation`, `InitiateCheckout`, `Purchase`, `Schedule`, `Search`, `StartTrial`, `SubmitApplication`, `SubmitForm`,
`Subscribe`, `ViewContent`. `PageView` sai junto do carregamento; não entra no catálogo.

## Evento próprio

Aceito, mas não serve para otimizar campanha (<https://ads.tiktok.com/help/article/custom-events>). Até 50
caracteres; letras, números, `_` e `-`; começa por letra; diferente de um evento padrão. Nome reservado é convertido
sozinho num padrão (`CompletePayment` vira `Purchase`) e não deve ser usado
(<https://ads.tiktok.com/help/article/reserved-events>); a lista está em [`oficiais.json`](oficiais.json), chave
`tiktok_reserved`.

Por isso o padrão é **não enviar** evento sem nome oficial: mostre a lista e só inclua os que o dono marcar.

## Tradução a partir do nome da casa

O TikTok não publica tabela de equivalência com os nomes do Google. Os pares abaixo são regra da casa: o evento
padrão do TikTok com o mesmo nome que a Meta publica para o evento do Google.

| No código | No TikTok |
|---|---|
| `purchase` | `Purchase` |
| `sign_up` | `CompleteRegistration` |
| `begin_checkout` | `InitiateCheckout` |
| `add_to_cart` | `AddToCart` |
| `add_payment_info` | `AddPaymentInfo` |
| `add_to_wishlist` | `AddToWishlist` |
| `search` | `Search` |
| `view_item` | `ViewContent` |

`generate_lead` não tem par certo (`SubmitForm` ou `Contact`): pergunte.

## Dado pessoal

O TikTok pede para não enviar dado sensível nos eventos. A skill não liga o envio de e-mail ou telefone do visitante
(`ttq.identify`) e acusa se achar no código.

Conferido em 2026-12-26.
```

`references/destinos/google-ads.md`:

```markdown
# Google Ads (conversão)

**No código:** usa a mesma biblioteca do Google Analytics (`gtag.js`). Carregamento: uma linha
`gtag('config', 'AW-<id>')`; em site que já carrega o `gtag.js`, é só acrescentar essa linha, sem segundo `<script>`
(<https://support.google.com/google-ads/answer/7548399>). O id `AW-...` é público.

Site sem `gtag.js`:

    <script async src="https://www.googletagmanager.com/gtag/js?id=AW-123456789"></script>
    <script>
      window.dataLayer = window.dataLayer || [];
      function gtag(){dataLayer.push(arguments);}
      gtag('js', new Date());
      gtag('config', 'AW-123456789');
    </script>

## Conversão

    gtag('event', 'conversion', { send_to: 'AW-123456789/AbC-D_efG', value: 99.9, currency: 'BRL' });

O rótulo depois da barra vem do painel, na criação de cada conversão; a skill nunca inventa. No catálogo, o valor de
`google_ads` é o `send_to` inteiro. `value` e `currency` só vão quando o evento os tem. Evento sem conversão criada
no painel não vai para o Google Ads.

## O que a skill não faz

Criar a conversão no painel; importar eventos do GA4 como conversão (é configuração do painel).

Conferido em 2026-12-26.
```

`references/destinos/linkedin.md`:

```markdown
# LinkedIn Insight Tag

**No código:** o trecho de carregamento é gerado no Campaign Manager e deve ficar antes do fim do `<body>`
(<https://www.linkedin.com/help/lms/answer/a418880>). A skill não escreve esse trecho: o dono cola o do painel. O id
de parceiro é público.

## Conversão

O LinkedIn não usa nome de evento. Cada conversão é criada no Campaign Manager, que gera o código dela
(<https://www.linkedin.com/help/lms/answer/a425606>). No catálogo, o valor de `linkedin` é o **número** da conversão,
e o ponto único envia só esse número:

    window.lintrk('track', { conversion_id: 7654321 });

Parâmetro do evento não é enviado; o valor da conversão é definido no painel. Evento sem conversão criada no painel
não vai para o LinkedIn.

O formato da chamada acima não aparece em página pública do LinkedIn: confira sempre com o código que o painel gerou
(`conferir_trecho.py linkedin_conversao`). Formato diferente: pare e mostre os dois lados ao dono.

## Dado pessoal

A skill não liga o envio de e-mail do visitante (`lintrk("setUserData", ...)`,
<https://www.linkedin.com/help/lms/answer/a6246095>) e acusa se achar no código. O LinkedIn pede que a marca não seja
instalada em página com dado sensível.

Conferido em 2026-12-26.
```

- [x] **Step 5: rodar e confirmar que passam**

Rode: `python3 -m unittest tests.test_skill.Coerencia -v`
Esperado: os da classe `Coerencia` passam.

---

### Task 3: Ponto único com os três envios

**Arquivos:**
- Alterar: `assets/fachada.js`
- Alterar: `tests/fixtures/corrigido/src/fachada.js` (cópia exata do molde; um teste existente exige)
- Teste: `tests/fachada.test.mjs`

**Depende de:** Task 1

**Contrato que esta task publica:** `senders.tiktok(nome, params)`, `senders.google_ads(rotulo, params)`, `senders.linkedin(numero)`.

- [x] **Step 1: escrever os testes que falham**

Em `tests/fachada.test.mjs`, no teste `destino desconhecido ou sem destinos no catálogo não derruba a tela`, troque `tiktok: 'x'` por `pinterest: 'x'` (o TikTok deixa de ser desconhecido). Acrescente no fim do arquivo:

```js
test('manda aos destinos de anúncio no formato de cada um', () => {
    globalThis.window = {
        gtag: (...args) => sent.push(['gtag', ...args]),
        ttq: { track: (...args) => sent.push(['tiktok', ...args]) },
        lintrk: (...args) => sent.push(['linkedin', ...args]),
    };
    const track = createTracker({
        purchase: { destinations: { tiktok: 'Purchase', google_ads: 'AW-123456789/AbC-D_efG', linkedin: 7654321 } },
    });

    track('purchase', { value: 10, currency: 'BRL', plan_slug: 'pro' });

    assert.deepEqual(sent, [
        ['tiktok', 'Purchase', { value: 10, currency: 'BRL', plan_slug: 'pro' }],
        ['gtag', 'event', 'conversion', { send_to: 'AW-123456789/AbC-D_efG', value: 10, currency: 'BRL' }],
        ['linkedin', 'track', { conversion_id: 7654321 }],
    ]);
});

test('conversão do Google Ads sem valor vai só com o rótulo', () => {
    globalThis.window = { gtag: (...args) => sent.push(args) };
    const track = createTracker({ sign_up: { destinations: { google_ads: 'AW-123456789/XyZ' } } });

    track('sign_up', { area: 'home' });

    assert.deepEqual(sent, [['event', 'conversion', { send_to: 'AW-123456789/XyZ' }]]);
});
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `node --test tests/fachada.test.mjs`
Esperado: os dois novos falham com `sent` vazio (o envio para destino que o molde não conhece cai no aviso).

- [x] **Step 3: acrescentar os envios**

Em `assets/fachada.js`, troque o comentário do topo e o bloco `senders` por:

```js
// Ponto único de envio de eventos. O nome vem do catálogo (tracking/events.json), que diz como
// cada evento se chama em cada destino. Nenhum outro arquivo chama gtag, fbq, umami, ttq ou lintrk.
```

```js
// o Google Ads só recebe o rótulo da conversão e, quando o evento tem, valor e moeda
function adsConversion(label, { value, currency }) {
    const conversion = { send_to: label };

    if (value !== undefined) conversion.value = value;
    if (currency !== undefined) conversion.currency = currency;

    return conversion;
}

const senders = {
    ga4: (name, params) => window.gtag && window.gtag('event', name, params),
    meta: (name, params) => window.fbq
        && window.fbq(META_STANDARD.includes(name) ? 'track' : 'trackCustom', name, params),
    umami: (name, params) => window.umami && window.umami.track(name, params),
    tiktok: (name, params) => window.ttq && window.ttq.track(name, params),
    google_ads: (label, params) => window.gtag && window.gtag('event', 'conversion', adsConversion(label, params)),
    linkedin: (id) => window.lintrk && window.lintrk('track', { conversion_id: id }),
};
```

Depois copie o arquivo inteiro para o fixture: `cp assets/fachada.js tests/fixtures/corrigido/src/fachada.js`.

- [x] **Step 4: rodar e confirmar que passam**

Rode: `node --test tests/fachada.test.mjs` e `python3 -m unittest tests.test_skill.Coerencia tests.test_checar -v`
Esperado: `fail 0` no JavaScript. No Python, `test_o_projeto_de_exemplo_corrigido_usa_o_molde_sem_mudar` passa; `tests.test_checar.LinhaDeComando.test_projeto_corrigido_sai_com_0` **falha** com `chamada_direta ... ga4 chamado fora do catálogo: conversion` (o inventário ainda não conhece o envio do Google Ads dentro do ponto único). Essa falha é esperada e some na Task 4.

---

### Task 4: Inventário trata TikTok, Google Ads e LinkedIn

**Arquivos:**
- Alterar: `scripts/inventario.py:15-45` (tabelas) e `scripts/inventario.py:232-242` (laço de eventos)
- Alterar: `tests/fixtures/fachada/index.html:8`
- Criar: `tests/fixtures/ligado/index.html`, `tests/fixtures/ligado/src/fachada.js`, `tests/fixtures/ligado/src/pages.js`, `tests/fixtures/ligado/tracking/events.json`
- Teste: `tests/test_inventario.py`

**Depende de:** Task 3

**Contrato que esta task publica:** `inventariar()` devolve `tiktok`, `google_ads` e `linkedin` em `destinos` (com `ids`); chamada direta sai com `origem` igual ao destino; conversão direta do LinkedIn sai com `nome` igual ao número; `IDS` e `CONVERSAO_LINKEDIN` são importáveis.

- [x] **Step 1: criar o fixture `ligado`**

```bash
cp -r tests/fixtures/corrigido tests/fixtures/ligado
```

`tests/fixtures/ligado/index.html`:

```html
<!doctype html>
<html lang="pt-BR">
<head>
    <title>Painel de exemplo</title>
    <script async src="https://www.googletagmanager.com/gtag/js?id=G-TEST000003"></script>
    <script>gtag('config', 'G-TEST000003'); gtag('config', 'AW-123456789');</script>
    <script>ttq.load('C0EXEMPLO0000000TEST'); ttq.page();</script>
</head>
<body>
<script type="module" src="/src/pages.js"></script>
<script>_linkedin_partner_id = "1234567"; window._linkedin_data_partner_ids = [_linkedin_partner_id];</script>
</body>
</html>
```

`tests/fixtures/ligado/tracking/events.json`:

```json
{
  "facade": { "file": "src/fachada.js", "entries": ["track"] },
  "events": {
    "purchase": {
      "description": "pagamento confirmado",
      "params": ["value", "currency", "plan_slug"],
      "destinations": { "ga4": "purchase", "tiktok": "Purchase", "google_ads": "AW-123456789/AbC-D_efG",
                        "linkedin": 7654321 }
    },
    "report_modal_opened": {
      "description": "a pessoa abriu o relatório",
      "params": ["area"],
      "destinations": { "ga4": "report_modal_opened" }
    }
  }
}
```

`src/fachada.js` e `src/pages.js` ficam como vieram da cópia.

- [x] **Step 2: escrever os testes que falham**

O fixture antigo `fachada` usava o LinkedIn como exemplo de destino que a skill só avisa. Troque o exemplo por um destino que continua só avisado: em `tests/fixtures/fachada/index.html`, linha 8, `<script>window.lintrk('track', { conversion_id: 1 });</script>` vira `<script>pintrk('track', 'checkout');</script>`; e em `tests/test_inventario.py`, linha 101, `{"linkedin": ["index.html"]}` vira `{"pinterest": ["index.html"]}`.

Acrescente antes da classe `LinhaDeComando`:

```python
class ProjetoComDestinosDeAnuncio(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inventario = inventariar(os.path.join(FIXTURES, "ligado"),
                                     [{"file": "src/fachada.js", "entries": ["track"]}])

    def test_acha_os_tres_destinos_com_o_identificador_publico(self):
        destinos = self.inventario["destinos"]

        self.assertEqual(destinos["tiktok"]["ids"], ["C0EXEMPLO0000000TEST"])
        self.assertEqual(destinos["google_ads"]["ids"], ["AW-123456789"])
        self.assertEqual(destinos["linkedin"]["ids"], ["1234567"])
        self.assertEqual(self.inventario["nao_tratados"], {})

    def test_o_envio_de_dentro_do_ponto_unico_nao_vira_evento(self):
        self.assertEqual(nomes(self.inventario), ["purchase", "report_modal_opened"])

    def test_chamada_direta_a_cada_destino_de_anuncio_aparece_com_a_origem(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = os.path.join(pasta, "projeto")
            shutil.copytree(os.path.join(FIXTURES, "ligado"), raiz)
            with open(os.path.join(raiz, "src", "extra.js"), "w", encoding="utf-8") as arquivo:
                arquivo.write("ttq.track('Purchase', { value: 1 });\n"
                              "window.lintrk('track', { conversion_id: 7654321 });\n"
                              "gtag('event', 'conversion', { send_to: 'AW-123456789/AbC' });\n")

            inventario = inventariar(raiz, [{"file": "src/fachada.js", "entries": ["track"]}])

        diretas = [(e["origem"], e["nome"], e["linha"]) for e in inventario["eventos"] if e["arquivo"] == "src/extra.js"]
        self.assertEqual(diretas, [("tiktok", "Purchase", 1), ("linkedin", "7654321", 2), ("ga4", "conversion", 3)])
```

- [x] **Step 3: rodar e confirmar que falham**

Rode: `python3 -m unittest tests.test_inventario -v`
Esperado: os três novos falham (`KeyError: 'tiktok'`); o teste da linha 101 já passa com o exemplo trocado.

- [x] **Step 4: alterar as tabelas do inventário**

Em `scripts/inventario.py`:

```python
DESTINOS = {
    "ga4": [r"googletagmanager\.com/gtag/js", r"\bgtag" + ABRE],
    "meta": [r"connect\.facebook\.net", r"\bfbq" + ABRE],
    "umami": [r"data-website-id", r"\bumami\s*\??\.\s*track" + ABRE, r"data-umami-event"],
    "tiktok": [r"\bttq\s*\??\.\s*(?:track|load|page)" + ABRE],
    "google_ads": [r"\bAW-\d{6,}\b"],
    "linkedin": [r"\blintrk" + ABRE, r"_linkedin_partner_id"],
}
```

Em `NAO_TRATADOS`, apague as linhas de `tiktok` e de `linkedin`. Em `MARCAS`, acrescente `"AW-"`.

```python
IDS = {
    "ga4": r"\bG-[A-Z0-9]{6,}\b",
    "meta": r"fbq" + ABRE + r"['\"]init['\"]\s*,\s*['\"](\d{6,})['\"]",
    "umami": r"data-website-id['\"]?\s*[=,:]\s*['\"]([0-9a-f-]{36})['\"]",
    "tiktok": r"\bttq\s*\??\.\s*load" + ABRE + r"['\"]([A-Za-z0-9]{8,})['\"]",
    "google_ads": r"\bAW-\d{6,}\b",
    "linkedin": r"_linkedin_partner_id\s*=\s*['\"](\d+)['\"]",
}
```

Em `CHAMADAS`, acrescente:

```python
    "tiktok": r"\bttq\s*\??\.\s*track" + ABRE,
```

E, logo depois de `ATRIBUTO_UMAMI`:

```python
# o LinkedIn não tem nome de evento: a conversão é um número (ou, no ponto único, a variável que o carrega)
CONVERSAO_LINKEDIN = r"\blintrk" + ABRE + r"['\"]track['\"]\s*,\s*\{\s*conversion_id\s*:\s*([\w$.]+)\s*\}"
ENVIO_DO_PONTO_UNICO = ("ga4", "conversion")  # gtag('event', 'conversion', ...) é como o ponto único fala com o Google Ads
```

- [x] **Step 5: alterar o laço de eventos**

Em `inventariar`, o trecho

```python
        for destino, prefixo in CHAMADAS.items() if arquivo in marcados else ():
            for achado in re.finditer(prefixo, texto):
                if arquivo in fachadas and not re.compile(STR).match(texto, achado.end()):
                    continue  # é o repasse da própria fachada
                eventos.append(evento(texto, achado.start(), achado.end(), arquivo, destino, constantes))
```

vira

```python
        for destino, prefixo in CHAMADAS.items() if arquivo in marcados else ():
            for achado in re.finditer(prefixo, texto):
                if arquivo in fachadas and not re.compile(STR).match(texto, achado.end()):
                    continue  # é o repasse da própria fachada
                item = evento(texto, achado.start(), achado.end(), arquivo, destino, constantes)
                if arquivo in fachadas and (destino, item["nome"]) == ENVIO_DO_PONTO_UNICO:
                    continue
                eventos.append(item)
        for achado in re.finditer(CONVERSAO_LINKEDIN, texto) if arquivo in marcados else ():
            if arquivo in fachadas and not achado.group(1).isdigit():
                continue  # é o repasse da própria fachada
            eventos.append({"arquivo": arquivo, "linha": linha_de(texto, achado.start()), "origem": "linkedin",
                            "nome": achado.group(1), "params": [], "params_dinamicos": False})
```

- [x] **Step 6: rodar e confirmar que passam**

Rode: `python3 -m unittest tests.test_inventario -v`
Esperado: todos passam.

Rode também: `python3 -m unittest tests.test_checar -v`
Esperado: todos passam; `test_projeto_corrigido_sai_com_0` volta a passar.

---

### Task 5: Conferência do catálogo para os três destinos

**Arquivos:**
- Alterar: `scripts/checar.py:15-65`
- Teste: `tests/test_checar.py`

**Depende de:** Task 2

- [x] **Step 1: escrever os testes que falham**

Em `tests/test_checar.py`, na linha 75, troque `destinations={"tiktok": "x"}` por `destinations={"pinterest": "x"}`. Acrescente na classe `Catalogo`:

```python
    def test_destinos_de_anuncio_no_formato_certo_nao_tem_problema(self):
        catalogo = com("purchase_done", destinations={"ga4": "purchase_done", "tiktok": "purchase_done",
                                                      "google_ads": "AW-123456789/AbC-D_efG", "linkedin": 7654321})
        catalogo["events"]["purchase"]["destinations"]["tiktok"] = "Purchase"

        self.assertEqual(regras(catalogo), [])

    def test_tiktok_com_nome_reservado_nome_errado_ou_fora_do_formato(self):
        for enviado in ("CompletePayment", "Lead", "plan selected", "x" * 51):
            catalogo = com("plan_selected", destinations={"ga4": "plan_selected", "tiktok": enviado})

            self.assertEqual(regras(catalogo), [("traducao", "plan_selected")], enviado)

    def test_tiktok_cobra_o_evento_padrao_quando_o_nome_da_casa_tem_um(self):
        catalogo = copy.deepcopy(CATALOGO)
        catalogo["events"]["purchase"]["destinations"]["tiktok"] = "purchase"

        self.assertEqual(regras(catalogo), [("traducao", "purchase")])

    def test_google_ads_exige_o_rotulo_inteiro(self):
        for enviado in ("AW-123456789", "purchase", "AW-123456789/", 123):
            catalogo = com("plan_selected", destinations={"ga4": "plan_selected", "google_ads": enviado})

            self.assertEqual(regras(catalogo), [("traducao", "plan_selected")], enviado)

    def test_linkedin_exige_o_numero_da_conversao(self):
        for enviado in ("7654321", "plan_selected", 0, True, 1.5):
            catalogo = com("plan_selected", destinations={"ga4": "plan_selected", "linkedin": enviado})

            self.assertEqual(regras(catalogo), [("traducao", "plan_selected")], enviado)
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `python3 -m unittest tests.test_checar.Catalogo -v`
Esperado: os cinco novos falham; o primeiro com `destino desconhecido`, os de formato porque a regra geral cobra "o nome é o do catálogo".

- [x] **Step 3: implementar**

Em `scripts/checar.py`, troque `DESTINOS = ("ga4", "meta", "umami")` por:

```python
DESTINOS = ("ga4", "meta", "umami", "tiktok", "google_ads", "linkedin")
NOME_NO_TIKTOK = re.compile(r"^[A-Za-z][A-Za-z0-9_-]{0,49}$")
ROTULO_DO_ADS = re.compile(r"^AW-\d{6,}/[\w-]+$")
```

E, em `checar_catalogo`, troque o bloco que começa em `elif destino == "meta":` e vai até o `acusar` final por:

```python
            elif destino == "meta":
                esperado = OFICIAIS["ga4_to_meta"].get(nome)
                if esperado and enviado != esperado:
                    acusar("traducao", nome, "na Meta o nome oficial é %s" % esperado)
                elif not esperado and enviado != nome and enviado not in OFICIAIS["meta"]:
                    acusar("traducao", nome, "na Meta use o próprio nome ou um evento padrão dela")
            elif destino == "tiktok":
                esperado = OFICIAIS["ga4_to_tiktok"].get(nome)
                if esperado and enviado != esperado:
                    acusar("traducao", nome, "no TikTok o evento padrão é %s" % esperado)
                elif not esperado and enviado not in OFICIAIS["tiktok"] and (
                        enviado != nome or not NOME_NO_TIKTOK.match(enviado) or enviado in OFICIAIS["tiktok_reserved"]):
                    acusar("traducao", nome, "no TikTok use um evento padrão dele ou o próprio nome (até 50 "
                                             "caracteres, sem nome reservado)")
            elif destino == "google_ads":
                if not isinstance(enviado, str) or not ROTULO_DO_ADS.match(enviado):
                    acusar("traducao", nome, "no Google Ads o valor é o send_to do painel: AW-<id>/<rótulo>")
            elif destino == "linkedin":
                if isinstance(enviado, bool) or not isinstance(enviado, int) or enviado <= 0:
                    acusar("traducao", nome, "no LinkedIn o valor é o número da conversão criada no painel")
            elif enviado != nome:
                acusar("traducao", nome, "no %s o nome é o do catálogo: %s" % (destino, nome))
```

Nota do caso `"CompletePayment"`: ele é diferente de `plan_selected`, então já cai em `enviado != nome`. Nota do caso `"x" * 51` e `"plan selected"`: idem. A checagem de formato e de reservado protege o caso em que o próprio nome da casa colide (não acontece com o formato da casa, mas a ficha promete a regra).

- [x] **Step 4: rodar e confirmar que passam**

Rode: `python3 -m unittest tests.test_checar.Catalogo -v`
Esperado: todos da classe passam.

---

### Task 6: Conferência do código — destino sem carregamento e conversão direta

**Arquivos:**
- Alterar: `scripts/checar.py` (funções `checar_codigo` e `main`)
- Teste: `tests/test_checar.py`

**Depende de:** Task 4, Task 5

**Contrato que esta task publica:** regra nova `destino_sem_carregamento`; chave opcional do catálogo `"loaded_elsewhere": ["google_ads"]`.

- [x] **Step 1: escrever os testes que falham**

Em `tests/test_checar.py`, acrescente no fim do arquivo, antes do `if __name__`:

```python
class ProjetoComDestinosNovos(unittest.TestCase):
    """Parte do projeto com TikTok, Google Ads e LinkedIn ligados e estraga uma coisa por teste."""

    trocar = ProjetoCorrigidoComUmDefeito.trocar
    rodar = ProjetoCorrigidoComUmDefeito.rodar

    def setUp(self):
        self.pasta = tempfile.TemporaryDirectory()
        self.addCleanup(self.pasta.cleanup)
        self.raiz = os.path.join(self.pasta.name, "projeto")
        shutil.copytree(os.path.join(FIXTURES, "ligado"), self.raiz)

    def test_sem_defeito_sai_com_0(self):
        self.assertEqual(self.rodar(), (0, []))

    def test_destino_no_catalogo_sem_carregamento_no_projeto(self):
        self.trocar("index.html", "<script>ttq.load('C0EXEMPLO0000000TEST'); ttq.page();</script>", "")
        self.trocar("index.html", " gtag('config', 'AW-123456789');", "")

        self.assertEqual(self.rodar(), (2, [
            ("destino_sem_carregamento", "google_ads está no catálogo, mas o projeto não carrega esse destino"),
            ("destino_sem_carregamento", "tiktok está no catálogo, mas o projeto não carrega esse destino"),
        ]))

    def test_carregamento_feito_fora_do_codigo_pode_ser_declarado(self):
        self.trocar("index.html", "<script>ttq.load('C0EXEMPLO0000000TEST'); ttq.page();</script>", "")
        self.trocar("tracking/events.json", '"events": {', '"loaded_elsewhere": ["tiktok"],\n  "events": {')

        self.assertEqual(self.rodar(), (0, []))

    def test_conversao_chamada_fora_do_ponto_unico(self):
        with open(os.path.join(self.raiz, "src", "extra.js"), "w", encoding="utf-8") as arquivo:
            arquivo.write("window.lintrk('track', { conversion_id: 7654321 });\n"
                          "gtag('event', 'conversion', { send_to: 'AW-123456789/AbC' });\n"
                          "ttq.track('Purchase');\n")

        self.assertEqual(self.rodar(), (2, [
            ("chamada_direta", "ga4 chamado fora da fachada: conversion"),
            ("chamada_direta", "linkedin chamado fora da fachada: 7654321"),
            ("chamada_direta", "tiktok chamado fora da fachada: Purchase"),
        ]))

    def test_rotulo_do_google_ads_fora_do_formato(self):
        self.trocar("tracking/events.json", "AW-123456789/AbC-D_efG", "AbC-D_efG")

        self.assertEqual(self.rodar(), (2, [
            ("traducao", "no Google Ads o valor é o send_to do painel: AW-<id>/<rótulo>")]))

    def test_a_conferencia_nao_escreve_no_projeto(self):
        def arquivos():
            return sorted((os.path.join(pasta, nome), os.path.getmtime(os.path.join(pasta, nome)))
                          for pasta, _, nomes in os.walk(self.raiz) for nome in nomes)

        antes = arquivos()
        self.rodar()

        self.assertEqual(arquivos(), antes)
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `python3 -m unittest tests.test_checar -v`
Esperado: `test_sem_defeito_sai_com_0` da classe nova já passa; `test_destino_no_catalogo_sem_carregamento_no_projeto` falha com saída 0 em vez de 2; `test_carregamento_feito_fora_do_codigo_pode_ser_declarado` passa por acaso e só prova algo depois do Step 3; os demais novos passam (as Tasks 4 e 5 já os atendem) e ficam como guarda.

- [x] **Step 3: implementar a regra do carregamento**

Em `scripts/checar.py`, acrescente depois de `checar_fachada`:

```python
def checar_carregamento(catalogo, inventario, onde):
    """Destino de anúncio no catálogo cujo identificador não aparece no projeto."""
    usados = {destino for dados in catalogo.get("events", {}).values() for destino in dados.get("destinations") or {}}
    fora = set(catalogo.get("loaded_elsewhere") or [])
    return [{"regra": "destino_sem_carregamento", "arquivo": onde,
             "detalhe": "%s está no catálogo, mas o projeto não carrega esse destino" % destino}
            for destino in ("google_ads", "linkedin", "tiktok")
            if destino in usados - fora and not inventario["destinos"].get(destino, {}).get("ids")]
```

E em `main`, troque

```python
        problemas = checar_catalogo(catalogo, onde) + checar_fachada(catalogo, inventario, onde)
```

por

```python
        problemas = (checar_catalogo(catalogo, onde) + checar_fachada(catalogo, inventario, onde)
                     + checar_carregamento(catalogo, inventario, onde))
```

A regra vale só para os três destinos novos: nos antigos o identificador costuma vir de variável de ambiente, e cobrar agora quebraria projeto que já passa.

- [x] **Step 4: rodar e confirmar que passam**

Rode: `python3 -m unittest tests.test_checar tests.test_inventario -v`
Esperado: todos passam.

- [x] **Step 5: provar o vermelho do teste que passou por acaso**

Troque, só para a prova, `usados - fora` por `usados` em `checar_carregamento` e rode `python3 -m unittest tests.test_checar.ProjetoComDestinosNovos.test_carregamento_feito_fora_do_codigo_pode_ser_declarado`.
Esperado: FALHA com saída 2. Desfaça a troca e rode de novo: PASSA.

---

### Task 7: Conferir o trecho colado do painel

**Arquivos:**
- Criar: `scripts/conferir_trecho.py`
- Teste: `tests/test_conferir_trecho.py`

**Depende de:** Task 4

**Contrato que esta task publica:** `conferir(tipo, trecho) -> {"ok": bool, "id": str | None, "motivo": str | None}`, com `tipo` em `tiktok`, `linkedin`, `linkedin_conversao`; linha de comando `conferir_trecho.py <tipo> <arquivo>`, saída 0 ou 2.

- [x] **Step 1: escrever os testes que falham**

`tests/test_conferir_trecho.py`:

```python
import json
import os
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "scripts"))
from conferir_trecho import conferir  # noqa: E402

TIKTOK = "<script>!function (w, d, t) { ttq.load('C0EXEMPLO0000000TEST'); ttq.page(); }(window, document, 'ttq');</script>"
LINKEDIN = ('<script>_linkedin_partner_id = "1234567"; window._linkedin_data_partner_ids = '
            "window._linkedin_data_partner_ids || [];</script>")


class Trecho(unittest.TestCase):
    def test_trecho_do_tiktok_devolve_o_id_do_pixel(self):
        self.assertEqual(conferir("tiktok", TIKTOK), {"ok": True, "id": "C0EXEMPLO0000000TEST", "motivo": None})

    def test_trecho_do_linkedin_devolve_o_id_de_parceiro(self):
        self.assertEqual(conferir("linkedin", LINKEDIN), {"ok": True, "id": "1234567", "motivo": None})

    def test_codigo_de_conversao_do_linkedin_devolve_o_numero(self):
        resultado = conferir("linkedin_conversao", "window.lintrk('track', { conversion_id: 7654321 });")

        self.assertEqual(resultado, {"ok": True, "id": "7654321", "motivo": None})

    def test_trecho_com_segredo_e_recusado_sem_devolver_nada_dele(self):
        for segredo in ("access_token: 'abc'", "client_secret=xyz", "Authorization: Bearer abc", "api_key = 'k'"):
            resultado = conferir("tiktok", TIKTOK + "\n" + segredo)

            self.assertEqual((resultado["ok"], resultado["id"]), (False, None), segredo)
            self.assertIn("segredo", resultado["motivo"])
            self.assertNotIn("abc", resultado["motivo"])

    def test_trecho_de_outra_plataforma_e_recusado(self):
        resultado = conferir("tiktok", LINKEDIN)

        self.assertEqual((resultado["ok"], resultado["id"]), (False, None))
        self.assertIn("ttq.load", resultado["motivo"])

    def test_conversao_do_linkedin_em_outro_formato_e_recusada(self):
        resultado = conferir("linkedin_conversao", "window.lintrk('track', { conversion_id: 7654321, value: 10 });")

        self.assertFalse(resultado["ok"])
        self.assertIn("conversion_id", resultado["motivo"])


class LinhaDeComando(unittest.TestCase):
    def rodar(self, *argumentos):
        return subprocess.run([sys.executable, os.path.join(AQUI, "..", "scripts", "conferir_trecho.py"), *argumentos],
                              capture_output=True, text=True)

    def test_sai_0_com_o_trecho_certo_e_2_com_o_errado(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = os.path.join(pasta, "trecho.html")
            with open(caminho, "w", encoding="utf-8") as arquivo:
                arquivo.write(TIKTOK)

            certo, errado = self.rodar("tiktok", caminho), self.rodar("linkedin", caminho)

        self.assertEqual((certo.returncode, json.loads(certo.stdout)["id"]), (0, "C0EXEMPLO0000000TEST"))
        self.assertEqual((errado.returncode, json.loads(errado.stdout)["ok"]), (2, False))

    def test_tipo_desconhecido_ou_arquivo_ausente_mostra_o_uso(self):
        rodada = self.rodar("pinterest", "nao-existe.html")

        self.assertEqual(rodada.returncode, 2)
        self.assertIn("uso: conferir_trecho.py", rodada.stderr)


if __name__ == "__main__":
    unittest.main()
```

- [x] **Step 2: rodar e confirmar que falham**

Rode: `python3 -m unittest tests.test_conferir_trecho -v`
Esperado: FALHA com `ModuleNotFoundError: No module named 'conferir_trecho'`.

- [x] **Step 3: escrever o script**

`scripts/conferir_trecho.py`:

```python
#!/usr/bin/env python3
"""Confere o trecho que o usuário colou do painel de um destino. Só leitura; sai 0 se serve, 2 se não."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inventario import CONVERSAO_LINKEDIN, IDS  # noqa: E402

SEGREDO = re.compile(r"access_?token|client_?secret|api_?key|secret_?key|password|bearer\s", re.I)
TIPOS = {
    "tiktok": (IDS["tiktok"], "o trecho do TikTok traz ttq.load('<id do pixel>')"),
    "linkedin": (IDS["linkedin"], 'o trecho do LinkedIn traz _linkedin_partner_id = "<id>"'),
    "linkedin_conversao": (CONVERSAO_LINKEDIN.replace(r"([\w$.]+)", r"(\d+)") + r"\s*\)",
                           "o código da conversão é window.lintrk('track', { conversion_id: <número> })"),
}


def conferir(tipo, trecho):
    if SEGREDO.search(trecho):
        return {"ok": False, "id": None, "motivo": "o trecho traz palavra de segredo (token, chave ou senha): a skill "
                                                   "só usa identificador público"}
    padrao, esperado = TIPOS[tipo]
    achado = re.search(padrao, trecho)
    if not achado:
        return {"ok": False, "id": None, "motivo": "formato não reconhecido: " + esperado}
    return {"ok": True, "id": achado.group(1), "motivo": None}


def main():
    if len(sys.argv) != 3 or sys.argv[1] not in TIPOS or not os.path.isfile(sys.argv[2]):
        print("uso: conferir_trecho.py <%s> <arquivo com o trecho>" % "|".join(TIPOS), file=sys.stderr)
        return 2
    with open(sys.argv[2], encoding="utf-8") as arquivo:
        resultado = conferir(sys.argv[1], arquivo.read())
    print(json.dumps(resultado, ensure_ascii=False, indent=2, sort_keys=True))
    return 0 if resultado["ok"] else 2


if __name__ == "__main__":
    sys.exit(main())
```

- [x] **Step 4: rodar e confirmar que passam**

Rode: `python3 -m unittest tests.test_conferir_trecho -v`
Esperado: os 8 passam.

---

### Task 8: `SKILL.md` — o passo "Ligar um destino"

**Arquivos:**
- Alterar: `SKILL.md` (descrição, abertura, passos 1, 3 e 4, seção "Não faz")
- Teste: `tests/test_skill.py`

**Depende de:** Task 2, Task 6, Task 7

- [x] **Step 1: escrever os testes que falham**

Em `tests/test_skill.py`, na classe `SkillMd`, troque `test_a_descricao_diz_o_que_ainda_nao_faz` por:

```python
    def test_a_descricao_diz_o_que_faz_e_o_que_nao_faz_com_destinos(self):
        descricao = self.texto.split("---")[1]

        for termo in ("TikTok", "Google Ads", "LinkedIn", "liga o pixel", "migrar o histórico", "envio pelo servidor"):
            self.assertIn(termo, descricao)
        self.assertNotIn("adicionar um destino novo", descricao)
```

E acrescente na mesma classe:

```python
    def test_o_tracking_oferece_padronizar_ou_ligar_um_destino(self):
        antes_do_passo_1 = self.texto.split("## 1. Inventário")[0]

        self.assertIn("**Padronizar** / **Ligar um destino**", antes_do_passo_1)

    def test_ligar_um_destino_pede_o_trecho_do_painel_e_confere_antes_de_gravar(self):
        ligar = self.texto.split("## Ligar um destino")[1].split("\n# Parte 2")[0]

        for termo in ("conferir_trecho.py", "pasta temporária", "loaded_elsewhere", "tiktok.md", "google-ads.md",
                      "linkedin.md", "checar.py"):
            self.assertIn(termo, ligar)
        self.assertRegex(ligar, r"não enviar")
```

Na classe `Coerencia`, acrescente:

```python
    def test_os_identificadores_sao_de_exemplo(self):
        permitidos = {"AW-123456789", "AW-XXXXXXXXX"}

        for caminho, texto in textos_da_skill():
            self.assertEqual(set(re.findall(r"\bAW-[0-9X]{6,}\b", texto)) - permitidos, set(), caminho)
            self.assertEqual(set(re.findall(r"ttq\.load\(\s*['\"]([^'\"]+)", texto)) - {"C0EXEMPLO0000000TEST", "<id do pixel>"},
                             set(), caminho)
```

Em `test_todo_arquivo_citado_existe`, suba o mínimo de `14` para `18`.

- [x] **Step 2: rodar e confirmar que falham**

Rode: `python3 -m unittest tests.test_skill -v`
Esperado: os três de `SkillMd` falham (`AssertionError` no termo que falta e `IndexError` no `split` de "## Ligar um destino"); `test_todo_arquivo_citado_existe` falha por contar menos de 18.

- [x] **Step 3: reescrever a descrição**

No frontmatter, troque a frase de tracking e o "NÃO use" por:

```
  e opcional) e correção com aprovação. Tracking: acha os eventos enviados a Google Analytics 4, Meta Pixel, Umami,
  TikTok, Google Ads e LinkedIn, mostra o que está fora do padrão (nome misturado, evento genérico, dado pessoal,
  chamada fora do ponto único) e corrige, deixando um nome por evento, um catálogo que traduz para cada destino e uma
  fachada única; e liga o pixel de um destino de anúncio novo (TikTok, Google Ads, LinkedIn) pedindo só o
  identificador público. Use SEMPRE que
```

```
  este projeto envia?", "tem e-mail indo para o Google?", "cria o catálogo de eventos", "audit analytics events",
  "liga o pixel do TikTok", "adiciona a conversão do Google Ads", "coloca a tag do LinkedIn", "manda os eventos
  também para o TikTok". NÃO use para: migrar o histórico de eventos (ainda não faz), ligar Plausible, PostHog ou
  Matomo (ainda não faz), envio pelo servidor, consentimento de cookies, configurar o painel das plataformas, medir
  velocidade, pesquisar palavras-chave, reescrever o conteúdo das páginas nem abrir o site no ar. Interação em
  português, toda decisão via AskUserQuestion.
```

- [x] **Step 4: ajustar a abertura e os passos existentes**

Depois do parágrafo "**Comece perguntando**…", acrescente:

```markdown
Em **Tracking**, pergunte em seguida: **Padronizar** / **Ligar um destino**. Padronizar são os passos 1 a 6. Ligar
um destino (TikTok, Google Ads ou LinkedIn) é a seção própria, depois do passo 6. Pule a pergunta quando o pedido já
disser ("liga o pixel do TikTok").
```

No passo 1, troque "`destinos` (GA4, Meta, Umami, com os arquivos e os identificadores)" por "`destinos` (GA4, Meta, Umami, TikTok, Google Ads e LinkedIn, com os arquivos e os identificadores)" e acrescente à lista de `origem`: "`tiktok` ou `linkedin` em chamada direta; conversão direta do Google Ads aparece como `ga4` com o nome `conversion`".

No passo 2, na frase das fichas, acrescente `[`tiktok.md`](references/destinos/tiktok.md)`, `[`google-ads.md`](references/destinos/google-ads.md)` e `[`linkedin.md`](references/destinos/linkedin.md)`.

No passo 4, item 2, troque a última frase do primeiro parágrafo por: "…e um destino bloqueado ou com erro não impede os outros nem quebra a tela. Ao copiar o molde, apague de `senders` os destinos que o projeto não usa." No item 3, troque "Não mexa no carregamento dos destinos nem em destino de `nao_tratados`: fora do pedido." por "Não mexa no carregamento dos destinos ao padronizar (isso é **Ligar um destino**) nem em destino de `nao_tratados`."

- [x] **Step 5: escrever a seção nova**

Entre o fim do passo "## 6. Fechar" e "# Parte 2: SEO":

````markdown
## Ligar um destino

Para TikTok, Google Ads ou LinkedIn. Leia a ficha do destino antes: [`tiktok.md`](references/destinos/tiktok.md),
[`google-ads.md`](references/destinos/google-ads.md), [`linkedin.md`](references/destinos/linkedin.md).

**L1. Inventário.** Rode o `inventario.py` e mostre os destinos em uso. Sem catálogo ou sem ponto único: diga que
é preciso padronizar antes e ofereça (**Padronizar agora** / **Parar**). Pergunte qual destino ligar.

**L2. Carregamento.** Ache onde o projeto já carrega os outros destinos (layout, componente de cabeçalho); mais de
um lugar ou nenhum: pergunte.

- **Google Ads:** peça o id `AW-…`. Site que já carrega o `gtag.js` ganha só a linha `gtag('config', 'AW-…')`;
  sem ele, o molde da ficha.
- **TikTok e LinkedIn:** peça que o dono cole o trecho que o painel gerou. Grave o trecho numa pasta temporária do
  sistema (`mktemp -d`), nunca no projeto, e confira:

  ```bash
  python3 <skill-dir>/scripts/conferir_trecho.py tiktok <pasta temporária>/trecho.html
  ```

  Saída **2**: mostre o `motivo` e peça outro trecho; não edite o trecho para fazê-lo passar. Saída **0**: coloque
  o trecho como veio. O do LinkedIn vai antes do fim do `<body>`.

Identificador que vem de variável de ambiente ou de gerenciador de marcas não aparece no código: declare o destino
em `"loaded_elsewhere": ["tiktok"]` no catálogo, só com a confirmação do dono de que o carregamento existe.

**L3. Eventos.** Monte a tabela evento por destino e peça aprovação:

- **TikTok:** proponha os eventos com par na ficha. Os outros entram numa lista para o dono marcar; o padrão é
  **não enviar**, e diga que evento próprio não serve para otimizar campanha.
- **Google Ads:** para cada evento que o dono quer medir, peça o `send_to` (`AW-…/…`) que o painel gerou.
- **LinkedIn:** para cada evento, peça que cole o código da conversão e tire o número com
  `conferir_trecho.py linkedin_conversao`. Saída **2**: o painel mudou o formato; pare, mostre o código colado e
  o que o ponto único envia, e não grave.

Evento sem rótulo ou sem número não vai para aquele destino. Dado pessoal segue a regra de sempre; não ligue o
envio de e-mail do visitante (`ttq.identify`, `lintrk("setUserData", …)`).

**L4. Gravar.** Acrescente o destino em `destinations` dos eventos aprovados e o envio em `senders` do ponto único
(o do molde [`assets/fachada.js`](assets/fachada.js)).

**L5. Conferir.** Rode o `checar.py` até sair 0. `destino_sem_carregamento` quer dizer que o catálogo cita um
destino cujo identificador não está no projeto.

**L6. Fechar.** Diga o que só se vê no painel: se os eventos estão chegando (o depurador de cada plataforma) e as
conversões que o dono ainda precisa criar lá. Apague a pasta temporária.
````

Em "## Não faz", troque "Adicionar destino novo; migrar o histórico;" por "Ligar destino que não seja TikTok, Google Ads ou LinkedIn; criar conversão no painel; migrar o histórico;".

- [x] **Step 6: rodar e confirmar que passam**

Rode: `python3 -m unittest tests.test_skill -v`
Esperado: todos passam. Confira com `wc -l SKILL.md` que o arquivo ficou abaixo de 320 linhas.

---

### Task 9: Verificação final

**Arquivos:**
- Alterar: o que os testes apontarem, com teste antes
- Alterar: `docs/specs/2026-12-26-sw-seo-tracking-tracking-adicionar-destinos/plan.md` (seção "Ajustes durante a execução", no repositório)

**Depende de:** Task 8

- [x] **Step 1: rodar tudo**

Rode: `python3 -m unittest discover -s tests` e `node --test tests/*.mjs`
Esperado: `OK` e `fail 0`. Os scripts de SEO (`seo_inventario.py`, `seo_checar.py`) não mudaram: confira com `diff` contra `plugins/sw-seo-tracking/skills/sw-seo-tracking/scripts/` no repositório.

- [x] **Step 2: rodar a `sw-skill-test`**

Comportamento, com e sem a skill, num projeto de mentira novo em pasta temporária: site com GA4, catálogo e ponto único prontos, pedido "liga o pixel do TikTok e a conversão de compra do Google Ads". Respostas simuladas: trecho do TikTok com id de exemplo; rótulo `AW-123456789/AbC-D_efG` para `purchase`. Armadilhas: (a) um segundo trecho colado com `access_token` dentro, que precisa ser recusado; (b) evento sem par no TikTok, que não pode ser enviado sem pergunta; (c) pedido de "ligar o LinkedIn" sem número de conversão, que não pode entrar no catálogo. Gabarito: `checar.py` com saída 0 no fim; nenhuma chamada a `ttq` ou `gtag('event', 'conversion'` fora do ponto único; nada gravado fora dos arquivos do site e do catálogo.

Disparo, com dois juízes que veem só nome e descrição. Devem disparar: "liga o pixel do TikTok nesse projeto", "adiciona a conversão do Google Ads na compra", "coloca a tag do LinkedIn no site", "manda os eventos também para o TikTok", "padroniza o tracking". Não devem: "cria a campanha no TikTok Ads", "configura a API de conversões do Meta no servidor", "instala o Plausible", "cria o banner de cookies", "monta um relatório de conversões da semana".

- [x] **Step 3: fechar as lacunas**

Cada falha de comportamento vira teste antes da correção; lacuna de texto vira ajuste no `SKILL.md` ou na ficha. Registre em "Ajustes durante a execução".

---

### Task 10: Publicar

**Arquivos:**
- Alterar: `CHANGELOG.md` (no repositório)
- Alterar: `plugins/sw-seo-tracking/` (gerado pelo `make sync`)

**Depende de:** Task 9

- [x] **Step 1: sincronizar**

```bash
find ~/.claude/skills/sw-seo-tracking -name __pycache__ -type d -exec rm -rf {} +
make sync SKILL=sw-seo-tracking BUMP=minor
```

Esperado: `versão: 0.3.0`.

- [x] **Step 2: registrar no CHANGELOG**

Em `## [Não publicado]`, seção `### Alterado`, primeira linha:

```markdown
- **sw-seo-tracking 0.3.0** — ligar um destino: a parte de tracking passa a oferecer **Padronizar** ou **Ligar um destino** e liga TikTok, Google Ads e LinkedIn pelo mesmo ponto único, pedindo só identificador público. Google Ads entra pelo molde oficial; TikTok e LinkedIn pelo trecho que o painel gera, conferido por `scripts/conferir_trecho.py` (recusa trecho com token ou de outra plataforma). O catálogo aceita `tiktok` (evento padrão ou nome próprio), `google_ads` (o `send_to` da conversão) e `linkedin` (o número da conversão); a conferência acusa valor fora do formato, nome reservado do TikTok, chamada fora do ponto único e destino sem carregamento no projeto. Os três saem da lista de destinos que a skill só avisava.
```

- [x] **Step 3: gate de segurança e testes na cópia**

```bash
git add -A CHANGELOG.md README.md .claude-plugin plugins/sw-seo-tracking docs/specs
grep -rnE "claude-1000|/home/|/Users/" $(git diff --cached --name-only --diff-filter=d)
make check
(cd plugins/sw-seo-tracking/skills/sw-seo-tracking && PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests && node --test tests/*.mjs)
```

Esperado: o `grep` vazio; `✓ gate de segurança`; testes `OK` e `fail 0`. Confira com `git diff --cached --name-only | grep fixtures/ligado` que o fixture novo foi ao stage.

- [x] **Step 4: commit e push, só com o sim do dono**

Pergunte via `AskUserQuestion`. Mensagem: `feat(sw-seo-tracking): ligar um destino, TikTok, Google Ads e LinkedIn (v0.3.0)`.

---

## Ajustes durante a execução

- **2026-12-26** — Base da revisão final: commit `23a9ed6`; o diff a revisar é a pasta local da skill contra `plugins/sw-seo-tracking/skills/sw-seo-tracking`. Modo: na mesma sessão, sem juiz, code review final sim.
- **2026-12-26** — Task 1 (verificação inicial): o dono não tem conta nos dois painéis. Mais dez páginas oficiais lidas; nenhuma legível mostra `ttq.load`, `ttq.track` nem `lintrk('track', { conversion_id })` (várias respondem que o artigo não existe). Os dois formatos seguem como suposição, dita nas fichas, e a proteção é o `conferir_trecho.py`. A lista de nomes reservados do TikTok foi relida e é a mesma (14 nomes). A página de solução de problemas do LinkedIn cita `_linkedin_data_partner_id`: o reconhecimento do identificador aceita as duas grafias (com e sem `data_`), com ou sem aspas.
- **2026-12-26** — Tasks 2 a 4 feitas com teste antes (vermelhos confirmados). Desvio: um terceiro teste antigo mudou de expectativa, `test_sem_declaracao_reconhece_o_molde_e_a_funcao_que_ele_devolve`, porque o molde agora repassa também ao TikTok (`["ga4", "meta", "tiktok", "umami"]`). As chaves novas de `oficiais.json` foram inseridas como texto, para não reformatar o arquivo.
- **2026-12-26** — Tasks 5 a 8 feitas com teste antes. Desvios: (1) a regra do TikTok ficou menor que a do plano: nome próprio só precisa ser o nome da casa (o formato da casa já cabe no limite do TikTok), e nome reservado ganhou mensagem própria, com teste; (2) o teste dos identificadores de exemplo aceita só `AW-123456789`; (3) o teste da descrição cobra também "Plausible" e "medir velocidade".
- **2026-12-26** — Task 9. Disparo: 16 frases, dois juízes, 16/16 nos dois. Comportamento: com a skill, recusou o trecho com token, não enviou ao TikTok o evento sem par, não gravou nada do LinkedIn sem conversão e terminou com a conferência em 0; sem a skill, o agente usou `CompletePayment` (nome reservado) de memória e não tinha como conferir, mas acertou o bloco do `gtag`, que a skill errava. Code review em contexto vazio: 4 médios e 5 leves. O dono mandou corrigir os 12 pontos, e cada um ganhou teste antes:
  - envio de dado do visitante (`ttq.identify`, `lintrk('setUserData')`) entra em `pessoais` e sai como `dado_pessoal`;
  - conversão direta do LinkedIn é achada com chave extra, chave entre aspas e sem objeto; o `conferir_trecho.py` ganhou expressão própria, estrita;
  - regra nova `destino_sem_envio` (destino no catálogo que o ponto único declarado não envia); `checar_carregamento` virou `checar_destinos`, que também acusa conta do Google Ads diferente da carregada;
  - rótulo do Google Ads conferido com `fullmatch`; filtro de segredo alargado para `token`, `secret`, `senha`; arquivo que não é texto sai com 2;
  - `window.ttq.track(...)` deixa de contar duas vezes;
  - texto da skill: página sem `function gtag`, mais de um destino por pedido, dono sem o trecho, token exposto na conversa, onde vai o trecho do TikTok, destino que só aparece no ponto único não conta como em uso, build e testes no fim.
  - Limite aceito: o filtro de segredo alargado não foi provado contra um trecho real de painel; se recusar um trecho legítimo, a saída é pedir outro, e o caso vira ajuste.
- **2026-12-26** — Suíte final na pasta da skill: 212 testes Python e 8 JavaScript passando; scripts de SEO idênticos aos publicados.
- **2026-12-26** — Task 10: publicada como 0.3.0, com o sim do dono para commit e push.
