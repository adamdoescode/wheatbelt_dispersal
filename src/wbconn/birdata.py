"""Birdata export (Birdata.xlsm) loading, method mapping and QA helpers.

The workbook is a Power Query export (`qry_Bird_Source_Access`) with three tables:
`Selected_Fields` (survey x species records), `Site_Summary`, `tbl_Bird_Reserve_Summary`.
Raw survey-level records stay local (data/raw is git-ignored); only aggregates are committed.
"""
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw" / "Birdata.xlsm"
INTERIM = ROOT / "data" / "interim"
DERIVED = ROOT / "data" / "derived"

METHOD = {
    "2ha, 20 minute search": "2ha",
    "500m area search": "500m",
    "5km area search": "5km",
    "Incidental search": "incidental",
    "Fixed route search": "fixed_route",
}
STANDARD = ["2ha", "500m"]
# Birdata "spp" options: used when similar species cannot be separated (Birdata FAQ).
AGGREGATE_TAXA = {
    "Black-Cockatoo spp": "any black-cockatoo",
    "White-tailed Black-Cockatoo spp": "Carnaby's or Baudin's Black-Cockatoo",
    "Corella spp": "Little / Western / Long-billed Corella",
    "Crow & Raven spp": "Australian Raven / Little Crow (wheatbelt)",
}
MODERN_FROM = pd.Timestamp("2024-01-01")


def load_workbook(path=RAW):
    x = pd.read_excel(path, sheet_name=None)
    rec = x["Selected_Fields"].copy()
    rec["start_date"] = pd.to_datetime(rec["start_date"])
    rec["method"] = rec["survey_type"].map(METHOD)
    return rec, x["Site_Summary"].copy(), x["tbl_Bird_Reserve_Summary"].copy()


def surveys(rec):
    """One row per survey: site, date, method, n species, embedded-pair flag."""
    sv = (rec.groupby("survey_id")
          .agg(Site_ID=("Site_ID", "first"), Reserve_ID=("Reserve_ID", "first"),
               start_date=("start_date", "first"), survey_type=("survey_type", "first"),
               method=("method", "first"), n_species=("common_name", lambda s: s.notna().sum()),
               n_count_missing=("individual_count", lambda s: s.isna().sum()))
          .reset_index())
    sv["era"] = np.where(sv.start_date >= MODERN_FROM, "2024+", "pre-2024")
    sv["year"] = sv.start_date.dt.year
    sv["month"] = sv.start_date.dt.month
    # Embedded survey = a 2 ha search inside a 500 m search at the same site on the same day.
    day = sv.groupby(["Site_ID", "start_date"]).method.agg(lambda m: {"2ha", "500m"} <= set(m))
    sv = sv.merge(day.rename("embedded_day").reset_index(), on=["Site_ID", "start_date"])
    return sv


def embedded_pairs(rec, sv):
    """Site-days with exactly one 2 ha and one 500 m survey; compare species lists."""
    rows = []
    for (site, d), g in sv.groupby(["Site_ID", "start_date"]):
        m = list(g.method)
        if m.count("2ha") != 1 or m.count("500m") != 1:
            continue
        i2 = g.loc[g.method == "2ha", "survey_id"].iloc[0]
        i5 = g.loc[g.method == "500m", "survey_id"].iloc[0]
        a = set(rec.loc[rec.survey_id == i2, "common_name"].dropna())
        b = set(rec.loc[rec.survey_id == i5, "common_name"].dropna())
        rows.append(dict(Site_ID=site, start_date=d, id_2ha=i2, id_500m=i5, n_2ha=len(a), n_500m=len(b),
                         shared=len(a & b), only_2ha=len(a - b), only_500m=len(b - a),
                         nested=a <= b, id_gap=abs(int(i5) - int(i2))))
    return pd.DataFrame(rows)


def detection_table(rec, sv, methods=STANDARD, era=None):
    """Site x species x method: surveys, detections, reporting rate (detections/surveys)."""
    s = sv[sv.method.isin(methods)]
    if era:
        s = s[s.era == era]
    eff = s.groupby(["Site_ID", "method"]).size().rename("surveys")
    r = rec[rec.survey_id.isin(s.survey_id) & rec.common_name.notna()]
    det = r.groupby(["Site_ID", "common_name", "method"]).survey_id.nunique().rename("detections")
    det = det.reset_index().merge(eff.reset_index(), on=["Site_ID", "method"])
    det["rate"] = det.detections / det.surveys
    return det


def wilson(k, n, z=1.96):
    k, n = np.asarray(k, float), np.asarray(n, float)
    p = np.where(n > 0, k / np.maximum(n, 1), np.nan)
    den = 1 + z**2 / n
    c = (p + z**2 / (2 * n)) / den
    h = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / den
    return c - h, c + h


def recompute_site_summary(rec, sv):
    """Recompute Site_Summary 2HA/500m/All columns from raw records."""
    out = []
    eff = sv.groupby(["Site_ID", "method"]).size().unstack(fill_value=0)
    eff_all = sv.groupby("Site_ID").size()
    r = rec[rec.common_name.notna()].merge(sv[["survey_id"]], on="survey_id")
    seen = r.groupby(["Site_ID", "common_name", "method"]).survey_id.nunique().unstack(fill_value=0)
    seen_all = r.groupby(["Site_ID", "common_name"]).survey_id.nunique()
    for (site, sp), row in seen.iterrows():
        out.append({"Site_ID": site, "common_name": sp,
                    "2HA_Surveys": eff.loc[site].get("2ha", 0), "2HA_Times_Seen": row.get("2ha", 0),
                    "500m_Surveys": eff.loc[site].get("500m", 0), "500m_Times_Seen": row.get("500m", 0),
                    "All_Surveys": eff_all[site], "All_Times_Seen": seen_all[(site, sp)]})
    return pd.DataFrame(out)


def load_interim():
    rec = pd.read_parquet(INTERIM / "birdata_records.parquet")
    sv = pd.read_parquet(INTERIM / "birdata_surveys.parquet")
    return rec, sv
