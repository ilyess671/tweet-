// Rendu du jeu de labyrinthe image par image.
// Usage : node moteur/labyrinthe/rendu.js <dossier> [--apercu t1,t2,...]
//   <dossier>/config.json (écrit par build.py) → <dossier>/jeu.json (minutage + événements, pour les sons)
//   puis <dossier>/video_muette.mp4, ou apercu_XX.png avec --apercu.
const { chromium } = require('playwright');
const path = require('path');
const fs = require('fs');
const { spawn } = require('child_process');

(async () => {
  const work = path.resolve(process.argv[2]);
  const conf = JSON.parse(fs.readFileSync(path.join(work, 'config.json'), 'utf8'));
  const FPS = 30;
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 } });
  page.on('pageerror', e => { console.error('Erreur page :', e.message); process.exit(1); });
  await page.addInitScript(c => { window.CONFIG = c; }, conf);
  await page.goto('file://' + path.join(__dirname, 'jeu.html'));
  await page.evaluate(() => window.PRET);
  await page.waitForTimeout(300);
  const info = await page.evaluate(() => ({ T: window.TIMELINE, ...window.SIM }));
  fs.writeFileSync(path.join(work, 'jeu.json'), JSON.stringify(info));
  const pad = n => String(n).padStart(4, '0');

  const i = process.argv.indexOf('--apercu');
  if (i > 0) {
    const times = process.argv[i + 1].split(',').map(Number);
    for (const [k, t] of times.entries()) {
      await page.evaluate(t => window.render(t), t);
      await page.screenshot({ path: path.join(work, `apercu_${pad(k)}.png`) });
    }
  } else if (!process.argv.includes('--infos')) {
    const out = path.join(work, 'video_muette.mp4');
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-i', '-',
      '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '18', '-preset', 'medium', out]);
    const total = Math.round(FPS * info.T.duree);
    for (let f = 0; f < total; f++) {
      await page.evaluate(t => window.render(t), f / FPS);
      const buf = await page.screenshot({ type: 'jpeg', quality: 93 });
      if (!ff.stdin.write(buf)) await new Promise(r => ff.stdin.once('drain', r));
      if (f % 150 === 0) process.stdout.write(`  images ${f}/${total}\n`);
    }
    ff.stdin.end();
    await new Promise(r => ff.on('close', r));
  }
  await browser.close();
})();
