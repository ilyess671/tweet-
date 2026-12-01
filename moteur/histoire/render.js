// Rendu image par image de moteur/histoire/scenes.html.
// node render.js <travail> --apercu t1,t2,...        → apercu_XX.png
// node render.js <travail> --plage f0 f1 sortie.mp4   → images f0..f1-1 (30 i/s)
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const { spawn } = require('child_process');

(async () => {
  const work = path.resolve(process.argv[2]);
  const conf = JSON.parse(fs.readFileSync(path.join(work, 'config.json'), 'utf8'));
  const browser = await chromium.launch({ args: ['--allow-file-access-from-files'] });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  page.on('pageerror', e => console.error('ERREUR PAGE', e.message));
  page.on('console', m => { if (m.type() === 'error') console.error('console', m.text()); });
  await page.addInitScript(c => { window.CONFIG = c; }, conf);
  await page.goto('file://' + path.join(__dirname, 'scenes.html'));
  await page.evaluate(() => window.READY);
  const frame = t => page.evaluate(t => { window.render(t); return document.getElementById('c').toDataURL('image/jpeg', 0.93); }, t)
    .then(u => Buffer.from(u.split(',')[1], 'base64'));
  const pad = n => String(n).padStart(2, '0');
  const i = process.argv.indexOf('--apercu');
  if (i > 0) {
    const times = process.argv[i + 1].split(',').map(Number);
    for (const [k, t] of times.entries()) fs.writeFileSync(path.join(work, `apercu_${pad(k)}.jpg`), await frame(t));
  } else {
    const j = process.argv.indexOf('--plage');
    const f0 = +process.argv[j + 1], f1 = +process.argv[j + 2], out = process.argv[j + 3];
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', '30', '-i', '-',
      '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '20', '-preset', 'medium', '-r', '30', out]);
    for (let f = f0; f < f1; f++) {
      const buf = await frame(f / 30);
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if ((f - f0) % 600 === 0) process.stdout.write(`  [${f0}-${f1}] ${f - f0}/${f1 - f0}\n`);
    }
    ff.stdin.end();
    await new Promise(r => ff.on('close', r));
  }
  await browser.close();
})();
