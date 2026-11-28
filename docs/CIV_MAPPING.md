# Civ mapping: real data → game concepts

Every rule is simple, written down, and computed in `pipeline/`. Thresholds marked *(draft)* will be
tuned once the data is in, and any change is recorded here with the reason.

## Terrain (one class per hex, first matching rule wins)
| Order | Terrain | Rule | Source |
|---|---|---|---|
| 1 | Ocean | hex outside land boundary, > 1 hex from coast | COD-AB boundary |
| 2 | Coast | sea hex adjacent to a Bangladesh hex, or a Bangladesh hex < 35% land | COD-AB boundary |
| 2b | Foreign | hex outside Bangladesh that is ≥ 50% land in Natural Earth 10m | Natural Earth |

*River threshold history:* started at 50% (212 hexes) — the braided Jamuna/Padma channels showed as
broken dots because a res-6 hex (~6.5 km across) is rarely half-covered by a braided channel.
Lowered to 35% (323 hexes) on 2026-11-28.
| 3 | River / Lake | permanent water (JRC 2021 seasonality = 12 months) covers ≥ 35% of hex | JRC GSW |
| 4 | Mangrove | WorldCover "Mangroves" ≥ 30% of hex *(draft)* | ESA WorldCover |
| 5 | Hills | mean elevation ≥ 60 m or mean slope ≥ 5° *(draft)* | Copernicus DEM |
| 6 | Marsh | WorldCover "Herbaceous wetland" + seasonal water ≥ 40% *(draft)* | WorldCover, JRC |
| 7 | Forest | WorldCover "Tree cover" ≥ 50% *(draft)* | WorldCover |
| 8 | Grassland | cropland ≥ 50% *(draft)* | WorldCover |
| 9 | Plains | everything else | — |

**Features (overlay on terrain):** Floodplain = seasonal water ≥ 20% of hex; Char = seasonal water
inside a major-river buffer *(draft)*; City = built-up ≥ 40%.

## Yields
| Yield | Metric | Scaling |
|---|---|---|
| Food | cropland share (+ district rice production if available) | 0–5 by quantile |
| Production | garment factories + industrial area + power capacity (MW) | 0–5 by quantile |
| Gold | VIIRS night-light radiance sum | 0–5 by quantile |
| Science | universities + research institutes count | 0–5 |
| Culture | heritage sites + museums count | 0–5 |
| Faith | places-of-worship density (OSM), data only | 0–5 by quantile |

## Cities, districts, wonders, resources
To be filled in Phase 4 and Phase 7.
