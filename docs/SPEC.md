# BanglaCiv — Specification

Source of truth for design decisions. Change this file before changing a decision.

## 1. Geography and grid
- **Country:** Bangladesh. Admin levels: 8 divisions, 64 districts, ~495 upazilas.
- **Boundaries:** OCHA/HDX COD-AB for Bangladesh (adm0–adm4). Fallback: geoBoundaries.
- **CRS:** EPSG:32646 (UTM 46N) for area/distance math; EPSG:4326 for the web.
- **Hex grid:** Uber H3, **resolution 6** (~36 km² per hex, ~4,000+ land hexes). Re-evaluate after
  first render; switch to res 5 or 7 only with a written reason here.
- **Extent:** all res-6 cells whose polygon intersects the land boundary, plus a ring of sea cells
  (Bay of Bengal) out to a fixed buffer, so the coast reads as a coastline.
- **Water tiles:** a land hex becomes a *River/Lake* tile when the share of permanent surface water
  in it exceeds a threshold (set in CIV_MAPPING.md). Major rivers (Padma, Jamuna, Meghna, etc.) are
  additionally drawn as river lines from HydroRIVERS (or OSM waterways as fallback).
- Each hex is assigned to the district/upazila containing its centroid (or of largest overlap for
  coastal hexes whose centroid falls in the sea).

## 2. Data sources (candidates; see DATA_LOG.md for what actually worked)
**Terrain/environment:** Copernicus GLO-30 DEM (fallback SRTM/NASADEM); ESA WorldCover 10 m
(fallback Dynamic World/MODIS); HydroSHEDS/HydroRIVERS; JRC Global Surface Water (occurrence,
seasonality); WDPA protected areas; FAO/BARC agro-ecological zones if accessible.

**People/society:** BBS Census 2022 (district/upazila: population, literacy, electricity,
sanitation, internet, religion); WorldPop / GHSL gridded population; DHS; BBS/World Bank poverty
maps; BBS LFS / Economic Census.

**Economy/infrastructure:** VIIRS night lights (Black Marble or EOG annual); gridded GDP
(Kummu et al.); Open Supply Hub (garment factories); WRI Global Power Plant Database + OSM;
OSM (Geofabrik Bangladesh extract) for roads, rail, bridges, ferries, markets, schools, hospitals,
places of worship, military landuse, tea gardens, heritage; World Port Index; OurAirports;
UGC university list; BBS agriculture yearbook.

**Hazards:** NOAA IBTrACS (Bay of Bengal); Global Flood Database (Tellman et al.); JRC flood
hazard; EM-DAT / ReliefWeb / HDX; NASA landslide catalog; USGS earthquakes.

**Processing per source:** `pipeline/NN_<name>.py` downloads (or reads `data/raw/`), cleans, and
aggregates to H3 hexes and/or districts/upazilas.
- Areal data → area-weighted (or population-weighted) to hexes.
- Point data → count/sum per hex.
- Raster → zonal statistics per hex.
- Blocked downloads → log FAILED in DATA_LOG.md and report exact URL + filename for manual download.

## 3. Civ mapping (summary; full rules in CIV_MAPPING.md)
- **Terrain:** Grassland/Plains (floodplain farmland), Marsh (haor/wetland), Mangrove (Sundarbans),
  Hills (CHT, Sylhet hills — elevation+slope thresholds), Floodplain feature (seasonal water),
  Char/Sand bar (seasonal water inside major river channels), Coast/Ocean/Lake/River.
- **Yields:** Food (cropland/crop production), Production (garment factories + industry + power
  capacity), Gold (night lights / gridded GDP), Science (universities, research), Culture (heritage,
  museums), Faith (places of worship density; data only).
- **Cities:** City Corporations = major cities; all 64 district HQs = minor cities; population from
  census. Civ "districts" assigned by written rules (e.g. location quotient > 1.5).
- **Wonders:** chosen by published rules (UNESCO status, protected area size, largest of type).
- **Resources:** gas, coal, tea, jute, fish/shrimp, hilsa, garments, rice — from point/areal data.
- **Disasters:** cyclone tracks as storms; flood frequency as a lens.

## 4. Web app
- Static site in `web/`, deployable to GitHub Pages. Stack: **MapLibre GL JS** (no API key; no
  basemap tiles required — the hex layer *is* the map), vanilla JS, no build step.
- Data: compact GeoJSON/JSON (hex geometry generated client-side from H3 index with h3-js to keep
  payloads small).
- Features:
  1. Main map: hex terrain, painted Civ-like palette, hex borders, river lines, city banners.
  2. Lenses (12–19 depending on data): Population, Night Lights/Gold, Food, Production, Science,
     Literacy, Electricity, Poverty, Faith, Floods, Cyclones, Elevation, Land cover, …
  3. City View panel: population, yields, districts, workforce mix, nearby wonders, data-built tagline.
  4. Advisors (Economic, Science, Culture, Infrastructure, Disaster, Agriculture): 3–5 computed facts each.
  5. Explorer: any column by district/upazila → sortable table + linked scatter plot.
  6. "?" panel: about, credit to Karpathy's USA Civ, data sources (generated from DATA_LOG.md),
     CIV_MAPPING table, GitHub link.
  7. Mobile-friendly.
  8. Open Graph social preview image.
- Design: original art. River-blue + paddy-green palette, nakshi-kantha-inspired borders, own SVG icons.
  Missing data renders as "no data" gray, never as zero.

## 5. Verification
- pytest: hex population total ≈ census total (±5%); Dhaka top city by population and night
  lights; Gazipur/Narayanganj/Dhaka(Savar) top in garment factories; Chattogram has Harbor;
  Sundarbans hexes are Mangrove; no NaN in shown lenses.
- Spot-check 10 random districts against source tables (results in PROGRESS.md).
- Browser click-through of every lens, cities, Explorer, "?" panel; no console errors; source links work.

## Decision log
- 2026-11-28: H3 res 6 chosen as starting resolution (per brief).
- 2026-11-28: MapLibre GL JS chosen over deck.gl: lighter, no key, good mobile perf, enough for
  ~5k polygons.
- 2026-11-28: After first render, H3 res 6 confirmed (4,072 land hexes; rivers legible as hex
  chains; renders smoothly). No change to res 5/7.
- 2026-11-28: No Vite build step for now; vanilla JS + pinned CDN scripts (MapLibre 4.7.1,
  h3-js 4.1.0). Revisit only if the app outgrows a few files.
- 2026-11-28: Outer ring = 4 H3 rings around land; sea vs foreign land via Natural Earth 10m.
- 2026-11-28: Hex population = WorldPop 2022 100 m scaled per district to BBS Census 2022
  district totals (dasymetric). COD-PS upazila totals rejected: unit lists/pcodes don't match COD-AB.
- 2026-11-28: Dhaka North + South City Corporations shown as one capital city "Dhaka".
  Minor cities (district HQs) show district urban population, labelled, since no town-level census
  figure is in our sources.
- 2026-11-28: District-level census lenses colour whole district polygons; hex-level lenses
  (population) colour hexes. Classes are data quantiles (6 bins), missing = gray "no data".
- 2026-11-28: Count lenses (garments, factories, science, faith, power) use a separate "none" class
  plus quantiles of the non-zero values, because most hexes are zero.
- 2026-11-28: Night lights fall back to WorldPop's VIIRS 2016 copy until an EOG file is supplied;
  garments use an OSM name-based proxy until Open Supply Hub data is supplied. Both are labelled.
- 2026-11-28: Power plants = GPPD ∪ (OSM plants > 2 km from any GPPD plant).
- 2026-11-28: Open Supply Hub dropped by user decision (login); OSM garment proxy stays.
- 2026-11-28: Wikidata (CC0) is the source for official designations (World Heritage, Ramsar) and for
  gas fields/mines, because UNESCO blocks scripts and WDPA has no direct download.
- 2026-11-28: Lens set (19): Terrain, Population, Food, Production, Gold, Science, Culture, Faith,
  Garments, Power, Floods, Cyclones, Earthquakes, Elevation, Literacy, Electricity, Internet,
  Urban share, Industry jobs. Yield lenses use fixed 0–5 classes.
