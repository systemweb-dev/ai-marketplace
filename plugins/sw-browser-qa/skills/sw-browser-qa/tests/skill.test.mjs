import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const RAIZ = join(dirname(fileURLToPath(import.meta.url)), '..');
const plano = (arquivo) => readFileSync(join(RAIZ, arquivo), 'utf8').split(/\s+/).join(' ');
const SKILL = plano('SKILL.md');

test('diz como ler cada motivo de falha', () => {
  for (const trecho of ['**`seletor`**', '**a tela mudou**', '**é bug**', '**`conferir`**', '**`navegacao`**', '**`tempo`**']) {
    assert.ok(SKILL.includes(trecho), trecho);
  }
});

test('a descrição manda escrever suíte para a sw-auto-test', () => {
  assert.ok(SKILL.includes('(.spec.ts, suíte do CI: sw-auto-test)'));
});

test('pergunta para quem é o relatório e manda escrever o resumo pela referência', () => {
  for (const trecho of ['**Relatório.**', '**para quem**', 'QA relatorio --pasta', 'references/relatorio.md']) {
    assert.ok(SKILL.includes(trecho), trecho);
  }
  assert.ok(!SKILL.includes('**Celular**'));
  const ref = plano('references/relatorio.md');
  for (const trecho of ['`gestor`', '`cliente`', '`tecnico`', '`nao liberar`', 'sem jargão']) assert.ok(ref.includes(trecho), trecho);
});

test('a versão do Playwright não fica escrita no SKILL.md', () => {
  assert.ok(!SKILL.includes('1.65.2'));
});

test('pergunta o alvo e se quer ver, só abre janela com o sim e deixa o codegen para o usuário', () => {
  for (const trecho of ['**Sempre pergunte o alvo**', '**Pergunte se é para ver no browser**', '**Sem o sim, nunca abra janela.**',
    '**a janela fica aberta no erro até o `QA fechar`**', '**quem roda é o usuário**']) {
    assert.ok(SKILL.includes(trecho), trecho);
  }
});

test('manda ler o código antes de abrir, executar um passo por vez e parar depois de duas correções', () => {
  for (const trecho of ['## 2. Ler o código', '**Não crie arquivo de fluxo**', 'QA abrir --raiz . --alvo', 'QA passo <verbo>',
    '**no máximo 2 correções por passo**', 'QA fechar', 'QA fechar --login', '{{env:E2E_SENHA}}', 'references/passos.md']) {
    assert.ok(SKILL.includes(trecho), trecho);
  }
});

test('a referência traz todos os verbos, os critérios do conferir e a resposta de cada passo', () => {
  const ref = plano('references/passos.md');
  for (const termo of ['abrir', 'clicar', 'preencher', 'selecionar', 'esperar', 'tecla', 'passar', 'rolar', 'conferir',
    'texto', 'seletor', 'url', 'ausente', 'botoes', 'campos', 'estouro', 'print']) assert.ok(ref.includes(`\`${termo}\``), termo);
});

test('o mapa: só atualiza a pedido, parte do docs/project e usa o comando telas', () => {
  for (const trecho of ['## Mapa do sistema', '**Só atualize quando o usuário pedir.**', 'docs/project/inventory.json',
    'QA telas --raiz', 'references/mapa.md']) assert.ok(SKILL.includes(trecho), trecho);
  const ref = plano('references/mapa.md');
  for (const trecho of ['| Tela | O que faz | Ações | Abriu |', 'precisa de id', 'git rev-parse --short HEAD']) {
    assert.ok(ref.includes(trecho), trecho);
  }
});

test('não cita fluxos.yml fora do aviso de arquivo ignorado', () => {
  assert.equal(SKILL.split('fluxos.yml').length - 1, 1);
  assert.ok(SKILL.includes('não é mais lido'));
  for (const pasta of ['references', 'scripts']) {
    for (const arquivo of readdirSync(join(RAIZ, pasta))) assert.ok(!plano(`${pasta}/${arquivo}`).includes('fluxos.yml'), arquivo);
  }
});
