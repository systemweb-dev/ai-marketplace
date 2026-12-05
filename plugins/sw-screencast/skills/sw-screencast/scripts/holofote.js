// holofote: escurece a tela, recorta o elemento com um anel suave e mostra um balão curto
// fica abaixo do cursor (2147483646) e do flash do gravar (2147483647)
window.__swHolofote = (el, texto, ms = 2500) => new Promise((pronto) => {
  document.getElementById('__sw-holofote')?.remove();
  el.scrollIntoView({ block: 'center', inline: 'nearest' });
  const m = 8;
  const sombra = (brilho) => `0 0 0 9999px rgba(15,23,42,.6),0 0 0 3px rgba(255,255,255,.95),0 0 ${brilho}`;
  const raiz = document.createElement('div');
  raiz.id = '__sw-holofote';
  raiz.style.cssText = 'position:fixed;inset:0;z-index:2147483645;pointer-events:none;opacity:0;transition:opacity .3s ease';
  const estilo = document.createElement('style');
  estilo.textContent = `@keyframes __swPulso{0%,100%{box-shadow:${sombra('18px 4px rgba(56,189,248,.45)')}}`
    + `50%{box-shadow:${sombra('32px 10px rgba(56,189,248,.7)')}}}`;
  const furo = document.createElement('div');
  furo.className = '__sw-furo';
  furo.style.cssText = `position:fixed;border-radius:12px;box-shadow:${sombra('18px 4px rgba(56,189,248,.45)')};`
    + 'animation:__swPulso 1.2s ease-in-out infinite';
  raiz.append(estilo, furo);
  let balao = null;
  if (texto) {
    balao = document.createElement('div');
    balao.className = '__sw-balao';
    balao.textContent = texto;
    balao.style.cssText = 'position:fixed;max-width:420px;padding:10px 16px;border-radius:10px;background:#fff;color:#0f172a;'
      + 'font:600 20px/1.3 system-ui,sans-serif;box-shadow:0 8px 24px rgba(0,0,0,.25)';
    raiz.append(balao);
  }
  const posicionar = () => {
    const r = el.getBoundingClientRect();
    Object.assign(furo.style, { left: `${r.left - m}px`, top: `${r.top - m}px`,
      width: `${r.width + 2 * m}px`, height: `${r.height + 2 * m}px` });
    if (balao) {
      const abaixo = r.bottom + m + 80 < innerHeight;
      balao.style.left = `${Math.max(16, Math.min(r.left, innerWidth - 436))}px`;
      balao.style.top = `${abaixo ? r.bottom + m + 14 : Math.max(16, r.top - m - 64)}px`;
    }
  };
  const acompanhar = () => { if (!raiz.isConnected) return; posicionar(); requestAnimationFrame(acompanhar); };
  posicionar();
  document.documentElement.append(raiz);
  requestAnimationFrame(() => { raiz.style.opacity = '1'; acompanhar(); });
  setTimeout(() => { raiz.style.opacity = '0'; setTimeout(() => raiz.remove(), 300); }, ms);
  setTimeout(pronto, 320);
});
