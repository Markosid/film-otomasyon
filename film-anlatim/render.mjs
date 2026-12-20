// node render.mjs IS44 out.mp4  -> tema.html'i kare kare çizer, mix.wav ile birleştirir
const { chromium } = await import(process.env.PW || 'playwright'); import { spawn } from 'child_process'; import http from 'http'; import fs from 'fs'; import path from 'path';
const [dir, outp] = process.argv.slice(2), ROOT = process.cwd(), FPS = 24;
const srv = http.createServer((q, r) => { let p = decodeURIComponent(q.url.split('?')[0]); if (p.startsWith('/IS/')) p = '/' + dir + p.slice(3);
  const f = path.join(ROOT, p); if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  const ty = { '.html': 'text/html', '.js': 'text/javascript', '.css': 'text/css', '.woff2': 'font/woff2' }[path.extname(f)] || 'application/octet-stream'; r.writeHead(200, { 'content-type': ty }); fs.createReadStream(f).pipe(r); }).listen(0);
const port = srv.address().port, b = await chromium.launch(), pg = await b.newPage({ viewport: { width: 1080, height: 1920 } });
pg.on('pageerror', e => { console.error('HATA', e); process.exit(1); });
await pg.goto(`http://127.0.0.1:${port}/${process.env.TEMA || 'tema.html'}`); await pg.waitForFunction('window.READY', null, { timeout: 60000 });
const dur = await pg.evaluate('window.DUR'), N = Math.ceil(dur * FPS);
const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-', '-i', path.join(dir, 'mix.wav'), '-af', 'loudnorm=I=-14:TP=-1.5', '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-preset', 'veryfast', '-crf', '23', '-maxrate', '5M', '-bufsize', '10M', '-c:a', 'aac', '-b:a', '160k', '-shortest', outp], { stdio: ['pipe', 'inherit', 'inherit'] });
for (let i = 0; i < N; i++) { await pg.evaluate(t => window.render(t), i / FPS); const buf = await pg.screenshot({ type: 'jpeg', quality: 90 }); if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r)); }
ff.stdin.end(); await new Promise(r => ff.on('close', r)); await b.close(); srv.close(); console.log(outp, dur.toFixed(1) + 's', N, 'kare');
