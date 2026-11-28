"""11 — Night-time lights (VIIRS) per hex: the "Gold" proxy.

Preferred: EOG VIIRS Nighttime Lights annual v2.x "average_masked" GeoTIFF (Elvidge et al. 2021,
CC BY 4.0). It needs a free EOG login, so it must be downloaded by hand into data/raw/viirs/
(any file matching *average_masked*.tif or *.tif.gz). If present, it is used automatically.

Fallback (used when no EOG file is present): WorldPop covariate "bgd_viirs_100m_2016.tif" —
VIIRS 2016 annual radiance resampled to 100 m by WorldPop (CC BY 4.0), no login needed.

Output: data/interim/nightlights/hex_ntl.parquet (ntl_sum, ntl_mean) + meta json
"""
import gzip
import json
import shutil

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.windows import from_bounds
from rasterstats import zonal_stats

from common import INTERIM, RAW, download

raw = RAW / "viirs"
eog = sorted([p for p in raw.glob("*average_masked*") if p.suffix in (".tif", ".gz")])
if eog:
    src_path = eog[-1]
    if src_path.suffix == ".gz":
        tif = src_path.with_suffix("")
        if not tif.exists():
            with gzip.open(src_path, "rb") as f, open(tif, "wb") as g:
                shutil.copyfileobj(f, g)
        src_path = tif
    meta = {"source": "EOG VIIRS VNL annual average_masked", "file": src_path.name}
else:
    src_path = download("https://data.worldpop.org/GIS/Covariates/Global_2000_2020/BGD/VIIRS/bgd_viirs_100m_2016.tif",
                        raw / "bgd_viirs_100m_2016.tif")
    meta = {"source": "WorldPop covariate: VIIRS 2016 annual radiance, 100 m", "file": src_path.name, "year": 2016}
print("using", meta)

hexes = gpd.read_parquet(INTERIM / "grid" / "hexes.parquet")
hexes = hexes[hexes.in_bgd].reset_index(drop=True)
minx, miny, maxx, maxy = hexes.total_bounds
with rasterio.open(src_path) as src:
    win = from_bounds(minx - 0.05, miny - 0.05, maxx + 0.05, maxy + 0.05, src.transform).round_offsets().round_lengths()
    arr = src.read(1, window=win, boundless=True, fill_value=0).astype("float32")
    tr = src.window_transform(win)
    nod = src.nodata
if nod is not None:
    arr[arr == nod] = np.nan
arr[arr < 0] = 0  # negative radiance = noise
px_area_km2 = abs(tr.a * tr.e) * (111.32 ** 2) * np.cos(np.radians((miny + maxy) / 2))
zs = zonal_stats(list(hexes.geometry), arr, affine=tr, stats=["sum", "mean", "max"], nodata=np.nan)
df = pd.DataFrame({"h3": hexes.h3,
                   "ntl_mean": [z["mean"] for z in zs],
                   "ntl_max": [z["max"] for z in zs]})
# radiance "sum" scaled to km² so it is independent of pixel size (nW/cm²/sr × km²)
df["ntl_sum"] = [z["sum"] * px_area_km2 if z["sum"] is not None else np.nan for z in zs]
out = INTERIM / "nightlights"
out.mkdir(parents=True, exist_ok=True)
df.to_parquet(out / "hex_ntl.parquet")
(out / "meta.json").write_text(json.dumps(meta))
print(df.describe().round(2).to_string())
top = df.merge(hexes[["h3", "adm2_name", "adm3_name"]]).sort_values("ntl_sum", ascending=False).head(8)
print(top[["adm3_name", "adm2_name", "ntl_sum", "ntl_mean"]].to_string())
