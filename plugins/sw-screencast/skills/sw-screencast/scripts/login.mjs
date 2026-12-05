// node login.mjs <plano.json>; plano = {url, campos, usuario, senha, destino}
import { readFileSync, unlinkSync } from 'node:fs';
const arq = process.argv[2];
const p = JSON.parse(readFileSync(arq, 'utf8'));
unlinkSync(arq);   // o plano tem a senha: some do disco antes de qualquer outra coisa
const { lancar } = await import('./pw.mjs');
const b = await lancar();
const ctx = await b.newContext();
const page = await ctx.newPage();
try {
  await page.goto(p.url);
  await page.fill(p.campos.usuario, p.usuario);
  await page.fill(p.campos.senha, p.senha);
  const urlLogin = page.url();
  await page.click(p.campos.entrar);
  const espera = { timeout: 15000 };
  const saiu = await Promise.any([
    page.waitForURL((u) => u.href !== urlLogin, espera),
    page.locator(p.campos.senha).waitFor({ state: 'hidden', ...espera }),
  ]).then(() => true, () => false);
  if (!saiu) {
    console.error('login falhou: continua na tela de login');
    process.exitCode = 2;
  } else {
    await page.waitForLoadState('networkidle');
    await ctx.storageState({ path: p.destino });
    console.log('sessao salva');
  }
} catch (e) {
  console.error('login falhou: ' + String(e.message).split('\n')[0]);
  process.exitCode = 3;
} finally { await b.close(); }
