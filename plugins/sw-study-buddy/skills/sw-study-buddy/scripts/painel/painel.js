(() => {
  const D = JSON.parse(document.getElementById('dados').textContent);
  // "hoje" é o dia em que a página abre, não o do build: aberta dias depois, ainda mostra o que venceu
  const AGORA = new Date();
  const HOJE = `${AGORA.getFullYear()}-${String(AGORA.getMonth() + 1).padStart(2, '0')}-${String(AGORA.getDate()).padStart(2, '0')}`;
  const TEMA = D.tema.titulo;
  D.revisoes.forEach(r => { r.vencida = !!r.due && r.due <= HOJE; });
  const esc = s => String(s == null ? '' : s).replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);
  const pad = n => esc(String(n).padStart(2, '0'));
  const MODS = D.modulos;
  const TODOS = MODS.flatMap(m => m.topicos.map(t => ({ ...t, m })));
  const TOTAL = TODOS.length;
  const feitos = new Set(TODOS.filter(t => t.estado === 'done').map(t => t.s));
  const VENCIDAS = D.revisoes.filter(r => r.vencida);
  const dias = new Set(D.log.map(e => e.dia));
  const ARROW = '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg>';
  const LUPA = '<svg viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="m20 20-3.5-3.5"/></svg>';
  const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];
  const SEMANA = ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'];
  const dataCurta = iso => { if (!iso) return ''; const [y, m, d] = iso.split('-').map(Number); const dt = new Date(y, m - 1, d); return `${SEMANA[dt.getDay()]}, ${d} ${MESES[m - 1]}`; };
  const diasAtras = iso => { const [y, m, d] = iso.split('-').map(Number), [Y, M, DD] = HOJE.split('-').map(Number); return Math.round((new Date(Y, M - 1, DD) - new Date(y, m - 1, d)) / 864e5); };

  // ---------- estado só de interface (os números vêm de D) ----------
  const S = { vista: 'painel', topico: D.atual || 1, idx: 0, virada: false, filtro: 'todos', busca: '', glo: '' };
  const st = t => t.estado;
  const atual = () => TODOS.find(t => t.s === D.atual);
  const feitosM = m => m.topicos.filter(t => feitos.has(t.s)).length;
  const novoTema = () => feitos.size === 0 && !D.log.length;
  const minT = t => t.min ? `~${t.min} min` : 'ainda não escrito';

  // ---------- peças ----------
  function anel(size = 150) {
    const f = feitos.size, r = 54, C = 2 * Math.PI * r;
    return `<svg class="ring" style="width:${size}px" viewBox="0 0 140 140" role="img" aria-label="${f} de ${TOTAL} tópicos feitos">
      <circle cx="70" cy="70" r="${r}" class="ring-bg"/>
      <circle cx="70" cy="70" r="${r}" class="ring-fg" style="opacity:${f ? 1 : 0}" stroke-dasharray="${Math.max(C * f / Math.max(TOTAL, 1), 6)} ${C}" transform="rotate(-90 70 70)"/>
      <text x="70" y="70" class="ring-n">${f}</text><text x="70" y="92" class="ring-t">de ${TOTAL}</text></svg>`;
  }
  function heat(semanas = 26) {
    const [Y, M, DD] = HOJE.split('-').map(Number), fim = new Date(Y, M - 1, DD), n = semanas * 7, ini = new Date(fim);
    ini.setDate(fim.getDate() - n + 1);
    let out = '', meses = [];
    for (let i = 0; i < n; i++) {
      const d = new Date(ini); d.setDate(ini.getDate() + i);
      const k = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
      if (d.getDate() === 1 || i === 0) meses.push(MESES[d.getMonth()]);
      out += `<i class="hd ${dias.has(k) ? 'on' : ''} ${k === HOJE ? 'hoje' : ''}" data-dia="${k}" title="${pad(d.getDate())}/${pad(d.getMonth() + 1)}"></i>`;
    }
    return `<div class="heat">${out}</div><div class="heat-leg">${meses.map(m => `<span>${m}</span>`).join('')}</div>`;
  }
  const btnCopiar = (txt, rot, cls = 'sec') => `<button class="btn ${cls}" data-copiar="${esc(txt)}">${rot}<small>copiar pro chat</small></button>`;

  // ---------- páginas ----------
  function pPainel() {
    const a = atual(), ultimo = [...dias].sort().pop();
    const quando = !ultimo ? 'Tema novo' : ultimo === HOJE ? 'Você estudou hoje' : `Último estudo em ${dataCurta(ultimo)}, há ${diasAtras(ultimo)} dia${diasAtras(ultimo) === 1 ? '' : 's'}`;
    const ultProva = D.provas.length ? D.provas[D.provas.length - 1] : null;
    return `<header class="b-topo"><div><span class="eyebrow">Painel do tema</span><h1>${esc(TEMA)}</h1></div><p class="b-sub">${quando}</p></header>
    <div class="b-grade">
      ${a ? `<a class="cel hero" href="#" data-topico="${a.s}" data-n="${pad(a.s)}">
        <span class="h-eb">${novoTema() ? 'Comece por aqui' : 'Continuar de onde parei'}</span>
        <h2>${esc(a.titulo)}</h2><p class="h-meta">Módulo ${a.m.n} · tópico ${pad(a.s)} de ${TOTAL}${a.min ? ` · ~${a.min} min` : ''}</p>
        <span class="h-btn">Abrir o tópico ${ARROW}</span></a>`
      : `<div class="cel hero" data-n="${pad(TOTAL)}"><span class="h-eb">${TOTAL ? 'Trilha concluída' : 'Trilha vazia'}</span><h2>${TOTAL ? `Você terminou os ${TOTAL} tópicos` : 'Ainda não há tópicos'}</h2><p class="h-meta">${TOTAL ? 'Faça as provas que faltam para fechar o tema.' : 'Peça a trilha ao tutor no chat.'}</p></div>`}
      <div class="cel anel" data-ir="trilha" role="button" tabindex="0">${anel()}
        <ul class="mod-barras">${MODS.map(m => `<li class="${m.topicos.some(t => t.s === D.atual) ? 'agora' : ''}"><span class="mb-n">${m.n}</span><span class="mb-t">${esc(m.titulo)}</span>
          <span class="mb-bar"><i style="width:${100 * feitosM(m) / Math.max(m.topicos.length, 1)}%"></i></span><em>${feitosM(m)}/${m.topicos.length}</em></li>`).join('')}</ul></div>
      <div class="cel rev"><div class="c-cab"><span>Revisões vencidas</span></div>
        <b class="big ${VENCIDAS.length ? 'warn' : ''}">${VENCIDAS.length}</b>
        ${VENCIDAS.length ? `<ul class="rev-cards">${VENCIDAS.slice(0, 3).map(r => `<li data-ir="revisoes" role="button" tabindex="0"><b>${esc(r.conceito)}</b><small>tópico ${pad(r.topico)} · venceu em ${esc(dataCurta(r.due))}</small></li>`).join('')}</ul>
          <button class="btn prim" data-ir="revisoes">Revisar agora ${ARROW}</button>`
        : `<p class="vazio">${D.revisoes.length ? 'Tudo em dia. A próxima vence em ' + esc(dataCurta(D.revisoes.map(r => r.due).sort()[0])) + '.' : 'A primeira aparece um dia depois de você concluir um tópico.'}</p>`}</div>
      <div class="cel fracos" data-ir="revisoes" role="button" tabindex="0"><div class="c-cab"><span>Pontos fracos</span></div><b class="big">${D.fracos.length}</b>
        ${D.fracos.length ? `<ul class="lista">${D.fracos.map(f => `<li><span class="dot warn"></span>${esc(f.conceito)}</li>`).join('')}</ul>` : '<p class="vazio">Conceito que você errar na revisão ou na prova aparece aqui até o próximo acerto.</p>'}</div>
      <div class="cel stats" data-ir="diario" role="button" tabindex="0">
        <div><span>Streak</span><b>${D.streak.count}</b><small>melhor: ${D.streak.best} dia${D.streak.best === 1 ? '' : 's'}</small></div>
        <div><span>XP</span><b>${D.xp}</b><small>10 por tópico</small></div>
        <div data-ir="provas"><span>Provas</span><b>${D.provas.length}</b><small>${ultProva ? `última: ${ultProva.nota}/${ultProva.total}` : 'ao fechar o módulo 1'}</small></div></div>
      <div class="cel cal"><div class="c-cab"><span>Dias de estudo</span><em>${dias.size ? dias.size + ' dia' + (dias.size > 1 ? 's' : '') + ' registrado' + (dias.size > 1 ? 's' : '') : 'nenhum ainda'}</em></div>${heat()}</div>
    </div>`;
  }

  function pTrilha() {
    const faltam = TODOS.filter(t => t.estado === 'pending').length;
    const q = S.busca.trim().toLowerCase();
    const passa = t => (S.filtro === 'todos' || S.filtro === st(t)) && (!q || t.titulo.toLowerCase().includes(q));
    const chip = (id, rot) => `<button class="chip-f ${S.filtro === id ? 'on' : ''}" data-filtro="${id}">${rot}</button>`;
    const mods = MODS.map(m => ({ m, ts: m.topicos.filter(passa) })).filter(x => x.ts.length);
    const a = atual();
    return `<header class="pg-h"><span class="eyebrow">Trilha</span><h1>${feitos.size} de ${TOTAL} tópicos</h1><p>${MODS.length} módulo${MODS.length === 1 ? '' : 's'}. Clique num tópico para ver o resumo dele.</p></header>
    <div class="kpis">
      <button class="kpi" data-filtro="done"><span>Feitos</span><b>${feitos.size}</b></button>
      ${a ? `<button class="kpi destaque" data-topico="${a.s}"><span>Agora</span><b>${pad(a.s)}</b><small>${esc(a.titulo)}</small></button>` : '<div class="kpi"><span>Agora</span><b>-</b></div>'}
      <button class="kpi" data-filtro="pending"><span>Faltam</span><b>${faltam}</b></button>
      <button class="kpi" data-ir="revisoes"><span>Revisões na fila</span><b>${D.revisoes.length}</b></button>
    </div>
    <div class="filtros">${chip('todos', 'Todos')}${chip('done', 'Feitos')}${chip('current', 'Agora')}${chip('pending', 'Faltam')}
      <label class="busca">${LUPA}<input type="search" data-busca placeholder="Buscar tópico" aria-label="Buscar tópico" value="${esc(S.busca)}"></label></div>
    ${mods.length ? `<div class="mod-grid">${mods.map(({ m, ts }) => `<article class="mod-card ${m.topicos.some(t => t.s === D.atual) ? 'agora' : ''}">
      <header><span class="vw-mn">${m.n}</span><div><b>${esc(m.titulo)}</b><small>${feitosM(m)} de ${m.topicos.length}</small></div>
        <span class="mb-bar"><i style="width:${100 * feitosM(m) / Math.max(m.topicos.length, 1)}%"></i></span></header>
      <ol>${ts.map(t => `<li><a href="#" class="vw-top ${t.estado}" data-topico="${t.s}"><span class="td"></span><span class="tn">${pad(t.s)}</span><span class="tt">${esc(t.titulo)}</span><em>${t.estado === 'done' ? 'feito' : t.estado === 'current' ? 'agora' : t.min ? t.min + ' min' : ''}</em></a></li>`).join('')}</ol>
    </article>`).join('')}</div>`
      : `<div class="vw-vazio"><b>0</b><span>${TOTAL ? `tópicos com "${esc(S.busca)}" neste filtro. <a href="#" data-limpar>Limpar</a>` : 'A trilha ainda não foi criada. Peça ao tutor no chat.'}</span></div>`}`;
  }

  function pRevisoes() {
    const fila = VENCIDAS;
    const head = `<header class="pg-h"><span class="eyebrow">Revisões</span><h1>${fila.length ? `${fila.length} conceito${fila.length > 1 ? 's' : ''} para revisar` : 'Em dia'}</h1>
      <p>Responda de cabeça antes de virar o cartão. Errou, ele volta amanhã. Acertou, o intervalo dobra: 1, 2, 4 e 8 dias.</p></header>`;
    let sessao;
    if (S.idx < fila.length) {
      const r = fila[S.idx], n = S.idx + 1;
      sessao = `<div class="cel sessao"><div class="c-cab"><span>Cartão ${n} de ${fila.length}</span><em>tópico ${pad(r.topico)}</em></div>
        <div class="s-prog"><i style="width:${100 * S.idx / fila.length}%"></i></div>
        <button class="carta ${S.virada ? 'virada' : ''}" data-virar><span class="c-frente"><small>${esc(r.conceito)}</small><b>${esc(r.pergunta || r.conceito)}</b><em>clique para ver a resposta</em></span>
          <span class="c-verso"><small>resposta</small><b>${esc(r.resposta || 'Sem resposta guardada: revise com o tutor.')}</b></span></button>
        <div class="s-acoes">${S.virada
          ? `<button class="btn ok" data-copiar="${esc(`Painel: revisei "${r.conceito}" e acertei`)}" data-avancar>Acertei</button><button class="btn sec" data-copiar="${esc(`Painel: revisei "${r.conceito}" e errei`)}" data-avancar>Errei</button>`
          : '<button class="btn prim" data-virar>Ver resposta</button>'}
          ${btnCopiar(`Painel: me revisa "${r.conceito}"`, 'Revisar com o tutor')}</div></div>`;
    } else if (fila.length) {
      sessao = `<div class="cel sessao fim"><span class="fim-n">${fila.length}/${fila.length}</span><h2>Cartões vistos</h2><p>Cole os pedidos no chat para o tutor registrar. O painel se atualiza depois.</p>
        ${D.atual ? `<button class="btn prim" data-topico="${D.atual}">Seguir para o tópico ${pad(D.atual)} ${ARROW}</button>` : ''}</div>`;
    } else {
      sessao = `<div class="cel sessao fim"><span class="fim-n">0</span><h2>${D.revisoes.length ? 'Nada vencido hoje' : 'Nada para revisar ainda'}</h2><p>${D.revisoes.length ? 'A agenda ao lado mostra quando cada conceito volta.' : 'Conclua um tópico e o primeiro cartão aparece no dia seguinte.'}</p>
        ${D.atual ? `<button class="btn prim" data-topico="${D.atual}">Abrir o tópico ${pad(D.atual)} ${ARROW}</button>` : ''}</div>`;
    }
    const agenda = [...D.revisoes].sort((a, b) => a.due.localeCompare(b.due))
      .map(r => `<li><span class="dot ${r.vencida ? 'warn' : 'ok'}"></span><span>${esc(r.conceito)}</span><em>${r.vencida ? 'vencida' : esc(dataCurta(r.due))}</em></li>`).join('');
    const fracos = D.fracos.length ? `<div class="cel fr-lista"><div class="c-cab"><span>Pontos fracos</span></div><ul class="lista">${D.fracos.map(f => `<li><span class="dot warn"></span><span>${esc(f.conceito)}</span><em>${f.falhas} erro${f.falhas > 1 ? 's' : ''}</em></li>`).join('')}</ul></div>` : '';
    return head + `<div class="b-grade">${sessao}
      <div class="cel agenda"><div class="c-cab"><span>Agenda</span></div>${agenda ? `<ul class="lista">${agenda}</ul>` : '<p class="vazio">Vazia.</p>'}</div>
      <div class="cel como"><div class="c-cab"><span>Como funciona</span></div><div class="esc"><span><b>1</b>dia</span><span><b>2</b>dias</span><span><b>4</b>dias</span><span><b>8</b>dias</span></div>
        <p class="vazio">Cada acerto empurra o conceito para o próximo intervalo.</p></div>${fracos}</div>`;
  }

  function pProvas() {
    return `<header class="pg-h"><span class="eyebrow">Provas</span><h1>Uma prova por módulo</h1><p>Libera quando todos os tópicos do módulo estão feitos. Os conceitos errados viram pontos fracos.</p></header>
    ${MODS.length ? `<div class="prova-grid">${MODS.map(m => {
      const f = feitosM(m), lib = m.topicos.length && f === m.topicos.length, feitas = D.provas.filter(p => p.modulo === m.n), ult = feitas[feitas.length - 1];
      return `<button class="cel prova ${lib && !ult ? 'lib' : ''}" data-prova="${m.n}"><span class="pv-n">${m.n}</span><b>${esc(m.titulo)}</b>
        <span class="mb-bar"><i style="width:${100 * f / Math.max(m.topicos.length, 1)}%"></i></span>
        <small>${ult ? `nota ${ult.nota}/${ult.total} em ${esc(dataCurta(ult.data))}` : lib ? 'liberada' : `faltam ${m.topicos.length - f} tópico${m.topicos.length - f > 1 ? 's' : ''}`}</small>
        <span class="pv-st">${ult ? 'feita' : lib ? 'fazer a prova' : 'bloqueada'}</span></button>`; }).join('')}</div>`
      : '<div class="vw-vazio"><b>0</b><span>Sem módulos ainda.</span></div>'}`;
  }

  function modalProva(n) {
    const m = MODS.find(x => x.n === n), f = feitosM(m), lib = m.topicos.length && f === m.topicos.length;
    const feitas = D.provas.filter(p => p.modulo === n), ult = feitas[feitas.length - 1];
    const prox = m.topicos.find(t => !feitos.has(t.s));
    const corpo = ult
      ? `<p class="m-quando">Nota <b>${ult.nota}/${ult.total}</b> em ${esc(dataCurta(ult.data))}.</p>${ult.erros.length ? `<p class="m-quando">Errou: ${ult.erros.map(esc).join(', ')}.</p>` : '<p class="m-quando">Nenhum erro.</p>'}`
      : lib ? '<p class="m-quando">Todos os tópicos do módulo estão feitos. A prova é feita no chat.</p>'
        : `<p class="m-quando">Faltam ${m.topicos.length - f} tópico${m.topicos.length - f > 1 ? 's' : ''} deste módulo.</p>`;
    const acao = lib ? btnCopiar(`Painel: quero a prova do módulo ${n}`, ult ? 'Refazer a prova' : 'Fazer a prova', 'prim')
      : prox ? `<button class="btn prim" data-topico="${prox.s}">Ir para o tópico ${pad(prox.s)} ${ARROW}</button>` : '';
    return `<div class="modal" data-fechar><div class="m-caixa" role="dialog" aria-modal="true" aria-label="Prova do módulo ${n}"><button class="m-x" data-fechar aria-label="Fechar">×</button>
      <span class="eyebrow">Prova do módulo ${n}</span><h2>${esc(m.titulo)}</h2>
      <p class="m-meta"><span class="pill ${ult || lib ? 'done' : ''}">${ult ? 'feita' : lib ? 'liberada' : 'bloqueada'}</span> ${f} de ${m.topicos.length} tópicos feitos</p>
      ${corpo}<div class="m-acoes">${acao}</div></div></div>`;
  }

  function pDiario() {
    const log = [...D.log].sort((a, b) => b.dia.localeCompare(a.dia));
    return `<header class="pg-h"><span class="eyebrow">Diário</span><h1>${log.length ? `${log.length} dia${log.length > 1 ? 's' : ''} de estudo` : 'Nenhum dia ainda'}</h1><p>Cada dia de estudo deixa uma linha: o que você fez e o XP que ganhou.</p></header>
    <div class="b-grade">
      <div class="cel d-stats"><div><span>Streak</span><b>${D.streak.count}</b></div><div><span>Melhor</span><b>${D.streak.best}</b></div><div><span>XP</span><b>${D.xp}</b></div><div><span>Dias</span><b>${dias.size}</b></div></div>
      <div class="cel cal d-cal"><div class="c-cab"><span>Últimas 26 semanas</span><em>clique num dia</em></div>${heat()}</div>
      <div class="cel d-log">${log.length ? `<ol class="dia-lista">${log.map(e => `<li><time>${esc(dataCurta(e.dia))}</time><div>
        <b>${esc(e.nota || (e.eventos.length ? e.eventos[0] : 'Estudou'))}</b>
        ${e.eventos.length ? `<p>${e.eventos.map(esc).join(' · ')}</p>` : ''}
        ${e.xp ? `<span class="dia-tags"><span>+${e.xp} XP</span></span>` : ''}</div></li>`).join('')}</ol>`
        : `<p class="vazio">Seu primeiro dia aparece aqui.${D.atual ? ` <a href="#" data-topico="${D.atual}">Começar pelo tópico ${pad(D.atual)}</a>` : ''}</p>`}</div>
    </div>`;
  }

  function pGlossario() {
    const termos = D.glossario;
    const q = S.glo.trim().toLowerCase(), vis = termos.filter(x => !q || (x.termo + ' ' + x.def).toLowerCase().includes(q));
    return `<header class="pg-h"><span class="eyebrow">Glossário</span><h1>${termos.length} termo${termos.length === 1 ? '' : 's'}</h1><p>Os termos técnicos dos tópicos que você estudou, com a definição curta e o tópico de onde vieram.</p></header>
    ${termos.length ? `<div class="filtros"><label class="busca larga">${LUPA}<input type="search" data-glo placeholder="Buscar termo" aria-label="Buscar termo" value="${esc(S.glo)}"></label></div>` : ''}
    ${vis.length ? `<div class="glo-grid">${vis.map(x => `<button class="cel termo" ${x.topico ? `data-topico="${x.topico}"` : ''}><b>${esc(x.termo)}</b><p>${esc(x.def)}</p>${x.topico ? `<small>tópico ${pad(x.topico)}</small>` : ''}</button>`).join('')}</div>`
      : `<div class="vw-vazio"><b>${termos.length ? '0' : 'A-Z'}</b><span>${termos.length ? `Nenhum termo com "${esc(S.glo)}".` : 'Os termos entram quando você conclui um tópico.'}</span></div>`}`;
  }

  function pTopico() {
    const t = TODOS.find(x => x.s === S.topico) || TODOS[0];
    if (!t) return '<div class="vw-vazio"><b>0</b><span>Sem tópicos.</span></div>';
    const s = t.estado, ant = TODOS[t.s - 2], prox = TODOS[t.s];
    const apostila = t.apostila ? `<a class="btn sec" href="topico-${t.s}.html">Abrir a apostila</a>` : '';
    const acoes = s === 'current'
      ? `${btnCopiar(`Painel: concluí o tópico ${pad(t.s)} de ${TEMA}`, 'Marcar como concluído', 'prim')}${apostila}${btnCopiar(`Painel: me explica o tópico ${pad(t.s)} de ${TEMA}`, 'Pedir explicação')}`
      : s === 'done' ? `${apostila}${btnCopiar(`Painel: me explica o tópico ${pad(t.s)} de ${TEMA}`, 'Pedir explicação')}`
        : `${btnCopiar(`Painel: quero começar o tópico ${pad(t.s)} de ${TEMA}`, 'Começar por este tópico', 'prim')}${apostila}`;
    return `<div class="trilho-mig"><a href="#" data-ir="painel">Painel</a><span>/</span><a href="#" data-ir="trilha">Trilha</a><span>/</span><span>Módulo ${t.m.n}</span></div>
    <header class="pg-h"><span class="eyebrow">Tópico ${pad(t.s)} de ${TOTAL} · ${esc(t.m.titulo)}</span><h1>${esc(t.titulo)}</h1>
      <p class="m-meta"><span class="pill ${s}">${s === 'done' ? 'feito' : s === 'current' ? 'agora' : 'falta'}</span> ${minT(t)}</p></header>
    <div class="acoes-tp">${acoes}</div>
    ${t.secoes.length ? `<div class="blocos">${t.secoes.map((h, i) => `<div class="cel bloco"><div class="bl-l"><span class="vw-mn">${i + 1}</span><b>${esc(h)}</b></div></div>`).join('')}</div>`
      : `<div class="cel aviso-tp">${t.apostila ? 'Este tópico não tem subtítulos.' : '<b>Ainda não escrito.</b> O conteúdo é gerado quando você chegar nele, no seu nível.'}</div>`}
    <div class="mo-nav">${ant ? `<a href="#" data-topico="${ant.s}">← ${pad(ant.s)} ${esc(ant.titulo)}</a>` : '<span></span>'}${prox ? `<a href="#" data-topico="${prox.s}">${pad(prox.s)} ${esc(prox.titulo)} →</a>` : ''}</div>`;
  }

  // ---------- casca ----------
  const ICO = {
    painel: '<path d="M3 10.5 12 3l9 7.5"/><path d="M5 9.5V21h14V9.5"/><path d="M10 21v-6h4v6"/>',
    trilha: '<circle cx="6" cy="19" r="2.5"/><circle cx="18" cy="5" r="2.5"/><path d="M8.5 19H17a3.5 3.5 0 0 0 0-7H7a3.5 3.5 0 0 1 0-7h8.5"/>',
    revisoes: '<path d="M3 12a9 9 0 0 1 15.5-6.2L21 8"/><path d="M21 3v5h-5"/><path d="M21 12a9 9 0 0 1-15.5 6.2L3 16"/><path d="M3 21v-5h5"/>',
    provas: '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="m9 12 2 2 4-4"/><path d="M9 3v2h6V3"/>',
    diario: '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 21V5"/><path d="M8 8h7M8 12h5"/>',
    glossario: '<path d="M4 20 9 4h2l5 16"/><path d="M6.5 13h7"/><path d="M17 8h4M19 6v4"/>',
    fogo: '<path d="M12 3c1 3 5 5 5 10a5 5 0 0 1-10 0c0-2 1-3 2-4 0 2 1 3 2 3 0-3-1-6 1-9z"/>',
    tema: '<path d="M21 12.8A9 9 0 1 1 11.2 3a7 7 0 0 0 9.8 9.8z"/>',
  };
  const ico = k => `<svg class="ico" viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICO[k]}</svg>`;
  const ABAS = [['painel', 'Painel'], ['trilha', 'Trilha'], ['revisoes', 'Revisões'], ['provas', 'Provas'], ['diario', 'Diário'], ['glossario', 'Glossário']];
  const APP = document.getElementById('app');
  const sub = [D.tema.nivel, D.tema.base && 'base ' + D.tema.base].filter(Boolean).map(esc).join(' · ');
  APP.innerHTML = `<nav class="b-nav" aria-label="Seções do tema">
      <div class="b-marca"><span class="logo">sb</span><div><b>${esc(TEMA)}</b>${sub ? `<small>${sub}</small>` : ''}</div></div>
      <div class="b-abas">${ABAS.map(([k, r]) => `<button class="b-aba" data-ir="${k}">${ico(k)}${r}${k === 'trilha' ? '<em data-conta="trilha"></em>' : k === 'revisoes' ? '<em class="warn" data-conta="rev"></em>' : ''}</button>`).join('')}</div>
      <button class="b-fogo" data-ir="diario">${ico('fogo')}<span data-conta="streak"></span></button>
      <button class="b-fogo b-tema" data-tema>${ico('tema')}<span data-conta="tema"></span></button>
    </nav>
    ${['painel', 'trilha', 'revisoes', 'provas', 'diario', 'glossario', 'topico'].map(p => `<main class="pane pg" data-pane="${p}" hidden></main>`).join('')}
    <div class="modal-slot"></div><div class="toast" role="status" aria-live="polite"></div>`;

  const PAG = { painel: pPainel, trilha: pTrilha, revisoes: pRevisoes, provas: pProvas, diario: pDiario, glossario: pGlossario, topico: pTopico };
  const q = s => APP.querySelector(s);
  function render(foco) {
    APP.querySelectorAll('.pane').forEach(p => { p.hidden = p.dataset.pane !== S.vista; if (p.hidden) p.innerHTML = ''; });
    const p = q(`.pane[data-pane="${S.vista}"]`); p.innerHTML = PAG[S.vista]();
    APP.querySelectorAll('nav [data-ir]').forEach(b => b.setAttribute('aria-current', b.classList.contains('b-aba') && (b.dataset.ir === S.vista || (S.vista === 'topico' && b.dataset.ir === 'trilha')) ? 'page' : 'false'));
    q('[data-conta="trilha"]').textContent = `${feitos.size}/${TOTAL}`;
    const r = q('[data-conta="rev"]'); r.textContent = VENCIDAS.length || ''; r.hidden = !VENCIDAS.length;
    q('[data-conta="streak"]').textContent = `streak ${D.streak.count} dia${D.streak.count === 1 ? '' : 's'}`;
    q('[data-conta="tema"]').textContent = document.documentElement.dataset.theme === 'dark' ? 'Tema claro' : 'Tema escuro';
    if (foco) { const i = p.querySelector(foco); if (i) { i.focus(); i.setSelectionRange(i.value.length, i.value.length); } }
  }
  function ir(v) { S.vista = v; q('.modal-slot').innerHTML = ''; render(); window.scrollTo({ top: 0 }); }
  function aviso(txt) {
    const el = q('.toast'); el.textContent = txt; el.classList.add('on');
    clearTimeout(el._t); el._t = setTimeout(() => el.classList.remove('on'), 2800);
  }
  function copiaManual(t) {
    q('.modal-slot').innerHTML = `<div class="modal" data-fechar><div class="m-caixa" role="dialog" aria-modal="true" aria-label="Copiar o pedido"><button class="m-x" data-fechar aria-label="Fechar">×</button>
      <span class="eyebrow">Copiar pro chat</span><h2>Copie com Ctrl+C</h2><textarea class="copia" rows="3" readonly>${esc(t)}</textarea></div></div>`;
    const a = q('.copia'); a.focus(); a.select();
  }
  function copiar(t) {
    const ok = () => aviso('Copiado. Cole no chat do Claude Code.');
    const plano = () => {
      const a = document.createElement('textarea'); a.value = t; a.style.position = 'fixed'; a.style.opacity = '0';
      document.body.appendChild(a); a.select(); let r = false;
      try { r = document.execCommand('copy'); } catch (e) { r = false; }
      a.remove(); r ? ok() : copiaManual(t);
    };
    if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(t).then(ok, plano); else plano();
  }

  APP.addEventListener('input', ev => {
    if (ev.target.matches('[data-busca]')) { S.busca = ev.target.value; render('[data-busca]'); }
    if (ev.target.matches('[data-glo]')) { S.glo = ev.target.value; render('[data-glo]'); }
  });
  APP.addEventListener('click', ev => {
    const el = s => ev.target.closest(s);
    if (el('a[href="#"]')) ev.preventDefault();
    let x;
    if ((x = el('[data-copiar]'))) {
      copiar(x.dataset.copiar);
      if (x.hasAttribute('data-avancar')) { S.idx += 1; S.virada = false; setTimeout(render, 0); }
      return;
    }
    if (el('[data-tema]')) {
      const d = document.documentElement, escuro = d.dataset.theme !== 'dark';
      if (escuro) d.dataset.theme = 'dark'; else delete d.dataset.theme;
      try { localStorage.setItem('sb-theme', escuro ? 'dark' : 'light'); } catch (e) { /* sem localStorage */ }
      render(); return;
    }
    if (el('[data-virar]')) { S.virada = !S.virada; render(); return; }
    if ((x = el('[data-filtro]'))) { S.filtro = x.dataset.filtro; S.vista = 'trilha'; render(); return; }
    if (el('[data-limpar]')) { S.busca = ''; S.filtro = 'todos'; render(); return; }
    if ((x = el('[data-prova]'))) { q('.modal-slot').innerHTML = modalProva(+x.dataset.prova); return; }
    if ((x = el('[data-topico]'))) { S.topico = +x.dataset.topico; ir('topico'); return; }
    if (ev.target.matches('[data-fechar]')) { q('.modal-slot').innerHTML = ''; return; }
    if ((x = el('[data-dia]'))) {
      const e = D.log.find(l => l.dia === x.dataset.dia);
      aviso(e ? `${dataCurta(e.dia)}: ${e.nota || e.eventos.join(', ') || 'estudou'}${e.xp ? `, +${e.xp} XP` : ''}.` : `${dataCurta(x.dataset.dia)}: sem estudo.`);
      return;
    }
    if ((x = el('[data-ir]'))) ir(x.dataset.ir);
  });
  document.addEventListener('keydown', ev => {
    if (ev.key === 'Escape') q('.modal-slot').innerHTML = '';
    if ((ev.key === 'Enter' || ev.key === ' ') && ev.target instanceof Element && ev.target.matches('[role="button"]')) { ev.preventDefault(); ev.target.click(); }
  });

  render();

  // servido pela sessão (http), a página se recarrega quando o build reescreve o arquivo, como a apostila
  if (location.protocol.startsWith('http')) {
    let lm = null;
    setInterval(async () => {
      try {
        const r = await fetch(location.pathname, { method: 'HEAD', cache: 'no-store' });
        const novo = r.headers.get('Last-Modified');
        if (lm && novo && novo !== lm) location.reload();
        lm = novo;
      } catch (e) { /* sem servidor: fica como está */ }
    }, 1500);
  }
})();
