// Mascotte « Le Moniteur » v2 — style cartoon GTA (aviateurs, moustache, polo AUTO-ÉCOLE, néon rose).
// moniteur2(expr, bouche) → <svg> 300×300 prévu pour un rond. bouche : 0 (fermée) … 1 (ouverte).
// expr : parle, note, suspicieux, reflechit, choque, desespere, rire, clin
(function (g) {
  const K = '#160b14', SK = '#c98a5e', SKD = '#a86a44', SKL = '#e0a678', HAIR = '#24121e', HAIRL = '#7d3a9e',
        POLO = '#efe9e2', POLOD = '#c9bfcf', RIM = '#ff4fd8', MOU = '#5a1622';

  const defs = `<defs>
    <radialGradient id="m2bg" cx=".5" cy=".38" r=".75"><stop offset="0" stop-color="#3b1a5c"/><stop offset=".6" stop-color="#1c0b2e"/><stop offset="1" stop-color="#0b0614"/></radialGradient>
    <linearGradient id="m2lens" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2b1055"/><stop offset=".55" stop-color="#c02a86"/><stop offset="1" stop-color="#ff8a45"/></linearGradient>
    <linearGradient id="m2sun" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ff5fa2" stop-opacity=".0"/><stop offset="1" stop-color="#ff5fa2" stop-opacity=".45"/></linearGradient>
  </defs>`;

  const fond = `<rect width="300" height="300" fill="url(#m2bg)"/>
    <circle cx="232" cy="96" r="58" fill="url(#m2sun)"/>
    <g fill="#120720" opacity=".9"><path d="M262 300 C258 250 254 214 240 188 l5 -2 C259 212 265 250 270 300z"/>
      <g transform="translate(241 188)"><path d="M0 0 q34 -8 54 14 q-30 -10 -54 -14z"/><path d="M0 0 q16 -26 48 -26 q-28 8 -48 26z"/><path d="M0 0 q-8 -30 -34 -38 q20 18 34 38z"/></g></g>`;

  // ---------- pièces ----------
  const corps = `
    <path d="M24 300 Q36 232 108 220 L150 236 L192 220 Q264 232 276 300 Z" fill="${POLO}" stroke="${K}" stroke-width="3.5"/>
    <path d="M226 232 Q266 244 274 300 L250 300 Q246 266 226 240 Z" fill="${POLOD}" opacity=".55"/>
    <path d="M276 300 Q272 252 232 230" fill="none" stroke="${RIM}" stroke-width="4" opacity=".75" stroke-linecap="round"/>
    <path d="M122 196 L178 196 L182 230 L150 244 L118 230 Z" fill="${SKD}" stroke="${K}" stroke-width="3"/>
    <path d="M106 220 L150 238 L126 266 L98 236 Z M194 220 L150 238 L174 266 L202 236 Z" fill="${POLO}" stroke="${K}" stroke-width="3" stroke-linejoin="round"/>
    <path d="M124 232 L146 292 M176 232 L154 292" stroke="${K}" stroke-width="3.5"/>
    <rect x="140" y="286" width="20" height="14" rx="4" fill="#2b2b33" stroke="${K}" stroke-width="2"/>
    <text x="166" y="266" font-family="Inter Tight,Arial Black,Arial" font-weight="900" font-size="12.5" fill="#1d1b3a" letter-spacing="-.3">AUTO-ÉCOLE</text>
    <path d="M166 271 h66" stroke="#1d1b3a" stroke-width="2.5"/><path d="M171 276 h56" stroke="#c02a86" stroke-width="2.5"/>`;

  const tete = `
    <ellipse cx="96" cy="142" rx="10" ry="16" fill="${SK}" stroke="${K}" stroke-width="3"/>
    <ellipse cx="204" cy="142" rx="10" ry="16" fill="${SK}" stroke="${K}" stroke-width="3"/>
    <path d="M97 118 Q98 70 150 66 Q202 70 203 118 L201 158 Q198 194 172 212 Q150 224 128 212 Q102 194 99 158 Z" fill="${SK}" stroke="${K}" stroke-width="3.5"/>
    <path d="M104 160 Q110 196 132 210 Q150 220 168 210 Q190 196 196 160 Q186 184 168 194 Q150 202 132 194 Q114 184 104 160 Z" fill="${SKD}" opacity=".5"/>
    <path d="M124 196 Q150 214 176 196 Q172 208 150 214 Q128 208 124 196 Z" fill="#3a2028" opacity=".28"/>
    <path d="M200 120 L198 160 Q194 192 172 210" fill="none" stroke="${RIM}" stroke-width="4" opacity=".8" stroke-linecap="round"/>`;

  const cheveux = `
    <path d="M92 138 Q80 110 88 86 Q86 62 108 54 Q116 36 140 40 Q156 28 174 40 Q196 36 204 56 Q222 66 214 92 Q222 112 208 138 Q206 112 196 100 Q190 112 178 98 Q168 110 154 96 Q140 108 128 96 Q118 110 106 102 Q98 118 92 138 Z" fill="${HAIR}" stroke="${K}" stroke-width="3" stroke-linejoin="round"/>
    <path d="M96 128 Q96 146 100 156 M204 128 Q204 146 200 156" stroke="${HAIR}" stroke-width="7" stroke-linecap="round"/>
    <path d="M110 64 Q130 52 150 56 M160 54 Q184 56 198 74 M120 80 Q140 70 162 72" fill="none" stroke="${HAIRL}" stroke-width="4" stroke-linecap="round" opacity=".85"/>
    <path d="M204 84 Q214 104 210 130" fill="none" stroke="${RIM}" stroke-width="4" opacity=".8" stroke-linecap="round"/>`;

  const nez = `<path d="M150 128 Q144 150 140 160 Q150 167 160 160" fill="none" stroke="${K}" stroke-width="3" stroke-linecap="round"/>
    <path d="M152 132 Q156 150 158 158" stroke="${SKL}" stroke-width="3" opacity=".8" stroke-linecap="round"/>`;

  const moustache = `<path d="M150 171 Q132 162 115 171 Q108 178 111 188 Q126 179 150 181 Q174 179 189 188 Q192 178 185 171 Q168 162 150 171 Z" fill="${HAIR}" stroke="${K}" stroke-width="2.5" stroke-linejoin="round"/>
    <path d="M142 201 Q150 207 158 201 L156 214 Q150 218 144 214 Z" fill="${HAIR}" opacity=".95"/>`;

  function sourcils(t) {
    const s = (d) => `<path d="${d}" fill="none" stroke="${HAIR}" stroke-width="7" stroke-linecap="round"/>`;
    return ({
      parle: s('M112 110 Q126 104 140 108') + s('M160 108 Q174 104 188 110'),
      suspicieux: s('M112 114 L140 116') + s('M160 104 Q174 96 188 102'),
      choque: s('M112 100 Q126 90 140 98') + s('M160 98 Q174 90 188 100'),
      desespere: s('M112 108 L140 102') + s('M160 102 L188 108'),
      rire: s('M112 104 Q126 98 140 104') + s('M160 104 Q174 98 188 104'),
      clin: s('M112 106 Q126 100 140 106') + s('M160 112 L188 112'),
      reflechit: s('M112 108 Q126 100 140 106') + s('M160 112 Q174 110 188 114'),
      note: s('M112 112 Q126 108 140 110') + s('M160 110 Q174 108 188 112'),
    })[t] || '';
  }

  // yeux (visibles quand les lunettes sont baissées / relevées)
  function yeux(t) {
    const oeil = (x, ry = 7, dx = 0) => `<ellipse cx="${x}" cy="126" rx="10" ry="${ry}" fill="#fff" stroke="${K}" stroke-width="2.5"/><circle cx="${x + dx}" cy="126" r="${Math.min(5, ry - 1)}" fill="#2a1a12"/>`;
    return ({
      suspicieux: `<path d="M116 126 h20 M164 126 h20" stroke="${K}" stroke-width="3.5" stroke-linecap="round"/>${oeil(126, 4, 3).replace('ry="4"', 'ry="3.5"')}${oeil(174, 4, 3)}`,
      choque: `${oeil(126, 10)}${oeil(174, 10)}`,
      rire: `<path d="M116 128 Q126 118 136 128 M164 128 Q174 118 184 128" fill="none" stroke="${K}" stroke-width="4" stroke-linecap="round"/>`,
      clin: `${oeil(126, 8, 1)}<path d="M164 127 Q174 120 184 127" fill="none" stroke="${K}" stroke-width="4" stroke-linecap="round"/>`,
    })[t] || '';
  }

  function lunettes(pos) {   // pos : 'yeux' | 'baissees' | 'front' | 'aucune'
    if (pos === 'aucune') return '';
    const dy = { yeux: 0, baissees: 22, front: -34 }[pos], sc = pos === 'front' ? .92 : 1;
    const verre = (d) => `<path d="${d}" fill="url(#m2lens)" stroke="#dfe3ea" stroke-width="3.2" stroke-linejoin="round"/>`;
    return `<g transform="translate(150 ${118 + dy}) scale(${sc}) translate(-150 -118)">
      ${verre('M104 116 L144 116 Q147 140 132 148 Q114 152 107 138 Q102 127 104 116 Z')}
      ${verre('M156 116 L196 116 Q198 127 193 138 Q186 152 168 148 Q153 140 156 116 Z')}
      <path d="M144 119 Q150 114 156 119" fill="none" stroke="#dfe3ea" stroke-width="3"/>
      <path d="M104 117 L94 121 M196 117 L206 121" stroke="#dfe3ea" stroke-width="3" stroke-linecap="round"/>
      <g fill="#1a0a24" opacity=".8"><path d="M110 140 h28 v4 h-28z M162 140 h28 v4 h-28z"/><path d="M118 140 l2 -10 l2 10z M126 140 l1.5 -7 l1.5 7z M178 140 l2 -10 l2 10z M170 140 l1.5 -7 l1.5 7z"/></g>
      <path d="M110 121 L118 121 M162 121 L172 121" stroke="#fff" stroke-width="2.5" opacity=".7" stroke-linecap="round"/>
    </g>`;
  }

  function bouche(t, o) {
    const ouverte = (w, h, dents = true) => `<path d="M${150 - w} 186 Q150 ${184} ${150 + w} 186 Q${150 + w * .7} ${194 + h} 150 ${196 + h} Q${150 - w * .7} ${194 + h} ${150 - w} 186 Z" fill="${MOU}" stroke="${K}" stroke-width="3" stroke-linejoin="round"/>
      ${dents ? `<path d="M${150 - w + 4} 187 Q150 186 ${150 + w - 4} 187 L${150 + w - 6} 191 Q150 192 ${150 - w + 6} 191 Z" fill="#fff"/>` : ''}
      <path d="M${150 - w * .5} ${193 + h * .9} Q150 ${189 + h * .6} ${150 + w * .5} ${193 + h * .9}" fill="#ff7a8a" opacity=".8"/>`;
    const fermee = (d) => `<path d="${d}" fill="none" stroke="${K}" stroke-width="3.5" stroke-linecap="round"/>`;
    switch (t) {
      case 'choque': return `<ellipse cx="150" cy="${196 + 4 * o}" rx="${11 + 3 * o}" ry="${11 + 5 * o}" fill="${MOU}" stroke="${K}" stroke-width="3"/>`;
      case 'rire': return ouverte(24, 12 + 5 * o);
      case 'desespere': return o > .25 ? ouverte(13, 3 + 7 * o, false) : fermee('M136 194 Q150 186 164 194');
      case 'suspicieux': return o > .25 ? ouverte(11, 3 + 7 * o) : fermee('M138 191 Q152 192 164 186');
      case 'clin': return o > .25 ? ouverte(17, 4 + 7 * o) : fermee('M134 188 Q150 200 168 186');
      case 'reflechit': return fermee('M142 192 Q150 188 158 192');
      default: return o > .25 ? ouverte(15, 3 + 9 * o) : fermee('M137 190 Q150 194 163 190');
    }
  }

  const main = (x, y, r = 0, s = 1) => `<g transform="translate(${x} ${y}) rotate(${r}) scale(${s})">
      <rect x="-20" y="-16" width="40" height="34" rx="14" fill="${SK}" stroke="${K}" stroke-width="3"/>
      <path d="M-12 -14 v-14 M-3 -16 v-16 M6 -16 v-15 M14 -12 v-11" stroke="${SK}" stroke-width="9" stroke-linecap="round"/>
      <path d="M-12 -14 v-14 M-3 -16 v-16 M6 -16 v-15 M14 -12 v-11" stroke="${K}" stroke-width="2" stroke-linecap="round" opacity=".45"/></g>`;
  function gestes(t) {
    switch (t) {
      case 'note': return `<path d="M56 300 Q58 262 84 244" stroke="${POLO}" stroke-width="28" fill="none" stroke-linecap="round"/><path d="M56 300 Q58 262 84 244" stroke="${K}" stroke-width="3" fill="none" opacity=".0"/>
        <g transform="translate(66 214) rotate(-12)"><rect x="0" y="0" width="74" height="92" rx="8" fill="#b97a44" stroke="${K}" stroke-width="3"/><rect x="8" y="12" width="58" height="74" rx="3" fill="#fff"/>
        <rect x="24" y="-6" width="26" height="13" rx="3" fill="#a9b0ba" stroke="${K}" stroke-width="2"/><path d="M14 28h44M14 40h44M14 52h30M14 64h38" stroke="#c9cfd6" stroke-width="3"/></g>
        <path d="M244 300 Q238 268 196 262" stroke="${POLO}" stroke-width="28" fill="none" stroke-linecap="round"/>
        <g transform="translate(150 256) rotate(-40)"><rect x="-4" y="-44" width="8" height="46" rx="3" fill="#ffc400" stroke="${K}" stroke-width="2.5"/><path d="M-4 -44 l4 -8 l4 8z" fill="#333"/></g>${main(166, 262, 0, .9)}`;
      case 'reflechit': return `<path d="M236 300 Q232 246 186 226" stroke="${POLO}" stroke-width="28" fill="none" stroke-linecap="round"/>
        <g transform="translate(166 214) rotate(-20)"><rect x="-20" y="-12" width="38" height="30" rx="13" fill="${SK}" stroke="${K}" stroke-width="3"/>
        <path d="M-8 -12 Q-10 -26 2 -28" fill="none" stroke="${SK}" stroke-width="10" stroke-linecap="round"/><path d="M-8 -12 Q-10 -26 2 -28" fill="none" stroke="${K}" stroke-width="2" opacity=".45" stroke-linecap="round"/></g>`;
      case 'desespere': return `<path d="M64 300 Q56 220 108 144" stroke="${POLO}" stroke-width="28" fill="none" stroke-linecap="round"/>
        <g transform="translate(128 124) rotate(14)"><ellipse cx="0" cy="0" rx="34" ry="27" fill="${SK}" stroke="${K}" stroke-width="3.5"/>
        <path d="M-22 -14 v-24 M-8 -22 v-28 M7 -22 v-26 M21 -14 v-20" stroke="${SK}" stroke-width="13" stroke-linecap="round"/>
        <path d="M-22 -14 v-24 M-8 -22 v-28 M7 -22 v-26 M21 -14 v-20" stroke="${K}" stroke-width="2.5" stroke-linecap="round" opacity=".4"/></g>`;
      case 'clin': return `<path d="M240 300 Q246 258 232 218" stroke="${POLO}" stroke-width="28" fill="none" stroke-linecap="round"/>
        <g transform="translate(232 206)"><rect x="-19" y="-10" width="38" height="32" rx="13" fill="${SK}" stroke="${K}" stroke-width="3"/>
        <rect x="-10" y="-44" width="16" height="40" rx="8" fill="${SK}" stroke="${K}" stroke-width="3" transform="rotate(-10 -2 -4)"/>
        <path d="M-13 0h24M-13 8h24M-13 16h22" stroke="${K}" stroke-width="2" opacity=".35" stroke-linecap="round"/></g>`;
      default: return '';
    }
  }

  const config = {   // position des lunettes et inclinaison de la tête par expression
    parle: ['yeux', 0, 0], note: ['yeux', 0, 6], suspicieux: ['baissees', -4, 0], reflechit: ['yeux', 5, 0],
    choque: ['baissees', 0, -4], desespere: ['yeux', -6, 4], rire: ['front', -8, -6], clin: ['baissees', 4, 0],
  };

  g.moniteur2 = function (t = 'parle', o = 0) {
    const [lun, rot, dy] = config[t] || config.parle;
    return `<svg viewBox="0 0 300 300" xmlns="http://www.w3.org/2000/svg">${defs}${fond}${corps}
      <g transform="rotate(${rot} 150 200) translate(0 ${dy})">${tete}${cheveux}${sourcils(t)}${yeux(t)}${nez}${lunettes(lun)}${moustache}${bouche(t, o)}</g>
      ${gestes(t)}</svg>`;
  };
})(typeof window !== 'undefined' ? window : globalThis);
