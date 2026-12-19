#!/usr/bin/env python3
"""
Identidade visual compartilhada do Study Buddy.

Fonte CANONICA de tokens, base, blocos, fontes e JS comum — usada tanto pela apostila
(build_study_page.py, modo Aprender) quanto pelas fichas (build_ficha.py, Explicar/Praticar).
Mudou cor/fonte/estilo de bloco? Mude AQUI e os dois geradores acompanham.

A barra lateral comum fica em casca.py; o miolo de cada página fica em cada gerador.
A cor de accent entra via o placeholder %%ACCENT%% (cada gerador faz o .replace).
"""

FONTS = (
    '<link rel="preconnect" href="https://fonts.googleapis.com">'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>\n'
    '<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800'
    '&family=JetBrains+Mono:wght@400;500;700&display=swap" rel="stylesheet">\n'
    '<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/styles/atom-one-dark.min.css">\n'
    '<script src="https://cdnjs.cloudflare.com/ajax/libs/highlight.js/11.9.0/highlight.min.js"></script>'
)

# Aplica tema/estado salvos antes do render (evita flash). Le 'sb-theme'.
THEME_INIT = (
    "<script>(function(){try{var d=document.documentElement;"
    "if(localStorage.getItem('sb-theme')==='dark')d.dataset.theme='dark';"
    "}catch(e){}})();</script>"
)

# Tokens de cor/tipografia (claro + escuro). %%ACCENT%% e' substituido por cada gerador.
TOKENS = r"""
  :root{
    --bg:#f7f9fd;--bg2:#eef3fb;--surface:#ffffff;--tint:#eef2f9;
    --ink:#141d33;--ink-soft:#4c5772;--muted:#909cb4;--line:#e4eaf4;--line-soft:#eef2f8;
    --side:#f3f6fc;--side-line:#e3eaf5;
    --accent-base:%%ACCENT%%;
    --accent:var(--accent-base);
    --accent-2:color-mix(in oklab,var(--accent),#6a4ff2 36%);
    --accent-dk:color-mix(in oklab,var(--accent),#000 26%);
    --accent-lt:color-mix(in oklab,var(--accent),#fff 16%);
    --accent-wash:color-mix(in oklab,var(--accent),transparent 90%);
    --done:#2f9e7a;--code-bg:#0e1a30;--code-bg2:#13213c;--code-fg:#dde7f6;
    --r-in:#2f6bf0;--r-proc:#7c4dff;--r-out:#1d735a;--r-dado:#9a5408;
    --shadow:32,60,140;
    --display:'Plus Jakarta Sans',system-ui,sans-serif;--body:var(--display);--mono:var(--display);
    --code:'JetBrains Mono',ui-monospace,monospace;--warn:#b0701a;
  }
  html[data-theme="dark"]{
    --bg:#0c1220;--bg2:#080d18;--surface:#141c2e;--tint:#1b2439;
    --ink:#e9eef8;--ink-soft:#aab4c8;--muted:#6f7c95;--line:#26314a;--line-soft:#1c273e;
    --side:#0f1626;--side-line:#222e45;
    --accent:color-mix(in oklab,var(--accent-base),#fff 22%);
    --accent-2:color-mix(in oklab,var(--accent),#8a6ff7 32%);
    --accent-dk:color-mix(in oklab,var(--accent),#fff 30%);
    --accent-lt:color-mix(in oklab,var(--accent),#fff 14%);
    --accent-wash:color-mix(in oklab,var(--accent),transparent 84%);
    --done:#46c79a;--code-bg:#0a1120;--code-bg2:#0e1828;--code-fg:#dde7f6;
    --r-in:#7aa2ff;--r-proc:#ad92ff;--r-out:#46c79a;--r-dado:#f0a65a;--fig-sombra:.5;
    --shadow:0,0,0;--warn:#e0a24a;
  }
"""

# Reset + body + barra de leitura + keyframe/reduced-motion compartilhados.
BASE = r"""
  *,*::before,*::after{box-sizing:border-box;}
  html{scroll-behavior:smooth;scroll-padding-top:24px;}
  body{margin:0;color:var(--ink);font:16px/1.7 var(--body);letter-spacing:-.003em;
    background:radial-gradient(1000px 520px at 90% -12%,var(--accent-wash),transparent 56%),
      linear-gradient(180deg,var(--bg),var(--bg2));background-attachment:fixed;}
  button{font:inherit;color:inherit;}
  :focus-visible{outline:2px solid var(--accent);outline-offset:2px;}
  @keyframes rise{from{opacity:0;transform:translateY(10px);}to{opacity:1;transform:none;}}
  @media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important;}html{scroll-behavior:auto;}}
"""

# Cabecalho de conteudo (hero) + tipografia + os blocos reutilizaveis. Funcionam dentro de `.top`.
BLOCKS = r"""
  .hero{padding:10px 0 0;margin-bottom:6px;}
  .eyebrow{display:block;font:600 12px/1.4 var(--display);letter-spacing:.07em;text-transform:uppercase;color:var(--accent-dk);}
  .hero h2{font:800 clamp(30px,4.4vw,40px)/1.1 var(--display);letter-spacing:-.025em;margin:8px 0 10px;}
  .lede{font-size:19px;color:var(--ink-soft);margin:0 0 18px;max-width:52ch;}
  .herometa{display:flex;align-items:center;flex-wrap:wrap;gap:8px 14px;padding-bottom:20px;border-bottom:1px solid var(--line);
    font:500 13px/1.4 var(--display);color:var(--muted);}
  .herometa .d b{color:var(--ink-soft);font-weight:700;} .herometa .dotmark{width:5px;height:5px;border-radius:99px;background:var(--muted);}
  .top p{margin:18px 0;} .hero+p,.herometa+p{margin-top:24px;}
  .top ul,.top ol{padding-left:1.25em;} .top li{margin:6px 0;} .top li::marker{color:var(--accent);}
  .top code{font:500 .86em var(--code);background:var(--tint);padding:.12em .42em;border-radius:6px;color:var(--accent-dk);overflow-wrap:anywhere;}
  .top a{color:var(--accent-dk);font-weight:600;}
  .top h3{font:800 24px/1.2 var(--display);letter-spacing:-.02em;margin:48px 0 8px;}
  .top h4{font:700 18px/1.3 var(--display);margin:28px 0 6px;}

  .keyconcept{position:relative;margin:30px 0;padding:26px 28px;border-radius:20px;overflow:hidden;color:#fff;
    background:var(--accent-base);box-shadow:0 14px 34px color-mix(in oklab,var(--accent-base),transparent 80%);}
  .keyconcept::after{content:"";position:absolute;right:-60px;top:-60px;width:200px;height:200px;border-radius:50%;background:rgba(255,255,255,.08);}
  .keyconcept .label{position:relative;display:block;margin-bottom:8px;font:600 12px/1.4 var(--display);letter-spacing:.07em;text-transform:uppercase;opacity:.85;}
  .keyconcept p{position:relative;font:600 19px/1.55 var(--display);margin:0;}
  .keyconcept code{background:rgba(255,255,255,.18);color:#fff;}

  .codeblock{margin:26px 0;border-radius:16px;overflow:hidden;border:1px solid var(--line);}
  .codeblock__file{display:flex;align-items:center;gap:10px;padding:10px 16px;background:var(--surface);
    border-bottom:1px solid var(--line);font:600 13px/1.3 var(--display);color:var(--ink-soft);}
  .codeblock__file::before{content:"";width:8px;height:8px;border-radius:99px;background:var(--accent);}
  .codeblock pre{border-radius:0;}
  pre{margin:22px 0;background:var(--code-bg);color:var(--code-fg);padding:18px 20px;overflow-x:auto;border-radius:16px;}
  .top pre code,.codeblock pre code,pre code{font:14px/1.7 var(--code);background:none;border:0;padding:0;color:var(--code-fg);}
  .hljs{background:transparent;color:var(--code-fg);}

  .compare{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin:26px 0;}
  .compare__side{background:var(--surface);border:1px solid var(--line);border-radius:20px;overflow:hidden;}
  .compare__side.is-accent{border-color:color-mix(in oklab,var(--accent),transparent 45%);box-shadow:0 12px 30px color-mix(in oklab,var(--accent-base),transparent 88%);}
  .compare__head{padding:16px 20px 0;font:600 12px/1.4 var(--display);letter-spacing:.07em;text-transform:uppercase;color:var(--muted);}
  .compare__side.is-accent .compare__head{color:var(--accent-dk);}
  .compare__body{padding:2px 20px 16px;} .compare__body p{margin:10px 0;} .compare__body pre{margin:12px 0;border-radius:12px;}
  @media(max-width:640px){.compare{grid-template-columns:minmax(0,1fr);}}

  .callout{margin:26px 0;padding:16px 20px;border-radius:16px;border:1px solid transparent;
    background:color-mix(in oklab,var(--done),var(--surface) 88%);}
  .callout .label,.callout__label{display:flex;align-items:center;gap:8px;margin-bottom:4px;font:700 12px/1.4 var(--display);
    letter-spacing:.07em;text-transform:uppercase;color:var(--done);}
  .callout .label::before,.callout__label::before{content:"";width:8px;height:8px;border-radius:50%;background:currentColor;}
  .callout p{margin:0;}
  .callout.warning{background:color-mix(in oklab,var(--warn),var(--surface) 88%);} .callout.warning .label,.callout.warning .callout__label{color:var(--warn);}
  /* dica: mesma anatomia, outro tom — o bloco `.tip` é documentado em references/blocos.md */
  .callout.tip{background:var(--accent-wash);} .callout.tip .label,.callout.tip .callout__label{color:var(--accent-dk);}

  .exercise,.quiz{margin:30px 0;padding:24px 26px;background:var(--surface);border:1px solid var(--line);border-radius:20px;}
  .exercise .tag,.exercise__tag,.quiz__tag{display:inline-block;margin-bottom:12px;padding:4px 11px;border-radius:99px;font:700 11px/1.4 var(--display);
    letter-spacing:.07em;text-transform:uppercase;color:#fff;background:var(--accent-base);}
  .quiz__tag{background:var(--ink);color:var(--bg);}
  .exercise h4,.quiz h4{font:700 19px/1.35 var(--display);margin:0 0 6px;} .exercise ol{margin:0;padding-left:1.2em;} .exercise li{margin:6px 0;}
  .quiz ol.options{list-style:none;padding:0;margin:14px 0 0;counter-reset:opt;display:flex;flex-direction:column;gap:8px;}
  .quiz ol.options li{counter-increment:opt;position:relative;margin:0;padding:12px 14px 12px 50px;border:1px solid var(--line);border-radius:12px;background:var(--surface);font-weight:500;}
  .quiz ol.options li::before{content:counter(opt,upper-alpha);position:absolute;left:12px;top:50%;transform:translateY(-50%);width:26px;height:26px;border-radius:50%;
    background:var(--tint);display:grid;place-items:center;font:700 12px/1 var(--display);color:var(--ink-soft);}

  details.hint{margin:16px 0;border:1px solid var(--line);border-radius:14px;background:var(--surface);overflow:hidden;}
  details.hint>summary{cursor:pointer;list-style:none;padding:13px 18px;font:700 14px/1.3 var(--display);color:var(--accent-dk);display:flex;align-items:center;gap:9px;}
  details.hint>summary::-webkit-details-marker{display:none;}
  details.hint>summary::before{content:"▸";transition:transform .2s;color:var(--accent);} details.hint[open]>summary::before{transform:rotate(90deg);}
  details.hint .body{padding:0 18px 14px;} details.hint .body p{margin:8px 0;}

  .flashcards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,280px),1fr));gap:14px;margin:24px 0;}
  details.flashcard{border:1px solid var(--line);border-radius:18px;background:var(--surface);overflow:hidden;transition:border-color .15s;}
  details.flashcard>summary{cursor:pointer;list-style:none;display:flex;justify-content:space-between;gap:12px;padding:18px 20px;font:700 16px/1.4 var(--display);color:var(--ink);}
  details.flashcard>summary::-webkit-details-marker{display:none;}
  details.flashcard>summary::after{content:"?";flex:none;width:26px;height:26px;border-radius:50%;display:grid;place-items:center;
    font:700 12px/1 var(--display);color:var(--accent-dk);background:var(--accent-wash);}
  details.flashcard[open]{border-color:color-mix(in oklab,var(--accent),transparent 45%);}
  details.flashcard[open]>summary::after{content:"✓";color:#fff;background:var(--accent-base);}
  details.flashcard .body{margin:0 20px;padding:2px 0 16px;border-top:1px solid var(--line-soft);}
  details.flashcard .body p{margin:10px 0;}

  .exam-score{display:flex;align-items:center;gap:18px;margin:24px 0;padding:22px 26px;border-radius:20px;color:#fff;background:var(--accent-base);}
  .exam-score b{font:800 46px/1 var(--display);letter-spacing:-.03em;}
  .exam-score span{font:600 12px/1.5 var(--display);letter-spacing:.07em;text-transform:uppercase;opacity:.85;}
  ul.exam-list{list-style:none;margin:18px 0;padding:0;display:flex;flex-direction:column;gap:8px;}
  ul.exam-list li{position:relative;margin:0;padding:12px 14px 12px 48px;border:1px solid var(--line);border-radius:14px;background:var(--surface);}
  ul.exam-list li::before{position:absolute;left:14px;top:13px;width:22px;height:22px;border-radius:50%;display:grid;place-items:center;font:700 12px/1 var(--display);}
  ul.exam-list li.ok::before{content:"✓";color:var(--done);background:color-mix(in oklab,var(--done),transparent 82%);}
  ul.exam-list li.miss{background:color-mix(in oklab,var(--warn),var(--surface) 92%);border-color:color-mix(in oklab,var(--warn),transparent 60%);}
  ul.exam-list li.miss::before{content:"✕";color:var(--warn);background:color-mix(in oklab,var(--warn),transparent 82%);}
  ul.exam-list li small{display:block;font:500 13px/1.5 var(--display);color:var(--muted);margin-top:2px;}

  .glosslist{list-style:none;margin:22px 0;padding:0;display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,280px),1fr));gap:14px;}
  .glosslist li{margin:0;padding:18px 20px;border:1px solid var(--line);border-radius:20px;background:var(--surface);}
  .glosslist .termo{font:800 19px/1.3 var(--display);color:var(--ink);}
  .glosslist .topico{margin-left:8px;padding:2px 8px;border-radius:99px;background:var(--accent-wash);font:700 11px/1.4 var(--display);color:var(--accent-dk);}
  .glosslist p{margin:6px 0 0;color:var(--ink-soft);font-size:15px;}

  .map{margin:24px 0;padding:22px;border:1px solid var(--line);border-radius:20px;background:var(--surface);overflow-x:auto;}
  .map svg{display:block;width:100%;height:auto;min-width:560px;}
  .fig{margin:24px 0;padding:20px;border:1px solid var(--line);border-radius:20px;background:var(--surface);overflow-x:auto;}
  .fig svg{display:block;margin:0 auto;max-width:100%;height:auto;}
  .fig figcaption{margin-top:12px;text-align:center;font:600 14px/1.4 var(--display);color:var(--ink-soft);}
  .tab{margin:24px 0;border:1px solid var(--line);border-radius:16px;background:var(--surface);overflow:hidden;}
  .tab table{width:100%;border-collapse:collapse;font:500 15px/1.5 var(--display);color:var(--ink);}
  .tab th{font:800 11px/1.3 var(--display);letter-spacing:.08em;text-transform:uppercase;color:var(--muted);text-align:left;padding:14px 16px;background:color-mix(in oklab,var(--accent),transparent 94%);border-bottom:1px solid var(--line);}
  .tab td{padding:14px 16px;vertical-align:top;border-bottom:1px solid var(--line);}
  .tab tr:last-child td{border-bottom:0;}
  .tab tbody tr:nth-child(even) td{background:color-mix(in oklab,var(--ink),transparent 97%);}
  .tab td:first-child{font-weight:700;}
  @media(max-width:640px){.tab thead{display:none;}.tab tr,.tab td{display:block;}.tab td{border:0;padding:4px 16px;}.tab tr{padding:12px 0;border-bottom:1px solid var(--line);}.tab tr:last-child{border-bottom:0;}.tab td[data-label]::before{content:attr(data-label);display:block;font:800 10px/1.6 var(--display);letter-spacing:.08em;text-transform:uppercase;color:var(--muted);}}
  .macete{display:grid;gap:12px;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));margin:24px 0;}
  .macete-item{display:flex;flex-direction:column;gap:8px;padding:18px;border:1px solid var(--line);border-radius:18px;background:var(--surface);box-shadow:0 6px 18px -12px color-mix(in oklab,var(--ink),transparent 70%);}
  .macete-item>b{display:flex;align-items:center;gap:10px;font:800 15px/1.2 var(--display);color:var(--accent);}
  .macete-item .selo{display:inline-grid;place-items:center;flex:none;width:32px;height:32px;border-radius:10px;background:var(--accent);color:var(--surface);font:800 17px/1 var(--display);}
  .macete-item p{margin:0;font:500 15px/1.5 var(--display);color:var(--ink-soft);}
  .macete-item .pergunta{font-weight:700;font-size:16px;color:var(--ink);padding-bottom:10px;border-bottom:1px dashed var(--line);}
  .fig [data-passo]{transition:opacity .25s;}
  .fig .fp-futuro{opacity:.15;}
  .fig .fp-atual{filter:drop-shadow(0 0 6px color-mix(in oklab,var(--accent),transparent 45%));}
  .fig-passos{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:8px;margin-top:12px;}
  .fig-passos button{font:700 14px/1 var(--display);color:var(--ink);background:var(--surface);border:1px solid var(--line);border-radius:999px;padding:8px 14px;cursor:pointer;}
  .fig-passos button:disabled{opacity:.4;cursor:default;}
  .fig-passos .fp-ctl:not([hidden]){display:inline-flex;align-items:center;gap:8px;}
  .fig-passos .fp-n{font:700 13px/1 var(--display);color:var(--muted);min-width:3ch;text-align:center;}
  .fig-passos .fp-frase{flex-basis:100%;margin:0;text-align:center;font:500 15px/1.45 var(--display);color:var(--ink);}
  .fig-passos .fp-frase:empty{display:none;}
  @media print{.fig-passos{display:none;}.fig .fp-futuro{opacity:1;}}
  .fig-erro{margin:24px 0;padding:14px 18px;border:1px dashed var(--line);border-radius:14px;color:var(--ink-soft);font:500 14px/1.4 var(--display);}
  .fig-cena svg{font-family:var(--display);}
  .fig-cena .rotulo{font-size:15px;font-weight:800;fill:var(--ink);}
  .fig-cena .sub{font-size:12px;font-weight:500;fill:var(--ink-soft);}
  .fig-cena .nota{font-size:11px;font-weight:700;fill:var(--cor,var(--ink-soft));}
  .fig-cena .titulo-zona{font-size:11px;font-weight:800;letter-spacing:.06em;fill:var(--cor,var(--accent));}
  .fig-cena .mono{font-family:var(--code);font-size:12px;font-weight:700;fill:var(--ink);}
  .fig-cena .zona{fill:var(--surface);stroke:color-mix(in oklab,var(--cor,var(--accent)),transparent 55%);stroke-width:1.5;rx:16px;}
  .fig-cena .cartao{fill:var(--surface);stroke:var(--line);stroke-width:1;rx:14px;}
  .fig-cena .seta{fill:none;stroke:var(--muted);stroke-width:2;}
"""

# JS comum: highlight, troca de tema, helper de copiar-pro-chat, live-reload.
JS = (
    "<script>hljs.highlightAll();</script>\n"
    "<script>\n"
    "function sbcopy(btn,txt){navigator.clipboard&&navigator.clipboard.writeText(txt);"
    "const s=btn.querySelector('small');const o=s.textContent;s.textContent='\\u2713 copiado \\u2014 cole no chat';"
    "s.classList.add('copied');setTimeout(()=>{s.textContent=o;s.classList.remove('copied');},1800);}\n"
    "</script>\n"
    "<script>let _lm=null;setInterval(async()=>{try{const r=await fetch(location.pathname,{method:'HEAD',cache:'no-store'});"
    "const lm=r.headers.get('Last-Modified');if(_lm&&lm&&lm!==_lm)location.reload();_lm=lm;}catch(e){}},1500);</script>"
    "<script>document.querySelectorAll('.fig[data-passos]').forEach(f=>{let fr;try{fr=JSON.parse(f.dataset.passos)}catch(e){return}"
    "const n=fr.length,gs=[...f.querySelectorAll('[data-passo]')],b=document.createElement('div');b.className='fig-passos';"
    "b.innerHTML='<button type=\"button\" class=\"fp-ini\">\\u25b6 passo a passo</button><span class=\"fp-ctl\" hidden>"
    "<button type=\"button\" class=\"fp-ant\" aria-label=\"passo anterior\">\\u25c0</button><span class=\"fp-n\"></span>"
    "<button type=\"button\" class=\"fp-prox\" aria-label=\"pr\\u00f3ximo passo\">\\u25b6</button>"
    "<button type=\"button\" class=\"fp-sair\" aria-label=\"mostrar a figura inteira\">\\u2715</button></span>"
    "<p class=\"fp-frase\" aria-live=\"polite\"></p>';f.append(b);const q=s=>b.querySelector(s);let at=0;"
    "const vai=i=>{at=Math.max(1,Math.min(n,i));gs.forEach(g=>{const p=+g.dataset.passo;g.classList.toggle('fp-futuro',p>at);"
    "g.classList.toggle('fp-atual',p===at)});q('.fp-n').textContent=at+'/'+n;q('.fp-frase').textContent=fr[at-1];"
    "q('.fp-ini').hidden=true;q('.fp-ctl').hidden=false;q('.fp-ant').disabled=at===1;q('.fp-prox').disabled=at===n};"
    "const sai=()=>{at=0;gs.forEach(g=>g.classList.remove('fp-futuro','fp-atual'));q('.fp-frase').textContent='';"
    "q('.fp-ctl').hidden=true;q('.fp-ini').hidden=false;q('.fp-ini').focus()};"
    # O botão clicado some ou fica desativado: o foco vai para o próximo controle, ou para a figura, e as setas seguem.
    "q('.fp-ini').onclick=()=>{vai(1);q('.fp-prox').focus()};q('.fp-ant').onclick=()=>{vai(at-1);(at===1?f:q('.fp-ant')).focus()};"
    "q('.fp-prox').onclick=()=>{vai(at+1);(at===n?f:q('.fp-prox')).focus()};q('.fp-sair').onclick=sai;"
    "f.tabIndex=0;f.addEventListener('keydown',e=>{if(!at)return;if(e.key==='ArrowRight')vai(at+1);"
    "else if(e.key==='ArrowLeft')vai(at-1);else if(e.key==='Escape')sai();else return;e.preventDefault()})});</script>"
)


def head(title_suffix=""):
    """Abertura de <head> ate antes do <style>, com fontes e init de tema."""
    return (
        '<!DOCTYPE html>\n<html lang="pt-BR">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f'<title>{title_suffix}</title>\n' + THEME_INIT + "\n" + FONTS
    )
