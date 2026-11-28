"""04 — HydroRIVERS v1.0 (Asia), clipped to the map extent, for drawing river lines.

Lehner & Grill 2013; WWF HydroSHEDS. License: HydroSHEDS free license with attribution
(https://www.hydrosheds.org/products/hydrorivers).
Keeps reaches with long-term average discharge >= MIN_DIS m3/s so only the main rivers show.

Output: data/interim/rivers/rivers.parquet, web-ready simplified lines.
"""
import zipfile

import geopandas as gpd

from common import INTERIM, RAW, download

MIN_DIS = 50.0  # m3/s
url = "https://data.hydrosheds.org/file/HydroRIVERS/HydroRIVERS_v10_as_shp.zip"
z = download(url, RAW / "hydrorivers" / "HydroRIVERS_v10_as_shp.zip")
d = RAW / "hydrorivers" / "shp"
if not d.exists():
    with zipfile.ZipFile(z) as f:
        f.extractall(d)
shp = next(d.rglob("*.shp"))

hexes = gpd.read_parquet(INTERIM / "grid" / "hexes.parquet")
bbox = tuple(hexes.total_bounds)
r = gpd.read_file(shp, bbox=bbox)
print("reaches in bbox:", len(r))
r = r[r.DIS_AV_CMS >= MIN_DIS][["HYRIV_ID", "NEXT_DOWN", "MAIN_RIV", "ORD_FLOW", "DIS_AV_CMS", "UPLAND_SKM", "geometry"]]
r = gpd.clip(r, bbox)
r["geometry"] = r.geometry.simplify(0.002)
r.columns = [c.lower() for c in r.columns]
out = INTERIM / "rivers"
out.mkdir(parents=True, exist_ok=True)
r.to_parquet(out / "rivers.parquet")
print("kept:", len(r), "max discharge:", r.dis_av_cms.max())

# per hex: largest mean discharge of any reach crossing it (used for Char rule)
hx = hexes[["h3", "geometry"]]
j = gpd.sjoin(hx, r[["dis_av_cms", "geometry"]], predicate="intersects")
hd = j.groupby("h3").dis_av_cms.max().rename("river_dis_max").reset_index()
hd.to_parquet(out / "hex_river.parquet")
print("hexes crossed by river >= 2000 m3/s:", int((hd.river_dis_max >= 2000).sum()))
