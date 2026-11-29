// BanglaCiv — map, lenses, markers. Panels (City View, Advisors, Explorer, About) live in panels.js.
/* global maplibregl, h3, YIELD_ICONS, YIELD_NAMES, Panels */

const TERRAIN = {
  grassland: { color: '#8fbf4d', label: 'Grassland (floodplain farmland)' },
  plains:    { color: '#cdb862', label: 'Plains (raised northern terraces)' },
  hills:     { color: '#a68a5b', label: 'Hills' },
  forest:    { color: '#3f7a3a', label: 'Forest' },
  mangrove:  { color: '#2e5d4b', label: 'Mangrove' },
  marsh:     { color: '#76a88e', label: 'Marsh (haor / wetland)' },
  char:      { color: '#e3d29c', label: 'Char (river sand islands)' },
  river:     { color: '#3d82b8', label: 'River / Lake' },
  coast:     { color: '#5aa0c8', label: 'Coast' },
  ocean:     { color: '#2a5d85', label: 'Ocean' },
  foreign:   { color: '#5f5b50', label: 'Beyond the border' },
};
const FEATURES = { floodplain: 'Floodplain (seasonal water)', forest: 'Forested hills', sandbar: 'Sandbar in river' };
const NO_DATA = '#9a958a';
const pct0 = v => v.toFixed(1) + '%';
const yieldFmt = v => String(v);

const LENSES = [
  { id: 'terrain', label: 'Terrain', group: 'map' },
  { id: 'pop', label: 'Population', level: 'hex', field: 'pop_density_km2', unit: 'people per km²', group: 'map',
    ramp: ['#fff3d6', '#fdd08a', '#f9a04b', '#e9672b', '#c13a1c', '#7d1d0f'], fmt: v => Math.round(v).toLocaleString(),
    source: 'WorldPop 2022 scaled to BBS Census 2022 district totals' },
  { id: 'food', label: 'Food', icon: 'food', level: 'hex', field: 'food', type: 'yield', group: 'yield', fmt: yieldFmt,
    unit: 'Food = round(5 × cropland share)', ramp: ['#f3eadb', '#e4e9b8', '#c6dc86', '#9cc65a', '#6aa63c', '#3f7f27'], source: 'ESA WorldCover 2021' },
  { id: 'production', label: 'Production', icon: 'production', level: 'hex', field: 'production', type: 'yield', group: 'yield', fmt: yieldFmt,
    unit: 'factories + industrial sites + power MW/100, ranked', ramp: ['#f3eadb', '#e8d2bd', '#d3a98a', '#b77c5c', '#8f543a', '#5e321f'], source: 'OpenStreetMap + WRI GPPD' },
  { id: 'gold', label: 'Gold', icon: 'gold', level: 'hex', field: 'gold', type: 'yield', group: 'yield', fmt: yieldFmt,
    unit: 'night-light radiance, ranked', ramp: ['#1b1f3a', '#3b3f6e', '#6b5d8a', '#b0876f', '#e2b45a', '#ffe08a'], source: 'VIIRS night lights' },
  { id: 'science', label: 'Science', icon: 'science', level: 'hex', field: 'science', type: 'yield', group: 'yield', fmt: yieldFmt,
    unit: '3 × universities + colleges, ranked', ramp: ['#f3eadb', '#d7e3ee', '#a9c6e0', '#719fcb', '#3f74ad', '#1c477b'], source: 'OpenStreetMap' },
  { id: 'culture', label: 'Culture', icon: 'culture', level: 'hex', field: 'culture', type: 'yield', group: 'yield', fmt: yieldFmt,
    unit: 'heritage sites + 2 × museums, ranked', ramp: ['#f3eadb', '#ead3e6', '#d4a6cf', '#b277b4', '#8a4b93', '#5c2a68'], source: 'OpenStreetMap' },
  { id: 'faith', label: 'Faith', icon: 'faith', level: 'hex', field: 'faith', type: 'yield', group: 'yield', fmt: yieldFmt,
    unit: 'places of worship (all religions), ranked — data only', ramp: ['#f3eadb', '#ece0c2', '#dcc794', '#c4a865', '#9f8240', '#6f5a28'], source: 'OpenStreetMap (coverage varies)' },
  { id: 'garments', label: 'Garments', level: 'hex', field: 'n_factory_garment', type: 'count', group: 'econ', unit: 'garment/textile factories mapped in OSM',
    ramp: ['#efe7d6', '#f3c7b8', '#e8907a', '#cf5a4a', '#a12f35', '#641a2a'], fmt: v => Math.round(v).toString(), source: 'OpenStreetMap — partial proxy' },
  { id: 'power', label: 'Power', level: 'hex', field: 'power_mw', type: 'count', group: 'econ', unit: 'power plant capacity (MW)',
    ramp: ['#efe7d6', '#fbe3a1', '#f7c25c', '#ee9330', '#d1601d', '#94340f'], fmt: v => Math.round(v).toLocaleString(), source: 'WRI GPPD + OpenStreetMap' },
  { id: 'literacy', label: 'Literacy', level: 'district', field: 'literacy_7plus', unit: '% of people aged 7+', group: 'people',
    ramp: ['#f2e6c9', '#cfdca6', '#9fca85', '#68ad6d', '#3b8a5a', '#1d5f45'], fmt: pct0, source: 'BBS Census 2022' },
  { id: 'electricity', label: 'Electricity', level: 'district', field: 'elec_grid_pct', unit: '% of households on the national grid', group: 'people',
    ramp: ['#2b2b3d', '#4b4469', '#7a5f8f', '#b884a0', '#e7b49b', '#ffe8a8'], fmt: pct0, source: 'BBS Census 2022' },
  { id: 'internet', label: 'Internet', level: 'district', field: 'internet_15plus_pct', unit: '% of people aged 15+ using internet', group: 'people',
    ramp: ['#eef0f7', '#c9d3ea', '#9fb3dc', '#6f8fc9', '#4467ad', '#22417f'], fmt: pct0, source: 'BBS Census 2022' },
  { id: 'urban', label: 'Urban share', level: 'district', field: 'urban_pct', unit: '% of population urban', group: 'people',
    ramp: ['#f4efe6', '#e2d3bd', '#c9ad8c', '#a7835f', '#7e5b3d', '#523822'], fmt: pct0, source: 'BBS Census 2022' },
  { id: 'industry', label: 'Industry jobs', level: 'district', field: 'emp_industry_pct', unit: '% of employed people in industry', group: 'people',
    ramp: ['#f3eee8', '#dcc9c0', '#c3a092', '#a87466', '#8a4a43', '#5e2a2a'], fmt: pct0, source: 'BBS Census 2022' },
  { id: 'floods', label: 'Floods', level: 'hex', field: 'flood100_frac', type: 'count', group: 'hazard', unit: 'share of land flooded in a 1-in-100-year river flood',
    ramp: ['#f5f1e6', '#d4e6ee', '#9fcbe0', '#5fa6cf', '#2c78b3', '#123f7a'], fmt: v => Math.round(v * 100) + '%', source: 'Copernicus EMS / GloFAS (modelled)' },
  { id: 'cyclones', label: 'Cyclones', level: 'hex', field: 'cyclone_count', type: 'count', group: 'hazard', tracks: true,
    unit: 'storms (≥ 34 kt) passing within 100 km, 1960–2024', ramp: ['#f4efe6', '#e7d3e6', '#cfa6d4', '#ad74bd', '#84479f', '#58237a'],
    fmt: v => Math.round(v).toString(), source: 'NOAA IBTrACS (IMD winds); click a track' },
  { id: 'quakes', label: 'Earthquakes', level: 'hex', field: 'quakes_100km', group: 'hazard', unit: 'M ≥ 4.5 earthquakes within 100 km since 1900',
    ramp: ['#f4efe6', '#f0dcc4', '#e3b48c', '#cf8458', '#ad5534', '#7a2f1c'], fmt: v => Math.round(v).toString(), source: 'USGS earthquake catalogue' },
  { id: 'elevation', label: 'Elevation', level: 'hex', field: 'elev_mean', group: 'hazard', unit: 'mean surface height (m)',
    ramp: ['#2f6b4f', '#6f9a58', '#b9c26f', '#e0cf8a', '#c79a63', '#8e6243'], fmt: v => Math.round(v) + ' m', source: 'Copernicus DEM GLO-90' },
];

const state = { lens: 'terrain', hexes: null, districts: null, districtIdx: {}, cities: [], cityEls: [], wonderEls: [], data: {} };
window.BC = state;

async function loadJSON(url) { const r = await fetch(url); if (!r.ok) throw new Error(url); return r.json(); }
const files = ['hexes.json', 'rivers.geojson', 'districts.geojson', 'cities.json', 'points.json', 'transport.geojson',
  'meta.json', 'cyclones.geojson', 'wonders.json', 'resources.json'];
const dataP = Promise.all(files.map(f => loadJSON('data/' + f)));

function hexFeatures(cols) {
  const n = cols.h3.length, keys = Object.keys(cols), feats = new Array(n);
  for (let i = 0; i < n; i++) {
    const p = {};
    for (const k of keys) p[k] = cols[k][i];
    feats[i] = { type: 'Feature', id: i, properties: p, geometry: { type: 'Polygon', coordinates: [h3.cellToBoundary(cols.h3[i], true)] } };
  }
  return { type: 'FeatureCollection', features: feats };
}
function quantileBreaks(values, k) {
  const v = values.filter(x => x != null && isFinite(x)).sort((a, b) => a - b);
  const br = [];
  for (let i = 1; i < k; i++) br.push(v[Math.floor((i / k) * (v.length - 1))]);
  return [...new Set(br)];
}
function makePattern(draw, size = 16) {
  const c = document.createElement('canvas'); c.width = c.height = size;
  const ctx = c.getContext('2d'); draw(ctx, size); return ctx.getImageData(0, 0, size, size);
}
const PATTERNS = {
  'pat-floodplain': makePattern((x, s) => { x.strokeStyle = 'rgba(40,110,170,0.55)'; x.lineWidth = 1.6; x.beginPath();
    x.moveTo(0, s * .35); x.quadraticCurveTo(s / 4, s * .2, s / 2, s * .35); x.quadraticCurveTo(s * .75, s * .5, s, s * .35); x.stroke(); }),
  'pat-forest': makePattern(x => { x.fillStyle = 'rgba(25,70,30,0.7)';
    for (const [a, b] of [[4, 5], [12, 12]]) { x.beginPath(); x.moveTo(a, b - 4); x.lineTo(a + 3, b + 2); x.lineTo(a - 3, b + 2); x.fill(); } }),
  'pat-sandbar': makePattern(x => { x.fillStyle = 'rgba(235,215,150,0.9)';
    for (const [a, b] of [[3, 4], [11, 7], [6, 12], [14, 14]]) { x.beginPath(); x.ellipse(a, b, 2.5, 1.2, 0, 0, 7); x.fill(); } }),
};

function canvasIcon(draw, size = 26, diamond = false, bg = '#fbf5e6', fg = '#3b2410') {
  const r = window.devicePixelRatio > 1 ? 2 : 1;
  const c = document.createElement('canvas'); c.width = c.height = size * r;
  const x = c.getContext('2d'); x.scale(r, r); x.fillStyle = bg; x.strokeStyle = fg; x.lineWidth = 1.5;
  x.beginPath();
  if (diamond) { x.moveTo(size / 2, 1.5); x.lineTo(size - 1.5, size / 2); x.lineTo(size / 2, size - 1.5); x.lineTo(1.5, size / 2); x.closePath(); }
  else x.arc(size / 2, size / 2, size / 2 - 1.5, 0, 7);
  x.fill(); x.stroke(); x.fillStyle = fg; x.strokeStyle = fg; draw(x, size);
  return { img: x.getImageData(0, 0, size * r, size * r), ratio: r };
}
const POINT_ICONS = {
  airport: canvasIcon((x, s) => { x.fillStyle = '#2f5e7e'; const m = s / 2; x.beginPath(); x.moveTo(m, 5); x.lineTo(m + 1.6, m - 1); x.lineTo(s - 6, m + 3);
    x.lineTo(s - 6, m + 5); x.lineTo(m + 1.6, m + 3); x.lineTo(m + 1.2, s - 8); x.lineTo(m + 3.5, s - 6); x.lineTo(m + 3.5, s - 5); x.lineTo(m - 3.5, s - 5);
    x.lineTo(m - 3.5, s - 6); x.lineTo(m - 1.2, s - 8); x.lineTo(m - 1.6, m + 3); x.lineTo(6, m + 5); x.lineTo(6, m + 3); x.lineTo(m - 1.6, m - 1); x.closePath(); x.fill(); }),
  port: canvasIcon((x, s) => { x.strokeStyle = '#1f4f7a'; x.lineWidth = 2; const m = s / 2; x.beginPath(); x.arc(m, 8, 2.3, 0, 7); x.moveTo(m, 10.3); x.lineTo(m, s - 6);
    x.moveTo(m - 4.5, 12.5); x.lineTo(m + 4.5, 12.5); x.moveTo(7, m + 2); x.quadraticCurveTo(8, s - 6, m, s - 6); x.quadraticCurveTo(s - 8, s - 6, s - 7, m + 2); x.stroke(); }),
  power_plant: canvasIcon((x, s) => { x.fillStyle = '#d98a14'; const m = s / 2; x.beginPath(); x.moveTo(m + 2, 5); x.lineTo(8, m + 2); x.lineTo(m, m + 2);
    x.lineTo(m - 2, s - 5); x.lineTo(s - 8, m - 2); x.lineTo(m, m - 2); x.closePath(); x.fill(); }),
  university: canvasIcon((x, s) => { x.fillStyle = '#23457a'; const m = s / 2; x.beginPath(); x.moveTo(5, m - 2); x.lineTo(m, 7); x.lineTo(s - 5, m - 2); x.lineTo(m, m + 3);
    x.closePath(); x.fill(); x.fillRect(m - 5.5, m + 1, 11, 4.5); }),
};
const RES_STYLE = {
  'Natural gas': ['#e8f1ff', '#2f6fb3', 'flame'], 'Coal': ['#e9e6e1', '#2b2b2b', 'rock'], 'Stone': ['#ece8e2', '#6d6a63', 'rock'],
  'Tea': ['#eaf6e3', '#2f7d32', 'leaf'], 'Shrimp & fish farms': ['#fff0ea', '#d0603c', 'fish'], 'Garments': ['#fbeef3', '#a12f5e', 'shirt'],
  'Hilsa (big rivers)': ['#e7f3fb', '#2a6ea6', 'fish'], 'Rice paddies': ['#f6f3dc', '#8a8a1e', 'grain'],
};
function resDraw(kind) {
  return (x, s) => { const m = s / 2;
    if (kind === 'flame') { x.beginPath(); x.moveTo(m, m - 6); x.quadraticCurveTo(m + 6, m, m, m + 5); x.quadraticCurveTo(m - 6, m, m, m - 6); x.fill(); }
    if (kind === 'rock') { x.beginPath(); x.moveTo(m - 5, m + 3); x.lineTo(m - 2, m - 4); x.lineTo(m + 4, m - 2); x.lineTo(m + 5, m + 3); x.closePath(); x.fill(); }
    if (kind === 'leaf') { x.beginPath(); x.ellipse(m, m, 3, 6, .6, 0, 7); x.fill(); }
    if (kind === 'fish') { x.beginPath(); x.ellipse(m - 1, m, 5, 2.6, 0, 0, 7); x.fill(); x.beginPath(); x.moveTo(m + 3, m); x.lineTo(m + 6, m - 3); x.lineTo(m + 6, m + 3); x.fill(); }
    if (kind === 'shirt') { x.fillRect(m - 3, m - 3, 6, 7); x.fillRect(m - 6, m - 3, 3, 3); x.fillRect(m + 3, m - 3, 3, 3); }
    if (kind === 'grain') { x.lineWidth = 1.4; x.beginPath(); x.moveTo(m, m + 6); x.lineTo(m, m - 5); x.stroke();
      for (const dy of [-4, -1, 2]) { x.beginPath(); x.ellipse(m - 2, m + dy, 1.6, 1, -.6, 0, 7); x.fill(); x.beginPath(); x.ellipse(m + 2, m + dy, 1.6, 1, .6, 0, 7); x.fill(); } }
  };
}
const WONDER_SVG = {
  natural: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="11" fill="#2f5e3e" stroke="#e8c77a" stroke-width="1.5"/><path d="M4 17 9.5 9l3 4 2.5-3 5 7z" fill="#e8c77a"/></svg>',
  built: '<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="11" fill="#7a3b1e" stroke="#e8c77a" stroke-width="1.5"/><path d="M6 9l6-4 6 4zM7 10h10v1.2H7zM8 11.5h1.6v5H8zM11.2 11.5h1.6v5h-1.6zM14.4 11.5H16v5h-1.6zM6.5 17h11v1.4h-11z" fill="#e8c77a"/></svg>',
};
const CYCLONE_COLORS = ['match', ['get', 'category'], 'Super Cyclonic Storm', '#ff2d6f', 'Extremely Severe Cyclonic Storm', '#ff5a3c',
  'Very Severe Cyclonic Storm', '#ff9a3c', 'Severe Cyclonic Storm', '#ffd04a', 'Cyclonic Storm', '#fff59a', '#d8d8d8'];

// ---------------------------------------------------------------- map
const map = new maplibregl.Map({
  container: 'map', attributionControl: { compact: true },
  style: { version: 8, sources: {}, layers: [{ id: 'bg', type: 'background', paint: { 'background-color': '#1d3a4a' } }] },
  center: [90.3, 23.75], zoom: window.innerWidth < 700 ? 5.6 : 6.4, minZoom: 5, maxZoom: 11, maxBounds: [[83, 17], [97.5, 29.5]],
});
map.addControl(new maplibregl.NavigationControl({ showCompass: false }), 'bottom-right');
new ResizeObserver(() => map.resize()).observe(document.getElementById('map'));

function terrainColorExpr() {
  const m = ['match', ['get', 'terrain']];
  for (const [k, v] of Object.entries(TERRAIN)) m.push(k, v.color);
  m.push('#ff00ff'); return m;
}
function lensColorExpr(lens, breaks) {
  const step = ['step', ['to-number', ['get', lens.field]], lens.ramp[0]];
  breaks.forEach((b, i) => step.push(b, lens.ramp[Math.min(i + 1, lens.ramp.length - 1)]));
  return ['case', ['==', ['get', 'terrain'], 'foreign'], TERRAIN.foreign.color,
    ['match', ['get', 'terrain'], ['ocean', 'coast'], true, false], TERRAIN.ocean.color,
    ['==', ['get', 'terrain'], 'river'], TERRAIN.river.color,
    ['==', ['get', lens.field], null], NO_DATA, step];
}

function legendHTML(lens, breaks) {
  if (lens.id === 'terrain') {
    return Object.values(TERRAIN).map(t => `<div class="row"><span class="sw" style="background:${t.color}"></span>${t.label}</div>`).join('') +
      '<div class="src">Sources: Copernicus DEM, ESA WorldCover, JRC Surface Water. Click ? for the rules.</div>';
  }
  const edges = [null, ...breaks];
  return `<div class="unit">${lens.unit}</div>` + lens.ramp.slice(0, edges.length).map((c, i) => {
    const lo = edges[i], hi = edges[i + 1];
    let txt = lo == null ? `< ${lens.fmt(hi)}` : hi == null ? `≥ ${lens.fmt(lo)}` : `${lens.fmt(lo)} – ${lens.fmt(hi)}`;
    if (lens.type === 'yield') txt = `${i}`;
    if (lens.type === 'count' && i === 0) txt = 'none';
    if (lens.type === 'count' && i === 1) txt = hi == null ? '> 0' : `> 0 – ${lens.fmt(hi)}`;
    return `<div class="row"><span class="sw" style="background:${c}"></span>${txt}</div>`;
  }).join('') + (lens.level === 'district' ? '' : `<div class="row"><span class="sw" style="background:${NO_DATA}"></span>no data</div>`) +
    `<div class="src">Source: ${lens.source}${lens.level === 'district' ? ' · by district' : ''}</div>`;
}

function setLens(id) {
  state.lens = id;
  const lens = LENSES.find(l => l.id === id);
  document.querySelectorAll('#lenses button').forEach(b => b.classList.toggle('on', b.dataset.id === id));
  map.setLayoutProperty('cyclone-tracks', 'visibility', lens.tracks ? 'visible' : 'none');
  document.querySelector('#legend .lg-name').innerHTML = (lens.icon ? YIELD_ICONS[lens.icon]
    .replace('<svg', '<svg style="width:16px;height:16px;vertical-align:-3px;margin-right:4px"') : '') + lens.label;
  let breaks = [];
  if (id === 'terrain') {
    map.setPaintProperty('hex-fill', 'fill-color', terrainColorExpr());
    map.setLayoutProperty('hex-feature', 'visibility', 'visible');
    map.setLayoutProperty('district-fill', 'visibility', 'none');
  } else if (lens.level === 'hex') {
    const vals = state.hexes.features.filter(f => f.properties.adm2_pcode != null).map(f => f.properties[lens.field]);
    breaks = lens.type === 'yield' ? [0.5, 1.5, 2.5, 3.5, 4.5]
      : lens.type === 'count' ? [1e-9, ...quantileBreaks(vals.filter(v => v > 0), lens.ramp.length - 1)]
      : quantileBreaks(vals, lens.ramp.length);
    map.setPaintProperty('hex-fill', 'fill-color', lensColorExpr(lens, breaks));
    map.setLayoutProperty('hex-feature', 'visibility', 'none');
    map.setLayoutProperty('district-fill', 'visibility', 'none');
  } else {
    breaks = quantileBreaks(state.districts.features.map(f => f.properties[lens.field]), lens.ramp.length);
    map.setPaintProperty('hex-fill', 'fill-color', terrainColorExpr());
    map.setLayoutProperty('hex-feature', 'visibility', 'none');
    map.setPaintProperty('district-fill', 'fill-color', lensColorExpr(lens, breaks));
    map.setLayoutProperty('district-fill', 'visibility', 'visible');
  }
  document.querySelector('#legend .lg-body').innerHTML = legendHTML(lens, breaks);
  try { history.replaceState(null, '', '#' + id); } catch (e) { /* ignore */ }
}

// ---------------------------------------------------------------- info card (hover on desktop, tap on phones)
function yieldChips(p) {
  return Object.keys(YIELD_NAMES).map(k => `<span class="y" title="${YIELD_NAMES[k]}">${YIELD_ICONS[k]}${p[k] ?? '–'}</span>`).join(' ');
}
function showHexInfo(p) {
  const el = document.getElementById('info');
  if (!p || p.adm2_pcode == null) { el.classList.remove('show'); return; }
  const d = state.districtIdx[p.adm2_pcode] || {};
  const lens = LENSES.find(l => l.id === state.lens);
  let val = '';
  if (lens.level === 'hex') { const v = p[lens.field]; val = `<b>${lens.label}:</b> ${v == null ? 'no data' : lens.fmt(v)} · `; }
  if (lens.level === 'district') { const v = d[lens.field]; val = `<b>${lens.label} (${d.adm2_name}):</b> ${v == null ? 'no data' : lens.fmt(v)} · `; }
  const t = TERRAIN[p.terrain]?.label ?? p.terrain;
  const f = p.feature ? ` + ${FEATURES[p.feature]}` : '';
  const up = state.upazilaNames?.[p.adm3_pcode] || '';
  el.innerHTML = `<b>${t}${f}</b> — ${up ? up + ', ' : ''}${d.adm2_name ?? ''}<br>${val}` +
    `${p.pop != null ? p.pop.toLocaleString() + ' people' : ''} · ${Math.round(p.elev_mean ?? 0)} m` +
    `${p.resource ? ' · <b>Resource:</b> ' + p.resource : ''}<div class="yl">${yieldChips(p)}</div>`;
  el.classList.add('show');
}

// ---------------------------------------------------------------- cities & wonders (DOM markers) with collision hiding
function addCities(cities) {
  const order = { capital: 0, major: 1, minor: 2 };
  const sorted = [...cities].sort((a, b) => order[a.kind] - order[b.kind] || b.pop - a.pop);
  for (const c of sorted) {
    const el = document.createElement('div');
    el.className = `city ${c.kind}`;
    const popTxt = c.kind === 'minor' ? '' : `<span class="pop">${c.pop >= 1e6 ? (c.pop / 1e6).toFixed(1) + 'M' : Math.round(c.pop / 1e3) + 'k'}</span>`;
    el.innerHTML = `${popTxt}${c.kind === 'capital' ? '<span class="star">★</span>' : ''}<span class="nm">${c.name}</span>`;
    el.title = `${c.name} — click for City View`;
    el.addEventListener('click', ev => { ev.stopPropagation(); Panels.openCity(c); });
    new maplibregl.Marker({ element: el, anchor: 'bottom' }).setLngLat([c.lng, c.lat]).addTo(map);
    state.cityEls.push({ el, c });
  }
}
function addWonders(wonders) {
  for (const w of wonders) {
    const el = document.createElement('div');
    el.className = 'wonder ' + w.kind;
    el.innerHTML = WONDER_SVG[w.kind] + `<span class="wn">${w.name}</span>`;
    el.addEventListener('click', ev => {
      ev.stopPropagation();
      new maplibregl.Popup({ offset: 14, maxWidth: '300px' }).setLngLat([w.lon, w.lat])
        .setHTML(`<b>${w.name}</b> <small>(${w.kind} wonder)</small><br><small><b>Rule:</b> ${w.rule}${w.detail ? ' — ' + w.detail : ''}<br><b>Source:</b> ${w.source}</small>`)
        .addTo(map);
    });
    new maplibregl.Marker({ element: el, anchor: 'left', offset: [-11, 0] }).setLngLat([w.lon, w.lat]).addTo(map);
    state.wonderEls.push({ el, w });
  }
}
function declutter() {
  const z = map.getZoom(), shown = [];
  const overlaps = (a, b) => !(a.right + 3 < b.left || b.right + 3 < a.left || a.bottom + 2 < b.top || b.bottom + 2 < a.top);
  for (const it of state.cityEls) {
    it.el.classList.remove('hidden');
    if (it.c.kind === 'minor' && z < 7) { it.el.classList.add('hidden'); continue; }
    const r = it.el.getBoundingClientRect();
    if (shown.some(s => overlaps(r, s))) it.el.classList.add('hidden'); else shown.push(r);
  }
  for (const it of state.wonderEls) {
    it.el.classList.remove('nolabel');
    if (z < 7.4) { it.el.classList.add('nolabel'); continue; }
    const r = it.el.getBoundingClientRect();
    if (shown.some(s => overlaps(r, s))) it.el.classList.add('nolabel'); else shown.push(r);
  }
}

// ---------------------------------------------------------------- highlight (used by Explorer / City View)
function highlight(level, code) {
  if (map.getLayer('district-hl')) map.setFilter('district-hl', ['==', ['get', 'adm2_pcode'], level === 'district' ? (code || '') : '']);
  if (map.getLayer('upazila-hl')) map.setFilter('upazila-hl', ['==', ['get', 'adm3_pcode'], level === 'upazila' ? (code || '') : '']);
}
async function ensureUpazilaLayer() {
  if (map.getSource('upazilas')) return;
  const gj = await loadJSON('data/upazilas.geojson');
  if (map.getSource('upazilas')) return;
  map.addSource('upazilas', { type: 'geojson', data: gj });
  map.addLayer({ id: 'upazila-hl', type: 'line', source: 'upazilas', filter: ['==', ['get', 'adm3_pcode'], ''],
    paint: { 'line-color': '#ffe08a', 'line-width': 3 } });
}
Object.assign(state, { highlight, ensureUpazilaLayer, map, setLens, LENSES, loadJSON });

// ---------------------------------------------------------------- boot
map.on('load', async () => {
  const [cols, rivers, districts, cities, points, transport, meta, cyclones, wonders, resources] = await dataP;
  Object.assign(state.data, { cities, wonders, resources, meta });
  state.hexes = hexFeatures(cols);
  state.districts = districts;
  for (const f of districts.features) state.districtIdx[f.properties.adm2_pcode] = f.properties;
  state.cities = cities;
  LENSES.find(l => l.id === 'gold').source = 'Night lights: ' + meta.nightlights.source;

  for (const [k, img] of Object.entries(PATTERNS)) map.addImage(k, img);
  for (const [k, v] of Object.entries(POINT_ICONS)) map.addImage('ic-' + k, v.img, { pixelRatio: v.ratio });
  for (const [k, [bg, fg, kind]] of Object.entries(RES_STYLE)) {
    const ic = canvasIcon(resDraw(kind), 22, true, bg, fg); map.addImage('res-' + k, ic.img, { pixelRatio: ic.ratio });
  }
  map.addSource('hexes', { type: 'geojson', data: state.hexes });
  map.addSource('rivers', { type: 'geojson', data: rivers });
  map.addSource('districts', { type: 'geojson', data: districts });
  map.addSource('transport', { type: 'geojson', data: transport });
  map.addSource('cyclones', { type: 'geojson', data: cyclones });

  map.addLayer({ id: 'hex-fill', type: 'fill', source: 'hexes', paint: { 'fill-color': terrainColorExpr() } });
  map.addLayer({ id: 'hex-feature', type: 'fill', source: 'hexes', filter: ['!=', ['coalesce', ['get', 'feature'], ''], ''],
    paint: { 'fill-pattern': ['concat', 'pat-', ['get', 'feature']] } });
  map.addLayer({ id: 'district-fill', type: 'fill', source: 'districts', layout: { visibility: 'none' }, paint: { 'fill-color': NO_DATA, 'fill-opacity': 0.9 } });
  map.addLayer({ id: 'hex-line', type: 'line', source: 'hexes', paint: {
    'line-color': '#1b1408', 'line-opacity': ['interpolate', ['linear'], ['zoom'], 5, 0.06, 9, 0.3], 'line-width': 0.6 } });
  map.addLayer({ id: 'rivers', type: 'line', source: 'rivers', layout: { 'line-cap': 'round', 'line-join': 'round' }, paint: {
    'line-color': '#2f78b3', 'line-width': ['interpolate', ['linear'], ['get', 'dis_av_cms'], 50, 0.6, 1000, 1.5, 10000, 3.5, 40000, 6] } });
  map.addLayer({ id: 'districts', type: 'line', source: 'districts', paint: { 'line-color': '#3a2a14', 'line-width': 0.8, 'line-opacity': 0.45 } });
  map.addLayer({ id: 'district-hl', type: 'line', source: 'districts', filter: ['==', ['get', 'adm2_pcode'], ''], paint: { 'line-color': '#ffe08a', 'line-width': 3 } });
  map.addLayer({ id: 'ferry', type: 'line', source: 'transport', filter: ['==', ['get', 'category'], 'ferry'], minzoom: 7,
    paint: { 'line-color': '#e9f2f7', 'line-width': 1, 'line-dasharray': [1, 2], 'line-opacity': 0.8 } });
  map.addLayer({ id: 'roads', type: 'line', source: 'transport', filter: ['==', ['get', 'category'], 'road'],
    paint: { 'line-color': '#7a3b1e', 'line-width': ['interpolate', ['linear'], ['zoom'], 6, 0.6, 10, 2.2], 'line-opacity': 0.7 } });
  map.addLayer({ id: 'rail', type: 'line', source: 'transport', filter: ['==', ['get', 'category'], 'rail'],
    paint: { 'line-color': '#2b2b2b', 'line-width': ['interpolate', ['linear'], ['zoom'], 6, 0.6, 10, 1.8], 'line-dasharray': [3, 2], 'line-opacity': 0.65 } });
  map.addLayer({ id: 'cyclone-tracks', type: 'line', source: 'cyclones', layout: { visibility: 'none', 'line-cap': 'round' },
    paint: { 'line-color': CYCLONE_COLORS, 'line-opacity': 0.85,
      'line-width': ['interpolate', ['linear'], ['coalesce', ['get', 'wind_kt'], 34], 34, 1, 64, 2, 100, 3.5, 127, 5] } });

  const wonderHex = new Set(wonders.map(w => w.h3));  // resources under a wonder are hidden so wonder clicks win
  const resFC = { type: 'FeatureCollection', features: resources.filter(r => !wonderHex.has(r.h3)).map(r => ({ type: 'Feature',
    properties: r, geometry: { type: 'Point', coordinates: h3.cellToLatLng(r.h3).reverse() } })) };
  map.addSource('resources', { type: 'geojson', data: resFC });
  map.addLayer({ id: 'resources', type: 'symbol', source: 'resources', minzoom: 7.3,
    layout: { 'icon-image': ['concat', 'res-', ['get', 'resource']], 'icon-allow-overlap': true,
      'icon-size': ['interpolate', ['linear'], ['zoom'], 7.3, 0.7, 10, 1] } });
  const ptsFC = { type: 'FeatureCollection', features: points.filter(p => POINT_ICONS[p.category])
    .map(p => ({ type: 'Feature', properties: p, geometry: { type: 'Point', coordinates: [p.lon, p.lat] } })) };
  map.addSource('points', { type: 'geojson', data: ptsFC });
  map.addLayer({ id: 'points', type: 'symbol', source: 'points',
    filter: ['any', ['in', ['get', 'category'], ['literal', ['airport', 'port']]],
      ['all', ['==', ['get', 'category'], 'power_plant'], ['>=', ['coalesce', ['get', 'capacity_mw'], 0], 300]], ['>=', ['zoom'], 8.5]],
    layout: { 'icon-image': ['concat', 'ic-', ['get', 'category']], 'icon-allow-overlap': false,
      'icon-size': ['interpolate', ['linear'], ['zoom'], 6, 0.6, 10, 0.9],
      'symbol-sort-key': ['match', ['get', 'category'], 'airport', 0, 'port', 1, 'power_plant', 2, 3] } });

  const popup = (lngLat, html) => new maplibregl.Popup({ closeButton: false, maxWidth: '280px' }).setLngLat(lngLat).setHTML(html).addTo(map);
  map.on('click', 'points', e => { const p = e.features[0].properties;
    const cap = p.capacity_mw != null && p.capacity_mw !== 'null' ? Math.round(p.capacity_mw).toLocaleString() + ' MW' : 'capacity unknown';
    const extra = p.category === 'power_plant' ? `${cap} · ${p.fuel ?? ''} · ${p.source}`
      : p.category === 'airport' ? `${p.iata ?? ''}${String(p.international) === 'true' ? ' · international' : ''}` : p.category.replace('_', ' ');
    popup(e.lngLat, `<b>${p.name || '(unnamed)'}</b><br><small>${extra}</small>`); });
  map.on('click', 'resources', e => { const p = e.features[0].properties; popup(e.lngLat, `<b>Resource: ${p.resource}</b><br><small>${p.src}</small>`); });
  map.on('click', 'cyclone-tracks', e => { const p = e.features[0].properties;
    const nm = p.name && p.name !== 'UNNAMED' && p.name !== 'null' ? p.name : 'Unnamed storm';
    popup(e.lngLat, `<b>${nm} (${p.season})</b><br><small>${p.category} · ${p.wind_kt} kt here</small>`); });
  for (const l of ['points', 'resources', 'cyclone-tracks']) {
    map.on('mouseenter', l, () => { map.getCanvas().style.cursor = 'pointer'; });
    map.on('mouseleave', l, () => { map.getCanvas().style.cursor = ''; });
  }
  const touch = matchMedia('(hover: none)').matches;
  map.on(touch ? 'click' : 'mousemove', 'hex-fill', e => showHexInfo(e.features[0].properties));
  map.on('mouseleave', 'hex-fill', () => { if (!touch) document.getElementById('info').classList.remove('show'); });

  const groups = ['map', 'yield', 'econ', 'people', 'hazard'];
  const bar = document.getElementById('lenses');
  bar.innerHTML = groups.map(g => LENSES.filter(l => l.group === g).map(l =>
    `<button data-id="${l.id}">${l.icon ? YIELD_ICONS[l.icon] : ''}${l.label}</button>`).join('')).join('<span class="sep"></span>');
  bar.addEventListener('click', e => { const b = e.target.closest('button'); if (b) setLens(b.dataset.id); });
  document.querySelector('#legend .lg-toggle').addEventListener('click', () => document.getElementById('legend').classList.toggle('collapsed'));
  if (window.innerWidth < 700) document.getElementById('legend').classList.add('collapsed');

  addCities(cities);
  addWonders(wonders);
  map.on('moveend', declutter);
  const start = location.hash.slice(1);
  setLens(LENSES.some(l => l.id === start) ? start : 'terrain');
  requestAnimationFrame(declutter);
  document.getElementById('loading')?.remove();
  Panels.init(state);
});
