import { test } from 'node:test';
import assert from 'node:assert/strict';
import { validarPasso, montarPasso, expandir } from '../scripts/passos.mjs';

test('passo correto não tem problema', () => {
  for (const passo of [{ abrir: '/' }, { clicar: 'text=Novo' }, { preencher: { '#nome': 'X' } }, { esperar: 2 },
    { conferir: { texto: 'salvo' } }]) assert.equal(validarPasso(passo), null);
});

test('verbo desconhecido lista os verbos válidos', () => {
  assert.match(validarPasso({ apertar: 'text=Salvar' }), /^verbo desconhecido "apertar"; use abrir, clicar/);
});

test('argumento do tipo errado diz o tipo esperado', () => {
  assert.equal(validarPasso({ preencher: '#nome' }), 'preencher precisa de um mapa { seletor: valor }');
  assert.equal(validarPasso({ abrir: '' }), 'abrir precisa de um texto');
  assert.equal(validarPasso({ conferir: { cor: 'verde' } }), 'conferir precisa de um de texto, seletor, url, ausente');
  assert.equal(validarPasso({ conferir: { texto: null } }), 'conferir precisa de um texto em texto');
});

test('montarPasso lê JSON nos verbos de mapa e número em esperar e rolar', () => {
  assert.deepEqual(montarPasso('clicar', 'text=Salvar'), { clicar: 'text=Salvar' });
  assert.deepEqual(montarPasso('preencher', '{"#nome":"Padaria"}'), { preencher: { '#nome': 'Padaria' } });
  assert.deepEqual(montarPasso('esperar', '2'), { esperar: 2 });
  assert.deepEqual(montarPasso('esperar', '#lista'), { esperar: '#lista' });
  assert.deepEqual(montarPasso('rolar', '-300'), { rolar: -300 });
});

test('montarPasso recusa com código 2 o que não dá para rodar', () => {
  assert.throws(() => montarPasso('preencher', '#nome'), { codigo: 2, message: /preencher precisa de JSON/ });
  assert.throws(() => montarPasso('apertar', 'x'), { codigo: 2, message: /verbo desconhecido "apertar"/ });
  assert.throws(() => montarPasso('clicar', undefined), { codigo: 2, message: /use: qa\.mjs passo <verbo> <argumento>/ });
});

test('expandir troca {{rodada}} e {{env:NOME}} em valores e chaves, sem mexer no original', () => {
  // Arrange
  const passo = { preencher: { '#nome': 'Padaria {{rodada}}', '#senha': '{{env:E2E_SENHA}}', '#qtd': 3 } };
  // Act
  const novo = expandir(passo, 'a1b2c3', { E2E_SENHA: 'segredo' });
  // Assert
  assert.deepEqual(novo, { preencher: { '#nome': 'Padaria a1b2c3', '#senha': 'segredo', '#qtd': 3 } });
  assert.equal(passo.preencher['#senha'], '{{env:E2E_SENHA}}');
});

test('expandir sai com código 2 e o nome da variável que falta', () => {
  assert.throws(() => expandir({ preencher: { '#senha': '{{env:E2E_NAO_EXISTE}}' } }, 'x', {}),
    { codigo: 2, message: 'falta a variável E2E_NAO_EXISTE no ambiente ou no .env da raiz' });
});

test('expandir recusa variável que não é de teste, mesmo existindo', () => {
  assert.throws(() => expandir({ preencher: { '#x': '{{env:HOME}}' } }, 'x', { HOME: '/x' }),
    { codigo: 2, message: '{{env:HOME}}: só variáveis que começam com E2E_' });
});
