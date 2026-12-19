#!/usr/bin/env python3
"""Cena livre: SVG desenhado pelo agente com o kit do estilo A, conferido no Chrome sem janela antes de entrar.

A checagem recusa texto sobre texto, texto que passa da forma onde começa, elemento fora do viewBox e letra menor
que 9 px no celular. Cena que não deu para checar por falha do Chrome também não entra.
"""
import hashlib
import html
import itertools
import json
import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

import figura
import theme

CHROME = next((c for c in ("google-chrome", "chromium", "chromium-browser") if shutil.which(c)), None)
CACHE = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "sw-study-buddy" / "cenas"
LARGURA_UTIL = 300  # figura de 340 px no celular menos o respiro de 20 px de cada lado do .fig
MENOR_LETRA = 9
FOLGA_VERTICAL = 3  # a caixa da fonte inclui acento e descendente: linhas a 14 px não se tocam de verdade

# Roda na página: mede cada elemento em coordenadas do viewBox e grava o resultado em body[data-checagem].
MEDIR = """
let saida=[],erro=false;
try{
const svg=document.querySelector('figure>svg'),vb=svg.viewBox.baseVal,raiz=svg.getScreenCTM().inverse();
const mat=el=>raiz.multiply(el.getScreenCTM());
const caixa=el=>{const b=el.getBBox(),m=mat(el);
  const ps=[[b.x,b.y],[b.x+b.width,b.y],[b.x,b.y+b.height],[b.x+b.width,b.y+b.height]].map(([x,y])=>
    new DOMPoint(x,y).matrixTransform(m));
  const xs=ps.map(p=>p.x),ys=ps.map(p=>p.y);
  return {x:Math.min(...xs),y:Math.min(...ys),X:Math.max(...xs),Y:Math.max(...ys)};};
const nome=el=>el.tagName==='text'?`"${el.textContent.trim().slice(0,24)}"`:`<${el.tagName}>`;
const fora=el=>el.closest('defs,symbol,marker,clipPath,mask,pattern,linearGradient,radialGradient,filter');
const visivel=el=>{if(!el.getClientRects().length||getComputedStyle(el).visibility==='hidden')return false;
  const b=el.getBBox();return b.width>0||b.height>0;};
const tudo=[...svg.querySelectorAll('rect,circle,ellipse,path,line,polygon,polyline,text,use,image')]
  .filter(e=>!fora(e)&&visivel(e));
const formas=tudo.filter(e=>['rect','circle','ellipse','polygon'].includes(e.tagName)).map(r=>[r,caixa(r)]);
const T=tudo.filter(e=>e.tagName==='text').map(t=>[t,caixa(t)]);
for(let i=0;i<T.length;i++)for(let j=i+1;j<T.length;j++){const a=T[i][1],b=T[j][1];
  if(Math.min(a.X,b.X)-Math.max(a.x,b.x)>1&&Math.min(a.Y,b.Y)-Math.max(a.y,b.y)>%(folga)s)
    saida.push(`${nome(T[i][0])} e ${nome(T[j][0])}: sobrepõe (${Math.round(a.x)},${Math.round(a.y)})`);}
for(const [t,c] of T){const px=c.x+1,py=(c.y+c.Y)/2;
  const dono=formas.filter(([,r])=>r.x<=px&&px<=r.X&&r.y<=py&&py<=r.Y)
    .sort(([,p],[,q])=>(p.X-p.x)*(p.Y-p.y)-(q.X-q.x)*(q.Y-q.y))[0];
  if(dono){const r=dono[1];if(c.X>r.X+1||c.Y>r.Y+1||c.y<r.y-1)
    saida.push(`${nome(t)}: passa da caixa em (${Math.round(r.X)},${Math.round(r.y)})`);}
  const m=mat(t),escala=Math.sqrt(Math.abs(m.a*m.d-m.b*m.c));
  const letra=parseFloat(getComputedStyle(t).fontSize)*escala*Math.min(1,%(util)s/vb.width);
  if(letra<%(menor)s)saida.push(`${nome(t)}: letra pequena no celular (${letra.toFixed(1)} px)`);}
for(const el of tudo){const c=caixa(el);
  if(c.x<vb.x-1||c.y<vb.y-1||c.X>vb.x+vb.width+1||c.Y>vb.y+vb.height+1)
    saida.push(`${nome(el)}: fora da figura (${Math.round(c.X)},${Math.round(c.Y)})`);}
}catch(e){saida=[String(e&&e.message||e)];erro=true;}
const fonte=document.fonts.check('800 15px "Plus Jakarta Sans"');
document.body.dataset.checagem=JSON.stringify({motivos:saida,erro,fonte});
""" % {"util": LARGURA_UTIL, "menor": MENOR_LETRA, "folga": FOLGA_VERTICAL}


class FalhaChecagem(Exception):
    """O Chrome existe, mas a checagem não chegou a um resultado."""


def _pagina(svg):
    estilo = theme.TOKENS.replace("%%ACCENT%%", "#2f6bf0") + theme.BLOCKS
    fontes = ",".join(f"document.fonts.load('{p} {t}px \"Plus Jakarta Sans\"')" for p, t in
                      ((800, 15), (700, 11), (500, 12), (800, 11)))
    return (f'<!doctype html><meta charset="utf-8">{theme.FONTS}<style>{estilo}</style><body>'
            f'<figure class="fig fig-cena">{svg}</figure><script>Promise.allSettled([{fontes}])'
            f'.then(()=>{{{MEDIR}}});</script></body>')


def _rodar_chrome(pagina):
    """(motivos, fonte_do_tema_carregou); FalhaChecagem quando o Chrome não devolve resultado."""
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, encoding="utf-8") as f:
        f.write(pagina)
    sandbox = [] if hasattr(os, "geteuid") and os.geteuid() else ["--no-sandbox"]
    try:
        r = subprocess.run([CHROME, "--headless=new", "--disable-gpu", *sandbox, "--window-size=800,900",
                            "--virtual-time-budget=15000", "--dump-dom", f"file://{f.name}"],
                           capture_output=True, text=True, timeout=30)
    except subprocess.TimeoutExpired:
        raise FalhaChecagem("o Chrome não respondeu em 30 s")
    except OSError as e:
        raise FalhaChecagem(f"o Chrome não abriu ({e})")
    finally:
        Path(f.name).unlink(missing_ok=True)
    achado = re.search(r'data-checagem="([^"]*)"', r.stdout)
    if not achado:
        ultima = (r.stderr or "").strip().splitlines()[-1:] or [f"saída {r.returncode}"]
        raise FalhaChecagem(f"o Chrome não devolveu resultado ({ultima[0][:120]})")
    dados = json.loads(html.unescape(achado.group(1)))
    if dados["erro"]:
        raise FalhaChecagem("; ".join(dados["motivos"]))
    return dados["motivos"], dados["fonte"]


def _guardado(svg):
    """Arquivo do resultado: o hash cobre a página de checagem inteira (medidor, CSS do kit, tokens) e o SVG."""
    return CACHE / (hashlib.sha256((_pagina("") + svg).encode("utf-8")).hexdigest()[:24] + ".json")


def _guardar(arquivo, motivos):
    try:
        CACHE.mkdir(parents=True, exist_ok=True, mode=0o700)
        temp = arquivo.with_name(f"{arquivo.stem}.{os.getpid()}.tmp")
        temp.write_text(json.dumps(motivos, ensure_ascii=False), encoding="utf-8")
        os.replace(temp, arquivo)
    except OSError:
        pass  # sem cache a cena só volta a ser checada no próximo build


def checar_svg(svg):
    """Motivos de recusa da cena ([] = passou); None quando a máquina não tem Chrome."""
    if CHROME is None:
        return None
    arquivo = _guardado(svg)
    try:
        motivos = json.loads(arquivo.read_text(encoding="utf-8"))
        if isinstance(motivos, list) and all(isinstance(m, str) for m in motivos):
            return motivos
    except (OSError, ValueError):
        pass
    try:
        motivos, fonte = _rodar_chrome(_pagina(svg))
    except FalhaChecagem as e:
        return [f"checagem falhou: {e}"]
    if fonte:  # medida com a fonte de reserva (offline) não vale guardar
        _guardar(arquivo, motivos)
    return motivos


TAG = r"""(?:[^>"']|"[^"]*"|'[^']*')*"""
FIGURA = re.compile(rf"<figure\b({TAG})>((?:(?!</?figure\b).)*?)</figure>", re.S | re.I)
ABRE_SVG = re.compile(rf"<svg\b({TAG})>", re.I)
ATRIBUTO = re.compile(r"""([\w:.-]+)(?:\s*=\s*("[^"]*"|'[^']*'|[^\s"'>]+))?""")
PECAS = {
    "ponta": '<marker id="ponta" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
             'orient="auto"><path d="M0 0 10 5 0 10z" fill="var(--muted)"/></marker>',
    "ponta-in": '<marker id="ponta-in" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" '
                'orient="auto"><path d="M0 0 10 5 0 10z" fill="var(--r-in)"/></marker>',
    "sombra": '<filter id="sombra" x="-20%" y="-20%" width="140%" height="160%"><feDropShadow dx="0" dy="3" '
              'stdDeviation="4" style="flood-color:rgb(var(--shadow));flood-opacity:var(--fig-sombra,.14)"/></filter>',
}
ID = re.compile(r"""\sid\s*=\s*["']([^"']+)["']""")
REFERENCIA = re.compile(r"""(?:href\s*=\s*["']#|url\(\s*["']?#)([^"')\s]+)""")
COR_LITERAL = re.compile(r"(?<![\w-])#[0-9a-fA-F]{3,6}\b|rgb\(\d")
_SEQ = itertools.count(1)


def _atributos(texto):
    return {n.lower(): (v[1:-1] if v[:1] in "\"'" and v else v) for n, v in ATRIBUTO.findall(texto)}


def _kit(svg, avisos):
    """<defs> com só os ícones e peças que a cena referencia; avisa referência que ninguém define."""
    pedidos = set(REFERENCIA.findall(svg)) - set(ID.findall(svg))
    defs = [f'<symbol id="ic-{n}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round">{d}</symbol>'
            for n, d in figura.ICONES.items() if f"ic-{n}" in pedidos]
    defs += [d for n, d in PECAS.items() if n in pedidos]
    conhecidos = {f"ic-{n}" for n in figura.ICONES} | set(PECAS)
    avisos += [f"referência sem definição na cena: #{r}" for r in sorted(pedidos - conhecidos)]
    return f"<defs>{''.join(defs)}</defs>" if defs else ""


def _numerar(svg, n):
    for i in sorted(set(ID.findall(svg)), key=len, reverse=True):
        svg = re.sub(rf"""(\sid\s*=\s*["']|href\s*=\s*["']#|url\(\s*["']?#){re.escape(i)}(?=["')])""",
                     lambda m: f"{m.group(1)}{i}-c{n}", svg)
    return svg


def _passos(svg, bruto, avisos):
    """data-passos da figure montada; '' quando a cena fica parada (sem marcação, ou marcação que não fecha)."""
    numeros = sorted({int(n) for n in re.findall(r"""\sdata-passo\s*=\s*["'](\d+)["']""", svg)})
    if not numeros and bruto is None:
        return ""
    try:
        frases = json.loads(html.unescape(bruto or ""))
    except ValueError:
        frases = None
    ok = (numeros and numeros == list(range(1, len(numeros) + 1)) and isinstance(frases, list)
          and len(frases) == len(numeros) and all(isinstance(f, str) for f in frases))
    if not ok:
        avisos.append("cena sem passo a passo: marque data-passo de 1 a N e ponha em data-passos uma frase por passo "
                      f"(achei {len(numeros)} passos e {len(frases) if isinstance(frases, list) else 0} frases)")
        return ""
    return f" data-passos='{html.escape(json.dumps(frases, ensure_ascii=False))}'"


def _cena(attrs_figura, corpo, avisos, checar):
    so_svg = re.fullmatch(r"\s*(<svg\b.*</svg>)\s*", corpo, re.S | re.I)
    if not so_svg:
        raise ValueError("dentro da <figure data-cena> vai só o <svg>; a legenda vai em data-legenda")
    svg = so_svg.group(1)
    abre = ABRE_SVG.match(svg)
    attrs = _atributos(abre.group(1))
    partes = re.split(r"[\s,]+", attrs.get("viewbox", "").strip())
    try:
        _, _, largura, _ = (float(p) for p in partes)
    except ValueError:
        largura = 0
    if largura <= 0:
        raise ValueError("o <svg> precisa de viewBox")
    cor = COR_LITERAL.search(REFERENCIA.sub("", svg))
    if cor:
        avisos.append(f"cor literal na cena ({cor.group(0)}): use as cores de papel, var(--r-in) e afins")
    texto = html.unescape(attrs_figura.get("data-legenda") or "")
    extra = [] if "role" in attrs else ['role="img"']
    extra += [f'aria-label="{html.escape(texto)}"'] if texto and "aria-label" not in attrs else []
    extra += [] if "width" in attrs else [f'width="{partes[2]}"']
    extra += [] if "xmlns" in attrs else ['xmlns="http://www.w3.org/2000/svg"']
    inicio = abre.group(0)[:-1].rstrip() + "".join(f" {e}" for e in extra) + ">"
    svg = inicio + _kit(svg, avisos) + svg[abre.end():]
    motivos = checar(svg)  # antes de numerar: os ids não mudam a geometria e o resultado guardado vale entre builds
    if motivos is None:
        avisos.append("cena sem checagem (Chrome não encontrado)")
    elif motivos:
        raise ValueError("; ".join(motivos))
    svg = _numerar(svg, next(_SEQ))
    passos = _passos(svg, attrs_figura.get("data-passos"), avisos)
    cap = f"<figcaption>{html.escape(texto)}</figcaption>" if texto else ""
    return f'<figure class="fig fig-cena"{passos}>{svg}{cap}</figure>'


def expandir(texto, avisos, checar=None):
    checar = checar or checar_svg

    def troca(m):
        attrs = _atributos(m.group(1))
        if "data-cena" not in attrs:
            return m.group(0)
        try:
            return _cena(attrs, m.group(2), avisos, checar)
        except ValueError as e:
            avisos.append(f"cena inválida: {e}")
            return f'<div class="fig-erro">cena inválida: {html.escape(str(e))}</div>'

    saida = FIGURA.sub(troca, texto)
    if re.search(rf"<figure\b{TAG}\bdata-cena\b", saida, re.I):
        avisos.append("cena inválida: <figure data-cena> sem </figure> ou com outra <figure> dentro")
    return saida
