// Original SVG icons for BanglaCiv (no game assets). All 24×24 viewBox.
const svg = (inner, title = '') => `<svg viewBox="0 0 24 24" aria-hidden="true">${title ? `<title>${title}</title>` : ''}${inner}</svg>`;

const YIELD_ICONS = {
  // rice stalk
  food: svg('<circle cx="12" cy="12" r="11" fill="#e9f2d4" stroke="#4f7d2a" stroke-width="1.4"/><path d="M12 19V7" stroke="#4f7d2a" stroke-width="1.6"/>' +
    '<g fill="#6aa63c"><ellipse cx="9.5" cy="8.5" rx="2" ry="1.1" transform="rotate(-35 9.5 8.5)"/><ellipse cx="14.5" cy="8.5" rx="2" ry="1.1" transform="rotate(35 14.5 8.5)"/>' +
    '<ellipse cx="9.5" cy="11.5" rx="2" ry="1.1" transform="rotate(-35 9.5 11.5)"/><ellipse cx="14.5" cy="11.5" rx="2" ry="1.1" transform="rotate(35 14.5 11.5)"/>' +
    '<ellipse cx="9.8" cy="14.5" rx="2" ry="1.1" transform="rotate(-35 9.8 14.5)"/><ellipse cx="14.2" cy="14.5" rx="2" ry="1.1" transform="rotate(35 14.2 14.5)"/></g>', 'Food'),
  // gear
  production: svg('<circle cx="12" cy="12" r="11" fill="#f4e2d2" stroke="#8f543a" stroke-width="1.4"/>' +
    '<path fill="#8f543a" d="M11 4.5h2l.4 2a5.6 5.6 0 0 1 1.6.7l1.7-1.2 1.4 1.4-1.2 1.7c.3.5.5 1 .7 1.6l2 .4v2l-2 .4a5.6 5.6 0 0 1-.7 1.6l1.2 1.7-1.4 1.4-1.7-1.2c-.5.3-1 .5-1.6.7l-.4 2h-2l-.4-2a5.6 5.6 0 0 1-1.6-.7l-1.7 1.2-1.4-1.4 1.2-1.7a5.6 5.6 0 0 1-.7-1.6l-2-.4v-2l2-.4c.2-.6.4-1.1.7-1.6L5.9 7.4l1.4-1.4L9 7.2c.5-.3 1-.5 1.6-.7z"/>' +
    '<circle cx="12" cy="12" r="2.3" fill="#f4e2d2"/>', 'Production'),
  // taka coin
  gold: svg('<circle cx="12" cy="12" r="11" fill="#f7d774" stroke="#a87b12" stroke-width="1.4"/><circle cx="12" cy="12" r="7.6" fill="none" stroke="#a87b12" stroke-width=".9"/>' +
    '<text x="12" y="16.4" text-anchor="middle" font-size="11" font-weight="700" fill="#7a5508" font-family="system-ui,sans-serif">৳</text>', 'Gold'),
  // flask
  science: svg('<circle cx="12" cy="12" r="11" fill="#dbe8f4" stroke="#2f5f96" stroke-width="1.4"/>' +
    '<path d="M10 5h4M10.6 5v4.4L6.8 16.3A1.6 1.6 0 0 0 8.2 18.7h7.6a1.6 1.6 0 0 0 1.4-2.4l-3.8-6.9V5" fill="none" stroke="#2f5f96" stroke-width="1.5" stroke-linejoin="round"/>' +
    '<path d="M8.4 15h7.2l1 1.8a.9.9 0 0 1-.8 1.3H8.2a.9.9 0 0 1-.8-1.3z" fill="#5f9ccb"/>', 'Science'),
  // shapla (water lily)
  culture: svg('<circle cx="12" cy="12" r="11" fill="#efdcef" stroke="#7a3f86" stroke-width="1.4"/>' +
    '<g fill="#b277b4" stroke="#7a3f86" stroke-width=".6"><path d="M12 5.5c1.6 2 1.6 5 0 7.5-1.6-2.5-1.6-5.5 0-7.5z"/>' +
    '<path d="M6.5 9c2.4.3 4.5 2.2 5.3 4.6-2.5-.3-4.6-2.2-5.3-4.6z"/><path d="M17.5 9c-2.4.3-4.5 2.2-5.3 4.6 2.5-.3 4.6-2.2 5.3-4.6z"/></g>' +
    '<path d="M6 16c2 1.4 10 1.4 12 0" stroke="#2f7d5a" stroke-width="1.4" fill="none" stroke-linecap="round"/>', 'Culture'),
  // radiant light (neutral)
  faith: svg('<circle cx="12" cy="12" r="11" fill="#f3ead2" stroke="#8a7330" stroke-width="1.4"/>' +
    '<g stroke="#b9952f" stroke-width="1.4" stroke-linecap="round"><path d="M12 4.6v2.2M12 17.2v2.2M4.6 12h2.2M17.2 12h2.2M6.8 6.8l1.5 1.5M15.7 15.7l1.5 1.5M6.8 17.2l1.5-1.5M15.7 8.3l1.5-1.5"/></g>' +
    '<circle cx="12" cy="12" r="3.2" fill="#e2b93b"/>', 'Faith'),
};
const YIELD_NAMES = { food: 'Food', production: 'Production', gold: 'Gold', science: 'Science', culture: 'Culture', faith: 'Faith' };

const DISTRICT_ICONS = {
  'Industrial Zone': svg('<rect x="2" y="2" width="20" height="20" rx="4" fill="#8f543a"/><path d="M5 18V11l4 2.5V11l4 2.5V8h2v-2h2v12z" fill="#f4e2d2"/>'),
  'Harbor': svg('<rect x="2" y="2" width="20" height="20" rx="4" fill="#1f4f7a"/><path d="M12 5.5a1.6 1.6 0 1 1 0 3.2 1.6 1.6 0 0 1 0-3.2zM12 8.7v9M9 11h6M6.5 14a5.5 4 0 0 0 11 0" fill="none" stroke="#e7f3fb" stroke-width="1.6" stroke-linecap="round"/>'),
  'Campus': svg('<rect x="2" y="2" width="20" height="20" rx="4" fill="#2f5f96"/><path d="M4.5 10 12 6l7.5 4-7.5 4z" fill="#dbe8f4"/><path d="M7.5 12v3.5c2.5 2 6.5 2 9 0V12" fill="none" stroke="#dbe8f4" stroke-width="1.5"/>'),
  'Commercial Hub': svg('<rect x="2" y="2" width="20" height="20" rx="4" fill="#a87b12"/><circle cx="12" cy="12" r="6" fill="#f7d774"/><text x="12" y="15.4" text-anchor="middle" font-size="9" font-weight="700" fill="#7a5508" font-family="system-ui">৳</text>'),
  'Encampment': svg('<rect x="2" y="2" width="20" height="20" rx="4" fill="#5c5a3a"/><path d="M5 18 12 6l7 12zM12 18v-5" fill="none" stroke="#eeeacc" stroke-width="1.6" stroke-linejoin="round"/>'),
  'Aerodrome': svg('<rect x="2" y="2" width="20" height="20" rx="4" fill="#2f5e7e"/><path d="M12 4.5l1.2 5.5 5.8 3v1.4l-5.8-1.4-.4 4 2 1.2v1h-5.6v-1l2-1.2-.4-4-5.8 1.4V13l5.8-3z" fill="#e7f3fb"/>'),
  'Theater Square': svg('<rect x="2" y="2" width="20" height="20" rx="4" fill="#7a3f86"/><path d="M6 7h12v5a6 6 0 0 1-12 0z" fill="#efdcef"/><path d="M9 10.5h1.5M13.5 10.5H15M9.5 14c1.5 1.3 3.5 1.3 5 0" stroke="#7a3f86" stroke-width="1.3" fill="none" stroke-linecap="round"/>'),
  'Holy Site': svg('<rect x="2" y="2" width="20" height="20" rx="4" fill="#8a7330"/><circle cx="12" cy="12" r="3" fill="#f3ead2"/><path d="M12 5v2.5M12 16.5V19M5 12h2.5M16.5 12H19M7 7l1.8 1.8M15.2 15.2 17 17M7 17l1.8-1.8M15.2 8.8 17 7" stroke="#f3ead2" stroke-width="1.4" stroke-linecap="round"/>'),
};

const UI_ICONS = {
  advisors: svg('<circle cx="8" cy="9" r="3" fill="currentColor"/><circle cx="16" cy="9" r="3" fill="currentColor"/><path d="M2.5 19c.6-3.2 2.8-5 5.5-5s4.9 1.8 5.5 5zM10.5 19c.6-3.2 2.8-5 5.5-5s4.9 1.8 5.5 5z" fill="currentColor"/>'),
  explorer: svg('<path d="M4 20V4M4 20h16" stroke="currentColor" stroke-width="1.8" fill="none"/><circle cx="9" cy="14" r="1.6" fill="currentColor"/><circle cx="13" cy="10" r="1.6" fill="currentColor"/><circle cx="17" cy="7" r="1.6" fill="currentColor"/><circle cx="15" cy="13" r="1.6" fill="currentColor"/>'),
  help: svg('<circle cx="12" cy="12" r="9.5" fill="none" stroke="currentColor" stroke-width="1.8"/><path d="M9.5 9.5a2.5 2.5 0 1 1 3.6 2.2c-.8.4-1.1.9-1.1 1.8v.5" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"/><circle cx="12" cy="17" r="1.1" fill="currentColor"/>'),
};

// advisor portraits: simple original badges (turban/headscarf-free, neutral silhouettes with an emblem)
function advisorFace(color, emblem) {
  return `<svg class="face" viewBox="0 0 48 48"><circle cx="24" cy="24" r="23" fill="${color}" stroke="#e8c77a" stroke-width="2"/>` +
    `<circle cx="24" cy="19" r="8" fill="#e9c9a0"/><path d="M10 42c1.5-8 7-12 14-12s12.5 4 14 12z" fill="#fbf5e6" opacity=".9"/>` +
    `<g transform="translate(30 28) scale(.6)">${emblem}</g></svg>`;
}
const ADVISOR_STYLE = {
  economic: ['#a87b12', YIELD_ICONS.gold.replace('<svg viewBox="0 0 24 24" aria-hidden="true">', '').replace('</svg>', '')],
  science: ['#2f5f96', YIELD_ICONS.science.replace('<svg viewBox="0 0 24 24" aria-hidden="true">', '').replace('</svg>', '')],
  culture: ['#7a3f86', YIELD_ICONS.culture.replace('<svg viewBox="0 0 24 24" aria-hidden="true">', '').replace('</svg>', '')],
  infrastructure: ['#5c5a3a', YIELD_ICONS.production.replace('<svg viewBox="0 0 24 24" aria-hidden="true">', '').replace('</svg>', '')],
  disaster: ['#1f4f7a', '<circle cx="12" cy="12" r="11" fill="#e7f3fb" stroke="#1f4f7a" stroke-width="1.4"/><path d="M12 5a7 7 0 1 0 7 7M12 9a3 3 0 1 0 3 3" fill="none" stroke="#1f4f7a" stroke-width="2" stroke-linecap="round"/>'],
  agriculture: ['#4f7d2a', YIELD_ICONS.food.replace('<svg viewBox="0 0 24 24" aria-hidden="true">', '').replace('</svg>', '')],
};
