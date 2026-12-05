// carrega o Playwright por caminho absoluto e fixa o browser do spike
import { createRequire } from 'node:module';
import { homedir } from 'node:os';
import { join } from 'node:path';
export const { chromium } = createRequire(join(homedir(), '.cache/sw-screencast/node/'))('playwright');
export const CHANNEL = 'chrome';   // null usa o Chromium baixado no cache do Playwright
export const lancar = () => chromium.launch({ ...(CHANNEL ? { channel: CHANNEL } : {}),
  ignoreDefaultArgs: ['--enable-automation'] });   // sem a barra de automação do Chrome
export const { devices } = createRequire(join(homedir(), '.cache/sw-screencast/node/'))('playwright');

// Tela na proporção correta: viewport = tela gravada; vídeo no mesmo aspecto.
export function opcoesTela(tela = 'desktop') {
  if (tela === 'mobile') {
    const d = devices['iPhone 15'];
    return { ...d, video: { width: d.viewport.width * 2, height: d.viewport.height * 2 } };
  }
  const viewport = { width: 1920, height: 1080 };
  return { viewport, deviceScaleFactor: 1, video: viewport };
}
