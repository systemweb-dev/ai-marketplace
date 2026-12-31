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
    "invasao": "Quem tentou entrar nos servidores ou pegar arquivo secreto nos sites nos últimos 7 dias, o que passou a dar acesso a eles e o que fazer.",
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
    "invasao": (("SSH", r"\bSSH\b", "A porta por onde se administra um servidor."),
                ("Endereço IP", r"endereço|\d+\.\d+\.\d+\.\d+", "O número que identifica quem se conectou."),
                ("Chave", r"\bchave", "Arquivo que substitui a senha e não dá para adivinhar."),
                ("Tarefa agendada", r"tarefas? agendada", "Programa que o servidor roda sozinho, na hora marcada."),
                ("Porta", r"\bporta\b", "Entrada de rede do servidor.")),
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
