// O painel do readme.html: painel lateral, modal de código, setas, tema e exportar.
// Sem rede e sem biblioteca: tudo vem dos dois <script type="application/json"> da página.
(() => {
  const D = JSON.parse(document.getElementById('dados-painel').textContent);
  let CODIGO = null;
  const codigo = () => CODIGO || (CODIGO = JSON.parse(document.getElementById('codigo-json').textContent));
  const raizEditor = () => {
    if (location.protocol !== 'file:') return null;
    const p = decodeURIComponent(location.pathname).replace(/\/docs\/project\/[^/]*$/, '');
    return p === decodeURIComponent(location.pathname) ? null : p;
  };
  const linkEditor = (f, linha) => { const r = raizEditor(); return r ? `vscode://file${r}/${f}:${linha || 1}` : null; };

  const COL = { entrada: 0, meio: 1, coracao: 2 };
  const cam = D.camadas;
  const papel = g => (cam[g] || {}).papel;
  const esc = s => String(s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const base = f => f.split('/').pop();
  const semExt = f => base(f).replace(/\.[^.]+$/, '');
  const vc = g => `data-ver="camada:${esc(g)}" tabindex="0"`;
  const va = f => `data-ver="arquivo:${esc(f)}" tabindex="0"`;
  const camadaDe = f => D.camada_de[f];
  const usamF = f => D.arestas.filter(([, d]) => d === f).map(([o]) => o);
  const usaF = f => D.arestas.filter(([o]) => o === f).map(([, d]) => d);
  const contar = lista => { const c = {}; lista.forEach(k => { c[k] = (c[k] || 0) + 1; }); return Object.entries(c).sort((a, b) => b[1] - a[1]); };
  const PORTA = { rota: 'rota HTTP', comando: 'comando', job: 'job', agendado: 'agendado', migration: 'migration' };
  const PORTAS = { rota: 'rotas HTTP', comando: 'comandos', job: 'jobs', agendado: 'agendados', migration: 'migrations' };
  const TIPO = {
    controller: ['Controller', 's-entrada'], rotas: ['Rotas', 's-entrada'], tela: ['Tela', 's-entrada'], componente: ['Componente', 's-entrada'],
    agendado: ['Agendado', 's-porta'], job: ['Job', 's-porta'], comando: ['Comando', 's-porta'],
    model: ['Model', 's-coracao'], helper: ['Helper', 's-coracao'],
    middleware: ['Middleware', 's-roxo'], regra: ['Regra', 's-roxo'],
    service: ['Service', 's-agua'], repositorio: ['Repositório', 's-agua'], estado: ['Estado', 's-agua'],
    enum: ['Enum', 's-neutro'], interface: ['Interface', 's-neutro'], trait: ['Trait', 's-neutro'], config: ['Config', 's-neutro'],
  };
  const tipoDe = f => TIPO[((D.arquivos[f] || {}).tipo)] || ['Arquivo', 's-neutro'];
  const PAPEL_FRASE = {
    entrada: 'Ponto onde o sistema é acionado: a requisição, o job ou o comando chegam aqui.',
    coracao: 'Uma das partes mais usadas: muita coisa depende dela.',
    meio: 'Usa outras partes e também é usada.',
    fora: 'Nenhum import a liga ao resto do código.',
  };
  const SELO_PAPEL = { entrada: ['Porta de entrada', 's-porta'], coracao: ['Coração', 's-coracao'], meio: ['Meio do caminho', 's-neutro'], fora: ['Fora do grafo', 's-neutro'] };
  const expl = (txt, fonte) => `<div class="expl"><p>${esc(txt)}</p><span class="autor">${fonte}</span></div>`;

  const ICO_EXP = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" x2="12" y1="15" y2="3"/></svg>';
  const ICO_SOL = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="4"/><path d="M12 2v2"/><path d="M12 20v2"/><path d="m4.93 4.93 1.41 1.41"/><path d="m17.66 17.66 1.41 1.41"/><path d="M2 12h2"/><path d="M20 12h2"/><path d="m6.34 17.66-1.41 1.41"/><path d="m19.07 4.93-1.41 1.41"/></svg>';
  const ICO_LUA = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>';
  const ICO_COD = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/></svg>';
  const botaoTema = '<button type="button" class="btn icone" data-tema-alterna aria-label="Alternar tema claro e escuro"><span class="so-escuro">' + ICO_SOL + '</span><span class="so-claro">' + ICO_LUA + '</span></button>';

  // ---------- barra de ações ----------
  const temDiagrama = !!document.querySelector('[data-diag]');
  document.body.insertAdjacentHTML('beforeend', `<div class="barra-painel acoes">${botaoTema}<div class="exportar">
    <button type="button" aria-haspopup="menu" aria-expanded="false">${ICO_EXP}Exportar</button>
    <div class="menu-exp cx" role="menu" hidden><button type="button" data-exp="pdf">PDF do documento<small>Pela impressão do navegador, em A4</small></button>
    ${temDiagrama ? '<button type="button" data-exp="png">PNG das conexões<small>Imagem para colar em apresentação</small></button><button type="button" data-exp="svg">SVG das conexões<small>Vetor editável</small></button>' : ''}</div></div></div>`);

  // ---------- setas: as 8 ligações mais fortes de cada aplicação ----------
  function cores() {
    const cs = getComputedStyle(document.body); const v = k => cs.getPropertyValue(k).trim();
    return { papel: v('--papel'), campo: v('--campo'), tinta: v('--tinta'), fraco: v('--fraco'), fio: v('--fio'), acento: v('--acento'),
      entrada: v('--c-entrada'), meio: v('--c-meio'), coracao: v('--c-coracao') };
  }
  function diagrama(app, idx) {
    const A = D.por_app[app]; if (!A) return '';
    const C = cores();
    const top = A.ligacoes.filter(([a, b]) => papel(a) in COL && papel(b) in COL && COL[papel(a)] < COL[papel(b)]).slice(0, 8);
    if (!top.length) return '<p class="vazio" style="padding:.6rem">Nenhuma ligação entre papéis diferentes para desenhar. A tabela abaixo mostra todas.</p>';
    const nos = [...new Set(top.flatMap(([a, b]) => [a, b]))];
    const cols = [[], [], []]; nos.forEach(g => cols[COL[papel(g)]].push(g));
    const peso = g => top.reduce((s, [a, b, n]) => s + (a === g || b === g ? n : 0), 0);
    cols[2].sort((x, y) => peso(y) - peso(x));
    const idxDe = g => cols[COL[papel(g)]].indexOf(g);
    for (const c of [1, 0]) {
      const bari = g => { const al = top.filter(([a, b]) => a === g && COL[papel(b)] > c); const t = al.reduce((s, x) => s + x[2], 0); return t ? al.reduce((s, [, b, n]) => s + idxDe(b) * n, 0) / t : 99; };
      cols[c].sort((x, y) => bari(x) - bari(y));
    }
    const W = 250, BH = 50, GAP = 34, TOPO = 74, X = [10, 380, 750];
    const pos = {}; cols.forEach((gs, c) => gs.forEach((g, i) => { pos[g] = [X[c], TOPO + i * (BH + GAP)]; }));
    const H = TOPO + 20 + Math.max(...cols.map(c => c.length)) * (BH + GAP);
    const mx = Math.max(...top.map(t => t[2]));
    const corN = { entrada: C.entrada, meio: C.meio, coracao: C.coracao };
    const curto = g => g.length > 30 ? '…' + g.slice(-29) : g;
    let s = `<svg viewBox="0 0 1010 ${H}" font-family="Figtree, system-ui, sans-serif" role="img" aria-label="As ligações mais fortes entre as partes de ${esc(app)}">`;
    s += `<rect width="1010" height="${H}" fill="${C.campo}"/><defs><marker id="pt-${idx}" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="9" markerHeight="9" markerUnits="userSpaceOnUse" orient="auto"><path d="M0,0L10,5L0,10z" fill="${C.acento}"/></marker></defs>`;
    [['Por onde é chamado', 0], ['No meio do caminho', 1], ['O coração', 2]].forEach(([t, c]) => { s += `<text x="${X[c]}" y="40" fill="${C.fraco}" font-size="14" font-weight="600">${t}</text>`; });
    const rot = {};
    [...top].sort((a, b) => a[2] - b[2]).forEach(([a, b, n]) => {
      const [x1, y1] = pos[a], [x2, y2] = pos[b];
      const sx = x1 + W, sy = y1 + BH / 2, ex = x2 - 2, ey = y2 + BH / 2;
      let d;
      if (COL[papel(b)] - COL[papel(a)] === 2) { const vy = TOPO - 16; d = `M${sx},${sy} C${sx + 60},${sy} ${X[1] - 40},${vy} ${X[1]},${vy} L${X[1] + W},${vy} C${X[2] - 40},${vy} ${ex - 60},${ey} ${ex},${ey}`; }
      else d = `M${sx},${sy} C${(sx + ex) / 2},${sy} ${(sx + ex) / 2},${ey} ${ex},${ey}`;
      const w = (1.5 + 6 * n / mx).toFixed(1), chave = `lig:${esc(a)}|${esc(b)}`;
      s += `<path class="lig ver" data-ver="${chave}" data-de="${esc(a)}" data-para="${esc(b)}" d="${d}" stroke="${C.acento}" stroke-opacity=".55" stroke-width="${w}" fill="none" marker-end="url(#pt-${idx})"/>`;
      const k = rot[a] = (rot[a] || 0) + 1; const tot = top.filter(t => t[0] === a).length;
      const ly = sy + 4 + 18 * (k - 1) - 9 * (tot - 1); // 18px: o número tem ~15px de altura
      s += `<text class="n ver" data-ver="${chave}" data-de="${esc(a)}" data-para="${esc(b)}" x="${sx + 22}" y="${ly}" fill="${C.tinta}" font-size="12" font-weight="600" text-anchor="middle" paint-order="stroke" stroke="${C.campo}" stroke-width="4">${n}</text>`;
    });
    Object.entries(pos).forEach(([g, [x, y]]) => {
      const c = cam[g];
      s += `<g class="no ver" data-camada="${esc(g)}" data-ver="camada:${esc(g)}" tabindex="0"><rect x="${x}" y="${y}" width="${W}" height="${BH}" rx="8" fill="${C.papel}" stroke="${C.fio}"/><rect x="${x}" y="${y + 10}" width="4" height="${BH - 20}" rx="1" fill="${corN[papel(g)]}"/>`;
      s += `<text x="${x + 16}" y="${y + 22}" fill="${C.tinta}" font-size="13.5" font-weight="650" font-family="JetBrains Mono, monospace">${esc(curto(g))}/</text><text x="${x + 16}" y="${y + 39}" fill="${C.fraco}" font-size="11.5">${c.arquivos} arquivos${c.usada_por ? ` · usada por ${c.usada_por}` : ''}</text></g>`;
    });
    return s + '</svg>';
  }
  const desenhar = () => document.querySelectorAll('[data-diag]').forEach((el, i) => { el.innerHTML = diagrama(el.dataset.app, i); });
  desenhar();

  // ---------- peças do painel lateral ----------
  function barras(lista, ver) { const mx = Math.max(...lista.map(x => x[1]), 1);
    return `<div class="bar">${lista.map(([k, n, rotulo]) => `<div class="ver" data-ver="${ver(k)}" tabindex="0"><span title="${esc(k)}">${esc(rotulo || k)}</span><em style="width:${Math.max(6, 100 * n / mx)}%"></em><b>${n}</b></div>`).join('')}</div>`; }
  function listaArq(fs, max = 40) { return `<ul class="lista-arq">${fs.slice(0, max).map(f => `<li class="ver" ${va(f)}><span>${esc(base(f))}</span><small>${esc(camadaDe(f) || '')}</small></li>`).join('')}${fs.length > max ? `<li class="mais">e mais ${fs.length - max}</li>` : ''}</ul>`; }
  const curtoTxt = (t, n = 120) => { t = String(t).split(/(?<=\.)\s/)[0]; return t.length > n ? t.slice(0, n - 1) + '…' : t; };
  function painelLig(titulo, lista, ver, vazio) {
    return `<div class="vc-lig"><h4>${titulo}<span>${lista.length}</span></h4>${lista.length ? barras(lista, ver) : `<p class="vazio">${vazio}</p>`}</div>`; }
  function cartaoArq(f) { const [tn, tc] = tipoDe(f), us = usamF(f).length, mud = D.mudancas[f];
    const [d] = descArquivo(f, usamF(f));
    return `<li class="ca ver" ${va(f)} data-nome="${esc(base(f).toLowerCase())} ${esc(tn.toLowerCase())}">
      <div class="ca-topo"><span class="pilula ${tc}">${tn}</span>${us ? `<span class="ca-us" title="arquivos que usam este">${us} ${us === 1 ? "usa" : "usam"}</span>` : ''}${mud > 9 ? `<span class="ca-q" title="mudanças no ano">${mud}× no ano</span>` : ''}</div>
      <b class="ca-nome">${esc(base(f))}</b><p>${esc(curtoTxt(d.faz))}</p></li>`; }

  function visaoCamada(g) { const c = cam[g]; if (!c) return '<p>Sem dados desta pasta.</p>';
    const usos = f => usamF(f).length;
    const fs = Object.keys(D.camada_de).filter(f => D.camada_de[f] === g).sort((a, b) => usos(b) - usos(a) || a.localeCompare(b));
    const portas = Object.entries(c.portas || {}).map(([t, n]) => `${n} ${n > 1 ? PORTAS[t] || t : PORTA[t] || t}`).join(', ');
    const usa = c.usa || [], quem = D.ligacoes.filter(([, b]) => b === g).map(([a, , n]) => [a, n]);
    const tipos = contar(fs.map(f => tipoDe(f)[0])), [sn, sc] = SELO_PAPEL[c.papel] || ['', ''];
    const mud = fs.reduce((t, f) => t + (D.mudancas[f] || 0), 0);
    const deFora = c.usada_por ? ` Também é usada por ${c.usada_por} ${c.usada_por === 1 ? 'arquivo' : 'arquivos'} de outras pastas.` : ' Nenhum arquivo do projeto a importa.';
    const como = c.papel === 'entrada' ? (portas ? `É chamada de fora: ${portas}.${deFora}` : 'Ninguém a importa e a skill não reconheceu como é chamada. Vale confirmar quem a dispara.')
      : c.papel === 'coracao' ? `É usada por ${c.usada_por} arquivos de outras pastas. Mudança aqui se espalha.`
      : c.papel === 'fora' ? 'Nenhum import a liga ao resto; pode ser carregada por caminho montado em tempo de execução.'
      : `Usa ${usa.length} ${usa.length === 1 ? 'pasta' : 'pastas'} e é usada por ${c.usada_por} ${c.usada_por === 1 ? 'arquivo' : 'arquivos'} de fora.`;
    return `<div class="va vc">
      <div class="va-topo"><span class="pilula ${sc}">${sn}</span>${tipos.slice(0, 3).map(([t, n]) => `<span class="pilula s-neutro">${n} ${t}</span>`).join('')}
        <h3 class="va-nome mono">${esc(g)}/</h3><p class="va-mig">${fs.length} arquivos</p></div>
      <div class="va-expl"><div class="va-d"><h4>O que é</h4><p>${esc(PAPEL_FRASE[c.papel] || '')}</p></div>
        <div class="va-d"><h4>Como entra no sistema</h4><p>${esc(como)}</p></div><span class="autor">calculado dos imports</span></div>
      <div class="va-nums"><div><b>${fs.length}</b><span>arquivos</span></div><div><b>${c.usada_por}</b><span>${c.usada_por === 1 ? 'arquivo de fora a usa' : 'arquivos de fora a usam'}</span></div><div><b>${usa.length}</b><span>pastas que ela usa</span></div>${mud ? `<div class="${mud > 40 ? 'quente' : ''}"><b>${mud}</b><span>mudanças no ano (arquivos de risco)</span></div>` : ''}</div>
      <div class="va-abas" role="tablist"><button role="tab" data-vaba="geral" aria-selected="true">Ligações</button><button role="tab" data-vaba="arqs" aria-selected="false">Arquivos<span>${fs.length}</span></button></div>
      <div data-vpainel="geral"><div class="vc-duas">${painelLig('Usa', usa.slice(0, 8), b => `lig:${esc(g)}|${esc(b)}`, 'Não importa nenhuma outra pasta.')}${painelLig('Quem usa', quem.slice(0, 8), a => `lig:${esc(a)}|${esc(g)}`, 'Ninguém importa esta pasta.')}</div>
        ${fs.length ? `<h4>Os mais usados daqui</h4><ul class="cas">${fs.slice(0, 4).map(cartaoArq).join('')}</ul>` : ''}</div>
      <div data-vpainel="arqs" hidden><label class="vc-busca"><input type="search" data-filtro placeholder="Filtrar por nome ou tipo (ex.: controller)" aria-label="Filtrar arquivos"><span data-cont>${fs.length} de ${fs.length}</span></label>
        <ul class="cas">${fs.map(cartaoArq).join('')}</ul></div></div>`; }

  function visaoLigacao(a, b) {
    const pares = D.arestas.filter(([o, d]) => camadaDe(o) === a && camadaDe(d) === b);
    const volta = D.arestas.filter(([o, d]) => camadaDe(o) === b && camadaDe(d) === a).length;
    const alvos = contar(pares.map(([, d]) => d));
    const origens = [...new Set(pares.map(p => p[0]))];
    return `<p class="tipo">ligação</p>${expl(`${a} depende de ${b}: ${origens.length} ${origens.length === 1 ? 'arquivo usa' : 'arquivos usam'} ${alvos.length} ${alvos.length === 1 ? 'arquivo' : 'arquivos'} de lá. Se ${b} mudar, ${a} pode quebrar.${volta ? ' E o contrário também: as duas se usam.' : ''}`, 'calculado dos imports')}
      <h3><span class="ver link mono" ${vc(a)}>${esc(a)}</span> usa <span class="ver link mono" ${vc(b)}>${esc(b)}</span></h3>
      <dl><dt>Imports</dt><dd>${pares.length}</dd><dt>Arquivos que usam</dt><dd>${origens.length}</dd><dt>Arquivos usados</dt><dd>${alvos.length}</dd></dl>
      ${volta ? `<p class="obs ciclo-txt">Também há ${volta} imports no sentido contrário: as duas pastas dependem uma da outra.</p>` : ''}
      <h4>O que é usado</h4>${barras(alvos.slice(0, 10).map(([d, n]) => [d, n, base(d)]), k => `arquivo:${esc(k)}`)}
      <h4>Quem usa (${origens.length})</h4>${listaArq(origens, 30)}`; }

  function descArquivo(f, quem) {
    const e = D.explicacoes[f]; if (e) return [e, 'escrito pelo agente'];
    const i = D.arquivos[f] || { metodos: [] }, porta = D.superficie[f], mud = D.mudancas[f];
    const pastas = contar(quem.map(o => camadaDe(o) || '?'));
    const mets = (i.metodos || []).map(m => m[0]);
    const faz = (i.doc ? i.doc : `${tipoDe(f)[0]} ${semExt(f)}.`) + (mets.length ? ` Métodos: ${mets.slice(0, 4).join(', ')}${mets.length > 4 ? '…' : ''}.` : '');
    const quando = porta ? `É porta de entrada (${PORTA[porta] || porta}): chamado de fora, não por outro arquivo.`
      : pastas.length ? `Quando ${pastas.slice(0, 3).map(p => p[0]).join(', ')}${pastas.length > 3 ? ` e mais ${pastas.length - 3}` : ''} precisam dele.`
      : 'Ninguém o importa e não é porta reconhecida: confirme se ainda é usado.';
    const cuidado = quem.length >= 15 ? `${quem.length} arquivos dependem dele. Mude com teste.` : mud > 9 ? `Mudou ${mud} vezes no ano: é um ponto quente.`
      : quem.length ? `Efeito contido: ${quem.length} ${quem.length > 1 ? 'arquivos o usam' : 'arquivo o usa'}.` : 'Mexer aqui não afeta outro arquivo pelo import.';
    return [{ faz, quando, cuidado }, i.doc ? 'calculado · o "o que faz" vem do comentário no código' : 'calculado · falta a explicação do agente'];
  }
  function miniMapa(f, quem, usa) {
    const L = contar(quem.map(o => camadaDe(o) || '?')).slice(0, 5), R = usa.slice(0, 5);
    const H = Math.max(L.length, R.length, 1) * 40 + 20, cy = H / 2;
    const corta = (t, n) => t.length > n ? t.slice(0, n - 1) + '…' : t;
    let s = `<svg viewBox="0 0 640 ${H}" class="mini" role="img" aria-label="Quem usa este arquivo e o que ele usa">`;
    const ly = i => 20 + i * 40 + (H - 20 - L.length * 40) / 2, ry = i => 20 + i * 40 + (H - 20 - R.length * 40) / 2;
    L.forEach(([g, n], i) => { const y = ly(i) + 14; s += `<path d="M190,${y} C220,${y} 220,${cy} 236,${cy}" class="mm-lig" stroke-width="${1 + Math.min(5, n / 3)}"/><g class="ver" data-ver="camada:${esc(g)}" tabindex="0"><rect x="0" y="${ly(i)}" width="190" height="28" rx="6" class="mm-no"/><text x="10" y="${ly(i) + 18}" class="mm-t">${esc(corta(g, 22))}</text><text x="182" y="${ly(i) + 18}" class="mm-n" text-anchor="end">${n}</text></g>`; });
    R.forEach((d, i) => { const y = ry(i) + 14; s += `<path d="M404,${cy} C425,${cy} 425,${y} 450,${y}" class="mm-lig"/><g class="ver" data-ver="arquivo:${esc(d)}" tabindex="0"><rect x="450" y="${ry(i)}" width="190" height="28" rx="6" class="mm-no"/><text x="460" y="${ry(i) + 18}" class="mm-t">${esc(corta(base(d), 25))}</text></g>`; });
    s += `<rect x="236" y="${cy - 20}" width="168" height="40" rx="8" class="mm-eu"/><text x="320" y="${cy + 5}" text-anchor="middle" class="mm-eu-t">${esc(corta(semExt(f), 20))}</text>`;
    if (!L.length) s += `<text x="95" y="${cy + 4}" text-anchor="middle" class="mm-vazio">ninguém importa</text>`;
    if (!R.length) s += `<text x="545" y="${cy + 4}" text-anchor="middle" class="mm-vazio">não usa nada do projeto</text>`;
    return s + '</svg>'; }
  function visaoArquivo(f) {
    const i = D.arquivos[f] || { metodos: [] }, porta = D.superficie[f], mud = D.mudancas[f], mets = i.metodos || [];
    const usa = usaF(f), quem = usamF(f);
    const [tipoN, tipoC] = tipoDe(f), [desc, fonte] = descArquivo(f, quem);
    const partes = f.split('/'); let acc = '';
    const migalha = partes.slice(0, -1).map(p => { acc = acc ? acc + '/' + p : p; return cam[acc] ? `<span class="ver link" ${vc(acc)}>${esc(p)}</span>` : `<span>${esc(p)}</span>`; }).join('<i>/</i>');
    const temCodigo = document.getElementById('codigo-json').textContent.includes(JSON.stringify(f));
    return `<div class="va">
      <header class="va-topo"><span class="pilula ${tipoC}">${tipoN}</span>${porta ? `<span class="pilula s-porta">porta: ${PORTA[porta] || porta}</span>` : ''}
        <h3 class="va-nome">${esc(base(f))}</h3><p class="va-mig">${migalha}</p>
        ${temCodigo ? `<button type="button" class="btn primario" data-codigo="${esc(f)}">${ICO_COD}Ver código</button>` : ''}</header>
      <div class="va-expl"><div class="va-d"><h4>O que faz</h4><p>${esc(desc.faz)}</p></div><div class="va-d"><h4>Quando entra em ação</h4><p>${esc(desc.quando)}</p></div><div class="va-d cuidado"><h4>Cuidado ao mexer</h4><p>${esc(desc.cuidado)}</p></div><span class="autor">${fonte}</span></div>
      <div class="va-nums"><div><b>${quem.length}</b><span>usam este arquivo</span></div><div><b>${usa.length}</b><span>arquivos que ele usa</span></div>
        <div><b>${mets.length}</b><span>métodos públicos</span></div>${mud != null ? `<div class="${mud > 9 ? 'quente' : ''}"><b>${mud}</b><span>mudanças no ano</span></div>` : ''}</div>
      ${!quem.length && !porta ? '<p class="obs">Nenhum arquivo o importa e não é porta de entrada reconhecida. Pode ser chamado por nome em texto, ou estar sem uso.</p>' : ''}
      <div class="va-mapa">${miniMapa(f, quem, usa)}<div class="va-leg"><span>quem usa, por pasta</span><span>o que ele usa</span></div></div>
      <div class="va-abas" role="tablist"><button role="tab" aria-selected="true" data-vaba="quem">Quem usa <span>${quem.length}</span></button><button role="tab" aria-selected="false" data-vaba="usa">O que usa <span>${usa.length}</span></button><button role="tab" aria-selected="false" data-vaba="met">Métodos <span>${mets.length}</span></button></div>
      <div data-vpainel="quem">${quem.length ? listaArq(quem, 60) : '<p class="vazio">Ninguém importa este arquivo.</p>'}</div>
      <div data-vpainel="usa" hidden>${usa.length ? listaArq(usa, 60) : '<p class="vazio">Não usa outro arquivo do projeto.</p>'}</div>
      <div data-vpainel="met" hidden>${mets.length ? `<ul class="metodos">${mets.map(([n, l]) => `<li ${temCodigo ? `data-codigo="${esc(f)}" data-linha="${l}"` : ''} tabindex="0"><code>${esc(n)}()</code><span>linha ${l}</span></li>`).join('')}</ul>` : '<p class="vazio">Sem método público.</p>'}</div>
      <p class="caminho">${esc(f)}</p></div>`; }

  function corpo(chave) {
    const i = chave.indexOf(':'), tipo = chave.slice(0, i), resto = chave.slice(i + 1);
    if (tipo === 'camada') return visaoCamada(resto);
    if (tipo === 'arquivo') return visaoArquivo(resto);
    if (tipo === 'lig') { const [a, b] = resto.split('|'); return visaoLigacao(a, b); }
    return '';
  }

  // ---------- código: qualquer linguagem ----------
  const KW = new Set('abstract and as async await break case catch class const continue def default defer del delete do echo elif else elseif enum except export extends false final finally fn for foreach from func function global go if implements import in include instanceof interface is lambda let match mod module namespace new nil none not null or package pass private protected pub public raise readonly require require_once return self static struct super switch this throw trait true try type typeof use var void when where while with yield'.split(' '));
  const TOK = /(\/\*[\s\S]*?\*\/|\/\/[^\n]*|#(?!\[)[^\n]*|<!--[\s\S]*?-->)|("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`)|(\$[A-Za-z_]\w*)|(\b\d[\d_.]*\b)|([A-Za-z_]\w*)(?=\s*\()|([A-Za-z_]\w*)/g;
  function realcar(txt) { const out = []; let i = 0, m;
    TOK.lastIndex = 0;
    while ((m = TOK.exec(txt))) { if (m.index > i) out.push(['', txt.slice(i, m.index)]);
      const [t, com, str, vari, num, fn, pal] = m;
      out.push([com ? 'c-com' : str ? 'c-str' : vari ? 'c-var' : num ? 'c-num' : fn ? (KW.has(fn.toLowerCase()) ? 'c-kw' : 'c-fn') : KW.has(pal.toLowerCase()) ? 'c-kw' : /^[A-Z]/.test(pal) ? 'c-tipo' : '', t]); i = m.index + t.length; }
    if (i < txt.length) out.push(['', txt.slice(i)]);
    const linhas = [[]]; out.forEach(([c, t]) => t.split('\n').forEach((parte, k) => { if (k) linhas.push([]); if (parte) { const h = esc(parte).replace(/•{6}/g, '<span class="c-mask" title="valor escondido">••••••</span>'); linhas[linhas.length - 1].push(c ? `<span class="${c}">${h}</span>` : h); } }));
    return linhas.map(l => l.join('')); }
  function abrirCodigo(f, linha) {
    const reg = codigo()[f]; if (!reg) return;
    const mets = (D.arquivos[f] || {}).metodos || [], [tipoN, tipoC] = tipoDe(f), linhas = realcar(reg.texto), ext = (f.split('.').pop() || '').toUpperCase();
    const ed = linkEditor(f, linha);
    document.body.insertAdjacentHTML('beforeend', `<div class="modal-fundo"><div class="modal cx" role="dialog" aria-modal="true" aria-label="Código de ${esc(base(f))}">
      <header class="m-topo"><div><span class="pilula ${tipoC}">${tipoN}</span> <span class="pilula s-neutro">${esc(ext)}</span><h3>${esc(base(f))}</h3><p class="caminho">${esc(f)} · ${linhas.length} linhas</p></div>
        <div class="acoes"><button type="button" class="btn" data-copiar="${esc(f)}">Copiar</button>${ed ? `<a class="btn" href="${esc(ed)}">Abrir no editor</a>` : ''}<button type="button" class="btn" data-fechar-cod>Fechar</button></div></header>
      ${reg.escondidos ? `<p class="m-aviso">${reg.escondidos} ${reg.escondidos > 1 ? 'valores escondidos' : 'valor escondido'} por parecer segredo. O nome continua visível; o valor, não.</p>` : ''}
      <div class="m-corpo${mets.length ? '' : ' sem-metodos'}">${mets.length ? `<nav class="m-met" aria-label="Métodos"><p class="tipo">Métodos</p>${mets.map(([n, l]) => `<button type="button" data-ir="${l}">${esc(n)}()<span>${l}</span></button>`).join('')}</nav>` : ''}
        <pre class="m-cod"><code>${linhas.map((l, k) => `<span class="ln" id="ln-${k + 1}"><i>${k + 1}</i>${l || ' '}</span>`).join('')}</code></pre></div></div></div>`);
    document.querySelector('.modal-fundo [data-fechar-cod]').focus();
    if (linha) irLinha(linha); }
  function irLinha(l) { const m = document.querySelector('.modal-fundo'); if (!m) return; m.querySelectorAll('.ln.on').forEach(x => x.classList.remove('on'));
    const el = m.querySelector('#ln-' + l); if (el) { el.classList.add('on'); el.scrollIntoView({ block: 'center' }); } }
  function fecharCodigo() { const m = document.querySelector('.modal-fundo'); if (m) m.remove(); }

  // ---------- abrir e fechar o painel lateral ----------
  const gaveta = document.querySelector('.gaveta');
  let hist = [];
  function abrir(chave) {
    if (hist[hist.length - 1] !== chave) hist.push(chave);
    const topo = `<div class="gav-topo">${hist.length > 1 ? '<button type="button" class="btn" data-voltar>Voltar</button>' : '<span></span>'}<span class="acoes">${botaoTema}<button type="button" class="btn" data-fechar aria-label="Fechar">Fechar</button></span></div>`;
    gaveta.innerHTML = topo + corpo(chave); gaveta.hidden = false; gaveta.scrollTop = 0;
    const g = chave.startsWith('camada:') ? chave.slice(7) : chave.startsWith('arquivo:') ? camadaDe(chave.slice(8)) : null;
    const [la, lb] = chave.startsWith('lig:') ? chave.slice(4).split('|') : [];
    document.querySelectorAll('[data-diag] svg').forEach(svg => { svg.querySelectorAll('.on').forEach(x => x.classList.remove('on'));
      svg.classList.toggle('focado', !!(g || la));
      if (g) svg.querySelectorAll(`[data-camada="${CSS.escape(g)}"],[data-de="${CSS.escape(g)}"],[data-para="${CSS.escape(g)}"]`).forEach(x => x.classList.add('on'));
      if (la) svg.querySelectorAll(`[data-de="${CSS.escape(la)}"][data-para="${CSS.escape(lb)}"]`).forEach(x => x.classList.add('on')); });
    document.querySelectorAll('.ficha').forEach(f => f.classList.toggle('esmaece', !!g && f.dataset.camada !== g));
  }
  function fechar() { hist = []; gaveta.hidden = true;
    document.querySelectorAll('[data-diag] svg').forEach(svg => { svg.classList.remove('focado'); svg.querySelectorAll('.on').forEach(x => x.classList.remove('on')); });
    document.querySelectorAll('.ficha').forEach(f => f.classList.remove('esmaece')); }

  // ---------- exportar ----------
  function baixar(blob, nome) { const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = nome; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 2000); }
  function exportar(tipo) {
    if (tipo === 'pdf') return window.print();
    // um arquivo por aplicação: no monorepo cada uma tem o próprio desenho
    const svgs = [...document.querySelectorAll('[data-diag] svg')];
    svgs.forEach((svg, i) => setTimeout(() => {
      const app = svg.closest('[data-diag]').dataset.app || '';
      const nome = 'conexoes' + (svgs.length > 1 ? '-' + (app === '.' ? 'raiz' : app.replace(/[^\w.-]+/g, '-')) : '');
      const xml = new XMLSerializer().serializeToString(svg);
      if (tipo === 'svg') return baixar(new Blob([xml], { type: 'image/svg+xml' }), nome + '.svg');
      const img = new Image(), vb = svg.viewBox.baseVal;
      img.onload = () => { const c = document.createElement('canvas'); c.width = vb.width * 2; c.height = vb.height * 2; c.getContext('2d').drawImage(img, 0, 0, c.width, c.height); c.toBlob(b => baixar(b, nome + '.png')); };
      img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(xml);
    }, i * 400));
  }

  // ---------- imprimir pelo navegador: claro e com o detalhe técnico aberto ----------
  let antes = null;
  window.addEventListener('beforeprint', () => {
    const det = document.getElementById('detalhe');
    antes = { tema: document.body.dataset.tema, aberto: det ? det.open : true };
    document.body.dataset.tema = 'claro'; if (det) det.open = true; desenhar();
  });
  window.addEventListener('afterprint', () => {
    if (!antes) return;
    const det = document.getElementById('detalhe');
    document.body.dataset.tema = antes.tema; if (det) det.open = antes.aberto; desenhar(); antes = null;
  });

  // ---------- eventos ----------
  document.addEventListener('click', e => {
    const t = e.target;
    const btnExp = t.closest('.exportar > button');
    if (btnExp) { const m = btnExp.nextElementSibling; m.hidden = !m.hidden; btnExp.setAttribute('aria-expanded', String(!m.hidden)); return; }
    const it = t.closest('[data-exp]');
    if (it) { it.closest('.menu-exp').hidden = true; exportar(it.dataset.exp); return; }
    if (!t.closest('.exportar')) document.querySelectorAll('.menu-exp').forEach(m => { m.hidden = true; });
    if (t.closest('[data-tema-alterna]')) { document.body.dataset.tema = document.body.dataset.tema === 'escuro' ? 'claro' : 'escuro'; desenhar(); return; }
    const cb = t.closest('[data-codigo]');
    if (cb) { abrirCodigo(cb.dataset.codigo, +cb.dataset.linha || 0); return; }
    const ml = t.closest('[data-ir]');
    if (ml) { irLinha(+ml.dataset.ir); return; }
    if (t.closest('[data-fechar-cod]') || t.matches('.modal-fundo')) { fecharCodigo(); return; }
    const cp = t.closest('[data-copiar]');
    if (cp) { const reg = codigo()[cp.dataset.copiar]; if (navigator.clipboard && reg) navigator.clipboard.writeText(reg.texto); cp.textContent = 'Copiado'; setTimeout(() => { cp.textContent = 'Copiar'; }, 1400); return; }
    const vab = t.closest('[data-vaba]');
    if (vab) { const box = vab.closest('.va'); box.querySelectorAll('[data-vaba]').forEach(b => b.setAttribute('aria-selected', String(b === vab)));
      box.querySelectorAll('[data-vpainel]').forEach(p => { p.hidden = p.dataset.vpainel !== vab.dataset.vaba; }); return; }
    if (t.closest('[data-voltar]')) { hist.pop(); const ant = hist.pop(); ant ? abrir(ant) : fechar(); return; }
    if (t.closest('[data-fechar]')) { fechar(); return; }
    const alvo = t.closest('[data-ver]');
    if (alvo) { e.preventDefault(); abrir(alvo.dataset.ver); }
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Enter' && e.target.matches('[data-ver], [data-codigo]')) { e.preventDefault(); e.target.click(); }
    if (e.key === 'Escape') { if (document.querySelector('.modal-fundo')) fecharCodigo(); else fechar(); }
  });
  document.addEventListener('input', e => { const inp = e.target.closest('[data-filtro]'); if (!inp) return;
    const q = inp.value.trim().toLowerCase(), box = inp.closest('[data-vpainel]'), itens = box.querySelectorAll('.ca'); let n = 0;
    itens.forEach(li => { const ok = !q || li.dataset.nome.includes(q); li.hidden = !ok; n += ok; });
    box.querySelector('[data-cont]').textContent = `${n} de ${itens.length}`; });
})();
