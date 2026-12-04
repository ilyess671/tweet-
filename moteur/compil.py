#!/usr/bin/env python3
"""Compilation YouTube horizontale (1920×1080) : plusieurs situations, la réponse après chacune.

Usage : python3 moteur/compil.py 1-7 [--titre "Code de GTA VI – Le quiz #1"] [--force]
Sortie : sorties/compil-<numéros>.mp4 + sorties/compil-<numéros>-chapitres.txt (à coller dans la description)

Chaque situation est montée avec `build.py N --format=horizontal --compil=i/n` (sans la phrase d'accroche),
puis coupée juste avant son « Et toi, t'avais trouvé ? ». Entre les situations : une carte « Situation i/n ».
À la fin : « T'en as eu combien sur n ? » + logo + « Abonne-toi ».
"""
import json, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'moteur'))
import sfx as S  # noqa: E402
from build import run, parse_nums, duree, SORTIES, CACHE  # noqa: E402

W, H, FPS = 1920, 1080, 30

CARTE = """<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Inter+Tight:wght@600;800;900&display=swap" rel="stylesheet">
<style>*{margin:0;box-sizing:border-box}html,body{width:1920px;height:1080px;overflow:hidden;background:#f3eff4;font-family:'Inter Tight',sans-serif}
.b{position:absolute;border-radius:50%;filter:blur(130px)}
.c{position:absolute;inset:0;display:flex;flex-direction:column;align-items:center;justify-content:center;text-align:center}
.k{font:700 40px 'Inter Tight';color:#7a7085;margin-bottom:18px}
.t{font:900 150px/1 'Inter Tight';letter-spacing:-6px;color:#111}
.s{margin-top:28px;font:700 46px 'Inter Tight';color:#16121f;background:#fff;border-radius:999px;padding:16px 40px;box-shadow:0 14px 40px rgba(90,40,120,.18)}
.pk{color:#ff2d55}
.logo{width:230px;height:230px;border-radius:50%;overflow:hidden;border:8px solid #fff;box-shadow:0 30px 70px rgba(90,40,120,.3);margin-bottom:40px}
.logo img{width:100%;height:100%;object-fit:cover}
.btn{margin-top:40px;background:#ff2d55;color:#fff;font:800 56px 'Inter Tight';border-radius:999px;padding:22px 60px;box-shadow:0 20px 50px rgba(255,45,85,.35)}
</style></head><body>
<div class="b" style="width:1100px;height:900px;left:-300px;top:-250px;background:#ffb3c7"></div>
<div class="b" style="width:1000px;height:850px;left:1100px;top:450px;background:#cfc0ff"></div>
<div class="b" style="width:1100px;height:900px;left:-250px;top:650px;background:#b5ecd9"></div>
<div class="c">__CONTENU__</div></body></html>"""


def carte(html, png):
    page = png.with_suffix('.html')
    page.write_text(CARTE.replace('__CONTENU__', html))
    js = png.with_suffix('.js')
    js.write_text("""const { chromium } = require('playwright');(async()=>{const b=await chromium.launch();
const p=await b.newPage({viewport:{width:1920,height:1080}});await p.goto('file://'+process.argv[2]);
await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(300);await p.screenshot({path:process.argv[3]});await b.close();})();""")
    run(['node', str(js), str(page), str(png)])


def clip_carte(png, dur, out, sons):
    """Image fixe → vidéo avec un léger zoom et ses bruitages."""
    wav = out.with_suffix('.wav')
    S.mix(sons, dur, str(wav))
    run(['ffmpeg', '-v', 'error', '-y', '-loop', '1', '-i', str(png), '-i', str(wav), '-t', f'{dur:.2f}', '-filter_complex',
         f"[0:v]scale=2112:1188,zoompan=z='1+0.04*on/({dur}*{FPS})':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={W}x{H}:fps={FPS},"
         f"fade=t=in:d=0.15,fade=t=out:st={dur - 0.15:.2f}:d=0.15,format=yuv420p[v]",
         '-map', '[v]', '-map', '1:a', '-c:v', 'libx264', '-crf', '19', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', str(out)])


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    nums = parse_nums(args[0])
    titre = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--titre=')), 'Code de GTA VI – Le quiz')
    n = len(nums)
    work = CACHE / f"compil-{'-'.join(map(str, nums))}"
    work.mkdir(parents=True, exist_ok=True)
    morceaux, chapitres, t = [], [], 0.0

    # intro
    carte(f'<div class="k">Le quiz · {n} situations</div><div class="t">Code de <span class="pk">GTA VI</span></div>'
          f'<div class="s">Compte tes points 👀</div>', work / 'intro.png')
    clip_carte(work / 'intro.png', 3.2, work / 'intro.mp4',
               [(0.05, S.bubble(0.5)), (0.3, S.pop(1000, 400, 0.08, 0.35)), (2.9, S.whoosh(0.5, 0.45))])
    morceaux.append(work / 'intro.mp4'); chapitres.append((0.0, 'Intro')); t += duree(work / 'intro.mp4')

    for i, num in enumerate(nums, 1):
        out = SORTIES / f'code-gta-vi-{num:02d}-horizontal.mp4'
        if '--force' in sys.argv or not out.exists():
            print(f'Situation {i}/{n} : vidéo {num}…', flush=True)
            run(['python3', str(ROOT / 'moteur' / 'build.py'), str(num), '--format=horizontal', f'--compil={i}/{n}', '--force'])
        conf = json.loads((CACHE / f'{num:02d}-horizontal' / 'config.json').read_text())
        fin = conf['T']['outro'][0] + 0.25        # coupe avant « Et toi, t'avais trouvé ? »
        seg = work / f'situation-{i:02d}.mp4'
        run(['ffmpeg', '-v', 'error', '-y', '-i', str(out), '-t', f'{fin:.3f}', '-af', f'afade=t=out:st={fin - 0.3:.3f}:d=0.3',
             '-vf', f'fade=t=out:st={fin - 0.2:.3f}:d=0.2', '-c:v', 'libx264', '-crf', '19', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', str(seg)])
        if i > 1:                                 # carte de transition
            carte(f'<div class="k">Situation suivante</div><div class="t">{i}<span class="pk">/{n}</span></div>', work / f'carte-{i:02d}.png')
            clip_carte(work / f'carte-{i:02d}.png', 1.3, work / f'carte-{i:02d}.mp4', [(0.0, S.whoosh(0.5, 0.45)), (0.2, S.pop(900, 350, 0.08, 0.35))])
            morceaux.append(work / f'carte-{i:02d}.mp4'); t += duree(work / f'carte-{i:02d}.mp4')
        chapitres.append((t, f"Situation {i} – {conf['cfg']['label']}"))
        morceaux.append(seg); t += duree(seg)

    # fin
    logo = ROOT / 'assets' / 'logo.png'
    carte(f'<div class="logo"><img src="file://{logo}"></div><div class="t" style="font-size:110px">T\'en as eu combien sur <span class="pk">{n}</span> ?</div>'
          f'<div class="s">Dis-le en commentaire 👇</div><div class="btn">＋ S\'abonner</div>', work / 'fin.png')
    clip_carte(work / 'fin.png', 6.0, work / 'fin.mp4',
               [(0.05, S.whoosh(0.5, 0.45)), (0.3, S.chime([523.3, 659.3, 784.0], 0.08, 0.35)), (4.6, S.click(0.8)),
                (4.7, S.chime([784.0, 1174.7], 0.06, 0.3, 0.4))])
    chapitres.append((t, 'Ton score'))
    morceaux.append(work / 'fin.mp4')

    # assemblage
    nom = f"compil-{'-'.join(map(str, nums))}"
    flt = ''.join(f'[{k}:v][{k}:a]' for k in range(len(morceaux))) + f'concat=n={len(morceaux)}:v=1:a=1[v][a]'
    run(['ffmpeg', '-v', 'error', '-y', *[x for m in morceaux for x in ('-i', str(m))], '-filter_complex', flt,
         '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-crf', '19', '-preset', 'medium', '-pix_fmt', 'yuv420p',
         '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-movflags', '+faststart', str(SORTIES / f'{nom}.mp4')])
    txt = '\n'.join(f"{int(c // 60)}:{int(c % 60):02d} {lab}" for c, lab in chapitres)
    (SORTIES / f'{nom}-chapitres.txt').write_text(f'{titre}\n\n{txt}\n')
    print(f'Terminé : {SORTIES / nom}.mp4 ({duree(SORTIES / (nom + ".mp4")):.0f} s)\n{txt}')


if __name__ == '__main__':
    main()
