"""93 — Social preview image (Open Graph, 1200×630) rendered from the processed data.

Draws the terrain hexes, the main rivers and the City Corporation cities, plus a title block.
Output: web/og.png
"""
import json

import geopandas as gpd
import h3
import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.collections import PolyCollection  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

from common import INTERIM, PROCESSED, ROOT  # noqa: E402

TERRAIN = {"grassland": "#8fbf4d", "plains": "#cdb862", "hills": "#a68a5b", "forest": "#3f7a3a", "mangrove": "#2e5d4b",
           "marsh": "#76a88e", "char": "#e3d29c", "river": "#3d82b8", "coast": "#5aa0c8", "ocean": "#2a5d85", "foreign": "#5f5b50"}
hx = pd.read_parquet(PROCESSED / "hexes.parquet")
cities = pd.read_parquet(PROCESSED / "cities.parquet")
wonders = pd.read_parquet(PROCESSED / "wonders.parquet")
rivers = gpd.read_parquet(INTERIM / "rivers" / "rivers.parquet")

W, H, DPI = 1200, 630, 100
fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
fig.patch.set_facecolor("#1d3a4a")
ax = fig.add_axes([0.40, 0.0, 0.60, 1.0])
ax.set_facecolor("#1d3a4a")
polys = [[(lng, lat) for lat, lng in h3.cell_to_boundary(c)] for c in hx.h3]
ax.add_collection(PolyCollection(polys, facecolors=[TERRAIN.get(t, "#ff00ff") for t in hx.terrain],
                                 edgecolors="#1b140822", linewidths=0.3))
r = rivers[rivers.dis_av_cms >= 300]
for geom, q in zip(r.geometry, r.dis_av_cms):
    for line in getattr(geom, "geoms", [geom]):
        x, y = line.xy
        ax.plot(x, y, color="#2f78b3", lw=0.4 + 2.2 * min(q / 20000, 1), solid_capstyle="round")
for _, w in wonders.iterrows():
    ax.plot(w.lon, w.lat, marker="o", ms=6, mfc="#2f5e3e" if w.kind == "natural" else "#7a3b1e", mec="#e8c77a", mew=1.2)
cap = cities[cities.kind == "capital"].iloc[0]
for _, c in cities[cities.kind != "minor"].iterrows():
    big = c.kind == "capital"
    below = not big and abs(c.lat - cap.lat) < 0.3 and abs(c.lng - cap.lng) < 0.3 and c.lat < cap.lat
    ax.text(c.lng, c.lat - 0.06 if below else c.lat + 0.06, ("★ " if big else "") + c["name"], ha="center", va="top" if below else "bottom",
            fontsize=10.5 if big else 8, color="#fbf5e6", weight="bold",
            bbox=dict(boxstyle="round,pad=0.25", fc="#8a1f1f" if big else "#6b2d1f", ec="#e8c77a", lw=1))
ax.set_xlim(87.6, 93.2)
ax.set_ylim(20.3, 26.9)
ax.set_aspect(1 / 0.92)
ax.axis("off")

t = fig.add_axes([0, 0, 0.42, 1])
t.axis("off")
t.add_patch(FancyBboxPatch((0.06, 0.08), 0.88, 0.84, boxstyle="round,pad=0.01,rounding_size=0.03",
                           fc="#f4ead5", ec="#7a3b1e", lw=2, transform=t.transAxes))
for i in range(30):  # nakshi-kantha style stitch line
    t.plot([0.1 + i * 0.027, 0.115 + i * 0.027], [0.885, 0.885], color="#7a3b1e", lw=2, transform=t.transAxes)
t.text(0.12, 0.76, "BanglaCiv", fontsize=40, weight="bold", color="#2b2111", family="serif", transform=t.transAxes)
t.text(0.12, 0.66, "Bangladesh as a strategy-game map,\nbuilt from real public data", fontsize=15, color="#4a3b22",
       transform=t.transAxes, va="top", linespacing=1.4)
n_hex = int(hx.in_bgd.sum())
facts = [f"{n_hex:,} hexes · 64 cities · {len(wonders)} wonders",
         "Census 2022 · satellites · OpenStreetMap",
         "Cyclones, floods, yields, advisors",
         "Every number cites its source"]
for i, f in enumerate(facts):
    t.text(0.12, 0.43 - i * 0.075, "▸ " + f, fontsize=12.5, color="#2b2111", transform=t.transAxes)
t.text(0.12, 0.12, "Inspired by Karpathy's USA Civ map", fontsize=10, color="#6b5a3a", style="italic", transform=t.transAxes)
out = ROOT / "web" / "og.png"
fig.savefig(out, dpi=DPI, facecolor=fig.get_facecolor())
print("wrote", out, json.dumps({"hexes": n_hex}))
