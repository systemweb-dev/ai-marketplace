// O app de exemplo servido por HTTP e o `qa` chamado como processo, para os testes de sessão e de telas.
import { spawn } from 'node:child_process';
import { createServer } from 'node:http';
import { existsSync, readFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const AQUI = dirname(fileURLToPath(import.meta.url));
const QA = join(AQUI, '..', 'scripts', 'qa.mjs');
const pagina = (res, corpo) => { res.writeHead(200, { 'content-type': 'text/html; charset=utf-8' }); res.end(corpo); };

export async function subir() {
  const servidor = createServer((req, res) => {
    const caminho = new URL(req.url, 'http://x').pathname;
    if (caminho === '/api/quebrada') { res.writeHead(500); return res.end('erro'); }
    if (caminho === '/privada') { res.writeHead(302, { location: '/login.html' }); return res.end(); }
    if (caminho === '/aspas') return pagina(res, '<title>Aspas</title><input id=\'a"b\' name="busca">');
    if (caminho === '/clientes') return pagina(res, '<title>Clientes</title><a href="/clientes/7">Padaria</a><a href="/ajuda">Ajuda</a>');
    if (caminho === '/clientes/7') return pagina(res, '<title>Cliente 7</title><label for="nome">Nome</label><input id="nome"><button>Salvar</button><button>Excluir</button>');
    if (caminho === '/login-get') return pagina(res, '<title>Entrar</title><form action="/entrar"><input id="email" name="email"><input id="senha" name="senha" type="password"><button>Entrar</button></form>');
    if (caminho === '/entrar') return pagina(res, '<title>Entrou</title><a href="/admin/clientes">Clientes</a>');
    if (caminho === '/admin/clientes') return pagina(res, '<title>Admin</title><a href="/admin/novo">Novo</a>');
    if (caminho === '/lento') { setTimeout(() => pagina(res, '<p>lento</p>'), 3000); return undefined; }
    const arquivo = join(AQUI, 'app', caminho === '/' ? 'index.html' : caminho);
    if (!existsSync(arquivo)) { res.writeHead(404); return res.end(); }
    return pagina(res, readFileSync(arquivo));
  });
  await new Promise((ok) => servidor.listen(0, '127.0.0.1', ok));
  return { alvo: `http://127.0.0.1:${servidor.address().port}`, fechar: () => servidor.close() };
}

// spawn assíncrono: o servidor de teste roda neste mesmo processo
export function qa(args, env = {}) {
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
