#!/usr/bin/env python3
"""Vidéo « labyrinthe » : jeu de poursuite en 2D avec les têtes des personnages.

Usage :
  python3 moteur/labyrinthe/build.py NN            → sorties/labyrinthe-NN.mp4
  python3 moteur/labyrinthe/build.py NN --apercu   → sorties/apercus/labyrinthe-NN.png (8 images clés)
  python3 moteur/labyrinthe/build.py NN --regler   → cherche une poursuite spectaculaire (à recopier dans le bloc)
  Pas de musique (l'utilisateur ajoute la sienne à la publication) ; --musique : petite boucle chiptune.
Voix (facultative) : `voix: voix-labyrinthe-NN.mp3` dans le bloc (fichier dans entrees/), jouée dès le début
par-dessus le jeu (qui démarre tout de suite), la musique est baissée dessous.  --force : refait la vidéo même si elle existe.
Niveaux : labyrinthes.yaml. Tous les sons sont synthétisés (libres de droits).
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np, yaml

ICI = Path(__file__).resolve().parent
ROOT = ICI.parent.parent
sys.path.insert(0, str(ICI.parent))
import sfx  # noqa: E402
from sfx import SR, t_, env, lowpass  # noqa: E402

PENTA = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1174.7, 1318.5, 1568.0, 1760.0]


def pluck(f, d=0.09, vol=0.22):
    t = t_(d)
    s = np.sign(np.sin(2 * np.pi * f * t)) * 0.35 + np.sin(2 * np.pi * f * t) * 0.65
    return vol * lowpass(s, 5000) * env(len(t), 0.001, 0.035)


def bloop(f0=300, f1=1600, d=0.35, vol=0.4):
    t = t_(d); f = f0 * (f1 / f0) ** (t / d)
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR))
    return vol * lowpass(s, 4000) * env(len(t), 0.002, 0.2)


def cadenas(vol=0.8):
    out = np.zeros(int(0.5 * SR))
    for k, dl in enumerate((0, 0.09)):
        c = sfx.click(0.9); st = int(dl * SR); out[st:st + len(c)] += c
    m = sfx.chime([1760, 2637], step=0.03, vol=0.4, decay=0.12)
    out[int(0.1 * SR):int(0.1 * SR) + len(m)] += m[:len(out) - int(0.1 * SR)]
    return vol * out


def musique(duree, t0, t1, tpeur, dpeur, bpm=138, tcle=None, bpm2=162):
    """Petite boucle chiptune originale (basse + arpèges), jouée pendant la partie."""
    n = int(duree * SR); out = np.zeros(n)
    noire = 60 / bpm; croche = noire / 2
    accords = [(220.0, [440, 523.25, 659.25]), (174.61, [349.23, 440, 523.25]),
               (261.63, [392, 523.25, 659.25]), (196.0, [392, 493.88, 587.33])]
    t = t0; i = 0
    while t < t1:
        mesure = int(i // 8) % 4; b, arp = accords[mesure]
        peur = tpeur is not None and tpeur <= t < tpeur + dpeur
        st = int(t * SR)
        # basse (noires pointées en croches alternées)
        if i % 2 == 0:
            bt = t_(croche * 0.9); fb = b / 2
            bass = np.sign(np.sin(2 * np.pi * fb * bt)) * env(len(bt), 0.002, 0.12)
            out[st:st + len(bt)] += 0.10 * lowpass(bass, 900)[:n - st]
        # arpège
        f = arp[i % 3] * (2 if i % 8 >= 6 else 1) * (1.0595 ** 3 if peur else 1)
        at = t_(croche * 0.8)
        a = (np.sign(np.sin(2 * np.pi * f * at)) * .5 + np.sin(2 * np.pi * f * at) * .5) * env(len(at), 0.002, 0.07)
        out[st:st + len(at)] += 0.045 * a[:n - st]
        # charleston
        if i % 2 == 1:
            hh = sfx.highpass(sfx.rng.standard_normal(int(0.03 * SR)), 6000) * env(int(0.03 * SR), 0.0005, 0.008)
            out[st:st + len(hh)] += 0.05 * hh[:n - st]
        vite = tcle is not None and t >= tcle
        t += croche * (bpm / bpm2 if vite else 1) * (0.85 if peur else 1); i += 1
    fade = np.ones(n); k = int(0.3 * SR); e = int(t1 * SR)
    fade[e:] = 0; fade[max(0, e - k):e] *= np.linspace(1, 0, min(k, e))
    return out * fade


def bande_son(info, sortie_wav, avec_musique=False, voix=None):
    T, ev = info['T'], info['events']
    tD = info['tDepart']; duree = T['duree']
    E = []; k = 0
    E.append((0.0, sfx.vine_boom(0.5)))                                  # coup d'entrée dès la 1re image
    tc = T.get('compte', tD - 2.1)
    E.append((max(0.2, tc - 0.9), sfx.whoosh(0.7, 0.45)))               # la caméra recule
    for i in range(3):                                                   # 3, 2, 1…
        E.append((tc + i * 0.7, pluck(659.25, 0.22, 0.55)))
    E.append((tD, pluck(1318.5, 0.35, 0.6)))                             # … partez !
    E.append((tD, sfx.chime([1046.5, 1318.5, 1568], step=0.05, vol=0.35, decay=0.25)))
    for e in info.get('effets', []):
        if e['type'] == 'arret':                                       # arrêt sur image : impact
            E.append((e['t'], sfx.clac(0.8)))
    tsuper = None
    for e in ev:
        t = e['t']
        if e['type'] == 'pastille':                                      # notes des pastilles : retirées (son « pixel » de fond)
            if not info.get('notes_pastilles'): continue
            E.append((t, pluck(PENTA[k % len(PENTA)] if (k // len(PENTA)) % 2 == 0 else PENTA[-1 - k % len(PENTA)]))); k += 1
        elif e['type'] == 'super':
            tsuper = t
            E.append((t, sfx.chime([523.25, 659.25, 783.99, 1046.5, 1318.5], step=0.05, vol=0.45, decay=0.3)))
            E.append((t, sfx.riser(0.4, 0.3)))
        elif e['type'] == 'cadenas':                                     # un cadenas saute
            E.append((t, cadenas())); E.append((t + 0.12, sfx.chime([783.99, 1046.5, 1318.5, 1568], step=0.06, vol=0.45, decay=0.35)))
            E.append((t + 0.1, sfx.sparkle(0.3)))
        elif e['type'] == 'cle':
            E.append((t, sfx.chime([1318.5, 1760, 2093], step=0.06, vol=0.45, decay=0.4))); E.append((t + 0.05, sfx.sparkle(0.3)))
        elif e['type'] == 'demitour':                                    # dérapage
            E.append((t, sfx.whoosh(0.22, 0.22)))
        elif e['type'] == 'frole':
            E.append((t - 0.12, sfx.whoosh(0.4, 0.55)))
        elif e['type'] == 'mange':
            E.append((t, bloop())); E.append((t + 0.15, sfx.chime([1568, 2093], step=0.05, vol=0.3, decay=0.2)))
    E.append((T['ouvre'], cadenas()))
    E.append((T['zoom'], sfx.whoosh(0.6, 0.35)))
    E.append((T['barreaux'], sfx.riser(0.45, 0.35))); E.append((T['barreaux'] + 0.1, sfx.whoosh(0.5, 0.5)))
    E.append((T['coeur'] - 0.1, sfx.chime([523.25, 659.25, 783.99, 1046.5, 783.99, 1046.5, 1318.5], step=0.09, vol=0.5, decay=0.5)))
    E.append((T['coeur'], sfx.sparkle(0.35)))
    tmp = Path(str(sortie_wav) + '.bruitages.wav')
    sfx.mix(E, duree, str(tmp))
    entrees, pistes, tm = ['-i', str(tmp)], ['[0:a]anull'], None
    if avec_musique:
        tcle = next((e['t'] for e in ev if e['type'] == 'cle'), None)
        m = musique(duree, 0, duree, tsuper, info.get('duree_peur', 6), tcle=tcle)
        m = m / (np.abs(m).max() + 1e-9) * 0.9
        tt = np.arange(len(m)) / SR
        m *= np.clip((duree - tt) / 1.2, 0, 1)                          # fondu de fin
        if voix:                                                        # musique baissée sous la voix
            v0, v1 = voix['debut'], voix['debut'] + voix['duree']
            m *= 1 - 0.6 * np.clip(np.minimum(tt - (v0 - 0.15), (v1 + 0.3) - tt) / 0.2, 0, 1)
        tm = Path(str(sortie_wav) + '.musique.wav')
        import wave
        with wave.open(str(tm), 'wb') as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((np.stack([m, m], 1) * 32767).astype('<i2').tobytes())
        entrees += ['-i', str(tm)]; pistes.append(f'[{len(pistes)}:a]volume=-11dB')
    if voix:
        ms = int(voix['debut'] * 1000)
        entrees += ['-i', str(voix['fichier'])]
        pistes.append(f'[{len(pistes)}:a]aresample={SR},adelay={ms}|{ms},volume={voix.get("volume_db", 2)}dB')
    noms = [f'[p{i}]' for i in range(len(pistes))]
    filtre = ';'.join(f'{p}{n}' for p, n in zip(pistes, noms)) + ';' + ''.join(noms) + \
        f'amix=inputs={len(pistes)}:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11'
    subprocess.run(['ffmpeg', '-y', '-v', 'error', *entrees, '-filter_complex', filtre, '-ar', str(SR), str(sortie_wav)], check=True)
    tmp.unlink()
    if tm: tm.unlink()


def main():
    nums = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not nums:
        print(__doc__); sys.exit(1)
    data = yaml.safe_load((ROOT / 'labyrinthes.yaml').read_text())
    niv = next((n for n in data['niveaux'] if n['numero'] == int(nums[0])), None)
    if not niv:
        sys.exit(f'niveau {nums[0]} absent de labyrinthes.yaml')
    NN = f"{int(nums[0]):02d}"
    work = ROOT / '.cache' / f'labyrinthe-{NN}'; work.mkdir(parents=True, exist_ok=True)
    if '--regler' in sys.argv:
        (work / 'niveau.json').write_text(json.dumps(niv))
        subprocess.run(['node', str(ICI / 'regler.js'), str(work / 'niveau.json'), '4000'], check=True); return
    voix = None
    if niv.get('voix'):
        f = ROOT / 'entrees' / niv['voix']
        if not f.exists():
            sys.exit(f'voix introuvable : {f}')
        d = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(f)],
                                 capture_output=True, text=True, check=True).stdout)
        voix = {'fichier': f, 'debut': niv.get('voix_debut', 0.15), 'duree': d, 'volume_db': niv.get('volume_voix_db', 2)}
    A = ROOT / 'assets'
    conf = {'niveau': niv, 'logo': (A / 'logo.png').as_uri(),
            'images': {k: (A / 'labyrinthe' / f'{niv.get(k, k)}.png').as_uri() for k in ('heros', 'poursuivante', 'prisonniere')}}
    (work / 'config.json').write_text(json.dumps(conf, ensure_ascii=False))
    out = ROOT / 'sorties' / f'labyrinthe-{NN}.mp4'
    if '--apercu' in sys.argv:
        subprocess.run(['node', str(ICI / 'rendu.js'), str(work), '--infos'], check=True)
        info = json.loads((work / 'jeu.json').read_text()); T = info['T']
        ev = {e['type']: e['t'] for e in reversed(info['events'])}
        times = [0.5, info['tDepart'] - 0.3, (info['tDepart'] + ev.get('cle', 8)) / 2, ev.get('cle', 8) + 0.3,
                 ev.get('mange', ev.get('super', 10)) + 0.1, T['ouvre'] + 0.9, T['coeur'] + 0.6, T['duree'] - 0.1]
        subprocess.run(['node', str(ICI / 'rendu.js'), str(work), '--apercu', ','.join(f'{x:.2f}' for x in times)], check=True)
        from PIL import Image
        ims = [Image.open(work / f'apercu_{i:04d}.png').resize((540, 960)) for i in range(len(times))]
        planche = Image.new('RGB', (2160, 1920))
        for i, im in enumerate(ims): planche.paste(im, ((i % 4) * 540, (i // 4) * 960))
        (ROOT / 'sorties' / 'apercus').mkdir(parents=True, exist_ok=True)
        p = ROOT / 'sorties' / 'apercus' / f'labyrinthe-{NN}.png'; planche.save(p); print('aperçu :', p); return
    if out.exists() and '--force' not in sys.argv:
        print(f'{out} existe déjà (--force pour refaire)'); return
    print('rendu des images…')
    subprocess.run(['node', str(ICI / 'rendu.js'), str(work)], check=True)
    info = json.loads((work / 'jeu.json').read_text())
    info['duree_peur'] = (niv.get('poursuite') or {}).get('duree_peur', 6)
    print('sons…')
    bande_son(info, work / 'son.wav', avec_musique='--musique' in sys.argv, voix=voix)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', str(work / 'video_muette.mp4'), '-i', str(work / 'son.wav'),
                    '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', str(out)], check=True)
    print('→', out)


if __name__ == '__main__':
    main()
