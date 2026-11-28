"""02 — H3 hex grid over Bangladesh.

- Land hexes: every res-6 cell intersecting the COD-AB adm0 polygon.
- Outer ring: cells within RING_K steps of a land hex. These become Ocean (Bay of Bengal) or
  Foreign land (India/Myanmar), decided with Natural Earth 10m land polygons (public domain).
- Each hex gets: land_frac (share inside Bangladesh), area_km2, and the adm1/adm2/adm3 of largest
  overlap.

Output: data/interim/grid/hexes.parquet (EPSG:4326 polygons), one row per hex.
"""
import zipfile

import geopandas as gpd
import h3
import numpy as np
import pandas as pd
from shapely.geometry import Polygon

from common import H3_RES, INTERIM, RAW, UTM, download

RING_K = 4
B = INTERIM / "boundaries"
adm0 = gpd.read_parquet(B / "adm0.parquet")
adm3 = gpd.read_parquet(B / "adm3.parquet")

# Natural Earth land (to split ring cells into sea vs neighbouring countries)
ne_zip = download("https://naciscdn.org/naturalearth/10m/physical/ne_10m_land.zip",
                  RAW / "natural_earth" / "ne_10m_land.zip")
ne_dir = RAW / "natural_earth" / "ne_10m_land"
if not ne_dir.exists():
    with zipfile.ZipFile(ne_zip) as z:
        z.extractall(ne_dir)


def cell_poly(c):
    return Polygon([(lng, lat) for lat, lng in h3.cell_to_boundary(c)])


# 1) candidate land cells: overlap containment
land_geom = adm0.geometry.union_all()
polys = list(land_geom.geoms) if land_geom.geom_type == "MultiPolygon" else [land_geom]
land_cells = set()
for p in polys:
    shape = h3.geo_to_h3shape(p.__geo_interface__)
    land_cells |= set(h3.h3shape_to_cells_experimental(shape, H3_RES, contain="overlap"))
print("land candidates:", len(land_cells))

ring = set()
for c in land_cells:
    ring |= set(h3.grid_disk(c, RING_K))
all_cells = sorted(ring)
g = gpd.GeoDataFrame({"h3": all_cells}, geometry=[cell_poly(c) for c in all_cells], crs=4326)
gu = g.to_crs(UTM)
g["area_km2"] = gu.area / 1e6

# 2) land fraction inside Bangladesh
land_u = gpd.GeoSeries([land_geom], crs=4326).to_crs(UTM).iloc[0]
inter = gu.geometry.intersection(land_u)
g["land_frac"] = (inter.area / gu.area).clip(0, 1).round(4)

# 3) admin of largest overlap (adm3 carries adm2/adm1 codes)
a3 = adm3[["adm3_pcode", "adm3_name", "adm2_pcode", "adm2_name", "adm1_pcode", "adm1_name", "geometry"]].to_crs(UTM)
ov = gpd.overlay(gu[["h3", "geometry"]], a3, how="intersection", keep_geom_type=True)
ov["a"] = ov.area
ov = ov.sort_values("a", ascending=False).drop_duplicates("h3")
g = g.merge(ov.drop(columns=["geometry", "a"]), on="h3", how="left")

# 4) outside cells: sea vs foreign land (Natural Earth land share)
bb = g.total_bounds
ne = gpd.read_file(next(ne_dir.glob("*.shp")), bbox=tuple(bb))
ne = gpd.clip(ne.set_geometry(ne.geometry.make_valid()), tuple(bb + np.array([-1, -1, 1, 1])))
ne_geom = ne.to_crs(UTM).geometry.make_valid().union_all()
ne_frac = (gu.geometry.intersection(ne_geom).area / gu.area).values
g["ne_land_frac"] = np.round(ne_frac, 4)
g["in_bgd"] = g["land_frac"] > 0
# outside hexes that are mostly land per Natural Earth = foreign; else sea
g["outside"] = np.where(g["in_bgd"], "", np.where(g["ne_land_frac"] >= 0.5, "foreign", "sea"))

c = g.geometry.centroid
g["lat"] = c.y.round(5)
g["lng"] = c.x.round(5)

out = INTERIM / "grid"
out.mkdir(parents=True, exist_ok=True)
g.to_parquet(out / "hexes.parquet")
print(g["outside"].replace("", "bgd").value_counts().to_dict())
print("BGD land area from hexes (km2):", round((g.area_km2 * g.land_frac).sum()))
print("adm0 area_sqkm field:", adm0.area_sqkm.iloc[0])
print("hexes w/o adm3 but in_bgd:", int((g.in_bgd & g.adm3_pcode.isna()).sum()))
