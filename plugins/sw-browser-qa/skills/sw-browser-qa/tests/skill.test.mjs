import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const RAIZ = join(dirname(fileURLToPath(import.meta.url)), '..');
const plano = (arquivo) => readFileSync(join(RAIZ, arquivo), 'utf8').split(/\s+/).join(' ');
const SKILL = plano('SKILL.md');

test('pergunta o alvo e se quer ver, só abre janela com o sim e deixa o codegen para o usuário', () => {
  for (const trecho of ['**Sempre pergunte o alvo**', '**Pergunte se é para ver no browser**', '**Sem o sim, nunca abra janela.**', '**o que falha fica parado no erro até o usuário fechar a janela**', '**quem roda é o usuário**']) {
    assert.ok(SKILL.includes(trecho), trecho);
  }
});

test('diz como ler cada motivo de falha', () => {
  for (const trecho of ['**`seletor`**', '**a tela mudou**', '**é bug**', '**`conferir`**', '**`navegacao`**', '**`tempo`**']) {
    assert.ok(SKILL.includes(trecho), trecho);
  }
});

test('a descrição manda escrever suíte para a sw-auto-test', () => {
  assert.ok(SKILL.includes('(.spec.ts, suíte do CI: sw-auto-test)'));
});

test('a referência traz todos os verbos e os critérios do conferir', () => {
  const ref = plano('references/fluxos.md');
  for (const verbo of ['abrir', 'clicar', 'preencher', 'selecionar', 'esperar', 'tecla', 'passar', 'rolar', 'conferir',
    'texto', 'seletor', 'url', 'ausente']) assert.ok(ref.includes(`\`${verbo}\``), verbo);
});
