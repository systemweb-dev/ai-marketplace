"""Maestro da sw-screencast: preparar, login, ensaiar, gravar, indice."""
from __future__ import annotations

import argparse
import json
import secrets
import shutil
import subprocess
import sys
from pathlib import Path
from urllib.parse import urljoin, urlparse

import yaml

AQUI = Path(__file__).resolve().parent
CACHE = Path.home() / '.cache/sw-screencast'
NODE_MODULES = CACHE / 'node/node_modules'
PW_VERSAO = '1.65.2'

sys.path.insert(0, str(AQUI))
from roteiro import carregar, expandir, RoteiroInvalido  # noqa: E402
from voz import gerar_fala as gerar_voz, duracao, VozIndisponivel  # noqa: E402
from montar import montar, cortar_capitulos      # noqa: E402
from documentar import gerar_guia, gerar_pdf, gerar_indice  # noqa: E402
from storyboard import voz_em_cache, calcular_ritmo, estimar, gerar_pngs  # noqa: E402
from pronuncia import falada  # noqa: E402
from catalogo import pasta_demo, registrar, raiz_demos, ForaDeDemos, ManifestoCorrompido  # noqa: E402

CONFIG_INICIAL = """# sw-screencast — config das demos deste projeto (fora do git)
alvo:
  url: http://localhost:8080
  hosts_permitidos: []          # homologação além de localhost, ex.: [homolog.exemplo.com]
  login:                        # apague o bloco se o sistema não tem login
    url: /login
    campos: { usuario: "#email", senha: "#senha", entrar: "button[type=submit]" }
    usuario_env: DEMO_USER      # lidos do .env da raiz do projeto
    senha_env: DEMO_PASS
antes_de_gravar: null           # ex.: "php bin/seed-demo.php"
voz: { motor: edge-tts, nome: pt-BR-FranciscaNeural }
publico_padrao: interno
tela: desktop                   # desktop (1920x1080) | mobile (iPhone 15 emulado)
"""


class ConfigInvalida(Exception):
    pass


class GravacaoFalhou(Exception):
    pass


HOSTS_LOCAIS = ('localhost', '127.0.0.1', '::1')
PACOTES = {'pyyaml': 'import yaml', 'edge-tts': 'bin/edge-tts', 'pytest': 'import pytest'}


def _pacote_presente(venv: Path, teste: str) -> bool:
    if teste.startswith('bin/'):
        return (venv / teste).exists()
    return subprocess.run([str(venv / 'bin/python'), '-c', teste], capture_output=True).returncode == 0


def preparar(raiz: Path) -> list[str]:
    feito = []
    cfg = raiz / 'docs/demos/config.yml'
    if not cfg.exists():
        cfg.parent.mkdir(parents=True, exist_ok=True)
        cfg.write_text(CONFIG_INICIAL, encoding='utf-8')
        feito.append(f'criado {cfg.relative_to(raiz)}')
    gi = raiz / '.gitignore'
    linhas = gi.read_text(encoding='utf-8').splitlines() if gi.exists() else []
    if 'docs/demos/' not in linhas:
        gi.write_text('\n'.join(linhas + ['docs/demos/']) + '\n', encoding='utf-8')
        feito.append('docs/demos/ no .gitignore')
    venv = CACHE / 'venv'
    if not (venv / 'bin/python').exists():
        subprocess.run([sys.executable, '-m', 'venv', str(venv)], check=True)
        feito.append('venv em ~/.cache/sw-screencast/venv')
    faltam = [nome for nome, teste in PACOTES.items() if not _pacote_presente(venv, teste)]
    if faltam:
        subprocess.run([str(venv / 'bin/pip'), 'install', '-q', *faltam], check=True)
        feito.append(f'instalado no venv: {", ".join(faltam)}')
    if not (NODE_MODULES / 'playwright').exists():
        (CACHE / 'node').mkdir(parents=True, exist_ok=True)
        subprocess.run(['npm', 'install', '--prefix', str(CACHE / 'node'), f'playwright@{PW_VERSAO}'], check=True)
        feito.append(f'playwright {PW_VERSAO} em ~/.cache/sw-screencast/node')
    return feito


def carregar_config(raiz: Path) -> dict:
    cfg = raiz / 'docs/demos/config.yml'
    if not cfg.exists():
        raise ConfigInvalida('docs/demos/config.yml nao existe; rode: screencast.py preparar')
    dados = yaml.safe_load(cfg.read_text(encoding='utf-8')) or {}
    if not (dados.get('alvo') or {}).get('url'):
        raise ConfigInvalida('falta alvo.url no config.yml')
    dados.setdefault('voz', {'motor': 'edge-tts'})
    dados.setdefault('publico_padrao', 'interno')
    dados.setdefault('tela', 'desktop')
    if dados['tela'] not in ('desktop', 'mobile'):
        raise ConfigInvalida('tela precisa ser desktop ou mobile')
    return dados


def ler_env(raiz: Path, nomes: list[str]) -> dict[str, str]:
    valores = {}
    env = raiz / '.env'
    if env.exists():
        for linha in env.read_text(encoding='utf-8').splitlines():
            linha = linha.strip()
            if not linha or linha.startswith('#') or '=' not in linha:
                continue
            k, v = linha.split('=', 1)
            if k.strip() in nomes:
                valores[k.strip()] = v.strip().strip('"').strip("'")
    faltam = [n for n in nomes if n not in valores]
    if faltam:
        raise ConfigInvalida(f'variaveis ausentes no .env: {", ".join(faltam)}')
    return valores


def host_permitido(url: str, permitidos: list[str]) -> bool:
    u = urlparse(url)
    if u.scheme == 'file':
        return True
    return (u.hostname or '') in {*HOSTS_LOCAIS, *permitidos}


def _checar_host(url: str, cfg: dict) -> None:
    if not host_permitido(url, cfg['alvo'].get('hosts_permitidos') or []):
        raise ConfigInvalida(f'{url} nao esta em localhost nem em alvo.hosts_permitidos: pare e pergunte ao usuario')


def _checar_roteiro(cfg: dict, r) -> None:
    url = cfg['alvo']['url']
    _checar_host(url, cfg)
    for c in r.capitulos:
        for p in c.passos:
            alvo_abrir = p.acao.get('abrir')
            if alvo_abrir and not host_permitido(urljoin(url, alvo_abrir), cfg['alvo'].get('hosts_permitidos') or []):
                raise ConfigInvalida(f'passo {p.id}: abrir {alvo_abrir} sai do host permitido')


def _node(script: str, plano: dict, dir_plano: Path) -> int:
    dir_plano.mkdir(parents=True, exist_ok=True)
    arq = dir_plano / f'{Path(script).stem}.json'
    arq.write_text(json.dumps(plano), encoding='utf-8')
    return subprocess.run(['node', str(AQUI / script), str(arq)]).returncode


def sessao_path(raiz: Path, cfg: dict) -> Path:
    host = urlparse(cfg['alvo']['url']).hostname or 'local'
    return raiz / 'docs/demos/.auth' / f'{host}.json'


def sessao(raiz: Path, cfg: dict) -> Path | None:
    """Sessão para gravar: a salva (codegen ou login anterior) tem prioridade; só loga se não houver."""
    destino = sessao_path(raiz, cfg)
    if destino.exists():
        return destino
    if cfg['alvo'].get('login'):
        return login(raiz, cfg)
    return None


def login(raiz: Path, cfg: dict) -> Path:
    alvo = cfg['alvo']
    lg = alvo.get('login')
    destino = sessao_path(raiz, cfg)
    if not lg:
        raise ConfigInvalida('sem bloco alvo.login: gere a sessao com '
                             f'npx playwright@{PW_VERSAO} codegen --save-storage={destino.relative_to(raiz)} {alvo["url"]}')
    url_login = lg.get('url', '')
    url_login = url_login if urlparse(url_login).scheme else alvo['url'].rstrip('/') + url_login
    _checar_host(alvo['url'], cfg)
    _checar_host(url_login, cfg)
    cred = ler_env(raiz, [lg['usuario_env'], lg['senha_env']])
    destino.parent.mkdir(parents=True, exist_ok=True)
    plano = {'url': url_login, 'campos': lg['campos'],
             'usuario': cred[lg['usuario_env']], 'senha': cred[lg['senha_env']],
             'destino': str(destino)}
    dir_plano = raiz / 'docs/demos/.tmp'
    try:
        codigo = _node('login.mjs', plano, dir_plano)
    finally:
        (dir_plano / 'login.json').unlink(missing_ok=True)
    if codigo != 0:
        destino.unlink(missing_ok=True)
        if codigo == 2:
            raise ConfigInvalida('login falhou: continua na tela de login; confira o .env e os campos')
        raise ConfigInvalida('login falhou: confira o .env e os campos, ou gere a sessao com '
                             f'npx playwright@{PW_VERSAO} codegen --save-storage={destino.relative_to(raiz)} {alvo["url"]}')
    return destino


def _antes(raiz: Path, cfg: dict) -> None:
    cmd = cfg.get('antes_de_gravar')
    if cmd:
        subprocess.run(cmd, shell=True, cwd=raiz, check=True)


def _plano_base(raiz, cfg, r, modo, saida, duracoes):
    url = cfg['alvo']['url']
    _checar_roteiro(cfg, r)
    sess = sessao(raiz, cfg)
    passos = [{'id': p.id, 'capitulo': i, 'acao': p.acao, 'duracao_fala': duracoes.get(p.id, 0.3)}
              for i, c in enumerate(r.capitulos) for p in c.passos]
    return {'url': url, 'modo': modo, 'saida': str(saida),
            'storage_state': str(sess) if sess else None,
            'mascarar': r.mascarar, 'tela': cfg['tela'], 'passos': passos,
            'hosts_permitidos': [*HOSTS_LOCAIS, *(cfg['alvo'].get('hosts_permitidos') or [])]}


def ensaiar(raiz: Path, roteiro_path: Path) -> int:
    cfg = carregar_config(raiz)
    r = expandir(carregar(roteiro_path), 'ensaio' + secrets.token_hex(2))
    _checar_roteiro(cfg, r)
    _antes(raiz, cfg)
    saida = roteiro_path.parent / '.tmp/ensaio'
    shutil.rmtree(saida, ignore_errors=True)
    codigo = _node('gravar.mjs', _plano_base(raiz, cfg, r, 'ensaio', saida, {}), saida)
    if codigo != 0:
        print(_relatorio_erro(saida))
    return codigo


def _relatorio_erro(saida: Path) -> str:
    erro = saida / 'erro.json'
    if not erro.exists():
        raise GravacaoFalhou('a gravacao falhou sem relatorio: veja a saida acima')
    return erro.read_text(encoding='utf-8')


VOZES = {
    'thalita': {'motor': 'edge-tts', 'nome': 'pt-BR-ThalitaMultilingualNeural'},
    'francisca': {'motor': 'edge-tts', 'nome': 'pt-BR-FranciscaNeural', 'velocidade': '-5%'},
    'antonio': {'motor': 'edge-tts', 'nome': 'pt-BR-AntonioNeural', 'velocidade': '-8%', 'tom': '-2Hz'},
    'clonada': {'motor': 'chatterbox'},
}
VOZES['antonio-calmo'] = {**VOZES['antonio']}   # nome antigo, mantido para roteiros e comandos já salvos

# Ritmo escolhido na Fase 1, por cima da voz. Valores ajustados de ouvido pelo dono, frase a frase.
RITMOS = ('lento', 'normal', 'agil')
_RITMO_EDGE = {
    'pt-BR-FranciscaNeural': {'lento': ('-5%', ''), 'normal': ('+0%', ''), 'agil': ('+8%', '+2Hz')},
    'pt-BR-AntonioNeural': {'lento': ('-8%', '-2Hz'), 'normal': ('+0%', ''), 'agil': ('+6%', '+1Hz')},
}
_RITMO_EDGE_PADRAO = {'lento': ('-6%', ''), 'normal': ('+0%', ''), 'agil': ('+7%', '+1Hz')}
_RITMO_CLONADA = {'lento': 1.0, 'normal': 1.12, 'agil': 1.22}


def aplicar_ritmo(voz: dict, ritmo: str | None) -> dict:
    if ritmo is None:
        return voz
    if ritmo not in RITMOS:
        raise ConfigInvalida(f'ritmo {ritmo} desconhecido; use: {", ".join(RITMOS)}')
    voz = {k: v for k, v in voz.items() if k not in ('velocidade', 'tom', 'ritmo')}
    if voz['motor'] == 'chatterbox':
        return {**voz, 'ritmo': _RITMO_CLONADA[ritmo]}
    if voz['motor'] == 'edge-tts':
        velocidade, tom = _RITMO_EDGE.get(voz.get('nome'), _RITMO_EDGE_PADRAO)[ritmo]
        return {**voz, 'velocidade': velocidade, **({'tom': tom} if tom else {})}
    return voz


def escolher_voz(cfg_voz: dict, preset: str | None, ritmo: str | None = None) -> dict:
    if preset is None:
        return aplicar_ritmo(dict(cfg_voz), ritmo)
    if preset not in VOZES:
        raise ConfigInvalida(f'voz {preset} desconhecida; use: {", ".join(VOZES)}')
    base = {k: v for k, v in cfg_voz.items() if k == 'amostra'}
    return aplicar_ritmo({**base, **VOZES[preset]}, ritmo)


def _avisar_multilingue(voz: dict) -> None:
    if 'Multilingual' in str(voz.get('nome', '')):
        print('aviso: voz multilingue; palavras estrangeiras podem sair com sotaque. '
              'Para portugues do Brasil puro use --voz francisca ou antonio', file=sys.stderr)


def gravar(raiz: Path, roteiro_path: Path, voz_clonada: bool = False, teste_flash: bool = False,
           voz_preset: str | None = None, manter_tmp: bool = False, guia: bool = True,
           ritmo: str | None = None) -> Path:
    cfg = carregar_config(raiz)
    demo = roteiro_path.parent
    r = expandir(carregar(roteiro_path), secrets.token_hex(2))
    _checar_roteiro(cfg, r)
    tmp = demo / '.tmp'
    shutil.rmtree(tmp, ignore_errors=True)
    if not guia:
        tmp.mkdir(parents=True)
        (tmp / 'entrega.json').write_text(json.dumps({'guia': False}), encoding='utf-8')
    voz = escolher_voz(cfg['voz'], 'clonada' if voz_clonada else voz_preset, ritmo)
    _avisar_multilingue(voz)
    duracoes = {}
    for c in r.capitulos:
        for p in c.passos:
            wav, duracoes[p.id] = voz_em_cache(demo / '.vozes', voz, falada(p.fala), gerar_voz)
            destino = tmp / 'falas' / f'{p.id}.wav'
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy(wav, destino)
    _antes(raiz, cfg)
    modo = 'teste-flash' if teste_flash else 'gravar'
    if _node('gravar.mjs', _plano_base(raiz, cfg, r, modo, tmp, duracoes), tmp) != 0:
        raise GravacaoFalhou(_relatorio_erro(tmp))
    montar_demo(roteiro_path, r, guia)
    tempos = json.loads((tmp / 'tempos.json').read_text(encoding='utf-8'))
    tela = json.loads((tmp / 'tela.json').read_text(encoding='utf-8'))
    if tela['client_width'] != tela['largura']:
        print(f'aviso: a pagina renderizou com {tela["client_width"]} px numa tela de {tela["largura"]} px '
              '(no mobile, falta <meta name="viewport"> no sistema); o video sai reduzido')
    silencios = [p['id'] for p in tempos['passos'] if (p['fim_ms'] - p['inicio_ms']) / 1000 - duracoes[p['id']] > 3]
    if silencios:
        print(f'aviso: passos com mais de 3 s de silencio: {", ".join(silencios)}')
    if not manter_tmp:
        shutil.rmtree(tmp)
    return demo


def storyboard(raiz: Path, roteiro_path: Path, voz_preset: str | None = None, ritmo_fala: str | None = None) -> list[Path]:
    cfg = carregar_config(raiz)
    demo = roteiro_path.parent
    r = carregar(roteiro_path)
    if ensaiar(raiz, roteiro_path) != 0:
        raise GravacaoFalhou('o ensaio quebrou: corrija o roteiro antes do storyboard')
    voz = escolher_voz(cfg['voz'], voz_preset, ritmo_fala)
    _avisar_multilingue(voz)
    duracoes, estimado = {}, False
    for c in r.capitulos:
        for p in c.passos:
            try:
                duracoes[p.id] = voz_em_cache(demo / '.vozes', voz, falada(p.fala), gerar_voz)[1]
            except VozIndisponivel as e:
                if not estimado:
                    print(f'aviso: {e}; tempos de fala estimados pelo texto', file=sys.stderr)
                estimado = True
                duracoes[p.id] = estimar(p.fala)
    tempos = json.loads((demo / '.tmp/ensaio/tempos.json').read_text(encoding='utf-8'))
    ritmo = calcular_ritmo(tempos, duracoes, estimado)
    (demo / 'ritmo.json').write_text(json.dumps(ritmo, ensure_ascii=False, indent=2), encoding='utf-8')
    rotulo = (voz_preset or voz.get('nome') or voz['motor']) + (f' · {ritmo_fala}' if ritmo_fala else '')
    return gerar_pngs(demo, r, ritmo, rotulo)


def _falas_do_tmp(tmp: Path, r) -> dict:
    """Relê as falas já geradas em .tmp/falas, para remontar sem regravar."""
    falas = {}
    for c in r.capitulos:
        for p in c.passos:
            wav = tmp / 'falas' / f'{p.id}.wav'
            falas[p.id] = (wav, duracao(wav), p.fala)
    return falas


def montar_demo(roteiro_path: Path, r=None, guia: bool | None = None) -> Path:
    demo = roteiro_path.parent
    tmp = demo / '.tmp'
    r = r or carregar(roteiro_path)
    falas = _falas_do_tmp(tmp, r)
    tempos = json.loads((tmp / 'tempos.json').read_text(encoding='utf-8'))
    atrasos = montar(tmp, tempos, falas, demo / 'demo')
    (tmp / 'atrasos.json').write_text(json.dumps(atrasos), encoding='utf-8')
    (demo / 'passos').mkdir(exist_ok=True)
    for png in (tmp / 'passos').glob('[0-9][0-9].png'):
        shutil.copy(png, demo / 'passos' / png.name)
    videos_cap = []
    if len(r.capitulos) > 1:
        fim = tempos['passos'][-1]['fim_ms'] / 1000 - (tempos['t0_ms'] + tempos['flash_ms']) / 1000
        inicios = [min(atrasos[p.id] for p in c.passos) for c in r.capitulos]
        limites = [(f'{i + 1:02d}', ini, inicios[i + 1] if i + 1 < len(inicios) else fim)
                   for i, ini in enumerate(inicios)]
        cues = [(atrasos[i], atrasos[i] + falas[i][1], falas[i][2]) for i in falas]
        (demo / 'capitulos').mkdir(exist_ok=True)
        videos_cap = [f'capitulos/{p.name}'
                      for p in cortar_capitulos(demo / 'demo.mp4', cues, limites, demo / 'capitulos')]
    (tmp / 'capitulos.json').write_text(json.dumps(videos_cap), encoding='utf-8')
    return documentar_demo(roteiro_path, r, guia)


def _entrega_com_guia(demo: Path, guia: bool | None) -> bool:
    """Flag explícita vence; sem ela, vale o que o gravar deixou em .tmp/entrega.json."""
    if guia is not None:
        return guia
    arq = demo / '.tmp/entrega.json'
    return json.loads(arq.read_text(encoding='utf-8')).get('guia', True) if arq.exists() else True


def documentar_demo(roteiro_path: Path, r=None, guia: bool | None = None) -> Path:
    demo = roteiro_path.parent
    r = r or carregar(roteiro_path)
    if _entrega_com_guia(demo, guia):
        atrasos = json.loads((demo / '.tmp/atrasos.json').read_text(encoding='utf-8'))
        caps = demo / '.tmp/capitulos.json'
        videos_cap = json.loads(caps.read_text(encoding='utf-8')) if caps.exists() else []
        gerar_pdf(gerar_guia(demo, r, atrasos, videos_cap))
    try:
        registrar(demo, r)
        gerar_indice(raiz_demos(demo))
    except ForaDeDemos:
        gerar_indice(demo.parent)
    return demo


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog='screencast.py')
    ap.add_argument('comando', choices=['preparar', 'login', 'ensaiar', 'gravar', 'montar', 'documentar', 'indice', 'storyboard', 'pasta'])
    ap.add_argument('--raiz', type=Path, default=Path.cwd())
    ap.add_argument('--roteiro', type=Path)
    ap.add_argument('--voz-clonada', action='store_true')
    ap.add_argument('--voz', choices=list(VOZES), help='escolhe a voz na hora, por cima do config.yml')
    ap.add_argument('--ritmo', choices=list(RITMOS), help='ritmo da fala: lento, normal ou agil (por cima da voz)')
    ap.add_argument('--teste-flash', action='store_true')
    ap.add_argument('--tipo')
    ap.add_argument('--slug')
    ap.add_argument('--modulo')
    ap.add_argument('--de', type=Path)
    ap.add_argument('--manter-tmp', action='store_true', help='nao apaga .tmp/ depois de gravar (para remontar)')
    ap.add_argument('--sem-guia', action='store_true', help='entrega so o video, sem guia HTML e PDF')
    a = ap.parse_args(argv)
    if a.comando in ('ensaiar', 'gravar', 'montar', 'documentar', 'storyboard') and a.roteiro is None:
        ap.error(f'--roteiro e obrigatorio para {a.comando}')
    raiz = a.raiz.resolve()
    try:
        if a.comando == 'preparar':
            print('\n'.join(preparar(raiz)) or 'ja estava preparado')
            if a.voz_clonada:
                subprocess.run([str(CACHE / 'venv/bin/pip'), 'install', '-q', 'chatterbox-tts', 'setuptools<81'], check=True)
                print('chatterbox instalado')
        elif a.comando == 'login':
            print(login(raiz, carregar_config(raiz)).relative_to(raiz))
        elif a.comando == 'ensaiar':
            return ensaiar(raiz, a.roteiro.resolve())
        elif a.comando == 'gravar':
            print(gravar(raiz, a.roteiro.resolve(), a.voz_clonada, a.teste_flash, a.voz, a.manter_tmp,
                         guia=not a.sem_guia, ritmo=a.ritmo).relative_to(raiz))
        elif a.comando == 'montar':
            print(montar_demo(a.roteiro.resolve(), guia=False if a.sem_guia else None).relative_to(raiz))
        elif a.comando == 'documentar':
            print(documentar_demo(a.roteiro.resolve(), guia=False if a.sem_guia else None).relative_to(raiz))
        elif a.comando == 'storyboard':
            for png in storyboard(raiz, a.roteiro.resolve(), a.voz, a.ritmo):
                print(png.relative_to(raiz))
        elif a.comando == 'pasta':
            if not (a.tipo and a.slug):
                ap.error('pasta precisa de --tipo e --slug')
            print(pasta_demo(raiz, a.tipo, a.slug, a.modulo, a.de.resolve() if a.de else None).relative_to(raiz))
        else:
            print(gerar_indice(raiz / 'docs/demos').relative_to(raiz))
    except (ConfigInvalida, ManifestoCorrompido) as e:
        print(f'erro: {e}', file=sys.stderr)
        return 1
    except (VozIndisponivel, RoteiroInvalido, GravacaoFalhou) as e:
        print(f'erro: {e}', file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())
