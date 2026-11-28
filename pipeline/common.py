"""Shared paths and helpers for the BanglaCiv pipeline."""
from __future__ import annotations

import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
PROCESSED = ROOT / "data" / "processed"
WEB_DATA = ROOT / "web" / "data"

UTM = "EPSG:32646"
WGS84 = "EPSG:4326"
H3_RES = 6

for d in (RAW, INTERIM, PROCESSED):
    d.mkdir(parents=True, exist_ok=True)

UA = {"User-Agent": "BanglaCiv-data-pipeline/0.1 (open-data research project)"}


def download(url: str, dest: Path, *, timeout: int = 600, force: bool = False) -> Path:
    """Download url to dest (skips if present). Raises on HTTP errors."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0 and not force:
        print(f"[cache] {dest.relative_to(ROOT)}")
        return dest
    print(f"[get] {url}")
    tmp = dest.with_suffix(dest.suffix + ".part")
    with requests.get(url, stream=True, timeout=timeout, headers=UA) as r:
        r.raise_for_status()
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                f.write(chunk)
    tmp.rename(dest)
    print(f"[ok] {dest.relative_to(ROOT)} ({dest.stat().st_size/1e6:.1f} MB)")
    return dest


def log(msg: str) -> None:
    print(msg, file=sys.stderr)
