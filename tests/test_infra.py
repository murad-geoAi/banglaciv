"""Sanity checks for economy & infrastructure layers."""
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "data" / "processed"
I = ROOT / "data" / "interim" / "infra"


@pytest.fixture(scope="module")
def districts():
    return pd.read_parquet(P / "districts.parquet").set_index("adm2_name")


def test_dhaka_brightest_district(districts):
    assert districts.ntl_sum.idxmax() == "Dhaka"


def test_garment_belt_tops_factory_counts(districts):
    top3 = set(districts.n_factory_garment.nlargest(3).index)
    assert {"Gazipur", "Dhaka"} <= top3  # Dhaka district includes Savar/Ashulia
    assert districts.loc["Narayanganj", "n_factory_garment"] >= districts.n_factory_garment.quantile(0.9)


def test_chattogram_has_most_port_features(districts):
    assert districts.n_port.idxmax() == "Chattogram"


def test_dhaka_most_universities(districts):
    assert districts.n_university.idxmax() == "Dhaka"


def test_rooppur_nuclear_present():
    plants = pd.read_parquet(I / "power_plants.parquet")
    assert (plants.fuel == "nuclear").any()


def test_three_international_airports():
    a = pd.read_parquet(I / "airports.parquet")
    assert set(a[a.international].iata) == {"DAC", "CGP", "ZYL"}


def test_hex_infra_no_nan_counts():
    h = pd.read_parquet(P / "hexes.parquet")
    h = h[h.in_bgd]
    for c in ["n_worship", "n_factory_garment", "n_university", "km_road_national"]:
        assert h[c].notna().all(), c
