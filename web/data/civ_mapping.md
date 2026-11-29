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

## Yields (per hex, 0–5; computed in `pipeline/91_civ.py`)
| Yield | Rule | Source |
|---|---|---|
| Food | round(5 × cropland share) | ESA WorldCover |
| Production | index = garment + other factories + industrial areas (OSM counts) + power MW / 100; 0 if none, else 1–5 by quintile of non-zero hexes | OSM, WRI GPPD |
| Gold | night-light radiance (sum per hex), 0–5 by sextile; no data → gray | VIIRS |
| Science | 3 × universities + colleges; 0 if none, else quintiles | OSM |
| Culture | heritage sites + 2 × museums; 0 if none, else quintiles | OSM |
| Faith | places of worship (all religions); 0 if none, else quintiles — data only, OSM coverage varies | OSM |

**City yields** = sum of hex yields over its workable tiles: city hex + 1 ring (minor cities, 7 hexes) or
+ 2 rings (capital and City Corporations, 19 hexes), Bangladesh land only.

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

## Civ districts (a city can have several)
| District | Rule | Source |
|---|---|---|
| Industrial Zone | district share of jobs in industry ≥ 1.5 × national share (location quotient) | BBS Census 2022 |
| Campus | ≥ 5 universities in the city's tiles | OSM |
| Encampment | ≥ 3 military sites / cantonment areas in the city's tiles | OSM |
| Harbor | each named port (OSM) gives a Harbor to its nearest city within 60 km | OSM |
| Aerodrome | each large/medium airport gives an Aerodrome to its nearest city within 25 km | OurAirports |
| Commercial Hub | top 6 cities (~10%) by night-light radiance in their tiles | VIIRS |
| Theater Square | top 6 cities by heritage sites or by museums in their tiles (if > 0) | OSM |
| Holy Site | top 6 cities by places of worship in their tiles (all religions) | OSM |

Counts: Encampment 12, Campus 10, Theater Square 9, Harbor 8, Aerodrome 8, Commercial Hub 6, Holy Site 6, Industrial Zone 4.

## Nicknames
The #1 city on each metric gets the label; one nickname per city, in priority order; the capital is
skipped except for "City of Learning" (it already reads as the capital).
The city tagline ("known for") = nickname · first 3 districts · the yield where the city ranks highest
among the 64 cities (per tile).

## Wonders (selected by rule — nothing hand-picked)
| Wonder | Type | Rule | Source |
|---|---|---|---|
| Sompur Mohavihar | built | UNESCO World Heritage Site | Wikidata Q305044 (P1435 = World Heritage Site) |
| Mosque City of Bagerhat | built | UNESCO World Heritage Site | Wikidata Q799893 (P1435 = World Heritage Site) |
| Sundarbans Reserved Forest | natural | UNESCO World Heritage Site | Wikidata Q42725548 (P1435 = World Heritage Site) |
| Hakaluki Haor | natural | Ramsar wetland of international importance | Wikidata Q3350278 (P1435 = Ramsar site) |
| Tanguar haor | natural | Ramsar wetland of international importance | Wikidata Q7683165 (P1435 = Ramsar site) |
| Laboni Beach | natural | Most-visited beach: Wikidata beach with the most hotels/resorts within 3 km (OSM) — 109 places to stay within 3 km | Wikidata Q101246708; OSM tourism=hotel/resort/guest_house |
| Saka Haphong | natural | Highest named peak in OSM — 1052 m | OSM n2633862064 |
| Chhera Island | natural | Southernmost island of Bangladesh (Wikidata islands) | Wikidata Q576816 |
| Ratargul Swamp Forest | natural | Largest freshwater swamp (OSM wetland=swamp) | OSM w449462135 (1.40 km²) |
| Padma Bridge | built | Longest bridges across a major river (OSM, river ≥ 5,000 m³/s) — 6.7 km over the river | OSM + HydroRIVERS |
| Jamuna Multi-purpose Bridge | built | Longest bridges across a major river (OSM, river ≥ 5,000 m³/s) — 5.1 km over the river | OSM + HydroRIVERS |
| Ruppur Nuclear Power Plant | built | Only nuclear power plant | OpenStreetMap |
| National Parliament House | built | Seat of the national parliament (OSM government=parliament) | OSM w24448328 |
| Lalbagh Fort | built | Largest fort/castle polygon in OSM | OSM r8665449 (31,234 m²) |

| Nickname | City | Why |
|---|---|---|
| City of Learning | Dhaka | most universities in its tiles (OSM) |
| Port City | Chattogram | nearest city to the largest port complex (most mapped port/harbour features, OSM) |
| Garment Capital | Gazipur | most garment factories in its tiles (OSM) |
| Power House | Narayanganj | most power-plant capacity in its tiles |
| Flood Gate | Gaibandha | largest share of land flooded in a 100-year river flood |
| Roof of Bangladesh | Khagrachhari | highest mean elevation of its tiles |
| Storm Coast | Barguna | most cyclone tracks within 100 km (IBTrACS) |

Wonder notes: Wikidata labels are used; if a label is not in English, the nearest named OSM heritage
feature within 2 km gives the name (Paharpur → "Sompur Mohavihar"). A Ramsar site within 30 km of a
World Heritage wonder is not repeated. A World Heritage Site is "natural" if its hex is mangrove/forest/
marsh or a mangrove hex is within 2 hexes. Cox's Bazar's beach is not one continuous polygon in OSM, so
"largest beach polygon" first picked Kutubdia; the rule was changed to a tourism measure (hotels within
3 km of each Wikidata beach), which picks Laboni Beach in Cox's Bazar. A "largest seaport" wonder was
dropped: OSM areas favoured the half-built Matarbari port and no cargo data is available.

## Resources (one per hex, first match in this order)
| Resource | Rule | Source | Hexes |
|---|---|---|---|
| Natural gas | hex contains a Wikidata natural gas field | Wikidata | 14 |
| Coal | hex contains a Wikidata mine named coal (Barapukuria) | Wikidata | 1 |
| Stone | OSM mine named "rock"/"stone" (Maddhapara hard rock) | OSM | 1 |
| Tea | Wikidata tea garden or OSM tea estate | Wikidata, OSM (sparse) | 5 |
| Shrimp & fish farms | OSM aquaculture ponds ≥ 0.1 km² in hex | OSM | 26 |
| Garments | ≥ 3 OSM garment/textile factories in hex | OSM | 42 |
| Hilsa (big rivers) | river hex on a channel with mean discharge ≥ 5,000 m³/s — habitat proxy, not catch data | HydroRIVERS, JRC | 17 |
| Rice paddies | Grassland/Plains/Char hex with cropland ≥ 85% | WorldCover | 44 |
| Jute | not shown — no open spatial jute data found | — | 0 |

