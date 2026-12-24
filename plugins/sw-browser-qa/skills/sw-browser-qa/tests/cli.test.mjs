import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const QA = join(dirname(fileURLToPath(import.meta.url)), '..', 'scripts', 'qa.mjs');
const qa = (...args) => spawnSync('node', [QA, ...args], { encoding: 'utf8' });

const projeto = () => mkdtempSync(join(tmpdir(), 'qa-cli-'));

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

test('os comandos do YAML não existem mais e a ajuda lista os novos', () => {
  for (const comando of ['validar', 'rodar']) {
    const r = qa(comando, '--raiz', projeto());
    assert.equal(r.status, 2);
    assert.match(r.stderr, /^ERRO: use: qa\.mjs preparar\|abrir\|passo\|fechar\|relatorio\|telas /);
  }
});

test('opção desconhecida sai com 2', () => {
  const r = qa('abrir', '--fluxo', 'x');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /^ERRO: .*--fluxo/);
});
