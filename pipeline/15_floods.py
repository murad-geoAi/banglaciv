"""15 — River flood hazard: Copernicus EMS / GloFAS global flood hazard maps v2.1, 100-year RP.

Modelled inundation depth (m) for a 1-in-100-year river flood, ~90 m (LISFLOOD-FP).
© European Union, 1995-2026; reuse permitted with attribution (Commission Decision 2011/833/EU).
https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/CEMS-GLOFAS/flood_hazard/
Permanent water bodies are excluded from the maps by the producer.

Per hex: flood100_frac = share of valid land pixels with depth > 0;
         flood100_depth_mean = mean depth over flooded pixels.
Output: data/interim/hazards/hex_flood.parquet
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.merge import merge
from rasterstats import zonal_stats

from common import INTERIM, RAW, download

BASE = "https://jeodpp.jrc.ec.europa.eu/ftp/jrc-opendata/CEMS-GLOFAS/flood_hazard/RP100/"
TILES = ["ID192_N30_E80_RP100_depth.tif", "ID200_N30_E90_RP100_depth.tif"]
paths = [download(BASE + t, RAW / "jrc_flood" / t) for t in TILES]

hexes = gpd.read_parquet(INTERIM / "grid" / "hexes.parquet")
hexes = hexes[hexes.in_bgd].reset_index(drop=True)
minx, miny, maxx, maxy = hexes.total_bounds
srcs = [rasterio.open(p) for p in paths]
nod = srcs[0].nodata
arr, tr = merge(srcs, bounds=(minx - 0.01, miny - 0.01, maxx + 0.01, maxy + 0.01))
arr = arr[0].astype("float32")
if nod is not None:
    arr[arr == nod] = np.nan
print("mosaic", arr.shape, "nodata", nod, "max depth", np.nanmax(arr))
# The maps encode "no flooding" as nodata; we need a land mask to count non-flooded pixels.
# Use the hex polygon itself: pixels with NaN inside a land hex = not flooded.
flooded = np.where(np.isfinite(arr) & (arr > 0), 1.0, 0.0).astype("float32")
depth = np.where(np.isfinite(arr) & (arr > 0), arr, np.nan).astype("float32")
geoms = list(hexes.geometry)
zf = zonal_stats(geoms, flooded, affine=tr, stats=["mean"], nodata=-1)
zd = zonal_stats(geoms, depth, affine=tr, stats=["mean"], nodata=np.nan)
df = pd.DataFrame({"h3": hexes.h3,
                   "flood100_frac_raw": [z["mean"] for z in zf],
                   "flood100_depth_mean": [z["mean"] for z in zd]})
# share of the hex's *land* that floods (hex polygons can include sea at the coast)
df["flood100_frac"] = (df.flood100_frac_raw / hexes.land_frac.clip(lower=0.05)).clip(upper=1.0)
df = df.drop(columns="flood100_frac_raw")
out = INTERIM / "hazards"
out.mkdir(parents=True, exist_ok=True)
df.to_parquet(out / "hex_flood.parquet")
print(df.describe().round(3).to_string())
top = df.merge(hexes[["h3", "adm2_name"]]).groupby("adm2_name").flood100_frac.mean().sort_values()
print("most flood-prone districts:", top.tail(8).round(2).to_dict())
print("least:", top.head(5).round(2).to_dict())
