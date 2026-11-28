"""90 — Assemble the processed hex table from all interim per-source outputs.

Joins every interim hex-level table on `h3` and applies the terrain rules from docs/CIV_MAPPING.md.
Output: data/processed/hexes.parquet
"""
import geopandas as gpd
import numpy as np
import pandas as pd

from common import INTERIM, PROCESSED

# thresholds — keep in sync with docs/CIV_MAPPING.md
RIVER_PERM_FRAC = 0.35

g = gpd.read_parquet(INTERIM / "grid" / "hexes.parquet")
df = pd.DataFrame(g.drop(columns="geometry"))

w = pd.read_parquet(INTERIM / "water" / "hex_water.parquet").drop(columns="n_px")
df = df.merge(w, on="h3", how="left")

terrain = np.full(len(df), "plains", dtype=object)
terrain[(df.outside == "foreign").values] = "foreign"
sea = (df.outside == "sea").values
terrain[sea] = "ocean"
# coast = sea hex that touches a Bangladesh hex
import h3
bgd = set(df.h3[df.in_bgd])
coast = np.array([s and any(n in bgd for n in h3.grid_ring(c, 1)) for c, s in zip(df.h3, sea)])
terrain[coast] = "coast"
# mostly-sea hexes inside the COD boundary also read as coast
terrain[(df.in_bgd & (df.land_frac < 0.35)).values] = "coast"
river = (df.in_bgd & (df.water_perm_frac >= RIVER_PERM_FRAC)).values
terrain[river & (terrain == "plains")] = "river"
df["terrain"] = terrain

df.to_parquet(PROCESSED / "hexes.parquet")
print(df.terrain.value_counts().to_dict())
