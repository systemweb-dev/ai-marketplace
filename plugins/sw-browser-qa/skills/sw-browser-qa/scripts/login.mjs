// Escolhe como entrar no sistema: sessão salva, usuário do ambiente/.env, ou pedir ao dono.
import { existsSync, readFileSync } from 'node:fs';
import { join, relative } from 'node:path';
import { VERSOES } from './deps.mjs';

function lerDotenv(raiz) {
  const arquivo = join(raiz, '.env');
  if (!existsSync(arquivo)) return {};
  const vars = {};
  for (const linha of readFileSync(arquivo, 'utf8').split('\n')) {
    const m = linha.match(/^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$/);
    if (m) vars[m[1]] = m[2].replace(/^(['"])(.*)\1$/, '$2');
  }
  return vars;
}

export function escolherLogin(login, alvo, raiz, ambiente = process.env) {
  if (!login) return { tipo: 'nenhum' };
  const destino = join(raiz, (login.sessao || 'docs/e2e/.auth/{host}.json').replace('{host}', new URL(alvo).host));
  if (existsSync(destino)) return { tipo: 'sessao', arquivo: destino };
  if (login.env) {
    const dotenv = lerDotenv(raiz);
    const usuario = ambiente[login.env.usuario] ?? dotenv[login.env.usuario];
    const senha = ambiente[login.env.senha] ?? dotenv[login.env.senha];
    if (usuario && senha) {
      return { tipo: 'formulario', usuario, senha, campos: login.env.campos, pagina: login.env.pagina || '/', destino };
    }
  }
  return { tipo: 'pedir', comando: `npx playwright@${VERSOES.playwright} codegen --save-storage=${relative(raiz, destino)} ${alvo}` };
}
