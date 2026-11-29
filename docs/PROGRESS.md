# Progress

- [x] **Phase 1** — Harness files, repo, environment
- [x] **Phase 2** — Boundaries + H3 grid + water/river tiles; first map in browser
- [x] **Phase 3** — Terrain: DEM, land cover, surface water → terrain classes
- [x] **Phase 4** — Population + census tables → cities
- [x] **Phase 5** — Economy + infrastructure (night lights, factories, power, ports, airports, universities)
- [x] **Phase 6** — Hazards (cyclones, floods)
- [x] **Phase 7** — Civ mapping: yields, districts, wonders, resources
- [x] **Phase 8** — Frontend polish: lenses, City View, Advisors, Explorer, "?" panel
- [x] **Phase 9** — Verification (tests, spot checks, browser click-through)
- [x] **Phase 10** — Deploy to GitHub Pages, README, screenshots

## Notes

### Phase 1 (2026-11-28)
- Conda env `banglaciv` (Python 3.12, geopandas 1.2, rasterio 1.5, h3 4.5, pyosmium). Git repo initialised.

### Phase 2 (2026-11-28)
- COD-AB boundaries: 8 / 64 / 507 adm3 units = 495 upazilas + 12 City Corporations, which COD-AB
  lists as their own adm3 polygons (Dhaka N/S, Chattogram, Khulna, Rajshahi, Sylhet, Barishal,
  Rangpur, Mymensingh, Gazipur, Narayanganj, Cumilla). Useful for the cities phase.
- H3 res 6: 4,072 Bangladesh hexes; land area from hexes 146,168 km² vs 145,962 km² COD-AB (+0.14%).
  Plus a 4-ring outer band: 276 ocean, 367 coast, 1,419 foreign-land hexes.
- JRC GSW seasonality → river tiles. Threshold lowered 50% → 35% so braided rivers read as
  continuous chains (see CIV_MAPPING.md). 263 river hexes.
- HydroRIVERS main reaches (≥ 50 m³/s) drawn as lines scaled by discharge.
- First map renders in MapLibre with no console errors. Res 6 kept: looks right, ~5.8k polygons
  render smoothly. Web data: hexes 359 kB, rivers 859 kB, districts 215 kB (uncompressed).
- Decision: no Vite/build step for now — plain ES scripts from CDN keep GitHub Pages trivial.

### Phase 3 (2026-11-28)
- Copernicus DEM GLO-90 (31 tiles) → elevation mean/max/p10 and slope mean/p90 per hex.
- ESA WorldCover 2021 (5 tiles) → land-cover class shares per hex.
- HydroRIVERS → per-hex max discharge, used to find the major rivers for the Char rule.
- Terrain rules tuned against the data, with each change and its evidence written in
  CIV_MAPPING.md. Final: grassland 2,301, hills 405, plains 267, river 263, marsh 256, mangrove 107,
  forest 101, char 101; features: forested hills 394, floodplain 210, sandbar 7.
- Map: painted terrain palette, procedural feature patterns (no external assets), legend, hover
  readout. No console errors. Web hexes.json now 578 kB (uncompressed) — to slim down in Phase 8.
- Known limits: Satkhira/Khulna shrimp-pond areas count as Marsh (they are wetland by the data);
  Floodplain feature is sparse because most seasonal-water hexes became Marsh or Char first.

### Phase 4 (2026-11-28)
- BBS Census 2022 district dataset (HDX, CC0): 40 indicators extracted per district (population,
  urban share, religion, literacy, jobs by sector, electricity, internet, mobile banking, housing,
  water, toilets, remittance, household size).
- **Found and fixed a source error**: in the HDX file the first column block is mis-aligned for 6
  districts (Cumilla↔Cox's Bazar swapped; Chapainawabganj/Joypurhat/Naogaon/Natore rotated). Proof:
  in those rows religion counts and urban+rural add up to a *different* total than Population_Total,
  and the totals match other districts in the BBS PDF. Literacy and later sheets match the PDF
  (≤ 0.23 points), so only the first block is wrong. The pipeline now takes population from
  urban+rural and validates all 64 districts against BBS PDF Table A-1.1 (max diff 0.023%).
- Hex population: WorldPop 2022 scaled to BBS district totals. Hex sum = 165,158,616 exactly.
  Scaling factors 0.88 (Bandarban) – 1.02 (Shariatpur).
- Cities: 12 City Corporation populations parsed from BBS report Table 2.7; Dhaka N+S combined
  (10.28 M). 1 capital + 10 major + 53 minor = 64 cities.
- UNFPA COD-PS evaluated and not used (unit/pcode mismatch, see DATA_LOG).
- Web: lens bar (Terrain, Population, Literacy, Electricity, Internet, Urban share, Industry jobs),
  quantile legends with "no data" class, city banners (minor cities from zoom 7.2), click a city for
  a first info line. No console errors.
- tests/test_population.py: 7 tests pass. `make all` rebuilds everything from raw in ~70 s.
- Renumbered scripts so `make all` picks them up: 07_census, 08_population, 09_cities.
- To do in Phase 8: banner collisions (Dhaka/Narayanganj overlap at country zoom), proper City View
  panel, hexes.json size (713 kB).

### Phase 5 (2026-11-28)
- OSM (Geofabrik): one osmium filter + pyosmium pass (~10 s) → 43.8k POIs in 19 categories and
  transport lines. Aggregated per hex (counts, industrial km², road/rail km).
- Power: GPPD (57 plants, dated) + 93 OSM-only plants → 150 plants, 19.6 GW known capacity,
  including Rooppur (nuclear, capacity not tagged in OSM → left unknown), Payra, Rampal.
- Airports: OurAirports, 9 (3 international).
- Night lights: EOG and Black Marble both need logins → using WorldPop's open VIIRS 2016 copy
  (PARTIAL). Dhaka is the brightest district, then Chattogram, Gazipur.
- Garments: Open Supply Hub needs a login → OSM factories whose name/tags say garment/apparel/knit/
  textile as a labelled proxy (572). Top: Gazipur 186, Dhaka 175 (incl. Savar/Ashulia),
  Chattogram 72, Narayanganj 47.
- World Port Index 503 → ports from OSM.
- Web: 7 new hex lenses (Night lights, Garments, Factories, Science, Faith, Power, Roads) — 14 total;
  count lenses get a separate "none" class; roads/rail/ferry lines; original canvas-drawn icons for
  airports, ports, power plants (≥ 300 MW at country zoom), universities (zoom ≥ 8.5), with popups.
- tests/test_infra.py: 7 tests; 14/14 pass.
- Known quirks: GPPD Ashuganj point falls in Kishoreganj; Faith lens reflects OSM mapping coverage
  as much as real density (stated in the legend).

**Manual downloads requested (sites need a free login):**
1. EOG VIIRS annual night lights v2.2 — newest year folder under
   https://eogdata.mines.edu/nighttime_light/annual/v22/ → file `VNL_*_global_*average_masked.dat.tif.gz`
   → save into `data/raw/viirs/`. Script 11 picks it up automatically.
2. Open Supply Hub — https://opensupplyhub.org/facilities?countries=BD → Download (CSV)
   → save as `data/raw/opensupplyhub/facilities_BD.csv`. A loader script will be added when present.

### Phase 6 (2026-11-28)
- Cyclones (IBTrACS NI): 88 storms since 1960 within 150 km at ≥ 34 kt, 65 landfalls. Strongest near
  Bangladesh: 1991 (127 kt), Sidr 2007, 1988, 1994 (115 kt), Mocha 2023 (110 kt), Giri 2010.
  **Fix:** the 1970 Bhola cyclone was missing because IBTrACS has no IMD/WMO/USA wind for 1970;
  added a fallback to other agency winds (coarse pre-1980 values — 1970 shows as 65 kt, an
  underestimate inherent to the old records). Tracks drawn as coloured storm lines.
- Floods (Copernicus/GloFAS RP100): most flood-prone districts Sirajganj 98%, Gopalganj 97%,
  Jhalokati 96%, Manikganj 95%; least Bandarban 2%, Khagrachhari 4%. Riverine only (no storm surge).
- Earthquakes (USGS): 859 M ≥ 4.5 since 1900 in the region; per-hex counts within 100 km.
- GLIDE: 167 disaster events for the Disaster advisor.
- Failed/unused: Global Flood Database (Earth Engine only), EM-DAT (login), NASA landslide
  catalog (dead links).
- Web: 4 new lenses (Floods, Cyclones + tracks with popups, Earthquakes, Elevation) → 18 lenses.
- Tests: 4 hazard tests; 18/18 pass.
- EOG night lights: sign-in page opened in the app browser for the user (they must sign in
  themselves; Claude does not enter passwords).

### Phase 7 (2026-11-28)
- User decision: skip Open Supply Hub (login needed); keep OSM garment proxy. EOG night lights
  still pending the user's email verification (script switches automatically when a file appears).
- New sources: Wikidata (CC0) for World Heritage/Ramsar sites, gas fields, mines, beaches, islands;
  more OSM tags (protected areas, beaches, wetlands, peaks, aquaculture, hotels, parliament).
  UNESCO site blocks scripts (403) → not bypassed; WDPA has no direct download → OSM used.
- `91_civ.py`: hex yields (Food, Production, Gold, Science, Culture, Faith), city yields over workable
  tiles, 8 Civ district types by written rules, 7 nicknames, data-built taglines, 14 wonders,
  8 resource types. All rules + resulting tables in CIV_MAPPING.md.
- Rule fixes driven by the data (all documented): beach rule changed from "largest OSM polygon"
  (Kutubdia) to "most hotels within 3 km" (Laboni Beach, Cox's Bazar); seaport wonder dropped
  (OSM favoured half-built Matarbari); Bagerhat mis-flagged natural → natural test tightened;
  taglines ranked across cities so rare yields don't dominate; rice threshold 90% → 85%.
- Every wonder the brief named was selected by a rule: Padma Bridge, Jamuna Bridge, Rooppur,
  National Parliament House, Paharpur, Bagerhat, Lalbagh Fort, Sundarbans, Tanguar Haor, Ratargul,
  Cox's Bazar (Laboni Beach); plus Hakaluki Haor, Saka Haphong (1,052 m), Chhera Island.
- Web: 6 yield lenses replace raw Factories/Science/Faith/Night-lights/Roads → 19 lenses; wonder
  markers with rule+source popups; resource icons (zoom ≥ 7.3); city info shows nickname, districts,
  tagline, yields. Pipeline order: 09_cities → interim; 91_civ writes processed/cities.parquet.
- Tests: 8 Civ tests (Chattogram Harbor, Sundarbans mangrove, brief wonders, …); 26/26 pass.
  `make all` ~83 s.
- For Phase 8: resource icons can catch clicks meant for wonder labels; yield symbols in the hover
  text are Unicode placeholders → replace with own SVGs; hexes.json 1.5 MB → slim.

### Phase 8 (2026-11-28)
- New UI (web/index.html, style.css, icons.js, app.js, panels.js): top bar (Advisors · Explorer · About),
  grouped scrollable lens bar (19 lenses), collapsible legend, hover/tap info card with yield icons,
  right drawer → bottom sheet on phones. River-blue / paddy-green / parchment palette, nakshi-kantha
  stitch borders, Fraunces headings.
- Original SVG icons: yields (rice stalk, gear, ৳ coin, flask, shapla lily, neutral light), 8 Civ
  districts, advisors, UI. No game assets.
- City View: population (+ Dhaka N/S breakdown), nickname with reason, "known for", yields over
  workable tiles, districts with the rule that fired, workforce bar, district snapshot, hazards
  around the city, wonders within 60 km.
- Advisors: 6 advisors × 4–5 facts, all generated by `pipeline/92_advisors.py` with sources. Two
  facts were reworded to match the data exactly (airport scheduled service; grid coverage count).
- Explorer: district (64) or upazila (505) level, any X/Y column, scatter (SVG) + sortable table,
  correlation r, hover → highlights the district/upazila on the map, click → fly to it.
- About: credits Karpathy's USA Civ, caveats, source list generated from DATA_LOG.md (status badges,
  links, licences), CIV_MAPPING.md rendered with marked.
- City banners de-clutter by priority (capital > City Corporations > district HQs); wonder labels
  hide when they collide. Fixed: MapLibre's inline opacity overrode the hide class → visibility.
- Data slimmed: hexes.json 1.5 MB → 0.7 MB; whole site data ≈ 0.5 MB gzipped; upazila files load
  only when the Explorer needs them. Hexes outside Bangladesh no longer carry admin codes.
- Social preview: `pipeline/93_og_image.py` renders web/og.png (1200×630) from the data.
- Checked in the browser (desktop + 375 px phone): every lens, City View (Dhaka, Gazipur, Chattogram),
  Advisors, Explorer (both levels), About. No console errors.
- Asset URLs carry ?v= cache-busters (bump on deploy).

### Phase 9 — Verification (2026-11-28)
**Automated tests:** 31 pytest checks pass (`make test`): population totals, per-district sums, census
row fix, cities, Dhaka top city by population *and* night lights, garment belt, Chattogram Harbor,
Sundarbans mangrove, brief wonders, yields in range, resources sourced, hazards, and the exported web
data (every shown hex lens is a number or explicit "no data"; only Gold has gaps, < 2% of hexes).

**Bugs the new web-data tests caught (fixed):**
- Power lens would have shown 97% of hexes as gray "no data": hexes without a plant had no value.
  Export now writes 0 MW there.
- Two DATA_LOG rows had no URL (OSM tea / OSM extra tags) → fixed.

**Spot check — 10 random districts** (`tests/spot_check.py`, seed 2026) against sources the pipeline
does *not* read directly (BBS PDF tables, separate workbook sheets):

| District | Population (pipeline) | BBS PDF A-1.1 | Δ | Literacy (pipeline / PDF A-1.7) | Grid electricity (pipeline / own sheet) | Internet 15+ (pipeline / own sheet) | Hex pop vs census |
|---|---|---|---|---|---|---|---|
| Bagerhat | 1,613,076 | 1,613,079 | -0.000% | 81.42 / 81.32 | 97.85 / 97.85 | 28.58 / 28.58 | +1.2% |
| Bogura | 3,734,297 | 3,734,300 | -0.000% | 72.55 / 72.44 | 98.42 / 98.42 | 30.71 / 30.71 | +2.3% |
| Cox's Bazar | 2,823,268 | 2,823,265 | +0.000% | 71.58 / 71.45 | 88.96 / 88.96 | 37.42 / 37.42 | -1.2% |
| Faridpur | 2,162,879 | 2,162,876 | +0.000% | 72.13 / 71.99 | 99.05 / 99.05 | 36.21 / 36.21 | -0.2% |
| Habiganj | 2,358,886 | 2,358,886 | +0.000% | 69.44 / 69.32 | 98.30 / 98.3 | 31.57 / 31.57 | +1.7% |
| Joypurhat | 956,431 | 956,430 | +0.000% | 73.73 / 73.63 | 98.90 / 98.9 | 27.13 / 27.13 | -0.5% |
| Kurigram | 2,329,160 | 2,329,161 | -0.000% | 65.13 / 64.99 | 96.31 / 96.31 | 19.05 / 19.05 | +2.3% |
| Manikganj | 1,558,025 | 1,558,024 | +0.000% | 71.17 / 71.08 | 98.64 / 98.64 | 38.52 / 38.52 | +2.8% |
| Pabna | 2,909,624 | 2,909,622 | +0.000% | 70.49 / 70.38 | 99.31 / 99.31 | 30.22 / 30.22 | -3.7% |
| Rangamati | 647,586 | 647,587 | -0.000% | 71.41 / 71.33 | 47.54 / 47.54 | 32.12 / 32.12 | +11.6% |

Max population difference vs PDF: 0.000%

- Population matches the BBS PDF to ±3 people. Electricity and internet match their own sheets
  exactly — including Cox's Bazar and Joypurhat, two of the six rows that were mis-aligned in the
  merged HDX sheet, confirming the Phase 4 fix.
- Literacy is ~0.1 point above the PDF everywhere: the pipeline uses final census figures, the PDF
  is the preliminary report. Expected.
- "Hex pop vs census" is the sum of hexes *assigned* to the district (largest overlap). Border hexes
  carry population across lines, so small districts differ (Rangamati +11.6%); the national total
  and the per-district scaling are exact.

**Source links:** all 29 unique URLs in the "?" panel checked. 27 respond (200/202/206). Fixed 3 dead
or malformed links (OurAirports → data mirror, WorldPop VIIRS → file link, NASA landslides →
catalog.data.gov). Remaining: UNESCO returns 403 to scripts but opens in a browser (checked);
NGA World Port Index returns 503 (server down) — both are FAILED sources.

**Browser click-through:** all 19 lenses (legend built, button active), City View for Dhaka,
Gazipur, Chattogram, Sylhet, Rangamati, Cox's Bazar, Barguna (no NaN/undefined), wonder popup,
Advisors (6), Explorer (district + upazila, hover highlight, sort), About (31 sources + rules),
phone layout at 375 px. No console errors.

**Reproducibility:** `make all` rebuilds everything from data/raw in ~87 s; tests pass afterwards.

### Phase 10 — Deploy (2026-11-28)
- Public repo: https://github.com/murad-geoAi/banglaciv (MIT code; data under source licences,
  OSM-derived data under ODbL — see README).
- GitHub Pages via Actions (`.github/workflows/pages.yml`, deploys `web/` on push to main):
  https://murad-geoai.github.io/banglaciv/
- README with screenshots (`docs/screenshots/01–05`: full map, Gold lens, Dhaka City View,
  Cyclones lens, Explorer). Screenshots are 800×500 (browser-pane capture limit).
- Open Graph/Twitter tags use absolute URLs for og.png (1200×630).
- Not done (optional): trailer video.
- Still pending from the user: EOG VIIRS night lights (email verification). When the file is in
  data/raw/viirs/, run `make all`, bump `?v=` in web/index.html, commit and push.
