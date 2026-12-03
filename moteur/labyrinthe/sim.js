// Simulation déterministe de la course-poursuite dans le labyrinthe (même code dans Node et dans la page).
// Le héros va d'étape en étape (clé, prison…) mais réagit aux poursuivantes : il évite les couloirs où
// elles arrivent, fait demi-tour quand l'une lui barre la route, se sert des super-pastilles quand il est coincé.
// Les poursuivantes le chassent toutes seules (plus court chemin vers lui, ou vers là où il va pour l'embusquée).
// simulate(niveau) → { frames (120 i/s), pastilles mangées, événements, temps clés }.
(function (root) {
  const DIRS = [[-1, 0], [0, -1], [1, 0], [0, 1]];          // haut, gauche, bas, droite (ordre de préférence)
  const key = (r, c) => r * 100 + c;

  function grille(lignes) {
    const g = lignes.map(l => l.split(''));
    const H = g.length, W = g[0].length, find = ch => {
      const out = []; g.forEach((l, r) => l.forEach((v, c) => { if (v === ch) out.push([r, c]); })); return out;
    };
    const heros = (r, c) => r >= 0 && r < H && c >= 0 && c < W && '.oK P'.includes(g[r][c]);
    const chasse = (r, c, maison) => r >= 0 && r < H && c >= 0 && c < W && ('.oK P'.includes(g[r][c]) || (maison && '-G'.includes(g[r][c])));
    return { g, H, W, find, heros, chasse };
  }

  // distances (BFS) depuis une case, avec une fonction de passage
  function bfs(G, src, pass) {
    const d = new Map([[key(...src), 0]]), q = [src];
    for (let i = 0; i < q.length; i++) {
      const [r, c] = q[i], k = d.get(key(r, c));
      for (const [dr, dc] of DIRS) {
        const n = [r + dr, c + dc];
        if (pass(...n) && !d.has(key(...n))) { d.set(key(...n), k + 1); q.push(n); }
      }
    }
    return d;
  }
  function chemin(G, a, b, pass0) {
    const pass = (r, c) => pass0(r, c) || (r === a[0] && c === a[1]);
    const d = bfs(G, b, pass), out = [a];
    let cur = a;
    if (!d.has(key(...a))) throw new Error(`pas de chemin ${a} → ${b}`);
    while (cur[0] !== b[0] || cur[1] !== b[1]) {
      const k = d.get(key(...cur));
      for (const [dr, dc] of DIRS) {
        const n = [cur[0] + dr, cur[1] + dc];
        if (d.get(key(...n)) === k - 1) { cur = n; break; }
      }
      out.push(cur);
    }
    return out;
  }

  function rng(seed) { let s = seed >>> 0 || 1; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }

  function simulate(N) {
    const G = grille(N.labyrinthe), P = N.poursuite || {};
    const FPS = 120, SUB = 1, dt = 1 / (FPS * SUB);   // une image de simulation tous les 1/120 s (pour les ralentis)
    const rand = rng(P.graine || 1);
    const start = G.find('P')[0], barreaux = G.find('=')[0];
    const cles = (N.cles || G.find('K')).map(c => ({ r: c[0], c: c[1], apparait: null, prise: null, livree: null }));
    const cle = [cles[0].r, cles[0].c];
    const portePrison = [barreaux[0] + 1, barreaux[1]];
    const maison = G.find('G'), porteMaison = G.find('-')[0];
    const sortieMaison = [porteMaison[0] - 1, porteMaison[1]];
    const pastilles = new Map(), super_ = new Set();
    G.g.forEach((l, r) => l.forEach((v, c) => {
      if (v === '.' || v === 'o') pastilles.set(key(r, c), { r, c, gros: v === 'o', mangee: null });
      if (v === 'o') super_.add(key(r, c));
    }));

    // étapes du héros
    // chaque « cle » vise la clé suivante (dans l'ordre de « cles ») ; chaque « prison » y dépose la clé (un cadenas saute)
    let nCle = 0;
    const etapes = (N.trajet || ['cle', 'prison']).map(e => e === 'cle' ? [cles[nCle].r, cles[nCle++].c] : e === 'prison' ? portePrison : e);
    const nbCadenas = cles.length;
    cles[0].apparait = 0;
    const distEtape = etapes.map(c => bfs(G, c, G.heros));
    const trajet = [start];                                   // cases réellement parcourues

    const vH = P.vitesse_heros || 5, tDepart = N.depart || 2.6;
    const H = { from: start, to: start, p: 0, x: start[1], y: start[0], dir: [0, 0], cle: false, prises: 0, livrees: 0, fini: false, etape: 0, dernierDemi: -9 };
    const lahead = P.anticipation || 4;
    const poursuivantes = (P.poursuivantes || [{ sortie: 0.5 }, { sortie: 3 }]).map((o, j) => {
      const m = o.case || maison[Math.min(j * 2, maison.length - 1)];   // « case » : commence hors de la maison
      return { j, mode: 'maison', dehors: !!o.case, sortie: tDepart + o.sortie, vit: vH * (o.vitesse || 0.9), embusque: !!o.embusque, garde: o.garde || 0,
        from: m, to: m, p: 0, x: m[1], y: m[0], dir: [0, 0], peur: 0, vol: null, aleat: o.aleat || 0 };
    });

    const ev = [], frames = [];
    let t = 0, tPeur = -1, tOuvre = null, combo = 0, score = 0, lastFrole = -9;
    const dureePeur = P.duree_peur || 6;
    const finSim = N.duree_max || 80;

    // ---- choix du héros à chaque carrefour ----
    const prudence = P.prudence ?? 1, hesite = P.hesitation ?? 0.3;
    function risque(d) { return d <= 1 ? 60 : d === 2 ? 14 : d === 3 ? 5 : d === 4 ? 1.5 : 0; }
    function decideHeros() {
      const [r, c] = H.from, dg = distEtape[H.etape];
      const chasseuses = poursuivantes.filter(E => E.mode === 'chasse').map(E => bfs(G, E.to, (a, b) => G.chasse(a, b, false)));
      const peureuses = poursuivantes.filter(E => E.mode === 'peur').map(E => bfs(G, E.to, (a, b) => G.chasse(a, b, false)));
      const procheIci = Math.min(99, ...chasseuses.map(d => d.get(key(r, c)) ?? 99));
      let best = null, bs = Infinity;
      for (const [dr, dc] of DIRS) {
        const n = [r + dr, c + dc], k = key(...n);
        if (!G.heros(...n)) continue;
        let s = dg.get(k) ?? 99;
        for (const d of chasseuses) s += prudence * risque(d.get(k) ?? 99);
        for (const d of peureuses) if ((d.get(k) ?? 99) <= 3) s -= 2;
        const pa = pastilles.get(k);
        if (super_.has(k) && pa && pa.mangee === null && !(n[0] === etapes[H.etape][0] && n[1] === etapes[H.etape][1])) s += procheIci <= 4 ? -4 : 8;
        if (dr === -H.dir[0] && dc === -H.dir[1] && (H.dir[0] || H.dir[1])) s += t - H.dernierDemi < 1.2 ? 9 : 1.5;   // pas d'aller-retour sur place
        s += rand() * hesite;
        if (s < bs) { bs = s; best = n; }
      }
      return best;
    }
    // case que vise l'embusquée : quelques cases devant le héros sur son chemin vers l'étape en cours
    function devantHeros() {
      const dg = distEtape[Math.min(H.etape, etapes.length - 1)];
      let cur = H.to;
      for (let i = 0; i < lahead; i++) {
        const k = dg.get(key(...cur)); if (!k) break;
        for (const [dr, dc] of DIRS) { const n = [cur[0] + dr, cur[1] + dc]; if (dg.get(key(...n)) === k - 1) { cur = n; break; } }
      }
      return cur;
    }

    function decide(E, cible, fuir, demiOk = false) {
      const [r, c] = E.to, opts = [];
      for (const [dr, dc] of DIRS) {
        const n = [r + dr, c + dc];
        const pass = G.chasse(n[0], n[1], E.mode === 'sortie' || E.mode === 'retour');
        if (!pass) continue;
        const demi = dr === -E.dir[0] && dc === -E.dir[1] && (E.dir[0] || E.dir[1]);
        opts.push({ n, d: [dr, dc], demi });
      }
      let ok = demiOk ? opts : opts.filter(o => !o.demi); if (!ok.length) ok = opts;
      const dist = bfs(G, cible, (a, b) => G.chasse(a, b, E.mode === 'sortie' || E.mode === 'retour'));
      let best = null, bs = Infinity;
      for (const o of ok) {
        let s = dist.has(key(...o.n)) ? dist.get(key(...o.n)) : 999;
        if (fuir) s = -s;
        s += rand() * (E.aleat || 0) + rand() * 1e-3;
        if (s < bs) { bs = s; best = o; }
      }
      return best;
    }

    for (let f = 0; t < finSim; f++) {
      for (let s = 0; s < SUB; s++, t += dt) {
        // ---- héros ----
        if (t >= tDepart && !H.fini) {
          if (H.dir[0] === 0 && H.dir[1] === 0) { H.to = decideHeros(); H.dir = [H.to[0] - H.from[0], H.to[1] - H.from[1]]; }
          // demi-tour en plein couloir si une poursuivante arrive en face
          if (t - H.dernierDemi > 0.45) for (const E of poursuivantes) {
            if (E.mode !== 'chasse') continue;
            const vx = E.x - H.x, vy = E.y - H.y, d = Math.hypot(vx, vy);
            if (d < 1.7 && d > 0.01 && (vx * H.dir[1] + vy * H.dir[0]) / d > 0.75) {
              [H.from, H.to] = [H.to, H.from]; H.p = 1 - H.p; H.dir = [-H.dir[0], -H.dir[1]];
              H.dernierDemi = t; ev.push({ t, type: 'demitour', j: E.j }); break;
            }
          }
          H.p += vH * dt;
          while (H.p >= 1) {
            H.p -= 1;
            H.from = H.to; trajet.push(H.from);
            const [r, c] = H.from, k = key(r, c);
            const pa = pastilles.get(k);
            if (pa && pa.mangee === null) {
              pa.mangee = t; score += pa.gros ? 50 : 10;
              ev.push({ t, type: pa.gros ? 'super' : 'pastille', r, c });
              if (pa.gros) {
                tPeur = t; combo = 0;
                for (const E of poursuivantes) if (E.mode === 'chasse' || E.mode === 'peur') {
                  E.mode = 'peur'; E.peur = t + dureePeur;
                  [E.from, E.to] = [E.to, E.from]; E.p = 1 - E.p; E.dir = [-E.dir[0], -E.dir[1]];
                }
              }
            }
            const K = cles[H.prises];
            if (K && K.apparait !== null && K.prise === null && r === K.r && c === K.c && !H.cle) {
              H.cle = true; K.prise = t; H.prises++; score += 100; ev.push({ t, type: 'cle', r, c, n: H.prises });
            }
            const but = etapes[H.etape];
            if (r === but[0] && c === but[1] && (etapes[H.etape] !== portePrison || H.cle)) {
              H.etape++;
              if (etapes[H.etape - 1] === portePrison) {             // un cadenas saute
                H.cle = false; cles[H.livrees].livree = t; H.livrees++; score += 500;
                ev.push({ t, type: 'cadenas', n: H.livrees, reste: nbCadenas - H.livrees });
                if (cles[H.livrees]) cles[H.livrees].apparait = t + 0.3;
              }
              if (H.etape >= etapes.length) {
                H.fini = true; H.p = 0; H.to = H.from;
                if (H.livrees >= nbCadenas) { tOuvre = t; ev.push({ t, type: 'ouvre', r, c }); }
                break;
              }
            }
            H.to = decideHeros();
            const nd = [H.to[0] - H.from[0], H.to[1] - H.from[1]];
            if (nd[0] === -H.dir[0] && nd[1] === -H.dir[1] && t - H.dernierDemi > 0.45) { H.dernierDemi = t; ev.push({ t, type: 'demitour' }); }
            H.dir = nd;
          }
          H.y = H.from[0] + (H.to[0] - H.from[0]) * H.p; H.x = H.from[1] + (H.to[1] - H.from[1]) * H.p;
        }
        if (tOuvre !== null) continue;          // tout s'arrête quand la prison s'ouvre
        // ---- poursuivantes ----
        for (const E of poursuivantes) {
          if (E.mode === 'maison') { if (t >= E.sortie) { E.mode = E.dehors ? 'chasse' : 'sortie'; E.dehors = false; } else continue; }
          if (E.mode === 'vole') {
            const k = Math.min(1, (t - E.vol.t0) / E.vol.d);
            const e = k < .5 ? 2 * k * k : 1 - Math.pow(-2 * k + 2, 2) / 2;
            E.x = E.vol.x0 + (E.vol.x1 - E.vol.x0) * e; E.y = E.vol.y0 + (E.vol.y1 - E.vol.y0) * e;
            if (k >= 1) { E.mode = 'maison'; E.sortie = t + (P.retour_maison || 1.2); E.from = E.to = E.vol.m; E.p = 0; E.dir = [0, 0]; }
            continue;
          }
          if (E.mode === 'peur' && t >= E.peur) E.mode = 'chasse';
          const v = E.mode === 'peur' ? E.vit * (P.vitesse_peur || 0.55) : E.mode === 'sortie' ? 3 : E.vit;
          E.p += v * dt;
          while (E.p >= 1) {
            E.p -= 1; E.from = E.to;
            if (E.mode === 'sortie' && E.from[0] === sortieMaison[0] && E.from[1] === sortieMaison[1]) E.mode = tPeur >= 0 && t < tPeur + dureePeur && false ? 'peur' : 'chasse';
            let cible, monte = false;
            if (E.mode === 'sortie') cible = sortieMaison;
            else if (E.garde && H.etape < etapes.length) {
              // gardienne : reste près de la clé puis de la prison, ne fonce que si le héros s'approche
              const but = etapes[H.etape], dh = distEtape[H.etape].get(key(...H.to)) ?? 99;
              cible = dh <= E.garde ? H.to : but; monte = dh > E.garde;   // fait les cent pas devant l'étape
            }
            else if (E.embusque) cible = devantHeros();
            else cible = H.to;
            const o = decide(E, cible, E.mode === 'peur', monte);
            if (!o) { E.to = E.from; E.p = 0; break; }
            E.to = o.n; E.dir = o.d;
          }
          E.y = E.from[0] + (E.to[0] - E.from[0]) * E.p; E.x = E.from[1] + (E.to[1] - E.from[1]) * E.p;
          // ---- contact ----
          const d = Math.hypot(E.x - H.x, E.y - H.y);
          if (E.mode === 'peur' && d < 0.7) {
            combo++; const pts = 200 * combo; score += pts;
            const m = maison[Math.min(E.j * 2, maison.length - 1)];
            E.mode = 'vole'; E.vol = { t0: t, d: 0.9, x0: E.x, y0: E.y, x1: m[1], y1: m[0], m };
            ev.push({ t, type: 'mange', x: E.x, y: E.y, pts, j: E.j });
          } else if (E.mode === 'chasse' && d < 0.62) {
            ev.push({ t, type: 'attrape', j: E.j, d });
          } else if (E.mode === 'chasse' && d < (P.frole || 1.5) && t - lastFrole > 1.2) {
            lastFrole = t; ev.push({ t, type: 'frole', j: E.j, d });
          }
        }
      }
      frames.push({
        h: { x: H.x, y: H.y, dx: H.dir[1], dy: H.dir[0], cle: H.cle, bouge: t >= tDepart && !H.fini },
        g: poursuivantes.map(E => ({ x: E.x, y: E.y, mode: E.mode, peur: E.mode === 'peur' ? E.peur - t : 0, dx: E.dir[1], dy: E.dir[0] })),
        score,
      });
      if (tOuvre !== null && t > tOuvre + 0.05) break;
    }
    const minDist = (() => {
      // distance mini héros-poursuivante (mode chasse) pour le réglage
      let m = Infinity;
      for (const fr of frames) for (const g of fr.g) if (g.mode === 'chasse') m = Math.min(m, Math.hypot(g.x - fr.h.x, g.y - fr.h.y));
      return m;
    })();
    return {
      frames, fps: FPS, events: ev, trajet, tOuvre, tDepart, minDist,
      pastilles: [...pastilles.values()], cle, cles, barreaux, portePrison, W: G.W, H: G.H, grille: G.g,
      prison: G.find('C'), maison,
    };
  }

  const api = { simulate };
  if (typeof module !== 'undefined') module.exports = api; else root.Labyrinthe = api;
})(this);
