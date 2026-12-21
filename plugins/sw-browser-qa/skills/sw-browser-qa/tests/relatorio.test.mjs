import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const QA = join(dirname(fileURLToPath(import.meta.url)), '..', 'scripts', 'qa.mjs');
const PNG = Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mNkYPhfDwAChwGA60e6kgAAAABJRU5ErkJggg==', 'base64');
const qa = (args) => spawnSync('node', [QA, ...args], { encoding: 'utf8' });

function rodada({ comResumo = true } = {}) {
  const pasta = mkdtempSync(join(tmpdir(), 'qa-relatorio-'));
  writeFileSync(join(pasta, 'resultado.json'), JSON.stringify({ alvo: 'http://127.0.0.1:8080', quando: '20/12/2026',
    resultados: [{ fluxo: 'Checkout', tela: 'mobile', ok: false, passo: 3, motivo: 'conferir', erro: 'x', url: 'u',
      print: 'checkout.png', console: [], rede: [], estouros: [] }] }));
  writeFileSync(join(pasta, 'checkout.png'), PNG);
  writeFileSync(join(pasta, 'marca.png'), PNG);
  if (comResumo) {
    writeFileSync(join(pasta, 'resumo.json'), JSON.stringify({ publico: 'gestor', veredito: 'nao liberar',
      recomendacao: 'Corrigir o checkout.', achados: [{ titulo: 'Pagamento falha', impacto: 'não vende', fluxo: 'Checkout' }] }));
  }
  return pasta;
}

test('gera os quatro formatos, com PDF de verdade', () => {
  // Arrange
  const pasta = rodada();
  // Act
  const r = qa(['relatorio', '--pasta', pasta, '--formato', 'md,html,pdf,slides', '--logo', join(pasta, 'marca.png')]);
  // Assert
  assert.equal(r.status, 0, r.stderr);
  assert.deepEqual(r.stdout.trim().split('\n').map((l) => l.slice(pasta.length + 1)),
    ['relatorio-gestor.md', 'relatorio-gestor-slides.md', 'relatorio-gestor.html', 'relatorio-gestor.pdf']);
  assert.equal(readFileSync(join(pasta, 'relatorio-gestor.pdf')).subarray(0, 4).toString(), '%PDF');
  assert.match(readFileSync(join(pasta, 'relatorio-gestor.html'), 'utf8'), /class="logo" src="data:image\/png;base64,/);
});

test('sem resumo, com formato errado ou sem formato sai com 2', () => {
  const pasta = rodada({ comResumo: false });
  const semResumo = qa(['relatorio', '--pasta', pasta, '--formato', 'md']);
  const errado = qa(['relatorio', '--pasta', rodada(), '--formato', 'docx']);
  const semFormato = qa(['relatorio', '--pasta', rodada()]);
  assert.equal(semResumo.status, 2);
  assert.match(semResumo.stderr, /não consegui ler .*resumo\.json/);
  assert.equal(errado.status, 2);
  assert.match(errado.stderr, /--formato: use um ou mais de md, html, pdf, slides \(veio docx\)/);
  assert.equal(semFormato.status, 2);
});

test('logo em formato que não é imagem sai com 2', () => {
  const pasta = rodada();
  writeFileSync(join(pasta, 'marca.txt'), 'x');
  const r = qa(['relatorio', '--pasta', pasta, '--formato', 'html', '--logo', join(pasta, 'marca.txt')]);
  assert.equal(r.status, 2);
  assert.match(r.stderr, /logo: use png, jpg, svg ou webp/);
});

test('print que sumiu da pasta não quebra: md ignora, html sai sem a imagem', () => {
  // Arrange
  const pasta = rodada();
  rmSync(join(pasta, 'checkout.png'));
  // Act
  const r = qa(['relatorio', '--pasta', pasta, '--formato', 'md,html']);
  // Assert
  assert.equal(r.status, 0, r.stderr);
  assert.doesNotMatch(readFileSync(join(pasta, 'relatorio-gestor.html'), 'utf8'), /<img/);
});
