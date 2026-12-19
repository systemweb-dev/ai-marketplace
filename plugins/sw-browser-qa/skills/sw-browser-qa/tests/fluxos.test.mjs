import { test } from 'node:test';
import assert from 'node:assert/strict';
import { validar, expandir } from '../scripts/fluxos.mjs';

const fluxo = (passos) => ({ fluxos: [{ nome: 'Cadastro', passos }] });

test('fluxo correto não tem problema', () => {
  // Act
  const problemas = validar({ tela: 'ambas', tempo: 5, fluxos: [{ nome: 'Cadastro', passos: [
    { abrir: '/' }, { clicar: 'text=Novo' }, { preencher: { '#nome': 'X' } }, { conferir: { texto: 'salvo' } }] }] });
  // Assert
  assert.deepEqual(problemas, []);
});

test('verbo desconhecido diz o fluxo, o passo e os verbos válidos', () => {
  const problemas = validar(fluxo([{ abrir: '/' }, { apertar: 'text=Salvar' }]));
  assert.equal(problemas.length, 1);
  assert.match(problemas[0], /^fluxo Cadastro, passo 2: verbo desconhecido "apertar"; use abrir, clicar/);
});

test('dois verbos no mesmo passo são recusados', () => {
  const problemas = validar(fluxo([{ abrir: '/', clicar: 'text=X' }]));
  assert.deepEqual(problemas, ['fluxo Cadastro, passo 1: use exatamente um verbo (veio abrir, clicar)']);
});

test('conferir sem critério conhecido é recusado', () => {
  const problemas = validar(fluxo([{ conferir: { cor: 'verde' } }]));
  assert.deepEqual(problemas, ['fluxo Cadastro, passo 1: conferir precisa de um de texto, seletor, url, ausente']);
});

test('fluxo sem passos, tela e tempo inválidos aparecem juntos', () => {
  const problemas = validar({ tela: 'tablet', tempo: 0, fluxos: [{ nome: 'Vazio', passos: [] }] });
  assert.deepEqual(problemas, ['tela: use desktop, mobile ou ambas (veio tablet)',
    'tempo: use um número de segundos maior que zero', 'fluxo Vazio: sem passos']);
});

test('expandir troca {{rodada}} em valores e chaves, sem mexer no original', () => {
  // Arrange
  const passo = { preencher: { '#nome': 'Padaria {{rodada}}', '#qtd': 3 } };
  // Act
  const novo = expandir(passo, 'a1b2c3');
  // Assert
  assert.deepEqual(novo, { preencher: { '#nome': 'Padaria a1b2c3', '#qtd': 3 } });
  assert.equal(passo.preencher['#nome'], 'Padaria {{rodada}}');
});

test('argumento do tipo errado é recusado com o tipo esperado', () => {
  // Act
  const problemas = validar(fluxo([{ preencher: '#nome' }, { abrir: '' }, { conferir: { texto: null } }, { esperar: 2 }]));
  // Assert
  assert.deepEqual(problemas, [
    'fluxo Cadastro, passo 1: preencher precisa de um mapa { seletor: valor }',
    'fluxo Cadastro, passo 2: abrir precisa de um texto',
    'fluxo Cadastro, passo 3: conferir precisa de um texto em texto',
  ]);
});
