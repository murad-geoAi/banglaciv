"""91 — Civ mapping: hex yields, city yields, Civ districts, nicknames, wonders, resources.

Every rule is written in docs/CIV_MAPPING.md and implemented here. Nothing is hand-picked:
a wonder/district/nickname exists only because a data rule selected it.

Inputs : data/processed/hexes.parquet, districts.parquet, data/interim/* (OSM, infra, wikidata, cities)
Outputs: data/processed/hex_civ.parquet, cities.parquet, wonders.parquet, resources.parquet
"""
import json

import geopandas as gpd
import h3
import numpy as np
import pandas as pd

from common import H3_RES, INTERIM, PROCESSED, UTM

hx = pd.read_parquet(PROCESSED / "hexes.parquet")
land = hx[hx.in_bgd].copy().reset_index(drop=True)
dist = pd.read_parquet(PROCESSED / "districts.parquet")
pois = pd.read_parquet(INTERIM / "osm" / "pois.parquet")
lines = gpd.read_parquet(INTERIM / "osm" / "lines.parquet")
wd = pd.read_parquet(INTERIM / "wikidata" / "items.parquet")
plants = gpd.read_parquet(INTERIM / "infra" / "power_plants.parquet")
airports = gpd.read_parquet(INTERIM / "infra" / "airports.parquet")
cities = pd.read_parquet(INTERIM / "cities" / "cities.parquet")
cell = lambda la, lo: h3.latlng_to_cell(la, lo, H3_RES)  # noqa: E731
LAND = set(land.h3)

# ------------------------------------------------------------------ hex yields (0-5)
def score_positive(x):
    """0 where x <= 0 / NaN; otherwise 1-5 by quintile of the positive values."""
    x = pd.Series(x, dtype="float64")
    out = pd.Series(0, index=x.index, dtype="int64")
    pos = x > 0
    if pos.any():
        out[pos] = np.ceil(x[pos].rank(pct=True) * 5).clip(1, 5).astype(int)
    return out


def score_all(x):
    """0-5 by sextile of all values; NaN stays NaN (shown as 'no data')."""
    x = pd.Series(x, dtype="float64")
    return np.ceil(x.rank(pct=True) * 6).clip(1, 6) - 1


f0 = lambda c: land[c].fillna(0)  # noqa: E731
land["food"] = np.round(5 * f0("lc_crop_frac")).astype(int)
land["production_index"] = f0("n_factory_garment") + f0("n_factory_other") + f0("n_industrial_area") + f0("power_mw") / 100
land["production"] = score_positive(land.production_index)
land["gold"] = score_all(land.ntl_sum)
land["science_index"] = 3 * f0("n_university") + f0("n_college")
land["science"] = score_positive(land.science_index)
land["culture_index"] = f0("n_heritage") + 2 * f0("n_museum")
land["culture"] = score_positive(land.culture_index)
land["faith"] = score_positive(f0("n_worship"))
YIELDS = ["food", "production", "gold", "science", "culture", "faith"]

# ------------------------------------------------------------------ resources (one per hex, priority order)
res = pd.Series("", index=land.index, dtype=object)
res_src = pd.Series("", index=land.index, dtype=object)
idx = {h: i for i, h in enumerate(land.h3)}
def put(h, name, src, overwrite=False):
    i = idx.get(h)
    if i is not None and (overwrite or res[i] == ""):
        res[i] = name; res_src[i] = src

for _, r in wd[wd.kind == "gas_field"].iterrows():
    put(cell(r.lat, r.lon), "Natural gas", f"Wikidata {r.qid}: {r.label}")
for _, r in wd[wd.kind == "mine"].iterrows():
    put(cell(r.lat, r.lon), "Coal" if "coal" in r.label.lower() else "Minerals", f"Wikidata {r.qid}: {r.label}")
for _, r in pois[pois.category == "mine"].iterrows():
    if "rock" in r["name"].lower() or "stone" in r["name"].lower():
        put(cell(r.lat, r.lon), "Stone", f"OSM: {r['name']}")
for _, r in wd[wd.kind == "tea_garden"].iterrows():
    put(cell(r.lat, r.lon), "Tea", f"Wikidata {r.qid}: {r.label}")
for _, r in pois[pois.category == "tea"].iterrows():
    put(cell(r.lat, r.lon), "Tea", f"OSM: {r['name'] or 'tea estate'}")
aq = pois[pois.category == "aquaculture"].assign(h3=lambda d: [cell(a, b) for a, b in zip(d.lat, d.lon)])
aq_km2 = aq.groupby("h3").area_m2.sum() / 1e6
for h, a in aq_km2[aq_km2 >= 0.1].items():
    put(h, "Shrimp & fish farms", f"OSM aquaculture ponds {a:.2f} km² in hex")
for h, n in land.set_index("h3").n_factory_garment.items():
    if n >= 3:
        put(h, "Garments", f"OSM: {int(n)} garment/textile factories in hex")
for _, r in land[(land.terrain == "river") & (land.river_dis_max >= 5000)].iterrows():
    put(r.h3, "Hilsa (big rivers)", f"major river channel, mean discharge {r.river_dis_max:,.0f} m³/s (habitat proxy)")
for _, r in land[(land.lc_crop_frac >= 0.85) & land.terrain.isin(["grassland", "plains", "char"])].iterrows():
    put(r.h3, "Rice paddies", f"cropland {r.lc_crop_frac:.0%} of hex (WorldCover)")
land["resource"] = res
land["resource_source"] = res_src

# ------------------------------------------------------------------ wonders
W = []
def wonder(name, kind, rule, lon, lat, source, detail=""):
    W.append({"name": name, "kind": kind, "rule": rule, "lon": float(lon), "lat": float(lat),
              "source": source, "detail": detail, "h3": cell(lat, lon)})

osm_her = pois[pois.category.isin(["heritage", "worship", "museum"]) & (pois.name != "")]
def english(label, lon, lat):
    if label and label.isascii() and not label.startswith("Q"):
        return label
    d = (osm_her.lon - lon) ** 2 + (osm_her.lat - lat) ** 2
    j = d.idxmin()
    return osm_her.loc[j, "name"] if d[j] < (2 / 111) ** 2 else label

terrain_at = land.set_index("h3").terrain
for _, r in wd[wd.kind == "world_heritage"].iterrows():
    own = terrain_at.get(cell(r.lat, r.lon), "")
    near = [terrain_at.get(c_, "") for c_ in h3.grid_disk(cell(r.lat, r.lon), 2)]
    natural = own in ("mangrove", "forest", "marsh") or "mangrove" in near
    wonder(english(r.label, r.lon, r.lat), "natural" if natural else "built",
           "UNESCO World Heritage Site", r.lon, r.lat, f"Wikidata {r.qid} (P1435 = World Heritage Site)")
whs_pts = gpd.GeoSeries(gpd.points_from_xy([w["lon"] for w in W], [w["lat"] for w in W]), crs=4326).to_crs(UTM)
for _, r in wd[wd.kind == "ramsar"].iterrows():
    p = gpd.GeoSeries(gpd.points_from_xy([r.lon], [r.lat]), crs=4326).to_crs(UTM).iloc[0]
    if whs_pts.distance(p).min() > 30_000:  # not already a World Heritage wonder
        wonder(r.label.title() if r.label.islower() else r.label, "natural", "Ramsar wetland of international importance",
               r.lon, r.lat, f"Wikidata {r.qid} (P1435 = Ramsar site)")
hotels = pois[pois.category == "hotel"]
hot = gpd.GeoSeries(gpd.points_from_xy(hotels.lon, hotels.lat), crs=4326).to_crs(UTM)
wb = wd[wd.kind == "beach"].copy()
wbp = gpd.GeoSeries(gpd.points_from_xy(wb.lon, wb.lat), crs=4326).to_crs(UTM)
wb["hotels_3km"] = [int((hot.distance(p_) <= 3000).sum()) for p_ in wbp]
b = wb.sort_values("hotels_3km", ascending=False).iloc[0]
wonder(b.label, "natural", "Most-visited beach: Wikidata beach with the most hotels/resorts within 3 km (OSM)",
       b.lon, b.lat, f"Wikidata {b.qid}; OSM tourism=hotel/resort/guest_house", f"{b.hotels_3km} places to stay within 3 km")
pk = pois[pois.category == "peak"].copy()
pk["ele"] = pd.to_numeric(pk.extra.str.extract(r'"ele": "([\d.]+)')[0], errors="coerce")
top = pk.sort_values("ele", ascending=False).iloc[0]
wonder(top["name"], "natural", "Highest named peak in OSM", top.lon, top.lat, f"OSM {top.osm_id}", f"{top.ele:.0f} m")
isl = wd[(wd.kind == "island")]
isl = isl[[cell(a, b) in LAND for a, b in zip(isl.lat, isl.lon)]]
s = isl.sort_values("lat").iloc[0]
wonder(s.label, "natural", "Southernmost island of Bangladesh (Wikidata islands)", s.lon, s.lat, f"Wikidata {s.qid}")
sw = pois[(pois.category == "wetland") & (pois.subtype == "swamp")].sort_values("area_m2", ascending=False).iloc[0]
wonder(sw["name"] or "Largest swamp forest", "natural", "Largest freshwater swamp (OSM wetland=swamp)", sw.lon, sw.lat,
       f"OSM {sw.osm_id} ({sw.area_m2 / 1e6:.2f} km²)")

# built: longest bridges over a major river (>= 5000 m3/s); segments within 200 m = one structure
rv = gpd.read_parquet(INTERIM / "rivers" / "rivers.parquet")
major = rv[rv.dis_av_cms >= 5000].to_crs(UTM).geometry.union_all()
br = lines[lines.bridge.isin(["yes", "viaduct"])].to_crs(UTM)
br = br[br.intersects(major)].copy()
br["km"] = br.length / 1000
br = br.sort_values("km", ascending=False)
structures = []
for _, r in br.iterrows():
    if any(r.geometry.distance(s_["geom"]) < 200 for s_ in structures):
        continue
    structures.append({"name": r["name"], "km": r.km, "geom": r.geometry})
for s_ in structures[:2]:
    c = gpd.GeoSeries([s_["geom"].centroid], crs=UTM).to_crs(4326).iloc[0]
    wonder(s_["name"], "built", "Longest bridges across a major river (OSM, river ≥ 5,000 m³/s)", c.x, c.y,
           "OSM + HydroRIVERS", f"{s_['km']:.1f} km over the river")
nuc = plants[plants.fuel == "nuclear"]
for _, r in nuc.iterrows():
    wonder(r["name"], "built", "Only nuclear power plant", r.lon, r.lat, r.source)
leg = pois[pois.category == "legislature"]
for _, r in leg.iterrows():
    wonder(r["name"], "built", "Seat of the national parliament (OSM government=parliament)", r.lon, r.lat, f"OSM {r.osm_id}")
fort = pois[(pois.category == "heritage") & pois.subtype.isin(["fort", "castle"])].sort_values("area_m2", ascending=False).iloc[0]
wonder(fort["name"], "built", "Largest fort/castle polygon in OSM", fort.lon, fort.lat, f"OSM {fort.osm_id} ({fort.area_m2:,.0f} m²)")
# largest port complex = cluster (5 km) with the most mapped port/harbour features
pp = pois[pois.category == "port"]
ppg = gpd.GeoSeries(gpd.points_from_xy(pp.lon, pp.lat), crs=4326).to_crs(UTM)
u = ppg.buffer(5000).union_all()
parts = list(u.geoms) if hasattr(u, "geoms") else [u]
best = max(parts, key=lambda g_: int(ppg.within(g_).sum()))
port_c = gpd.GeoSeries([best.centroid], crs=UTM).to_crs(4326).iloc[0]
port_n = int(ppg.within(best).sum())
wonders = pd.DataFrame(W)

# ------------------------------------------------------------------ cities: workable tiles, yields, districts
land_i = land.set_index("h3")
nat_ind = dist.emp_industry.sum() / dist.employed.sum()
nat_srv = dist.emp_service.sum() / dist.employed.sum()
dist_i = dist.set_index("adm2_pcode")
city_rows = []
for _, c in cities.iterrows():
    k = 2 if c.kind in ("capital", "major") else 1
    tiles = [t for t in h3.grid_disk(c.h3, k) if t in LAND]
    T = land_i.loc[tiles]
    row = c.to_dict()
    row["tiles"] = len(tiles)
    for y in YIELDS:
        row[y] = int(T[y].fillna(0).sum())
    for col in ["n_factory_garment", "n_university", "n_college", "n_military", "n_heritage", "n_museum",
                "n_worship", "power_mw", "ntl_sum", "cyclone_count", "flood100_frac", "elev_mean"]:
        row["w_" + col] = float(T[col].fillna(0).sum()) if col not in ("cyclone_count", "flood100_frac", "elev_mean") \
            else float(T[col].mean())
    d = dist_i.loc[c.adm2_pcode]
    row["lq_industry"] = (d.emp_industry / d.employed) / nat_ind
    row["lq_service"] = (d.emp_service / d.employed) / nat_srv
    city_rows.append(row)
C = pd.DataFrame(city_rows)
cpts = gpd.GeoDataFrame(C[["name"]], geometry=gpd.points_from_xy(C.lng, C.lat), crs=4326).to_crs(UTM)
def nearest_city(lon, lat, max_km):
    p = gpd.GeoSeries(gpd.points_from_xy([lon], [lat]), crs=4326).to_crs(UTM).iloc[0]
    d = cpts.distance(p); j = d.idxmin()
    return j if d[j] <= max_km * 1000 else None

districts = {i: [] for i in C.index}
for i, r in C.iterrows():
    if r.lq_industry >= 1.5:
        districts[i].append(("Industrial Zone", f"industry jobs {r.lq_industry:.1f}× national share (BBS Census 2022)"))
    if r.w_n_university >= 5:
        districts[i].append(("Campus", f"{int(r.w_n_university)} universities in its tiles (OSM)"))
    if r.w_n_military >= 3:
        districts[i].append(("Encampment", f"{int(r.w_n_military)} military sites/cantonment areas in its tiles (OSM)"))
for _, p in pois[(pois.category == "port") & (pois["name"] != "")].iterrows():
    j = nearest_city(p.lon, p.lat, 60)
    if j is not None and not any(d[0] == "Harbor" for d in districts[j]):
        districts[j].append(("Harbor", f"nearest city to {p['name']} (OSM)"))
for _, a in airports.iterrows():
    j = nearest_city(a.lon, a.lat, 25)
    if j is not None and not any(d[0] == "Aerodrome" for d in districts[j]):
        districts[j].append(("Aerodrome", f"{a['name']} ({a.iata}) within 25 km (OurAirports)"))
top6 = lambda col: set(C.nlargest(6, col).index)  # noqa: E731  top ~10% of 64 cities
for i in top6("w_ntl_sum"):
    districts[i].append(("Commercial Hub", f"top-6 city by night-light radiance in its tiles"))
for i in top6("w_n_heritage") | top6("w_n_museum"):
    if C.loc[i, "w_n_heritage"] + C.loc[i, "w_n_museum"] > 0:
        districts[i].append(("Theater Square", f"top-6 city by heritage sites/museums in its tiles (OSM)"))
for i in top6("w_n_worship"):
    districts[i].append(("Holy Site", "top-6 city by places of worship in its tiles (OSM; all religions)"))
C["districts"] = [json.dumps([{"name": n, "why": w} for n, w in districts[i]]) for i in C.index]

# nicknames: the single #1 city on a metric gets the label (one per city, priority order)
NICK = [("Garment Capital", "w_n_factory_garment", "most garment factories in its tiles (OSM)"),
        ("Port City", None, "nearest city to the largest port complex (most mapped port/harbour features, OSM)"),
        ("Power House", "w_power_mw", "most power-plant capacity in its tiles"),
        ("City of Learning", "w_n_university", "most universities in its tiles (OSM)"),
        ("Storm Coast", "w_cyclone_count", "most cyclone tracks within 100 km (IBTrACS)"),
        ("Flood Gate", "w_flood100_frac", "largest share of land flooded in a 100-year river flood"),
        ("Roof of Bangladesh", "w_elev_mean", "highest mean elevation of its tiles")]
C["nickname"] = ""; C["nickname_why"] = ""
taken = set()
for nick, col, why in NICK:
    if col is None:
        j = nearest_city(port_c.x, port_c.y, 60)
        order = [j] if j is not None else []
    else:
        order = list(C.sort_values(col, ascending=False).index)
    for j in order:
        if j not in taken:
            if C.loc[j, "kind"] == "capital" and nick not in ("City of Learning",):
                continue  # Dhaka already reads as the capital; let others shine
            C.loc[j, "nickname"] = nick; C.loc[j, "nickname_why"] = why; taken.add(j)
            break

# tagline: "known for" built from the data
YNAME = {"food": "Food", "production": "Production", "gold": "Gold", "science": "Science", "culture": "Culture", "faith": "Faith"}
pct = {y: (C[y] / C.tiles).rank(pct=True) for y in YIELDS}  # per-tile yield, ranked across cities
def tagline(r):
    rel = sorted(YIELDS, key=lambda y: -pct[y][r.name])
    ds = [d["name"] for d in json.loads(r.districts)]
    parts = []
    if r.nickname: parts.append(r.nickname)
    if ds: parts.append(", ".join(ds[:3]))
    parts.append(f"strongest yield: {YNAME[rel[0]]}")
    return " · ".join(parts)
C["tagline"] = C.apply(tagline, axis=1)
# wonders near each city (within 60 km)
wpts = gpd.GeoSeries(gpd.points_from_xy(wonders.lon, wonders.lat), crs=4326).to_crs(UTM)
C["wonders_near"] = [json.dumps(list(wonders.name[wpts.distance(p) <= 60_000])) for p in cpts.geometry]

# ------------------------------------------------------------------ save
keep_hex = ["h3"] + YIELDS + ["production_index", "science_index", "culture_index", "resource", "resource_source"]
land[keep_hex].to_parquet(PROCESSED / "hex_civ.parquet")
C.to_parquet(PROCESSED / "cities.parquet")
wonders.to_parquet(PROCESSED / "wonders.parquet")
land.loc[land.resource != "", ["h3", "resource", "resource_source", "lat", "lng"]].to_parquet(PROCESSED / "resources.parquet")

print("yield means:", land[YIELDS].mean().round(2).to_dict())
print("resources:", land.resource[land.resource != ""].value_counts().to_dict())
print(wonders[["name", "kind", "rule", "detail"]].to_string())
print(C.sort_values("pop", ascending=False).head(12)[["name", "nickname", "tagline"]].to_string())
print("district counts:", pd.Series([d["name"] for r in C.districts for d in json.loads(r)]).value_counts().to_dict())
