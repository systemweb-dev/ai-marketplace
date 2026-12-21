# Plano de implementação — mockup: pedir na tela e o agente ouvir

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** o usuário marca partes do mockup (Refazer, Remover ou pedido escrito), clica em **Aplicar tudo** e o
agente, parado num `esperar.py`, aplica sem ninguém escrever no chat; Desfazer volta o último lote; revisor opcional
do primeiro render; sempre 3 variações.

**Arquitetura:** o `serve.py` guarda o estado de cada pedido (`fila → enviado → feito`) e segura um `GET /__esperar`
num `threading.Condition` sobre a trava de arquivo que já existe. O `esperar.py` só chama essa rota e imprime o lote.
O harness ganha os botões no balão, o rodapé de lote na aba Notas e uma consulta a cada 2 s.

**Stack:** Python 3 (biblioteca padrão), `unittest`, harness HTML/JS vanilla, Chrome headless nos testes de tela.
`MK` = `~/.claude/skills/sw-frontend-mockup-preview` (caminhos abaixo relativos a ela).

**Sem suposição que derrube o plano:** o servidor já é `ThreadingMixIn` (serve.py:275), então a espera longa não
trava o resto; a Task 2 prova isso com teste. A suposição do prazo da ferramenta só se valida numa rodada real.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Sem dependência nova | Task 3, `test_so_biblioteca_padrao` (lê os imports de `esperar.py` e `serve.py`) |
| Escuta não trava o servidor | Task 2, `test_com_esperar_aberto_a_pagina_continua_respondendo` |

---

### Task 1: Servidor — pedido com ação e estado; Aplicar, Feito e Desfazer

**Arquivos:**
- Alterar: `MK/scripts/serve.py`
- Teste: `MK/tests/test_serve_feedback.py`

**Depende de:** nada

**Contrato que esta task publica:** comentário ganha `acao` (`texto`|`refazer`|`remover`) e `estado`
(`fila`|`enviado`|`feito`); `POST /__aplicar {}` → `{"enviados": n}` (400 sem fila, 409 com lote pendente);
`POST /__comentarios/feito {"id"}`; `POST /__desfazer {}` (409 sem cópia ou com lote pendente); arquivo
`.mockup/antes.html`.

- [x] **Step 1: testes que falham**

No topo de `tests/test_serve_feedback.py`, acrescente `import time`. No fim do arquivo, antes do `if __name__`:

```python
class Lote(Base):
    """Pedidos marcados na tela viram um lote que o agente recebe pelo esperar.py."""

    def esperar(self, prazo=5):
        with urllib.request.urlopen(f"{self.base}/__esperar?prazo={prazo}", timeout=prazo + 5) as r:
            return json.loads(r.read())

    def em_paralelo(self, funcao):
        resultado = {}
        fio = threading.Thread(target=lambda: resultado.setdefault("r", funcao()))
        fio.start()
        return fio, resultado

    def esperar_ouvir(self):
        for _ in range(100):
            if self.ler("/__ouvindo")["ouvindo"]:
                return
            time.sleep(0.05)
        self.fail("o esperar não abriu")

    def test_pedido_entra_na_fila_e_refazer_dispensa_texto(self):
        _, refazer = self.enviar("/__comentarios", dict(COMENTARIO, acao="refazer", texto=""))
        sem_texto, _ = self.enviar("/__comentarios", dict(COMENTARIO, acao="texto", texto=""))
        acao_invalida, _ = self.enviar("/__comentarios", dict(COMENTARIO, acao="apagar"))

        self.assertEqual((refazer["acao"], refazer["estado"]), ("refazer", "fila"))
        self.assertEqual((sem_texto, acao_invalida), (400, 400))

    def test_aplicar_sem_fila_da_400_e_com_lote_pendente_da_409(self):
        vazio, _ = self.enviar("/__aplicar", {})
        self.enviar("/__comentarios", COMENTARIO)
        primeiro = self.enviar("/__aplicar", {})
        self.enviar("/__comentarios", dict(COMENTARIO, texto="outro"))
        pendente, _ = self.enviar("/__aplicar", {})

        self.assertEqual(vazio, 400)
        self.assertEqual(primeiro, (200, {"enviados": 1}))
        self.assertEqual(pendente, 409)
        self.assertEqual((self.pasta / ".mockup" / "antes.html").read_text(encoding="utf-8"), "<p>oi</p>")

    def test_desfazer_volta_o_antes_do_ultimo_lote(self):
        sem_copia, _ = self.enviar("/__desfazer", {})
        _, pedido = self.enviar("/__comentarios", COMENTARIO)
        self.enviar("/__aplicar", {})
        (self.pasta / "index.html").write_text("<p>mudou</p>", encoding="utf-8")
        com_lote_pendente, _ = self.enviar("/__desfazer", {})
        self.enviar("/__comentarios/feito", {"id": pedido["id"]})

        status, _ = self.enviar("/__desfazer", {})

        self.assertEqual((sem_copia, com_lote_pendente, status), (409, 409, 200))
        self.assertEqual((self.pasta / "index.html").read_text(encoding="utf-8"), "<p>oi</p>")
        self.assertEqual(self.ler("/__comentarios")[0]["estado"], "feito")

    def test_feito_de_pedido_que_nao_existe_da_404(self):
        self.assertEqual(self.enviar("/__comentarios/feito", {"id": 99})[0], 404)
```

- [x] **Step 2: rodar e ver falhar**

Rode: `cd MK && python3 -m unittest tests.test_serve_feedback -k Lote`
Esperado: FALHA (`KeyError: 'acao'` e 404 nas rotas novas)

- [x] **Step 3: implementar**

Em `scripts/serve.py`: `import shutil` junto dos imports; nos campos e constantes:

```python
CAMPOS_COMENTARIO = {"variacao": (int, None), "titulo": (str, 200), "seletor": (str, 500),
                     "trecho": (str, 200), "texto": (str, MAX_TEXTO), "vw": (str, 20),
                     "theme": (str, 10), "acao": (str, 10)}
ACOES = {"texto", "refazer", "remover"}
```

Depois de `limpar`:

```python
def id_de(dados):
    if not isinstance(dados, dict) or isinstance(dados.get("id"), bool) or not isinstance(dados.get("id"), int):
        raise Recusa(400, "'id' precisa ser número inteiro")
    return dados["id"]
```

Dentro de `make_handler`, logo depois de `feedback = ...`:

```python
    # O lote: "Aplicar tudo" marca os pedidos da fila como enviados e acorda quem espera em /__esperar.
    cond = threading.Condition(_trava_arquivo)
    espera = {"vez": 0, "dono": None, "parar": None}
```

Troque `_comentar` e `_apagar` por:

```python
        def _comentar(self, dados):
            novo = limpar(dados, CAMPOS_COMENTARIO, [])
            novo.setdefault("acao", "texto")
            if novo["acao"] not in ACOES:
                raise Recusa(400, "'acao' precisa ser texto, refazer ou remover")
            if novo["acao"] == "texto" and not novo.get("texto"):
                raise Recusa(400, "'texto' é obrigatório")
            with _trava_arquivo:
                lista = ler_json("comentarios.json", [])
                estado = ler_json("estado.json", {"proximo_id": 1})
                novo = {"id": estado["proximo_id"], **novo, "estado": "fila",
                        "criado": datetime.now(timezone.utc).isoformat(timespec="seconds")}
                lista.append(novo)
                gravar_json("comentarios.json", lista)
                gravar_json("estado.json", {"proximo_id": novo["id"] + 1})
            return novo

        def _apagar(self, dados):
            alvo = id_de(dados)
            with _trava_arquivo:
                lista = [c for c in ler_json("comentarios.json", []) if c.get("id") != alvo]
                gravar_json("comentarios.json", lista)
            return {"ok": True}

        def _aplicar(self, dados):
            with cond:
                lista = ler_json("comentarios.json", [])
                if any(c.get("estado") == "enviado" for c in lista):
                    raise Recusa(409, "o lote anterior ainda está sendo aplicado")
                fila = [c for c in lista if c.get("estado", "fila") == "fila"]
                if not fila:
                    raise Recusa(400, "nenhum pedido na fila")
                for c in fila:
                    c["estado"] = "enviado"
                feedback.mkdir(exist_ok=True)
                shutil.copyfile(Path(root) / "index.html", feedback / "antes.html")
                gravar_json("comentarios.json", lista)
                cond.notify_all()
            return {"enviados": len(fila)}

        def _feito(self, dados):
            alvo = id_de(dados)
            with cond:
                lista = ler_json("comentarios.json", [])
                pedido = next((c for c in lista if c.get("id") == alvo), None)
                if pedido is None:
                    raise Recusa(404, "pedido não existe")
                pedido["estado"] = "feito"
                gravar_json("comentarios.json", lista)
            return {"ok": True}

        def _desfazer(self, dados):
            antes = feedback / "antes.html"
            with cond:
                if any(c.get("estado") == "enviado" for c in ler_json("comentarios.json", [])):
                    raise Recusa(409, "espere o lote terminar")
                if not antes.exists():
                    raise Recusa(409, "nada para desfazer")
                antes.replace(Path(root) / "index.html")
            return {"ok": True}
```

No `do_POST`, o mapa de rotas fica:

```python
            rotas = {"/__comentarios": self._comentar, "/__comentarios/apagar": self._apagar,
                     "/__comentarios/feito": self._feito, "/__aplicar": self._aplicar,
                     "/__desfazer": self._desfazer, "/__escolha": self._escolher}
```

- [x] **Step 4: rodar e ver passar**

Rode: `cd MK && python3 -m unittest tests.test_serve_feedback`
Esperado: todos OK (os antigos também; o `/__ouvindo` do helper ainda não é usado nesta task)

### Task 2: Servidor — Esperar, Parar e Ouvindo

**Arquivos:**
- Alterar: `MK/scripts/serve.py`
- Teste: `MK/tests/test_serve_feedback.py`

**Depende de:** Task 1

**Contrato que esta task publica:** `GET /__esperar?prazo=<s>` (1 a 600, padrão 90) → lista de pedidos `enviado`,
`[]` no prazo ou ao ser substituído, `{"parar": true}` com Parar; `POST /__parar {}`;
`GET /__ouvindo` → `{"ouvindo": bool, "desfazer": bool}`.

- [x] **Step 1: testes que falham** (na classe `Lote`)

```python
    def test_esperar_sem_lote_volta_vazio_no_prazo(self):
        self.assertEqual(self.esperar(prazo=1), [])

    def test_aplicar_entrega_o_lote_a_quem_espera(self):
        self.enviar("/__comentarios", COMENTARIO)
        fio, r = self.em_paralelo(self.esperar)
        self.esperar_ouvir()

        self.enviar("/__aplicar", {})
        fio.join(5)

        self.assertEqual([c["texto"] for c in r["r"]], [COMENTARIO["texto"]])
        self.assertEqual(self.ler("/__ouvindo"), {"ouvindo": False, "desfazer": True})

    def test_esperar_cortado_recebe_o_mesmo_lote_ate_o_feito(self):
        _, pedido = self.enviar("/__comentarios", COMENTARIO)
        self.enviar("/__aplicar", {})

        primeiro, segundo = self.esperar(1), self.esperar(1)
        self.enviar("/__comentarios/feito", {"id": pedido["id"]})

        self.assertEqual([c["id"] for c in primeiro], [pedido["id"]])
        self.assertEqual(primeiro, segundo)
        self.assertEqual(self.esperar(1), [])

    def test_esperar_novo_libera_o_antigo(self):
        antigo, r = self.em_paralelo(lambda: self.esperar(20))
        self.esperar_ouvir()

        novo, _ = self.em_paralelo(lambda: self.esperar(1))
        antigo.join(5)
        novo.join(5)

        self.assertFalse(antigo.is_alive())
        self.assertEqual(r["r"], [])

    def test_parar_libera_quem_espera(self):
        fio, r = self.em_paralelo(lambda: self.esperar(20))
        self.esperar_ouvir()

        self.enviar("/__parar", {})
        fio.join(5)

        self.assertEqual(r["r"], {"parar": True})
        self.assertFalse(self.ler("/__ouvindo")["ouvindo"])

    def test_com_esperar_aberto_a_pagina_continua_respondendo(self):
        fio, _ = self.em_paralelo(lambda: self.esperar(3))
        self.esperar_ouvir()

        with urllib.request.urlopen(self.base + "/", timeout=2) as r:
            status = r.status
        fio.join(5)

        self.assertEqual(status, 200)

    def test_prazo_que_nao_e_numero_da_400(self):
        with self.assertRaises(urllib.error.HTTPError) as erro:
            urllib.request.urlopen(f"{self.base}/__esperar?prazo=x", timeout=5)
        self.assertEqual(erro.exception.code, 400)
```

- [x] **Step 2: rodar e ver falhar**

Rode: `cd MK && python3 -m unittest tests.test_serve_feedback -k Lote`
Esperado: FALHA nos 7 novos (o GET de `/__esperar` cai no estático e dá 404)

- [x] **Step 3: implementar**

`from urllib.parse import parse_qs, urlsplit` no import. No `do_GET`, antes de `/__comentarios`:

```python
            if self.path.split("?")[0] == "/__ouvindo":
                self._json(200, {"ouvindo": espera["dono"] is not None,
                                 "desfazer": (feedback / "antes.html").exists()})
                return
            if self.path.split("?")[0] == "/__esperar":
                try:
                    self._json(200, self._esperar())
                except Recusa as recusa:
                    self._json(recusa.status, {"erro": str(recusa)})
                except (BrokenPipeError, ConnectionResetError):
                    pass  # o comando foi cortado: o lote continua lá para o próximo esperar
                return
```

Métodos novos no `Handler`; `"/__parar": self._parar` entra no mapa do `do_POST`:

```python
        def _esperar(self):
            try:
                prazo = min(max(int(parse_qs(urlsplit(self.path).query).get("prazo", ["90"])[0]), 1), 600)
            except ValueError:
                raise Recusa(400, "'prazo' precisa ser um número de segundos")
            fim = time.monotonic() + prazo
            with cond:
                espera["vez"] += 1
                minha = espera["vez"]
                espera["dono"] = minha
                cond.notify_all()  # o esperar anterior acorda e vê que perdeu a vez
                try:
                    while True:
                        if espera["dono"] != minha:
                            return {"parar": True} if espera["parar"] == minha else []
                        lote = [c for c in ler_json("comentarios.json", []) if c.get("estado") == "enviado"]
                        resto = fim - time.monotonic()
                        if lote or resto <= 0:
                            return lote
                        cond.wait(resto)
                finally:
                    if espera["dono"] == minha:
                        espera["dono"] = None

        def _parar(self, dados):
            with cond:
                espera["parar"], espera["dono"] = espera["dono"], None
                cond.notify_all()
            return {"ok": True}
```

- [x] **Step 4: rodar e ver passar**

Rode: `cd MK && python3 -m unittest tests.test_serve_feedback`
Esperado: todos OK

### Task 3: `esperar.py`

**Arquivos:**
- Criar: `MK/scripts/esperar.py`
- Teste: `MK/tests/test_esperar.py`

**Depende de:** Task 2

**Contrato que esta task publica:** `python3 scripts/esperar.py <url-do-preview> [--prazo 90]` imprime o JSON do
`/__esperar` e sai 0; sai 2 se o preview não responde. Recebe a URL (`MOCKUP_PREVIEW_URL`), não a pasta: é a URL que
diz a porta.

- [x] **Step 1: testes que falham** — `tests/test_esperar.py` inteiro:

```python
"""O esperar.py é o ouvido do agente: fica parado até o "Aplicar tudo" da tela e imprime o lote."""
import ast
import json
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS))

import serve  # noqa: E402


def post(url, dados):
    pedido = urllib.request.Request(url, data=json.dumps(dados).encode("utf-8"), method="POST",
                                    headers={"Content-Type": "application/json"})
    urllib.request.urlopen(pedido, timeout=5).close()


def rodar(*args):
    return subprocess.run([sys.executable, str(SCRIPTS / "esperar.py"), *args],
                          capture_output=True, text=True, timeout=30)


class Esperar(unittest.TestCase):
    def test_imprime_o_lote_que_a_tela_mandou(self):
        pasta = Path(tempfile.mkdtemp())
        (pasta / "index.html").write_text("<p>oi</p>", encoding="utf-8")
        servidor = serve.ThreadingServer(("127.0.0.1", 0), serve.make_handler(pasta))
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{servidor.server_address[1]}/"
        try:
            post(url + "__comentarios", {"variacao": 1, "texto": "título maior"})
            post(url + "__aplicar", {})
            r = rodar(url, "--prazo", "2")
        finally:
            servidor.shutdown()
            servidor.server_close()

        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([c["texto"] for c in json.loads(r.stdout)], ["título maior"])

    def test_sem_preview_sai_com_2_e_diz_o_que_fazer(self):
        r = rodar("http://127.0.0.1:9/", "--prazo", "1")

        self.assertEqual(r.returncode, 2)
        self.assertIn("serve.py", r.stderr)

    def test_so_biblioteca_padrao(self):
        for nome in ("esperar.py", "serve.py"):
            arvore = ast.parse((SCRIPTS / nome).read_text(encoding="utf-8"))
            modulos = {a.name.split(".")[0] for n in ast.walk(arvore) if isinstance(n, ast.Import) for a in n.names}
            modulos |= {n.module.split(".")[0] for n in ast.walk(arvore) if isinstance(n, ast.ImportFrom) and n.module}
            with self.subTest(nome=nome):
                self.assertLessEqual(modulos - {"detectar"}, set(sys.stdlib_module_names))


if __name__ == "__main__":
    unittest.main()
```

- [x] **Step 2: rodar e ver falhar**

Rode: `cd MK && python3 -m unittest tests.test_esperar`
Esperado: FALHA (`esperar.py` não existe: returncode 2 com "can't open file", e o `ast.parse` dá FileNotFoundError)

- [x] **Step 3: implementar** — `scripts/esperar.py`:

```python
#!/usr/bin/env python3
"""Espera o usuário clicar em "Aplicar tudo" no preview e imprime os pedidos do lote (JSON).

Uso: esperar.py <url-do-preview> [--prazo 90]
Imprime a lista de pedidos, [] (nada novo no prazo) ou {"parar": true} (o usuário clicou em Parar de ouvir).
Saída 0 = respondeu · 2 = o preview não respondeu (suba o scripts/serve.py).
"""
import argparse
import sys
from urllib.error import URLError
from urllib.request import urlopen


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--prazo", type=int, default=90)
    args = ap.parse_args()
    try:
        with urlopen(f"{args.url.rstrip('/')}/__esperar?prazo={args.prazo}", timeout=args.prazo + 15) as r:
            print(r.read().decode("utf-8"))
    except (URLError, OSError) as erro:
        print(f"esperar: o preview não respondeu em {args.url} ({erro}). Suba o scripts/serve.py.", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [x] **Step 4: rodar e ver passar**

Rode: `cd MK && python3 -m unittest tests.test_esperar`
Esperado: 3 OK

### Task 4: A tela — Refazer/Remover no balão, estados e rodapé de lote

**Arquivos:**
- Alterar: `MK/assets/harness.html`
- Teste: `MK/tests/test_harness_tela.py` (classe `Conversa`)

**Depende de:** Task 2

- [x] **Step 1: testes que falham** — na classe `Conversa`:

```python
    def test_refazer_no_balao_vira_pedido_na_fila(self):
        r = self.sondar(pagina(secao(1, '<p class="alvo">card</p>', ativa=True)), """
            setComentando(true);
            variations[0].querySelector('.alvo').click();
            $('hz-balao-refazer').click();
            await new Promise(ok => setTimeout(ok, 300));
            return {lista: $('hz-com-lista').textContent, aplicar: $('hz-aplicar').textContent};""")

        gravado = json.loads((self.pasta / ".mockup" / "comentarios.json").read_text(encoding="utf-8"))
        self.assertEqual((gravado[0]["acao"], gravado[0]["estado"]), ("refazer", "fila"))
        self.assertIn("Refazer esta parte", r["lista"])
        self.assertIn("na fila", r["lista"])
        self.assertEqual(r["aplicar"], "Aplicar tudo (1)")

    def test_aplicar_tudo_envia_o_lote_e_mostra_aplicando(self):
        (self.pasta / ".mockup").mkdir()
        (self.pasta / ".mockup" / "comentarios.json").write_text(json.dumps(
            [{"id": 1, "variacao": 1, "acao": "texto", "texto": "maior", "estado": "fila"}]), encoding="utf-8")
        r = self.sondar(pagina(secao(1, ativa=True)), """
            const antes = $('hz-ouvindo').textContent;
            $('hz-aplicar').click();
            await new Promise(ok => setTimeout(ok, 300));
            return {antes, depois: $('hz-ouvindo').textContent, desligado: $('hz-aplicar').disabled};""")

        gravado = json.loads((self.pasta / ".mockup" / "comentarios.json").read_text(encoding="utf-8"))
        self.assertEqual(gravado[0]["estado"], "enviado")
        self.assertEqual(r, {"antes": '○ ninguém ouvindo · escreva "aplica" no chat', "depois": "aplicando…",
                             "desligado": True})
```

E em `Tela`, o teste sem servidor ganha o rodapé escondido:

```python
    def test_sem_servidor_o_rodape_de_lote_some(self):
        r = self.sondar(pagina(*TRES), "return $('hz-lote').hidden;")
        self.assertTrue(r)
```

- [x] **Step 2: rodar e ver falhar**

Rode: `cd MK && python3 -m unittest tests.test_harness_tela -k refazer -k aplicar -k rodape`
Esperado: FALHA (`hz-balao-refazer`, `hz-aplicar` e `hz-lote` não existem)

- [x] **Step 3: HTML e CSS**

O balão (hoje `harness.html:520-525`) vira:

```html
<div class="hz-balao" id="hz-balao" hidden role="dialog" aria-label="Novo pedido">
  <small id="hz-balao-alvo"></small>
  <div><button class="hz-btn" id="hz-balao-refazer" type="button">Refazer</button>
       <button class="hz-btn" id="hz-balao-remover" type="button">Remover</button></div>
  <textarea id="hz-balao-texto" placeholder="Ou escreva o que ajustar aqui"></textarea>
  <div><button class="hz-btn" id="hz-balao-cancelar" type="button">Cancelar</button>
       <button class="hz-btn is-on" id="hz-balao-salvar" type="button">Salvar</button></div>
</div>
```

Na aba Notas, depois de `<ul class="hz-lista" id="hz-com-lista"></ul>`:

```html
      <div class="hz-lote" id="hz-lote">
        <span class="hz-ouvindo" id="hz-ouvindo"></span>
        <button class="hz-btn is-on" id="hz-aplicar" type="button">Aplicar tudo</button>
        <button class="hz-btn" id="hz-desfazer" type="button" hidden>Desfazer</button>
        <button class="hz-link" id="hz-parar" type="button" hidden>Parar de ouvir</button>
      </div>
```

CSS, depois da regra `.hz-balao div`:

```css
  .hz-lote { display: flex; flex-wrap: wrap; align-items: center; gap: 0.4rem; margin-top: 0.75rem; }
  .hz-lote[hidden] { display: none; }
  .hz-ouvindo { flex: 1 0 100%; color: var(--hz-muted); font-size: 0.8rem; }
  .hz-estado { color: var(--hz-muted); font-size: 0.75rem; margin-left: auto; }
```

- [x] **Step 4: JS**

`salvarComentario` aceita a ação (o texto só é obrigatório no pedido escrito):

```js
  async function salvarComentario(acao = 'texto') {
    const texto = acao === 'texto' ? balaoTexto.value.trim() : '';
    if ((acao === 'texto' && !texto) || !alvoBalao) return;
```

e o objeto enviado ao `api('/__comentarios', {...})` ganha `acao,` no começo. Os ouvintes:

```js
  $('hz-balao-salvar').addEventListener('click', () => salvarComentario());
  $('hz-balao-refazer').addEventListener('click', () => salvarComentario('refazer'));
  $('hz-balao-remover').addEventListener('click', () => salvarComentario('remover'));
```

Em `desenharComentarios`, depois de criar `topo` e antes do botão Resolver, e trocando a linha do texto:

```js
      topo.append(el('span', 'hz-estado', ESTADO[c.estado || 'fila']));
      // ...
      li.append(el('span', 'hz-li-texto', c.texto || ACAO[c.acao] || ''));
```

e, como última linha de `desenharComentarios`, `desenharLote();`. Bloco novo, logo depois de `desenharComentarios`:

```js
  // ---- lote: "Aplicar tudo" entrega os pedidos ao agente parado no scripts/esperar.py ----
  const ESTADO = { fila: 'na fila', enviado: 'aplicando…', feito: '✓ feito' };
  const ACAO = { refazer: 'Refazer esta parte', remover: 'Remover esta parte' };
  let lote = { ouvindo: false, desfazer: false };
  let enviados = new Set();
  function desenharLote() {
    const fila = comentarios.filter(c => (c.estado || 'fila') === 'fila').length;
    const agora = new Set(comentarios.filter(c => c.estado === 'enviado').map(c => c.id));
    $('hz-ouvindo').textContent = agora.size ? 'aplicando…'
      : lote.ouvindo ? '● ouvindo' : '○ ninguém ouvindo · escreva "aplica" no chat';
    $('hz-aplicar').textContent = 'Aplicar tudo' + (fila ? ' (' + fila + ')' : '');
    $('hz-aplicar').disabled = !fila || agora.size > 0;
    $('hz-desfazer').hidden = !lote.desfazer || agora.size > 0;
    $('hz-parar').hidden = !lote.ouvindo;
    const prontos = [...enviados].filter(id => !agora.has(id)).length;
    if (prontos && !agora.size) mkToast(prontos + (prontos > 1 ? ' pedidos aplicados' : ' pedido aplicado'));
    enviados = agora;
  }
  async function atualizarLote() {
    try { lote = await api('/__ouvindo'); } catch (e) { lote = { ouvindo: false, desfazer: false }; }
    await carregarComentarios();
  }
  $('hz-aplicar').addEventListener('click', async () => {
    try { await api('/__aplicar', {}); } catch (e) { mkToast('Não enviou: ' + e.message); }
    atualizarLote();
  });
  $('hz-desfazer').addEventListener('click', () => api('/__desfazer', {}).catch(e => mkToast(e.message)));
  $('hz-parar').addEventListener('click', () => api('/__parar', {}).catch(() => {}).then(atualizarLote));
  if (servido) { atualizarLote(); setInterval(atualizarLote, 2000); } else $('hz-lote').hidden = true;
```

(Se `ESTADO`/`ACAO` forem usados antes da declaração por ordem de execução, declare-os antes de
`desenharComentarios`; `mkToast` é `function` no mesmo escopo, então está içada.)

- [x] **Step 5: rodar e ver passar**

Rode: `cd MK && python3 -m unittest tests.test_harness_tela`
Esperado: todos OK

### Task 5: SKILL.md e references — abertura, revisor, ciclo de escuta

**Arquivos:**
- Criar: `MK/references/revisor.md`
- Alterar: `MK/SKILL.md`, `MK/references/iterar.md`, `MK/references/tela-do-preview.md`, `MK/references/perguntas.md`
- Teste: `MK/tests/test_skill_md.py`

**Depende de:** Tasks 3 e 4

- [x] **Step 1: teste que falha** — no fim da classe de `tests/test_skill_md.py`:

```python
    def test_abertura_sempre_3_com_revisor_e_a_escuta_da_tela(self):
        raiz = Path(__file__).resolve().parent.parent
        plano = lambda nome: " ".join((raiz / nome).read_text(encoding="utf-8").split())
        skill, iterar, revisor = plano("SKILL.md"), plano("references/iterar.md"), plano("references/revisor.md")

        self.assertNotIn("Quantas variações", skill)
        for trecho in ("sempre **3 variações**", "Revisão do mockup antes de te mostrar?", "references/revisor.md",
                       "scripts/esperar.py", "Aplicar tudo"):
            self.assertIn(trecho, skill, trecho)
        for trecho in ("__comentarios/feito", '{"parar": true}', "30 minutos", "__aplicar"):
            self.assertIn(trecho, iterar, trecho)
        self.assertNotIn("__comentarios/apagar", iterar)
        self.assertIn("no máximo 8 problemas", revisor)
```

(Se o arquivo ainda não importa `Path`, acrescente `from pathlib import Path`.)

- [x] **Step 2: rodar e ver falhar**

Rode: `cd MK && python3 -m unittest tests.test_skill_md`
Esperado: FALHA em "Quantas variações"

- [x] **Step 3: SKILL.md** (o teste `test_skill_md_cabe_em_320_linhas` continua valendo)

O título `### 3. Perguntar quantas variações e qual tema` e as linhas 127-135 viram:

```markdown
### 3. Perguntas de abertura

Antes de gerar, **dispare um `AskUserQuestion`** com estas perguntas numa só chamada. São sempre **3 variações**:
não pergunte quantas.

1. **Tema** — **Claro** / **Escuro** / **Ambos** (sugira **Ambos**). **Ambos** abre no claro com o toggle pronto e o
   passe de polimento fotografa os dois temas; **Claro**/**Escuro** só fixam qual abre primeiro.
2. **Revisão do mockup antes de te mostrar?** — **Não** (padrão, mais rápido) / **Sim, um revisor de fora olha as
   fotos** (+1 a 2 min). Com Sim, veja o passo 5b.
```

Na linha 151, apague a frase "Com uma variação só, a barra de abas some sozinha." (o comportamento do harness fica).
No 6b, `Quando havia **mais de uma variação**, confira primeiro` vira `Confira primeiro`.

No 5b, o item 4 ("Entregue a URL…") vira 5 e entra antes dele:

```markdown
4. **Revisor** (só com **Sim** no passo 3), antes de apagar as fotos: despache um subagente com o prompt de
   `references/revisor.md`, corrija o que fizer sentido e confira de novo uma vez. Sem subagente na ferramenta, pule e diga.
```

No passo 6, a linha "**Leia os comentários da tela a cada turno** (…)" vira:

```markdown
**Ouça a tela.** Depois de entregar a URL, rode `python3 <skill-dir>/scripts/esperar.py <MOCKUP_PREVIEW_URL>` e diga
ao usuário que ele pode marcar partes (Refazer, Remover ou um pedido) e clicar em **Aplicar tudo**. O ciclo, cada
pedido e quando parar: `references/iterar.md`.
```

- [x] **Step 4: references**

Em `references/iterar.md`, o parágrafo que começa em "**Leia os comentários da tela a cada turno.**" (até "não
recarrega a página.") é trocado por:

````markdown
**Ouvir a tela (passo 6).** `scripts/esperar.py <url> [--prazo 90]` fica parado até o usuário clicar em **Aplicar
tudo** e imprime os pedidos do lote em JSON. Cada um traz `id`, `acao` (`texto`, `refazer` ou `remover`), `variacao`
(1-based), `titulo`, `seletor` (caminho do elemento dentro da `<section>`), `trecho` (o texto dele), `texto` (o
pedido), `vw` e `theme`.

- **refazer:** troque aquela parte por outra versão, na mesma direção · **remover:** tire a parte e feche o vão ·
  **texto:** faça o que o pedido diz.
- Depois de cada um, marque como feito e diga no chat, em uma linha, o que mudou. Não apague: o usuário vê o ✓ e
  clica em Resolver.
  ```bash
  curl -s -X POST -H 'Content-Type: application/json' <url>__comentarios/feito -d '{"id":<id>}'
  ```
- Rode o `esperar.py` de novo. `[]` = nada no prazo: rode de novo. `{"parar": true}` (o usuário clicou em **Parar de
  ouvir**) ou 30 minutos sem pedido: pare e avise que a escuta parou e que "aplica" no chat retoma.
- Dê ao comando um timeout de pelo menos `prazo + 30` segundos na ferramenta de terminal. Saída 2 = o preview caiu:
  suba o `serve.py` de novo.
- **"aplica" no chat** (sem escuta): `curl -s -X POST -H 'Content-Type: application/json' <url>__aplicar -d '{}'` e
  depois o `esperar.py`, que devolve o lote na hora (e o Desfazer ganha a cópia de antes).
- O **Desfazer** da tela volta o `index.html` de antes do último lote; não é com você. O arquivo de comentários fica
  fora do live-reload: gravar pedido não recarrega a página.
````

Em `references/tela-do-preview.md`, depois do item **Painel lateral**:

```markdown
  - **Pedir na tela:** o balão do **Comentar** tem **Refazer** e **Remover** de um clique, além do texto. Na aba
    Notas, cada pedido mostra o estado (na fila, aplicando…, ✓ feito) e o rodapé tem **Aplicar tudo (n)**, o selo
    **● ouvindo** / **○ ninguém ouvindo**, **Parar de ouvir** e, depois de um lote, **Desfazer**.
```

Em `references/perguntas.md`:

```bash
cd MK && sed -i 's/- \*\*Quantas variações e qual tema\*\* (passo 3) — sempre menu\./- **Tema e revisor** (passo 3) — sempre menu; são sempre 3 variações./; s/(ex\.: variações + tema juntos)/(ex.: tema + revisor juntos)/; s/junto com variações e tema/junto com o tema e o revisor/' references/perguntas.md
```

`references/revisor.md` inteiro:

`````markdown
# Revisor do primeiro render (passo 5b)

Só com **Sim** no passo 3, antes de apagar as fotos do passe de polimento. Despache um subagente de propósito geral
com o prompt abaixo, preenchendo os campos. Passe só isto: sem o seu raciocínio nem o que você acha que ficou bom,
senão ele devolve a sua opinião confirmada. A lista de visuais de IA está repetida aqui porque o subagente não lê a
skill.

````
Você revisa um mockup de tela com olho de fora. Não edite nada.

Pedido do usuário: <o pedido, em uma ou duas frases>
Leitura do pedido: <a linha "Lendo como: …" do passo 1b>
Fotos (abra cada uma): <caminhos absolutos das fotos de cada variação: desktop e mobile, claro e escuro>

Procure, nesta ordem:
1. As 3 variações diferem de verdade (hierarquia, layout, densidade) ou são a mesma com outra cor?
2. Alguma caiu num visual típico de IA: fundo creme + serifa de alto contraste + terracota; quase-preto com um só
   acento ácido; "jornal" de fios finos e raio zero; slate + azul-500 + Inter?
3. Hierarquia: dá para saber em 3 segundos o que é mais importante?
4. Contraste baixo, texto cortado, sobreposição, ícone faltando, estado vazio ou de erro esquecido.
5. Dado de mentira ("Jane Doe", "Lorem", 99,99%).

Devolva no máximo 8 problemas, do mais grave ao menor, cada um com: variação, foto, o que está errado e como
corrigir. Sem problema sério, diga "ok" e por quê, em uma linha.
````

Com a lista: corrija o que fizer sentido, confira de novo uma vez (o `checar.py` e as fotos afetadas) e diga na
entrega, em uma linha, o que o revisor apontou.
`````

- [x] **Step 5: rodar e ver passar**

Rode: `cd MK && python3 -m unittest tests.test_skill_md tests.test_sem_duplicacao && wc -l SKILL.md`
Esperado: OK; SKILL.md com no máximo 320 linhas

### Task 6: Fechamento

**Arquivos:**
- Alterar: `docs/specs/2026-12-21-mockup-pedir-na-tela-e-o-agente-ouvir/plan.md` (log), `CHANGELOG.md`
- Teste: suíte completa

**Depende de:** Tasks 1-5

- [x] **Step 1: suíte completa**

Rode: `cd MK && python3 -m unittest discover -s tests && find . -name __pycache__ -prune -exec rm -rf {} +`
Esperado: OK (185 + 16 novos)

- [x] **Step 2: code review por subagente** sobre o diff contra a cópia `<scratchpad>/mk-base2`, com o template da
`sw-plan`; mostrar os achados e perguntar o que corrigir.

```bash
diff -ruN <scratchpad>/mk-base2 ~/.claude/skills/sw-frontend-mockup-preview -x __pycache__
```

- [ ] **Step 3: publicar com o sim**

```bash
make sync SKILL=sw-frontend-mockup-preview BUMP=minor && make check
```

## Ajustes durante a execução

- **2026-12-21** — o `esperar.py` recebe a URL do preview, não a pasta (o spec dizia `<dir>`): é a URL que traz a
  porta, e o agente já a tem do `MOCKUP_PREVIEW_URL`.
- **2026-12-21** — task 5: o checklist de `references/primeiro-render.md` ("leu comentarios.json a cada turno") passou a dizer "ouviu a tela (`esperar.py`)", para não contradizer o ciclo novo. Suíte: 203 OK.
- **2026-12-21** — code review (3 médios, 3 leves), corrigidos com teste: Aplicar sem ninguém ouvindo mostra "enviado · escreva aplica no chat" (o servidor diz em `/__ouvindo.entregue` se um `esperar` levou o lote, e isso sobrevive ao reload); "aplica" no chat segue mesmo com 409/400 do `__aplicar`; a tela só redesenha a lista quando o JSON muda; Parar clicado entre duas esperas vale para a próxima (e o Aplicar o desfaz); dica do pino em Refazer/Remover; `esperar.py` distingue resposta de erro (404 = serve.py antigo) de servidor fora do ar; tirado o exemplo "3 ou 5 variações". Fica: o selo "ouvindo" demora até o prazo (90 s) para cair se o agente morrer, sem perder pedido.
