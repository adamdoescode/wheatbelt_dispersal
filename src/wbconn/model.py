"""Shared model setup: filtered patches, site->patch snapping, haven selection."""
import numpy as np, pandas as pd, geopandas as gpd
from .patches import build_patches, load_sites, ROOT

MIN_AREA_HA = 1.0
HAVEN_HA = 5_000.0
SNAP_M = 500.0


def load_model():
    p = build_patches()
    p = p[p.area_ha >= MIN_AREA_HA].reset_index(drop=True)
    p["node"] = np.arange(len(p))
    cen = p.geometry.centroid
    p["cx"], p["cy"] = cen.x.values, cen.y.values
    s = load_sites()
    s["site_id"] = s.site_id.str.strip()
    j = gpd.sjoin_nearest(s, p[["node", "area_ha", "geometry"]], max_distance=SNAP_M,
                          distance_col="snap_m", how="left")
    j = j.drop_duplicates("site_id").reset_index(drop=True)
    havens = p.index[p.area_ha >= HAVEN_HA].values
    return p, j, havens


def guild_table():
    g = pd.read_csv(ROOT / "data" / "species_guilds.csv")
    return g[["guild", "species"]]


def site_guild_metrics():
    d = pd.read_csv(ROOT / "data" / "raw" / "survey_frequency.csv")
    d["site_id"] = d.Site_ID.str.strip()
    d = d.merge(guild_table(), left_on="common_name", right_on="species")
    m = d.groupby(["site_id", "guild"]).Frequency.sum().unstack(fill_value=0)
    m["n_surveys"] = d.groupby("site_id").Total_Surveys.first()
    m["richness_all"] = d.groupby("site_id").common_name.nunique()
    return m
