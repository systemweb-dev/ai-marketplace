// Dependências no cache da skill (nunca no projeto) e o erro com código de saída.
import { createRequire } from 'node:module';
import { homedir } from 'node:os';
import { join } from 'node:path';

export const CACHE = join(homedir(), '.cache/sw-browser-qa');
export const VERSOES = { playwright: '1.65.2', yaml: '2.9.1' };
export const erro = (codigo, msg) => Object.assign(new Error(msg), { codigo });

export function dep(nome) {
  try {
    return createRequire(join(CACHE, 'node') + '/')(nome);
  } catch {
    throw erro(2, `falta ${nome} em ${CACHE}/node: rode "qa.mjs preparar --raiz ."`);
  }
}
