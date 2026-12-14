# literature/
- `pdf/`, `html/`, `text/`: open-access full texts fetched with `scripts/fetch_lit.py` (robots.txt checked). `text/` is a plain-text rendering used for quote verification.
- `abstracts/`: abstract-level text for paywalled papers (retrieved via publisher/OpenAlex landing pages). Only abstract claims are used from these.
- `dispersal_evidence.csv`: one row per species-level or guild-level numeric/qualitative finding, with a verbatim quote that is machine-checked against the files above (`scripts/check_evidence.py`).
- `references.md`: full reference list keyed by `source_key`.
