#!/usr/bin/env python3
"""Moteur « Où est Jason ? » — 5 lieux par vidéo, façon GeoGuessr sur la carte de Leonida.

Usage :
    python3 moteur/geo.py 1             # (ou python3 moteur/build.py 1 --geo)
    python3 moteur/geo.py 1 --reperes   # repères trouvés dans la voix
    python3 moteur/geo.py 1 --apercu    # planche de 8 images clés
    python3 moteur/geo.py 1 --force     # refait même si sorties/ou-est-jason-01.mp4 existe
    python3 moteur/geo.py 1 --facecam   # écran partagé : youtubeur stickman en bas → ou-est-jason-01-facecam.mp4

Entrées (dans entrees/) : une photo par manche (fichier donné par `photo:` dans lieux.yaml, ou image tirée
d'un extrait avec `video:` + `photo_a:`), et la voix geo-voix-NN.mp3.
Déroulé de chaque manche : photo plein écran qui défile → la petite carte s'agrandit, repères A/B/C →
timer 6 étoiles (6 s) → la carte passe en plein écran : drapeau, pointillés + distances, « Réponse X ! »,
+1 point → manche suivante. Fin : récap des 5 lieux sur la carte, « T'en as eu combien sur 5 ? », S'abonner.
"""
import json, math, sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build as B  # noqa: E402  (fonctions communes : transcription, ffmpeg…)
import sfx as S    # noqa: E402

ROOT, ENTREES, SORTIES, CACHE, MOTEUR = B.ROOT, B.ENTREES, B.SORTIES, B.CACHE, B.MOTEUR
CARTE = ROOT / 'assets' / 'carte-leonida.jpg'
TAILLE_CARTE = [1176, 1469]
KM_PAR_PX = 0.08            # échelle supposée de la carte (Leonida ≈ 100 km de haut)
NOMBRES = {'un': 1, 'une': 1, '1': 1, 'premier': 1, 'deux': 2, '2': 2, 'trois': 3, '3': 3,
           'quatre': 4, '4': 4, 'cinq': 5, '5': 5}
DEFAUTS = {'volume_voix_db': 2, 'volume_bruitages_db': -4, 'question': 'Dans quel coin de Leonida on est ?',
           'facecam': False}   # facecam : écran partagé, le youtubeur stickman en bas


def parole(wav, duree, fps=30):
    """Volume de la voix image par image (0 à 1, lissé) : fait bouger la tête du stickman quand il parle."""
    import numpy as np
    raw = B.run_bytes(['ffmpeg', '-v', 'error', '-i', str(wav), '-ac', '1', '-ar', '6000', '-f', 's16le', '-'])
    x = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768
    n, hop = int(duree * fps), 6000 // fps
    x = np.pad(x, (0, max(0, n * hop - len(x))))[:n * hop].reshape(n, hop)
    rms = np.sqrt((x ** 2).mean(axis=1))
    ref = np.percentile(rms[rms > 1e-4], 95) if (rms > 1e-4).any() else 1.0
    v, out = 0.0, []
    for e in np.clip(rms / ref, 0, 1):
        v = v + (e - v) * (0.6 if e > v else 0.18)  # attaque rapide, retombée douce
        out.append(round(float(v), 3))
    return out


# ---------------------------------------------------------------- repères dans la voix
def reperes(stt, v):
    W = [w for w in stt['words'] if w.get('type') == 'word' and B.norm(w['text'])]
    N = [B.norm(w['text']) for w in W]
    raw = [w['text'].strip(' .,:;!?…') for w in W]
    n = len(v['manches'])
    force = (v.get('ajustements') or {}).get('reperes') or {}

    def find(pred, start=0, stop=None):
        for i in range(start, len(W) if stop is None else stop):
            if pred(i):
                return i
        return None

    L, j = [], 0                                  # « Lieu numéro k »
    for k in range(1, n + 1):
        i = find(lambda i: N[i] == 'lieu' and any(NOMBRES.get(N[x]) == k for x in range(i + 1, min(i + 3, len(N)))), j)
        if i is None:
            raise RuntimeError(f'« Lieu numéro {k} » introuvable dans la voix')
        L.append(i); j = i + 1
    R = {'debut': W[0]['start'], 'fin': W[-1]['end'], 'manches': []}
    for k in range(n):
        a, b = L[k], (L[k + 1] if k + 1 < n else len(W))
        irep = find(lambda i: N[i] == 'reponse', a, b)
        if irep is None:
            raise RuntimeError(f'« Réponse … » de la manche {k + 1} introuvable dans la voix')
        let = {}
        for c in 'ABC':
            ic = find(lambda i: raw[i] == c, a + 1, irep)
            let[c] = W[ic]['start'] if ic is not None else None
        R['manches'].append({'lieu': W[a]['start'], 'lettres': let, 'q_fin': W[irep - 1]['end'],
                             'reponse': W[irep]['start'], 'fin': W[b - 1]['end']})
    # fin : la phrase qui contient « combien » après la dernière réponse
    last = find(lambda i: N[i] == 'reponse', L[-1])
    io = find(lambda i: N[i] == 'combien', last + 1)
    if io is None:
        raise RuntimeError('Phrase de fin « … combien … sur cinq ? » introuvable dans la voix')
    while io > last + 1 and not W[io - 1]['text'].rstrip().endswith(('.', '!', '?', '…')):
        io -= 1
    R['outro'] = W[io]['start']
    R['manches'][-1]['fin'] = W[io - 1]['end']
    iab = find(lambda i: N[i].startswith('abonne'), io)
    R['abonne'] = W[iab]['start'] if iab is not None else W[-1]['start']
    for k, x in force.items():                    # ex. {outro: 61.2, reponse_3: 40.1, lieu_2: 15.0}
        if '_' in k and k.rsplit('_', 1)[1].isdigit():
            nom, m = k.rsplit('_', 1)
            R['manches'][int(m) - 1][nom] = float(x)
        else:
            R[k] = float(x)
    return R


# ---------------------------------------------------------------- minutage
def minutage(R):
    """Place les morceaux de voix et calcule les moments clés (secondes de la vidéo finale).
    La voix est coupée avant chaque « Lieu numéro k » et chaque « Réponse » pour laisser la place au timer."""
    off = 0.45 - R['debut']                        # la voix démarre à 0,45 s (photo et titre dès l'image 0)
    morceaux, debut_morceau = [], 0.0
    M = []

    def coupe(t_voix, nouvel_off):
        nonlocal off, debut_morceau
        morceaux.append((debut_morceau, t_voix, off))
        debut_morceau, off = t_voix, max(off, nouvel_off)

    fin_prec = None
    for k, m in enumerate(R['manches']):
        if k:                                      # laisse le temps à la révélation précédente
            coupe(m['lieu'] - 0.12, fin_prec + 0.55 - m['lieu'])
        start = 0.0 if k == 0 else m['lieu'] + off - 0.55
        lieu = m['lieu'] + off
        lets = [m['lettres'][c] for c in 'ABC']
        if all(x is not None for x in lets):
            pins = [x + off - 0.05 for x in lets]
            ouvre = min(pins) - 0.55
        else:                                       # les lettres ne sont pas lues : les repères tombent seuls
            ouvre = max(lieu + 1.1, start + 1.6)
            pins = [ouvre + 0.55 + 0.35 * i for i in range(3)]
        ouvre = max(ouvre, start + 0.9)
        pins = [max(p, ouvre + 0.45 + 0.3 * i) for i, p in enumerate(pins)]
        t0 = max(m['q_fin'] + off, pins[-1] + 0.45) + 0.2
        etoiles = [t0 + 1.0 + i for i in range(6)]
        fin_timer = etoiles[-1] + 0.1
        reveal = fin_timer + 0.3
        coupe(m['reponse'] - 0.08, reveal + 0.85 - m['reponse'])
        fin = max(m['fin'] + off + 0.45, reveal + 4.3)
        M.append({'start': start, 'lieu': lieu, 'ouvre': ouvre, 'pins': pins, 'timer': t0, 'etoiles': etoiles,
                  'fin_timer': fin_timer, 'reveal': reveal, 'fin': fin})
        fin_prec = fin
    coupe(R['outro'] - 0.12, fin_prec + 0.35 - R['outro'])
    morceaux.append((debut_morceau, R['fin'] + 0.5, off))
    T = {'manches': M, 'outro': R['outro'] + off - 0.3, 'abonne': R['abonne'] + off}
    T['bouton'] = max(T['outro'] + 2.2, T['abonne'] - 1.4)
    T['click'] = max(T['abonne'], T['bouton'] + 0.9)
    duree = max(R['fin'] + off, T['click']) + 1.6
    return T, morceaux, duree


def evenements(T):
    E = [(0.02, S.bubble(0.35)), (0.15, S.soft_swish(0.14))]
    for k, m in enumerate(T['manches']):
        if k:
            E += [(m['start'] - 0.05, S.whoosh(0.6, 0.45)), (m['start'] + 0.25, S.pop(1000, 400, 0.07, 0.3))]
        E += [(m['ouvre'], S.whoosh(0.45, 0.35)), (m['ouvre'] + 0.2, S.soft_swish(0.14))]
        E += [(p, S.bubble(0.5)) for p in m['pins']]
        E += [(m['timer'], S.pop(900, 300, 0.09, 0.4))]
        E += [(s, S.tick(i % 2 == 0, 1.3)) for i, s in enumerate(m['etoiles'])]
        E += [(s + 0.01, S.pop(1500 + 150 * i, 700, 0.05, 0.3)) for i, s in enumerate(m['etoiles'])]
        r = m['reveal']
        E += [(m['etoiles'][-1], S.riser(0.3, 0.22)), (r, S.whoosh(0.7, 0.45)),
              (r + 0.85, S.pop(900, 250, 0.1, 0.45)), (r + 0.9, S.chime([523.3, 659.3, 784.0, 1046.5], 0.08, 0.4)),
              (r + 1.35, S.soft_swish(0.14)), (r + 1.55, S.pop(1200, 600, 0.06, 0.25)), (r + 1.7, S.pop(1300, 650, 0.06, 0.25)),
              (r + 1.95, S.bubble(0.45)), (r + 2.4, S.sparkle(0.25))]
    o = T['outro']
    E += [(o, S.whoosh(0.7, 0.45)), *[(o + 0.6 + 0.3 * i, S.bubble(0.45)) for i in range(len(T['manches']))],
          (T['bouton'], S.whoosh(0.6, 0.4)), (T['bouton'] + 0.4, S.bubble(0.45)),
          (T['click'], S.click(0.8)), (T['click'] + 0.1, S.chime([784.0, 1174.7], 0.06, 0.3, 0.4))]
    return E


# ---------------------------------------------------------------- photos
def photo(man, k, work):
    """Image de la manche k (1280 px de haut max, 16:9 conseillé), mini-carte du jeu floutée (masques)."""
    out = work / f'photo-{k}.jpg'
    if man.get('photo'):
        src = ['-i', str(ENTREES / man['photo'])]
    else:
        src = ['-ss', str(man.get('photo_a', 1.0)), '-i', str(ENTREES / man['video'])]
    vf = 'scale=-2:1080'
    for x0, y0, x1, y1 in man.get('masques') or []:
        vf += (f",split=2[m][b];[b]crop=iw*{x1 - x0:.4f}:ih*{y1 - y0:.4f}:iw*{x0:.4f}:ih*{y0:.4f},boxblur=30:5[bb];"
               f"[m][bb]overlay=W*{x0:.4f}:H*{y0:.4f}")
    B.run(['ffmpeg', '-v', 'error', '-y', *src, '-frames:v', '1', '-vf', vf, '-q:v', '2', str(out)])
    return out


def pin_de(rep, endroits):
    if isinstance(rep, dict):
        return rep['nom'], rep.get('pin') or endroits[rep['nom']]
    if rep not in endroits:
        raise KeyError(f'« {rep} » absent de `endroits` dans lieux.yaml : ajouter sa position sur la carte')
    return rep, endroits[rep]


# ---------------------------------------------------------------- une vidéo
def construire(v, reg, endroits, force=False, apercu=False, seulement_reperes=False):
    num = int(v['numero'])
    reg = {**DEFAUTS, **reg, **{k: v[k] for k in DEFAUTS if k in v}}
    if v.get('_facecam'):
        reg['facecam'] = True
    out = SORTIES / f"ou-est-jason-{num:02d}{'-facecam' if v.get('_facecam') else ''}.mp4"
    if out.exists() and not (force or apercu or seulement_reperes):
        print(f'#{num:02d} déjà montée ({out.name}), je saute. (--force pour refaire)')
        return None
    work = CACHE / f"geo-{num:02d}{'-facecam' if v.get('_facecam') else ''}"
    work.mkdir(parents=True, exist_ok=True)
    voix = B.trouve_fichier(num, ['geo-voix'], {'.mp3', '.wav', '.m4a'}, v.get('voix'))
    base = CACHE / f'geo-{num:02d}'                # la transcription est partagée entre variantes
    base.mkdir(parents=True, exist_ok=True)
    stt = B.transcrire(voix, base)
    R = reperes(stt, v)
    if seulement_reperes:
        print(json.dumps(R, ensure_ascii=False, indent=1, default=lambda x: round(x, 2)))
        return None
    T, morceaux, duree = minutage(R)

    manches = []
    for k, man in enumerate(v['manches'], 1):
        img = photo(man, k, work)
        reps = [pin_de(man['reponses'][c], endroits) for c in 'ABC']
        bonne = 'ABC'.index(str(man['bonne_reponse']).strip().upper())
        drapeau = man.get('pin') or reps[bonne][1]
        dist = [round(math.dist(p, drapeau) * KM_PAR_PX) for _, p in reps]
        choix = man.get('choix_youtubeur')
        manches.append({'choix': 'ABC'.index(str(choix).strip().upper()) if choix else None, 'photo': f'file://{img}', 'noms': [n for n, _ in reps], 'pins': [p for _, p in reps],
                        'bonne': bonne, 'drapeau': drapeau, 'lieu': man.get('lieu', ''), 'km': dist,
                        'pan': man.get('pan', [0.3, 0.6]), 'question': man.get('question', reg['question'])})
    conf = {'template': 'geo.html', 'T': T, 'duree': duree, 'num': num, 'manches': manches,
            'carte': f'file://{CARTE}', 'taille': TAILLE_CARTE, 'logo': f"file://{ROOT / 'assets' / 'logo.png'}",
            'precharger': [m['photo'] for m in manches], 'facecam': bool(reg['facecam'])}
    a = lambda n: str(work / n)
    flt, labels = [], []
    for i, (d, f, o) in enumerate(morceaux):      # morceaux de voix placés (le timer s'insère entre eux)
        ms = int(max(0.0, d + o) * 1000)
        flt.append(f"[0:a]atrim={max(0, d):.3f}:{f:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.03,"
                   f"afade=t=out:st={max(0, f - max(0, d) - 0.04):.3f}:d=0.04,adelay={ms}|{ms}[v{i}];")
        labels.append(f'[v{i}]')
    B.run(['ffmpeg', '-v', 'error', '-y', '-i', str(voix), '-filter_complex',
           ''.join(flt) + ''.join(labels) + f"amix=inputs={len(labels)}:normalize=0,aformat=channel_layouts=stereo,"
           f"aresample=48000,apad,atrim=0:{duree:.3f}[v]", '-map', '[v]', a('voix_placee.wav')])
    if conf['facecam']:
        conf['parole'] = parole(work / 'voix_placee.wav', duree)
    (work / 'config.json').write_text(json.dumps(conf, ensure_ascii=False))

    if apercu:
        m1, m2 = T['manches'][0], T['manches'][min(1, len(T['manches']) - 1)]
        clefs = [1.0, m1['pins'][-1] + 0.6, m1['etoiles'][2] + 0.1, m1['reveal'] + 0.6, m1['reveal'] + 2.8,
                 m2['start'] + 0.9, T['outro'] + 2.0, T['click'] + 0.5]
        B.run(['node', str(MOTEUR / 'render.js'), str(work), '--apercu', ','.join(f'{x:.2f}' for x in clefs)])
        planche = SORTIES / 'apercus' / f"apercu-geo-{num:02d}{'-facecam' if v.get('_facecam') else ''}.png"
        planche.parent.mkdir(parents=True, exist_ok=True)
        B.run(['ffmpeg', '-v', 'error', '-y', '-i', str(work / 'apercu_%04d.png'),
               '-vf', 'scale=360:640,tile=4x2:padding=8:color=0x14121e', '-frames:v', '1', str(planche)])
        print(f'#{num:02d} aperçu : {planche}')
        return planche

    S.mix(evenements(T), duree, a('bruitages.wav'))
    print(f"#{num:02d} rendu de l'animation ({duree:.1f} s)…")
    B.run(['node', str(MOTEUR / 'render.js'), str(work)])
    SORTIES.mkdir(exist_ok=True)
    B.run(['ffmpeg', '-v', 'error', '-y', '-i', a('video_muette.mp4'), '-i', a('voix_placee.wav'), '-i', a('bruitages.wav'),
           '-filter_complex', f"[1:a]volume={reg['volume_voix_db']}dB[vo];[2:a]volume={reg['volume_bruitages_db']}dB[fx];"
           "[vo][fx]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]",
           '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', str(out)])
    print(f'#{num:02d} terminé : {out}')
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args:
        print(__doc__); sys.exit(1)
    data = yaml.safe_load((ROOT / 'lieux.yaml').read_text())
    reg, endroits = data.get('reglages') or {}, data.get('endroits') or {}
    par_num = {int(v['numero']): v for v in data['videos']}
    for n in B.parse_nums(args[0]):
        if n not in par_num:
            print(f'#{n:02d} absente de lieux.yaml, je saute.'); continue
        construire({**par_num[n], '_facecam': '--facecam' in sys.argv}, reg, endroits, force='--force' in sys.argv, apercu='--apercu' in sys.argv,
                   seulement_reperes='--reperes' in sys.argv)


if __name__ == '__main__':
    main()
