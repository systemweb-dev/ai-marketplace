(() => {
  const nav = document.querySelector("nav"), itens = [...nav.querySelectorAll("a")];
  const partes = itens.map(a => document.getElementById(a.hash.slice(1)));
  const marcar = () => {
    const noFim = innerHeight + scrollY >= document.documentElement.scrollHeight - 2;
    const vistas = partes.filter(p => p.getBoundingClientRect().top <= innerHeight * 0.35);
    const atual = noFim ? partes.at(-1) : vistas.at(-1) || partes[0];
    itens.forEach((a, i) => {
      if (partes[i] !== atual) return a.removeAttribute("aria-current");
      if (a.hasAttribute("aria-current")) return;
      a.setAttribute("aria-current", "true");
      if (nav.scrollWidth > nav.clientWidth) nav.scrollLeft = a.offsetLeft - 20;
    });
  };
  addEventListener("scroll", marcar, { passive: true });
  addEventListener("resize", marcar);
  marcar();
})();
