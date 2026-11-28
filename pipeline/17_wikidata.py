"""17 — Wikidata lists for wonders and resources (CC0).

Queries the Wikidata SPARQL endpoint for items located in Bangladesh (P17 = Q902) with coordinates:
World Heritage Sites (P1435 = Q9259), Ramsar sites (Q19683138), natural gas fields (P31 = Q1349255),
mines (Q820477), haors (Q13060227), beaches (Q40080), islands (Q23442), tea gardens (Q1827414).
Raw CSV responses are saved to data/raw/wikidata/ (re-download with FORCE=1).

Output: data/interim/wikidata/items.parquet (kind, qid, label, lon, lat, area_km2)
"""
import io
import os
import time

import pandas as pd
import requests

from common import INTERIM, RAW

UA = {"User-Agent": "BanglaCiv-data-pipeline/0.1 (open-data hobby project)", "Accept": "text/csv"}
EP = "https://query.wikidata.org/sparql"
LABEL = 'SERVICE wikibase:label { bd:serviceParam wikibase:language "en,bn,mul". }'
QUERIES = {
    "world_heritage": "?item wdt:P1435 wd:Q9259.",
    "ramsar": "?item wdt:P1435 wd:Q19683138.",
    "gas_field": "?item wdt:P31 wd:Q1349255.",
    "mine": "?item wdt:P31 wd:Q820477.",
    "haor": "?item wdt:P31 wd:Q13060227.",
    "beach": "?item wdt:P31 wd:Q40080.",
    "island": "?item wdt:P31 wd:Q23442.",
    "tea_garden": "?item wdt:P31 wd:Q1827414.",
}
raw = RAW / "wikidata"
raw.mkdir(parents=True, exist_ok=True)
frames = []
for kind, cond in QUERIES.items():
    f = raw / f"{kind}.csv"
    if not f.exists() or os.environ.get("FORCE"):
        q = (f"SELECT ?item ?itemLabel ?coord ?area WHERE {{ ?item wdt:P17 wd:Q902; wdt:P625 ?coord. {cond} "
             f"OPTIONAL {{ ?item wdt:P2046 ?area. }} {LABEL} }}")
        r = requests.get(EP, params={"query": q}, headers=UA, timeout=120)
        r.raise_for_status()
        f.write_text(r.text)
        time.sleep(1)
    d = pd.read_csv(f)
    if d.empty:
        continue
    xy = d.coord.str.extract(r"Point\(([-\d.]+) ([-\d.]+)\)").astype(float)
    frames.append(pd.DataFrame({"kind": kind, "qid": d["item"].str.rsplit("/", n=1).str[-1],
                                "label": d.itemLabel, "lon": xy[0], "lat": xy[1],
                                "area_km2": pd.to_numeric(d.get("area"), errors="coerce")}))
items = pd.concat(frames, ignore_index=True).drop_duplicates(["kind", "qid"])
bad = items.lat.isna() | items.lon.isna()
print(f"dropping {int(bad.sum())} items without parseable coordinates")
items = items[~bad]
out = INTERIM / "wikidata"
out.mkdir(parents=True, exist_ok=True)
items.to_parquet(out / "items.parquet")
print(items.kind.value_counts().to_dict())
for k in ["world_heritage", "ramsar", "mine", "tea_garden", "haor"]:
    print(k, items[items.kind == k][["qid", "label"]].values.tolist())
