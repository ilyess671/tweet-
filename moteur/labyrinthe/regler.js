// Cherche des réglages de poursuite qui donnent une partie spectaculaire : jamais attrapé, mais frôlé
// plusieurs fois, une poursuivante mangée grâce à la super-pastille, et un frôlement juste avant.
// Usage : node moteur/labyrinthe/regler.js <niveau.json> [essais]   → affiche le bloc « poursuite » à copier.
const fs = require('fs');
const { simulate } = require('./sim.js');
const N = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const essais = Number(process.argv[3] || 3000);
let s = 12345; const R = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296);
const pick = (a, b) => a + (b - a) * R();
const round = (x, k = 2) => Math.round(x * 10 ** k) / 10 ** k;

function note(r) {
  const ev = r.events;
  if (ev.some(e => e.type === 'attrape')) return -1;
  if (r.tOuvre === null) return -1;
  const manges = ev.filter(e => e.type === 'mange').length;
  if (!manges) return -1;
  const sup = ev.find(e => e.type === 'super');
  const froles = ev.filter(e => e.type === 'frole');
  let sc = Math.min(froles.length, 5) * 2 + manges * 3;
  if (froles.some(f => sup && f.t < sup.t && sup.t - f.t < 1.6)) sc += 4;     // frôlée juste avant la super-pastille
  if (froles.some(f => f.t > (sup ? sup.t + 6 : 99))) sc += 2;                // encore une frayeur après la peur
  sc += Math.max(0, 1.1 - Math.abs(r.minDist - 0.85)) * 3;                     // passer très près sans contact
  // rythme TikTok : du danger tout de suite, puis jamais plus de ~3 s sans action
  const forts = [r.tDepart, ...ev.filter(e => ['frole', 'cle', 'super', 'mange'].includes(e.type)).map(e => e.t), r.tOuvre].sort((a, b) => a - b);
  let trou = 0; for (let i = 1; i < forts.length; i++) trou = Math.max(trou, forts[i] - forts[i - 1]);
  sc -= Math.max(0, trou - 3) * 2.5;
  if (froles.length && froles[0].t - r.tDepart < 3) sc += 4;
  return sc;
}

const trouMax = r => { const f = [r.tDepart, ...r.events.filter(e => ['frole', 'cle', 'super', 'mange'].includes(e.type)).map(e => e.t), r.tOuvre].sort((a, b) => a - b);
  let m = 0; for (let i = 1; i < f.length; i++) m = Math.max(m, f[i] - f[i - 1]); return m; };
let best = null;
for (let i = 0; i < essais; i++) {
  const P = {
    vitesse_heros: N.poursuite?.vitesse_heros || 5,
    anticipation: Math.floor(pick(2, 7)), duree_peur: N.poursuite?.duree_peur || 6, graine: Math.floor(pick(1, 1e6)),
    poursuivantes: [
      { sortie: round(pick(0, 1)), vitesse: round(pick(0.82, 0.97)), aleat: round(pick(0, 2)) },
      { sortie: round(pick(0.3, 3)), vitesse: round(pick(0.82, 0.97)), embusque: R() < 0.7, aleat: round(pick(0, 2)) },
    ],
  };
  const r = simulate({ ...N, poursuite: P });
  const sc = note(r);
  if (sc > (best?.sc ?? -1)) {
    best = { sc, P, r };
    console.error(`essai ${i} note ${sc.toFixed(2)} ouvre ${r.tOuvre?.toFixed(1)} min ${r.minDist.toFixed(2)} ` +
      `trou ${trouMax(r).toFixed(1)} ` + r.events.filter(e => e.type !== 'pastille').map(e => `${e.type}@${e.t.toFixed(1)}`).join(' '));
  }
}
if (!best) { console.error('aucun réglage trouvé : changer le trajet'); process.exit(1); }
console.log(JSON.stringify(best.P));
