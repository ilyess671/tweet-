#!/usr/bin/env python3
"""Série « IMAGINE » (prototype) : python3 moteur/imagine.py imagine-01

Lit le bloc `imagines:` de situations.yaml (nom, clip, voix, temps), repère les « imagine » dans la voix,
monte le gameplay en 3 temps (beats), fait claquer IMAGINE en haut à chaque fois, compteur ×1/×2/×3,
bruitages (boum à chaque IMAGINE, gros boum à la chute) → sorties/<nom>.mp4
"""
import json, shutil, subprocess, sys
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'moteur'))
import sfx as S  # noqa: E402
from build import run, duree, transcrire, norm, ENTREES, SORTIES, CACHE  # noqa: E402

FPS = 30


def compacter(words, garde_max=0.45, garde=0.3):
    """Blancs > garde_max ramenés à `garde` : renvoie les morceaux gardés [(a, b)] et une fonction de conversion des temps."""
    toks = [w for w in words if w.get('type') != 'spacing']
    cuts = []
    for p, q in zip(toks, toks[1:]):
        if q['start'] - p['end'] > garde_max:
            cuts.append((p['end'] + garde / 2, q['start'] - garde / 2))
    def remap(t):
        return t - sum(max(0.0, min(b, t) - a) for a, b in cuts)
    keep, prev = [], 0.0
    for a, b in cuts:
        keep.append((prev, a)); prev = b
    keep.append((prev, None))
    return keep, remap


def main():
    nom = sys.argv[1]
    data = yaml.safe_load((ROOT / 'situations.yaml').read_text())
    v = next(x for x in data['imagines'] if x['nom'] == nom)
    vertical = bool(v.get('vertical'))                       # gameplay plein écran 9:16, sans textes
    work = CACHE / nom
    work.mkdir(parents=True, exist_ok=True)
    clip, voix = ENTREES / v['clip'], ENTREES / v['voix']
    stt = transcrire(voix, work)
    W = [w for w in stt['words'] if w.get('type') == 'word' and norm(w['text'])]
    keep, rm = compacter(stt['words'])
    O = 0.15                                                 # la voix démarre à 0,15 s

    # voix compactée
    flt = ''.join(f"[0:a]atrim={a:.3f}{f':{b:.3f}' if b else ''},asetpts=PTS-STARTPTS[p{i}];" for i, (a, b) in enumerate(keep))
    run(['ffmpeg', '-v', 'error', '-y', '-i', str(voix), '-filter_complex',
         flt + ''.join(f'[p{i}]' for i in range(len(keep))) + f"concat=n={len(keep)}:v=0:a=1,adelay={int(O*1000)}|{int(O*1000)},aformat=channel_layouts=stereo,aresample=48000[a]",
         '-map', '[a]', str(work / 'voix.wav')])
    fin_voix = rm(W[-1]['end']) + O

    # repères : chaque « imagine », début des 3 temps, la chute
    mots, beats = [], []
    N = [norm(w['text']) for w in W]
    idx_beats = []
    for i, w in enumerate(W):
        if i == 0 or (N[i] == 'et' and i + 1 < len(W) and N[i + 1] == 'maintenant'):
            beats.append(rm(w['start']) + O - (0.15 if i == 0 else 0.05)); idx_beats.append(i)
    i3 = idx_beats[2] if len(idx_beats) > 2 else 10 ** 9
    premier3 = True
    for i, w in enumerate(W):
        if N[i] == 'imagine':
            juste = i + 1 < len(W) and N[i + 1] == 'juste'
            fort = i > i3 and premier3                     # le « ET MAINTENANT IMAGINE JUSTE » crié
            if i > i3: premier3 = False
            mots.append([rm(w['start']) + O, 'IMAGINE', 'JUSTE' if juste else '', 'rouge' if fort else ''])
    beats = beats[:3]
    ichute = next(i for i in range(len(W) - 1, -1, -1) if N[i] == 'quel')
    t_chute = rm(W[ichute]['start']) + O
    mots.append([t_chute, v.get('chute', 'QUEL FILS DE PUTE'), '', 'chute'])
    duree_tot = fin_voix + 0.9

    # images : chaque temps (beat) a sa liste de segments [début, fin, vitesse, (zoom)] ou ['tenir', t]
    fr = work / 'f'; shutil.rmtree(fr, ignore_errors=True); fr.mkdir()
    n = 0
    bornes = beats + [duree_tot]
    zooms = []
    for k, segs in enumerate(v['temps']):
        t0, t1 = (0.0 if k == 0 else bornes[k]), bornes[k + 1]
        dispo = t1 - t0
        fixes = sum((b - a) / sp for a, b, sp, *_ in [s for s in segs if s[0] != 'tenir'])
        for s in segs:
            tmp = work / 'tmp'; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
            if s[0] == 'tenir':                      # image fixe (zoom lent), remplit le temps restant
                d = max(0.3, dispo - fixes)
                vf = (['-vf', f"crop=ih*9/16:ih:iw*{v.get('centre_x', 0.5)}-ih*9/32:0,scale=1080:1920:flags=lanczos"] if vertical else [])
                run(['ffmpeg', '-v', 'error', '-y', '-ss', str(s[1]), '-i', str(clip), '-frames:v', '1', *vf, '-q:v', '2', str(tmp / 'x.jpg')])
                for _ in range(int(round(d * FPS))):
                    n += 1; shutil.copy(tmp / 'x.jpg', fr / f'{n:04d}.jpg')
                zooms.append([n / FPS - d, n / FPS, 1.0, 1.12])
            else:
                a, b, sp = s[:3]; cr = s[3] if len(s) > 3 else None
                if vertical:                         # 9:16 plein écran : bande verticale centrée sur la zone (ou l'image)
                    x, y, w, h = cr or [0, 0, 1, 1]
                    cx = v.get('centre_x', 0.5) if not cr else x + w / 2
                    z = (f"crop=ih*{h}*9/16:ih*{h}:max(0\\,min(iw-ih*{h}*9/16\\,iw*{cx}-ih*{h}*9/32)):ih*{y},"
                         f"scale=1080:1920:flags=lanczos,")
                else:
                    z = (f"crop=iw*{cr[2]}:ih*{cr[3]}:iw*{cr[0]}:ih*{cr[1]}," if cr else '') + 'scale=1280:-2,'
                run(['ffmpeg', '-v', 'error', '-y', '-ss', str(a), '-t', str(b - a), '-i', str(clip),
                     '-vf', f'setpts=PTS/{sp},fps={FPS},{z.rstrip(",")}', '-q:v', '2', str(tmp / '%04d.jpg')])
                for f in sorted(tmp.glob('*.jpg')):
                    n += 1; f.rename(fr / f'{n:04d}.jpg')
        while n < int(round(t1 * FPS)):              # complète le temps avec la dernière image
            shutil.copy(fr / f'{n:04d}.jpg', fr / f'{n + 1:04d}.jpg'); n += 1
        if n > int(round(t1 * FPS)):                 # ou coupe ce qui dépasse
            for x in range(int(round(t1 * FPS)) + 1, n + 1):
                (fr / f'{x:04d}.jpg').unlink()
            n = int(round(t1 * FPS))

    conf = {'mots': mots, 'beats': beats, 'zoom': zooms, 'chocs': [beats[2] if len(beats) > 2 else t_chute, t_chute],
            'n': n, 'duree': duree_tot, 'plein': vertical}
    (work / 'config.json').write_text(json.dumps(conf, ensure_ascii=False))

    # bruitages
    ev = [(m[0], S.vine_boom(1.0 if m[3] in ('rouge', 'chute') else 0.45)) for m in mots]
    ev += [(b - 0.25, S.whoosh(0.5, 0.45)) for b in beats[1:]]
    if len(beats) > 2:
        ev.append((beats[2] - 0.6, S.riser(0.55, 0.25)))
    S.piste(ev, duree_tot, str(work / 'sfx.wav'))

    # rendu image par image
    js = work / 'render.js'
    js.write_text("""const { chromium } = require('playwright'); const { spawn } = require('child_process');
(async()=>{const W=process.argv[2];const C=require(W+'/config.json');const b=await chromium.launch();
const p=await b.newPage({viewport:{width:1080,height:1920}});await p.addInitScript(c=>{window.CONFIG=c},C);
await p.goto('file://"""+str(MOTEUR_HTML := ROOT / 'moteur' / 'imagine.html')+"""');await p.evaluate(()=>document.fonts.ready);await p.waitForTimeout(400);
const ff=spawn('ffmpeg',['-y','-loglevel','error','-f','image2pipe','-framerate','30','-i','-','-c:v','libx264','-pix_fmt','yuv420p','-crf','19',W+'/muette.mp4']);
for(let i=0;i<Math.round(C.duree*30);i++){const t=i/30;const k=Math.min(C.n,Math.max(1,i+1));const s='file://'+W+'/f/'+String(k).padStart(4,'0')+'.jpg';
 await p.evaluate(async([t,s])=>{for(const id of ['fg','bg']){const im=document.getElementById(id);if(im.getAttribute('src')!==s){im.src=s;await im.decode();}}window.render(t);},[t,s]);
 const buf=await p.screenshot({type:'jpeg',quality:92});if(!ff.stdin.write(buf))await new Promise(r=>ff.stdin.once('drain',r));}
ff.stdin.end();await new Promise(r=>ff.on('close',r));await b.close();})();""")
    run(['node', str(js), str(work)])
    SORTIES.mkdir(exist_ok=True)
    out = SORTIES / f'{nom}.mp4'
    run(['ffmpeg', '-v', 'error', '-y', '-i', str(work / 'muette.mp4'), '-i', str(work / 'voix.wav'), '-i', str(work / 'sfx.wav'),
         '-filter_complex', '[1:a]volume=2dB[v];[2:a]volume=-3dB[s];[v][s]amix=inputs=2:duration=longest:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]',
         '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', str(out)])
    print(f'Terminé : {out} ({duree(out):.1f} s) — temps : {[round(b, 2) for b in beats]}, chute : {t_chute:.2f}')


if __name__ == '__main__':
    main()
