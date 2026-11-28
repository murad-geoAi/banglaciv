// BanglaCiv — phase 3 map: painted terrain hexes, feature overlays, rivers, district borders.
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

// small procedural patterns for feature overlays (no external assets)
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
  'pat-forest': makePattern((x, s) => {
    x.fillStyle = 'rgba(25,70,30,0.7)';
    for (const [a, b] of [[4, 5], [12, 12]]) { x.beginPath(); x.moveTo(a, b - 4); x.lineTo(a + 3, b + 2); x.lineTo(a - 3, b + 2); x.fill(); }
  }),
  'pat-sandbar': makePattern((x, s) => {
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
  loadJSON('data/hexes.json'), loadJSON('data/rivers.geojson'), loadJSON('data/districts.geojson'),
]);

function buildLegend() {
  const el = document.getElementById('legend');
  el.innerHTML = '<b>Terrain</b>' + Object.values(TERRAIN).map(t =>
    `<div class="row"><span class="sw" style="background:${t.color}"></span>${t.label}</div>`).join('');
}

map.on('load', async () => {
  const [cols, rivers, districts] = await dataP;
  for (const [k, img] of Object.entries(PATTERNS)) map.addImage(k, img);
  map.addSource('hexes', { type: 'geojson', data: hexFeatures(cols) });
  map.addSource('rivers', { type: 'geojson', data: rivers });
  map.addSource('districts', { type: 'geojson', data: districts });

  const match = ['match', ['get', 'terrain']];
  for (const [k, v] of Object.entries(TERRAIN)) match.push(k, v.color);
  match.push('#ff00ff');
  map.addLayer({ id: 'hex-fill', type: 'fill', source: 'hexes', paint: { 'fill-color': match } });
  map.addLayer({ id: 'hex-feature', type: 'fill', source: 'hexes', filter: ['!=', ['get', 'feature'], ''],
    paint: { 'fill-pattern': ['concat', 'pat-', ['get', 'feature']] } });
  map.addLayer({ id: 'hex-line', type: 'line', source: 'hexes', paint: {
    'line-color': '#1b1408', 'line-opacity': ['interpolate', ['linear'], ['zoom'], 5, 0.08, 9, 0.3], 'line-width': 0.6 } });
  map.addLayer({ id: 'rivers', type: 'line', source: 'rivers', paint: {
    'line-color': '#2f78b3',
    'line-width': ['interpolate', ['linear'], ['get', 'dis_av_cms'], 50, 0.6, 1000, 1.5, 10000, 3.5, 40000, 6],
  }, layout: { 'line-cap': 'round', 'line-join': 'round' } });
  map.addLayer({ id: 'districts', type: 'line', source: 'districts', paint: { 'line-color': '#3a2a14', 'line-width': 0.8, 'line-opacity': 0.45 } });
  buildLegend();

  const pct = v => v == null ? '–' : Math.round(v * 100) + '%';
  map.on('mousemove', 'hex-fill', (e) => {
    const p = e.features[0].properties;
    const t = TERRAIN[p.terrain]?.label ?? p.terrain;
    const f = p.feature ? ` + ${FEATURES[p.feature].label}` : '';
    const where = p.adm3_name ? `${p.adm3_name}, ${p.adm2_name}` : '';
    const stats = p.elev_mean != null
      ? ` · elev ${Math.round(p.elev_mean)} m · slope ${p.slope_mean.toFixed(1)}° · crop ${pct(p.lc_crop_frac)} · tree ${pct(p.lc_tree_frac)} · seasonal water ${pct(p.water_seasonal_frac)}`
      : '';
    document.getElementById('info').textContent = `${t}${f}${where ? ' — ' + where : ''}${stats}`;
  });
});
