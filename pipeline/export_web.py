"""Export processed tables to compact files the static site loads (web/data/).

hexes.json   columnar arrays keyed by column name; geometry is rebuilt in the browser from h3.
rivers.geojson, districts.geojson  simplified lines/polygons.
"""
import json

import geopandas as gpd
import numpy as np
import pandas as pd

from common import INTERIM, PROCESSED, WEB_DATA

WEB_DATA.mkdir(parents=True, exist_ok=True)

h = pd.read_parquet(PROCESSED / "hexes.parquet")
cols = ["h3", "terrain", "feature", "land_frac", "adm2_name", "adm3_name", "water_perm_frac",
        "water_seasonal_frac", "elev_mean", "slope_mean", "lc_crop_frac", "lc_tree_frac",
        "lc_built_frac", "lc_mangrove_frac", "pop", "pop_density_km2", "adm2_pcode",
        "ntl_mean", "ntl_sum", "n_factory_garment", "n_factory_other", "n_industrial_area", "industrial_km2",
        "n_university", "n_college", "n_school", "n_hospital", "n_worship", "n_heritage", "n_museum",
        "power_mw", "km_road_national", "km_road_regional", "km_rail"]
cols = [c for c in cols if c in h.columns]
out = {}
for c in cols:
    s = h[c]
    if s.dtype.kind == "f":
        out[c] = [None if (v is None or np.isnan(v)) else round(float(v), 3) for v in s]
    else:
        out[c] = [None if pd.isna(v) else v for v in s]
(WEB_DATA / "hexes.json").write_text(json.dumps(out, separators=(",", ":")))

r = gpd.read_parquet(INTERIM / "rivers" / "rivers.parquet")[["dis_av_cms", "ord_flow", "geometry"]]
r["geometry"] = r.geometry.set_precision(0.0005)
(WEB_DATA / "rivers.geojson").write_text(r.to_json(drop_id=True))

d = gpd.read_parquet(INTERIM / "boundaries" / "adm2.parquet")[["adm2_pcode", "geometry"]]
d["geometry"] = d.to_crs(32646).geometry.simplify(400).to_crs(4326).set_precision(0.0005)
dist = pd.read_parquet(PROCESSED / "districts.parquet")
num = dist.select_dtypes("number").columns
dist[num] = dist[num].round(3)
d = d.merge(dist, on="adm2_pcode", how="left")
(WEB_DATA / "districts.geojson").write_text(d.to_json(drop_id=True))

c = pd.read_parquet(PROCESSED / "cities.parquet")
c[["lat", "lng"]] = c[["lat", "lng"]].round(5)
(WEB_DATA / "cities.json").write_text(c.to_json(orient="records"))

pts = pd.read_parquet(INTERIM / "infra" / "points_for_web.parquet")
pts[["lon", "lat"]] = pts[["lon", "lat"]].round(5)
pts = pts.drop(columns=[c for c in ("extra", "area_m2") if c in pts.columns])
(WEB_DATA / "points.json").write_text(pts.to_json(orient="records"))

ln = gpd.read_parquet(INTERIM / "osm" / "lines.parquet")
keep = ((ln.category == "road") & ln.subtype.isin(["motorway", "trunk"])) | \
       ((ln.category == "rail") & ln.subtype.isin(["main", "branch", ""])) | (ln.category == "ferry")
ln = ln[keep][["category", "subtype", "geometry"]].copy()
ln["geometry"] = ln.to_crs(32646).geometry.simplify(150).to_crs(4326).set_precision(0.0005)
ln = ln[~ln.geometry.is_empty]
ln = ln.dissolve(by=["category", "subtype"]).reset_index()
(WEB_DATA / "transport.geojson").write_text(ln.to_json(drop_id=True))

import json as _j
(WEB_DATA / "meta.json").write_text(_j.dumps({"nightlights": _j.loads((INTERIM / "nightlights" / "meta.json").read_text())}))

for f in sorted(WEB_DATA.iterdir()):
    print(f"{f.name}: {f.stat().st_size/1e3:.0f} kB")
