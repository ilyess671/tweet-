// Cherche des réglages de poursuite qui donnent une partie où Jason galère vraiment : demi-tours,
// frôlements à répétition, coincé, une frayeur juste avant la prison… mais jamais attrapé, et sans temps mort.
// Usage : node moteur/labyrinthe/regler.js <niveau.json> [essais]   → affiche le bloc « poursuite » à copier.
const fs = require('fs');
const { simulate } = require('./sim.js');
const N = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const essais = Number(process.argv[3] || 3000);
let s = Number(process.argv[4] || 12345); const R = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
const pick = (a, b) => a + (b - a) * R();
const round = (x, k = 2) => Math.round(x * 10 ** k) / 10 ** k;
const FORTS = ['frole', 'demitour', 'cle', 'super', 'mange', 'cadenas'];

function trouMax(r) {
  const f = [r.tDepart, ...r.events.filter(e => FORTS.includes(e.type)).map(e => e.t), r.tOuvre].sort((a, b) => a - b);
  let m = 0; for (let i = 1; i < f.length; i++) m = Math.max(m, f[i] - f[i - 1]); return m;
}

function note(r) {
  const ev = r.events, n = type => ev.filter(e => e.type === type).length;
  if (n('attrape') || r.tOuvre === null) return -1;
  const duree = r.tOuvre - r.tDepart;
  const [dmin, dmax] = N.duree_partie || [14, 22];
  if (duree < dmin || duree > dmax) return -1;
  const froles = ev.filter(e => e.type === 'frole');
  if (froles.length < (N.froles_min ?? 3)) return -1;
  const long = duree / 15;                                                        // barème proportionnel à la durée
  let sc = Math.min(froles.length, 8 * long) * 3 + Math.min(n('demitour'), 6 * long) + Math.min(n('mange'), 3) * 3;
  sc -= Math.max(0, n('demitour') - 10 * long) * 1.5;                           // pas d'hésitation sans fin
  const demis = ev.filter(e => e.type === 'demitour').map(e => e.t);
  for (let i = 1; i < demis.length; i++) if (demis[i] - demis[i - 1] < 0.9) sc -= 3;   // hésitation sur place
  for (let k = 0; k < 3; k++) {                                                  // des frôlements dans chaque tiers
    const a = r.tDepart + duree * k / 3, b = r.tDepart + duree * (k + 1) / 3;
    if (!froles.some(f => f.t >= a && f.t < b)) sc -= 8;
  }
  for (const c of ev.filter(e => e.type === 'cadenas'))                         // frayeur juste avant chaque cadenas
    if (froles.some(f => f.t < c.t && c.t - f.t < 2.5)) sc += 4;
  if (froles.length && froles[0].t - r.tDepart < 3) sc += 3;                     // danger tout de suite
  sc -= Math.max(0, trouMax(r) - 2.8) * 3;                                       // pas de temps mort
  sc += Math.max(0, 1 - Math.abs(r.minDist - 0.8)) * 2;                          // très près sans contact
  return sc;
}

let best = null;
for (let i = 0; i < essais; i++) {
  const P = {
    vitesse_heros: N.poursuite?.vitesse_heros || 6,
    anticipation: Math.floor(pick(2, 7)), duree_peur: round(pick(2, 4), 1), graine: Math.floor(pick(1, 1e6)),
    prudence: round(pick(0.8, 2.5)), hesitation: round(pick(0, 1.2)),
    poursuivantes: [
      { sortie: round(pick(0, 1)), vitesse: round(pick(0.92, 1.1)), embusque: R() < 0.5, aleat: round(pick(0, 1.5)) },
      // la gardienne commence près de la clé (cases candidates dans le bloc : gardes_possibles)
      { sortie: round(pick(0, 1)), case: (N.gardes_possibles || [[20, 2]])[Math.floor(pick(0, (N.gardes_possibles || [0]).length))],
        vitesse: round(pick(0.85, 1.05)), garde: Math.floor(pick(3, 9)), aleat: round(pick(0, 1.5)) },
    ],
  };
  const r = simulate({ ...N, poursuite: P });
  const sc = note(r);
  if (sc > (best?.sc ?? -1)) {
    best = { sc, P, r };
    const c = type => r.events.filter(e => e.type === type).length;
    console.error(`essai ${i} note ${sc.toFixed(1)} partie ${(r.tOuvre - r.tDepart).toFixed(1)} s, ${c('frole')} frôlements, ` +
      `${c('demitour')} demi-tours, trou max ${trouMax(r).toFixed(1)} s, min ${r.minDist.toFixed(2)} : ` +
      r.events.filter(e => e.type !== 'pastille').map(e => `${e.type}@${e.t.toFixed(1)}`).join(' '));
  }
}
if (!best) { console.error('aucun réglage trouvé : changer les étapes ou la durée'); process.exit(1); }
console.log(JSON.stringify(best.P));
