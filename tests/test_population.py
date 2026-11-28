"""Sanity checks for population, census and cities (run: make test)."""
from pathlib import Path

import pandas as pd
import pytest

P = Path(__file__).resolve().parents[1] / "data" / "processed"
CENSUS_TOTAL_2022 = 165_158_616  # BBS PHC 2022 national enumerated population


@pytest.fixture(scope="module")
def hexes():
    return pd.read_parquet(P / "hexes.parquet")


@pytest.fixture(scope="module")
def districts():
    return pd.read_parquet(P / "districts.parquet")


@pytest.fixture(scope="module")
def cities():
    return pd.read_parquet(P / "cities.parquet")


def test_hex_population_matches_census(hexes):
    total = hexes.loc[hexes.in_bgd, "pop"].sum()
    assert abs(total / CENSUS_TOTAL_2022 - 1) < 0.01


def test_hex_population_sums_to_each_district(hexes, districts):
    by = hexes[hexes.in_bgd].groupby("adm2_pcode")["pop"].sum()
    d = districts.set_index("adm2_pcode").pop_total
    # hexes are assigned to the district of largest overlap, so allow edge spill-over
    rel = (by.reindex(d.index) / d - 1).abs()
    assert rel.median() < 0.05, rel.sort_values().tail()


def test_no_population_outside_bangladesh(hexes):
    assert hexes.loc[~hexes.in_bgd, "pop"].fillna(0).sum() == 0


def test_64_districts_complete(districts):
    assert len(districts) == 64
    for c in ["pop_total", "literacy_7plus", "elec_grid_pct", "internet_15plus_pct", "emp_industry_pct"]:
        assert districts[c].notna().all(), c


def test_known_swapped_rows_fixed(districts):
    # HDX source had Cumilla/Cox's Bazar swapped in its first column block
    d = districts.set_index("adm2_name").pop_total
    assert d["Cumilla"] > d["Cox's Bazar"]
    assert d["Cumilla"] > 6_000_000


def test_cities(cities):
    assert len(cities) == 64
    assert (cities.kind == "capital").sum() == 1
    assert (cities.kind == "major").sum() == 10  # 12 City Corporations, Dhaka N+S shown as one
    top = cities.sort_values("pop", ascending=False).iloc[0]
    assert top["name"] == "Dhaka" and top.kind == "capital"


def test_dhaka_densest_district(districts):
    assert districts.sort_values("pop_density_km2").iloc[-1].adm2_name == "Dhaka"
