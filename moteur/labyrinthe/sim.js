// Simulation déterministe de la course-poursuite dans le labyrinthe (même code dans Node et dans la page).
// Le héros suit un trajet écrit à la main (étapes), les poursuivantes le chassent toutes seules
// (plus court chemin vers lui, ou vers l'endroit où il va pour l'embusquée).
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
    const start = G.find('P')[0], cle = G.find('K')[0], barreaux = G.find('=')[0];
    const portePrison = [barreaux[0] + 1, barreaux[1]];
    const maison = G.find('G'), porteMaison = G.find('-')[0];
    const sortieMaison = [porteMaison[0] - 1, porteMaison[1]];
    const pastilles = new Map(), super_ = new Set();
    G.g.forEach((l, r) => l.forEach((v, c) => {
      if (v === '.' || v === 'o') pastilles.set(key(r, c), { r, c, gros: v === 'o', mangee: null });
      if (v === 'o') super_.add(key(r, c));
    }));

    // trajet du héros : étapes reliées par le plus court chemin (en évitant les super-pastilles non visées)
    const evite = (r, c) => G.heros(r, c);
    let trajet = [start];
    for (const e of N.trajet) {
      const cible = e === 'cle' ? cle : e === 'prison' ? portePrison : e;
      const passe = (r, c) => evite(r, c) && (!super_.has(key(r, c)) || (r === cible[0] && c === cible[1]));
      trajet = trajet.concat(chemin(G, trajet[trajet.length - 1], cible, passe).slice(1));
    }

    const vH = P.vitesse_heros || 5, tDepart = N.depart || 2.6;
    const H = { from: start, to: start, p: 0, i: 0, x: start[1], y: start[0], dir: [0, 1], cle: false, fini: false };
    const lahead = P.anticipation || 4;
    const poursuivantes = (P.poursuivantes || [{ sortie: 0.5 }, { sortie: 3 }]).map((o, j) => {
      const m = maison[Math.min(j * 2, maison.length - 1)];
      return { j, mode: 'maison', sortie: tDepart + o.sortie, vit: vH * (o.vitesse || 0.9), embusque: !!o.embusque,
        from: m, to: m, p: 0, x: m[1], y: m[0], dir: [0, 0], peur: 0, vol: null, aleat: o.aleat || 0 };
    });

    const ev = [], frames = [];
    let t = 0, tPeur = -1, tOuvre = null, combo = 0, score = 0, lastFrole = -9;
    const dureePeur = P.duree_peur || 6;
    const finSim = N.duree_max || 40;

    function decide(E, cible, fuir) {
      const [r, c] = E.to, opts = [];
      for (const [dr, dc] of DIRS) {
        const n = [r + dr, c + dc];
        const pass = G.chasse(n[0], n[1], E.mode === 'sortie' || E.mode === 'retour');
        if (!pass) continue;
        const demi = dr === -E.dir[0] && dc === -E.dir[1] && (E.dir[0] || E.dir[1]);
        opts.push({ n, d: [dr, dc], demi });
      }
      let ok = opts.filter(o => !o.demi); if (!ok.length) ok = opts;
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
          H.p += vH * dt;
          while (H.p >= 1) {
            H.p -= 1; H.i++;
            H.from = trajet[H.i];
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
            if (r === cle[0] && c === cle[1] && !H.cle) { H.cle = true; ev.push({ t, type: 'cle', r, c }); }
            if (H.i >= trajet.length - 1) {
              H.fini = true; H.p = 0; H.to = H.from;
              if (H.cle) { tOuvre = t; ev.push({ t, type: 'ouvre', r, c }); }
              break;
            }
            H.to = trajet[H.i + 1];
            H.dir = [H.to[0] - H.from[0], H.to[1] - H.from[1]];
          }
          H.y = H.from[0] + (H.to[0] - H.from[0]) * H.p; H.x = H.from[1] + (H.to[1] - H.from[1]) * H.p;
        }
        if (tOuvre !== null) continue;          // tout s'arrête quand la prison s'ouvre
        // ---- poursuivantes ----
        for (const E of poursuivantes) {
          if (E.mode === 'maison') { if (t >= E.sortie) { E.mode = 'sortie'; } else continue; }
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
            let cible;
            if (E.mode === 'sortie') cible = sortieMaison;
            else if (E.embusque) cible = trajet[Math.min(trajet.length - 1, H.i + lahead)];
            else cible = H.to;
            const o = decide(E, cible, E.mode === 'peur');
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
          } else if (E.mode === 'chasse' && d < (P.frole || 1.25) && t - lastFrole > 1.5) {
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
      pastilles: [...pastilles.values()], cle, barreaux, portePrison, W: G.W, H: G.H, grille: G.g,
      prison: G.find('C'), maison,
    };
  }

  const api = { simulate };
  if (typeof module !== 'undefined') module.exports = api; else root.Labyrinthe = api;
})(this);
