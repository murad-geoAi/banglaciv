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
h = h.merge(pd.read_parquet(PROCESSED / "hex_civ.parquet"), on="h3", how="left")
cols = ["h3", "terrain", "feature", "land_frac", "adm2_name", "adm3_name", "water_perm_frac",
        "water_seasonal_frac", "elev_mean", "slope_mean", "lc_crop_frac", "lc_tree_frac",
        "lc_built_frac", "lc_mangrove_frac", "pop", "pop_density_km2", "adm2_pcode",
        "ntl_mean", "ntl_sum", "n_factory_garment", "n_factory_other", "n_industrial_area", "industrial_km2",
        "n_university", "n_college", "n_school", "n_hospital", "n_worship", "n_heritage", "n_museum",
        "power_mw", "km_road_national", "km_road_regional", "km_rail",
        "flood100_frac", "flood100_depth_mean", "cyclone_count", "cyclone_max_wind_kt", "quakes_100km",
        "food", "production", "gold", "science", "culture", "faith", "resource", "resource_source"]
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
c = c.round(3)
w = pd.read_parquet(PROCESSED / "wonders.parquet")
w[["lon", "lat"]] = w[["lon", "lat"]].round(5)
(WEB_DATA / "wonders.json").write_text(w.to_json(orient="records"))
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

tr = gpd.read_parquet(INTERIM / "hazards" / "cyclone_tracks.parquet")
tr = tr[tr.season >= 1960][["SID", "name", "season", "wind_kt", "category", "geometry"]]
bb = h_bounds = (84.5, 17.5, 96.5, 28.5)
tr = tr.cx[bb[0]:bb[2], bb[1]:bb[3]]
tr["geometry"] = tr.geometry.set_precision(0.01)
tr["wind_kt"] = tr.wind_kt.round(0)
(WEB_DATA / "cyclones.geojson").write_text(tr.to_json(drop_id=True))
st = pd.read_parquet(INTERIM / "hazards" / "cyclone_storms.parquet")
st = st[["SID", "name", "season", "max_wind_near_bd_kt", "category_near_bd", "landfall_time", "landfall_lon", "landfall_lat"]]
st["landfall_time"] = st.landfall_time.astype(str).replace("NaT", None)
(WEB_DATA / "storms.json").write_text(st.round(3).to_json(orient="records"))
qk = gpd.read_parquet(INTERIM / "hazards" / "quakes.parquet")
qk = qk[qk.mag >= 5.0][["time", "mag", "depth", "place", "latitude", "longitude"]].round(3)
qk["time"] = qk.time.str[:10]
(WEB_DATA / "quakes.json").write_text(qk.to_json(orient="records"))

import json as _j
(WEB_DATA / "meta.json").write_text(_j.dumps({"nightlights": _j.loads((INTERIM / "nightlights" / "meta.json").read_text())}))

for f in sorted(WEB_DATA.iterdir()):
    print(f"{f.name}: {f.stat().st_size/1e3:.0f} kB")
