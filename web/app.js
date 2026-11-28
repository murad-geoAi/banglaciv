// BanglaCiv — phase 2 prototype map: hex terrain + rivers + district borders.
const TERRAIN_COLORS = {
  plains: '#9cc25a', river: '#3b7fb6', coast: '#4f97c4', ocean: '#2b5f86', foreign: '#6b6656',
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

const map = new maplibregl.Map({
  container: 'map',
  style: { version: 8, sources: {}, layers: [{ id: 'bg', type: 'background', paint: { 'background-color': '#1d3a4a' } }] },
  center: [90.3, 23.7], zoom: 6.3, maxBounds: [[84, 18], [96.5, 28.5]],
});

new ResizeObserver(() => map.resize()).observe(document.getElementById('map'));

// start downloads immediately, in parallel with map init
const dataP = Promise.all([
  loadJSON('data/hexes.json'), loadJSON('data/rivers.geojson'), loadJSON('data/districts.geojson'),
]);

map.on('load', async () => {
  const [cols, rivers, districts] = await dataP;
  map.addSource('hexes', { type: 'geojson', data: hexFeatures(cols) });
  map.addSource('rivers', { type: 'geojson', data: rivers });
  map.addSource('districts', { type: 'geojson', data: districts });

  const match = ['match', ['get', 'terrain']];
  for (const [k, v] of Object.entries(TERRAIN_COLORS)) match.push(k, v);
  match.push('#ff00ff');
  map.addLayer({ id: 'hex-fill', type: 'fill', source: 'hexes', paint: { 'fill-color': match } });
  map.addLayer({ id: 'hex-line', type: 'line', source: 'hexes', paint: { 'line-color': '#00000033', 'line-width': 0.5 } });
  map.addLayer({ id: 'rivers', type: 'line', source: 'rivers', paint: {
    'line-color': '#2f78b3',
    'line-width': ['interpolate', ['linear'], ['get', 'dis_av_cms'], 50, 0.6, 1000, 1.5, 10000, 3.5, 40000, 6],
  }, layout: { 'line-cap': 'round', 'line-join': 'round' } });
  map.addLayer({ id: 'districts', type: 'line', source: 'districts', paint: { 'line-color': '#3a2a14', 'line-width': 0.8, 'line-opacity': 0.5 } });

  map.on('mousemove', 'hex-fill', (e) => {
    const p = e.features[0].properties;
    document.getElementById('info').textContent =
      `${p.terrain} · ${p.adm3_name ?? ''} ${p.adm2_name ? '(' + p.adm2_name + ')' : ''} · perm water ${p.water_perm_frac ?? '–'}`;
  });
});
