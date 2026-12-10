# Plano de implementação — sw-screencast: pronúncia genérica e voz mais solta

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Onde mexer:** todos os caminhos abaixo são relativos à skill local, `~/.claude/skills/sw-screencast`
(chamada de `$SK`). **Não edite a cópia em `plugins/` do repositório**: ela é gerada por
`make sync SKILL=sw-screencast BUMP=minor`, que roda só na publicação, depois da última task.
Python dos testes: `PY=~/.cache/sw-screencast/venv/bin/python`; rode tudo de dentro de `$SK`.

**Objetivo:** pronúncia conferível e sem domínio fixo (regra de sílaba, glossário por projeto,
comando `termos`, faixa no storyboard), mais o respiro de 80 ms e a clonada a 1,15×.

**Arquitetura:** `pronuncia.analisar()` passa a ser a única fonte do texto falado e devolve as
trocas com a origem; `falada()` vira um atalho dela. `screencast.py` lê o glossário
`docs/demos/pronuncia.yml` e o repassa para `gravar`, `storyboard`, `termos` e `ouvir`. O
storyboard mostra as trocas numa faixa. Em `voz.py`, o corte de silêncio guarda 80 ms no fim de
cada frase.

**Stack:** Python 3.13 (pytest), ffmpeg, Node (Playwright) só no smoke.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Nenhum termo de domínio no código da skill | Task 9, step 3 (grep) |
| `pronuncia.py` não importa `yaml` | Task 9, step 3 (grep) |
| `analisar` é a única fonte do texto falado | Task 9, step 3 (grep: ninguém monta texto falado fora de `falada`/`analisar`) |
| Suíte inteira verde (`pytest` + `node --test tests/*.test.mjs`) | Task 9, step 5 |

**Ordem:** a suposição de maior risco é "o respiro de 80 ms deixa a emenda menos seca", porque só
o ouvido do dono responde a ela. Por isso a Task 1 é um spike de amostras. As demais seguem a
dependência: regra → glossário → integração → `termos` → storyboard → voz → `ouvir` → docs.

---

### Task 1: Spike — o respiro de 80 ms soa melhor? (descartável)

**Arquivos:**
- Criar: `$SCRATCH/respiro/amostras.py` (fora da skill e do repositório, descartável; `SCRATCH` = diretório temporário da sessão)

**Depende de:** nada

Deu certo se o dono escolher a v2 ou disser que tanto faz. Se preferir a v1, o respiro sai do
plano: pule a Task 7 inteira **exceto** o step dos ritmos e registre isso em "Ajustes durante a
execução". O código deste spike não vai para a skill.

- [x] **Step 1: escrever o gerador de amostras v1 × v2**

```python
# $SCRATCH/respiro/amostras.py
import os, subprocess, sys, tempfile
from pathlib import Path
SK = Path.home() / '.claude/skills/sw-screencast/scripts'
sys.path.insert(0, str(SK))
os.environ['HF_HOME'] = str(Path.home() / '.cache/sw-screencast/hf')
import voz
from voz import dividir_frases

TEXTO = ('Olha só, pra cadastrar um cliente é bem simples. Clica em Novo, coloca o nome... e salva. '
         'Pronto! Ele já aparece na lista.')
SAIDA = Path(__file__).parent

def juntar(motor, opcoes, guardar, saida):
    frases = dividir_frases(TEXTO)
    with tempfile.TemporaryDirectory() as t:
        ent, filt, seq = [], '', ''
        for i, (f, pausa) in enumerate(frases):
            w = Path(t) / f'{i}.wav'; voz.gerar(motor, f, w, opcoes); ent += ['-i', str(w)]
            ini = 'silenceremove=start_periods=1:start_threshold=-45dB'
            fim = ini + (':start_silence=0.08' if guardar else '')
            filt += f'[{i}]{ini},areverse,{fim},areverse[f{i}];'; seq += f'[f{i}]'
            if pausa:
                filt += f'aevalsrc=0:d={pausa}:s=24000[s{i}];'; seq += f'[s{i}]'
        subprocess.run(['ffmpeg', '-v', 'error', '-y', *ent, '-filter_complex',
                        f'{filt}{seq}concat=n={seq.count("[")}:v=0:a=1,loudnorm=I=-16:TP=-1.5[o]',
                        '-map', '[o]', '-ac', '1', '-ar', '24000', '-q:a', '3', str(saida)], check=True)

for nome, motor, op in [('francisca', 'edge-tts', {'nome': 'pt-BR-FranciscaNeural', 'velocidade': '+0%'}),
                        ('clonada', 'chatterbox', {'ritmo': 1.15})]:
    for guardar, v in [(False, 'v1-corte-seco'), (True, 'v2-respiro-80ms')]:
        juntar(motor, op, guardar, SAIDA / f'{nome}-{v}.mp3')
print('ok')
```

- [x] **Step 2: gerar as 4 amostras**

Rode: `mkdir -p $SCRATCH/respiro && ~/.cache/sw-screencast/venv/bin/python $SCRATCH/respiro/amostras.py`
Esperado: `ok` e quatro mp3 (francisca e clonada, v1 e v2) na pasta.

- [x] **Step 3: mandar ao dono e perguntar**

Envie os 4 mp3 com `SendUserFile` e pergunte via `AskUserQuestion`: **v2 (respiro) soa melhor** /
**tanto faz** / **v1 (corte seco) soa melhor**. Registre a resposta em "Ajustes durante a execução".

---

### Task 2: Regra de sílaba ampliada e plural de sigla

**Arquivos:**
- Alterar: `scripts/pronuncia.py:17` e `scripts/pronuncia.py:68-72` e `scripts/pronuncia.py:84`
- Teste: `tests/test_pronuncia.py`

**Depende de:** nada

**Contrato que esta task publica:** `silabavel(palavra: str) -> bool`; `soletrar(sigla: str) -> str`

- [x] **Step 1: escrever os testes que falham**

Acrescente ao fim de `tests/test_pronuncia.py`:

```python
import pytest  # noqa: E402
from pronuncia import silabavel  # noqa: E402


@pytest.mark.parametrize('palavra', ['OK', 'WEB', 'APP', 'LOG', 'NOVO', 'SAIR', 'TAG', 'BOT'])
def test_palavra_em_caixa_alta_que_se_le_como_palavra_e_silabavel(palavra):
    assert silabavel(palavra)


@pytest.mark.parametrize('sigla', ['XKQ', 'PRTB', 'BCDF', 'MVPQ'])
def test_sigla_inventada_sem_silaba_possivel_nao_e_silabavel(sigla):
    assert not silabavel(sigla)


def test_sigla_inventada_sem_silaba_e_soletrada_e_palavra_fica():
    assert falada('Abra o XKQ e clique em APP.') == 'Abra o xis cá quê e clique em APP.'


def test_plural_minusculo_de_sigla_soletra_a_base_e_mantem_o_s():
    assert falada('Baixe os PDFs.') == 'Baixe os pê dê efes.'
    assert falada('Veja os APPs.') == 'Veja os APPs.'


def test_caixa_alta_com_acento_fica_intocada():
    assert falada('NÃO salve agora.') == 'NÃO salve agora.'
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `$PY -m pytest tests/test_pronuncia.py -q`
Esperado: FALHA com `ImportError: cannot import name 'silabavel'`.

- [x] **Step 3: implementar a regra**

Em `scripts/pronuncia.py`, troque a linha `VOGAIS = set('AEIOU')` por:

```python
_ATAQUE = r'(?:[BCDFGPTV]R|[BCFGP]L|CH|LH|NH|[BCDFGHJKLMNPQRSTVWXYZ])?'
_CODA = '[LMNRSXZCPTKBDG]'
_SILABAVEL = re.compile(rf'^(?:{_ATAQUE}[AEIOU]{_CODA}?)+(?:({_CODA})\1)?$')
```

Troque a função `_sigla` inteira por:

```python
def silabavel(palavra: str) -> bool:
    """Dá para dividir em sílabas do português (ataque + vogal + coda)? Então se lê como palavra."""
    return bool(_SILABAVEL.match(palavra))


def soletrar(sigla: str) -> str:
    return ' '.join(LETRAS[c] for c in sigla)


def _sigla_falada(s: str) -> tuple[str, str | None]:
    """Como a sigla é dita e a origem da troca (None quando fica igual)."""
    if s in SIGLAS_PALAVRA:
        return s, None
    if s in SIGLAS:
        return soletrar(s), 'lista'
    if silabavel(s):
        return s, None
    return soletrar(s), 'silaba'


def _sigla(m: re.Match) -> str:
    return _sigla_falada(m.group(1))[0] + m.group(2)
```

E, em `falada`, troque `t = re.sub(r'\b[A-Z]{2,5}\b', _sigla, t)` por:

```python
    t = re.sub(r'\b([A-Z]{2,5})(s?)\b', _sigla, t)
```

- [x] **Step 4: rodar e confirmar que passa (com a regressão)**

Rode: `$PY -m pytest tests/test_pronuncia.py -q`
Esperado: todos passam, incluindo os antigos (`NOVO`, `OK`, `PIX`, `CEP`, `PDF`, `API`, `ID`, `UF`).

---

### Task 3: `analisar` com glossário protegido e trocas com origem

**Arquivos:**
- Alterar: `scripts/pronuncia.py:80-90`
- Teste: `tests/test_pronuncia.py`

**Depende de:** Task 2

**Contrato que esta task publica:**
- `ler_glossario(texto: str) -> dict[str, str]` (levanta `ValueError('linha N: …')`)
- `analisar(texto: str, glossario: dict[str, str] | None = None) -> tuple[str, list[dict]]`, cada troca `{'termo', 'dito', 'origem'}` com origem em `glossario|lista|silaba|termo`, sem repetição
- `falada(texto: str, glossario: dict[str, str] | None = None) -> str`

- [x] **Step 1: escrever os testes que falham**

Acrescente ao fim de `tests/test_pronuncia.py`:

```python
from pronuncia import analisar, ler_glossario  # noqa: E402


def test_glossario_vence_a_lista_e_a_regra_e_casa_so_termo_inteiro():
    g = {'API': 'ápi', 'ZQX': 'zéquis'}
    assert falada('Use a API, o ZQX e a APIX.', g) == 'Use a ápi, o zéquis e a APIX.'


def test_glossario_aceita_hifen_e_varias_palavras_e_respeita_maiusculas():
    g = {'NF-e': 'nota fiscal eletrônica', 'Painel Geral': 'painel jeral'}
    assert falada('Emita a NF-e no Painel Geral, não no painel geral.', g) == \
        'Emita a nota fiscal eletrônica no painel jeral, não no painel geral.'


def test_texto_trocado_pelo_glossario_nao_e_reprocessado():
    assert falada('Veja a XYZ.', {'XYZ': 'NR sete e/ou PDF'}) == 'Veja a NR sete e/ou PDF.'


def test_analisar_devolve_cada_troca_uma_vez_com_a_origem():
    falado, trocas = analisar('O XKQ e o PDF. De novo o PDF, no dashboard.', {'XKQ': 'xiquê'})
    assert falado == 'O xiquê e o pê dê efe. De novo o pê dê efe, no déchbord.'
    assert trocas == [{'termo': 'XKQ', 'dito': 'xiquê', 'origem': 'glossario'},
                      {'termo': 'PDF', 'dito': 'pê dê efe', 'origem': 'lista'},
                      {'termo': 'dashboard', 'dito': 'déchbord', 'origem': 'termo'}]


def test_analisar_marca_a_sigla_soletrada_pela_regra_de_silaba():
    assert analisar('Abra o BCDF.')[1] == [{'termo': 'BCDF', 'dito': 'bê cê dê efe', 'origem': 'silaba'}]


def test_ler_glossario_mantem_texto_puro_e_ignora_comentario():
    g = ler_glossario('# termos do sistema\nNO: nó\nON: ón\n007: zero zero sete\n\nXKQ: "xiquê"\n')
    assert g == {'NO': 'nó', 'ON': 'ón', '007': 'zero zero sete', 'XKQ': 'xiquê'}


def test_ler_glossario_acusa_a_linha_sem_dois_pontos():
    with pytest.raises(ValueError, match='linha 2'):
        ler_glossario('XKQ: xiquê\nsem separador\n')
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `$PY -m pytest tests/test_pronuncia.py -q`
Esperado: FALHA com `ImportError: cannot import name 'analisar'`.

- [x] **Step 3: implementar `ler_glossario`, `analisar` e o novo `falada`**

Em `scripts/pronuncia.py`, troque a função `falada` inteira por:

```python
_MARCA = ''   # caractere de uso privado: não é letra, dígito nem pontuação para as regex abaixo
_BASE = 0xE100


def ler_glossario(texto: str) -> dict[str, str]:
    """Lê o pronuncia.yml linha a linha (sem yaml: NO, ON e 007 continuam texto)."""
    glossario = {}
    for n, linha in enumerate(texto.splitlines(), 1):
        limpa = linha.strip()
        if not limpa or limpa.startswith('#'):
            continue
        termo, sep, dito = limpa.partition(':')
        termo, dito = termo.strip(), dito.strip().strip('"\'')
        if not sep or not termo or not dito:
            raise ValueError(f'linha {n}: use "TERMO: como se fala"')
        glossario[termo] = dito
    return glossario


def analisar(texto: str, glossario: dict[str, str] | None = None) -> tuple[str, list[dict]]:
    """Texto como a voz deve falar e as trocas feitas, cada uma com a origem."""
    trocas: list[dict] = []
    guardados: list[str] = []

    def anotar(termo: str, dito: str, origem: str) -> None:
        troca = {'termo': termo, 'dito': dito, 'origem': origem}
        if troca not in trocas:
            trocas.append(troca)

    def guardar(termo: str, dito: str):
        def troca(m: re.Match) -> str:
            anotar(termo, dito, 'glossario')
            guardados.append(dito)
            return f'{_MARCA}{chr(_BASE + len(guardados) - 1)}{_MARCA}'
        return troca

    def sigla(m: re.Match) -> str:
        dito, origem = _sigla_falada(m.group(1))
        if origem:
            anotar(m.group(0), dito + m.group(2), origem)
        return dito + m.group(2)

    def termo_comum(dito: str):
        def troca(m: re.Match) -> str:
            anotar(m.group(0), dito + m.group(1), 'termo')
            return dito + m.group(1)
        return troca

    t = texto
    for termo in sorted(glossario or {}, key=len, reverse=True):
        t = re.sub(rf'(?<![\w-]){re.escape(termo)}(?![\w-])', guardar(termo, glossario[termo]), t)
    t = re.sub(r'R\$\s?(\d{1,3}(?:\.\d{3})+|\d+)(?:,(\d{1,2})\b)?', _real, t)
    t = re.sub(r'(\d+)(?:,(\d+))?\s?%', _porcento, t)
    t = re.sub(r'\b((?i:capítulo|parte|fase))\s+([IVX]+)\b', _romano, t)
    t = re.sub(r'\b([A-Z]{2,5})(s?)\b', sigla, t)
    t = re.sub(r'\be/ou\b', 'e ou', t)
    t = re.sub(r'(?<![\w/.:])([^\W\d_]{2,})/([^\W\d_]{2,})(?![\w/])', r'\1 ou \2', t)
    t = t.replace(' & ', ' e ').replace('@', ' arroba ')
    for termo, dito in TERMOS.items():
        t = re.sub(rf'\b{re.escape(termo)}(s?)\b', termo_comum(dito), t, flags=re.IGNORECASE)
    t = re.sub(rf'{_MARCA}(.){_MARCA}', lambda m: guardados[ord(m.group(1)) - _BASE], t)
    return t, trocas


def falada(texto: str, glossario: dict[str, str] | None = None) -> str:
    return analisar(texto, glossario)[0]
```

Apague a função `_sigla(m)` criada na Task 2: `analisar` usa a sua própria `sigla`.

- [x] **Step 4: rodar e confirmar que passa**

Rode: `$PY -m pytest tests/test_pronuncia.py -q`
Esperado: todos passam (antigos, Task 2 e Task 3).

---

### Task 4: Glossário no `screencast.py` (`gravar` e `storyboard`)

**Arquivos:**
- Alterar: `scripts/screencast.py:27` (import), `scripts/screencast.py:281-298` (`gravar`), `scripts/screencast.py:320-345` (`storyboard`)
- Teste: `tests/test_screencast.py`

**Depende de:** Task 3

**Contrato que esta task publica:**
- `carregar_glossario(raiz: Path) -> dict[str, str]` (levanta `ConfigInvalida`)
- `acrescentar_glossario(raiz: Path, linhas: list[str]) -> None`
- `gerar_pngs(demo, roteiro, ritmo, voz_rotulo, trocas=None)`: o `storyboard` passa `trocas={id_do_passo: [troca, …]}` (consumido na Task 6)

- [x] **Step 1: escrever os testes que falham**

Acrescente ao fim de `tests/test_screencast.py`:

```python
def test_glossario_do_projeto_chega_na_voz_e_linha_invalida_para_com_o_numero(tmp_path, monkeypatch):
    textos = []

    def gerar(motor, texto, saida, opcoes):
        textos.append(texto)
        saida.parent.mkdir(parents=True, exist_ok=True); saida.write_bytes(b'x')
        return 1.0
    sc, raiz, demo = _demo_storyboard(tmp_path, monkeypatch, gerar)
    (demo / 'roteiro.yml').write_text('titulo: T\npassos:\n  - { fala: "Abra o ZQX.", acao: { clicar: "#a" } }\n'
                                      '  - { fala: "Salvamos.", acao: { clicar: "#b" } }\n', encoding='utf-8')
    (raiz / 'docs/demos/pronuncia.yml').write_text('ZQX: zéquis\n', encoding='utf-8')

    sc.storyboard(raiz, demo / 'roteiro.yml')

    assert textos[0] == 'Abra o zéquis.'
    (raiz / 'docs/demos/pronuncia.yml').write_text('ZQX: zéquis\nquebrada\n', encoding='utf-8')
    with pytest.raises(sc.ConfigInvalida, match='pronuncia.yml.*linha 2'):
        sc.carregar_glossario(raiz)


def test_acrescentar_glossario_so_anexa_e_valida_antes(tmp_path):
    from screencast import acrescentar_glossario, carregar_glossario
    arq = tmp_path / 'docs/demos/pronuncia.yml'
    arq.parent.mkdir(parents=True)
    arq.write_text('# meus termos\nZQX: zéquis', encoding='utf-8')

    acrescentar_glossario(tmp_path, ['XKQ: xiquê'])

    assert arq.read_text(encoding='utf-8') == '# meus termos\nZQX: zéquis\nXKQ: xiquê\n'
    with pytest.raises(ConfigInvalida):
        acrescentar_glossario(tmp_path, ['sem separador'])
    assert carregar_glossario(tmp_path) == {'ZQX': 'zéquis', 'XKQ': 'xiquê'}


def test_sem_glossario_o_projeto_segue_com_dicionario_vazio(tmp_path):
    from screencast import carregar_glossario
    assert carregar_glossario(tmp_path) == {}
```

E, na fixture `_demo_storyboard` (perto da linha 268), troque
`lambda demo, r, ritmo, rot: [demo / 'storyboard-01.png']` por
`lambda demo, r, ritmo, rot, **k: [demo / 'storyboard-01.png']`.

- [x] **Step 2: rodar e confirmar que falha**

Rode: `$PY -m pytest tests/test_screencast.py -q -k "glossario"`
Esperado: FALHA com `AttributeError: module 'screencast' has no attribute 'carregar_glossario'`.

- [x] **Step 3: implementar**

Em `scripts/screencast.py`, troque `from pronuncia import falada  # noqa: E402` por:

```python
from pronuncia import analisar, falada, ler_glossario  # noqa: E402
```

Logo depois da classe `GravacaoFalhou`, acrescente:

```python
GLOSSARIO = 'docs/demos/pronuncia.yml'


def carregar_glossario(raiz: Path) -> dict[str, str]:
    arq = Path(raiz) / GLOSSARIO
    if not arq.exists():
        return {}
    try:
        return ler_glossario(arq.read_text(encoding='utf-8'))
    except ValueError as e:
        raise ConfigInvalida(f'{GLOSSARIO}, {e}') from None


def acrescentar_glossario(raiz: Path, linhas: list[str]) -> None:
    """Só anexa no fim: o que o dono escreveu (comentários, ordem) fica como está."""
    try:
        ler_glossario('\n'.join(linhas))
    except ValueError as e:
        raise ConfigInvalida(f'termo para o glossário, {e}') from None
    arq = Path(raiz) / GLOSSARIO
    arq.parent.mkdir(parents=True, exist_ok=True)
    atual = arq.read_text(encoding='utf-8') if arq.exists() else ''
    if atual and not atual.endswith('\n'):
        atual += '\n'
    arq.write_text(atual + ''.join(f'{l.strip()}\n' for l in linhas), encoding='utf-8')
```

Em `gravar`, logo depois de `voz = escolher_voz(...)`, acrescente `glossario = carregar_glossario(raiz)`
e troque `falada(p.fala)` por `falada(p.fala, glossario)`.

Em `storyboard`, troque o laço de vozes e a chamada final por:

```python
    glossario = carregar_glossario(raiz)
    duracoes, trocas, estimado = {}, {}, False
    for c in r.capitulos:
        for p in c.passos:
            falado, trocas[p.id] = analisar(p.fala, glossario)
            try:
                duracoes[p.id] = voz_em_cache(demo / '.vozes', voz, falado, gerar_voz)[1]
            except VozIndisponivel as e:
                if not estimado:
                    print(f'aviso: {e}; tempos de fala estimados pelo texto', file=sys.stderr)
                estimado = True
                duracoes[p.id] = estimar(p.fala)
```

e, na última linha da função, `return gerar_pngs(demo, r, ritmo, rotulo, trocas=trocas)`.
Na mesma task, em `scripts/storyboard.py`, aceite o argumento sem usá-lo ainda (a Task 6 o desenha):

```python
def gerar_pngs(demo: Path, roteiro, ritmo: list[dict], voz_rotulo: str,
               trocas: dict[str, list[dict]] | None = None) -> list[Path]:
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `$PY -m pytest tests/test_screencast.py tests/test_storyboard.py tests/test_pronuncia.py -q`
Esperado: todos passam.

---

### Task 5: Comando `termos` (lista o que falta e grava o aprovado)

**Arquivos:**
- Alterar: `scripts/pronuncia.py` (nova função no fim), `scripts/screencast.py` (função `termos` e `main`)
- Teste: `tests/test_pronuncia.py`, `tests/test_screencast.py`

**Depende de:** Task 4

**Contrato que esta task publica:**
- `candidatos(texto: str, glossario: dict[str, str]) -> list[str]`
- `termos(raiz: Path, roteiro_path: Path) -> list[dict]` (cada item `{'termo', 'dito', 'origem'}`; origem `igual` quando a voz já fala o termo como está)
- CLI `screencast.py termos --roteiro X [--adicionar "TERMO: como se fala" …]`

- [x] **Step 1: escrever os testes que falham**

Em `tests/test_pronuncia.py`, acrescente:

```python
from pronuncia import candidatos  # noqa: E402


def test_candidatos_pega_caixa_alta_camel_digito_hifen_e_termo_ingles_sem_repetir():
    texto = 'Abra o ZQX no eSocial e no WhatsApp. Emita a NF-e, veja o B2B e o dashboard. ZQX de novo, OK.'
    assert candidatos(texto, {}) == ['ZQX', 'eSocial', 'WhatsApp', 'NF-e', 'B2B', 'dashboard', 'OK']


def test_candidatos_ignora_o_que_ja_esta_no_glossario_e_numero_puro():
    assert candidatos('O ZQX custa 150 e o XKQ também.', {'ZQX': 'zéquis'}) == ['XKQ']
```

Em `tests/test_screencast.py`, acrescente:

```python
def test_comando_termos_mostra_como_sai_hoje_e_grava_o_aprovado(tmp_path, capsys):
    from screencast import main
    demo = tmp_path / 'docs/demos/d'; demo.mkdir(parents=True)
    (tmp_path / 'docs/demos/config.yml').write_text('alvo: { url: "http://127.0.0.1:9" }\nvoz: { motor: fake }\n')
    (demo / 'roteiro.yml').write_text('titulo: T\npassos:\n  - { fala: "Abra o XKQ e o ZQX.", acao: { clicar: "#a" } }\n',
                                      encoding='utf-8')
    (tmp_path / 'docs/demos/pronuncia.yml').write_text('ZQX: zéquis\n', encoding='utf-8')

    assert main(['termos', '--raiz', str(tmp_path), '--roteiro', str(demo / 'roteiro.yml')]) == 0
    assert capsys.readouterr().out.strip() == 'XKQ → xis cá quê (silaba)'

    assert main(['termos', '--raiz', str(tmp_path), '--roteiro', str(demo / 'roteiro.yml'),
                 '--adicionar', 'XKQ: xiquê']) == 0
    assert (tmp_path / 'docs/demos/pronuncia.yml').read_text(encoding='utf-8') == 'ZQX: zéquis\nXKQ: xiquê\n'
    assert 'nenhum termo novo' in capsys.readouterr().out
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `$PY -m pytest tests/test_pronuncia.py tests/test_screencast.py -q -k "candidatos or termos"`
Esperado: FALHA com `ImportError: cannot import name 'candidatos'`.

- [x] **Step 3: implementar `candidatos`**

No fim de `scripts/pronuncia.py`:

```python
_CANDIDATOS = re.compile(
    r'(?<![\w-])(?:[A-Z]{2,}-\w+|\w+-[A-Z]{2,})(?![\w-])'      # hífen junto de sigla: NF-e
    r'|(?<![\w-])[A-Z]{2,}s?(?![\w-])'                          # caixa alta: ZQX, PDFs, OK
    r'|\b[a-zà-ú]+[A-Z]\w*\b|\b[A-Z][a-zà-ú]+[A-Z]\w*\b'         # maiúscula no meio: eSocial, WhatsApp
    r'|\b(?=\w*\d)(?=\w*[A-Za-z])\w+\b')                         # letra e dígito juntos: B2B
_INGLES = re.compile(rf'\b(?:{"|".join(map(re.escape, TERMOS))})s?\b', re.IGNORECASE)


def candidatos(texto: str, glossario: dict[str, str]) -> list[str]:
    """Termos das falas que podem sair errados e ainda não estão no glossário, na ordem em que aparecem."""
    achados = sorted([(m.start(), m.group(0)) for m in _CANDIDATOS.finditer(texto)] +
                     [(m.start(), m.group(0)) for m in _INGLES.finditer(texto)])
    vistos: list[str] = []
    for _, termo in achados:
        if termo not in glossario and termo not in vistos:
            vistos.append(termo)
    return vistos
```

- [x] **Step 4: implementar `termos` e ligar no `main`**

Em `scripts/screencast.py`, acrescente depois de `acrescentar_glossario` a importação de
`candidatos` (troque o import da Task 4 por
`from pronuncia import analisar, candidatos, falada, ler_glossario  # noqa: E402`) e a função:

```python
def termos(raiz: Path, roteiro_path: Path) -> list[dict]:
    glossario = carregar_glossario(raiz)
    falas = ' '.join(p.fala for c in carregar(roteiro_path).capitulos for p in c.passos)
    saida = []
    for termo in candidatos(falas, glossario):
        dito, trocas = analisar(termo, glossario)
        saida.append({'termo': termo, 'dito': dito, 'origem': trocas[0]['origem'] if trocas else 'igual'})
    return saida
```

No `main`: acrescente `'termos'` às escolhas de `comando` e à tupla que exige `--roteiro`;
acrescente o argumento
`ap.add_argument('--adicionar', action='append', default=[], help='"TERMO: como se fala" para o glossário')`;
e, antes do `else:` final, o ramo:

```python
        elif a.comando == 'termos':
            if a.adicionar:
                acrescentar_glossario(raiz, a.adicionar)
            lista = termos(raiz, a.roteiro.resolve())
            print('\n'.join(f'{t["termo"]} → {t["dito"]} ({t["origem"]})' for t in lista) or 'nenhum termo novo')
```

- [x] **Step 5: rodar e confirmar que passa**

Rode: `$PY -m pytest tests/test_pronuncia.py tests/test_screencast.py -q`
Esperado: todos passam.

---

### Task 6: Faixa "Pronúncia" no storyboard

**Arquivos:**
- Alterar: `scripts/storyboard.py:88-130` (`gerar_html`, `gerar_pngs`), `assets/storyboard.html:22-28`
- Teste: `tests/test_storyboard.py`

**Depende de:** Task 4

- [x] **Step 1: escrever o teste que falha**

Acrescente ao fim de `tests/test_storyboard.py`:

```python
def test_html_mostra_a_faixa_de_pronuncia_da_pagina_sem_repetir_e_legenda_original():
    ritmo = [{'id': '01', 'fala_s': 2.0, 'acao_s': 0.5, 'alerta': None, 'estimado': False},
             {'id': '02', 'fala_s': 1.0, 'acao_s': 1.0, 'alerta': None, 'estimado': False}]
    itens = [p for c in _roteiro().capitulos for p in c.passos]
    troca = {'termo': 'XKQ', 'dito': 'xis cá quê', 'origem': 'silaba'}
    trocas = {'01': [troca, {'termo': 'ZQX', 'dito': 'zéquis', 'origem': 'glossario'}], '02': [troca]}

    pagina = gerar_html(_roteiro(), ritmo, 'thalita', 1, 1, itens, 'ensaio/passos', trocas=trocas)

    assert pagina.count('XKQ → xis cá quê (sílaba)') == 1
    assert 'ZQX → zéquis (glossário)' in pagina
    assert 'Abrimos &lt;Clientes&gt;.' in pagina


def test_html_sem_trocas_nao_mostra_a_faixa():
    ritmo = [{'id': '01', 'fala_s': 2.0, 'acao_s': 0.5, 'alerta': None, 'estimado': False},
             {'id': '02', 'fala_s': 1.0, 'acao_s': 1.0, 'alerta': None, 'estimado': False}]
    itens = [p for c in _roteiro().capitulos for p in c.passos]
    assert 'Pronúncia' not in gerar_html(_roteiro(), ritmo, 'thalita', 1, 1, itens, 'ensaio/passos')
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `$PY -m pytest tests/test_storyboard.py -q -k pronuncia`
Esperado: FALHA com `TypeError: gerar_html() got an unexpected keyword argument 'trocas'`.

- [x] **Step 3: implementar**

Em `assets/storyboard.html`, acrescente ao `<style>` (antes de `</style>`):

```css
  .pronuncia { margin: 0 32px 24px; padding: 14px 18px; background: #fff; border: 1px solid #e3e3e5; border-radius: 10px; }
  .pronuncia h2 { margin: 0 0 6px; font-size: 18px; }
  .pronuncia li { font-size: 16px; color: #3a3a40; }
```

e troque `<main class="grade">{{quadros}}</main>` por:

```html
<main class="grade">{{quadros}}</main>
{{pronuncia}}
```

Em `scripts/storyboard.py`, acrescente perto de `ROTULOS`:

```python
ORIGENS = {'glossario': 'glossário', 'lista': 'sigla', 'silaba': 'sílaba', 'termo': 'termo'}


def faixa_pronuncia(itens: list, trocas: dict[str, list[dict]] | None) -> str:
    unicas = []
    for p in itens:
        for t in (trocas or {}).get(p.id, []):
            if t not in unicas:
                unicas.append(t)
    if not unicas:
        return ''
    linhas = ''.join(f'<li>{html.escape(t["termo"])} → {html.escape(t["dito"])} '
                     f'({ORIGENS[t["origem"]]})</li>' for t in unicas)
    return f'<section class="pronuncia"><h2>Pronúncia</h2><ul>{linhas}</ul></section>'
```

Mude a assinatura de `gerar_html` para
`def gerar_html(roteiro, ritmo, voz_rotulo, pagina, total_paginas, itens, dir_prints, raiz=None, trocas=None) -> str:`
e, no `_preencher` do fim, acrescente a chave `'pronuncia': faixa_pronuncia(itens, trocas)`.
Em `gerar_pngs`, passe `trocas=trocas` na chamada de `gerar_html`.

- [x] **Step 4: rodar e confirmar que passa**

Rode: `$PY -m pytest tests/test_storyboard.py tests/test_screencast.py -q`
Esperado: todos passam.

---

### Task 7: Respiro de 80 ms, cache `frases-v2` e ritmo da clonada

**Arquivos:**
- Alterar: `scripts/voz.py:76` e `scripts/voz.py:142-143`, `scripts/storyboard.py:23-25`, `scripts/screencast.py:249`
- Teste: `tests/test_voz.py`, `tests/test_screencast.py:75`, `tests/test_storyboard.py:169`

**Depende de:** Task 1 (se o dono preferiu a v1, faça só os steps 5 a 7)

- [x] **Step 1: escrever o teste do respiro que falha**

Acrescente ao fim de `tests/test_voz.py`:

```python
def test_gerar_fala_guarda_80_ms_de_respiro_no_fim_de_cada_frase(tmp_path, monkeypatch):
    import voz
    def com_silencio(motor, texto, saida, opcoes):
        import subprocess
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=frequency=440:duration=1',
                        '-af', 'apad=pad_dur=0.5', '-ac', '1', '-ar', '24000', str(saida)], check=True)
        return 1.5
    monkeypatch.setattr(voz, 'gerar', com_silencio)

    segundos = voz.gerar_fala('edge-tts', 'Um. Dois!', tmp_path / 'f.wav', {})

    assert 2.45 < segundos < 2.60   # (1 s + 0,08 s) + 0,35 s de pausa + (1 s + 0,08 s); sem respiro dá ~2,35
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `$PY -m pytest tests/test_voz.py -q -k respiro`
Esperado: FALHA com a duração perto de 2,35 (o silêncio do fim é cortado inteiro).

- [x] **Step 3: implementar o respiro e subir a versão do cache**

Em `scripts/voz.py`, troque as duas linhas do corte por:

```python
            corte = 'silenceremove=start_periods=1:start_threshold=-45dB'
            # no fim da frase guarda 80 ms do próprio áudio: a emenda respira em vez de cortar no osso
            filtro += f'[{i}]{corte},areverse,{corte}:start_silence=0.08,areverse[f{i}];'
```

Em `scripts/storyboard.py`, troque `'frases-v1'` por `'frases-v2'` na lista `partes` e atualize o
comentário acima dela para:

```python
    # 'frases-v2': frase a frase, com pausas, 80 ms de respiro no fim de cada frase e volume igualado;
    # trocar o jeito de gerar muda a versão e regera o cache antigo
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `$PY -m pytest tests/test_voz.py tests/test_storyboard.py -q`
Esperado: todos passam (o teste antigo de pausa continua em 2,3 a 2,5, porque o seno dele não tem silêncio no fim).

- [x] **Step 5: ajustar o teste do ritmo da clonada para os valores novos**

Em `tests/test_screencast.py:75` (hoje só confere o lento, `== 1.0`), troque a linha por:

```python
    assert [escolher_voz(cfg, 'clonada', r)['ritmo'] for r in ('lento', 'normal', 'agil')] == [1.03, 1.15, 1.25]
```

e acrescente ao fim de `tests/test_voz.py`:

```python
def test_clonada_sem_ritmo_explicito_sai_a_1_15():
    from voz import ajustes_clonada
    assert ajustes_clonada({})['ritmo'] == 1.15
    assert ajustes_clonada({'ritmo': 1.12})['ritmo'] == 1.12   # config.yml antigo continua mandando
```

Rode: `$PY -m pytest tests/test_screencast.py tests/test_voz.py -q -k "ritmo or clonada"`
Esperado: FALHA (`[1.0, 1.12, 1.22] != [1.03, 1.15, 1.25]` e `1.12 != 1.15`).

- [x] **Step 6: alterar os valores**

Em `scripts/screencast.py:249`:

```python
_RITMO_CLONADA = {'lento': 1.03, 'normal': 1.15, 'agil': 1.25}
```

Em `scripts/voz.py:76`:

```python
CLONADA_PADRAO = {'cfg': 0.25, 'emocao': 0.35, 'ritmo': 1.15}
```

Em `tests/test_storyboard.py:169`, o teste compara a chave sem ajuste com a chave do padrão
explícito; troque o `'ritmo': 1.12` dessa linha por `'ritmo': 1.15`, para ele continuar provando
que "sem ajuste = padrão".

- [x] **Step 7: rodar e confirmar que passa**

Rode: `$PY -m pytest tests/test_screencast.py tests/test_voz.py tests/test_storyboard.py -q`
Esperado: todos passam.

---

### Task 8: Comando `ouvir`

**Arquivos:**
- Alterar: `scripts/screencast.py` (função `ouvir` e `main`)
- Teste: `tests/test_screencast.py`

**Depende de:** Task 4 (o `--roteiro` que o spec cita no `ouvir` fica de fora: o glossário já vem da `--raiz`)

**Contrato que esta task publica:** `ouvir(raiz: Path, frase: str, voz_preset: str | None = None, ritmo: str | None = None) -> Path` (mp3 em `docs/demos/.ouvir/ouvir.mp3`)

- [x] **Step 1: escrever o teste que falha**

```python
def test_ouvir_passa_pelo_glossario_e_entrega_mp3(tmp_path, monkeypatch, capsys):
    import screencast
    textos = []

    def gerar(motor, texto, saida, opcoes):
        textos.append(texto)
        import subprocess
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'sine=duration=1',
                        '-ac', '1', '-ar', '24000', str(saida)], check=True)
        return 1.0
    (tmp_path / 'docs/demos').mkdir(parents=True)
    (tmp_path / 'docs/demos/config.yml').write_text('alvo: { url: "http://127.0.0.1:9" }\nvoz: { motor: fake }\n')
    (tmp_path / 'docs/demos/pronuncia.yml').write_text('ZQX: zéquis\n', encoding='utf-8')
    monkeypatch.setattr(screencast, 'gerar_voz', gerar)

    assert screencast.main(['ouvir', '--raiz', str(tmp_path), '--frase', 'Abra o ZQX.']) == 0

    mp3 = tmp_path / 'docs/demos/.ouvir/ouvir.mp3'
    assert textos == ['Abra o zéquis.']
    assert mp3.stat().st_size > 0 and capsys.readouterr().out.strip() == 'docs/demos/.ouvir/ouvir.mp3'
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `$PY -m pytest tests/test_screencast.py -q -k ouvir`
Esperado: FALHA com `SystemExit: 2` (argparse: `invalid choice: 'ouvir'`).

- [x] **Step 3: implementar**

Em `scripts/screencast.py`, depois de `termos`:

```python
def ouvir(raiz: Path, frase: str, voz_preset: str | None = None, ritmo: str | None = None) -> Path:
    """Fala de teste com a voz, o ritmo e o glossário de verdade, para ouvir antes de gravar."""
    cfg = carregar_config(raiz)
    voz = escolher_voz(cfg['voz'], voz_preset, ritmo)
    pasta = raiz / 'docs/demos/.ouvir'
    wav, _ = voz_em_cache(pasta, voz, falada(frase, carregar_glossario(raiz)), gerar_voz)
    mp3 = pasta / 'ouvir.mp3'
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(wav), '-q:a', '3', str(mp3)], check=True)
    return mp3
```

No `main`: acrescente `'ouvir'` às escolhas de `comando`, o argumento
`ap.add_argument('--frase', help='frase de teste do comando ouvir')` e, antes do `else:` final:

```python
        elif a.comando == 'ouvir':
            if not a.frase:
                ap.error('ouvir precisa de --frase')
            print(ouvir(raiz, a.frase, a.voz, a.ritmo).relative_to(raiz))
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `$PY -m pytest tests/test_screencast.py -q`
Esperado: todos passam.

---

### Task 9: SKILL.md, references e verificação final

**Arquivos:**
- Alterar: `SKILL.md:57-77` (Fase 1), `SKILL.md:79-134` (Fase 2), `SKILL.md:153-158` (Fase 3), `SKILL.md:211-212` (Voz clonada)
- Alterar: `references/voz.md:43`, `references/voz.md:52`, `references/voz.md:56-62`, `references/voz.md:70`
- Teste: `tests/smoke.sh`

**Depende de:** Tasks 2 a 8

- [x] **Step 1: atualizar a SKILL.md (texto exato)**

Na Fase 1, depois do bullet **Voz**, acrescente:

```markdown
  Junto com as quatro, ofereça **Ouvir antes**: gere a mesma frase curta com cada voz e o ritmo
  escolhido (`$PY $SC ouvir --raiz . --frase "<frase do roteiro>" --voz <voz> --ritmo <ritmo>`),
  mande os mp3 e pergunte de novo qual fica.
```

Na Fase 2, depois do parágrafo "A **consequência principal**…", acrescente:

```markdown
**Confira a pronúncia antes do storyboard.** Rode `$PY $SC termos --raiz . --roteiro <roteiro>`:
ele lista os termos das falas que ainda não estão em `docs/demos/pronuncia.yml` (siglas, nomes
com maiúscula no meio, palavras com número, termos em inglês) e como a voz falaria cada um hoje.
Para cada termo, proponha a forma falada e pergunte via `AskUserQuestion`, até 4 termos por
chamada, com as formas prováveis como opções (soletrar, ler como palavra, a forma por extenso) e
"Other" para o usuário escrever. Grave o aprovado com
`$PY $SC termos --raiz . --roteiro <roteiro> --adicionar "TERMO: como se fala"` (repita
`--adicionar` para vários). O glossário é do projeto e vale para todas as demos dele; a skill não
traz nenhum termo de domínio.
```

Na Fase 3, troque **Aprovar / Ajustar / Cancelar** por **Aprovar / Ajustar / Corrigir pronúncia /
Cancelar** e acrescente: `Em "Corrigir pronúncia", refaça os menus do termos para os itens da faixa
"Pronúncia" que o usuário apontar e rode o storyboard de novo.`

Em "Voz clonada", troque "Gere uma frase de teste com a voz clonada" por
`Gere uma frase de teste com \`$PY $SC ouvir --raiz . --frase "…" --voz clonada\``.

- [x] **Step 2: atualizar `references/voz.md` (texto exato)**

- Linha 43: `ritmo: 1.12` → `ritmo: 1.15`.
- Linha 52: `| Clonada | velocidade 1,0× | 1,12× | 1,22× |` → `| Clonada | velocidade 1,03× | 1,15× | 1,25× |`.
- Em "Frase a frase", troque "o silêncio que o motor deixa no começo e no fim de cada frase é
  cortado" por "o silêncio que o motor deixa no começo de cada frase é cortado e, no fim, sobram
  80 ms do próprio áudio como respiro". Acrescente no fim da seção:
  `A versão 0.4.0 mudou o jeito de gerar (cache \`frases-v2\`): a primeira gravação depois dela
  gera todas as falas de novo, o que demora na voz clonada.`
- Linha 70: troque o exemplo `ritmo: 1.0` por `ritmo: 1.15` e acrescente: `Um \`ritmo\` escrito no
  \`config.yml\` continua valendo por cima do padrão de 1,15×.`
- No fim de "Português do Brasil", acrescente: `O glossário do projeto (\`docs/demos/pronuncia.yml\`,
  uma linha \`TERMO: como se fala\`) vence tudo; depois vem a lista genérica e, por fim, a regra de
  sílaba: uma palavra em caixa alta só é lida como palavra quando dá para dividi-la em sílabas do
  português (OK, WEB, NOVO); senão, é soletrada.`

- [x] **Step 3: conferir as restrições verificáveis**

Rode: `cd ~/.claude/skills/sw-screencast && grep -rniE "pcmso|\baso\b|esocial" scripts/ SKILL.md references/ ; grep -nE "^\s*(import|from) yaml" scripts/pronuncia.py ; grep -rn "falada(\|analisar(" scripts/*.py`
Esperado: os dois primeiros greps sem saída; o terceiro só mostra chamadas em `screencast.py`
(`gravar`, `storyboard`, `termos`, `ouvir`) e as definições em `pronuncia.py`.

- [ ] **Step 4: aviso de cache no CHANGELOG da publicação**

Na entrada `sw-screencast 0.4.0` do `CHANGELOG.md` do repositório (escrita na publicação, depois do
`make sync`), inclua a linha: `A primeira gravação depois desta versão gera todas as falas de novo
(cache frases-v2); na voz clonada isso demora.` O spec pedia o aviso no README: o README do
marketplace é gerado pelo sync, então o aviso vai no CHANGELOG e em `references/voz.md` (step 2).

- [x] **Step 5: suíte completa e smoke**

Rode: `cd ~/.claude/skills/sw-screencast && $PY -m pytest -q && node --test tests/*.test.mjs && bash tests/smoke.sh`
Esperado: tudo verde (eram 105 pytest + 13 node antes deste plano; agora mais os testes novos).

## Ajustes durante a execução

- **2026-12-10** — Base da revisão final: 3ac1ebdefe57499e94b2932daf99c3749914cd7e (repositório). Como o código muda na skill local, fora do git, a base do diff da skill é uma cópia feita antes da Task 1, no diretório temporário da sessão.
- **2026-12-10** — Task 1: o dono ouviu v1 × v2 (Francisca e clonada) e escolheu a v2 (respiro). A Task 7 segue completa.
- **2026-12-10** — Task 9: o grep da restrição achou "eSocial" (nome de sistema real) no comentário da regex e num teste; trocado pelo inventado "iPainel". A seção "Português do Brasil" de references/voz.md também descrevia a regra antiga ("sem vogal") e foi reescrita. O step 4 (CHANGELOG) fica para a publicação.
- **2026-12-10** — Desvios do spec mantidos: `ouvir` sem `--roteiro` (o glossário vem da `--raiz`); o aviso de que o cache `frases-v2` regera as falas vai no CHANGELOG e em references/voz.md, porque o README do marketplace é gerado pelo sync.
- **2026-12-10** — Juiz e code review final (contexto vazio), todos corrigidos com aprovação: `termos` passou a ler as trocas da frase inteira (antes analisava o termo sozinho e listava "IV → i vê" onde a voz já diz "quatro", ou "BI" dentro de um termo do glossário de várias palavras); `ouvir` grava `ouvir-<voz>-<ritmo>.mp3`, para comparar vozes sem sobrescrever; teste novo de que o storyboard entrega as trocas para a faixa; duas linhas longas de references/voz.md quebradas.
