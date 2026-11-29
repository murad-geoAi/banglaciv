// BanglaCiv — side drawer panels: City View, Advisors, Explorer, About (?).
/* global h3, marked, YIELD_ICONS, YIELD_NAMES, DISTRICT_ICONS, UI_ICONS, ADVISOR_STYLE, advisorFace */

const REPO_URL = 'https://github.com/murad-geoAi/banglaciv';
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const nf = (v, d = 0) => v == null || !isFinite(v) ? '–' : Number(v).toLocaleString(undefined, { maximumFractionDigits: d, minimumFractionDigits: d });

const Panels = (() => {
  let S = null;            // shared map state from app.js
  const T = {};            // lazily loaded tables
  const drawer = () => document.getElementById('drawer');

  function open(title, html, wide = false, which = '') {
    const d = drawer();
    d.querySelector('h2').innerHTML = title;
    d.querySelector('.body').innerHTML = html;
    d.classList.toggle('wide', wide);
    d.classList.add('open');
    d.querySelector('.body').scrollTop = 0;  // after 'open': scrollTop is ignored while the drawer is display:none
    document.querySelectorAll('.tb-btn').forEach(b => b.classList.toggle('on', b.dataset.panel === which));
  }
  function close() {
    drawer().classList.remove('open');
    document.querySelectorAll('.tb-btn').forEach(b => b.classList.remove('on'));
    S.highlight(null, null);
  }
  async function table(name) {
    if (!T[name]) T[name] = await S.loadJSON('data/' + name);
    return T[name];
  }

  // ------------------------------------------------------------ City View
  async function openCity(c) {
    const dists = await table('districts.json');
    const d = dists.find(x => x.adm2_pcode === c.adm2_pcode) || {};
    const k = c.kind === 'minor' ? 1 : 2;
    const tiles = new Set(h3.gridDisk(c.h3, k));
    const hexes = S.hexes.features.filter(f => tiles.has(f.properties.h3) && f.properties.adm2_pcode != null).map(f => f.properties);
    const mean = key => { const v = hexes.map(p => p[key]).filter(x => x != null); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null; };
    const parts = c.parts ? Object.entries(JSON.parse(c.parts)).map(([n, v]) => `${esc(n)}: ${nf(v)}`).join(' · ') : '';
    const districts = JSON.parse(c.districts || '[]');
    const wonders = JSON.parse(c.wonders_near || '[]');
    const yields = Object.keys(YIELD_NAMES).map(y => `<div class="yc">${YIELD_ICONS[y]}<b>${nf(c[y])}</b>${YIELD_NAMES[y]}</div>`).join('');
    const ag = d.emp_agriculture_pct, ind = d.emp_industry_pct, srv = d.emp_service_pct;
    const html = `
      <div class="muted">${esc(c.kind === 'capital' ? 'Capital' : c.kind === 'major' ? 'City Corporation' : 'District headquarters')} · ${esc(c.adm2_name)} district, ${esc(c.adm1_name)} division</div>
      ${c.nickname ? `<div style="margin:6px 0"><span class="pill" title="${esc(c.nickname_why)}">★ ${esc(c.nickname)}</span> <span class="muted">${esc(c.nickname_why)}</span></div>` : ''}
      <div class="card"><div class="kv"><span>${esc(c.pop_label)}</span><b>${nf(c.pop)}</b>
        ${c.kind !== 'minor' ? `<span>District population</span><b>${nf(c.district_pop)}</b>` : `<span>District population</span><b>${nf(c.district_pop)}</b>`}</div>
        ${parts ? `<div class="muted" style="margin-top:4px">${parts}</div>` : ''}</div>
      <div class="card"><h3>Known for</h3>${esc(c.tagline)}</div>
      <h3 style="margin:10px 0 4px">Yields <span class="muted">(sum of ${c.tiles} tiles around the city)</span></h3>
      <div class="yields">${yields}</div>
      <h3 style="margin:12px 0 2px">Districts</h3>
      ${districts.length ? districts.map(x => `<div class="dist">${DISTRICT_ICONS[x.name] || ''}<div><b>${esc(x.name)}</b><div class="muted">${esc(x.why)}</div></div></div>`).join('')
        : '<div class="muted">No district rule fired for this city — see ? for the rules.</div>'}
      <div class="card"><h3>Workforce (district, Census 2022)</h3>
        <div class="bar"><span style="width:${ag}%;background:#6aa63c" title="Agriculture"></span><span style="width:${ind}%;background:#8f543a" title="Industry"></span><span style="width:${srv}%;background:#3f74ad" title="Services"></span></div>
        <div class="muted"><span style="color:#4f7d2a">■</span> Agriculture ${nf(ag, 0)}% · <span style="color:#8f543a">■</span> Industry ${nf(ind, 0)}% · <span style="color:#3f74ad">■</span> Services ${nf(srv, 0)}%</div></div>
      <div class="card"><h3>District snapshot</h3><div class="kv">
        <span>Literacy (7+)</span><b>${nf(d.literacy_7plus, 1)}%</b>
        <span>Households on the grid</span><b>${nf(d.elec_grid_pct, 1)}%</b>
        <span>Internet users (15+)</span><b>${nf(d.internet_15plus_pct, 1)}%</b>
        <span>Urban share</span><b>${nf(d.urban_pct, 1)}%</b>
        <span>Households receiving remittances</span><b>${nf(d.remittance_hh_pct, 1)}%</b></div>
        <div class="muted" style="margin-top:4px">BBS Census 2022</div></div>
      <div class="card"><h3>Hazards around the city</h3><div class="kv">
        <span>Land flooded in a 100-year river flood</span><b>${nf(100 * (mean('flood100_frac') ?? 0), 0)}%</b>
        <span>Cyclone tracks within 100 km (1960–2024)</span><b>${nf(mean('cyclone_count'), 0)}</b>
        <span>Mean elevation</span><b>${nf(mean('elev_mean'), 0)} m</b></div>
        <div class="muted" style="margin-top:4px">GloFAS, IBTrACS, Copernicus DEM</div></div>
      ${wonders.length ? `<div class="card"><h3>Wonders within 60 km</h3>${wonders.map(w => `<span class="pill">${esc(w)}</span>`).join('')}</div>` : ''}
      <button class="tb-btn" style="color:var(--ink);border-color:#8a7550" id="cv-zoom">Zoom to ${esc(c.name)}</button>`;
    open(esc(c.name), html, false, 'city');
    S.highlight('district', c.adm2_pcode);
    document.getElementById('cv-zoom').onclick = () => S.map.flyTo({ center: [c.lng, c.lat], zoom: 9 });
  }

  // ------------------------------------------------------------ Advisors
  async function openAdvisors() {
    const A = await table('advisors.json');
    const html = '<p class="muted">Every sentence below is generated from the processed data by <code>pipeline/92_advisors.py</code>.</p>' +
      Object.entries(A).map(([k, a]) => `<div class="card adv">${advisorFace(...ADVISOR_STYLE[k])}<div><h3>${esc(a.title)}</h3><ul>` +
        a.facts.map(f => `<li>${esc(f.text)} <small>— ${esc(f.source)}</small></li>`).join('') + '</ul></div></div>').join('');
    open('Advisors', html, false, 'advisors');
  }

  // ------------------------------------------------------------ Explorer
  const ex = { level: 'district', x: 'literacy_7plus', y: 'internet_15plus_pct', sort: 'y', dir: -1 };
  async function openExplorer() {
    const cols = await table('columns.json');
    const rows = ex.level === 'district' ? await table('districts.json') : await table('upazilas.json');
    if (ex.level === 'upazila') await S.ensureUpazilaLayer();
    const avail = Object.entries(cols).filter(([k, m]) => (m.level === 'both' || m.level === ex.level) && rows.length && k in rows[0]);
    if (!avail.some(([k]) => k === ex.x)) ex.x = avail[0][0];
    if (!avail.some(([k]) => k === ex.y)) ex.y = avail[Math.min(1, avail.length - 1)][0];
    const opt = sel => avail.map(([k, m]) => `<option value="${k}" ${k === sel ? 'selected' : ''}>${esc(m.label)} (${esc(m.unit)})</option>`).join('');
    const html = `
      <div class="ex-controls">
        <label>Level</label><select id="ex-level"><option value="district" ${ex.level === 'district' ? 'selected' : ''}>District (64)</option>
          <option value="upazila" ${ex.level === 'upazila' ? 'selected' : ''}>Upazila (${(T['upazilas.json'] || []).length || 505})</option></select>
        <label>X</label><select id="ex-x">${opt(ex.x)}</select>
        <label>Y</label><select id="ex-y">${opt(ex.y)}</select>
      </div>
      <svg id="scatter"></svg>
      <div class="muted" id="ex-note"></div>
      <div class="tbl-wrap"><table class="ex"><thead></thead><tbody></tbody></table></div>`;
    open('Explorer', html, true, 'explorer');
    for (const [id, key] of [['ex-level', 'level'], ['ex-x', 'x'], ['ex-y', 'y']]) {
      document.getElementById(id).onchange = e => { ex[key] = e.target.value; openExplorer(); };
    }
    drawExplorer(rows, cols);
  }
  function drawExplorer(rows, cols) {
    const nameKey = ex.level === 'district' ? 'adm2_name' : 'adm3_name';
    const codeKey = ex.level === 'district' ? 'adm2_pcode' : 'adm3_pcode';
    const pts = rows.filter(r => r[ex.x] != null && r[ex.y] != null);
    const svgEl = document.getElementById('scatter');
    const W = svgEl.clientWidth || 600, H = svgEl.clientHeight || 260, m = { l: 46, r: 10, t: 10, b: 30 };
    const xs = pts.map(r => r[ex.x]), ys = pts.map(r => r[ex.y]);
    const [x0, x1] = [Math.min(...xs), Math.max(...xs)], [y0, y1] = [Math.min(...ys), Math.max(...ys)];
    const sx = v => m.l + (v - x0) / ((x1 - x0) || 1) * (W - m.l - m.r);
    const sy = v => H - m.b - (v - y0) / ((y1 - y0) || 1) * (H - m.t - m.b);
    const ticks = (a, b) => [0, .25, .5, .75, 1].map(t => a + t * (b - a));
    const fmtT = v => Math.abs(v) >= 1000 ? (v / 1000).toFixed(v >= 1e5 ? 0 : 1) + 'k' : Math.abs(v) < 1 ? v.toFixed(2) : v.toFixed(0);
    svgEl.setAttribute('viewBox', `0 0 ${W} ${H}`);
    svgEl.innerHTML =
      ticks(x0, x1).map(v => `<line x1="${sx(v)}" x2="${sx(v)}" y1="${m.t}" y2="${H - m.b}" stroke="#e8dcc0"/><text x="${sx(v)}" y="${H - m.b + 13}" text-anchor="middle">${fmtT(v)}</text>`).join('') +
      ticks(y0, y1).map(v => `<line x1="${m.l}" x2="${W - m.r}" y1="${sy(v)}" y2="${sy(v)}" stroke="#e8dcc0"/><text x="${m.l - 4}" y="${sy(v) + 3}" text-anchor="end">${fmtT(v)}</text>`).join('') +
      `<text x="${(W + m.l) / 2}" y="${H - 3}" text-anchor="middle">${esc(cols[ex.x].label)}</text>` +
      `<text transform="translate(11 ${(H - m.b) / 2}) rotate(-90)" text-anchor="middle">${esc(cols[ex.y].label)}</text>` +
      pts.map((r, i) => `<circle class="pt" data-i="${i}" cx="${sx(r[ex.x]).toFixed(1)}" cy="${sy(r[ex.y]).toFixed(1)}" r="${ex.level === 'district' ? 4.5 : 3}" fill="#7a3b1e" fill-opacity=".65" stroke="#fbf5e6" stroke-width=".8"><title>${esc(r[nameKey])}: ${nf(r[ex.x], 2)} / ${nf(r[ex.y], 2)}</title></circle>`).join('');
    // Pearson r (descriptive, from the table itself)
    const n = pts.length, mx = xs.reduce((a, b) => a + b, 0) / n, my = ys.reduce((a, b) => a + b, 0) / n;
    let sxy = 0, sxx = 0, syy = 0;
    for (let i = 0; i < n; i++) { sxy += (xs[i] - mx) * (ys[i] - my); sxx += (xs[i] - mx) ** 2; syy += (ys[i] - my) ** 2; }
    document.getElementById('ex-note').innerHTML = `${n} ${ex.level}s · correlation r = ${(sxy / Math.sqrt(sxx * syy)).toFixed(2)} · ` +
      `X: ${esc(cols[ex.x].source)} · Y: ${esc(cols[ex.y].source)}. Hover a point or row to see it on the map; click to fly there.`;

    const head = [[nameKey, ex.level === 'district' ? 'District' : 'Upazila'], ...(ex.level === 'upazila' ? [['adm2_name', 'District']] : []),
      [ex.x, cols[ex.x].label], [ex.y, cols[ex.y].label]];
    const sortKey = ex.sort === 'x' ? ex.x : ex.sort === 'y' ? ex.y : ex.sort;
    const sorted = [...pts].sort((a, b) => (typeof a[sortKey] === 'string' ? a[sortKey].localeCompare(b[sortKey]) : a[sortKey] - b[sortKey]) * ex.dir);
    const tbl = document.querySelector('table.ex');
    tbl.querySelector('thead').innerHTML = '<tr>' + head.map(([k, l]) => `<th data-k="${k}">${esc(l)}${k === sortKey ? (ex.dir < 0 ? ' ▼' : ' ▲') : ''}</th>`).join('') + '</tr>';
    tbl.querySelector('tbody').innerHTML = sorted.map(r => `<tr data-code="${esc(r[codeKey])}">` + head.map(([k]) =>
      typeof r[k] === 'number' ? `<td class="n">${nf(r[k], Math.abs(r[k]) < 10 ? 2 : 0)}</td>` : `<td>${esc(r[k])}</td>`).join('') + '</tr>').join('');
    tbl.querySelectorAll('th').forEach(th => th.onclick = () => {
      const k = th.dataset.k; const key = k === ex.x ? 'x' : k === ex.y ? 'y' : k;
      ex.dir = ex.sort === key ? -ex.dir : -1; ex.sort = key; drawExplorer(rows, cols);
    });
    const focus = (code, on) => {
      S.highlight(ex.level, on ? code : null);
      tbl.querySelectorAll('tr.hl').forEach(t => t.classList.remove('hl'));
      svgEl.querySelectorAll('circle.pt').forEach(c => { c.setAttribute('fill', '#7a3b1e'); c.setAttribute('r', ex.level === 'district' ? 4.5 : 3); });
      if (!on) return;
      tbl.querySelector(`tr[data-code="${CSS.escape(code)}"]`)?.classList.add('hl');
      const i = pts.findIndex(r => r[codeKey] === code);
      const c = svgEl.querySelector(`circle[data-i="${i}"]`);
      if (c) { c.setAttribute('fill', '#e2b93b'); c.setAttribute('r', 7); c.parentNode.appendChild(c); }
    };
    const fly = code => {
      const r = rows.find(x => x[codeKey] === code); if (!r) return;
      const hx = S.hexes.features.filter(f => f.properties[codeKey] === code);
      if (!hx.length) return;
      const ll = hx.map(f => h3.cellToLatLng(f.properties.h3));
      const lat = ll.reduce((a, b) => a + b[0], 0) / ll.length, lng = ll.reduce((a, b) => a + b[1], 0) / ll.length;
      S.map.flyTo({ center: [lng, lat], zoom: ex.level === 'district' ? 8 : 9.3 });
    };
    tbl.querySelector('tbody').onmouseover = e => { const tr = e.target.closest('tr'); if (tr) focus(tr.dataset.code, true); };
    tbl.querySelector('tbody').onclick = e => { const tr = e.target.closest('tr'); if (tr) fly(tr.dataset.code); };
    svgEl.onmouseover = e => { const c = e.target.closest('circle.pt'); if (c) focus(pts[+c.dataset.i][codeKey], true); };
    svgEl.onclick = e => { const c = e.target.closest('circle.pt'); if (c) fly(pts[+c.dataset.i][codeKey]); };
  }

  // ------------------------------------------------------------ About (?)
  async function openAbout() {
    const [sources, md] = await Promise.all([table('sources.json'), fetch('data/civ_mapping.md').then(r => r.text())]);
    const cls = s => /^OK/.test(s) ? 'ok' : /PARTIAL/.test(s) ? 'partial' : /FAILED/.test(s) ? 'failed' : 'unused';
    const used = sources.filter(s => /^OK|PARTIAL/.test(s.status)), other = sources.filter(s => !/^OK|PARTIAL/.test(s.status));
    const srcRows = list => list.map(s => `<tr><td><span class="status ${cls(s.status)}">${esc(s.status.replace(/\(.*\)/, '').trim())}</span></td>` +
      `<td><a href="${esc(s.url)}" target="_blank" rel="noopener">${esc(s.name)}</a><div class="muted">${esc(s.publisher)} · ${esc(s.license)}</div></td></tr>`).join('');
    const html = `<div class="about">
      <p><b>BanglaCiv</b> shows Bangladesh as a strategy-game map. Every hex, city, yield and wonder comes from public, citable data,
      processed by a reproducible pipeline. Inspired by Andrej Karpathy's
      <a href="https://karpathy.ai/usaciv/" target="_blank" rel="noopener">USA Civ map</a>. Original art; not affiliated with any game.</p>
      <p><b>How to read it.</b> The country is cut into ${S.hexes.features.filter(f => f.properties.adm2_pcode).length.toLocaleString()} hexagons
      (Uber H3, ~36 km² each). Terrain comes from elevation, land cover and satellite water data. Lenses colour the hexes or districts by one
      variable. Click a city for its City View; open Advisors for data-backed facts and Explorer to compare districts.</p>
      <p><b>Caveats.</b> OpenStreetMap coverage is uneven (factories, places of worship). Night lights are a 2016 VIIRS copy until a newer file
      is added. Floods are modelled river floods (no storm surge). Gray means "no data", never zero.</p>
      <p><a href="${REPO_URL}" target="_blank" rel="noopener">Code, pipeline and data log on GitHub</a></p>
      <h3>Data sources used (${used.length})</h3><table class="src">${srcRows(used)}</table>
      <details><summary class="muted">Tried but not used / failed (${other.length})</summary><table class="src">${srcRows(other)}</table></details>
      <h3 style="margin-top:14px">How real data becomes game concepts</h3>
      <div class="md">${marked.parse(md.replace(/^# .*\n/, ''))}</div></div>`;
    open('About BanglaCiv', html, true, 'about');
  }

  function init(state) {
    S = state;
    T['upazilas.json'] = null;
    document.querySelector('#drawer .close').onclick = close;
    document.querySelectorAll('.tb-btn').forEach(b => b.onclick = () => {
      if (b.classList.contains('on')) { close(); return; }
      ({ advisors: openAdvisors, explorer: openExplorer, about: openAbout })[b.dataset.panel]();
    });
    document.addEventListener('keydown', e => { if (e.key === 'Escape') close(); });
    // upazila names for the hover card
    table('upazilas.json').then(u => { S.upazilaNames = Object.fromEntries(u.map(r => [r.adm3_pcode, r.adm3_name])); });
  }
  return { init, openCity, openAdvisors, openExplorer, openAbout, close };
})();
window.Panels = Panels;
