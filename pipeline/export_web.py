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
        "lc_built_frac", "lc_mangrove_frac"]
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

d = gpd.read_parquet(INTERIM / "boundaries" / "adm2.parquet")[["adm2_pcode", "adm2_name", "adm1_name", "geometry"]]
d["geometry"] = d.to_crs(32646).geometry.simplify(400).to_crs(4326).set_precision(0.0005)
(WEB_DATA / "districts.geojson").write_text(d.to_json(drop_id=True))

for f in sorted(WEB_DATA.iterdir()):
    print(f"{f.name}: {f.stat().st_size/1e3:.0f} kB")
