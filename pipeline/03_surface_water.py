"""03 — JRC Global Surface Water v1.4 (1984–2021), seasonality layer, per hex.

Seasonality = number of months a 30 m pixel was water in 2021 (0 = never, 12 = permanent).
Per hex we compute the share of valid pixels that are:
  water_perm_frac     seasonality == 12
  water_seasonal_frac 1..11 months
Source: Pekel et al. 2016, Nature; EC JRC / Google. License: free to use with attribution
(https://global-surface-water.appspot.com/download).

Output: data/interim/water/hex_water.parquet
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.mask import mask
from rasterio.merge import merge

from common import INTERIM, RAW, download

BASE = "https://storage.googleapis.com/global-surface-water/downloads2021/seasonality/"
TILES = ["seasonality_80E_30Nv1_4_2021.tif", "seasonality_90E_30Nv1_4_2021.tif"]
raw = RAW / "jrc_gsw"
paths = [download(BASE + t, raw / t) for t in TILES]

hexes = gpd.read_parquet(INTERIM / "grid" / "hexes.parquet")
hexes = hexes[hexes.in_bgd].reset_index(drop=True)
minx, miny, maxx, maxy = hexes.total_bounds

# mosaic just the Bangladesh window (~30 m, uint8) into memory
srcs = [rasterio.open(p) for p in paths]
arr, transform = merge(srcs, bounds=(minx, miny, maxx, maxy))
arr = arr[0]
profile = srcs[0].profile | {"height": arr.shape[0], "width": arr.shape[1], "transform": transform}
nodata = srcs[0].nodata
print("mosaic", arr.shape, "nodata", nodata, "values", np.unique(arr)[:20])

rows = []
with rasterio.MemoryFile() as mf:
    with mf.open(**profile) as ds:
        ds.write(arr, 1)
        for h, geom in zip(hexes.h3, hexes.geometry):
            a, _ = mask(ds, [geom], crop=True, filled=False)
            a = a[0]
            v = a.compressed()
            v = v[v <= 12] if nodata is None else v[(v != nodata) & (v <= 12)]
            n = v.size
            if n == 0:
                rows.append((h, np.nan, np.nan, 0)); continue
            rows.append((h, float((v == 12).mean()), float(((v >= 1) & (v <= 11)).mean()), n))

df = pd.DataFrame(rows, columns=["h3", "water_perm_frac", "water_seasonal_frac", "n_px"])
out = INTERIM / "water"
out.mkdir(parents=True, exist_ok=True)
df.to_parquet(out / "hex_water.parquet")
print(df.describe().round(3))
print("hexes with perm water >= 50%:", int((df.water_perm_frac >= 0.5).sum()))
