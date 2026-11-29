# BanglaCiv

**Bangladesh as a strategy-game map, built entirely from real, public data.**

🗺️ **Live map: https://murad-geoai.github.io/banglaciv/**

![BanglaCiv full map](docs/screenshots/01_full_map.jpg)

Inspired by Andrej Karpathy's [USA Civ map](https://karpathy.ai/usaciv/) — the same idea for Bangladesh, where the
rivers are the main character. Every hex, city, yield, wonder and storm on the map comes from a public, citable
source, processed by a pipeline you can re-run.

## What's on the map

- **4,072 hexes** (Uber H3, resolution 6, ~36 km² each) with terrain from elevation, land cover and satellite water:
  grassland floodplain, raised plains, hills, forest, the Sundarbans mangrove, haor marshes, char sand islands, rivers.
- **64 cities**: Dhaka (capital), the other City Corporations, and every district headquarters, with census populations.
- **Yields** per hex — Food, Production, Gold, Science, Culture, Faith — and per city (sum of its workable tiles).
- **Civ districts** (Industrial Zone, Harbor, Campus, Commercial Hub, Encampment, Aerodrome, Theater Square, Holy Site)
  and **nicknames** ("Garment Capital" = Gazipur), each assigned by a written rule.
- **14 wonders** chosen by rules, not taste: UNESCO World Heritage Sites, Ramsar wetlands, the longest bridges over a
  major river (Padma, Jamuna), the only nuclear plant (Rooppur), the seat of parliament, the highest peak, …
- **Resources**: natural gas, coal, tea, shrimp farms, garments, hilsa rivers, rice paddies.
- **19 lenses**: population, the six yields, garments, power, literacy, electricity, internet, urban share, industry
  jobs, floods, cyclones (with 88 storm tracks since 1960), earthquakes, elevation.
- **City View**, **Advisors** (every fact computed from the data), **Explorer** (any two variables, district or
  upazila, linked to the map) and an **About** panel listing every source and rule.

| | |
|---|---|
| ![Gold lens](docs/screenshots/02_gold_lens.jpg) | ![City View of Dhaka](docs/screenshots/03_city_view_dhaka.jpg) |
| ![Cyclones lens](docs/screenshots/04_cyclones_lens.jpg) | ![Explorer](docs/screenshots/05_explorer.jpg) |

## Data

Main sources (full list with URLs, licences and status — including what failed — in [`docs/DATA_LOG.md`](docs/DATA_LOG.md)):

| Topic | Source |
|---|---|
| Boundaries | OCHA/HDX COD-AB (BBS) |
| Population & census indicators | BBS Population and Housing Census 2022; WorldPop 2022 |
| Elevation | Copernicus DEM GLO-90 |
| Land cover | ESA WorldCover 2021 |
| Surface water / rivers | JRC Global Surface Water; WWF HydroRIVERS |
| Infrastructure, POIs, transport | OpenStreetMap (Geofabrik) |
| Power plants / airports | WRI Global Power Plant Database; OurAirports |
| Night lights | VIIRS (WorldPop 2016 covariate copy) |
| Cyclones / floods / earthquakes | NOAA IBTrACS; Copernicus EMS GloFAS flood hazard; USGS |
| Designations, gas fields, mines | Wikidata |

How each metric becomes a game concept is written down in [`docs/CIV_MAPPING.md`](docs/CIV_MAPPING.md).
Verification (tests, a 10-district spot check against source tables, link checks) is in [`docs/PROGRESS.md`](docs/PROGRESS.md).

**Caveats.** OpenStreetMap coverage is uneven (e.g. factories, places of worship). Night lights use a 2016 VIIRS copy.
Floods are modelled river floods (no storm surge). One error in the published HDX census table (six districts with
shifted rows) was found and corrected — see DATA_LOG.

## Run it yourself

```bash
mamba create -n banglaciv -c conda-forge python=3.12 geopandas rasterio rasterstats h3-py pandas pyarrow \
  pytest requests pyogrio osmium-tool pyosmium pdfplumber openpyxl matplotlib
make all        # download → clean → aggregate → export to web/data (~1.5 min after downloads)
make test       # 31 sanity checks
make serve      # http://localhost:8000
```

Layout: `pipeline/` numbered scripts (01 boundaries … 93 social image), `data/raw` (downloads, not in git),
`data/processed` (final tables), `web/` (static site, deployed by GitHub Actions to Pages), `tests/`, `docs/`.

## Credits & licence

- Idea: [Andrej Karpathy's USA Civ](https://karpathy.ai/usaciv/). Original art and icons; not affiliated with any game.
- Code: MIT (see `LICENSE`).
- Data: each source keeps its own licence (listed in DATA_LOG). Derived data in `web/data` and `data/processed`
  contains information from OpenStreetMap, © OpenStreetMap contributors, available under the
  [Open Database License](https://opendatacommons.org/licenses/odbl/). Copernicus DEM © DLR e.V. 2010-2014 and
  © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the EU and ESA. ESA WorldCover, WorldPop and
  WRI GPPD under CC BY 4.0; Wikidata CC0; IBTrACS and USGS public domain.
