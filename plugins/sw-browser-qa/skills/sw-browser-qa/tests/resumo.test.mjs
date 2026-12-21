import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { validarResumo, paraMarkdown, paraSlides, paraHtml } from '../scripts/resumo.mjs';

const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==', 'base64');
const RESULTADO = { alvo: 'http://127.0.0.1:8080', quando: '20/12/2026 17:00', resultados: [
  { fluxo: 'Cadastro', tela: 'desktop', ok: true, console: [], rede: [], estouros: [] },
  { fluxo: 'Checkout', tela: 'mobile', ok: false, passo: 3, motivo: 'conferir', erro: 'o texto "Pago" não apareceu',
    url: 'http://127.0.0.1:8080/checkout', print: 'checkout-mobile-passo3.png',
    console: ['TypeError: x is undefined'], rede: ['500 POST http://127.0.0.1:8080/api/pagar'], estouros: [] },
] };
const resumo = (publico, achados) => ({ publico, veredito: 'nao liberar', recomendacao: 'Corrigir o checkout antes de liberar.',
  achados: achados ?? [{ titulo: 'Pagamento não conclui no mobile', impacto: 'o cliente não consegue pagar', fluxo: 'Checkout', tela: 'mobile' }] });

test('resumo válido passa e o inválido lista cada campo', () => {
  assert.deepEqual(validarResumo(resumo('gestor')), []);
  assert.deepEqual(validarResumo({ publico: 'chefe', veredito: 'talvez', recomendacao: ' ', achados: [{ titulo: 'x' }] }), [
    'publico: use gestor, cliente, tecnico',
    'veredito: use liberar, liberar com ressalvas, nao liberar',
    'recomendacao: escreva uma frase',
    'achados[0]: precisa de titulo e impacto',
  ]);
});

test('o gestor não vê console nem rede; o técnico vê', () => {
  // Act
  const gestor = paraMarkdown(resumo('gestor'), RESULTADO);
  const tecnico = paraMarkdown(resumo('tecnico'), RESULTADO);
  // Assert
  for (const md of [gestor, tecnico]) {
    for (const trecho of ['## Não liberar', '- 1 de 1 fluxos ok no desktop', '- 0 de 1 fluxos ok no mobile',
      '![Pagamento não conclui no mobile](checkout-mobile-passo3.png)', '- Checkout: ✗ mobile']) assert.ok(md.includes(trecho), trecho);
  }
  assert.doesNotMatch(gestor, /TypeError|500 POST/);
  assert.match(tecnico, /## Detalhes técnicos[\s\S]*console: TypeError[\s\S]*rede: 500 POST/);
});

test('o HTML só tem imagens embutidas, com print e logo', () => {
  // Arrange
  const pasta = mkdtempSync(join(tmpdir(), 'qa-resumo-'));
  writeFileSync(join(pasta, 'checkout-mobile-passo3.png'), PNG);
  // Act
  const html = paraHtml(resumo('cliente'), RESULTADO, { pasta, logo: 'data:image/png;base64,AAAA' });
  // Assert
  const fontes = [...html.matchAll(/src="([^"]*)"/g)].map((m) => m[1]);
  assert.equal(fontes.length, 2);
  assert.ok(fontes.every((f) => f.startsWith('data:image/png;base64,')));
  assert.ok(fontes.includes(`data:image/png;base64,${PNG.toString('base64')}`));
  assert.match(html, /relatório para Cliente/);
});

test('os slides são Marp: capa, veredito, um por achado e próximo passo', () => {
  const slides = paraSlides(resumo('gestor'), RESULTADO);
  assert.ok(slides.startsWith('---\nmarp: true\npaginate: true\n---\n'));
  assert.equal(slides.split('\n\n---\n\n').length, 4);
  assert.match(slides, /## Próximo passo\n\nCorrigir o checkout antes de liberar\./);
});

test('achado sem fluxo sai sem imagem', () => {
  const md = paraMarkdown(resumo('gestor', [{ titulo: 'Menu confuso', impacto: 'demora para achar relatórios' }]), RESULTADO);
  assert.match(md, /### Menu confuso\n\ndemora para achar relatórios\n/);
  assert.doesNotMatch(md, /!\[Menu confuso\]/);
});

test('nome herdado do JavaScript não passa como público nem veredito', () => {
  assert.deepEqual(validarResumo({ publico: 'constructor', veredito: 'toString', recomendacao: 'r', achados: [] }), [
    'publico: use gestor, cliente, tecnico',
    'veredito: use liberar, liberar com ressalvas, nao liberar',
  ]);
});
