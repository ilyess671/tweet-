#!/usr/bin/env python3
"""Moteur de montage « Code de GTA VI ».

Usage :
    python3 moteur/build.py 12            # une vidéo
    python3 moteur/build.py 12-15         # une plage (saute celles déjà montées)
    python3 moteur/build.py 3,7,9 --force # refait même si la vidéo existe déjà
    python3 moteur/build.py 12 --apercu   # planche d'images clés seulement (rapide, pour vérifier)
    python3 moteur/build.py 12 --reperes  # affiche juste les repères trouvés dans la voix
    python3 moteur/build.py 12 --format=court   # version courte (accroche immédiate) → code-gta-vi-12-court.mp4

Pour chaque vidéo : lit son bloc dans situations.yaml, transcrit la voix (ElevenLabs, mot par mot),
calcule le minutage, extrait le gameplay, rend l'animation, génère les bruitages, mixe, et écrit
sorties/code-gta-vi-NN.mp4.
"""
import json, re, subprocess, sys, unicodedata, shutil
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
MOTEUR = ROOT / 'moteur'
ENTREES = ROOT / 'entrees'
SORTIES = ROOT / 'sorties'
CACHE = ROOT / '.cache'
sys.path.insert(0, str(MOTEUR))
import sfx as S  # noqa: E402

FPS = 30
STAR_GAPS = [1.2, 1.1, 1.0, 0.85, 0.7]       # écart entre les 6 étoiles (le tic-tac accélère)
# variantes plus rythmées (--format=court / --format=moyen)
FORMATS = {
    'court': dict(pause=1.5, voix=1.1, blanc_max=0.5, blanc_garde=0.35, timer=0.75, fin=0.9),
    'moyen': dict(pause=2.5, voix=1.0, blanc_max=0.8, blanc_garde=0.55, timer=1.0, fin=1.2),
    # seul le début change : accroche dès l'image 0 + pause à 2,5 s ; voix, blancs, phrases et timer intacts
    'debut': dict(pause=2.5, voix=1.0, blanc_max=None, timer=1.0, fin=1.5, garder_phrases=True),
    # debut + gameplay en grand au début, phrase d'accroche, zoom sur l'image figée, appel aux commentaires plus tôt
    'accroche': dict(pause=2.5, voix=1.0, blanc_max=None, timer=1.0, fin=1.5, garder_phrases=True, accroche=True),
    # test : style « motion design » (pub d'app), modèle séparé moteur/kinetic.html
    # vidéo YouTube horizontale (compilation) : 1920×1080, sans la phrase d'accroche (voir moteur/compil.py)
    # accroche + rythme plus vif (voix à vitesse normale) : blancs > 0,6 s → 0,3 s, transitions ×0,55, timer ×0,7
    'dynamique': dict(pause=2.5, voix=1.0, blanc_max=0.6, blanc_garde=0.3, timer=0.7, fin=0.9, garder_phrases=True,
                      accroche=True, vif=0.55),
    # test (5 déc.) : dynamique + gameplay 9:16 plein écran, cartes situation/quiz par-dessus en bas
    'vertical': dict(pause=2.5, voix=1.0, blanc_max=0.6, blanc_garde=0.3, timer=0.7, fin=0.9, garder_phrases=True,
                     accroche=True, vif=0.55, vertical=True, res=(1080, 1920)),
    'horizontal': dict(pause=5.0, voix=1.0, blanc_max=None, timer=1.0, fin=1.5, garder_phrases=True,
                       template='horiz.html', size=(1920, 1080), res=(1920, 1080), sans_accroche=True),
    'kinetique': dict(pause=2.5, voix=1.0, blanc_max=None, timer=1.0, fin=1.5, garder_phrases=True, accroche=True,
                      template='kinetic.html'),
}
DEFAUTS = {
    'duree_intro': 5.0,       # secondes de gameplay avant la pause
    'volume_jeu_db': 10,      # gain du son du jeu (les extraits sont souvent bas)
    'volume_suite_db': 8,     # gain du son du jeu pendant la suite (baissé auto. sous la voix)
    'volume_voix_db': 2,
    'volume_bruitages_db': -4,
    'volume_memes_db': 0,     # sons de mème (vine boom…)
    'revelation_apres': 2.3,  # si revelation_a absent : « Réponse » tombe ~2,3 s après la reprise
}


def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode:
        raise RuntimeError(f"Échec : {' '.join(map(str, cmd))}\n{r.stderr[-2000:]}")
    return r.stdout


def norm(w):
    w = unicodedata.normalize('NFD', w.lower())
    w = ''.join(c for c in w if unicodedata.category(c) != 'Mn')
    return re.sub(r"[^a-z0-9']", '', w).replace("'", '')


def duree(path):
    return float(run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)]))


def trouve_fichier(num, prefixes, exts, nom=None):
    if nom:
        p = ENTREES / nom
        if not p.exists():
            raise FileNotFoundError(f'{p} introuvable')
        return p
    for f in sorted(ENTREES.iterdir()):
        stem = f.stem.lower()
        m = re.search(r'(\d+)$', stem)
        if m and int(m.group(1)) == num and any(stem.startswith(p) for p in prefixes) and f.suffix.lower() in exts:
            return f
    raise FileNotFoundError(f"Aucun fichier {prefixes[0]}-{num:02d} ({'/'.join(exts)}) dans {ENTREES}")


# ---------------------------------------------------------------- transcription
def transcrire(voix, work):
    cache = work / 'stt.json'
    if cache.exists() and cache.stat().st_mtime > voix.stat().st_mtime:
        return json.loads(cache.read_text())
    code = run(['curl', '-s', '-o', str(cache), '-w', '%{http_code}', '-X', 'POST',
                'https://api.elevenlabs.io/v1/speech-to-text', '-H', 'xi-api-key: proxy-injected',
                '-F', 'model_id=scribe_v1', '-F', 'language_code=fra', '-F', 'timestamps_granularity=word',
                '-F', 'tag_audio_events=true', '-F', f'file=@{voix}'])
    if code.strip() != '200':
        raise RuntimeError(f'Transcription ElevenLabs refusée (HTTP {code}) : {cache.read_text()[:300]}')
    return json.loads(cache.read_text())


def reperes(stt, v, E=None):
    """Trouve dans la voix les moments clés. Renvoie un dict de temps (secondes dans le fichier voix)."""
    W = [w for w in stt['words'] if w.get('type') == 'word' and norm(w['text'])]
    N = [norm(w['text']) for w in W]
    raw = [w['text'].strip(' .,:;!?…') for w in W]
    force = (v.get('ajustements') or {}).get('reperes') or {}

    def find(pred, start=0):
        for i in range(start, len(W)):
            if pred(i):
                return i
        return None

    r = {'debut': W[0]['start'], 'fin': W[-1]['end']}
    i_sit = find(lambda i: 'situation' in N[i])
    if i_sit is None:
        raise RuntimeError('« situation » introuvable dans la voix')
    r['situation'] = W[i_sit]['start']
    # « Dans cette situation » : la pause tombe sur « Dans » ; ce qui précède est la phrase d'accroche
    i_dans = i_sit - 2 if i_sit >= 2 and N[i_sit - 2] == 'dans' else i_sit
    r['dans'] = W[i_dans]['start']
    # mots de la phrase d'accroche (avant « Dans ») ; « % » et autres signes recollés au mot d'avant
    acc = []
    for w in stt['words']:
        if w.get('type') != 'word' or w['start'] >= W[i_dans]['start'] - 1e-6:
            continue
        tx = w['text'].strip().strip('«»"“”')
        if not tx:
            continue
        if not norm(tx) and acc and tx not in '.,!?…:;':
            acc[-1][0] += ('\u202f' if tx in '%?!' else '') + tx
        elif norm(tx):
            if tx in ('6', '6.') and acc and norm(acc[-1][0]) == 'gta':
                tx = 'VI'                          # « GTA 6 » → « GTA VI »
            acc.append([tx.rstrip('.,…'), w['start']])
    r['acc_t'] = [t for _, t in acc]
    r['_acc_txt'] = [x for x, _ in acc]

    # mots du titre, dans l'ordre, juste après « situation »
    toks = [norm(t) for t in v['situation'].split()]
    times, j = [], i_sit + 1
    for t in toks:
        k = find(lambda i: N[i] == t or (len(t) > 3 and (N[i].startswith(t[:4]) or t.startswith(N[i][:4]))), j)
        if k is not None and k - j <= 4:
            times.append(W[k]['start']); j = k + 1
        else:
            times.append(None)
    known = [(i, x) for i, x in enumerate(times) if x is not None]
    if not known:
        raise RuntimeError('Aucun mot du titre retrouvé dans la voix : vérifier le champ « situation »')
    for i, x in enumerate(times):  # interpole les mots non retrouvés
        if x is None:
            prev = max([k for k in known if k[0] < i], default=known[0], key=lambda k: k[0])
            nxt = min([k for k in known if k[0] > i], default=known[-1], key=lambda k: k[0])
            times[i] = prev[1] + (nxt[1] - prev[1]) * ((i - prev[0]) / max(1, nxt[0] - prev[0])) if nxt[0] != prev[0] else prev[1] + 0.3 * (i - prev[0])
    r['titre'] = times
    i_tfin = max(j - 1, i_sit + 1)
    r['titre_fin'] = W[i_tfin]['end']

    # lettres A / B / C lues à voix haute (majuscule seule)
    ia = find(lambda i: raw[i] == 'A', i_tfin + 1)
    ib = find(lambda i: raw[i] == 'B', (ia or i_tfin) + 1)
    ic = find(lambda i: raw[i] == 'C', (ib or i_tfin) + 1)
    if None in (ia, ib, ic):
        raise RuntimeError('Les lettres A, B, C ne sont pas toutes retrouvées dans la voix')
    r['A'], r['B'], r['C'] = W[ia]['start'], W[ib]['start'], W[ic]['start']
    r['avant_A'] = W[ia - 1]['end']
    # fin de la phrase C puis « À toi de jouer… »
    ij = find(lambda i: N[i] == 'a' and i + 1 < len(W) and N[i + 1] == 'toi', ic + 1)  # « À toi de jouer »
    if ij is not None:
        icf = ij - 1
    else:
        icf = find(lambda i: W[i]['text'].rstrip().endswith(('.', '!', '?')), ic + 1) or ic + 1
    r['C_fin'] = W[icf]['end']
    r['jouer'] = W[min(icf + 1, len(W) - 1)]['start']
    ireg = find(lambda i: N[i] == 'regarde', icf + 1)
    if ireg is None:
        ireg = find(lambda i: 'seconde' in N[i], icf + 1)
        ireg = ireg + 1 if ireg is not None else icf + 2
    r['fin_question'] = W[ireg - 1]['end']
    r['regarde'] = W[ireg]['start']
    irep = find(lambda i: N[i] == 'reponse', ireg)
    r['reponse'] = W[irep]['start'] if irep is not None else W[ireg]['end'] + 1.0
    iout = find(lambda i: N[i] == 'et' and i + 1 < len(W) and N[i + 1] == 'toi', (irep or ireg) + 1)
    if iout is None:
        raise RuntimeError('« Et toi… » (fin) introuvable dans la voix')
    r['outro'] = W[iout]['start']
    r['avant_outro'] = W[iout - 1]['end']
    iab = find(lambda i: N[i].startswith('abonne'), iout)
    r['abonne'] = W[iab]['start'] if iab is not None else W[-1]['start']
    # mots de la révélation et de la fin (pour les modèles qui les affichent en gros)
    ir0 = irep if irep is not None else ireg + 1
    r['rev_t'] = [W[i]['start'] for i in range(ir0, iout)]
    r['_rev_txt'] = [raw[i] for i in range(ir0, iout)]
    r['out_t'] = [W[i]['start'] for i in range(iout, len(W))]
    r['_out_txt'] = [raw[i] for i in range(iout, len(W))]
    # phrase de commentaire entre le titre et A : le surlignage se déclenche au milieu
    r['surlignage'] = (r['titre_fin'] + r['avant_A']) / 2
    r.update({k: float(x) for k, x in force.items()})
    # montage de la voix (blancs ajoutés, passages coupés, vitesse) : tous les repères suivent
    E = E or edition(v, stt)
    m = lambda t: remap(E, t)
    return {k: (val if k.startswith('_') else [m(x) for x in val] if isinstance(val, list) else m(val)) for k, val in r.items()}


def edition(v, stt):
    """Montage de la voix, en temps de la voix d'origine :
    ins = blancs ajoutés [(t, durée)] ; cuts = passages supprimés [(début, fin)] ; vit = vitesse de lecture.
    Format court : les blancs de plus de 0,5 s entre deux mots sont ramenés à 0,35 s et la voix passe à ×1,1."""
    adj = v.get('ajustements') or {}
    F = FORMATS.get(v.get('format'))
    court = F is not None
    ins = sorted((float(a), float(b)) for a, b in adj.get('silences') or [])
    cuts = [(float(a), float(b)) for a, b in (adj.get('coupes') or []) + ((adj.get('coupes_court') or []) if court and not F.get('garder_phrases') else [])]
    if court and F.get('sans_accroche'):         # retire la phrase d'accroche (tout ce qui précède « Dans cette situation »)
        ws = [w for w in stt['words'] if w.get('type') == 'word' and norm(w['text'])]
        isit = next((i for i, w in enumerate(ws) if 'situation' in norm(w['text'])), None)
        if isit is not None and isit >= 2 and norm(ws[isit - 2]['text']) == 'dans' and isit > 2:
            cuts.append((0.0, ws[isit - 2]['start'] - 0.12))
    if (court and F.get('blanc_max')) or adj.get('compacter'):
        toks = [w for w in stt['words'] if w.get('type') != 'spacing']
        for p, q in zip(toks, toks[1:]):
            bm, bg = (F or {}).get('blanc_max') or 0.5, (F or {}).get('blanc_garde', 0.35)
            if q['start'] - p['end'] > bm and not any(p['end'] <= ts <= q['start'] for ts, _ in ins):
                cuts.append((p['end'] + bg / 2, q['start'] - bg / 2))
    fus = []                                       # fusionne les coupes qui se chevauchent
    for a, b in sorted(cuts):
        if fus and a <= fus[-1][1]:
            fus[-1] = (fus[-1][0], max(fus[-1][1], b))
        else:
            fus.append((a, b))
    cuts = fus
    return {'ins': ins, 'cuts': cuts, 'vit': float(v.get('voix_vitesse', F['voix'] if court else 1.0))}


def remap(E, t):
    """Temps dans la voix d'origine → temps dans la voix montée."""
    t2 = t + sum(d for ts, d in E['ins'] if t >= ts) - sum(max(0.0, min(b, t) - a) for a, b in E['cuts'])
    return t2 / E['vit']


def voix_editee(voix, E, work):
    if not (E['ins'] or E['cuts'] or E['vit'] != 1.0):
        return voix
    out = work / 'voix_montee.wav'
    fin = duree(voix)
    garde, prev = [], 0.0                       # morceaux gardés (hors coupes)
    for a, b in E['cuts']:
        if a > prev: garde.append((prev, a))
        prev = max(prev, b)
    garde.append((prev, fin))
    flt, parts, k = [], [], 0
    for a, b in garde:
        pts = [a] + [ts for ts, _ in E['ins'] if a < ts < b] + [b]
        for x, y in zip(pts, pts[1:]):
            flt.append(f"[0:a]atrim={x:.3f}:{y:.3f},asetpts=PTS-STARTPTS[p{k}];"); parts.append(f'[p{k}]'); k += 1
            for ts, d in E['ins']:
                if abs(ts - y) < 1e-6 and y < b:
                    flt.append(f"aevalsrc=0:d={d}:s=44100[p{k}];"); parts.append(f'[p{k}]'); k += 1
    run(['ffmpeg', '-v', 'error', '-y', '-i', str(voix), '-filter_complex',
         ''.join(flt) + ''.join(parts) + f"concat=n={len(parts)}:v=0:a=1,{atempo(E['vit'])},"
         'aformat=channel_layouts=mono:sample_rates=44100[a]', '-map', '[a]', str(out)])
    return out


# ---------------------------------------------------------------- minutage
def minutage(v, R, reg, clip_len):
    pause_a = float(v['pause_a'])
    accroche_voix = R['dans'] - R['debut']             # durée de la phrase d'accroche (0 s s'il n'y en a pas)
    besoin = max(reg['duree_intro'], R['dans'] + 0.15 if accroche_voix > 0.5 else 0)   # la voix démarre à 0 : il faut au moins jusqu'à « Dans »
    intro_start = max(0.0, pause_a - besoin, float(v.get('intro_depuis', 0)))   # intro_depuis : ne pas montrer avant (ex. menu flou)
    tenue = max(0.0, besoin - (pause_a - intro_start)) if accroche_voix > 0.5 else 0.0   # pas assez d'intro : on tient la 1re image
    pause = pause_a - intro_start + tenue
    O1 = pause + 0.05 - R['dans']            # « Dans cette situation » tombe sur la pause
    if O1 + R['debut'] < 0.1:                # extrait trop court avant la pause : l'accroche démarre à 0,1 s
        O1 = 0.1 - R['debut']
    T = {'pause': pause}
    T['headSit'] = pause - 0.1
    vif = FORMATS.get(v.get('format'), {}).get('vif', 1.0)        # < 1 = transitions plus rapides
    T['move'] = [pause + 0.35 * vif, pause + 0.35 * vif + 0.65 * vif]
    T['wordT'] = [x + O1 for x in R['titre']]
    T['panelIn'] = min(T['wordT'][0] - 0.35, max(T['move'][1], T['wordT'][0] - 0.35))
    T['hl'] = R['surlignage'] + O1
    a = R['A'] + O1
    T['toQuiz'] = [max(R['titre_fin'] + O1 + 0.2, a - 1.05), 0]
    T['toQuiz'][1] = T['toQuiz'][0] + 0.6 * vif
    T['headQuiz'] = T['toQuiz'][0]
    T['rows'] = [R[k] + O1 - 0.08 for k in 'ABC']
    T['rowsEnd'] = max(R['C_fin'], R['jouer'] - 0.25) + O1
    T['headPlay'] = R['jouer'] + O1 - 0.1
    T['pillStars'] = R['fin_question'] + O1 + 0.1
    st = [T['pillStars'] + 0.3]
    for g in [x * FORMATS.get(v.get('format'), {}).get('timer', 1.0) for x in STAR_GAPS]:
        st.append(st[-1] + g)
    T['stars'] = st
    T['timeUp'] = st[-1] + 0.25
    T['headWatch'] = T['timeUp'] + 0.2
    T['resume'] = T['timeUp'] + 0.4
    # 2e partie de la voix (« Regarde bien… » → fin), calée sur le gameplay si revelation_a est donné
    suite_a = float(v.get('suite_depuis', pause_a))   # la suite peut reprendre plus loin dans l'extrait
    vit = float(v.get('suite_ralenti', 1.0))           # 0.5 = la suite est jouée au ralenti (×0,5)
    # segments joués à la suite : [début, fin, vitesse] dans l'extrait ; les suivants sont des « replays »
    # 4e valeur facultative d'un segment : zoom [x, y, largeur, hauteur] en fractions de l'image (replay zoomé)
    crops = [(sg[3] if len(sg) > 3 else None) for sg in v.get('suite_segments') or [[0, 0, 1]]]
    segs = [(float(sg[0]), float(sg[1]), float(sg[2])) for sg in v['suite_segments']] if v.get('suite_segments') \
        else [(suite_a, clip_len, vit)]
    durs = [(b - a) / sp for a, b, sp in segs]
    T['replays'] = [T['resume'] + sum(durs[:k]) for k in range(1, len(segs))]
    O2 = T['resume'] + 0.1 - R['regarde']
    if v.get('revelation_a') is not None:
        k = int(v.get('revelation_segment', 1)) - 1      # dans quel segment la réponse se voit (2 = 1er replay)
        rev_off = sum(durs[:k]) + (float(v['revelation_a']) - segs[k][0]) / segs[k][2]
        O2 = max(O2, T['resume'] + rev_off - R['reponse'])
    else:
        O2 = max(O2, T['resume'] + reg['revelation_apres'] - R['reponse'])
    T['reveal'] = R['reponse'] + O2 - 0.05
    T['outro'] = [R['avant_outro'] + O2 + 0.2, 0]
    T['outro'][1] = T['outro'][0] + 0.6 * vif
    T['click'] = R['abonne'] + O2
    dur = R['fin'] + O2 + FORMATS.get(v.get('format'), {}).get('fin', 1.5)
    for k, d in ((v.get('ajustements') or {}).get('decalages') or {}).items():  # corrections ponctuelles
        if isinstance(T.get(k), list):
            T[k] = [x + float(d) for x in T[k]]
        elif k in T:
            T[k] += float(d)
    suite_len = min(T['outro'][0] + 0.4 - T['resume'], sum(durs))  # en secondes de vidéo finale
    coupe = (R['fin_question'] + R['regarde']) / 2
    return T, dict(O1=O1, O2=O2, intro_start=intro_start, tenue=tenue, pause_a=pause_a, suite_a=suite_a, vit=vit, segs=segs, crops=crops, suite_len=suite_len,
                   coupe=coupe, duree=dur)


def evenements(T):
    """Bruitages, calés sur les mêmes moments que l'animation."""
    E = [(0.02, S.bubble(0.35)), (0.12, S.soft_swish(0.12)), (0.25, S.pop(1000, 400, 0.07, 0.25)),
         (T['pause'], S.clac(0.95)), (T['move'][0] - 0.05, S.whoosh(0.6, 0.4)), (T['panelIn'], S.bubble(0.45))]
    E += [(w - 0.06, S.pop(1100 + 50 * (i % 8), 420, 0.05, 0.12)) for i, w in enumerate(T['wordT'])]
    E += [(T['hl'], S.riser(0.45, 0.08)), (T['toQuiz'][0] - 0.08, S.whoosh(0.6, 0.4)), (T['toQuiz'][0], S.soft_swish(0.14))]
    E += [(r, S.bubble(0.45)) for r in T['rows']]
    E += [(T['headPlay'], S.soft_swish(0.14)), (T['pillStars'], S.pop(900, 300, 0.09, 0.4))]
    E += [(s, S.tick(i % 2 == 0, 1.3)) for i, s in enumerate(T['stars'])]
    E += [(s + 0.01, S.pop(1500 + 150 * i, 700, 0.05, 0.3)) for i, s in enumerate(T['stars'])]
    E += [(T['stars'][-1], S.riser(0.3, 0.22)), (T['headWatch'], S.soft_swish(0.14)),
          (T['resume'], S.pop(400, 1200, 0.12, 0.35)),
          *[e for r in T.get('replays', []) for e in ((r - 0.25, S.whoosh(0.5, 0.45)), (r, S.pop(1200, 400, 0.12, 0.35)))],
          (T['reveal'], S.soft_swish(0.14)), (T['reveal'] + 0.1, S.chime([523.3, 659.3, 784.0, 1046.5], 0.08, 0.4)),
          (T['reveal'] + 0.6, S.sparkle(0.25)), (T['reveal'] + 0.6, S.pop(800, 300, 0.1, 0.35)),
          (T['outro'][0] - 0.08, S.whoosh(0.6, 0.4)), (T['outro'][0] + 0.5, S.bubble(0.45)),
          (T['outro'][1] + 0.05, S.pop(700, 1400, 0.1, 0.3)),
          (T['click'], S.click(0.8)), (T['click'] + 0.1, S.chime([784.0, 1174.7], 0.06, 0.3, 0.4))]
    return E


def atempo(sp):
    """Chaîne de filtres atempo (chacun doit rester entre 0,5 et 2)."""
    f = []
    while sp < 0.5:
        f.append(0.5); sp /= 0.5
    f.append(sp)
    return ','.join(f'atempo={x:.4f}' for x in f)


def titre_mots(v):
    hl = {norm(w) for w in v.get('surligne') or []}
    return [[w, 'hl' if norm(w) in hl else ''] for w in v['situation'].split()]


# ---------------------------------------------------------------- une vidéo
def construire(v, reg, force=False, apercu=False, seulement_reperes=False, variante=None):
    num = int(v['numero'])
    suf = f'-{variante}' if variante else ''
    if variante:
        v = {**v, 'format': variante}
    out = SORTIES / f'code-gta-vi-{num:02d}{suf}.mp4'
    if out.exists() and not (force or apercu or seulement_reperes):
        print(f'#{num:02d} déjà montée ({out.name}), je saute. (--force pour refaire)')
        return None
    reg = {**reg, **{k: v[k] for k in DEFAUTS if k in v}}
    if v.get('format') in FORMATS and 'duree_intro' not in v:
        reg['duree_intro'] = FORMATS[v['format']]['pause']   # pause plus tôt
    base = CACHE / f'{num:02d}'                  # la transcription est partagée entre variantes
    work = CACHE / f'{num:02d}{suf}'
    base.mkdir(parents=True, exist_ok=True); work.mkdir(parents=True, exist_ok=True)
    clip = trouve_fichier(num, ['video', 'gameplay'], {'.mov', '.mp4', '.mkv', '.webm'}, v.get('gameplay'))
    try:
        voix = trouve_fichier(num, ['voix', 'voice', 'audio'], {'.mp3', '.wav', '.m4a'}, v.get('voix'))
    except FileNotFoundError:
        if not v.get('script'):
            raise
        voix = generer_voix(v, num, reg)          # pas de MP3 fourni : voix générée avec ElevenLabs depuis le script
    print(f'#{num:02d} gameplay={clip.name} voix={voix.name}')

    stt = transcrire(voix, base)
    E = edition(v, stt)
    R = reperes(stt, v, E)
    voix = voix_editee(voix, E, work)            # la voix utilisée au mixage (blancs, coupes, vitesse)
    if seulement_reperes:
        print(json.dumps({k: (round(x, 2) if isinstance(x, float) else [round(y, 2) if isinstance(y, float) else y for y in x]) for k, x in R.items()}, ensure_ascii=False, indent=1))
        return None
    T, M = minutage(v, R, reg, duree(clip))
    lettres = 'ABC'
    rep = v['reponses']

    def reponse(x):  # texte simple, ou {image: fichier dans entrees/, texte: légende facultative}
        if isinstance(x, dict) and x.get('image'):
            img = ENTREES / x['image']
            if not img.exists():
                raise FileNotFoundError(f'Image de réponse introuvable : {img}')
            return {'t': x.get('texte', ''), 'img': f'file://{img}'}
        return str(x)
    cfg = {'num': num, 'label': v['titre_gameplay'], 'title': titre_mots(v),
           'answers': [reponse(rep[k]) for k in lettres],
           'good': [lettres.index(x) for x in re.findall(r'[ABC]', str(v['bonne_reponse']).upper())],  # « B » ou « B, C »
           'court': v.get('format') in FORMATS,
           'vif': FORMATS.get(v.get('format'), {}).get('vif'),
           'vertical': FORMATS.get(v.get('format'), {}).get('vertical', False),
           'compil': v.get('_compil'),
           'accroche': FORMATS.get(v.get('format'), {}).get('accroche', False),
           'hook': v.get('accroche_texte', 'Personne ne devine la suite 👀')}
    acc_voix = None
    if FORMATS.get(v.get('format'), {}).get('accroche') and not R['acc_t'] and v.get('accroche_voix'):
        # phrase d'accroche enregistrée à part (réutilisable) : jouée à 0,1 s, mots de la carte calés dessus
        acc_voix = ENTREES / v['accroche_voix']
        d = CACHE / 'accroches' / acc_voix.stem; d.mkdir(parents=True, exist_ok=True)
        ws = [w for w in transcrire(acc_voix, d)['words'] if w.get('type') == 'word' and norm(w['text'])]
        hl = {norm(w) for w in v.get('accroche_surligne', ['vrai', 'joueur', 'gta', 'vi', '99', 'gens', 'personne'])}
        mots = [[w['text'].strip(' «»".'), w['start'] + 0.1, 'hl' if norm(w['text']) in hl else ''] for w in ws]
        mots[0][1] = -0.4                                    # 1er mot net dès l'image 0
        if v.get('accroche_emoji', '👀'):
            mots.append([v.get('accroche_emoji', '👀'), ws[-1]['end'] + 0.15, ''])
        cfg['hook2'] = {'carte': True, 'titre': v.get('accroche_titre', 'Défi'), 'mots': mots}
        if duree(acc_voix) + 0.2 > T['pause']:
            print(f"#{num:02d} attention : l'accroche ({duree(acc_voix):.1f} s) dépasse la pause ({T['pause']:.1f} s) ; augmenter duree_intro")
    elif FORMATS.get(v.get('format'), {}).get('accroche') and not R['acc_t'] and v.get('accroche_phrase'):
        # pas d'accroche dans la voix : la phrase s'affiche mot à mot à rythme fixe pendant l'intro
        hl = {norm(w) for w in v.get('accroche_surligne', ['vrai', 'joueur', 'gta', 'vi', '99', 'gens', 'personne'])}
        mots = v['accroche_phrase'].split()
        pas = min(0.22, max(0.08, (T['pause'] - 0.9) / max(1, len(mots))))
        cfg['hook2'] = {'carte': True, 'titre': v.get('accroche_titre', 'Défi'),
                        'mots': [[w, -0.4 if i == 0 else 0.1 + (i - 1) * pas, 'hl' if norm(w) in hl else ''] for i, w in enumerate(mots)]}  # 1er mot net dès l'image 0
    if FORMATS.get(v.get('format'), {}).get('accroche') and R['acc_t']:
        # la phrase d'accroche dite par la voix s'affiche mot à mot dans la carte « Défi »
        hl = {norm(w) for w in v.get('accroche_surligne', ['vrai', 'joueur', 'gta', 'vi', '99', 'gens', 'personne'])}
        cfg['hook2'] = {'carte': True, 'titre': v.get('accroche_titre', 'Défi'),
                        'mots': [[w, t + M['O1'], 'hl' if norm(w) in hl else ''] for w, t in zip(R['_acc_txt'], R['acc_t'])]
                                 + ([[v.get('accroche_emoji', '👀'), R['acc_t'][-1] + M['O1'] + 0.35, '']] if v.get('accroche_emoji', '👀') else [])}
        cfg['hook2']['mots'][0][1] = min(cfg['hook2']['mots'][0][1], -0.4)   # 1er mot net dès l'image 0
    conf = {'cfg': cfg, 'T': T, 'duree': M['duree'], 'logo': f"file://{ROOT / 'assets' / 'logo.png'}",
            'theme': v.get('theme', reg.get('theme', 'pastel'))}   # 'pastel' ou 'nuit' (Vice City Night)
    conf['template'] = FORMATS.get(v.get('format'), {}).get('template', 'template.html')
    conf['workdir'] = str(work)
    conf['size'] = FORMATS.get(v.get('format'), {}).get('size', (1080, 1920))
    cfg['revWords'] = [[w, t + M['O2']] for w, t in zip(R['_rev_txt'], R['rev_t'])]
    cfg['outWords'] = [[w, t + M['O2']] for w, t in zip(R['_out_txt'], R['out_t'])]

    # images du gameplay (intro, image figée, suite)
    sig = f"{clip.stat().st_mtime}-{M['intro_start']}-{M['pause_a']}-{M['segs']}-{M['crops']}-{M['suite_len']:.2f}-{FORMATS.get(v.get('format'), {}).get('res')}-{M['tenue']:.2f}"
    ancien = (work / 'images.sig').read_text() if (work / 'images.sig').exists() else ''
    if ancien != sig:
        for d in ('intro', 'suite'):
            shutil.rmtree(work / d, ignore_errors=True); (work / d).mkdir()
        rw, rh = FORMATS.get(v.get('format'), {}).get('res', (1280, 720))
        vf = f'fps=30,scale={rw}:{rh}:force_original_aspect_ratio=increase,crop={rw}:{rh}'
        run(['ffmpeg', '-v', 'error', '-y', '-ss', str(M['intro_start']), '-i', str(clip), '-t', str(T['pause'] - M['tenue']),
             '-vf', vf, '-q:v', '3', str(work / 'intro' / '%04d.jpg')])
        if M['tenue'] > 0:                         # tient la 1re image pendant la phrase d'accroche
            fr = sorted((work / 'intro').glob('*.jpg')); k = int(round(M['tenue'] * 30))
            for f in reversed(fr):
                f.rename(work / 'intro' / f'{int(f.stem) + k:04d}.jpg')
            for x in range(1, k + 1):
                shutil.copy(work / 'intro' / f'{k + 1:04d}.jpg', work / 'intro' / f'{x:04d}.jpg')
        run(['ffmpeg', '-v', 'error', '-y', '-ss', str(M['pause_a']), '-i', str(clip), '-frames:v', '1',
             '-vf', vf.replace('fps=30,', ''), '-q:v', '2', str(work / 'freeze.jpg')])
        n = 0
        for k, (sa, sb, sp) in enumerate(M['segs']):          # chaque segment, numérotation continue
            cr = M['crops'][k] if k < len(M['crops']) else None
            zoom = f"crop=iw*{cr[2]}:ih*{cr[3]}:iw*{cr[0]}:ih*{cr[1]}," if cr else ""
            tmp = work / f'seg{k}'; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir()
            run(['ffmpeg', '-v', 'error', '-y', '-ss', str(sa), '-t', str(sb - sa), '-i', str(clip),   # -t côté entrée
                 '-vf', f"setpts=PTS/{sp}," + zoom + vf, '-q:v', '3', str(tmp / '%04d.jpg')])
            for f in sorted(tmp.glob('*.jpg')):
                n += 1; f.rename(work / 'suite' / f'{n:04d}.jpg')
            shutil.rmtree(tmp)
        (work / 'images.sig').write_text(sig)
    conf['images'] = {'intro': len(list((work / 'intro').glob('*.jpg'))), 'suite': len(list((work / 'suite').glob('*.jpg')))}
    conf['cfg']['tenue'] = M['tenue']
    (work / 'config.json').write_text(json.dumps(conf, ensure_ascii=False, indent=1))

    if apercu:
        clefs = [1.5, T['pause'] + 0.2, T['wordT'][-1] + 0.5, T['rows'][2] + 0.6, T['stars'][2] + 0.1,
                 T['resume'] + 0.8, T['reveal'] + 1.2, T['click'] + 0.6]
        run(['node', str(MOTEUR / 'render.js'), str(work), '--apercu', ','.join(f'{x:.2f}' for x in clefs)])
        planche = SORTIES / 'apercus' / f'apercu-{num:02d}.png'
        planche.parent.mkdir(parents=True, exist_ok=True)
        run(['ffmpeg', '-v', 'error', '-y', '-i', str(work / 'apercu_%04d.png'),
             '-vf', 'scale=360:640,tile=4x2:padding=8:color=0x14121e', '-frames:v', '1', str(planche)])
        print(f'#{num:02d} aperçu : {planche}')
        return planche

    # son : intro du jeu, suite du jeu, voix en 2 morceaux, bruitages
    a = lambda n: str(work / n)
    dt = int(M['tenue'] * 1000)
    run(['ffmpeg', '-v', 'error', '-y', '-ss', str(M['intro_start']), '-i', str(clip), '-t', str(T['pause'] - M['tenue']), '-vn',
         '-ac', '2', '-ar', '48000', '-af', f"adelay={dt}|{dt},afade=t=out:st={max(0, T['pause'] - 0.03):.3f}:d=0.03", a('jeu_intro.wav')])
    # son du jeu pendant la suite : 1er segment (au besoin ralenti), silence pendant les replays
    parts = []
    for k, (sa, sb, sp) in enumerate(M['segs']):
        pk = a(f'jeu_seg{k}.wav'); parts.append(pk)
        if k == 0:
            run(['ffmpeg', '-v', 'error', '-y', '-ss', str(sa), '-t', str(sb - sa), '-i', str(clip), '-vn', '-ac', '2', '-ar', '48000',
                 '-af', atempo(sp) + ',afade=t=in:d=0.03', pk])
        else:
            run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'anullsrc=r=48000:cl=stereo', '-t', f'{(sb - sa) / sp:.3f}', pk])
    run(['ffmpeg', '-v', 'error', '-y', *[x for pk in parts for x in ('-i', pk)], '-filter_complex',
         ''.join(f'[{k}:a]' for k in range(len(parts))) + f"concat=n={len(parts)}:v=0:a=1,atrim=0:{M['suite_len']:.3f},"
         f"afade=t=out:st={max(0, M['suite_len'] - 0.5):.3f}:d=0.5[a]", '-map', '[a]', a('jeu_suite.wav')])
    d1, d2, c = int(M['O1'] * 1000), int((M['coupe'] + M['O2']) * 1000), M['coupe']
    run(['ffmpeg', '-v', 'error', '-y', '-i', str(voix), '-filter_complex',
         f"[0:a]atrim=0:{c:.3f},afade=t=out:st={c - 0.06:.3f}:d=0.06,asetpts=PTS-STARTPTS,adelay={d1}|{d1}[v1];"
         f"[0:a]atrim={c:.3f},asetpts=PTS-STARTPTS,afade=t=in:d=0.05,adelay={d2}|{d2}[v2];"
         f"[v1][v2]amix=inputs=2:normalize=0,aformat=channel_layouts=stereo,aresample=48000,apad,atrim=0:{M['duree']:.3f}[v]",
         '-map', '[v]', a('voix_placee.wav')])
    if acc_voix:   # ajoute la phrase d'accroche au début de la piste voix
        run(['ffmpeg', '-v', 'error', '-y', '-i', a('voix_placee.wav'), '-i', str(acc_voix), '-filter_complex',
             '[1:a]aformat=channel_layouts=stereo,aresample=48000,adelay=100|100[h];[0:a][h]amix=inputs=2:duration=first:normalize=0[v]',
             '-map', '[v]', a('voix_placee2.wav')])
        (work / 'voix_placee2.wav').replace(work / 'voix_placee.wav')
    S.mix(evenements(T), M['duree'], a('bruitages.wav'))
    # sons de mème placés sur la voix : sons: [[temps dans la voix d'origine, 'vine_boom' ou fichier de entrees/], ...]
    sh = lambda t: remap(E, t)
    memes = []
    for t0, nom in v.get('sons') or []:
        tv = sh(float(t0)); tv += M['O1'] if tv < M['coupe'] else M['O2']
        memes.append((tv, S.SONS[nom]() if nom in S.SONS else S.charger(ENTREES / nom)))
    S.piste(memes, M['duree'], a('memes.wav'))

    if v.get('mascotte'):   # mascotte qui parle : enveloppe de la voix (30 i/s) pour l'ouverture de la bouche
        import wave as _w
        import numpy as _np
        with _w.open(a('voix_placee.wav')) as f:
            sr, ch = f.getframerate(), f.getnchannels()
            x = _np.frombuffer(f.readframes(f.getnframes()), '<i2').astype(float).reshape(-1, ch).mean(1) / 32768
        n = int(sr / 30)
        rms = _np.array([_np.sqrt(_np.mean(x[i:i + n] ** 2)) for i in range(0, len(x) - n, n)])
        ref = _np.percentile(rms[rms > 1e-4], 90) if (rms > 1e-4).any() else 1
        lv = _np.clip((rms / ref - 0.12) / 0.7, 0, 1)
        conf['cfg']['mascotte'] = {'dir': f"file://{ENTREES.parent / 'assets' / 'moniteur' / v['mascotte']}",
                                   'levre': [round(float(z), 2) for z in lv]}
        (work / 'config.json').write_text(json.dumps(conf, ensure_ascii=False, indent=1))
    print(f"#{num:02d} rendu de l'animation ({M['duree']:.1f} s)…")
    run(['node', str(MOTEUR / 'render.js'), str(work)])
    dr = int(T['resume'] * 1000)
    SORTIES.mkdir(exist_ok=True)
    run(['ffmpeg', '-v', 'error', '-y', '-i', a('video_muette.mp4'), '-i', a('voix_placee.wav'), '-i', a('bruitages.wav'),
         '-i', a('jeu_intro.wav'), '-i', a('jeu_suite.wav'), '-i', a('memes.wav'), '-filter_complex',
         f"[1:a]volume={reg['volume_voix_db']}dB,asplit=3[vo][vsc][vsc2];"
         f"[2:a]volume={reg['volume_bruitages_db']}dB[fx];"
         f"[3:a]volume={reg['volume_jeu_db']}dB,apad,atrim=0:{M['duree']:.3f}[g0];[g0][vsc2]sidechaincompress=threshold=0.02:ratio=6:attack=15:release=300:makeup=1[g];"
         f"[4:a]volume={reg['volume_suite_db']}dB,adelay={dr}|{dr},apad,atrim=0:{M['duree']:.3f}[s0];"
         "[s0][vsc]sidechaincompress=threshold=0.02:ratio=8:attack=15:release=350:makeup=1[s];"
         f"[5:a]volume={reg.get('volume_memes_db', 0)}dB[m];"
         "[vo][fx][g][s][m]amix=inputs=5:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11[a]",
         '-map', '0:v', '-map', '[a]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-ar', '48000', '-shortest', str(out)])
    print(f'#{num:02d} terminé : {out}')
    return out


def generer_voix(v, num, reg):
    """Génère entrees/voix-NN.mp3 depuis le champ `script` (ElevenLabs v3, offre Starter : voix de la bibliothèque OK)."""
    out = ENTREES / (v.get('voix') or f'voix-{num:02d}.mp3')   # ne jamais écraser un MP3 existant
    if out.exists():
        raise FileExistsError(f'{out} existe déjà : supprimer ou renommer avant de régénérer')
    texte = '\n'.join(l.strip() for l in v['script'].splitlines() if l.strip())
    body = json.dumps({'text': texte, 'model_id': 'eleven_v3', 'language_code': 'fr'})
    vid = v.get('voix_id', reg.get('voix_id', 'O31r762Gb3WFygrEOGh0'))    # Victoria par défaut
    code = run(['curl', '-s', '-o', str(out), '-w', '%{http_code}', '-X', 'POST',
                f'https://api.elevenlabs.io/v1/text-to-speech/{vid}?output_format=mp3_44100_128',
                '-H', 'Content-Type: application/json', '-H', 'xi-api-key: proxy-injected', '--data-binary', body])
    if code.strip() != '200':
        msg = out.read_text(errors='ignore')[:300]; out.unlink(missing_ok=True)
        raise RuntimeError(f'Génération de la voix refusée (HTTP {code}) : {msg}')
    print(f'#{num:02d} voix générée : {out.name} ({duree(out):.1f} s, {len(texte)} caractères)')
    return out


def parse_nums(s):
    out = []
    for part in s.split(','):
        if '-' in part:
            a, b = part.split('-'); out += range(int(a), int(b) + 1)
        elif part:
            out.append(int(part))
    return out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args:
        print(__doc__); sys.exit(1)
    data = yaml.safe_load((ROOT / 'situations.yaml').read_text())
    reg = {**DEFAUTS, **(data.get('reglages') or {})}
    par_num = {int(v['numero']): v for v in data['videos']}
    for n in parse_nums(args[0]):
        if n not in par_num:
            print(f'#{n:02d} absente de situations.yaml, je saute.'); continue
        var = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--format=')), None)
        cp = next((a.split('=', 1)[1] for a in sys.argv if a.startswith('--compil=')), None)   # « 2/7 » (compilation)
        if cp:
            par_num[n] = {**par_num[n], '_compil': [int(x) for x in cp.split('/')]}
        construire(par_num[n], reg, force='--force' in sys.argv, apercu='--apercu' in sys.argv,
                   seulement_reperes='--reperes' in sys.argv, variante=var)


if __name__ == '__main__':
    main()
