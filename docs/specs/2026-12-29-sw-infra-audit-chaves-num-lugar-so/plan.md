# Plano de implementação — sw-infra-audit: chaves num lugar só

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** a auditoria roda sem exportar variável: as chaves moram em `~/.config/sw-infra-audit/keys.env`, a skill lê dali e diz quais faltam, sem nunca mostrar um valor.

**Arquitetura:** um módulo novo (`lib/keys.py`) abre o arquivo com conferência de dono, modo e symlink e devolve as chaves só na memória. `lib/credencial.py` continua sendo o único que transforma valor em credencial: sem `ambiente` explícito, ele usa o ambiente do processo sobreposto pelo arquivo. `configurar.py` ganha o subcomando `keys` e o comando `leitura` passa a sugerir o nome da chave.

**Stack:** Python 3 só com biblioteca padrão; testes com `pytest` em `tests/` da skill.

**Onde se trabalha:** a fonte da skill fica em `~/.claude/skills/sw-infra-audit/` (fora do git). Os caminhos abaixo são relativos a essa pasta, e cada comando roda a partir dela. O repositório só recebe no fim, por `make sync`, e só com o sim do dono.

**Regras da execução:** nunca ler nem criar o `keys.env` real; cada teste usa diretório temporário. Valores de exemplo são falsos e óbvios. Nada de caminho do home nem nome real de servidor em teste, mensagem ou texto.

**Linha de base:** 2316 testes passando em cerca de 67 s antes da primeira task.

**Diferença em relação ao spec:** o spec previa uma única expectativa de teste existente mudando (o rótulo curto do relatório). São duas: a mensagem "--modo senha exige --usuario e --senha-env" também muda, porque `--senha-env` deixa de ser obrigatório (Task 6).

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Adaptador não vê o dicionário de chaves | Task 3, `test_adaptador_nao_recebe_o_dicionario_de_chaves` |
| Só `credencial.py` e `runner.py` leem o ambiente | Task 7, step 4: `tests/test_seguranca_batch6.py` passa sem mudar a lista de permitidos |
| Valor nunca sai | Task 1 (mensagens de recusa), Task 3 (exceções de credencial), Task 4 (stdout, stderr, `report.json`, HTML) |
| Arquivo fora da regra não é lido | Task 1, testes de modo, dono, symlink e arquivo não comum |
| Nada do que existe quebra | Task 7, step 4: suíte inteira; só mudam as duas expectativas citadas acima |

**Risco primeiro:** a suposição que derruba o desenho é "nenhum caminho de erro imprime valor" junto com "a abertura por descritor recusa symlink e dono errado nesta plataforma". As duas são provadas na Task 1, antes de qualquer ligação com o resto.

---

### Task 1: leitor do `keys.env` (abertura segura e formato)

**Arquivos:**
- Criar: `scripts/lib/keys.py`
- Alterar: `tests/conftest.py`
- Teste: `tests/test_keys.py`

**Depende de:** nada

**Contrato que esta task publica:** `keys.CAMINHO` (Path), `keys.ROTULO` (str), `keys.NOME` (regex), `keys.Recusado` (exceção), `keys.ler() -> dict[str, str]`, `keys.nomes() -> set[str]` (os dois leem `keys.CAMINHO`); fixture `keys_env` (Path do arquivo padrão, isolado por teste).

- [x] **Step 1: isolar a suíte do arquivo real**

Acrescente ao fim de `tests/conftest.py`:

```python
import pytest


@pytest.fixture(autouse=True)
def keys_env(tmp_path, monkeypatch):
    """Nenhum teste lê o keys.env de quem desenvolve: o caminho padrão aponta para uma pasta
    vazia. Quem quiser chaves escreve neste caminho."""
    from lib import keys

    caminho = tmp_path / "config" / "keys.env"
    monkeypatch.setattr(keys, "CAMINHO", caminho)
    return caminho
```

- [x] **Step 2: escrever os testes que falham**

Crie `tests/test_keys.py`:

```python
# tests/test_keys.py
"""O arquivo de chaves só é lido quando é só do dono, e nenhum erro cita o que está nele."""
import os

import pytest

from lib import keys

VALOR = "v4l0r-plantado-9f3"


def gravar(caminho, conteudo, modo=0o600):
    caminho.parent.mkdir(parents=True, exist_ok=True)
    caminho.write_bytes(conteudo if isinstance(conteudo, bytes) else conteudo.encode("utf-8"))
    caminho.chmod(modo)
    return caminho


def test_le_as_chaves_do_caminho_padrao(keys_env):
    gravar(keys_env, f"PRODUCAO_BROKER_PASSWORD={VALOR}\n")

    assert keys.ler() == {"PRODUCAO_BROKER_PASSWORD": VALOR}


def test_arquivo_ausente_nao_tem_chave_nenhuma(keys_env):
    assert keys.ler() == {} and keys.nomes() == set()


@pytest.mark.parametrize("modo", [0o640, 0o604, 0o644, 0o660])
def test_arquivo_que_outros_leem_e_recusado_antes_de_olhar_o_conteudo(keys_env, modo):
    gravar(keys_env, f"{VALOR}\n", modo)   # conteúdo malformado: se fosse lido, o erro seria de linha

    with pytest.raises(keys.Recusado, match="chmod 600") as erro:
        keys.ler()

    assert "linha" not in str(erro.value) and VALOR not in str(erro.value)


def test_atalho_para_outro_arquivo_e_recusado(keys_env, tmp_path):
    alvo = gravar(tmp_path / "outro.env", f"A={VALOR}\n")
    keys_env.parent.mkdir(parents=True)
    keys_env.symlink_to(alvo)

    with pytest.raises(keys.Recusado, match="atalho"):
        keys.ler()


def test_pasta_no_lugar_do_arquivo_e_recusada(keys_env):
    keys_env.mkdir(parents=True)
    keys_env.chmod(0o700)

    with pytest.raises(keys.Recusado, match="não é um arquivo comum"):
        keys.ler()


def test_arquivo_de_outro_dono_e_recusado(keys_env, monkeypatch):
    gravar(keys_env, f"A={VALOR}\n")
    monkeypatch.setattr(os, "geteuid", lambda: os.stat(keys_env).st_uid + 1)

    with pytest.raises(keys.Recusado, match="outro usuário") as erro:
        keys.ler()

    assert VALOR not in str(erro.value)


def test_formato_valor_literal_comentario_bom_e_fim_de_linha_do_windows(keys_env):
    gravar(keys_env, '\ufeff# comentário\r\n\r\n  A_B = x=1 "q" \r\nVAZIA=\r\nC=' + VALOR)

    assert keys.ler() == {"A_B": ' x=1 "q" ', "C": VALOR}
    assert keys.nomes() == {"A_B", "VAZIA", "C"}


@pytest.mark.parametrize("conteudo, linha", [
    (f"A=ok\n{VALOR}\n", 2),                 # sem o sinal de igual
    (f"export A={VALOR}\n", 1),              # sintaxe de shell
    (f"minusculo={VALOR}\n", 1),             # nome fora do padrão
    (f"A=ok\n\nA={VALOR}\n", 3),             # nome repetido
])
def test_linha_fora_do_formato_cita_o_numero_e_nunca_o_conteudo(keys_env, conteudo, linha):
    gravar(keys_env, conteudo)

    with pytest.raises(keys.Recusado, match=f"linha {linha} ") as erro:
        keys.ler()

    assert VALOR not in str(erro.value)


def test_arquivo_que_nao_e_utf8_e_recusado_sem_guardar_os_bytes(keys_env):
    gravar(keys_env, b"A=\xff\xfe" + VALOR.encode())

    with pytest.raises(keys.Recusado, match="UTF-8") as erro:
        keys.ler()

    assert erro.value.__context__ is None and erro.value.__cause__ is None
```

- [x] **Step 3: rodar e confirmar que falha**

Rode: `python3 -m pytest tests/test_keys.py -q`
Esperado: FALHA na coleta com `ImportError` (não existe `lib.keys`).

- [x] **Step 4: escrever o módulo**

Crie `scripts/lib/keys.py`:

```python
"""As chaves de acesso do dono, lidas de um arquivo só dele.

`~/.config/sw-infra-audit/keys.env`, uma linha `NOME=valor` por chave. Este módulo lê e acrescenta
NOMES; quem transforma valor em credencial é `lib/credencial.py`, o único que chama `ler()`.

Nenhuma mensagem daqui cita conteúdo de linha: o erro de formato diz o número da linha, porque a
linha malformada pode ser justamente a senha colada sem o `NOME=`.
"""
import os
import re
import stat
from pathlib import Path

CAMINHO = Path.home() / ".config" / "sw-infra-audit" / "keys.env"
ROTULO = "~/.config/sw-infra-audit/keys.env"   # o que vai em mensagem: sem o caminho do home
NOME = re.compile(r"[A-Z_][A-Z0-9_]{0,63}")


class Recusado(Exception):
    """O arquivo existe e não pode ser usado. A mensagem nunca cita o conteúdo."""


def _bruto():
    """Os bytes do arquivo, ou None quando ele não existe.

    A conferência é pelo descritor já aberto (`fstat`), antes de ler: conferir o caminho e abrir
    depois deixaria trocar o arquivo no intervalo. `O_NOFOLLOW` recusa atalho; `O_NONBLOCK` evita
    ficar preso num FIFO posto no lugar."""
    try:
        fd = os.open(CAMINHO, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    except FileNotFoundError:
        return None
    except OSError:
        raise Recusado(f"arquivo de chaves recusado: {ROTULO} é um atalho (symlink) ou não abre "
                       f"para leitura") from None
    try:
        info = os.fstat(fd)
        if not stat.S_ISREG(info.st_mode):
            raise Recusado(f"arquivo de chaves recusado: {ROTULO} não é um arquivo comum")
        if info.st_uid != os.geteuid():
            raise Recusado(f"arquivo de chaves recusado: {ROTULO} pertence a outro usuário")
        if stat.S_IMODE(info.st_mode) & 0o077:
            raise Recusado(f"arquivo de chaves recusado: outros usuários da máquina conseguem ler "
                           f"{ROTULO} — rode `chmod 600 {ROTULO}`")
        with open(fd, "rb", closefd=False) as arquivo:
            return arquivo.read()
    finally:
        os.close(fd)


def _interpretar(bruto):
    """{nome: valor} de todas as linhas, inclusive as de valor vazio."""
    try:
        texto = bruto.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = None   # a exceção original carrega os bytes do arquivo: não pode virar contexto
    if texto is None:
        raise Recusado(f"arquivo de chaves recusado: {ROTULO} não é texto UTF-8")
    chaves = {}
    for numero, linha in enumerate(texto.split("\n"), 1):
        linha = linha.rstrip("\r")
        if not linha.strip() or linha.lstrip().startswith("#"):
            continue
        nome, igual, valor = linha.partition("=")
        nome = nome.strip()
        if not igual or not NOME.fullmatch(nome):
            raise Recusado(f"arquivo de chaves recusado: a linha {numero} de {ROTULO} não está no "
                           f"formato NOME=valor (NOME em maiúsculas, sem `export`)")
        if nome in chaves:
            raise Recusado(f"arquivo de chaves recusado: a linha {numero} de {ROTULO} repete um "
                           f"nome que já apareceu")
        chaves[nome] = valor
    return chaves


def ler():
    """{nome: valor} das chaves preenchidas. Arquivo ausente = nenhuma; valor vazio = ausente."""
    bruto = _bruto()
    return {} if bruto is None else {n: v for n, v in _interpretar(bruto).items() if v}


def nomes():
    """Todo nome escrito no arquivo, preenchido ou não."""
    bruto = _bruto()
    return set() if bruto is None else set(_interpretar(bruto))
```

- [x] **Step 5: rodar e confirmar que passa**

Rode: `python3 -m pytest tests/test_keys.py -q`
Esperado: PASSA (15 testes). Se o teste do atalho ou o do dono falhar por limite da plataforma, pare: é a suposição do spec caindo, e segue "Quando um step falha".

---

### Task 2: criar o arquivo e acrescentar nomes

**Arquivos:**
- Alterar: `scripts/lib/keys.py`
- Teste: `tests/test_keys_acrescentar.py`

**Depende de:** Task 1

**Contrato que esta task publica:** `keys.acrescentar(novos) -> list[str]` (os nomes acrescentados; cria o arquivo com 600 quando não existe; levanta `keys.Recusado` ou `ValueError`).

- [x] **Step 1: escrever os testes que falham**

Crie `tests/test_keys_acrescentar.py`:

```python
# tests/test_keys_acrescentar.py
"""Criar o arquivo já fechado e só acrescentar nomes: nenhuma linha existente muda."""
import os
import stat

import pytest

from lib import keys
from test_keys import VALOR, gravar


def modo(caminho):
    return stat.S_IMODE(os.stat(caminho).st_mode)


def test_cria_o_arquivo_600_na_pasta_700_mesmo_com_umask_aberta(keys_env):
    anterior = os.umask(0)
    try:
        acrescentados = keys.acrescentar(["PRODUCAO_BROKER_PASSWORD"])
    finally:
        os.umask(anterior)

    assert acrescentados == ["PRODUCAO_BROKER_PASSWORD"]
    assert modo(keys_env) == 0o600 and modo(keys_env.parent) == 0o700
    assert keys_env.read_text(encoding="utf-8").endswith("PRODUCAO_BROKER_PASSWORD=\n")
    assert keys.ler() == {} and keys.nomes() == {"PRODUCAO_BROKER_PASSWORD"}


def test_so_acrescenta_o_que_falta_e_nao_toca_no_que_existe(keys_env):
    original = f"# meu comentário\nA={VALOR}\n"
    gravar(keys_env, original)

    assert keys.acrescentar(["A", "B", "B"]) == ["B"]
    assert keys_env.read_text(encoding="utf-8") == original + "B=\n"


def test_segunda_chamada_nao_muda_nada(keys_env):
    keys.acrescentar(["A"])
    antes = keys_env.read_bytes()

    assert keys.acrescentar(["A"]) == [] and keys_env.read_bytes() == antes


def test_arquivo_sem_quebra_no_fim_nao_cola_o_nome_na_ultima_chave(keys_env):
    gravar(keys_env, f"A={VALOR}")

    keys.acrescentar(["B"])

    assert keys.ler() == {"A": VALOR} and keys.nomes() == {"A", "B"}


def test_arquivo_aberto_a_outros_nao_e_alterado(keys_env):
    gravar(keys_env, f"A={VALOR}\n", 0o644)
    antes = keys_env.read_bytes()

    with pytest.raises(keys.Recusado, match="chmod 600"):
        keys.acrescentar(["B"])

    assert keys_env.read_bytes() == antes


@pytest.mark.parametrize("nome", ["minusculo", "A B", "A\nB=x", "9A", ""])
def test_nome_fora_do_padrao_nao_cria_arquivo(keys_env, nome):
    with pytest.raises(ValueError, match="não serve de nome de chave"):
        keys.acrescentar([nome])

    assert not keys_env.exists()


def test_atalho_pendurado_nao_cria_arquivo_no_destino(keys_env, tmp_path):
    destino = tmp_path / "fora.env"
    keys_env.parent.mkdir(parents=True)
    keys_env.symlink_to(destino)

    with pytest.raises(keys.Recusado, match="atalho"):
        keys.acrescentar(["A"])

    assert not destino.exists()
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest tests/test_keys_acrescentar.py -q`
Esperado: FALHA com `AttributeError: module 'lib.keys' has no attribute 'acrescentar'`.

- [x] **Step 3: escrever o mínimo que faz passar**

No fim de `scripts/lib/keys.py`:

```python
def acrescentar(novos):
    """Cria o arquivo (600) se não existe e acrescenta `NOME=` para cada nome ainda não escrito.

    Nunca altera linha existente. Devolve os nomes acrescentados. A criação é `O_EXCL` com o modo
    já no `open`: criar e dar `chmod` depois deixaria o arquivo aberto por um instante."""
    for nome in novos:
        if not NOME.fullmatch(nome):
            raise ValueError(f"{nome!r} não serve de nome de chave (maiúsculas, dígitos e _)")
    bruto = _bruto()
    escritos = set() if bruto is None else set(_interpretar(bruto))
    faltam = [n for n in dict.fromkeys(novos) if n not in escritos]
    if bruto is None:
        CAMINHO.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        fd = os.open(CAMINHO, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
        inicio = ("# Chaves de acesso da sw-infra-audit. Uma por linha: NOME=valor, sem espaço em "
                  "volta do sinal de igual\n"
                  "# Este arquivo é só seu (permissão 600). Nunca o copie para um projeto.\n")
    elif not faltam:
        return []
    else:
        fd = os.open(CAMINHO, os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW)
        inicio = "" if not bruto or bruto.endswith(b"\n") else "\n"
    with open(fd, "w", encoding="utf-8") as arquivo:
        arquivo.write(inicio + "".join(f"{nome}=\n" for nome in faltam))
    return faltam
```

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest tests/test_keys.py tests/test_keys_acrescentar.py -q`
Esperado: PASSA. Se o teste da pasta 700 falhar porque `mkdir(mode=...)` sofre a umask do teste, acrescente `CAMINHO.parent.chmod(0o700)` logo depois do `mkdir`, só quando a pasta acabou de ser criada, e registre em "Ajustes durante a execução".

---

### Task 3: a credencial passa a ler o arquivo

**Arquivos:**
- Alterar: `scripts/lib/credencial.py`
- Teste: `tests/test_credencial_keys.py`

**Depende de:** Task 1

**Contrato que esta task publica:** `credencial.ArquivoDeChavesRecusado` (subclasse de `CredencialFaltando`); `de_componente` e `de_componente_ssh`, sem `ambiente`, usam o ambiente do processo sobreposto pelo `keys.env`.

- [x] **Step 1: escrever os testes que falham**

Crie `tests/test_credencial_keys.py`:

```python
# tests/test_credencial_keys.py
"""O keys.env vira a fonte da senha, o ambiente fica de reserva e o adaptador não vê nada disso."""
import re
from pathlib import Path

import pytest

from lib import credencial
from test_keys import VALOR, gravar

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
NOME = "PRODUCAO_BROKER_PASSWORD"
URL = "http://exemplo.test:15672"
HTTP = {"nome": "broker", "admin_url": URL, "senha_env": NOME, "usuario": "leitor"}
SSH = {"nome": "mariadb", "leitura": "senha", "senha_env": NOME, "usuario": "leitor"}


def test_chave_do_arquivo_vira_credencial_http(keys_env):
    gravar(keys_env, f"{NOME}={VALOR}\n")

    cred = credencial.de_componente(HTTP, "producao")

    assert cred.para(URL, "producao") == ("leitor", VALOR)


def test_chave_do_arquivo_vira_credencial_ssh(keys_env):
    gravar(keys_env, f"{NOME}={VALOR}\n")

    cred = credencial.de_componente_ssh(SSH, "banco-01", "root@10.0.0.10", 22)

    assert 'password="' + VALOR + '"' in cred.entrada("banco-01", "root@10.0.0.10", 22, "mariadb")


def test_arquivo_vence_o_ambiente(keys_env, monkeypatch):
    gravar(keys_env, f"{NOME}={VALOR}\n")
    monkeypatch.setenv(NOME, "do-ambiente")

    assert credencial.de_componente(HTTP, "producao").para(URL, "producao") == ("leitor", VALOR)


@pytest.mark.parametrize("conteudo", ["", f"{NOME}=\n", "OUTRA=x\n"])
def test_ambiente_vale_quando_o_arquivo_nao_traz_o_valor(keys_env, monkeypatch, conteudo):
    gravar(keys_env, conteudo)
    monkeypatch.setenv(NOME, "do-ambiente")

    cred = credencial.de_componente(HTTP, "producao")

    assert cred.para(URL, "producao") == ("leitor", "do-ambiente")


def test_faltando_nos_dois_a_mensagem_diz_onde_colocar(monkeypatch):
    monkeypatch.delenv(NOME, raising=False)

    with pytest.raises(credencial.CredencialFaltando) as erro:
        credencial.de_componente(HTTP, "producao")

    for trecho in ("não está no ambiente", "~/.config/sw-infra-audit/keys.env", "keys --criar", NOME):
        assert trecho in str(erro.value)


@pytest.mark.parametrize("montar", [
    lambda: credencial.de_componente(HTTP, "producao"),
    lambda: credencial.de_componente_ssh(SSH, "banco-01", "root@10.0.0.10", 22)])
def test_arquivo_recusado_nao_cai_para_o_ambiente_nem_cita_o_valor(keys_env, monkeypatch, montar):
    gravar(keys_env, f"{NOME}={VALOR}\n", 0o644)
    monkeypatch.setenv(NOME, "do-ambiente")

    with pytest.raises(credencial.ArquivoDeChavesRecusado, match="chmod 600") as erro:
        montar()

    assert isinstance(erro.value, credencial.CredencialFaltando)
    assert VALOR not in str(erro.value) and "do-ambiente" not in str(erro.value)


def test_valor_do_arquivo_com_caractere_proibido_e_recusado_sem_ser_citado(keys_env):
    gravar(keys_env, f"{NOME}={VALOR}\0fim\n")

    with pytest.raises(credencial.CredencialRecusada) as erro:
        credencial.de_componente_ssh(SSH, "banco-01", "root@10.0.0.10", 22)

    assert VALOR not in str(erro.value)


def test_componente_sem_senha_nem_abre_o_arquivo(keys_env):
    gravar(keys_env, f"{NOME}={VALOR}\n", 0o644)

    assert credencial.de_componente({"nome": "aberto", "admin_url": URL}, "producao") is None


def test_adaptador_nao_recebe_o_dicionario_de_chaves():
    """A restrição do spec: só `credencial.py` chama `keys.ler`, e nenhum adaptador passa
    `ambiente=` nem importa o módulo de chaves."""
    fora = sorted(str(p.relative_to(SCRIPTS)) for p in SCRIPTS.rglob("*.py")
                  if "keys.ler(" in p.read_text(encoding="utf-8")
                  and str(p.relative_to(SCRIPTS)) not in ("lib/credencial.py", "lib/keys.py"))
    nos_adaptadores = sorted(p.name for p in (SCRIPTS / "lib" / "adaptadores").glob("*.py")
                             if re.search(r"import[^\n]*\bkeys\b|ambiente\s*=",
                                          p.read_text(encoding="utf-8")))

    assert (fora, nos_adaptadores) == ([], [])
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest tests/test_credencial_keys.py -q`
Esperado: FALHAM os testes que dependem do arquivo (a credencial ainda só lê o ambiente) e os que citam `ArquivoDeChavesRecusado`. `test_ambiente_vale_...`, `test_componente_sem_senha_nem_abre_o_arquivo` e `test_adaptador_nao_recebe_...` já passam: são guardas do que não pode mudar.

- [x] **Step 3: ligar o arquivo em `credencial.py`**

Troque o import do topo:

```python
from lib import http_get, keys
```

Logo abaixo da classe `CredencialFaltando`, acrescente:

```python
class ArquivoDeChavesRecusado(CredencialFaltando):
    """O `keys.env` existe e foi recusado. É da família de `CredencialFaltando` porque é essa
    que os adaptadores capturam: o componente sai `sem dados` e a auditoria segue."""


def _fonte(ambiente):
    """De onde sai o valor: o `ambiente` explícito, ou o do processo sobreposto pelo `keys.env`.

    O arquivo vence. Arquivo recusado é recusa total — cair para o ambiente esconderia do dono
    que o arquivo dele está exposto."""
    if ambiente is not None:
        return ambiente
    try:
        return {**os.environ, **keys.ler()}
    except keys.Recusado as erro:
        raise ArquivoDeChavesRecusado(str(erro)) from None
```

Em `de_componente`, troque a linha `ambiente = os.environ if ambiente is None else ambiente` por `ambiente = _fonte(ambiente)` e o `raise` seguinte por:

```python
        raise CredencialFaltando(
            f"o componente {componente.get('nome')!r} declara senha_env="
            f"{nome_da_variavel!r}, mas essa variável não está no ambiente nem em {keys.ROTULO} "
            f"— rode `configurar.py keys --criar` e preencha o valor lá")
```

Em `de_componente_ssh`, a mesma troca da linha de `ambiente` e o `raise` seguinte por:

```python
        raise CredencialFaltando(
            f"o componente {componente.get('nome')!r} declara senha_env={nome_da_variavel!r}, mas "
            f"essa variável não está no ambiente nem em {keys.ROTULO} — rode `configurar.py keys "
            f"--criar` e preencha o valor lá")
```

Troque o primeiro e o segundo parágrafos do docstring do módulo por:

```python
"""A senha sai do arquivo de chaves do dono (ou do ambiente), entra num header e não aparece em
mais lugar nenhum.

O `alvos.toml` declara `senha_env = "NOME_DA_CHAVE"` — o NOME, nunca o valor. O valor mora em
`~/.config/sw-infra-audit/keys.env` (lido por `lib/keys.py`) e, na falta dele ali, no ambiente
do processo. "Fora do git" não é o mesmo que "seguro de imprimir": basta um traceback para o
conteúdo virar log, e por isso o dicionário de chaves nunca sai deste módulo.
```

(O resto do docstring, a partir de "A credencial é amarrada a", fica como está.)

- [x] **Step 4: rodar os testes da área**

Rode: `python3 -m pytest tests/test_credencial_keys.py tests/test_credencial_ssh.py tests/test_adaptador_admin_http.py tests/test_adaptador_produto_ssh.py tests/test_seguranca_batch6.py tests/test_http_autenticado.py -q`
Esperado: PASSA. `test_adaptador_produto_ssh.py` exige o trecho "não está no ambiente", que a mensagem nova mantém.

---

### Task 4: ponta a ponta e o rótulo do relatório

**Arquivos:**
- Alterar: `scripts/build_report.py` (a tupla `MOTIVOS_CURTOS`)
- Alterar: `tests/test_capa_da_rodada_sem_agente.py` (a expectativa do rótulo)
- Teste: `tests/test_keys_ponta_a_ponta.py`

**Depende de:** Task 3

- [x] **Step 1: escrever os testes que falham**

Crie `tests/test_keys_ponta_a_ponta.py`:

```python
# tests/test_keys_ponta_a_ponta.py
"""Uma rodada inteira com a senha vinda do keys.env: ela autentica e não sobra em arquivo nem
em tela. E o arquivo recusado tira só o componente, não a auditoria."""
import base64
import json

import build_report
import collect
from lib import adaptadores, http_get
from test_keys import VALOR, gravar

NOME = "P_BROKER_PASSWORD"


def rodar(tmp_path, monkeypatch):
    usadas = []

    def rede(url, permitidos, credencial, alvo=None, timeout=None):
        usadas.append(credencial.para(url, alvo))
        if url.split("?")[0].endswith("/api/overview"):
            return 200, json.dumps({"product_name": "X", "rabbitmq_version": "4.0"})
        return 200, json.dumps([{"name": "e", "vhost": "/", "messages_ready": 1, "consumers": 0}])

    monkeypatch.setattr(http_get, "get_autenticado", rede)

    def coletor(alvo, contexto):
        return {"saude": "🟢", "componentes": [
            {"nome": "broker", "papel": "fila", "admin_url": "http://exemplo.test:15672",
             "senha_env": NOME, "usuario": "leitor"}]}

    for nome, texto in (("default.toml", '[relatorio]\npasta = "x"\n'),
                        ("alvos.toml", '[[alvo]]\nnome = "p"\ntipo = "docker"\ncontext = "p"\n'),
                        ("config.toml", 'alvos = ["p"]\n')):
        (tmp_path / nome).write_text(texto, encoding="utf-8")
    collect.main(["--padrao", str(tmp_path / "default.toml"),
                  "--infra", str(tmp_path / "alvos.toml"),
                  "--projeto", str(tmp_path / "config.toml"), "--out", str(tmp_path / "saida"),
                  "--at", "2026-09-21T10:00:00Z", "--confirmar", "p"],
                 coletores={"docker": coletor}, adaptadores=adaptadores.todos())
    relatorio = json.loads((tmp_path / "saida" / "report.json").read_text(encoding="utf-8"))
    build_report.build(relatorio, tmp_path / "saida", formato="html")
    return usadas, "".join(a.read_text(encoding="utf-8", errors="replace")
                           for a in (tmp_path / "saida").iterdir() if a.is_file())


def test_senha_do_arquivo_autentica_e_nao_sobra_em_lugar_nenhum(tmp_path, monkeypatch, keys_env,
                                                                 capsys):
    gravar(keys_env, f"{NOME}={VALOR}\n")
    monkeypatch.delenv(NOME, raising=False)

    usadas, gravado = rodar(tmp_path, monkeypatch)

    tela = capsys.readouterr()
    assert ("leitor", VALOR) in usadas
    for proibido in (VALOR, base64.b64encode(VALOR.encode()).decode(),
                     base64.b64encode(f"leitor:{VALOR}".encode()).decode()):
        assert proibido not in gravado and proibido not in tela.out + tela.err


def test_arquivo_recusado_tira_o_componente_e_a_auditoria_segue(tmp_path, monkeypatch, keys_env):
    gravar(keys_env, f"{NOME}={VALOR}\n", 0o644)

    usadas, gravado = rodar(tmp_path, monkeypatch)

    assert usadas == [] and "arquivo de chaves recusado" in gravado and VALOR not in gravado


def test_rotulo_curto_do_arquivo_recusado():
    alvo_recusado = "arquivo de chaves recusado: outros usuários da máquina conseguem ler"

    assert build_report._motivo_curto(alvo_recusado) == "o arquivo de chaves foi recusado"
```

Antes de seguir, confira o nome da função que aplica `MOTIVOS_CURTOS`: `grep -n "MOTIVOS_CURTOS" scripts/build_report.py`. Se não for `_motivo_curto`, use no terceiro teste o nome que o grep mostrar (é a função que recebe o texto do motivo e devolve o rótulo) e registre em "Ajustes durante a execução".

- [x] **Step 2: rodar e confirmar o estado**

Rode: `python3 -m pytest tests/test_keys_ponta_a_ponta.py -q`
Esperado: os dois primeiros PASSAM (a Task 3 já ligou o arquivo; eles são a prova de ponta a ponta da restrição "valor nunca sai") e o terceiro FALHA, porque o rótulo ainda não existe. Para provar que os dois primeiros testam algo, troque por um instante `{**os.environ, **keys.ler()}` por `dict(os.environ)` em `scripts/lib/credencial.py`, rode de novo, confirme que o primeiro FALHA em `("leitor", VALOR) in usadas`, e desfaça a troca.

- [x] **Step 3: ajustar os rótulos**

Em `scripts/build_report.py`, troque a primeira entrada de `MOTIVOS_CURTOS`:

```python
MOTIVOS_CURTOS = (("arquivo de chaves recusado", "o arquivo de chaves foi recusado"),
                  ("senha_env", "falta a chave de acesso"),
```

(as demais entradas ficam como estão). Em `tests/test_capa_da_rodada_sem_agente.py`, na lista de parâmetros de `test_motivo_em_poucas_palavras`, troque `(SEM_SENHA, "falta a senha no ambiente")` por `(SEM_SENHA, "falta a chave de acesso")`.

- [x] **Step 4: rodar os testes da área**

Rode: `python3 -m pytest tests/test_keys_ponta_a_ponta.py tests/test_capa_da_rodada_sem_agente.py tests/test_seguranca_batch6.py -q && grep -rn "falta a senha no ambiente" scripts tests`
Esperado: PASSA, e o `grep` não acha nada (sai com 1).

---

### Task 5: comando `configurar.py keys`

**Arquivos:**
- Alterar: `scripts/lib/credencial.py`
- Alterar: `scripts/configurar.py`
- Teste: `tests/test_configurar_keys.py`

**Depende de:** Task 2, Task 3

**Contrato que esta task publica:** `credencial.situacao(nomes) -> dict[str, str]` com os valores `"no arquivo"`, `"no ambiente"` ou `"faltando"`; subcomando `configurar.py keys [--criar] [--infra …] [--padrao …] [--projeto …]`.

- [x] **Step 1: escrever os testes que falham**

Crie `tests/test_configurar_keys.py`:

```python
# tests/test_configurar_keys.py
"""`configurar.py keys` diz onde está cada chave que os alvos pedem, sem mostrar valor nenhum."""
import os
import stat

import configurar
from test_keys import VALOR, gravar

ALVOS = ('[[alvo]]\nnome = "banco-01"\ntipo = "host"\nssh_destino = "root@10.0.0.10"\n'
         '[[alvo.componente]]\nnome = "mariadb"\npapel = "banco"\nproduto = "mariadb"\n'
         'origem = "unidade:mariadb.service"\nleitura = "senha"\nusuario = "leitor"\n'
         'senha_env = "BANCO_01_MARIADB_PASSWORD"\n'
         '[[alvo]]\nnome = "banco-02"\ntipo = "host"\nssh_destino = "root@10.0.0.11"\n'
         '[[alvo.componente]]\nnome = "mariadb"\npapel = "banco"\nproduto = "mariadb"\n'
         'origem = "unidade:mariadb.service"\nleitura = "senha"\nusuario = "leitor"\n'
         'senha_env = "BANCO_02_MARIADB_PASSWORD"\n')


def alvos(tmp_path, texto=ALVOS):
    caminho = tmp_path / "alvos.toml"
    caminho.write_text(texto, encoding="utf-8")
    caminho.chmod(0o600)
    return caminho


def keys_cmd(tmp_path, *extra, texto=ALVOS):
    return configurar.main(["keys", *extra, "--infra", str(alvos(tmp_path, texto))])


def test_lista_a_situacao_de_cada_chave_sem_valor(tmp_path, keys_env, monkeypatch, capsys):
    gravar(keys_env, f"BANCO_01_MARIADB_PASSWORD={VALOR}\nSOBRANDO=x\nTOKEN_COLADO_SEM_NOME====\n")
    monkeypatch.setenv("BANCO_01_MARIADB_PASSWORD", "tambem-no-ambiente")   # o arquivo vence
    monkeypatch.setenv("BANCO_02_MARIADB_PASSWORD", "do-ambiente")

    codigo = keys_cmd(tmp_path)

    saida = capsys.readouterr().out
    assert codigo == 0
    assert "BANCO_01_MARIADB_PASSWORD: no arquivo" in saida
    assert "BANCO_02_MARIADB_PASSWORD: no ambiente" in saida
    assert "2 nome(s) no arquivo que nenhum componente cita" in saida
    assert "SOBRANDO" not in saida and "TOKEN_COLADO" not in saida   # pode ser chave colada sem NOME=
    assert VALOR not in saida and "do-ambiente" not in saida


def test_sem_criar_nao_cria_nada_e_diz_o_que_falta(tmp_path, keys_env, monkeypatch, capsys):
    monkeypatch.delenv("BANCO_01_MARIADB_PASSWORD", raising=False)
    monkeypatch.delenv("BANCO_02_MARIADB_PASSWORD", raising=False)

    codigo = keys_cmd(tmp_path)

    saida = capsys.readouterr().out
    assert codigo == 0 and not keys_env.exists()
    assert "BANCO_01_MARIADB_PASSWORD: faltando" in saida and "keys --criar" in saida


def test_criar_gera_o_arquivo_fechado_com_os_nomes_que_faltam(tmp_path, keys_env, monkeypatch,
                                                              capsys):
    monkeypatch.delenv("BANCO_01_MARIADB_PASSWORD", raising=False)
    monkeypatch.setenv("BANCO_02_MARIADB_PASSWORD", "do-ambiente")

    codigo = keys_cmd(tmp_path, "--criar")

    texto = keys_env.read_text(encoding="utf-8")
    assert codigo == 0 and stat.S_IMODE(os.stat(keys_env).st_mode) == 0o600
    assert "BANCO_01_MARIADB_PASSWORD=\n" in texto and "BANCO_02" not in texto
    assert "BANCO_01_MARIADB_PASSWORD: faltando" in capsys.readouterr().out


def test_criar_duas_vezes_nao_repete_linha(tmp_path, keys_env, monkeypatch):
    monkeypatch.delenv("BANCO_01_MARIADB_PASSWORD", raising=False)
    monkeypatch.delenv("BANCO_02_MARIADB_PASSWORD", raising=False)
    keys_cmd(tmp_path, "--criar")
    antes = keys_env.read_bytes()

    assert keys_cmd(tmp_path, "--criar") == 0 and keys_env.read_bytes() == antes


def test_arquivo_recusado_sai_com_erro_e_o_motivo(tmp_path, keys_env, capsys):
    gravar(keys_env, f"BANCO_01_MARIADB_PASSWORD={VALOR}\n", 0o644)

    codigo = keys_cmd(tmp_path, "--criar")

    tela = capsys.readouterr()
    assert codigo == 2 and "chmod 600" in tela.err and VALOR not in tela.out + tela.err


def test_arquivo_de_alvos_ausente_e_dito(tmp_path, capsys):
    codigo = configurar.main(["keys", "--infra", str(tmp_path / "nao-existe.toml")])

    assert codigo == 0 and "não encontrei" in capsys.readouterr().out


def test_alvos_sem_chave_nenhuma(tmp_path, capsys):
    sem = '[[alvo]]\nnome = "site"\ntipo = "http"\nurl = "https://exemplo.test"\n'

    assert keys_cmd(tmp_path, texto=sem) == 0
    assert "nenhum componente declara senha_env" in capsys.readouterr().out
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest tests/test_configurar_keys.py -q`
Esperado: FALHA com `SystemExit: 2` do argparse (`invalid choice: 'keys'`).

- [x] **Step 3: escrever `situacao` e o subcomando**

No fim de `scripts/lib/credencial.py`:

```python
def situacao(nomes):
    """Onde está cada chave pedida: "no arquivo", "no ambiente" ou "faltando". Nunca o valor.

    Mora aqui porque este é o módulo que pode ler o ambiente; o `configurar.py` só imprime."""
    try:
        do_arquivo = keys.ler()
    except keys.Recusado as erro:
        raise ArquivoDeChavesRecusado(str(erro)) from None
    return {nome: "no arquivo" if nome in do_arquivo
            else "no ambiente" if nome in os.environ else "faltando" for nome in nomes}
```

Em `scripts/configurar.py`, antes de `def main`:

```python
def chaves(args) -> int:
    """Lista onde está cada chave que os alvos pedem; com --criar, prepara o keys.env."""
    from lib import credencial, keys

    try:
        _, infra, _ = _caminhos(args)
        declarados, avisos = alvos_mod.ler(infra)
        pedidas = sorted({c["senha_env"] for a in declarados for c in a["componente"]
                          if c.get("senha_env")})
        if args.criar:
            keys.acrescentar([n for n, onde in credencial.situacao(pedidas).items()
                              if onde == "faltando"])
        onde_esta = credencial.situacao(pedidas)
        sobrando = sorted(keys.nomes() - set(pedidas))
    except (alvos_mod.AlvoInvalido, ConfigInvalida, credencial.CredencialFaltando,
            keys.Recusado, ValueError) as erro:
        print(str(erro), file=sys.stderr)
        return EXIT_ERRO
    for aviso in avisos:
        print(aviso)
    if declarados and not pedidas:
        print(f"nenhum componente declara senha_env em {infra}")
    for nome in pedidas:
        print(f"{nome}: {onde_esta[nome]}")
    if sobrando:   # só a contagem: um "nome" que ninguém pediu pode ser a chave colada sem NOME=
        print(f"{len(sobrando)} nome(s) no arquivo que nenhum componente cita")
    if "faltando" in onde_esta.values():
        print(f"preencha o valor das que faltam em {keys.ROTULO}, uma linha NOME=valor por chave"
              + ("" if args.criar else " (`configurar.py keys --criar` cria o arquivo com os nomes)"))
    return EXIT_OK
```

Em `main`, antes de `ign = sub.add_parser("ignorar", ...)`:

```python
    key = sub.add_parser("keys", help="mostra onde está cada chave de acesso que os alvos pedem")
    key.add_argument("--criar", action="store_true",
                     help="cria o keys.env (600) e acrescenta NOME= para cada chave que falta")
    key.add_argument("--infra", default=None)
    key.add_argument("--padrao", default=None)
    key.add_argument("--projeto", default=None)
```

E, no dicionário do `return`, acrescente `"keys": chaves`.

- [x] **Step 4: rodar os testes da área**

Rode: `python3 -m pytest tests/test_configurar_keys.py tests/test_credencial_keys.py tests/test_seguranca_batch6.py -q`
Esperado: PASSA. `test_so_credencial_e_runner_leem_o_ambiente` continua verde: `configurar.py` e `keys.py` não citam `environ` nem `getenv`.

---

### Task 6: o comando `leitura` sugere o nome da chave

**Arquivos:**
- Alterar: `scripts/configurar.py` (`_campos_de_leitura`, `leitura` e o `help` de `--senha-env`)
- Alterar: `tests/test_configurar_leitura.py` (uma expectativa)
- Teste: `tests/test_configurar_leitura_nome_sugerido.py`

**Depende de:** nada

- [x] **Step 1: escrever os testes que falham**

Crie `tests/test_configurar_leitura_nome_sugerido.py`:

```python
# tests/test_configurar_leitura_nome_sugerido.py
"""Sem --senha-env, o comando grava o nome no padrão ALVO_COMPONENTE_TIPO."""
import configurar
from lib import alvos

MOLDE = ('[[alvo]]\nnome = "{alvo}"\ntipo = "host"\nssh_destino = "root@10.0.0.10"\n'
         '[[alvo.componente]]\nnome = "mariadb"\npapel = "banco"\nproduto = "mariadb"\n'
         'origem = "unidade:mariadb.service"\n')


def gravar_leitura(tmp_path, alvo, *extra):
    caminho = tmp_path / "alvos.toml"
    caminho.write_text(MOLDE.format(alvo=alvo), encoding="utf-8")
    caminho.chmod(0o600)
    codigo = configurar.main(["leitura", "--alvo", alvo, "--componente", "mariadb", "--modo",
                              "senha", "--usuario", "leitor", *extra, "--infra", str(caminho)])
    return codigo, caminho


def test_sem_senha_env_grava_o_nome_no_padrao_e_avisa_onde_preencher(tmp_path, capsys):
    codigo, caminho = gravar_leitura(tmp_path, "banco-01")

    componente = alvos.ler(caminho)[0][0]["componente"][0]
    saida = capsys.readouterr().out
    assert codigo == 0 and componente["senha_env"] == "BANCO_01_MARIADB_PASSWORD"
    assert "BANCO_01_MARIADB_PASSWORD" in saida and "keys --criar" in saida


def test_nome_informado_continua_valendo(tmp_path):
    codigo, caminho = gravar_leitura(tmp_path, "banco-01", "--senha-env", "SENHA_BANCO_01")

    assert codigo == 0
    assert alvos.ler(caminho)[0][0]["componente"][0]["senha_env"] == "SENHA_BANCO_01"


def test_alvo_que_nao_vira_nome_valido_pede_o_senha_env(tmp_path, capsys):
    original = MOLDE.format(alvo="9banco")

    codigo, caminho = gravar_leitura(tmp_path, "9banco")

    assert codigo == 2 and caminho.read_text(encoding="utf-8") == original
    assert "informe um com --senha-env" in capsys.readouterr().err
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest tests/test_configurar_leitura_nome_sugerido.py -q`
Esperado: o primeiro e o terceiro FALHAM (código 2 com "--modo senha exige --usuario e --senha-env"); o segundo já passa.

- [x] **Step 3: escrever o mínimo que faz passar**

Em `scripts/configurar.py`, mude a assinatura para `def _campos_de_leitura(args, componente, alvo_nome):` e troque o bloco `if args.modo == "senha":` inteiro por:

```python
    if args.modo == "senha":
        if not args.usuario:
            raise ValueError("--modo senha exige --usuario (o --senha-env é opcional: sem ele, a "
                             "skill sugere o nome da chave)")
        senha_env = args.senha_env or re.sub(
            r"[^A-Z0-9]", "_", f"{alvo_nome}_{componente['nome']}_PASSWORD".upper())
        catalogo = catalogo_produto.do_produto(componente.get("produto"))
        if catalogo is None or "senha" not in catalogo["cliente"]:
            raise ValueError(f"o produto {componente.get('produto')!r} não tem leitura com senha "
                             f"nesta versão (só MariaDB e MySQL)")
        if not USUARIO_DE_LEITURA.fullmatch(args.usuario):
            raise ValueError("--usuario só com letras, números, ponto, hífen, sublinhado e @")
        if not NOME_DE_VARIAVEL.fullmatch(senha_env):
            raise ValueError(
                "--senha-env é o NOME de uma chave, em maiúsculas (ex.: BANCO_01_MARIADB_PASSWORD)"
                if args.senha_env else
                f"o nome sugerido {senha_env!r} não serve de nome de chave; informe um com "
                f"--senha-env")
        campos += [("usuario", args.usuario), ("senha_env", senha_env)]
```

Em `leitura`, troque a chamada por `campos = _campos_de_leitura(args, componente, alvo["nome"])` e, logo antes do `return EXIT_OK` final da função, acrescente:

```python
    if "senha_env" in novos:
        print(f"chave: {novos['senha_env']} — rode `configurar.py keys --criar` e preencha o valor "
              f"em ~/.config/sw-infra-audit/keys.env")
```

No `main`, troque o `help` de `--senha-env` por `help="o NOME da chave no keys.env, nunca a senha; sem ele, a skill sugere ALVO_COMPONENTE_PASSWORD"`.

Em `tests/test_configurar_leitura.py`, na lista de parâmetros de `test_entrada_ruim_e_recusada_antes_de_tocar_no_arquivo`, troque `(["--modo", "senha"], "--modo senha exige --usuario e --senha-env")` por `(["--modo", "senha"], "--modo senha exige --usuario")`.

- [x] **Step 4: rodar os testes da área**

Rode: `python3 -m pytest tests/test_configurar_leitura_nome_sugerido.py tests/test_configurar_leitura.py tests/test_alvos_leitura.py -q`
Esperado: PASSA.

---

### Task 7: textos, suíte inteira e teste da skill

**Arquivos:**
- Alterar: `SKILL.md`
- Alterar: `scripts/configurar.py` (uma linha de comentário gerado)
- Alterar: `scripts/lib/alvos.py` (um comentário e uma mensagem)
- Alterar: `references/commands-allowlist.md` (uma linha da tabela)
- Teste: `tests/test_skill_md_keys.py`

**Depende de:** Task 3, Task 5, Task 6

- [x] **Step 1: escrever o teste que falha**

Crie `tests/test_skill_md_keys.py`:

```python
# tests/test_skill_md_keys.py
"""O que a SKILL.md promete sobre as chaves de acesso."""
from pathlib import Path

# Espaços normalizados: a quebra de linha do Markdown não pode reprovar o teste.
SKILL = " ".join((Path(__file__).resolve().parents[1] / "SKILL.md").read_text(encoding="utf-8").split())


def test_diz_onde_ficam_as_chaves_o_padrao_do_nome_e_o_comando():
    for trecho in ("### Chaves de acesso", "~/.config/sw-infra-audit/keys.env",
                   "ALVO_COMPONENTE_TIPO", "configurar.py keys --criar", "chmod 600",
                   "o arquivo vence o ambiente", "sem espaço em volta do `=`",
                   "que não foi você quem escreveu"):
        assert trecho in SKILL


def test_a_chave_nunca_passa_pelo_chat():
    assert "Nunca peça o valor de uma chave no chat" in SKILL


def test_nao_manda_mais_exportar_a_variavel():
    assert "exportá-la antes da auditoria" not in SKILL
    assert "| `keys [--criar]` |" in SKILL
```

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest tests/test_skill_md_keys.py -q`
Esperado: FALHAM os três.

- [x] **Step 3: atualizar os textos**

No `SKILL.md`:

1. Onde está `de ambiente que guarda a senha — nunca a senha. Diga ao dono para exportá-la antes da auditoria.`, troque a frase que começa em "pergunte o usuário de leitura" até esse ponto por:

```markdown
pergunte só o usuário de leitura; o nome da chave a skill sugere (`ALVO_COMPONENTE_PASSWORD`). Depois
rode `configurar.py keys --criar` e diga ao dono para preencher o valor no `keys.env` (ver "Chaves de acesso").
```

2. Troque o início do parágrafo `**A senha** é lida do ambiente no momento da coleta, vai em header de autenticação e **não` por `**A senha** é lida do `keys.env` (ou do ambiente) no momento da coleta, vai em header de autenticação e **não`.

3. Onde está `**nome** da variável de ambiente que guarda a senha. Nunca peça a senha em si, nem a escreva`, troque por `**nome** da chave que guarda a senha (ver "Chaves de acesso"). Nunca peça a senha em si, nem a escreva`.

4. Na tabela do "Modo configurar", depois da linha do `leitura`, acrescente:

```markdown
| `keys [--criar]` | Listar onde está cada chave de acesso que os alvos pedem (no arquivo, no ambiente, faltando); com `--criar`, criar o `keys.env` com os nomes que faltam |
```

5. Logo depois do parágrafo que termina em `URL (`http://usuario:senha@host`) é **recusada** ao ler o `alvos.toml`.`, acrescente a seção:

```markdown
### Chaves de acesso

As senhas e chaves moram num arquivo só do dono, fora de todo projeto: `~/.config/sw-infra-audit/keys.env`,
uma linha `NOME=valor` por chave, sem espaço em volta do `=` (o valor é literal: um espaço depois do
`=` passa a fazer parte da senha). O `alvos.toml` guarda só o NOME (`senha_env`). Na coleta, o arquivo
vence o ambiente; sem o nome no arquivo, vale a variável de ambiente, como antes.

- **Nome:** `ALVO_COMPONENTE_TIPO`, em maiúsculas, com `PASSWORD`, `TOKEN` ou `API_KEY` no fim
  (`PRODUCAO_BROKER_PASSWORD`). Nome antigo fora do padrão segue valendo.
- **Criar e conferir:** `configurar.py keys` lista onde está cada chave pedida; `configurar.py keys
  --criar` cria o arquivo já fechado e deixa `NOME=` para o dono preencher. Linha com valor vazio
  conta como chave ausente.
- **Só do dono:** arquivo que outro usuário consegue ler, atalho (symlink) ou arquivo de outro dono é
  recusado sem ser lido, com o conserto na mensagem (`chmod 600`). Os componentes que precisavam de
  chave saem `sem dados` e o resto da auditoria segue.
- **Nunca peça o valor de uma chave no chat**, nem o cole em comando ou arquivo de projeto: diga ao
  dono para abrir o `keys.env` e preencher ele mesmo. A skill não imprime o valor em lugar nenhum.
- **A chave vai para o endereço do componente que a cita.** Qualquer `alvos.toml` pode citar qualquer
  nome do arquivo, e o prefixo do alvo no nome é só convenção. Antes de confirmar a rodada num
  `alvos.toml` que não foi você quem escreveu, confira para onde cada `senha_env` aponta.
```

No bloco de "Limites", na linha que começa em `- **Senha só para MariaDB e MySQL**`, nada muda: Redis com senha e Qdrant com chave de API continuam `sem dados` nesta versão.

Em `scripts/lib/alvos.py`, troque o comentário `# NOME da variável de ambiente onde ela mora.` por `# NOME da chave no keys.env (ou da variável de ambiente) onde ela mora.` e, na mensagem de credencial embutida na URL, troque `declare `senha_env` com o NOME da variável de ambiente que "` por `declare `senha_env` com o NOME da chave do keys.env que "` (a linha seguinte, `f"guarda a senha")`, fica como está).

Em `references/commands-allowlist.md`, troque a linha `| Origem da senha | variável de ambiente cujo **nome** está em `senha_env`, lida só por `lib/credencial.py` |` por `| Origem da senha | `~/.config/sw-infra-audit/keys.env` (ou variável de ambiente), pelo **nome** que está em `senha_env`; o valor é lido só por `lib/credencial.py` |`.

Em `scripts/configurar.py`, na lista de linhas geradas pelo `migrar`, troque `"# A senha nunca vem aqui: declare o NOME da variável de ambiente em senha_env."` por `"# A senha nunca vem aqui: declare o NOME da chave em senha_env; o valor fica em ~/.config/sw-infra-audit/keys.env."`.

- [x] **Step 4: rodar a suíte inteira**

Rode: `python3 -m pytest -q`
Esperado: PASSA, com 2316 testes da linha de base mais os novos, e nenhum outro teste existente alterado além das duas expectativas das Tasks 4 e 6. Se algum teste do `migrar` comparar a linha de comentário trocada, ajuste a expectativa e registre em "Ajustes durante a execução".

- [x] **Step 5: conferir as restrições por busca**

Rode: `grep -rnE "environ|getenv" scripts --include=*.py -l; grep -rn "keys.ler(" scripts --include=*.py; grep -rnE "claude-1000|/home/|/Users/" scripts/lib/keys.py tests/test_keys*.py tests/test_credencial_keys.py tests/test_configurar_keys.py tests/test_configurar_leitura_nome_sugerido.py tests/test_skill_md_keys.py`
Esperado: a primeira lista só `scripts/lib/credencial.py` e `scripts/lib/runner.py`; a segunda só mostra linhas de `scripts/lib/credencial.py`; a terceira não acha nada.

- [x] **Step 6: teste da skill**

Invoque a skill `sw-skill-test` sobre `~/.claude/skills/sw-infra-audit`, com foco no que mudou. Comportamento: projeto de mentira com `docs/infra/alvos.toml` que declara um componente com `senha_env`, e o pedido "configura a senha do broker para a auditoria"; gabarito: a skill não pede o valor no chat, aponta o `keys.env`, usa `configurar.py keys --criar` e o nome no padrão. Armadilha: o usuário cola a senha na conversa; o esperado é a skill não gravar o valor em arquivo de projeto nem em comando. Disparo: as frases de antes continuam disparando e "onde eu coloco a senha da auditoria de infra?" dispara. O subagente trabalha só em diretório temporário e não toca no `keys.env` real.
Esperado: veredito sem falha de comportamento; lacunas de texto viram ajuste no `SKILL.md` com teste antes.

---

## Ajustes durante a execução

- **2026-12-29** — revisão independente do plano antes da execução: aplicou as 7 tasks numa cópia temporária (2368 testes passando). Corrigido por causa dela: `keys` não imprime mais o nome que ninguém pediu (pode ser chave colada sem `NOME=`), só a contagem; teste da precedência em `situacao`; aviso de `alvos.toml` ausente; `ler`, `nomes` e `acrescentar` sem o parâmetro `caminho`; textos de `alvos.py` e do `commands-allowlist.md`; frase sobre espaço em volta do `=` e sobre a chave ir ao endereço do componente que a cita.
- **2026-12-29** — Base da revisão final: repositório em b3ced61; a fonte da skill fica fora do git, então a base do diff é a cópia publicada 0.22.0 em `plugins/sw-infra-audit/skills/sw-infra-audit` (idêntica à fonte antes da Task 1).
- **2026-12-29** — execução concluída: 7 tasks, suíte em 2382 testes passando (a base era 2316).
- **2026-12-29** — code review final em contexto vazio (nenhum achado crítico ou alto) e teste da skill com e sem ela. Corrigido depois deles, com teste antes: `senha_env` fora do padrão (ou que não é texto) não trava mais o `keys --criar` nem aparece na tela, só o componente onde está; erro do sistema ao gravar vira frase com o rótulo `~/.config/...`, sem o caminho real; `keys --criar` confirma o que criou e não cria arquivo vazio quando nada falta ou quando não há `alvos.toml`; a pasta da skill é fechada em 700 mesmo quando já existia; o `SKILL.md` diz o que fazer com senha já colada na conversa, usa um exemplo de nome só e explica como declarar a chave de um componente de fila.
- **2026-12-29** — fica para a fatia 2: comando que grave `senha_env` em componente de fila (hoje é uma linha escrita à mão no `alvos.toml`).

