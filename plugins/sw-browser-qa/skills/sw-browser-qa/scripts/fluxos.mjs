// Lê docs/e2e/fluxos.yml e recusa o que o executor não sabe rodar.
import { existsSync, readFileSync } from 'node:fs';
import { join } from 'node:path';
import { dep, erro, limpar } from './deps.mjs';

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

function validarPasso(passo, onde) {
  const chaves = passo && typeof passo === 'object' ? Object.keys(passo) : [];
  if (chaves.length !== 1) return `${onde}: use exatamente um verbo (veio ${chaves.join(', ') || 'nada'})`;
  const [verbo] = chaves;
  if (!VERBOS.includes(verbo)) return `${onde}: verbo desconhecido "${verbo}"; use ${VERBOS.join(', ')}`;
  if (verbo !== 'conferir') {
    const [valido, esperado] = ARGUMENTO[verbo];
    return valido(passo[verbo]) ? null : `${onde}: ${verbo} precisa de ${esperado}`;
  }
  const criterio = passo.conferir && typeof passo.conferir === 'object' ? Object.keys(passo.conferir) : [];
  if (criterio.length !== 1 || !CRITERIOS.includes(criterio[0])) return `${onde}: conferir precisa de um de ${CRITERIOS.join(', ')}`;
  return texto(passo.conferir[criterio[0]]) ? null : `${onde}: conferir precisa de um texto em ${criterio[0]}`;
}

export function validar(cfg) {
  if (!cfg || typeof cfg !== 'object') return ['o arquivo está vazio ou não é um mapa'];
  const problemas = [];
  const tela = cfg.tela === undefined ? null : problemaDeTela(cfg.tela);
  if (tela) problemas.push(`tela: ${tela}`);
  if (cfg.tempo !== undefined && !(typeof cfg.tempo === 'number' && cfg.tempo > 0)) {
    problemas.push('tempo: use um número de segundos maior que zero');
  }
  if (!Array.isArray(cfg.fluxos) || cfg.fluxos.length === 0) problemas.push('fluxos: precisa de pelo menos um fluxo');
  (cfg.fluxos || []).forEach((fluxo, i) => {
    const nome = fluxo?.nome || `#${i + 1}`;
    if (!fluxo?.nome) problemas.push(`fluxo #${i + 1}: falta nome`);
    if (!Array.isArray(fluxo?.passos) || fluxo.passos.length === 0) return problemas.push(`fluxo ${nome}: sem passos`);
    fluxo.passos.forEach((passo, j) => {
      const problema = validarPasso(passo, `fluxo ${nome}, passo ${j + 1}`);
      if (problema) problemas.push(problema);
    });
  });
  return problemas;
}

export function expandir(valor, rodada) {
  if (typeof valor === 'string') return valor.replaceAll('{{rodada}}', rodada);
  if (Array.isArray(valor)) return valor.map((v) => expandir(v, rodada));
  if (valor && typeof valor === 'object') {
    return Object.fromEntries(Object.entries(valor).map(([k, v]) => [expandir(k, rodada), expandir(v, rodada)]));
  }
  return valor;
}

const ARQUIVO = 'docs/e2e/fluxos.yml';

function lerYaml(arquivo) {
  try {
    return dep('yaml').parse(readFileSync(arquivo, 'utf8'));
  } catch (e) {
    throw erro(2, `${arquivo}: YAML inválido: ${limpar(e.message)}`);
  }
}

export function carregar(raiz) {
  const arquivo = join(raiz, ARQUIVO);
  if (!existsSync(arquivo)) throw erro(2, `não achei ${arquivo}: crie os fluxos primeiro`);
  const cfg = lerYaml(arquivo);
  const problemas = validar(cfg);
  if (problemas.length) throw erro(2, `${arquivo}:\n- ${problemas.join('\n- ')}`);
  return { tela: 'desktop', tempo: 10, alvos: {}, ...cfg };
}

// só login e tempo, sem exigir fluxos: é o que o `telas` usa; sem arquivo, sem login
export function lerConfig(raiz) {
  const arquivo = join(raiz, ARQUIVO);
  const cfg = (existsSync(arquivo) && lerYaml(arquivo)) || {};
  return { login: cfg.login, tempo: typeof cfg.tempo === 'number' && cfg.tempo > 0 ? cfg.tempo : 10 };
}
