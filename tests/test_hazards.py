"""Sanity checks for hazard layers."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
H = ROOT / "data" / "interim" / "hazards"


def _d():
    return pd.read_parquet(P / "districts.parquet").set_index("adm2_name")


def test_major_storms_present():
    s = pd.read_parquet(H / "cyclone_storms.parquet")
    names = set(s.name.str.upper())
    for n in ["SIDR", "AILA", "AMPHAN", "MOCHA"]:
        assert n in names, n
    # 1970 Bhola cyclone: landfall in Bangladesh in Nov 1970 (needs agency-wind fallback)
    b = s[(s.season == 1970) & s.landfall_time.notna()]
    assert (b.landfall_time.dt.month == 11).any()


def test_coast_more_cyclone_exposed_than_north():
    d = _d()
    coastal = d.loc[["Bhola", "Patuakhali", "Barguna", "Cox's Bazar", "Satkhira"], "cyclone_count"].mean()
    north = d.loc[["Panchagarh", "Thakurgaon", "Dinajpur", "Nilphamari"], "cyclone_count"].mean()
    assert coastal > 2 * north


def test_hills_less_flood_prone_than_floodplain():
    d = _d()
    hills = d.loc[["Bandarban", "Rangamati", "Khagrachhari"], "flood100_frac"].mean()
    plain = d.loc[["Sirajganj", "Manikganj", "Gopalganj"], "flood100_frac"].mean()
    assert plain > 0.8 and hills < 0.2


def test_hazard_lenses_no_nan():
    h = pd.read_parquet(P / "hexes.parquet")
    h = h[h.in_bgd]
    for c in ["flood100_frac", "cyclone_count", "quakes_100km", "elev_mean"]:
        assert h[c].notna().all(), c
