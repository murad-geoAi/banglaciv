"""14 — Cyclones from NOAA IBTrACS v04r01, North Indian basin (the "barbarians").

IBTrACS (Knapp et al. 2010; NOAA NCEI), public domain.
Wind: first available of NEWDELHI_WIND (IMD, the RSMC for the Bay of Bengal), WMO_WIND, USA_WIND (kt);
if all three are missing (common before ~1980, e.g. the 1970 Bhola cyclone), the highest value
reported by any other agency column (*_WIND) is used.
IMD categories (kt): D 17-27, DD 28-33, CS 34-47, SCS 48-63, VSCS 64-89, ESCS 90-119, SuCS >= 120.

Rules (also in CIV_MAPPING.md):
- A storm "hit Bangladesh" if any of its track points with wind >= 34 kt lies within 150 km of
  Bangladesh land, season >= 1960 (satellite era).
- Hex exposure = number of such storms whose track (wind >= 34 kt segments) passes within 100 km of
  the hex centre; plus the strongest wind of those segments.

Output: data/interim/hazards/cyclone_tracks.parquet (segments), cyclone_storms.parquet,
        hex_cyclone.parquet
"""
import geopandas as gpd
import numpy as np
import pandas as pd
from shapely.geometry import LineString

from common import INTERIM, RAW, UTM, download

URL = ("https://www.ncei.noaa.gov/data/international-best-track-archive-for-climate-stewardship-ibtracs/"
       "v04r01/access/csv/ibtracs.NI.list.v04r01.csv")
csv = download(URL, RAW / "ibtracs" / "ibtracs.NI.list.v04r01.csv")
df = pd.read_csv(csv, skiprows=[1], low_memory=False, keep_default_na=False, na_values=["", " "])
wind_cols = [c for c in df.columns if c.endswith("_WIND")]
num = df[["LAT", "LON", "SEASON", *wind_cols]].apply(pd.to_numeric, errors="coerce")
other = num[[c for c in wind_cols if c not in ("NEWDELHI_WIND", "WMO_WIND", "USA_WIND")]].max(axis=1)
df = pd.concat([df.drop(columns=["LAT", "LON", "SEASON", *wind_cols]), num], axis=1)
df["wind_kt"] = df.NEWDELHI_WIND.fillna(df.WMO_WIND).fillna(df.USA_WIND).fillna(other)
df = df[(df.SEASON >= 1960) & df.LAT.notna() & df.LON.notna()]
df["time"] = pd.to_datetime(df.ISO_TIME)

def category(w):
    if pd.isna(w): return "unknown"
    for lim, name in [(120, "Super Cyclonic Storm"), (90, "Extremely Severe Cyclonic Storm"),
                      (64, "Very Severe Cyclonic Storm"), (48, "Severe Cyclonic Storm"),
                      (34, "Cyclonic Storm"), (28, "Deep Depression"), (17, "Depression")]:
        if w >= lim: return name
    return "Low"

pts = gpd.GeoDataFrame(df, geometry=gpd.points_from_xy(df.LON, df.LAT), crs=4326).to_crs(UTM)
land = gpd.read_parquet(INTERIM / "boundaries" / "adm0.parquet").to_crs(UTM).geometry.union_all()
zone = land.buffer(150_000)
strong = pts[pts.wind_kt >= 34]
hit_ids = strong[strong.within(zone)].SID.unique()
pts = pts[pts.SID.isin(hit_ids)].sort_values(["SID", "time"])

storms = (pts.groupby("SID").agg(name=("NAME", "first"), season=("SEASON", "first"),
                                 start=("time", "min"), max_wind_kt=("wind_kt", "max"))
          .reset_index())
near = pts[pts.within(zone)].groupby("SID").wind_kt.max().rename("max_wind_near_bd_kt")
storms = storms.merge(near, on="SID", how="left")
storms["name"] = storms.name.replace({"NOT_NAMED": ""}).fillna("")
storms["category_near_bd"] = storms.max_wind_near_bd_kt.map(category)
# landfall point: first track point inside Bangladesh land (if any)
inside = pts[pts.within(land)].groupby("SID").head(1)[["SID", "time", "geometry"]]
inside = inside.to_crs(4326)
storms = storms.merge(pd.DataFrame({"SID": inside.SID, "landfall_time": inside.time,
                                    "landfall_lon": inside.geometry.x, "landfall_lat": inside.geometry.y}),
                      on="SID", how="left")

# segments between consecutive fixes, coloured by the stronger end
segs = []
for sid, g in pts.to_crs(4326).groupby("SID"):
    xy = list(zip(g.geometry.x, g.geometry.y)); w = g.wind_kt.tolist()
    for i in range(len(xy) - 1):
        ww = np.nanmax([w[i], w[i + 1]]) if not (pd.isna(w[i]) and pd.isna(w[i + 1])) else np.nan
        segs.append({"SID": sid, "wind_kt": ww, "geometry": LineString([xy[i], xy[i + 1]])})
segs = gpd.GeoDataFrame(segs, crs=4326)
segs["category"] = segs.wind_kt.map(category)
segs = segs.merge(storms[["SID", "name", "season"]], on="SID")

hexes = gpd.read_parquet(INTERIM / "grid" / "hexes.parquet")
hexes = hexes[hexes.in_bgd][["h3", "lat", "lng"]]
hc = gpd.GeoDataFrame(hexes, geometry=gpd.points_from_xy(hexes.lng, hexes.lat), crs=4326).to_crs(UTM)
ss = segs[segs.wind_kt >= 34].to_crs(UTM)
j = gpd.sjoin(hc, ss[["SID", "wind_kt", "geometry"]], predicate="dwithin", distance=100_000)
hx = j.groupby("h3").agg(cyclone_count=("SID", "nunique"), cyclone_max_wind_kt=("wind_kt", "max")).reset_index()
hx = hexes[["h3"]].merge(hx, on="h3", how="left")
hx["cyclone_count"] = hx.cyclone_count.fillna(0).astype(int)

out = INTERIM / "hazards"
out.mkdir(parents=True, exist_ok=True)
segs.to_parquet(out / "cyclone_tracks.parquet")
storms.to_parquet(out / "cyclone_storms.parquet")
hx.to_parquet(out / "hex_cyclone.parquet")
print(f"storms hitting BD zone since 1960: {len(storms)}; with landfall in BD: {storms.landfall_time.notna().sum()}")
print(storms.sort_values("max_wind_near_bd_kt", ascending=False)
      .head(10)[["name", "season", "max_wind_near_bd_kt", "category_near_bd"]].to_string())
print(hx.cyclone_count.describe().round(1).to_string())
