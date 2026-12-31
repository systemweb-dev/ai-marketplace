# Plano de implementação — sw-infra-audit: arquivo secreto nos sites

[spec.md](spec.md)

> **Execução:** implementar task por task. Os steps usam checkbox (`- [ ]`) para acompanhar.
> Os dois modos de execução estão na seção "Execution Handoff" da skill `sw-plan`.

**Objetivo:** a parte "Invasão" passa a dizer se algum site entregou um arquivo secreto, sem dizer que está tudo certo sobre log não lido e sem derrubar o Loki do dono.

**Arquitetura:** `lib/leitura_acessos.py` pergunta ao Loki um dia por vez, olha a memória dele e tranca no primeiro erro. `lib/acessos.py`, puro, transforma as linhas em contagem e achados. `collect.py` traz o vazamento que ficou aberto em rodadas anteriores, o aceite ganha hora ou tamanho, e a parte "Invasão" junta servidores e sites numa frase só.

**Stack:** Python 3 só com biblioteca padrão; `pytest` em `tests/` da skill; Chromium sem janela para o PDF.

**Onde se trabalha:** a fonte da skill fica em `~/.claude/skills/sw-infra-audit/` (fora do git). Os caminhos abaixo são relativos a essa pasta, e cada comando roda a partir dela. O repositório só recebe na última task, por `make sync`; commit e push só com o sim do dono. Os blocos `diff` se aplicam com `patch -p1`.

**Regras da execução:** nunca ler nem criar o `keys.env` real. Nada de caminho do home, nome, site, endereço nem número de rodada real em teste, mensagem ou texto. Rodada real só na pasta temporária. Browser só sem janela. Nenhuma consulta ao Loki real antes da Task 10.

**Linha de base:** 2918 testes. O código deste plano já rodou numa cópia temporária da skill, task por task, na ordem abaixo. No fim, a suíte inteira da cópia tem 3097 testes passando. `test_quatro_mb_em_menos_de_cinco_segundos[jwt]` mede tempo e às vezes falha com a máquina ocupada, também sem estas mudanças.

**O que a cópia mostrou e o spec não dizia** (o spec já foi ajustado):
- As consultas ficam no código: cabem em seis constantes, e uma forma nova no catálogo serviria só a elas.
- "Já tratei" e "alarme falso" do mesmo caso precisam se somar; senão, um anularia o outro.
- Num relatório grande, problema de gravidade baixa vira só uma contagem. O item "confira" fica de fora dessa regra: sem o nome do site, não serviria para nada.
- A página inicial também passa pela tranca: depois de um erro num dia, ela ainda seria consultada.

**O que o revisor do plano mudou:** nove problemas, todos corrigidos aqui e cobertos por teste. Caminho com `.` e `..`, TAB no cabeçalho e sites sem nome escondiam um vazamento; a página inicial de um dia acusava a entrega de outro; resposta malformada não trancava o Loki, e o nosso próprio prazo trancava um Loki saudável; o segundo alvo ignorava a memória alta. O dono trocou a regra de memória: parar em 70% do limite do Loki, declarado em `logs_memoria_mb` ou 512 MB.

**Ao rodar a suíte em paralelo:** `test_cobertura_mutacao.py`, `test_mutacao_do_papel.py` e `test_mutacao_do_relatorio.py` podem alterar arquivos do código por um instante. Rode-os separados, ou outro grupo lê o arquivo alterado e falha.

**Restrições verificáveis (do spec):**
| Restrição | Como o plano checa |
|---|---|
| Nenhum caminho recebido sai da leitura | Task 4, `test_nada_do_que_o_atacante_escreveu_sai` e `test_resposta_estranha_vira_motivo_sem_texto_do_log`; o relatório só recebe o que sai daí |
| Depois do primeiro erro, nenhum pedido àquele Loki | Task 4, `test_depois_do_primeiro_erro_ninguem_mais_pergunta_nada` e `test_erro_nas_urls_mais_acessadas_tranca_esta_leitura`; Task 3, `test_fonte_morta_nao_gasta_as_24_janelas` |
| No máximo 20 consultas, uma por vez | Task 4, `test_no_pior_caso_sao_vinte_consultas` |
| Memória acima de 70% do limite do Loki para a leitura | Task 4, `test_memoria_alta_para_a_leitura_e_o_relatorio_diz_desde_quando`, `test_loki_que_ja_comeca_alto_nao_recebe_consulta_nenhuma` e `test_o_segundo_alvo_nao_le_as_urls_de_um_loki_cheio` |
| Sem a prova e os 7 dias, a parte nunca sai como `ok` | Task 4, `test_sem_a_prova_nada_e_dito_sobre_os_sites`; Task 8, `test_cada_situacao_tem_a_sua_frase` |
| `Cookie` e `Authorization` fora de toda consulta | Task 4, `test_nenhuma_consulta_pede_cabecalho_com_segredo_e_todas_reescrevem_a_linha` |

**Risco primeiro:** a suposição que derruba o desenho é "um dia de log cabe na memória de um Loki pequeno". Ela é a Task 1, e já foi respondida.

---

### Task 1: medir a leitura num Loki pequeno (spike)

**Arquivos:**
- Teste: scripts de medição, só na pasta temporária; não viram código da skill

**Depende de:** nada

**Deu certo se** um dia filtrado cabe em 512 MB e volta em menos de 20 s. **Se não**, o spec volta para revisão.

- [x] **Step 1: pedir autorização ao dono e medir numa cópia isolada, nunca no Loki em uso**

Feito em 2026-12-31. Um dia leva até 15 s, mas a memória soma a cada dia diferente: menos de 3 dias levaram a cópia a cerca de 80% do limite.

- [x] **Step 2: levar o resultado ao dono**

O dono escolheu parar pela memória, em 70% do limite do Loki. O spec foi ajustado. A regra de julgamento, no mesmo log, reconheceu 31 de 33 respostas como página comum e deixou 2 para conferir.

---

### Task 2: julgar as linhas do log de acesso

**Arquivos:**
- Criar: `scripts/lib/acessos.py`
- Criar: `references/arquivos-secretos.toml`
- Criar: `references/redes/cloudflare.txt`
- Teste: `tests/apoio_loki.py`
- Teste: `tests/test_acessos.py`

**Depende de:** nada

**Contrato que esta task publica:** `lib/acessos.py`: `ler`, `em_duvida`, `achados`, `juntar`, `descrever`, `em_parte`, `perto`, `TIPOS`, `SEM_SITE`, `DIAS`, `MAXIMO_A_CONFERIR`, `REGRAS_PRODUZIDAS`; em `tests/apoio_loki.py`, o `Loki` falso, que aplica os filtros da consulta à linha crua

- [x] **Step 1: escrever o teste que falha**

Crie `tests/apoio_loki.py`:

````python
# tests/apoio_loki.py
"""Um Loki falso que aplica os filtros da consulta à linha crua, como o de verdade. Nenhum teste abre socket."""
import json
import re
from urllib.parse import parse_qs, urlsplit

from lib.adaptadores.promql import momento

AT = "2026-12-31T10:00:00Z"
FIM = momento(AT)
DIA = 86400
URL = "http://logs.interno:3100"
CLOUDFLARE = "172.64.0.9:443"
IP = "203.0.113.7"
MB = 1024 * 1024


def acesso(caminho="/", status=200, tamanho=5000, site="loja.exemplo.test", quando=FIM - 3600, metodo="GET", conexao=CLOUDFLARE,
           informado=IP, **outros):
    campos = {"ClientAddr": conexao, "ClientHost": "192.0.2.66", "DownstreamContentSize": tamanho, "DownstreamStatus": status,
              "Duration": 1000, "RequestHost": site, "RequestMethod": metodo, "RequestPath": caminho, "request_Cookie": "sessao=marcador",
              "request_Cf-Connecting-Ip": informado, **outros}
    return quando, json.dumps({k: v for k, v in campos.items() if v is not None}, separators=(",", ":"))


SEMANA = [acesso(quando=FIM - 60), acesso(quando=FIM - 7 * DIA + 60)]      # a prova e o começo do período
CAMPO = re.compile(r'(\w)="(?:\[\\"([\w-]+)\\"\]|(\w+))"')


class Loki:
    """`memoria` é a lista de medidas, uma por pedido a /metrics (a última se repete); None: não informa."""

    def __init__(self, linhas=(), memoria=(90 * MB,), falha=None):
        self.linhas, self.memoria, self.falha = [*SEMANA, *linhas], memoria, falha
        self.consultas, self.medidas = [], 0

    def __call__(self, url, permitidos, timeout=None, maximo=None):
        assert permitidos == [("logs.interno", 3100)]
        partes = urlsplit(url)
        if partes.path == "/metrics":
            self.medidas += 1
            if self.memoria is None:
                return 404, ""
            return 200, f"go_threads 9\nprocess_resident_memory_bytes {self.memoria[min(self.medidas, len(self.memoria)) - 1]:e}\n"
        q = {k: v[0] for k, v in parse_qs(partes.query).items()}
        self.consultas.append(q["query"])
        if self.falha and (resposta := self.falha(len(self.consultas))):
            if isinstance(resposta, Exception):
                raise resposta
            return resposta
        filtros = q["query"].split("| json")[0]
        campos = {letra: composto or simples for letra, composto, simples in CAMPO.findall(q["query"].split("| json")[1])}
        achadas = []
        for quando, crua in self.linhas:
            if not int(q["start"]) <= quando * 10 ** 9 < int(q["end"]):
                continue
            if (all(texto in crua for texto in re.findall(r"\|= `([^`]*)`", filtros))
                    and all(re.search(padrao, crua) for padrao in re.findall(r"\|~ `([^`]*)`", filtros))):
                try:
                    dados = json.loads(crua)
                except ValueError:
                    continue                                     # `__error__=""`
                achadas.append((quando, "\t".join(str(dados.get(campos[c], "")) for c in re.findall(r"{{\.(\w)}}", q["query"]))))
        achadas.sort(reverse=q["direction"] == "backward")
        return 200, json.dumps({"status": "success", "data": {"resultType": "streams", "result": [
            {"stream": {"p": "/marcador"}, "values": [[str(int(quando * 10 ** 9)), texto]]} for quando, texto in achadas[:int(q["limit"])]]}})
````

Crie `tests/test_acessos.py`:

````python
# tests/test_acessos.py
"""O que é entrega, o que é página comum e quem pediu: o julgamento, sem rede."""
import pytest

from apoio_loki import CLOUDFLARE, DIA, FIM, IP
from lib import acessos

SITE = "loja.exemplo.test"


def linha(caminho="/.env", status=200, tamanho=700, site=SITE, quando=FIM, metodo="GET", conexao=CLOUDFLARE, informado=IP):
    return quando, f"{site}\t{caminho}\t{metodo}\t{status}\t{tamanho}\t{conexao}\t{informado}"


def julgar(*linhas, paginas=None):
    return acessos.achados("cluster", acessos.ler(linhas), {SITE: ({5000}, FIM)} if paginas is None else paginas)


def regras(*linhas, **k):
    return [(a["regra"], a["objeto"]) for a in julgar(*linhas, **k)]


NEGADO = linha("/api/.env", 404, 19)
FORTE = [("arquivo_exposto", f"{SITE} · arquivo .env")]
DUVIDA = [("arquivo_a_conferir", f"{SITE} · arquivo .env")]


@pytest.mark.parametrize("caminho, tipo", [
    ("/.env", "arquivo .env"), ("/api/.env.production", "arquivo .env"), ("/.env.local.bak", "arquivo .env"), ("/.env~", "arquivo .env"),
    ("//.ENV?a=1", "arquivo .env"), ("/.e%6ev", "arquivo .env"), ("/%2eenv", "arquivo .env"),
    ("/.env.example", None), ("/.env.sample", None), ("/.env.dist", None), ("/.environment", None),
    ("/.git/config", "pasta .git"), ("/.git/./config", "pasta .git"), ("/.git/x/../config", "pasta .git"),
    ("/.env/../.env", "arquivo .env"), ("/.env/.env", "arquivo .env"), ("/x/%2e%2e/.env", "arquivo .env"), ("/.git/HEAD", "pasta .git"), ("/.git/objects/ab/cd", "pasta .git"),
    ("/org/projeto.git/info/refs", None), ("/.gitignore", None), ("/.github/workflows/x.yml", None),
    ("/.aws/credentials", "credencial da AWS"), ("/.aws/outro", None),
    ("/.ssh/id_rsa", "chave SSH"), ("/id_ed25519", "chave SSH"), ("/id_rsa.pub", None),
    ("/wp-config.php", "configuração do WordPress"), ("/wp-config.php.bak", "configuração do WordPress"), ("/wp-config-sample.php", None),
    ("/backup.sql", "cópia de banco"), ("/dump.sql.gz", "cópia de banco"), ("/aula-3.sql", None),
])
def test_cada_linha_da_tabela_de_tipos(caminho, tipo):
    [lido] = acessos.ler([linha(caminho)])

    assert lido.tipo == tipo


def test_evidencia_forte_traz_quem_quando_e_onde():
    [achado] = julgar(linha(quando=FIM - DIA), linha(quando=FIM, informado="198.51.100.9"), NEGADO)

    assert (achado["regra"], achado["severidade"]) == ("arquivo_exposto", "critical")
    assert achado["quem"] == f"{IP} (endereço informado pelo Cloudflare) e mais 1 endereço"
    assert achado["aconteceu"] == ("O site parece ter entregado arquivo .env na raiz, 2 vezes no que foi lido: "
                                   "a primeira em 30/12/2026 às 10:00 (UTC), a última em 31/12/2026 às 10:00 (UTC).")
    assert achado["entregas"] == [{"tamanho": 700, "ultima": "2026-12-31T10:00:00Z"}]


@pytest.mark.parametrize("linhas, paginas", [
    ([linha()], None),                                                   # nenhum 404 do mesmo tipo
    ([linha(), linha("/.git/config", 404, 19)], None),                   # o 404 é de outro tipo
    ([linha(), linha("/api/.env", 403, 19)], None),                      # recusar não prova que distingue
    ([linha(), NEGADO], {SITE: (set(), FIM)}),                           # foi pedida, e nunca respondeu 200
    ([linha(), NEGADO], {}),                                             # página inicial desconhecida
    ([linha(), NEGADO, linha("/app/.env", tamanho=710)], None),          # outro caminho com a mesma resposta
    ([linha(status=206), NEGADO], None),                                 # só um pedaço
    ([linha(tamanho=""), NEGADO], None),                                 # log sem o tamanho
], ids=["sem-404", "404-de-outro-tipo", "403", "pagina-inicial-sem-resposta", "sem-pagina-inicial", "resposta-repetida", "pedaco", "sem-tamanho"])
def test_sem_as_tres_condicoes_e_duvida(linhas, paginas):
    assert regras(*linhas, paginas=paginas) == DUVIDA


def test_mesma_pagina_para_tudo_nao_vira_item_mesmo_variando_alguns_bytes():
    assert regras(linha(tamanho=2299), linha("/.git/config", tamanho=2345), linha("/backup.sql", tamanho=2304), paginas={}) == []


def test_pagina_inicial_no_lugar_do_arquivo_nao_vira_item():
    assert regras(linha(tamanho=5100), linha("/.git/config", 404, 19), NEGADO) == []


def test_repetir_o_mesmo_arquivo_nao_apaga_o_aviso():
    assert regras(linha(), linha("/.env?a"), linha("//.env?b"), linha("/.%65nv"), NEGADO) == FORTE


def test_outro_jeito_de_escrever_o_caminho_nao_rebaixa_o_aviso():
    assert regras(linha(), linha("/./.env"), linha("/x/../.env"), NEGADO) == FORTE


def test_tab_no_cabecalho_nao_apaga_a_linha():
    assert regras(linha(conexao="8.8.4.4:1", informado="a\tb"), NEGADO) == FORTE


def test_sites_sem_nome_nao_absolvem_uns_aos_outros():
    outros = [linha("/.git/config", site="10.0.0.5", tamanho=705), linha("/dump.sql", site="10.0.0.5", tamanho=702)]

    assert len(julgar(linha(site="x"), *outros)) == 3
    assert regras(linha(site=SITE + "."), *outros)[0] == DUVIDA[0]


def test_pagina_inicial_de_um_dia_nao_acusa_a_entrega_de_outro():
    """O site foi atualizado no meio da semana, e a página mudou de tamanho."""
    assert regras(linha(tamanho=5000, quando=FIM - 5 * DIA), linha(tamanho=6000), NEGADO, paginas={SITE: ({6000}, FIM)}) == DUVIDA


def test_pedaco_do_mesmo_tamanho_em_varios_tipos_nao_apaga_o_aviso():
    pedacos = [linha(c, 206, 100) for c in ("/.env", "/.git/config", "/backup.sql")]

    assert len(julgar(*pedacos)) == 3
    assert FORTE[0] in regras(linha(tamanho=100), *pedacos[1:], NEGADO)


def test_pedaco_do_tamanho_da_pagina_inicial_continua_em_duvida():
    assert regras(linha(status=206, tamanho=5000)) == DUVIDA


@pytest.mark.parametrize("nada", [linha("/wp-config.php", tamanho=0), linha(metodo="HEAD"), linha(metodo="POST"), linha(status=301),
                                  linha(status=403), linha("/produtos")])
def test_o_que_nao_e_entrega(nada):
    assert regras(nada) == []


@pytest.mark.parametrize("conexao, informado, quem", [
    (CLOUDFLARE, IP, f"{IP} (endereço informado pelo Cloudflare)"),
    ("[2606:4700::1]:443", "2001:4860::8", "2001:4860::8 (endereço informado pelo Cloudflare)"),
    ("8.8.4.4:5123", IP, "8.8.4.4 (endereço da conexão)"),               # o cabeçalho veio de fora do Cloudflare: forjado
    ("10.0.0.2:5123", IP, "não dá para saber quem"),
    (CLOUDFLARE, "", "não dá para saber quem"),
    (CLOUDFLARE, "<b>marcador</b>", "não dá para saber quem"),
    ("", "", "não dá para saber quem"),
])
def test_quem_foi_vem_so_do_que_o_visitante_nao_escreve(conexao, informado, quem):
    [achado] = julgar(linha(conexao=conexao, informado=informado))

    assert achado["quem"] == quem


@pytest.mark.parametrize("site", ["marcador", "203.0.113.9", '"} |= `x', "a" * 300 + ".test", "<b>.test", ""])
def test_site_sem_forma_de_dominio_nao_aparece_nem_vai_para_consulta(site):
    lidos = acessos.ler([linha(site=site)])

    assert acessos.achados("cluster", lidos, {})[0]["objeto"] == "site não identificado · arquivo .env"
    assert acessos.em_duvida(lidos) == []


def test_em_duvida_comeca_pelo_site_com_mais_entregas():
    lidos = acessos.ler([linha(site="b.test"), linha(site="a.test"), linha(site="a.test", quando=FIM - 5)])

    assert acessos.em_duvida(lidos) == [("a.test", FIM), ("b.test", FIM)]


def test_muitos_tamanhos_guarda_os_dez_mais_novos_e_diz_que_varia():
    [achado] = julgar(*(linha(tamanho=100 * 2 ** n, quando=FIM + n) for n in range(12)), paginas={})

    assert [e["tamanho"] for e in achado["entregas"]] == [100 * 2 ** n for n in range(11, 1, -1)]
    assert achado["variavel"] is True


def test_linha_fora_do_formato_e_ignorada():
    assert acessos.ler([(FIM, '{"RequestPath":"/.env"}'), (FIM, "a\tb"), (FIM, "s\t/.env\tGET\tok\t1\t\t")]) == []
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_acessos.py`
Esperado: FALHA, porque `lib.acessos` não existe (`1 error`)

- [x] **Step 3: escrever o código**

Crie `scripts/lib/acessos.py`:

````python
"""Site que entregou arquivo secreto: as linhas do log de acesso viram contagem, tipo, endereço e horário.

O caminho e o nome do site são escritos por quem ataca. Daqui só saem o nome fixo do tipo de arquivo, o site com
forma de domínio, o endereço conferido pelo `ipaddress`, tamanho e horário.
"""
import ipaddress
import posixpath
import re
import tomllib
from pathlib import Path
from typing import NamedTuple
from urllib.parse import unquote

from lib.html_comum import plural
from lib.logins import carimbo, dia

DIAS = 7
MEIO_DIA = 43200
FAIXA = 0.05                 # a página comum muda alguns bytes por pedido
MAXIMO_DE_TAMANHOS = 10
MAXIMO_A_CONFERIR = 10
REGRAS_PRODUZIDAS = {"arquivo_exposto", "arquivo_a_conferir"}
SEM_SITE = "site não identificado"

_REFERENCIAS = Path(__file__).resolve().parents[2] / "references"
TIPOS = tomllib.loads((_REFERENCIAS / "arquivos-secretos.toml").read_text(encoding="utf-8"))["tipo"]
_FORMAS = tuple((tipo["nome"], re.compile(rf"/(?:{tipo['forma']})\Z")) for tipo in TIPOS)
_DOMINIO = re.compile(r"(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z][a-z0-9-]{0,61}[a-z0-9]")
_REDES = tuple(ipaddress.ip_network(linha) for linha in
               (_REFERENCIAS / "redes" / "cloudflare.txt").read_text(encoding="utf-8").splitlines() if linha and not linha.startswith("#"))


class Acesso(NamedTuple):
    quando: float
    site: str | None
    tipo: str | None
    caminho: str             # só para comparar: nunca sai deste módulo
    metodo: str
    status: int
    tamanho: int | None
    quem: str | None


def _site(cru):
    nome = re.sub(r":\d+$", "", cru.strip().lower()).removesuffix(".")
    return nome if _DOMINIO.fullmatch(nome) else None


def _caminho(cru):
    """O arquivo que o servidor abriria: `/.git/./config` e `/x/../.git/config` são o mesmo."""
    caminho = re.sub(r"/{2,}", "/", unquote(cru.split("?", 1)[0], errors="replace")).lower()
    return posixpath.normpath(caminho) + ("/" if caminho.endswith("/") else "")


def _tipo(caminho):
    return next((nome for nome, forma in _FORMAS if forma.search(caminho)), None)


def _ip(texto):
    try:
        return ipaddress.ip_address(texto.strip("[]").partition("%")[0])
    except ValueError:
        return None


def _quem(conexao, informado):
    """O endereço da conexão é o único que o visitante não escreve. O do cabeçalho só vale vindo do Cloudflare."""
    ip = _ip(re.sub(r":\d+$", "", conexao))
    if ip is None:
        return None
    if any(ip in rede for rede in _REDES if rede.version == ip.version):
        visitante = _ip(informado)
        return f"{visitante} (endereço informado pelo Cloudflare)" if visitante else None
    return f"{ip} (endereço da conexão)" if ip.is_global else None


def ler(linhas):
    """[(segundos, texto)] do `line_format` em [Acesso]. Linha sem os sete campos não é a da consulta."""
    acessos = []
    for quando, texto in linhas:
        campos = texto.split("\t", 6)           # o último é um cabeçalho, e quem pede pode pôr um TAB nele
        if len(campos) != 7 or not re.fullmatch(r"\d{3}", campos[3]):
            continue
        site, cru, metodo, status, tamanho, conexao, informado = campos
        caminho = _caminho(cru)
        acessos.append(Acesso(quando, _site(site), _tipo(caminho), caminho, metodo, int(status),
                              int(tamanho) if re.fullmatch(r"\d{1,15}", tamanho) else None, _quem(conexao, informado)))
    return acessos


def perto(a, b):
    return abs(a - b) <= FAIXA * max(a, b)


def _entregas(acessos):
    return [a for a in acessos if a.tipo and a.metodo == "GET" and a.status in (200, 206) and a.tamanho != 0]


def _de_outros_tipos(entrega, entregas):
    """Só dentro de um site conhecido: os sem nome podem ser sites diferentes. Dois outros tipos com quase o mesmo tamanho: o site devolve uma página para tudo. Pedaço (206) não conta,
    porque quem pede escolhe o tamanho."""
    return entrega.site is not None and len({o.tipo for o in entregas if o.site == entrega.site and o.tipo != entrega.tipo and o.status == 200
                and o.tamanho is not None and perto(entrega.tamanho, o.tamanho)}) >= 2


def _comum(entrega, entregas, paginas):
    return (entrega.status == 200 and entrega.tamanho is not None
            and (_de_outros_tipos(entrega, entregas) or any(perto(entrega.tamanho, p) for p in _pagina(entrega, paginas)[0])))


def _pagina(entrega, paginas):
    return paginas.get(entrega.site, ((), 0))


def em_duvida(acessos):
    """[(site, horário da última entrega)] que só a página inicial resolve, do site com mais entregas ao com menos."""
    entregas = _entregas(acessos)
    sites = {}
    for e in entregas:
        if e.site and not _comum(e, entregas, {}):
            sites.setdefault(e.site, []).append(e.quando)
    return [(site, max(horas)) for site, horas in sorted(sites.items(), key=lambda s: (-len(s[1]), s[0]))]


def _forte(entrega, acessos, entregas, paginas):
    """O site distingue o que existe do que não existe, e esta resposta não se parece com nenhuma outra dele."""
    tamanhos, dia_da_pagina = _pagina(entrega, paginas)
    # a página muda quando o site é atualizado: a de um dia não acusa a entrega de outro
    if entrega.status != 200 or entrega.tamanho is None or not tamanhos or abs(entrega.quando - dia_da_pagina) > MEIO_DIA:
        return False
    do_tipo = [a for a in acessos if (a.site, a.tipo) == (entrega.site, entrega.tipo) and a.caminho != entrega.caminho]
    return (any(a.status in (404, 410) for a in do_tipo)
            and not any(a in entregas and a.tamanho is not None and perto(a.tamanho, entrega.tamanho) for a in do_tipo))


def descrever(achado):
    vezes = f', {plural(achado["vezes"], "vez", "vezes")} no que foi lido' if achado["vezes"] else ""
    ultima = max(e["ultima"] for e in achado["entregas"])
    quando = f'em {dia(ultima)}' if ultima == achado["primeira"] else f'a primeira em {dia(achado["primeira"])}, a última em {dia(ultima)}'
    verbo = "parece ter entregado" if achado["regra"] == "arquivo_exposto" else "respondeu com sucesso a pedidos de"
    return f'O site {verbo} {achado["tipo"]} {achado["onde"]}{vezes}: {quando}.'


def guardar_tamanhos(achado, entregas):
    """Um tamanho por resposta diferente, com a última vez. Acima do teto, o aceite por tamanho deixa de valer."""
    ultimas = {}
    for e in entregas:
        ultimas[e["tamanho"]] = max(e["ultima"], ultimas.get(e["tamanho"], ""))
    recentes = sorted(({"tamanho": t, "ultima": u} for t, u in ultimas.items()), key=lambda e: e["ultima"], reverse=True)
    achado["entregas"] = recentes[:MAXIMO_DE_TAMANHOS]
    achado["variavel"] = achado.get("variavel", False) or len(recentes) > MAXIMO_DE_TAMANHOS


def achados(alvo, acessos, paginas):
    """Um por site e tipo de arquivo. `paginas` é {site: (tamanhos da página inicial, meio do dia lido)}."""
    entregas, casos = _entregas(acessos), {}
    for e in entregas:
        if not _comum(e, entregas, paginas):
            casos.setdefault((e.site or SEM_SITE, e.tipo), []).append(e)
    saida = []
    for (site, tipo), lista in sorted(casos.items()):
        lista.sort(key=lambda e: e.quando)
        forte = any(_forte(e, acessos, entregas, paginas) for e in lista)
        quem = list(dict.fromkeys(e.quem for e in lista if e.quem))
        achado = {"regra": "arquivo_exposto" if forte else "arquivo_a_conferir", "severidade": "critical" if forte else "low",
                  "alvo": alvo, "objeto": f"{site} · {tipo}", "site": site, "tipo": tipo, "vezes": len(lista),
                  # o caminho é do atacante e não sai; onde procurar, sim
                  "onde": "na raiz" if any(m.start() == 0 for e in lista for _, f in _FORMAS for m in [f.search(e.caminho)] if m)
                          else "numa subpasta",
                  "primeira": carimbo(lista[0].quando),
                  "quem": (quem[0] + (f" e mais {plural(len(quem) - 1, 'endereço', 'endereços')}" if quem[1:] else ""))
                          if quem else "não dá para saber quem"}
        guardar_tamanhos(achado, [{"tamanho": e.tamanho, "ultima": carimbo(e.quando)} for e in lista])
        achado["aconteceu"] = descrever(achado)
        saida.append(achado)
    return saida


def juntar(novo, antigo):
    """O mesmo caso visto em duas rodadas: vale a evidência forte, a primeira data e todos os tamanhos."""
    novo.update(regra="arquivo_exposto", severidade="critical")
    if antigo["primeira"] < novo["primeira"]:
        novo.update(primeira=antigo["primeira"], quem=antigo["quem"])
    novo["variavel"] = novo["variavel"] or antigo["variavel"]
    guardar_tamanhos(novo, [*novo["entregas"], *antigo["entregas"]])
    novo["aconteceu"] = descrever(novo)


def em_parte(lido):
    return lido["lido"] and bool(lido["desde"] or lido["falta"])
````

Crie `references/arquivos-secretos.toml`:

````toml
# Arquivos que um site nunca deveria entregar. Nada aqui vem do alvos.toml.
#
# `nome` é o que aparece no relatório: o caminho pedido é texto de quem ataca, e não sai da leitura.
# `procura` são os trechos que o Loki filtra, em minúsculas; a leitura aceita também a forma %XX de cada letra.
# `forma` decide de verdade: casa do último `/` indicado até o fim do caminho, já decodificado e em minúsculas.

[[tipo]]
nome = "arquivo .env"
procura = [".env"]
forma = '\.env(?!\.(?:example|sample|dist)\b)(?:\.[\w-]+){0,2}~?'

[[tipo]]
nome = "pasta .git"
procura = [".git/"]
forma = '\.git/(?:config|head|index|logs/.+|objects/.+)'

[[tipo]]
nome = "credencial da AWS"
procura = [".aws/"]
forma = '\.aws/(?:credentials|config)'

[[tipo]]
nome = "chave SSH"
procura = ["id_rsa", "id_ed25519", "id_ecdsa"]
forma = 'id_(?:rsa|ed25519|ecdsa)'

[[tipo]]
nome = "configuração do WordPress"
procura = ["wp-config.php"]
forma = 'wp-config\.php(?:\.(?:bak|old|save|txt)|~)?'

[[tipo]]
nome = "cópia de banco"
procura = ["dump.sql", "backup.sql", "database.sql", "db.sql", "mysql.sql"]
forma = '(?:dump|backup|database|db|mysql)\.sql(?:\.gz|\.zip)?'
````

Crie `references/redes/cloudflare.txt`:

````text
# Redes do Cloudflare, de https://www.cloudflare.com/ips-v4 e /ips-v6, conferidas em 2026-12-31.
173.245.48.0/20
103.21.244.0/22
103.22.200.0/22
103.31.4.0/22
141.101.64.0/18
108.162.192.0/18
190.93.240.0/20
188.114.96.0/20
197.234.240.0/22
198.41.128.0/17
162.158.0.0/15
104.16.0.0/13
104.24.0.0/14
172.64.0.0/13
131.0.72.0/22
2400:cb00::/32
2606:4700::/32
2803:f800::/32
2405:b500::/32
2405:8100::/32
2a06:98c0::/29
2c0f:f248::/32
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_acessos.py`
Esperado: PASSA (`73 passed`)

---

### Task 3: o primeiro erro tranca o Loki

**Arquivos:**
- Alterar: `scripts/lib/adaptadores/logql.py`
- Teste: `tests/test_urls_mais_acessadas.py`

**Depende de:** nada

**Contrato que esta task publica:** `logql.do_loki(contexto) -> (raiz, estado)`, com `estado = {"trancado", "mede", "lido_em"}` guardado em `contexto["logs_da_rodada"]`

Dois testes antigos mudam de propósito: eles garantiam que a leitura seguia depois de um erro, e o spec manda parar.

- [x] **Step 1: escrever o teste que falha**

Aplique em `tests/test_urls_mais_acessadas.py`:

````diff
--- a/tests/test_urls_mais_acessadas.py
+++ b/tests/test_urls_mais_acessadas.py
@@ -239,10 +239,11 @@
     assert [j["amostrada"] for j in janelas["cobertas"]].count(True) == 1
 
 
-def test_janela_que_falhou_nao_conta_como_coberta(loki):
+def test_o_primeiro_erro_para_a_leitura_e_guarda_o_que_leu(loki):
     loki.resposta = lambda i: (500, "") if i == 2 else (200, corpo([linha()]))
     resposta = perguntar()
-    assert len(resposta["janelas"]["cobertas"]) == 23 and resposta["janelas"]["amostra"] is True
+    assert len(loki.chamadas) == 3
+    assert len(resposta["janelas"]["cobertas"]) == 2 and resposta["janelas"]["amostra"] is True
     assert resposta["janelas"]["falhas"] == ["o Loki respondeu 500"]
 
 
@@ -279,7 +280,7 @@
 def test_fonte_morta_nao_gasta_as_24_janelas(loki):
     loki.resposta = lambda i: (None, None)
     perguntar()
-    assert len(loki.chamadas) == 2
+    assert len(loki.chamadas) == 1
 
 
 def test_resposta_grande_demais_e_dita(monkeypatch):
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_urls_mais_acessadas.py`
Esperado: FALHA, porque a leitura das URLs insiste depois do erro (`2 failed, 105 passed`)

- [x] **Step 3: escrever o código**

Aplique em `scripts/lib/adaptadores/logql.py`:

````diff
--- a/scripts/lib/adaptadores/logql.py
+++ b/scripts/lib/adaptadores/logql.py
@@ -24,7 +24,6 @@
 FORMATO = "a resposta do Loki veio em formato inesperado"
 SEM_LOGS_URL = ("o alvo não declara `logs_url` — aponte no alvos.toml o Loki que recebe o log de "
                 "acesso do proxy")
-QUEDAS_SEGUIDAS = 2
 
 
 def horas_da_janela(janela):
@@ -45,6 +44,13 @@
     return urlunsplit((partes.scheme, partes.netloc, caminho, "", ""))
 
 
+def do_loki(contexto):
+    """(raiz, o que a rodada sabe deste Loki). É um só para todos os alvos que apontam para ele: `trancado` guarda o
+    motivo do primeiro erro, e depois dele ninguém mais pergunta nada até o fim da rodada."""
+    raiz = base_de(contexto["logs_url"], catalogo_logs.familias()[0]["rota"])
+    return raiz, contexto.setdefault("logs_da_rodada", {}).setdefault(raiz, {"trancado": None, "mede": None, "lido_em": None})
+
+
 def consulta_de(familia):
     return familia["consulta"].replace("%SELETOR%", familia["seletor"])
 
@@ -101,7 +107,7 @@
     pedido = contexto.get("http_timeout", contexto["timeout"])
     permitidos = [http_get.destino(raiz)]
     cobertas, linhas, falhas = [], [], set()
-    quedas = 0
+    loki = do_loki(contexto)[1]
     for indice in range(horas_da_janela(contexto.get("janela"))):
         if prazo is not None and prazo.esgotado():
             falhas.add(prazo.motivo())
@@ -110,12 +116,12 @@
         timeout = pedido if prazo is None else prazo.timeout(pedido)
         textos, motivo = _ler_janela(_url(raiz, consulta, desde, ate), permitidos, timeout)
         if textos is None:
+            if motivo == NAO_RESPONDEU and timeout < int(pedido):
+                motivo = prazo.motivo()        # quem cortou foi o nosso prazo, e não o Loki
+            else:
+                loki["trancado"] = motivo      # insistir num Loki com problema é o que o derruba
             falhas.add(motivo)
-            quedas = quedas + 1 if motivo == NAO_RESPONDEU else 0
-            if quedas >= QUEDAS_SEGUIDAS:
-                break
-            continue
-        quedas = 0
+            break
         linhas += textos
         cobertas.append({"inicio": _iso(desde), "fim": _iso(ate), "linhas": len(textos),
                          "amostrada": len(textos) >= LIMITE})
@@ -126,6 +132,8 @@
     fim = momento(contexto.get("at"))
     if fim is None:
         return _sem_dados("a rodada não tem um instante válido para ancorar as janelas")
+    if motivo := do_loki(contexto)[1]["trancado"]:
+        return _sem_dados(motivo)
     cobertas, linhas, falhas = _ler_janelas(f"{base}{familia['rota']}", consulta_de(familia), fim, contexto)
     if not cobertas:
         return _sem_dados(falhas[0] if falhas else "nenhuma janela foi lida")
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_urls_mais_acessadas.py`
Esperado: PASSA (`107 passed`)

---

### Task 4: ler os pedidos de arquivo secreto sem derrubar o Loki

**Arquivos:**
- Criar: `scripts/lib/leitura_acessos.py`
- Teste: `tests/test_leitura_acessos.py`

**Depende de:** Tasks 2 e 3

**Contrato que esta task publica:** `leitura_acessos.conferir_memoria(contexto)`; `leitura_acessos.ler(alvo, contexto) -> (fatos, achados)`, com `fatos` igual a `{"lido": True, "pedidos", "piso", "desde", "falta"}`, `{"lido": False, "motivo"}` ou `{"lido": False, "motivo": None, "junto_com"}`

- [x] **Step 1: escrever o teste que falha**

Crie `tests/test_leitura_acessos.py`:

````python
# tests/test_leitura_acessos.py
"""A leitura do Loki: o que ela pergunta, quando para e o que diz que não leu."""
import json
import re

import pytest

from apoio_loki import AT, DIA, FIM, MB, URL, Loki, acesso
from lib import http_get, leitura_acessos
from lib.adaptadores import logql
from lib.orcamento import Prazo

VAZOU = [acesso("/.env", tamanho=700), acesso("/api/.env", 404, 19)]


@pytest.fixture
def ler(monkeypatch):
    def rodada(loki, alvos=("cluster",), urls=False, **extra):
        monkeypatch.setattr(http_get, "get_com_status", loki)
        contexto = {"at": AT, "timeout": 20, "http_timeout": 8, "logs_url": URL, "logs_da_rodada": {}, "janela": "24h", **extra}
        rodada.contexto = contexto
        if contexto["logs_url"]:
            leitura_acessos.conferir_memoria(contexto)
        if urls:
            rodada.urls = logql.perguntar(logql.PERGUNTA, {}, dict(contexto, cache={}))
        return [leitura_acessos.ler(alvo, contexto) for alvo in alvos]
    return rodada


def test_vazamento_do_loki_ao_achado(ler):
    loki = Loki(VAZOU)

    [(fatos, achados)] = ler(loki)

    assert fatos == {"lido": True, "pedidos": 2, "piso": False, "desde": None, "falta": []}
    assert [(a["regra"], a["objeto"], a["alvo"]) for a in achados] == [("arquivo_exposto", "loja.exemplo.test · arquivo .env", "cluster")]
    assert len(loki.consultas) == 10                                   # prova, começo, 7 dias e 1 página inicial


@pytest.mark.parametrize("caminho", ["/.e%6ev", "/%2Eenv", "/.ENV", "//.env?x", "/a/b/.env.production", "/.git/config", "/.aws/credentials",
                                     "/.ssh/id_rsa", "/wp-config.php.bak", "/dump.sql.gz"])
def test_o_filtro_acha_o_pedido_escrito_de_outro_jeito(ler, caminho):
    assert ler(Loki([acesso(caminho, tamanho=700)]))[0][0]["pedidos"] == 1


def test_o_filtro_olha_so_o_caminho(ler):
    outras = [acesso("/produtos", **{"request_Referer": "https://loja.exemplo.test/.env"}), acesso("/busca?q=/.env"),
              (FIM - 5, r'level=info caller=metrics.go query="{job=\"traefik\"} |= `\"RequestPath\":\"/.env`"'),
              (FIM - 5, 'caller=x "RequestPath":"/.env" sem json')]

    assert ler(Loki(outras))[0][0]["pedidos"] == 0


def test_nenhuma_consulta_pede_cabecalho_com_segredo_e_todas_reescrevem_a_linha(ler):
    loki = Loki(VAZOU)

    ler(loki)

    assert all("line_format" in q and not re.search("cookie|authorization", q, re.I) for q in loki.consultas)


@pytest.mark.parametrize("falha, motivo", [
    ((500, ""), "o Loki respondeu 500"), ((429, ""), "o Loki respondeu 429"), ((None, None), "não respondeu"),
    (http_get.RespostaGrandeDemais(1), "grande demais"), ((200, '{"data": {"resu'), "formato inesperado"),
])
@pytest.mark.parametrize("pedido", [1, 2, 3, 5])
def test_depois_do_primeiro_erro_ninguem_mais_pergunta_nada(ler, falha, motivo, pedido):
    loki = Loki(VAZOU, falha=lambda n: falha if n >= pedido else None)

    primeiro, segundo = ler(loki, alvos=("a", "b"))

    assert len(loki.consultas) == pedido
    texto = primeiro[0]["motivo"] if pedido <= 3 else primeiro[0]["falta"][0]
    assert motivo in texto and segundo[0]["junto_com"] == "a"


def test_erro_nas_urls_mais_acessadas_tranca_esta_leitura(ler):
    loki = Loki(falha=lambda n: (500, "") if n == 3 else None)

    [(fatos, _)] = ler(loki, urls=True)

    assert len(loki.consultas) == 3 and fatos == {"lido": False, "motivo": "o Loki respondeu 500"}
    assert len(ler.urls["janelas"]["cobertas"]) == 2


def test_memoria_alta_para_a_leitura_e_o_relatorio_diz_desde_quando(ler):
    # início, prova, começo e dois dias com folga; antes do terceiro, passou de 70% de 512 MB
    loki = Loki(VAZOU, memoria=[90 * MB, 100 * MB, 120 * MB, 200 * MB, 350 * MB, 400 * MB])

    [(fatos, achados)] = ler(loki)

    assert (len(loki.consultas), loki.medidas) == (4, 6)
    assert fatos["desde"] == "2026-12-29T10:00:00Z" and "400 MB" in fatos["falta"][0]
    assert achados[0]["regra"] == "arquivo_a_conferir"                  # sem a página inicial, não há certeza


def test_loki_que_ja_comeca_alto_nao_recebe_consulta_nenhuma(ler):
    """Duas auditorias seguidas: a segunda encontra o Loki ainda cheio. Vale também para as URLs."""
    loki = Loki(VAZOU, memoria=[360 * MB])

    [(fatos, _)] = ler(loki, urls=True)

    assert loki.consultas == [] and "360 MB" in fatos["motivo"] and "logs_memoria_mb" in fatos["motivo"]


def test_o_limite_declarado_vale_no_lugar_do_padrao(ler):
    assert ler(Loki(memoria=[1400 * MB]), logs_memoria_mb=2048)[0][0]["lido"] is True
    assert ler(Loki(memoria=[1500 * MB]), logs_memoria_mb=2048)[0][0]["lido"] is False


def test_o_segundo_alvo_nao_le_as_urls_de_um_loki_cheio(ler):
    loki = Loki(VAZOU, memoria=[90 * MB] * 4 + [400 * MB])
    ler(loki)
    antes = len(loki.consultas)

    logql.perguntar(logql.PERGUNTA, {}, dict(ler.contexto, cache={}))

    assert len(loki.consultas) == antes


def test_loki_trancado_nao_e_nem_medido(ler):
    loki = Loki(memoria=None, falha=lambda n: (500, ""))
    ler(loki)
    antes = loki.medidas

    leitura_acessos.conferir_memoria(ler.contexto)

    assert loki.medidas == antes


@pytest.mark.parametrize("sobra, trancado", [(5, None), (100, logql.NAO_RESPONDEU)], ids=["nosso-prazo", "o-loki"])
def test_so_a_demora_do_loki_tranca(monkeypatch, sobra, trancado):
    monkeypatch.setattr(http_get, "get_com_status", Loki(falha=lambda n: (None, None)))
    contexto = {"at": AT, "timeout": 20, "http_timeout": 8, "logs_url": URL, "prazo": Prazo(sobra + 0.5, agora=lambda: 0)}

    logql.perguntar(logql.PERGUNTA, {}, contexto)

    assert logql.do_loki(contexto)[1]["trancado"] == trancado


def test_o_corte_do_nosso_prazo_nesta_leitura_nao_culpa_o_loki(ler, monkeypatch):
    monkeypatch.setattr(leitura_acessos, "ORCAMENTO", 30)

    [(fatos, _)] = ler(Loki(falha=lambda n: (None, None)))

    assert fatos["motivo"] == "o tempo da leitura acabou"


def test_loki_que_nao_informa_a_memoria_e_lido_por_dois_dias(ler):
    [(fatos, _)] = ler(Loki(memoria=None))

    assert fatos["desde"] == "2026-12-29T10:00:00Z" and "não informa quanta memória usa" in fatos["falta"][0]


@pytest.mark.parametrize("linhas", [
    [], [acesso("/.env", 404, 19)], [acesso(tamanho=None)], [acesso(quando=FIM - 3 * DIA)],
], ids=["vazio", "so-erros", "sem-tamanho", "parou-ha-3-dias"])
def test_sem_a_prova_nada_e_dito_sobre_os_sites(ler, linhas):
    loki = Loki()
    loki.linhas = linhas

    [(fatos, achados)] = ler(loki)

    assert fatos["lido"] is False and "não há acesso com sucesso" in fatos["motivo"] and achados == []


def test_loki_que_perdeu_o_historico_diz_desde_quando(ler):
    loki = Loki()
    loki.linhas = [acesso(quando=FIM - 60), acesso(quando=FIM - 2 * DIA)]

    assert ler(loki)[0][0]["desde"] == "2026-12-29T10:00:00Z"


def test_dia_cheio_busca_as_entregas_a_parte(ler):
    barulho = [acesso(f"/{n}/.env", 404, 19, quando=FIM - 10) for n in range(1000)]
    loki = Loki([*barulho, acesso("/.env", tamanho=700, quando=FIM - 9000)])

    [(fatos, achados)] = ler(loki)

    assert (fatos["pedidos"], fatos["piso"], fatos["falta"]) == (1001, True, [])
    assert achados[0]["regra"] == "arquivo_exposto"


def test_entregas_demais_num_dia_e_leitura_em_parte(ler):
    [(fatos, _)] = ler(Loki([acesso(f"/{n}/.env", tamanho=700, quando=FIM - 10) for n in range(1001)]))

    assert "pedidos demais num dia" in fatos["falta"][0]


def test_no_pior_caso_sao_vinte_consultas(ler):
    cheio = [acesso(f"/{n}/.env", tamanho=700 + n % 7, site=f"s{n % 6}.test", quando=FIM - d * DIA - 9)
             for d in range(7) for n in range(1000)]
    loki = Loki(cheio)

    ler(loki)

    assert len(loki.consultas) == 20


def test_dois_alvos_no_mesmo_loki_leem_uma_vez(ler):
    loki = Loki(VAZOU)

    (_, achados), (fatos, repetidos) = ler(loki, alvos=("a", "b"))

    assert len(achados) == 1 and repetidos == []
    assert fatos == {"lido": False, "motivo": None, "junto_com": "a"} and len(loki.consultas) == 10


def test_sem_logs_url_nao_ha_rede(ler):
    loki = Loki()

    [(fatos, _)] = ler(loki, logs_url=None)

    assert "logs_url" in fatos["motivo"] and (loki.consultas, loki.medidas) == ([], 0)


def test_o_tempo_acabou(ler, monkeypatch):
    monkeypatch.setattr(leitura_acessos, "ORCAMENTO", 0)
    loki = Loki()

    assert ler(loki)[0][0]["motivo"] == "o tempo da leitura acabou" and loki.consultas == []


@pytest.mark.parametrize("corpo", ["<html>marcador", '{"data": {"result": [{"values": [["x", "marcador"]]}]}}', "[]"])
def test_resposta_estranha_vira_motivo_sem_texto_do_log(ler, corpo):
    [(fatos, _)] = ler(Loki(falha=lambda n: (200, corpo)))

    assert fatos["lido"] is False and "marcador" not in json.dumps(fatos)


def test_nada_do_que_o_atacante_escreveu_sai(ler):
    sujo = [acesso("/marcador/.env?marcador", tamanho=700, site="marcador", informado="marcador", metodo="GET"),
            acesso("/marcador/.git/config", tamanho=900)]

    assert "marcador" not in json.dumps(ler(Loki(sujo)), ensure_ascii=False)
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_leitura_acessos.py`
Esperado: FALHA, porque `lib.leitura_acessos` não existe (`1 error`)

- [x] **Step 3: escrever o código**

Crie `scripts/lib/leitura_acessos.py`:

````python
"""Lê do Loki os pedidos de arquivo secreto, sem derrubá-lo.

Um pedido por vez, do dia mais novo para o mais antigo. O primeiro erro tranca o Loki até o fim da rodada, e a
memória dele é medida antes de cada consulta: cada dia lido fica nela por um tempo, e ler sete de uma vez já
derrubou um Loki de 512 MB. Passou de 70% do limite, tranca também.
"""
import json
import re
from urllib.parse import quote, urlencode

from lib import acessos, catalogo_logs, http_get
from lib.adaptadores.logql import FORMATO, NAO_RESPONDEU, do_loki
from lib.adaptadores.promql import momento
from lib.logins import carimbo
from lib.orcamento import Prazo

DIA = 86400
LIMITE = 1000
ORCAMENTO = 150
TIMEOUT = 40                 # um dia de log levou até 15 s num Loki pequeno
MAX_BYTES = 8 * 1024 * 1024
MAXIMO_DE_SITES = 4
MEMORIA_PADRAO_MB = 512       # sem `logs_memoria_mb` no alvo, supõe um Loki pequeno
DIAS_SEM_MEDIR = 2
TEMPO_ACABOU = "o tempo da leitura acabou"
SEM_LOGS_URL = "o cluster não declara `logs_url` no alvos.toml: aponte o Loki que recebe o log de acesso do Traefik"
MEMORIA = re.compile(r"^process_resident_memory_bytes (\d[\d.]*(?:e\+?\d{1,2})?)$", re.MULTILINE)


def _codificado(texto):
    """Cada letra aceita também a forma `%XX`: `/.e%6ev` entrega o mesmo arquivo."""
    return "".join(f"(?:{re.escape(letra)}|%{ord(letra):02x})" for letra in texto)


ACESSO = '|= `"RequestPath":"`'
SECRETO = ('|~ `(?i)"RequestPath":"[^"?]*' + _codificado("/")
           + "(?:" + "|".join(_codificado(trecho) for tipo in acessos.TIPOS for trecho in tipo["procura"]) + ")`")
ENTREGUE = '|~ `"DownstreamStatus":20[06][,}]`'
CAMPOS = ('| json h="RequestHost", p="RequestPath", m="RequestMethod", s="DownstreamStatus", z="DownstreamContentSize", '
          'a="ClientAddr", c="[\\"request_Cf-Connecting-Ip\\"]" | __error__="" | '
          'line_format "{{.h}}\\t{{.p}}\\t{{.m}}\\t{{.s}}\\t{{.z}}\\t{{.a}}\\t{{.c}}"')
PROVA = '|= `"RequestMethod":"GET"` |= `"DownstreamStatus":200`'


class Parou(Exception):
    """A leitura termina aqui. O texto é nosso, nunca do log."""


def memoria(raiz, timeout):
    """Bytes em uso, ou None se o Loki não informa."""
    status, corpo = http_get.get_com_status(f"{raiz}/metrics", [http_get.destino(raiz)], timeout=timeout)
    m = MEMORIA.search(corpo or "") if status == 200 else None
    # nan-ok: a expressão só casa número escrito com dígitos
    return float(m[1]) if m else None


def conferir_memoria(contexto):
    """Tranca o Loki que está perto do limite. Roda antes de cada consulta daqui, e uma vez antes das URLs mais acessadas.
    `mede` é None até a primeira medida; False é o Loki que não informa."""
    raiz, estado = do_loki(contexto)
    if estado["trancado"] or estado["mede"] is False:
        return
    agora = memoria(raiz, contexto.get("http_timeout", contexto["timeout"]))
    if agora is None and estado["mede"]:
        estado["trancado"] = "o Loki parou de informar a memória"
    estado["mede"] = agora is not None
    limite = (contexto.get("logs_memoria_mb") or MEMORIA_PADRAO_MB) * 1024 ** 2
    if agora is not None and agora > 0.7 * limite:
        estado["trancado"] = (f"o Loki já usava {agora / 1024 ** 2:.0f} MB de memória, e ler mais poderia derrubá-lo; se o limite "
                              f"dele não é {limite / 1024 ** 2:.0f} MB, declare `logs_memoria_mb` no alvos.toml")


def _linhas(corpo):
    """[(segundos, texto)], ou None se não é a resposta esperada. Só `values`: o rótulo `stream` traz o caminho cru, e nem é tocado."""
    try:
        dados = json.loads(corpo)["data"]
        return [(int(quando) / 10 ** 9, texto) for s in dados["result"] for quando, texto in s["values"]
                if isinstance(texto, str)]
    except (ValueError, TypeError, KeyError):
        return None


class _Loki:
    def __init__(self, contexto, prazo):
        self.familia = catalogo_logs.familias()[0]
        self.raiz, self.estado = do_loki(contexto)
        self.prazo, self.contexto = prazo, contexto

    def consultar(self, filtro, inicio, fim, limite, direcao="backward"):
        conferir_memoria(self.contexto)
        if self.estado["trancado"]:
            raise Parou(self.estado["trancado"])
        if self.prazo.restante() < 1:
            raise Parou(TEMPO_ACABOU)
        timeout = self.prazo.timeout(TIMEOUT)
        url = f'{self.raiz}{self.familia["rota"]}?' + urlencode(
            {"query": f'{self.familia["seletor"]} {filtro} {CAMPOS}', "start": int(inicio) * 10 ** 9,
             "end": int(fim) * 10 ** 9, "limit": limite, "direction": direcao}, quote_via=quote)
        try:
            status, corpo = http_get.get_com_status(url, [http_get.destino(self.raiz)],
                                                    timeout=timeout, maximo=MAX_BYTES)
        except http_get.RespostaGrandeDemais:
            self._trancar("a resposta do Loki veio grande demais")
        if status is None and timeout < TIMEOUT:
            raise Parou(TEMPO_ACABOU)          # quem cortou foi o nosso prazo, e não o Loki
        if status != 200:
            self._trancar(NAO_RESPONDEU if status is None else f"o Loki respondeu {status}")
        linhas = _linhas(corpo)
        return self._trancar(FORMATO) if linhas is None else linhas

    def _trancar(self, motivo):
        self.estado["trancado"] = motivo
        raise Parou(motivo)


def _dias(loki, fim):
    """(acessos, quantos dias inteiros, motivos do que faltou, se a contagem é um piso)."""
    lidos, inteiros, falta, piso = [], 0, [], False
    dias = acessos.DIAS if loki.estado["mede"] else DIAS_SEM_MEDIR
    try:
        for n in range(dias):
            periodo = fim - (n + 1) * DIA, fim - n * DIA
            linhas = loki.consultar(f"{ACESSO} {SECRETO}", *periodo, LIMITE)
            if len(linhas) >= LIMITE:
                piso = True
                entregues = loki.consultar(f"{ACESSO} {SECRETO} {ENTREGUE}", *periodo, LIMITE)
                if len(entregues) >= LIMITE:
                    falta.append("houve pedidos demais num dia, e só os mais novos foram lidos")
                linhas = list({*linhas, *entregues})
            lidos += acessos.ler(linhas)
            inteiros += 1
    except Parou as motivo:
        falta.append(str(motivo))
    if dias < acessos.DIAS and inteiros == dias:
        falta.append(f"o Loki não informa quanta memória usa, e a leitura ficou em {dias} dias para não derrubá-lo")
    return lidos, inteiros, falta, piso


def _paginas(loki, duvidas):
    """{site: (tamanhos da página inicial, horário)}, no dia da última entrega. Sem ela, o caso fica "a conferir"."""
    paginas = {}
    try:
        for site, quando in duvidas[:MAXIMO_DE_SITES]:
            linhas = loki.consultar(f'|= `"RequestPath":"/"` |= `"RequestHost":"{site}"` {PROVA}',
                                    quando - acessos.MEIO_DIA, quando + acessos.MEIO_DIA, 50)
            paginas[site] = {a.tamanho for a in acessos.ler(linhas) if a.tamanho}, quando
    except Parou:
        pass
    return paginas


def _ler(alvo, contexto):
    fim = momento(contexto["at"])
    loki = _Loki(contexto, Prazo(ORCAMENTO))
    if loki.estado["lido_em"]:
        return {"lido": False, "motivo": None, "junto_com": loki.estado["lido_em"]}, []
    loki.estado["lido_em"] = alvo
    prova = acessos.ler(loki.consultar(f"{ACESSO} {PROVA}", fim - DIA, fim, 1))
    if not prova or prova[0].tamanho is None:
        raise Parou("não há acesso com sucesso e tamanho nas últimas 24 horas do log: o Traefik pode guardar só erros, "
                    "omitir o tamanho ou ter parado de enviar")
    inicio = fim - acessos.DIAS * DIA
    [(primeira, _), *_] = loki.consultar(ACESSO, inicio, fim, 1, "forward") or [(fim, "")]
    lidos, inteiros, falta, piso = _dias(loki, fim)
    if not inteiros:
        raise Parou(falta[0])
    desde = max(primeira if primeira > inicio + DIA else inicio, fim - inteiros * DIA)
    encontrados = acessos.achados(alvo, lidos, _paginas(loki, acessos.em_duvida(lidos)))
    return ({"lido": True, "pedidos": sum(a.tipo is not None for a in lidos), "piso": piso,
             "desde": carimbo(desde) if desde > inicio else None, "falta": falta}, encontrados)


def ler(alvo, contexto):
    """(fatos, achados). Falha vira motivo, sem texto do log e sem derrubar a coleta."""
    if not contexto.get("logs_url"):
        return {"lido": False, "motivo": SEM_LOGS_URL}, []
    try:
        return _ler(alvo, contexto)
    except Parou as motivo:
        return {"lido": False, "motivo": str(motivo)}, []
    except Exception as erro:                      # noqa: BLE001 — a mensagem poderia citar a linha
        return {"lido": False, "motivo": f"erro interno: {type(erro).__name__}"}, []
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_leitura_acessos.py`
Esperado: PASSA (`58 passed`)

---

### Task 5: as duas regras e as fichas de como resolver

**Arquivos:**
- Alterar: `scripts/lib/regras.py`
- Alterar: `scripts/lib/rule_meta.py`
- Alterar: `scripts/lib/urgencia.py`
- Criar: `references/remediacao/arquivo_exposto.md`
- Criar: `references/remediacao/arquivo_a_conferir.md`
- Teste: `tests/test_regras.py`

**Depende de:** Task 2

**Contrato que esta task publica:** `regras.REGRAS_DE_INVASAO` e `regras.REGRAS_DE_ARQUIVO`; `arquivo_exposto` (crítica, sempre "agora") e `arquivo_a_conferir` (baixa, nunca "agora"), na parte `invasao`

- [x] **Step 1: escrever o teste que falha**

Aplique em `tests/test_regras.py`:

````diff
--- a/tests/test_regras.py
+++ b/tests/test_regras.py
@@ -2,7 +2,7 @@
 import json
 
 import collect
-from lib import capacidade, limites_produto, logins, perguntas, rules
+from lib import acessos, capacidade, limites_produto, logins, perguntas, rules
 from lib.coletores import host as coletor_host
 from lib.coletores import http as coletor_http
 from lib.regras import REGRAS, esperada, exigem_remediacao, severidade
@@ -31,7 +31,7 @@
     produzidas = (rules.REGRAS_PRODUZIDAS | coletor_http.REGRAS_PRODUZIDAS
                   | perguntas.REGRAS_PRODUZIDAS | capacidade.REGRAS_PRODUZIDAS
                   | coletor_host.REGRAS_PRODUZIDAS | limites_produto.REGRAS_PRODUZIDAS
-                  | logins.REGRAS_PRODUZIDAS)
+                  | logins.REGRAS_PRODUZIDAS | acessos.REGRAS_PRODUZIDAS)
     assert set(REGRAS) == produzidas, sorted(set(REGRAS) ^ produzidas)
 
 
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_regras.py`
Esperado: FALHA, porque `lib.acessos` produz regras que o registro não tem (`1 failed, 8 passed`)

- [x] **Step 3: escrever o código**

Aplique em `scripts/lib/regras.py`:

````diff
--- a/scripts/lib/regras.py
+++ b/scripts/lib/regras.py
@@ -57,13 +57,21 @@
     # --- quem tentou entrar por SSH (lib/logins.py)
     "entrada_suspeita":         {"severidade_padrao": "critical", "origem": "logins", "esperada": False},
     "senha_sob_ataque":         {"severidade_padrao": "medium",  "origem": "logins", "esperada": False},
+    # --- site que entregou arquivo secreto (lib/acessos.py)
+    "arquivo_exposto":          {"severidade_padrao": "critical", "origem": "acessos", "esperada": False},
+    "arquivo_a_conferir":       {"severidade_padrao": "low",     "origem": "acessos", "esperada": False},
 }
 
+# Fica aberta até o dono responder, limita a nota a 59 e deixa o alvo vermelho.
+REGRAS_DE_INVASAO = ("entrada_suspeita", "arquivo_exposto")
+# Para o aceite, as duas são o mesmo caso: a evidência pode ficar mais forte de uma rodada para a outra.
+REGRAS_DE_ARQUIVO = ("arquivo_exposto", "arquivo_a_conferir")
+
 
 # Em que parte do relatório o problema é explicado. Lista fechada, sem padrão: regra nova sem parte
 # quebra o teste, em vez de cair calada num assunto qualquer.
 PARTE_DA_REGRA = {regra: parte for parte, regras in {
-    "invasao": ("entrada_suspeita", "senha_sob_ataque"),
+    "invasao": ("entrada_suspeita", "senha_sob_ataque", *REGRAS_DE_ARQUIVO),
     "seguranca": ("SEC_PRIVILEGED", "SEC_DOCKER_SOCK", "SEC_DOCKER_SOCK_EXPECTED", "SEC_PORT_EXPOSED",
                   "SEC_IMAGE_UNPINNED", "SEC_USER_ROOT", "SEC_BIND_ALL_INTERFACES"),
     "dados": ("fila_sem_consumidor", "backup_atrasado", "conexoes_no_limite"),
````

Aplique em `scripts/lib/rule_meta.py`:

````diff
--- a/scripts/lib/rule_meta.py
+++ b/scripts/lib/rule_meta.py
@@ -55,6 +55,16 @@
         "what": "Houve tentativas de entrar por SSH, e o servidor aceita entrada só com senha.",
         "why": "Com tempo, quem tenta pode acertar uma senha fraca e entrar.",
     },
+    "arquivo_exposto": {
+        "label": "Site entregou arquivo secreto",
+        "what": "O site respondeu com um arquivo que guarda senha, chave ou código a quem pediu pela internet.",
+        "why": "Quem recebeu o arquivo pode usar as senhas e chaves que estão nele.",
+    },
+    "arquivo_a_conferir": {
+        "label": "Confira se o site entregou arquivo secreto",
+        "what": "O site respondeu com sucesso a um pedido de arquivo secreto, e o log não prova se era o arquivo.",
+        "why": "Pode ser só uma página comum. Se for o arquivo, as senhas e chaves dele vazaram.",
+    },
     "backup_atrasado": {
         "label": "Backup do banco atrasado",
         "what": "O backup mais novo da pasta declarada é mais velho que o limite do banco.",
````

Aplique em `scripts/lib/urgencia.py`:

````diff
--- a/scripts/lib/urgencia.py
+++ b/scripts/lib/urgencia.py
@@ -3,15 +3,17 @@
 Quem diz é a IA, que conhece a rodada; calada, vale a gravidade. Não mexe na nota nem na gravidade.
 """
 from lib.capa import _problemas_prioritarios
-from lib.regras import PARTE_DA_REGRA
+from lib.regras import PARTE_DA_REGRA, REGRAS_DE_INVASAO
 
 URGENCIAS = ("agora", "semana", "depois")
 DO_IMPACTO = {"crítico": "agora", "critico": "agora", "alto": "agora", "baixo": "depois"}
 
 
 def urgencia(item):
-    if item.get("regra") == "entrada_suspeita":
+    if item.get("regra") in REGRAS_DE_INVASAO:
         return "agora"                # a IA não rebaixa uma possível invasão
+    if item.get("regra") == "arquivo_a_conferir":
+        return "semana"               # nem transforma uma dúvida em urgência
     return item.get("urgencia") or DO_IMPACTO.get(str(item.get("impacto") or "").strip().lower(), "semana")
 
 
````

Crie `references/remediacao/arquivo_exposto.md`:

````markdown
---
regra: arquivo_exposto
titulo: Site entregou arquivo secreto
severidade_padrao: critical
---

## Por que importa

Esses arquivos guardam senhas de banco, chaves de serviços ou o código do site. Quem recebeu pode usar tudo
o que estava escrito nele, mesmo depois que o arquivo sair do ar.

## Como resolver

1. Troque primeiro as senhas e chaves que estavam no arquivo: banco, e-mail, pagamento, armazenamento. Bloquear o
   endereço não desfaz o que já foi copiado.
2. Bloqueie o endereço no site ou no proxy, para responder "não encontrado".
3. Tire o arquivo da pasta pública. No caso de `.git`, publique só o resultado do build, e não a pasta do código.
4. Procure uso estranho das contas e serviços daquele arquivo desde a primeira data acima.
5. Conte à skill que já tratou: ela registra o horário e só volta a avisar se o site entregar de novo.

## Como confirmar

Abra o endereço do arquivo no site, numa janela anônima. O esperado é "não encontrado". O aviso continua nas
próximas auditorias até você dizer que já tratou ou que foi alarme falso.

## Quando NÃO fazer

Não apague o arquivo sem antes anotar quais senhas e chaves estavam nele: é essa lista que diz o que trocar.
````

Crie `references/remediacao/arquivo_a_conferir.md`:

````markdown
---
regra: arquivo_a_conferir
titulo: Confira se o site entregou arquivo secreto
severidade_padrao: low
---

## Por que importa

O site respondeu com sucesso, mas o log não mostra o conteúdo. Muitos sites devolvem uma página comum para
qualquer endereço. Se for o arquivo de verdade, as senhas e chaves dele vazaram.

## Como resolver

1. Abra o endereço do arquivo no site, numa janela anônima, e veja o que aparece.
2. Se for uma página comum, conte à skill que foi alarme falso: ela para de avisar enquanto a resposta for do mesmo
   tamanho.
3. Se for o arquivo, troque as senhas e chaves que estão nele, bloqueie o endereço e tire o arquivo da pasta pública.

## Como confirmar

O endereço responde "não encontrado" ou mostra só uma página comum do site.

## Quando NÃO fazer

Não marque como alarme falso sem ter aberto o endereço.
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_regras.py`
Esperado: PASSA (`9 passed`)

---

### Task 6: a nota no máximo 59, com a causa na capa

**Arquivos:**
- Alterar: `scripts/lib/nota.py`
- Alterar: `scripts/lib/capa.py`
- Teste: `tests/test_nota_geral.py`

**Depende de:** Task 5

**Contrato que esta task publica:** `nota_geral(...)["limites"]["arquivos"]`

- [x] **Step 1: escrever o teste que falha**

Aplique em `tests/test_nota_geral.py`:

````diff
--- a/tests/test_nota_geral.py
+++ b/tests/test_nota_geral.py
@@ -165,7 +165,7 @@
     achados = [{"regra": "SEC_Z", "severidade": "high"}, {"regra": "SEC_A", "severidade": "critical"},
                {"regra": "SEC_A", "severidade": "high"}, {"regra": "SEC_M", "severidade": "medium"}]
     r = nota_geral([alvo(servicos, d, achados)], [])
-    assert r["limites"] == {"fora": 1, "parciais": 1, "nos_fora": 1, "invasoes": 0, "altos": 3, "regras_altas": ["SEC_A", "SEC_Z"]}
+    assert r["limites"] == {"fora": 1, "parciais": 1, "nos_fora": 1, "invasoes": 0, "arquivos": 0, "altos": 3, "regras_altas": ["SEC_A", "SEC_Z"]}
 
 
 def test_pesos_exatos_70_20_10():
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_nota_geral.py`
Esperado: FALHA, porque `limites` não tem `arquivos` (`1 failed, 26 passed`)

- [x] **Step 3: escrever o código**

Aplique em `scripts/lib/nota.py`:

````diff
--- a/scripts/lib/nota.py
+++ b/scripts/lib/nota.py
@@ -11,6 +11,8 @@
 
 import math
 
+from lib.regras import REGRAS_DE_INVASAO
+
 
 def _num(v):
     """Pontuacao chega de JSON: numero fora da escala, None ou texto nao derrubam a capa.
@@ -110,14 +112,15 @@
     altos = [x for x in achados if x.get("severidade") in ("high", "critical")]
     nos_fora = sum(((a.get("dimensoes") or {}).get("operacao") or {}).get("nodes_down", 0) for a in medidos)
     # de todos os alvos: a invasão em aberto conta mesmo no servidor que ficou fora desta rodada
-    invasoes = sum(x.get("regra") == "entrada_suspeita" for a in alvos for x in a.get("achados") or [])
+    invasoes, arquivos = (sum(x.get("regra") == regra for a in alvos for x in a.get("achados") or [])
+                          for regra in REGRAS_DE_INVASAO)
     limites = {"fora": sum(c["fora"] for c in contas), "parciais": sum(c["parcial"] for c in contas),
-               "nos_fora": nos_fora, "invasoes": invasoes, "altos": len(altos),
+               "nos_fora": nos_fora, "invasoes": invasoes, "arquivos": arquivos, "altos": len(altos),
                "regras_altas": sorted({str(x.get("regra")) for x in altos})}
     teto = 100
     if altos or limites["parciais"]:
         teto = 79
-    if nos_fora or limites["fora"] or invasoes:
+    if nos_fora or limites["fora"] or invasoes or arquivos:
         teto = 59
     valor = min(valor, teto)
     parcial = (len(medidas) < len(PESOS) or any(not c["base"] for c in contas)
````

Aplique em `scripts/lib/capa.py`:

````diff
--- a/scripts/lib/capa.py
+++ b/scripts/lib/capa.py
@@ -149,6 +149,7 @@
             limites.get("fora") and plural(limites["fora"], "serviço fora do ar", "serviços fora do ar")
             + _citados(nomes["fora"]),
             limites.get("invasoes") and plural(limites["invasoes"], "possível invasão em aberto", "possíveis invasões em aberto"),
+            limites.get("arquivos") and plural(limites["arquivos"], "arquivo secreto entregue por site", "arquivos secretos entregues por sites"),
             limites.get("nos_fora") and plural(limites["nos_fora"], "nó fora do ar", "nós fora do ar")) if c]
     regras = [_nome_da_regra(r) for r in limites.get("regras_altas") or []]
     return [c for c in (
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_nota_geral.py`
Esperado: PASSA (`27 passed`)

---

### Task 7: na coleta: aberto até o dono responder

**Arquivos:**
- Alterar: `scripts/collect.py`
- Alterar: `scripts/lib/historico.py`
- Alterar: `scripts/lib/aceites.py`
- Alterar: `scripts/lib/config.py`
- Alterar: `scripts/lib/alvos.py`
- Alterar: `scripts/configurar.py`
- Teste: `tests/test_arquivo_em_aberto.py`

**Depende de:** Tasks 4 e 5

**Contrato que esta task publica:** `fatos.acessos` no alvo docker; `opcoes.dias_de_acessos`; `aceites.conferir_arquivo(aceite)`; `configurar.py aceitar --tratado-em` e `--tamanhos`; `logs_memoria_mb` no alvo docker

A leitura das URLs roda antes desta. A memória do Loki é conferida antes das duas.

- [x] **Step 1: escrever o teste que falha**

Crie `tests/test_arquivo_em_aberto.py`:

````python
# tests/test_arquivo_em_aberto.py
"""O vazamento fica aberto até o dono responder, e a resposta não cala o próximo: coleta de verdade, rodada após rodada."""
import json

import pytest

import collect
import configurar
from apoio_loki import DIA, URL, Loki, acesso
from lib import alvos, http_get
from lib.adaptadores.promql import momento

OBJETO = "loja.exemplo.test · arquivo .env"
NEGADO = ("/api/.env", 404, 19)
VAZOU = ("/.env", 200, 700)


@pytest.fixture
def rodar(tmp_path, monkeypatch):
    (tmp_path / "default.toml").write_text('[relatorio]\npasta = "docs/infra"\n[historico]\ncomparar_com_anterior = true\n',
                                           encoding="utf-8")
    (tmp_path / "alvos.toml").write_text(
        f'[[alvo]]\nnome = "cluster"\ntipo = "docker"\ncontext = "c"\nlogs_url = "{URL}"\n'
        '[[alvo]]\nnome = "outro"\ntipo = "docker"\ncontext = "o"\n', encoding="utf-8")
    (tmp_path / "config.toml").write_text('alvos = ["cluster", "outro"]\n', encoding="utf-8")

    def rodada(dia, *pedidos, falha=None, confirmar="cluster"):
        fim = momento(f"2026-12-{dia:02d}T10:00:00Z")
        loki = Loki([acesso(*p, quando=fim - 3600) for p in pedidos], falha=falha)
        loki.linhas += [acesso(quando=fim - 60), acesso(quando=fim - 7 * DIA + 60)]
        monkeypatch.setattr(http_get, "get_com_status", loki)
        pasta = tmp_path / "saida" / f"2026-12-{dia:02d}_1000"
        codigo = collect.main(["--padrao", str(tmp_path / "default.toml"), "--infra", str(tmp_path / "alvos.toml"),
                               "--projeto", str(tmp_path / "config.toml"), "--out", str(pasta),
                               "--at", f"2026-12-{dia:02d}T10:00:00Z", "--confirmar", confirmar],
                              coletores={"docker": lambda alvo, contexto: {"saude": "🟢", "fatos": {"services": []}, "componentes": [],
                                                                           "achados": [], "nao_coletado": []}})
        assert codigo == 0
        relatorio = json.loads((pasta / "report.json").read_text(encoding="utf-8"))
        return relatorio, next(a for a in relatorio["alvos"] if a["nome"] == "cluster")

    def responder(*extra, regra="arquivo_exposto", objeto=OBJETO):
        return configurar.main(["aceitar", "--projeto", str(tmp_path / "config.toml"), "--alvo", "cluster", "--regra", regra,
                                *(["--objeto", objeto] if objeto else []), "--motivo", "x", *extra])

    rodada.responder, rodada.projeto = responder, tmp_path / "config.toml"
    return rodada


def casos(alvo):
    return [(a["regra"], a["objeto"], a["primeira"][:10]) for a in alvo["achados"]]


ABERTO = [("arquivo_exposto", OBJETO, "2026-12-01")]


@pytest.mark.parametrize("depois", [{}, {"falha": lambda n: (500, "")}, {"confirmar": "outro"}],
                         ids=["fora-dos-7-dias", "loki-com-erro", "nao-confirmado"])
def test_continua_aberto_com_a_data_original(rodar, depois):
    rodar(1, VAZOU, NEGADO)
    rodar(12, **depois)
    relatorio, alvo = rodar(22, **depois)

    assert casos(alvo) == ABERTO and alvo["saude"] == "🔴"
    assert relatorio["historico"]["resolvidos"] == []


def test_nova_entrega_junta_no_mesmo_item_mesmo_com_evidencia_mais_fraca(rodar):
    rodar(1, VAZOU, NEGADO)
    _, alvo = rodar(12, ("/.env", 200, 900))

    [achado] = alvo["achados"]
    assert casos(alvo) == ABERTO
    assert [e["tamanho"] for e in achado["entregas"]] == [900, 700] and "a primeira em 01/12/2026" in achado["aconteceu"]


def test_a_duvida_sai_com_os_7_dias_e_nao_e_dita_resolvida(rodar):
    assert casos(rodar(1, VAZOU)[1])[0][0] == "arquivo_a_conferir"
    relatorio, alvo = rodar(12)

    assert alvo["achados"] == [] and relatorio["historico"]["resolvidos"] == []


def test_ja_tratei_vale_ate_ali_e_uma_nova_entrega_reabre(rodar, capsys):
    rodar(1, VAZOU, NEGADO)
    assert rodar.responder("--tratado-em", "2026-12-01T12:00:00Z") == 0 and "definitivo" in capsys.readouterr().out

    relatorio, calado = rodar(2)
    _, reaberto = rodar(20, VAZOU, NEGADO)

    assert calado["achados"] == [] and relatorio["aceites"][0]["obsoleto"] is False
    assert casos(reaberto) == [("arquivo_exposto", OBJETO, "2026-12-20")]


def test_alarme_falso_vale_para_aquela_resposta_e_nao_para_outra(rodar):
    rodar(1, VAZOU)
    assert rodar.responder("--tamanhos", "700", regra="arquivo_a_conferir") == 0

    assert rodar(2, ("/.env", 200, 710))[1]["achados"] == []
    assert rodar(3, VAZOU, NEGADO)[1]["achados"] == []                 # a evidência subiu, a resposta é a mesma
    assert len(rodar(4, VAZOU, ("/api/.env", 200, 2000))[1]["achados"]) == 1


def test_alarme_falso_nao_cala_caso_com_tamanhos_demais(rodar):
    muitos = [("/.env", 200, 100 * 2 ** n) for n in range(11)]
    rodar(1, *muitos)
    rodar.responder("--tamanhos", *(str(t) for _, _, t in muitos), regra="arquivo_a_conferir")

    assert len(rodar(2, *muitos)[1]["achados"]) == 1


def test_caso_que_ja_foi_variavel_continua_variavel(rodar):
    rodar(1, *(("/.env", 200, 100 * 2 ** n) for n in range(11)), ("/api/.env", 404, 19))
    _, alvo = rodar(12, ("/.env", 200, 102400))                         # um tamanho que já estava na lista

    assert alvo["achados"][0]["variavel"] is True and len(alvo["achados"][0]["entregas"]) == 10


def test_resposta_do_dono_nao_e_dita_obsoleta_quando_o_caso_sai_do_log(rodar):
    rodar(1, VAZOU)
    rodar.responder("--tamanhos", "700", regra="arquivo_a_conferir")

    assert rodar(20)[0]["aceites"][0]["obsoleto"] is False


def test_ja_tratei_e_alarme_falso_do_mesmo_caso_se_somam(rodar):
    rodar(1, VAZOU, ("/api/.env", 200, 2000))
    rodar.responder("--tamanhos", "700", regra="arquivo_a_conferir")
    rodar.responder("--tratado-em", "2026-12-01T12:00:00Z", regra="arquivo_a_conferir")

    assert rodar(3, VAZOU)[1]["achados"] == []


@pytest.mark.parametrize("extra, k", [
    ([], {}), (["--tamanhos", "700"], {"objeto": None}), (["--tratado-em", "ontem"], {}), (["--tratado-em", "2999-01-01T00:00:00Z"], {}),
    (["--tamanhos", "700", "--tratado-em", "2026-12-01T12:00:00Z"], {}),
    (["--tamanhos", "700"], {"objeto": "site não identificado · arquivo .env"}), (["--tamanhos", "700"], {"regra": "OPS_NODE_DOWN"}),
], ids=["sem-limite", "sem-objeto", "data-ruim", "no-futuro", "os-dois", "site-desconhecido", "outra-regra"])
def test_resposta_que_calaria_outro_vazamento_e_recusada(rodar, extra, k):
    antes = rodar.projeto.read_text(encoding="utf-8")

    assert rodar.responder(*extra, **k) == 2
    assert rodar.projeto.read_text(encoding="utf-8") == antes


@pytest.mark.parametrize("limite", ["", 'tamanhos = [700, "x"]\n', "tamanhos = []\n"])
def test_aceite_escrito_a_mao_sem_limite_valido_para_a_auditoria(rodar, capsys, limite):
    with rodar.projeto.open("a", encoding="utf-8") as f:
        f.write(f'[[aceite]]\nalvo = "cluster"\nregra = "arquivo_exposto"\nobjeto = "{OBJETO}"\nmotivo = "x"\n{limite}')

    with pytest.raises(AssertionError):
        rodar(1, VAZOU, NEGADO)
    assert "aceite de arquivo_exposto em cluster" in capsys.readouterr().err


@pytest.mark.parametrize("valor", ["0", "-1", "true", '"512"', "0.5"])
def test_limite_de_memoria_do_loki_que_nao_e_numero_e_recusado(tmp_path, valor):
    arquivo = tmp_path / "alvos.toml"
    arquivo.write_text(f'[[alvo]]\nnome = "c"\ntipo = "docker"\ncontext = "c"\nlogs_memoria_mb = {valor}\n', encoding="utf-8")

    with pytest.raises(alvos.AlvoInvalido, match="logs_memoria_mb"):
        alvos.ler(arquivo)


def test_cluster_sem_logs_url_diz_o_que_falta(rodar):
    relatorio, _ = rodar(1, confirmar="outro")

    outro = next(a for a in relatorio["alvos"] if a["nome"] == "outro")
    assert outro["fatos"]["acessos"]["lido"] is False and "logs_url" in outro["fatos"]["acessos"]["motivo"]
    assert relatorio["opcoes"]["dias_de_acessos"] == 7
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_arquivo_em_aberto.py`
Esperado: FALHA, porque a coleta não lê os sites e o aceite não conhece os campos novos (`22 failed, 5 passed`)

- [x] **Step 3: escrever o código**

Aplique em `scripts/collect.py`:

````diff
--- a/scripts/collect.py
+++ b/scripts/collect.py
@@ -12,6 +12,7 @@
 from pathlib import Path
 
 from lib import alvos as alvos_mod
+from lib import leitura_acessos
 from lib import report as report_mod
 from lib.adaptadores.logql import horas_da_janela
 from lib.falhas import FalhaDeColeta
@@ -53,10 +54,10 @@
     Roda no `main`, DEPOIS dos aceites. Rodando antes, o aceite tirava o achado e o alvo
     continuava vermelho — sem nenhum achado no relatório para explicar por quê.
     """
-    from lib.regras import REGRAS
+    from lib.regras import REGRAS, REGRAS_DE_INVASAO
 
     # vale até para servidor que não respondeu: a invasão em aberto continua em aberto
-    if any(isinstance(a, dict) and a.get("regra") == "entrada_suspeita" for a in registro.get("achados") or []):
+    if any(isinstance(a, dict) and a.get("regra") in REGRAS_DE_INVASAO for a in registro.get("achados") or []):
         registro["saude"] = "🔴"
         return registro
     atual = registro.get("saude")
@@ -486,7 +487,8 @@
     # vaza para o próximo alvo — dois alvos podem apontar para o mesmo endereço com credenciais
     # diferentes.
     contexto = dict(contexto, alvo=alvo["nome"], docker_context=alvo.get("context"), cache={},
-                    logs_url=alvo.get("logs_url"))
+                    logs_url=alvo.get("logs_url"), logs_memoria_mb=alvo.get("logs_memoria_mb"),
+                    logs_da_rodada=contexto.get("logs_da_rodada", {}))
     if alvo["tipo"] == "ferramenta":
         return registro             # quem lê é a IA, depois, pelo explorar.py: aqui não há rede nem lacuna
     if coletor is None:
@@ -533,6 +535,8 @@
     for componente in registro["componentes"]:
         responder(componente, contexto, adaptadores, prazo)
     registro["tendencias"] = tendencias_do_alvo(registro, alvo, contexto, prazo)
+    if alvo.get("logs_url"):
+        leitura_acessos.conferir_memoria(contexto)
     prazo_ultimo = Prazo(contexto.get("orcamento_urls", 120))
     for componente in registro["componentes"]:
         responder(componente, contexto, adaptadores, prazo_ultimo, por_ultimo=True)
@@ -540,6 +544,10 @@
         registro["nao_coletado"].append(report_mod.na(
             "URLs mais acessadas: a `logs_url` está declarada, mas nenhum componente tem o papel "
             "`entrada` — declare `papel = \"entrada\"` no proxy"))
+    if alvo["tipo"] == "docker":
+        # depois das URLs: é a leitura que mais enche a memória do Loki, e a que sabe parar por ela
+        registro["fatos"]["acessos"], expostos = leitura_acessos.ler(alvo["nome"], contexto)
+        registro["achados"].extend(expostos)
     from lib import capacidade, limites_produto
     for componente in registro["componentes"]:
         componente["achados"].extend(capacidade.achados(componente))
@@ -576,7 +584,7 @@
     ap.add_argument("--projeto", default=None)
     args = ap.parse_args(argv)
 
-    from lib import logins
+    from lib import acessos, logins
     from lib.adaptadores.promql import momento
 
     # O carimbo vira a data que decide aceite vencido e o `time=` de toda consulta. Sem instante
@@ -640,7 +648,8 @@
                 "http_timeout": limite("limites.http_timeout", 8),
                 # a janela dos insights é ancorada no --at pelo adaptador; aqui só o tamanho
                 "janela": limite("insights.janela", "24h"),
-                "at": args.at}
+                "at": args.at,
+                "logs_da_rodada": {}}      # um por endereço, e não por alvo: o erro num tranca para todos
 
     if args.janela_horas is not None:
         contexto["janela"] = f"{args.janela_horas}h"
@@ -655,7 +664,8 @@
 
     relatorio = report_mod.novo(generated_at=args.at)
     relatorio["opcoes"] = {"janela": contexto["janela"], "orcamento": contexto["orcamento"],
-                           "orcamento_urls": contexto["orcamento_urls"], "top": top, "dias_de_logins": logins.DIAS}
+                           "orcamento_urls": contexto["orcamento_urls"], "top": top, "dias_de_logins": logins.DIAS,
+                           "dias_de_acessos": acessos.DIAS}
     for alvo in escolhidos:
         if alvo["nome"] not in confirmados:
             registro = report_mod.novo_alvo(alvo["nome"], alvo["tipo"], onde_de(alvo))
````

Aplique em `scripts/lib/historico.py`:

````diff
--- a/scripts/lib/historico.py
+++ b/scripts/lib/historico.py
@@ -4,6 +4,9 @@
 import json
 from pathlib import Path
 
+from lib import acessos
+from lib.regras import REGRAS_DE_INVASAO
+
 # o v2 não tinha componentes; comparar com ele vale, desde que o relatório diga a ressalva.
 # Recusar em silêncio faria a seção "desde a auditoria anterior" mentir por omissão.
 ESQUEMAS_COMPARAVEIS = (2, 3)
@@ -43,22 +46,32 @@
     return (alvo.get("fatos") or {}).get("logins") or {}
 
 
+def _lido(alvo):
+    fatos = alvo.get("fatos") or {}
+    return any((fatos.get(leitura) or {}).get("lido") for leitura in ("logins", "acessos"))
+
+
 def trazer_entradas_abertas(pasta_atual, alvos):
     """Possível invasão fica aberta até o dono resolver, mesmo que o registro já não a mostre.
 
-    Vale a rodada mais nova em que o servidor foi lido ou em que havia uma em aberto: a que não o leu nem
+    Vale a rodada mais nova em que o alvo foi lido ou em que havia uma em aberto: a que não o leu nem
     trouxe nada não prova que acabou. A própria pasta conta: refazer a rodada nela apagaria o que ela achou.
     """
-    faltam = {a["nome"]: a for a in alvos if a.get("tipo") == "host"}
+    faltam = {a["nome"]: a for a in alvos if a.get("tipo") in ("host", "docker")}
     for _, relatorio in _anteriores(pasta_atual, com_a_atual=True) if faltam else ():
         for antigo in relatorio.get("alvos", []):
             alvo = faltam.get(antigo.get("nome"))
-            abertas = [f for f in antigo.get("achados") or [] if f.get("regra") == "entrada_suspeita"]
-            if alvo is None or not (abertas or _logins(antigo).get("lido")):
+            abertas = [f for f in antigo.get("achados") or [] if f.get("regra") in REGRAS_DE_INVASAO]
+            if alvo is None or not (abertas or _lido(antigo)):
                 continue
             del faltam[antigo["nome"]]
-            ja_vistas = {f.get("objeto") for f in alvo["achados"]}
-            alvo["achados"].extend(f for f in abertas if f.get("objeto") not in ja_vistas)
+            ja_vistas = {f.get("objeto"): f for f in alvo["achados"]}
+            for aberta in abertas:
+                nova = ja_vistas.get(aberta.get("objeto"))
+                if nova is None:
+                    alvo["achados"].append(aberta)
+                elif aberta["regra"] == "arquivo_exposto":
+                    acessos.juntar(nova, aberta)
         if not faltam:
             return
 
@@ -91,7 +104,9 @@
     # sem saber se o servidor ainda aceita senha, não dá para dizer que ele a fechou
     lidos = {a.get("nome") for a in atual.get("alvos", [])
              if _logins(a).get("lido") and _logins(a).get("aceita_senha") != "nao_sei"}
-    resolvidos = {c for c in antes - agora if c[2] != "senha_sob_ataque" or c[0] in lidos}
+    # e a dúvida que saiu dos 7 dias não foi resolvida por ninguém
+    resolvidos = {c for c in antes - agora
+                  if c[2] != "arquivo_a_conferir" and (c[2] != "senha_sob_ataque" or c[0] in lidos)}
     saida = {"vs": nome_anterior,
              "resolvidos": _formatar(resolvidos),
              "novos": _formatar(agora - antes),
````

Aplique em `scripts/lib/aceites.py`:

````diff
--- a/scripts/lib/aceites.py
+++ b/scripts/lib/aceites.py
@@ -5,7 +5,10 @@
 com o problema que ela explicava.
 """
 
-from datetime import date
+from datetime import date, datetime
+
+from lib.acessos import SEM_SITE, perto
+from lib.regras import REGRAS_DE_ARQUIVO
 
 PRECEDENCIA = {"infra": 0, "projeto": 1}     # o mais específico vence
 
@@ -19,7 +22,41 @@
         raise ValueError(f"{onde}: data precisa ser AAAA-MM-DD, veio {valor!r}") from erro
 
 
-def _casa(achado, aceite):
+def conferir_arquivo(aceite):
+    """O aceite de arquivo secreto diz até quando, ou para quais tamanhos, ele vale: sem isso calaria outro vazamento."""
+    onde = f"aceite de {aceite['regra']} em {aceite['alvo']}"
+    if not aceite.get("objeto"):
+        raise ValueError(f"{onde} sem objeto: ele calaria qualquer vazamento futuro")
+    if ("tratado_em" in aceite) == ("tamanhos" in aceite):
+        raise ValueError(f"{onde}: precisa de `tratado_em` (já tratei) ou de `tamanhos` (alarme falso), um só")
+    if "tratado_em" in aceite:
+        try:
+            datetime.strptime(str(aceite["tratado_em"]), "%Y-%m-%dT%H:%M:%SZ")
+        except ValueError:
+            raise ValueError(f"{onde}: `tratado_em` precisa ser como 2026-12-31T10:00:00Z") from None
+    elif not (isinstance(aceite["tamanhos"], list) and aceite["tamanhos"] and all(type(t) is int for t in aceite["tamanhos"])):
+        raise ValueError(f"{onde}: `tamanhos` precisa ser uma lista de números")
+    elif aceite["objeto"].startswith(SEM_SITE):
+        raise ValueError(f"{onde}: sem saber o site, `tamanhos` calaria outros sites; use `tratado_em`")
+
+
+def _mesmo_arquivo(achado, aceite):
+    return (achado.get("regra") in REGRAS_DE_ARQUIVO and aceite.get("regra") in REGRAS_DE_ARQUIVO
+            and (aceite.get("alvo"), aceite.get("objeto")) == (achado.get("alvo"), achado.get("objeto")))
+
+
+def _cobre(aceite, entrega, variavel):
+    if "tratado_em" in aceite:
+        return entrega["ultima"] <= aceite["tratado_em"]
+    return not variavel and entrega["tamanho"] is not None and any(perto(entrega["tamanho"], t) for t in aceite["tamanhos"])
+
+
+def _casa(achado, aceite, todos):
+    if aceite.get("regra") in REGRAS_DE_ARQUIVO:
+        # "já tratei" e "alarme falso" se somam, e juntos têm de cobrir TODAS as respostas: a que sobra é outro vazamento
+        do_caso = [a for a in todos if _mesmo_arquivo(achado, a)]
+        return _mesmo_arquivo(achado, aceite) and all(
+            any(_cobre(a, entrega, achado["variavel"]) for a in do_caso) for entrega in achado["entregas"])
     if aceite.get("alvo") != achado.get("alvo") or aceite.get("regra") != achado.get("regra"):
         return False
     # componente ausente no aceite = vale para o alvo inteiro (era assim antes dos componentes)
@@ -30,12 +67,12 @@
     return alvo_objeto in (None, achado.get("objeto"))
 
 
-def _filtrar(achados, aceite, vencido, casou):
+def _filtrar(achados, aceite, vencido, casou, todos):
     """Tira os achados aceitos da lista. Vencido continua, marcado: o risco volta a contar
     quando a justificativa expira."""
     restantes = []
     for achado in achados:
-        if not _casa(achado, aceite):
+        if not _casa(achado, aceite, todos):
             restantes.append(achado)
             continue
         casou.append(True)
@@ -63,8 +100,11 @@
             raise ValueError(f"aceite sem alvo ou regra: {aceite}")
         if aceite["regra"] == "entrada_suspeita" and not aceite.get("objeto"):
             raise ValueError(f"aceite de entrada_suspeita em {aceite['alvo']} sem objeto: ele calaria qualquer invasão futura")
+        if aceite["regra"] in REGRAS_DE_ARQUIVO:
+            conferir_arquivo(aceite)
+        # "já tratei" e "alarme falso" do mesmo caso convivem: um não substitui o outro
         chave = (aceite.get("alvo"), aceite.get("componente"), aceite.get("regra"),
-                 aceite.get("objeto"))
+                 aceite.get("objeto"), aceite.get("tratado_em"), str(aceite.get("tamanhos")))
         atual = escolhidos.get(chave)
         if atual is None or PRECEDENCIA.get(aceite.get("origem"), 0) > \
                 PRECEDENCIA.get(atual.get("origem"), 0):
@@ -84,11 +124,12 @@
         vencido = _vencido(aceite, hoje)
         casou = []
         for alvo in alvos:
-            alvo["achados"] = _filtrar(alvo.get("achados", []), aceite, vencido, casou)
+            alvo["achados"] = _filtrar(alvo.get("achados", []), aceite, vencido, casou, escolhidos.values())
             for componente in alvo.get("componentes", []):
                 componente["achados"] = _filtrar(componente.get("achados", []), aceite,
-                                                 vencido, casou)
+                                                 vencido, casou, escolhidos.values())
         saida.append({**aceite, "vencido": vencido,
                       # "era eu" vale para sempre: a entrada sai da janela, e a decisão continua certa
-                      "obsoleto": not casou and aceite["alvo"] in coletados and aceite["regra"] != "entrada_suspeita"})
+                      "obsoleto": not casou and aceite["alvo"] in coletados
+                                  and aceite["regra"] not in ("entrada_suspeita", *REGRAS_DE_ARQUIVO)})
     return sorted(saida, key=lambda a: (a.get("alvo") or "", a.get("regra") or ""))
````

Aplique em `scripts/lib/config.py`:

````diff
--- a/scripts/lib/config.py
+++ b/scripts/lib/config.py
@@ -23,7 +23,7 @@
 INSIGHTS_PERMITE = ("janela", "limite_de_lista", "top")
 # o aceite é o único bloco do arquivo que APAGA achado: um erro de digitação aqui
 # (`compomente`) viraria aceite do alvo inteiro, silenciosamente mais amplo que o pedido
-ACEITE_PERMITE = ("alvo", "componente", "regra", "objeto", "motivo", "desde", "revisar_em")
+ACEITE_PERMITE = ("alvo", "componente", "regra", "objeto", "motivo", "desde", "revisar_em", "tratado_em", "tamanhos")
 # defesa em profundidade: nenhum nome de conexão, em qualquer profundidade
 CHAVES_DE_CONEXAO = ("tipo", "host", "porta", "usuario", "senha", "senha_env", "metricas_url",
                      "context", "url", "password", "token")
````

Aplique em `scripts/lib/alvos.py`:

````diff
--- a/scripts/lib/alvos.py
+++ b/scripts/lib/alvos.py
@@ -21,7 +21,7 @@
     "ferramenta": ("url", "olhar"),
 }
 OPCIONAIS = {
-    "docker": ("metricas_url", "logs_url", "rotulos"),
+    "docker": ("metricas_url", "logs_url", "logs_memoria_mb", "rotulos"),
     "http": (),
     "host": ("porta", "metricas_url", "acesso_restrito"),
     "ferramenta": ("chave_env", "chave_modo", "chave_cabecalho", "usuario", "max_leituras"),
@@ -259,6 +259,8 @@
         for campo in ("url", "metricas_url", "logs_url"):
             if bruto.get(campo):
                 _checar_url(nome, campo, bruto[campo])
+        if "logs_memoria_mb" in bruto and not (type(bruto["logs_memoria_mb"]) is int and bruto["logs_memoria_mb"] > 0):
+            raise AlvoInvalido(f"{nome}: `logs_memoria_mb` é o limite de memória do Loki em MB, um número inteiro como 2048")
         if tipo == "host":
             _checar_host(caminho, nome, bruto)
         if tipo == "ferramenta":
````

Aplique em `scripts/configurar.py`:

````diff
--- a/scripts/configurar.py
+++ b/scripts/configurar.py
@@ -7,11 +7,15 @@
 import re
 import json
 import sys
+import time
 from pathlib import Path
 
 from lib import alvos as alvos_mod
+from lib.aceites import conferir_arquivo
 from lib.config import (ARQUIVO_DO_PROJETO, ConfigInvalida, caminho_do_projeto,
                         caminho_dos_alvos, carregar, exigir_pasta_protegida)
+from lib.logins import carimbo
+from lib.regras import REGRAS_DE_ARQUIVO
 
 EXIT_OK, EXIT_ERRO = 0, 2
 
@@ -119,6 +123,7 @@
                        f'context = "{ctx["nome"]}"',
                        "# metricas_url = \"http://host:9090\"   # opcional; veja `alvos --sugerir`",
                        "# logs_url = \"http://host:3100\"       # opcional; Loki com o log de acesso do proxy",
+                       "# logs_memoria_mb = 512                 # opcional; limite de memória do Loki: a leitura para em 70%",
                        ""]
         conteudo = "\n".join(linhas)
         origem = f"{conteudo.count('[[alvo]]')} alvo(s) docker dos seus contexts"
@@ -143,7 +148,22 @@
     if not (args.motivo or "").strip():
         print("aceitar exige --motivo: aceite sem justificativa é achado escondido.", file=sys.stderr)
         return EXIT_ERRO
-    definitivo = args.regra == "entrada_suspeita"
+    de_arquivo = args.regra in REGRAS_DE_ARQUIVO
+    definitivo = args.regra == "entrada_suspeita" or de_arquivo
+    if (args.tratado_em or args.tamanhos) and not de_arquivo:
+        print(f"--tratado-em e --tamanhos só valem para {' e '.join(REGRAS_DE_ARQUIVO)}.", file=sys.stderr)
+        return EXIT_ERRO
+    if de_arquivo:
+        limite = {"tratado_em": args.tratado_em} if args.tratado_em else {}
+        limite |= {"tamanhos": args.tamanhos} if args.tamanhos else {}
+        try:
+            conferir_arquivo({"alvo": args.alvo, "regra": args.regra, "objeto": args.objeto, **limite})
+        except ValueError as erro:
+            print(erro, file=sys.stderr)
+            return EXIT_ERRO
+        if args.tratado_em and args.tratado_em > carimbo(time.time()):
+            print("--tratado-em está no futuro: calaria um vazamento que ainda não aconteceu.", file=sys.stderr)
+            return EXIT_ERRO
     if definitivo and not args.objeto:
         print("entrada_suspeita exige --objeto, com o endereço e o horário que estão no report.json: sem ele, "
               "o aceite calaria qualquer invasão futura neste servidor.", file=sys.stderr)
@@ -160,7 +180,7 @@
     # config.toml inteiro, e uma quebra de linha no motivo podia escrever outra chave.
     campos = [("alvo", args.alvo), ("componente", args.componente), ("regra", args.regra),
               ("objeto", args.objeto), ("motivo", args.motivo.strip()), ("desde", desde),
-              ("revisar_em", None if definitivo else revisar)]
+              ("revisar_em", None if definitivo else revisar), ("tratado_em", args.tratado_em), ("tamanhos", args.tamanhos)]
     bloco = ["", "[[aceite]]"] + [f"{chave} = {json.dumps(valor, ensure_ascii=False)}"
                                   for chave, valor in campos if valor]
     projeto.parent.mkdir(parents=True, exist_ok=True)
@@ -560,6 +580,10 @@
                      help="só os achados deste componente (sem ele, vale para o alvo inteiro)")
     ace.add_argument("--objeto", default=None,
                      help="só este objeto; em fila, `nome@vhost` (ex.: emails@staging)")
+    ace.add_argument("--tratado-em", default=None,
+                     help="arquivo secreto, \"já tratei\": vale para as entregas até este instante (2026-12-31T10:00:00Z)")
+    ace.add_argument("--tamanhos", type=int, nargs="+", default=None,
+                     help="arquivo secreto, \"alarme falso\": vale para respostas destes tamanhos, copiados do report.json")
     ace.add_argument("--motivo", required=True)
     ace.add_argument("--desde", default=None)
     ace.add_argument("--meses", type=int, default=6, help="prazo até a revisão (padrão: 6 meses)")
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_arquivo_em_aberto.py`
Esperado: PASSA (`27 passed`)

---

### Task 8: os sites na parte "Invasão"

**Arquivos:**
- Alterar: `scripts/lib/frases.py`
- Alterar: `scripts/lib/partes.py`
- Alterar: `scripts/lib/termos.py`
- Alterar: `scripts/build_report.py`
- Teste: `tests/test_invasao_nos_sites.py`

**Depende de:** Tasks 6 e 7

**Contrato que esta task publica:** `ctx["logins"]` ganha `sites: [(nome, fatos.acessos)]` e `faltou_sites`; `frases.invasao(..., sites=None)`

- [x] **Step 1: escrever o teste que falha**

Crie `tests/test_invasao_nos_sites.py`:

````python
# tests/test_invasao_nos_sites.py
"""Os sites na parte "Invasão": a frase única, os itens e o que faltou verificar."""
import html

import pytest

from lib import remediacao
from lib.nota import nota_geral
from fixtures.relatorio_grande import relatorio_grande
from test_parte_invasao import MUDO, SENHA, cabeca, cluster, partes_de, relatorio as so_servidores, servidor, suspeita

LIDO = {"lido": True, "pedidos": 0, "piso": False, "desde": None, "falta": []}
SEM_LOG = {"lido": False, "motivo": "o cluster não declara `logs_url`"}
FALTOU = " Faltou verificar os sites de 1 cluster."


def arquivo(regra="arquivo_exposto", site="loja.exemplo.test", tipo="arquivo .env"):
    return {"regra": regra, "severidade": "critical" if regra == "arquivo_exposto" else "low", "alvo": "cluster", "site": site, "tipo": tipo,
            "objeto": f"{site} · {tipo}", "quem": "203.0.113.7 (endereço da conexão)", "aconteceu": f"O site respondeu com {tipo}.",
            "como_resolver": remediacao.para(regra)}


def sites(*achados, nome="cluster", **fatos):
    alvo = cluster("m")
    alvo["nome"] = nome
    alvo["fatos"]["acessos"] = fatos if "lido" in fatos else {**LIDO, **fatos}
    alvo["achados"] = [dict(a, alvo=nome) for a in achados]
    return alvo


def relatorio(*alvos, **campos):
    return so_servidores(*alvos, **{"opcoes": {"dias_de_logins": 7, "dias_de_acessos": 7}, **campos})


@pytest.mark.parametrize("alvos, estado, frase", [
    ([servidor(), sites(arquivo(), pedidos=9)], "agir", "1 site pode ter entregado um arquivo secreto."),
    ([servidor(achados=[suspeita()], tentativas=9), sites(arquivo(), arquivo(site="b.test"), pedidos=9), MUDO], "agir",
     "Alguém pode ter entrado em 1 servidor. 2 sites podem ter entregado um arquivo secreto. Faltou verificar 1 servidor."),
    ([servidor(achados=[SENHA], tentativas=1240, aceita_senha="sim"), sites(arquivo("arquivo_a_conferir"), pedidos=430)], "atencao",
     "1.240 tentativas nos servidores e 430 pedidos de arquivo secreto nos sites. 1 servidor precisa fechar a senha. Confira 1 site."),
    ([sites(**SEM_LOG)], "sem_medida", "As tentativas de invasão não foram verificadas. Faltou verificar 1 servidor e os sites de 1 cluster."),
    ([servidor(tentativas=5), sites(**SEM_LOG)], "sem_medida", "5 tentativas no que foi lido." + FALTOU),
    ([servidor(), MUDO, sites(desde="2026-12-29T10:00:00Z")], "sem_medida",
     "Nenhuma tentativa no que foi lido. Faltou verificar 1 servidor e os sites de 1 cluster."),
    ([servidor(tentativas=9, aceita_senha="nao_sei"), sites(pedidos=1)], "sem_medida",
     "9 tentativas nos servidores e 1 pedido de arquivo secreto nos sites. Falta confirmar se 1 servidor aceita senha."),
    ([servidor(tentativas=1240), sites(pedidos=430)], "ok",
     "1.240 tentativas nos servidores e 430 pedidos de arquivo secreto nos sites. Nada suspeito em aberto."),
    ([servidor(tentativas=1), sites(pedidos=1000, piso=True)], "ok",
     "1 tentativa nos servidores e mais de 1.000 pedidos de arquivo secreto nos sites. Nada suspeito em aberto."),
    ([servidor(), sites()], "ok", "Nenhuma tentativa em 7 dias."),
])
def test_cada_situacao_tem_a_sua_frase(alvos, estado, frase):
    assert cabeca(partes_de(relatorio(*alvos))["invasao"]) == (estado, frase)


def test_so_sites_lidos_com_o_servidor_do_cluster_sem_leitura():
    parte = partes_de(relatorio(sites(pedidos=430)))

    assert cabeca(parte["invasao"]) == ("sem_medida", "430 pedidos de arquivo secreto nos sites no que foi lido. Faltou verificar 1 servidor.")
    assert "Quem procurou arquivo secreto nos sites" in parte["inicio"]


def test_o_item_diz_o_site_quem_o_que_fazer_e_como_conferir():
    parte = html.unescape(partes_de(relatorio(servidor(), sites(arquivo())))["invasao"])

    assert "Site entregou arquivo secreto: loja.exemplo.test" in parte and "203.0.113.7 (endereço da conexão)" in parte
    for campo in ("Quem foi", "O que aconteceu", "O que pode acontecer", "Como resolver", "Como conferir"):
        assert parte.count(f"<h4>{campo}</h4>") == 1
    assert "Login nos sites não é verificado" in parte and "log de acesso dos sites" in parte


def test_em_relatorio_grande_o_item_a_conferir_continua_inteiro():
    """Lá, problema de gravidade baixa vira só uma contagem, que não diria qual site abrir."""
    r = relatorio_grande()
    r["opcoes"] = {"dias_de_logins": 7, "dias_de_acessos": 7}
    r["alvos"].append(sites(arquivo("arquivo_a_conferir")))

    parte = html.unescape(partes_de(r)["invasao"])

    assert "Confira se o site entregou arquivo secreto: loja.exemplo.test" in parte and "<h4>Como resolver</h4>" in parte


def test_dezenas_de_sites_inventados_nao_enchem_o_relatorio():
    parte = html.unescape(partes_de(relatorio(servidor(), sites(*(arquivo("arquivo_a_conferir", f"s{n:02d}.test") for n in range(40)))))["invasao"])

    assert parte.count("<article") == 10 and "E mais 30 sites ou arquivos para conferir" in parte


@pytest.mark.parametrize("regra, valor, na_capa", [("arquivo_exposto", 59, True), ("arquivo_a_conferir", None, False)])
def test_so_a_evidencia_forte_limita_a_nota(regra, valor, na_capa):
    r = relatorio(servidor(), sites(arquivo(regra)))
    sem = nota_geral([servidor(), sites()], [])["valor"]

    assert nota_geral(r["alvos"], [])["valor"] == (valor or sem) and sem > 59
    assert ("1 arquivo secreto entregue por site" in html.unescape(partes_de(r)["inicio"])) is na_capa


@pytest.mark.parametrize("regra, urgencia, estado", [("arquivo_exposto", "depois", "agir"), ("arquivo_a_conferir", "agora", "atencao")])
def test_a_ia_nao_muda_a_urgencia(regra, urgencia, estado):
    r = relatorio(servidor(), sites(arquivo(regra)), recomendacoes=[{"regra": regra, "titulo": "x", "porque": "x", "urgencia": urgencia}])

    assert cabeca(partes_de(r)["invasao"])[0] == estado


def test_o_que_faltou_diz_o_motivo_e_desde_quando():
    r = relatorio(servidor(), sites(nome="a", **SEM_LOG), sites(nome="b", desde="2026-12-29T10:00:00Z", falta=["o Loki respondeu 500"]),
                  sites(nome="c", falta=["houve pedidos demais"]), sites(nome="d", lido=False, motivo=None, junto_com="b"))

    parte = html.unescape(partes_de(r)["invasao"])

    assert "Sites de a: não deu para verificar (o cluster não declara `logs_url`)." in parte
    assert "Sites de b: o log de acesso só foi lido a partir de 29/12/2026 às 10:00 (UTC) (o Loki respondeu 500)." in parte
    assert "Sites de c: o log de acesso foi lido em parte (houve pedidos demais)." in parte
    assert "Sites de d: o log é o mesmo de b, e não é lido de novo." in parte
    assert "Faltou verificar os sites de 3 clusters." in parte


def test_nada_a_fazer_nao_e_dito_com_site_sem_ler():
    assert cabeca(partes_de(relatorio(servidor(), sites(**SEM_LOG)))["fazer"]) == ("sem_medida", "Nada a fazer no que foi lido.")


def test_relatorio_da_versao_anterior_nao_diz_que_os_sites_falharam():
    parte = html.unescape(partes_de(so_servidores(servidor(tentativas=9), cluster("m")))["invasao"])

    assert cabeca(parte) == ("ok", "9 tentativas. Nenhuma entrada suspeita em aberto.") and "arquivo secreto nos sites." not in parte and "Login nos sites" not in parte
    assert "log de acesso" not in parte
````

- [x] **Step 2: rodar e confirmar que falha**

Rode: `python3 -m pytest -q tests/test_invasao_nos_sites.py`
Esperado: FALHA, porque a parte só conhece servidores (`15 failed, 6 passed`)

- [x] **Step 3: escrever o código**

Aplique em `scripts/lib/frases.py`:

````diff
--- a/scripts/lib/frases.py
+++ b/scripts/lib/frases.py
@@ -116,21 +116,38 @@
     return "Nenhuma falha no que foi lido. Parte da rodada não foi lida." if parcial else "Nenhuma falha encontrada."
 
 
-def invasao(com_entrada, com_senha, tentativas, lidos, faltou, a_confirmar):
-    """Contagens de servidores, menos `tentativas`. Vale a primeira que casar."""
-    falta = f" Faltou verificar {plural(faltou, 'servidor', 'servidores')}." if faltou else ""
+def invasao(com_entrada, com_senha, tentativas, lidos, faltou, a_confirmar, sites=None):
+    """Contagens de servidores, menos `tentativas`. `sites` traz as dos sites, ou None se a rodada não os leu nem devia.
+    Vale a primeira que casar."""
+    s = sites or {"clusters": 0, "lidos": 0, "faltou": 0, "pedidos": 0, "piso": False, "expostos": 0, "a_conferir": 0}
+    faltas = [plural(faltou, "servidor", "servidores")] if faltou else []
+    if s["faltou"]:
+        faltas.append(f'os sites de {plural(s["faltou"], "cluster", "clusters")}')
+    falta = f" Faltou verificar {' e '.join(faltas)}." if faltas else ""
+    achou = [f"Alguém pode ter entrado em {plural(com_entrada, 'servidor', 'servidores')}."] if com_entrada else []
+    if s["expostos"]:
+        achou.append(plural(s["expostos"], "site pode ter entregado um arquivo secreto.", "sites podem ter entregado um arquivo secreto."))
+    if achou:
+        return " ".join(achou) + falta
     houve = plural(tentativas, "tentativa", "tentativas")
-    if com_entrada:
-        return f"Alguém pode ter entrado em {plural(com_entrada, 'servidor', 'servidores')}.{falta}"
-    if com_senha:
-        return f"{houve}. {plural(com_senha, 'servidor precisa', 'servidores precisam')} fechar a senha.{falta}"
-    if not lidos:
-        return "As tentativas de entrar não foram verificadas."
-    if faltou:
-        return (f"{houve} no que foi lido." if tentativas else "Nenhuma tentativa no que foi lido.") + falta
+    if s["lidos"]:
+        pedidos = ("mais de " if s["piso"] else "") + plural(s["pedidos"], "pedido", "pedidos") + " de arquivo secreto nos sites"
+        houve = f"{houve} nos servidores e {pedidos}" if lidos else pedidos[0].upper() + pedidos[1:]
+    pedem = [f"{plural(com_senha, 'servidor precisa', 'servidores precisam')} fechar a senha."] if com_senha else []
+    if s["a_conferir"]:
+        pedem.append(f'Confira {plural(s["a_conferir"], "site", "sites")}.')
+    if pedem:
+        return f"{houve}. {' '.join(pedem)}{falta}"
+    if not lidos and not s["lidos"]:
+        return f"As tentativas de invasão não foram verificadas.{falta}" if s["clusters"] else "As tentativas de entrar não foram verificadas."
+    nada = not tentativas and not s["pedidos"]
+    if falta:
+        return ("Nenhuma tentativa no que foi lido." if nada else f"{houve} no que foi lido.") + falta
     if a_confirmar:
         return f"{houve}. Falta confirmar se {plural(a_confirmar, 'servidor aceita', 'servidores aceitam')} senha."
-    return f"{houve}. Nenhuma entrada suspeita em aberto." if tentativas else "Nenhuma tentativa em 7 dias."
+    if nada:
+        return "Nenhuma tentativa em 7 dias."
+    return f"{houve}. " + ("Nada suspeito em aberto." if s["lidos"] else "Nenhuma entrada suspeita em aberto.")
 
 
 def ferramentas(ajustes, lidas):
````

Aplique em `scripts/lib/partes.py`:

````diff
--- a/scripts/lib/partes.py
+++ b/scripts/lib/partes.py
@@ -1,6 +1,6 @@
 """As partes do relatório, na ordem do menu. Cada fato é explicado em uma parte só: o Início e "O que
 fazer" resumem e apontam."""
-from lib import capa, frases, logins
+from lib import acessos, capa, frases, logins
 from lib.blocos import render_bloco
 from lib.blocos.fila import _estado as estado_da_fila
 from lib.coletores.http import DIAS_DE_ALERTA
@@ -8,7 +8,7 @@
 from lib.html_comum import _e, inteiro, medido, nao_medido, painel, percentual, plural
 from lib.pagina import selo
 from lib.limites_produto import LIMITE_DE_CONEXOES
-from lib.regras import PARTE_DA_REGRA
+from lib.regras import PARTE_DA_REGRA, REGRAS_DE_ARQUIVO
 
 COLUNAS = (("agora", "Agora"), ("semana", "Esta semana"), ("depois", "Quando der"))
 CARTOES_POR_COLUNA = 3
@@ -220,9 +220,28 @@
     if d["nos"]:
         linhas.append(f'{plural(len(d["nos"]), "máquina do cluster ficou", "máquinas do cluster ficaram")} de fora: '
                       f'{", ".join(d["nos"])}. Declare no alvos.toml, como host, a que ainda não estiver lá com outro nome.')
+    for nome, lido in d["sites"]:
+        if lido.get("junto_com"):
+            linhas.append(f'Sites de {nome}: o log é o mesmo de {lido["junto_com"]}, e não é lido de novo.')
+        elif not lido["lido"]:
+            linhas.append(f'Sites de {nome}: não deu para verificar ({lido["motivo"]}).')
+        elif acessos.em_parte(lido):
+            desde = f' só foi lido a partir de {logins.dia(lido["desde"])}' if lido["desde"] else " foi lido em parte"
+            linhas.append(f'Sites de {nome}: o log de acesso{desde}' + (f' ({"; ".join(lido["falta"])}).' if lido["falta"] else "."))
     return linhas
 
 
+def _sites_da_invasao(ctx):
+    """As contagens dos sites para a frase, ou None quando a rodada não os devia ler."""
+    sites = ctx["logins"]["sites"]
+    lidos = [lido for _, lido in sites if lido["lido"]]
+    expostos, a_conferir = ({(a.get("alvo"), a["site"]) for a in ctx["achados"] if a.get("regra") == regra} for regra in REGRAS_DE_ARQUIVO)
+    if not sites and not expostos:
+        return None
+    return {"clusters": len(sites), "lidos": len(lidos), "faltou": ctx["logins"]["faltou_sites"], "pedidos": sum(x["pedidos"] for x in lidos),
+            "piso": any(x["piso"] for x in lidos), "expostos": len(expostos), "a_conferir": len(a_conferir)}
+
+
 def _invasao(ctx):
     d = ctx["logins"]
     lidos = [lido for _, lido in d["servidores"] if lido["lido"]]
@@ -230,16 +249,27 @@
     faltou, a_confirmar = d["faltou"], d["a_confirmar"]
     com_entrada, com_senha = (len({a.get("alvo") for a in ctx["achados"] if a.get("regra") == regra})
                               for regra in ("entrada_suspeita", "senha_sob_ataque"))
+    sites = _sites_da_invasao(ctx)
     falta = "".join(f"<li>{_e(linha)}</li>" for linha in _falta_verificar(d))
+    numero, legenda = "—", "não verificado"
+    if lidos:
+        numero = inteiro(tentativas)
+        legenda = ("tentativa" if tentativas == 1 else "tentativas") + (" no que foi lido" if faltou else " em 7 dias")
+    elif sites and sites["lidos"]:
+        numero = inteiro(sites["pedidos"])
+        legenda = "pedidos de arquivo secreto" + (" no que foi lido" if sites["faltou"] else " em 7 dias")
+    ressalva = "Quem entra com senha ou chave roubada, sem errar antes, não aparece aqui."
+    if sites:
+        ressalva += " Login nos sites não é verificado, e um período sem log no meio dos 7 dias não é percebido."
     return _parte("invasao", "Estão tentando entrar?",
-                  frases.invasao(com_entrada, com_senha, tentativas, len(lidos), faltou, a_confirmar),
-                  frases.estado(_urgencias(ctx, "invasao"), fora=bool(com_entrada), alerta=bool(com_senha),
-                                medida=not faltou and not a_confirmar),
+                  frases.invasao(com_entrada, com_senha, tentativas, len(lidos), faltou, a_confirmar, sites),
+                  frases.estado(_urgencias(ctx, "invasao"), fora=bool(com_entrada or sites and sites["expostos"]),
+                                alerta=bool(com_senha or sites and sites["a_conferir"]),
+                                medida=not faltou and not a_confirmar and not d["faltou_sites"]),
                   [*ctx["problemas"]["invasao"],
                    f'<div class="rl-cx" data-divide><h3>O que faltou verificar</h3><ul class="bl-baixos">{falta}</ul></div>' if falta else ""],
-                  "Quem entra com senha ou chave roubada, sem errar antes, não aparece aqui.", "registro do SSH de cada servidor",
-                  ("Quem tentou entrar nos servidores", inteiro(tentativas) if lidos else "—",
-                   ("tentativa" if tentativas == 1 else "tentativas") + (" no que foi lido" if faltou else " em 7 dias") if lidos else "não verificado", ""))
+                  ressalva, "registro do SSH de cada servidor" + (" e log de acesso dos sites" if sites else ""),
+                  ("Quem tentou entrar nos servidores" if lidos or not sites else "Quem procurou arquivo secreto nos sites", numero, legenda, ""))
 
 
 def _seguranca(ctx):
````

Aplique em `scripts/lib/termos.py`:

````diff
--- a/scripts/lib/termos.py
+++ b/scripts/lib/termos.py
@@ -10,7 +10,7 @@
     "sites": "Os endereços que as pessoas acessam e o que aconteceu com cada acesso.",
     "dados": "Onde as tarefas esperam e onde os dados ficam guardados.",
     "cair": "O que para de funcionar se uma peça cair.",
-    "invasao": "Quem tentou entrar nos servidores por SSH nos últimos 7 dias, e o que fazer.",
+    "invasao": "Quem tentou entrar nos servidores ou pegar arquivo secreto nos sites nos últimos 7 dias, e o que fazer.",
     "seguranca": "Configurações que facilitam uma invasão ou aumentam o estrago dela.",
     "ferramentas": "O que foi visto nas ferramentas que você citou. Não entra na nota.",
     "registro": "Os riscos que você aceitou e o que a auditoria não conseguiu ver.",
````

Aplique em `scripts/build_report.py`:

````diff
--- a/scripts/build_report.py
+++ b/scripts/build_report.py
@@ -19,10 +19,11 @@
 from collections import Counter
 
 from lib import metrics, stacks
+from lib.acessos import MAXIMO_A_CONFERIR
 from lib.coletores.docker import USO_POR_NO
 from lib.nota import nota_geral
 from lib.dados_blocos import nao_coletado_vigente
-from lib.html_comum import _e
+from lib.html_comum import _e, plural
 from lib.redact import scrub_text
 from lib.regras import PARTE_DA_REGRA, esperada
 from lib.rule_meta import meta as rule_meta
@@ -1567,8 +1568,11 @@
 
 
 def _itens_de_invasao(regra, itens, recomendacoes):
-    """Um bloco por ocorrência, sem corte: aqui importa quem foi. O primeiro leva a âncora e o que a IA escreveu."""
-    blocos = []
+    """Um bloco por ocorrência, sem corte: aqui importa quem foi. A exceção é a dúvida sobre sites. O primeiro leva a
+    âncora e o que a IA escreveu."""
+    blocos, sobra = [], []
+    if regra == "arquivo_a_conferir":       # quem inventa nomes de site não enche o relatório
+        itens, sobra = itens[:MAXIMO_A_CONFERIR], itens[MAXIMO_A_CONFERIR:]
     for n, a in enumerate(itens):
         cr = a.get("como_resolver") or {}
         campos = (("Quem foi", f'<p>{_e(a.get("quem"))}</p>'), ("O que aconteceu", f'<p>{_e(a.get("aconteceu"))}</p>'),
@@ -1581,10 +1585,13 @@
         blocos.append(
             f'<article class="rl-problema rl-g-{TOM_DA_SEVERIDADE.get(a.get("severidade"), "ok")}"{ancora} data-divide>'
             f'<h3><span class="bl-nivel">{_e(ROTULO_SEVERIDADE.get(a.get("severidade"), a.get("severidade")))}</span>'
-            f'{_e(cr.get("titulo") or rule_meta(regra).get("label", regra))}: {_e(a.get("alvo"))}</h3>'
+            f'{_e(cr.get("titulo") or rule_meta(regra).get("label", regra))}: {_e(a.get("site") or a.get("alvo"))}</h3>'
             f'<div class="rl-par" data-colunas><div class="rl-prob" data-divide>{esquerda}</div>'
             f'<div class="rl-faz" data-divide><h4>Como resolver</h4>{_comandos(recs)}{_rich(cr.get("como_resolver"))}'
             f'<h4>Como conferir</h4>{conferir}</div></div></article>')
+    if sobra:
+        blocos.append(f'<p class="bl-mini">E mais {plural(len(sobra), "site ou arquivo", "sites ou arquivos")} para conferir. '
+                      "A lista inteira está no report.json.</p>")
     return blocos
 
 
@@ -1891,8 +1898,10 @@
 
 
 def _so_em_contagem(itens, corte):
-    """Só regra inteira de baixa gravidade: um achado alto nunca some junto com os baixos."""
-    return corte["baixos_em_contagem"] and all(x.get("severidade") in ("low", "info") for x in itens)
+    """Só regra inteira de baixa gravidade: um achado alto nunca some junto com os baixos. E nunca a da parte "Invasão":
+    a contagem não diria qual site abrir."""
+    return (corte["baixos_em_contagem"] and PARTE_DA_REGRA.get(itens[0].get("regra")) != "invasao"
+            and all(x.get("severidade") in ("low", "info") for x in itens))
 
 
 def _a_cobrar(achados):
@@ -2101,8 +2110,10 @@
 def _logins_da_rodada(r, alvos):
     """Servidores lidos ou não, máquinas de cluster que nenhum deles cobre e clusters sem lista de máquinas.
     None: rodada de antes desta leitura."""
+    from lib import acessos
     from lib.logins import a_confirmar, em_parte
-    if not (r.get("opcoes") or {}).get("dias_de_logins"):
+    opcoes = r.get("opcoes") or {}
+    if not opcoes.get("dias_de_logins"):
         return None
 
     def motivo(alvo):
@@ -2116,7 +2127,11 @@
     cobertas = {nome for nome, _ in servidores} | {lido.get("maquina") for _, lido in servidores}
     nos = {n.get("hostname") for a in _da_rodada(alvos) for n in _nos(a) if n.get("hostname")}
     nos = sorted(nos - cobertas)
-    return {"servidores": servidores, "nos": nos, "clusters": clusters,
+    # rodada de antes da leitura dos sites não a promete: a parte continua só com os servidores
+    sites = [(a.get("nome"), (a.get("fatos") or {}).get("acessos") or {"lido": False, "motivo": motivo(a)})
+             for a in alvos if a.get("tipo") == "docker"] if opcoes.get("dias_de_acessos") else []
+    return {"servidores": servidores, "nos": nos, "clusters": clusters, "sites": sites,
+            "faltou_sites": sum(not lido.get("junto_com") and (not lido["lido"] or acessos.em_parte(lido)) for _, lido in sites),
             "faltou": len(nos) + len(clusters) + sum(not lido["lido"] or em_parte(lido) for _, lido in servidores),
             "a_confirmar": sum(a_confirmar(lido) for _, lido in servidores)}
 
@@ -2205,9 +2220,9 @@
         mediu_falhas=any("impact_points" in (a.get("fatos") or {}) and a.get("nome") not in _clusters_mudos(alvos)
                          for a in alvos),
         nao_se_aplica=_nao_se_aplica(alvos, papeis, ferramentas, cobrados, logins),
-        logins=logins or {"servidores": [], "nos": [], "clusters": [], "faltou": 0, "a_confirmar": 0}, clusters_mudos=_clusters_mudos(alvos),
+        logins=logins or {"servidores": [], "nos": [], "clusters": [], "sites": [], "faltou": 0, "faltou_sites": 0, "a_confirmar": 0}, clusters_mudos=_clusters_mudos(alvos),
         parcial=bool(_clusters_mudos(alvos)) or any(a.get("tipo") == "host" and not a.get("fatos") for a in _da_rodada(alvos))
-        or bool(logins and (logins["faltou"] or logins["a_confirmar"])),
+        or bool(logins and (logins["faltou"] or logins["faltou_sites"] or logins["a_confirmar"])),
         html={"saude": saude_por_sistema(alvos, ctx["aceites"], corte["juntar_online"], medidas_por_stack(alvos)),
               "outros": _outros_papeis(alvos), "faixa_de_resposta": _faixa_de_resposta(alvos), "balanco": balanco,
               "aceites": _aceites_novo(ctx["aceites"]) or '<p class="bl-mini">Nenhum risco aceito.</p>',
````

- [x] **Step 4: rodar e confirmar que passa**

Rode: `python3 -m pytest -q tests/test_invasao_nos_sites.py`
Esperado: PASSA (`21 passed`)

---

### Task 9: os textos da skill

**Arquivos:**
- Alterar: `SKILL.md`
- Alterar: `references/what-to-collect.md`
- Alterar: `references/commands-allowlist.md`

**Depende de:** Task 8

- [x] **Step 1: atualizar os textos**

Aplique em `SKILL.md`:

````diff
--- a/SKILL.md
+++ b/SKILL.md
@@ -186,7 +186,7 @@
 | `promql` | o Prometheus declarado em `metricas_url`, só leitura (`/api/v1/query` e `/api/v1/query_range`) | funciona |
 | `admin_http` | API de administração do componente — hoje, filas de broker AMQP | funciona |
 | `exec_leitura` | comando fixo de `references/execs/<familia>.toml` dentro do container, sem senha e só no nó do context; última fonte | funciona |
-| `logql` | o Loki declarado em `logs_url`, só `GET` em `/loki/api/v1/query_range`, com a consulta fixa de `references/logs/<familia>.toml`; responde às URLs mais acessadas | funciona |
+| `logql` | o Loki declarado em `logs_url`, só `GET` em `/loki/api/v1/query_range`, com a consulta fixa de `references/logs/<familia>.toml`; responde às URLs mais acessadas. A leitura de arquivo secreto nos sites usa o mesmo Loki, com consultas fixas no código e `GET /metrics` para a memória dele | funciona |
 | `sql` | Postgres/MySQL por cliente de linha de comando | próximo ciclo |
 
 O conhecimento de cada família de exporter vive em `references/metricas/<familia>.toml` —
@@ -323,13 +323,15 @@
 tipo = "docker"
 context = "producao"
 logs_url = "http://loki.interno:3100"
+logs_memoria_mb = 512      # opcional: o limite de memória do Loki; a leitura para em 70% dele
 ```
 
 - **Fonte:** 24 janelas de 1 hora ancoradas no `--at`, com `limit=5000` e `direction=backward`. A
   pergunta `entrada.urls_mais_acessadas` roda por último, com orçamento próprio
   (`limites.orcamento_urls`, 120 s), separado do orçamento do alvo; sem
   `logs_url` ela sai da conta da cobertura, e o bloco diz "não medido" com a instrução. Fonte declarada
-  que falha vira `sem dados` com motivo, sem derrubar a coleta.
+  que falha vira `sem dados` com motivo, sem derrubar a coleta. O primeiro erro encerra a leitura e tranca aquele Loki
+  até o fim da rodada: insistir é o que derruba um Loki pequeno.
 - **Amostra:** janela que bate no limite conta como amostrada, e janela não lida fica fora de
   `janelas.cobertas`. Quando não cobriu tudo, o relatório diz "amostra": os números valem como
   ordem de grandeza, não como contagem total.
@@ -507,8 +509,9 @@
    "nenhum"; sem medida de acessos ou com a consulta de erros falhando, "sem dado".
 6. **Filas e bancos:** filas, bancos, cache e busca, com os problemas deles.
 7. **Se cair:** os pontos únicos de falha.
-8. **Invasão:** quem tentou entrar nos servidores por SSH em 7 dias. Só vira problema a possível invasão e o
-   servidor atacado que aceita senha; o resto é uma frase. Servidor sem a prova da leitura aparece como não verificado.
+8. **Invasão:** quem tentou entrar nos servidores por SSH e quem pediu arquivo secreto aos sites (`.env`, `.git`, chave,
+   cópia de banco), em 7 dias. Só vira problema a possível invasão, o servidor atacado que aceita senha e o site que
+   respondeu com sucesso; o resto é uma frase. Servidor ou site sem a prova da leitura aparece como não verificado.
 9. **Segurança:** todas as regras `SEC_*`.
 10. **Ferramentas:** o que você viu em cada ferramenta citada, a leitura que sustenta e o que ajustar.
 11. **Registro:** riscos aceitos, com vencidos em destaque, o que falta declarar e as partes que não se aplicam.
@@ -569,6 +572,12 @@
   gravar, avise que o endereço ficará escrito no `config.toml`, que pode ir para o git. Apagar as pastas das
   rodadas antigas apaga também a pendência: diga isso se o dono pedir para limpá-las. O mesmo vale
   para trocar o nome do servidor no `alvos.toml`, e apagar o aceite depois não traz a pendência de volta.
+- **Site que entregou arquivo secreto (`arquivo_exposto`)** também fica aberto até o dono responder, e
+  `arquivo_a_conferir` some quando sai dos 7 dias. A skill nunca abre o site: peça ao dono para abrir o endereço numa
+  janela anônima e pergunte via `AskUserQuestion` o que apareceu. Grave com `--objeto` e **um** destes, copiados do
+  `report.json`: "já tratei" é `--tratado-em` com data e hora (uma entrega depois disso reabre o caso), e "alarme
+  falso" é `--tamanhos` com os tamanhos de `entregas` (outro tamanho reabre). Antes do "já tratei", confirme que as
+  senhas e chaves do arquivo foram trocadas: bloquear o endereço não desfaz a cópia.
 
 ## Modo configurar
 
@@ -598,7 +607,7 @@
 medidos, sem média entre alvos: **70%** serviços online, **20%** estabilidade (serviços com mais de uma
 réplica) e **10%** boas práticas (média de segurança e higiene).
 
-- **Tetos:** até **59** com serviço ou nó fora do ar, ou possível invasão em aberto; até **79** com problema alto, crítico ou serviço
+- **Tetos:** até **59** com serviço ou nó fora do ar, possível invasão ou arquivo secreto entregue em aberto; até **79** com problema alto, crítico ou serviço
   parcial. Alerta não tem teto. Valem depois dos aceites: vencido volta a contar, e aceite em `OPS_NODE_DOWN`
   não tira o teto.
 - **Faixas:** **80 ou mais** Bom · **60 a 79** Atenção · **abaixo de 60** Crítico. O veredito é fixo por faixa.
@@ -698,6 +707,10 @@
 - **URLs mais acessadas** só existem com `logs_url`, e erros e lentidão olham só o top 50 por site:
   uma URL pouco acessada com muito erro pode ficar de fora. Slug longo, com 24 caracteres ou mais, vira
   `:token` junto com os tokens, porque a skill prefere perder a rota a gravar um segredo.
+- **Arquivo secreto nos sites** só é julgado pelo log do Traefik no Loki: tamanho e status, nunca o conteúdo. Sobra um
+  grupo "confira". Só os tipos de `references/arquivos-secretos.toml` são vistos, e login nos sites não é verificado.
+  A leitura para antes dos 7 dias quando a memória do Loki passa de 70% do limite dele. Sem `logs_memoria_mb` no alvo, o
+  limite suposto é 512 MB: declare o real se for menor ou maior.
 - **`metricas_url` é a API de um Prometheus**, não um `/metrics` cru. As perguntas são
   consultas PromQL com janela (`increase(...[24h])`), e um raspão instantâneo de exporter não
   tem onde avaliá-las. Endereço que não responde a `/api/v1/query` vira uma nota no alvo
````

Aplique em `references/what-to-collect.md`:

````diff
--- a/references/what-to-collect.md
+++ b/references/what-to-collect.md
@@ -21,6 +21,8 @@
 
 Do Loki declarado no alvo docker, por 24 janelas de 1 hora: host, caminho agregado, status e duração, sempre por `line_format`. Vão ao `report.json` só o top 50 por site, com acessos, % de 5xx e p95, e as janelas cobertas; a linha bruta nunca é gravada.
 
+Dos últimos 7 dias, um dia por vez, os pedidos de arquivo secreto (`references/arquivos-secretos.toml`): horário, site, caminho, método, status, tamanho, endereço da conexão e o informado pelo Cloudflare. Vão ao `report.json` a contagem, em `fatos.acessos`, e os achados `arquivo_exposto` e `arquivo_a_conferir`, com o tipo do arquivo, o site, um endereço, tamanhos e horários. Nunca: o caminho pedido, que é texto do atacante.
+
 ## Alvo `host` (SSH)
 
 Lido com os comandos de `references/host/linux.toml`: usuário (`id -un`), kernel, sistema, disco
````

Aplique em `references/commands-allowlist.md`:

````diff
--- a/references/commands-allowlist.md
+++ b/references/commands-allowlist.md
@@ -55,17 +55,19 @@
 
 ## Egresso de logs (`logql`)
 
-Anônimo, pelo mesmo `lib/http_get.py`, para as URLs mais acessadas.
+Anônimo, pelo mesmo `lib/http_get.py`, para as URLs mais acessadas e os pedidos de arquivo secreto.
 
 | O que | Como |
 |---|---|
 | Método | `GET`, sempre |
 | Destino | só `(host, porta)` da `logs_url` do alvo docker, declarada e confirmada na rodada |
-| Caminho | só `/loki/api/v1/query_range`; o carregador (`lib/catalogo_logs.py`) recusa qualquer outra rota |
-| Consulta | só a de `references/logs/<familia>.toml`, em forma fixa terminada em `line_format`; nada vem do `alvos.toml` |
-| Parâmetros | `query`, `start`, `end`, `limit=5000` e `direction=backward` |
+| Caminho | só `/loki/api/v1/query_range`; o carregador (`lib/catalogo_logs.py`) recusa qualquer outra rota. E `/metrics`, só para a memória em uso |
+| Consulta | a de `references/logs/<familia>.toml` e as fixas de `lib/leitura_acessos.py`, sempre terminadas em `line_format`; nada vem do `alvos.toml`. A única parte variável é o nome do site na página inicial, que só entra com forma de domínio |
+| Parâmetros | `query`, `start`, `end`, `limit` (5000 nas URLs, até 1000 nos arquivos secretos) e `direction` |
+| Primeiro erro, ou memória acima de 70% do limite | encerra a leitura e tranca aquele Loki até o fim da rodada |
+| Quantidade | até 24 consultas para as URLs e até 20 para os arquivos secretos, uma por vez |
 | Redirect | não é seguido |
-| Resposta acima de 32 MB por janela | recusada com o motivo dito, nunca cortada em silêncio |
+| Resposta acima de 32 MB por janela (8 MB nos arquivos secretos) | recusada com o motivo dito, nunca cortada em silêncio |
 | Linha bruta | nunca lida, gravada ou impressa; `Cookie` e `Authorization` não saem da consulta |
 
 ## Egresso das ferramentas citadas (`explorar.py`)
````

- [x] **Step 2: rodar os testes que leem esses textos**

Rode: `python3 -m pytest -q $(grep -lE 'SKILL.md|allowlist.md' tests/*.py)`
Esperado: PASSA

---

### Task 10: conferir numa rodada real e publicar

**Arquivos:**
- Teste: `tests/`, a suíte inteira
- No repositório: `CHANGELOG.md`

**Depende de:** Tasks 1 a 9

- [x] **Step 1: rodar a suíte completa**

Rode: `python3 -m pytest -q tests`
Esperado: tudo passa (3116)

- [x] **Step 2: auditar de verdade, com a autorização do dono na hora**

Pergunte qual cluster ler e diga o risco: o Loki pequeno já caiu uma vez. Enquanto roda, acompanhe a memória dele e interrompa a auditoria se passar de 450 MB. A saída vai para uma pasta temporária, nunca para o repositório:

````bash
RODADA="$(mktemp -d)/$(date +%Y-%m-%d_%H%M)"
python3 scripts/collect.py --infra "<alvos.toml do dono>" --projeto "<config.toml do dono>" \
  --out "$RODADA" --at "$(date -Iseconds)" --confirmar <nomes autorizados>
python3 scripts/build_report.py --dir "$RODADA" --formato html+pdf
````

Esperado: `fatos.acessos.lido` verdadeiro, ou um motivo claro; o Loki sem reiniciar. Se `lido` for falso com "o Loki respondeu 400", a consulta tem erro de escrita que o Loki falso não vê: pare e corrija. Antes de repetir a auditoria, espere a memória baixar: a skill recusa a leitura com o Loki cheio. Olhe a parte "Invasão" e o Início, no HTML e no PDF. Mostre ao dono: **só segue com o sim dele sobre o visual.**

- [x] **Step 3: levar para o repositório**

Na raiz do repositório:

````bash
find ~/.claude/skills/sw-infra-audit -name .venv -prune -o \( -name __pycache__ -o -name .pytest_cache \) -type d -exec rm -rf {} +
make sync SKILL=sw-infra-audit BUMP=minor
````

No `CHANGELOG.md`, em `## [Não publicado]` → `### Alterado`:

````markdown
- **sw-infra-audit 0.27.0** — a parte "Invasão" passa a cobrir os sites: pelo log do Traefik no Loki, diz se algum site entregou arquivo secreto (`.env`, `.git`, chave, cópia de banco), a quem e o que fazer. Evidência forte limita a nota a 59 e fica aberta até o dono responder; na dúvida, pede para conferir sem baixar a nota. A leitura vai um dia por vez, para no primeiro erro e quando a memória do Loki passa de 70% do limite (`logs_memoria_mb`, ou 512 MB); as URLs mais acessadas também param no primeiro erro.
````

- [x] **Step 4: conferir a segurança**

Com os arquivos no stage, rode `make check`.
Esperado: nenhum achado. Confira também que nenhum `relatorio.html`, `relatorio.pdf` ou `report.json` está em `git diff --cached --name-only`. Commit e push só com o sim do dono.

## Ajustes durante a execução

Base da revisão final: `128f0ae3eabae526d51d8a31064c8f06067699aa` (a skill nessa versão, 0.26.0).

- **2026-12-31**: code review com contexto vazio, 1 problema alto, 3 médios e 4 baixos, todos corrigidos na skill e com teste; os blocos acima mostram a versão de antes. Mudou: o pedaço (206) não rebaixa o aviso nem é coberto por "alarme falso"; `tratado_em` exige o formato exato e recusa o futuro no próprio aceite; dia cheio que para no meio guarda o que já leu; erro em `/metrics` tranca; o prazo só leva a culpa se acabou mesmo; os itens "confira" vêm do mais pedido ao menos; `.env.local.example` não conta; singular e "+" no quadro do Início.
- **2026-12-31**: rodada real autorizada no cluster com o Loki pequeno: as consultas funcionam num Loki 2.9.1, a memória dele ficou longe do limite e ele não reiniciou. O log só tinha algumas horas, e o relatório disse desde quando leu. A foto mostrou dois defeitos, corrigidos: o texto do quadro da Invasão, longo demais, empurrava três quadros do Início para a segunda folha (com teste); e dois avisos do mesmo site tinham o mesmo título, que agora traz o tipo de arquivo. A suíte tem 3116 testes.
