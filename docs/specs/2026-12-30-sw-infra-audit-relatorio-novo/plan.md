# Plano de implementação — sw-infra-audit: relatório novo

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** trocar o relatório inteiro pelo visual aprovado, organizado por assunto, em HTML de rolagem e em PDF de folhas A4.

**Arquitetura:** `build_report.py` calcula os dados como hoje e entrega um contexto a `lib/partes.py`, que devolve as partes (pergunta, resposta, estado, blocos, fonte). `lib/pagina.py` escreve a mesma lista de dois modos: uma página com um menu, ou uma página de apoio em que `folhas.js` mede e distribui os blocos em folhas A4, e que o Chromium converte.

**Stack:** Python 3 só com biblioteca padrão; JavaScript puro, embutido; `pytest` em `tests/` da skill; Chromium sem janela, que já é o que gera o PDF hoje.

**Onde se trabalha:** a fonte da skill fica em `~/.claude/skills/sw-infra-audit/` (fora do git). Os caminhos abaixo são relativos a essa pasta, e cada comando roda a partir dela. O repositório só recebe na última task, por `make sync`; commit e push só com o sim do dono. Os blocos `diff` se aplicam com `patch -p1`.

**Regras da execução:** nunca ler nem criar o `keys.env` real. Nada de caminho do home nem nome real de servidor em teste, mensagem ou texto. Rodada real só na pasta temporária. Browser só sem janela.

**Linha de base:** 2669 testes passando. O código deste plano já rodou numa cópia temporária da skill, e os testes novos passaram nela. Os testes antigos **ainda não foram migrados**: na cópia, 92 falham, e as Tasks 9 a 11 tratam deles. Das Tasks 5 a 8, só os testes citados em cada task ficam verdes.

**O que a cópia mostrou e o spec não dizia:**
- **O limite de 21 folhas não é atingido na rodada grande de teste: ela dá 26, já com o corte máximo.** É o caso previsto na restrição 3: o limite cede, e o relatório avisa. Com dois servidores somados, dá 40. A conta por linhas foi recalibrada (20 linhas por folha) e estima os dois números.
- O Chromium sem janela mede com 800 px de largura, e as regras de celular entravam na medição. Ele passa a abrir com 1123 px, a largura da folha.
- Coluna que terminou na folha anterior some da continuação, e a que segue usa a largura toda.
- As perguntas sem resposta são agrupadas também pela pergunta, que era repetida em cada etiqueta.
- Problema que só aparece em contagem não tem bloco: o cartão dele leva à parte, não a um link morto.
- A menor ocupação medida é 25%, no limite do spec. O teste aceita 24%, porque mede o texto e não a caixa.

- Rodada sem cluster não tem a parte Segurança: a skill só confere isso em cluster, e o Registro diz.
- Medida fora da faixa (erro 5xx, conexões, backup, coleção com erro) deixa a parte em atenção, e o que não foi medido nunca sai como "está bem".

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| 1. Nada passa da folha | Task 8, `test_nada_passa_da_folha` |
| 2. Folha com ao menos 25% ocupado, exceto parte de uma folha só | Task 8, `test_nenhuma_folha_quase_vazia` |
| 3. No máximo 21 folhas, ou o limite cede com aviso; ferramentas na conta | Task 8, `test_pdf_tem_as_folhas_que_o_titulo_promete_e_apaga_a_pagina_de_apoio`; Task 11, testes de `test_limite_de_paginas.py` |
| 4. Nenhum `http` em `src`, `href` ou `url()` | Task 7, `test_pagina_nao_busca_nada_na_rede` |
| Nada do relatório antigo some sem motivo escrito | Task 2 grava o retrato; Task 7, `test_nada_some.py` |
| Marcação e segredo escritos pela IA não passam, no HTML e no PDF | Task 7, `test_partes.py` |
| 5. Sem rolagem lateral em 390, 1280 e 1920 px | Task 8, `test_sem_rolagem_lateral` |

**Risco primeiro:** a suposição que derruba o desenho é "um script distribui qualquer conteúdo em folhas sem perder nada". Ela é a Task 1.

---

### Task 1: distribuir o conteúdo em folhas (spike da suposição mais arriscada)

**Arquivos:**
- Criar: `assets/report-template/folhas.js`
- Teste: `tests/test_folhas_js.py`

**Depende de:** nada

**Contrato que esta task publica:** a página precisa ter `#origem` com `section.pt` (cada uma com `.pt-q`, `.pt-c` e `.pt-n`) e `#folhas`; o título final é `Auditoria de infraestrutura, N folhas`. Marcas: `data-divide`, `data-colunas`, `data-cabeca`, `data-inteiro`

**Deu certo se** a tabela de 120 linhas, o comando de 900 palavras e a coluna desigual saem inteiros, uma vez cada. **Se não**, a execução para e o spec volta para revisão.

- [x] **Step 1: escrever o teste que falha**

Crie `tests/test_folhas_js.py`:

````python
# tests/test_folhas_js.py
"""O distribuidor sozinho, com o pior conteúdo: tabela de 120 linhas, comando enorme e coluna desigual."""
import html
import re
import subprocess
from pathlib import Path

import pytest

import build_report as br

CHROME = br.find_chromium()
JS = Path(__file__).resolve().parents[1] / "assets" / "report-template" / "folhas.js"
ESTILO = """<style>body{margin:0;width:297mm;font:15px/1.5 sans-serif}.pt{width:297mm;height:210mm;overflow:hidden;display:grid;
grid-template-rows:auto auto minmax(0,1fr) auto}.pt-c{grid-row:3;min-height:0;overflow:hidden}.par{display:grid;
grid-template-columns:1fr 1fr}p{margin:0 0 8px}pre{white-space:pre-wrap;overflow-wrap:anywhere}</style>"""


@pytest.mark.skipif(not CHROME, reason="sem Chromium nesta máquina")
def test_conteudo_maior_que_a_folha_continua_na_seguinte_sem_perder_nada(tmp_path):
    linhas = "".join(f"<tr><td>linha{n}</td></tr>" for n in range(120))
    comando = " ".join(f"pedaco{n}" for n in range(900))
    longa = "".join(f"<p>esquerda{n}</p>" for n in range(40))
    pagina = (f'<!doctype html><meta charset="utf-8"><title>Auditoria incompleta</title>{ESTILO}<div id="origem">'
              f'<section class="pt" id="a"><header class="pt-f">A</header><dl class="pt-q"></dl><div class="pt-c">'
              f"<table><thead><tr><th>cabeca</th></tr></thead><tbody>{linhas}</tbody></table><pre>{comando}</pre>"
              f'<div class="par" data-divide data-colunas><div data-divide>{longa}</div><div data-divide><p>direita</p></div></div>'
              f'</div><footer><span class="pt-n"></span></footer></section></div><div id="folhas"></div>'
              f"<script>{JS.read_text(encoding='utf-8')}</script>")
    (tmp_path / "p.html").write_text(pagina, encoding="utf-8")

    dom = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--window-size=1123,794",
                          "--virtual-time-budget=20000", "--dump-dom", f"file://{tmp_path / 'p.html'}"],
                         capture_output=True, text=True, timeout=90).stdout

    folhas = html.unescape(dom[dom.index('id="folhas"'):dom.index("<script>")])
    total = folhas.count('class="pt folha')
    esperado = [f"linha{n}" for n in range(120)] + [f"pedaco{n}" for n in range(900)] + [f"esquerda{n}" for n in range(40)] + ["direita"]
    assert sorted(re.findall(r"\b(?:linha\d+|pedaco\d+|esquerda\d+|direita)\b", folhas)) == sorted(esperado)
    assert f"<title>Auditoria de infraestrutura, {total} folhas</title>" in dom and total > 3
    assert folhas.count("<th>cabeca</th>") > 1
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_folhas_js.py`
Esperado: FALHA com `FileNotFoundError` em `folhas.js`

- [x] **Step 3: escrever o distribuidor**

Crie `assets/report-template/folhas.js`:

````javascript
(async () => {
  // Distribui os blocos de cada parte em folhas A4. O título final é a prova de que terminou: quem gera
  // o PDF confere (build_report.py).
  const LIVRE_QUE_DIVIDE = 0.4, LIVRE_QUE_FORCA = 0.75, OCUPACAO_MINIMA = 0.25, FOLGA = 16;
  const DIVISIVEIS = "[data-divide],table,tbody,ul,ol", CABECA = "thead,colgroup,[data-cabeca]",
    TITULOS = "h2,h3,h4,h5,.bl-nivel,.bl-mini";
  let alturaUtil = 0;
  await Promise.all([...document.fonts].map(f => f.load()));
  const origem = document.getElementById("origem"), saida = document.getElementById("folhas");
  const e = n => n.nodeType === 1;
  const vazio = n => n.nodeType === 3 && !n.data.trim();
  const fundo = n => {
    if (e(n)) return n.getBoundingClientRect().bottom;
    const r = document.createRange(); r.selectNodeContents(n); return r.getBoundingClientRect().bottom;
  };
  const limite = c => c.getBoundingClientRect().bottom + 1;
  // Mede o conteúdo, não a caixa: coluna esticada pelo grid e margem de baixo não contam.
  function passa(no, base) {
    if (!e(no)) return !vazio(no) && fundo(no) > base - FOLGA;
    if (no.matches("svg,img")) return fundo(no) > base - FOLGA;
    return [...no.childNodes].some(f => passa(f, base));
  }
  const ocupado = c => c.lastElementChild
    ? (fundo(c.lastElementChild) - c.getBoundingClientRect().top) / c.clientHeight : 0;

  function partirTexto(no, base) {
    const r = document.createRange(); let a = 0, b = no.length;
    while (a < b) {
      const m = (a + b + 1) >> 1; r.setStart(no, 0); r.setEnd(no, m);
      if (r.getBoundingClientRect().bottom <= base - FOLGA) a = m; else b = m - 1;
    }
    const corte = Math.max(no.data.lastIndexOf(" ", a), no.data.lastIndexOf("\n", a - 1) + 1);
    return corte > 0 && no.data.slice(0, corte).trim() ? no.splitText(corte) : null;
  }

  // Tira de `no` o que passa de `base` e devolve num clone. null: nada ficaria, então nada mudou.
  function partir(no, base, forcar) {
    if (no.nodeType === 3) return forcar ? partirTexto(no, base) : null;
    if (no.matches("svg,img,thead") || !(forcar || no.matches(DIVISIVEIS))) return null;
    if (no.matches("[data-inteiro]") && no.offsetHeight < alturaUtil) return null;
    if (no.matches("p,pre,li,tr") && no.offsetHeight < alturaUtil / 2) return null;
    const resto = no.cloneNode(false); resto.removeAttribute("id");
    const filhos = [...no.childNodes].filter(f => !vazio(f));
    if (no.matches("[data-colunas],tr")) {
      const partes = filhos.map(f => passa(f, base) ? partir(f, base, true) : f.cloneNode(false));
      if (filhos.every((f, i) => !partes[i])) return null;
      filhos.forEach((f, i) => {
        if (!partes[i]) { partes[i] = f.cloneNode(false); partes[i].append(...f.childNodes); }
        partes[i].removeAttribute("id");
      });
      resto.append(...partes);
      return resto;
    }
    let i = filhos.findIndex(f => passa(f, base));
    if (i < 0) return null;
    const r = partir(filhos[i], base, forcar);
    while (!r && i > 0 && e(filhos[i - 1]) && filhos[i - 1].matches(TITULOS)) i--;
    const antes = filhos.slice(0, i), cabecas = antes.filter(f => e(f) && f.matches(CABECA));
    if (!r && antes.length === cabecas.length) return null;
    resto.append(...cabecas.map(c => c.cloneNode(true)), ...(r ? [r] : []), ...filhos.slice(r ? i + 1 : i));
    return resto;
  }

  function folha(parte, continua) {
    const f = parte.cloneNode(false); f.classList.add("folha");
    if (continua) { f.removeAttribute("id"); f.classList.add("continua"); }
    for (const p of parte.children) f.append(p.cloneNode(!p.matches(".pt-c") && !(continua && p.matches(".pt-q"))));
    saida.append(f); return f.querySelector(".pt-c");
  }

  function distribuir(parte) {
    const folhas = [folha(parte, false)], fila = [...parte.querySelector(".pt-c").children];
    while (fila.length) {
      let c = folhas.at(-1); const b = fila.shift(), livre = 1 - ocupado(c), nova = !c.children.length;
      alturaUtil = c.clientHeight;
      c.append(b);
      if (!passa(b, limite(c))) continue;
      const resto = nova || livre > LIVRE_QUE_DIVIDE
        ? partir(b, limite(c), nova || livre > LIVRE_QUE_FORCA) : null;
      if (resto) fila.unshift(resto);
      else if (nova) throw new Error("bloco maior que a folha: " + b.className);
      else { b.remove(); fila.unshift(b); }
      if (fila.length) folhas.push(folha(parte, true));
    }
    const [penultima, ultima] = [folhas.at(-2), folhas.at(-1)];
    while (penultima && ocupado(ultima) < OCUPACAO_MINIMA) {
      const b = penultima.lastElementChild;
      if (penultima.children.length > 1 && b.offsetHeight / ultima.clientHeight < 1 - ocupado(ultima)) { ultima.prepend(b); continue; }
      const t = penultima.getBoundingClientRect(), r = partir(b, t.top + t.height * 0.6, true);
      if (r) ultima.prepend(r);
      break;
    }
  }

  [...origem.children].forEach(distribuir);
  origem.remove();
  const total = saida.children.length;
  [...saida.children].forEach((f, i) => { f.querySelector(".pt-n").textContent = `${i + 1} de ${total}`; });
  document.title = `Auditoria de infraestrutura, ${total} folhas`;
})().catch(e => { document.title = "Auditoria incompleta: " + e.message; });
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_folhas_js.py`
Esperado: 1 passed

---

### Task 2: a parte de cada regra e a urgência de cada ação

**Arquivos:**
- Alterar: `scripts/lib/regras.py`
- Alterar: `scripts/lib/capa.py`
- Criar: `scripts/lib/urgencia.py`
- Criar: `tests/fixtures/golden/relatorio_host.body.html`
- Teste: `tests/test_urgencia.py`

**Depende de:** nada

**Contrato que esta task publica:** `regras.PARTE_DA_REGRA: {regra: parte}`; `urgencia.urgencia(item) -> str`; `urgencia.conferir_recomendacoes(lista)`, que levanta `ValueError`; `urgencia.acoes(recomendacoes, achados, visiveis, ferramentas=()) -> [ação]`, em que a ação tem `urgencia`, `da_ia`, `parte`, `assunto` e `ancora`

- [x] **Step 1: gravar o retrato do relatório atual, antes de mudar qualquer código**

O teste "nada some" (Task 7) compara com ele. Já existem os retratos `relatorio_grande` e `relatorio_docker`; falta o da rodada com servidores. Rode uma vez só, com o código ainda na 0.24.0, e **não regrave depois**:

````bash
python3 - <<'PY'
import re, sys
sys.path[:0] = ["scripts", "."]
import build_report as br
from tests.fixtures.relatorio_host import relatorio_com_hosts
corpo = re.search(r"<body.*?</body>", br.render_html_v3(relatorio_com_hosts()), re.S).group(0)
open("tests/fixtures/golden/relatorio_host.body.html", "w", encoding="utf-8").write(re.sub(r"<style>.*?</style>", "", corpo, flags=re.S))
PY
grep -c "banco-01" tests/fixtures/golden/relatorio_host.body.html
````

Esperado: um número maior que zero.

- [x] **Step 2: escrever o teste que falha**

Crie `tests/test_urgencia.py`:

````python
# tests/test_urgencia.py
"""O que fazer primeiro: a IA diz a urgência; calada, vale a gravidade. Nenhuma ação some."""
import pytest

from lib.regras import PARTE_DA_REGRA, REGRAS
from lib.urgencia import acoes, conferir_recomendacoes, urgencia


def achado(regra, severidade):
    return {"regra": regra, "severidade": severidade, "objeto": "x", "alvo": "c"}


def test_toda_regra_tem_parte():
    assert set(REGRAS) - set(PARTE_DA_REGRA) == set()


@pytest.mark.parametrize("item, esperada", [
    ({"urgencia": "depois", "impacto": "alto"}, "depois"),
    ({"impacto": "crítico"}, "agora"), ({"impacto": "Alto"}, "agora"),
    ({"impacto": "médio"}, "semana"), ({"impacto": "baixo"}, "depois"), ({}, "semana")])
def test_urgencia_da_ia_vence_e_a_gravidade_e_a_reserva(item, esperada):
    assert urgencia(item) == esperada


def test_problema_coberto_por_recomendacao_nao_vira_segunda_acao():
    lista = acoes([{"regra": "fila_sem_consumidor", "titulo": "Ligar o consumidor", "impacto": "alto"}],
                  [achado("fila_sem_consumidor", "high"), achado("SEC_USER_ROOT", "medium")],
                  {"fila_sem_consumidor", "SEC_USER_ROOT"})

    assert [(a["regra"], a["da_ia"], a["parte"]) for a in lista] == [
        ("fila_sem_consumidor", True, "dados"), ("SEC_USER_ROOT", False, "seguranca")]


@pytest.mark.parametrize("recomendacao, visiveis", [
    ({"titulo": "Trocar a senha"}, {"SEC_USER_ROOT"}), ({"titulo": "Fixar a versão", "regra": "SEC_IMAGE_UNPINNED"}, set())])
def test_recomendacao_sem_problema_a_vista_explica_no_proprio_cartao(recomendacao, visiveis):
    assert acoes([recomendacao], [], visiveis)[0]["parte"] is None


def test_recomendacao_de_ferramenta_conta_para_a_parte_ferramentas():
    assert acoes([{"titulo": "Ligar o alerta", "alvo": "grafana"}], [], set(), {"grafana"})[0]["assunto"] == "ferramentas"


@pytest.mark.parametrize("campo", [{"urgencia": "s3gr3do-plantado"}, {"conferir": ["s3gr3do-plantado"]}])
def test_campo_invalido_para_o_relatorio_sem_repetir_o_conteudo(campo):
    with pytest.raises(ValueError) as erro:
        conferir_recomendacoes([{"titulo": "ok"}, {"titulo": "x", **campo}])

    assert "item 2" in str(erro.value) and "s3gr3do" not in str(erro.value)
````

- [x] **Step 3: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_urgencia.py`
Esperado: FALHA na importação de `PARTE_DA_REGRA`

- [x] **Step 4: escrever o mapa e a urgência**

Aplique em `scripts/lib/regras.py`:

````diff
--- a/scripts/lib/regras.py
+++ b/scripts/lib/regras.py
@@ -58,4 +58,19 @@
 
 
+# Em que parte do relatório o problema é explicado. Lista fechada, sem padrão: regra nova sem parte
+# quebra o teste, em vez de cair calada num assunto qualquer.
+PARTE_DA_REGRA = {regra: parte for parte, regras in {
+    "seguranca": ("SEC_PRIVILEGED", "SEC_DOCKER_SOCK", "SEC_DOCKER_SOCK_EXPECTED", "SEC_PORT_EXPOSED",
+                  "SEC_IMAGE_UNPINNED", "SEC_USER_ROOT", "SEC_BIND_ALL_INTERFACES"),
+    "dados": ("fila_sem_consumidor", "backup_atrasado", "conexoes_no_limite"),
+    "maquinas": ("disco_quase_cheio", "memoria_sem_folga", "OPS_NODE_DOWN", "OPS_NODE_DRAIN", "OPS_ENGINE_DRIFT",
+                 "OPS_DAEMON_UNREACHABLE", "OPS_TLS_EXPIRED", "OPS_TLS_EXPIRING", "servico_reiniciando",
+                 "servico_declarado_ausente"),
+    "sites": ("sem_tls", "certificado_vencendo", "http_fora_do_ar", "http_resposta_de_erro"),
+    "sistemas": ("OPS_SERVICE_STOPPED", "OPS_REPLICAS_DEGRADED", "OPS_TASK_FAILING", "OPS_NO_HEALTHCHECK",
+                 "OPS_NO_LIMITS", "OPS_JOB_COMPLETED"),
+}.items() for regra in regras}
+
+
 def severidade(regra, padrao="info"):
     return REGRAS.get(regra, {}).get("severidade_padrao", padrao)
````

Crie `scripts/lib/urgencia.py`:

````python
"""A urgência de cada ação: agora, esta semana ou quando der.

Quem diz é a IA, que conhece a rodada; calada, vale a gravidade. Não mexe na nota nem na gravidade.
"""
from lib.capa import _problemas_prioritarios
from lib.regras import PARTE_DA_REGRA

URGENCIAS = ("agora", "semana", "depois")
DO_IMPACTO = {"crítico": "agora", "critico": "agora", "alto": "agora", "baixo": "depois"}


def urgencia(item):
    return item.get("urgencia") or DO_IMPACTO.get(str(item.get("impacto") or "").strip().lower(), "semana")


def conferir_recomendacoes(recomendacoes):
    """A mensagem diz a posição do item, e nunca o texto: ele pode ter credencial."""
    for n, r in enumerate(recomendacoes or [], 1):
        if not isinstance(r, dict):
            raise ValueError(f"recomendacoes: o item {n} não é um objeto")
        if r.get("urgencia") is not None and r["urgencia"] not in URGENCIAS:
            raise ValueError(f"recomendacoes: `urgencia` do item {n} precisa ser {', '.join(URGENCIAS)}")
        if r.get("conferir") is not None and not isinstance(r["conferir"], str):
            raise ValueError(f"recomendacoes: `conferir` do item {n} precisa ser texto")


def acoes(recomendacoes, achados, visiveis, ferramentas=()):
    """Uma ação por recomendação e uma por problema que nenhuma recomendação cobre.

    `parte` é onde o motivo está explicado; None quer dizer que o próprio cartão explica: a regra não
    está à vista (só em contagem, aceita, esperada ou ausente) ou a recomendação não tem regra.
    """
    lista = [dict(r, urgencia=urgencia(r), da_ia=True, ancora=f'regra-{r.get("regra")}',
                  parte=PARTE_DA_REGRA.get(r.get("regra")) if r.get("regra") in visiveis else None,
                  assunto=PARTE_DA_REGRA.get(r.get("regra")) or ("ferramentas" if r.get("alvo") in ferramentas else None))
             for r in recomendacoes]
    for p in _problemas_prioritarios(achados, {r.get("regra") for r in recomendacoes}):
        parte = PARTE_DA_REGRA.get(p["regra"], "sistemas")
        # o problema mostrado só em contagem não tem bloco próprio: o link vai para a parte
        ancora = f'regra-{p["regra"]}' if p["regra"] in visiveis else parte
        lista.append(dict(p, urgencia=urgencia(p), da_ia=False, parte=parte, assunto=parte, ancora=ancora))
    return lista
````

Em `scripts/lib/capa.py`, na lista que `_problemas_prioritarios` devolve, troque:

````python
             "porque": _por_que_importa(regra, len(grupos[regra])), "alvo": _quem_age(regra)} for regra in ordem]
````

por:

````python
             "porque": _por_que_importa(regra, len(grupos[regra])), "alvo": _quem_age(regra), "regra": regra}
            for regra in ordem]
````

- [x] **Step 5: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_urgencia.py tests/test_capa_da_rodada_sem_agente.py`
Esperado: tudo passa

---

### Task 3: a frase grande, o estado e os termos

**Arquivos:**
- Criar: `scripts/lib/frases.py`
- Criar: `scripts/lib/termos.py`
- Teste: `tests/test_frases.py`

**Depende de:** nada

**Contrato que esta task publica:** `frases.<parte>(...) -> str`, uma por parte; `frases.estado(urgencias, fora=False, alerta=False, medida=True) -> "agir"|"atencao"|"ok"|"sem_medida"`; `frases.ESTADOS`; `termos.explicar(parte, corpo) -> [(termo, frase)]`

- [x] **Step 1: escrever o teste que falha**

Crie `tests/test_frases.py`:

````python
# tests/test_frases.py
"""A frase grande sai dos dados: singular, plural e o caso sem medida."""
import pytest

from lib import frases


@pytest.mark.parametrize("obtida, esperada", [
    (frases.inicio(None, 3), "Sem nota nesta rodada."),
    (frases.inicio({"base": 5, "online": 5}, 1), "Tudo no ar, com uma coisa para fazer agora."),
    (frases.inicio({"base": 5, "online": 3}, 0), "2 serviços fora do ar."),
    (frases.inicio({"base": 5, "online": 4, "limites": {"parciais": 1}}, 0), "Quase tudo no ar."),
    (frases.inicio({"base": 5, "online": 5, "com_alerta": 2}, 0), "Tudo no ar, com alertas para acompanhar."),
    (frases.fazer(0, 0), "Nada a fazer nesta rodada."),
    (frases.fazer(0, 4), "Nada urgente. O resto pode esperar."),
    (frases.fazer(1, 0), "Uma coisa agora."),
    (frases.fazer(12, 4), "12 coisas agora. O resto pode esperar."),
    (frases.sistemas({}), "Nenhum sistema foi medido."),
    (frases.sistemas({"ok": 4}), "Sim. Todos no ar."),
    (frases.sistemas({"ok": 4, "warn": 1}), "Quase tudo. 1 sistema pede atenção."),
    (frases.sistemas({"crit": 2}), "2 sistemas estão fora do ar."),
    (frases.maquinas([{"nome": "a"}]), "O uso das máquinas não foi medido."),
    (frases.maquinas([{"nome": "a", "cpu": 20}]), "Nenhuma. Todas têm folga."),
    (frases.maquinas([{"nome": "a", "disco": 93}, {"nome": "b", "cpu": 10}]), "Uma: a, em 93% do disco."),
    (frases.maquinas([{"nome": "a", "disco": 86}, {"nome": "b", "memoria": 91}]), "Duas. A pior é b, em 91% da memória."),
    (frases.sites(None, 0, 0), "Os acessos não foram medidos."),
    (frases.sites(99, 0, 1), "1 endereço está fora do ar."),
    (frases.sites(99, 2, 0), "2 certificados vencem em breve."),
    (frases.dados(1, 2, 9, 0), "1 fila está parada."),
    (frases.dados(0, 0, 9, 0), "As filas estão andando."),
    (frases.cair([], True), "Nenhum ponto único de falha apontado."),
    (frases.seguranca(1, 3, True), "1 falha grave para corrigir agora."),
    (frases.seguranca(0, 1, True), "Nada grave. 1 cuidado a tomar."),
    (frases.seguranca(0, 0, True), "Nenhuma falha encontrada."),
    (frases.ferramentas(0, 0), "Nenhuma ferramenta respondeu."),
    (frases.registro(4, 1), "1 risco aceito venceu."),
])
def test_frase(obtida, esperada):
    assert obtida == esperada


@pytest.mark.parametrize("argumentos, esperado", [
    (({"agora", "depois"},), "agir"), ((set(), True), "agir"), (({"depois"},), "atencao"),
    ((set(), False, True), "atencao"), ((set(),), "ok"), ((set(), False, False, False), "sem_medida")])
def test_estado_vale_o_primeiro_que_casar(argumentos, esperado):
    assert frases.estado(*argumentos) == esperado
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_frases.py`
Esperado: FALHA na importação de `frases`

- [x] **Step 3: escrever as frases e os termos**

Crie `scripts/lib/frases.py`:

````python
"""A frase grande e o estado de cada parte, escritos pelos dados: nunca contradizem o número ao lado."""
from lib.html_comum import inteiro, percentual, plural

EXTENSO = ("nenhuma", "uma", "duas", "três", "quatro", "cinco", "seis", "sete", "oito", "nove", "dez")
ESTADOS = {"agir": "Agir agora", "atencao": "Atenção", "ok": "Tudo certo", "sem_medida": "Não medido"}
USO_ALTO = 85


def extenso(n):
    return EXTENSO[n] if n < len(EXTENSO) else inteiro(n)


def estado(urgencias, fora=False, alerta=False, medida=True):
    """Vale a primeira que casar. `urgencias` são as das ações da parte."""
    if fora or "agora" in urgencias:
        return "agir"
    if alerta or urgencias:
        return "atencao"
    return "ok" if medida else "sem_medida"


def inicio(nota, agora):
    if not nota:
        return "Sem nota nesta rodada."
    parciais = (nota.get("limites") or {}).get("parciais", 0)
    fora = nota["base"] - nota["online"] - parciais
    if fora:
        comeco = plural(fora, "serviço fora do ar", "serviços fora do ar")
    elif parciais:
        comeco = "Quase tudo no ar"
    else:
        comeco = "Tudo no ar"
    if agora:
        return f"{comeco}, com {extenso(agora)} {'coisa' if agora == 1 else 'coisas'} para fazer agora."
    return f"{comeco}, com alertas para acompanhar." if nota.get("com_alerta") else f"{comeco}."


def fazer(agora, resto):
    if not agora and not resto:
        return "Nada a fazer nesta rodada."
    if not agora:
        return "Nada urgente. O resto pode esperar."
    comeco = f"{extenso(agora).capitalize()} {'coisa' if agora == 1 else 'coisas'} agora."
    return f"{comeco} O resto pode esperar." if resto else comeco


def sistemas(conta):
    if not sum(conta.values()):
        return "Nenhum sistema foi medido."
    if conta.get("crit"):
        return f"{plural(conta['crit'], 'sistema está', 'sistemas estão')} fora do ar."
    if conta.get("warn"):
        return f"Quase tudo. {plural(conta['warn'], 'sistema pede', 'sistemas pedem')} atenção."
    return "Sim. Todos no ar."


def maquinas(itens):
    medidas = [(i.get(campo), rotulo, i.get("nome")) for i in itens
               for campo, rotulo in (("memoria", "da memória"), ("disco", "do disco"), ("cpu", "da CPU"))
               if i.get(campo) is not None]
    if not medidas:
        return "O uso das máquinas não foi medido."
    cheias = {nome for uso, _, nome in medidas if uso >= USO_ALTO}
    uso, rotulo, nome = max(medidas, key=lambda m: m[0])
    if len(cheias) == 1:
        return f"Uma: {nome}, em {percentual(uso)} {rotulo}."
    if cheias:
        return f"{extenso(len(cheias)).capitalize()}. A pior é {nome}, em {percentual(uso)} {rotulo}."
    return "Nenhuma. Todas têm folga."


def sites(certo, vencendo, fora, urls=0):
    if fora:
        return f"{plural(fora, 'endereço está', 'endereços estão')} fora do ar."
    if vencendo:
        return f"{plural(vencendo, 'certificado vence', 'certificados vencem')} em breve."
    if certo is not None:
        return f"{percentual(certo)} dos acessos dão certo."
    return f"{plural(urls, 'URL medida', 'URLs medidas')}." if urls else "Os acessos não foram medidos."


def dados(paradas, fora_do_limite, filas, servicos):
    if paradas:
        return f"{plural(paradas, 'fila está parada', 'filas estão paradas')}."
    if fora_do_limite:
        return f"{plural(fora_do_limite, 'medida fora do limite', 'medidas fora do limite')}."
    if filas:
        return "As filas estão andando."
    return (f"{plural(servicos, 'serviço de dados medido', 'serviços de dados medidos')}." if servicos
            else "Filas e bancos não foram medidos.")


def cair(itens, mediu):
    if not mediu:
        return "Os pontos de falha não foram medidos."
    return (f"{plural(len(itens), 'ponto derruba', 'pontos derrubam')} mais de uma coisa." if itens
            else "Nenhum ponto único de falha apontado.")


def seguranca(graves, outros, mediu):
    if not mediu:
        return "A segurança não foi medida."
    if graves:
        return f"{plural(graves, 'falha grave', 'falhas graves')} para corrigir agora."
    return f"Nada grave. {plural(outros, 'cuidado', 'cuidados')} a tomar." if outros else "Nenhuma falha encontrada."


def ferramentas(ajustes, lidas):
    if not lidas:
        return "Nenhuma ferramenta respondeu."
    return f"{plural(ajustes, 'ajuste sugerido', 'ajustes sugeridos')}." if ajustes else "Nada a ajustar."


def registro(aceites, vencidos):
    if vencidos:
        return f"{plural(vencidos, 'risco aceito venceu', 'riscos aceitos venceram')}."
    return f"{plural(aceites, 'risco aceito', 'riscos aceitos')} por você." if aceites else "Nenhum risco aceito."
````

Crie `scripts/lib/termos.py`:

````python
"""A faixa "O que é": o que a parte mostra e até 3 termos, só os que aparecem nela."""
import html
import re

O_QUE_E = {
    "inicio": "Um retrato da infraestrutura no momento da auditoria.",
    "fazer": "As correções que a auditoria sugere, por urgência.",
    "sistemas": "Cada quadro é um programa seu: site, API ou ferramenta.",
    "maquinas": "Os servidores onde tudo roda.",
    "sites": "Os endereços que as pessoas acessam e o que aconteceu com cada acesso.",
    "dados": "Onde as tarefas esperam e onde os dados ficam guardados.",
    "cair": "O que para de funcionar se uma peça cair.",
    "seguranca": "Configurações que facilitam uma invasão ou aumentam o estrago dela.",
    "ferramentas": "O que foi visto nas ferramentas que você citou. Não entra na nota.",
    "registro": "Os riscos que você aceitou e o que a auditoria não conseguiu ver.",
}
TERMOS = {
    "fazer": (("Agora", r"\bAgora\b", "Causa falha hoje."), ("Esta semana", r"Esta semana", "Pode virar falha."),
              ("Quando der", r"Quando der", "É prevenção.")),
    "sistemas": (("Réplica", r"réplica", "Cópia do programa que assume se a outra parar."),
                 ("Healthcheck", r"healthcheck", "Teste automático que diz se o programa responde."),
                 ("Tarefa", r"\btarefas?\b", "Cada execução do programa no servidor.")),
    "maquinas": (("CPU", r"\bCPU\b", "Quanto o processador está trabalhando."),
                 ("Memória", r"memória", "Espaço de trabalho. Cheia, os programas param."),
                 ("Disco", r"\bdisco\b", "Espaço dos arquivos. Cheio, nada mais é gravado.")),
    "sites": (("Erro 5xx", r"5xx", "Falha do lado do servidor."),
              ("Certificado", r"certificado", "Prova que o endereço é seguro. Vencido, o navegador bloqueia."),
              ("Tempo de resposta", r"tempo de resposta", "Quanto a pessoa espera.")),
    "dados": (("Fila", r"\bfilas?\b", "Tarefas esperando a vez."),
              ("Consumidor", r"consumidor", "O programa que esvazia a fila."),
              ("Binlog", r"binlog", "Diário de mudanças do banco."),
              ("Cache", r"\bcache\b", "Cópia rápida do que é muito pedido.")),
    "cair": (("Ponto único de falha", r"\w", "Peça sem reserva."),),
    "seguranca": (("Container", r"container", "A caixa onde cada programa roda isolado."),
                  ("Root", r"\broot\b", "Usuário com poder total."),
                  ("Imagem", r"\bimage[mn]", "O pacote de onde o programa é iniciado."),
                  ("Porta", r"\bportas?\b", "Entrada de rede do servidor.")),
    "ferramentas": (("Leitura", r"leitura", "A consulta de onde a observação saiu."),),
    "registro": (("Risco aceito", r"risco", "Problema conhecido que você decidiu manter por um prazo."),
                 ("Não medido", r"não medid|sem resposta|sem pergunta", "Faltou o dado. Não quer dizer que está bem.")),
}


def explicar(parte, corpo):
    texto = html.unescape(re.sub(r"<[^>]+>", " ", corpo))
    achados = [(nome, frase) for nome, padrao, frase in TERMOS.get(parte, ()) if re.search(padrao, texto, re.I)]
    return [("O que é", O_QUE_E[parte])] + achados[:3]
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_frases.py`
Esperado: tudo passa

---

### Task 4: o modelo da página, o menu e a casca

**Arquivos:**
- Alterar: `assets/report-template/template_v3.html`
- Criar: `assets/report-template/menu.js`
- Criar: `scripts/lib/pagina.py`

**Depende de:** Task 1, Task 3

**Contrato que esta task publica:** `pagina.corpo_da_pagina(partes, data, folhas) -> str`; `pagina.selo(estado) -> str`. O modelo passa a ter `%%TITLE%%`, `%%FONTES%%`, `%%MODO%%` e `%%CORPO%%`

O modelo antigo já usava a classe `.pt`, com `.pt span{display:block}`, que quebraria a página toda. O diff remove essas duas linhas e todas as regras de impressão que forçavam folha nova.

- [x] **Step 1: trocar o estilo do modelo**

Aplique em `assets/report-template/template_v3.html`:

````diff
--- a/assets/report-template/template_v3.html
+++ b/assets/report-template/template_v3.html
@@ -25,5 +25,5 @@
  --g-trk:color-mix(in srgb,#22659e 13%,#ffffff);}
 @media screen and (prefers-color-scheme: dark){
-  :root{--papel:#111113;--campo:#1a1a1d;--tinta:#f3f3f4;--tinta2:#c2c3c7;--fraco:#8f9096;
+  :root:not(:has(.folhas)){--papel:#111113;--campo:#1a1a1d;--tinta:#f3f3f4;--tinta2:#c2c3c7;--fraco:#8f9096;
    --fio:#2c2c31;--linha:#242428;--acc:#7fb6e0;--crit:#ff7d88;--ok:#56d99a;--warn:#f5c451;
    --accs:color-mix(in srgb, var(--acc) 20%, var(--campo));
@@ -403,5 +403,4 @@
    troco e esse, e vale porque ninguem le tabela de 6 colunas em 741px.
    ======================================================================= */
-@page{size:A4 landscape;margin:10mm 7mm}
 .wrap{max-width:1070px;margin:0 auto;background:var(--campo);
  box-shadow:0 1px 3px rgba(0,0,0,.07),0 12px 34px -20px rgba(0,0,0,.28)}
@@ -440,18 +439,5 @@
    IMPRESSAO. Sem isso o PDF corta cartao no meio e separa titulo do corpo.
    ======================================================================= */
-@media print{
-  .wrap{max-width:none;box-shadow:none}
-  .capa,section.sec,.faixa,.idx,.fora{padding-left:0;padding-right:0}
-  .faixa{padding-left:14px}
-  .sub2{margin-left:0;margin-right:0;padding-left:14px;padding-right:14px}
-  .sub2,.fxh,.sh,.grh,.pt{break-after:avoid;page-break-after:avoid}
-  .faixa{break-before:page;page-break-before:always}
-  .faixa:first-of-type{break-before:auto;page-break-before:auto}
-  .achado,.fix{break-inside:auto}
-  .fix ol.rb>li{break-inside:avoid;page-break-inside:avoid}
-}
 /* --- aviso de projeto: estes paineis nao sao medida desta rodada --- */
-.pt{font:600 15px/1.3 var(--sans);letter-spacing:-.01em;margin-bottom:var(--s4)}
-.pt span{display:block;font:400 12.6px/1.4 var(--sans);color:var(--fraco);margin-top:4px}
 .un{margin-top:12px;font:400 12px/1 var(--mono);color:var(--fraco)}
 .rk{display:grid;grid-template-columns:20px minmax(0,auto) minmax(90px,1fr) 66px;gap:14px;
@@ -1171,56 +1157,4 @@
 }
 /* a capa inteira cabe na primeira folha A4 paisagem, sem empurrar o "não medido" para a seguinte */
-@media print{
-  .bl-capa{margin-bottom:6px;zoom:.84}
-  .bl-aviso,.bl-fora{margin-bottom:4px}
-  .bl-parte{padding:20px 24px;margin-bottom:10px}
-  /* grade de dois paineis nao fragmenta bem: a coluna curta deixava o lado vazio por uma folha */
-  .bl-par{display:block;margin-bottom:0}
-  .bl-par>.bl-pn{margin-bottom:14px}
-  /* a linha unica da grade so cabia inteira; em bloco o cartao quebra entre o texto e o comando */
-  .rec{display:block;position:relative;padding-left:calc(var(--s4) + 56px);padding-right:calc(var(--s4) + 72px)}
-  .rec>.o{position:absolute;left:var(--s4);top:var(--s3)}
-  .rec>.quando{position:absolute;right:var(--s4);top:var(--s3)}
-  /* painel que cabe numa folha não se parte; quem passa disso fragmenta sozinho */
-  .bl-pn{break-inside:avoid}
-  .fx,.inf,.svc,.srv-h,.mt,.qd-r{break-inside:avoid}
-  .srv{padding:var(--s3) var(--s4)}
-  /* painel alto não pula de página inteiro: o `.bl-pn{break-inside:avoid}` deixava folha quase vazia */
-  .bl-pn:has(.srv),.bl-pn:has(.qd),.bl-pn:has(.bl-db .mt),.bl-db:has(.mt){break-inside:auto}
-  .bl-tb th{height:26px;padding:3px 8px}
-  .bl-tb td{height:29px;padding:4px 8px;line-height:1.25}
-  .bl-sp{min-height:44px;padding:5px 16px}
-  .bl-rk{min-height:36px;padding:4px 16px}
-  /* coluna flutuante partia com o outro lado vazio: empilha, texto e afetados em duas colunas */
-  .bl-pgrid{display:block}
-  .bl-pgrid>:first-child,.bl-pgrid>:last-child{columns:2;column-gap:28px}
-  .bl-pgrid>:last-child{margin-top:12px;padding-top:12px;border-top:1px solid var(--fio)}
-  .bl-pgrid pre,.bl-pgrid .rk,.bl-pgrid .nomes{break-inside:avoid}
-  .bl-pgrid .rk{grid-template-columns:20px minmax(0,1fr) auto auto;gap:8px;padding:3px 0;break-after:avoid}
-  .bl-pgrid .rk .tr{width:70px}
-  .bl-pgrid .rk .tr:empty,.bl-pgrid .rk .vl:empty{display:none}
-  .bl-pgrid p.un{margin:0 0 6px;font-size:11.8px;line-height:1.3;break-before:avoid}
-  /* a parte começa em folha nova, e cada problema também: título não fica sozinho no rodapé */
-  #problemas,#registro{break-before:page}
-  .bl-prob{break-before:page}
-  .bl-prob:first-of-type{break-before:auto}
-  /* oito filas numa folha só, e o bloco de máquinas divide a folha com a saúde */
-  .bl-q{grid-template-columns:330px minmax(0,1fr) 120px;padding:6px 16px;gap:18px}
-  .bl-qn b{display:inline;margin:0 0 0 6px;font-size:13.5px}
-  .bl-qn span:last-child{display:block}
-  .bl-maq{padding:8px 12px 9px}
-  .bl-parte{padding-top:12px;padding-bottom:12px}
-  .bl-hero{padding:20px 28px;gap:26px}
-  .bl-hero h1{font-size:27px}
-  .bl-met{padding:9px 16px 7px}
-  .bl-spark{height:20px}
-  .bl-corpo{gap:30px;padding:14px 28px 4px}
-  .bl-prio li{padding:4px 0}
-  .bl-hero .bl-porque{margin-top:-12px}
-  .bl-mudou li{padding:4px 0}
-  aside>.bl-tit:not(:first-child){margin-top:12px}
-  .bl-naoviu{margin:4px 28px 12px;padding-top:8px}
-}
-
 @media screen and (max-width:760px){
   .bl-par,.bl-maqs,.bl-site,.bl-pgrid,.bl-bal,.bl-urls,.bl-url-par{grid-template-columns:minmax(0,1fr)}
@@ -1248,15 +1182,93 @@
   .bl-rk .bl-bar{display:none}
 }
+
+/* =======================================================================
+   CASCA (prefixo pt- e rl-): menu, faixa, "O que é", quadros e pares problema → solução.
+   As cores de fundo com texto branco são iguais no claro e no escuro.
+   ======================================================================= */
+:root{--rl-ok:#176b45;--rl-atencao:#8a5806;--rl-agir:#a52734;--rl-sem:#55565d;--rl-capa:#232329;--rl-azul:#2a5f86;--rl-barra:#2a6fa8}
+body{margin:0;font:400 15px/1.5 var(--sans);color:var(--tinta)}
+.rl-oculto{position:absolute;width:1px;height:1px;overflow:hidden;clip-path:inset(50%)}
+nav{background:#17171a;color:#c9cad0;padding:26px 12px;display:flex;flex-direction:column;gap:3px}
+nav p{padding:0 10px 18px;margin:0;font-size:12.5px}nav p b{display:block;font:700 21px/1.2 var(--disp);color:#f3f3f4}
+nav a{display:flex;align-items:center;gap:10px;padding:9px 10px;border-radius:9px;color:inherit;text-decoration:none;font:500 14px/1.25 var(--sans)}
+nav a:focus-visible,.pt a:focus-visible{outline:2px solid #6fb0e2;outline-offset:2px}
+nav a[aria-current]{background:#f3f3f4;color:#17171a;font-weight:700}nav a>.ic{width:18px;height:18px;flex:none}
+.rl-selo{flex:none;display:grid;place-items:center;width:18px;height:18px;border-radius:6px;color:#fff;margin-left:auto}.rl-selo .ic{width:12px;height:12px}
+.rl-s-ok{background:#2b8f5e}.rl-s-atencao{background:#b9781a}.rl-s-agir{background:#c93445}.rl-s-sem_medida{background:#75767d}
+.pt{min-width:0}.pt h2,.pt h3,.pt h4{margin:0;text-wrap:balance}
+.pt-f{color:#fff;border-radius:18px;display:grid;grid-template-columns:minmax(0,1.5fr) minmax(0,1fr);gap:12px 30px;align-items:center;padding:24px 28px}
+.pt-f:has(.bl-nota){grid-template-columns:auto minmax(0,1.4fr) minmax(0,1.1fr)}
+.pt-f .pt-p{margin:0;font-weight:600;font-size:15.5px}.pt-f h2{font:700 33px/1.06 var(--disp);letter-spacing:-.022em;margin-top:5px;color:#fff}
+.pt-a,.pt-a p{font-size:14.5px;line-height:1.45;margin:0;color:#fff}.pt-a .pt-e{display:flex;align-items:center;gap:8px;font-weight:700;margin-bottom:6px}.pt-e .rl-selo{margin:0}.pt-a .bl-hm{color:#ffffffc9;font-size:12.5px;margin-top:6px}
+.rl-e-ok{background:var(--rl-ok)}.rl-e-atencao{background:var(--rl-atencao)}.rl-e-agir{background:var(--rl-agir)}.rl-e-sem_medida{background:var(--rl-sem)}#inicio .pt-f{background:var(--rl-capa)}
+.pt-f .bl-nota{width:120px;height:120px}
+.pt-q{margin:0;display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);background:color-mix(in srgb,var(--rl-barra) 9%,var(--campo));border-radius:14px;padding:12px 4px}
+.pt-q div{padding:0 16px}.pt-q div+div{border-left:1px solid color-mix(in srgb,var(--rl-barra) 26%,var(--campo))}.pt-q dt{font-weight:700;font-size:13.5px}.pt-q dd{margin:2px 0 0;font-size:13px;line-height:1.4;color:var(--tinta2)}
+.pt-c>*{margin:0 0 14px}.pt footer{display:flex;justify-content:space-between;gap:16px;font-size:12px;color:var(--fraco)}
+.rl-cx,.pt-c .bl-pn{background:var(--campo);border:0;border-radius:16px}.rl-cx{padding:20px 22px}.rl-cx h3{font:700 19px/1.2 var(--disp);margin-bottom:10px}.pt-c .bl-mets{border:0;border-radius:16px;overflow:hidden;background:var(--rl-capa);--fio:#3a3b42;--ok:#5fd89f;--warn:#f0bb55;--crit:#ff98a2;--fraco:#c9cad0;--tinta:#f3f3f4}
+/* início */
+.rl-grade{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:12px}
+.rl-tl{box-sizing:border-box;grid-column:span 3;display:flex;flex-direction:column;min-height:130px;padding:16px 18px;border-radius:16px;color:var(--tinta);text-decoration:none;font-size:13px;line-height:1.35}.rl-tl:not(.rl-t-sistemas){background:var(--campo)}
+.rl-tl .rl-th{display:flex;align-items:center;font-weight:600;font-size:14.5px}.rl-de{color:var(--fraco)}.rl-tl>b{font:700 36px/1.1 var(--disp);letter-spacing:-.025em;margin-top:8px}
+.rl-tl.rl-t-fazer{grid-column:span 5;grid-row:span 2;background:var(--rl-agir);color:#fff}.rl-tl.rl-calmo{background:var(--rl-ok)}.rl-t-fazer .rl-th{font:700 26px/1.1 var(--disp)}
+.rl-t-sistemas{grid-column:span 7;color:#fff}.rl-tl.rl-t-cair{background:var(--rl-capa);color:#f3f3f4}.rl-t-maquinas{grid-column:span 4}.rl-grade:has(.rl-t-ferramentas) :is(.rl-t-dados,.rl-t-cair,.rl-t-seguranca){grid-column:span 4}.rl-grade:has(.rl-t-ferramentas) :is(.rl-t-ferramentas,.rl-t-registro){grid-column:span 6}
+.rl-t-fazer .rl-de,.rl-t-sistemas .rl-de,.rl-t-cair .rl-de{color:#ffffffd0}
+.rl-ln{display:flex;gap:14px;align-items:center;margin-top:14px;font-weight:600;font-size:16px}.rl-ln>b{flex:none;width:36px;height:36px;border-radius:11px;background:#fff;color:var(--rl-agir);display:grid;place-items:center;font:700 19px/1 var(--disp)}.rl-ln small{display:block;font-weight:400;font-size:13px}
+.rl-ver{color:inherit;font-weight:600;text-decoration:underline;text-underline-offset:3px;margin-top:auto;padding-top:10px}
+.rl-pontos,.rl-barras,.rl-fita{display:flex;gap:4px;margin-top:auto;padding-top:10px}.rl-pontos{flex-wrap:wrap}.rl-pontos i{width:16px;height:11px;border-radius:3px;background:#8fdcb4}.rl-pontos .rl-q-warn{background:#f5bd4f}.rl-pontos .rl-q-crit{background:#ff8d98}.rl-pontos .rl-q-neutro{background:#ffffff66}
+.rl-barras{height:52px;align-items:flex-end}.rl-barras i{flex:1;max-width:34px;border-radius:3px;background:var(--rl-barra)}.rl-barras .rl-alta{background:#c93445}.rl-fita i{height:12px;border-radius:3px;background:#2b9c66}.rl-fita i+i{background:#d1902a}
+.rl-nota{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:6px 32px;align-items:start}.rl-nota>*{margin:0}
+/* o que fazer */
+.rl-cols{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;align-items:start}.rl-col{border-radius:18px;padding:8px}.rl-col header{display:flex;justify-content:space-between;align-items:center;color:#fff;padding:10px 14px 12px}.rl-col h3{font:700 22px/1.2 var(--disp);color:#fff}.rl-col header b{font:700 36px/1 var(--disp)}
+.rl-u-agora{background:#b02a37}.rl-u-semana{background:#96600a}.rl-u-depois{background:var(--rl-azul)}
+.rl-col ul{list-style:none;margin:0;padding:0;display:grid;gap:8px}.rl-cartao,.rl-mais{background:var(--campo);border-radius:12px;padding:14px 16px}.rl-cartao h4{font:600 15.5px/1.35 var(--sans)}.rl-cartao p{margin:4px 0 0;font-size:13.5px}.rl-cartao .rl-ver{display:inline-block;padding-top:6px;font-size:13.5px}.rl-mais{font-size:13.5px}.rl-mais a{color:inherit}
+/* sistemas */
+.rl-leg{display:flex;flex-wrap:wrap;gap:6px 22px;font-size:13.5px;margin:0 0 12px}.rl-leg span::before{content:"";display:inline-block;width:13px;height:13px;border-radius:4px;margin-right:7px;vertical-align:-2px}
+.rl-quadros{list-style:none;margin:0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(168px,1fr));gap:8px}.rl-quadros li{border-radius:10px;padding:9px 13px;font-size:13.5px;overflow-wrap:anywhere}.rl-quadros b{display:block;font-weight:600}
+.rl-quadros .rl-q-ok{background:color-mix(in srgb,#3fbf83 16%,var(--campo))}.rl-leg .rl-q-ok::before{background:color-mix(in srgb,#3fbf83 45%,var(--campo))}.rl-quadros .rl-q-warn,.rl-leg .rl-q-warn::before{background:#96600a;color:#fff}.rl-quadros .rl-q-crit,.rl-leg .rl-q-crit::before{background:#a52734;color:#fff}.rl-quadros .rl-q-neutro,.rl-leg .rl-q-neutro::before{background:color-mix(in srgb,var(--tinta) 14%,var(--campo))}
+/* problema → solução */
+.rl-g-crit{--u:#a52734;--ut:color-mix(in srgb,#c93445 11%,var(--campo))}.rl-g-warn{--u:#8a5806;--ut:color-mix(in srgb,#e0a93c 17%,var(--campo))}.rl-g-ok,.rl-pares{--u:var(--rl-azul);--ut:color-mix(in srgb,#3f8fd0 13%,var(--campo))}
+.rl-problema>h3{font:700 21px/1.25 var(--disp);margin-bottom:8px}.rl-problema .bl-nivel{background:var(--u);color:#fff;font:600 12.5px/1 var(--sans);border-radius:7px;padding:5px 9px;margin-right:10px;vertical-align:3px}
+.rl-par{display:grid;grid-template-columns:repeat(2,minmax(0,1fr))}.rl-par.rl-so{grid-template-columns:minmax(0,1fr)}.rl-prob,.rl-faz{min-width:0;padding:18px 26px;overflow-wrap:anywhere}
+.rl-prob{background:var(--ut);border-radius:14px 0 0 14px}.rl-so .rl-prob{border-radius:14px}.rl-faz{background:var(--u);color:#fff;border-radius:0 14px 14px 0;--tinta2:#fff;--fraco:#fff;--tinta:#fff}
+.rl-prob h4,.rl-faz h4{font:700 14.5px/1.35 var(--sans);margin:14px 0 4px}.rl-prob>h4:first-child,.rl-faz>h4:first-child{margin-top:0}.rl-prob p,.rl-faz p,.rl-prob li,.rl-faz li{font-size:14px;line-height:1.5;margin:0 0 6px;color:inherit}
+.rl-faz pre,.rl-cartao pre{background:#17171a;color:#e8e9ee;border-radius:10px;padding:12px 14px;font:400 12.3px/1.6 var(--mono);white-space:pre-wrap;overflow-wrap:anywhere;margin:6px 0}.rl-faz code{background:#ffffff26;color:#fff;border-radius:4px;padding:1px 4px}.rl-faz pre code{background:none;padding:0}
+.rl-pares{list-style:none;margin:12px 0 0;padding:0;display:grid;gap:10px}
+.bl-cert{list-style:none;margin:0;padding:6px 18px}.bl-cert li{display:flex;justify-content:space-between;gap:16px;padding:7px 0}.bl-cert li+li{border-top:1px solid var(--fio)}
+/* herdado do modelo antigo, no lugar novo */
+.pt-c .nomes{display:flex;flex-wrap:wrap;gap:6px;columns:auto}.pt-c .bl-porque,.pt-c .bl-porque b{color:var(--tinta)}
+/* rolagem */
+.rolagem{display:grid;grid-template-columns:236px minmax(0,1fr)}.rolagem nav{position:sticky;top:0;height:100vh;overflow-y:auto}
+.rolagem main{box-sizing:border-box;min-width:0;max-width:1728px;width:100%;margin:0 auto;padding:28px 44px 90px}.rolagem .pt+.pt{margin-top:88px}.rolagem .pt{scroll-margin-top:28px}.rolagem .pt-n{display:none}
+.rolagem .pt-f{padding:36px 40px;margin-bottom:18px}.rolagem .pt-f h2{font-size:44px}.rolagem .pt-q{padding:20px 8px;margin-bottom:20px}.rolagem .pt-q div{padding:0 24px}.rolagem .pt-q dt{font-size:15.5px}.rolagem .pt-q dd{font-size:15px}
+.rolagem .pt-c>*{margin-bottom:20px}.rolagem .rl-tl{padding:22px 24px;min-height:190px;font-size:14px}.rolagem .rl-tl>b{font-size:44px}.rolagem .rl-grade{gap:18px}.rolagem .rl-prob,.rolagem .rl-faz{padding:24px 32px}
+@media screen and (min-width:1500px){.rolagem .pt-f h2{font-size:52px}.rolagem .pt-a p,.rolagem .pt-p{font-size:18px}.rolagem .pt-c p,.rolagem .pt-c td,.rolagem .pt-c li{font-size:16px}.rolagem .rl-tl{font-size:16px;min-height:212px}.rolagem .rl-tl>b{font-size:52px}.rolagem .rl-ln{font-size:20px;margin-top:24px}}
+@media (prefers-reduced-motion:no-preference){html{scroll-behavior:smooth}}
+@media screen and (max-width:820px){.rolagem{display:block}.rolagem nav{height:auto;flex-direction:row;overflow-x:auto;padding:10px;z-index:5}.rolagem nav p{display:none}.rolagem nav a{white-space:nowrap;flex:none}.rolagem main{padding:12px 12px 60px}.rolagem .pt{scroll-margin-top:70px}.rolagem .pt+.pt{margin-top:48px}
+ .rolagem .pt-f,.rolagem .pt-f:has(.bl-nota),.rolagem .rl-cols,.rolagem .rl-par,.rolagem .rl-nota{grid-template-columns:minmax(0,1fr)}.rolagem .pt-f{padding:22px 20px}.rolagem .pt-f h2{font-size:28px}.rolagem .pt-q{grid-auto-flow:row;padding:6px 16px}.rolagem .pt-q div{padding:10px 0;border:0!important}
+ .rolagem .rl-grade{grid-template-columns:repeat(2,minmax(0,1fr))}.rolagem .rl-tl{grid-column:auto;grid-row:auto;min-height:0;padding:16px}.rolagem .rl-t-fazer,.rolagem .rl-t-sistemas,.rolagem .rl-t-maquinas{grid-column:1/-1}.rolagem .rl-prob{border-radius:14px 14px 0 0}.rolagem .rl-faz{border-radius:0 0 14px 14px}.rolagem .rl-prob,.rolagem .rl-faz{padding:18px 20px}}
+/* folhas: medidas iguais na tela e na impressão, porque o script mede antes de o Chromium imprimir */
+@page{size:297mm 210mm;margin:0}
+.folhas{width:297mm}.folhas .pt{width:297mm;height:210mm;overflow:hidden;break-after:page;display:grid;grid-template-columns:206px minmax(0,1fr);grid-template-rows:auto auto minmax(0,1fr) auto}.folhas .pt:last-child{break-after:auto}
+.folhas nav{grid-area:1/1/-1/2}.folhas .pt-f{grid-area:1/2;margin:16px 22px 10px}.folhas .pt-q{grid-area:2/2;margin:0 22px 10px}.folhas .pt-c{grid-area:3/2;margin:0 22px;min-height:0;overflow:hidden}.folhas .pt footer{grid-area:4/2;padding:6px 24px 12px}
+.folhas .pt-f{padding:16px 24px}.folhas .pt-f h2{font-size:28px}.folhas .pt-f .bl-nota{width:92px;height:92px}.folhas .continua .pt-q,.folhas .continua .pt-a,.folhas .continua .pt-p,.folhas .continua .bl-nota{display:none}.folhas .continua .pt-f{padding:9px 20px;display:block}.folhas .continua .pt-f h2{font-size:17px;margin:0}.folhas .continua .pt-f h2::after{content:" (continua)";font-weight:400}
+.folhas .rl-tl{min-height:104px;padding:12px 15px}.folhas .rl-tl>b{font-size:30px;margin-top:4px}.folhas .rl-grade{gap:10px}.folhas .rl-ln{margin-top:9px;font-size:15px}.folhas .rl-prob,.folhas .rl-faz{padding:14px 20px}.folhas .rl-prob p,.folhas .rl-faz p,.folhas .rl-prob li,.folhas .rl-faz li{font-size:12.8px;line-height:1.45}.folhas .rl-barras{height:38px}
+.folhas .bl-sp{padding-top:7px;padding-bottom:7px}
+/* coluna que já terminou na folha anterior sai, e a que continua usa a largura toda */
+.folhas .rl-cols>:empty,.folhas .rl-par>:empty{display:none}
+.folhas .rl-cols:has(>:empty){grid-template-columns:repeat(auto-fit,minmax(0,1fr));grid-auto-flow:column}
+.folhas .rl-cols:has(>:empty) ul{grid-template-columns:repeat(auto-fill,minmax(230px,1fr));align-items:start}
+.folhas .rl-par:has(>:empty){grid-template-columns:minmax(0,1fr)}.folhas .rl-par:has(>:empty)>*{border-radius:14px}
+/* quem imprime a página pelo navegador, sem o PDF da skill */
+@media print{.rolagem{display:block}.rolagem nav{display:none}.rolagem main{padding:10mm}.rolagem tr,.rolagem .rl-tl,.rolagem .rl-cartao{break-inside:avoid}}
 </style>
 </head>
-<body>
+<body class="%%MODO%%">
 
 <!-- Icones: Lucide (ISC) — https://lucide.dev -->
 <svg width="0" height="0" style="position:absolute" aria-hidden="true"><defs><g fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><symbol id="ic-cluster" viewBox="0 0 24 24"><rect width="20" height="8" x="2" y="2" rx="2" ry="2"/><rect width="20" height="8" x="2" y="14" rx="2" ry="2"/><line x1="6" x2="6.01" y1="6" y2="6"/><line x1="6" x2="6.01" y1="18" y2="18"/></symbol><symbol id="ic-aplicacoes" viewBox="0 0 24 24"><path d="m12.83 2.18a2 2 0 0 0-1.66 0L2.6 6.08a1 1 0 0 0 0 1.83l8.58 3.91a2 2 0 0 0 1.66 0l8.58-3.9a1 1 0 0 0 0-1.83Z"/><path d="m22 17.65-9.17 4.16a2 2 0 0 1-1.66 0L2 17.65"/><path d="m22 12.65-9.17 4.16a2 2 0 0 1-1.66 0L2 12.65"/></symbol><symbol id="ic-fila" viewBox="0 0 24 24"><polyline points="22 12 16 12 14 15 10 15 8 12 2 12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/></symbol><symbol id="ic-achado" viewBox="0 0 24 24"><path d="m21.73 18-8-14a2 2 0 0 0-3.48 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><path d="M12 9v4"/><path d="M12 17h.01"/></symbol><symbol id="ic-falhar" viewBox="0 0 24 24"><polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/></symbol><symbol id="ic-corrigir" viewBox="0 0 24 24"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"/></symbol><symbol id="ic-bom" viewBox="0 0 24 24"><path d="M12 22c5.523 0 10-4.477 10-10S17.523 2 12 2 2 6.477 2 12s4.477 10 10 10z"/><path d="m9 12 2 2 4-4"/></symbol><symbol id="ic-ruim" viewBox="0 0 24 24"><circle cx="12" cy="12" r="10"/><line x1="12" x2="12" y1="8" y2="12"/><line x1="12" x2="12.01" y1="16" y2="16"/></symbol><symbol id="ic-cert" viewBox="0 0 24 24"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10"/><path d="m9 12 2 2 4-4"/></symbol><symbol id="ic-rede" viewBox="0 0 24 24"><rect x="16" y="16" width="6" height="6" rx="1"/><rect x="2" y="16" width="6" height="6" rx="1"/><rect x="9" y="2" width="6" height="6" rx="1"/><path d="M5 16v-3a1 1 0 0 1 1-1h12a1 1 0 0 1 1 1v3"/><path d="M12 12V8"/></symbol><symbol id="ic-secret" viewBox="0 0 24 24"><path d="M2 18v3c0 .6.4 1 1 1h4v-3h3v-3h2l1.4-1.4a6.5 6.5 0 1 0-4-4Z"/><circle cx="16.5" cy="7.5" r=".5"/></symbol><symbol id="ic-cobertura" viewBox="0 0 24 24"><path d="m12 14 4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/></symbol><symbol id="ic-aceito" viewBox="0 0 24 24"><path d="M14.5 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V7.5L14.5 2z"/><polyline points="14 2 14 8 20 8"/><path d="m9 15 2 2 4-4"/></symbol><symbol id="ic-historico" viewBox="0 0 24 24"><path d="M3 12a9 9 0 1 0 9-9 9.75 9.75 0 0 0-6.74 2.74L3 8"/><path d="M3 3v5h5"/><path d="M12 7v5l4 2"/></symbol><symbol id="ic-panorama" viewBox="0 0 24 24"><rect width="7" height="7" x="3" y="3" rx="1"/><rect width="7" height="7" x="14" y="3" rx="1"/><rect width="7" height="7" x="14" y="14" rx="1"/><rect width="7" height="7" x="3" y="14" rx="1"/></symbol><symbol id="ic-banco" viewBox="0 0 24 24"><ellipse cx="12" cy="5" rx="9" ry="3"/><path d="M3 5V19A9 3 0 0 0 21 19V5"/><path d="M3 12A9 3 0 0 0 21 12"/></symbol><symbol id="ic-rota" viewBox="0 0 24 24"><circle cx="6" cy="19" r="3"/><path d="M9 19h8.5a3.5 3.5 0 0 0 0-7h-11a3.5 3.5 0 0 1 0-7H15"/><circle cx="18" cy="5" r="3"/></symbol><symbol id="ic-metrica" viewBox="0 0 24 24"><path d="M22 12h-4l-3 9L9 3l-3 9H2"/></symbol><symbol id="ic-no" viewBox="0 0 24 24"><rect x="4" y="4" width="16" height="16" rx="2"/><rect x="9" y="9" width="6" height="6"/><path d="M15 2v2"/><path d="M15 20v2"/><path d="M2 15h2"/><path d="M2 9h2"/><path d="M20 15h2"/><path d="M20 9h2"/><path d="M9 2v2"/><path d="M9 20v2"/></symbol><symbol id="ic-disco" viewBox="0 0 24 24"><line x1="22" x2="2" y1="12" y2="12"/><path d="M5.45 5.11 2 12v6a2 2 0 0 0 2 2h16a2 2 0 0 0 2-2v-6l-3.45-6.89A2 2 0 0 0 16.76 4H7.24a2 2 0 0 0-1.79 1.11z"/><line x1="6" x2="6.01" y1="16" y2="16"/><line x1="10" x2="10.01" y1="16" y2="16"/></symbol></g></defs></svg>
 
-<div class="wrap">
-%%CAPA%%
 %%CORPO%%
-</div>
 </body>
 </html>
````

- [x] **Step 2: escrever o menu e a casca**

Crie `assets/report-template/menu.js`:

````javascript
(() => {
  const nav = document.querySelector("nav"), itens = [...nav.querySelectorAll("a")];
  const partes = itens.map(a => document.getElementById(a.hash.slice(1)));
  const marcar = () => {
    const noFim = innerHeight + scrollY >= document.documentElement.scrollHeight - 2;
    const vistas = partes.filter(p => p.getBoundingClientRect().top <= innerHeight * 0.35);
    const atual = noFim ? partes.at(-1) : vistas.at(-1) || partes[0];
    itens.forEach((a, i) => {
      if (partes[i] !== atual) return a.removeAttribute("aria-current");
      if (a.hasAttribute("aria-current")) return;
      a.setAttribute("aria-current", "true");
      if (nav.scrollWidth > nav.clientWidth) nav.scrollLeft = a.offsetLeft - 20;
    });
  };
  addEventListener("scroll", marcar, { passive: true });
  addEventListener("resize", marcar);
  marcar();
})();
````

Crie `scripts/lib/pagina.py`:

````python
"""A casca do relatório: menu, faixa com a resposta, "O que é", blocos e fonte.

Os dois modos saem das mesmas partes. Na rolagem o menu é um só; nas folhas cada parte leva o seu, e
`folhas.js` distribui os blocos em folhas A4.
"""
import os

from lib.frases import ESTADOS
from lib.html_comum import _e
from lib.termos import explicar

ASSETS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "report-template")
ICONES = {"inicio": "panorama", "fazer": "corrigir", "sistemas": "aplicacoes", "maquinas": "no", "sites": "rede",
          "dados": "banco", "cair": "cluster", "seguranca": "secret", "ferramentas": "metrica", "registro": "aceito"}
ICONE_DO_ESTADO = {"agir": "falhar", "atencao": "achado", "ok": "bom", "sem_medida": "ruim"}


def ic(nome, classe="ic"):
    return f'<svg class="{classe}" aria-hidden="true"><use href="#ic-{nome}"/></svg>'


def selo(estado):
    return (f'<span class="rl-selo rl-s-{estado}" title="{ESTADOS[estado]}">{ic(ICONE_DO_ESTADO[estado])}'
            f'<span class="rl-oculto">{ESTADOS[estado]}</span></span>')


def _menu(partes, data, atual):
    itens = "".join(
        f'<a href="#{p["id"]}"{" aria-current=true" if p["id"] == atual else ""}>{ic(ICONES[p["id"]])}'
        f'<span>{_e(p["nome"])}</span>{selo(p["estado"])}</a>' for p in partes)
    return f'<nav aria-label="Partes do relatório"><p><b>Auditoria</b><span>{_e(data)}</span></p>{itens}</nav>'


def _secao(p, menu):
    corpo = "".join(p["blocos"])
    termos = "".join(f"<div><dt>{_e(nome)}</dt><dd>{_e(texto)}</dd></div>"
                     for nome, texto in explicar(p["id"], corpo))
    return (f'<section class="pt" id="{p["id"]}">{menu}'
            f'<header class="pt-f rl-e-{p["estado"]}">{p.get("anel", "")}<div><p class="pt-p">{_e(p["pergunta"])}</p>'
            f'<h2>{_e(p["resposta"])}</h2></div><div class="pt-a"><p class="pt-e">{selo(p["estado"])}'
            f'{ESTADOS[p["estado"]]}</p>{p["apoio"]}</div></header>'
            f'<dl class="pt-q">{termos}</dl><div class="pt-c">{corpo}</div>'
            f'<footer><span>{_e(p["fonte"])}</span><span class="pt-n"></span></footer></section>')


def _script(nome):
    with open(os.path.join(ASSETS, nome), encoding="utf-8") as f:
        return f"<script>{f.read()}</script>"


def corpo_da_pagina(partes, data, folhas):
    if folhas:
        secoes = "".join(_secao(p, _menu(partes, data, p["id"])) for p in partes)
        return f'<div id="origem">{secoes}</div><div id="folhas"></div>{_script("folhas.js")}'
    return (f'{_menu(partes, data, partes[0]["id"])}<main>{"".join(_secao(p, "") for p in partes)}</main>'
            f'{_script("menu.js")}')
````

- [x] **Step 3: conferir que os dois arquivos abrem**

Rode:

````bash
python3 -c "import sys; sys.path.insert(0, 'scripts'); import lib.pagina as p; print(p.selo('ok')[:30])"
grep -c '%%MODO%%\|%%CORPO%%' assets/report-template/template_v3.html
````

Esperado: `<span class="rl-selo rl-s-ok" t` e `2`. O comportamento é testado nas Tasks 7 e 8.

---

### Task 5: blocos sem problema repetido

**Arquivos:**
- Alterar: `scripts/lib/html_comum.py`
- Alterar: `scripts/lib/cartao.py`
- Alterar: `scripts/lib/dados_blocos.py`
- Alterar: `scripts/lib/blocos/maquinas.py`
- Alterar: `scripts/lib/blocos/banco.py`
- Alterar: `scripts/lib/blocos/busca.py`
- Alterar: `scripts/lib/blocos/fila.py`
- Alterar: `scripts/lib/blocos/servidores.py`

**Depende de:** Task 1

**Contrato que esta task publica:** `cartao.py` passa a ter só `ROTULO` e `cobrados(achados)`; os blocos ganham as marcas de divisão da Task 1

O problema passa a ser explicado na parte do assunto. O cartão que o repetia dentro do bloco e o índice do topo saem.

- [x] **Step 1: aplicar as mudanças**

Aplique em `scripts/lib/html_comum.py`:

````diff
--- a/scripts/lib/html_comum.py
+++ b/scripts/lib/html_comum.py
@@ -12,5 +12,5 @@
 def painel(titulo, resumo, corpo, cheio=False):
     classe = "bl-pn bl-cheio" if cheio else "bl-pn"
-    return (f'<section class="{classe}"><header><h3>{_e(titulo)}</h3>'
+    return (f'<section class="{classe}" data-divide><header data-cabeca><h3>{_e(titulo)}</h3>'
             f'<span>{_e(resumo)}</span></header>{corpo}</section>')
````

Aplique em `scripts/lib/cartao.py`:

````diff
--- a/scripts/lib/cartao.py
+++ b/scripts/lib/cartao.py
@@ -1,68 +1,8 @@
-"""O cartão curto de um problema: o que é, onde e o primeiro passo de como resolver.
-
-A remediação completa continua na seção Problemas, e o cartão aponta para ela pelo id `regra-<regra>`.
-Problema nunca sai sem "O que fazer": sem ficha, o cartão manda para a seção Problemas.
-"""
-import re
-
-from lib import remediacao
-from lib.html_comum import _e
+"""O que se cobra de quem lê: achado esperado descreve o normal e fica de fora."""
 from lib.regras import esperada
-from lib.rule_meta import meta
 
 ROTULO = {"critical": "Crítico", "high": "Alto", "medium": "Médio", "low": "Baixo", "info": "Informativo"}
-TOM = {"critical": "crit", "high": "crit", "medium": "warn"}
 
 
 def cobrados(achados):
     return [a for a in achados if not a.get("esperada") and not esperada(a.get("regra"))]
-
-
-def ancora(achado):
-    partes = (achado.get("alvo"), achado.get("componente") or achado.get("alvo"), achado.get("regra"))
-    return "p-" + re.sub(r"[^a-z0-9]+", "-", "-".join(str(p or "") for p in partes).lower()).strip("-")
-
-
-def _inline(texto):
-    """Escapa e só então traduz `código` e **negrito**: nada da ficha abre tag."""
-    escapado = _e(texto)
-    escapado = re.sub(r"`([^`]+)`", r"<code>\1</code>", escapado)
-    return re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", escapado)
-
-
-def _titulo(achado):
-    return (achado.get("como_resolver") or {}).get("titulo") or meta(achado.get("regra"))["label"]
-
-
-def _onde(achado):
-    """A máquina do host tem o nome do alvo: "banco-01 · banco-01" diria o mesmo duas vezes."""
-    alvo, componente = achado.get("alvo"), achado.get("componente")
-    return " · ".join(str(x) for x in dict.fromkeys((alvo, componente)) if x)
-
-
-def _etiqueta(achado):
-    sev = achado.get("severidade")
-    tom = TOM.get(sev, "neutro")
-    return (f'<span class="bl-tag-{tom}"><svg class="ic"><use href="#ic-achado"/></svg>'
-            f'{_e(ROTULO.get(sev, sev))}</span>')
-
-
-def cartao(achado):
-    regra = achado.get("regra")
-    ficha = achado.get("como_resolver") or remediacao.para(regra) or {}
-    passo = remediacao.primeiro_passo(ficha.get("como_resolver"))
-    fazer = _inline(passo) if passo else "Os passos estão na seção Problemas, mais abaixo."
-    detalhe = f'<p class="fx-d">{_e(achado["detalhe"])}</p>' if achado.get("detalhe") else ""
-    tom = TOM.get(achado.get("severidade"), "warn")
-    return (f'<article class="fx {tom}" id="{ancora(achado)}">'
-            f'<p class="fx-p">{_etiqueta(achado)}<span>{_e(_titulo(achado))}</span>'
-            f'<span class="onde">{_e(_onde(achado))}</span></p>{detalhe}'
-            f'<div class="fx-f"><svg class="ic fx-i"><use href="#ic-corrigir"/></svg>'
-            f'<p><b>O que fazer</b>{fazer}</p></div>'
-            f'<a class="fx-r" href="#regra-{_e(regra)}">ver todos os passos</a></article>')
-
-
-def indice(achados):
-    linhas = "".join(f'<li>{_etiqueta(a)}<a class="ix-p" href="#{ancora(a)}">{_e(_titulo(a))}</a>'
-                     f'<span class="onde">{_e(_onde(a))}</span></li>' for a in achados)
-    return f'<ol class="ix">{linhas}</ol>' if linhas else ""
````

Aplique em `scripts/lib/dados_blocos.py`:

````diff
--- a/scripts/lib/dados_blocos.py
+++ b/scripts/lib/dados_blocos.py
@@ -186,5 +186,4 @@
 
 
-PAPEIS_EM_BLOCO_PROPRIO = {"banco", "busca", "maquina"}
 _DESCOBERTO = "descoberto e não declarado"
 
@@ -197,28 +196,13 @@
 
 
-def _problemas_de(alvo, nome):
-    """Só no host: o cartão no bloco é para o que a auditoria do servidor achou."""
-    if alvo.get("tipo") != "host":
-        return []
-    from lib.cartao import cobrados
-    return [a for a in cobrados(alvo.get("achados") or []) if (a.get("componente") or alvo.get("nome")) == nome]
-
-
-def _com_problemas(alvo, comp, item):
-    problemas = _problemas_de(alvo, comp.get("nome"))
-    if problemas:
-        item["problemas"] = problemas
-
-
 def _do_banco(alvo, comp, item):
     from lib.limites_produto import BACKUP_MAX_DIAS_PADRAO
     if item.get("backup") is not None:
         item["backup_max"] = comp.get("backup_max_dias") or BACKUP_MAX_DIAS_PADRAO
-    _com_problemas(alvo, comp, item)
 
 
 def _busca(alvos):
     itens = [{"nome": c.get("nome"), "alvo": a.get("nome"), "colecoes": _resposta(c, "busca.colecoes"),
-              "motivo": _motivo(c, "busca.colecoes"), "problemas": _problemas_de(a, c.get("nome"))}
+              "motivo": _motivo(c, "busca.colecoes")}
              for a in alvos if a.get("tipo") == "host" for c in _componentes("busca", [a])]
     return {"itens": itens} if itens else {"motivo": SEM_FONTE}
@@ -234,5 +218,4 @@
 
 def _servidores(alvos):
-    from lib.cartao import cobrados
     itens = []
     for alvo in alvos:
@@ -240,6 +223,4 @@
             continue
         fatos = alvo.get("fatos") or {}
-        papeis = {c.get("nome"): c.get("papel") for c in alvo.get("componentes") or []}
-        todos = cobrados(alvo.get("achados") or [])
         motivos = [str(n.get("motivo") or n.get("reason") or "") for n in alvo.get("nao_coletado") or []]
         itens.append({
@@ -247,7 +228,5 @@
             "acesso": fatos.get("acesso"),
             "servicos": [_servico(alvo, c) for c in alvo.get("componentes") or [] if c.get("papel") != "maquina"],
-            "problemas": [a for a in todos
-                          if papeis.get(a.get("componente") or alvo.get("nome")) not in PAPEIS_EM_BLOCO_PROPRIO],
-            "todos": todos, "descobertos": fatos.get("descobertos") or [],
+            "descobertos": fatos.get("descobertos") or [],
             "nao_medido": [m for m in motivos if m and not m.startswith(_DESCOBERTO)]})
     return {"itens": itens} if itens else {}
@@ -272,5 +251,5 @@
                                      "disco": "maquina.disco", "dias": "maquina.disco_dias",
                                      "carga": "maquina.carga", "boot": "maquina.desde_o_boot"},
-                        ajustar=_com_problemas, manter_sem_medida=True),
+                        manter_sem_medida=True),
     "consumo": _simples("app", {"cpu": "app.cpu", "memoria": "app.memoria"}),
 }
````

Aplique em `scripts/lib/blocos/maquinas.py`:

````diff
--- a/scripts/lib/blocos/maquinas.py
+++ b/scripts/lib/blocos/maquinas.py
@@ -1,5 +1,5 @@
 import math
 
-from lib import cartao, graficos
+from lib import graficos
 from lib.blocos import bloco
 from lib.html_comum import _e, inteiro, medido, nao_medido, painel, percentual, plural
@@ -48,5 +48,5 @@
     carga = _medida("Carga", i["carga"]) if i.get("carga") is not None else ""
     boot = _boot(i["boot"]) if i.get("boot") is not None else ""
-    return (f'<article class="bl-maq"><header><b>{medido(i.get("nome"))}</b></header>'
+    return (f'<article class="bl-maq" data-inteiro><header><b>{medido(i.get("nome"))}</b></header>'
             f'{_medida("CPU", i.get("cpu"))}{_medida("Memória", i.get("memoria"))}'
             f'{_medida("Disco", i.get("disco"))}{carga}{_previsao(i.get("dias"))}{boot}</article>')
@@ -86,6 +86,4 @@
     medidas = sum(1 for i in itens if any(i.get(k) is not None for k in ("cpu", "memoria", "disco", "dias", "carga", "boot")))
     resumo = plural(medidas, "medida", "medidas") + (f" · {cheios} com disco acima de 85%" if cheios else "")
-    problemas = "".join(cartao.cartao(p) for i in itens for p in i.get("problemas") or [])
-    cartoes = f'<div class="fxs bl-maq-fx">{problemas}</div>' if problemas else ""
-    return painel("Máquinas", resumo, f'<div class="bl-maqs">{"".join(_cartao(i) for i in itens)}</div>{cartoes}{nos}',
+    return painel("Máquinas", resumo, f'<div class="bl-maqs" data-divide>{"".join(_cartao(i) for i in itens)}</div>{nos}',
                   cheio=True)
````

Aplique em `scripts/lib/blocos/banco.py`:

````diff
--- a/scripts/lib/blocos/banco.py
+++ b/scripts/lib/blocos/banco.py
@@ -1,3 +1,3 @@
-from lib import cartao, graficos
+from lib import graficos
 from lib.blocos import bloco
 from lib.html_comum import inteiro, medido, nao_medido, painel, percentual, plural, tamanho
@@ -43,7 +43,5 @@
 
 def _item(i):
-    problemas = "".join(cartao.cartao(p) for p in i.get("problemas") or [])
-    cartoes = f'<div class="fxs">{problemas}</div>' if problemas else ""
-    return (f'<div class="bl-db">{cartoes}<b>{medido(i.get("nome"))}</b><span>{_conexoes(i.get("conexoes"))}</span>'
+    return (f'<div class="bl-db" data-inteiro><b>{medido(i.get("nome"))}</b><span>{_conexoes(i.get("conexoes"))}</span>'
             f'{_fatos(i)}{_graficos(i)}</div>')
 
@@ -55,7 +53,7 @@
         return painel("Bancos de dados", "", nao_medido(dados.get("motivo", "sem fonte")))
     corpo = "".join(_item(i) for i in itens)
-    if any(i.get(k) for i in itens for k in ("uso", "backup", "por_banco", "problemas")):
+    if any(i.get(k) for i in itens for k in ("uso", "backup", "por_banco")):
         # com gráfico e cartão o painel vai à largura toda, e os bancos ficam lado a lado
         return painel("Bancos de dados", plural(len(itens), "medido", "medidos"),
-                      f'<div class="bl-dbs">{corpo}</div>', cheio=True)
+                      f'<div class="bl-dbs" data-divide>{corpo}</div>', cheio=True)
     return painel("Bancos de dados", plural(len(itens), "medido", "medidos"), corpo)
````

Aplique em `scripts/lib/blocos/busca.py`:

````diff
--- a/scripts/lib/blocos/busca.py
+++ b/scripts/lib/blocos/busca.py
@@ -1,4 +1,4 @@
 """Coleções da busca vetorial (Qdrant): pontos em barra, e o status em ícone e rótulo."""
-from lib import cartao, graficos
+from lib import graficos
 from lib.blocos import bloco
 from lib.html_comum import _e, humano, nao_medido, painel, plural
@@ -22,6 +22,4 @@
 
 def _item(i):
-    problemas = "".join(cartao.cartao(p) for p in i.get("problemas") or [])
-    cartoes = f'<div class="fxs">{problemas}</div>' if problemas else ""
     colecoes = sorted(i.get("colecoes") or [], key=lambda c: (-(c.get("pontos") or 0), str(c.get("nome"))))
     if not colecoes:
@@ -32,5 +30,5 @@
         mais = f'<p class="br-mais">e mais {resto}</p>' if resto > 0 else ""
         corpo = f'<div class="qd">{"".join(_colecao(c, maior) for c in colecoes[:COLECOES_MAX])}</div>{mais}'
-    return f'<div class="bl-db">{cartoes}<b>{_e(i.get("nome"))} · {_e(i.get("alvo"))}</b>{corpo}</div>'
+    return f'<div class="bl-db" data-inteiro><b>{_e(i.get("nome"))} · {_e(i.get("alvo"))}</b>{corpo}</div>'
````

Aplique em `scripts/lib/blocos/fila.py`:

````diff
--- a/scripts/lib/blocos/fila.py
+++ b/scripts/lib/blocos/fila.py
@@ -130,3 +130,3 @@
     corpo = "".join(_linha(f, maior) for f in ordenadas[:limite])
     return painel("Filas", _resumo(filas),
-                  f'<div class="bl-qs-l">{corpo}</div>{_demais(ordenadas[limite:] if limite else [])}', cheio=True)
+                  f'<div class="bl-qs-l" data-divide>{corpo}</div>{_demais(ordenadas[limite:] if limite else [])}', cheio=True)
````

Aplique em `scripts/lib/blocos/servidores.py`:

````diff
--- a/scripts/lib/blocos/servidores.py
+++ b/scripts/lib/blocos/servidores.py
@@ -1,11 +1,10 @@
-"""Um bloco para os servidores host: o índice de problemas no topo, e uma área por servidor com os
-grupos "Problemas e o que fazer", "Estado dos serviços" e "Informativo", nesta ordem.
+"""Um bloco para os servidores host: uma área por servidor, com "Estado dos serviços" e "Informativo".
 
-A máquina do servidor (disco, memória, carga) fica no bloco Máquinas, e o banco e a busca nos blocos
-deles: aqui entram só os problemas de quem não tem bloco próprio.
+A máquina do servidor (disco, memória, carga) fica no bloco Máquinas, o banco e a busca nos blocos
+deles, e o problema na parte do assunto, uma vez.
 """
 import re
 
-from lib import cartao, graficos
+from lib import graficos
 from lib.blocos import bloco
 from lib.html_comum import SEM_DADO, _e, inteiro, medido, painel, plural, tamanho
@@ -18,5 +17,5 @@
 
 def _grupo(titulo, corpo):
-    return f'<div class="grp"><h5>{_e(titulo)}</h5>{corpo}</div>'
+    return f'<div class="grp" data-divide><h5>{_e(titulo)}</h5>{corpo}</div>'
 
 
@@ -78,14 +77,11 @@
     ident = "srv-" + re.sub(r"[^a-z0-9]+", "-", str(s["nome"]).lower()).strip("-")
     grupos = ""
-    if s["problemas"]:
-        grupos += _grupo("Problemas e o que fazer",
-                         '<div class="fxs">' + "".join(cartao.cartao(a) for a in s["problemas"]) + "</div>")
     if s["servicos"]:
         grupos += _grupo("Estado dos serviços",
-                         f'<div class="svcs">{"".join(_servico(sv) for sv in s["servicos"])}</div>{_memoria(s)}')
+                         f'<div class="svcs" data-divide>{"".join(_servico(sv) for sv in s["servicos"])}</div>{_memoria(s)}')
     informativo = _informativo(s)
     if informativo:
         grupos += _grupo("Informativo", f'<div class="infs">{informativo}</div>')
-    return (f'<div class="srv"><header class="srv-h"><h4 id="{ident}">{_e(s["nome"])}</h4>'
+    return (f'<div class="srv" data-divide><header class="srv-h" data-cabeca><h4 id="{ident}">{_e(s["nome"])}</h4>'
             f'<dl class="srv-meta">{linhas}</dl></header>{grupos}</div>')
 
@@ -96,11 +92,5 @@
     if not itens:
         return ""
-    todos = [a for s in itens for a in s["todos"]]
-    if todos:
-        topo = (f'<div class="sv-topo"><h4>{plural(len(todos), "problema", "problemas")} nos servidores</h4>'
-                f'{cartao.indice(todos)}</div>')
-    else:
-        topo = '<p class="sv-topo bl-mini">Nenhum problema nos servidores.</p>'
     servicos = sum(len(s["servicos"]) for s in itens)
     resumo = f'{plural(len(itens), "servidor", "servidores")} · {plural(servicos, "serviço", "serviços")}'
-    return painel("Serviços dos servidores", resumo, topo + "".join(_area(s) for s in itens), cheio=True)
+    return painel("Serviços dos servidores", resumo, "".join(_area(s) for s in itens), cheio=True)
````

- [x] **Step 2: conferir que os blocos sem host continuam certos**

Rode: `python3 -m pytest -q tests/test_blocos.py`
Esperado: tudo passa

---

### Task 6: as partes

**Arquivos:**
- Criar: `scripts/lib/partes.py`
- Alterar: `scripts/lib/capa.py`
- Alterar: `scripts/lib/orcamento_paginas.py`

**Depende de:** Task 2, Task 3, Task 4, Task 5

**Contrato que esta task publica:** `partes.montar_partes(ctx) -> [parte]`; `capa.sistemas_da_rodada(alvos, aceites) -> ({nome: serviços}, rótulo)`; `capa.contar_estados(sistemas)`; `capa.enderecos_fora(alvos, aceites)`

- [x] **Step 1: separar da capa o que as partes usam**

Aplique em `scripts/lib/capa.py`:

````diff
--- a/scripts/lib/capa.py
+++ b/scripts/lib/capa.py
@@ -16,18 +16,10 @@
 from lib.triagem import ORDEM_SEVERIDADE
 
-VEREDITOS = {"bom": "Tudo em ordem nos serviços.",
-             "atencao": "Quase tudo no ar, com pontos que pedem atenção.",
-             "critico": "Há falha grave que exige ação agora."}
-ROTULO_FAIXA = {"bom": "Bom", "atencao": "Atenção", "critico": "Crítico"}
-TOM_IMPACTO = {"crítico": "crit", "critico": "crit", "alto": "crit",
-               "médio": "warn", "medio": "warn", "baixo": "ok"}
 METRICAS = (("erros", "Erros nos sites"), ("resposta", "Tempo de resposta"),
             ("cpu", "CPU das máquinas"), ("memoria", "Memória"), ("disco", "Disco"))
 ERROS_ATENCAO, ERROS_CRITICO = 1, 5
 CIRCUNFERENCIA = 2 * math.pi * 46
-MAXIMO_DE_PRIORIDADES = 5
 MAXIMO_DE_NOMES = 5
 REDUNDANCIA_BOA, REDUNDANCIA_MEDIA = 80, 60
-MAXIMO_DE_CERTIFICADOS = 3
 MAXIMO_DE_FALTOU = 6
 GRAVIDADE = {"critical": "crítico", "high": "alto", "medium": "médio", "low": "baixo"}
@@ -91,14 +83,15 @@
 
 
+def enderecos_fora(alvos, aceites):
+    return [a.get("nome") for a in alvos if a.get("coletado", True) and a.get("tipo") == "http"
+            and _conta_do_alvo(a, aceites)["fora"]]
+
+
 def _nomes_por_estado(ctx):
     """Quem pede atenção, em ordem de gravidade: `fora`, `parcial` e `alerta`."""
     aceites = ctx.get("aceites") or []
-    nomes = {"fora": [], "parcial": [], "alerta": []}
+    nomes = {"fora": enderecos_fora(ctx.get("alvos") or [], aceites), "parcial": [], "alerta": []}
     for alvo in ctx.get("alvos") or []:
-        if not alvo.get("coletado", True):
-            continue
-        if alvo.get("tipo") == "http":
-            if _conta_do_alvo(alvo, aceites)["fora"]:
-                nomes["fora"].append(alvo.get("nome"))
+        if not alvo.get("coletado", True) or alvo.get("tipo") == "http":
             continue
         if alvo.get("tipo") == "host":
@@ -127,12 +120,4 @@
 
 
-def _nota(nota):
-    rotulo = "Nota geral (parcial)" if nota["parcial"] else "Nota geral"
-    if _limitada(nota):
-        rotulo += f', limitada a {nota["teto"]}'
-    return (f'<div class="bl-hn">{_anel(nota)}<div><b>{_e(ROTULO_FAIXA[nota["faixa"]])}</b>'
-            f'<span>{_e(rotulo)}</span></div></div>')
-
-
 def _limitada(nota):
     return nota.get("teto") is not None and nota["valor"] == nota["teto"]
@@ -153,17 +138,4 @@
 
 
-def _online(nota, nomes):
-    online, alerta = nota["online"], nota.get("com_alerta", 0)
-    parciais = (nota.get("limites") or {}).get("parciais", 0)
-    fora = nota["base"] - online - parciais
-    amarelos = parciais + alerta
-    barra = (f'<i style="flex:{online - alerta}"></i>' if online - alerta else "") \
-        + (f'<s style="flex:{amarelos}"></s>' if amarelos else "") \
-        + (f'<u style="flex:{fora}"></u>' if fora else "")
-    aviso = f'<em class="bl-hal">{alerta} com alerta</em>' if alerta else ""
-    return (f'<div class="bl-hon"><b>{online}</b><span>de {nota["base"]} serviços online</span>{aviso}'
-            f'<div class="bl-seg">{barra}</div>{_nomes_da_barra(nomes)}</div>')
-
-
 def _citados(nomes):
     visiveis = nomes[:MAXIMO_DE_NOMES]
@@ -190,4 +162,6 @@
     fatos = [f'Serviços: {nota["online"]} de {nota["base"]} online'
              + (f", {alerta} com alerta." if alerta else ".")]
+    if nota.get("parcial"):
+        fatos.append("Nota parcial: nem tudo foi medido.")
     parcelas = nota.get("parcelas") or {}
     if "estabilidade" in parcelas:
@@ -206,22 +180,4 @@
 
 
-def _hero(ctx, nota, resumo_html):
-    if not nota:
-        return (f'<header class="bl-hero"><div class="bl-ht">{_contexto(ctx)}<h1>Sem nota nesta rodada.</h1>'
-                f'{resumo_html}{nao_medido("nenhum serviço foi medido nesta rodada")}</div></header>')
-    nomes = _nomes_por_estado(ctx)
-    return (f'<header class="bl-hero bl-f-{nota["faixa"]}"><div class="bl-ht">{_contexto(ctx)}'
-            f'<h1>{_e(_veredito(nota))}</h1>{resumo_html}</div>'
-            f'{_nota(nota)}{_online(nota, nomes)}{_por_que(nota, nomes)}</header>')
-
-
-def _nivel(impacto):
-    texto = str(impacto or "").strip()
-    if not texto:
-        return "<span></span>"
-    tom = TOM_IMPACTO.get(texto.lower(), "warn")
-    return f'<span class="bl-nivel bl-nivel-{tom}">{_e(texto.capitalize())}</span>'
-
-
 def _quem_age(regra):
     if regra.startswith("SEC_") or regra in ("sem_tls", "certificado_vencendo"):
@@ -249,20 +205,4 @@
 
 
-def _prioridades(recomendacoes, achados):
-    """A do agente vem primeiro, porque sabe o contexto; o problema só ocupa a vaga que sobrou."""
-    regras = {r.get("regra") for r in recomendacoes}
-    vagas = max(0, MAXIMO_DE_PRIORIDADES - len(recomendacoes))
-    recs = recomendacoes + _problemas_prioritarios(achados, regras)[:vagas]
-    if not recs:
-        return ""
-    visiveis = recs[:MAXIMO_DE_PRIORIDADES]
-    linhas = "".join(f'<li>{_nivel(r.get("impacto"))}<div><b>{_e(_legivel(r.get("titulo")))}</b>'
-                     f'<p>{_e(_legivel(r.get("porque")))}</p></div><span class="bl-mini">{_e(r.get("alvo"))}</span></li>'
-                     for r in visiveis)
-    mais = _e_mais(len(recs), len(visiveis))
-    resto = f'<p class="bl-mini">Recomendações{mais} nas próximas páginas.</p>' if mais else ""
-    return f'<h2 class="bl-tit">O que fazer primeiro</h2><ol class="bl-prio">{linhas}</ol>{resto}'
-
-
 def _exemplos(itens):
     return f'<span>{_e(_legivel(itens[0]))}{_e_mais(len(itens), 1)}</span>' if itens else ""
@@ -340,12 +280,9 @@
         return ""
     ordem = sorted(certs, key=lambda c: (c.get("dias") is None, c.get("dias") or 0, str(c.get("nome") or "")))
-    visiveis = ordem[:MAXIMO_DE_CERTIFICADOS]
     linhas = ""
-    for c in visiveis:
+    for c in ordem:
         tom, texto = _validade(c.get("dias"))
-        linhas += f'<div><span class="bl-n">{_e(c.get("nome"))}</span><b class="bl-c-{tom}">{texto}</b></div>'
-    mais = _e_mais(len(certs), len(visiveis))
-    resto = f'<p class="bl-mini">Certificados{mais} nas próximas páginas.</p>' if mais else ""
-    return f'<h2 class="bl-tit">Certificados</h2><div class="bl-cert">{linhas}</div>{resto}'
+        linhas += f'<li><span class="bl-n">{_e(c.get("nome"))}</span><b class="bl-c-{tom}">{texto}</b></li>'
+    return painel("Certificados", "validade de cada endereço", f'<ul class="bl-cert">{linhas}</ul>', cheio=True)
 
 
@@ -354,9 +291,14 @@
 
 
-def _resumo_da_saude(sistemas):
+def contar_estados(sistemas):
     conta = {}
     for servicos in sistemas.values():
         tom = TOM_ESTADO[_pior(servicos)]
         conta[tom] = conta.get(tom, 0) + 1
+    return conta
+
+
+def _resumo_da_saude(sistemas):
+    conta = contar_estados(sistemas)
     partes = ((conta.get("ok"), "online"), (conta.get("warn"), "com atenção"), (conta.get("crit"), "fora do ar"),
               (conta.get("neutro"), "parado de propósito"))
@@ -414,5 +356,6 @@
 
 
-def saude_por_sistema(alvos, aceites, juntar_online=False, medidas=None):
+def sistemas_da_rodada(alvos, aceites):
+    """({nome: [(estado, réplicas, stack)]}, rótulo). Sem serviço nenhum, lista os endpoints."""
     varios = varios_alvos(alvos)
     rodada = [a for a in alvos if a.get("coletado", True)]
@@ -437,7 +380,9 @@
             sistemas.setdefault(no_alvo(alvo, rotulos.get(pilha, pilha), varios), []).append(
                 (estado_de(s, aceitos), s.get("replicas"), no_alvo(alvo, pilha, varios)))
-    rotulo = ("sistema", "sistemas")
-    if not sistemas:
-        sistemas, rotulo = _endpoints(rodada, aceites), ("endpoint", "endpoints")
+    return (sistemas, ("sistema", "sistemas")) if sistemas else (_endpoints(rodada, aceites), ("endpoint", "endpoints"))
+
+
+def saude_por_sistema(alvos, aceites, juntar_online=False, medidas=None):
+    sistemas, rotulo = sistemas_da_rodada(alvos, aceites)
     if not sistemas:
         return nao_medido("nenhum sistema foi medido nesta rodada")
@@ -470,17 +415,2 @@
     return (f'<div class="bl-naoviu"><p class="bl-nm"><b>Não medido:</b> {_e(lista)}.{_e(porque)} '
             'Isso não significa que estão bem.</p></div>')
-
-
-def _veredito(nota):
-    if nota["faixa"] == "bom" and nota.get("com_alerta"):
-        return "Serviços no ar, com alertas para acompanhar."
-    return VEREDITOS[nota["faixa"]]
-
-
-def render_capa(ctx, nota, resumo_html, faltou):
-    esquerda = _prioridades(ctx.get("recomendacoes") or [], ctx.get("achados") or [])
-    direita = _mudou(ctx.get("historico") or {}, nota) + _certificados(ctx.get("certificados") or [])
-    corpo = f'<div class="bl-corpo"><div>{esquerda}</div><aside>{direita}</aside></div>' if esquerda or direita else ""
-    falta = _linha_do_que_faltou(faltou, ctx.get("motivo_do_que_faltou")) if faltou else ""
-    return (f'<div class="bl-capa">{_hero(ctx, nota, resumo_html)}{_tendencias(ctx.get("tendencias") or {})}'
-            f'{corpo}{falta}</div>')
````

- [x] **Step 2: recalibrar o limite para a folha nova**

Aplique em `scripts/lib/orcamento_paginas.py`:

````diff
--- a/scripts/lib/orcamento_paginas.py
+++ b/scripts/lib/orcamento_paginas.py
@@ -1,5 +1,5 @@
 """Corte por contagem: determinístico, igual no HTML e no PDF, sem depender de Chromium."""
-LINHAS_POR_PAGINA = 26
-ORCAMENTO = 20 * LINHAS_POR_PAGINA
+LINHAS_POR_PAGINA = 20
+ORCAMENTO = 21 * LINHAS_POR_PAGINA
 FILAS_MAX = 8
 SEM_CORTE = {"baixos_em_contagem": False, "afetados_max": 40, "consumo_max": 10, "filas_max": None,
@@ -10,5 +10,5 @@
 
 def _linhas(c, afetados):
-    """Calibrado no PDF de uma rodada real: 26 linhas por página, e cada peso é o que o item ocupa."""
+    """Calibrado nas duas rodadas grandes de teste: 20 linhas por folha, e cada peso é o que o item ocupa."""
     filas = min(c.get("filas", 0), FILAS_MAX)
     consumo = min(c.get("consumo", 0), SEM_CORTE["consumo_max"])
@@ -17,5 +17,5 @@
             + 2 * c.get("nos", 0) + 3 * c.get("aceites", 0) + c.get("pendencias", 0)
             + c.get("urls", 0)
-            + 40 * c.get("servidores", 0) + 10 * c.get("servicos_host", 0) + 13 * c.get("cartoes", 0)
+            + 40 * c.get("servidores", 0) + 10 * c.get("servicos_host", 0) + 5 * c.get("observacoes", 0)
             + 2 * min(c.get("colecoes", 0), 8) + 6 * c.get("bancos_host", 0))
 
@@ -71,5 +71,5 @@
         r["juntar_online"] = True
         r["avisos"].append("Sistemas online foram agrupados em uma linha.")
-    if 3 * c.get("aceites", 0) + c.get("pendencias", 0) > ORCAMENTO / 2:
-        r["avisos"].append("O limite de 20 páginas foi ultrapassado para manter riscos aceitos e pendências.")
+    if _linhas(c, 8) > ORCAMENTO:
+        r["avisos"].append("O limite de 21 folhas pode ser ultrapassado: o relatório não corta mais do que isto.")
     return r
````

- [x] **Step 3: escrever as partes**

Crie `scripts/lib/partes.py`:

````python
"""As partes do relatório, na ordem do menu. Cada fato é explicado em uma parte só: o Início e "O que
fazer" resumem e apontam."""
from lib import capa, frases
from lib.blocos import render_bloco
from lib.blocos.fila import _estado as estado_da_fila
from lib.coletores.http import DIAS_DE_ALERTA
from lib.blocos.busca import STATUS
from lib.html_comum import _e, inteiro, medido, nao_medido, painel, percentual, plural
from lib.pagina import selo
from lib.limites_produto import LIMITE_DE_CONEXOES
from lib.regras import PARTE_DA_REGRA

COLUNAS = (("agora", "Agora"), ("semana", "Esta semana"), ("depois", "Quando der"))
CARTOES_POR_COLUNA = 3
NOMES = {"inicio": "Início", "fazer": "O que fazer", "sistemas": "Sistemas", "maquinas": "Máquinas",
         "sites": "Sites", "dados": "Filas e bancos", "cair": "Se cair", "seguranca": "Segurança",
         "ferramentas": "Ferramentas", "registro": "Registro"}


def _parte(ident, pergunta, resposta, estado, blocos, apoio="", fonte="", resumo=None):
    """`resumo` é o quadro da parte no Início: (o que é, número, legenda, desenho)."""
    return {"id": ident, "nome": NOMES[ident], "pergunta": pergunta, "resposta": resposta, "estado": estado,
            "apoio": f"<p>{apoio}</p>" if apoio else "", "blocos": [b for b in blocos if b], "fonte": fonte,
            "resumo": resumo}


def _urgencias(ctx, ident):
    return {a["urgencia"] for a in ctx["acoes"] if a["assunto"] == ident}


# ---------------------------------------------------------------- O que fazer
def _cartao(a):
    # o esforço de quem tem parte sai junto do comando, lá
    detalhe = " · ".join(x for x in (str(a.get("alvo") or ""), f'impacto {a["impacto"]}' if a.get("impacto") else "",
                                     f'esforço {a["esforco"]}' if a.get("esforco") and not a["parte"] else "") if x)
    if a["parte"]:
        fim = f'<a class="rl-ver" href="#{_e(a["ancora"])}">ver em {NOMES[a["parte"]]}</a>'
    else:
        fim = (f'<p>{_e(capa._legivel(a.get("porque")))}</p>'
               + (f'<pre>{_e(a["comando"])}</pre>' if a.get("comando") else "")
               + (f'<p><b>Como conferir:</b> {_e(a["conferir"])}</p>' if a.get("conferir") else ""))
    return (f'<li class="rl-cartao" data-inteiro><h4>{_e(capa._legivel(a.get("titulo")))}</h4>'
            f'<p class="bl-mini">{_e(detalhe)}</p>{fim}</li>')


def _coluna(chave, titulo, acoes):
    da_ia = [a for a in acoes if a["da_ia"]]
    problemas = [a for a in acoes if not a["da_ia"]]
    vagas = max(0, CARTOES_POR_COLUNA - len(da_ia))
    sobra = problemas[vagas:]
    mais = ""
    if sobra:
        onde = {}
        for a in sobra:
            onde[a["parte"]] = onde.get(a["parte"], 0) + 1
        links = ", ".join(f'<a href="#{p}">{n} em {NOMES[p]}</a>' for p, n in onde.items())
        mais = f'<li class="rl-mais">mais {len(sobra)}: {links}</li>'
    cartoes = "".join(_cartao(a) for a in da_ia + problemas[:vagas]) or '<li class="rl-mais">Nada aqui.</li>'
    return (f'<section class="rl-col rl-u-{chave}"><header data-cabeca><h3>{titulo}</h3><b>{len(acoes)}</b></header>'
            f'<ul>{cartoes}{mais}</ul></section>')


def _fazer(ctx):
    por = {chave: [a for a in ctx["acoes"] if a["urgencia"] == chave] for chave, _ in COLUNAS}
    colunas = "".join(_coluna(chave, titulo, por[chave]) for chave, titulo in COLUNAS)
    agora = len(por["agora"])
    return _parte("fazer", "O que fazer primeiro?", frases.fazer(agora, len(ctx["acoes"]) - agora),
                  frases.estado({a["urgencia"] for a in ctx["acoes"]}),
                  [f'<div class="rl-cols" data-colunas data-divide>{colunas}</div>'] if ctx["acoes"] else [],
                  "Cada ação leva à parte que explica o motivo e como fazer.", "auditoria")


# ---------------------------------------------------------------- os assuntos
def _sistemas(ctx):
    sistemas, _ = capa.sistemas_da_rodada(ctx["alvos"], ctx["aceites"])
    conta = capa.contar_estados(sistemas)
    juntos = ctx["corte"]["juntar_online"]
    visiveis = {n: s for n, s in sistemas.items() if not (juntos and capa._pior(s) == "online")}
    ordem = sorted(visiveis, key=lambda n: (capa.ORDEM_ESTADO.index(capa._pior(sistemas[n])), n))
    quadros = "".join(f'<li class="rl-q-{capa.TOM_ESTADO[capa._pior(sistemas[n])]}"><b>{_e(n)}</b>'
                      + (f'<span>{capa.ROTULO_ESTADO[capa._pior(sistemas[n])]}</span>'
                         if capa._pior(sistemas[n]) != "online" else "") + "</li>" for n in ordem)
    mapa = (f'<div class="rl-cx"><p class="rl-leg"><span class="rl-q-ok">No ar</span><span class="rl-q-warn">Pede atenção'
            f'</span><span class="rl-q-crit">Fora do ar</span><span class="rl-q-neutro">Parado de propósito</span></p>'
            f'<ul class="rl-quadros" data-divide>{quadros}</ul></div>') if quadros else ""
    nota = ctx["nota"] or {}
    pontos = "".join(f'<i class="rl-q-{tom}"></i>' for tom in ("crit", "warn", "neutro", "ok")
                     for _ in range(conta.get(tom, 0)))
    online = f'{nota["online"]} de {nota["base"]}' if nota else str(sum(conta.values()))
    return _parte("sistemas", "Está tudo funcionando?", frases.sistemas(conta),
                  frases.estado(_urgencias(ctx, "sistemas"), fora=bool(conta.get("crit")),
                                alerta=bool(conta.get("warn")), medida=bool(sistemas)),
                  [mapa, ctx["html"]["saude"], render_bloco("consumo", ctx["dados"]["consumo"]),
                   *ctx["problemas"]["sistemas"], ctx["html"]["outros"]],
                  capa._nomes_da_barra(capa._nomes_por_estado(ctx)) if nota else "", "Disponibilidade dos últimos 7 dias",
                  ("Os programas que você mantém", online, "serviços no ar", f'<span class="rl-pontos">{pontos}</span>'))


def _pior_uso(item):
    return max((item[c] for c in ("memoria", "disco", "cpu") if item.get(c) is not None), default=-1)


def _maquinas(ctx):
    dados = ctx["dados"]["maquinas"]
    itens = sorted(dados.get("itens") or [], key=lambda i: (-_pior_uso(i), str(i.get("nome"))))
    medidas = [i for i in itens if _pior_uso(i) >= 0]
    usos = [_pior_uso(i) for i in medidas]
    fora = any(str(n.get("estado") or "").lower() != "ready" for n in dados.get("nos") or [])
    barras = "".join(f'<i class="{"rl-alta" if u >= frases.USO_ALTO else ""}" style="height:{min(u, 100):.0f}%"></i>'
                     for u in usos[:12])
    resumo = ("Os servidores onde tudo roda", percentual(usos[0]), f'é o maior uso, em {medidas[0].get("nome")}',
              f'<span class="rl-barras">{barras}</span>') if usos else \
        ("Os servidores onde tudo roda", "—", "não medido", "")
    return _parte("maquinas", "Alguma máquina está cheia?", frases.maquinas(itens),
                  frases.estado(_urgencias(ctx, "maquinas"), fora=fora,
                                alerta=any(u >= 70 for u in usos), medida=bool(usos)),
                  [render_bloco("maquinas", dict(dados, itens=itens)), *ctx["problemas"]["maquinas"],
                   render_bloco("servidores", ctx["dados"]["servidores"])], "", ctx["fonte"], resumo)


def _parte_dos_acessos(itens, classes):
    """Percentual dos acessos que terminaram nestas classes de resposta; None sem medida."""
    status = [s for i in itens for s in i.get("status") or []]
    total = sum(s.get("valor") or 0 for s in status)
    return 100 * sum(s.get("valor") or 0 for s in status if str(s.get("chave"))[:1] in classes) / total if total else None


def _sites(ctx):
    itens = ctx["dados"]["entrada"].get("itens") or []
    urls = ctx["dados"]["urls"].get("geral") or []
    certo = _parte_dos_acessos(itens, "123")
    vencendo = sum(1 for c in ctx["certificados"] if c["dias"] is not None and c["dias"] <= DIAS_DE_ALERTA)
    fora = len(capa.enderecos_fora(ctx["alvos"], ctx["aceites"]))
    medidas = ([("erros", _parte_dos_acessos(itens, "5"))] + [("resposta", i.get("latencia")) for i in itens]
               + [("erros", u["pct_5xx"]) for u in urls] + [("resposta", u["p95_ms"]) for u in urls])
    fora_da_faixa = any(capa._tom_da_metrica(nome, v) != "ok" for nome, v in medidas if v is not None)
    faixa = ctx["html"]["faixa_de_resposta"]
    desenho = (f'<span class="rl-fita"><i style="flex:{certo:.1f}"></i><i style="flex:{100 - certo:.1f}"></i></span>'
               if certo is not None else "")
    if certo is not None:
        numero, legenda = percentual(certo), "dos acessos dão certo"
    elif urls:
        numero, legenda = inteiro(len(urls)), "URL medida" if len(urls) == 1 else "URLs medidas"
    else:
        numero, legenda = "—", "acessos não medidos"
    return _parte("sites", "As pessoas conseguem acessar?", frases.sites(certo, vencendo, fora, len(urls)),
                  frases.estado(_urgencias(ctx, "sites"), fora=bool(fora), alerta=bool(vencendo) or fora_da_faixa,
                                medida=bool(ctx["certificados"]) or any(v is not None for _, v in medidas)),
                  [render_bloco("entrada", ctx["dados"]["entrada"]), faixa, *ctx["problemas"]["sites"],
                   render_bloco("urls", ctx["dados"]["urls"]), capa._certificados(ctx["certificados"])], "", ctx["fonte"],
                  ("Endereços públicos", numero, legenda, desenho))


def _dados(ctx):
    filas = ctx["dados"]["fila"].get("filas") or []
    paradas = sum(1 for f in filas if estado_da_fila(f)[1] == "Parada")
    lentas = sum(1 for f in filas if estado_da_fila(f)[1] == "Lenta")
    bancos = ctx["dados"]["banco"].get("itens") or []
    buscas = [i for i in ctx["dados"]["busca"].get("itens") or [] if i.get("colecoes")]
    servicos = len(bancos) + len(ctx["dados"]["cache"].get("itens") or []) + len(buscas)
    fora_do_limite = (sum((b.get("uso") or 0) > LIMITE_DE_CONEXOES for b in bancos)
                      + sum((b.get("backup") or 0) > b.get("backup_max", 0) for b in bancos if b.get("backup") is not None)
                      + sum(STATUS.get(c.get("status"), ("ok",))[0] in ("warn", "crit") for i in buscas for c in i["colecoes"]))
    blocos = [render_bloco(p, ctx["dados"][p]) for p in ("fila", "banco", "cache", "busca") if p in ctx["papeis"]
              or ctx["dados"][p].get("itens")]
    if not any(blocos):
        blocos = [nao_medido("a skill não mede este tipo de sistema dentro do cluster")]
    if filas:
        numero, legenda = str(paradas), f"{'fila parada' if paradas == 1 else 'filas paradas'}, de {inteiro(len(filas))}"
    elif servicos:
        numero, legenda = str(servicos), "serviço de dados medido" if servicos == 1 else "serviços de dados medidos"
    else:
        numero, legenda = "—", "não medido"
    return _parte("dados", "As tarefas e os dados estão bem?", frases.dados(paradas, fora_do_limite, len(filas), servicos),
                  frases.estado(_urgencias(ctx, "dados"), alerta=bool(paradas or lentas or fora_do_limite),
                                medida=bool(filas or servicos)),
                  [*ctx["problemas"]["dados"], *blocos], "", ctx["fonte"], ("Tarefas e dados", numero, legenda, ""))


def _cair(ctx):
    itens = ctx["dados"]["falhas"].get("itens") or []
    return _parte("cair", "O que derruba mais coisas?", frases.cair(itens, ctx["mediu_falhas"]),
                  frases.estado(set(), alerta=bool(itens), medida=ctx["mediu_falhas"]),
                  # calculado e vazio não é "não medido": aí a frase grande já diz tudo
                  [render_bloco("falhas", ctx["dados"]["falhas"])] if itens or not ctx["mediu_falhas"] else [],
                  "", "inventário da rodada", ("O estrago se uma peça cair", str(len(itens)) if ctx["mediu_falhas"] else "—",
                                               "pontos sem reserva" if ctx["mediu_falhas"] else "não medido", ""))


def _seguranca(ctx):
    regras = {}
    for a in ctx["achados"]:
        if PARTE_DA_REGRA.get(a.get("regra")) == "seguranca":
            regras.setdefault(a["regra"], set()).add(a.get("severidade"))
    graves = sum(1 for s in regras.values() if s & {"critical", "high"})
    mediu = ctx["mediu_seguranca"]
    return _parte("seguranca", "Alguém poderia entrar?", frases.seguranca(graves, len(regras) - graves, mediu),
                  frases.estado(_urgencias(ctx, "seguranca"), alerta=bool(regras), medida=mediu),
                  ctx["problemas"]["seguranca"] if mediu else [nao_medido("a configuração dos serviços não foi lida nesta rodada")],
                  "", "configuração dos serviços",
                  ("Configurações arriscadas", str(len(regras)) if mediu else "—",
                   f"{graves} de gravidade alta" if mediu else "não medido", ""))


# ---------------------------------------------------------------- ferramentas e registro
def _ferramenta(f):
    if f["sem_dados"]:
        return painel(f["nome"], plural(f["lidas"], "leitura", "leituras"),
                      f'<div class="bl-livre">{nao_medido(f["sem_dados"])}</div>', cheio=True)
    itens = ""
    for o in f["observacoes"]:
        direita = (f'<div class="rl-faz"><h4>O que ajustar</h4><p>{_e(o["ajuste"])}</p>'
                   + (f'<h4>Como conferir</h4><p>{_e(o["conferir"])}</p>' if o.get("conferir") else "") + "</div>"
                   ) if o.get("ajuste") else ""
        itens += (f'<li class="rl-par{"" if direita else " rl-so"}" data-inteiro><div class="rl-prob"><h4>{_e(o["titulo"])}</h4>'
                  f'<p>{_e(o["porque"])}</p><p class="bl-mini">leitura {o["leitura"]}: {_e(o["caminho"])}</p></div>{direita}</li>')
    sobra = f'<p class="bl-mini">mais {f["sobra"]} no report.json</p>' if f["sobra"] else ""
    return painel(f["nome"], plural(f["lidas"], "leitura", "leituras"),
                  f'<div class="bl-livre" data-divide><p>{_e(f["resumo"])}</p><ul class="rl-pares">{itens}</ul>{sobra}</div>',
                  cheio=True)


def _ferramentas(ctx):
    todas = ctx["ferramentas"]
    ajustes = sum(1 for f in todas for o in f["observacoes"] if o.get("ajuste"))
    lidas = [f for f in todas if not f["sem_dados"]]
    return _parte("ferramentas", "O que as suas ferramentas mostram?", frases.ferramentas(ajustes, len(lidas)),
                  frases.estado(_urgencias(ctx, "ferramentas"), alerta=bool(ajustes), medida=bool(lidas)),
                  [_ferramenta(f) for f in todas], "", ", ".join(f["nome"] for f in todas),
                  ("O que você citou", str(ajustes), "ajustes sugeridos", ""))


def _registro(ctx):
    aceites = ctx["aceites"]
    vencidos = sum(1 for a in aceites if a.get("vencido"))
    h = ctx["html"]
    fora_do_menu = [f"<li>{NOMES[i]}: {_e(motivo)}</li>" for i, motivo in ctx["nao_se_aplica"].items()]
    return _parte("registro", "O que ficou combinado e o que faltou ver?", frases.registro(len(aceites), vencidos),
                  frases.estado(set(), alerta=bool(vencidos)),
                  [f'<div class="rl-cx" data-divide><h3 id="riscos-aceitos">Riscos aceitos</h3>{h["aceites"]}</div>',
                   f'<div class="rl-cx" data-divide><h3 id="o-que-falta-declarar">O que falta declarar</h3>{h["pendencias"]}</div>',
                   (f'<div class="rl-cx"><h3>Partes que não se aplicam</h3><ul class="bl-baixos">{"".join(fora_do_menu)}</ul></div>'
                    if fora_do_menu else ""),
                   h["divergencias"], h["alvos"], h["esperados"], h["papel"]], "", "alvos.toml e a rodada",
                  ("Decisões suas", str(len(aceites)), "riscos aceitos", ""))


# ---------------------------------------------------------------- Início
def _quadro(p):
    o_que_e, numero, legenda, desenho = p["resumo"]
    return (f'<a class="rl-tl rl-t-{p["id"]} rl-e-{p["estado"]}" href="#{p["id"]}" data-inteiro><span class="rl-th">{p["nome"]}{selo(p["estado"])}</span>'
            f'<span class="rl-de">{_e(o_que_e)}</span><b>{_e(numero)}</b><span>{_e(legenda)}</span>{desenho}</a>')


def _fazer_agora(ctx):
    agora = [a for a in ctx["acoes"] if a["urgencia"] == "agora"]
    linhas = "".join(f'<span class="rl-ln"><b>{n}</b><span>{_e(capa._legivel(a.get("titulo")))}'
                     f'<small>{_e(a.get("alvo"))}</small></span></span>' for n, a in enumerate(agora[:3], 1))
    resto = len(ctx["acoes"]) - len(agora[:3])
    return (f'<a class="rl-tl rl-t-fazer{"" if agora else " rl-calmo"}" href="#fazer" data-inteiro><span class="rl-th">Fazer agora</span>'
            f'<span class="rl-de">{"O que causa falha hoje" if agora else "Nada urgente nesta rodada"}</span>{linhas}'
            + (f'<span class="rl-ver">mais {resto} na lista</span>' if resto else "") + "</a>")


def _inicio(ctx, partes):
    nota = ctx["nota"]
    agora = sum(1 for a in ctx["acoes"] if a["urgencia"] == "agora")
    quadros = "".join(_quadro(p) for p in partes if p["resumo"])
    faltou = (capa._linha_do_que_faltou(ctx["faltou"], ctx["motivo_do_que_faltou"]) if ctx["faltou"] else "")
    avisos = f'<p class="bl-aviso">{_e(" ".join(ctx["corte"]["avisos"]))}</p>' if ctx["corte"]["avisos"] else ""
    porque = (capa._por_que(nota, capa._nomes_por_estado(ctx)) if nota
              else nao_medido("nenhum serviço foi medido nesta rodada"))
    mudou = capa._mudou(ctx["historico"] or {}, nota)
    p = _parte("inicio", "Como está a infraestrutura?", frases.inicio(nota, agora),
               {"bom": "ok", "atencao": "atencao", "critico": "agir"}[nota["faixa"]] if nota else "sem_medida",
               [capa._tendencias(ctx["tendencias"]), f'<div class="rl-grade" data-divide>{_fazer_agora(ctx)}{quadros}</div>',
                f'<div class="rl-cx rl-nota">{porque}{mudou}</div>', ctx["html"]["balanco"], avisos, ctx["html"]["fora"], faltou],
               "", "todas as fontes da rodada")
    p["apoio"] = ctx["resumo_html"] + capa._contexto(ctx)
    p["anel"] = capa._anel(nota) if nota else ""
    return p


def montar_partes(ctx):
    montadores = {"sistemas": _sistemas, "maquinas": _maquinas, "sites": _sites, "dados": _dados, "cair": _cair,
                  "seguranca": _seguranca, "ferramentas": _ferramentas}
    partes = [monta(ctx) for ident, monta in montadores.items() if ident not in ctx["nao_se_aplica"]]
    partes.append(_registro(ctx))
    return [_inicio(ctx, partes), _fazer(ctx), *partes]
````

- [x] **Step 4: conferir a importação**

Rode: `python3 -c "import sys; sys.path.insert(0, 'scripts'); import lib.partes"`
Esperado: nenhuma saída. O teste vem na Task 7, que liga as partes ao gerador.

---

### Task 7: ligar tudo no gerador

**Arquivos:**
- Alterar: `scripts/build_report.py`
- Teste: `tests/test_partes.py`
- Teste: `tests/test_estados_das_partes.py`
- Teste: `tests/test_nada_some.py`

**Depende de:** Task 6

**Contrato que esta task publica:** `_montar(report, trilha) -> (partes, gerado_em)`; `_pagina(partes, gerado_em, folhas) -> str`; `_gerar_pdf(chrome, pagina, destino) -> motivo|None`; `_folhas_do_pdf(caminho) -> (prometidas, páginas)`; `render_html_v3(report, trilha)` continua existindo

A página de apoio do PDF fica na pasta da rodada, com nome imprevisível e permissão 0600, e é apagada sempre, inclusive em erro.

- [x] **Step 1: escrever o teste que falha**

Crie `tests/test_partes.py`:

````python
# tests/test_partes.py
"""O relatório por assunto: ordem das partes, cada fato uma vez, e nada do report.json some."""
import html as html_mod
import json
import re

import pytest

import build_report as br
from lib import report as report_mod
from tests.fixtures.relatorio_grande import relatorio_grande
from tests.fixtures.relatorio_host import relatorio_com_hosts


def pagina(report):
    return br.render_html_v3(report)


def parte(texto, ident):
    return re.search(rf'<section class="pt" id="{ident}">.*?</section>(?=<section class="pt"|</main>)', texto, re.S)[0]


def ids(texto):
    return re.findall(r'<section class="pt" id="(\w+)"', texto)


@pytest.fixture(scope="module")
def grande():
    return pagina(relatorio_com_hosts(relatorio_grande()))


def test_partes_na_ordem_do_menu(grande):
    esperada = ["inicio", "fazer", "sistemas", "maquinas", "sites", "dados", "cair", "seguranca", "registro"]

    assert ids(grande) == esperada
    assert re.findall(r'<a href="#(\w+)"', re.search(r"<nav.*?</nav>", grande, re.S)[0]) == esperada


def test_rodada_so_com_endpoint_tira_o_que_nao_existe_e_diz_por_que():
    site = {**report_mod.novo_alvo("site", "http", "https://site.exemplo.test"), "saude": "🟢", "fatos": {"codigo": 200}}

    texto = pagina({**report_mod.novo("2026-12-30T10:00:00Z"), "alvos": [site]})

    assert ids(texto) == ["inicio", "fazer", "sistemas", "sites", "registro"]
    assert "Máquinas: nenhum servidor nem cluster nesta rodada" in parte(texto, "registro")


def test_toda_recomendacao_e_todo_risco_aceito_aparecem(grande):
    r, texto = relatorio_com_hosts(relatorio_grande()), html_mod.unescape(grande)

    for rec in r["recomendacoes"]:
        assert rec["titulo"] in texto and rec["comando"] in texto
    assert parte(grande, "registro").count("Decisão registrada pelo dono") == len(r["aceites"])


def test_cada_problema_e_explicado_uma_vez_e_o_link_chega_nele(grande):
    explicados = re.findall(r'<article class="rl-problema[^"]*" id="regra-([^"]+)"', grande)

    assert explicados and len(explicados) == len(set(explicados))
    assert set(re.findall(r'href="#([^"]+)"', grande.split("</symbol>")[-1])) <= set(re.findall(r'id="([^"]+)"', grande))
    assert 'id="regra-disco_quase_cheio"' in parte(grande, "maquinas")
    assert 'id="regra-backup_atrasado"' in parte(grande, "dados")


def test_como_fazer_da_ia_e_como_conferir_ficam_no_problema():
    r = relatorio_grande()
    r["recomendacoes"] = [{"regra": "fila_sem_consumidor", "titulo": "Ligar o consumidor", "porque": "a fila cresce",
                           "comando": "docker service scale loja_fila=2", "conferir": "a fila volta a zero", "impacto": "alto"}]

    texto = pagina(r)

    assert "docker service scale loja_fila=2" in parte(texto, "dados") and "a fila volta a zero" in parte(texto, "dados")
    assert "docker service scale loja_fila=2" not in parte(texto, "fazer")


def test_resumo_do_que_fazer_nao_diz_que_o_urgente_pode_esperar(grande):
    assert "podem esperar" not in parte(grande, "inicio")


def test_quadro_de_sistemas_tem_a_cor_do_estado(grande):
    assert re.search(r'class="rl-tl rl-t-sistemas rl-e-agir"', grande)


@pytest.mark.parametrize("folhas", [False, True])
def test_segredo_nos_campos_novos_nao_chega_ao_html_nem_a_pagina_do_pdf(folhas):
    senha = "s3nh4" + "-plantada"
    r = relatorio_grande()
    r["recomendacoes"] = [{"titulo": "x", "porque": "y", "conferir": f"DB_PASSWORD={senha}"}]
    grafana = report_mod.novo_alvo("grafana", "ferramenta", "https://grafana.exemplo.test")
    r["alvos"].append(grafana)
    r["ferramentas"] = [{"alvo": "grafana", "resumo": "x", "observacoes": [
        {"titulo": "t", "porque": "p", "leitura": 1, "ajuste": f"API_TOKEN={senha}", "conferir": f"DB_PASSWORD={senha}"}]}]
    trilha = {"grafana": {"motivo": None, "leituras": [{"n": 1, "caminho": "/api/alerts", "motivo": None}]}}

    texto = br._pagina(*br._montar(r, trilha), folhas=folhas)

    assert "O que ajustar" in texto and "Como conferir" in texto and senha not in texto


PLANTADO = "<img src=x onerror=alert(1)>"


def rodada_com_marcacao():
    """Marcação em todo campo que a IA escreve: com problema à vista, sem regra, e na ferramenta."""
    campos = {c: PLANTADO for c in ("titulo", "porque", "comando", "impacto", "esforco", "conferir", "alvo")}
    r = relatorio_grande()
    r["recomendacoes"] = [{**campos, "urgencia": "agora"}, {**campos, "regra": "fila_sem_consumidor"}]
    achado = next(a for alvo in r["alvos"] for a in alvo["achados"] if a["severidade"] == "high")
    achado.update(objeto=PLANTADO, detalhe=PLANTADO, como_resolver={
        c: PLANTADO for c in ("por_que_importa", "como_resolver", "como_confirmar")})
    r["alvos"].append(report_mod.novo_alvo("grafana", "ferramenta", "https://grafana.exemplo.test"))
    r["ferramentas"] = [{"alvo": "grafana", "resumo": PLANTADO, "observacoes": [
        {c: PLANTADO for c in ("titulo", "porque", "ajuste", "conferir")} | {"leitura": 1}]}]
    return r, {"grafana": {"motivo": None, "leituras": [{"n": 1, "caminho": f"/api/{PLANTADO}", "motivo": None}]}}


@pytest.mark.parametrize("folhas", [False, True])
def test_marcacao_escrita_pela_ia_sai_como_texto_no_html_e_na_pagina_do_pdf(folhas):
    texto = br._pagina(*br._montar(*rodada_com_marcacao()), folhas=folhas)

    assert "<img" not in texto and texto.count("&lt;img") >= 15


def test_recomendacao_de_problema_so_em_contagem_fica_inteira_no_cartao(grande):
    r = relatorio_grande()
    r["recomendacoes"] = [{"regra": "OPS_NO_LIMITS", "titulo": "Limitar", "porque": "protege o nó", "comando": "docker service update x"}]

    fazer = parte(pagina(r), "fazer")

    assert "protege o nó" in fazer and "docker service update x" in fazer


@pytest.mark.parametrize("folhas", [False, True])
def test_pagina_nao_busca_nada_na_rede(folhas):
    texto = br._pagina(*br._montar(relatorio_grande(), {}), folhas=folhas)

    assert re.findall(r'(?:src|href)="https?:[^"]*"|url\(["\']?https?:', texto) == []


def test_urgencia_invalida_sai_com_codigo_2_e_sem_relatorio(tmp_path):
    r = relatorio_grande()
    r["recomendacoes"][0]["urgencia"] = "ontem"
    (tmp_path / "report.json").write_text(json.dumps(r), encoding="utf-8")

    assert br.main(["--dir", str(tmp_path), "--formato", "html"]) == 2
    assert not (tmp_path / "relatorio.html").exists()


@pytest.mark.parametrize("campo", ["ajuste", "conferir"])
def test_campo_invalido_da_ferramenta_diz_qual_observacao_sem_repetir_o_conteudo(campo):
    observacao = {"titulo": "t", "porque": "p", "leitura": 1}
    r = {"ferramentas": [{"alvo": "grafana", "observacoes": [observacao, {**observacao, campo: ["conteudo-x"]}]}],
         "alvos": [report_mod.novo_alvo("grafana", "ferramenta", "https://grafana.exemplo.test")]}

    with pytest.raises(ValueError, match=f"`{campo}` da observação 2 de 'grafana'") as erro:
        br._conferir_ferramentas(r, {"grafana": {"motivo": None, "leituras": [{"n": 1, "motivo": None}]}})

    assert "conteudo-x" not in str(erro.value)


def test_nota_parcial_se_declara():
    r = relatorio_grande()
    r["nota_geral"] = {"valor": 79, "faixa": "atencao", "parcial": True, "online": 57, "base": 57, "teto": 79, "parcelas": {}}

    assert "Nota parcial" in parte(pagina(r), "inicio")
````

Crie `tests/test_estados_das_partes.py`:

````python
# tests/test_estados_das_partes.py
"""A cor e a frase da parte nunca contradizem o bloco logo abaixo: medida ruim não sai verde, e o que
não foi medido não sai como "está bem"."""
import re

import pytest

import build_report as br
from lib import partes, report as report_mod
from tests.fixtures.relatorio_grande import relatorio_grande


def contexto(**campos):
    papeis = ("entrada", "urls", "fila", "banco", "cache", "busca", "falhas")
    dados = {**{p: {"motivo": "sem fonte"} for p in papeis}, **campos.pop("dados", {})}
    return {"dados": dados, "acoes": [], "alvos": [], "aceites": [], "certificados": [], "papeis": set(), "fonte": "x",
            "achados": [], "problemas": {p: [] for p in ("sites", "dados", "seguranca")}, "html": {"faixa_de_resposta": ""},
            "mediu_seguranca": True, "mediu_falhas": True, **campos}


def entrada(ok, erros):
    return {"entrada": {"itens": [{"nome": "site", "status": [{"chave": "200", "valor": ok}, {"chave": "500", "valor": erros}]}]}}


URLS = {"urls": {"geral": [{"nome": "a.test/x", "pct_5xx": 0, "p95_ms": 5}], "motivo": None}}
BANCO = {"nome": "pg", "uso": 40, "backup": 1, "backup_max": 2}


@pytest.mark.parametrize("dados, estado, frase", [
    (entrada(60, 40), "atencao", "60% dos acessos dão certo."),
    (entrada(1000, 1), "ok", "100% dos acessos dão certo."),
    (URLS, "ok", "1 URL medida."),
    ({"urls": {"geral": [{"nome": "a.test/x", "pct_5xx": 9, "p95_ms": 5}]}}, "atencao", "1 URL medida."),
    ({}, "sem_medida", "Os acessos não foram medidos.")])
def test_sites(monkeypatch, dados, estado, frase):
    monkeypatch.setattr(partes, "render_bloco", lambda papel, d: "")

    parte = partes._sites(contexto(dados=dados))

    assert (parte["estado"], parte["resposta"]) == (estado, frase)


@pytest.mark.parametrize("dados, estado, frase", [
    ({"banco": {"itens": [BANCO]}}, "ok", "1 serviço de dados medido."),
    ({"banco": {"itens": [{**BANCO, "uso": 95}]}}, "atencao", "1 medida fora do limite."),
    ({"banco": {"itens": [{**BANCO, "uso": 95, "backup": 9}]}}, "atencao", "2 medidas fora do limite."),
    ({"busca": {"itens": [{"nome": "q", "colecoes": [{"nome": "c", "status": "red"}]}]}}, "atencao", "1 medida fora do limite."),
    ({"busca": {"itens": [{"nome": "q", "colecoes": None}]}}, "sem_medida", "Filas e bancos não foram medidos."),
    ({"cache": {"itens": [{"nome": "r", "acerto": 90}]}}, "ok", "1 serviço de dados medido.")])
def test_filas_e_bancos(dados, estado, frase):
    parte = partes._dados(contexto(dados=dados))

    assert (parte["estado"], parte["resposta"]) == (estado, frase)


def test_parte_de_dados_sem_nenhum_bloco_diz_o_motivo():
    assert "Não medido" in "".join(partes._dados(contexto(papeis={"busca"}))["blocos"])


@pytest.mark.parametrize("monta, medida, estado, frase", [
    (partes._seguranca, "mediu_seguranca", "sem_medida", "A segurança não foi medida."),
    (partes._cair, "mediu_falhas", "sem_medida", "Os pontos de falha não foram medidos.")])
def test_sem_medida_nao_vira_esta_bem_e_tem_motivo(monta, medida, estado, frase):
    parte = monta(contexto(**{medida: False}))

    assert (parte["estado"], parte["resposta"]) == (estado, frase)
    assert "Não medido" in "".join(parte["blocos"])


def test_falhas_calculadas_e_vazias_nao_dizem_nao_medido():
    parte = partes._cair(contexto())

    assert parte["estado"] == "ok" and "Não medido" not in "".join(parte["blocos"])


def test_rodada_so_de_servidor_nao_afirma_nada_sobre_seguranca():
    host = {**report_mod.novo_alvo("banco-01", "host", "ssh: banco-01"), "saude": "🟡", "achados": [
        {"regra": "disco_quase_cheio", "severidade": "high", "objeto": "banco-01", "alvo": "banco-01"}]}

    texto = br.render_html_v3({**report_mod.novo("2026-12-30T10:00:00Z"), "alvos": [host]})

    assert 'id="seguranca"' not in texto and "Segurança: a skill só confere em cluster" in texto


def test_cluster_que_nao_respondeu_mostra_seguranca_como_nao_medida():
    r = relatorio_grande()
    r["alvos"] = [{**report_mod.novo_alvo("aurora", "docker", "context: aurora"), "saude": "⚪"}]

    texto = br.render_html_v3(r)

    assert re.search(r'id="seguranca"><header class="pt-f rl-e-sem_medida">.*?A segurança não foi medida', texto, re.S)


@pytest.mark.parametrize("monta, dados, numero, legenda", [
    (partes._sites, URLS, "1", "URL medida"),
    (partes._sites, {}, "—", "acessos não medidos"),
    (partes._dados, {"banco": {"itens": [BANCO]}}, "1", "serviço de dados medido"),
    (partes._dados, {}, "—", "não medido")])
def test_quadro_do_inicio_diz_o_mesmo_que_a_parte(monkeypatch, monta, dados, numero, legenda):
    monkeypatch.setattr(partes, "render_bloco", lambda papel, d: "")

    assert monta(contexto(dados=dados))["resumo"][1:3] == (numero, legenda)
````

Crie `tests/test_nada_some.py`:

````python
# tests/test_nada_some.py
"""Cada texto do relatório 0.24.0 continua no novo. Os retratos em `fixtures/golden/` foram gravados
antes da troca e NÃO se regravam: são o único registro do que o relatório antigo dizia."""
import html
import re
from pathlib import Path

import pytest

import build_report as br
from tests.fixtures.relatorio_docker import relatorio_docker
from tests.fixtures.relatorio_grande import relatorio_grande
from tests.fixtures.relatorio_host import relatorio_com_hosts

GOLDEN = Path(__file__).parent / "fixtures" / "golden"
# texto que saiu: motivo. O que não estiver aqui e sumir é conteúdo perdido.
SAIU = {
    r"Saúde por sistema|Detalhes técnicos|por tipo de sistema|Problemas|cada um explicado uma vez|Problemas e o que fazer"
    r"|riscos aceitos e o que falta declarar|Outras recomendações|Recomendações e mais \d+ nas próximas páginas\.":
        "título de seção antiga: as partes novas têm outros nomes",
    r"Nota geral.*|Crítico|Quase tudo no ar, com pontos que pedem atenção\.|Há falha grave que exige ação agora\.":
        "veredito: virou a frase grande; nota parcial e limite estão em \"Por que esta nota\"",
    r"Fonte da regra|alvo aurora|2 medidos|Conexões:": "rótulo sem dado: a regra, o alvo e a medida continuam",
    r"Fonte das medidas: .*": "foi para o rodapé de cada parte",
    r"Prioridade \d · esforço \w+": "a ordem virou coluna de urgência; o esforço continua",
    r"perguntas · um motivo só|\S+ · app\.disponibilidade_7d": "a pergunta é dita uma vez, com os nomes embaixo",
    r"4 problemas nos servidores|ver todos os passos|banco-01 · \w+": "índice e cartões repetidos dos servidores",
    r"\d+ ocorrências?\. .+|1 ocorrência\.": "resumo do problema na capa: contagem e motivo estão no problema",
    r"Serviços: .*": "a frase ganhou \"Nota parcial\" no meio",
    r"Pontos únicos de falha|Serviços web|URLs mais acessadas|nenhum ponto de falha calculado|nenhum proxy mediu URLs.*"
    r"|nenhuma fila respondeu nesta rodada": "só na rodada de servidor: a parte não se aplica, e o Registro diz",
}


def trechos(texto):
    """Os pedaços de texto entre marcações, sem espaço repetido."""
    texto = re.sub(r"<(script|style|svg)\b.*?</\1>", " ", texto, flags=re.S)
    return {" ".join(html.unescape(t).split()) for t in re.split(r"<[^>]+>", texto)} - {""}


@pytest.mark.parametrize("nome, montar", [
    ("grande", relatorio_grande), ("docker", relatorio_docker), ("host", relatorio_com_hosts)])
def test_texto_do_relatorio_antigo_continua_no_novo(nome, montar):
    antigo = trechos((GOLDEN / f"relatorio_{nome}.body.html").read_text(encoding="utf-8"))
    novo = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", br.render_html_v3(montar()))).split())

    assert sorted(t for t in antigo if t not in novo and not any(re.fullmatch(p, t) for p in SAIU)) == []


def test_problema_sem_ficha_ainda_diz_por_que_importa():
    r = relatorio_docker()
    for achado in (a for alvo in r["alvos"] for a in alvo["achados"]):
        achado["como_resolver"] = {}

    assert "o Swarm só sabe se o processo existe" in br.render_html_v3(r)
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_partes.py tests/test_estados_das_partes.py tests/test_nada_some.py`
Esperado: FALHA: `_montar` não existe, e o modelo não tem mais `%%CAPA%%`

- [x] **Step 3: ligar as partes ao gerador**

Aplique em `scripts/build_report.py`:

````diff
--- a/scripts/build_report.py
+++ b/scripts/build_report.py
@@ -16,4 +16,5 @@
 import subprocess
 import sys
+import tempfile
 from collections import Counter
 
@@ -24,6 +25,7 @@
 from lib.html_comum import _e
 from lib.redact import scrub_text
-from lib.regras import esperada
+from lib.regras import PARTE_DA_REGRA, esperada
 from lib.rule_meta import meta as rule_meta
+from lib.urgencia import conferir_recomendacoes
 
 TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
@@ -691,6 +693,6 @@
             and all(isinstance(o, dict) and all(isinstance(o.get(k), str) and o[k].strip() for k in ("titulo", "porque"))
                     for o in f.get("observacoes") or []) for f in escritas):
-        raise ValueError("ferramentas: é uma lista de {alvo, resumo, observacoes: [{titulo, porque, leitura}]}, "
-                         "com título e motivo preenchidos em cada observação")
+        raise ValueError("ferramentas: é uma lista de {alvo, resumo, observacoes: [{titulo, porque, leitura, "
+                         "ajuste?, conferir?}]}, com título e motivo preenchidos em cada observação")
     for f in escritas:
         nome = f.get("alvo")
@@ -699,5 +701,8 @@
         citadas.remove(nome)
         com_corpo = {x["n"] for x in trilha.get(nome, {}).get("leituras", []) if not x["motivo"]}
-        for o in f.get("observacoes") or []:
+        for n, o in enumerate(f.get("observacoes") or [], 1):
+            for campo in ("ajuste", "conferir"):
+                if not isinstance(o.get(campo) or "", str):
+                    raise ValueError(f"ferramentas: `{campo}` da observação {n} de {nome!r} precisa ser texto")
             if type(o.get("leitura")) is not int or o["leitura"] not in com_corpo:
                 raise ValueError(f"ferramentas: a observação {o.get('titulo')!r} de {nome!r} cita a leitura "
@@ -731,7 +736,8 @@
                 raise ValueError(f"a trilha {f.name} está corrompida: comece outra rodada") from None
     _conferir_ferramentas(report, trilha)
-    pagina = render_html_v3(report, trilha)
+    conferir_recomendacoes(report.get("recomendacoes"))
+    partes, gerado_em = _montar(report, trilha)
     with open(html_path, "w", encoding="utf-8") as f:
-        f.write(pagina)
+        f.write(_pagina(partes, gerado_em, folhas=False))
 
     pdf_path, pdf_motivo = None, None
@@ -743,17 +749,6 @@
         else:
             destino = os.path.join(out_dir, "relatorio.pdf")
-            try:
-                subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox",
-                                "--no-pdf-header-footer", f"--print-to-pdf={destino}",
-                                f"file://{os.path.abspath(html_path)}"],
-                               check=True, capture_output=True, timeout=PDF_TIMEOUT)
-                pdf_path = destino
-            except subprocess.TimeoutExpired:
-                # Relatório grande demais para o tempo dado. Dizer "sem Chromium" aqui mandaria
-                # o operador instalar o que já está instalado.
-                pdf_motivo = (f"o Chromium passou de {PDF_TIMEOUT}s convertendo a página e o "
-                              f"tempo esgotou — o HTML está pronto.")
-            except (subprocess.SubprocessError, OSError) as erro:
-                pdf_motivo = f"a conversão falhou: {type(erro).__name__}: {erro}"
+            pdf_motivo = _gerar_pdf(chrome, _pagina(partes, gerado_em, folhas=True), destino)
+            pdf_path = None if pdf_motivo else destino
     return {"html": html_path, "pdf": pdf_path, "pdf_motivo": pdf_motivo}
 
@@ -1527,20 +1522,4 @@
 
 
-def _bloco_remediacao(cr):
-    """Os blocos do catalogo, na ordem em que a duvida aparece: o que fazer, como conferir e
-    quando NAO fazer. O catalogo e versionado e revisado em pull request — nada aqui e
-    escrito na hora.
-    """
-    if not cr:
-        return ('<p class="bl-mini">Esta regra ainda não tem ficha de remediação em '
-                '<code>references/remediacao/</code>.</p>')
-    partes = []
-    for chave, rotulo in (("como_resolver", "O que fazer"), ("como_confirmar", "Como conferir"),
-                          ("quando_nao_fazer", "Quando não fazer")):
-        if cr.get(chave):
-            partes.append(f'<h4>{rotulo}</h4>{_rich(cr[chave])}')
-    return "".join(partes)
-
-
 TOM_DA_SEVERIDADE = {"critical": "crit", "high": "crit", "medium": "warn"}
 
@@ -1559,23 +1538,31 @@
 
 def _achado_bloco(regra, itens, completo, limite=None, recomendacoes=()):
-    """Um problema, na ordem do mockup: a esquerda o que significa e o que fazer, a direita
-    quem foi afetado. `completo` traz a explicacao de por que importa."""
-    cr = next((a.get("como_resolver") for a in itens if a.get("como_resolver")), None)
-    titulo = (cr or {}).get("titulo") or rule_meta(regra).get("label", regra)
+    """Um problema: à esquerda o que é e quem foi afetado, à direita como fazer e como conferir."""
+    cr = next((a.get("como_resolver") for a in itens if a.get("como_resolver")), None) or {}
     pior = min((a.get("severidade") for a in itens),
                key=lambda sv: ORDEM_SEVERIDADE.index(sv) if sv in ORDEM_SEVERIDADE else 9)
-    nivel = (f'<span class="bl-nivel bl-nivel-{TOM_DA_SEVERIDADE.get(pior, "ok")}">'
-             f'{_e(ROTULO_SEVERIDADE.get(pior, pior))}</span>')
     # a frase que vale para TODAS as ocorrencias e escrita aqui, uma vez, antes da lista
     comum = _detalhe_comum(itens)
-    frase = f'<p class="detalhe-da-regra">{_e(comum)}</p>' if comum else ""
-    significa = (f'<h4>O que significa</h4>{_rich(cr["por_que_importa"])}'
-                 if completo and cr and cr.get("por_que_importa") else "")
-    esquerda = frase + significa + _bloco_remediacao(cr) + _comandos(recomendacoes)
-    direita = (f'<h4>Afetados: {_plural(len(itens), "ocorrência", "ocorrências")}</h4>'
-               + _ocorrencias(itens, limite, detalhe_na_regra=bool(comum))
-               + f'<h4>Fonte da regra</h4><p class="bl-mini regra">{_e(regra)}</p>')
-    return (f'<article class="bl-prob" id="regra-{_e(regra)}">{nivel}<h3>{_e(titulo)}</h3>'
-            f'<div class="bl-pgrid"><div>{esquerda}</div><div>{direita}</div></div></article>')
+    esquerda = f'<p class="detalhe-da-regra">{_e(comum)}</p>' if comum else ""
+    # regra sem ficha não pode ficar sem motivo: o do catálogo é curto, mas existe para toda regra
+    motivo = cr.get("por_que_importa") or rule_meta(regra).get("why")
+    if completo and motivo:
+        esquerda += f'<h4>O que significa</h4>{_rich(motivo)}'
+    esquerda += (f'<h4>Afetados: {_plural(len(itens), "ocorrência", "ocorrências")}</h4>'
+                 + _ocorrencias(itens, limite, detalhe_na_regra=bool(comum)))
+    if cr.get("quando_nao_fazer"):
+        esquerda += f'<h4>Quando não fazer</h4>{_rich(cr["quando_nao_fazer"])}'
+    esquerda += f'<p class="bl-mini regra">Regra {_e(regra)}</p>'
+    fazer = _rich(cr["como_resolver"]) if cr.get("como_resolver") else (
+        '<p>Esta regra ainda não tem ficha de remediação em <code>references/remediacao/</code>.</p>')
+    conferir = [_rich(cr["como_confirmar"])] if cr.get("como_confirmar") else []
+    conferir += [f'<p>{_e(r["conferir"])}</p>' for r in recomendacoes if r.get("conferir")]
+    direita = (f'<h4>Como fazer</h4>{_comandos(recomendacoes)}{fazer}'
+               + (f'<h4>Como conferir</h4>{"".join(conferir)}' if conferir else ""))
+    return (f'<article class="rl-problema rl-g-{TOM_DA_SEVERIDADE.get(pior, "ok")}" id="regra-{_e(regra)}" data-divide>'
+            f'<h3><span class="bl-nivel">{_e(ROTULO_SEVERIDADE.get(pior, pior))}</span>'
+            f'{_e(cr.get("titulo") or rule_meta(regra).get("label", regra))}</h3>'
+            f'<div class="rl-par" data-colunas><div class="rl-prob" data-divide>{esquerda}</div>'
+            f'<div class="rl-faz" data-divide>{direita}</div></div></article>')
 
 
@@ -1610,14 +1597,15 @@
     grupos = {}
     for m in mudos:
-        grupos.setdefault(str(m.get("motivo") or "—"), []).append(
-            f'{m.get("componente")} · {m.get("pergunta")}')
+        perguntas = grupos.setdefault(str(m.get("motivo") or "—"), {})
+        perguntas.setdefault(str(m.get("pergunta")), []).append(str(m.get("componente")))
     blocos = []
-    for motivo, itens in sorted(grupos.items(), key=lambda kv: (-len(kv[1]), kv[0])):
-        etiquetas = "".join(f'<span class="nome">{_e(i)}</span>' for i in sorted(itens))
-        blocos.append(f'<div class="motivo">'
-                      f'<p class="mt"><b class="n">{len(itens)}</b> '
-                      f'{"pergunta" if len(itens) == 1 else "perguntas"} · um motivo só'
-                      f'</p><p class="mtx">{_e(motivo)}</p>'
-                      f'<div class="nomes">{etiquetas}</div></div>')
+    for motivo, perguntas in sorted(grupos.items(), key=lambda kv: (-sum(map(len, kv[1].values())), kv[0])):
+        total = sum(map(len, perguntas.values()))
+        listas = "".join(
+            f'<p class="bl-mini">{_e(pergunta)}</p><div class="nomes">'
+            + "".join(f'<span class="nome">{_e(nome)}</span>' for nome in sorted(nomes)) + "</div>"
+            for pergunta, nomes in sorted(perguntas.items()))
+        blocos.append(f'<div class="motivo"><p class="mt">{_plural(total, "pergunta", "perguntas")}: '
+                      f'{_e(motivo)}</p>{listas}</div>')
     return "".join(blocos)
 
@@ -1706,30 +1694,4 @@
 
 
-def _recomendacao_inteira(ordem, r):
-    """Com o comando pronto — e so para EXIBIR. Quem decide aplicar e o dono, depois
-    de ler o 'quando nao fazer' da regra."""
-    cmd = f'<pre>{_e(r.get("comando"))}</pre>' if r.get("comando") else ""
-    # `alto` numa etiqueta e `medio` na coluna da direita eram duas palavras soltas:
-    # uma e IMPACTO, a outra e ESFORCO, e nada na pagina dizia qual era qual.
-    etiquetas = "".join(f'<span class="tag">{rotulo} {_e(v)}</span>'
-                        for rotulo, v in (("impacto", r.get("impacto")),
-                                          ("alvo", r.get("alvo"))) if v)
-    tags = f'<div class="tags">{etiquetas}</div>' if etiquetas else ""
-    # .rec e uma grade de TRES colunas: o numero, o miolo e o esforco a direita.
-    # Com dois filhos o miolo caia na coluna de 40px e saia uma palavra por linha.
-    return (f'<div class="rec{" top" if ordem == 1 else ""}">'
-            f'<span class="o n">{ordem}</span>'
-            f'<div><h4>{_e(r.get("titulo"))}</h4>'
-            f'<p>{_e(r.get("porque"))}</p>{tags}{cmd}</div>'
-            f'<span class="quando">esforço'
-            f'<em>{_e(r.get("esforco") or "—")}</em></span></div>')
-
-
-def _so_o_comando(ordem, r):
-    """Título e motivo já estão na capa: aqui fica o que ela não traz, ligado pelo número."""
-    esforco = f' · esforço {_e(r.get("esforco"))}' if r.get("esforco") else ""
-    return f'<div class="bl-cmd"><p class="bl-mini">Prioridade {ordem}{esforco}</p><pre>{_e(r.get("comando"))}</pre></div>'
-
-
 # `busca` fica de fora: no cluster ela não tem pergunta e segue em "Outros sistemas"; a do host
 # tem bloco próprio, e `_outros_papeis` já pula os alvos host.
@@ -1737,9 +1699,4 @@
 
 
-def _parte(ident, titulo, sub, corpo):
-    return (f'<section class="bl-parte" id="{_e(ident)}"><div class="bl-parte-t"><h2>{_e(titulo)}</h2>'
-            f'<span class="bl-mini">{_e(sub)}</span></div>{corpo}</section>')
-
-
 def _servicos_de(alvo):
     servicos = (alvo.get("fatos") or {}).get("services")
@@ -1870,8 +1827,8 @@
     def coluna(titulo, itens):
         linhas = "".join(f"<li>{_e(_legivel(i))}</li>" for i in itens)
-        return f"<div><h4>{titulo}</h4><ul>{linhas}</ul></div>" if linhas else ""
+        return f"<div data-divide><h4>{titulo}</h4><ul>{linhas}</ul></div>" if linhas else ""
     bons, ruins = pontos(alvos, nota, fortes, fracos)
     colunas = coluna("Pontos positivos", bons) + coluna("Pontos de atenção", ruins)
-    return painel("Pontos positivos e pontos de atenção", "", f'<div class="bl-livre bl-bal" id="pontos-positivos-e-de-atencao">{colunas}</div>',
+    return painel("Pontos positivos e pontos de atenção", "", f'<div class="bl-livre bl-bal" data-colunas data-divide>{colunas}</div>',
                   cheio=True) if colunas else ""
 
@@ -1906,15 +1863,16 @@
 
 def _problemas(achados, recomendacoes, corte):
-    baixos, corpo = [], ""
+    """{parte: [blocos]}: cada problema na parte do seu assunto."""
+    por_parte, baixos = {p: [] for p in dict.fromkeys(PARTE_DA_REGRA.values())}, {}
     for regra, itens in _agrupar_por_regra(_a_cobrar(achados)):
+        parte = PARTE_DA_REGRA.get(regra, "sistemas")
         if _so_em_contagem(itens, corte):
-            baixos.append((regra, len(itens)))
+            baixos.setdefault(parte, []).append(f"<li>{_e(rule_meta(regra).get('label', regra))}: {len(itens)}</li>")
             continue
         recs = [r for r in recomendacoes if r.get("regra") == regra]
-        corpo += _achado_bloco(regra, itens, completo=True, limite=corte["afetados_max"], recomendacoes=recs)
-    if baixos:
-        corpo += ('<ul class="bl-baixos">'
-                  + "".join(f"<li>{_e(rule_meta(r).get('label', r))}: {n}</li>" for r, n in baixos) + "</ul>")
-    return corpo
+        por_parte[parte].append(_achado_bloco(regra, itens, completo=True, limite=corte["afetados_max"], recomendacoes=recs))
+    for parte, linhas in baixos.items():
+        por_parte[parte].append(f'<ul class="bl-baixos">{"".join(linhas)}</ul>')
+    return por_parte
 
 
@@ -1928,30 +1886,4 @@
 
 
-def _texto_de_comando(texto):
-    return " ".join(html.unescape(str(texto)).split())
-
-
-def _comandos_exibidos(problemas):
-    """Comparar com o bloco inteiro, e não por trecho: `docker ps` não está dentro de `docker ps -a`."""
-    return {_texto_de_comando(t) for t in re.findall(r"<(?:pre|code)>(.*?)</(?:pre|code)>", problemas, re.S)}
-
-
-def _outras_recomendacoes(recomendacoes, regras, problemas=""):
-    """Nenhuma some: a da capa perde o que repete, e só sai daqui quando o comando já está no
-    problema agrupado. Sem comando, a capa já a mostra por inteiro. Fora da capa, este é o único
-    lugar do texto dela."""
-    from lib.capa import MAXIMO_DE_PRIORIDADES
-    exibidos = _comandos_exibidos(problemas)
-    inteiras, comandos = "", ""
-    for ordem, r in enumerate(recomendacoes, 1):
-        if r.get("regra") in regras:
-            continue
-        if ordem > MAXIMO_DE_PRIORIDADES:
-            inteiras += _recomendacao_inteira(ordem, r)
-        elif r.get("comando") and _texto_de_comando(r["comando"]) not in exibidos:
-            comandos += _so_o_comando(ordem, r)
-    return f"<h3>Outras recomendações</h3>{comandos}{inteiras}" if comandos or inteiras else ""
-
-
 SINAL_DA_SAIDA = {"137": "SIGKILL", "143": "SIGTERM"}
 
@@ -2031,40 +1963,19 @@
 
 
-def _fontes_das_medidas(alvos):
-    """Número sem fonte não existe: os blocos mostram o número, e a fonte vale uma vez, aqui."""
+def _respostas_com_dado(alvos):
+    return [r for a in alvos for c in a.get("componentes") or [] for r in c.get("respostas") or []
+            if not r.get("sem_dados")]
+
+
+def _faixa_de_resposta(alvos):
     from lib.blocos.entrada import FAIXA_DE_LATENCIA
     from lib.html_comum import inteiro
-    respostas = [r for a in alvos for c in a.get("componentes") or [] for r in c.get("respostas") or []
-                 if not r.get("sem_dados")]
-    fontes = sorted({str(r["fonte"]) for r in respostas if r.get("fonte")})
-    if not fontes:
+    if not any(r.get("pergunta") == "entrada.latencia" for r in _respostas_com_dado(alvos)):
         return ""
-    faixa = ""
-    if any(r.get("pergunta") == "entrada.latencia" for r in respostas):
-        faixa = (f' Tempo de resposta: bom até {inteiro(FAIXA_DE_LATENCIA["bom_ate"])} ms, '
-                 f'ruim a partir de {inteiro(FAIXA_DE_LATENCIA["ruim_a_partir"])} ms.')
-    return f'<p class="bl-mini">Fonte das medidas: {_e(" · ".join(fontes))}.{_e(faixa)}</p>'
-
-
-def _blocos_tecnicos(alvos, corte):
-    from lib.blocos import render_bloco
-
-    def blocos(*papeis):
-        return "".join(render_bloco(p, _dados_com_corte(p, alvos, corte)) for p in papeis)
-    # banco com dado de host (gráficos, cartões) não cabe em meia coluna: vai à largura toda
-    cheio = _banco_de_host(alvos)
-    par = ("cache", "consumo", "falhas") if cheio else ("banco", "cache", "consumo", "falhas")
-    return (blocos("servidores", "maquinas", "entrada", "urls", "fila")
-            + (blocos("banco") if cheio else "")
-            + f'<div class="bl-par">{blocos(*par)}</div>'
-            + blocos("busca") + _outros_papeis(alvos) + _fontes_das_medidas(alvos))
-
-
-def _banco_de_host(alvos):
-    return any(c.get("papel") == "banco" for a in alvos if a.get("tipo") == "host"
-               for c in a.get("componentes") or [])
+    return (f'<p class="bl-mini">Tempo de resposta: bom até {inteiro(FAIXA_DE_LATENCIA["bom_ate"])} ms, '
+            f'ruim a partir de {inteiro(FAIXA_DE_LATENCIA["ruim_a_partir"])} ms.</p>')
 
 
-CAMPOS_DA_RECOMENDACAO = ("alvo", "titulo", "porque", "comando", "impacto", "esforco")
+CAMPOS_DA_RECOMENDACAO = ("alvo", "titulo", "porque", "comando", "impacto", "esforco", "urgencia", "conferir")
 
 
@@ -2079,8 +1990,6 @@
 def _ferramentas(r, trilha):
     """O que a IA achou em cada ferramenta citada. São observações: sem gravidade e fora da nota."""
-    from lib.html_comum import painel
-
     escritas = {f["alvo"]: f for f in r.get("ferramentas") or []}
-    paineis = []
+    citadas = []
     for a in r["alvos"]:
         if a.get("tipo") != "ferramenta" or a.get("coletado") is False:
@@ -2088,22 +1997,16 @@
         registro = trilha.get(a["nome"], {"leituras": [], "motivo": None})
         leituras = {x["n"]: x for x in registro["leituras"]}
-        if all(x["motivo"] for x in leituras.values()):
-            motivos = [x["motivo"] for x in leituras.values()]
-            motivo = registro["motivo"] or (motivos[-1] if motivos else "a ferramenta não foi lida nesta rodada")
-            corpo = f'<p class="bl-mini">sem dados: {_e(motivo)}</p>'
-        else:
-            escrita = escritas.get(a["nome"], {})
-            observacoes = escrita.get("observacoes") or []
-            itens = "".join(f'<li><b>{_e(o["titulo"])}</b> {_e(o["porque"])} <span class="bl-mini">leitura '
-                            f'{o["leitura"]}: {_e(leituras[o["leitura"]]["caminho"])}</span></li>'
-                            for o in observacoes[:MAXIMO_DE_OBSERVACOES])
-            sobra = len(observacoes) - MAXIMO_DE_OBSERVACOES
-            corpo = (f'<p>{_e(escrita.get("resumo") or "Lida, sem resumo escrito.")}</p>'
-                     + (f"<ul>{itens}</ul>" if itens else "")
-                     + (f'<p class="bl-mini">mais {sobra} no report.json</p>' if sobra > 0 else ""))
-        paineis.append(painel(a["nome"], _plural(len(leituras), "leitura", "leituras"),
-                              f'<div class="bl-livre">{corpo}</div>', cheio=True))
-    return _parte("ferramentas-citadas", "Ferramentas citadas", "observações da IA, fora da nota",
-                  "".join(paineis)) if paineis else ""
+        motivos = [x["motivo"] for x in leituras.values()]
+        escrita = escritas.get(a["nome"], {})
+        observacoes = escrita.get("observacoes") or []
+        citadas.append({
+            "nome": a["nome"], "lidas": len(leituras),
+            "sem_dados": (registro["motivo"] or (motivos[-1] if motivos else "a ferramenta não foi lida nesta rodada"))
+            if all(motivos) else None,
+            "resumo": escrita.get("resumo") or "Lida, sem resumo escrito.",
+            "observacoes": [dict(o, caminho=leituras[o["leitura"]]["caminho"])
+                            for o in observacoes[:MAXIMO_DE_OBSERVACOES]],
+            "sobra": max(0, len(observacoes) - MAXIMO_DE_OBSERVACOES)})
+    return citadas
 
 
@@ -2116,5 +2019,5 @@
     def ferramenta(f):
         return dict(f, resumo=_sem_segredo(f.get("resumo")), observacoes=[
-            dict(o, titulo=_sem_segredo(o.get("titulo")), porque=_sem_segredo(o.get("porque")))
+            dict(o, **{k: _sem_segredo(o.get(k)) for k in ("titulo", "porque", "ajuste", "conferir")})
             for o in f.get("observacoes") or []])
 
@@ -2134,11 +2037,32 @@
 
 
-def render_html_v3(r, trilha=None):
-    """Monta as cinco partes do relatorio. Uma passada de substituicao, sempre: substituir em
-    laco reprocessaria o texto ja inserido, e um `%%CORPO%%` escrito pelo agente no resumo
-    injetaria uma secao inteira no relatorio."""
+PAPEIS_DAS_PARTES = ("entrada", "urls", "fila", "banco", "cache", "busca", "consumo", "falhas", "maquinas", "servidores")
+
+
+def _nao_se_aplica(alvos, papeis, ferramentas):
+    """{parte: motivo}. Só sai do menu o que não existe na rodada; o que existe e não respondeu fica."""
+    tipos = {a.get("tipo") for a in _da_rodada(alvos)}
+    fora = {}
+    if not tipos & {"docker", "host"}:
+        fora["maquinas"] = "nenhum servidor nem cluster nesta rodada"
+    if not tipos & {"docker", "http"}:
+        fora["sites"] = "nenhum site nem cluster nesta rodada"
+    if "docker" not in tipos:
+        fora["cair"] = "o mapa de dependências só existe para cluster"
+        fora["seguranca"] = "a skill só confere em cluster"
+    if not papeis & {"fila", "banco", "cache", "busca"}:
+        fora["dados"] = "nenhuma fila nem banco nesta rodada"
+    if not ferramentas:
+        fora["ferramentas"] = "nenhuma ferramenta citada"
+    return fora
+
+
+def _montar(r, trilha):
+    """As partes do relatório, iguais para a página e para o PDF."""
     from lib import orcamento_paginas as op
-    from lib.capa import render_capa, saude_por_sistema
+    from lib.capa import saude_por_sistema
     from lib.dados_blocos import dados_do_papel, medidas_por_stack
+    from lib.partes import montar_partes
+    from lib.urgencia import acoes
 
     if r.get("schema_version") == 3:      # o erro de schema continua sendo o de `montar_contexto`
@@ -2148,7 +2072,6 @@
     achados = ctx["achados"]
     inventario = _inventario_da_rodada(ctx["inventario"], alvos)
-    quantos = len(inventario)
     cobrados = _a_cobrar(achados)
-    titulo = f'Auditoria de infraestrutura — {_plural(quantos, "alvo", "alvos")}'
+    ferramentas = _ferramentas(r, trilha)
 
     urls = dados_do_papel("urls", alvos)
@@ -2166,50 +2089,89 @@
                        "servidores": len(servidores),
                        "servicos_host": sum(len(s["servicos"]) for s in servidores),
-                       "cartoes": sum(len(s["todos"]) for s in servidores),
                        "colecoes": sum(len(i.get("colecoes") or []) for i in
                                        dados_do_papel("busca", alvos).get("itens") or []),
                        "bancos_host": sum(1 for a in alvos if a.get("tipo") == "host"
                                           for c in a.get("componentes") or [] if c.get("papel") == "banco"),
+                       "observacoes": sum(len(f["observacoes"]) for f in ferramentas),
                        "top": top})
-    resumo = _rich(_EMOJI_DE_ESTADO.sub(_palavra_de_estado, ctx["resumo"])) if ctx["resumo"] else ""
-    ctx["certificados"] = _certificados_de(alvos)
     por_nome = sorted(alvos, key=lambda x: x.get("nome") or "")
-    # O alvo com série vem primeiro: um alvo sem medida, à frente na ordem, apagaria a capa.
-    ctx["tendencias"] = next((a["tendencias"] for a in por_nome
-                              if any((a.get("tendencias") or {}).values())),
-                             next((a["tendencias"] for a in por_nome if a.get("tendencias")), {}))
-    ctx["motivo_do_que_faltou"] = _motivo_do_que_faltou(alvos)
     # Report anterior à nota não a traz; afirmar "nenhum serviço foi medido" seria falso.
     nota = r.get("nota_geral") or nota_geral(alvos, r.get("aceites") or [])
-    capa = render_capa(ctx, nota, resumo, _faltou(alvos))
-    avisos = f'<p class="bl-aviso">{_e(" ".join(corte["avisos"]))}</p>' if corte["avisos"] else ""
-    saude = _parte("saude-por-sistema", "Saúde por sistema", "Disponibilidade dos últimos 7 dias",
-                   saude_por_sistema(alvos, ctx["aceites"], corte["juntar_online"],
-                                     medidas_por_stack(alvos)))
+    papeis = {c.get("papel") for a in _da_rodada(alvos) for c in a.get("componentes") or []}
+    dados = {papel: _dados_com_corte(papel, alvos, corte) for papel in PAPEIS_DAS_PARTES}
+    fontes = sorted({str(x["fonte"]) for x in _respostas_com_dado(alvos) if x.get("fonte")})
     balanco = _balanco(alvos, nota, ctx["fortes"], ctx["fracos"])
-    detalhes = _parte("detalhes-tecnicos", "Detalhes técnicos", "por tipo de sistema",
-                      _blocos_tecnicos(alvos, corte))
-    agrupados = _problemas(achados, ctx["recomendacoes"], corte)
-    problemas = _parte("problemas", "Problemas", "cada um explicado uma vez",
-                       ((agrupados + _outras_recomendacoes(ctx["recomendacoes"], _regras_visiveis(achados, corte),
-                                                          agrupados))
-                       or '<p class="bl-mini">Nenhum problema nesta rodada.</p>') + _esperados_em_contagem(achados))
-    registro = _parte("registro", "Registro", "riscos aceitos e o que falta declarar",
-                      '<h3 id="riscos-aceitos">Riscos aceitos</h3>'
-                      + (_aceites_novo(ctx["aceites"]) or '<p class="bl-mini">Nenhum risco aceito.</p>')
-                      + '<h3 id="o-que-falta-declarar">O que falta declarar</h3>'
-                      + (_pendencias_novo(alvos) or '<p class="bl-mini">Nada a declarar.</p>')
-                      + f'<p class="nota-legenda">{NOTA_DO_PAPEL}</p>'
-                      + "".join(_divergencias(a) for a in alvos)
-                      + _alvos_da_rodada(inventario))
-    repl = {
-        "%%TITLE%%": _e(titulo),
-        "%%FONTES%%": _fontes(),
-        "%%CAPA%%": f'<div id="bl-capa">{capa}</div>{avisos}{_fora_da_rodada(alvos)}',
-        "%%CORPO%%": saude + balanco + detalhes + _ferramentas(r, trilha or {}) + problemas + registro,
-    }
+    ctx.update(
+        nota=nota, corte=corte, dados=dados, papeis=papeis, ferramentas=ferramentas,
+        resumo_html=_rich(_EMOJI_DE_ESTADO.sub(_palavra_de_estado, ctx["resumo"])) if ctx["resumo"] else "",
+        certificados=_certificados_de(alvos), faltou=_faltou(alvos), motivo_do_que_faltou=_motivo_do_que_faltou(alvos),
+        # O alvo com série vem primeiro: um alvo sem medida, à frente na ordem, apagaria os números.
+        tendencias=next((a["tendencias"] for a in por_nome if any((a.get("tendencias") or {}).values())),
+                        next((a["tendencias"] for a in por_nome if a.get("tendencias")), {})),
+        achados=cobrados, problemas=_problemas(achados, ctx["recomendacoes"], corte),
+        acoes=acoes(ctx["recomendacoes"], cobrados, _regras_visiveis(achados, corte), {f["nome"] for f in ferramentas}),
+        fonte=" · ".join(fontes) or "nenhuma fonte de medida",
+        mediu_seguranca=any("services" in (a.get("fatos") or {}) for a in alvos)
+        or any(PARTE_DA_REGRA.get(a.get("regra")) == "seguranca" for a in achados),
+        mediu_falhas=any("impact_points" in (a.get("fatos") or {}) for a in alvos),
+        nao_se_aplica=_nao_se_aplica(alvos, papeis, ferramentas),
+        html={"saude": saude_por_sistema(alvos, ctx["aceites"], corte["juntar_online"], medidas_por_stack(alvos)),
+              "outros": _outros_papeis(alvos), "faixa_de_resposta": _faixa_de_resposta(alvos), "balanco": balanco,
+              "aceites": _aceites_novo(ctx["aceites"]) or '<p class="bl-mini">Nenhum risco aceito.</p>',
+              "pendencias": _pendencias_novo(alvos) or '<p class="bl-mini">Nada a declarar.</p>',
+              "divergencias": "".join(_divergencias(a) for a in alvos), "alvos": _alvos_da_rodada(inventario),
+              "esperados": _esperados_em_contagem(achados), "fora": _fora_da_rodada(alvos),
+              "papel": f'<p class="nota-legenda">{NOTA_DO_PAPEL}</p>'})
+    return montar_partes(ctx), ctx["gerado_em"]
+
+
+def _pagina(partes, gerado_em, folhas):
+    """Uma passada de substituição, sempre: em laço, um `%%CORPO%%` escrito pelo agente injetaria uma
+    seção inteira no relatório."""
+    from lib.capa import _data_completa
+    from lib.pagina import corpo_da_pagina
+    repl = {"%%TITLE%%": "Auditoria incompleta" if folhas else "Auditoria de infraestrutura",
+            "%%FONTES%%": _fontes(), "%%MODO%%": "folhas" if folhas else "rolagem",
+            "%%CORPO%%": corpo_da_pagina(partes, _data_completa(gerado_em), folhas)}
     with open(TEMPLATE_V3, encoding="utf-8") as f:
-        pagina = f.read()
-    return re.sub(r"%%[A-Z_]+%%", lambda m: repl.get(m.group(0), m.group(0)), pagina)
+        return re.sub(r"%%[A-Z_]+%%", lambda m: repl.get(m.group(0), m.group(0)), f.read())
+
+
+def render_html_v3(r, trilha=None):
+    return _pagina(*_montar(r, trilha or {}), folhas=False)
+
+
+def _folhas_do_pdf(caminho):
+    """(folhas prometidas pelo título, páginas no arquivo). O título só traz o número se o script terminou."""
+    with open(caminho, "rb") as f:
+        dados = f.read()
+    titulo = re.search(rb"/Title \(Auditoria de infraestrutura, (\d+) folhas\)", dados)
+    return int(titulo[1]) if titulo else None, len(re.findall(rb"/Type\s*/Page\b", dados))
+
+
+def _gerar_pdf(chrome, pagina, destino):
+    """None quando deu certo; senão, o motivo. A página fica na pasta da rodada, que o Chromium de pacote
+    snap também lê, com nome imprevisível e só para o dono (0600)."""
+    fd, folhas = tempfile.mkstemp(prefix=".folhas-", suffix=".html", dir=os.path.dirname(destino))
+    try:
+        with os.fdopen(fd, "w", encoding="utf-8") as f:
+            f.write(pagina)
+        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
+                        "--window-size=1123,794",   # a largura da folha: menor que isso, a medição usaria as regras de celular
+                        f"--print-to-pdf={destino}", f"file://{os.path.abspath(folhas)}"],
+                       check=True, capture_output=True, timeout=PDF_TIMEOUT)
+        prometidas, paginas = _folhas_do_pdf(destino)
+    except subprocess.TimeoutExpired:
+        # Dizer "sem Chromium" aqui mandaria o operador instalar o que já está instalado.
+        return (f"o Chromium passou de {PDF_TIMEOUT}s convertendo a página e o tempo esgotou — "
+                f"o HTML está pronto.")
+    except (subprocess.SubprocessError, OSError) as erro:
+        return f"a conversão falhou: {type(erro).__name__}: {erro}"
+    finally:
+        os.unlink(folhas)
+    if prometidas != paginas:
+        os.unlink(destino)
+        return "a montagem das folhas não terminou, e um PDF incompleto não é entregue — o HTML está pronto."
+    return None
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_partes.py tests/test_estados_das_partes.py tests/test_nada_some.py tests/test_urgencia.py tests/test_frases.py`
Esperado: tudo passa

---

### Task 8: o PDF e as larguras, medidos no Chromium

**Arquivos:**
- Teste: `tests/test_folhas.py`

**Depende de:** Task 7

- [x] **Step 1: escrever os testes**

Crie `tests/test_folhas.py`:

````python
# tests/test_folhas.py
"""O PDF em folhas, medido no Chromium: nada some, nada passa da folha, nenhuma folha quase vazia."""
import html
import os
import re
import subprocess
from collections import Counter

import pytest

import build_report as br
from lib import report as report_mod
from tests.fixtures.relatorio_docker import relatorio_docker
from tests.fixtures.relatorio_grande import relatorio_grande
from tests.fixtures.relatorio_host import relatorio_com_hosts

CHROME = br.find_chromium()
pytestmark = pytest.mark.skipif(not CHROME, reason="sem Chromium nesta máquina")

MEDIDOR = """<script>addEventListener("load",()=>{const t=setInterval(()=>{
if(!/folhas$|incompleta:/.test(document.title))return;clearInterval(t);
const linhas=[...document.querySelectorAll("#folhas .pt")].map(f=>{const c=f.querySelector(".pt-c"),b=c.getBoundingClientRect();
let fundo=b.top;const w=document.createTreeWalker(c,NodeFilter.SHOW_TEXT);let n;
while(n=w.nextNode()){if(!n.data.trim())continue;const r=document.createRange();r.selectNodeContents(n);const q=r.getBoundingClientRect();
if(q.height)fundo=Math.max(fundo,q.bottom)}
const lado=[...c.querySelectorAll("*")].filter(x=>x.getBoundingClientRect().right>b.right+1).length;
return [f.querySelector("nav [aria-current]").hash,((fundo-b.top)/c.clientHeight).toFixed(3),lado].join(" ")});
const p=document.createElement("pre");p.id="medida";p.textContent=linhas.join("\\n");document.body.append(p)},50)})</script></body>"""


def medir(report, pasta):
    """(DOM final, [(parte, altura ocupada, elementos que passam do lado)])."""
    arquivo = pasta / "folhas.html"
    texto = br._pagina(*br._montar(report, TRILHA), folhas=True)
    arquivo.write_text(texto.replace("</body>", MEDIDOR), encoding="utf-8")
    dom = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--window-size=1123,794",
                          "--virtual-time-budget=30000", "--dump-dom", f"file://{arquivo}"],
                         capture_output=True, text=True, timeout=90).stdout
    medida = re.search(r'<pre id="medida">(.*?)</pre>', dom, re.S)[1]
    return dom, [(p, float(o), int(lado)) for p, o, lado in (linha.split() for linha in medida.splitlines())]


def palavras(texto):
    sem_codigo = re.sub(r"<(script|style)\b.*?</\1>", " ", texto, flags=re.S)
    return Counter(html.unescape(re.sub(r"<[^>]+>", " ", sem_codigo)).split())


SITE = {**report_mod.novo_alvo("site", "http", "https://site.exemplo.test"), "saude": "🟢", "fatos": {"codigo": 200}}
FERRAMENTA = report_mod.novo_alvo("grafana", "ferramenta", "https://grafana.exemplo.test")
TRILHA = {"grafana": {"motivo": None, "leituras": [{"n": 1, "caminho": "/api/alerts", "motivo": None}]}}
OBSERVACOES = [{"titulo": f"alerta {n}", "porque": "o disco enche em poucos dias " * 9, "leitura": 1,
                "ajuste": "criar um aviso em 80% " * 9, "conferir": "o alerta aparece na lista"} for n in range(8)]
VAZIO = report_mod.novo("2026-12-30T10:00:00Z")
RODADAS = {
    "cluster": relatorio_grande,
    "cluster e servidores": lambda: relatorio_com_hosts(relatorio_grande()),
    "pequena": relatorio_docker,
    "só servidores": relatorio_com_hosts,
    "só site": lambda: {**VAZIO, "alvos": [SITE]},
    "sem dados": lambda: {**VAZIO, "alvos": []},
    "com ferramenta": lambda: {**VAZIO, "alvos": [SITE, FERRAMENTA], "ferramentas": [
        {"alvo": "grafana", "resumo": "8 alertas ativos", "observacoes": OBSERVACOES}]},
}


@pytest.fixture(scope="module", params=RODADAS)
def rodada(request, tmp_path_factory):
    r = RODADAS[request.param]()
    dom, medidas = medir(r, tmp_path_factory.mktemp("folhas"))
    return r, dom, medidas


def test_toda_folha_tem_o_menu_com_links(rodada):
    _, dom, medidas = rodada
    menus = [re.findall(r'<a href="(#\w+)"', re.search(r"<nav.*?</nav>", f, re.S)[0]) for f in re.findall(
        r'<section class="pt folha.*?</nav>', dom, re.S)]

    assert len(menus) == len(medidas) and all(m == list(dict.fromkeys(p for p, _, _ in medidas)) for m in menus)


def test_nenhuma_palavra_da_pagina_some_nas_folhas(rodada):
    r, dom, _ = rodada
    pagina = br.render_html_v3(r, TRILHA)
    conteudo = palavras(pagina[pagina.index("<main>"):pagina.index("</main>")])

    assert conteudo - palavras(dom[dom.index('id="folhas"'):]) == Counter()


def test_nada_passa_da_folha(rodada):
    assert [m for m in rodada[2] if m[1] > 1 or m[2]] == []


def test_nenhuma_folha_quase_vazia(rodada):
    por_parte = Counter(parte for parte, _, _ in rodada[2])

    assert [m for m in rodada[2] if por_parte[m[0]] > 1 and m[1] < 0.24] == []


def test_pdf_tem_as_folhas_que_o_titulo_promete_e_apaga_a_pagina_de_apoio(tmp_path):
    saida = br.build(relatorio_grande(), str(tmp_path))

    prometidas, paginas = br._folhas_do_pdf(saida["pdf"])
    assert prometidas == paginas <= 26
    assert sorted(os.listdir(tmp_path)) == ["relatorio.html", "relatorio.pdf"]


def test_montagem_que_nao_termina_nao_entrega_pdf(tmp_path):
    pagina = br._pagina(*br._montar(relatorio_grande(), {}), folhas=True).replace("async () =>", "async () => { throw Error('x') }, () =>", 1)

    motivo = br._gerar_pdf(CHROME, pagina, str(tmp_path / "relatorio.pdf"))

    assert "não terminou" in motivo and os.listdir(tmp_path) == []


@pytest.mark.parametrize("largura", [390, 1280, 1920])
def test_sem_rolagem_lateral(largura, tmp_path):
    (tmp_path / "relatorio.html").write_text(br.render_html_v3(relatorio_com_hosts(relatorio_grande())), encoding="utf-8")
    (tmp_path / "moldura.html").write_text(
        f'<iframe id="i" src="relatorio.html" style="width:{largura}px;height:900px;border:0"></iframe><script>onload=()=>{{'
        "const d=i.contentDocument.documentElement;document.title=`${d.scrollWidth} ${d.clientWidth}`}</script>", encoding="utf-8")

    dom = subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox", "--allow-file-access-from-files",
                          "--window-size=2000,1000", "--dump-dom", f"file://{tmp_path / 'moldura.html'}"],
                         capture_output=True, text=True, timeout=60).stdout

    conteudo, tela = re.search(r"<title>(\d+) (\d+)</title>", dom).groups()
    assert int(conteudo) <= int(tela)
````

- [x] **Step 2: rodar**

Rode: `python3 -m pytest -q tests/test_folhas.py tests/test_folhas_js.py`
Esperado: tudo passa. Rodada grande: 26 folhas

- [x] **Step 3: provar que o teste acusa**

Troque, por um instante, `ultima.prepend(b); continue;` por `b.remove(); continue;` em `folhas.js` e rode `python3 -m pytest -q tests/test_folhas.py`.
Esperado: `test_nenhuma_palavra_da_pagina_some_nas_folhas` FALHA. Desfaça a troca e rode de novo: tudo passa.

---

### Task 9: migrar os testes antigos do Início

**Arquivos:**
- Criar: `tests/apoio_inicio.py`
- Alterar: `tests/test_capa.py`
- Alterar: `tests/test_capa_com_alerta.py`
- Alterar: `tests/test_capa_da_rodada_sem_agente.py`

**Depende de:** Task 8

**Contrato que esta task publica:** `tests.apoio_inicio.render_capa(ctx, nota, resumo, faltou) -> str`, com a mesma assinatura da função que saiu

A regra para decidir: se o teste protege **conteúdo ou segurança**, a asserção fica e só muda onde ela procura; se protege **o desenho antigo**, sai. Teste que revelar conteúdo perdido: conserta-se o relatório, não o teste. Nenhum teste é apagado sem que a tabela diga o que o substitui.

- [x] **Step 1: criar o apoio e trocar a importação**

Crie `tests/apoio_inicio.py`:

````python
# tests/apoio_inicio.py
"""Monta o Início, "O que fazer" e os certificados com só o que o teste declara."""
from lib import capa
from lib.orcamento_paginas import cortes
from lib.partes import _fazer, _inicio
from lib.urgencia import acoes


def render_capa(ctx, nota, resumo="", faltou=()):
    ctx = {"alvos": [], "aceites": [], "tendencias": {}, "historico": {}, "gerado_em": None, "motivo_do_que_faltou": None,
           "corte": cortes({}), "html": {"balanco": "", "fora": ""}, **ctx,
           "nota": nota, "resumo_html": resumo, "faltou": list(faltou),
           "acoes": acoes(ctx.get("recomendacoes") or [], ctx.get("achados") or [], set())}
    partes = [_inicio(ctx, []), _fazer(ctx)]
    return "".join(p["resposta"] + p.get("anel", "") + p["apoio"] + "".join(p["blocos"]) for p in partes) \
        + capa._certificados(ctx.get("certificados") or [])
````

````bash
sed -i 's/^from lib.capa import VEREDITOS, render_capa, saude_por_sistema/from lib.capa import saude_por_sistema\nfrom tests.apoio_inicio import render_capa/; s/^\( *\)from lib.capa import render_capa$/\1from tests.apoio_inicio import render_capa/' tests/test_capa.py tests/test_capa_com_alerta.py tests/test_capa_da_rodada_sem_agente.py tests/test_correcoes_do_relatorio.py tests/test_template_conhece_o_que_o_relatorio_emite.py
````

- [x] **Step 2: migrar cada arquivo pela tabela**

| Onde | O que fazer |
|---|---|
| `test_capa.py`, `test_capa_com_alerta.py`, `test_capa_da_rodada_sem_agente.py`, `test_correcoes_do_relatorio.py`, `test_template_conhece…` | trocar a importação de `render_capa` por `from tests.apoio_inicio import render_capa` (Step 1). Com isso, 98 dos 121 testes dos quatro primeiros arquivos passam sem mudar asserção |
| `test_capa.py`: veredito, `VEREDITOS`, barra de online | apagar: o veredito virou a frase grande (`test_frases.py`) e a barra saiu do desenho |
| `test_capa.py`: nota parcial, anel | esperar `Nota parcial` e, no anel, só a fração desenhada; a palavra da faixa saiu |
| `test_capa.py` e `test_capa_com_alerta.py`: nomes de quem está fora, com teto de nomes | mesma asserção sobre `capa._nomes_da_barra(capa._nomes_por_estado(ctx))`, que agora fica no apoio de Sistemas |
| `test_capa.py`: certificados | o mais perto de vencer continua primeiro; trocar "corta em 3" por "todos aparecem" |
| `test_capa.py`: prioridades e nome da regra; `test_capa_da_rodada_sem_agente.py`: prioridades | ler os títulos em `<h4>` dos cartões; o teto de 5 vira "todas as recomendações, e problemas até 3 por coluna, com `mais N`" |
| `test_capa_com_alerta.py`: cores da barra e parcela não medida | contar os quadros `rl-e-atencao`, `rl-e-agir` e `rl-e-sem_medida` de Sistemas, com os mesmos números; a parcela não medida continua dita em texto |

- [x] **Step 3: rodar**

Rode: `python3 -m pytest -q tests/test_capa.py tests/test_capa_com_alerta.py tests/test_capa_da_rodada_sem_agente.py`
Esperado: tudo passa

---

### Task 10: migrar os testes antigos de problemas, blocos e ferramentas

**Arquivos:**
- Alterar: `tests/test_cartao.py`
- Alterar: `tests/test_corte_da_rodada_real.py`
- Alterar: `tests/test_correcoes_do_relatorio.py`
- Alterar: `tests/test_mutacao_do_relatorio.py`
- Alterar: `tests/test_achados_da_revisao_final.py`
- Alterar: `tests/test_ajustes_da_rodada_real.py`
- Alterar: `tests/test_blocos_host.py`
- Alterar: `tests/test_dados_blocos_host.py`
- Alterar: `tests/test_relatorio_host.py`
- Alterar: `tests/test_relatorio_ferramentas.py`

**Depende de:** Task 9

A regra para decidir: se o teste protege **conteúdo ou segurança**, a asserção fica e só muda onde ela procura; se protege **o desenho antigo**, sai. Teste que revelar conteúdo perdido: conserta-se o relatório, não o teste. Nenhum teste é apagado sem que a tabela diga o que o substitui.

- [x] **Step 1: migrar cada arquivo pela tabela**

| Onde | O que fazer |
|---|---|
| `test_cartao.py` | apagar os 5 testes de `cartao()` e `indice()`, que saíram; `test_partes.py` cobre a explicação única |
| `test_corte_da_rodada_real.py` (7), `test_correcoes…::test_outras_recomendacoes…` e as 2 mutações "outras recomendações" | apagar: `_outras_recomendacoes` saiu; `test_toda_recomendacao_e_todo_risco_aceito_aparecem` cobre |
| `test_achados_da_revisao_final.py`: 4 testes de `_problemas` | `_problemas` agora devolve `{parte: [blocos]}`: juntar com `"".join(b for bs in r.values() for b in bs)` e manter ordem por gravidade, exclusão de esperados e contagem |
| `test_achados_da_revisao_final.py`: título e lista de alvos | o título é fixo; manter que o alvo fora da rodada não entra na lista de alvos do Registro |
| `test_ajustes_da_rodada_real.py`: emoji no resumo | mesma asserção, lendo o resumo em `.pt-a` do Início |
| `test_ajustes_da_rodada_real.py::test_capa_cheia_cabe_na_primeira_folha` | a folha 1 traz a nota, "Fazer agora" e o quadro de Sistemas |
| `test_blocos_host.py`, `test_dados_blocos_host.py`, `test_relatorio_host.py` | tirar as asserções de cartão, índice e chave `problemas`; medidores, barras, serviços e "Informativo" ficam. `<div class="srv">` ganha `data-divide` |
| `test_relatorio_ferramentas.py` | ler `section.pt#ferramentas`; manter resumo, 8 observações, "mais N", leitura e motivo. Sem ferramenta, a parte não existe |

Exemplo da troca mais comum, em `test_achados_da_revisao_final.py`:

````python
def problemas(achados, corte):
    por_parte = br._problemas(achados, [], corte)
    return "".join(bloco for blocos in por_parte.values() for bloco in blocos)
````

- [x] **Step 2: rodar**

Rode: `python3 -m pytest -q tests/test_cartao.py tests/test_corte_da_rodada_real.py tests/test_correcoes_do_relatorio.py tests/test_mutacao_do_relatorio.py tests/test_achados_da_revisao_final.py tests/test_ajustes_da_rodada_real.py tests/test_blocos_host.py tests/test_dados_blocos_host.py tests/test_relatorio_host.py tests/test_relatorio_ferramentas.py`
Esperado: tudo passa

---

### Task 11: migrar os testes antigos de estrutura e limite

**Arquivos:**
- Alterar: `tests/test_estrutura_relatorio.py`
- Alterar: `tests/test_sumario_bate_com_template.py`
- Alterar: `tests/test_dizer_uma_vez.py`
- Alterar: `tests/test_build_report_v3.py`
- Alterar: `tests/test_build_report_insights.py`
- Alterar: `tests/test_urls_mais_acessadas.py`
- Alterar: `tests/test_limite_de_paginas.py`
- Alterar: `tests/test_template_conhece_o_que_o_relatorio_emite.py`
- Alterar: `tests/test_relatorio_sem_host.py`

**Depende de:** Task 10

A regra para decidir: se o teste protege **conteúdo ou segurança**, a asserção fica e só muda onde ela procura; se protege **o desenho antigo**, sai. Teste que revelar conteúdo perdido: conserta-se o relatório, não o teste. Nenhum teste é apagado sem que a tabela diga o que o substitui.

- [x] **Step 1: migrar cada arquivo pela tabela**

| Onde | O que fazer |
|---|---|
| `test_estrutura_relatorio.py`, `test_sumario_bate_com_template.py`, `test_dizer_uma_vez.py`, `test_build_report_v3.py`, `test_build_report_insights.py`, `test_urls_mais_acessadas.py` | trocar as 5 partes antigas pelas novas (`inicio` a `registro`) e a ordem dos blocos pela parte em que estão; manter escape, texto do agente que não injeta seção, regra alta que não vira contagem, componente calado contado |
| `test_limite_de_paginas.py` | rodada grande: `<= 26` e aviso de limite presente. Hosts: `com - sem <= 14`. Poucos achados: `<= 21`, ou aviso presente. `cartoes` sai da conta e entra `observacoes` |
| `test_template_conhece…` | somar `partes.py` e `pagina.py` às fontes lidas; tirar `bl-f-*` e `bl-nivel-*` da lista esperada; aceitar `_gerar_pdf` e `_folhas_do_pdf`, chamadas por `build` |
| `test_relatorio_sem_host.py` | apagar o arquivo: a igualdade exata com o desenho antigo não vale mais, e `test_nada_some.py` compara o texto com os mesmos retratos. **Os retratos não são regravados** |

- [x] **Step 2: rodar**

Rode: `python3 -m pytest -q tests/test_estrutura_relatorio.py tests/test_sumario_bate_com_template.py tests/test_dizer_uma_vez.py tests/test_build_report_v3.py tests/test_build_report_insights.py tests/test_urls_mais_acessadas.py tests/test_limite_de_paginas.py tests/test_template_conhece_o_que_o_relatorio_emite.py`
Esperado: tudo passa

- [x] **Step 3: rodar a suíte inteira**

Rode: `python3 -m pytest -q tests`
Esperado: tudo passa, sem teste pulado que antes rodava

---

### Task 12: instruções da skill

**Arquivos:**
- Alterar: `SKILL.md`

**Depende de:** Task 11

- [x] **Step 1: atualizar campos, partes e limite**

Aplique em `SKILL.md`:

````diff
--- a/SKILL.md
+++ b/SKILL.md
@@ -473,10 +473,10 @@
 | `resumo` | até 2 frases e 280 caracteres dizendo **por que** o veredito é esse. Acima disso, `build_report.py` sai com código 2 e não gera relatório: reescreva. Sem 🔴🟡🟢 |
 | `fortes` / `fracos` | só o que as medidas não dizem: o relatório já monta os pontos positivos e de atenção a partir delas, e estes itens entram depois |
-| `recomendacoes` | `{alvo, titulo, porque, comando, impacto, esforco, regra?}` — **com o comando pronto**. Com `regra`, o comando vai para o problema agrupado; sem ela, para "Outras recomendações". Nenhuma some |
+| `recomendacoes` | `{alvo, titulo, porque, comando, impacto, esforco, regra?, urgencia?, conferir?}` — **com o comando pronto**. `urgencia` é `agora` (causa falha hoje), `semana` (pode virar falha) ou `depois` (prevenção); sem ela, vale o `impacto`. `conferir` diz em uma frase como saber que funcionou. Com `regra` de um problema à vista, comando e motivo vão para o problema; sem ela, ficam no cartão. Nenhuma some |
 | `alvos[].analise` | o que aquele componente é e o que preocupa nele |
-| `ferramentas` | uma entrada por ferramenta lida: `{alvo, resumo, observacoes: [{titulo, porque, leitura}]}`. `leitura` é o número que o `explorar.py` mostrou, e só vale leitura que trouxe resposta; senão o relatório sai com código 2. Até 8 observações aparecem: as mais importantes primeiro |
+| `ferramentas` | uma entrada por ferramenta lida: `{alvo, resumo, observacoes: [{titulo, porque, leitura, ajuste?, conferir?}]}`. `ajuste` é o que o dono pode mudar na ferramenta, em uma frase, e `conferir`, como saber que funcionou: a skill indica, não configura. `leitura` é o número que o `explorar.py` mostrou, e só vale leitura que trouxe resposta; senão o relatório sai com código 2. Até 8 observações aparecem: as mais importantes primeiro |
 
 Observação com algo a fazer pode virar item de `recomendacoes`, com `alvo` igual ao nome da ferramenta e sem
-`regra`: aparece em "O que fazer primeiro" e não muda a nota. Ação de tela, sem comando de terminal: escreva o
+`regra`: aparece em "O que fazer" e não muda a nota. Ação de tela, sem comando de terminal: escreva o
 caminho do menu em `comando`.
 
@@ -493,34 +493,31 @@
 
 Gera `relatorio.html` — arquivo único, A4 **paisagem**, com as fontes embutidas em base64 (o PDF é
-gerado sem rede). Cinco partes, nesta ordem:
+gerado sem rede). O HTML é uma página só, em rolagem, com menu ao lado; o PDF tem as mesmas partes em
+folhas, com o menu em todas. Cada parte abre com uma pergunta, a resposta em uma frase (escrita pelo programa,
+a partir dos dados), a situação e "O que é". Cada fato é explicado em uma parte só:
+
+1. **Início:** nota, seu `resumo`, tendências, um quadro por parte, por que esta nota, pontos positivos e
+   de atenção, e o que não foi medido.
+2. **O que fazer:** as ações em três colunas (agora, esta semana, quando der). Todas as suas `recomendacoes`
+   aparecem; os problemas sem recomendação completam cada coluna até 3, e o resto vira "mais N" com link.
+3. **Sistemas:** um quadro e uma linha por stack, consumo e os problemas de serviço.
+4. **Máquinas:** uso de cada servidor, nós, problemas e os serviços dos servidores host.
+5. **Sites:** acessos, URLs, certificados e os problemas de endereço. Rota medida sem série de 5xx mostra
+   "nenhum"; sem medida de acessos ou com a consulta de erros falhando, "sem dado".
+6. **Filas e bancos:** filas, bancos, cache e busca, com os problemas deles.
+7. **Se cair:** os pontos únicos de falha.
+8. **Segurança:** todas as regras `SEC_*`.
+9. **Ferramentas:** o que você viu em cada ferramenta citada, a leitura que sustenta e o que ajustar.
+10. **Registro:** riscos aceitos, com vencidos em destaque, o que falta declarar e as partes que não se aplicam.
 
-1. **Capa:** nota, serviços online, tendências, veredito, seu `resumo`, "O que fazer primeiro", o que
-   mudou, certificados e uma linha do que não foi medido, por categoria e com o motivo mais comum.
-2. **Saúde por sistema:** uma linha por stack, com o nome de `rotulos` quando houver, seguida de
-   **Pontos positivos e pontos de atenção**, montados por `lib/balanco.py` a partir das medidas.
-3. **Detalhes técnicos:** blocos por papel em `scripts/lib/blocos/`: servidores, máquinas, entrada,
-   fila, banco, cache, consumo, pontos únicos de falha e busca. Papel sem bloco usa a tabela genérica.
-   Servidores host ganham o bloco **Serviços dos servidores**, com índice de problemas no topo e uma área
-   por servidor (problemas e o que fazer, estado dos serviços, informativo). Bancos mostram conexões
-   contra o limite, tamanho por banco, lentas, binlog e idade do backup; Busca mostra as coleções do
-   Qdrant. Cada problema exibido traz o primeiro passo de como resolver, com link para a seção Problemas. Sem fonte, o bloco
-   diz "não medido" com o motivo, nunca zero. Em sites, rota medida sem série de 5xx mostra "nenhum";
-   sem medida de acessos ou com a consulta de erros falhando, "sem dado".
-   Havendo ferramenta citada, o bloco **Ferramentas citadas** vem em seguida, com o seu resumo, as
-   observações e a leitura que sustenta cada uma.
-4. **Problemas:** um bloco por regra, explicado uma vez, com afetados, ação e verificação.
-5. **Registro:** riscos aceitos com vencidos em destaque e o que falta declarar.
+Parte sem nada na rodada sai do menu e é citada no Registro. Parte que existe e não respondeu fica, como
+"não medido" e com o motivo, nunca zero.
 
 Redes, secrets e configs ficam só no `report.json`.
 
-**"O que fazer primeiro"** mostra até 5 itens. Suas `recomendacoes` vêm antes; as vagas restantes usam
-os problemas mais graves, com rótulo legível, gravidade e quem age derivado da categoria (Segurança,
-Infraestrutura ou Aplicação). Achado esperado ou informativo não entra.
-
-**Limite de 1 página + 20.** O corte é por contagem, antes de renderizar, igual no HTML e no PDF:
+**Limite de 21 folhas.** O corte é por contagem, antes de renderizar, igual no HTML e no PDF:
 achados baixos viram contagem, afetados ficam nos 8 primeiros, consumo em top 4, filas em 8 e sistemas
-online se juntam numa linha. O relatório avisa cada corte, e o completo fica no `report.json`. Riscos
-aceitos e o que falta declarar nunca são cortados: se só eles passarem do limite, ele cede e o
-relatório diz isso.
+online se juntam numa linha. O relatório avisa cada corte, e o completo fica no `report.json`. Nada
+além disso é cortado: se ainda assim passar do limite, ele cede e o relatório diz isso.
 
 ### 6. Informar
````

- [x] **Step 2: conferir**

Rode: `python3 -m pytest -q tests -k "skill or sumario"`
Esperado: tudo passa

---

### Task 13: prova com rodada real e publicação na cópia do repositório

**Arquivos:**
- Alterar: `CHANGELOG.md` (do repositório)

**Depende de:** Task 11, Task 12

- [x] **Step 1: regerar uma rodada real na pasta temporária**

Copie só o `report.json` (e o `ferramentas.json`, quando existir: sem ele a rodada com ferramenta não monta) de uma rodada existente para uma pasta temporária e gere lá, sem tocar na original:

````bash
RODADA="$(mktemp -d)"; cp "<pasta da rodada>/report.json" "$RODADA/"
[ -f "<pasta da rodada>/ferramentas.json" ] && cp "<pasta da rodada>/ferramentas.json" "$RODADA/"
python3 scripts/build_report.py --dir "$RODADA" --formato html+pdf; ls -la "$RODADA"
````

Esperado: `relatorio.html` e `relatorio.pdf`, e nenhuma página de apoio. Abra as folhas como imagem e olhe uma por uma. Mostre os dois arquivos ao dono: **só segue com o sim dele sobre o visual.** Nada desta pasta vai para o repositório.

- [x] **Step 2: rodar a suíte completa**

Rode: `python3 -m pytest -q tests`
Esperado: tudo passa

- [x] **Step 3: levar para o repositório**

Na raiz do repositório:

````bash
find ~/.claude/skills/sw-infra-audit -name .venv -prune -o \( -name __pycache__ -o -name .pytest_cache \) -type d -exec rm -rf {} +
make sync SKILL=sw-infra-audit BUMP=minor
````

No `CHANGELOG.md`, em `## [Não publicado]` → `### Alterado`:

````markdown
- **sw-infra-audit 0.25.0** — relatório novo, por assunto: HTML em rolagem com menu ao lado e PDF em folhas A4 com o mesmo menu. Cada parte abre com uma pergunta e a resposta, e cada problema traz como fazer e como conferir. As ações vêm por urgência (agora, esta semana, quando der), e as ferramentas citadas ganham "o que ajustar".
````

- [x] **Step 4: conferir a segurança**

Com os arquivos no stage, rode `make check`.
Esperado: nenhum achado. Confira também que nenhum `relatorio.html`, `relatorio.pdf` ou `report.json` está em `git diff --cached --name-only`. Commit e push só com o sim do dono.

## Ajustes durante a execução

- **2026-12-30** — modo: mesma sessão; juiz no fim; `sw-code-review` no fim.
- Base da revisão final: ebc95bf8a68b3269bb33873bb9c0aff4ab28295c (a skill 0.24.0 publicada é igual à fonte de onde a execução partiu).
- **2026-12-30** — tasks 9 a 11: a migração mostrou dois erros no relatório, corrigidos nele e não nos testes. Sistema no ar com tarefas falhando saía verde: agora é "Online, com alerta", em amarelo, no quadro, na tabela, na frase e no selo (`capa.py`). O arco do anel da nota tinha perdido a cor, porque ela vinha do cabeçalho antigo: `_anel` passa a levar `bl-f-<faixa>`.
- **2026-12-30** — a tabela da Task 11 mandava tirar `bl-f-*` da lista de classes exigidas. Não foi tirada: é ela que acusa o anel sem cor.
- **2026-12-30** — fora do plano: removidos do modelo os estilos que só o desenho antigo usava (cerca de 6 mil caracteres).
- **2026-12-30** — `test_opcoes_da_rodada.py` também mudou: procurava `bl-capa`, que só existia no estilo.
- **2026-12-30** — o banco declarado e ausente não aparece mais no bloco de bancos, que dependia do problema colado nele. Continua no problema e em "Estado dos serviços".
- **2026-12-30** — a rodada real mostrou o que as de teste não mostravam, e foi corrigido com teste: a primeira folha do PDF ficava pela metade (os quadros iam para a segunda); o Registro repetia a mesma lista de nomes a cada pergunta e o mesmo aviso a cada servidor; "Desde" saía longe da lista dele; o número da folha quebrava em duas linhas. O PDF dela foi de 38 para 34 folhas.
- **2026-12-30** — o dono aprovou o visual (HTML e PDF) com a rodada real. Começam o juiz e a revisão de código.
- **2026-12-30** — juiz: com problemas, todos corrigidos com teste antes. O grave vinha do próprio plano: em rodada só de servidor, a parte Segurança saía do menu e levava junto o problema `SEC_BIND_ALL_INTERFACES`. Agora parte com problema nunca sai. Também: proxy em servidor perdia as medidas; cluster que não respondeu virava "nenhum banco" ou "tudo certo"; máquina fora do ar ou sem medida saía como "todas têm folga"; problema só em contagem perdera o motivo; PDF antigo na pasta podia passar por novo. Nos testes, voltaram a ser protegidos os certificados e cada linha de tabela do relatório antigo. Saiu `primeiro_passo`, órfã do cartão antigo, com o teste dela.
- **2026-12-30** — revisão de código: 11 achados. Cinco eram os mesmos do juiz; os outros 6 foram corrigidos com teste antes, por escolha do dono: `docker node ls` que falha derrubava o relatório (já era assim na 0.24.0); serviços não lidos viravam "Tudo certo" em Segurança e Se cair; texto comprido sem espaço travava a montagem das folhas; servidor mudo contava como "no ar"; nomes de muitos alvos enchiam o alto do Início; "Como conferir" sumia sem ajuste. Suíte final: 2794 passam. A rodada real ficou com 35 folhas.
