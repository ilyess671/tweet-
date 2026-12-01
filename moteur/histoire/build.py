"""Vidéo « histoire d'horreur » en écran partagé (TikTok 9:16).

Haut : le narrateur stickman (image fournie) qui cligne des yeux, regarde, réagit à la voix.
Bas  : des scènes de stickmen en ombre dessinées par programme (moteur/histoire/scenes.html).

Usage : python3 moteur/histoire/build.py <dossier>   (ex. entrees/horreur)
  le dossier contient voix.mp3 et stickman.jpg ; sortie : sorties/<nom>.mp4
  --apercu t1,t2,...  : seulement des images PNG à ces temps (secondes)
"""
import json, re, subprocess, sys, unicodedata, wave
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as nd, signal

ICI = Path(__file__).resolve().parent
RACINE = ICI.parent.parent
SR = 48000
rng = np.random.default_rng(3)


# ---------------------------------------------------------------- transcription
def transcrire(dossier):
    cache = dossier / 'stt.json'
    if not cache.exists():
        code = subprocess.run(['curl', '-s', '-o', str(cache), '-w', '%{http_code}',
                               'https://api.elevenlabs.io/v1/speech-to-text', '-H', 'xi-api-key: proxy-injected',
                               '-F', 'model_id=scribe_v1', '-F', 'language_code=fra', '-F', 'timestamps_granularity=word',
                               '-F', f'file=@{dossier / "voix.mp3"}'], capture_output=True, text=True).stdout
        if code.strip() != '200':
            cache.unlink(missing_ok=True); raise RuntimeError(f'Transcription refusée (HTTP {code})')
    return json.loads(cache.read_text())


def norm(s):
    s = s.lower().replace('œ', 'oe').replace('æ', 'ae')
    s = unicodedata.normalize('NFKD', s)
    s = ''.join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[’'\-]", ' ', s)
    return re.sub(r'[^a-z0-9 ]', '', s).split()


# Repères : (clé, phrase cherchée, index du mot dont on prend le début). Cherchés dans l'ordre.
REPERES = [
    ('objets', 'il y a des objets'), ('rallumer', 'rallumer'), ('raconter', 'ce soir je vais'),
    ('babyphone1', 'un babyphone'), ('installez', 'installez vous'), ('eteignez', 'eteignez la lumiere'),
    ('lumiere', 'lumiere'), ('osez', 'si vous l osez'), ('lea30', 'lea a'), ('emmenager', 'elle vient'),
    ('depart', 'un nouveau depart'), ('croyait', 'enfin c est'), ('cartons', 'ce soir la'),
    ('placards', 'elle vide les placards'), ('aufond', 'tout au fond'), ('recepteur1', 'un vieux recepteur'),
    ('poussiere', 'couvert de poussiere'), ('sourit', 'elle sourit'), ('locataires', 'les anciens locataires'),
    ('curiosite', 'par curiosite'), ('allume', 'elle l allume'), ('gresillements', 'des gresillements'),
    ('pose', 'elle le pose'), ('pensepas', 'elle n y pense'), ('naurait', 'elle n aurait pas'),
    ('nuit', 'cette nuit la'), ('h317', 'precises'), ('reveille', 'lea se reveille'),
    ('gresille', 'le babyphone gresille'), ('unevoix', 'et puis une voix'), ('homme', 'une voix d homme'),
    ('douce', 'douce'), ('fredonne', 'elle fredonne'), ('murmure', 'elle murmure'), ('chut', 'chut'),
    ('redresse', 'lea se redresse'), ('assoit', 'elle s assoit'), ('coeur', 'son coeur'),
    ('tourne', 'instinctivement'), ('regardeporte', 'elle regarde la porte'), ('quiestla', 'qui est la'),
    ('peur', 'elle a peur'), ('attrape', 'lea attrape'), ('remarque', 'elle remarque'),
    ('versporte', 'elle le tourne'), ('seule1', 'une seule'), ('fenetre', 'vers la fenetre'),
    ('seule2', 'une seule'), ('verslit', 'vers son lit'), ('toutes', 'toutes'), ('genoux', 'elle se met'),
    ('lampe', 'elle allume la lampe'), ('eclaire', 'elle eclaire'), ('scotche', 'scotche'),
    ('dormait', 'elle dormait'), ('emetteur', 'un emetteur'), ('verte', 'sa petite lumiere'),
    ('arrache', 'elle l arrache'), ('jette', 'elle le jette'), ('ecrase', 'elle l ecrase'),
    ('encore1', 'encore'), ('encore2', 'encore'), ('encore3', 'encore'), ('souffle', 'puis elle reprend'),
    ('fini1', 'c est fini'), ('fini2', 'c est fini'), ('mais', 'mais dans sa main'),
    ('regresiller', 'a gresiller'), ('trouve', 'elle l a trouve'), ('appeler', 'maintenant'),
    ('deverrouille', 'lea deverrouille'), ('reseau', 'aucun reseau'), ('uneaune', 'une a une'),
    ('rallument', 'se rallument'), ('fort', 'plus fort'), ('voixfin', 'et la voix'), ('seul', 'ce n etait'),
    ('derriere', 'derriere elle'), ('noir', 'dans le noir'), ('placard', 'la porte du placard'),
    ('ouvre', 'ouvre'), ('alors', 'alors vous'), ('souslit', 'sous votre lit'), ('frissons', 'si cette histoire'),
    ('abonnez', 'abonnez vous'), ('commentaire', 'en commentaire'), ('ceplacard', 'dans ce placard'),
    ('retrouve', 'on se retrouve'), ('dormez', 'dormez bien'),
]


def reperes(stt):
    toks = []  # (token, start, end, index du mot)
    W = [w for w in stt['words'] if w.get('type') == 'word']
    for i, w in enumerate(W):
        for tk in norm(w['text']):
            toks.append((tk, w['start'], w['end'], i))
    seq = [t[0] for t in toks]
    A, pos = {}, 0
    for cle, phrase in REPERES:
        p = phrase.split()
        for j in range(pos, len(seq) - len(p) + 1):
            if seq[j:j + len(p)] == p:
                A[cle] = round(toks[j][1], 3); A[cle + '_fin'] = round(toks[j + len(p) - 1][2], 3)
                pos = j + 1; break
        else:
            print(f'  ⚠ repère introuvable : {cle} « {phrase} »')
    A['fin'] = W[-1]['end']
    return A, W


def sous_titres(W):
    """Groupes de 1 à 3 mots pour les sous-titres, coupés à la ponctuation et aux blancs."""
    G, cur = [], []
    for i, w in enumerate(W):
        cur.append({'t': w['text'].strip(), 'a': w['start'], 'b': w['end']})
        nxt = W[i + 1] if i + 1 < len(W) else None
        txt = ' '.join(c['t'] for c in cur)
        coupe = (nxt is None or re.search(r'[.!?…,:;»]$', w['text'].strip()) or len(cur) >= 3 or len(txt) >= 14
                 or (nxt and nxt['start'] - w['end'] > 0.35))
        if coupe:
            G.append({'mots': cur, 'a': cur[0]['a'], 'b': cur[-1]['b']}); cur = []
    for k, g in enumerate(G):  # rester affiché jusqu'au groupe suivant (max +0.6 s)
        nb = G[k + 1]['a'] if k + 1 < len(G) else g['b'] + 1
        g['b'] = min(nb, g['b'] + 0.6)
    return G


# ---------------------------------------------------------------- yeux du narrateur
def calque_yeux(img_path, out_path):
    im = np.array(Image.open(img_path).convert('L')).astype(float)
    H, Wd = im.shape
    eyes = []
    reg = im[340:480, 360:900]
    lab, n = nd.label(nd.binary_fill_holes(reg > 110))
    rgba = np.zeros((H, Wd, 4), np.uint8)
    for i in range(1, n + 1):
        ys, xs = np.where(lab == i)
        if len(xs) < 2000: continue
        x0, x1, y0, y1 = xs.min() + 360, xs.max() + 360, ys.min() + 340, ys.max() + 340
        sub = im[y0 - 4:y1 + 5, x0 - 4:x1 + 5].copy()
        bright = sub > 120
        # pupille = trou sombre accroché à la paupière : on le comble ligne par ligne
        filled = bright.copy()
        for r in range(sub.shape[0]):
            cols = np.where(bright[r])[0]
            if len(cols) > 1:
                gaps = np.where(np.diff(cols) > 1)[0]
                for g in gaps:
                    if cols[g + 1] - cols[g] <= 28:
                        filled[r, cols[g]:cols[g + 1] + 1] = True
        pup = filled & ~bright
        lp_, npup = nd.label(pup)
        if npup > 1:
            big = 1 + int(np.argmax([(lp_ == k).sum() for k in range(1, npup + 1)]))
            filled &= ~((lp_ > 0) & (lp_ != big)); pup = lp_ == big
        pys, pxs = np.where(pup)
        c = np.maximum(sub, 225)
        alpha = np.where(pup, 1.0, sub / c)
        alpha = np.where(nd.binary_dilation(filled, iterations=3), alpha, 0)
        c = np.where(pup, 236, c)
        blk = rgba[y0 - 4:y1 + 5, x0 - 4:x1 + 5]
        blk[..., 0] = blk[..., 1] = blk[..., 2] = c.astype(np.uint8)
        blk[..., 3] = (np.clip(alpha, 0, 1) * 255).astype(np.uint8)
        eyes.append({'x0': int(x0), 'x1': int(x1), 'y0': int(y0), 'y1': int(y1),
                     'px0': int(pxs.min() + x0 - 4), 'px1': int(pxs.max() + x0 - 4),
                     'py0': int(pys.min() + y0 - 4), 'py1': int(pys.max() + y0 - 4)})
    Image.fromarray(rgba, 'RGBA').save(out_path)
    return sorted(eyes, key=lambda e: e['x0']), (Wd, H)


# ---------------------------------------------------------------- audio
def lire_voix(mp3):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(mp3), '-ac', '1', '-ar', str(SR), '-f', 's16le', '-'],
                         capture_output=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32) / 32768


def enveloppe(x, fps=30):
    n = int(len(x) / SR * fps) + 1
    hop = SR // fps
    e = np.array([np.sqrt(np.mean(x[i * hop:(i + 1) * hop] ** 2) + 1e-12) for i in range(n)])
    e = e / (np.percentile(e, 98) + 1e-9)
    e = np.convolve(np.clip(e, 0, 1.2), np.ones(3) / 3, 'same')
    return [round(float(v), 3) for v in e]


def t_(d): return np.arange(int(d * SR)) / SR
def bp(x, lo, hi, o=2):
    b, a = signal.butter(o, [lo / (SR / 2), hi / (SR / 2)], 'band'); return signal.lfilter(b, a, x)
def lp(x, f, o=2):
    b, a = signal.butter(o, f / (SR / 2)); return signal.lfilter(b, a, x)
def hp(x, f, o=2):
    b, a = signal.butter(o, f / (SR / 2), 'high'); return signal.lfilter(b, a, x)
def nrm(x, v): return v * x / (np.abs(x).max() + 1e-9)


def drone(d):
    t = t_(d)
    x = sum(np.sin(2 * np.pi * f * t + 3 * np.sin(2 * np.pi * 0.05 * k * t)) / (k + 1)
            for k, f in enumerate([43.6, 55.1, 65.4, 87.3, 92.5]))
    wind = lp(rng.standard_normal(len(t)), 350) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.07 * t))
    return nrm(x * (0.7 + 0.3 * np.sin(2 * np.pi * 0.031 * t)) + 0.8 * nrm(wind, 1), 1)


def statique(d, v=0.5):
    n = rng.standard_normal(int(d * SR))
    crack = (rng.random(len(n)) < 0.0015) * rng.standard_normal(len(n)) * 6
    g = 0.6 + 0.4 * np.abs(np.sin(2 * np.pi * 7 * t_(d) + rng.random() * 6))
    x = bp(n * g + crack, 900, 6000)
    e = np.minimum(1, t_(d) / 0.05) * np.minimum(1, (d - t_(d)) / 0.25)
    return nrm(x * e, v)


def clic_interrupteur(v=0.7):
    a = hp(rng.standard_normal(int(0.02 * SR)), 2000) * np.exp(-t_(0.02) / 0.003)
    t = t_(0.08); b = np.sin(2 * np.pi * 180 * t) * np.exp(-t / 0.015)
    o = np.zeros(int(0.1 * SR)); o[:len(a)] += a; o[:len(b)] += 0.6 * b
    return nrm(o, v)


def battement(v=0.9):
    o = np.zeros(int(0.7 * SR))
    for st, a in ((0, 1), (0.22, 0.7)):
        t = t_(0.18); s = np.sin(2 * np.pi * (48 + 30 * np.exp(-t / 0.03)) * t) * np.exp(-t / 0.05)
        i = int(st * SR); o[i:i + len(s)] += a * s
    return nrm(lp(o, 160), v)


def bip(f=1800, d=0.09, v=0.35):
    t = t_(d); return v * np.sin(2 * np.pi * f * t) * np.minimum(1, t / 0.004) * np.exp(-t / (d / 2.5))


def stinger(v=0.9):  # coup de cymbale à l'envers + impact grave
    d = 1.6; t = t_(d)
    n = hp(rng.standard_normal(len(t)), 3000) * (t / d) ** 3
    o = np.concatenate([n, np.zeros(int(1.4 * SR))])
    t2 = t_(1.4); hit = np.sin(2 * np.pi * (40 + 80 * np.exp(-t2 / 0.05)) * t2) * np.exp(-t2 / 0.5)
    cl = sum(np.sin(2 * np.pi * f * t2) for f in (233, 247, 330, 466)) * np.exp(-t2 / 0.6) * 0.25
    o[len(n):] += hit + cl + hp(rng.standard_normal(len(t2)), 1500) * np.exp(-t2 / 0.15) * 0.5
    return nrm(o, v), d  # (son, décalage de l'impact)


def impact(v=0.9):
    t = t_(0.5)
    crack = hp(rng.standard_normal(len(t)), 1200) * np.exp(-t / 0.04)
    thud = np.sin(2 * np.pi * (60 + 120 * np.exp(-t / 0.02)) * t) * np.exp(-t / 0.12)
    shards = sum(np.sin(2 * np.pi * rng.uniform(2500, 6000) * t) * np.exp(-(t - rng.uniform(0.02, 0.15)).clip(0) / 0.03)
                 * (t > 0.02) for _ in range(6)) * 0.15
    return nrm(crack * 0.8 + thud + shards, v)


def grincement(d=4.0, v=0.5):
    t = t_(d)
    f = 320 + 140 * np.sin(2 * np.pi * 0.35 * t) + 60 * np.sin(2 * np.pi * 1.7 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    saw = sum(np.sin(k * ph) / k for k in range(1, 9))
    am = 0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 9 * t)) ** 3
    e = np.minimum(1, t / 0.4) * np.minimum(1, (d - t) / 0.6)
    return nrm(bp(saw * am, 250, 3500) * e, v)


def souffle_grave(d=3, v=0.5):  # montée de tension
    t = t_(d); n = rng.standard_normal(len(t))
    x = lp(n, 900) * (t / d) ** 2 + np.sin(2 * np.pi * 36 * t) * (t / d) ** 2
    return nrm(x * np.minimum(1, (d - t) / 0.1), v)


def boite_a_musique(d=6, v=0.25):
    notes = [76, 74, 72, 74, 76, 76, 76, 74, 74, 74, 76, 79, 79]
    o = np.zeros(int(d * SR))
    for k, m in enumerate(notes):
        st = k * 0.42
        if st > d - 0.5: break
        f = 440 * 2 ** ((m - 69) / 12) * (1 - 0.012 * np.sin(k))  # désaccordée
        t = t_(1.2); s = (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 4.1 * t)) * np.exp(-t / 0.35)
        i = int(st * SR); s = s[:len(o) - i]; o[i:i + len(s)] += s
    return nrm(bp(o, 400, 5000), v)


def deverrouillage(v=0.4):
    t = t_(0.06); return v * np.sin(2 * np.pi * 2400 * t) * np.exp(-t / 0.01)


def erreur(v=0.4):
    o = np.concatenate([bip(520, 0.16, 1), np.zeros(int(0.05 * SR)), bip(390, 0.25, 1)]); return nrm(o, v)


def mixer(A, voix, out_wav):
    dur = len(voix) / SR + 2.2
    N = int(dur * SR)
    fx = np.zeros(N)
    def add(s, at, g=1.0):
        i = int(max(0, at) * SR); s = s[:N - i]; fx[i:i + len(s)] += g * s
    # ambiance : drone continu, plus fort dans les moments de tension
    amb = drone(dur) * 0.07
    lev = np.ones(N)
    def rampe(a, b, g):
        i, j = int(a * SR), int(b * SR); lev[i:j] = np.maximum(lev[i:j], np.linspace(1, g, j - i))
    rampe(A['nuit'], A['redresse'], 1.8); lev[int(A['redresse'] * SR):int(A['fini1'] * SR)] = 2.2
    rampe(A['mais'], A['alors'], 2.6)
    lev = np.convolve(lev, np.ones(SR) / SR, 'same')
    fx += amb * lev
    add(clic_interrupteur(), A['lumiere'] + 0.15, 0.9)
    add(statique(2.2, 0.16), A['rallumer'] - 0.2)
    add(statique(3.5, 0.18), A['gresillements'] - 0.1)
    add(statique(3.0, 0.20), A['gresille'])
    add(statique(2.5, 0.12), A['unevoix'])
    add(boite_a_musique(min(6.5, A['chut'] - A['fredonne'] + 0.5), 0.10), A['fredonne'] + 0.4)
    for k in range(int((A['attrape'] - A['coeur']) / 0.75)):
        add(battement(0.55 + 0.15 * min(1, k / 6)), A['coeur'] + 0.4 + k * 0.75)
    add(bip(1900, 0.1, 0.25), A['seule1'] + 0.2); add(bip(1900, 0.1, 0.25), A['seule2'] + 0.2)
    for k in range(5): add(bip(1500 + 180 * k, 0.07, 0.25), A['toutes'] - 0.6 + k * 0.1)
    s, off = stinger(0.55); add(s, A['toutes'] - off + 0.05)
    add(clic_interrupteur(0.5), A['lampe'] + 1.2)
    for k in range(6): add(bip(2400, 0.05, 0.12), A['verte'] + 0.4 + k * 0.9)
    for c in ('arrache', 'jette', 'ecrase', 'encore1', 'encore2', 'encore3'):
        add(impact(0.75), A[c] + 0.12)
    add(statique(4.5, 0.22), A['regresiller'] - 0.3)
    add(deverrouillage(), A['deverrouille'] + 0.6); add(erreur(0.3), A['reseau'] + 0.1)
    span = A['fort'] - A['uneaune']
    for k in range(5): add(bip(1500 + 180 * k, 0.09, 0.28), A['uneaune'] + 0.3 + k * span / 5)
    add(statique(3, 0.15), A['voixfin'])
    add(souffle_grave(A['ouvre'] - A['derriere'] + 0.5, 0.35), A['derriere'])
    add(grincement(4.5, 0.32), A['placard'] - 0.2)
    s, off = stinger(0.7); add(s, A['ouvre_fin'] + 1.2 - off)
    s, off = stinger(0.45); add(s, A['souslit_fin'] + 0.2 - off)
    add(clic_interrupteur(0.6), A['dormez_fin'] + 0.3)
    s, off = stinger(0.6); add(s, A['dormez_fin'] + 1.1 - off)
    v = np.zeros(N); v[:len(voix)] = voix
    st = np.stack([v * 1.0 + fx, v * 1.0 + fx], 1)
    with wave.open(str(out_wav), 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(st / max(1, np.abs(st).max()), -1, 1) * 32000).astype(np.int16).tobytes())
    return dur


# ---------------------------------------------------------------- main
def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dossier = (RACINE / args[0]).resolve()
    nom = dossier.name
    work = RACINE / '.cache' / f'histoire-{nom}'; work.mkdir(parents=True, exist_ok=True)
    stt = transcrire(dossier)
    A, W = reperes(stt)
    yeux, taille = calque_yeux(dossier / 'stickman.jpg', work / 'yeux.png')
    voix = lire_voix(dossier / 'voix.mp3')
    dur = mixer(A, voix, work / 'audio.wav')
    conf = {'duree': round(dur, 3), 'A': A, 'sous_titres': sous_titres(W), 'env': enveloppe(voix),
            'narrateur': str(dossier / 'stickman.jpg'), 'yeux_png': str(work / 'yeux.png'),
            'yeux': yeux, 'taille_img': taille}
    (work / 'config.json').write_text(json.dumps(conf, ensure_ascii=False))
    ap = [a for a in sys.argv if a.startswith('--apercu')]
    if ap:
        times = ap[0].split('=', 1)[1] if '=' in ap[0] else sys.argv[sys.argv.index(ap[0]) + 1]
        subprocess.run(['node', str(ICI / 'render.js'), str(work), '--apercu', times], check=True)
        return
    total = int(round(dur * 30)); P = 4
    bornes = [round(total * k / P) for k in range(P + 1)]
    procs = [subprocess.Popen(['node', str(ICI / 'render.js'), str(work), '--plage', str(bornes[k]), str(bornes[k + 1]),
                               str(work / f'part{k}.mp4')]) for k in range(P)]
    for p in procs:
        if p.wait(): raise SystemExit('rendu échoué')
    (work / 'parts.txt').write_text(''.join(f"file 'part{k}.mp4'\n" for k in range(P)))
    out = RACINE / 'sorties' / f'histoire-{nom}.mp4'; out.parent.mkdir(exist_ok=True)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', str(work / 'parts.txt'),
                    '-i', str(work / 'audio.wav'), '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000',
                    '-shortest', '-movflags', '+faststart', str(out)], check=True)
    print('→', out)


if __name__ == '__main__':
    main()
