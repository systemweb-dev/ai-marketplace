import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { arquivoDeSessao, comandoCodegen, lerDotenv, sessaoSalva } from '../scripts/login.mjs';
import { estadoDe } from '../scripts/deps.mjs';

const ALVO = 'http://localhost:8080';
const raiz = () => mkdtempSync(join(tmpdir(), 'qa-login-'));

test('sessaoSalva devolve o arquivo do host, null sem arquivo e código 2 se ilegível', () => {
  // Arrange
  const r = raiz();
  const arquivo = join(r, 'docs/e2e/.auth/localhost:8080.json');
  // Act + Assert
  assert.equal(arquivoDeSessao(r, ALVO), arquivo);
  assert.equal(sessaoSalva(r, ALVO), null);
  mkdirSync(join(r, 'docs/e2e/.auth'), { recursive: true });
  writeFileSync(arquivo, '{}');
  assert.equal(sessaoSalva(r, ALVO), arquivo);
  writeFileSync(arquivo, '{');
  assert.throws(() => sessaoSalva(r, ALVO), { codigo: 2, message: /sessão .*localhost:8080\.json ilegível/ });
});

test('lerDotenv lê o .env da raiz com aspas e ignora comentário', () => {
  const r = raiz();
  writeFileSync(join(r, '.env'), '# teste\nE2E_USUARIO=qa@x.com\nE2E_SENHA="com espaço"\n');
  assert.deepEqual(lerDotenv(r), { E2E_USUARIO: 'qa@x.com', E2E_SENHA: 'com espaço' });
  assert.deepEqual(lerDotenv(raiz()), {});
});

test('comandoCodegen grava a sessão no caminho relativo à raiz', () => {
  assert.equal(comandoCodegen(raiz(), ALVO),
    'npx playwright@1.65.2 codegen --save-storage=docs/e2e/.auth/localhost:8080.json http://localhost:8080');
});

test('cada projeto tem o seu arquivo de estado, fora do projeto', () => {
  const [a, b] = [raiz(), raiz()];
  assert.notEqual(estadoDe(a), estadoDe(b));
  assert.equal(estadoDe(a), estadoDe(`${a}/`));
  assert.ok(!estadoDe(a).startsWith(a));
  assert.match(estadoDe(a), /sw-browser-qa\/sessoes\/[0-9a-f]{12}\.json$/);
});
