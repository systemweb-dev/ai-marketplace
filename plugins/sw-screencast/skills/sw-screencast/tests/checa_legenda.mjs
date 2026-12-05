// node checa_legenda.mjs <guia.html>; imprime o número de cues
import { lancar } from '../scripts/pw.mjs';
import { pathToFileURL } from 'node:url';
const b = await lancar(); const p = await b.newPage();
await p.goto(pathToFileURL(process.argv[2]).href); await p.waitForTimeout(1500);
console.log(await p.evaluate(() => { const t = document.getElementById('v').textTracks[0];
  if (!t) return 0; t.mode = 'showing'; return t.cues ? t.cues.length : 0; }));
await b.close();
