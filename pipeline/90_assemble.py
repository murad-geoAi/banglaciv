"""90 — Assemble the processed hex table from all interim per-source outputs.

Joins every interim hex-level table on `h3` and applies the terrain rules from docs/CIV_MAPPING.md.
Output: data/processed/hexes.parquet
"""
import geopandas as gpd
import h3
import numpy as np
import pandas as pd

from common import INTERIM, PROCESSED

# ---- thresholds: keep in sync with docs/CIV_MAPPING.md ----
COAST_LAND_FRAC = 0.35     # Bangladesh hex with less land than this reads as coast
RIVER_PERM = 0.35          # permanent water share -> River/Lake
MANGROVE = 0.30            # WorldCover mangrove share -> Mangrove
HILL_SLOPE = 3.0           # mean slope (deg) -> Hills
CHAR_SEAS_BARE = 0.25      # (seasonal water + bare) share next to a major river -> Char
MAJOR_RIVER_DIS = 2000.0   # m3/s mean discharge (HydroRIVERS) = major river
CHAR_BARE_MIN = 0.01       # chars have exposed sand; haors next to the Meghna do not
MARSH_SEAS = 0.35          # seasonal water share -> Marsh
MARSH_WETLAND = 0.15       # WorldCover herbaceous wetland share -> Marsh
FOREST_TREE = 0.70         # tree share on flat land -> Forest
PLAINS_ELEV_P10 = 30.0     # 10th-percentile elevation (m) on flat land -> Plains
FLOODPLAIN_SEAS = 0.20     # feature: seasonal water share
FOREST_HILL_TREE = 0.50    # feature: forested hills

g = gpd.read_parquet(INTERIM / "grid" / "hexes.parquet")
df = pd.DataFrame(g.drop(columns="geometry"))
for path in ["rivers/hex_river.parquet", "water/hex_water.parquet", "dem/hex_dem.parquet",
             "landcover/hex_landcover.parquet", "population/hex_pop.parquet",
             "nightlights/hex_ntl.parquet", "infra/hex_infra.parquet", "hazards/hex_cyclone.parquet",
             "hazards/hex_flood.parquet", "hazards/hex_quakes.parquet"]:
    t = pd.read_parquet(INTERIM / path)
    df = df.merge(t.drop(columns=[c for c in ("n_px",) if c in t.columns]), on="h3", how="left")

f = lambda c: df[c].fillna(0).values  # noqa: E731
inb = df.in_bgd.values
neighbors = {c: h3.grid_ring(c, 1) for c in df.h3}

terrain = np.full(len(df), "grassland", dtype=object)
terrain[(df.outside == "foreign").values] = "foreign"
sea = (df.outside == "sea").values
terrain[sea] = "ocean"
bgd = set(df.h3[inb])
coast = np.array([s and any(n in bgd for n in neighbors[c]) for c, s in zip(df.h3, sea)])
terrain[coast | (inb & (f("land_frac") < COAST_LAND_FRAC))] = "coast"

land = terrain == "grassland"
river = land & (f("water_perm_frac") >= RIVER_PERM)
terrain[river] = "river"
major = f("river_dis_max") >= MAJOR_RIVER_DIS
major_set = set(df.h3[major])
near_major = major | np.array([any(n in major_set for n in neighbors[c]) for c in df.h3])

def assign(name, mask):
    m = (terrain == "grassland") & mask
    terrain[m] = name

assign("mangrove", f("lc_mangrove_frac") >= MANGROVE)
assign("hills", f("slope_mean") >= HILL_SLOPE)
assign("char", near_major & (f("lc_bare_frac") >= CHAR_BARE_MIN) & (f("water_seasonal_frac") + f("lc_bare_frac") >= CHAR_SEAS_BARE))
assign("marsh", (f("water_seasonal_frac") >= MARSH_SEAS) | (f("lc_wetland_frac") >= MARSH_WETLAND))
assign("forest", f("lc_tree_frac") >= FOREST_TREE)
assign("plains", f("elev_p10") >= PLAINS_ELEV_P10)
df["terrain"] = terrain

# features (overlays)
feat = np.full(len(df), "", dtype=object)
feat[np.isin(terrain, ["grassland", "plains"]) & (f("water_seasonal_frac") >= FLOODPLAIN_SEAS)] = "floodplain"
feat[(terrain == "hills") & (f("lc_tree_frac") >= FOREST_HILL_TREE)] = "forest"
feat[(terrain == "river") & near_major & (f("water_seasonal_frac") + f("lc_bare_frac") >= CHAR_SEAS_BARE)] = "sandbar"
df["feature"] = feat

df.to_parquet(PROCESSED / "hexes.parquet")

# ---- district table: census indicators + hex-derived aggregates ----
census = pd.read_parquet(INTERIM / "census" / "district_census.parquet")
adm2 = gpd.read_parquet(INTERIM / "boundaries" / "adm2.parquet")
area = adm2.to_crs("EPSG:32646").area / 1e6
dist = pd.DataFrame({"adm2_pcode": adm2.adm2_pcode, "adm2_name": adm2.adm2_name,
                     "adm1_name": adm2.adm1_name, "area_km2": area.round(1)})
dist = dist.merge(census, on="adm2_pcode", how="left")
dist["pop_density_km2"] = dist.pop_total / dist.area_km2
hx = df[df.in_bgd]
agg = hx.groupby("adm2_pcode").agg(hexes=("h3", "size"), elev_mean=("elev_mean", "mean"),
                                    crop_frac=("lc_crop_frac", "mean"), tree_frac=("lc_tree_frac", "mean"),
                                    water_seasonal_frac=("water_seasonal_frac", "mean"),
                                    ntl_sum=("ntl_sum", "sum"), power_mw=("power_mw", "sum"),
                                    industrial_km2=("industrial_km2", "sum"),
                                    km_road_national=("km_road_national", "sum"), km_rail=("km_rail", "sum"),
                                    flood100_frac=("flood100_frac", "mean"), cyclone_count=("cyclone_count", "mean"),
                                    cyclone_count_max=("cyclone_count", "max"), quakes_100km=("quakes_100km", "mean"),
                                    **{c: (c, "sum") for c in hx.columns if c.startswith("n_")}).reset_index()
dist = dist.merge(agg, on="adm2_pcode", how="left")
dist.to_parquet(PROCESSED / "districts.parquet")
print("districts:", len(dist), " hex pop total:", round(hx["pop"].sum()))
print("terrain:", df.terrain.value_counts().to_dict())
print("feature:", df.feature[df.feature != ""].value_counts().to_dict())
for t in ["marsh", "char", "forest", "plains", "hills", "mangrove"]:
    print(f"  {t}: top districts", df[df.terrain == t].adm2_name.value_counts().head(6).to_dict())
