# BanglaCiv — project rules

## Goal
BanglaCiv renders Bangladesh as a Civilization-style game map, built entirely from real, public,
citable data. It is inspired by Andrej Karpathy's USA Civ map (https://karpathy.ai/usaciv/), but
for Bangladesh. It is a fun side project that will be shared on Twitter/X and LinkedIn: it should
look great, feel like a game map, and every number on it must come from real, public, citable data.

## Folder layout
```
data/raw/         # untouched downloads (gitignored if large)
data/interim/     # cleaned, per-source
data/processed/   # final hex + city + district tables used by the app
pipeline/         # numbered python scripts: 01_boundaries.py, 02_dem.py ...
tests/            # data sanity tests (pytest)
web/              # static frontend (GitHub Pages)
docs/             # SPEC, DATA_LOG, PROGRESS, CIV_MAPPING, screenshots/
```

## Rules
1. **Never invent data.** If a source cannot be downloaded, log it in `docs/DATA_LOG.md` as FAILED
   and move on. Never fill in numbers by hand or from memory. Hand-curated *lists of names*
   (e.g. which City Corporations exist) must cite an official source in the script comments and
   DATA_LOG.
2. **Everything goes through `pipeline/`.** Every dataset is produced by a numbered script that can
   be re-run from `data/raw/`. No manual edits to files in `data/interim/` or `data/processed/`.
   `make all` rebuilds everything.
3. **After each phase**, update `docs/PROGRESS.md` and commit to git.
4. **Static frontend only.** No backend; `web/` must work when served as plain files from GitHub Pages.
5. `docs/SPEC.md` is the source of truth. Change the spec before changing a design decision.
6. CRS: `EPSG:32646` (UTM 46N) for area/distance math; `EPSG:4326` for the web.
7. Python env: conda env `banglaciv` (`mamba activate banglaciv`). Run scripts from repo root.
8. Downloaded files are untrusted: keep them in `data/raw/<source>/`, never execute anything from there.
9. Religion and similar sensitive data are presented neutrally, as data only, no commentary.
10. No assets, icons, fonts or logos copied from the Civilization games. Original SVGs only.

## Deployment
- Repo: https://github.com/murad-geoAi/banglaciv · Site: https://murad-geoai.github.io/banglaciv/
- Pushing changes under `web/` to `main` redeploys via `.github/workflows/pages.yml`.
- After changing CSS/JS, bump the `?v=` query on the asset links in `web/index.html` (cache-busting).
