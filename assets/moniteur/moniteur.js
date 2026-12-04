// Mascotte « Le Moniteur » (moniteur d'auto-école blasé) — dessin vectoriel, 300×300.
// moniteur(expr, bouche) renvoie un <svg>. expr : neutre, suspicieux, reflechit, note, choque, rire, facepalm, clin.
// bouche : 0 = fermée … 1 = grande ouverte (pour la synchro avec la voix).
(function (g) {
  const SK = '#e9b48a', SKD = '#cf9466', HAIR = '#4a2c1c', CAP = '#ff2d55', CAPD = '#d81b45', POLO = '#16b8b0', POLOD = '#0f8f89', INK = '#2a1a12';

  function yeux(e) {
    const L = 122, R = 178, Y = 150;
    const blanc = (x, ry = 15) => `<ellipse cx="${x}" cy="${Y}" rx="13" ry="${ry}" fill="#fff" stroke="${INK}" stroke-width="3"/>`;
    const pup = (x, dx = 0, dy = 0, r = 6) => `<circle cx="${x + dx}" cy="${Y + dy}" r="${r}" fill="${INK}"/><circle cx="${x + dx - 2}" cy="${Y + dy - 2}" r="1.8" fill="#fff"/>`;
    switch (e) {
      case 'suspicieux': return `${blanc(L, 8)}${blanc(R, 8)}${pup(L, 4, 0, 5)}${pup(R, 4, 0, 5)}
        <path d="M${L - 14} ${Y - 8}h28M${R - 14} ${Y - 8}h28" stroke="${SKD}" stroke-width="5" stroke-linecap="round"/>`;
      case 'reflechit': return `${blanc(L)}${blanc(R)}${pup(L, -3, -6)}${pup(R, -3, -6)}`;
      case 'note': return `${blanc(L, 11)}${blanc(R, 11)}${pup(L, -2, 6, 5)}${pup(R, -2, 6, 5)}`;
      case 'choque': return `${blanc(L, 19)}${blanc(R, 19)}${pup(L, 0, 0, 4)}${pup(R, 0, 0, 4)}`;
      case 'rire': return `<path d="M${L - 12} ${Y + 3}q12 -14 24 0M${R - 12} ${Y + 3}q12 -14 24 0" fill="none" stroke="${INK}" stroke-width="4.5" stroke-linecap="round"/>
        <path d="M${L - 16} ${Y + 10}q-6 10 -2 18q6 -4 2 -18zM${R + 16} ${Y + 10}q6 10 2 18q-6 -4 -2 -18z" fill="#7fd3ff" stroke="#2a7bff" stroke-width="1.5"/>`;
      case 'facepalm': return `<path d="M${R - 12} ${Y}q12 6 24 0" fill="none" stroke="${INK}" stroke-width="4.5" stroke-linecap="round"/>`;
      case 'clin': return `${blanc(L)}${pup(L)}<path d="M${R - 12} ${Y + 2}q12 -10 24 0" fill="none" stroke="${INK}" stroke-width="4.5" stroke-linecap="round"/>`;
      default: return `${blanc(L)}${blanc(R)}${pup(L)}${pup(R)}`;
    }
  }
  function sourcils(e) {
    const s = (d) => `<path d="${d}" fill="none" stroke="${HAIR}" stroke-width="8" stroke-linecap="round"/>`;
    switch (e) {
      case 'suspicieux': return s('M106 128 l30 6') + s('M164 122 l30 -8');
      case 'reflechit': return s('M106 126 l30 -4') + s('M164 120 l30 4');
      case 'choque': return s('M106 118 q15 -10 30 0') + s('M164 118 q15 -10 30 0');
      case 'rire': return s('M106 126 q15 -8 30 0') + s('M164 126 q15 -8 30 0');
      case 'facepalm': return s('M164 128 l30 -6');
      case 'clin': return s('M106 126 q15 -8 30 0') + s('M164 132 l30 -2');
      case 'note': return s('M106 130 l30 2') + s('M164 132 l30 -2');
      default: return s('M106 128 q15 -6 30 0') + s('M164 128 q15 -6 30 0');
    }
  }
  function bouche(e, o) {
    const ouv = (w, h) => `<path d="M${150 - w} 190 q${w} ${h * 2 + 6} ${2 * w} 0 z" fill="#7a1f2b" stroke="${INK}" stroke-width="3.5" stroke-linejoin="round"/>
      <path d="M${150 - w * 0.55} ${190 + h * 0.95} q${w * 0.55} -8 ${w * 1.1} 0" fill="#ff7a8a"/>`;
    switch (e) {
      case 'choque': return `<ellipse cx="150" cy="198" rx="${11 + 4 * o}" ry="${14 + 6 * o}" fill="#7a1f2b" stroke="${INK}" stroke-width="3.5"/>`;
      case 'rire': return ouv(26, 12 + 6 * o);
      case 'suspicieux': return o > .25 ? ouv(12, 4 + 8 * o) : `<path d="M136 194 q10 -4 26 2" fill="none" stroke="${INK}" stroke-width="4" stroke-linecap="round"/>`;
      case 'facepalm': return o > .25 ? ouv(13, 4 + 8 * o) : `<path d="M136 196 q14 -8 28 0" fill="none" stroke="${INK}" stroke-width="4" stroke-linecap="round"/>`;
      case 'clin': return o > .25 ? ouv(18, 5 + 8 * o) : `<path d="M132 190 q20 16 38 -2" fill="none" stroke="${INK}" stroke-width="4" stroke-linecap="round"/>`;
      default: return o > .25 ? ouv(16, 4 + 10 * o) : `<path d="M136 194 q14 6 28 0" fill="none" stroke="${INK}" stroke-width="4" stroke-linecap="round"/>`;
    }
  }
  const moustache = `<path d="M150 178 q-14 -10 -32 -2 q-8 4 -6 12 q16 -6 38 -4 z M150 178 q14 -10 32 -2 q8 4 6 12 q-16 -6 -38 -4 z" fill="${HAIR}" stroke="${INK}" stroke-width="2.5" stroke-linejoin="round"/>`;
  function bras(e) {
    const main = (x, y, r = 0) => `<g transform="translate(${x} ${y}) rotate(${r})"><ellipse cx="0" cy="0" rx="17" ry="15" fill="${SK}" stroke="${INK}" stroke-width="3"/>
      <path d="M-10 -6 q-8 -6 -4 -14 M-2 -10 q-2 -10 6 -12" fill="none" stroke="${INK}" stroke-width="2.5" stroke-linecap="round"/></g>`;
    switch (e) {
      case 'reflechit': return `<path d="M214 300 q6 -50 -30 -72" stroke="${POLO}" stroke-width="26" fill="none" stroke-linecap="round"/>${main(170, 228, -30)}`;
      case 'note': return `<g transform="translate(60 205) rotate(-10)"><rect x="0" y="0" width="70" height="88" rx="8" fill="#c58a52" stroke="${INK}" stroke-width="3"/>
          <rect x="8" y="12" width="54" height="70" rx="3" fill="#fff"/><rect x="24" y="-6" width="22" height="12" rx="3" fill="#9aa3ad" stroke="${INK}" stroke-width="2"/>
          <path d="M14 28h40M14 40h40M14 52h28" stroke="#c9cfd6" stroke-width="3"/><path d="M16 64l8 8l14 -16" stroke="#16b85c" stroke-width="4" fill="none" stroke-linecap="round"/></g>
          <g transform="translate(150 255) rotate(-35)"><rect x="-4" y="-34" width="8" height="40" rx="3" fill="#ffc400" stroke="${INK}" stroke-width="2.5"/></g>${main(146, 262)}`;
      case 'facepalm': return `<path d="M80 300 q-10 -80 40 -150" stroke="${POLO}" stroke-width="26" fill="none" stroke-linecap="round"/>
          <g transform="translate(122 140) rotate(15)"><ellipse cx="0" cy="0" rx="30" ry="24" fill="${SK}" stroke="${INK}" stroke-width="3.5"/>
          <path d="M-20 -14v-20M-6 -20v-24M8 -20v-22M20 -14v-16" stroke="${SK}" stroke-width="12" stroke-linecap="round"/>
          <path d="M-20 -14v-20M-6 -20v-24M8 -20v-22M20 -14v-16" stroke="${INK}" stroke-width="3" stroke-linecap="round" opacity=".35"/></g>`;
      case 'clin': return `<path d="M232 300 q14 -50 -2 -84" stroke="${POLO}" stroke-width="26" fill="none" stroke-linecap="round"/>
          <g transform="translate(232 210)"><rect x="-6" y="-44" width="15" height="40" rx="7.5" fill="${SK}" stroke="${INK}" stroke-width="3" transform="rotate(-12 0 -4)"/>
          <rect x="-18" y="-12" width="36" height="32" rx="12" fill="${SK}" stroke="${INK}" stroke-width="3"/>
          <path d="M-12 -2h22M-12 6h22M-12 14h20" stroke="${INK}" stroke-width="2" opacity=".35" stroke-linecap="round"/></g>`;
      case 'rire': return `<path d="M60 300 q0 -40 30 -60" stroke="${POLO}" stroke-width="26" fill="none" stroke-linecap="round"/>${main(92, 236)}
          <path d="M240 300 q0 -40 -30 -60" stroke="${POLO}" stroke-width="26" fill="none" stroke-linecap="round"/>${main(208, 236)}`;
      default: return '';
    }
  }
  function extra(e) {
    switch (e) {
      case 'reflechit': return `<text x="228" y="88" font-family="Inter Tight,Arial" font-weight="900" font-size="56" fill="#ff2d55" stroke="${INK}" stroke-width="3" transform="rotate(12 228 88)">?</text>`;
      case 'choque': return `<text x="214" y="86" font-family="Inter Tight,Arial" font-weight="900" font-size="54" fill="#ffc400" stroke="${INK}" stroke-width="3">!!</text>
          <path d="M206 120 q6 10 2 18 q-8 -4 -2 -18z" fill="#7fd3ff" stroke="#2a7bff" stroke-width="1.5"/>`;
      case 'facepalm': return `<path d="M210 104 q8 12 2 22 q-10 -6 -2 -22z" fill="#7fd3ff" stroke="#2a7bff" stroke-width="1.5"/>`;
      case 'clin': return `<path d="M246 120 l6 -14 l6 14 l14 6 l-14 6 l-6 14 l-6 -14 l-14 -6z" fill="#ffc400" stroke="${INK}" stroke-width="2"/>`;
      case 'rire': return `<text x="196" y="74" font-family="Inter Tight,Arial" font-weight="900" font-size="30" fill="#16b85c" stroke="${INK}" stroke-width="2" transform="rotate(12 196 74)">MDR</text>`;
      default: return '';
    }
  }
  g.moniteurFond = `<svg viewBox="0 0 300 300" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="xMidYMid slice"><defs>
    <linearGradient id="sun" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2b1055"/><stop offset=".45" stop-color="#b8237f"/><stop offset=".75" stop-color="#ff6a4d"/><stop offset="1" stop-color="#ffb04a"/></linearGradient></defs>
    <rect width="300" height="300" fill="url(#sun)"/><circle cx="150" cy="190" r="70" fill="#ffd25a" opacity=".85"/>
    <g fill="#2b0f45" opacity=".9"><rect x="0" y="205" width="300" height="95"/>
    <path d="M30 300 C34 240 40 200 58 170 l6 2 C50 204 44 244 40 300z"/><g transform="translate(60 170)"><path d="M0 0 q-40 -10 -62 16 q34 -12 62 -16z"/><path d="M0 0 q-20 -30 -56 -30 q32 10 56 30z"/><path d="M0 0 q8 -34 40 -44 q-24 22 -40 44z"/><path d="M0 0 q36 -12 64 6 q-34 -4 -64 -6z"/></g>
    <path d="M270 300 C266 250 262 214 246 190 l-6 2 C254 218 258 254 262 300z"/><g transform="translate(244 190)"><path d="M0 0 q40 -10 62 16 q-34 -12 -62 -16z"/><path d="M0 0 q20 -30 56 -30 q-32 10 -56 30z"/><path d="M0 0 q-8 -34 -40 -44 q24 22 40 44z"/><path d="M0 0 q-36 -12 -64 6 q34 -4 64 -6z"/></g></g>
    <g stroke="#ff5fa2" stroke-width="2" opacity=".6"><path d="M0 220h300M0 236h300M0 254h300"/></g></svg>`;
  g.moniteur = function (e = 'neutre', o = 0) {
    return `<svg viewBox="0 0 300 300" xmlns="http://www.w3.org/2000/svg">
  <!-- corps : chemise hawaïenne + col ouvert + chaîne en or + sifflet doré -->
  <defs><clipPath id="chem"><path d="M48 300 q6 -66 102 -74 q96 8 102 74 z"/></clipPath></defs>
  <path d="M48 300 q6 -66 102 -74 q96 8 102 74 z" fill="${POLO}"/>
  <g clip-path="url(#chem)">
    <g fill="#ffd23f" stroke="${INK}" stroke-width="1.5"><circle cx="78" cy="272" r="7"/><circle cx="222" cy="262" r="7"/><circle cx="110" cy="296" r="6"/><circle cx="196" cy="294" r="6"/></g>
    <g fill="#ff5fa2"><circle cx="72" cy="268" r="3.5"/><circle cx="84" cy="276" r="3.5"/><circle cx="228" cy="258" r="3.5"/><circle cx="216" cy="268" r="3.5"/></g>
    <g fill="#0b6e69"><path d="M96 250 q14 -8 26 4 q-14 2 -26 -4z"/><path d="M230 290 q-12 -14 -28 -6 q14 8 28 6z"/><path d="M60 296 q6 -16 22 -16 q-6 12 -22 16z"/><path d="M200 238 q10 -10 24 -4 q-12 6 -24 4z"/></g>
  </g>
  <path d="M48 300 q6 -66 102 -74 q96 8 102 74 z" fill="none" stroke="${INK}" stroke-width="3.5"/>
  <path d="M126 230 l24 36 l24 -36" fill="${SK}" stroke="${INK}" stroke-width="3"/>
  <path d="M112 228 l16 30 l22 -24 z M188 228 l-16 30 l-22 -24 z" fill="${POLOD}" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>
  <path d="M132 236 q18 28 36 0" fill="none" stroke="#f5c542" stroke-width="5" stroke-dasharray="5 3"/>
  <g transform="translate(150 266)"><rect x="-12" y="-6" width="24" height="13" rx="6" fill="#f5c542" stroke="${INK}" stroke-width="2.5"/><circle cx="-6" cy="0" r="2.5" fill="${INK}"/></g>
  <!-- tête -->
  <rect x="134" y="200" width="32" height="34" fill="${SK}" stroke="${INK}" stroke-width="3"/>
  <ellipse cx="82" cy="160" rx="13" ry="18" fill="${SK}" stroke="${INK}" stroke-width="3.5"/><ellipse cx="218" cy="160" rx="13" ry="18" fill="${SK}" stroke="${INK}" stroke-width="3.5"/>
  <path d="M84 140 q0 -66 66 -66 q66 0 66 66 v34 q0 52 -66 52 q-66 0 -66 -52 z" fill="${SK}" stroke="${INK}" stroke-width="4"/>
  <ellipse cx="108" cy="182" rx="12" ry="7" fill="#ff8fa3" opacity=".45"/><ellipse cx="192" cy="182" rx="12" ry="7" fill="#ff8fa3" opacity=".45"/>
  <path d="M150 156 q-10 16 -4 22 q6 3 12 0" fill="none" stroke="${SKD}" stroke-width="4" stroke-linecap="round"/>
  ${sourcils(e)}${yeux(e)}${moustache}${bouche(e, o)}
  <!-- casquette -->
  <path d="M84 118 q4 -64 66 -64 q62 0 66 64 z" fill="${CAP}" stroke="${INK}" stroke-width="4"/>
  <path d="M80 116 q70 -14 150 2 q22 4 30 14 q-90 -8 -180 -2 z" fill="${CAPD}" stroke="${INK}" stroke-width="4" stroke-linejoin="round"/>
  <path d="M142 66 l-12 22 h12 l-6 18 l18 -26 h-12 l6 -14 z" fill="#fff" stroke="${INK}" stroke-width="2"/>
  <circle cx="150" cy="56" r="6" fill="${CAPD}" stroke="${INK}" stroke-width="3"/>
  <!-- lunettes aviateur posées sur la casquette -->
  <g transform="translate(150 104)"><path d="M-46 -6 h92" stroke="#f5c542" stroke-width="3"/>
    <path d="M-44 -8 q0 20 20 20 q18 0 20 -18 z" fill="#3b2a5a" stroke="#f5c542" stroke-width="3.5"/><path d="M44 -8 q0 20 -20 20 q-18 0 -20 -18 z" fill="#3b2a5a" stroke="#f5c542" stroke-width="3.5"/>
    <path d="M-36 -4 l10 8 M32 -4 l-8 7" stroke="#ff8fd0" stroke-width="3" stroke-linecap="round" opacity=".8"/></g>
  ${bras(e)}${extra(e)}
</svg>`;
  };
})(typeof window !== 'undefined' ? window : globalThis);
