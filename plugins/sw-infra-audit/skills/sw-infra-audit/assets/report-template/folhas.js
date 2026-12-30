(async () => {
  // Distribui os blocos de cada parte em folhas A4. O título final é a prova de que terminou: quem gera
  // o PDF confere (build_report.py).
  const LIVRE_QUE_DIVIDE = 0.4, LIVRE_QUE_FORCA = 0.75, OCUPACAO_MINIMA = 0.25, FOLGA = 16, PALAVRA_LONGA = 80;
  const DIVISIVEIS = "[data-divide],table,tbody,ul,ol", CABECA = "thead,colgroup,[data-cabeca]",
    TITULOS = "h2,h3,h4,h5,.bl-nivel,.bl-mini";
  let alturaUtil = 0;
  await Promise.all([...document.fonts].map(f => f.load()));
  const origem = document.getElementById("origem"), saida = document.getElementById("folhas");
  const e = n => n.nodeType === 1;
  const vazio = n => n.nodeType === 3 && !n.data.trim();
  const fundo = n => {
    if (e(n)) return n.getBoundingClientRect().bottom;
    const r = document.createRange(); r.selectNodeContents(n); return r.getBoundingClientRect().bottom;
  };
  const limite = c => c.getBoundingClientRect().bottom + 1;
  // Mede o conteúdo, não a caixa: coluna esticada pelo grid e margem de baixo não contam.
  function passa(no, base) {
    if (!e(no)) return !vazio(no) && fundo(no) > base - FOLGA;
    if (no.matches("svg,img")) return fundo(no) > base - FOLGA;
    return [...no.childNodes].some(f => passa(f, base));
  }
  const ocupado = c => c.lastElementChild
    ? (fundo(c.lastElementChild) - c.getBoundingClientRect().top) / c.clientHeight : 0;

  function partirTexto(no, base) {
    const r = document.createRange(); let a = 0, b = no.length;
    while (a < b) {
      const m = (a + b + 1) >> 1; r.setStart(no, 0); r.setEnd(no, m);
      if (r.getBoundingClientRect().bottom <= base - FOLGA) a = m; else b = m - 1;
    }
    let corte = Math.max(no.data.lastIndexOf(" ", a), no.data.lastIndexOf("\n", a - 1) + 1);
    if (a - corte > PALAVRA_LONGA || corte <= 0) corte = a;   // sem espaço por perto (JSON, chave longa): corta na letra
    return corte > 0 && no.data.slice(0, corte).trim() ? no.splitText(corte) : null;
  }

  // Tira de `no` o que passa de `base` e devolve num clone. null: nada ficaria, então nada mudou.
  function partir(no, base, forcar) {
    if (no.nodeType === 3) return forcar ? partirTexto(no, base) : null;
    if (no.matches("svg,img,thead") || !(forcar || no.matches(DIVISIVEIS))) return null;
    if (no.matches("[data-inteiro]") && no.offsetHeight < alturaUtil) return null;
    if (no.matches("p,pre,li,tr") && no.offsetHeight < alturaUtil / 2) return null;
    const resto = no.cloneNode(false); resto.removeAttribute("id");
    const filhos = [...no.childNodes].filter(f => !vazio(f));
    if (no.matches("[data-colunas],tr")) {
      const partes = filhos.map(f => passa(f, base) ? partir(f, base, true) : f.cloneNode(false));
      // coluna que já acabou não conta como avanço: sem isto, a que não cabe andaria de folha em folha para sempre
      if (filhos.every((f, i) => !partes[i] || !f.textContent.trim())) return null;
      filhos.forEach((f, i) => {
        if (!partes[i]) { partes[i] = f.cloneNode(false); partes[i].append(...f.childNodes); }
        partes[i].removeAttribute("id");
      });
      resto.append(...partes);
      return resto;
    }
    let i = filhos.findIndex(f => passa(f, base));
    if (i < 0) return null;
    const r = partir(filhos[i], base, forcar);
    while (!r && i > 0 && e(filhos[i - 1]) && filhos[i - 1].matches(TITULOS)) i--;
    const antes = filhos.slice(0, i), cabecas = antes.filter(f => e(f) && f.matches(CABECA));
    if (!r && antes.length === cabecas.length) return null;
    resto.append(...cabecas.map(c => c.cloneNode(true)), ...(r ? [r] : []), ...filhos.slice(r ? i + 1 : i));
    return resto;
  }

  function folha(parte, continua) {
    const f = parte.cloneNode(false); f.classList.add("folha");
    if (continua) { f.removeAttribute("id"); f.classList.add("continua"); }
    for (const p of parte.children) f.append(p.cloneNode(!p.matches(".pt-c") && !(continua && p.matches(".pt-q"))));
    saida.append(f); return f.querySelector(".pt-c");
  }

  function distribuir(parte) {
    const folhas = [folha(parte, false)], fila = [...parte.querySelector(".pt-c").children];
    while (fila.length) {
      let c = folhas.at(-1); const b = fila.shift(), livre = 1 - ocupado(c), nova = !c.children.length;
      alturaUtil = c.clientHeight;
      c.append(b);
      if (!passa(b, limite(c))) continue;
      const resto = nova || livre > LIVRE_QUE_DIVIDE
        ? partir(b, limite(c), nova || livre > LIVRE_QUE_FORCA) : null;
      if (resto) fila.unshift(resto);
      else if (nova) throw new Error("bloco maior que a folha: " + b.className);
      else { b.remove(); fila.unshift(b); }
      if (fila.length) folhas.push(folha(parte, true));
    }
    const [penultima, ultima] = [folhas.at(-2), folhas.at(-1)];
    while (penultima && ocupado(ultima) < OCUPACAO_MINIMA) {
      const b = penultima.lastElementChild;
      if (penultima.children.length > 1 && b.offsetHeight / ultima.clientHeight < 1 - ocupado(ultima)) { ultima.prepend(b); continue; }
      const t = penultima.getBoundingClientRect(), r = partir(b, t.top + t.height * 0.6, true);
      if (r) ultima.prepend(r);
      break;
    }
  }

  [...origem.children].forEach(distribuir);
  origem.remove();
  const total = saida.children.length;
  [...saida.children].forEach((f, i) => { f.querySelector(".pt-n").textContent = `${i + 1} de ${total}`; });
  document.title = `Auditoria de infraestrutura, ${total} folhas`;
})().catch(e => { document.title = "Auditoria incompleta: " + e.message; });
