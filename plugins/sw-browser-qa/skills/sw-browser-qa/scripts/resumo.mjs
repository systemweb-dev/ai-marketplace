// Relatório por público: o resumo.json do agente + o resultado.json viram Markdown, HTML e slides Marp.
import { existsSync, readFileSync } from 'node:fs';
import { extname, join } from 'node:path';
import { esc } from './relatorio.mjs';

export const PUBLICOS = { gestor: 'Quem decide', cliente: 'Cliente', tecnico: 'Equipe técnica' };
const VEREDITOS = { liberar: 'Liberar', 'liberar com ressalvas': 'Liberar com ressalvas', 'nao liberar': 'Não liberar' };
const COR = { Liberar: '#1e7b45', 'Liberar com ressalvas': '#9a6700', 'Não liberar': '#b42318' };
const MIME = { '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.svg': 'image/svg+xml', '.webp': 'image/webp' };

export function validarResumo(r) {
  if (!r || typeof r !== 'object') return ['resumo.json precisa ser um objeto'];
  const problemas = [];
  if (!Object.hasOwn(PUBLICOS, r.publico ?? '')) problemas.push(`publico: use ${Object.keys(PUBLICOS).join(', ')}`);
  if (!Object.hasOwn(VEREDITOS, r.veredito ?? '')) problemas.push(`veredito: use ${Object.keys(VEREDITOS).join(', ')}`);
  if (typeof r.recomendacao !== 'string' || !r.recomendacao.trim()) problemas.push('recomendacao: escreva uma frase');
  if (!Array.isArray(r.achados)) problemas.push('achados: use uma lista (pode ser vazia)');
  else r.achados.forEach((a, i) => { if (!a?.titulo || !a?.impacto) problemas.push(`achados[${i}]: precisa de titulo e impacto`); });
  return problemas;
}

export const dataUrl = (arquivo) => {
  const mime = MIME[extname(arquivo).toLowerCase()];
  return mime ? `data:${mime};base64,${readFileSync(arquivo).toString('base64')}` : null;
};

const detalhesDe = (r) => [...r.console.map((c) => `console: ${c}`), ...r.rede.map((c) => `rede: ${c}`),
  ...r.estouros.map((e) => `largura: ${e.largura}px numa tela de ${e.tela}px em ${e.url}`)];

function montar(resumo, { alvo, quando, resultados }) {
  const telas = [...new Set(resultados.map((r) => r.tela))];
  return {
    alvo, quando, para: PUBLICOS[resumo.publico], veredito: VEREDITOS[resumo.veredito], recomendacao: resumo.recomendacao,
    contagem: telas.map((t) => {
      const daTela = resultados.filter((r) => r.tela === t);
      return `${daTela.filter((r) => r.ok).length} de ${daTela.length} fluxos ok no ${t}`;
    }),
    // o print do achado: casa fluxo e tela com o resultado; sem tela, a primeira tela que falhou
    achados: resumo.achados.map((a) => ({ ...a,
      print: resultados.find((r) => !r.ok && r.fluxo === a.fluxo && (!a.tela || r.tela === a.tela))?.print ?? null })),
    testados: [...new Set(resultados.map((r) => r.fluxo))].map((fluxo) => `${fluxo}: ${resultados
      .filter((r) => r.fluxo === fluxo).map((r) => `${r.ok ? '✓' : '✗'} ${r.tela}`).join(' · ')}`),
    detalhes: resumo.publico === 'tecnico' ? resultados.filter((r) => detalhesDe(r).length) : [],
  };
}

export function paraMarkdown(resumo, resultado) {
  const d = montar(resumo, resultado);
  const linhas = [`# QA no browser · ${d.alvo}`, '', `${d.quando} · relatório para ${d.para}`, '',
    `## ${d.veredito}`, '', d.recomendacao, '', ...d.contagem.map((c) => `- ${c}`), ''];
  if (d.achados.length) linhas.push('## O que encontramos', '');
  for (const a of d.achados) linhas.push(`### ${a.titulo}`, '', a.impacto, '', ...(a.print ? [`![${a.titulo}](${a.print})`, ''] : []));
  linhas.push('## O que foi testado', '', ...d.testados.map((t) => `- ${t}`), '');
  if (d.detalhes.length) linhas.push('## Detalhes técnicos', '');
  for (const r of d.detalhes) linhas.push(`### ${r.fluxo} (${r.tela})`, '', ...detalhesDe(r).map((l) => `- ${l}`), '');
  return linhas.join('\n');
}

export function paraSlides(resumo, resultado) {
  const d = montar(resumo, resultado);
  const slides = [`# QA no browser\n\n${d.alvo} · ${d.quando}`, `## ${d.veredito}\n\n${d.contagem.map((c) => `- ${c}`).join('\n')}`,
    ...d.achados.map((a) => `## ${a.titulo}\n\n${a.impacto}${a.print ? `\n\n![w:900](${a.print})` : ''}`),
    `## Próximo passo\n\n${d.recomendacao}`];
  return `---\nmarp: true\npaginate: true\n---\n\n${slides.join('\n\n---\n\n')}\n`;
}

export function paraHtml(resumo, resultado, { pasta, logo = null }) {
  const d = montar(resumo, resultado);
  const achados = d.achados.map((a) => `<article><h3>${esc(a.titulo)}</h3><p>${esc(a.impacto)}</p>`
    + `${a.print && existsSync(join(pasta, a.print)) ? `<img src="${dataUrl(join(pasta, a.print))}" alt="${esc(a.titulo)}">` : ''}</article>`).join('');
  const detalhes = d.detalhes.map((r) => `<h3>${esc(r.fluxo)} (${esc(r.tela)})</h3><ul>${detalhesDe(r)
    .map((l) => `<li>${esc(l)}</li>`).join('')}</ul>`).join('');
  return `<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>QA no browser · ${esc(d.alvo)}</title>
<style>@page{size:A4;margin:14mm}*{-webkit-print-color-adjust:exact;print-color-adjust:exact}
body{font:15px/1.5 system-ui,sans-serif;max-width:860px;margin:2rem auto;padding:0 1rem;color:#17171a}
.logo{max-height:56px}.veredito{color:#fff;background:${COR[d.veredito]};border-radius:8px;padding:1rem 1.25rem}
.veredito h2{margin:0}article{break-inside:avoid;border:1px solid #e3e3e5;border-radius:8px;padding:1rem;margin:1rem 0}
article img{max-width:100%;border:1px solid #e3e3e5}</style>
${logo ? `<img class="logo" src="${logo}" alt="logomarca">` : ''}
<h1>QA no browser · ${esc(d.alvo)}</h1><p>${esc(d.quando)} · relatório para ${d.para}</p>
<section class="veredito"><h2>${d.veredito}</h2><p>${esc(d.recomendacao)}</p><p>${esc(d.contagem.join(' · '))}</p></section>
${achados ? `<h2>O que encontramos</h2>${achados}` : ''}
<h2>O que foi testado</h2><ul>${d.testados.map((t) => `<li>${esc(t)}</li>`).join('')}</ul>
${detalhes ? `<h2>Detalhes técnicos</h2>${detalhes}` : ''}</html>`;
}
