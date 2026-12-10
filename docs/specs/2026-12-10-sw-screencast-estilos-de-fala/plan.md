# Plano de implementação — sw-screencast: estilos de fala

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** quem grava escolhe entre 4 estilos de fala (conversa, tutorial, apresentacao,
direto), cada um com pausa, junção de frases, emoção e ritmo próprios.

**Arquitetura:** `voz.py` aprende a juntar frases curtas e a usar uma pausa de ponto configurável.
`screencast.py` ganha a tabela `ESTILOS` e resolve o estilo pela ordem `--estilo` > roteiro >
público. Depois aplica a prioridade `--ritmo` > o que está escrito no config.yml > estilo > preset.
A chave do cache passa a incluir pausa e junção (`frases-v3`).

**Stack:** Python 3 + pytest (venv da skill), ffmpeg, edge-tts e Chatterbox.

Todos os caminhos abaixo são relativos a `~/.claude/skills/sw-screencast/` (a cópia de trabalho).
O repositório só recebe a skill no `make sync` da Task 8. Comando de teste:
`~/.cache/sw-screencast/venv/bin/python -m pytest -q <arquivos>`. Neste plano ele aparece como
`PY -m pytest`, com `PY=~/.cache/sw-screencast/venv/bin/python`.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Com `pausa_ponto=0.35` e `juntar=0`, `dividir_frases` devolve o mesmo que hoje | Task 2, step 4: os dois testes atuais de `dividir_frases` continuam passando sem mudar |
| Suíte inteira passa (pytest, node --test, smoke.sh) | Task 8, steps 1 a 3 |

---

### Task 1: Spike — junção de frases nas vozes edge-tts

O spec deixou uma suposição em aberto: juntar frases soa bem na Francisca e no Antonio, e não só na
clonada? Se não soar, a junção (`juntar`) passa a valer só para o chatterbox. Esta task responde a
isso antes de mexer no código. O script é descartável e fica no scratchpad, nunca no repositório.

**Arquivos:**
- Criar: `<scratchpad>/estilos/edge.py` (descartável)

**Depende de:** nada

- [x] **Step 1: gerar a amostra A (conversa) com Francisca e Antonio, nas versões juntada e frase a frase**

```python
# <scratchpad>/estilos/edge.py
import subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, str(Path.home() / '.claude/skills/sw-screencast/scripts'))
import voz
OUT = Path(__file__).parent
TEXTO = ("Olha, pra cadastrar um cliente é bem simples. Clica aqui em Novo, coloca o nome dele e o e-mail, "
         "e já pode salvar. Pronto! Repara que ele já aparece na lista, e você consegue usar ele direto no próximo pedido.")
BLOCOS = {'junta': ["Olha, pra cadastrar um cliente é bem simples. Clica aqui em Novo, coloca o nome dele e o e-mail, e já pode salvar.",
                    "Pronto! Repara que ele já aparece na lista, e você consegue usar ele direto no próximo pedido."],
          'frase': ["Olha, pra cadastrar um cliente é bem simples.", "Clica aqui em Novo, coloca o nome dele e o e-mail, e já pode salvar.",
                    "Pronto!", "Repara que ele já aparece na lista, e você consegue usar ele direto no próximo pedido."]}
PAUSA = {'junta': 0.2, 'frase': 0.35}
for nome in ('pt-BR-FranciscaNeural', 'pt-BR-AntonioNeural'):
    for modo, blocos in BLOCOS.items():
        with tempfile.TemporaryDirectory() as t:
            ent, filt, seq = [], '', ''
            for i, b in enumerate(blocos):
                w = Path(t) / f'{i}.wav'
                voz.gerar('edge-tts', b, w, {'nome': nome})
                ent += ['-i', str(w)]
                c = 'silenceremove=start_periods=1:start_threshold=-45dB'
                filt += f'[{i}]{c},areverse,{c}:start_silence=0.08,areverse[f{i}];'; seq += f'[f{i}]'
                if i < len(blocos) - 1:
                    filt += f'aevalsrc=0:d={PAUSA[modo]}:s=24000[s{i}];'; seq += f'[s{i}]'
            subprocess.run(['ffmpeg', '-v', 'error', '-y', *ent, '-filter_complex',
                            f'{filt}{seq}concat=n={seq.count("[")}:v=0:a=1,loudnorm=I=-16:TP=-1.5[o]',
                            '-map', '[o]', '-ac', '1', '-ar', '24000', '-q:a', '3',
                            str(OUT / f'edge-{nome[6:-6].lower()}-{modo}.mp3')], check=True)
        print(nome, modo)
```

Rode: `~/.cache/sw-screencast/venv/bin/python <scratchpad>/estilos/edge.py`
Esperado: 4 mp3 (`edge-francisca-junta.mp3`, `edge-francisca-frase.mp3`, `edge-antonio-junta.mp3` e
`edge-antonio-frase.mp3`).

- [x] **Step 2: o dono ouve e decide**

Envie os 4 arquivos com `SendUserFile` e pergunte via `AskUserQuestion`: "Na Francisca e no Antonio,
a versão juntada soa melhor que a frase a frase?" (**Sim, juntar em todas** / **Juntar só na
clonada**).

- **Deu certo se:** o dono escolhe "Sim, juntar em todas". O plano segue como está.
- **Se não:** registre em "Ajustes durante a execução". Na Task 5, `aplicar_estilo` passa a gravar
  `juntar` só quando `voz['motor'] == 'chatterbox'`; nas outras vozes, o valor fica 0. Acrescente
  esse caso ao teste da Task 5.

---

### Task 2: `dividir_frases` com pausa de ponto e junção

**Arquivos:**
- Alterar: `scripts/voz.py:115-134` (`PAUSAS`, `dividir_frases` e a primeira linha de `gerar_fala`)
- Teste: `tests/test_voz.py`

**Depende de:** nada

**Contrato que esta task publica:** `dividir_frases(texto: str, pausa_ponto: float = 0.35, juntar: int = 0) -> list[tuple[str, float]]`.
`gerar_fala` lê `opcoes['pausa_ponto']` e `opcoes['juntar']`.

- [x] **Step 1: escrever os testes que falham**

Acrescente em `tests/test_voz.py`, logo depois de `test_dividir_frases_nao_quebra_numero_nem_rota`:

```python
def test_dividir_frases_junta_frases_seguidas_ate_o_limite_e_pausa_pela_ultima():
    from voz import dividir_frases
    texto = 'Clica em Novo. Coloca o nome e salva! Pronto, ele aparece na lista de clientes do sistema.'

    blocos = dividir_frases(texto, pausa_ponto=0.2, juntar=40)

    assert blocos == [('Clica em Novo. Coloca o nome e salva!', 0.3),
                      ('Pronto, ele aparece na lista de clientes do sistema.', 0.0)]


def test_dividir_frases_frase_maior_que_o_limite_fica_sozinha():
    from voz import dividir_frases
    longa = 'Esta frase sozinha já passa do limite de junção.'

    assert dividir_frases(f'Oi. {longa} Tchau.', pausa_ponto=0.5, juntar=20) == [
        ('Oi.', 0.5), (longa, 0.5), ('Tchau.', 0.0)]


def test_gerar_fala_usa_pausa_e_juncao_das_opcoes(tmp_path, monkeypatch):
    import voz
    textos = []

    def gerar(motor, texto, saida, opcoes):
        textos.append(texto)
        import subprocess
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=duration=0.5',
                        '-ac', '1', '-ar', '24000', str(saida)], check=True)
        return 0.5
    monkeypatch.setattr(voz, 'gerar', gerar)

    voz.gerar_fala('edge-tts', 'Clica. Salva. Pronto.', tmp_path / 'f.wav', {'pausa_ponto': 0.2, 'juntar': 100})

    assert textos == ['Clica. Salva. Pronto.']
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `PY -m pytest tests/test_voz.py -q -k "junta or limite or opcoes"`
Esperado: FALHA com `TypeError: dividir_frases() got an unexpected keyword argument 'pausa_ponto'`
(e, no terceiro teste, `textos` com 3 frases).

- [x] **Step 3: escrever o mínimo que faz passar**

Em `scripts/voz.py`, troque `PAUSAS` e `dividir_frases` (linhas 115 a 126) por:

```python
def dividir_frases(texto: str, pausa_ponto: float = 0.35, juntar: int = 0) -> list[tuple[str, float]]:
    """Quebra a fala em blocos, cada um com a pausa que vem depois dele (o último, 0). Com `juntar`,
    frases seguidas viram um bloco só enquanto couberem nesse tanto de caracteres: a voz faz a pausa
    de dentro sozinha e soa menos picotada. A pausa do bloco vem da pontuação da última frase."""
    import re
    pedacos = [p.strip() for p in re.findall(r'.+?(?:\.\.\.|…|[.!?]+)(?=\s|$)|.+$', texto.strip()) if p.strip()]
    blocos = []
    for f in pedacos:
        if juntar and blocos and len(blocos[-1]) + 1 + len(f) <= juntar:
            blocos[-1] += ' ' + f
        else:
            blocos.append(f)
    pausas = {'...': 0.15, '.': pausa_ponto, '!': pausa_ponto + 0.1, '?': pausa_ponto + 0.1}
    saida = []
    for i, b in enumerate(blocos):
        fim = '...' if b.endswith(('...', '…')) else b[-1]
        saida.append((b, 0.0 if i == len(blocos) - 1 else round(pausas.get(fim, 0.25), 2)))
    return saida
```

Em `gerar_fala`, troque `frases = dividir_frases(texto)` por:

```python
    frases = dividir_frases(texto, float(opcoes.get('pausa_ponto', 0.35)), int(opcoes.get('juntar', 0)))
```

Antes, confirme que `PAUSAS` não é usada em nenhum outro lugar:
`grep -rn PAUSAS scripts tests` (esperado: nenhuma linha depois da troca).

- [x] **Step 4: rodar os testes de voz e confirmar que passam**

Rode: `PY -m pytest tests/test_voz.py -q`
Esperado: todos PASSAM, incluindo `test_dividir_frases_da_a_pausa_pela_pontuacao` e
`test_dividir_frases_nao_quebra_numero_nem_rota`, sem nenhuma mudança neles (restrição verificável 1).

---

### Task 3: cache sensível a pausa e junção (`frases-v3`)

**Arquivos:**
- Alterar: `scripts/storyboard.py:23-26` (`chave_voz`)
- Teste: `tests/test_storyboard.py`

**Depende de:** nada

- [x] **Step 1: escrever o teste que falha**

Acrescente em `tests/test_storyboard.py`, depois de `test_chave_muda_com_a_fala_e_com_a_voz_e_se_repete_para_o_mesmo_par`:

```python
def test_chave_muda_com_a_pausa_e_com_a_juncao_do_estilo():
    base = chave_voz(VOZ, 'Salvamos.')

    outra_pausa = chave_voz({**VOZ, 'pausa_ponto': 0.2}, 'Salvamos.')
    outra_juncao = chave_voz({**VOZ, 'juntar': 130}, 'Salvamos.')

    assert len({base, outra_pausa, outra_juncao}) == 3
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `PY -m pytest tests/test_storyboard.py -q -k juncao`
Esperado: FALHA (as três chaves saem iguais, o set tem 1 item).

- [x] **Step 3: escrever o mínimo que faz passar**

Em `scripts/storyboard.py`, troque o comentário e a linha `partes = ...` de `chave_voz` por:

```python
    # 'frases-v3': blocos de frases (junção e pausa do estilo), 80 ms de respiro no fim de cada bloco e
    # volume igualado; trocar o jeito de gerar muda a versão e regera o cache antigo
    partes = ['frases-v3'] + [str(voz.get(k, '')) for k in ('motor', 'nome', 'velocidade', 'tom', 'modelo', 'amostra',
                                                             'pausa_ponto', 'juntar')]
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `PY -m pytest tests/test_storyboard.py -q`
Esperado: todos PASSAM.

---

### Task 4: `estilo` no roteiro

**Arquivos:**
- Alterar: `scripts/roteiro.py:33-38` (dataclass `Roteiro`) e `scripts/roteiro.py:79` (`return` de `carregar`)
- Teste: `tests/test_roteiro.py`

**Depende de:** nada

**Contrato que esta task publica:** `Roteiro.estilo: str | None` (o texto como veio do yml, sem validar).

- [x] **Step 1: escrever o teste que falha**

Acrescente no fim de `tests/test_roteiro.py`:

```python
def test_roteiro_le_o_estilo_quando_existe_e_fica_none_sem_ele(tmp_path):
    passos = 'passos:\n  - { fala: "Oi.", acao: { clicar: "#a" } }\n'
    com = escrever(tmp_path, 'titulo: T\nestilo: tutorial\n' + passos)
    assert carregar(com).estilo == 'tutorial'

    sem = escrever(tmp_path, 'titulo: T\n' + passos)
    assert carregar(sem).estilo is None
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `PY -m pytest tests/test_roteiro.py -q -k estilo`
Esperado: FALHA com `AttributeError: 'Roteiro' object has no attribute 'estilo'`.

- [x] **Step 3: escrever o mínimo que faz passar**

Na dataclass `Roteiro`, depois de `capitulos`:

```python
    estilo: str | None = None
```

No `return` de `carregar`:

```python
    return Roteiro(titulo, str(dados.get('publico', 'interno')), list(dados.get('mascarar') or []), capitulos,
                   str(dados['estilo']).strip() if dados.get('estilo') else None)
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `PY -m pytest tests/test_roteiro.py -q`
Esperado: todos PASSAM. Rode também `grep -rn "Roteiro(" scripts tests` e confirme que nenhuma outra
chamada quebrou; o campo novo tem valor padrão.

---

### Task 5: tabela de estilos e resolução da voz

**Arquivos:**
- Alterar: `scripts/screencast.py:312` (depois de `_RITMO_CLONADA`) e `scripts/screencast.py:327-334` (depois de `escolher_voz`)
- Teste: `tests/test_screencast.py`

**Depende de:** Task 2 (as chaves `pausa_ponto` e `juntar` que `gerar_fala` lê)

**Contrato que esta task publica:**
- `ESTILOS: dict[str, dict]` e `ESTILO_DO_PUBLICO: dict[str, str]`;
- `resolver_estilo(do_comando: str | None, do_roteiro: str | None, publico: str) -> str`;
- `aplicar_estilo(voz: dict, estilo: str, ritmo: str | None, escritos: set[str]) -> dict`;
- `voz_da_demo(cfg: dict, preset: str | None, ritmo: str | None, estilo: str) -> dict`.

- [x] **Step 1: escrever os testes que falham**

Acrescente em `tests/test_screencast.py`, depois de `test_escolher_voz_recusa_preset_desconhecido`:

```python
def test_resolver_estilo_comando_vence_roteiro_que_vence_o_publico():
    from screencast import resolver_estilo
    assert resolver_estilo(None, None, 'interno') == 'conversa'
    assert resolver_estilo(None, None, 'cliente') == 'tutorial'
    assert resolver_estilo(None, None, 'apresentacao') == 'apresentacao'
    assert resolver_estilo(None, 'direto', 'cliente') == 'direto'
    assert resolver_estilo('tutorial', 'direto', 'interno') == 'tutorial'


def test_estilo_define_pausa_juncao_ritmo_e_emocao_da_clonada():
    from screencast import voz_da_demo
    cfg = {'voz': {'motor': 'edge-tts', 'amostra': '~/x.wav'}}

    clonada = voz_da_demo(cfg, 'clonada', None, 'conversa')
    francisca = voz_da_demo(cfg, 'francisca', None, 'tutorial')

    assert (clonada['ritmo'], clonada['emocao'], clonada['pausa_ponto'], clonada['juntar']) == (1.15, 0.45, 0.2, 130)
    assert (francisca['velocidade'], francisca['pausa_ponto'], francisca['juntar']) == ('-5%', 0.5, 0)
    assert 'emocao' not in francisca


def test_estilo_vence_o_preset_mas_perde_para_o_config_e_para_o_ritmo_pedido():
    from screencast import voz_da_demo
    cfg_escrito = {'voz': {'motor': 'chatterbox', 'ritmo': 1.1, 'emocao': 0.4}}

    preset = voz_da_demo({'voz': {'motor': 'edge-tts'}}, 'francisca', None, 'direto')
    escrito = voz_da_demo(cfg_escrito, None, None, 'apresentacao')
    pedido = voz_da_demo(cfg_escrito, None, 'lento', 'apresentacao')

    assert preset['velocidade'] == '+8%'
    assert (escrito['ritmo'], escrito['emocao'], escrito['pausa_ponto']) == (1.1, 0.4, 0.3)
    assert pedido['ritmo'] == 1.03


def test_estilo_desconhecido_e_recusado_com_a_lista():
    from screencast import voz_da_demo
    with pytest.raises(ConfigInvalida, match='conversa, tutorial, apresentacao, direto'):
        voz_da_demo({'voz': {'motor': 'edge-tts'}}, None, None, 'poetico')
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `PY -m pytest tests/test_screencast.py -q -k "estilo"`
Esperado: FALHA com `ImportError: cannot import name 'resolver_estilo'`.

- [x] **Step 3: escrever o mínimo que faz passar**

Em `scripts/screencast.py`, logo depois de `_RITMO_CLONADA = ...`:

```python
# Estilos de fala, decididos de ouvido nas amostras com a voz clonada. juntar = tamanho máximo (em
# caracteres) do bloco de frases que a voz gera de uma vez; pausa_ponto = silêncio depois de um ponto.
ESTILOS = {
    'conversa': {'ritmo': 'normal', 'emocao': 0.45, 'pausa_ponto': 0.20, 'juntar': 130},
    'tutorial': {'ritmo': 'lento', 'emocao': 0.35, 'pausa_ponto': 0.50, 'juntar': 0},
    'apresentacao': {'ritmo': 'agil', 'emocao': 0.55, 'pausa_ponto': 0.30, 'juntar': 90},
    'direto': {'ritmo': 'agil', 'emocao': 0.30, 'pausa_ponto': 0.25, 'juntar': 0},
}
ESTILO_DO_PUBLICO = {'interno': 'conversa', 'cliente': 'tutorial', 'apresentacao': 'apresentacao'}
```

Logo depois de `escolher_voz`:

```python
def resolver_estilo(do_comando: str | None, do_roteiro: str | None, publico: str) -> str:
    return do_comando or do_roteiro or ESTILO_DO_PUBLICO.get(publico, 'conversa')


def aplicar_estilo(voz: dict, estilo: str, ritmo: str | None, escritos: set[str]) -> dict:
    """Ordem: --ritmo pedido > o que o dono escreveu no config.yml > estilo > preset."""
    if estilo not in ESTILOS:
        raise ConfigInvalida(f'estilo {estilo} desconhecido; use: {", ".join(ESTILOS)}')
    e = ESTILOS[estilo]
    if ritmo is not None or not escritos & {'ritmo', 'velocidade', 'tom'}:
        voz = aplicar_ritmo(voz, ritmo or e['ritmo'])
    voz = {**voz, 'pausa_ponto': e['pausa_ponto'], 'juntar': e['juntar']}
    if voz['motor'] == 'chatterbox' and 'emocao' not in escritos:
        voz['emocao'] = e['emocao']
    return voz


def voz_da_demo(cfg: dict, preset: str | None, ritmo: str | None, estilo: str) -> dict:
    # com --voz, escolher_voz só aproveita a amostra do config: nada dele conta como escrito
    escritos = set(cfg['voz']) if preset is None else set()
    return aplicar_estilo(escolher_voz(cfg['voz'], preset), estilo, ritmo, escritos)
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `PY -m pytest tests/test_screencast.py -q -k "estilo or voz or ritmo"`
Esperado: todos PASSAM, incluindo os testes antigos de `escolher_voz` e de ritmo, que não mudam.

---

### Task 6: ligar o estilo em `gravar`, `storyboard`, `ouvir` e no CLI

**Arquivos:**
- Alterar: `scripts/screencast.py:103-112` (`ouvir`), `scripts/screencast.py:342-354` (`gravar`),
  `scripts/screencast.py:382-406` (`storyboard`) e `scripts/screencast.py:470-520` (argumentos e chamadas no `main`)
- Teste: `tests/test_screencast.py`

**Depende de:** Task 4 e Task 5

- [x] **Step 1: escrever os testes que falham**

Em `tests/test_screencast.py`, troque os nomes esperados nos dois testes de `ouvir`:
- em `test_ouvir_passa_pelo_glossario_e_entrega_mp3`, as duas ocorrências de
  `ouvir-config-normal.mp3` viram `ouvir-config-conversa-normal.mp3`;
- em `test_ouvir_cada_voz_e_ritmo_ganha_o_proprio_mp3`, a tupla esperada vira
  `('ouvir-francisca-conversa-agil.mp3', 'ouvir-antonio-conversa-lento.mp3')`.

Depois acrescente:

```python
def test_ouvir_sem_estilo_usa_o_publico_padrao_e_cada_estilo_tem_seu_mp3(tmp_path, monkeypatch):
    import screencast
    opcoes = []

    def gerar(motor, texto, saida, op):
        opcoes.append(op)
        import subprocess
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=duration=1',
                        '-ac', '1', '-ar', '24000', str(saida)], check=True)
        return 1.0
    (tmp_path / 'docs/demos').mkdir(parents=True)
    (tmp_path / 'docs/demos/config.yml').write_text('alvo: { url: "http://127.0.0.1:9" }\n'
                                                     'publico_padrao: cliente\nvoz: { motor: fake }\n')
    monkeypatch.setattr(screencast, 'gerar_voz', gerar)

    padrao = screencast.ouvir(tmp_path, 'Oi.')
    direto = screencast.ouvir(tmp_path, 'Oi.', estilo='direto')

    assert (padrao.name, direto.name) == ('ouvir-config-tutorial-lento.mp3', 'ouvir-config-direto-agil.mp3')
    assert [o['pausa_ponto'] for o in opcoes] == [0.5, 0.25]


def test_storyboard_usa_o_estilo_do_roteiro_e_o_comando_passa_por_cima(tmp_path, monkeypatch):
    opcoes = []

    def gerar(motor, texto, saida, op):
        opcoes.append(op)
        saida.parent.mkdir(parents=True, exist_ok=True); saida.write_bytes(b'x')
        return 1.0
    sc, raiz, demo = _demo_storyboard(tmp_path, monkeypatch, gerar)
    monkeypatch.setattr('storyboard.duracao', lambda wav: 1.0)
    roteiro = demo / 'roteiro.yml'
    roteiro.write_text('estilo: tutorial\n' + roteiro.read_text(encoding='utf-8'), encoding='utf-8')

    sc.storyboard(raiz, roteiro)
    sc.storyboard(raiz, roteiro, estilo='direto')

    assert [o['pausa_ponto'] for o in opcoes] == [0.5, 0.5, 0.25, 0.25]
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `PY -m pytest tests/test_screencast.py -q -k "ouvir or storyboard_usa_o_estilo"`
Esperado: FALHA com `TypeError: ... unexpected keyword argument 'estilo'` e nomes de mp3 diferentes.

- [x] **Step 3: escrever o mínimo que faz passar**

`ouvir` inteira:

```python
def ouvir(raiz: Path, frase: str, voz_preset: str | None = None, ritmo: str | None = None,
          estilo: str | None = None) -> Path:
    """Fala de teste com a voz, o estilo, o ritmo e o glossário de verdade, para ouvir antes de gravar."""
    cfg = carregar_config(raiz)
    estilo = resolver_estilo(estilo, None, cfg['publico_padrao'])
    voz = voz_da_demo(cfg, voz_preset, ritmo, estilo)
    pasta = raiz / 'docs/demos/.ouvir'
    wav, _ = voz_em_cache(pasta, voz, falada(frase, carregar_glossario(raiz)), gerar_voz)
    mp3 = pasta / f'ouvir-{voz_preset or "config"}-{estilo}-{ritmo or ESTILOS[estilo]["ritmo"]}.mp3'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(wav), '-q:a', '3', str(mp3)], check=True)
    return mp3
```

Em `gravar`, acrescente `estilo: str | None = None` ao fim da assinatura e troque a linha
`voz = escolher_voz(cfg['voz'], 'clonada' if voz_clonada else voz_preset, ritmo)` por:

```python
    voz = voz_da_demo(cfg, 'clonada' if voz_clonada else voz_preset, ritmo, resolver_estilo(estilo, r.estilo, r.publico))
```

Em `storyboard`, a assinatura vira
`def storyboard(raiz: Path, roteiro_path: Path, voz_preset: str | None = None, ritmo_fala: str | None = None, estilo: str | None = None) -> list[Path]:`.
Troque `voz = escolher_voz(cfg['voz'], voz_preset, ritmo_fala)` por:

```python
    estilo = resolver_estilo(estilo, r.estilo, r.publico)
    voz = voz_da_demo(cfg, voz_preset, ritmo_fala, estilo)
```

Troque a linha `rotulo = ...` por:

```python
    rotulo = (voz_preset or voz.get('nome') or voz['motor']) + f' · {estilo}' + (f' · {ritmo_fala}' if ritmo_fala else '')
```

No `main`, depois de `ap.add_argument('--ritmo', ...)`:

```python
    ap.add_argument('--estilo', choices=list(ESTILOS), help='estilo de fala: conversa, tutorial, apresentacao ou direto')
```

Nas três chamadas, acrescente `estilo=a.estilo`:
- `gravar(..., ritmo=a.ritmo, estilo=a.estilo)`
- `storyboard(raiz, a.roteiro.resolve(), a.voz, a.ritmo, estilo=a.estilo)`
- `ouvir(raiz, a.frase, a.voz, a.ritmo, estilo=a.estilo)`

- [x] **Step 4: rodar os testes da área e confirmar que passam**

Rode: `PY -m pytest tests/test_screencast.py tests/test_storyboard.py -q`
Esperado: todos PASSAM. Confirme também que não sobrou chamada a `escolher_voz` fora de `voz_da_demo`:
`grep -n "escolher_voz(" scripts/screencast.py` (esperado: a definição e a linha dentro de `voz_da_demo`).

---

### Task 7: texto da skill (Fase 1, Falas por estilo e voz.md)

**Arquivos:**
- Alterar: `SKILL.md:60-80` (perguntas da Fase 1) e `SKILL.md:120-135` (regras de escrita da Fase 2)
- Alterar: `references/roteiro.md:8` (tabela de campos) e `references/roteiro.md:84-100` ("Falas por público")
- Alterar: `references/voz.md` (seção de ritmo)

**Depende de:** Task 6

TDD não se aplica a esta task, que só mexe em texto. A verificação é ler o resultado e rodar os
greps do step 4.

- [x] **Step 1: SKILL.md, Fase 1**

A linha do **Público** (60-64) passa a dizer que o público só sugere o estilo. Logo depois dela entra:

```markdown
- **Estilo de fala:** **Conversa** (alguém do lado explicando: "olha", "repara", frases encadeadas,
  pausas curtas), **Tutorial** (passo a passo calmo: "primeiro… depois… por último"), **Apresentação**
  (o ganho antes do clique, mais animada) ou **Direto** (só a ação e o efeito). Marque como
  recomendada a sugerida pelo público: interno → Conversa, cliente → Tutorial, apresentação →
  Apresentação. Vai para `estilo:` no roteiro. Cada estilo já traz pausa, junção de frases, emoção da
  voz clonada e ritmo.
```

A linha do **Ritmo** (77) passa a ter a primeira opção **Manter o do estilo (Recomendado)**, seguida
de Lento, Normal e Ágil. Só a escolha explícita vira `--ritmo`.

- [x] **Step 2: SKILL.md, Fase 2**

Na regra de tom das falas (linha 125), troque "no tom do público" por "no jeito do estilo escolhido".
Troque também a referência "Exemplos por público em `references/roteiro.md`" por "Exemplos por
estilo em `references/roteiro.md`". Nos comandos `storyboard`, `gravar` e `ouvir` que a skill
mostra, acrescente `--estilo <estilo>` apenas quando o dono escolheu um estilo diferente do que está
no roteiro.

- [x] **Step 3: references/roteiro.md e references/voz.md**

Na tabela de campos, depois de `publico`, acrescente:

```markdown
| `estilo` | não | `conversa`, `tutorial`, `apresentacao` ou `direto`; sem ele, vale o sugerido pelo `publico` |
```

Troque a seção "Falas por público" (a primeira tabela) por:

```markdown
## Falas por estilo

| Estilo | Como escrever | Exemplo |
|---|---|---|
| `conversa` | fala com "você", usa "olha", "repara" e "pronto", encadeia com vírgula | "Olha, pra cadastrar um cliente é bem simples. Clica aqui em Novo, coloca o nome dele e o e-mail, e já pode salvar." |
| `tutorial` | um passo por frase, com "primeiro", "depois" e "por último" | "Primeiro, clique em Novo. Depois, preencha o nome e o e-mail. Por último, clique em Salvar." |
| `apresentacao` | o ganho vem antes do clique; frases curtas que vendem | "Cadastrar um cliente leva segundos. Novo, nome, e-mail, e pronto!" |
| `direto` | só a ação e o efeito, sem enfeite | "Clique em Novo. Preencha nome e e-mail. Salve." |
```

A subseção "Fala com consequência" fica como está, porque o público continua dizendo quanto do
detalhe técnico aparece. Em `references/voz.md`, na seção de ritmo, acrescente:

```markdown
**Estilo e prioridade.** O estilo de fala traz ritmo, pausa depois do ponto, junção de frases e (na
clonada) emoção. Ordem de quem vence: `--ritmo` > o que está escrito em `voz:` no config.yml >
estilo > preset da voz. Com `--voz <preset>`, só a `amostra` do config é aproveitada, e o estilo vence
o preset. A versão 0.5.0 regera o cache de vozes (`frases-v3`).
```

- [x] **Step 4: conferir o texto**

Rode: `grep -n "estilo" SKILL.md references/roteiro.md references/voz.md | head -30`
Esperado: as entradas acima aparecem.
Rode: `grep -rniE "pcmso|\baso\b|esocial" SKILL.md references scripts tests`
Esperado: nenhuma linha (nenhum termo de domínio entrou na skill).

---

### Task 8: verificação final e publicação

**Arquivos:**
- Alterar: `/var/www/ai-marketplace/CHANGELOG.md`
- Alterar (via `make sync`): `/var/www/ai-marketplace/plugins/sw-screencast/`, `marketplace.json`, `README.md`

**Depende de:** Task 7

- [x] **Step 1: suíte Python inteira**

Rode: `cd ~/.claude/skills/sw-screencast && PY -m pytest -q`
Esperado: tudo passa (141 testes de antes + os novos).

- [x] **Step 2: testes node**

Rode: `cd ~/.claude/skills/sw-screencast && node --test tests/*.test.mjs`
Esperado: `fail 0`.

- [x] **Step 3: smoke**

Rode: `cd ~/.claude/skills/sw-screencast && bash tests/smoke.sh`
Esperado: `smoke ok`.

- [x] **Step 4: publicar (só com o "sim" do dono no checkpoint)**

Rode: `cd /var/www/ai-marketplace && make sync SKILL=sw-screencast BUMP=minor`
Esperado: a versão sobe para 0.5.0.

Acrescente no `CHANGELOG.md` a entrada da sw-screencast v0.5.0, em "### Adicionado": estilos de
fala (conversa, tutorial, apresentação e direto), com junção de frases, pausa por estilo e a ordem de
prioridade com o config.yml.

Antes do commit, rode `make check` e o grep de conteúdo staged:

```bash
git diff --cached | grep -nE "/(home|Users)/|<pasta temporária da sessão>|@gmail" || echo limpo
```

Esperado: "nada sensível detectado" e "limpo".

## Ajustes durante a execução

- **2026-12-10** — Base da revisão final: 788d9ae72fd1fb35d6a99033534b1db628278805 (a skill muda em ~/.claude/skills e entra no repo pelo make sync; a cópia anterior fica em scratchpad/estilos/skill-antes para o diff).
- **2026-12-10** — Task 1 (spike): o dono ouviu Francisca e Antonio e escolheu "juntar em todas"; plano segue sem mudança.
- **2026-12-10** — Texto além do plano (Task 7): em `references/roteiro.md`, a tabela antiga por público ficou como "Detalhe por público", porque o público ainda decide o nível técnico; `references/voz.md` ganhou a tabela dos 4 estilos, e "Frase a frase" virou "Blocos de frases"; no SKILL.md, os comandos `storyboard`/`gravar` passaram a ter `[--ritmo]` opcional, com uma nota sobre `--estilo`.
- **2026-12-10** — Correções do juiz e do code review (o dono pediu "corrigir todos"):
  - `--voz clonada` com o config em chatterbox mantém `cfg`, `emocao` e `ritmo` do config (`_ajuste_clonada`), coerente com a decisão "config.yml vence";
  - cada chave de ritmo escrita (`ritmo`, `velocidade`, `tom`) vale sozinha;
  - o mp3 do `ouvir` leva "config" no nome quando o ritmo vem do config;
  - o `storyboard` valida estilo e voz antes do ensaio;
  - o Estilo passou para a 1ª chamada da Fase 1 (o "Ouvir antes" já usa o estilo), e a Tela foi para a 2ª;
  - os textos que ainda falavam em pausa fixa e no tom pelo público foram corrigidos, e o comentário órfão em `voz.py` saiu.
  - Resultado: 4 testes novos, e um teste renomeado para o que ele verifica.
