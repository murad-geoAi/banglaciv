"""01 — Admin boundaries (OCHA/HDX COD-AB Bangladesh, CC BY-IGO).

Output: data/interim/boundaries/adm{0..3}.parquet (EPSG:4326), with clean code/name columns.
"""
import zipfile

import geopandas as gpd
import pyogrio

from common import INTERIM, RAW, download

URL = ("https://data.humdata.org/dataset/401d3fae-4262-48c9-891f-461fd776d49b/resource/"
       "277b50e7-a354-48f9-81a6-a8614121b9ec/download/bgd_admin_boundaries.gdb.zip")

raw_dir = RAW / "cod_ab"
zpath = download(URL, raw_dir / "bgd_admin_boundaries.gdb.zip")
gdb_dir = raw_dir / "gdb"
if not gdb_dir.exists():
    with zipfile.ZipFile(zpath) as z:
        z.extractall(gdb_dir)
gdb = next(gdb_dir.rglob("*.gdb"))
layers = [l[0] for l in pyogrio.list_layers(gdb)]
print("layers:", layers)

out = INTERIM / "boundaries"
out.mkdir(parents=True, exist_ok=True)
for lvl in range(4):
    lyr = next((l for l in layers if l.lower().endswith(f"adm{lvl}") or f"admbnda_adm{lvl}" in l.lower()
                or l.lower() == f"bgd_admin{lvl}"), None)
    if lyr is None:
        print(f"adm{lvl}: layer not found"); continue
    g = gpd.read_file(gdb, layer=lyr).to_crs(4326)
    cols = {c: c.lower() for c in g.columns}
    g = g.rename(columns=cols)
    keep = ["geometry"] + [c for c in g.columns if c.startswith(("adm", "area_sqkm"))]
    g = g[keep]
    g["geometry"] = g.geometry.make_valid()
    g.to_parquet(out / f"adm{lvl}.parquet")
    print(f"adm{lvl}: {lyr} -> {len(g)} features; cols={[c for c in g.columns if c!='geometry']}")
