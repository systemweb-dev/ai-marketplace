import { test } from 'node:test';
import assert from 'node:assert/strict';
import { spawnSync } from 'node:child_process';
import { mkdtempSync, writeFileSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const aqui = dirname(fileURLToPath(import.meta.url));
const login = join(aqui, '..', 'scripts', 'login.mjs');
const url = 'file://' + join(aqui, 'app-fixture', 'login.html');

function rodar(senha) {
  const dir = mkdtempSync(join(tmpdir(), 'sc-login-'));
  const plano = join(dir, 'login.json');
  const destino = join(dir, 'sessao.json');
  writeFileSync(plano, JSON.stringify({ url, usuario: 'demo@exemplo.com', senha, destino,
    campos: { usuario: '#email', senha: '#senha', entrar: 'button[type=submit]' } }));
  const r = spawnSync('node', [login, plano], { encoding: 'utf8' });
  return { r, plano, destino };
}

test('login com a senha certa sai da tela de login e salva a sessao', () => {
  const { r, plano, destino } = rodar('demo123');
  assert.equal(r.status, 0, r.stderr);
  assert.ok(existsSync(destino));
  assert.ok(!existsSync(plano));
});

test('senha errada continua na tela de login: codigo 2 e nada salvo', () => {
  const { r, plano, destino } = rodar('errada');
  assert.equal(r.status, 2);
  assert.match(r.stderr, /login falhou: continua na tela de login/);
  assert.ok(!existsSync(destino));
  assert.ok(!existsSync(plano));
});
