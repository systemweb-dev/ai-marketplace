// injetado em toda página; cursor visível e destaque no clique
(() => {
  try { if (window.top !== window) return; } catch { return; }
  if (window.__swCursor) return; window.__swCursor = true;
  const pos = JSON.parse(sessionStorage.getItem('__swCursorPos') || '{"x":960,"y":540}');
  const montar = () => {
    const c = document.createElement('div');
    c.id = '__sw-cursor';
    c.innerHTML = '<svg width="28" height="28" viewBox="0 0 24 24"><path d="M4 2l16 9-7 2-3 7z" fill="#111" stroke="#fff" stroke-width="1.5"/></svg>';
    c.style.cssText = `position:fixed;left:${pos.x}px;top:${pos.y}px;z-index:2147483646;pointer-events:none;transition:left .05s,top .05s`;
    document.documentElement.append(c);
    addEventListener('mousemove', (e) => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px';
      sessionStorage.setItem('__swCursorPos', JSON.stringify({ x: e.clientX, y: e.clientY })); }, true);
    addEventListener('mousedown', (e) => { const r = document.createElement('div');
      r.style.cssText = `position:fixed;left:${e.clientX - 18}px;top:${e.clientY - 18}px;width:36px;height:36px;border-radius:50%;border:3px solid #f5a524;z-index:2147483645;pointer-events:none;transition:transform .4s,opacity .4s`;
      document.documentElement.append(r); requestAnimationFrame(() => { r.style.transform = 'scale(1.8)'; r.style.opacity = '0'; });
      setTimeout(() => r.remove(), 450); }, true);
  };
  document.readyState === 'loading' ? addEventListener('DOMContentLoaded', montar) : montar();
})();
