# Wheatbelt bird connectivity — feasibility prototype

Scripted (geopandas/networkx/numba) prototype of Maris Lauva's "Accessible Bush model and Connectivity Simulator" (`docs/`), as a cross-check on the QGIS build. Preliminary; guild parameters are placeholders.

## Layout
- `src/wbconn/` patches (DPIRD-005 clip), graph (gap edges, kernels, max-product paths), sim (numba Monte Carlo), model (shared setup)
- `notebooks/*.py` jupytext percent notebooks → `scripts/build_report.sh notebooks/XX.py` → `reports/XX.pdf` (code hidden)
- `data/raw/` inputs (large gpkg git-ignored); `data/species_guilds.csv` provisional guild assignment

## Data sources (not in git)
- `data/raw/Native_Veg_Extent_DPIRD_005_WA_GDA2020_Public.gpkg`: unzip from `~/Sync/menagerie/birding/wheatbelt/gis/public data/`
- `data/raw/sites.gpkg`: `.../gis/sites/wheatbelt_sites_vera.gpkg`; `data/raw/survey_frequency.csv`: `.../wheatbelt_streamlit/data/SurveyData20260131.csv`

## Run
`uv sync && scripts/build_report.sh notebooks/01_patch_model.py` (then 02, 03). First run builds cached parquet in `data/interim/` (~2 min for 8 km gap edges).
