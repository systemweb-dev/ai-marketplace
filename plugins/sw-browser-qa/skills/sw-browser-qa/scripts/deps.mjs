// Dependências no cache da skill (nunca no projeto) e o erro com código de saída.
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import { homedir } from 'node:os';
import { join, resolve } from 'node:path';

export const CACHE = join(homedir(), '.cache/sw-browser-qa');
// um arquivo de estado da sessão viva por projeto, fora do projeto
export const estadoDe = (raiz) => join(CACHE, 'sessoes',
  `${createHash('sha1').update(resolve(raiz)).digest('hex').slice(0, 12)}.json`);
export const VERSOES = { playwright: '1.65.2' };
export const erro = (codigo, msg) => Object.assign(new Error(msg), { codigo });
// primeira linha da mensagem do Playwright, sem as cores do terminal
export const limpar = (msg) => msg.split('\n')[0].replace(/\x1b\[[0-9;]*m/g, '');

export function dep(nome) {
  try {
    return createRequire(join(CACHE, 'node') + '/')(nome);
  } catch {
    throw erro(2, `falta ${nome} em ${CACHE}/node: rode "qa.mjs preparar --raiz ."`);
  }
}
