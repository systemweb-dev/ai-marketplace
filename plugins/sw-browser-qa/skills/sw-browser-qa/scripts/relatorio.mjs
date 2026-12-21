// relatorio.html: o mesmo conteúdo do resultado.json, legível e com os prints.
export const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
const lista = (titulo, itens) => (itens.length
  ? `<h3>${titulo}</h3><ul>${itens.map((i) => `<li>${esc(i)}</li>`).join('')}</ul>` : '');

function secao(r) {
  const falha = r.ok ? '' : `<p><b>Passo ${r.passo}</b> · ${esc(r.motivo)}: ${esc(r.erro)}<br><code>${esc(r.url)}</code></p>`
    + (r.print ? `<img src="${esc(r.print)}" alt="print do passo ${r.passo}">` : '');
  const estouros = r.estouros.map((e) => `passo ${e.passo}: ${e.largura}px numa tela de ${e.tela}px · ${e.url}`);
  return `<section class="${r.ok ? 'ok' : 'falhou'}"><h2>${r.ok ? '✓' : '✗'} ${esc(r.fluxo)} <small>${esc(r.tela)}</small></h2>`
    + `${falha}${lista('Console', r.console)}${lista('Rede', r.rede)}${lista('Largura', estouros)}</section>`;
}

export function html({ alvo, quando, resultados }) {
  const ok = resultados.filter((r) => r.ok).length;
  return `<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>QA no browser · ${esc(quando)}</title>
<style>body{font:15px/1.5 system-ui,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem}
section{border:1px solid #ddd;border-radius:8px;padding:1rem;margin:1rem 0}.falhou{border-color:#c0392b}
img{max-width:100%;border:1px solid #eee}code{word-break:break-all}</style>
<h1>QA no browser · ${esc(alvo)}</h1><p>${esc(quando)} · ${ok} de ${resultados.length} ok</p>
${resultados.map(secao).join('\n')}</html>`;
}
