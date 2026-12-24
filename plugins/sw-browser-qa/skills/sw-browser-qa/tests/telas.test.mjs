import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, readdirSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { qa, subir } from './servidor.mjs';

let app;
let alvo;
before(async () => { app = await subir(); alvo = app.alvo; });
after(() => app.fechar());
const projeto = () => mkdtempSync(join(tmpdir(), 'qa-telas-'));

test('telas lê cada rota, resolve o {id} pela lista e não grava nada no projeto', async () => {
  // Arrange
  const raiz = projeto();
  // Act
  const r = await qa(['telas', '--raiz', raiz, '--alvo', alvo, '--rotas', '/clientes/{id}, /,/sem-lista/{id},/nao-existe']);
  // Assert
  assert.equal(r.status, 0, r.err);
  const [detalhe, inicio, semLista, quebrada] = JSON.parse(r.out);
  assert.deepEqual(detalhe, { rota: '/clientes/{id}', url: `${alvo}/clientes/7`, abriu: true, status: 200,
    titulo: 'Cliente 7', botoes: ['Salvar', 'Excluir'], links: [], campos: ['Nome'] });
  assert.deepEqual([inicio.abriu, inicio.titulo, inicio.botoes, inicio.campos], [true, 'Clientes', ['Novo cliente', 'Salvar'], ['nome']]);
  assert.deepEqual(semLista, { rota: '/sem-lista/{id}', url: null, abriu: false, status: null, motivo: 'precisa de id' });
  assert.deepEqual([quebrada.abriu, quebrada.status, quebrada.motivo], [false, 404, 'respondeu 404']);
  assert.deepEqual(readdirSync(raiz), []);
});

test('telas entra na área restrita com a sessão salva do host', async () => {
  // Arrange
  const raiz = projeto();
  mkdirSync(join(raiz, 'docs/e2e/.auth'), { recursive: true });
  writeFileSync(join(raiz, `docs/e2e/.auth/${new URL(alvo).host}.json`), JSON.stringify({ origins: [], cookies: [
    { name: 'sessao', value: 'ok', domain: '127.0.0.1', path: '/', expires: -1, httpOnly: false, secure: false, sameSite: 'Lax' }] }));
  // Act
  const comSessao = await qa(['telas', '--raiz', raiz, '--alvo', alvo, '--rotas', '/area.html']);
  const semSessao = await qa(['telas', '--raiz', projeto(), '--alvo', alvo, '--rotas', '/area.html', '--tempo', '2']);
  // Assert
  assert.equal(comSessao.status, 0, comSessao.err);
  const [area] = JSON.parse(comSessao.out);
  assert.deepEqual([area.abriu, area.titulo, area.url], [true, 'Área', `${alvo}/area.html`]);
  assert.equal(JSON.parse(semSessao.out)[0].abriu, false);
});

test('telas sem --rotas ou com alvo sem http sai com 2', async () => {
  const semRotas = await qa(['telas', '--raiz', projeto(), '--alvo', alvo]);
  const semHttp = await qa(['telas', '--raiz', projeto(), '--alvo', '127.0.0.1:8080', '--rotas', '/']);
  assert.equal(semRotas.status, 2);
  assert.match(semRotas.err, /falta --rotas/);
  assert.equal(semHttp.status, 2);
});

test('telas marca a tela que redireciona e lê campo com aspas no id', async () => {
  // Act
  const r = await qa(['telas', '--raiz', projeto(), '--alvo', alvo, '--rotas', '/privada,/aspas']);
  // Assert
  assert.equal(r.status, 0, r.err);
  const [privada, aspas] = JSON.parse(r.out);
  assert.deepEqual([privada.abriu, privada.motivo], [false, 'redirecionou para /login.html']);
  assert.deepEqual([aspas.abriu, aspas.campos], [true, ['busca']]);
});
