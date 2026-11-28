// BanglaCiv — terrain hexes, lenses, rivers, district borders, city banners.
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
const FEATURES = {
  floodplain: { label: 'Floodplain (seasonal water)' },
  forest:     { label: 'Forested hills' },
  sandbar:    { label: 'Sandbar in river' },
};
const NO_DATA = '#9a958a';

// Lenses: hex-level or district-level metric, coloured by quantile classes computed from the data.
const LENSES = [
  { id: 'terrain', label: 'Terrain' },
  { id: 'pop', label: 'Population', level: 'hex', field: 'pop_density_km2', unit: 'people/km²',
    ramp: ['#fff3d6', '#fdd08a', '#f9a04b', '#e9672b', '#c13a1c', '#7d1d0f'], fmt: v => Math.round(v).toLocaleString(),
    source: 'WorldPop 2022 scaled to BBS Census 2022 district totals' },
  { id: 'food', label: 'Food', level: 'hex', field: 'food', type: 'yield', fmt: v => String(v), unit: 'Food yield = round(5 × cropland share)',
    ramp: ['#f3eadb', '#e4e9b8', '#c6dc86', '#9cc65a', '#6aa63c', '#3f7f27'], source: 'ESA WorldCover cropland' },
  { id: 'production', label: 'Production', level: 'hex', field: 'production', type: 'yield', fmt: v => String(v), unit: 'Production yield: factories + industrial sites + power MW/100, quintiles',
    ramp: ['#f3eadb', '#e8d2bd', '#d3a98a', '#b77c5c', '#8f543a', '#5e321f'], source: 'OpenStreetMap + WRI GPPD' },
  { id: 'gold', label: 'Gold', level: 'hex', field: 'gold', type: 'yield', fmt: v => String(v), unit: 'Gold yield: night-light radiance, sextiles',
    ramp: ['#1b1f3a', '#3b3f6e', '#6b5d8a', '#b0876f', '#e2b45a', '#ffe08a'], source: 'VIIRS night lights' },
  { id: 'science', label: 'Science', level: 'hex', field: 'science', type: 'yield', fmt: v => String(v), unit: 'Science yield: 3 × universities + colleges, quintiles',
    ramp: ['#f3eadb', '#d7e3ee', '#a9c6e0', '#719fcb', '#3f74ad', '#1c477b'], source: 'OpenStreetMap' },
  { id: 'culture', label: 'Culture', level: 'hex', field: 'culture', type: 'yield', fmt: v => String(v), unit: 'Culture yield: heritage sites + 2 × museums, quintiles',
    ramp: ['#f3eadb', '#ead3e6', '#d4a6cf', '#b277b4', '#8a4b93', '#5c2a68'], source: 'OpenStreetMap' },
  { id: 'faith', label: 'Faith', level: 'hex', field: 'faith', type: 'yield', fmt: v => String(v), unit: 'Faith yield: places of worship (all religions), quintiles — data only',
    ramp: ['#f3eadb', '#ece0c2', '#dcc794', '#c4a865', '#9f8240', '#6f5a28'], source: 'OpenStreetMap (coverage varies)' },
  { id: 'garments', label: 'Garments', level: 'hex', field: 'n_factory_garment', type: 'count', unit: 'garment/textile factories mapped in OSM',
    ramp: ['#efe7d6', '#f3c7b8', '#e8907a', '#cf5a4a', '#a12f35', '#641a2a'], fmt: v => Math.round(v).toString(),
    source: 'OpenStreetMap (factories named garment/apparel/knit/textile…) — partial proxy' },
  { id: 'power', label: 'Power', level: 'hex', field: 'power_mw', type: 'count', unit: 'power plant capacity (MW)',
    ramp: ['#efe7d6', '#fbe3a1', '#f7c25c', '#ee9330', '#d1601d', '#94340f'], fmt: v => Math.round(v).toLocaleString(),
    source: 'WRI Global Power Plant Database + OpenStreetMap' },
  { id: 'floods', label: 'Floods', level: 'hex', field: 'flood100_frac', type: 'count', unit: 'share of land flooded in a 1-in-100-year river flood',
    ramp: ['#f5f1e6', '#d4e6ee', '#9fcbe0', '#5fa6cf', '#2c78b3', '#123f7a'], fmt: v => Math.round(v * 100) + '%',
    source: 'Copernicus EMS / GloFAS river flood hazard maps v2.1 (modelled)' },
  { id: 'cyclones', label: 'Cyclones', level: 'hex', field: 'cyclone_count', type: 'count', unit: 'storms (≥ 34 kt) passing within 100 km, 1960–2024',
    ramp: ['#f4efe6', '#e7d3e6', '#cfa6d4', '#ad74bd', '#84479f', '#58237a'], fmt: v => Math.round(v).toString(),
    source: 'NOAA IBTrACS v04r01 (IMD winds); tracks drawn on top', tracks: true },
  { id: 'quakes', label: 'Earthquakes', level: 'hex', field: 'quakes_100km', unit: 'M ≥ 4.5 earthquakes within 100 km since 1900',
    ramp: ['#f4efe6', '#f0dcc4', '#e3b48c', '#cf8458', '#ad5534', '#7a2f1c'], fmt: v => Math.round(v).toString(),
    source: 'USGS earthquake catalogue (ComCat)' },
  { id: 'elevation', label: 'Elevation', level: 'hex', field: 'elev_mean', unit: 'mean surface height (m)',
    ramp: ['#2f6b4f', '#6f9a58', '#b9c26f', '#e0cf8a', '#c79a63', '#8e6243'], fmt: v => Math.round(v) + ' m',
    source: 'Copernicus DEM GLO-90' },
  { id: 'literacy', label: 'Literacy', level: 'district', field: 'literacy_7plus', unit: '% aged 7+',
    ramp: ['#f2e6c9', '#cfdca6', '#9fca85', '#68ad6d', '#3b8a5a', '#1d5f45'], fmt: v => v.toFixed(1) + '%',
    source: 'BBS Census 2022' },
  { id: 'electricity', label: 'Electricity', level: 'district', field: 'elec_grid_pct', unit: '% households on national grid',
    ramp: ['#2b2b3d', '#4b4469', '#7a5f8f', '#b884a0', '#e7b49b', '#ffe8a8'], fmt: v => v.toFixed(1) + '%',
    source: 'BBS Census 2022' },
  { id: 'internet', label: 'Internet', level: 'district', field: 'internet_15plus_pct', unit: '% aged 15+ using internet',
    ramp: ['#eef0f7', '#c9d3ea', '#9fb3dc', '#6f8fc9', '#4467ad', '#22417f'], fmt: v => v.toFixed(1) + '%',
    source: 'BBS Census 2022' },
  { id: 'urban', label: 'Urban share', level: 'district', field: 'urban_pct', unit: '% of population urban',
    ramp: ['#f4efe6', '#e2d3bd', '#c9ad8c', '#a7835f', '#7e5b3d', '#523822'], fmt: v => v.toFixed(1) + '%',
    source: 'BBS Census 2022' },
  { id: 'industry', label: 'Industry jobs', level: 'district', field: 'emp_industry_pct', unit: '% of employed in industry',
    ramp: ['#f3eee8', '#dcc9c0', '#c3a092', '#a87466', '#8a4a43', '#5e2a2a'], fmt: v => v.toFixed(1) + '%',
    source: 'BBS Census 2022' },
];

async function loadJSON(url) { const r = await fetch(url); if (!r.ok) throw new Error(url); return r.json(); }

function hexFeatures(cols) {
  const n = cols.h3.length, feats = new Array(n);
  const keys = Object.keys(cols);
  for (let i = 0; i < n; i++) {
    const ring = h3.cellToBoundary(cols.h3[i], true);
    const props = {};
    for (const k of keys) props[k] = cols[k][i];
    if (props.adm2_pcode != null) {  // Bangladesh hex: derived metrics
      props.n_factories = (props.n_factory_garment ?? 0) + (props.n_factory_other ?? 0) + (props.n_industrial_area ?? 0);
      props.n_science = (props.n_university ?? 0) + (props.n_college ?? 0);
      const landKm2 = 36.1 * Math.max(props.land_frac ?? 1, 0.05);
      props.worship_density = props.n_worship == null ? null : 10 * props.n_worship / landKm2;
      props.km_roads = (props.km_road_national ?? 0) + (props.km_road_regional ?? 0);
      if (props.power_mw == null) props.power_mw = 0;
    }
    feats[i] = { type: 'Feature', id: i, properties: props, geometry: { type: 'Polygon', coordinates: [ring] } };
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
  const ctx = c.getContext('2d'); draw(ctx, size);
  return ctx.getImageData(0, 0, size, size);
}
const PATTERNS = {
  'pat-floodplain': makePattern((x, s) => {
    x.strokeStyle = 'rgba(40,110,170,0.55)'; x.lineWidth = 1.6;
    x.beginPath(); x.moveTo(0, s * 0.35); x.quadraticCurveTo(s / 4, s * 0.2, s / 2, s * 0.35);
    x.quadraticCurveTo(s * 0.75, s * 0.5, s, s * 0.35); x.stroke();
  }),
  'pat-forest': makePattern((x) => {
    x.fillStyle = 'rgba(25,70,30,0.7)';
    for (const [a, b] of [[4, 5], [12, 12]]) { x.beginPath(); x.moveTo(a, b - 4); x.lineTo(a + 3, b + 2); x.lineTo(a - 3, b + 2); x.fill(); }
  }),
  'pat-sandbar': makePattern((x) => {
    x.fillStyle = 'rgba(235,215,150,0.9)';
    for (const [a, b] of [[3, 4], [11, 7], [6, 12], [14, 14]]) { x.beginPath(); x.ellipse(a, b, 2.5, 1.2, 0, 0, 7); x.fill(); }
  }),
};

const map = new maplibregl.Map({
  container: 'map',
  style: { version: 8, sources: {}, layers: [{ id: 'bg', type: 'background', paint: { 'background-color': '#1d3a4a' } }] },
  center: [90.3, 23.7], zoom: 6.3, maxBounds: [[84, 18], [96.5, 28.5]],
});
new ResizeObserver(() => map.resize()).observe(document.getElementById('map'));

const dataP = Promise.all([
  loadJSON('data/hexes.json'), loadJSON('data/rivers.geojson'), loadJSON('data/districts.geojson'), loadJSON('data/cities.json'),
  loadJSON('data/points.json'), loadJSON('data/transport.geojson'), loadJSON('data/meta.json'),
  loadJSON('data/cyclones.geojson'), loadJSON('data/wonders.json'),
]);

// resource icons (original, canvas-drawn)
const RES_STYLE = {
  'Natural gas': ['#e8f1ff', '#2f6fb3', 'flame'], 'Coal': ['#e9e6e1', '#2b2b2b', 'rock'], 'Stone': ['#ece8e2', '#6d6a63', 'rock'],
  'Tea': ['#eaf6e3', '#2f7d32', 'leaf'], 'Shrimp & fish farms': ['#fff0ea', '#d0603c', 'fish'],
  'Garments': ['#fbeef3', '#a12f5e', 'shirt'], 'Hilsa (big rivers)': ['#e7f3fb', '#2a6ea6', 'fish'], 'Rice paddies': ['#f6f3dc', '#8a8a1e', 'grain'],
};
function resIcon(bg, fg, kind, size = 22) {
  const r = window.devicePixelRatio > 1 ? 2 : 1;
  const c = document.createElement('canvas'); c.width = c.height = size * r;
  const x = c.getContext('2d'); x.scale(r, r);
  x.fillStyle = bg; x.strokeStyle = fg; x.lineWidth = 1.5;
  x.beginPath(); x.moveTo(size / 2, 1.5); x.lineTo(size - 1.5, size / 2); x.lineTo(size / 2, size - 1.5); x.lineTo(1.5, size / 2); x.closePath();
  x.fill(); x.stroke(); x.fillStyle = fg; x.strokeStyle = fg; const m = size / 2;
  if (kind === 'flame') { x.beginPath(); x.moveTo(m, m - 6); x.quadraticCurveTo(m + 6, m, m, m + 5); x.quadraticCurveTo(m - 6, m, m, m - 6); x.fill(); }
  if (kind === 'rock') { x.beginPath(); x.moveTo(m - 5, m + 3); x.lineTo(m - 2, m - 4); x.lineTo(m + 4, m - 2); x.lineTo(m + 5, m + 3); x.closePath(); x.fill(); }
  if (kind === 'leaf') { x.beginPath(); x.ellipse(m, m, 3, 6, 0.6, 0, 7); x.fill(); }
  if (kind === 'fish') { x.beginPath(); x.ellipse(m - 1, m, 5, 2.6, 0, 0, 7); x.fill(); x.beginPath(); x.moveTo(m + 3, m); x.lineTo(m + 6, m - 3); x.lineTo(m + 6, m + 3); x.fill(); }
  if (kind === 'shirt') { x.fillRect(m - 3, m - 3, 6, 7); x.fillRect(m - 6, m - 3, 3, 3); x.fillRect(m + 3, m - 3, 3, 3); }
  if (kind === 'grain') { x.lineWidth = 1.4; x.beginPath(); x.moveTo(m, m + 6); x.lineTo(m, m - 5); x.stroke();
    for (const dy of [-4, -1, 2]) { x.beginPath(); x.ellipse(m - 2, m + dy, 1.6, 1, -0.6, 0, 7); x.fill(); x.beginPath(); x.ellipse(m + 2, m + dy, 1.6, 1, 0.6, 0, 7); x.fill(); } }
  return { img: x.getImageData(0, 0, size * r, size * r), ratio: r };
}
const WONDER_SVG = {
  natural: '<svg viewBox="0 0 24 24" width="22" height="22"><circle cx="12" cy="12" r="11" fill="#2f5e3e" stroke="#e8c77a" stroke-width="1.5"/><path d="M4 17 L9.5 9 L12.5 13 L15 10 L20 17 Z" fill="#e8c77a"/></svg>',
  built: '<svg viewBox="0 0 24 24" width="22" height="22"><circle cx="12" cy="12" r="11" fill="#7a3b1e" stroke="#e8c77a" stroke-width="1.5"/><path d="M6 9 L12 5 L18 9 Z M7 10h10v1.2H7z M8 11.5h1.6v5H8z M11.2 11.5h1.6v5h-1.6z M14.4 11.5H16v5h-1.6z M6.5 17h11v1.4h-11z" fill="#e8c77a"/></svg>',
};
const CYCLONE_COLORS = ['match', ['get', 'category'],
  'Super Cyclonic Storm', '#ff2d6f', 'Extremely Severe Cyclonic Storm', '#ff5a3c', 'Very Severe Cyclonic Storm', '#ff9a3c',
  'Severe Cyclonic Storm', '#ffd04a', 'Cyclonic Storm', '#fff59a', '#d8d8d8'];

// ---- original map icons, drawn on canvas (no external assets) ----
function icon(draw, size = 28) {
  const r = window.devicePixelRatio > 1 ? 2 : 1;
  const c = document.createElement('canvas'); c.width = c.height = size * r;
  const x = c.getContext('2d'); x.scale(r, r);
  x.fillStyle = '#fbf5e6'; x.strokeStyle = '#3b2410'; x.lineWidth = 1.5;
  x.beginPath(); x.arc(size / 2, size / 2, size / 2 - 1.5, 0, 7); x.fill(); x.stroke();
  draw(x, size);
  return { img: x.getImageData(0, 0, size * r, size * r), ratio: r };
}
const ICONS = {
  airport: icon((x, s) => { x.fillStyle = '#2f5e7e'; x.beginPath(); x.moveTo(s/2, 5); x.lineTo(s/2+2, s/2-1); x.lineTo(s-6, s/2+3);
    x.lineTo(s-6, s/2+5); x.lineTo(s/2+2, s/2+3); x.lineTo(s/2+1.5, s-8); x.lineTo(s/2+4, s-6); x.lineTo(s/2+4, s-5);
    x.lineTo(s/2-4, s-5); x.lineTo(s/2-4, s-6); x.lineTo(s/2-1.5, s-8); x.lineTo(s/2-2, s/2+3); x.lineTo(6, s/2+5);
    x.lineTo(6, s/2+3); x.lineTo(s/2-2, s/2-1); x.closePath(); x.fill(); }),
  port: icon((x, s) => { x.strokeStyle = '#1f4f7a'; x.lineWidth = 2.2; x.beginPath(); x.arc(s/2, 8.5, 2.5, 0, 7);
    x.moveTo(s/2, 11); x.lineTo(s/2, s-6); x.moveTo(s/2-5, 13.5); x.lineTo(s/2+5, 13.5);
    x.moveTo(7, s/2+2); x.quadraticCurveTo(8, s-6, s/2, s-6); x.quadraticCurveTo(s-8, s-6, s-7, s/2+2); x.stroke(); }),
  power_plant: icon((x, s) => { x.fillStyle = '#d98a14'; x.beginPath(); x.moveTo(s/2+2, 5); x.lineTo(8, s/2+2);
    x.lineTo(s/2, s/2+2); x.lineTo(s/2-2, s-5); x.lineTo(s-8, s/2-2); x.lineTo(s/2, s/2-2); x.closePath(); x.fill(); }),
  university: icon((x, s) => { x.fillStyle = '#23457a'; x.beginPath(); x.moveTo(5, s/2-2); x.lineTo(s/2, 7);
    x.lineTo(s-5, s/2-2); x.lineTo(s/2, s/2+3); x.closePath(); x.fill();
    x.fillRect(s/2-6, s/2+1, 12, 5); x.fillRect(s-8, s/2-2, 1.5, 8); }),
};

const state = { lens: 'terrain', districts: null, cols: null };

function terrainColorExpr() {
  const m = ['match', ['get', 'terrain']];
  for (const [k, v] of Object.entries(TERRAIN)) m.push(k, v.color);
  m.push('#ff00ff');
  return m;
}

function lensColorExpr(lens, breaks) {
  const step = ['step', ['to-number', ['get', lens.field]], lens.ramp[0]];
  breaks.forEach((b, i) => step.push(b, lens.ramp[Math.min(i + 1, lens.ramp.length - 1)]));
  const water = ['match', ['get', 'terrain'], ['ocean', 'coast', 'river'], true, false];
  return ['case',
    ['==', ['get', 'terrain'], 'foreign'], TERRAIN.foreign.color,
    water, TERRAIN[ 'river' ].color,
    ['==', ['get', lens.field], null], NO_DATA,
    step];
}

function setLens(id) {
  state.lens = id;
  const lens = LENSES.find(l => l.id === id);
  if (map.getLayer('cyclone-tracks')) map.setLayoutProperty('cyclone-tracks', 'visibility', lens.tracks ? 'visible' : 'none');
  document.querySelectorAll('#lenses button').forEach(b => b.classList.toggle('on', b.dataset.id === id));
  const legend = document.getElementById('legend');
  if (id === 'terrain') {
    map.setPaintProperty('hex-fill', 'fill-color', terrainColorExpr());
    map.setLayoutProperty('hex-feature', 'visibility', 'visible');
    map.setLayoutProperty('district-fill', 'visibility', 'none');
    legend.innerHTML = '<b>Terrain</b>' + Object.values(TERRAIN).map(t =>
      `<div class="row"><span class="sw" style="background:${t.color}"></span>${t.label}</div>`).join('');
    return;
  }
  map.setLayoutProperty('hex-feature', 'visibility', 'none');
  let breaks;
  if (lens.level === 'hex') {
    const vals = state.hexes.features.filter(f => f.properties.adm2_pcode != null).map(f => f.properties[lens.field]);
    breaks = lens.type === 'yield' ? [0.5, 1.5, 2.5, 3.5, 4.5] : lens.type === 'count'
      ? [1e-9, ...quantileBreaks(vals.filter(v => v > 0), lens.ramp.length - 1)]
      : quantileBreaks(vals, lens.ramp.length);
    map.setPaintProperty('hex-fill', 'fill-color', lensColorExpr(lens, breaks));
    map.setLayoutProperty('district-fill', 'visibility', 'none');
  } else {
    breaks = quantileBreaks(state.districts.features.map(f => f.properties[lens.field]), lens.ramp.length);
    // dim terrain underneath, colour districts on top
    map.setPaintProperty('hex-fill', 'fill-color', terrainColorExpr());
    map.setPaintProperty('district-fill', 'fill-color', lensColorExpr(lens, breaks));
    map.setLayoutProperty('district-fill', 'visibility', 'visible');
  }
  const edges = [null, ...breaks];
  legend.innerHTML = `<b>${lens.label}</b><div class="unit">${lens.unit}</div>` +
    lens.ramp.slice(0, edges.length).map((c, i) => {
      const lo = edges[i], hi = edges[i + 1];
      let txt = lo == null ? `< ${lens.fmt(hi)}` : hi == null ? `≥ ${lens.fmt(lo)}` : `${lens.fmt(lo)} – ${lens.fmt(hi)}`;
      if (lens.type === 'yield') txt = `${i}`;
      if (lens.type === 'count' && i === 0) txt = 'none';
      if (lens.type === 'count' && i === 1) txt = hi == null ? '> 0' : `> 0 – ${lens.fmt(hi)}`;
      return `<div class="row"><span class="sw" style="background:${c}"></span>${txt}</div>`;
    }).join('') + `<div class="row"><span class="sw" style="background:${NO_DATA}"></span>no data</div>` +
    `<div class="src">${lens.source}</div>`;
}

function addCities(cities) {
  for (const c of cities) {
    const el = document.createElement('div');
    el.className = `city ${c.kind}`;
    const pop = c.kind === 'minor' ? '' : `<span class="pop">${(c.pop / 1e6).toFixed(c.pop >= 1e6 ? 1 : 2)}M</span>`;
    el.innerHTML = `<span class="star">${c.kind === 'capital' ? '★' : ''}</span><span class="nm">${c.name}</span>${pop}`;
    el.title = `${c.name}: ${c.pop.toLocaleString()} — ${c.pop_label}`;
    el.addEventListener('click', (e) => { e.stopPropagation(); showCity(c); });
    new maplibregl.Marker({ element: el, anchor: 'bottom' }).setLngLat([c.lng, c.lat]).addTo(map);
  }
  const updateMinor = () => document.body.classList.toggle('show-minor', map.getZoom() >= 7.2);
  map.on('zoom', updateMinor); updateMinor();
}

function showCity(c) {
  const d = state.districts.features.find(f => f.properties.adm2_pcode === c.adm2_pcode)?.properties ?? {};
  const ds = JSON.parse(c.districts || '[]').map(x => x.name).join(', ');
  const parts = c.parts ? Object.entries(JSON.parse(c.parts)).map(([k, v]) => `${k}: ${v.toLocaleString()}`).join(' · ') : '';
  document.getElementById('info').innerHTML =
    `<b>${c.name}</b>${c.nickname ? ' “' + c.nickname + '”' : ''} (${c.kind}) — ${c.pop.toLocaleString()} <small>${c.pop_label}</small>${parts ? '<br><small>' + parts + '</small>' : ''}` +
    `<br><small>Known for: ${c.tagline} · Yields 🌾${c.food} ⚙${c.production} ◉${c.gold} ⚗${c.science} ♪${c.culture} ✦${c.faith}${ds ? ' · Districts: ' + ds : ''}</small>` +
    `<br><small>${c.adm2_name} district: ${d.pop_total?.toLocaleString()} people · literacy ${d.literacy_7plus}% · ` +
    `grid electricity ${d.elec_grid_pct}% · internet ${d.internet_15plus_pct}% · industry jobs ${d.emp_industry_pct?.toFixed(1)}%</small>`;
}

map.on('load', async () => {
  const [cols, rivers, districts, cities, points, transport, meta, cyclones, wonders] = await dataP;
  state.cols = cols; state.districts = districts;
  LENSES.find(l => l.id === 'gold').source = 'Night lights: ' + meta.nightlights.source;
  for (const [k, img] of Object.entries(PATTERNS)) map.addImage(k, img);
  state.hexes = hexFeatures(cols);
  map.addSource('hexes', { type: 'geojson', data: state.hexes });
  map.addSource('rivers', { type: 'geojson', data: rivers });
  map.addSource('districts', { type: 'geojson', data: districts });

  map.addLayer({ id: 'hex-fill', type: 'fill', source: 'hexes', paint: { 'fill-color': terrainColorExpr() } });
  map.addLayer({ id: 'hex-feature', type: 'fill', source: 'hexes', filter: ['!=', ['get', 'feature'], ''],
    paint: { 'fill-pattern': ['concat', 'pat-', ['get', 'feature']] } });
  map.addLayer({ id: 'district-fill', type: 'fill', source: 'districts', layout: { visibility: 'none' },
    paint: { 'fill-color': NO_DATA, 'fill-opacity': 0.88 } });
  map.addLayer({ id: 'hex-line', type: 'line', source: 'hexes', paint: {
    'line-color': '#1b1408', 'line-opacity': ['interpolate', ['linear'], ['zoom'], 5, 0.08, 9, 0.3], 'line-width': 0.6 } });
  map.addLayer({ id: 'rivers', type: 'line', source: 'rivers', paint: {
    'line-color': '#2f78b3',
    'line-width': ['interpolate', ['linear'], ['get', 'dis_av_cms'], 50, 0.6, 1000, 1.5, 10000, 3.5, 40000, 6],
  }, layout: { 'line-cap': 'round', 'line-join': 'round' } });
  map.addLayer({ id: 'districts', type: 'line', source: 'districts', paint: { 'line-color': '#3a2a14', 'line-width': 0.8, 'line-opacity': 0.45 } });

  map.addSource('transport', { type: 'geojson', data: transport });
  map.addLayer({ id: 'ferry', type: 'line', source: 'transport', filter: ['==', ['get', 'category'], 'ferry'],
    paint: { 'line-color': '#e9f2f7', 'line-width': 1, 'line-dasharray': [1, 2], 'line-opacity': 0.8 }, minzoom: 7 });
  map.addLayer({ id: 'roads', type: 'line', source: 'transport', filter: ['==', ['get', 'category'], 'road'],
    paint: { 'line-color': '#7a3b1e', 'line-width': ['interpolate', ['linear'], ['zoom'], 6, 0.6, 10, 2.2], 'line-opacity': 0.75 } });
  map.addLayer({ id: 'rail', type: 'line', source: 'transport', filter: ['==', ['get', 'category'], 'rail'],
    paint: { 'line-color': '#2b2b2b', 'line-width': ['interpolate', ['linear'], ['zoom'], 6, 0.6, 10, 1.8], 'line-dasharray': [3, 2], 'line-opacity': 0.7 } });

  map.addSource('cyclones', { type: 'geojson', data: cyclones });
  map.addLayer({ id: 'cyclone-tracks', type: 'line', source: 'cyclones', layout: { visibility: 'none', 'line-cap': 'round' },
    filter: ['>=', ['coalesce', ['get', 'wind_kt'], 0], 34],
    paint: { 'line-color': CYCLONE_COLORS, 'line-opacity': 0.85,
      'line-width': ['interpolate', ['linear'], ['coalesce', ['get', 'wind_kt'], 34], 34, 1, 64, 2, 100, 3.5, 127, 5] } });
  map.on('click', 'cyclone-tracks', (e) => {
    const p = e.features[0].properties;
    new maplibregl.Popup({ closeButton: false }).setLngLat(e.lngLat)
      .setHTML(`<b>${p.name && p.name !== 'UNNAMED' ? p.name : 'Unnamed storm'} (${p.season})</b><br><small>${p.category} · ${p.wind_kt} kt here</small>`).addTo(map);
  });
  for (const [k, v] of Object.entries(ICONS)) map.addImage('ic-' + k, v.img, { pixelRatio: v.ratio });
  const ptsFC = { type: 'FeatureCollection', features: points
    .filter(p => ICONS[p.category])
    .map(p => ({ type: 'Feature', properties: p, geometry: { type: 'Point', coordinates: [p.lon, p.lat] } })) };
  map.addSource('points', { type: 'geojson', data: ptsFC });
  map.addLayer({ id: 'points', type: 'symbol', source: 'points',
    filter: ['any',
      ['in', ['get', 'category'], ['literal', ['airport', 'port']]],
      ['all', ['==', ['get', 'category'], 'power_plant'], ['>=', ['coalesce', ['get', 'capacity_mw'], 0], 300]],
      ['>=', ['zoom'], 8.5]],
    layout: { 'icon-image': ['concat', 'ic-', ['get', 'category']], 'icon-allow-overlap': false,
      'icon-size': ['interpolate', ['linear'], ['zoom'], 6, 0.6, 10, 0.9],
      'symbol-sort-key': ['match', ['get', 'category'], 'airport', 0, 'port', 1, 'power_plant', 2, 3] } });
  map.on('click', 'points', (e) => {
    const p = e.features[0].properties;
    const extra = p.category === 'power_plant'
      ? `${p.capacity_mw && p.capacity_mw !== 'null' ? Math.round(p.capacity_mw).toLocaleString() + ' MW' : 'capacity unknown'} · ${p.fuel ?? ''} · ${p.source}`
      : p.category === 'airport' ? `${p.iata ?? ''}${p.international ? ' · international' : ''}` : p.category.replace('_', ' ');
    new maplibregl.Popup({ closeButton: false }).setLngLat(e.lngLat)
      .setHTML(`<b>${p.name || '(unnamed)'}</b><br><small>${extra}</small>`).addTo(map);
  });
  for (const [k, [bg, fg, kind]] of Object.entries(RES_STYLE)) { const ic = resIcon(bg, fg, kind); map.addImage('res-' + k, ic.img, { pixelRatio: ic.ratio }); }
  const resFC = { type: 'FeatureCollection', features: state.hexes.features.filter(f => f.properties.resource)
    .map(f => ({ type: 'Feature', properties: { resource: f.properties.resource, src: f.properties.resource_source },
      geometry: { type: 'Point', coordinates: h3.cellToLatLng(f.properties.h3).reverse() } })) };
  map.addSource('resources', { type: 'geojson', data: resFC });
  map.addLayer({ id: 'resources', type: 'symbol', source: 'resources', minzoom: 7.3,
    layout: { 'icon-image': ['concat', 'res-', ['get', 'resource']], 'icon-allow-overlap': true,
      'icon-size': ['interpolate', ['linear'], ['zoom'], 7.3, 0.7, 10, 1] } });
  map.on('click', 'resources', (e) => {
    const p = e.features[0].properties;
    new maplibregl.Popup({ closeButton: false }).setLngLat(e.lngLat).setHTML(`<b>Resource: ${p.resource}</b><br><small>${p.src}</small>`).addTo(map);
  });
  for (const w of wonders) {
    const el = document.createElement('div');
    el.className = 'wonder ' + w.kind;
    el.innerHTML = WONDER_SVG[w.kind] + `<span class="wn">${w.name}</span>`;
    el.addEventListener('click', (ev) => {
      ev.stopPropagation();
      new maplibregl.Popup({ closeButton: true, offset: 14 }).setLngLat([w.lon, w.lat])
        .setHTML(`<b>${w.name}</b> <small>(${w.kind} wonder)</small><br><small><b>Rule:</b> ${w.rule}${w.detail ? ' — ' + w.detail : ''}<br><b>Source:</b> ${w.source}</small>`).addTo(map);
    });
    new maplibregl.Marker({ element: el, anchor: 'center' }).setLngLat([w.lon, w.lat]).addTo(map);
  }
  map.on('mouseenter', 'points', () => map.getCanvas().style.cursor = 'pointer');
  map.on('mouseleave', 'points', () => map.getCanvas().style.cursor = '');

  const bar = document.getElementById('lenses');
  bar.innerHTML = LENSES.map(l => `<button data-id="${l.id}">${l.label}</button>`).join('');
  bar.addEventListener('click', e => { if (e.target.dataset.id) setLens(e.target.dataset.id); });
  setLens('terrain');
  addCities(cities);

  const pct = v => v == null ? '–' : Math.round(v * 100) + '%';
  map.on('mousemove', 'hex-fill', (e) => {
    const p = e.features[0].properties;
    const t = TERRAIN[p.terrain]?.label ?? p.terrain;
    const f = p.feature ? ` + ${FEATURES[p.feature].label}` : '';
    const where = p.adm3_name ? `${p.adm3_name}, ${p.adm2_name}` : '';
    const lens = LENSES.find(l => l.id === state.lens);
    let val = '';
    if (lens.level === 'hex' && p.adm2_pcode != null) {
      const v = p[lens.field];
      val = ` · ${lens.label}: ${v == null ? 'no data' : lens.fmt ? lens.fmt(v) : v}`;
    } else if (lens.level === 'district') {
      const d = state.districts.features.find(x => x.properties.adm2_pcode === p.adm2_pcode)?.properties;
      if (d) val = ` · ${lens.label}: ${d[lens.field] == null ? 'no data' : lens.fmt(d[lens.field])}`;
    }
    const yields = p.food != null ? ` · 🌾${p.food} ⚙${p.production} ◉${p.gold} ⚗${p.science} ♪${p.culture} ✦${p.faith}` : '';
    const res = p.resource ? ` · resource: ${p.resource}` : '';
    const stats = p.elev_mean != null
      ? ` · ${p.pop != null ? Math.round(p.pop).toLocaleString() + ' people' : ''} · elev ${Math.round(p.elev_mean)} m · crop ${pct(p.lc_crop_frac)} · seasonal water ${pct(p.water_seasonal_frac)}`
      : '';
    document.getElementById('info').textContent = `${t}${f}${where ? ' — ' + where : ''}${val}${yields}${res}${stats}`;
  });
});
