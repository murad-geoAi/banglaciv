"""12 — Power plants (WRI GPPD + OSM) and airports (OurAirports).

Power plants
- WRI Global Power Plant Database v1.3 (CC BY 4.0): 57 Bangladesh plants, ~2018-19 snapshot.
- OSM power=plant (ODbL): adds newer plants (e.g. Rooppur nuclear, Payra coal) that GPPD lacks.
- Merge rule: keep every GPPD plant; add an OSM plant only if it is > 2 km from every GPPD plant.
  Capacity: GPPD capacity_mw, or OSM plant:output:electricity parsed to MW. Unknown stays NaN.

Airports
- OurAirports (public domain): large/medium airports in Bangladesh, not closed.

Output: data/interim/infra/power_plants.parquet, data/interim/infra/airports.parquet
"""
import json
import re

import geopandas as gpd
import numpy as np
import pandas as pd

from common import INTERIM, RAW, UTM, download

out = INTERIM / "infra"
out.mkdir(parents=True, exist_ok=True)

# ---------------- power ----------------
gppd_csv = download("https://raw.githubusercontent.com/wri/global-power-plant-database/master/output_database/"
                    "global_power_plant_database.csv", RAW / "gppd" / "global_power_plant_database.csv")
g = pd.read_csv(gppd_csv, low_memory=False)
g = g[g.country == "BGD"]
gp = gpd.GeoDataFrame({
    "name": g.name, "capacity_mw": g.capacity_mw, "fuel": g.primary_fuel.str.lower(),
    "year": g.commissioning_year, "source": "WRI GPPD v1.3",
}, geometry=gpd.points_from_xy(g.longitude, g.latitude), crs=4326)


def parse_mw(extra):
    if not extra:
        return np.nan
    v = json.loads(extra).get("plant:output:electricity", "")
    m = re.match(r"\s*([\d.]+)\s*(gw|mw|kw|w)?", v, re.I)
    if not m:
        return np.nan
    x = float(m.group(1)); u = (m.group(2) or "mw").lower()
    return x * {"gw": 1000, "mw": 1, "kw": 1e-3, "w": 1e-6}[u]


pois = pd.read_parquet(INTERIM / "osm" / "pois.parquet")
op = pois[pois.category == "power_plant"].copy()
op = gpd.GeoDataFrame({
    "name": op.name, "capacity_mw": op.extra.map(parse_mw), "fuel": op.subtype.str.lower().replace("", np.nan),
    "year": np.nan, "source": "OpenStreetMap", "osm_id": op.osm_id,
}, geometry=gpd.points_from_xy(op.lon, op.lat), crs=4326)
dist = gpd.sjoin_nearest(op.to_crs(UTM), gp.to_crs(UTM)[["geometry"]], distance_col="d_gppd", how="left")
dist = dist[~dist.index.duplicated()]
new = op[(dist.d_gppd > 2000).values]
plants = pd.concat([gp, new], ignore_index=True)
plants = gpd.GeoDataFrame(plants, geometry="geometry", crs=4326)
plants["lon"], plants["lat"] = plants.geometry.x, plants.geometry.y
plants.to_parquet(out / "power_plants.parquet")
print(f"power plants: {len(gp)} GPPD + {len(new)} OSM-only = {len(plants)}; "
      f"known capacity {plants.capacity_mw.sum():,.0f} MW ({plants.capacity_mw.notna().sum()} plants with capacity)")
print(plants.sort_values("capacity_mw", ascending=False)[["name", "capacity_mw", "fuel", "source"]].head(10).to_string())
print("nuclear:", plants[plants.fuel == "nuclear"][["name", "capacity_mw", "source"]].to_string())

# ---------------- airports ----------------
ap_csv = download("https://davidmegginson.github.io/ourairports-data/airports.csv", RAW / "ourairports" / "airports.csv")
a = pd.read_csv(ap_csv, low_memory=False)
a = a[(a.iso_country == "BD") & a.type.isin(["large_airport", "medium_airport"])]
airports = gpd.GeoDataFrame({
    "name": a.name, "type": a.type, "scheduled_service": a.scheduled_service == "yes",
    "iata": a.iata_code, "municipality": a.municipality,
    "international": a.name.str.contains("International"),
}, geometry=gpd.points_from_xy(a.longitude_deg, a.latitude_deg), crs=4326)
airports["lon"], airports["lat"] = airports.geometry.x, airports.geometry.y
airports.to_parquet(out / "airports.parquet")
print("airports:", len(airports), airports[["name", "iata", "type"]].to_string())
