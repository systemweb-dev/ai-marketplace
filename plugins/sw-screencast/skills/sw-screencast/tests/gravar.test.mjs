import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync, spawnSync, spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { mkdtempSync, writeFileSync, readFileSync, existsSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const aqui = dirname(fileURLToPath(import.meta.url));
const gravar = join(aqui, '..', 'scripts', 'gravar.mjs');
const url = 'file://' + join(aqui, 'app-fixture', 'index.html');

function rodar(plano) {
  const dir = mkdtempSync(join(tmpdir(), 'sc-'));
  const p = { saida: dir, storage_state: null, mascarar: ['.cpf'], tela: 'desktop', url, ...plano };
  writeFileSync(join(dir, 'plano.json'), JSON.stringify(p));
  const r = spawnSync('node', [gravar, join(dir, 'plano.json')], { env: process.env, encoding: 'utf8' });
  return { dir, r };
}

const passos = [
  { id: '01', capitulo: 0, acao: { clicar: '#menu-clientes' }, duracao_fala: 1.0 },
  { id: '02', capitulo: 0, acao: { preencher: { '#nome': 'Padaria 7f3a' } }, duracao_fala: 1.5 },
  { id: '03', capitulo: 0, acao: { clicar: '#salvar' }, duracao_fala: 1.0 },
];

test('gravar produz video, um print por passo e tempos que respeitam a duracao da fala', () => {
  const { dir, r } = rodar({ modo: 'gravar', passos });
  assert.equal(r.status, 0, r.stderr);
  assert.ok(existsSync(join(dir, 'video.webm')));
  for (const p of passos) assert.ok(existsSync(join(dir, 'passos', `${p.id}.png`)));
  const t = JSON.parse(readFileSync(join(dir, 'tempos.json'), 'utf8'));
  assert.equal(t.passos.length, 3);
  t.passos.forEach((p, i) => assert.ok(p.fim_ms - p.inicio_ms >= passos[i].duracao_fala * 1000 - 5));
  assert.ok(t.passos[0].inicio_ms >= t.t0_ms + t.flash_ms);
});

test('ensaio nao grava video e acusa seletor quebrado com o numero do passo', () => {
  const { dir, r } = rodar({ modo: 'ensaio', passos: [passos[0], { id: '02', capitulo: 0, acao: { clicar: '#nao-existe' }, duracao_fala: 1 }] });
  assert.equal(r.status, 2);
  assert.ok(!existsSync(join(dir, 'video.webm')));
  const erro = JSON.parse(readFileSync(join(dir, 'erro.json'), 'utf8'));
  assert.equal(erro.passo, '02');
  assert.ok(existsSync(erro.print));
});

function dimensoes(arquivo) {
  return execFileSync('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height',
    '-of', 'csv=p=0', arquivo], { encoding: 'utf8' }).trim();
}

test('desktop: pagina ocupa a largura inteira e o video tem 1920x1080', () => {
  const { dir, r } = rodar({ modo: 'gravar', passos: [passos[0]] });
  assert.equal(r.status, 0, r.stderr);
  const t = JSON.parse(readFileSync(join(dir, 'tela.json'), 'utf8'));
  assert.equal(t.client_width, 1920);
  assert.equal(dimensoes(join(dir, 'video.webm')), '1920,1080');
});

test('mobile: viewport do aparelho e video no mesmo aspecto, sem faixa vazia', () => {
  const { dir, r } = rodar({ modo: 'gravar', tela: 'mobile', passos: [passos[0]] });
  assert.equal(r.status, 0, r.stderr);
  const t = JSON.parse(readFileSync(join(dir, 'tela.json'), 'utf8'));
  assert.equal(t.client_width, t.largura);
  assert.equal(dimensoes(join(dir, 'video.webm')), `${t.largura * 2},${t.altura * 2}`);
});

test('sistema fora do ar gera erro.json com passo abertura', () => {
  const { dir, r } = rodar({ modo: 'ensaio', url: 'http://127.0.0.1:9/', passos: [passos[0]] });
  assert.equal(r.status, 2);
  assert.equal(JSON.parse(readFileSync(join(dir, 'erro.json'), 'utf8')).passo, 'abertura');
});

test('acao passar abre o submenu por hover', () => {
  const { r } = rodar({ modo: 'ensaio', passos: [
    { id: '01', capitulo: 0, acao: { passar: '#menu-rel' }, duracao_fala: 0.2 },
    { id: '02', capitulo: 0, acao: { clicar: 'text=Vendas' }, duracao_fala: 0.2 }] });
  assert.equal(r.status, 0, r.stderr);
});

test('navegar para host fora da lista falha o passo com erro.json', async () => {
  const servidor = createServer((req, res) => {
    res.setHeader('content-type', 'text/html');
    res.end(req.url === '/' ? `<a id="externo" href="http://localhost:${servidor.address().port}/fora">sair</a>` : '<p>fora</p>');
  });
  await new Promise((ok) => servidor.listen(0, '127.0.0.1', ok));
  try {
    const dir = mkdtempSync(join(tmpdir(), 'sc-'));
    writeFileSync(join(dir, 'plano.json'), JSON.stringify({ saida: dir, storage_state: null, mascarar: [], tela: 'desktop',
      modo: 'ensaio', url: `http://127.0.0.1:${servidor.address().port}/`, hosts_permitidos: ['127.0.0.1'],
      passos: [{ id: '01', capitulo: 0, acao: { clicar: '#externo' }, duracao_fala: 0.2 },
        { id: '02', capitulo: 0, acao: { pausa: 0.5 }, duracao_fala: 0.2 }] }));
    const filho = spawn('node', [gravar, join(dir, 'plano.json')]);
    const status = await new Promise((ok) => filho.on('close', ok));
    assert.equal(status, 2);
    const erro = JSON.parse(readFileSync(join(dir, 'erro.json'), 'utf8'));
    assert.equal(erro.passo, '01');
    assert.equal(erro.mensagem, 'navegou para host nao permitido: localhost');
  } finally { servidor.close(); }
});

function largAlt(png) {
  const b = readFileSync(png);
  return [b.readUInt32BE(16), b.readUInt32BE(20)];
}

test('ensaio salva NN-zoom.png 16:9 em volta do alvo e nao salva zoom em passo sem alvo', () => {
  const { dir, r } = rodar({ modo: 'ensaio', passos: [
    { id: '01', capitulo: 0, acao: { abrir: url }, duracao_fala: 0.2 },
    { id: '02', capitulo: 0, acao: { clicar: '#menu-clientes' }, duracao_fala: 0.2 },
    { id: '03', capitulo: 0, acao: { preencher: { '#nome': 'Padaria' } }, duracao_fala: 0.2 }] });
  assert.equal(r.status, 0, r.stderr);
  assert.ok(existsSync(join(dir, 'passos', '01.png')));
  assert.ok(!existsSync(join(dir, 'passos', '01-zoom.png')));
  for (const id of ['02', '03']) {
    const [l, a] = largAlt(join(dir, 'passos', `${id}-zoom.png`));
    assert.ok(l >= 480 && l <= 1920, `largura ${l}`);
    assert.ok(Math.abs(l / a - 16 / 9) < 0.02, `razao ${l}/${a}`);
  }
});
