import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdirSync, mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const QA = join(dirname(fileURLToPath(import.meta.url)), '..', 'scripts', 'qa.mjs');
const qa = (...args) => spawnSync('node', [QA, ...args], { encoding: 'utf8' });

function projeto(fluxos) {
  const raiz = mkdtempSync(join(tmpdir(), 'qa-cli-'));
  if (fluxos !== undefined) {
    mkdirSync(join(raiz, 'docs/e2e'), { recursive: true });
    writeFileSync(join(raiz, 'docs/e2e/fluxos.yml'), fluxos);
  }
  return raiz;
}

test('preparar põe relatórios e sessão no .gitignore uma vez só', () => {
  // Arrange
  const raiz = projeto();
  writeFileSync(join(raiz, '.gitignore'), 'node_modules/');
  // Act
  const primeira = qa('preparar', '--raiz', raiz);
  const segunda = qa('preparar', '--raiz', raiz);
  // Assert
  assert.equal(primeira.status, 0, primeira.stderr);
  assert.equal(segunda.status, 0, segunda.stderr);
  assert.equal(readFileSync(join(raiz, '.gitignore'), 'utf8'), 'node_modules/\ndocs/e2e/relatorios/\ndocs/e2e/.auth/\n');
});

test('validar aceita fluxo correto', () => {
  const r = qa('validar', '--raiz', projeto('fluxos:\n  - nome: Home\n    passos:\n      - abrir: /\n'));
  assert.equal(r.status, 0, r.stderr);
  assert.equal(r.stdout.trim(), 'ok: 1 fluxo(s)');
});

test('validar recusa verbo desconhecido com código 2 e diz onde', () => {
  const r = qa('validar', '--raiz', projeto('fluxos:\n  - nome: Home\n    passos:\n      - apertar: x\n'));
  assert.equal(r.status, 2);
  assert.match(r.stderr, /fluxo Home, passo 1: verbo desconhecido "apertar"/);
});

test('validar recusa YAML quebrado e projeto sem fluxos', () => {
  const quebrado = qa('validar', '--raiz', projeto('fluxos: [\n'));
  const sem = qa('validar', '--raiz', projeto());
  assert.equal(quebrado.status, 2);
  assert.match(quebrado.stderr, /YAML inválido/);
  assert.equal(sem.status, 2);
  assert.match(sem.stderr, /não achei .*docs\/e2e\/fluxos\.yml/);
});
