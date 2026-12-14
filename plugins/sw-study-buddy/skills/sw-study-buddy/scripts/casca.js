(() => {
  // revisões vencidas contadas pela data do navegador, como o painel faz
  const d = new Date();
  const hoje = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`;
  document.querySelectorAll('.casca [data-venc]').forEach(el => {
    const n = JSON.parse(el.dataset.venc).filter(x => x <= hoje).length;
    el.textContent = n; el.hidden = !n;
  });
  document.addEventListener('click', ev => {
    if (!ev.target.closest('.casca [data-tema]')) return;
    const h = document.documentElement, escuro = h.dataset.theme !== 'dark';
    if (escuro) h.dataset.theme = 'dark'; else delete h.dataset.theme;
    try { localStorage.setItem('sb-theme', escuro ? 'dark' : 'light'); } catch (e) { /* sem localStorage */ }
  });
})();
