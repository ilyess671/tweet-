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
Refusé par l'utilisateur : texte par-dessus le gameplay, cercle sur la cible, cartes A/B/C à cadenas.
Accroche enregistrée à part (réutilisable d'une vidéo à l'autre) : `accroche_voix: accroche-vrai-joueur.mp3`
(fichier dans `entrees/`) → jouée à 0,1 s, mots de la carte calés sur sa transcription, son du jeu baissé
dessous. La pause doit tomber après (sinon augmenter `duree_intro`). Sans voix : `accroche_phrase:` (rythme fixe).
Fichiers d'accroche disponibles : `accroche-vrai-joueur.mp3` (« T'es un vrai joueur de GTA VI si tu devines la suite », 3,2 s).

## Replay façon télé (extraits trop courts)
`suite_segments: [[4.0, 6.83, 1.0], [4.6, 6.83, 0.4], [5.0, 6.2, 0.2]]` = [début, fin, vitesse] dans
l'extrait, joués à la suite : le 1er normalement, les suivants sont des replays (flash, étiquette
« ● Replay », son du jeu coupé, whoosh). `revelation_segment: 2` = la réponse tombe dans le 1er replay.
L'utilisateur n'aime pas le ralenti sur toute la suite : préférer ce replay quand l'extrait est court.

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
- Offre gratuite : la synthèse avec les voix de la bibliothèque (Victoria…) est refusée par l'API,
  d'où les MP3 générés par l'utilisateur sur le site. La transcription (speech-to-text) fonctionne.
- L'offre gratuite n'autorise pas l'usage commercial : le rappeler si la chaîne est monétisée.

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

## Format « Labyrinthe » (jeu de poursuite 2D avec les têtes)
Autre style de vidéo, sans gameplay : un jeu de labyrinthe néon (genre « mange les pastilles »,
labyrinthe et graphismes originaux). Jason (tête de l'homme, anneau doré) doit libérer Mandy (la blonde,
derrière les barreaux, **3 cadenas**) : il rapporte 3 clés une par une (la suivante apparaît quand il a
déposé la précédente ; chaque cadenas saute avec des petits cœurs). Lucia (la brune, ×2, **même anneau
rouge** car c'est le même personnage) le chasse ; les super-pastilles les rendent bleues et il peut les manger.
**Vidéo de 50 s à 1 min** (demande de l'utilisateur). **Pas de musique** ni de notes à chaque pastille
(« son pixel de fond » refusé) : **bruitages seulement** ; il ajoute sa musique (`--musique` = boucle chiptune). **Aucun texte à l'écran** sauf le SCORE en haut et le **compte à rebours 3-2-1**
avant le départ. Voix facultative au début : « Aide Jason à retrouver Mandy ! » (`voix:` dans le bloc).
**Début** (validé) : gros plan sur Mandy en cage (0-1,2 s), la caméra recule, 3-2-1 avec bips, Jason part
(`depart: 4.1`). **Pas de ralenti** (refusé) ; court arrêt sur image + flash à chaque Lucia mangée, coups
de zoom sur les événements, bord rouge qui pulse quand Lucia est proche.
**Jason doit galérer mais réussir** (satisfaisant) : pas de trajet tracé, il va vers chaque clé puis la
prison en évitant Lucia (demi-tours, détours) ; une Lucia est **gardienne** (`case:` = départ près de la 1re
clé, `garde: N` = elle ne fonce que s'il est à moins de N cases de son but, sinon elle fait les cent pas devant
la clé ou la prison). `--regler` (≈ 5 min ; ajouter une graine en 3e argument de regler.js pour lancer
plusieurs recherches en parallèle) exige `froles_min` frôlements (< 1,5 case) et `duree_partie`, note les
frôlements dans chaque tiers, une frayeur avant chaque cadenas, les Lucia mangées, et pénalise les
allers-retours sur place et les trous sans action.
- Niveaux : `labyrinthes.yaml` (labyrinthe en texte, trajet du héros par étapes, réglages de poursuite).
- `python3 moteur/labyrinthe/build.py NN --apercu` → `sorties/apercus/labyrinthe-NN.png` ;
  `build.py NN` → `sorties/labyrinthe-NN.mp4` (≈ 3 min pour 1 min de vidéo) ; `--force`.
- Les poursuivantes jouent toutes seules (plus court chemin) : après un changement de labyrinthe ou de
  trajet, `build.py NN --regler` cherche des réglages où il est frôlé sans être attrapé et mange une
  poursuivante ; recopier le bloc `poursuite` affiché.
- Têtes : `assets/labyrinthe/heros.png`, `poursuivante.png`, `prisonniere.png` (détourées depuis les
  `*-source.jpg` envoyées par l'utilisateur). Une autre tête : `heros: autre-nom` dans le bloc.
- Moteur : `moteur/labyrinthe/sim.js` (simulation), `jeu.html` (dessin), `rendu.js`, `build.py`
  (sons et petite musique chiptune synthétisés, libres de droits).

## Plus tard
Publication automatique YouTube (puis TikTok).
