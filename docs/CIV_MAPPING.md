# Civ mapping: real data → game concepts

Every rule is simple, written down, and computed in `pipeline/`. Thresholds marked *(draft)* will be
tuned once the data is in, and any change is recorded here with the reason.

## Terrain (one class per hex, first matching rule wins)
Thresholds live in `pipeline/90_assemble.py` and must match this table.

| Order | Terrain | Rule | Source | Hexes |
|---|---|---|---|---|
| 1 | Ocean | outside Bangladesh, < 50% land in Natural Earth, not next to Bangladesh | Natural Earth, COD-AB | 276 |
| 2 | Coast | sea hex next to a Bangladesh hex, or a Bangladesh hex < 35% land | COD-AB | 367 |
| 2b | Beyond the border | outside Bangladesh, ≥ 50% land (India/Myanmar) | Natural Earth | 1,419 |
| 3 | River / Lake | permanent water (JRC 2021 seasonality = 12 months) ≥ 35% of hex | JRC GSW | 263 |
| 4 | Mangrove | WorldCover mangrove ≥ 30% | ESA WorldCover | 107 |
| 5 | Hills | mean slope ≥ 3° | Copernicus DEM | 405 |
| 6 | Char | on/next to a hex crossed by a major river (HydroRIVERS mean discharge ≥ 2,000 m³/s), bare sand ≥ 1%, and seasonal water + bare ≥ 25% | HydroRIVERS, JRC, WorldCover | 101 |
| 7 | Marsh | seasonal water (1–11 months) ≥ 35%, or herbaceous wetland ≥ 15% | JRC GSW, WorldCover | 256 |
| 8 | Forest | tree cover ≥ 70% (on flat land; hills already taken) | WorldCover | 101 |
| 9 | Plains | 10th-percentile elevation ≥ 30 m (raised, drier northern piedmont) | Copernicus DEM | 267 |
| 10 | Grassland | everything else: low floodplain farmland | — | 2,301 |

**Features (drawn as a pattern on top):**
| Feature | Rule | Hexes |
|---|---|---|
| Floodplain | Grassland/Plains with seasonal water ≥ 20% | 210 |
| Forested hills | Hills with tree cover ≥ 50% | 394 |
| Sandbar | River hex near a major river with seasonal water + bare ≥ 25% | 7 |

### Why these thresholds (evidence from the data, 2026-11-28)
- **River 35% (not 50%)**: at 50% (212 hexes) the braided Jamuna/Padma showed as broken dots; a
  res-6 hex (~6.5 km across) is rarely half-covered by a braided channel. 35% → 263 hexes.
- **Hills by slope, not elevation**: mean elevation ≥ 40 m mostly picked flat northern districts
  (Panchagarh, Thakurgaon, Nilphamari) that sit on the gently rising piedmont. Slope ≥ 3° picks
  exactly the Chattogram Hill Tracts (Rangamati 139, Bandarban 118, Khagrachhari 69), Chattogram,
  Moulvibazar/Sylhet hills and Cox's Bazar. The DEM is a surface model, so slope is also more
  robust to tree canopy than raw height. Dhaka's max hex slope is 1.3°.
- **Forest 70%**: WorldCover marks 37% of Bangladesh as tree cover because village homestead
  groves are dense. At 50% Forest covered 971 hexes; at 70% (flat land) it is 101 hexes in
  Moulvibazar/Habiganj (Lawachara, Satchari), Tangail (Madhupur sal forest), Gazipur (Bhawal)
  and the coastal plantation belt.
- **Char needs a major river and bare sand**: with "any river hex" as the neighbour test, Char was
  led by Satkhira/Khulna shrimp ponds by tidal channels. Requiring a major river moved it to the
  Jamuna belt, but also took 26 Kishoreganj haor hexes next to the upper Meghna. Median bare-sand
  share is 7–8% in Kurigram/Gaibandha char hexes vs 0.1% in Kishoreganj/Habiganj haors, so a
  ≥ 1% bare rule separates them. Result: Kurigram, Gaibandha, Sirajganj, Chapainawabganj, Jamalpur, Kushtia.
- **Marsh** then lands on the haor basin: Sunamganj 63, Kishoreganj 35, Netrakona 18,
  Brahmanbaria 14, Habiganj 12, Sylhet 12 (plus some Satkhira/Khulna tidal wetland).
- **Mangrove** lands only in Bagerhat 41, Khulna 39, Satkhira 23 (+4 elsewhere): the Sundarbans.
- **Plains**: flat hexes whose low ground is ≥ 30 m: Dinajpur, Thakurgaon, Nilphamari,
  Panchagarh, Lalmonirhat, Rangpur.

## Yields
| Yield | Metric | Scaling |
|---|---|---|
| Food | cropland share (+ district rice production if available) | 0–5 by quantile |
| Production | garment factories + industrial area + power capacity (MW) | 0–5 by quantile |
| Gold | VIIRS night-light radiance sum | 0–5 by quantile |
| Science | universities + research institutes count | 0–5 |
| Culture | heritage sites + museums count | 0–5 |
| Faith | places-of-worship density (OSM), data only | 0–5 by quantile |

## Cities
| Tier | Rule | Population shown | Count |
|---|---|---|---|
| Capital | Dhaka = Dhaka North + Dhaka South City Corporations (shown as one city) | sum of the two official City Corporation figures (10,278,882), with the breakdown | 1 |
| Major city | the other 10 City Corporations (Chattogram, Gazipur, Narayanganj, Khulna, Rangpur, Mymensingh, Rajshahi, Sylhet, Cumilla, Barishal) | City Corporation population, BBS Census 2022 Table 2.7 | 10 |
| Minor city | headquarters of the remaining 53 districts (COD-AB capitals layer) | **district urban population** (BBS Census 2022), labelled as such — our sources have no town-level census figure | 53 |

City banner position: the official capital point when it lies inside the City Corporation polygon,
else a point inside the polygon. Minor cities appear from zoom 7.2.

## Barbarians / disasters
| Layer | Rule | Source |
|---|---|---|
| Cyclone tracks ("barbarian raids") | IBTrACS storms since 1960 with any ≥ 34 kt fix within 150 km of Bangladesh; segments coloured by IMD category (CS 34–47 kt … Super ≥ 120 kt) | NOAA IBTrACS |
| Cyclones lens | per hex: number of those storms whose ≥ 34 kt track passes within 100 km of the hex centre | NOAA IBTrACS |
| Floods lens | per hex: share of land inundated in the modelled 1-in-100-year river flood | Copernicus EMS / GloFAS |
| Earthquakes lens | per hex: M ≥ 4.5 epicentres within 100 km since 1900 | USGS |

## Civ districts, wonders, resources
To be filled in Phase 7.
