# Wheatbelt bird connectivity — feasibility prototype

Scripted (geopandas/networkx/numba) prototype of Maris Lauva's "Accessible Bush model and Connectivity Simulator" (`docs/`), as a cross-check on the QGIS build. Preliminary; guild parameters are placeholders.

## Reports (PDF)
| # | Report | Content |
|---|---|---|
| 01 | [Patch model](reports/01_patch_model.pdf) | DPIRD native vegetation → patches, havens, site snapping |
| 02 | [Connectivity graph](reports/02_connectivity_graph.pdf) | Placeholder-kernel graph, best routes, stepping stones, sensitivity |
| 03 | [Simulator & validation](reports/03_simulator_validation.pdf) | Monte Carlo trip simulator vs analytic; weak check against survey data |
| 04 | [Literature evidence](reports/04_literature_evidence.pdf) | Dispersal/gap-tolerance evidence by species, parameter classes, coverage |
| 05 | [Literature-informed connectivity](reports/05_literature_informed_connectivity.pdf) | Connectivity re-run with published gap tolerances |
| 06 | [Birdata QA & ingestion](reports/06_birdata_qa_ingestion.pdf) | Full Birdata export (423 surveys, 1980–Oct 2026): QA checks, embedded/replicate surveys, taxonomy vs Working List v4, Birdata vetting/count/taxonomy rules |
| 07 | [Survey statistics](reports/07_survey_statistics.pdf) | Top species, rarity/occupancy, richness & Chao2, 2 ha vs 500 m comparison, recommended analysis approach |

All preliminary; guild/class assignments are provisional and need expert review.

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
- `data/raw/sites.gpkg`: `.../gis/sites/wheatbelt_sites_vera.gpkg`; `data/raw/survey_frequency.csv`: `.../wheatbelt_streamlit/data/SurveyData20260131.csv` (Jan 2026 aggregate; still used by notebooks 03/05)
- `data/raw/Birdata.xlsm`: full Birdata export (Power Query of `qry_Bird_Source_Access`, data to 7 Oct 2026). Survey-level records are **not** committed (public repo, sensitive species). `uv run python scripts/ingest_birdata.py` writes `data/interim/birdata_*.parquet` (local) and the committed aggregates `data/derived/site_species_reporting_rate.csv` and `site_survey_effort.csv`. It also re-verifies `docs/birdata_process_evidence.csv` quotes against `literature/text/birdata/` (git-ignored local copies) and the species names against Working List v4 (ALA dr20514).

## Run
`uv sync && scripts/build_report.sh notebooks/01_patch_model.py` (then 02, 03). First run builds cached parquet in `data/interim/` (~2 min for 8 km gap edges).

## Literature
Third-party full texts are **not** redistributed in this repo (`literature/{pdf,html,text,abstracts}` are git-ignored). `literature/references.md` lists every source and `literature/dispersal_evidence.csv` holds short verbatim quotes with source keys. To rebuild the local copies of the open-access items: `scripts/fetch_all_literature.sh && uv run python scripts/make_evidence.py` (paywalled items are abstract-only).
