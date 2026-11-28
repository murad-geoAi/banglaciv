# Progress

- [x] **Phase 1** — Harness files, repo, environment
- [x] **Phase 2** — Boundaries + H3 grid + water/river tiles; first map in browser
- [ ] **Phase 3** — Terrain: DEM, land cover, surface water → terrain classes
- [ ] **Phase 4** — Population + census tables → cities
- [ ] **Phase 5** — Economy + infrastructure (night lights, factories, power, ports, airports, universities)
- [ ] **Phase 6** — Hazards (cyclones, floods)
- [ ] **Phase 7** — Civ mapping: yields, districts, wonders, resources
- [ ] **Phase 8** — Frontend polish: lenses, City View, Advisors, Explorer, "?" panel
- [ ] **Phase 9** — Verification (tests, spot checks, browser click-through)
- [ ] **Phase 10** — Deploy to GitHub Pages, README, screenshots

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
