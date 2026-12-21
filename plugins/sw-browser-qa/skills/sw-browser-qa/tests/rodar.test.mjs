import { test, before, after } from 'node:test';
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const AQUI = dirname(fileURLToPath(import.meta.url));
const QA = join(AQUI, '..', 'scripts', 'qa.mjs');
let servidor;
let alvo;

before(async () => {
  servidor = createServer((req, res) => {
    const caminho = new URL(req.url, 'http://x').pathname;
    if (caminho === '/api/quebrada') { res.writeHead(500); return res.end('erro'); }
    if (caminho === '/privada') { res.writeHead(302, { location: '/login.html' }); return res.end(); }
    if (caminho === '/aspas') { res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' }); return res.end('<title>Aspas</title><input id=\'a"b\' name="busca">'); }
    if (caminho === '/clientes') { res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' }); return res.end('<title>Clientes</title><a href="/clientes/7">Padaria</a><a href="/ajuda">Ajuda</a>'); }
    if (caminho === '/clientes/7') { res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' }); return res.end('<title>Cliente 7</title><label for="nome">Nome</label><input id="nome"><button>Salvar</button><button>Excluir</button>'); }
    if (caminho === '/lento') { setTimeout(() => { res.writeHead(200, { 'content-type': 'text/html' }); res.end('<p>lento</p>'); }, 3000); return; }
    const arquivo = join(AQUI, 'app', caminho === '/' ? 'index.html' : caminho);
    if (!existsSync(arquivo)) { res.writeHead(404); return res.end(); }
    res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' });
    res.end(readFileSync(arquivo));
  });
  await new Promise((ok) => servidor.listen(0, '127.0.0.1', ok));
  alvo = `http://127.0.0.1:${servidor.address().port}`;
});
after(() => servidor.close());

// spawn assíncrono: o servidor de teste roda neste mesmo processo
function qa(args, env = {}) {
  const limpo = { ...process.env, ...env };
  if (!env.E2E_USUARIO) { delete limpo.E2E_USUARIO; delete limpo.E2E_SENHA; }
  return new Promise((ok) => {
    const p = spawn('node', [QA, ...args], { env: limpo });
    let out = ''; let err = '';
    p.stdout.on('data', (d) => { out += d; });
    p.stderr.on('data', (d) => { err += d; });
    p.on('close', (status) => ok({ status, out: out.trim(), err }));
  });
}

function projeto(yml) {
  const raiz = mkdtempSync(join(tmpdir(), 'qa-rodar-'));
  mkdirSync(join(raiz, 'docs/e2e'), { recursive: true });
  writeFileSync(join(raiz, 'docs/e2e/fluxos.yml'), yml);
  return raiz;
}

const FLUXOS = `tela: ambas
tempo: 1
fluxos:
  - nome: Cadastro
    passos:
      - abrir: /
      - clicar: "text=Novo cliente"
      - preencher: { "#nome": "Padaria {{rodada}}" }
      - clicar: "text=Salvar"
      - conferir: { texto: "Cliente salvo: Padaria" }
  - nome: Conferir errado
    passos:
      - abrir: /
      - conferir: { texto: "Pedido enviado" }
  - nome: Seletor sumiu
    passos:
      - abrir: /
      - clicar: "text=Excluir tudo"
  - nome: Página com erro
    passos:
      - abrir: /erro.html
      - esperar: 1
`;

const achar = (resultados, fluxo, tela) => resultados.find((r) => r.fluxo === fluxo && r.tela === tela);

test('rodar grava o resultado de cada fluxo nas duas telas', async () => {
  // Arrange
  const raiz = projeto(FLUXOS);
  // Act
  const r = await qa(['rodar', '--raiz', raiz, '--alvo', alvo]);
  // Assert
  assert.equal(r.status, 1, r.err);
  const { resultados } = JSON.parse(readFileSync(join(r.out, 'resultado.json'), 'utf8'));
  assert.equal(resultados.length, 8);
  assert.equal(achar(resultados, 'Cadastro', 'desktop').ok, true);
  assert.equal(achar(resultados, 'Cadastro', 'mobile').ok, true);
  const conferir = achar(resultados, 'Conferir errado', 'desktop');
  assert.deepEqual([conferir.ok, conferir.passo, conferir.motivo], [false, 2, 'conferir']);
  assert.ok(existsSync(join(r.out, conferir.print)));
  const seletor = achar(resultados, 'Seletor sumiu', 'mobile');
  assert.deepEqual([seletor.motivo, seletor.erro], ['seletor', 'não achei text=Excluir tudo']);
  assert.match(readFileSync(join(r.out, 'relatorio.html'), 'utf8'), /✗ Conferir errado/);
});

test('console, rede com erro e estouro de largura aparecem no resultado', async () => {
  const r = await qa(['rodar', '--raiz', projeto(FLUXOS), '--alvo', alvo, '--fluxo', 'Página com erro']);
  const { resultados } = JSON.parse(readFileSync(join(r.out, 'resultado.json'), 'utf8'));
  const [desktop, mobile] = [achar(resultados, 'Página com erro', 'desktop'), achar(resultados, 'Página com erro', 'mobile')];
  assert.equal(r.status, 0, r.err);
  assert.deepEqual(desktop.console, ['falhou ao montar o gráfico']);
  assert.deepEqual(desktop.rede, [`500 GET ${alvo}/api/quebrada`]);
  assert.deepEqual(desktop.estouros, []);
  assert.deepEqual(mobile.estouros.map((e) => [e.largura >= 600, e.tela]), [[true, 393]]);
});

test('a página tem a largura da tela nas duas telas', async () => {
  const r = await qa(['rodar', '--raiz', projeto(FLUXOS), '--alvo', alvo, '--fluxo', 'Cadastro']);
  const { resultados } = JSON.parse(readFileSync(join(r.out, 'resultado.json'), 'utf8'));
  assert.deepEqual(resultados.map((x) => [x.tela, x.viewport, x.client_width]), [['desktop', 1920, 1920], ['mobile', 393, 393]]);
});

test('alvo fora do ar para tudo no primeiro fluxo', async () => {
  const r = await qa(['rodar', '--raiz', projeto(FLUXOS), '--alvo', 'http://127.0.0.1:1']);
  const { resultados } = JSON.parse(readFileSync(join(r.out, 'resultado.json'), 'utf8'));
  assert.equal(r.status, 1);
  assert.equal(resultados.length, 1);
  assert.deepEqual([resultados[0].motivo, resultados[0].fora_do_ar], ['navegacao', true]);
});

const COM_LOGIN = `tempo: 2
login:
  env: { usuario: E2E_USUARIO, senha: E2E_SENHA, pagina: /login.html,
         campos: { usuario: "#email", senha: "#senha", entrar: "text=Entrar" } }
fluxos:
  - nome: Área
    passos:
      - abrir: /area.html
      - conferir: { texto: "Área restrita" }
`;

test('login pelo formulário entra e grava a sessão para a próxima vez', async () => {
  // Arrange
  const raiz = projeto(COM_LOGIN);
  // Act
  const r = await qa(['rodar', '--raiz', raiz, '--alvo', alvo], { E2E_USUARIO: 'qa@exemplo.com', E2E_SENHA: 'segredo' });
  // Assert
  assert.equal(r.status, 0, r.err);
  assert.ok(existsSync(join(raiz, `docs/e2e/.auth/${new URL(alvo).host}.json`)));
});

test('senha errada sai com 2 sem rodar fluxo', async () => {
  const r = await qa(['rodar', '--raiz', projeto(COM_LOGIN), '--alvo', alvo], { E2E_USUARIO: 'qa@exemplo.com', E2E_SENHA: 'x' });
  assert.equal(r.status, 2);
  assert.match(r.err, /login falhou: continua na tela de login/);
});

test('sem sessão nem usuário, sai com 2 e mostra o codegen', async () => {
  const r = await qa(['rodar', '--raiz', projeto(COM_LOGIN), '--alvo', alvo]);
  assert.equal(r.status, 2);
  assert.match(r.err, /O usuário roda \(abre uma janela\):\n {2}npx playwright@1\.65\.2 codegen --save-storage=docs\/e2e\/\.auth\//);
});

const relatorios = (raiz) => (existsSync(join(raiz, 'docs/e2e/relatorios')) ? readdirSync(join(raiz, 'docs/e2e/relatorios')) : []);

test('página lenta falha por tempo e a rodada segue', async () => {
  // Arrange
  const raiz = projeto('tempo: 1\nfluxos:\n  - nome: Lento\n    passos: [ { abrir: /lento } ]\n  - nome: Home\n    passos: [ { abrir: / } ]\n');
  // Act
  const r = await qa(['rodar', '--raiz', raiz, '--alvo', alvo]);
  // Assert
  const { resultados } = JSON.parse(readFileSync(join(r.out, 'resultado.json'), 'utf8'));
  assert.equal(r.status, 1, r.err);
  assert.deepEqual(resultados.map((x) => [x.fluxo, x.ok, x.motivo, x.fora_do_ar]),
    [['Lento', false, 'tempo', false], ['Home', true, undefined, undefined]]);
});

test('campo de login errado sai com 2, sem pasta de relatório', async () => {
  // Arrange
  const raiz = projeto(COM_LOGIN.replace('senha: "#senha"', 'senha: "#pw"'));
  // Act
  const r = await qa(['rodar', '--raiz', raiz, '--alvo', alvo], { E2E_USUARIO: 'qa@exemplo.com', E2E_SENHA: 'segredo' });
  // Assert
  assert.equal(r.status, 2);
  assert.match(r.err, /^ERRO: login falhou: /);
  assert.doesNotMatch(r.err, /\x1b\[/);
  assert.deepEqual(relatorios(raiz), []);
});

test('sessão salva corrompida sai com 2 e diz qual arquivo', async () => {
  // Arrange
  const raiz = projeto(COM_LOGIN);
  mkdirSync(join(raiz, 'docs/e2e/.auth'), { recursive: true });
  writeFileSync(join(raiz, `docs/e2e/.auth/${new URL(alvo).host}.json`), '{');
  // Act
  const r = await qa(['rodar', '--raiz', raiz, '--alvo', alvo]);
  // Assert
  assert.equal(r.status, 2);
  assert.match(r.err, /sessão .*\.auth\/.*\.json ilegível/);
  assert.deepEqual(relatorios(raiz), []);
});

test('alvo sem http e opção desconhecida saem com 2', async () => {
  const semEsquema = await qa(['rodar', '--raiz', projeto(FLUXOS), '--alvo', '127.0.0.1:8080']);
  const opcao = await qa(['rodar', '--raiz', projeto(FLUXOS), '--fluxos', 'x']);
  assert.equal(semEsquema.status, 2);
  assert.match(semEsquema.err, /--alvo precisa começar com http:\/\/ ou https:\/\//);
  assert.equal(opcao.status, 2);
  assert.match(opcao.err, /^ERRO: .*--fluxos/);
});

test('--tela troca a tela do YAML e valor inválido sai com 2', async () => {
  // Arrange
  const raiz = projeto(FLUXOS);
  // Act
  const r = await qa(['rodar', '--raiz', raiz, '--alvo', alvo, '--tela', 'mobile', '--fluxo', 'Cadastro']);
  const invalida = await qa(['rodar', '--raiz', raiz, '--alvo', alvo, '--tela', 'celular']);
  // Assert
  const { resultados } = JSON.parse(readFileSync(join(r.out, 'resultado.json'), 'utf8'));
  assert.deepEqual(resultados.map((x) => [x.fluxo, x.tela, x.viewport]), [['Cadastro', 'mobile', 393]]);
  assert.equal(invalida.status, 2);
  assert.match(invalida.err, /--tela: use desktop, mobile ou ambas/);
});

test('telas lê cada rota, resolve o {id} pela lista e não grava nada sem login', async () => {
  // Arrange: sem fluxos.yml
  const raiz = mkdtempSync(join(tmpdir(), 'qa-telas-'));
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

test('telas com YAML só de login entra antes de abrir a área', async () => {
  // Arrange
  const raiz = projeto(COM_LOGIN.slice(0, COM_LOGIN.indexOf('fluxos:')));
  // Act
  const r = await qa(['telas', '--raiz', raiz, '--alvo', alvo, '--rotas', '/area.html'],
    { E2E_USUARIO: 'qa@exemplo.com', E2E_SENHA: 'segredo' });
  // Assert
  assert.equal(r.status, 0, r.err);
  const [area] = JSON.parse(r.out);
  assert.deepEqual([area.abriu, area.titulo, area.url], [true, 'Área', `${alvo}/area.html`]);
  assert.deepEqual(readdirSync(join(raiz, 'docs/e2e/.auth')), [`${new URL(alvo).host}.json`]);
});

test('telas sem --rotas ou com alvo sem http sai com 2', async () => {
  const semRotas = await qa(['telas', '--raiz', projeto(FLUXOS), '--alvo', alvo]);
  const semHttp = await qa(['telas', '--raiz', projeto(FLUXOS), '--alvo', '127.0.0.1:8080', '--rotas', '/']);
  assert.equal(semRotas.status, 2);
  assert.match(semRotas.err, /falta --rotas/);
  assert.equal(semHttp.status, 2);
});

test('telas marca a tela que redireciona e lê campo com aspas no id', async () => {
  // Arrange
  const raiz = mkdtempSync(join(tmpdir(), 'qa-telas-'));
  // Act
  const r = await qa(['telas', '--raiz', raiz, '--alvo', alvo, '--rotas', '/privada,/aspas']);
  // Assert
  assert.equal(r.status, 0, r.err);
  const [privada, aspas] = JSON.parse(r.out);
  assert.deepEqual([privada.abriu, privada.motivo], [false, 'redirecionou para /login.html']);
  assert.deepEqual([aspas.abriu, aspas.campos], [true, ['busca']]);
});
