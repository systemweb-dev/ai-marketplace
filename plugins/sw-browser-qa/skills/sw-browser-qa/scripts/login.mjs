// A sessão salva por host e as variáveis de login (ambiente ou .env da raiz).
import { existsSync, readFileSync } from 'node:fs';
import { join, relative } from 'node:path';
import { VERSOES, erro } from './deps.mjs';

export function lerDotenv(raiz) {
  const arquivo = join(raiz, '.env');
  if (!existsSync(arquivo)) return {};
  const vars = {};
  for (const linha of readFileSync(arquivo, 'utf8').split('\n')) {
    const m = linha.match(/^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$/);
    if (m) vars[m[1]] = m[2].replace(/^(['"])(.*)\1$/, '$2');
  }
  return vars;
}

export const arquivoDeSessao = (raiz, alvo) => join(raiz, 'docs/e2e/.auth', `${new URL(alvo).host}.json`);

// caminho da sessão salva do host; null se não há
export function sessaoSalva(raiz, alvo) {
  const arquivo = arquivoDeSessao(raiz, alvo);
  if (!existsSync(arquivo)) return null;
  try {
    JSON.parse(readFileSync(arquivo, 'utf8'));
  } catch {
    throw erro(2, `sessão ${arquivo} ilegível: apague o arquivo e rode de novo`);
  }
  return arquivo;
}

export const comandoCodegen = (raiz, alvo) => `npx playwright@${VERSOES.playwright} codegen `
  + `--save-storage=${relative(raiz, arquivoDeSessao(raiz, alvo))} ${alvo}`;
