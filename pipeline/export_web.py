"""Export processed tables to compact files the static site loads (web/data/).

hexes.json          columnar arrays; hex geometry is rebuilt in the browser from the H3 index
districts.geojson   district polygons + the census fields used by district lenses
upazilas.geojson    upazila polygons (Explorer highlight)
districts.json / upazilas.json   full tables for the Explorer; columns.json = column dictionary
cities / wonders / resources / points / advisors / sources (from docs/DATA_LOG.md) / civ_mapping.md
"""
import json
import re
import shutil

import geopandas as gpd
import numpy as np
import pandas as pd

from common import INTERIM, PROCESSED, ROOT, WEB_DATA

WEB_DATA.mkdir(parents=True, exist_ok=True)
for old in WEB_DATA.glob("*"):
    old.unlink()


def dump(name, obj):
    (WEB_DATA / name).write_text(json.dumps(obj, separators=(",", ":"), ensure_ascii=False, allow_nan=False))


def clean(v, nd=3):
    if v is None:
        return None
    if isinstance(v, (np.integer,)):
        return int(v)
    if isinstance(v, (float, np.floating)):
        return round(float(v), nd) if np.isfinite(v) else None
    if isinstance(v, (np.bool_,)):
        return bool(v)
    return v


def records(df, nd=3):
    return [{k: clean(v, nd) for k, v in row.items()} for row in df.to_dict("records")]


# ---------------- hexes (slim)
h = pd.read_parquet(PROCESSED / "hexes.parquet").merge(pd.read_parquet(PROCESSED / "hex_civ.parquet"), on="h3", how="left")
h.loc[~h.in_bgd, ["adm2_pcode", "adm3_pcode"]] = None  # boundary slivers outside the country carry no admin code
h.loc[h.in_bgd, "power_mw"] = h.loc[h.in_bgd, "power_mw"].fillna(0)  # no plant in hex = 0 MW, not "no data"
INT_COLS = ["pop", "pop_density_km2", "n_factory_garment", "power_mw", "cyclone_count", "quakes_100km", "elev_mean",
            "food", "production", "gold", "science", "culture", "faith"]
FRAC_COLS = ["land_frac", "lc_crop_frac", "water_seasonal_frac", "flood100_frac"]
STR_COLS = ["h3", "terrain", "feature", "adm2_pcode", "adm3_pcode", "resource"]
out = {}
for c in STR_COLS:
    out[c] = [None if (v is None or (isinstance(v, float) and np.isnan(v)) or v == "") else v for v in h[c]]
for c in INT_COLS:
    out[c] = [None if pd.isna(v) else int(round(v)) for v in h[c]]
for c in FRAC_COLS:
    out[c] = [clean(v, 2) for v in h[c]]
dump("hexes.json", out)

r = pd.read_parquet(PROCESSED / "resources.parquet")
dump("resources.json", [{"h3": a, "resource": b, "src": s} for a, b, s in zip(r.h3, r.resource, r.resource_source)])

# ---------------- districts & upazilas
dist = pd.read_parquet(PROCESSED / "districts.parquet")
LENS_FIELDS = ["adm2_pcode", "adm2_name", "adm1_name", "pop_total", "literacy_7plus", "elec_grid_pct",
               "internet_15plus_pct", "urban_pct", "emp_industry_pct"]
g = gpd.read_parquet(INTERIM / "boundaries" / "adm2.parquet")[["adm2_pcode", "geometry"]]
g["geometry"] = g.to_crs(32646).geometry.simplify(400).to_crs(4326).set_precision(0.001)
g = g.merge(dist[LENS_FIELDS].round(2), on="adm2_pcode", how="left")
(WEB_DATA / "districts.geojson").write_text(g.to_json(drop_id=True))

u = pd.read_parquet(PROCESSED / "upazilas.parquet")
gu = gpd.read_parquet(INTERIM / "boundaries" / "adm3.parquet")[["adm3_pcode", "geometry"]]
gu["geometry"] = gu.to_crs(32646).geometry.simplify(300).to_crs(4326).set_precision(0.001)
gu = gu[gu.adm3_pcode.isin(u.adm3_pcode)]
(WEB_DATA / "upazilas.geojson").write_text(gu.to_json(drop_id=True))

COLS = {  # key: (label, unit, source, level)
    "pop_total": ("Population", "people", "BBS Census 2022", "district"),
    "pop": ("Population (hex model)", "people", "WorldPop 2022 scaled to BBS Census 2022", "upazila"),
    "pop_density_km2": ("Population density", "people/km²", "BBS Census 2022 / WorldPop", "both"),
    "area_km2": ("Land area", "km²", "COD-AB boundaries", "both"),
    "urban_pct": ("Urban share", "%", "BBS Census 2022", "district"),
    "pop_growth_pct": ("Population growth", "%/yr", "BBS Census 2022", "district"),
    "literacy_7plus": ("Literacy (7+)", "%", "BBS Census 2022", "district"),
    "literacy_7plus_female": ("Female literacy (7+)", "%", "BBS Census 2022", "district"),
    "internet_15plus_pct": ("Internet users (15+)", "%", "BBS Census 2022", "district"),
    "mobile_15plus_pct": ("Mobile phone users (15+)", "%", "BBS Census 2022", "district"),
    "mobile_bank_pct": ("Mobile banking account", "%", "BBS Census 2022", "district"),
    "elec_grid_pct": ("Grid electricity", "% households", "BBS Census 2022", "district"),
    "toilet_flush_pct": ("Flush/pour-flush toilet", "% households", "BBS Census 2022", "district"),
    "water_tap_pct": ("Piped drinking water", "% households", "BBS Census 2022", "district"),
    "house_pucca_pct": ("Brick/concrete (pucca) houses", "% households", "BBS Census 2022", "district"),
    "emp_agriculture_pct": ("Jobs in agriculture", "% employed", "BBS Census 2022", "district"),
    "emp_industry_pct": ("Jobs in industry", "% employed", "BBS Census 2022", "district"),
    "emp_service_pct": ("Jobs in services", "% employed", "BBS Census 2022", "district"),
    "remittance_hh_pct": ("Households receiving remittances", "%", "BBS Census 2022", "district"),
    "ethnic_pct": ("Ethnic minority population", "%", "BBS Census 2022", "district"),
    "rel_muslim_pct": ("Muslim", "% population", "BBS Census 2022", "district"),
    "rel_hindu_pct": ("Hindu", "% population", "BBS Census 2022", "district"),
    "rel_buddhist_pct": ("Buddhist", "% population", "BBS Census 2022", "district"),
    "rel_christian_pct": ("Christian", "% population", "BBS Census 2022", "district"),
    "ntl_sum": ("Night-light radiance", "sum", "VIIRS night lights", "both"),
    "power_mw": ("Power capacity", "MW", "WRI GPPD + OSM", "both"),
    "n_factory_garment": ("Garment factories (OSM)", "count", "OpenStreetMap (partial)", "both"),
    "n_university": ("Universities (OSM)", "count", "OpenStreetMap", "both"),
    "n_hospital": ("Hospitals & clinics (OSM)", "count", "OpenStreetMap", "both"),
    "n_worship": ("Places of worship (OSM)", "count", "OpenStreetMap", "both"),
    "n_heritage": ("Heritage sites (OSM)", "count", "OpenStreetMap", "both"),
    "crop_frac": ("Cropland share", "fraction", "ESA WorldCover 2021", "both"),
    "elev_mean": ("Mean elevation", "m", "Copernicus DEM", "both"),
    "flood100_frac": ("Land flooded in 100-yr flood", "fraction", "Copernicus EMS / GloFAS", "both"),
    "cyclone_count": ("Cyclone tracks within 100 km", "storms per hex (mean)", "NOAA IBTrACS", "both"),
    "food": ("Food yield (sum)", "points", "CIV_MAPPING rules", "upazila"),
    "production": ("Production yield (sum)", "points", "CIV_MAPPING rules", "upazila"),
    "gold": ("Gold yield (sum)", "points", "CIV_MAPPING rules", "upazila"),
    "science": ("Science yield (sum)", "points", "CIV_MAPPING rules", "upazila"),
}
dump("columns.json", {k: {"label": a, "unit": b, "source": c_, "level": e} for k, (a, b, c_, e) in COLS.items()})
dcols = ["adm2_pcode", "adm2_name", "adm1_name"] + [c for c in COLS if c in dist.columns]
dump("districts.json", records(dist[dcols]))
ucols = ["adm3_pcode", "adm3_name", "adm2_name", "adm2_pcode"] + [c for c in COLS if c in u.columns]
dump("upazilas.json", records(u[ucols]))

# ---------------- cities, wonders, points, transport, rivers, cyclones
c = pd.read_parquet(PROCESSED / "cities.parquet")
ckeep = ["name", "kind", "pop", "pop_label", "parts", "adm2_pcode", "adm2_name", "adm1_name", "lat", "lng", "h3",
         "district_pop", "district_urban_pop", "food", "production", "gold", "science", "culture", "faith",
         "districts", "nickname", "nickname_why", "tagline", "wonders_near", "lq_industry", "tiles"]
dump("cities.json", records(c[ckeep], 5))
dump("wonders.json", records(pd.read_parquet(PROCESSED / "wonders.parquet"), 5))

pts = pd.read_parquet(INTERIM / "infra" / "points_for_web.parquet")
pts = pts[pts.category.isin(["airport", "port", "power_plant", "university"])]
pts = pts[["category", "name", "lon", "lat", "capacity_mw", "fuel", "source", "iata", "international"]]
pts = pts.astype(object).where(pts.notna(), None)
dump("points.json", records(pts, 5))

ln = gpd.read_parquet(INTERIM / "osm" / "lines.parquet")
keep = ((ln.category == "road") & ln.subtype.isin(["motorway", "trunk"])) | \
       ((ln.category == "rail") & ln.subtype.isin(["main", "branch", ""])) | (ln.category == "ferry")
ln = ln[keep][["category", "geometry"]].copy()
ln["geometry"] = ln.to_crs(32646).geometry.simplify(200).to_crs(4326).set_precision(0.001)
ln = ln[~ln.geometry.is_empty].dissolve(by="category").reset_index()
(WEB_DATA / "transport.geojson").write_text(ln.to_json(drop_id=True))

rv = gpd.read_parquet(INTERIM / "rivers" / "rivers.parquet")[["dis_av_cms", "geometry"]]
rv["dis_av_cms"] = rv.dis_av_cms.round(0)
rv["geometry"] = rv.geometry.set_precision(0.001)
(WEB_DATA / "rivers.geojson").write_text(rv.to_json(drop_id=True))

tr = gpd.read_parquet(INTERIM / "hazards" / "cyclone_tracks.parquet")
tr = tr[["name", "season", "wind_kt", "category", "geometry"]].cx[84.5:96.5, 17.5:28.5]
tr = tr[tr.wind_kt >= 34].copy()
tr["geometry"] = tr.geometry.set_precision(0.01)
tr["wind_kt"] = tr.wind_kt.round(0)
(WEB_DATA / "cyclones.geojson").write_text(tr.to_json(drop_id=True))

shutil.copy(PROCESSED / "advisors.json", WEB_DATA / "advisors.json")
dump("meta.json", {"nightlights": json.loads((INTERIM / "nightlights" / "meta.json").read_text())})

# ---------------- sources (parsed from docs/DATA_LOG.md) + Civ mapping text for the "?" panel
rows = []
for line in (ROOT / "docs" / "DATA_LOG.md").read_text().splitlines():
    if not line.startswith("| ") or line.startswith("| Name") or line.startswith("|---"):
        continue
    cells = [x.strip() for x in line.strip().strip("|").split("|")]
    if len(cells) >= 9:
        name, pub, url, lic, date, size, level, status = cells[:8]
        rows.append({"name": name, "publisher": pub, "url": url, "license": lic, "status": status,
                     "level": level, "notes": re.sub(r"\*\*", "", "|".join(cells[8:]))})
dump("sources.json", rows)
shutil.copy(ROOT / "docs" / "CIV_MAPPING.md", WEB_DATA / "civ_mapping.md")

for f in sorted(WEB_DATA.iterdir()):
    print(f"{f.name}: {f.stat().st_size / 1e3:.0f} kB")
print("sources:", len(rows))
