# Wheatbelt bird connectivity — feasibility prototype

Scripted (geopandas/networkx/numba) prototype of Maris Lauva's "Accessible Bush model and Connectivity Simulator" (`docs/`), as a cross-check on the QGIS build. Preliminary; guild parameters are placeholders.

## Reports (reports/*.pdf)
01 patch model · 02 graph connectivity (placeholder kernels) · 03 simulator + weak validation · **04 literature evidence** · **05 connectivity with literature gap tolerances**

## Key finding from the literature review
The brief's simulator has a Wheatbelt precedent: Brooker, Brooker & Cale (1999) SEDS, calibrated on banded birds near Kellerberrin (gap tolerance ~60 m Blue-breasted Fairy-wren, >=270 m White-browed Babbler); Huggett et al. (2004) applied it at Buntine-Marchagee (60/120 m). See `literature/references.md`.

## Layout
- `src/wbconn/` patches (DPIRD-005 clip), graph (gap edges, kernels, max-product paths), sim (numba Monte Carlo), model (shared setup)
- `notebooks/*.py` jupytext percent notebooks → `scripts/build_report.sh notebooks/XX.py` → `reports/XX.pdf` (code hidden)
- `literature/` sources (pdf/html/text/abstracts), `dispersal_evidence.csv` (verbatim-checked), `references.md`
- `scripts/make_evidence.py` rebuilds + verifies the evidence table; `scripts/make_species_params.py` builds `data/species_params.csv` (class, gap tolerance low/central/high, evidence tier); `scripts/fetch_lit.py` robots-aware downloader
- `data/raw/` inputs (large gpkg git-ignored); `data/species_guilds.csv` provisional guild assignment

## Data sources (not in git)
- `data/raw/Native_Veg_Extent_DPIRD_005_WA_GDA2020_Public.gpkg`: unzip from `~/Sync/menagerie/birding/wheatbelt/gis/public data/`
- `data/raw/sites.gpkg`: `.../gis/sites/wheatbelt_sites_vera.gpkg`; `data/raw/survey_frequency.csv`: `.../wheatbelt_streamlit/data/SurveyData20260131.csv`

## Run
`uv sync && scripts/build_report.sh notebooks/01_patch_model.py` (then 02, 03). First run builds cached parquet in `data/interim/` (~2 min for 8 km gap edges).
