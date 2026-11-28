# Data log

One row per dataset. Status: OK / PARTIAL / FAILED. Updated by hand after each pipeline script runs
(the "?" panel in the app is generated from this table).

| Name | Publisher | URL | License | Downloaded | Size | Level | Status | Notes |
|---|---|---|---|---|---|---|---|---|
| Admin boundaries COD-AB (adm0–3) | OCHA / HDX (source: BBS, LGED) | https://data.humdata.org/dataset/cod-ab-bgd | CC BY-IGO | 2026-11-28 | 15.8 MB | division/district/upazila | OK | 8 divisions, 64 districts, 507 adm3 units. Script 01. |
| Natural Earth 10m land | Natural Earth | https://www.naturalearthdata.com/downloads/10m-physical-vectors/ | Public domain | 2026-11-28 | 3.3 MB | polygon | OK | Only used to tell sea from India/Myanmar in the outer hex ring. Script 02. |
| JRC Global Surface Water v1.4 — seasonality 2021 | EC JRC / Google (Pekel et al. 2016) | https://global-surface-water.appspot.com/download | Free with attribution (Copernicus-style) | 2026-11-28 | 70.2 MB (2 tiles) | raster 30 m | OK | Tiles 80E_30N + 90E_30N. Permanent & seasonal water share per hex. Script 03. |
| HydroRIVERS v1.0 (Asia) | WWF HydroSHEDS (Lehner & Grill 2013) | https://www.hydrosheds.org/products/hydrorivers | HydroSHEDS license (free, attribution) | 2026-11-28 | 90.5 MB | line | OK | Reaches with mean discharge ≥ 50 m³/s, for river lines. Script 04. |
| Copernicus DEM GLO-90 | ESA / Copernicus (AWS Open Data) | https://registry.opendata.aws/copernicus-dem/ | Copernicus DEM licence (free, attribution: © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018 provided under COPERNICUS by the EU and ESA) | 2026-11-28 | 151 MB (31 tiles) | raster 90 m | OK | GLO-90 used instead of GLO-30: same product, ~4,500 samples per hex is plenty. It is a surface model (includes canopy/buildings), so Hills use slope, not elevation. 4 all-ocean tiles 404 (expected). Script 05. |
| ESA WorldCover 2021 v200 | ESA WorldCover consortium | https://esa-worldcover.org/en/data-access | CC BY 4.0 | 2026-11-28 | 355 MB (5 tiles) | raster 10 m | OK | Tiles N18E090, N21E087, N21E090, N24E087, N24E090. Sampled to ~27 m (nearest) for class shares per hex. Script 06. |
