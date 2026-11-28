"""05 — Elevation and slope per hex from Copernicus DEM GLO-90 (COG tiles on AWS Open Data).

GLO-90 is the 3-arcsecond (~90 m) version of Copernicus GLO-30; at H3 res 6 (~36 km²) each hex
still gets ~4,500 samples. © DLR e.V. 2010-2014 and © Airbus Defence and Space GmbH 2014-2018,
provided under COPERNICUS by the European Union and ESA; free licence.
Missing tiles (all-ocean) return 404 and are skipped.

Output: data/interim/dem/hex_dem.parquet  (elev_mean, elev_max, elev_p10, slope_mean, slope_p90)
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
import requests
from rasterio.merge import merge
from rasterstats import zonal_stats

from common import INTERIM, RAW, download

BASE = "https://copernicus-dem-90m.s3.amazonaws.com"
raw = RAW / "copdem90"
paths = []
for lat in range(20, 27):
    for lon in range(88, 93):
        name = f"Copernicus_DSM_COG_30_N{lat:02d}_00_E{lon:03d}_00_DEM"
        try:
            paths.append(download(f"{BASE}/{name}/{name}.tif", raw / f"{name}.tif"))
        except requests.HTTPError as e:
            print(f"[skip] {name}: {e.response.status_code}")

hexes = gpd.read_parquet(INTERIM / "grid" / "hexes.parquet")
hexes = hexes[hexes.in_bgd].reset_index(drop=True)
minx, miny, maxx, maxy = hexes.total_bounds
srcs = [rasterio.open(p) for p in paths]
dem, tr = merge(srcs, bounds=(minx - 0.01, miny - 0.01, maxx + 0.01, maxy + 0.01))
dem = dem[0].astype("float32")
nod = srcs[0].nodata
if nod is not None:
    dem[dem == nod] = np.nan
print("mosaic", dem.shape, "elev range", np.nanmin(dem), np.nanmax(dem))

# slope in degrees; pixel size in metres varies with latitude
res_x, res_y = tr.a, -tr.e
lats = tr.f + (np.arange(dem.shape[0]) + 0.5) * tr.e
dx = res_x * 111320.0 * np.cos(np.radians(lats))[:, None]
dy = res_y * 110574.0
gy, gx = np.gradient(dem)
slope = np.degrees(np.arctan(np.hypot(gx / dx, gy / dy))).astype("float32")

geoms = list(hexes.geometry)
e = zonal_stats(geoms, dem, affine=tr, nodata=np.nan, stats=["mean", "max", "percentile_10"])
s = zonal_stats(geoms, slope, affine=tr, nodata=np.nan, stats=["mean", "percentile_90"])
df = pd.DataFrame({
    "h3": hexes.h3,
    "elev_mean": [r["mean"] for r in e],
    "elev_max": [r["max"] for r in e],
    "elev_p10": [r["percentile_10"] for r in e],
    "slope_mean": [r["mean"] for r in s],
    "slope_p90": [r["percentile_90"] for r in s],
})
out = INTERIM / "dem"
out.mkdir(parents=True, exist_ok=True)
df.to_parquet(out / "hex_dem.parquet")
print(df.describe().round(1))
for t in (40, 60, 100):
    print(f"hexes elev_mean>={t}m:", int((df.elev_mean >= t).sum()))
for t in (3, 5, 8):
    print(f"hexes slope_mean>={t}deg:", int((df.slope_mean >= t).sum()))
