// node pdf.mjs <guia.html> <guia.pdf>
import { lancar } from './pw.mjs';
import { pathToFileURL } from 'node:url';
const [guia, pdf] = process.argv.slice(2);
const b = await lancar();
const p = await b.newPage();
await p.goto(pathToFileURL(guia).href, { waitUntil: 'load' });
await p.emulateMedia({ media: 'print' });
await p.pdf({ path: pdf, format: 'A4', margin: { top: '16mm', bottom: '16mm', left: '14mm', right: '14mm' }, printBackground: false });
await b.close();
