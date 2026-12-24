import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, statSync, writeFileSync } from 'node:fs';
import { spawn } from 'node:child_process';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { estadoDe } from '../scripts/deps.mjs';
import { qa, subir } from './servidor.mjs';

let app;
let alvo;
before(async () => { app = await subir(); alvo = app.alvo; });
after(() => app.fechar());

// projeto vazio; a sessão que o teste esquecer aberta é encerrada no fim dele
function projeto(t) {
  const raiz = mkdtempSync(join(tmpdir(), 'qa-sessao-'));
  t.after(() => qa(['fechar', '--raiz', raiz]));
  return raiz;
}
const abrir = (raiz, ...mais) => qa(['abrir', '--raiz', raiz, '--alvo', alvo, '--tempo', '1', ...mais]);
const passo = (raiz, verbo, arg, env) => qa(['passo', verbo, arg, '--raiz', raiz], env);
const vivo = (pid) => { try { process.kill(pid, 0); return true; } catch { return false; } };
const espera = (ms) => new Promise((ok) => setTimeout(ok, ms));
// espera até 5 s o processo sair: fechar o Chrome leva um instante
async function morreu(pid) {
  for (let i = 0; i < 50 && vivo(pid); i += 1) await espera(100);
  return !vivo(pid);
}

test('abrir devolve o que está na tela e o passo seguinte usa o nome real', async (t) => {
  // Arrange
  const raiz = projeto(t);
  // Act
  const aberto = await abrir(raiz);
  const clique = await passo(raiz, 'clicar', 'text=Novo cliente');
  // Assert
  assert.equal(aberto.status, 0, aberto.err);
  const tela = JSON.parse(aberto.out);
  assert.deepEqual([tela.ok, tela.url, tela.titulo, tela.botoes, tela.campos],
    [true, `${alvo}/`, 'Clientes', ['Novo cliente', 'Salvar'], ['nome']]);
  assert.deepEqual([tela.console, tela.rede, tela.estouro], [[], [], null]);
  assert.equal(clique.status, 0, clique.err);
  const depois = JSON.parse(clique.out);
  assert.deepEqual([depois.ok, depois.url, depois.botoes, depois.campos], [true, `${alvo}/`, ['Novo cliente', 'Salvar'], ['nome']]);
});

test('passo que falha sai com 1, diz o motivo e grava o print; o seguinte usa a mesma sessão', async (t) => {
  // Arrange
  const raiz = projeto(t);
  await abrir(raiz, '--nome', 'Botão sumiu');
  // Act
  const falhou = await passo(raiz, 'clicar', 'text=Excluir tudo');
  const corrigido = await passo(raiz, 'clicar', 'text=Novo cliente');
  // Assert
  assert.equal(falhou.status, 1, falhou.err);
  const f = JSON.parse(falhou.out);
  assert.deepEqual([f.ok, f.passo, f.motivo, f.erro], [false, 2, 'seletor', 'não achei text=Excluir tudo']);
  assert.match(f.print, /docs\/e2e\/relatorios\/[^/]+\/botao-sumiu-desktop-passo2\.png$/);
  assert.ok(existsSync(f.print));
  assert.deepEqual(f.botoes, ['Novo cliente', 'Salvar']);
  assert.equal(corrigido.status, 0, corrigido.err);
  assert.equal(JSON.parse(corrigido.out).ok, true);
});

test('console, rede com erro e página mais larga que a tela aparecem na resposta', async (t) => {
  // Arrange
  const raiz = projeto(t);
  // Act
  const aberto = JSON.parse((await abrir(raiz, '--rota', '/erro.html', '--tela', 'mobile')).out);
  const depois = JSON.parse((await passo(raiz, 'esperar', '1')).out);
  // Assert: o erro pode chegar na resposta do abrir ou na do passo seguinte, nunca nas duas
  assert.deepEqual([...aberto.console, ...depois.console], ['falhou ao montar o gráfico']);
  assert.deepEqual([...aberto.rede, ...depois.rede], [`500 GET ${alvo}/api/quebrada`]);
  assert.deepEqual([aberto.estouro.largura >= 600, aberto.estouro.tela, depois.estouro], [true, 393, null]);
});

test('página lenta falha por tempo', async (t) => {
  const r = await abrir(projeto(t), '--rota', '/lento');
  assert.equal(r.status, 1, r.err);
  assert.deepEqual([JSON.parse(r.out).ok, JSON.parse(r.out).motivo], [false, 'tempo']);
});

test('variável que falta sai com 2, diz o nome e mostra o codegen', async (t) => {
  // Arrange
  const raiz = projeto(t);
  await abrir(raiz, '--rota', '/login.html');
  // Act
  const r = await passo(raiz, 'preencher', '{"#senha":"{{env:E2E_NAO_EXISTE}}"}');
  // Assert
  assert.equal(r.status, 2);
  assert.match(r.err, /falta a variável E2E_NAO_EXISTE no ambiente ou no \.env da raiz/);
  assert.match(r.err, /o usuário roda \(abre uma janela\):\n {2}npx playwright@1\.65\.2 codegen --save-storage=docs\/e2e\/\.auth\//);
});

test('abrir de novo encerra a sessão esquecida do mesmo projeto', async (t) => {
  // Arrange
  const raiz = projeto(t);
  await abrir(raiz);
  const { pid: antiga } = JSON.parse(readFileSync(estadoDe(raiz), 'utf8'));
  // Act
  const segunda = await abrir(raiz);
  const antigaMorreu = await morreu(antiga);
  // Assert
  const { pid: nova } = JSON.parse(readFileSync(estadoDe(raiz), 'utf8'));
  assert.equal(segunda.status, 0, segunda.err);
  assert.notEqual(nova, antiga);
  assert.deepEqual([antigaMorreu, vivo(nova)], [true, true]);
});

test('alvo fora do ar sai com 2 e não deixa sessão aberta', async (t) => {
  // Arrange
  const raiz = projeto(t);
  // Act
  const r = await qa(['abrir', '--raiz', raiz, '--alvo', 'http://127.0.0.1:1', '--tempo', '1']);
  // Assert
  assert.equal(r.status, 2);
  assert.match(r.err, /^ERRO: alvo fora do ar: não abriu \//);
  assert.equal(existsSync(estadoDe(raiz)), false);
  assert.deepEqual(readdirSync(raiz), [], 'o print do alvo fora do ar não fica no projeto');
});

test('passo sem sessão aberta e passo inválido saem com 2', async (t) => {
  // Arrange
  const raiz = projeto(t);
  // Act
  const semSessao = await passo(raiz, 'clicar', 'text=Salvar');
  const invalido = await passo(raiz, 'apertar', 'x');
  // Assert
  assert.equal(semSessao.status, 2);
  assert.match(semSessao.err, /não há sessão aberta: rode "qa\.mjs abrir/);
  assert.equal(invalido.status, 2);
  assert.match(invalido.err, /verbo desconhecido "apertar"/);
});

test('alvo sem http, tela inválida, tempo inválido e sessão salva corrompida saem com 2 sem abrir nada', async (t) => {
  // Arrange
  const raiz = projeto(t);
  const corrompida = projeto(t);
  mkdirSync(join(corrompida, 'docs/e2e/.auth'), { recursive: true });
  writeFileSync(join(corrompida, `docs/e2e/.auth/${new URL(alvo).host}.json`), '{');
  // Act
  const semHttp = await qa(['abrir', '--raiz', raiz, '--alvo', '127.0.0.1:8080']);
  const tela = await abrir(raiz, '--tela', 'celular');
  const tempo = await qa(['abrir', '--raiz', raiz, '--alvo', alvo, '--tempo', 'zero']);
  const sessao = await abrir(corrompida);
  // Assert
  assert.match(semHttp.err, /--alvo precisa começar com http:\/\/ ou https:\/\//);
  assert.match(tela.err, /--tela: use desktop, mobile ou ambas/);
  assert.match(tempo.err, /--tempo: use um número de segundos maior que zero/);
  assert.match(sessao.err, /sessão .*\.auth\/.*\.json ilegível/);
  assert.deepEqual([semHttp.status, tela.status, tempo.status, sessao.status], [2, 2, 2, 2]);
  assert.deepEqual([existsSync(estadoDe(raiz)), existsSync(estadoDe(corrompida))], [false, false]);
});

const resultadoDe = (pasta) => JSON.parse(readFileSync(join(pasta, 'resultado.json'), 'utf8')).resultados;

test('fechar grava o resultado e repete no mobile os passos que deram certo', async (t) => {
  // Arrange
  const raiz = projeto(t);
  await abrir(raiz, '--nome', 'Cadastro');
  await passo(raiz, 'clicar', 'text=Excluir tudo'); // falha e é corrigida: não entra na repetição
  await passo(raiz, 'clicar', 'text=Novo cliente');
  await passo(raiz, 'preencher', '{"#nome":"Padaria {{rodada}}"}');
  await passo(raiz, 'clicar', 'text=Salvar');
  await passo(raiz, 'conferir', '{"texto":"Cliente salvo: Padaria"}');
  // Act
  const r = await qa(['fechar', '--raiz', raiz]);
  // Assert
  assert.equal(r.status, 0, r.err);
  assert.match(r.out, /docs\/e2e\/relatorios\/[^/]+$/);
  assert.deepEqual(resultadoDe(r.out).map((x) => [x.fluxo, x.tela, x.ok, x.viewport, x.client_width]),
    [['Cadastro', 'desktop', true, 1920, 1920], ['Cadastro', 'mobile', true, 393, 393]]);
  assert.match(readFileSync(join(r.out, 'relatorio.html'), 'utf8'), /✓ Cadastro <small>mobile/);
});

test('falha sem correção fecha com 1, guarda passo, motivo e print, e não repete no mobile', async (t) => {
  // Arrange
  const raiz = projeto(t);
  await abrir(raiz, '--nome', 'Conferir errado');
  await passo(raiz, 'conferir', '{"texto":"Pedido enviado"}');
  // Act
  const r = await qa(['fechar', '--raiz', raiz]);
  // Assert
  assert.equal(r.status, 1, r.err);
  const [desktop, ...resto] = resultadoDe(r.out);
  assert.deepEqual([desktop.ok, desktop.passo, desktop.motivo, desktop.print], [false, 2, 'conferir', 'conferir-errado-desktop-passo2.png']);
  assert.ok(existsSync(join(r.out, desktop.print)));
  assert.deepEqual(resto, []);
  assert.match(readFileSync(join(r.out, 'relatorio.html'), 'utf8'), /✗ Conferir errado/);
});

test('--tela mobile roda só no mobile, com o estouro de largura no resultado', async (t) => {
  // Arrange
  const raiz = projeto(t);
  await abrir(raiz, '--rota', '/erro.html', '--tela', 'mobile');
  await passo(raiz, 'esperar', '1');
  // Act
  const r = await qa(['fechar', '--raiz', raiz]);
  // Assert
  const resultados = resultadoDe(r.out);
  assert.deepEqual(resultados.map((x) => [x.tela, x.viewport, x.console, x.rede]),
    [['mobile', 393, ['falhou ao montar o gráfico'], [`500 GET ${alvo}/api/quebrada`]]]);
  assert.deepEqual(resultados[0].estouros.map((e) => [e.largura >= 600, e.tela]), [[true, 393]]);
});

test('a senha vem do .env e não aparece na saída nem no resultado', async (t) => {
  // Arrange
  const raiz = projeto(t);
  writeFileSync(join(raiz, '.env'), 'E2E_USUARIO=qa@exemplo.com\nE2E_SENHA=segredo\n');
  await abrir(raiz, '--rota', '/login.html', '--tela', 'desktop');
  // Act: o texto conferido é a própria senha, que não está na tela: o erro citaria o valor
  const conferido = await passo(raiz, 'conferir', '{"texto":"{{env:E2E_SENHA}}"}');
  const fechado = await qa(['fechar', '--raiz', raiz]);
  // Assert
  assert.equal(conferido.status, 1, conferido.err);
  assert.equal(JSON.parse(conferido.out).erro, 'o texto "***" não apareceu');
  const gravado = readFileSync(join(fechado.out, 'resultado.json'), 'utf8') + readFileSync(join(fechado.out, 'relatorio.html'), 'utf8');
  assert.ok(!(conferido.out + gravado).includes('segredo'));
  assert.match(gravado, /o texto \\"\*\*\*\\" não apareceu/);
});

test('login por passos com fechar --login grava a sessão, sem relatório, e a próxima sessão entra logada', async (t) => {
  // Arrange
  const raiz = projeto(t);
  const env = { E2E_USUARIO: 'qa@exemplo.com', E2E_SENHA: 'segredo' };
  await qa(['abrir', '--raiz', raiz, '--alvo', alvo, '--tempo', '2', '--rota', '/login.html'], env);
  await passo(raiz, 'preencher', '{"#email":"{{env:E2E_USUARIO}}","#senha":"{{env:E2E_SENHA}}"}');
  await passo(raiz, 'clicar', 'text=Entrar');
  const entrou = await passo(raiz, 'conferir', '{"texto":"Área restrita"}');
  // Act
  const login = await qa(['fechar', '--raiz', raiz, '--login']);
  const area = await abrir(raiz, '--rota', '/area.html');
  // Assert
  assert.equal(entrou.status, 0, entrou.out + entrou.err);
  assert.equal(login.status, 0, login.err);
  assert.equal(login.out, join(raiz, `docs/e2e/.auth/${new URL(alvo).host}.json`));
  assert.deepEqual(readdirSync(join(raiz, 'docs/e2e')), ['.auth']);
  assert.deepEqual([JSON.parse(area.out).titulo, JSON.parse(area.out).url], ['Área', `${alvo}/area.html`]);
});

test('fechar encerra o processo e apaga o estado', async (t) => {
  // Arrange
  const raiz = projeto(t);
  await abrir(raiz, '--tela', 'desktop');
  const { pid } = JSON.parse(readFileSync(estadoDe(raiz), 'utf8'));
  // Act
  await qa(['fechar', '--raiz', raiz]);
  // Assert
  assert.deepEqual([await morreu(pid), existsSync(estadoDe(raiz))], [true, false]);
});

test('senha com caractere especial não sai nem codificada na URL, e o usuário não é mascarado', async (t) => {
  // Arrange
  const raiz = projeto(t);
  writeFileSync(join(raiz, '.env'), 'E2E_USUARIO=admin\nE2E_SENHA="S3gr&do #1"\n');
  await abrir(raiz, '--rota', '/login-get', '--tela', 'desktop');
  // Act
  const saidas = [await passo(raiz, 'preencher', '{"#email":"{{env:E2E_USUARIO}}","#senha":"{{env:E2E_SENHA}}"}'),
    await passo(raiz, 'clicar', 'text=Entrar'), await passo(raiz, 'abrir', '/admin/clientes')];
  const fechado = await qa(['fechar', '--raiz', raiz]);
  // Assert
  const entrou = JSON.parse(saidas[1].out);
  const admin = JSON.parse(saidas[2].out);
  const tudo = saidas.map((s) => s.out + s.err).join('') + readFileSync(join(fechado.out, 'resultado.json'), 'utf8')
    + readFileSync(join(fechado.out, 'relatorio.html'), 'utf8');
  assert.equal(entrou.url, `${alvo}/entrar?email=admin&senha=***`);
  assert.deepEqual([admin.url, admin.links], [`${alvo}/admin/clientes`, ['/admin/novo']]);
  assert.doesNotMatch(tudo, /S3gr/);
});

test('fechar --login com o login falhando sai com 1 e não grava sessão nem pasta', async (t) => {
  // Arrange
  const raiz = projeto(t);
  await abrir(raiz, '--rota', '/login.html');
  await passo(raiz, 'conferir', '{"texto":"Área restrita"}');
  // Act
  const r = await qa(['fechar', '--raiz', raiz, '--login']);
  // Assert
  assert.equal(r.status, 1);
  assert.match(r.err, /^ERRO: o login não passou \(passo 2, conferir: o texto "Área restrita" não apareceu\): a sessão não foi gravada/);
  assert.deepEqual(readdirSync(raiz), []);
});

test('estado velho com o PID de outro programa não mata o programa', async (t) => {
  // Arrange
  const raiz = projeto(t);
  const outro = spawn('node', ['-e', 'setTimeout(() => {}, 30000)']);
  t.after(() => outro.kill());
  mkdirSync(join(estadoDe(raiz), '..'), { recursive: true });
  writeFileSync(estadoDe(raiz), JSON.stringify({ pid: outro.pid, porta: 1, token: 'x' }));
  // Act
  const r = await abrir(raiz);
  await espera(300);
  // Assert
  assert.equal(r.status, 0, r.err);
  assert.equal(vivo(outro.pid), true);
});

test('a sessão recusa pedido sem o token e o estado só é lido pelo dono', async (t) => {
  // Arrange
  const raiz = projeto(t);
  await abrir(raiz);
  const { porta } = JSON.parse(readFileSync(estadoDe(raiz), 'utf8'));
  // Act
  const resposta = await fetch(`http://127.0.0.1:${porta}/passo`, { method: 'POST', body: '{"abrir":"/clientes"}' });
  const depois = JSON.parse((await passo(raiz, 'esperar', '0')).out);
  // Assert
  assert.equal(resposta.status, 403);
  assert.equal(depois.url, `${alvo}/`, 'o pedido sem token não navegou');
  assert.equal(statSync(estadoDe(raiz)).mode & 0o777, 0o600);
});

test('{{env:…}} só lê variável de teste', async (t) => {
  const raiz = projeto(t);
  await abrir(raiz);
  const r = await passo(raiz, 'preencher', '{"#nome":"{{env:HOME}}"}');
  assert.equal(r.status, 2);
  assert.match(r.err, /^ERRO: \{\{env:HOME\}\}: só variáveis que começam com E2E_\n$/);
});

test('conferir que falhou não some com outro passo; só um conferir que passa o corrige', async (t) => {
  // Arrange
  const [abandonado, corrigido] = [projeto(t), projeto(t)];
  for (const raiz of [abandonado, corrigido]) {
    await abrir(raiz, '--tela', 'desktop');
    await passo(raiz, 'conferir', '{"texto":"Pedido enviado"}');
  }
  // Act
  const seguinte = await passo(abandonado, 'esperar', '0');
  const fechadoAbandonado = await qa(['fechar', '--raiz', abandonado]);
  await passo(corrigido, 'conferir', '{"texto":"Clientes"}');
  const fechadoCorrigido = await qa(['fechar', '--raiz', corrigido]);
  // Assert
  assert.equal(seguinte.status, 0, seguinte.err);
  assert.equal(JSON.parse(seguinte.out).pendente, 'o passo 2 (conferir) falhou e não foi corrigido: o fechar vai sair com falha');
  assert.equal(fechadoAbandonado.status, 1);
  assert.deepEqual(resultadoDe(fechadoAbandonado.out).map((x) => [x.ok, x.passo, x.motivo]), [[false, 2, 'conferir']]);
  assert.equal(fechadoCorrigido.status, 0, fechadoCorrigido.err);
});

test('rolar aceita número negativo para subir a página', async (t) => {
  const raiz = projeto(t);
  await abrir(raiz);
  const r = await passo(raiz, 'rolar', '-300');
  assert.equal(r.status, 0, r.err);
});
