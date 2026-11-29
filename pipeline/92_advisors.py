"""92 — Advisor facts and the upazila table for the Explorer.

Every advisor sentence is generated from processed data by the code below — no hand-written numbers.
Each fact carries its source so the UI can cite it.

Output: data/processed/advisors.json, data/processed/upazilas.parquet
"""
import json

import geopandas as gpd
import pandas as pd

from common import INTERIM, PROCESSED

d = pd.read_parquet(PROCESSED / "districts.parquet")
hx = pd.read_parquet(PROCESSED / "hexes.parquet").merge(pd.read_parquet(PROCESSED / "hex_civ.parquet"), on="h3", how="left")
land = hx[hx.in_bgd]
cities = pd.read_parquet(PROCESSED / "cities.parquet")
wonders = pd.read_parquet(PROCESSED / "wonders.parquet")
storms = pd.read_parquet(INTERIM / "hazards" / "cyclone_storms.parquet")
quakes = gpd.read_parquet(INTERIM / "hazards" / "quakes.parquet")
glide = pd.read_parquet(INTERIM / "hazards" / "glide_events.parquet")
plants = gpd.read_parquet(INTERIM / "infra" / "power_plants.parquet")
airports = gpd.read_parquet(INTERIM / "infra" / "airports.parquet")
lines = gpd.read_parquet(INTERIM / "osm" / "lines.parquet")
res = pd.read_parquet(PROCESSED / "resources.parquet")

pct = lambda a, b: 100 * a / b  # noqa: E731
fmt = lambda x: f"{x:,.0f}"  # noqa: E731
top = lambda col, n=1, asc=False: d.sort_values(col, ascending=asc).head(n)  # noqa: E731
CENSUS = "BBS Census 2022"
A = {}

# ---------------- Economic
ntl_share = d.set_index("adm2_name").ntl_sum / d.ntl_sum.sum()
pop_share = d.set_index("adm2_name").pop_total / d.pop_total.sum()
t3 = ntl_share.nlargest(3)
nat_ind = pct(d.emp_industry.sum(), d.employed.sum())
gz = d.set_index("adm2_name").loc["Gazipur"]
belt = d[d.adm2_name.isin(["Gazipur", "Dhaka", "Narayanganj"])].n_factory_garment.sum()
rem = top("remittance_hh_pct").iloc[0]
A["economic"] = {"title": "Economic Advisor", "facts": [
    {"text": f"{t3.index[0]}, {t3.index[1]} and {t3.index[2]} give off {pct(t3.sum(), 1):.0f}% of the country's night-time light, "
             f"with {pct(pop_share[t3.index].sum(), 1):.0f}% of its people.", "source": "VIIRS night lights; " + CENSUS},
    {"text": f"In Gazipur, {gz.emp_industry_pct:.0f}% of workers are in industry, against {nat_ind:.0f}% nationally.", "source": CENSUS},
    {"text": f"Gazipur, Dhaka and Narayanganj hold {pct(belt, d.n_factory_garment.sum()):.0f}% of the garment and textile "
             f"factories mapped in OpenStreetMap.", "source": "OpenStreetMap (partial factory coverage)"},
    {"text": f"{rem.adm2_name} has the highest share of households receiving money from abroad: {rem.remittance_hh_pct:.0f}%.",
     "source": CENSUS},
]}

# ---------------- Science
uni_total = int(land.n_university.sum())
dh = d.set_index("adm2_name").loc["Dhaka"]
lhi, llo = top("literacy_7plus").iloc[0], top("literacy_7plus", asc=True).iloc[0]
ihi, ilo = top("internet_15plus_pct").iloc[0], top("internet_15plus_pct", asc=True).iloc[0]
d["lit_gap"] = d.literacy_7plus_male - d.literacy_7plus_female
gap_f = top("lit_gap", asc=True).iloc[0]  # most negative = women ahead
A["science"] = {"title": "Science Advisor", "facts": [
    {"text": f"Dhaka district alone has {int(dh.n_university)} of the {uni_total} universities mapped in OpenStreetMap.",
     "source": "OpenStreetMap"},
    {"text": f"Literacy (age 7+) ranges from {lhi.literacy_7plus:.1f}% in {lhi.adm2_name} to {llo.literacy_7plus:.1f}% in {llo.adm2_name}.",
     "source": CENSUS},
    {"text": f"{ihi.internet_15plus_pct:.0f}% of adults use the internet in {ihi.adm2_name}, but only {ilo.internet_15plus_pct:.0f}% in {ilo.adm2_name}.",
     "source": CENSUS},
    {"text": f"In {int((d.lit_gap < 0).sum())} of 64 districts women's literacy is higher than men's; the biggest lead is in "
             f"{gap_f.adm2_name} ({-gap_f.lit_gap:.1f} points).", "source": CENSUS},
]}

# ---------------- Culture
whs = wonders[wonders.rule.str.contains("World Heritage")]
eth = top("ethnic_pct", 3)
her_top = top("n_heritage").iloc[0]
A["culture"] = {"title": "Culture Advisor", "facts": [
    {"text": f"Bangladesh has {len(whs)} UNESCO World Heritage Sites: {', '.join(whs.name)}.", "source": "Wikidata"},
    {"text": f"The largest shares of people from ethnic minority groups live in {eth.iloc[0].adm2_name} ({eth.iloc[0].ethnic_pct:.0f}%), "
             f"{eth.iloc[1].adm2_name} ({eth.iloc[1].ethnic_pct:.0f}%) and {eth.iloc[2].adm2_name} ({eth.iloc[2].ethnic_pct:.0f}%).",
     "source": CENSUS},
    {"text": f"{her_top.adm2_name} has the most mapped heritage sites ({int(her_top.n_heritage)} of {int(d.n_heritage.sum())}).",
     "source": "OpenStreetMap"},
    {"text": f"The map has {len(wonders)} wonders, each chosen by a written rule — {int((wonders.kind == 'natural').sum())} natural "
             f"and {int((wonders.kind == 'built').sum())} built.", "source": "docs/CIV_MAPPING.md"},
]}

# ---------------- Infrastructure
br = wonders[wonders.rule.str.contains("bridge", case=False)]
ln = lines.copy()
nat_km = ln[(ln.category == "road") & ln.subtype.isin(["motorway", "trunk"])].length_km.sum()
rail_km = ln[ln.category == "rail"].length_km.sum()
elo = top("elec_grid_pct", asc=True).iloc[0]
A["infrastructure"] = {"title": "Infrastructure Advisor", "facts": [
    {"text": f"The longest bridge over a big river is the {br.iloc[0]['name']} ({br.iloc[0].detail}).", "source": "OpenStreetMap + HydroRIVERS"},
    {"text": f"{len(plants)} power plants are mapped with {plants.capacity_mw.sum():,.0f} MW of known capacity, "
             f"including the {plants[plants.fuel == 'nuclear'].name.iloc[0]}.", "source": "WRI GPPD + OpenStreetMap"},
    {"text": f"OpenStreetMap shows {fmt(nat_km)} km of national highways and {fmt(rail_km)} km of railway.", "source": "OpenStreetMap"},
    {"text": f"In {int((d.elec_grid_pct > 90).sum())} of 64 districts more than 90% of households are on the national grid; "
             f"in {elo.adm2_name} only {elo.elec_grid_pct:.0f}% are.",
     "source": CENSUS},
    {"text": f"OurAirports lists {len(airports)} large or medium airports, {int(airports.international.sum())} of them international "
             f"and {int(airports.scheduled_service.sum())} with scheduled flights.",
     "source": "OurAirports"},
]}

# ---------------- Disaster
lf = storms.landfall_time.notna().sum()
s1 = storms[storms.season >= 1980].sort_values("max_wind_near_bd_kt", ascending=False).iloc[0]
cyc = top("cyclone_count").iloc[0]
fl_land = (land.flood100_frac.fillna(0) * land.area_km2 * land.land_frac).sum() / (land.area_km2 * land.land_frac).sum()
fl = top("flood100_frac").iloc[0]
counts = glide.event.value_counts()
A["disaster"] = {"title": "Disaster Advisor", "facts": [
    {"text": f"{len(storms)} cyclonic storms have come within 150 km since 1960; {lf} made landfall in Bangladesh.",
     "source": "NOAA IBTrACS"},
    {"text": f"The strongest near Bangladesh since 1980 is the {int(s1.season)} {s1['name'].title() if s1['name'] not in ('', 'UNNAMED') else 'cyclone'} "
             f"({s1.max_wind_near_bd_kt:.0f} kt).", "source": "NOAA IBTrACS (IMD winds)"},
    {"text": f"A 1-in-100-year river flood would cover about {100 * fl_land:.0f}% of the land; {fl.adm2_name} is the most exposed "
             f"district ({100 * fl.flood100_frac:.0f}%).", "source": "Copernicus EMS / GloFAS flood hazard"},
    {"text": f"{cyc.adm2_name} sees the most cyclone tracks: on average {cyc.cyclone_count:.0f} storms passed within 100 km of each hex.",
     "source": "NOAA IBTrACS"},
    {"text": f"Since {int(glide.year.min())}, GLIDE lists {int(counts.get('FL', 0))} floods and {int(counts.get('TC', 0))} tropical "
             f"cyclones for Bangladesh.", "source": "GLIDE via HDX"},
]}

# ---------------- Agriculture
crop_nat = (land.lc_crop_frac.fillna(0) * land.area_km2 * land.land_frac).sum() / (land.area_km2 * land.land_frac).sum()
ag = top("emp_agriculture_pct").iloc[0]
nat_ag = pct(d.emp_agriculture.sum(), d.employed.sum())
food = land.groupby("adm2_pcode").food.mean()
fd = d.set_index("adm2_pcode").loc[food.idxmax()]
shrimp = res[res.resource == "Shrimp & fish farms"]
sh_d = land[land.h3.isin(shrimp.h3)].adm2_name.value_counts()
A["agriculture"] = {"title": "Agriculture Advisor", "facts": [
    {"text": f"About {100 * crop_nat:.0f}% of the land is cropland.", "source": "ESA WorldCover 2021"},
    {"text": f"{nat_ag:.0f}% of workers are in agriculture nationally; in {ag.adm2_name} it is {ag.emp_agriculture_pct:.0f}%.",
     "source": CENSUS},
    {"text": f"{fd.adm2_name} has the highest average Food yield of any district ({food.max():.1f} out of 5).",
     "source": "ESA WorldCover (Food = cropland share)"},
    {"text": f"Most mapped shrimp and fish farms are in {sh_d.index[0]}" + (f" and {sh_d.index[1]}" if len(sh_d) > 1 else "") + ".",
     "source": "OpenStreetMap aquaculture"},
    {"text": f"{int((land.terrain == 'char').sum())} hexes are char land — sandy river islands along the Jamuna, Teesta and Padma.",
     "source": "JRC Global Surface Water + WorldCover + HydroRIVERS"},
]}
(PROCESSED / "advisors.json").write_text(json.dumps(A, indent=1, ensure_ascii=False))
for k, v in A.items():
    print(f"## {v['title']}")
    for f in v["facts"]:
        print("  -", f["text"])

# ---------------- upazila table (hex aggregates)
u = land.groupby(["adm3_pcode", "adm3_name", "adm2_name", "adm2_pcode"]).agg(
    hexes=("h3", "size"), area_km2=("area_km2", lambda s: (s * land.loc[s.index, "land_frac"]).sum()),
    pop=("pop", "sum"), ntl_sum=("ntl_sum", "sum"), crop_frac=("lc_crop_frac", "mean"), tree_frac=("lc_tree_frac", "mean"),
    elev_mean=("elev_mean", "mean"), flood100_frac=("flood100_frac", "mean"), cyclone_count=("cyclone_count", "mean"),
    n_university=("n_university", "sum"), n_college=("n_college", "sum"), n_school=("n_school", "sum"),
    n_hospital=("n_hospital", "sum"), n_worship=("n_worship", "sum"), n_factory_garment=("n_factory_garment", "sum"),
    n_heritage=("n_heritage", "sum"), power_mw=("power_mw", "sum"),
    food=("food", "sum"), production=("production", "sum"), gold=("gold", "sum"), science=("science", "sum"),
    culture=("culture", "sum"), faith=("faith", "sum")).reset_index()
u["pop_density_km2"] = u["pop"] / u.area_km2
u.to_parquet(PROCESSED / "upazilas.parquet")
print("upazilas:", len(u))
