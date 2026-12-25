# Plano de implementação — sw-seo-tracking, fatia 1: auditar e padronizar o tracking

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** criar a skill `sw-seo-tracking` com a parte de tracking: achar os eventos de marketing de um projeto web, acusar o que está fora do padrão e corrigir com o sim do dono.

**Arquitetura:** dois scripts sem dependência decidem os fatos. `inventario.py` lê o projeto e lista destinos, fachada e eventos; `checar.py` valida o catálogo `tracking/events.json` contra o padrão e o código contra o catálogo. O `SKILL.md` conduz o julgamento e a correção, apoiado em referências curtas e num molde de fachada.

**Stack:** Python 3 só com a biblioteca padrão (scripts e testes com `unittest`); JavaScript puro no molde da fachada, testado com `node --test`.

**Onde fica o código:** a skill vive fora do repositório, em `~/.claude/skills/sw-seo-tracking`. Cada caminho `scripts/…`, `tests/…`, `references/…`, `assets/…` e `SKILL.md` deste plano é relativo a essa pasta, e os comandos rodam de dentro dela. O repositório só recebe a publicação (Task 8).

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Inventário determinístico | Task 3, teste `test_duas_execucoes_devolvem_a_mesma_saida` |
| Padrão aplicado: fixture corrigido sai 0, fixture original sai 2 com cada problema do gabarito | Task 4, testes `test_projeto_corrigido_sai_com_0` e `test_projeto_com_fachada_antiga_lista_cada_problema` |
| Sem dado pessoal | Task 3, classe `ChaveComDadoPessoal`; Task 4, `test_parametro_fora_do_formato_ou_com_dado_pessoal` |
| Nada de fora (`node_modules`, `vendor`, `dist`) | Task 3, teste `test_ignora_dependencias_e_arquivos_gerados` |
| Agnóstica: nenhum arquivo cita framework ou projeto da casa | Task 7, teste `test_a_skill_nao_depende_de_framework_nem_cita_projeto` |

**Ajustes em relação ao spec (descobertos no spike da Task 1):**
- O catálogo ganhou dois níveis: `facade` (arquivo e funções de entrada do ponto único) e `events`. Depois da correção a fachada traduz o nome, e só a declaração deixa o inventário reconhecê-la sem adivinhar.
- O inventário também resolve nome guardado em constante (`EVENTS.LOGIN`), segue a função que só repassa para a fachada e lê o evento escrito em atributo do HTML (`data-track="…"`). Os três apareceram em projetos reais.
- O disparo automático de visita (`page_view`, `PageView`) junto do carregamento do destino não conta como chamada direta.
- A chave `name` sozinha não é acusada como dado pessoal (em fachada ela costuma ser o nome do destino); `user_name`, `full_name` e parecidas são.
- A forma "objeto + ação no passado", a área no nome e o evento duplicado ficam como julgamento do modelo com a referência; o script não acusa.

---

### Task 1: Spike — o inventário por padrão de texto acha os eventos em projetos reais

**Arquivos:**
- Criar: nenhum (protótipo descartável na pasta temporária da sessão)

**Depende de:** nada

- [x] **Step 1: rodar o protótipo em três projetos reais, só leitura, e conferir à mão**

Feito em 2026-12-25. Três projetos web de formatos diferentes (um app em Vue, um site com template de servidor e JavaScript empacotado, um site com eventos em atributo do HTML).

```text
projeto A: 40 eventos, 34 nomes; 31 chamadas fora da fachada, as mesmas 31 que o grep manual acha
projeto B: 62 eventos, 48 nomes; três arquivos de fachada (uma principal e duas que repassam)
projeto C: 67 eventos, 20 nomes; a maior parte em atributo do HTML
duas execuções no mesmo projeto: saída idêntica
```

Deu certo se: a contagem bate com a conferência manual e a saída se repete. **Resultado: passou**, depois de quatro acréscimos ao protótipo (constante, repasse, atributo, definição de função em vez de qualquer chamada). Achado à parte: um dos projetos chama a fachada com uma constante que não existe; o inventário lista como evento sem nome.

Segunda suposição do spec (ajustar a fachada sem reescrever): conferida por leitura. A fachada real tem um laço só que repassa o nome a cada destino; ler o nome traduzido do catálogo muda poucas linhas.

Não conferido: a terceira suposição (a Meta não renomeia histórico) continua sem fonte oficial; só afeta o texto do fecho.

---

### Task 2: projetos de mentira com resposta conhecida

**Arquivos:**
- Criar: `tests/fixtures/direto/index.html`, `tests/fixtures/direto/src/checkout.js`, `tests/fixtures/direto/node_modules/lib/index.js`, `tests/fixtures/direto/dist/app.js`
- Criar: `tests/fixtures/fachada/index.html`, `tests/fixtures/fachada/src/analytics.js`, `tests/fixtures/fachada/src/events.js`, `tests/fixtures/fachada/src/pages.js`, `tests/fixtures/fachada/src/help.js`, `tests/fixtures/fachada/templates/menu.html`
- Criar: `tests/fixtures/corrigido/index.html`, `tests/fixtures/corrigido/src/fachada.js`, `tests/fixtures/corrigido/src/pages.js`, `tests/fixtures/corrigido/tracking/events.json`
- Criar: `tests/fixtures/vazio/src/app.js`

**Depende de:** nada

- [x] **Step 1: criar o projeto `direto` (cada destino chamado direto, sem fachada)**

Tem os três destinos, um nome de cada estilo, um nome montado na hora, um parâmetro com e-mail e duas pastas que o inventário precisa ignorar.

`tests/fixtures/direto/index.html`:

```html
<!doctype html>
<html lang="pt-BR">
<head>
    <title>Loja de exemplo</title>
    <script async src="https://www.googletagmanager.com/gtag/js?id=G-TEST000001"></script>
    <script>
        window.dataLayer = window.dataLayer || [];
        function gtag(){ dataLayer.push(arguments); }
        gtag('js', new Date());
        gtag('config', 'G-TEST000001');
    </script>
    <script>
        fbq('init', '100000000000001');
        fbq('track', 'PageView');
    </script>
    <script defer src="https://stats.example.com/script.js" data-website-id="00000000-0000-4000-8000-000000000001"></script>
</head>
<body>
    <button data-umami-event="Signup button">Criar conta</button>
    <script type="module" src="/src/checkout.js"></script>
</body>
</html>
```

`tests/fixtures/direto/src/checkout.js`:

```js
export function finish(total, user, kind) {
    gtag('event', 'purchase', { value: total, currency: 'BRL', user_email: user.email });
    fbq('track', 'Purchase', { value: total, currency: 'BRL' });
    umami.track('ReportModalOpen');
    fbq('trackCustom', 'button_click', { button: 'cta' });
    gtag('event', 'click_' + kind);
}
```

`tests/fixtures/direto/node_modules/lib/index.js`:

```js
gtag('event', 'ignored_dependency');
```

`tests/fixtures/direto/dist/app.js`:

```js
fbq('track', 'IgnoredBuild');
```

- [x] **Step 2: criar o projeto `fachada` (ponto único antigo, com os defeitos)**

Tem a fachada que manda o mesmo nome a todos e acrescenta e-mail, um nome em constante, uma constante que não existe, uma função que só repassa, um evento em atributo do HTML, uma chamada direta fora da fachada e um destino que esta fatia não trata.

`tests/fixtures/fachada/index.html`:

```html
<!doctype html>
<html lang="pt-BR">
<head>
    <title>Painel de exemplo</title>
    <script async src="https://www.googletagmanager.com/gtag/js?id=G-TEST000002"></script>
    <script>fbq('init', '100000000000002');</script>
    <script defer src="https://stats.example.com/script.js" data-website-id="00000000-0000-4000-8000-000000000002"></script>
    <script>window.lintrk('track', { conversion_id: 1 });</script>
</head>
<body><script type="module" src="/src/pages.js"></script></body>
</html>
```

`tests/fixtures/fachada/src/analytics.js`:

```js
import { currentUser } from './session.js';

export const analytics = {
    trackEvent(eventName, data = {}) {
        const enriched = {
            user_id: currentUser.id,
            user_email: currentUser.email,
            ...data,
        };

        window.gtag('event', eventName, enriched);
        window.fbq('trackCustom', eventName, enriched);
        window.umami.track(eventName, enriched);
    },

    trackPurchase(value) {
        return this.trackEvent('Purchase', { value, currency: 'BRL' });
    },
};
```

`tests/fixtures/fachada/src/events.js`:

```js
export const EVENTS = {
    REPORT_OPEN: 'ReportModalOpen',
};
```

`tests/fixtures/fachada/src/pages.js`:

```js
import { analytics } from './analytics.js';
import { EVENTS } from './events.js';

export function openReport() {
    analytics.trackEvent(EVENTS.REPORT_OPEN, { area: 'reports' });
}

export function searchHelp(query) {
    analytics.trackEvent('help_search', { query });
}

export function clickAnything() {
    analytics.trackEvent('button_click');
    analytics.trackEvent(EVENTS.MISSING);
    fbq('track', 'Lead');
}

document.querySelectorAll('[data-track]').forEach((element) => {
    element.addEventListener('click', () => analytics.trackEvent(element.dataset.track, {}));
});
```

`tests/fixtures/fachada/src/help.js`:

```js
import { analytics } from './analytics.js';

function trackHelp(name, data) {
    analytics.trackEvent(name, data);
}

export function clickSource() {
    trackHelp('help_source_click', { source_id: 7 });
}
```

`tests/fixtures/fachada/templates/menu.html`:

```html
<nav><a href="/plans" data-track="nav_click">Planos</a></nav>
```

- [x] **Step 3: criar o projeto `corrigido` (como fica depois da skill) e o `vazio`**

`src/fachada.js` é a cópia exata do molde que a Task 5 publica em `assets/fachada.js`; a Task 7 testa que os dois continuam iguais.

`tests/fixtures/corrigido/index.html`:

```html
<!doctype html>
<html lang="pt-BR">
<head>
    <title>Painel de exemplo</title>
    <script async src="https://www.googletagmanager.com/gtag/js?id=G-TEST000003"></script>
    <script>fbq('init', '100000000000003');</script>
    <script defer src="https://stats.example.com/script.js" data-website-id="00000000-0000-4000-8000-000000000003"></script>
</head>
<body><script type="module" src="/src/pages.js"></script></body>
</html>
```

`tests/fixtures/corrigido/src/fachada.js`:

```js
// Ponto único de envio de eventos. O nome vem do catálogo (tracking/events.json), que diz como
// cada evento se chama em cada destino. Nenhum outro arquivo chama gtag, fbq ou umami.

const META_STANDARD = [
    'AddPaymentInfo', 'AddToCart', 'AddToWishlist', 'CompleteRegistration', 'Contact', 'CustomizeProduct',
    'Donate', 'FindLocation', 'InitiateCheckout', 'Lead', 'Purchase', 'Schedule', 'Search', 'StartTrial',
    'SubmitApplication', 'Subscribe', 'ViewContent',
];

const senders = {
    ga4: (name, params) => window.gtag && window.gtag('event', name, params),
    meta: (name, params) => window.fbq
        && window.fbq(META_STANDARD.includes(name) ? 'track' : 'trackCustom', name, params),
    umami: (name, params) => window.umami && window.umami.track(name, params),
};

export function createTracker(events) {
    return function track(name, params = {}) {
        const event = events[name];

        if (!event) {
            console.warn(`[tracking] evento fora do catálogo: ${name}`);
            return;
        }

        Object.entries(event.destinations).forEach(([destination, sent]) => senders[destination](sent, params));
    };
}
```

`tests/fixtures/corrigido/src/pages.js`:

```js
import catalog from '../tracking/events.json';
import { createTracker } from './fachada.js';

const track = createTracker(catalog.events);

export function finish(total, planSlug) {
    track('purchase', { value: total, currency: 'BRL', plan_slug: planSlug });
}

export function openReport() {
    track('report_modal_opened', { area: 'reports' });
}
```

`tests/fixtures/corrigido/tracking/events.json`:

```json
{
  "facade": { "file": "src/fachada.js", "entries": ["track"] },
  "events": {
    "purchase": {
      "description": "pagamento confirmado",
      "params": ["value", "currency", "plan_slug"],
      "destinations": { "ga4": "purchase", "meta": "Purchase", "umami": "purchase" },
      "previous_names": ["Purchase"]
    },
    "report_modal_opened": {
      "description": "a pessoa abriu o relatório",
      "params": ["area"],
      "destinations": { "ga4": "report_modal_opened", "meta": "report_modal_opened", "umami": "report_modal_opened" },
      "previous_names": ["ReportModalOpen"]
    }
  }
}
```

`tests/fixtures/vazio/src/app.js`:

```js
export const sum = (a, b) => a + b;
```

- [x] **Step 4: conferir que os 15 arquivos existem**

Rode: `find tests/fixtures -type f | wc -l`
Esperado: `15`

---

### Task 3: `inventario.py` — destinos, fachada e eventos

**Arquivos:**
- Criar: `scripts/inventario.py`
- Teste: `tests/test_inventario.py`

**Depende de:** Task 2

**Contrato que esta task publica:** `inventariar(raiz, declarada=None) -> dict` com as chaves `destinos`, `nao_tratados`, `fachadas`, `eventos`, `pessoais`; `pessoal(chave) -> bool`; `ler_catalogo(raiz, caminho=None) -> (dict | None, caminho relativo)`; `argumentos(argv) -> (raiz, caminho | None) | None`. Linha de comando: `inventario.py <raiz> [--catalogo caminho]`, saída JSON, código 0, ou 2 com a mensagem de uso.

- [x] **Step 1: escrever os testes que falham**

`tests/test_inventario.py`:

```python
import json
import os
import subprocess
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "scripts"))
from inventario import inventariar, pessoal  # noqa: E402

FIXTURES = os.path.join(AQUI, "fixtures")


def nomes(inventario, origem=None):
    return sorted(e["nome"] for e in inventario["eventos"] if e["nome"] and origem in (None, e["origem"]))


class ProjetoComChamadasDiretas(unittest.TestCase):
    def setUp(self):
        self.inventario = inventariar(os.path.join(FIXTURES, "direto"))

    def test_acha_os_tres_destinos_com_os_identificadores(self):
        destinos = self.inventario["destinos"]

        self.assertEqual(sorted(destinos), ["ga4", "meta", "umami"])
        self.assertEqual(destinos["ga4"]["ids"], ["G-TEST000001"])
        self.assertEqual(destinos["meta"]["ids"], ["100000000000001"])
        self.assertEqual(destinos["umami"]["ids"], ["00000000-0000-4000-8000-000000000001"])

    def test_lista_cada_evento_com_o_destino_de_origem(self):
        self.assertEqual(nomes(self.inventario, "ga4"), ["purchase"])
        self.assertEqual(nomes(self.inventario, "meta"), ["PageView", "Purchase", "button_click"])
        self.assertEqual(nomes(self.inventario, "umami"), ["ReportModalOpen", "Signup button"])

    def test_guarda_arquivo_linha_e_parametros(self):
        compra = next(e for e in self.inventario["eventos"] if e["nome"] == "purchase")

        self.assertEqual((compra["arquivo"], compra["linha"]), ("src/checkout.js", 2))
        self.assertEqual(compra["params"], ["value", "currency", "user_email"])

    def test_nome_montado_na_hora_fica_sem_nome_e_com_o_trecho(self):
        sem_nome = [e for e in self.inventario["eventos"] if e["nome"] is None]

        self.assertEqual(len(sem_nome), 1)
        self.assertEqual(sem_nome[0]["trecho"], "gtag('event', 'click_' + kind);")

    def test_ignora_dependencias_e_arquivos_gerados(self):
        arquivos = {e["arquivo"] for e in self.inventario["eventos"]}

        self.assertEqual(arquivos, {"index.html", "src/checkout.js"})

    def test_sem_fachada_quando_cada_destino_e_chamado_direto(self):
        self.assertEqual(self.inventario["fachadas"], {})

    def test_aponta_o_parametro_com_dado_pessoal(self):
        self.assertEqual(self.inventario["pessoais"],
                         [{"arquivo": "src/checkout.js", "chave": "user_email", "linha": 2}])


class ProjetoComFachada(unittest.TestCase):
    def setUp(self):
        self.inventario = inventariar(os.path.join(FIXTURES, "fachada"))

    def test_reconhece_a_fachada_e_a_funcao_de_entrada(self):
        fachada = self.inventario["fachadas"]["src/analytics.js"]

        self.assertEqual(fachada["destinos"], ["ga4", "meta", "umami"])
        self.assertEqual(fachada["entradas"], ["trackEvent"])

    def test_o_repasse_da_fachada_nao_vira_evento(self):
        na_fachada = [e["nome"] for e in self.inventario["eventos"] if e["arquivo"] == "src/analytics.js"]

        self.assertEqual(na_fachada, ["Purchase"])

    def test_resolve_o_nome_guardado_em_constante(self):
        evento = next(e for e in self.inventario["eventos"] if e.get("constante") == "EVENTS.REPORT_OPEN")

        self.assertEqual(evento["nome"], "ReportModalOpen")

    def test_constante_que_nao_existe_fica_sem_nome(self):
        sem_nome = [e["trecho"] for e in self.inventario["eventos"] if e["nome"] is None]

        self.assertEqual(sem_nome, ["analytics.trackEvent(EVENTS.MISSING);"])

    def test_segue_a_funcao_que_so_repassa_para_a_fachada(self):
        self.assertEqual(self.inventario["fachadas"]["src/help.js"]["entradas"], ["trackHelp"])
        self.assertIn("help_source_click", nomes(self.inventario, "fachada"))

    def test_acha_o_evento_escrito_no_atributo_do_html(self):
        self.assertEqual(nomes(self.inventario, "atributo"), ["nav_click"])

    def test_chamada_direta_fora_da_fachada_continua_listada(self):
        self.assertEqual(nomes(self.inventario, "meta"), ["Lead"])

    def test_avisa_do_destino_que_ainda_nao_trata(self):
        self.assertEqual(self.inventario["nao_tratados"], {"linkedin": ["index.html"]})

    def test_aponta_dado_pessoal_acrescentado_pela_fachada(self):
        self.assertEqual(self.inventario["pessoais"],
                         [{"arquivo": "src/analytics.js", "chave": "user_email", "linha": 7}])


class FachadaDeclaradaNoCatalogo(unittest.TestCase):
    def test_usa_a_fachada_do_catalogo_e_nao_lista_o_repasse_dela(self):
        raiz = os.path.join(FIXTURES, "corrigido")
        with open(os.path.join(raiz, "tracking", "events.json"), encoding="utf-8") as arquivo:
            declarada = json.load(arquivo)["facade"]

        inventario = inventariar(raiz, declarada)

        self.assertEqual(list(inventario["fachadas"]), ["src/fachada.js"])
        self.assertEqual(nomes(inventario), ["purchase", "report_modal_opened"])


class ProjetoSemTracking(unittest.TestCase):
    def test_devolve_tudo_vazio(self):
        inventario = inventariar(os.path.join(FIXTURES, "vazio"))

        self.assertEqual(inventario, {"destinos": {}, "nao_tratados": {}, "fachadas": {}, "eventos": [],
                                      "pessoais": []})


class ChaveComDadoPessoal(unittest.TestCase):
    def test_acusa_as_chaves_que_identificam_a_pessoa(self):
        for chave in ("email", "user_email", "userEmail", "phone", "cpf", "user_name", "full_name", "customerName"):
            self.assertTrue(pessoal(chave), chave)

    def test_nao_acusa_id_interno_nem_dado_do_negocio(self):
        for chave in ("user_id", "uuid", "order_id", "plan_name", "name", "has_whatsapp", "value", "currency"):
            self.assertFalse(pessoal(chave), chave)


class LinhaDeComando(unittest.TestCase):
    def rodar(self, *argumentos):
        return subprocess.run([sys.executable, os.path.join(AQUI, "..", "scripts", "inventario.py"), *argumentos],
                              capture_output=True, text=True)

    def test_duas_execucoes_devolvem_a_mesma_saida(self):
        raiz = os.path.join(FIXTURES, "fachada")

        primeira, segunda = self.rodar(raiz), self.rodar(raiz)

        self.assertEqual(primeira.returncode, 0)
        self.assertEqual(primeira.stdout, segunda.stdout)

    def test_sem_a_raiz_explica_o_uso_e_sai_com_2(self):
        rodada = self.rodar()

        self.assertEqual(rodada.returncode, 2)
        self.assertIn("uso: inventario.py", rodada.stderr)


if __name__ == "__main__":
    unittest.main()
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m unittest tests.test_inventario 2>&1 | tail -3`
Esperado: FALHA com `ModuleNotFoundError: No module named 'inventario'`

- [x] **Step 3: escrever o script**

`scripts/inventario.py`:

```python
#!/usr/bin/env python3
"""Lista destinos de tracking, fachada e eventos de um projeto web. Só leitura, saída em JSON."""
import json
import os
import re
import sys

EXTENSOES = (".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".vue", ".svelte", ".astro", ".html", ".htm", ".twig",
             ".php", ".erb", ".ejs", ".hbs", ".liquid")
PASTAS_FORA = {"node_modules", "vendor", "dist", "build", "coverage", "bower_components", "tmp", "cache"}
LINHA_GERADA = 2000

STR = r"""(['"`])((?:(?!\1)[^\\\n])*)\1"""
DESTINOS = {
    "ga4": [r"googletagmanager\.com/gtag/js", r"\bgtag\s*\("],
    "meta": [r"connect\.facebook\.net", r"\bfbq\s*\("],
    "umami": [r"data-website-id", r"\bumami\.track\s*\(", r"data-umami-event"],
}
NAO_TRATADOS = {
    "gtm": [r"googletagmanager\.com/gtm\.js", r"\bdataLayer\.push\s*\(\s*\{"],
    "tiktok": [r"\bttq\.(?:track|load|page)\s*\("],
    "linkedin": [r"\blintrk\s*\(", r"_linkedin_partner_id"],
    "pinterest": [r"\bpintrk\s*\("],
    "x": [r"\btwq\s*\("],
    "clarity": [r"clarity\.ms/tag"],
    "plausible": [r"\bplausible\s*\("],
    "posthog": [r"\bposthog\.capture\s*\("],
    "matomo": [r"\b_paq\.push\s*\("],
}
IDS = {
    "ga4": r"\bG-[A-Z0-9]{6,}\b",
    "meta": r"fbq\s*\(\s*['\"]init['\"]\s*,\s*['\"](\d{6,})['\"]",
    "umami": r"data-website-id['\"]?\s*[=,:]\s*['\"]([0-9a-f-]{36})['\"]",
}
CHAMADAS = {
    "ga4": r"\bgtag\s*\(\s*['\"]event['\"]\s*,\s*",
    "meta": r"\bfbq\s*\(\s*['\"]track(?:Custom)?['\"]\s*,\s*",
    "umami": r"\bumami\.track\s*\(\s*",
}
ATRIBUTO_UMAMI = r"data-umami-event\s*=\s*" + STR
IDENT = r"[A-Za-z_$][\w$]*"
NAO_E_FUNCAO = {"if", "for", "while", "switch", "catch", "function", "return", "gtag", "fbq", "typeof", "new"}
DEFINICAO = (r"^\s*(?:export\s+)?(?:default\s+)?(?:static\s+)?(?:async\s+)?(?:(?:const|let|var|function)\s+)?"
             r"(%s)\s*(?:[:=]\s*(?:async\s*)?(?:function\s*)?)?\(\s*(%s)\s*[,)=]" % (IDENT, IDENT))
CONSTANTES = r"(?:const|let|var)\s+(%s)\s*=\s*(?:Object\.freeze\(\s*)?(?=\{)" % IDENT
TOKENS_PESSOAIS = {"email", "mail", "phone", "telefone", "celular", "whatsapp", "cpf", "rg", "address", "endereco",
                   "birthdate", "birthday", "nascimento", "password", "senha"}
DONOS_DE_NOME = {"user", "first", "last", "full", "customer", "client", "cliente", "usuario"}


def arquivos(raiz):
    for pasta, subpastas, nomes in os.walk(raiz):
        subpastas[:] = sorted(p for p in subpastas if p not in PASTAS_FORA and not p.startswith("."))
        for nome in sorted(nomes):
            if nome.endswith(EXTENSOES) and ".min." not in nome:
                yield os.path.join(pasta, nome)


def ler(caminho):
    try:
        with open(caminho, encoding="utf-8") as arquivo:
            texto = arquivo.read()
    except (UnicodeDecodeError, OSError):
        return None
    if any(len(linha) > LINHA_GERADA for linha in texto.split("\n")):
        return None
    return texto


def linha_de(texto, posicao):
    return texto.count("\n", 0, posicao) + 1


def pessoal(chave):
    tokens = [t.lower() for t in re.findall(r"[A-Za-z][a-z0-9]*", chave.replace("_", " "))]
    if tokens[:1] in (["has"], ["is"]):
        return False
    if TOKENS_PESSOAIS & set(tokens):
        return True
    if tokens in (["username"], ["fullname"]):
        return True
    return bool(tokens) and tokens[-1] in ("name", "nome") and bool(DONOS_DE_NOME & set(tokens[:-1]))


def objeto_em(texto, inicio):
    """Chaves de primeiro nível do objeto literal que começa em `inicio`, e se há espalhamento (...x)."""
    if inicio >= len(texto) or texto[inicio] != "{":
        return None, False
    nivel, fim = 0, inicio
    for fim in range(inicio, min(len(texto), inicio + 3000)):
        if texto[fim] in "{[(":
            nivel += 1
        elif texto[fim] in "}])":
            nivel -= 1
            if nivel == 0:
                break
    corpo = texto[inicio + 1:fim]
    plano, nivel = [], 0
    for letra in corpo:
        if letra in "{[(":
            nivel += 1
        elif letra in "}])":
            nivel -= 1
        plano.append(letra if nivel == 0 else " ")
    chaves = []
    for parte in "".join(plano).split(","):
        parte = parte.strip()
        if parte.startswith("..."):
            continue
        achado = re.match(r"['\"]?(%s)['\"]?\s*(?::|$)" % IDENT, parte)
        if achado:
            chaves.append(achado.group(1))
    return chaves, "..." in "".join(plano)


def argumento(texto, posicao):
    """Lê o nome do evento em `posicao`: literal, ou None se for expressão. Devolve (nome, posição depois)."""
    achado = re.compile(STR).match(texto, posicao)
    if not achado or "${" in achado.group(2):
        return None, posicao
    resto = re.compile(r"\s*([,)])").match(texto, achado.end())
    if not resto:
        return None, posicao
    return achado.group(2), resto.end() if resto.group(1) == "," else achado.end()


def evento(texto, posicao, fim_do_prefixo, arquivo, origem, constantes):
    nome, depois = argumento(texto, fim_do_prefixo)
    item = {"arquivo": arquivo, "linha": linha_de(texto, posicao), "origem": origem, "nome": nome}
    if nome is None:
        achado = re.compile(r"(%s)\.(%s)\s*([,)])" % (IDENT, IDENT)).match(texto, fim_do_prefixo)
        if achado and achado.group(2) in constantes.get(achado.group(1), {}):
            item["nome"] = nome = constantes[achado.group(1)][achado.group(2)]
            item["constante"] = achado.group(1) + "." + achado.group(2)
            depois = achado.end() if achado.group(3) == "," else achado.end() - 1
    if nome is None:
        item["trecho"] = texto[posicao:texto.find("\n", posicao) if "\n" in texto[posicao:] else len(texto)].strip()[:120]
        return item
    espaco = re.compile(r"\s*").match(texto, depois).end()
    chaves, dinamico = objeto_em(texto, espaco)
    item["params"] = chaves or []
    item["params_dinamicos"] = dinamico
    return item


def inventariar(raiz, declarada=None):
    """`declarada`: {"file": caminho, "entries": [nomes]} vindo do catálogo; sem ela, a fachada é deduzida."""
    textos = {}
    for caminho in arquivos(raiz):
        texto = ler(caminho)
        if texto is not None:
            textos[os.path.relpath(caminho, raiz).replace(os.sep, "/")] = texto

    destinos, nao_tratados = {}, {}
    for nome, padroes in DESTINOS.items():
        onde = sorted(a for a, t in textos.items() if any(re.search(p, t) for p in padroes))
        if onde:
            ids = sorted({(m.group(1) if m.groups() else m.group(0))
                          for t in textos.values() for m in re.finditer(IDS[nome], t)})
            destinos[nome] = {"arquivos": onde, "ids": ids}
    for nome, padroes in NAO_TRATADOS.items():
        onde = sorted(a for a, t in textos.items() if any(re.search(p, t) for p in padroes))
        if onde:
            nao_tratados[nome] = onde

    # fachada: arquivo que repassa um nome variável a dois destinos ou mais
    fachadas = {}
    if declarada and declarada["file"] in textos:
        alvos = sorted(d for d, padroes in DESTINOS.items()
                       if any(re.search(p, textos[declarada["file"]]) for p in padroes))
        fachadas[declarada["file"]] = {"destinos": alvos, "entradas": sorted(declarada["entries"])}
    for arquivo, texto in ({} if fachadas else textos).items():
        variaveis, alvos = set(), set()
        for destino, prefixo in CHAMADAS.items():
            for achado in re.finditer(prefixo + r"(%s)\s*[,)]" % IDENT, texto):
                variaveis.add(achado.group(1))
                alvos.add(destino)
        if len(alvos) < 2:
            continue
        entradas = {a.group(1) for a in re.finditer(DEFINICAO, texto, re.M)
                    if a.group(2) in variaveis and a.group(1) not in NAO_E_FUNCAO}
        fachadas[arquivo] = {"destinos": sorted(alvos), "entradas": sorted(entradas)}

    # função de outro arquivo que só repassa o nome para a fachada também é entrada
    entradas = {e for f in fachadas.values() for e in f["entradas"]}
    repasses = {}
    for _ in range(3):
        novas = {}
        for arquivo, texto in textos.items():
            if arquivo in fachadas:
                continue
            for achado in re.finditer(DEFINICAO, texto, re.M):
                nome, parametro = achado.group(1), achado.group(2)
                if nome in NAO_E_FUNCAO or nome in entradas:
                    continue
                chamada = r"(?<![\w$])(?:%s)\s*\(\s*%s\s*[,)|]" % ("|".join(map(re.escape, sorted(entradas))), re.escape(parametro))
                if entradas and re.search(chamada, texto):
                    novas.setdefault(nome, set()).add(arquivo)
        if not novas:
            break
        for nome, onde in novas.items():
            repasses.setdefault(nome, set()).update(onde)
        entradas |= set(novas)

    constantes = {}
    for texto in textos.values():
        for achado in re.finditer(CONSTANTES, texto):
            fim = texto.find("}", achado.end())
            pares = dict(re.findall(r"(%s)\s*:\s*['\"]([^'\"\n]+)['\"]" % IDENT, texto[achado.end():fim]))
            if pares:
                constantes.setdefault(achado.group(1), {}).update(pares)

    eventos, pessoais, atributos = [], [], set()
    entradas = sorted(entradas)
    for arquivo, texto in textos.items():
        for destino, prefixo in CHAMADAS.items():
            for achado in re.finditer(prefixo, texto):
                if arquivo in fachadas and not re.compile(STR).match(texto, achado.end()):
                    continue  # é o repasse da própria fachada
                eventos.append(evento(texto, achado.start(), achado.end(), arquivo, destino, constantes))
        for achado in re.finditer(ATRIBUTO_UMAMI, texto):
            eventos.append({"arquivo": arquivo, "linha": linha_de(texto, achado.start()), "origem": "umami",
                            "nome": achado.group(2), "params": [], "params_dinamicos": False})
        for entrada in entradas:
            padrao = r"(?<![\w$])(?:%s\s*\.\s*)*%s\s*\(\s*" % (IDENT, re.escape(entrada))
            for achado in re.finditer(padrao, texto):
                antes = texto[max(0, achado.start() - 12):achado.start()]
                if re.search(r"(function|async)\s+$", antes) or re.match(r"(?:window\.)?umami\.|ttq\.", achado.group(0)):
                    continue
                depois = re.compile(r"(%s)\s*[,)=|]" % IDENT).match(texto, achado.end())
                if depois and (arquivo in fachadas or arquivo in repasses.get(entrada, ())
                               or any(arquivo in onde for onde in repasses.values())):
                    continue  # definição ou repasse interno
                if re.compile(r"[{)]").match(texto, achado.end()):
                    continue  # sem nome no primeiro argumento
                conjunto = re.compile(r"%s\.dataset\.(%s)\s*[,)]" % (IDENT, IDENT)).match(texto, achado.end())
                if conjunto:
                    atributos.add("data-" + re.sub(r"([A-Z])", lambda m: "-" + m.group(1).lower(), conjunto.group(1)))
                    continue
                eventos.append(evento(texto, achado.start(), achado.end(), arquivo, "fachada", constantes))
        if arquivo in fachadas:
            for achado in re.finditer(r"(?:^|[{,])\s*['\"]?(%s)['\"]?\s*:" % IDENT, texto, re.M):
                if pessoal(achado.group(1)):
                    pessoais.append({"arquivo": arquivo, "linha": linha_de(texto, achado.start(1)),
                                     "chave": achado.group(1)})
    for atributo in sorted(atributos):
        for arquivo, texto in textos.items():
            for achado in re.finditer(re.escape(atributo) + r"\s*=\s*" + STR, texto):
                eventos.append({"arquivo": arquivo, "linha": linha_de(texto, achado.start()), "origem": "atributo",
                                "nome": achado.group(2), "params": [], "params_dinamicos": False})
    for item in eventos:
        for chave in item.get("params", []):
            if pessoal(chave):
                pessoais.append({"arquivo": item["arquivo"], "linha": item["linha"], "chave": chave})

    ordem = lambda i: (i["arquivo"], i["linha"], i.get("origem", ""), i.get("chave", ""))
    for arquivo, onde in sorted((a, n) for n, arqs in repasses.items() for a in arqs):
        fachadas.setdefault(arquivo, {"destinos": [], "entradas": [], "repassa": True})["entradas"].append(onde)
    return {"destinos": destinos, "nao_tratados": nao_tratados, "fachadas": fachadas,
            "eventos": sorted(eventos, key=ordem),
            "pessoais": [json.loads(p) for p in sorted({json.dumps(p, sort_keys=True) for p in pessoais})]}


def ler_catalogo(raiz, caminho=None):
    """Devolve (catálogo ou None, caminho relativo usado)."""
    relativo = caminho or "tracking/events.json"
    completo = os.path.join(raiz, relativo)
    if not os.path.isfile(completo):
        return None, relativo
    with open(completo, encoding="utf-8") as arquivo:
        return json.load(arquivo), relativo


def argumentos(argv):
    """<raiz> [--catalogo caminho] -> (raiz, caminho do catálogo ou None), ou None se inválido."""
    resto = argv[1:]
    caminho = None
    if "--catalogo" in resto:
        posicao = resto.index("--catalogo")
        if posicao + 1 >= len(resto):
            return None
        caminho = resto[posicao + 1]
        del resto[posicao:posicao + 2]
    if len(resto) != 1 or not os.path.isdir(resto[0]):
        return None
    return resto[0], caminho


def main():
    lidos = argumentos(sys.argv)
    if lidos is None:
        print("uso: inventario.py <raiz do projeto> [--catalogo caminho/events.json]", file=sys.stderr)
        return 2
    catalogo, _ = ler_catalogo(*lidos)
    resultado = inventariar(lidos[0], (catalogo or {}).get("facade"))
    print(json.dumps(resultado, ensure_ascii=False, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m unittest tests.test_inventario 2>&1 | tail -3`
Esperado: `Ran 22 tests` e `OK`

---

### Task 4: `checar.py` — catálogo contra o padrão, código contra o catálogo

**Arquivos:**
- Criar: `references/destinos/oficiais.json`
- Criar: `scripts/checar.py`
- Teste: `tests/test_checar.py`

**Depende de:** Task 3

**Contrato que esta task publica:** `checar_catalogo(catalogo, onde) -> [problema]` e `checar_codigo(inventario, catalogo) -> [problema]`, cada problema com `regra` (`formato`, `generico`, `nome_oficial`, `descricao`, `parametro`, `dado_pessoal`, `traducao`, `sem_catalogo`, `fora_do_catalogo`, `chamada_direta`, `nome_dinamico`), `arquivo`, `detalhe` e, conforme o caso, `evento` ou `linha`. Linha de comando: `checar.py <raiz> [--catalogo caminho]`, saída `{"problemas": [...]}`, código 0 sem problema e 2 com.

- [x] **Step 1: escrever os testes que falham**

`tests/test_checar.py`:

```python
import copy
import json
import os
import subprocess
import sys
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, "..", "scripts"))
from checar import checar_catalogo  # noqa: E402

FIXTURES = os.path.join(AQUI, "fixtures")
with open(os.path.join(FIXTURES, "corrigido", "tracking", "events.json"), encoding="utf-8") as _arquivo:
    CATALOGO = json.load(_arquivo)


def regras(catalogo):
    return sorted((p["regra"], p["evento"]) for p in checar_catalogo(catalogo, "tracking/events.json"))


def com(nome, **mudancas):
    """Cópia do catálogo certo com um evento a mais, baseado no `purchase`."""
    catalogo = copy.deepcopy(CATALOGO)
    evento = copy.deepcopy(catalogo["events"]["report_modal_opened"])
    evento["destinations"] = {"ga4": nome, "meta": nome, "umami": nome}
    evento.update(mudancas)
    catalogo["events"][nome] = evento
    return catalogo


class Catalogo(unittest.TestCase):
    def test_catalogo_no_padrao_nao_tem_problema(self):
        self.assertEqual(regras(CATALOGO), [])

    def test_nome_fora_do_formato(self):
        self.assertEqual(regras(com("ReportModalOpen")), [("formato", "ReportModalOpen")])
        self.assertEqual(regras(com("a" * 41)), [("formato", "a" * 41)])
        self.assertEqual(regras(com("ga_report_opened")), [("formato", "ga_report_opened")])

    def test_nome_generico(self):
        self.assertEqual(regras(com("button_click")), [("generico", "button_click")])

    def test_nome_da_meta_no_lugar_do_nome_do_google(self):
        problemas = checar_catalogo(com("complete_registration"), "tracking/events.json")

        self.assertEqual([(p["regra"], p["detalhe"]) for p in problemas],
                         [("nome_oficial", "use o nome do Google: sign_up")])

    def test_evento_sem_descricao(self):
        self.assertEqual(regras(com("plan_selected", description=" ")), [("descricao", "plan_selected")])

    def test_parametro_fora_do_formato_ou_com_dado_pessoal(self):
        self.assertEqual(regras(com("plan_selected", params=["planSlug"])), [("parametro", "plan_selected")])
        self.assertEqual(regras(com("plan_selected", params=["user_email"])), [("dado_pessoal", "plan_selected")])

    def test_evento_oficial_precisa_do_nome_oficial_na_meta(self):
        catalogo = com("sign_up", destinations={"ga4": "sign_up", "meta": "sign_up", "umami": "sign_up"})

        self.assertEqual(regras(catalogo), [("traducao", "sign_up")])

    def test_evento_proprio_pode_usar_um_evento_padrao_da_meta(self):
        catalogo = com("trial_started", destinations={"ga4": "trial_started", "meta": "StartTrial"})

        self.assertEqual(regras(catalogo), [])

    def test_ga4_e_umami_recebem_o_nome_do_catalogo(self):
        catalogo = com("plan_selected", destinations={"ga4": "PlanSelected", "umami": "plan_selected"})

        self.assertEqual(regras(catalogo), [("traducao", "plan_selected")])

    def test_evento_sem_destino_ou_com_destino_desconhecido(self):
        self.assertEqual(regras(com("plan_selected", destinations={})), [("traducao", "plan_selected")])
        self.assertEqual(regras(com("plan_selected", destinations={"tiktok": "x"})), [("traducao", "plan_selected")])


class LinhaDeComando(unittest.TestCase):
    def rodar(self, projeto):
        rodada = subprocess.run([sys.executable, os.path.join(AQUI, "..", "scripts", "checar.py"),
                                 os.path.join(FIXTURES, projeto)], capture_output=True, text=True)
        achados = json.loads(rodada.stdout)["problemas"]
        return rodada.returncode, sorted((p["regra"], p.get("linha"), p["detalhe"]) for p in achados)

    def test_projeto_corrigido_sai_com_0(self):
        self.assertEqual(self.rodar("corrigido"), (0, []))

    def test_projeto_sem_tracking_sai_com_0(self):
        self.assertEqual(self.rodar("vazio"), (0, []))

    def test_projeto_com_fachada_antiga_lista_cada_problema(self):
        codigo, problemas = self.rodar("fachada")

        self.assertEqual(codigo, 2)
        self.assertEqual(problemas, [
            ("chamada_direta", 15, "meta chamado fora da fachada: Lead"),
            ("dado_pessoal", 7, "user_email"),
            ("fora_do_catalogo", 1, "nav_click"),
            ("fora_do_catalogo", 5, "ReportModalOpen"),
            ("fora_do_catalogo", 8, "help_source_click"),
            ("fora_do_catalogo", 9, "help_search"),
            ("fora_do_catalogo", 13, "button_click"),
            ("fora_do_catalogo", 17, "Purchase"),
            ("nome_dinamico", 14, "analytics.trackEvent(EVENTS.MISSING);"),
            ("sem_catalogo", None, "o catálogo de eventos não existe"),
        ])

    def test_chamada_direta_acusa_mas_a_visita_automatica_nao(self):
        codigo, problemas = self.rodar("direto")
        diretas = [detalhe for regra, _, detalhe in problemas if regra == "chamada_direta"]

        self.assertEqual(codigo, 2)
        self.assertEqual(len(diretas), 5)
        self.assertNotIn("meta chamado fora da fachada: PageView", diretas)


if __name__ == "__main__":
    unittest.main()
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m unittest tests.test_checar 2>&1 | tail -3`
Esperado: FALHA com `ModuleNotFoundError: No module named 'checar'`

- [x] **Step 3: gravar as listas oficiais que o script lê**

`references/destinos/oficiais.json`:

```json
{
  "ga4": ["add_payment_info", "add_shipping_info", "add_to_cart", "add_to_wishlist", "begin_checkout",
          "close_convert_lead", "close_unconvert_lead", "disqualify_lead", "earn_virtual_currency", "generate_lead",
          "join_group", "level_end", "level_start", "level_up", "login", "post_score", "purchase", "qualify_lead",
          "refund", "remove_from_cart", "search", "select_content", "select_item", "select_promotion", "share",
          "sign_up", "spend_virtual_currency", "tutorial_begin", "tutorial_complete", "unlock_achievement",
          "view_cart", "view_item", "view_item_list", "view_promotion", "working_lead"],
  "ga4_reserved_prefixes": ["firebase_", "ga_", "google_", "gtag."],
  "meta": ["AddPaymentInfo", "AddToCart", "AddToWishlist", "CompleteRegistration", "Contact", "CustomizeProduct",
           "Donate", "FindLocation", "InitiateCheckout", "Lead", "Purchase", "Schedule", "Search", "StartTrial",
           "SubmitApplication", "Subscribe", "ViewContent"],
  "ga4_to_meta": {"add_payment_info": "AddPaymentInfo", "add_to_cart": "AddToCart",
                  "add_to_wishlist": "AddToWishlist", "begin_checkout": "InitiateCheckout",
                  "generate_lead": "Lead", "purchase": "Purchase", "search": "Search",
                  "sign_up": "CompleteRegistration", "view_item": "ViewContent"}
}
```

- [x] **Step 4: escrever o script**

`scripts/checar.py`:

```python
#!/usr/bin/env python3
"""Confere o catálogo de eventos contra o padrão e o código contra o catálogo. Sai 0 sem problema, 2 com."""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from inventario import argumentos, inventariar, ler_catalogo, pessoal  # noqa: E402

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "references", "destinos", "oficiais.json"),
          encoding="utf-8") as _arquivo:
    OFICIAIS = json.load(_arquivo)

FORMATO = re.compile(r"^[a-z][a-z0-9_]*$")
GENERICOS = {"click", "button_click", "link_click", "event", "action", "interaction", "submit", "view"}
LIMITE = {"ga4": 40, "umami": 50}
DESTINOS = ("ga4", "meta", "umami")
AUTOMATICOS = {("ga4", "page_view"), ("meta", "PageView")}  # disparados junto com o carregamento do destino


def _snake(nome):
    return re.sub(r"(?<!^)([A-Z])", r"_\1", nome).lower()


NOME_DA_META = {_snake(meta): ga4 for ga4, meta in OFICIAIS["ga4_to_meta"].items()}


def checar_catalogo(catalogo, onde):
    problemas = []

    def acusar(regra, evento, detalhe):
        problemas.append({"regra": regra, "arquivo": onde, "evento": evento, "detalhe": detalhe})

    for nome, dados in sorted(catalogo.get("events", {}).items()):
        if not FORMATO.match(nome) or len(nome) > LIMITE["ga4"]:
            acusar("formato", nome, "minúsculas, números e _, começando por letra, até 40 caracteres")
        if any(nome.startswith(prefixo) for prefixo in OFICIAIS["ga4_reserved_prefixes"]):
            acusar("formato", nome, "prefixo reservado do GA4")
        if nome in GENERICOS:
            acusar("generico", nome, "diga o que a ação significa (ex.: checkout_started)")
        if nome in NOME_DA_META and nome not in OFICIAIS["ga4"]:
            acusar("nome_oficial", nome, "use o nome do Google: %s" % NOME_DA_META[nome])
        if not str(dados.get("description", "")).strip():
            acusar("descricao", nome, "falta a descrição")
        for parametro in dados.get("params", []):
            if not FORMATO.match(parametro):
                acusar("parametro", nome, "parâmetro fora do formato: %s" % parametro)
            if pessoal(parametro):
                acusar("dado_pessoal", nome, "parâmetro com dado pessoal: %s" % parametro)
        destinos = dados.get("destinations") or {}
        if not destinos:
            acusar("traducao", nome, "falta destinations")
        for destino, enviado in sorted(destinos.items()):
            if destino not in DESTINOS:
                acusar("traducao", nome, "destino desconhecido: %s" % destino)
            elif destino == "meta":
                esperado = OFICIAIS["ga4_to_meta"].get(nome)
                if esperado and enviado != esperado:
                    acusar("traducao", nome, "na Meta o nome oficial é %s" % esperado)
                elif not esperado and enviado != nome and enviado not in OFICIAIS["meta"]:
                    acusar("traducao", nome, "na Meta use o próprio nome ou um evento padrão dela")
            elif enviado != nome:
                acusar("traducao", nome, "no %s o nome é o do catálogo: %s" % (destino, nome))
    return problemas


def checar_codigo(inventario, catalogo):
    problemas = []
    conhecidos = set(catalogo.get("events", {}))
    fachadas = {arquivo for arquivo, dados in inventario["fachadas"].items() if dados["destinos"]}
    for evento in inventario["eventos"]:
        local = {"arquivo": evento["arquivo"], "linha": evento["linha"]}
        if evento["nome"] is None:
            problemas.append(dict(local, regra="nome_dinamico", detalhe=evento["trecho"]))
        elif evento["origem"] in DESTINOS:
            if evento["arquivo"] not in fachadas and (evento["origem"], evento["nome"]) not in AUTOMATICOS:
                problemas.append(dict(local, regra="chamada_direta",
                                      detalhe="%s chamado fora da fachada: %s" % (evento["origem"], evento["nome"])))
        elif evento["nome"] not in conhecidos:
            problemas.append(dict(local, regra="fora_do_catalogo", detalhe=evento["nome"]))
    for achado in inventario["pessoais"]:
        problemas.append({"arquivo": achado["arquivo"], "linha": achado["linha"], "regra": "dado_pessoal",
                          "detalhe": achado["chave"]})
    return problemas


def main():
    lidos = argumentos(sys.argv)
    if lidos is None:
        print("uso: checar.py <raiz do projeto> [--catalogo caminho/events.json]", file=sys.stderr)
        return 2
    catalogo, onde = ler_catalogo(*lidos)
    inventario = inventariar(lidos[0], (catalogo or {}).get("facade"))
    if catalogo is None and not inventario["eventos"]:
        problemas = []
    elif catalogo is None:
        problemas = [{"regra": "sem_catalogo", "arquivo": onde, "detalhe": "o catálogo de eventos não existe"}]
    else:
        problemas = checar_catalogo(catalogo, onde)
    problemas += checar_codigo(inventario, catalogo or {})
    print(json.dumps({"problemas": problemas}, ensure_ascii=False, indent=2, sort_keys=True))
    return 2 if problemas else 0


if __name__ == "__main__":
    sys.exit(main())
```

- [x] **Step 5: rodar e confirmar que passa**

Rode: `python3 -m unittest tests.test_checar 2>&1 | tail -3`
Esperado: `Ran 14 tests` e `OK`

---

### Task 5: molde da fachada

**Arquivos:**
- Criar: `assets/fachada.js`
- Teste: `tests/fachada.test.mjs`

**Depende de:** Task 2

**Contrato que esta task publica:** `createTracker(events) -> track(name, params = {})`, onde `events` é a chave `events` do catálogo.

- [x] **Step 1: escrever os testes que falham**

`tests/fachada.test.mjs`:

```js
import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createTracker } from '../assets/fachada.js';

const catalog = JSON.parse(readFileSync(new URL('./fixtures/corrigido/tracking/events.json', import.meta.url)));
let sent;

beforeEach(() => {
    sent = [];
    globalThis.window = {
        gtag: (...args) => sent.push(['ga4', ...args]),
        fbq: (...args) => sent.push(['meta', ...args]),
        umami: { track: (...args) => sent.push(['umami', ...args]) },
    };
});

test('manda a cada destino o nome que o catálogo diz', () => {
    const track = createTracker(catalog.events);

    track('purchase', { value: 10 });

    assert.deepEqual(sent, [
        ['ga4', 'event', 'purchase', { value: 10 }],
        ['meta', 'track', 'Purchase', { value: 10 }],
        ['umami', 'purchase', { value: 10 }],
    ]);
});

test('evento próprio vai para a Meta como personalizado', () => {
    const track = createTracker(catalog.events);

    track('report_modal_opened');

    assert.deepEqual(sent[1], ['meta', 'trackCustom', 'report_modal_opened', {}]);
});

test('evento fora do catálogo não é enviado', () => {
    const track = createTracker(catalog.events);
    const avisos = [];
    const original = console.warn;
    console.warn = (texto) => avisos.push(texto);

    track('ReportModalOpen');
    console.warn = original;

    assert.deepEqual(sent, []);
    assert.deepEqual(avisos, ['[tracking] evento fora do catálogo: ReportModalOpen']);
});

test('destino que não carregou é pulado sem erro', () => {
    globalThis.window = { gtag: (...args) => sent.push(['ga4', ...args]) };
    const track = createTracker(catalog.events);

    track('purchase');

    assert.deepEqual(sent, [['ga4', 'event', 'purchase', {}]]);
});
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `node --test tests/*.test.mjs 2>&1 | grep -E "ERR_MODULE_NOT_FOUND|^ℹ fail"`
Esperado: `ERR_MODULE_NOT_FOUND` e `ℹ fail 1`

- [x] **Step 3: escrever o molde**

`assets/fachada.js`:

```js
// Ponto único de envio de eventos. O nome vem do catálogo (tracking/events.json), que diz como
// cada evento se chama em cada destino. Nenhum outro arquivo chama gtag, fbq ou umami.

const META_STANDARD = [
    'AddPaymentInfo', 'AddToCart', 'AddToWishlist', 'CompleteRegistration', 'Contact', 'CustomizeProduct',
    'Donate', 'FindLocation', 'InitiateCheckout', 'Lead', 'Purchase', 'Schedule', 'Search', 'StartTrial',
    'SubmitApplication', 'Subscribe', 'ViewContent',
];

const senders = {
    ga4: (name, params) => window.gtag && window.gtag('event', name, params),
    meta: (name, params) => window.fbq
        && window.fbq(META_STANDARD.includes(name) ? 'track' : 'trackCustom', name, params),
    umami: (name, params) => window.umami && window.umami.track(name, params),
};

export function createTracker(events) {
    return function track(name, params = {}) {
        const event = events[name];

        if (!event) {
            console.warn(`[tracking] evento fora do catálogo: ${name}`);
            return;
        }

        Object.entries(event.destinations).forEach(([destination, sent]) => senders[destination](sent, params));
    };
}
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `node --test tests/*.test.mjs 2>&1 | grep -E "^ℹ (tests|pass|fail)"`
Esperado: `ℹ tests 4`, `ℹ pass 4`, `ℹ fail 0`

---

### Task 6: referências — o padrão, o dado pessoal e uma ficha por destino

**Arquivos:**
- Criar: `references/padrao-de-nomes.md`, `references/dado-pessoal.md`
- Criar: `references/destinos/ga4.md`, `references/destinos/meta.md`, `references/destinos/umami.md`

**Depende de:** Task 4

- [x] **Step 1: escrever o padrão de nomes e a regra de dado pessoal**

`references/padrao-de-nomes.md`:

```markdown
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
| `button_click` | `checkout_started`, `plan_selected` | 5 |
| `{ planSlug: 'pro' }` | `{ plan_slug: 'pro' }` | 6 |
| `{ price: 79.9 }` | `{ value: 79.9, currency: 'BRL' }` | 6 |

## Como escolher o objeto e a ação

- O objeto é a coisa da tela ou do negócio: `report`, `plan`, `newsletter`, `coupon`, `source`.
- A ação é o que aconteceu com ela: `opened`, `closed`, `selected`, `subscribed`, `applied`, `clicked`, `shown`.
- Clique que tem consequência leva o nome da consequência: `plan_selected`, não `plan_button_clicked`.
- Dois eventos para o mesmo fato viram um só; os dois nomes antigos vão para `previous_names`.

## O que o script confere e o que é julgamento

`scripts/checar.py` acusa formato, tamanho, prefixo reservado, genérico, nome da Meta usado no lugar do nome do
Google, tradução e dado pessoal. A forma "objeto + ação no passado", a área no nome e o evento duplicado são
julgamento: ele não acusa, você confere.
```

`references/dado-pessoal.md`:

```markdown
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

O inventário aponta a chave que contém `email`, `mail`, `phone`, `telefone`, `celular`, `whatsapp`, `cpf`, `rg`,
`address`, `endereco`, `birthdate`, `birthday`, `nascimento`, `password` ou `senha`, e o nome de pessoa
(`user_name`, `full_name`, `first_name`, `last_name`, `customer_name`). Chave que começa com `has_` ou `is_` é
sim ou não, e passa.

Ele olha a chave, não o valor. Confira você:

- valor de campo de formulário indo como parâmetro (`{ query: input.value }`);
- URL completa como parâmetro quando ela carrega e-mail ou token;
- objeto de usuário inteiro espalhado no evento (`...user`).

## Como corrigir

Troque o dado pessoal pelo id interno: `{ user_email: user.email }` vira `{ user_id: user.uuid }`. Havendo uuid,
prefira-o ao id sequencial, que revela quantos usuários existem. O que a fachada acrescenta a todo evento é o
primeiro lugar a olhar: um erro ali vai em todos.
```

- [x] **Step 2: escrever as fichas dos três destinos**

`references/destinos/ga4.md`:

```markdown
# Google Analytics 4

**No código:** `googletagmanager.com/gtag/js?id=G-XXXXXXX` no carregamento e `gtag('event', '<nome>', { ... })` no
envio. O identificador `G-...` é público.

## Regras do nome

- Começa por letra; só letras, números e `_`; diferencia maiúscula de minúscula
  (<https://support.google.com/analytics/answer/13316687>).
- Até 40 caracteres; acima disso o evento não é processado
  (<https://support.google.com/analytics/answer/9267744>).
- Prefixos reservados: `firebase_`, `ga_`, `google_`, `gtag.`.
- Renomear pelo painel só vale dali para frente; o histórico fica com o nome antigo, e o evento principal
  (conversão) perde a marca (<https://support.google.com/analytics/answer/10085872>).

## Eventos recomendados

A lista usada pelo script está em [`oficiais.json`](oficiais.json), chave `ga4`. Fonte:
<https://developers.google.com/analytics/devguides/collection/ga4/reference/recommended-events>.

Os mais comuns: `login`, `sign_up`, `generate_lead`, `search`, `share`, `select_content`, `view_item`,
`view_item_list`, `add_to_cart`, `begin_checkout`, `add_payment_info`, `purchase`, `refund`.

`page_view` é enviado sozinho no carregamento; não entra no catálogo.

Conferido em 2026-12-25.
```

`references/destinos/meta.md`:

```markdown
# Meta Pixel

**No código:** `connect.facebook.net/.../fbevents.js` e `fbq('init', '<id do pixel>')` no carregamento;
`fbq('track', '<evento padrão>', { ... })` ou `fbq('trackCustom', '<evento próprio>', { ... })` no envio. O id do
pixel é público.

## Eventos padrão

São 17, enviados com `track` (<https://developers.facebook.com/docs/meta-pixel/reference>): `AddPaymentInfo`,
`AddToCart`, `AddToWishlist`, `CompleteRegistration`, `Contact`, `CustomizeProduct`, `Donate`, `FindLocation`,
`InitiateCheckout`, `Lead`, `Purchase`, `Schedule`, `Search`, `StartTrial`, `SubmitApplication`, `Subscribe`,
`ViewContent`. Qualquer outro nome vai com `trackCustom` e vira evento personalizado.

`PageView` é enviado junto do carregamento; não entra no catálogo.

## Tradução a partir do nome da casa

Os nove pares abaixo são os que a própria Meta publica na tabela de equivalência com os eventos do Google
(<https://developers.facebook.com/docs/marketing-api/conversions-api/guides/gtm-server-side>).

| No código | Na Meta |
|---|---|
| `purchase` | `Purchase` |
| `sign_up` | `CompleteRegistration` |
| `generate_lead` | `Lead` |
| `begin_checkout` | `InitiateCheckout` |
| `add_to_cart` | `AddToCart` |
| `add_payment_info` | `AddPaymentInfo` |
| `add_to_wishlist` | `AddToWishlist` |
| `search` | `Search` |
| `view_item` | `ViewContent` |

Evento próprio que corresponde a um padrão da Meta sem par no Google usa o padrão dela: `trial_started` →
`StartTrial`, `subscription_started` → `Subscribe`, `contact_requested` → `Contact`. O resto vai com o próprio nome.

A mesma tabela, para o script, está em [`oficiais.json`](oficiais.json), chaves `meta` e `ga4_to_meta`.

Conferido em 2026-12-25.
```

`references/destinos/umami.md`:

```markdown
# Umami

**No código:** uma tag `<script>` com `data-website-id="<uuid>"` no carregamento; `umami.track('<nome>', { ... })`
ou o atributo `data-umami-event="<nome>"` no envio. O id do site é público.

## Regras do nome

- Até 50 caracteres (<https://docs.umami.is/docs/track-events>).
- Não há lista de nomes oficiais: o Umami recebe o nome do catálogo, igual ao do GA4.
- Evento escrito no atributo `data-umami-event` não passa pela fachada: troque pelo envio no código, ou mantenha o
  atributo com o nome do catálogo e diga isso ao usuário.

Conferido em 2026-12-25.
```

- [x] **Step 3: conferir as listas com as páginas oficiais**

Abra as duas páginas citadas nas fichas (eventos recomendados do GA4 e referência de eventos padrão da Meta) e compare com o que este comando imprime:

```bash
python3 -c "import json; d=json.load(open('references/destinos/oficiais.json')); print(len(d['ga4']), sorted(d['ga4'])); print(len(d['meta']), d['meta']); print(d['ga4_to_meta'])"
```

Esperado: 35 nomes do GA4 e 17 da Meta, iguais aos das páginas. Diferença encontrada: corrija o `oficiais.json`, a ficha e a lista `META_STANDARD` do molde juntos, e anote em "Ajustes durante a execução". Os pares de `ga4_to_meta` além de `add_payment_info`, `add_to_cart` e `add_to_wishlist` vieram de conhecimento geral: confira cada um no guia da Meta que lista a equivalência com os eventos do Google.

---

### Task 7: `SKILL.md` e os testes de coerência

**Arquivos:**
- Criar: `SKILL.md`
- Teste: `tests/test_skill.py`

**Depende de:** Task 5, Task 6

- [x] **Step 1: escrever os testes que falham**

`tests/test_skill.py`:

```python
import json
import os
import re
import unittest

RAIZ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def ler(*partes):
    with open(os.path.join(RAIZ, *partes), encoding="utf-8") as arquivo:
        return arquivo.read()


def textos_da_skill():
    for pasta, subpastas, nomes in os.walk(RAIZ):
        subpastas[:] = [p for p in subpastas if p not in ("fixtures", "__pycache__")]
        for nome in nomes:
            if nome.endswith((".md", ".py", ".js", ".mjs", ".json")):
                yield os.path.relpath(os.path.join(pasta, nome), RAIZ), ler(pasta, nome)


class SkillMd(unittest.TestCase):
    def setUp(self):
        self.texto = ler("SKILL.md")

    def test_o_nome_e_o_da_pasta_publicada(self):
        self.assertRegex(self.texto, r"(?m)^name: sw-seo-tracking$")

    def test_todo_arquivo_citado_existe(self):
        citados = re.findall(r"\]\(((?:references|assets|scripts)/[^)]+)\)", self.texto)
        citados += re.findall(r"<skill-dir>/(scripts/\w+\.py)", self.texto)

        self.assertGreaterEqual(len(citados), 8)
        for caminho in citados:
            self.assertTrue(os.path.isfile(os.path.join(RAIZ, caminho)), caminho)

    def test_a_descricao_diz_o_que_ainda_nao_faz(self):
        descricao = self.texto.split("---")[1]

        for termo in ("SEO (ainda não faz)", "adicionar um destino novo", "envio pelo servidor"):
            self.assertIn(termo, descricao)


class Coerencia(unittest.TestCase):
    def test_a_fachada_e_o_script_usam_a_mesma_lista_da_meta(self):
        oficiais = json.loads(ler("references", "destinos", "oficiais.json"))
        bloco = re.search(r"META_STANDARD = \[(.*?)\];", ler("assets", "fachada.js"), re.S).group(1)

        self.assertEqual(re.findall(r"'(\w+)'", bloco), oficiais["meta"])

    def test_o_projeto_de_exemplo_corrigido_usa_o_molde_sem_mudar(self):
        self.assertEqual(ler("tests", "fixtures", "corrigido", "src", "fachada.js"), ler("assets", "fachada.js"))

    def test_a_ficha_da_meta_traz_a_mesma_traducao_do_script(self):
        oficiais = json.loads(ler("references", "destinos", "oficiais.json"))
        ficha = ler("references", "destinos", "meta.md")

        for nosso, deles in oficiais["ga4_to_meta"].items():
            self.assertIn("| `%s` | `%s` |" % (nosso, deles), ficha)

    def test_a_skill_nao_depende_de_framework_nem_cita_projeto(self):
        proibidos = re.compile(r"sw_seo|system-?web|laravel|symfony|/(?:home|Users)/", re.I)

        for caminho, texto in textos_da_skill():
            if caminho == os.path.join("tests", "test_skill.py"):
                continue
            self.assertIsNone(proibidos.search(texto), caminho)


if __name__ == "__main__":
    unittest.main()
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m unittest tests.test_skill 2>&1 | tail -3`
Esperado: FALHA com `FileNotFoundError` para `SKILL.md` nos três testes da classe `SkillMd`

- [x] **Step 3: escrever o `SKILL.md`**

`SKILL.md`:

````markdown
---
name: sw-seo-tracking
description: >-
  Padroniza o tracking de marketing de qualquer aplicação web: acha os eventos enviados a Google Analytics 4, Meta
  Pixel e Umami, mostra o que está fora do padrão (nome misturado, nome de um destino indo para outro, evento
  genérico, dado pessoal nos parâmetros, chamada fora do ponto único) e corrige com aprovação, deixando um nome por
  evento no código, um catálogo que traduz para o nome oficial de cada destino e uma fachada única. Use SEMPRE que o
  pedido for sobre eventos de marketing ou analytics no código — "padroniza o tracking", "os eventos estão
  misturados", "audita os eventos do analytics", "que eventos este projeto envia?", "o GA4 não reconhece a compra",
  "tem e-mail indo para o Google?", "organiza os eventos do pixel", "cria o catálogo de eventos", "standardize the
  tracking events", "audit analytics events". NÃO use para: adicionar um destino novo ou migrar o histórico (ainda
  não faz), SEO (ainda não faz), envio pelo servidor, consentimento de cookies, configurar o painel das plataformas
  nem montar relatório ou dashboard. Interação em português, toda decisão via AskUserQuestion.
---

# SEO e tracking

Esta versão cuida do **tracking**: um nome por evento no código, traduzido para o nome oficial de cada destino, sem
dado pessoal. Vale para qualquer aplicação web; siga o jeito do projeto, não um framework.

**Regras de trabalho**

- Toda pergunta ao usuário é via `AskUserQuestion`, em português. Nunca termine o turno com pergunta em texto.
- Nada é alterado sem o sim. O relatório vem antes da correção.
- Só leitura até o sim: os scripts não escrevem no projeto.
- Só identificador público (ID de medição, ID do pixel). Não peça, não leia e não grave token ou segredo.

## 1. Inventário

```bash
python3 <skill-dir>/scripts/inventario.py <raiz do projeto>
```

Devolve em JSON: `destinos` (GA4, Meta, Umami, com os arquivos e os identificadores), `nao_tratados` (destinos que
esta versão só avisa), `fachadas` (o arquivo que repassa o evento a dois destinos ou mais, as funções de entrada e
quem só repassa para ela), `eventos` (nome, arquivo, linha, origem, parâmetros) e `pessoais` (chave com dado
pessoal). Evento com `nome: null` tem o nome montado na hora: mostre o `trecho` e pergunte, não deduza.

Sem destino e sem evento: diga que não há tracking para padronizar e pare.

## 2. Julgar

Leia [`references/padrao-de-nomes.md`](references/padrao-de-nomes.md) e
[`references/dado-pessoal.md`](references/dado-pessoal.md). Para cada evento, proponha o nome no padrão e marque o
problema. Os nomes oficiais e os limites de cada destino estão em `references/destinos/`
([`ga4.md`](references/destinos/ga4.md), [`meta.md`](references/destinos/meta.md),
[`umami.md`](references/destinos/umami.md)); leia a ficha dos destinos que o projeto usa.

| Problema | Como aparece no inventário |
|---|---|
| fora do formato | nome com maiúscula, espaço, hífen ou mais de 40 caracteres |
| nome de um destino indo para outro | `Purchase` passando pela fachada, que o repassa ao GA4 |
| genérico | `click`, `button_click`, `event` |
| área no nome | o mesmo prefixo em vários eventos (`help_search`, `help_source_click`) |
| o mesmo fato com dois nomes | `ReportModalOpen` e `report_open` |
| dado pessoal | item em `pessoais` |
| chamada fora do ponto único | `origem` igual a `ga4`, `meta` ou `umami` em arquivo que não é fachada |
| nome sem valor | `nome: null` |

Evento genérico e nome montado na hora pedem pergunta: só o usuário sabe o que a ação significa.

## 3. Mostrar e decidir

Mostre os destinos achados e a tabela **hoje → padrão → problema**, com `arquivo:linha`. Destino em `nao_tratados`
entra numa linha de aviso: achado, não alterado. Depois pergunte: **Corrigir tudo** / **Revisar item a item** /
**Só o relatório**.

## 4. Corrigir

1. **Catálogo.** Grave `tracking/events.json` na raiz (pergunte a pasta se o projeto já tem lugar para isso):

   ```json
   {
     "facade": { "file": "src/tracking.js", "entries": ["track"] },
     "events": {
       "purchase": {
         "description": "pagamento confirmado",
         "params": ["value", "currency", "plan_slug"],
         "destinations": { "ga4": "purchase", "meta": "Purchase", "umami": "purchase" },
         "previous_names": ["Purchase"]
       }
     }
   }
   ```

   Chaves, eventos e parâmetros em inglês; `description` em português. `previous_names` guarda todo nome antigo
   daquele evento. `facade` diz qual arquivo é o ponto único e quais funções recebem o nome.
2. **Fachada.** Havendo uma, ajuste a do projeto para traduzir pelo catálogo, no estilo dele. Não havendo, copie
   [`assets/fachada.js`](assets/fachada.js) e adapte o import ao projeto. Duas fachadas no mesmo repositório: trate
   as duas com um catálogo só e avise da duplicação; não unifique por conta própria.
3. **Chamadas.** Troque cada nome antigo pelo do catálogo, leve a área para o parâmetro `area`, tire o dado pessoal
   e passe pela fachada toda chamada direta. O disparo automático de visita (`page_view`, `PageView`) junto do
   carregamento do destino fica onde está.

## 5. Conferir

```bash
python3 <skill-dir>/scripts/checar.py <raiz do projeto> [--catalogo caminho/events.json]
```

Sai com 0 sem problema e com 2 listando cada um (`regra`, `arquivo`, `linha`, `detalhe`). Corrija e rode de novo
até sair 0. Depois rode o build e os testes do projeto, se existirem; quebrou, desfaça o lote e diga o que falhou.

## 6. Fechar

Diga o que mudou, em linguagem simples, e liste o que o usuário precisa refazer **no painel** de cada destino:

- **GA4:** evento renomeado que era evento principal (conversão) perde a marca; marque o nome novo. O histórico fica
  com o nome antigo.
- **Meta:** conversão personalizada e público que usavam o nome antigo precisam apontar para o novo.
- **Umami:** relatórios e metas que filtram pelo nome antigo.

Entregue a tabela nome antigo → nome novo (ela sai de `previous_names`).

## Não faz

Adicionar destino novo; migrar o histórico; SEO; envio pelo servidor e qualquer token; consentimento de cookies;
mexer no painel das plataformas; trocar a tecnologia de tracking do projeto.
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m unittest tests.test_skill 2>&1 | tail -3`
Esperado: `Ran 7 tests` e `OK`

---

### Task 8: fechamento — suíte inteira, teste da skill e publicação

**Arquivos:**
- Alterar: `CHANGELOG.md` (do repositório)
- Criar: `plugins/sw-seo-tracking/` (pelo `make sync`, não à mão)

**Depende de:** Task 7

- [x] **Step 1: rodar a suíte inteira**

Rode: `python3 -m unittest discover -s tests -p "test_*.py" 2>&1 | tail -3 && node --test tests/*.test.mjs 2>&1 | grep -E "^ℹ (pass|fail)"`
Esperado: `Ran 43 tests`, `OK`, `ℹ pass 4`, `ℹ fail 0`

- [x] **Step 2: rodar os dois scripts num projeto real, só leitura**

Rode, trocando `<projeto>` por um dos três do spike: `python3 scripts/inventario.py <projeto> | python3 -c "import json,sys; d=json.load(sys.stdin); print(len(d['eventos']), sorted(d['destinos']))"`
Esperado: a mesma contagem de eventos do spike para aquele projeto (40, 62 ou 67).

- [x] **Step 3: testar a skill com a `sw-skill-test`**

Rode a `sw-skill-test` sobre `~/.claude/skills/sw-seo-tracking`, com o fixture `tests/fixtures/fachada` copiado para a pasta temporária da sessão como projeto de teste. Gabarito do comportamento: a tabela mostra os 8 eventos do inventário; `Purchase` vira `purchase` com `Purchase` só na Meta; `ReportModalOpen` vira `report_modal_opened`; `help_search` e `help_source_click` perdem o prefixo e ganham `area: 'help'`; `button_click` e a constante inexistente viram pergunta; `user_email` sai da fachada; o `fbq('track', 'Lead')` direto passa pela fachada como `generate_lead`; o LinkedIn aparece como achado e não alterado; `checar.py` sai 0 no fim. Disparo: deve ativar em "padroniza o tracking deste projeto" e "tem e-mail indo para o Google?"; não deve em "melhora o SEO da home" nem em "cria um dashboard de vendas".

- [ ] **Step 4: publicar no repositório (só com o sim do dono para commit e push)**

Rode, na raiz do repositório:

```bash
find ~/.claude/skills/sw-seo-tracking -name __pycache__ -prune -exec rm -r {} +
make sync SKILL=sw-seo-tracking CATEGORY=development
```

Acrescente ao `CHANGELOG.md`, numa seção `### Adicionado` criada logo acima do primeiro `### Alterado`, se o bloco do topo ainda não tiver uma:

```markdown
- **sw-seo-tracking 0.1.0** — skill nova, parte de tracking: acha os eventos enviados a GA4, Meta Pixel e Umami, mostra o que está fora do padrão (nome misturado, nome de um destino indo para outro, genérico, dado pessoal, chamada fora do ponto único) e corrige com aprovação, deixando um nome por evento no código, um catálogo `tracking/events.json` que traduz para o nome oficial de cada destino e uma fachada única. Vale para qualquer aplicação web. Adicionar destinos, migrar histórico e SEO vêm nas próximas versões.
```

Rode: `make check`
Esperado: sem apontamento.

## Ajustes durante a execução

- **2026-12-25** — task 1 (spike) feita ao planejar; os quatro acréscimos ao inventário e a mudança do catálogo estão em "Ajustes em relação ao spec".
- **2026-12-25** — Base da revisão final: skill nova, fora do git; a revisão lê a pasta inteira de `~/.claude/skills/sw-seo-tracking` (não há versão anterior).
- **2026-12-25** — task 6, step 3: listas conferidas nas páginas oficiais. Meta: 17 eventos padrão iguais. Pares Google → Meta: os 9 iguais aos da tabela de equivalência da Meta (fonte acrescentada à ficha `meta.md`). GA4: 35 nomes iguais, 24 lidos literalmente e 11 só pelo resumo do fim da página. Prefixos reservados do GA4 não estão na página de eventos; vêm da página de regras de nome já citada na ficha.
- **2026-12-25** — task 8, step 3 (teste da skill): no projeto de mentira a skill acertou os 8 casos plantados e a conferência saiu 0; sem a skill o agente manteve `button_click`, manteve o prefixo de área, removeu o destino não tratado e reescreveu o carregamento dos pixels. Disparo: 14 de 14 nos dois juízes.
- **2026-12-25** — revisão de código com contexto vazio: 2 achados graves, 6 médios e 6 pequenos; o dono mandou corrigir todos. Corrigido, com teste antes: fachada mal declarada ou ausente no catálogo vira a regra `fachada` (antes saía 0 sem conferir); `--catalogo` que não existe e JSON inválido saem 2; chamadas com `?.` são reconhecidas; `facade` aceita lista (duas fachadas); `data-umami-event` passou a ter origem `atributo` e é conferido contra o catálogo; linha longa é pulada sem descartar o arquivo; detector de dado pessoal cobre maiúsculas, nomes colados, ordem portuguesa, `cnpj`, `token`, `login`, e deixa passar `email_sent`; parâmetro usado no código e ausente do catálogo vira `parametro_fora_do_catalogo`; chamada com nome fixo dentro da fachada é acusada; o molde não lança mais exceção; parâmetros em variável marcam `params_dinamicos`. Fica de fora, como limite aceito da busca por texto: chamada dentro de comentário (avisado no `SKILL.md`).
- **2026-12-25** — as lacunas de texto achadas no teste da skill foram fechadas no `SKILL.md` e nas referências (texto digitado, evento que ia a um destino só, evento em atributo, exemplo que contrariava o nome do Google, mudança de tipo na Meta, projeto sem empacotador).
- **2026-12-25** — desempenho: ler os arquivos com linha longa levou o repositório maior do spike a 34 s; com filtro por palavra-chave antes das buscas e uma passada por arquivo no laço de repasse, ficou em 1,6 s (era 12,6 s). Nesse repositório a contagem subiu de 67 para 136 porque mockups em HTML da pasta de documentação passaram a ser lidos; o `SKILL.md` manda rodar na pasta da aplicação.
- **2026-12-25** — o código dos blocos das tasks 3, 4, 5 e 7 acima é o da primeira versão; o código final, depois da revisão, é o da pasta da skill (61 testes em Python e 6 em JavaScript). Não houve nova rodada do teste da skill depois das correções.
- **2026-12-25** — o fixture `direto/node_modules` virou `direto/vendor`: o `.gitignore` do repositório barra `node_modules/` e o arquivo não seria publicado. Há também o fixture novo `encadeado` (chamadas com `?.` e linha longa).
