"""Sanity checks for the Civ mapping (yields, districts, wonders, resources)."""
import json
from pathlib import Path

import pandas as pd
import pytest

P = Path(__file__).resolve().parents[1] / "data" / "processed"
YIELDS = ["food", "production", "gold", "science", "culture", "faith"]


@pytest.fixture(scope="module")
def cities():
    return pd.read_parquet(P / "cities.parquet").set_index("name")


def districts_of(cities, name):
    return {d["name"] for d in json.loads(cities.loc[name, "districts"])}


def test_chattogram_has_harbor(cities):
    assert "Harbor" in districts_of(cities, "Chattogram")


def test_garment_capital_is_in_the_garment_belt(cities):
    gc = cities[cities.nickname == "Garment Capital"]
    assert len(gc) == 1 and gc.index[0] in {"Gazipur", "Narayanganj", "Dhaka"}


def test_industrial_zones_include_gazipur(cities):
    assert "Industrial Zone" in districts_of(cities, "Gazipur")


def test_every_city_has_tagline_and_yields(cities):
    assert cities.tagline.str.len().gt(0).all()
    assert cities[YIELDS].notna().all().all()


def test_sundarbans_hexes_are_mangrove():
    h = pd.read_parquet(P / "hexes.parquet")
    sb = h[h.adm2_name.isin(["Khulna", "Bagerhat", "Satkhira"]) & (h.lat < 22.3) & h.in_bgd & (h.terrain != "coast")]
    share = (sb.terrain.isin(["mangrove", "river"])).mean()
    assert share > 0.7, share


def test_brief_wonders_selected_by_rules():
    w = set(pd.read_parquet(P / "wonders.parquet").name.str.lower())
    for frag in ["padma bridge", "jamuna", "nuclear", "parliament", "bagerhat", "sundarbans", "lalbagh"]:
        assert any(frag in n for n in w), frag


def test_hex_yields_in_range_and_no_nan_on_land():
    hc = pd.read_parquet(P / "hex_civ.parquet")
    for y in ["food", "production", "science", "culture", "faith"]:
        assert hc[y].between(0, 5).all(), y
    assert hc.gold.dropna().between(0, 5).all()


def test_resources_have_a_source():
    r = pd.read_parquet(P / "resources.parquet")
    assert (r.resource_source.str.len() > 0).all()
    assert {"Natural gas", "Garments", "Shrimp & fish farms"} <= set(r.resource)
