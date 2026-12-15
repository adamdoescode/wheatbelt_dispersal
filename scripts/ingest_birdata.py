"""Ingest data/raw/Birdata.xlsm -> data/interim/*.parquet (local) + data/derived/*.csv (committed aggregates).

Also verifies every quote in docs/birdata_process_evidence.csv against the locally saved source text
(literature/text/birdata/*.md, git-ignored) and checks species names against BirdLife's Working List v4
(ALA species list dr20514, saved as literature/text/birdata/ala_dr20514_wlab4.json).

Usage: uv run python scripts/ingest_birdata.py
"""
import json
import re
import sys
from pathlib import Path

import pandas as pd

from wbconn import birdata as B

ROOT = B.ROOT
LIT = ROOT / "literature" / "text" / "birdata"


def norm(s):
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"').replace("\u00a0", " ")
    s = re.sub(r"\s+", " ", s)
    return re.sub(r"\(\s+", "(", re.sub(r"\s+([;:,.)])", r"\1", s))


def verify_evidence():
    ev = pd.read_csv(ROOT / "docs" / "birdata_process_evidence.csv")
    bad = []
    for _, r in ev.iterrows():
        p = LIT / f"{r.source_key}.md"
        if not p.exists():
            print(f"  warning: {p.name} not available locally (git-ignored); quote not re-checked")
        elif norm(r.quote) not in norm(p.read_text()):
            bad.append((r.source_key, r.quote[:60]))
    return len(ev), bad


def wlab4_names():
    p = LIT / "ala_dr20514_wlab4.json"
    if not p.exists():
        return None
    names = set()
    for it in json.loads(p.read_text()):
        k = {d["key"]: d["value"] for d in it["kvpValues"]}
        names |= {n for n in (it.get("commonName"), k.get("Birdlife_Common_Name")) if n}
    return names


def main():
    rec, site_sum, res_sum = B.load_workbook()
    unknown = sorted(set(rec.survey_type) - set(B.METHOD))
    if unknown:
        sys.exit(f"Unmapped survey types: {unknown}")
    sv = B.surveys(rec)
    B.INTERIM.mkdir(parents=True, exist_ok=True)
    B.DERIVED.mkdir(parents=True, exist_ok=True)
    rec.to_parquet(B.INTERIM / "birdata_records.parquet", index=False)
    sv.to_parquet(B.INTERIM / "birdata_surveys.parquet", index=False)
    site_sum.to_parquet(B.INTERIM / "birdata_site_summary.parquet", index=False)
    res_sum.to_parquet(B.INTERIM / "birdata_reserve_summary.parquet", index=False)

    # Committed aggregates: no survey IDs, dates or counts per survey.
    det = B.detection_table(rec, sv)
    lo, hi = B.wilson(det.detections, det.surveys)
    det = det.assign(rate_lo=lo.round(4), rate_hi=hi.round(4), rate=det.rate.round(4))
    det.sort_values(["Site_ID", "method", "common_name"]).to_csv(B.DERIVED / "site_species_reporting_rate.csv", index=False)
    eff = (sv.groupby(["Site_ID", "Reserve_ID", "method", "era"]).size().rename("surveys").reset_index())
    eff.to_csv(B.DERIVED / "site_survey_effort.csv", index=False)

    n, bad = verify_evidence()
    names = wlab4_names()
    sp = sorted(rec.common_name.dropna().unique())
    not_wl = [s for s in sp if names is not None and s not in names]
    print(f"records={len(rec)} surveys={len(sv)} sites={sv.Site_ID.nunique()} species={len(sp)}")
    print(f"evidence quotes verified: {n - len(bad)}/{n}")
    for b in bad:
        print("  UNVERIFIED:", b)
    print("names not in WLAB v4:", not_wl if names is not None else "(list not available)")
    if bad:
        sys.exit(1)


if __name__ == "__main__":
    main()
