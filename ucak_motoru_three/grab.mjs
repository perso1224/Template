// node grab.mjs cikti.mp4 a b     -> kareleri videoya yazar
// node grab.mjs --png klasor i...  -> tek kareler
import {createRequire} from 'module';
import http from 'http'; import fs from 'fs'; import path from 'path'; import {spawn} from 'child_process'; import {once} from 'events';
const require = createRequire(import.meta.url); const {chromium} = require('playwright');
const root = path.dirname(new URL(import.meta.url).pathname), T = {'.js': 'text/javascript', '.html': 'text/html', '.json': 'application/json'};
const srv = http.createServer((q, r) => { const f = path.join(root, path.normalize(q.url === '/' ? '/index.html' : q.url)); fs.readFile(f, (e, d) => { r.writeHead(e ? 404 : 200, {'content-type': T[path.extname(f)] || 'text/plain'}); r.end(d); }); }).listen(0, '127.0.0.1');
await once(srv, 'listening');
const br = await chromium.launch({args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']});
const pg = await br.newPage({viewport: {width: 1080, height: 1920}});
pg.on('console', m => { if (m.type() === 'error') console.log('KONSOL', m.text().slice(0, 1500)); }); pg.on('pageerror', e => console.log('HATA', e.stack));
await pg.goto(`http://127.0.0.1:${srv.address().port}/`); await pg.waitForFunction('window.ready', null, {timeout: 60000});
const a = process.argv.slice(2), get = async i => Buffer.from(await pg.evaluate(i => window.draw(i), i), 'base64');
if (a[0] === '--png') for (const i of a.slice(2)) { const t = Date.now(); fs.writeFileSync(`${a[1]}/k_${i}.jpg`, await get(+i)); console.log(i, Date.now() - t, 'ms'); }
else {
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-r', '30', '-i', '-', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', '-pix_fmt', 'yuv420p', a[0]], {stdio: ['pipe', 'inherit', 'inherit']});
  for (let i = +a[1]; i < +a[2]; i++) { if (!ff.stdin.write(await get(i))) await once(ff.stdin, 'drain'); if (i % 60 === 0) console.log('kare', i); }
  ff.stdin.end(); await once(ff, 'close');
}
await br.close(); srv.close();
