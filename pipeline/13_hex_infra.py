"""13 — Aggregate infrastructure to hexes: point counts per category, power MW, road/rail km.

Point data -> count (or sum of capacity) per hex, using the hex that contains the point.
Line data  -> length (km) of each class inside each hex (exact line/hex intersection in UTM).

Output: data/interim/infra/hex_infra.parquet
        data/interim/infra/points_for_web.parquet (named points shown on the map)
"""
import geopandas as gpd
import h3
import numpy as np
import pandas as pd

from common import H3_RES, INTERIM, UTM

hexes = gpd.read_parquet(INTERIM / "grid" / "hexes.parquet")
bgd = hexes[hexes.in_bgd][["h3", "geometry"]].reset_index(drop=True)
valid = set(bgd.h3)

pois = pd.read_parquet(INTERIM / "osm" / "pois.parquet")
pois["h3"] = [h3.latlng_to_cell(la, lo, H3_RES) for la, lo in zip(pois.lat, pois.lon)]
pois = pois[pois.h3.isin(valid)]
# fold rare / mis-tagged religions into "other" (data only, no commentary)
rel = pois.subtype.where(pois.category == "worship")
pois.loc[pois.category == "worship", "subtype"] = rel.where(rel.isin(["muslim", "hindu", "christian", "buddhist"]), "other")

counts = pois.pivot_table(index="h3", columns="category", values="osm_id", aggfunc="count", fill_value=0)
counts.columns = [f"n_{c}" for c in counts.columns]
wr = pois[pois.category == "worship"].pivot_table(index="h3", columns="subtype", values="osm_id", aggfunc="count", fill_value=0)
wr.columns = [f"n_worship_{c}" for c in wr.columns]
ind_area = pois[pois.category.isin(["industrial_area", "factory_garment", "factory_other"])].groupby("h3").area_m2.sum() / 1e6
ind_area.name = "industrial_km2"

plants = gpd.read_parquet(INTERIM / "infra" / "power_plants.parquet")
plants["h3"] = [h3.latlng_to_cell(la, lo, H3_RES) for la, lo in zip(plants.lat, plants.lon)]
pw = plants.groupby("h3").agg(power_mw=("capacity_mw", "sum"), n_power_plants=("name", "size"))
airports = gpd.read_parquet(INTERIM / "infra" / "airports.parquet")
airports["h3"] = [h3.latlng_to_cell(la, lo, H3_RES) for la, lo in zip(airports.lat, airports.lon)]
ap = airports.groupby("h3").size().rename("n_airports")

lines = gpd.read_parquet(INTERIM / "osm" / "lines.parquet")
lines["cls"] = np.where(lines.category == "road",
                        np.where(lines.subtype.isin(["motorway", "trunk"]), "road_national", "road_regional"),
                        lines.category)
ov = gpd.overlay(lines[["cls", "geometry"]].to_crs(UTM), bgd.to_crs(UTM), how="intersection", keep_geom_type=True)
ov["km"] = ov.length / 1000
lk = ov.pivot_table(index="h3", columns="cls", values="km", aggfunc="sum", fill_value=0)
lk.columns = [f"km_{c}" for c in lk.columns]

df = bgd[["h3"]].set_index("h3").join([counts, wr, ind_area, pw, ap, lk]).reset_index()
fill0 = [c for c in df.columns if c.startswith(("n_", "km_"))] + ["industrial_km2"]
df[fill0] = df[fill0].fillna(0)
# power_mw: NaN where no plant; 0 MW where plants exist but none has a known capacity
df.to_parquet(INTERIM / "infra" / "hex_infra.parquet")
print(df.drop(columns="h3").sum().round(0).to_string())

# named points worth drawing on the map
show = pois[pois.category.isin(["university", "port", "museum", "heritage", "military", "tea", "gas", "mine"])
            & (pois.name != "")][["category", "subtype", "name", "lon", "lat", "area_m2", "extra"]]
pp = plants[["name", "capacity_mw", "fuel", "source", "lon", "lat"]].assign(category="power_plant")
aa = airports[["name", "iata", "international", "lon", "lat"]].assign(category="airport")
pts = pd.concat([show, pp, aa], ignore_index=True)
pts.to_parquet(INTERIM / "infra" / "points_for_web.parquet")
print("points for web:", pts.category.value_counts().to_dict())
