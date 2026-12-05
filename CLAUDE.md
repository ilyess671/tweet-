# Code de GTA VI — mode d'emploi pour Claude

Chaîne de vidéos courtes (YouTube Shorts / TikTok, 9:16) au format « code de la route » sur des
extraits de gameplay GTA VI de l'utilisateur. Le style est **validé** : ne pas le changer sans demande.

## Ce que l'utilisateur envoie pour chaque vidéo
1. l'extrait de gameplay (.mov / .mp4) ;
2. la voix off en MP3, générée **par lui** sur le site ElevenLabs (voix Victoria) ;
3. le texte : titre du gameplay, seconde de pause, situation, réponses A/B/C, bonne réponse,
   éventuellement la seconde où la réponse se voit dans l'extrait, et le script de la voix.

## Marche à suivre
1. Copier les fichiers reçus dans `entrees/` sous les noms `video-NN.<ext>` et `voix-NN.mp3`
   (NN = numéro de la vidéo, sur 2 chiffres).
2. Corriger l'orthographe de ses textes **sans changer son ton ni son argot** (il a choisi de garder
   « gonzesse », par exemple). Garder les textes courts pour qu'ils se lisent à l'écran.
3. Ajouter un bloc dans `situations.yaml` (copier le modèle de la vidéo 1). Toujours regarder
   l'extrait (planche d'images + sous-titres du jeu) pour vérifier la bonne réponse et le moment où elle
   se voit (`revelation_a`). Si la réponse arrive longtemps après la pause, utiliser `suite_depuis`
   pour que « la suite » reprenne juste avant (sinon la suite est trop longue). Si l'extrait est
   trop court pour couvrir la voix de la révélation (~10 s), mettre `suite_ralenti: 0.5`.
4. `python3 moteur/build.py NN --reperes` : vérifier que tous les repères de la voix sont trouvés.
5. `python3 moteur/build.py NN --apercu` : regarder `sorties/apercus/apercu-NN.png` (8 images clés).
6. `python3 moteur/build.py NN` (≈ 6 min pour 50 s ; lancer en arrière-plan pour plusieurs vidéos).
   Une plage : `python3 moteur/build.py 12-15` saute celles déjà dans `sorties/`. `--force` pour refaire.
7. Envoyer `sorties/code-gta-vi-NN.mp4` avec SendUserFile.

Si l'utilisateur donne seulement une idée en vrac, écrire le script drôle et absurde avec des
intonations ElevenLabs v3 entre crochets (`[mysterious]`, `[whispers]`, `[laughs]`, `[sarcastic]`,
`[excited]`, `[warm]`…) et le faire valider avant qu'il génère la voix.

## Réponses en image
Une réponse peut être une image (mème…) : `B: {image: reponse-NN-B.jpg}` (fichier dans `entrees/`,
légende facultative avec `texte:`). Les réponses texte gardent la ligne classique (en haut) et les
réponses image s'affichent en tuiles côte à côte dessous. La voix doit quand même dire la lettre
(« B : … ») ; l'utilisateur peut mettre un son de mème à la place de la description.
Plusieurs bonnes réponses : `bonne_reponse: B, C` (toutes passent au vert, titre « Réponse B et C ! »).

## Le script de la voix doit contenir (le moteur s'y cale automatiquement)
- (recommandé) une **phrase d'accroche avant** « Dans cette situation » : la voix démarre à l'image 0 sur le
  gameplay, la pause tombe sur « Dans ». L'utilisateur alterne ses deux accroches :
  « 99 % des gens n'arrivent pas à deviner la suite. » (écran : `accroche_texte: "99 % se trompent 👀"`) et
  « T'es un vrai joueur de GTA VI si tu devines ce qui va se passer. » (écran : `"Vrai joueur de GTA VI ? 👀"`).
  Utiliser le format `accroche` pour ces vidéos. Pas de phrase de commentaire après la situation,
  révélation en une phrase (~35 s au total) ;
- « Dans cette situation… » (→ la pause/flash) ;
- la situation, mot pour mot comme le champ `situation` (→ les mots du titre pop dessus) ;
- « A : … », « B : … », « C : … » (lettres lues seules, → chaque réponse pop) ;
- « À toi de jouer … cinq secondes » puis **« Regarde bien »** (→ timer de 6 étoiles entre les deux) ;
- **« Réponse X »** (→ révélation) ; puis **« Et toi, t'avais trouvé ? Abonne-toi… »** (→ fin, clic).
Si un repère n'est pas trouvé, le forcer dans le bloc : `ajustements: {reperes: {regarde: 24.86}}`
(temps en secondes dans le fichier voix ; clés : debut, situation, A, B, C, C_fin, jouer,
fin_question, regarde, reponse, avant_outro, outro, abonne, surlignage).

## Format court (test de rétention)
`python3 moteur/build.py NN --format=court` → `sorties/code-gta-vi-NN-court.mp4` (cache `.cache/NN-court`).
Titre « Code de GTA VI #N » et gameplay visibles dès l'image 0 (l'utilisateur veut toujours ce titre), pause à 1,5 s, blancs de la voix > 0,5 s
ramenés à ~0,35 s, voix ×1,1, timer ×0,75, « Réponds A, B ou C en commentaire 👇 » pendant le timer,
fin raccourcie. Phrases à retirer seulement en court : `ajustements: {coupes_court: [[4.30, 10.95]]}`
(temps voix d'origine). Raison : vidéo 1 sur TikTok = 6,5 s de visionnage moyen sur 50 s, 1,2 % jusqu'au bout.
Pour un script écrit pour le format court : pas de phrase de commentaire après la situation,
révélation en une phrase, viser 25-30 s.

Variante `--format=moyen` → `code-gta-vi-NN-moyen.mp4` : pause à 2,5 s, voix à vitesse normale, seuls
les blancs > 0,8 s sont réduits, timer normal, même appel aux commentaires et mêmes `coupes_court`.
L'utilisateur a trouvé la version courte « hyper rapide » : ne pas accélérer la voix sans demande.
Réglages des variantes : `FORMATS` dans `build.py`.
Variante `--format=debut` → `code-gta-vi-NN-debut.mp4` : **seul le début change** (titre + gameplay visibles
dès l'image 0, pause à 2,5 s max, appel aux commentaires pendant le timer) ; voix, blancs, phrases, timer
intacts. C'est la version que l'utilisateur teste en premier (#2, publiée le 1er déc. à 12 h 30).

Variante `--format=accroche` → `code-gta-vi-NN-accroche.mp4` = `debut` + gameplay en grand au début
(1040×960, rétrécit à la pause), phrase d'accroche à l'écran dès l'image 0 (`accroche_texte`, défaut
« Personne ne devine la suite 👀 »), zoom lent sur l'image figée, « Commente A, B ou C 👇 » dès les réponses.
Stats : #1 normale 6,5 s / 1,2 % ; #2 `debut` 5,0 s / 0,76 % (519 vues) ; #3 `accroche` 8,6 s / 1,55 %,
18 j'aime en 3 h (meilleure). → format `accroche` par défaut pour les nouvelles vidéos.
**Carte « Défi »** (validée) : quand la voix commence par une phrase d'accroche, ses mots s'affichent
automatiquement, au rythme de la voix, dans une carte blanche sous le gameplay (titre `accroche_titre`,
défaut « Défi » ; mots surlignés `accroche_surligne`), qui laisse la place à la carte situation à la pause.
Refusé par l'utilisateur : texte par-dessus le gameplay, cercle sur la cible, cartes A/B/C à cadenas,
style « motion design » façon pub d'app (`--format=kinetique`, moteur/kinetic.html : gardé mais refusé).
Accroche enregistrée à part (réutilisable d'une vidéo à l'autre) : `accroche_voix: accroche-vrai-joueur.mp3`
(fichier dans `entrees/`) → jouée à 0,1 s, mots de la carte calés sur sa transcription, son du jeu baissé
dessous. La pause doit tomber après (sinon augmenter `duree_intro`). Sans voix : `accroche_phrase:` (rythme fixe).
Fichiers d'accroche disponibles : `accroche-vrai-joueur.mp3` (« T'es un vrai joueur de GTA VI si tu devines la suite », 3,2 s).

Variante `--format=dynamique` (test, 4 déc.) = `accroche` + voix à vitesse normale mais blancs > 0,6 s → 0,3 s,
transitions ×0,55, timer ×0,7, petit zoom « punch » sur le gameplay à chaque réponse. L'utilisateur trouvait
les vidéos « trop lentes, trop posées » (mais la version `court` à voix ×1,1 « hyper rapide »).

Variante `--format=vertical` (prototype, 5 déc., demandé par l'utilisateur) = `dynamique` + gameplay **9:16 plein
écran** du début à la fin (recadrage central), carte « Défi » puis carte situation/quiz posées en bas par-dessus
(y = 1000), titre en blanc contouré noir, étiquette (pause/étoiles/la suite) en haut. Fin identique (logo + S'abonner).
Réglages : `VERT` / `PY` dans template.html. Extraits de faible définition (588 px de haut) → image un peu floue.

## Mascotte « Le Moniteur » (MISE DE CÔTÉ par l'utilisateur, 5 déc. : ne pas l'ajouter aux vidéos sans demande)
`mascotte: expr` dans un bloc → rond en bas à gauche avec les 8 expressions de `assets/moniteur/expr/`
(parle, note, suspicieux, reflechit, choque, desespere, rire, clin), découpées de la planche fournie par
l'utilisateur (`assets/moniteur/planche-expressions.png`, style écran de chargement GTA, générée par son IA).
Enchaînement : parle (accroche/situation) → note (A/B/C) → suspicieux (« À toi de jouer ») → reflechit (timer)
→ choque (la suite) → rire (révélation, 1,6 s) → desespere → parle (fin) → clin (« Abonne-toi »).
Fondu 0,14 s + rebond à chaque changement ; mâchoire animée sur la voix pour parle/note/suspicieux/clin
(`MBOUCHE` dans template.html). **Pas d'émojis ni d'effets ajoutés** (refusé). Ancien dessin vectoriel refusé.

## Série « IMAGINE » (prototype, 5 déc.)
`python3 moteur/imagine.py imagine-01` → `sorties/imagine-01.mp4` (bloc `imagines:` de situations.yaml, modèle
`moteur/imagine.html`). Script en 3 temps « Imagine… imagine juste / Et maintenant imagine… / ET MAINTENANT IMAGINE
JUSTE… » + chute (« quel fils de pute »). Gameplay en grand (fond = même image floutée), le mot IMAGINE claque en
haut à chaque « imagine » (3e crié = rouge), compteur ×1 ×2 ×3, vine boom à chaque IMAGINE, gros boum à la chute.
`temps:` = segments de chaque temps ([début, fin, vitesse, zoom] ou [tenir, t]), étirés/coupés à la durée de la voix.
**Version demandée (5 déc.) : `vertical: true`** = gameplay recadré 9:16 plein écran, **aucun texte** (ni IMAGINE,
ni compteur, ni bandeau) ; restent flashs, secousses, zooms et bruitages. Bande centrée (`centre_x`, défaut 0,5) ;
le zoom d'un segment [x, y, l, h] garde la hauteur h et se centre sur la zone. Ancienne version : `sorties/imagine-01-v1.mp4`.
Idée de l'utilisateur ; vision YouTube : séries Code de GTA VI (quiz) + IMAGINE + Moniteur réagit (split screen,
plus tard) + compilation horizontale hebdo.

## Vidéo YouTube horizontale (compilation, prototype)
`python3 moteur/compil.py 1-7` → `sorties/compil-1-2-3-4-5-6-7.mp4` (1920×1080) + `…-chapitres.txt`.
Chaque situation : `build.py N --format=horizontal --compil=i/n` (modèle `moteur/horiz.html`, même style pastel,
gameplay en grand puis à gauche + panneau situation/réponses à droite, 6 étoiles, réponse après chaque situation),
phrase d'accroche retirée de la voix, coupée avant « Et toi, t'avais trouvé ? ». Cartes intro / « Situation i/n » /
fin « T'en as eu combien sur n ? » générées par compil.py. ~1 h de rendu pour 7 situations.

## Replay façon télé (extraits trop courts)
`suite_segments: [[4.0, 6.83, 1.0], [4.6, 6.83, 0.4], [5.0, 6.2, 0.2]]` = [début, fin, vitesse] dans
l'extrait, joués à la suite : le 1er normalement, les suivants sont des replays (flash, étiquette
« ● Replay », son du jeu coupé, whoosh). `revelation_segment: 2` = la réponse tombe dans le 1er replay.
L'utilisateur n'aime pas le ralenti sur toute la suite : préférer ce replay quand l'extrait est court.
Zoom d'un segment : 4e valeur `[x, y, largeur, hauteur]` en fractions de l'image, ex. `[9.1, 11.3, 0.45, [0.3, 0.05, 0.4, 0.4]]`
(replay zoomé sur un détail lointain). Si l'accroche vocale est plus longue que l'intro disponible, la 1re image est
tenue (zoom lent) le temps nécessaire. Toujours regarder TOUT l'extrait : la vraie action peut être après (#8 : Jason
tombe de la tour à 9,3-11 s, pas au début).

## Blancs dans la voix
Si la voix enchaîne trop vite (ex. « B, C » d'affilée), insérer des blancs :
`ajustements: {silences: [[11.30, 1.8], [12.06, 1.8]]}` = [temps dans la voix d'origine, durée].
Tous les repères après un blanc sont décalés automatiquement (les repères forcés restent en temps d'origine).

## Sons de mème
`sons: [[11.12, vine_boom], [11.86, vine_boom]]` dans le bloc = [temps dans la voix d'origine, son].
`vine_boom` est recréé par programme (libre de droits, pas l'original) ; un fichier de `entrees/`
(ex. `bruh-05.mp3`) marche aussi. Volume : `volume_memes_db` dans le bloc.

## Corrections précises (« à 45,2 s le pop est trop grand »)
- Repérer l'élément avec `.cache/NN/config.json` (clé `T` = moments clés en secondes de la vidéo finale).
- Changement de **minutage d'une seule vidéo** : `ajustements: {decalages: {reveal: 0.3}}`
  (ajoute des secondes à une clé de T), puis `build.py NN --force`.
- Volumes d'une seule vidéo : mettre `volume_jeu_db`, `volume_suite_db`, `volume_voix_db`,
  `volume_bruitages_db` directement dans son bloc.
- Changement de **style** (taille, couleur, animation) : `moteur/template.html` → touche toutes les
  vidéos ; ne refaire que celles que l'utilisateur demande.
- Bruitages : `moteur/sfx.py` (sons synthétisés, libres de droits) et `evenements()` dans `build.py`.

## Le moteur
- `moteur/build.py` : transcription mot à mot de la voix (API ElevenLabs speech-to-text), repères,
  minutage, extraction du gameplay, bruitages, mixage (voix, bruitages, son du jeu baissé sous la voix,
  normalisation -14 LUFS).
- `moteur/template.html` : l'animation (une page web rendue image par image, 1080×1920, 30 i/s).
- `moteur/render.js` : rendu Playwright → `.cache/NN/video_muette.mp4`.
- `assets/logo.png` : logo GILY (rond au-dessus du bouton S'abonner).
- `entrees/`, `sorties/`, `.cache/` ne sont pas versionnés (fichiers lourds).

## ElevenLabs
- La clé est un secret réseau de l'environnement cloud « tweet- » pour `api.elevenlabs.io` : le proxy
  l'injecte. Envoyer `xi-api-key: proxy-injected`. Ne jamais demander la clé dans le chat.
- **Depuis le 4 déc. : offre Starter payée** (≈ 30 000 caractères/mois, usage commercial autorisé). Claude peut
  générer la voix lui-même : si `entrees/voix-NN.mp3` manque, `build.py` la génère depuis le champ `script`
  (modèle `eleven_v3`, `language_code: fr`, voix `voix_id` du bloc ou de `reglages`, défaut Victoria
  `O31r762Gb3WFygrEOGh0`). Toujours faire valider le script avant. Un script ≈ 500-600 caractères.
  **Voix choisie par l'utilisateur : Corentin `IHngRooVccHyPqB4uQkG`** (défaut dans `reglages.voix_id`).
  Autres voix FR testées : Rachel `or4EV8aZq78KWcXw48wd`, Liam `EmZGlxI7QPvCEMOkFhB9`, Joseph `qBEOcMXNopS28FeaKF9t`.

## Style validé (ne pas changer sans demande)
Fond pastel (rose, lilas, menthe) qui bouge lentement ; titre en haut qui change en flou mot à mot ;
gameplay en carte horizontale qui remonte à la pause ; situation dans une carte juste dessous qui
devient la carte quiz (réponses en verre type iOS) ; étiquette sur le gameplay (titre, « ❚❚ Pause »,
6 étoiles qui se remplissent avec tic-tac, « ▶ La suite ») ; après le timer la suite de l'extrait
joue et la bonne réponse passe en vert ; fin : logo rond GILY + bouton « S'abonner » cliqué.
Pas de sous-titres. Pas de musique (ajoutée à la publication si besoin).

Thèmes de fond (option `theme:` dans `reglages` ou dans un bloc) : `pastel` (**par défaut, choisi par
l'utilisateur**), `flou` (gameplay flouté et assombri, cartes en verre sombre — gardé de côté au cas où
il change d'avis, rendu ~8 min), `sombre` (taches de couleur sur fond noir), `nuit` (Vice City : skyline,
palmiers — refusé). Ne pas changer de thème sans demande.

## Plus tard
Publication automatique YouTube (puis TikTok).
