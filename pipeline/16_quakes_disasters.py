"""16 — Earthquakes (USGS) and disaster event history (GLIDE via HDX).

USGS ComCat FDSN event service (public domain): M >= 4.5 since 1900 in a box around Bangladesh.
GLIDE number disaster events for Bangladesh (ADRC, via HDX, CC BY-IGO): event list used for the
Disaster advisor (counts by type and decade). EM-DAT needs a login and is not used.

Per hex: quakes_100km = number of M >= 4.5 events whose epicentre is within 100 km of the hex centre.
Output: data/interim/hazards/quakes.parquet, glide_events.parquet, hex_quakes.parquet
"""
import geopandas as gpd
import pandas as pd

from common import INTERIM, RAW, UTM, download

out = INTERIM / "hazards"
out.mkdir(parents=True, exist_ok=True)

q_url = ("https://earthquake.usgs.gov/fdsnws/event/1/query?format=csv&starttime=1900-01-01&endtime=2026-11-01"
         "&minlatitude=19&maxlatitude=28&minlongitude=86.5&maxlongitude=94.5&minmagnitude=4.5&orderby=time-asc")
qcsv = download(q_url, RAW / "usgs" / "usgs_m45_1900_2026_bd_box.csv")
q = pd.read_csv(qcsv)
quakes = gpd.GeoDataFrame(q[["time", "latitude", "longitude", "depth", "mag", "place", "id"]],
                          geometry=gpd.points_from_xy(q.longitude, q.latitude), crs=4326)
quakes.to_parquet(out / "quakes.parquet")

hexes = gpd.read_parquet(INTERIM / "grid" / "hexes.parquet")
hexes = hexes[hexes.in_bgd][["h3", "lat", "lng"]]
hc = gpd.GeoDataFrame(hexes, geometry=gpd.points_from_xy(hexes.lng, hexes.lat), crs=4326).to_crs(UTM)
j = gpd.sjoin(hc, quakes.to_crs(UTM)[["mag", "geometry"]], predicate="dwithin", distance=100_000)
hq = j.groupby("h3").agg(quakes_100km=("mag", "size"), quake_max_mag_100km=("mag", "max")).reset_index()
hq = hexes[["h3"]].merge(hq, on="h3", how="left")
hq["quakes_100km"] = hq.quakes_100km.fillna(0).astype(int)
hq.to_parquet(out / "hex_quakes.parquet")
print(f"quakes M>=4.5 in box: {len(quakes)}, max M{quakes.mag.max()}, "
      f"strongest: {quakes.loc[quakes.mag.idxmax(), 'place']} ({quakes.loc[quakes.mag.idxmax(), 'time'][:10]})")
print("hex exposure:", hq.quakes_100km.describe().round(1).to_dict())

g_url = ("https://data.humdata.org/dataset/5204f404-e5b2-479d-ab5a-cdf584b21a46/resource/"
         "d2380b69-b5c6-48a5-ba35-4fbb2fcc7eb2/download/bgd_glide_events.csv")
gcsv = download(g_url, RAW / "glide" / "bgd_glide_events.csv")
g = pd.read_csv(gcsv)
print("GLIDE columns:", list(g.columns)[:15], len(g))
g.to_parquet(out / "glide_events.parquet")
