"""07 — BBS Population and Housing Census 2022, district (adm2) indicators.

Source: "Bangladesh : Population and Housing Census Dataset" (UN in Bangladesh, CC0), collated
from the BBS final PHC 2022 report. https://data.humdata.org/dataset/populationa-and-housing-census-dataset
Join key: adm2_pcode = "BD" + Division_Geocode(2) + District_Geocode(2), which matches COD-AB.

DATA QUALITY FIX (found 2026-11-28): in the HDX file, the first block of columns (Household_Total,
Population_Total, slum/floating, "Type of Dwelling" and "Type of Household" sheets) is mis-aligned
for 6 districts: Cumilla <-> Cox's Bazar are swapped, and Chapainawabganj/Joypurhat/Naogaon/Natore
are rotated. All later sheets (urban/rural, religion, literacy, ...) are correctly aligned
(religion counts and urban+rural add up to the true total; literacy matches the BBS PDF annex
to within 0.25 points). So we take population from urban+rural and households from
"Household by Type of Dwelling", drop the mis-aligned block, and validate every district against
BBS PHC 2022 report Table A-1.1 (parsed from the official PDF).

Output: data/interim/census/district_census.parquet (one row per district, clean column names)
"""
import pandas as pd

from common import INTERIM, RAW, download

URL = ("https://data.humdata.org/dataset/a6fedebe-72fe-4fc2-8657-1580acfa32c6/resource/"
       "72eaaa6c-6a30-4efd-bad9-02133b316ea8/download/"
       "bangladesh_bbs_population-and-housing-census-dataset_2022_admin-02.xlsx")
xlsx = download(URL, RAW / "census2022" / "bbs_census2022_admin02.xlsx")
d = pd.read_excel(xlsx, sheet_name="Merged_All_Table")
d.columns = [" ".join(str(c).split()) for c in d.columns]  # collapse embedded newlines/spaces

# clean name -> exact source column
COLS = {
    "households": "Household by Type of Dwelling_# of HH",
    "pop_urban": "Population by Sex, Dist & Loca_Population_Urban_Total_#",
    "pop_rural": "Population by Sex, Dist & Loca_Population_rural_Total_#",
    "pop_growth_pct": "Population Growth Rate, Sex Rat_Overall_Avg_Population Growth",
    "sex_ratio": "Population Growth Rate, Sex Rat_Overall_Sex_Ratio",
    "rel_muslim": "Population by Religion, Sex_# Total_Muslim",
    "rel_hindu": "Population by Religion, Sex_# Total_Hindu",
    "rel_christian": "Population by Religion, Sex_# Total_Christian",
    "rel_buddhist": "Population by Religion, Sex_# Total_Buddhist",
    "rel_other": "Population by Religion, Sex_# Total_Others",
    "literacy_7plus": "Literacy Rate_7year+_Overall",
    "literacy_7plus_male": "Literacy Rate_7year+_Male",
    "literacy_7plus_female": "Literacy Rate_7year+_Female",
    "employed": "Total_Employed_Population_#",
    "emp_agriculture": "Employed Population by Sector_Total_Agriculture_#",
    "emp_industry": "Employed Population by Sector_Total_Industry_#",
    "emp_service": "Employed Population by Sector_Total_Service_#",
    "neet_15_24_pct": "15-24 Years NEET_%_Overall",
    "mobile_15plus_pct": "%_Mobile Phone_Total_15 year+",
    "internet_15plus_pct": "%_Inernet_Total_15 year+",
    "fin_account_pct": "%_Have financial account_Overall",
    "mobile_bank_pct": "%_Mobile Bank Account_Overall",
    "ethnic_pop": "# Overall_Ethnic Population",
    "elec_grid_pct": "Main Source of Electricity_National Grid_%",
    "elec_solar_pct": "Main Source of Electricity_Solar Power_%",
    "elec_none_pct": "Main Source of Electricity_No Electricity Connection_%",
    "water_tap_pct": "Main Source of Drinking Water_Tap/pipe (Supply)_%",
    "water_tubewell_pct": "Main Source of Drinking Water_Tube-well (Deep/Shallow)_%",
    "toilet_flush_pct": "Toilet Facilities_Safe Disposal with Flushing/ Pouring Water_%",
    "house_pucca_pct": "Household by Structure_Pucca_%",
    "house_kancha_pct": "Household by Structure_Kancha_%",
    "cook_lpg_pct": "Main Source of Cooking Fuel_ LP Gas_%",
    "cook_gas_supply_pct": "Main Source of Cooking Fuel_Supply Gas_%",
    "remittance_hh": "Foreign Remittance Recipient_Total_HH #",
    "hh_size": "Number of Person & Avg HH Size_Average Household Size",
}
missing = [v for v in COLS.values() if v not in d.columns]
assert not missing, f"columns not found: {missing}"

out = pd.DataFrame({
    "adm2_pcode": "BD" + d.Division_Geocode.astype(int).astype(str).str.zfill(2)
                  + d.District_Geocode.astype(int).astype(str).str.zfill(2),
    "district_bbs": d.District.str.strip(),
    "division_bbs": d.Division.str.strip(),
})
for k, v in COLS.items():
    out[k] = pd.to_numeric(d[v].astype(str).str.replace(",", "").str.replace("%", "").str.strip(),
                           errors="coerce")

out["pop_total"] = out.pop_urban + out.pop_rural

# derived shares (all from the same table)
rel = ["rel_muslim", "rel_hindu", "rel_christian", "rel_buddhist", "rel_other"]
relsum = out[rel].sum(axis=1)
for r in rel:
    out[r + "_pct"] = 100 * out[r] / relsum
for s in ["emp_agriculture", "emp_industry", "emp_service"]:
    out[s + "_pct"] = 100 * out[s] / out["employed"]
out["urban_pct"] = 100 * out.pop_urban / out.pop_total
out["remittance_hh_pct"] = 100 * out.remittance_hh / out.households
out["ethnic_pct"] = 100 * out.ethnic_pop / out.pop_total

assert len(out) == 64 and out.adm2_pcode.is_unique

# ---- validation ----
relsum_ratio = relsum / out.pop_total
assert relsum_ratio.between(0.99, 1.01).all(), relsum_ratio.describe()
hh_check = out.households * out.hh_size / out.pop_total
assert hh_check.between(0.9, 1.1).all(), out.loc[~hh_check.between(0.9, 1.1), "district_bbs"]
# against BBS PHC 2022 report, Table A-1.1 (official PDF; preliminary-report figures)
import re
import pdfplumber
PDF_URL = ("https://objectstorage.ap-dcc-gazipur-1.oraclecloud15.com/n/axvjbnqprylg/b/V2Ministry/o/"
           "office-bbs/2024/12/d9d2c443940a4f1fb6045854688eb6db.pdf")
pdf_path = download(PDF_URL, RAW / "census2022" / "bbs_phc2022_report.pdf")
rows = []
with pdfplumber.open(pdf_path) as pdf:
    for pg in range(len(pdf.pages)):
        t = pdf.pages[pg].extract_text() or ""
        if "Table A-1.1" in t or (pg > 0 and "Table A-1.1" in (pdf.pages[pg - 1].extract_text() or "")
                                  and "Table A-1.2" not in t):
            for line in t.splitlines():
                m = re.match(r"^([A-Z][A-Za-z’' ]+?)\s+([\d,]{6,})\s+[\d,]+\s+[\d,]+\s+[\d,]+\s+[\d,]+\s+[\d.]+$",
                             line.strip())
                if m:
                    rows.append(int(m.group(2).replace(",", "")))
pdf_pops = pd.Series(rows)
nearest = out.pop_total.map(lambda v: (pdf_pops - v).abs().min() / v)
assert (nearest < 0.002).all(), out.assign(err=nearest).sort_values("err").tail()
print(f"validated vs BBS PDF Table A-1.1: max rel diff {nearest.max():.4%} over {len(out)} districts")
nan_cols = out.columns[out.isna().any()].tolist()
print("rows:", len(out), " total pop:", int(out.pop_total.sum()), " cols with NaN:", nan_cols)
(INTERIM / "census").mkdir(parents=True, exist_ok=True)
out.to_parquet(INTERIM / "census" / "district_census.parquet")
print(out[["district_bbs", "pop_total", "literacy_7plus", "elec_grid_pct", "internet_15plus_pct",
           "emp_industry_pct"]].sort_values("pop_total", ascending=False).head(5).to_string())
