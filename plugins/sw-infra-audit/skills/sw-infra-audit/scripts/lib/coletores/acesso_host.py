"""Lê num servidor, por SSH, o que dá poder sobre ele: chaves, tarefas agendadas, portas e containers.

Cada conexão custa segundos, então o que dá para juntar vai num comando só. O conteúdo das tarefas nunca sai do servidor.
"""
import json

from lib import acesso_novo, catalogo_host, runner
from lib.orcamento import Prazo

# só nestes a saída pela metade vale: o resto do stderr diz o que faltou
PELA_METADE = {"chaves_linhas", "tarefas_cron", "tarefas_systemd", "containers_poderes"}
PRAZO = 60          # segundos para o servidor inteiro, à parte do prazo dos logins
DESCONHECIDO = "o servidor respondeu algo que a skill não conhece"
RESTRITO = "a chave só executa o script do servidor: libere nele esta leitura"


def ler(alvo, contexto):
    catalogo = catalogo_host.carregar()
    prazo = Prazo(PRAZO)

    def rodar(chave, **vagas):
        """(saída ou None, stderr, código, motivo se a leitura não servir)."""
        if prazo.esgotado():
            return None, "", None, f"a leitura passou de {PRAZO} segundos"
        erros, parcial = [], []
        comando = catalogo["moldes" if vagas else "comandos"][chave]
        saida = runner.run_ssh(alvo["ssh_destino"], alvo.get("porta"), comando, prazo.timeout(contexto["timeout"]), erros,
                               vagas=vagas or None, parcial=parcial if chave in PELA_METADE else None)
        if saida is None:
            codigo = erros[-1].get("codigo") if erros else None
            return None, "", codigo, RESTRITO if alvo.get("acesso_restrito") else "o comando falhou ou demorou demais"
        erro, codigo = parcial or ("", 0)
        return saida, erro, codigo, (RESTRITO if alvo.get("acesso_restrito") else DESCONHECIDO) if chave in PELA_METADE else None

    maquina = (rodar("maquina")[0] or "").strip()
    lido = {"maquina": acesso_novo.identificar(maquina) if maquina else None, "faltas": [], "contas": None, "fontes": {}}
    if not maquina:
        lido["faltas"].append("não deu para ver o nome do servidor, que diz quais containers são do cluster")
    _chaves(rodar, lido)
    lido["fontes"]["tarefas"] = _tarefas(rodar)
    lido["fontes"]["portas"], lido["fontes"]["containers"] = _portas_e_containers(rodar)
    return lido


def _chaves(rodar, lido):
    lidas = lido["fontes"]["chaves"] = {}
    saida, _, _, falha = rodar("contas")
    if saida is None:
        lido["faltas"].append(f"não deu para ver as chaves de acesso ({falha})")
        return
    contas = acesso_novo.contas(saida)
    lido["contas"] = sorted(acesso_novo.identificar(conta) for conta, _ in contas)
    modelos, faltas = acesso_novo.onde_ficam_as_chaves(rodar("ssh_config")[0])
    lido["faltas"] += faltas
    arquivos = {acesso_novo.identificar(conta): [acesso_novo.caminho_das_chaves(m, conta, pasta) for m in modelos] for conta, pasta in contas}
    todos = sorted({a for lista in arquivos.values() for a in lista if a})
    if not todos:
        lidas |= {conta: acesso_novo.escopo("nao", "caminho das chaves fora do padrão") if lista else acesso_novo.escopo()
                  for conta, lista in arquivos.items()}
        return
    saida, stderr, _, falha = rodar("chaves_linhas", arquivos_de_chaves=todos)
    erros, entendi = acesso_novo.erros_por_caminho(stderr)
    linhas = {a: int(n) for a, _, n in (linha.rpartition(":") for linha in acesso_novo.linhas(saida)) if n.isdigit()}
    por_arquivo = {}
    for arquivo in todos:
        if saida is None or not entendi:
            por_arquivo[arquivo] = ("nao", falha, {})
        elif arquivo not in linhas:
            por_arquivo[arquivo] = ("sim", None, {}) if erros.get(arquivo) == "ausente" else ("nao", acesso_novo.SEM_PERMISSAO, {})
        elif not linhas[arquivo]:
            por_arquivo[arquivo] = ("sim", None, {})
        else:
            texto, _, codigo, falha_da_chave = rodar("chaves_impressoes", arquivo_de_chaves=arquivo)
            itens = acesso_novo.impressoes(texto)
            if texto is None or not itens:
                por_arquivo[arquivo] = ("nao", "formato não reconhecido" if codigo == 255 else falha_da_chave or "formato não reconhecido", {})
            else:
                # a chave repetida no arquivo sai em duas linhas, então conta linha, e não item
                inteiro = len(acesso_novo.linhas(texto)) >= linhas[arquivo]
                por_arquivo[arquivo] = ("sim" if inteiro else "parte", None if inteiro else "uma linha do arquivo não é uma chave que a skill conheça", itens)
    for conta, lista in arquivos.items():
        partes = [por_arquivo[a] if a else ("nao", "caminho das chaves fora do padrão", {}) for a in lista]
        estados = {estado for estado, _, _ in partes}
        lidas[conta] = acesso_novo.escopo(estados.pop() if len(estados) == 1 else "parte" if estados else "sim",
                                      next((motivo for _, motivo, _ in partes if motivo), None),
                                      {c: i for _, _, itens in partes for c, i in itens.items()})


def _tarefas(rodar):
    lidas = {}
    for chave, pastas in (("tarefas_cron", acesso_novo.PASTAS[:-1]), ("tarefas_systemd", acesso_novo.PASTAS[-1:])):
        saida, stderr, codigo, falha = rodar(chave)
        lidas |= acesso_novo.tarefas(saida, stderr, saida is None or codigo != 0, pastas, falha)
    return lidas


def _portas_e_containers(rodar):
    abertas, _, _, falha_das_portas = rodar("portas")
    saida, _, codigo, falha = rodar("containers_soltos")
    linhas = [linha.split("\t") for linha in acesso_novo.linhas(saida)]
    if saida is not None and any(len(linha) != 4 for linha in linhas):
        saida, falha = None, DESCONHECIDO
    if saida is None:
        # 127: o servidor não tem Docker, e aí não há container para ver
        sem_docker = codigo == 127
        com_poder = dos_containers = acesso_novo.escopo() if sem_docker else acesso_novo.escopo("nao", falha)
        publicadas = set() if sem_docker else None
    else:
        vistos = _poderes(rodar, [linha[0] for linha in linhas]) if linhas else {}
        com_poder, dos_containers = acesso_novo.juntar_containers(
            [(nome, vistos.get(i, ""), texto, json.loads(servico)) for i, nome, texto, servico in linhas],
            [nome for i, nome, _, _ in linhas if i not in vistos])
        publicadas = {porta for _, _, texto, _ in linhas for porta, _ in acesso_novo.publicadas(texto)}
    servidor = acesso_novo.escopo("nao", falha_das_portas) if abertas is None else acesso_novo.portas(abertas, publicadas)
    return {"servidor": servidor, "containers": dos_containers}, {"containers": com_poder}


def _poderes(rodar, ids):
    vistos = {}
    for linha in acesso_novo.linhas(rodar("containers_poderes", containers=ids)[0]):
        i, privilegiado, pid, capacidades, montagens = linha.split("\t", 4)
        montagens = [{"type": m.get("Type"), "source": m.get("Source")} for m in json.loads(montagens) or []]
        vistos[i] = acesso_novo.poderes_do_container(privilegiado == "true", pid, json.loads(capacidades), montagens)
    return vistos
