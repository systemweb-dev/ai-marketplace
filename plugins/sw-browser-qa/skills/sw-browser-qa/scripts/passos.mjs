// Um passo é { verbo: argumento }. Valida, monta a partir da linha de comando e troca {{rodada}} e {{env:NOME}}.
import { erro } from './deps.mjs';

export const VERBOS = ['abrir', 'clicar', 'preencher', 'selecionar', 'esperar', 'tecla', 'passar', 'rolar', 'conferir'];
const CRITERIOS = ['texto', 'seletor', 'url', 'ausente'];
export const TELAS_VALIDAS = ['desktop', 'mobile', 'ambas'];
export const problemaDeTela = (valor) => (TELAS_VALIDAS.includes(valor) ? null
  : `use desktop, mobile ou ambas (veio ${valor})`);
const texto = (v) => typeof v === 'string' && v.trim() !== '';
const mapa = (v) => v && typeof v === 'object' && !Array.isArray(v) && Object.keys(v).length > 0;
const ARGUMENTO = {
  abrir: [texto, 'um texto'], clicar: [texto, 'um texto'], passar: [texto, 'um texto'], tecla: [texto, 'um texto'],
  preencher: [mapa, 'um mapa { seletor: valor }'], selecionar: [mapa, 'um mapa { seletor: valor }'],
  esperar: [(v) => texto(v) || typeof v === 'number', 'um seletor ou um número'],
  rolar: [(v) => texto(v) || typeof v === 'number', 'um seletor ou um número'],
};

export function validarPasso(passo) {
  const [verbo] = Object.keys(passo);
  if (!VERBOS.includes(verbo)) return `verbo desconhecido "${verbo}"; use ${VERBOS.join(', ')}`;
  if (verbo !== 'conferir') {
    const [valido, esperado] = ARGUMENTO[verbo];
    return valido(passo[verbo]) ? null : `${verbo} precisa de ${esperado}`;
  }
  const criterio = passo.conferir && typeof passo.conferir === 'object' ? Object.keys(passo.conferir) : [];
  if (criterio.length !== 1 || !CRITERIOS.includes(criterio[0])) return `conferir precisa de um de ${CRITERIOS.join(', ')}`;
  return texto(passo.conferir[criterio[0]]) ? null : `conferir precisa de um texto em ${criterio[0]}`;
}

// `passo clicar "text=Salvar"` · `passo preencher '{"#nome":"X"}'` · `passo esperar 2`
export function montarPasso(verbo, arg) {
  if (!verbo || arg === undefined) throw erro(2, 'use: qa.mjs passo <verbo> <argumento>');
  let valor = arg;
  if (['preencher', 'selecionar', 'conferir'].includes(verbo)) {
    try {
      valor = JSON.parse(arg);
    } catch {
      throw erro(2, `${verbo} precisa de JSON, ex.: '{"#nome":"Padaria"}' (veio ${arg})`);
    }
  } else if (['esperar', 'rolar'].includes(verbo) && /^-?\d+(\.\d+)?$/.test(arg)) valor = Number(arg);
  const passo = { [verbo]: valor };
  const problema = validarPasso(passo);
  if (problema) throw erro(2, problema);
  return passo;
}

export function expandir(valor, rodada, vars) {
  if (typeof valor === 'string') {
    return valor.replaceAll('{{rodada}}', rodada).replace(/\{\{env:([A-Za-z_][A-Za-z0-9_]*)\}\}/g, (_, nome) => {
      // só as variáveis de teste: um passo não pode puxar outro segredo do ambiente para dentro da página
      if (!nome.startsWith('E2E_')) throw erro(2, `{{env:${nome}}}: só variáveis que começam com E2E_`);
      if (vars[nome] === undefined) throw erro(2, `falta a variável ${nome} no ambiente ou no .env da raiz`);
      return vars[nome];
    });
  }
  if (Array.isArray(valor)) return valor.map((v) => expandir(v, rodada, vars));
  if (valor && typeof valor === 'object') {
    return Object.fromEntries(Object.entries(valor).map(([k, v]) => [expandir(k, rodada, vars), expandir(v, rodada, vars)]));
  }
  return valor;
}
