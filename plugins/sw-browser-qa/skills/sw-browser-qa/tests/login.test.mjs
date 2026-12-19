import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { escolherLogin } from '../scripts/login.mjs';

const ALVO = 'http://localhost:8080';
const LOGIN = { env: { usuario: 'E2E_USUARIO', senha: 'E2E_SENHA',
  campos: { usuario: '#email', senha: '#senha', entrar: 'text=Entrar' } } };
const raiz = () => mkdtempSync(join(tmpdir(), 'qa-login-'));

test('sem bloco login não loga', () => {
  assert.deepEqual(escolherLogin(undefined, ALVO, raiz(), {}), { tipo: 'nenhum' });
});

test('sessão salva do host tem prioridade sobre o ambiente', () => {
  // Arrange
  const r = raiz();
  mkdirSync(join(r, 'docs/e2e/.auth'), { recursive: true });
  writeFileSync(join(r, 'docs/e2e/.auth/localhost:8080.json'), '{}');
  // Act
  const escolha = escolherLogin(LOGIN, ALVO, r, { E2E_USUARIO: 'a', E2E_SENHA: 'b' });
  // Assert
  assert.deepEqual(escolha, { tipo: 'sessao', arquivo: join(r, 'docs/e2e/.auth/localhost:8080.json') });
});

test('variáveis do processo viram login por formulário com a página padrão', () => {
  const r = raiz();
  const escolha = escolherLogin(LOGIN, ALVO, r, { E2E_USUARIO: 'qa@x.com', E2E_SENHA: 's3' });
  assert.deepEqual(escolha, { tipo: 'formulario', usuario: 'qa@x.com', senha: 's3', campos: LOGIN.env.campos,
    pagina: '/', destino: join(r, 'docs/e2e/.auth/localhost:8080.json') });
});

test('sem variável no processo, lê o .env da raiz (com aspas)', () => {
  // Arrange
  const r = raiz();
  writeFileSync(join(r, '.env'), '# teste\nE2E_USUARIO=qa@x.com\nE2E_SENHA="com espaço"\n');
  // Act
  const escolha = escolherLogin(LOGIN, ALVO, r, {});
  // Assert
  assert.equal(escolha.tipo, 'formulario');
  assert.equal(escolha.usuario, 'qa@x.com');
  assert.equal(escolha.senha, 'com espaço');
});

test('sem sessão nem usuário, pede o codegen para o dono rodar', () => {
  const escolha = escolherLogin(LOGIN, ALVO, raiz(), {});
  assert.deepEqual(escolha, { tipo: 'pedir',
    comando: 'npx playwright@1.65.2 codegen --save-storage=docs/e2e/.auth/localhost:8080.json http://localhost:8080' });
});
