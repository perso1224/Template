// node grab.mjs BLENDY_KLASORU --dosya klasor        -> Blendy'de açılabilen sahne dosyaları
// node grab.mjs BLENDY_KLASORU cikti_klasoru a b      -> a..b karelerini çizer (renk + kontur bilgisi)
// node grab.mjs BLENDY_KLASORU cikti_klasoru --k i...  -> tek kareler
import {createRequire} from 'module'; import fs from 'fs'; import path from 'path'; import {execFileSync} from 'child_process';
const require = createRequire(import.meta.url), {chromium} = require('playwright'), here = path.dirname(new URL(import.meta.url).pathname);
const [bl, out, ...a] = process.argv.slice(2), tmp = fs.mkdtempSync(path.join(bl, '.v'));
fs.mkdirSync(out === '--dosya' ? a[0] : out, {recursive: true});
for (const f of ['mesh.js']) fs.copyFileSync(`${bl}/src/${f}`, `${tmp}/${f}`); fs.copyFileSync(`${here}/scene.js`, `${tmp}/scene.js`);
fs.writeFileSync(`${tmp}/main.js`, fs.readFileSync(`${bl}/src/main.js`, 'utf8') + '\n' + fs.readFileSync(`${here}/hook.js`, 'utf8'));
execFileSync(`${bl}/node_modules/.bin/esbuild`, [`${tmp}/main.js`, '--bundle', '--format=esm', `--outfile=${tmp}/b.js`, '--log-level=warning'], {stdio: 'inherit'});
fs.writeFileSync(`${tmp}/index.html`, fs.readFileSync(`${bl}/src/template.html`, 'utf8').replace('/*BUNDLE*/', () => fs.readFileSync(`${tmp}/b.js`, 'utf8').replace(/<\/script/g, '<\\/script')));
const br = await chromium.launch({args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader']}), pg = await br.newPage({viewport: {width: 1000, height: 1100}});
pg.on('pageerror', e => console.log('HATA', e.stack)); pg.on('console', m => m.type() === 'error' && console.log('KONSOL', m.text().slice(0, 800)));
await pg.goto('file://' + path.resolve(tmp, 'index.html')); await pg.waitForFunction('window.B', null, {timeout: 30000});
if (out === '--dosya') { const f = await pg.evaluate(() => B.files()); for (const k in f) fs.writeFileSync(`${a[0]}/${k}.json`, f[k]); }
else { await pg.evaluate(() => B.init()); const TL = JSON.parse(fs.readFileSync(`${here}/timeline.json`));
  const ids = a[0] === '--k' ? a.slice(1).map(Number) : Array.from({length: a[1] - a[0]}, (_, i) => +a[0] + i);
  for (const kind of ['araba', 'dif']) for (const i of ids) { const q = TL[i][kind]; if (!q) continue;
    const r = await pg.evaluate(([k, q]) => B.draw(k, q.st, q.cam, q.tg), [kind, q]); fs.writeFileSync(`${out}/${kind}_${i}.png`, Buffer.from(r[0], 'base64')); fs.writeFileSync(`${out}/${kind}_${i}n.png`, Buffer.from(r[1], 'base64')); } }
await br.close(); fs.rmSync(tmp, {recursive: true});
