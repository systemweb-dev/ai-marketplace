// node png.mjs <pagina.html> <saida.png> — storyboard em 1600 px de largura
import { lancar } from './pw.mjs';
import { pathToFileURL } from 'node:url';
const [pagina, png] = process.argv.slice(2);
const b = await lancar();
const p = await b.newPage({ viewport: { width: 1600, height: 900 }, deviceScaleFactor: 1 });
await p.goto(pathToFileURL(pagina).href, { waitUntil: 'load' });
await p.screenshot({ path: png, fullPage: true });
await b.close();
