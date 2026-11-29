"""Phase 9 spot check: 10 random districts, processed values vs independent source tables.

Independent sources (not the merged HDX sheet the pipeline reads):
  - population: BBS PHC 2022 report PDF, Table A-1.1
  - literacy 7+: BBS PHC 2022 report PDF, Table A-1.7
  - grid electricity: HDX workbook, separate sheet " Main Source of Electricity "
  - internet 15+: HDX workbook, separate sheet "Internet User"
  - hex population: sum of map hexes assigned to the district (should be close to census)
Run:  mamba run -n banglaciv python tests/spot_check.py   (prints a markdown table)
"""
import re
from pathlib import Path

import pandas as pd
import pdfplumber

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw" / "census2022"
d = pd.read_parquet(ROOT / "data" / "processed" / "districts.parquet")
hx = pd.read_parquet(ROOT / "data" / "processed" / "hexes.parquet")
sample = d.sample(10, random_state=2026).sort_values("adm2_name")

norm = lambda s: re.sub(r"[^a-z]", "", s.lower()).replace("chapainababganj", "chapainawabganj") \
    .replace("kishoreganj", "kishoregonj").replace("coxsbazar", "coxsbazar")[:7]  # noqa: E731


def pdf_table(pages, ncols):
    rows = {}
    with pdfplumber.open(RAW / "bbs_phc2022_report.pdf") as pdf:
        for pg in pages:
            for line in (pdf.pages[pg].extract_text() or "").splitlines():
                m = re.match(r"^([A-Z][A-Za-z’' ]+?)\s+([\d.,]+)(\s+[\d.,]+){%d,}$" % (ncols - 1), line.strip())
                if m:
                    rows.setdefault(norm(m.group(1).replace("’", "'")), []).append(float(m.group(2).replace(",", "")))
    return rows  # name -> list of values (division row first, district row last when names repeat)


pop_pdf = pdf_table([37, 38], 6)
lit_pdf = pdf_table([48, 49, 50], 3)
wb = RAW / "bbs_census2022_admin02.xlsx"
ele = pd.read_excel(wb, sheet_name=" Main Source of Electricity ")
net = pd.read_excel(wb, sheet_name="Internet User")
ele_i = {norm(str(k)): v for k, v in zip(ele.District, ele["National Grid_%"])}
net_i = {norm(str(k)): v for k, v in zip(net.District, net["Inernet_Total_15 year+"])}
hexpop = hx[hx.in_bgd].groupby("adm2_pcode")["pop"].sum()

lines = ["| District | Population (pipeline) | BBS PDF A-1.1 | Δ | Literacy (pipeline / PDF A-1.7) | Grid electricity (pipeline / own sheet) | Internet 15+ (pipeline / own sheet) | Hex pop vs census |",
         "|---|---|---|---|---|---|---|---|"]
worst = 0.0
for _, r in sample.iterrows():
    k = norm(r.adm2_name)
    pp = pop_pdf.get(k, [None])[-1]
    lp = lit_pdf.get(k, [None])[-1]
    ev, nv = ele_i.get(k), net_i.get(k)
    dp = (r.pop_total / pp - 1) if pp else float("nan")
    worst = max(worst, abs(dp) if pp else 0)
    hp = hexpop.get(r.adm2_pcode, float("nan")) / r.pop_total - 1
    lines.append(f"| {r.adm2_name} | {r.pop_total:,.0f} | {pp:,.0f} | {dp:+.3%} | {r.literacy_7plus:.2f} / {lp} | "
                 f"{r.elec_grid_pct:.2f} / {ev} | {r.internet_15plus_pct:.2f} / {nv} | {hp:+.1%} |")
print("\n".join(lines))
print(f"\nMax population difference vs PDF: {worst:.3%}")
