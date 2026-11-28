"""06 — ESA WorldCover 2021 v200 (10 m) land-cover class shares per hex.

© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by
ESA WorldCover consortium. License: CC BY 4.0. https://esa-worldcover.org

To fit in memory the 10 m tiles are mosaicked onto a 0.00025° (~27 m) grid with nearest-neighbour
sampling — an unbiased sample of the 10 m pixels, ~50k samples per hex.

Output: data/interim/landcover/hex_landcover.parquet  (lc_<class>_frac columns)
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.mask import mask
from rasterio.merge import merge

from common import INTERIM, RAW, download

BASE = "https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/"
TILES = ["N18E090", "N21E087", "N21E090", "N24E087", "N24E090"]
CLASSES = {10: "tree", 20: "shrub", 30: "grass", 40: "crop", 50: "built", 60: "bare",
           70: "snow", 80: "water", 90: "wetland", 95: "mangrove", 100: "moss"}
raw = RAW / "worldcover"
paths = [download(f"{BASE}ESA_WorldCover_10m_2021_v200_{t}_Map.tif",
                  raw / f"ESA_WorldCover_10m_2021_v200_{t}_Map.tif") for t in TILES]

hexes = gpd.read_parquet(INTERIM / "grid" / "hexes.parquet")
hexes = hexes[hexes.in_bgd].reset_index(drop=True)
minx, miny, maxx, maxy = hexes.total_bounds
srcs = [rasterio.open(p) for p in paths]
arr, tr = merge(srcs, bounds=(minx, miny, maxx, maxy), res=0.00025, nodata=0)
arr = arr[0]
print("mosaic", arr.shape, "classes", np.unique(arr))

profile = {"driver": "GTiff", "dtype": "uint8", "count": 1, "height": arr.shape[0],
           "width": arr.shape[1], "transform": tr, "crs": srcs[0].crs, "nodata": 0}
keys = sorted(CLASSES)
lut = np.zeros(256, dtype=np.int64)
for i, k in enumerate(keys):
    lut[k] = i
rows = []
with rasterio.MemoryFile() as mf:
    with mf.open(**profile) as ds:
        ds.write(arr, 1)
        for h, geom in zip(hexes.h3, hexes.geometry):
            a, _ = mask(ds, [geom], crop=True, filled=False)
            v = a[0].compressed()
            v = v[v > 0]
            if v.size == 0:
                rows.append([h] + [np.nan] * len(keys)); continue
            counts = np.bincount(lut[v], minlength=len(keys))
            rows.append([h] + list(counts / v.size))

df = pd.DataFrame(rows, columns=["h3"] + [f"lc_{CLASSES[k]}_frac" for k in keys])
df = df.drop(columns=["lc_snow_frac", "lc_moss_frac"])
out = INTERIM / "landcover"
out.mkdir(parents=True, exist_ok=True)
df.to_parquet(out / "hex_landcover.parquet")
print(df.drop(columns="h3").mean().round(3).to_dict())
print("hexes mangrove>=30%:", int((df.lc_mangrove_frac >= 0.3).sum()))
print("hexes wetland>=20%:", int((df.lc_wetland_frac >= 0.2).sum()))
print("hexes tree>=50%:", int((df.lc_tree_frac >= 0.5).sum()))
