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
]);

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
    const vals = state.cols[lens.field];
    breaks = quantileBreaks(vals, lens.ramp.length);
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
      const txt = lo == null ? `< ${lens.fmt(hi)}` : hi == null ? `≥ ${lens.fmt(lo)}` : `${lens.fmt(lo)} – ${lens.fmt(hi)}`;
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
  const parts = c.parts ? Object.entries(JSON.parse(c.parts)).map(([k, v]) => `${k}: ${v.toLocaleString()}`).join(' · ') : '';
  document.getElementById('info').innerHTML =
    `<b>${c.name}</b> (${c.kind}) — ${c.pop.toLocaleString()} <small>${c.pop_label}</small>${parts ? '<br><small>' + parts + '</small>' : ''}` +
    `<br><small>${c.adm2_name} district: ${d.pop_total?.toLocaleString()} people · literacy ${d.literacy_7plus}% · ` +
    `grid electricity ${d.elec_grid_pct}% · internet ${d.internet_15plus_pct}% · industry jobs ${d.emp_industry_pct?.toFixed(1)}%</small>`;
}

map.on('load', async () => {
  const [cols, rivers, districts, cities] = await dataP;
  state.cols = cols; state.districts = districts;
  for (const [k, img] of Object.entries(PATTERNS)) map.addImage(k, img);
  map.addSource('hexes', { type: 'geojson', data: hexFeatures(cols) });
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
    if (lens.level === 'district') {
      const d = state.districts.features.find(x => x.properties.adm2_pcode === p.adm2_pcode)?.properties;
      if (d) val = ` · ${lens.label}: ${d[lens.field] == null ? 'no data' : lens.fmt(d[lens.field])}`;
    }
    const stats = p.elev_mean != null
      ? ` · ${p.pop != null ? Math.round(p.pop).toLocaleString() + ' people' : ''} · elev ${Math.round(p.elev_mean)} m · crop ${pct(p.lc_crop_frac)} · seasonal water ${pct(p.water_seasonal_frac)}`
      : '';
    document.getElementById('info').textContent = `${t}${f}${where ? ' — ' + where : ''}${val}${stats}`;
  });
});
