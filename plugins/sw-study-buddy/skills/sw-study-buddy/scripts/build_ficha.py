#!/usr/bin/env python3
"""
Gera/atualiza uma FICHA (modos Explicar e Praticar) com a identidade visual compartilhada
(theme.py) e a casca comum (casca.py). A ficha e' um documento VIVO: a cada pedido, o fragmento de conteudo cresce
(novas secoes <h3>) e a pagina e' regenerada — com um INDICE lateral que aparece quando ha
2+ secoes (scroll-spy). Build idempotente: rode de novo apos editar o fragmento.
Com meta.json no --dir, a cor e o nome vêm do tema e o painel é regerado; sem ele, casca enxuta com --tema/--accent.

Kinds:
  explicar   -> <dir>/explicacoes/<slug>.html   (secoes <h3> viram indice lateral)
  praticar   -> <dir>/praticas/<slug>.html
  flashcards -> <dir>/revisoes/<slug>.html       (cards: <details class="flashcard"><summary>pergunta</summary>...)
  resumo     -> <dir>/resumos/<slug>.html        (resumo de sessao)
  exame      -> <dir>/exames/<slug>.html         (placar .exam-score + lista .exam-list ok/miss)
  mapa       -> <dir>/mapas/<slug>.html          (SVG inline com tokens do tema)
  glossario  -> <dir>/glossario/glossario.html   (LE de <dir>/glossario.json; sem --content)

Uso:
  python3 build_ficha.py --kind explicar --title "O que e closure?" \
      --content <fragmento.html> --dir <dir-do-tema-ou-scratch> [--tema "JavaScript"] [--accent "#2f6bf0"]
"""
import argparse
import html
import json
import os
import re
import sys
import unicodedata
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import theme  # noqa: E402
import figura  # noqa: E402
import tabela  # noqa: E402
import casca  # noqa: E402

LAYOUT = r"""
  main.wrap{padding:44px clamp(20px,4vw,64px) 96px;animation:rise .5s cubic-bezier(.2,.7,.2,1) both;}
  main.wrap h1{font:800 clamp(30px,4.2vw,38px)/1.12 var(--display);letter-spacing:-.025em;margin:8px 0 26px;}

  main[data-kind="flashcards"] .top{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,300px),1fr));gap:16px;align-items:start;}
  main[data-kind="flashcards"] .top>:not(details.flashcard){grid-column:1/-1;}
  main[data-kind="flashcards"] details.flashcard{margin:0;min-height:180px;border-radius:18px;transition:background .25s,color .25s;}
  main[data-kind="flashcards"] details.flashcard[open]{background:var(--accent-base);border-color:transparent;color:#fff;}
  main[data-kind="flashcards"] details.flashcard[open] *{color:inherit;}
  main[data-kind="flashcards"] details.flashcard[open] .body{border-color:rgba(255,255,255,.25);}

  main[data-kind="exame"] .exam-score b{display:grid;place-items:center;flex:none;width:104px;height:104px;border-radius:50%;
    background:#fff;color:var(--accent-base);font-size:34px;}

  .g-busca{display:block;margin:0 0 6px;}
  .g-busca input{width:100%;max-width:420px;padding:11px 14px;border:1px solid var(--line);border-radius:12px;background:var(--surface);
    color:var(--ink);font:15px var(--body);}
  .g-busca input:focus{outline:2px solid var(--accent);outline-offset:1px;}
  @media(prefers-reduced-motion:reduce){main.wrap,details.flashcard{animation:none;transition:none;}}
"""

BODY = r"""
<div class="c-app">
  %%BARRA%%
  <main class="wrap c-miolo" data-kind="%%KINDKEY%%">
    <span class="eyebrow">%%KIND%%</span>
    <h1>%%TITLE%%</h1>
    <div class="top">%%CONTENT%%</div>
    <div class="cta"><div class="lbl">Continuar no chat</div><div class="row">%%CTA%%</div></div>
  </main>
</div>
"""

JS = (
    "<script>{const _tl={};document.querySelectorAll('.casca a.c-ix').forEach(a=>{_tl[a.getAttribute('href').slice(1)]=a;});"
    "if('IntersectionObserver' in window){const o=new IntersectionObserver(es=>{es.forEach(e=>{if(e.isIntersecting){"
    "Object.values(_tl).forEach(a=>a.classList.remove('active'));const a=_tl[e.target.id];if(a)a.classList.add('active');}});},"
    "{rootMargin:'-20% 0px -70% 0px',threshold:0});document.querySelectorAll('.top h3[id]').forEach(s=>o.observe(s));}"
    "const _g=document.querySelector('[data-glo-busca]');if(_g)_g.addEventListener('input',()=>{const q=_g.value.toLowerCase();"
    "document.querySelectorAll('.glosslist li').forEach(li=>{li.hidden=!li.textContent.toLowerCase().includes(q);});});}</script>"
)

PAGE = (
    theme.head("%%TITLE%% — Study Buddy") + "\n%%SBMETA%%"
    + "\n<style>" + theme.TOKENS + theme.BASE + theme.BLOCKS + casca.CSS + LAYOUT
    + "</style>\n</head>\n<body>\n" + BODY + theme.JS + "\n" + casca.JS + "\n" + JS + "\n</body>\n</html>"
)

KIND_LABEL = {"explicar": "Explicação", "praticar": "Prática", "flashcards": "Flashcards",
              "resumo": "Resumo da sessão", "glossario": "Glossário", "exame": "Prova",
              "mapa": "Mapa do módulo"}
SUBDIR = {"explicar": "explicacoes", "praticar": "praticas", "flashcards": "revisoes",
          "resumo": "resumos", "glossario": "glossario", "exame": "exames", "mapa": "mapas"}
META_RE = re.compile(r'<meta name="sb-ficha" content="([^"]*)">')


def ler_meta(page, caminho):
    """Título e data de criação de uma ficha gerada; a ficha antiga, sem a meta, usa o <h1> e a data do arquivo."""
    m = META_RE.search(page)
    if m:
        return json.loads(html.unescape(m.group(1)))
    h1 = re.search(r"<h1>(.*?)</h1>", page, re.S)
    titulo = html.unescape(re.sub(r"<[^>]+>", "", h1.group(1))).strip() if h1 else os.path.basename(caminho)
    return {"titulo": titulo, "criado": date.fromtimestamp(os.path.getmtime(caminho)).isoformat()}


def _slug(s):
    s = re.sub(r"<[^>]+>", "", s)
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return (s or "ficha")[:60]


def _sections(content):
    """Da id a cada <h3> (secao) e devolve (html_com_ids, [(id, texto), ...]) p/ o indice."""
    secs, i = [], [0]

    def repl(m):
        i[0] += 1
        sid = f"sec-{i[0]}"
        attrs, inner = m.group(1) or "", m.group(2)
        secs.append((sid, re.sub(r"<[^>]+>", "", inner).strip()))
        return f'<h3 id="{sid}"{attrs}>{inner}</h3>'

    return re.sub(r"<h3([^>]*)>(.*?)</h3>", repl, content, flags=re.S), secs


def _cta(kind, title):
    t = title.replace("'", "")
    ctas = {
        "explicar": [("Praticar isto", f"Me dá uns exercícios sobre: {t}"),
                     ("Virar uma trilha", f"Quero aprender do zero o tema por trás de: {t} — monta uma trilha"),
                     ("Aprofundar", f"Aprofunda mais: {t}")],
        "praticar": [("Corrigir minha resposta", "Corrige minha resposta do desafio (vou colar abaixo)."),
                     ("Outro desafio", f"Me dá outro desafio sobre: {t}"),
                     ("Mudar a dificuldade", "Deixa o próximo desafio mais difícil (ou mais fácil).")],
        "flashcards": [("Me faz um quiz com estes flashcards", f"Me faz um quiz com os conceitos destes flashcards: {t}"),
                       ("Criar mais flashcards", f"Cria mais flashcards sobre: {t}"),
                       ("Revisar os fracos", "Quero revisar os pontos fracos (prática só dos fracos).")],
        "resumo": [("Praticar os pontos fracos", "Me dá prática só dos pontos fracos do resumo."),
                   ("Continuar a trilha", "Continua a trilha de onde parou."),
                   ("Revisar o tema (quiz)", f"Me faz um quiz de revisão sobre: {t}")],
        "glossario": [("Quiz do glossário", f"Testa-me com estes termos do glossário: {t}"),
                      ("Anotar um termo", "Quero anotar um termo no glossário (vou passar o termo e a definição)."),
                      ("Revisar o tema", f"Revisa o tema com um quiz: {t}")],
        "exame": [("Revisar as erradas", f"Reexplica os itens que errei na prova: {t}"),
                  ("Praticar os fracos", "Me dá prática só dos pontos fracos desta prova."),
                  ("Provar de novo", f"Reaplica a prova: {t}")],
        "mapa": [("Explicar o mapa", "Explica como as peças deste mapa se conectam, uma a uma."),
                 ("Quiz do módulo", "Me faz um quiz cobrindo todos os nós deste mapa."),
                 ("Aprofundar um nó", "Aprofunda um dos conceitos deste mapa (vou dizer qual).")],
    }
    return casca.copiar(ctas.get(kind, ctas["explicar"]))


def _glossario(d):
    path = os.path.join(d, "glossario.json")
    if not os.path.isfile(path):
        sys.exit(f"glossario.json nao encontrado em {d}")
    with open(path, encoding="utf-8") as f:
        terms = json.load(f)
    items = []
    for t in terms:
        top = f'<span class="topico">tópico {t["topico"]}</span>' if t.get("topico") else ""
        items.append(
            f'<li><span class="termo">{html.escape(str(t.get("termo", "")))}</span>{top}'
            f'<p>{t.get("def", "")}</p></li>'
        )
    busca = '<label class="g-busca"><input type="search" data-glo-busca placeholder="Buscar termo" aria-label="Buscar termo"></label>'
    return busca + f'<ul class="glosslist">{"".join(items)}</ul>'


def build(kind, title, content, d, tema, accent, nome=None):
    content, avisos = figura.expandir(content)
    content = tabela.rotular(content)
    for a in avisos:
        print(f"figura: {a}", file=sys.stderr)
    sub = os.path.join(d, SUBDIR[kind])
    os.makedirs(sub, exist_ok=True)
    content, secs = _sections(content)

    lado = ""
    if len(secs) >= 2:
        toc = "".join(f'<li><a class="c-ix" href="#{sid}">{html.escape(txt)}</a></li>' for sid, txt in secs)
        lado = f'<p class="c-parte">Nesta página</p><ol class="c-lista">{toc}</ol>'

    retrato = casca.tema_de(d)
    if retrato:
        cor = retrato["accent"]
        barra = casca.barra(retrato, "provas" if kind == "exame" else "material", lado, "../")
    else:
        cor = casca.cor(accent)
        barra = casca.barra({"titulo": tema or "Study Buddy", "nivel": KIND_LABEL[kind]}, None, lado, "../")

    out = os.path.join(sub, nome or ("glossario.html" if kind == "glossario" else _slug(title) + ".html"))
    if os.path.isfile(out):
        with open(out, encoding="utf-8") as f:
            criado = ler_meta(f.read(), out)["criado"]
    else:
        criado = date.today().isoformat()
    sbmeta = html.escape(json.dumps({"titulo": title, "criado": criado}, ensure_ascii=False))

    page = PAGE
    for k, v in {
        "%%SBMETA%%": f'<meta name="sb-ficha" content="{sbmeta}">',
        "%%TITLE%%": html.escape(title),
        "%%ACCENT%%": cor,
        "%%KINDKEY%%": kind,
        "%%KIND%%": KIND_LABEL.get(kind, kind),
        "%%BARRA%%": barra,
        "%%CONTENT%%": content,
        "%%CTA%%": _cta(kind, title),
    }.items():
        page = page.replace(k, v)

    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    print(out)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", required=True,
                    choices=["explicar", "praticar", "flashcards", "resumo", "glossario", "exame", "mapa"])
    ap.add_argument("--title", required=True, help="a pergunta (explicar) ou o foco (praticar)")
    ap.add_argument("--content", default="", help="caminho do fragmento HTML (necessario p/ todos os kinds, exceto glossario)")
    ap.add_argument("--dir", required=True, help="dir do tema (com meta.json) ou scratch, para a dúvida avulsa")
    ap.add_argument("--tema", default="", help="nome mostrado na casca da dúvida avulsa (com meta.json vale o do tema)")
    ap.add_argument("--accent", default=casca.COR_PADRAO, help="cor da dúvida avulsa (com meta.json vale a do tema)")
    args = ap.parse_args()
    d = os.path.expanduser(args.dir)
    if args.kind == "glossario":
        content = _glossario(d)
    else:
        cpath = os.path.expanduser(args.content)
        if not os.path.isfile(cpath):
            sys.exit(f"fragmento nao encontrado: {cpath}")
        with open(cpath, encoding="utf-8") as f:
            content = f.read()
    build(args.kind, args.title, content, d, args.tema, args.accent)
    if casca.tema_de(d):
        import build_study_page  # aqui, e não no topo: build_study_page importa painel, que importa este módulo
        build_study_page.build(d)
