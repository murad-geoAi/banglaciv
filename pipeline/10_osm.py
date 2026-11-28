"""10 — OpenStreetMap (Geofabrik Bangladesh extract): points of interest and transport lines.

© OpenStreetMap contributors, ODbL 1.0. https://download.geofabrik.de/asia/bangladesh.html

Step 1: `osmium tags-filter` keeps only the tags we use (fast, C++).
Step 2: pyosmium reads nodes/ways/areas; each feature is put into ONE category by `categorize()`.
        Areas become a point (centroid) with their area; line categories keep their geometry.

Output: data/interim/osm/pois.parquet   (category, subtype, name, lon, lat, area_m2, osm_id, extra)
        data/interim/osm/lines.parquet  (category, subtype, name, length_km, geometry)
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import geopandas as gpd
import osmium
import pandas as pd
import shapely.wkb

from common import INTERIM, RAW, UTM, download

URL = "https://download.geofabrik.de/asia/bangladesh-latest.osm.pbf"
pbf = download(URL, RAW / "osm" / "bangladesh-latest.osm.pbf")
filtered = RAW / "osm" / "bangladesh-filtered.osm.pbf"
OSMIUM = str(Path(sys.executable).parent / "osmium")

FILTERS = [
    "nwr/amenity=place_of_worship,school,college,university,hospital,clinic,marketplace,ferry_terminal",
    "nwr/tourism=museum", "nwr/historic", "nwr/heritage",
    "nwr/landuse=military,industrial,port,quarry", "nwr/military",
    "nwr/man_made=works,petroleum_well,mineshaft,adit", "nwr/building=industrial,factory",
    "nwr/industrial", "nwr/crop=tea", "nwr/produce=tea", "nwr/landuse=farmland,orchard,plantation",
    "nwr/harbour", "nwr/aeroway=aerodrome", "nwr/power=plant",
    "nwr/boundary=protected_area,national_park", "nwr/leisure=nature_reserve",
    "nwr/natural=beach,wetland,peak", "nwr/landuse=aquaculture", "nwr/government=legislative,parliament",
    "nwr/tourism=hotel,resort,guest_house,motel,hostel",
    "w/highway=motorway,trunk,primary,secondary", "w/railway=rail", "w/route=ferry", "r/route=ferry",
]
stamp = filtered.with_suffix(".filters.txt")  # re-filter when the filter list or the extract changes
if (not filtered.exists() or filtered.stat().st_mtime < pbf.stat().st_mtime
        or not stamp.exists() or stamp.read_text() != "\n".join(FILTERS)):
    subprocess.run([OSMIUM, "tags-filter", str(pbf), *FILTERS, "-o", str(filtered), "--overwrite"], check=True)
    stamp.write_text("\n".join(FILTERS))

GARMENT_RE = re.compile(r"garment|apparel|knit|textile|fashion|sweater|denim|dyeing|spinning|composite|"
                        r"rmg|wear|clothing|jeans|socks|tex\b|tex ltd|fabric", re.I)
TEA_RE = re.compile(r"tea (estate|garden)|\bt\.?e\.?\b", re.I)


def categorize(t):
    """Return (category, subtype) for a tag dict, or None. First match wins."""
    g = t.get
    if g("boundary") in ("protected_area", "national_park") or g("leisure") == "nature_reserve":
        return "protected_area", g("protection_title") or g("protect_class") or ""
    if g("government") in ("legislative", "parliament"):
        return "legislature", g("government")
    if g("natural") == "beach":
        return "beach", g("surface") or ""
    if g("natural") == "peak":
        return "peak", ""
    if g("natural") == "wetland":
        return "wetland", g("wetland") or ""
    if g("landuse") == "aquaculture":
        return "aquaculture", g("produce") or g("aquaculture") or ""
    if g("power") == "plant":
        return "power_plant", g("plant:source") or g("generator:source") or ""
    if g("aeroway") == "aerodrome":
        return "airport", g("aerodrome:type") or g("aerodrome") or ""
    if g("landuse") == "port" or g("industrial") == "port" or g("harbour") in ("yes", "port"):
        return "port", g("harbour") or g("industrial") or ""
    if g("amenity") == "ferry_terminal":
        return "ferry_terminal", ""
    if g("man_made") == "petroleum_well" or re.search(r"gas field|gas well", g("name", ""), re.I):
        return "gas", g("substance") or ""
    if g("landuse") == "quarry" or g("man_made") in ("mineshaft", "adit") or re.search(r"\bmine\b", g("name", ""), re.I):
        return "mine", g("resource") or ""
    if g("amenity") == "university":
        return "university", ""
    if g("amenity") == "college":
        return "college", ""
    if g("amenity") == "school":
        return "school", ""
    if g("amenity") in ("hospital", "clinic"):
        return "hospital", g("amenity")
    if g("amenity") == "marketplace":
        return "market", ""
    if g("amenity") == "place_of_worship":
        return "worship", g("religion") or "unknown"
    if g("tourism") == "museum":
        return "museum", ""
    if g("tourism") in ("hotel", "resort", "guest_house", "motel", "hostel"):
        return "hotel", g("tourism")
    if g("historic") or g("heritage"):
        return "heritage", g("historic") or ("heritage" if g("heritage") else "")
    if g("landuse") == "military" or g("military"):
        return "military", g("military") or g("landuse")
    if g("crop") == "tea" or g("produce") == "tea" or (
            g("landuse") in ("farmland", "orchard", "plantation") and TEA_RE.search(g("name", ""))):
        return "tea", ""
    is_industrial = g("landuse") == "industrial" or g("building") in ("industrial", "factory") \
        or g("man_made") == "works" or g("industrial")
    if is_industrial:
        name = (g("name") or "") + " " + (g("name:en") or "")
        if g("industrial") in ("garment", "textile", "clothing") or g("product") in ("garments", "clothes", "textile") \
                or GARMENT_RE.search(name):
            return "factory_garment", g("industrial") or ""
        if g("man_made") == "works" or g("building") in ("industrial", "factory"):
            return "factory_other", g("industrial") or g("product") or ""
        return "industrial_area", g("industrial") or ""
    return None


def line_category(t):
    hw = t.get("highway")
    if hw in ("motorway", "trunk", "primary", "secondary"):
        return "road", hw
    if t.get("railway") == "rail":
        return "rail", t.get("usage", "")
    if t.get("route") == "ferry":
        return "ferry", ""
    return None


wkb = osmium.geom.WKBFactory()


class H(osmium.SimpleHandler):
    def __init__(self):
        super().__init__()
        self.pois, self.lines = [], []

    def _poi(self, kind, oid, tags, geom_wkb):
        c = categorize(tags)
        if not c:
            return
        geom = shapely.wkb.loads(geom_wkb, hex=True)
        pt = geom if geom.geom_type == "Point" else geom.representative_point()
        extra = {k: tags[k] for k in ("plant:output:electricity", "plant:method", "operator", "iata", "icao",
                                      "denomination", "heritage", "heritage:operator", "wikidata", "wikipedia",
                                      "capacity", "protect_class", "protection_title", "ele", "historic")
                 if k in tags}
        self.pois.append({
            "category": c[0], "subtype": c[1], "name": tags.get("name:en") or tags.get("name") or "",
            "name_local": tags.get("name") or "", "lon": pt.x, "lat": pt.y, "osm_id": f"{kind}{oid}",
            "area_wkb": None if geom.geom_type == "Point" else geom.wkb, "extra": json.dumps(extra) if extra else "",
        })

    def node(self, n):
        if n.tags and categorize({t.k: t.v for t in n.tags}):
            self._poi("n", n.id, {t.k: t.v for t in n.tags}, wkb.create_point(n))

    def way(self, w):
        tags = {t.k: t.v for t in w.tags}
        lc = line_category(tags)
        if lc and not w.is_closed() or (lc and lc[0] in ("road", "rail", "ferry")):
            try:
                g = shapely.wkb.loads(wkb.create_linestring(w), hex=True)
            except Exception:
                return
            self.lines.append({"category": lc[0], "subtype": lc[1], "name": tags.get("name:en") or tags.get("name") or "",
                               "bridge": tags.get("bridge", ""), "osm_id": f"w{w.id}", "geometry": g})

    def area(self, a):
        tags = {t.k: t.v for t in a.tags}
        if categorize(tags):
            try:
                g = wkb.create_multipolygon(a)
            except Exception:
                return
            self._poi("w" if a.from_way() else "r", a.orig_id(), tags, g)


h = H()
h.apply_file(str(filtered), locations=True, idx="flex_mem")
print("raw pois:", len(h.pois), " lines:", len(h.lines))

pois = pd.DataFrame(h.pois)
# area in m2 for polygon features
areas = gpd.GeoSeries([shapely.wkb.loads(b) if b is not None else None for b in pois.area_wkb], crs=4326)
pois["area_m2"] = areas.to_crs(UTM).area.fillna(0).round(0)
pois = pois.drop(columns="area_wkb")
# a closed way that is also a member of a multipolygon can appear twice; dedupe by id
pois = pois.drop_duplicates("osm_id")
lines = gpd.GeoDataFrame(h.lines, crs=4326)
lines["length_km"] = lines.to_crs(UTM).length / 1000

out = INTERIM / "osm"
out.mkdir(parents=True, exist_ok=True)
pois.to_parquet(out / "pois.parquet")
lines.to_parquet(out / "lines.parquet")
print(pois.category.value_counts().to_string())
print(lines.groupby(["category", "subtype"]).length_km.sum().round(0).to_string())
