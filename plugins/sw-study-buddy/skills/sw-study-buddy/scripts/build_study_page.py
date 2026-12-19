#!/usr/bin/env python3
"""
Monta a "apostila viva" de um TEMA como UMA PAGINA POR TOPICO (modo Aprender):
  <dir>/meta.json          -> ver estrutura abaixo
  <dir>/topicos/NN.html    -> fragmento HTML do CONTEUDO de cada TOPICO (so o miolo)

Gera:
  <dir>/topico-<seq>.html  -> uma pagina por topico COM conteudo (casca comum de casca.py,
                              hero, conteudo, e navegacao anterior/proximo)
  <dir>/estudo.html        -> porta de entrada: o painel do tema

Identidade visual compartilhada em theme.py (tokens/base/blocos). Aqui fica so o LAYOUT
da apostila (barra lateral de scripts/casca.py com a trilha do módulo, paginação).

Hierarquia: TEMA -> MODULO (fase) -> TOPICO (item de estudo = uma pagina).
meta.json:
  { "title","level","known","depth","accent",
    "modules":[ {"n":1,"title":"Fundamentos","topics":[
        {"title":"Setup + primeiro programa","status":"current"} ]} ] }
Topicos numerados globalmente (1..N) na ordem; fragmento = topicos/<seq>.html.
status: "done" | "current" | "pending".

Campos de retencao (opcionais, escritos SÓ por review.py — nunca à mão):
  "reviews":[{concept,topic,due,interval,strength}], "fracos":[{concept,topic,fails,last}],
  "exams":[{module,date,score,total,missed[]}], "streak":{count,best,last}, "xp":N
  -> viram o retrato da barra (dias, XP, revisões vencidas).
glossario.json (opcional): [{termo,def,topico}] -> ficha em glossario/glossario.html (aparece no Material do painel).
"""
import argparse
import html
import json
import os
import sys
from datetime import date

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import painel  # noqa: E402
import casca  # noqa: E402
import theme  # noqa: E402
import figura  # noqa: E402
import tabela  # noqa: E402

LAYOUT = r"""
  .read{padding:40px clamp(20px,4vw,64px) 96px;}
  .top{animation:rise .5s cubic-bezier(.22,1,.36,1) both;}

  .paginate{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin:52px 0 0;}
  .pg{display:flex;flex-direction:column;gap:5px;padding:20px 22px;border:1px solid var(--line);border-radius:20px;text-decoration:none;
    background:var(--surface);transition:border-color .16s,transform .16s;}
  .pg.next{align-items:flex-end;text-align:right;}
  a.pg:hover{border-color:color-mix(in oklab,var(--accent),transparent 50%);transform:translateY(-2px);}
  .pg.next:not(.empty):not(.teaser){background:var(--accent-base);border-color:transparent;}
  .pg.next:not(.empty):not(.teaser) .dir,.pg.next:not(.empty):not(.teaser) .tt{color:#fff;}
  .pg .dir{font:600 12px/1.4 var(--display);letter-spacing:.07em;text-transform:uppercase;color:var(--accent-dk);}
  .pg .tt{font-family:var(--display);font-weight:700;font-size:17px;color:var(--ink);letter-spacing:-.01em;}
  .pg.empty{opacity:.45;pointer-events:none;} .pg.teaser{cursor:default;} .pg.teaser .tt{color:var(--muted);}
  @media(max-width:600px){.paginate{grid-template-columns:1fr;}.pg.next{align-items:flex-start;text-align:left;}}
"""

BODY = r"""
<div class="c-app">
  %%BARRA%%
  <main class="c-miolo">
    <article class="read">
      <section class="top">%%CONTENT%%</section>
      %%PAGINATE%%
      <div class="cta"><div class="lbl">Perguntar no chat</div><div class="row">%%CTA%%</div></div>
    </article>
  </main>
</div>
"""

PERGUNTAS = [("Me explica de outro jeito", "Não entendi um trecho deste tópico — me explica de outro jeito."),
             ("Me dá um exercício pra fixar", "Me dá um exercício pra fixar este tópico."),
             ("Roda um exemplo pra mim", "Roda um exemplo deste tópico pra mim e mostra a saída.")]

PAGE = (
    theme.head("%%PTITLE%% — %%TITLE%%")
    + "\n<style>" + theme.TOKENS + theme.BASE + theme.BLOCKS + casca.CSS + LAYOUT
    + "</style>\n</head>\n<body>\n" + BODY + theme.JS + "\n" + casca.JS + "\n</body>\n</html>"
)


def _lado(grupo, have, atual):
    """A trilha do módulo do tópico aberto, para a parte da página na barra."""
    itens = []
    for t in grupo["topics"]:
        s = t["seq"]
        cls = f'c-tr {t["status"]}' + (" atual" if s == atual else "")
        rot = f'<i>{s:02d}</i><span>{html.escape(t["title"])}</span>'
        itens.append(f'<li><a class="{cls}" href="topico-{s}.html">{rot}</a></li>' if s in have
                     else f'<li><span class="{cls}" title="ainda não escrito">{rot}</span></li>')
    return (f'<p class="c-parte">Módulo {int(grupo["n"]):02d}: {html.escape(grupo["title"])}</p>'
            f'<ol class="c-lista">{"".join(itens)}</ol>')


def build(d):
    with open(os.path.join(d, "meta.json"), encoding="utf-8") as f:
        meta = json.load(f)

    groups, seq = [], 0
    for mi, m in enumerate(meta.get("modules", []), 1):
        gt = []
        for t in m.get("topics", []):
            seq += 1
            gt.append({"seq": seq, "title": t.get("title", ""),
                       "status": t.get("status", "pending"), "mod": m.get("title", ""), "grupo": len(groups)})
        groups.append({"n": m.get("n", mi), "title": m.get("title", ""), "topics": gt})
    all_t = [t for g in groups for t in g["topics"]]
    total = len(all_t)

    topdir = os.path.join(d, "topicos")
    frags = {}
    if os.path.isdir(topdir):
        for fn in sorted(os.listdir(topdir)):
            if fn.endswith(".html"):
                frags[int(fn.split(".")[0])] = open(os.path.join(topdir, fn), encoding="utf-8").read()
    have = set(frags)
    content_seqs = [t["seq"] for t in all_t if t["seq"] in have]
    by_seq = {t["seq"]: t for t in all_t}

    title_esc = html.escape(meta.get("title", "Estudo"))
    accent = casca.cor(meta.get("accent"))
    tema = casca.tema_de(d)
    known = str(meta.get("known", "")).strip()
    base = {"%%TITLE%%": title_esc, "%%ACCENT%%": accent, "%%CTA%%": casca.copiar(PERGUNTAS)}

    written = []
    for i, s in enumerate(content_seqs):
        t = by_seq[s]
        frag, avisos = figura.expandir(frags[s])
        frag = tabela.rotular(frag)
        for a in avisos:
            print(f"figura: {a} (tópico {s:02d})", file=sys.stderr)
        rt = painel.tempo_leitura(frags[s])
        meta_row = [f'<span class="d"><b>Tópico {s:02d}</b> de {total}</span>',
                    '<span class="dotmark"></span>', f'<span class="d">~{rt} min de leitura</span>']
        if known:
            meta_row += ['<span class="dotmark"></span>', f'<span class="d">base <b>{html.escape(known)}</b></span>']
        hero = (f'<header class="hero"><span class="eyebrow">{html.escape(t["mod"])}</span>'
                f'<h2>{html.escape(t["title"])}</h2><div class="herometa">{"".join(meta_row)}</div></header>')
        content = hero + "\n" + frag

        prev_s = content_seqs[i - 1] if i > 0 else None
        if prev_s:
            pt = by_seq[prev_s]
            prev_html = (f'<a class="pg prev" href="topico-{prev_s}.html"><span class="dir">← Anterior</span>'
                         f'<span class="tt">{html.escape(pt["title"])}</span></a>')
        else:
            prev_html = '<span class="pg prev empty"><span class="dir">← Anterior</span><span class="tt">Início da trilha</span></span>'
        next_s = content_seqs[i + 1] if i + 1 < len(content_seqs) else None
        if next_s:
            nt = by_seq[next_s]
            next_html = (f'<a class="pg next" href="topico-{next_s}.html"><span class="dir">Próximo →</span>'
                         f'<span class="tt">{html.escape(nt["title"])}</span></a>')
        else:
            pend = next((x for x in all_t if x["seq"] > s and x["seq"] not in have), None)
            if pend:
                next_html = (f'<span class="pg next teaser"><span class="dir">Próximo · em breve</span>'
                             f'<span class="tt">{html.escape(pend["title"])}</span></span>')
            else:
                next_html = '<span class="pg next teaser"><span class="dir">Fim</span><span class="tt">✓ Trilha concluída</span></span>'

        page = PAGE
        repl = dict(base)
        repl["%%PTITLE%%"] = html.escape(t["title"])
        repl["%%BARRA%%"] = casca.barra(tema, "trilha", _lado(groups[t["grupo"]], have, s), "")
        repl["%%CONTENT%%"] = content
        repl["%%PAGINATE%%"] = f'<nav class="paginate">{prev_html}{next_html}</nav>'
        for k, v in repl.items():
            page = page.replace(k, v)
        out = os.path.join(d, f"topico-{s}.html")
        with open(out, "w", encoding="utf-8") as f:
            f.write(page)
        written.append(out)

    estudo = os.path.join(d, "estudo.html")
    with open(estudo, "w", encoding="utf-8") as f:
        f.write(painel.render(painel.dados(d, date.today()), accent))

    print(estudo)
    for w in written:
        print(w)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", required=True, help="diretorio do tema (com meta.json e topicos/)")
    args = ap.parse_args()
    d = os.path.expanduser(args.dir)
    if not os.path.isfile(os.path.join(d, "meta.json")):
        sys.exit(f"meta.json nao encontrado em {d}")
    build(d)
