"""Checks on the exported web data (what the map actually shows)."""
import json
from pathlib import Path

import pandas as pd
import pytest

W = Path(__file__).resolve().parents[1] / "web" / "data"
P = Path(__file__).resolve().parents[1] / "data" / "processed"
HEX_LENS_FIELDS = ["pop_density_km2", "food", "production", "gold", "science", "culture", "faith",
                   "n_factory_garment", "power_mw", "flood100_frac", "cyclone_count", "quakes_100km", "elev_mean"]
DISTRICT_LENS_FIELDS = ["literacy_7plus", "elec_grid_pct", "internet_15plus_pct", "urban_pct", "emp_industry_pct"]


@pytest.fixture(scope="module")
def hexes():
    return pd.DataFrame(json.loads((W / "hexes.json").read_text()))


def test_hex_lenses_are_numbers_or_explicit_no_data(hexes):
    land = hexes[hexes.adm2_pcode.notna()]
    assert len(land) == 4072
    for f in HEX_LENS_FIELDS:
        vals = land[f]
        assert vals.map(lambda v: v is None or isinstance(v, (int, float))).all(), f
        missing = vals.isna().mean()
        # only night lights (Gold) may have gaps: coastal hexes outside the VIIRS raster -> shown as "no data"
        assert missing == 0 or (f == "gold" and missing < 0.02), (f, missing)


def test_district_lenses_complete():
    gj = json.loads((W / "districts.geojson").read_text())
    assert len(gj["features"]) == 64
    for feat in gj["features"]:
        for f in DISTRICT_LENS_FIELDS:
            assert isinstance(feat["properties"][f], (int, float)), (feat["properties"]["adm2_name"], f)


def test_dhaka_top_city_by_population_and_night_lights():
    c = pd.read_parquet(P / "cities.parquet")
    assert c.sort_values("pop").iloc[-1]["name"] == "Dhaka"
    assert c.sort_values("w_ntl_sum").iloc[-1]["name"] == "Dhaka"


def test_sources_table_parsed_from_data_log():
    s = json.loads((W / "sources.json").read_text())
    assert len(s) >= 25
    assert all(r["url"].startswith("http") for r in s)


def test_advisor_facts_have_sources():
    a = json.loads((W / "advisors.json").read_text())
    assert len(a) == 6
    for adv in a.values():
        assert 3 <= len(adv["facts"]) <= 5
        assert all(f["source"] for f in adv["facts"])
