"""08 — Hex population: WorldPop 2022 distribution, scaled to BBS Census 2022 district totals.

1. WorldPop R2025A 2022 constrained 100 m (people per pixel; CC BY 4.0) gives *where* people live.
2. Each pixel is multiplied by its district's factor = census total / WorldPop sum, so that hex
   populations add up exactly to the official BBS Census 2022 district totals (dasymetric scaling).
3. Hex population = sum of scaled pixels inside the hex.

Output: data/interim/population/hex_pop.parquet (pop, pop_density_km2),
        data/interim/population/district_scaling.parquet (diagnostics)
"""
import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from rasterio.features import rasterize
from rasterstats import zonal_stats

from common import INTERIM, RAW, download

URL = ("https://data.worldpop.org/GIS/Population/Global_2015_2030/R2025A/2022/BGD/v1/100m/"
       "constrained/bgd_pop_2022_CN_100m_R2025A_v1.tif")
tif = download(URL, RAW / "worldpop" / "bgd_pop_2022_CN_100m_R2025A_v1.tif")

census = pd.read_parquet(INTERIM / "census" / "district_census.parquet")[["adm2_pcode", "pop_total"]]
adm2 = gpd.read_parquet(INTERIM / "boundaries" / "adm2.parquet")[["adm2_pcode", "adm2_name", "geometry"]]
adm2 = adm2.merge(census, on="adm2_pcode", how="left")
assert adm2.pop_total.notna().all(), "district without census population"

with rasterio.open(tif) as src:
    pop = src.read(1).astype("float64")
    tr = src.transform
    nod = src.nodata
pop[(pop == nod) | ~np.isfinite(pop) | (pop < 0)] = 0.0
print("WorldPop 2022 total:", round(pop.sum()))

adm2 = adm2.reset_index(drop=True)
ids = rasterize(((g, i + 1) for i, g in enumerate(adm2.geometry)), out_shape=pop.shape,
                transform=tr, fill=0, dtype="int32", all_touched=False)
wp_sum = np.bincount(ids.ravel(), weights=pop.ravel(), minlength=len(adm2) + 1)
outside = wp_sum[0]
adm2["wp_sum"] = wp_sum[1:]
adm2["factor"] = adm2.pop_total / adm2.wp_sum
print(f"WorldPop outside district polygons: {outside:,.0f} ({outside / pop.sum():.2%}) — dropped")
factor_px = np.concatenate([[0.0], adm2.factor.values])[ids]
scaled = pop * factor_px
print("scaled total:", round(scaled.sum()), " census total:", int(adm2.pop_total.sum()))

hexes = gpd.read_parquet(INTERIM / "grid" / "hexes.parquet")
hexes = hexes[hexes.in_bgd].reset_index(drop=True)
zs = zonal_stats(list(hexes.geometry), scaled, affine=tr, stats=["sum"], nodata=-1, all_touched=False)
df = pd.DataFrame({"h3": hexes.h3, "pop": [r["sum"] or 0.0 for r in zs]})
df["pop_density_km2"] = df["pop"] / (hexes.area_km2 * hexes.land_frac.clip(lower=0.05)).values
out = INTERIM / "population"
out.mkdir(parents=True, exist_ok=True)
df.to_parquet(out / "hex_pop.parquet")
adm2.drop(columns="geometry").to_parquet(out / "district_scaling.parquet")
print("hex total:", round(df["pop"].sum()), f"({df['pop'].sum() / adm2.pop_total.sum() - 1:+.2%} vs census)")
print("factor range:", adm2.factor.min().round(3), "-", adm2.factor.max().round(3))
print(adm2.sort_values("factor")[["adm2_name", "factor"]].iloc[[0, 1, -2, -1]].to_string())
