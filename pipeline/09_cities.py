"""09 — Cities: City Corporations (major) + district headquarters (minor).

- City Corporation populations: BBS Population & Housing Census 2022 report, Table 2.7
  "Population by City Corporation and by Sex" (parsed from the official PDF; figures from the
  preliminary report, whose national total equals the final 165,158,616).
- City Corporation polygons: COD-AB adm3 ("<Name> City Corporation").
- District HQ points: COD-AB `bgd_admincapitals` (national + 7 division + 56 district capitals = 64).
- Dhaka North + Dhaka South are shown as one capital city "Dhaka" (sum of the two official figures);
  the breakdown is kept in `parts`.
- Minor cities have no town-level census figure in our sources, so they carry the district's
  urban population (BBS) and are labelled as such — never an invented town population.

Output: data/interim/cities/cities.parquet (enriched into data/processed/cities.parquet by 91_civ.py)
"""
import json
import pathlib
import re

import geopandas as gpd
import h3
import pandas as pd
import pdfplumber

from common import H3_RES, INTERIM, PROCESSED, RAW

pdf_path = RAW / "census2022" / "bbs_phc2022_report.pdf"  # downloaded by 07_census.py
NAMES = ["Barishal", "Chattogram", "Cumilla", "Dhaka North", "Dhaka South", "Gazipur", "Khulna",
         "Mymensingh", "Narayanganj", "Rajshahi", "Rangpur", "Sylhet"]
cc_pop = {}
with pdfplumber.open(pdf_path) as pdf:
    for p in pdf.pages:
        t = p.extract_text() or ""
        if "Table 2.7" in t and "Population by City Corporation" in t and "Density" in t:
            for line in t.splitlines():
                m = re.match(r"^(" + "|".join(NAMES) + r")\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)\s+([\d,]+)$",
                             line.strip())
                if m:
                    cc_pop[m.group(1)] = {"pop": int(m.group(2).replace(",", "")),
                                          "density": int(m.group(6).replace(",", ""))}
            if len(cc_pop) == len(NAMES):
                break
assert set(cc_pop) == set(NAMES), f"parsed only {sorted(cc_pop)}"
print("City Corporations parsed:", {k: v["pop"] for k, v in cc_pop.items()})

adm2 = gpd.read_parquet(INTERIM / "boundaries" / "adm2.parquet")
adm3 = gpd.read_parquet(INTERIM / "boundaries" / "adm3.parquet")
census = pd.read_parquet(INTERIM / "census" / "district_census.parquet")
gdb = next(pathlib.Path(RAW / "cod_ab" / "gdb").rglob("*.gdb"))
caps = gpd.read_file(gdb, layer="bgd_admincapitals")[["adm_p_lvl", "name", "geometry"]]
caps = caps[caps.adm_p_lvl <= 2]  # national, division and district capitals (level 3 = upazila HQs)
caps = gpd.sjoin(caps, adm2[["adm2_pcode", "adm2_name", "adm1_name", "geometry"]], predicate="within").drop(columns="index_right")
assert len(caps) == 64 and caps.adm2_pcode.nunique() == 64, (len(caps), caps.adm2_pcode.nunique())

rows = []
cc_districts = set()
groups = {"Dhaka": ["Dhaka North", "Dhaka South"]} | {n: [n] for n in NAMES if not n.startswith("Dhaka")}
for city, parts in groups.items():
    polys = adm3[adm3.adm3_name.isin([f"{p} City Corporation" for p in parts])]
    assert len(polys) == len(parts), city
    geom = polys.geometry.union_all()
    pcode = polys.adm2_pcode.iloc[0]
    cc_districts.add(pcode)
    cap = caps[caps.adm2_pcode == pcode]
    pt = cap.geometry.iloc[0] if len(cap) and cap.geometry.iloc[0].within(geom.buffer(0.01)) else geom.representative_point()
    rows.append({
        "name": city, "kind": "capital" if city == "Dhaka" else "major",
        "pop": sum(cc_pop[p]["pop"] for p in parts), "pop_label": "City Corporation population (Census 2022)",
        "parts": json.dumps({p: cc_pop[p]["pop"] for p in parts}) if len(parts) > 1 else None,
        "density_km2": cc_pop[parts[0]]["density"] if len(parts) == 1 else None,
        "adm2_pcode": pcode, "lat": pt.y, "lng": pt.x,
    })
for _, c in caps.iterrows():
    if c.adm2_pcode in cc_districts:
        continue
    rows.append({
        "name": c["name"], "kind": "minor", "pop": None,
        "pop_label": "District urban population (Census 2022)", "parts": None, "density_km2": None,
        "adm2_pcode": c.adm2_pcode, "lat": c.geometry.y, "lng": c.geometry.x,
    })

df = pd.DataFrame(rows).merge(
    census[["adm2_pcode", "pop_total", "pop_urban"]].rename(columns={"pop_total": "district_pop", "pop_urban": "district_urban_pop"}),
    on="adm2_pcode", how="left")
df = df.merge(adm2[["adm2_pcode", "adm2_name", "adm1_name"]], on="adm2_pcode", how="left")
df.loc[df.kind == "minor", "pop"] = df.loc[df.kind == "minor", "district_urban_pop"]
df["pop"] = df["pop"].astype("int64")
df["h3"] = [h3.latlng_to_cell(la, ln, H3_RES) for la, ln in zip(df.lat, df.lng)]
df = df.sort_values(["kind", "pop"], ascending=[True, False]).reset_index(drop=True)
(INTERIM / "cities").mkdir(parents=True, exist_ok=True)
df.to_parquet(INTERIM / "cities" / "cities.parquet")
print(df.kind.value_counts().to_dict())
print(df[df.kind != "minor"][["name", "pop", "adm2_name"]].to_string())
