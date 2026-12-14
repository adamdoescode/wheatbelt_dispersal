"""Build the remnant-patch layer for the study area (sites bbox + ring)."""
from pathlib import Path
import geopandas as gpd
import numpy as np
from shapely.geometry import box

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "data" / "raw"
INTERIM = ROOT / "data" / "interim"
CRS = "EPSG:7850"  # GDA2020 / MGA zone 50 (metres)
RING_M = 20_000


def load_sites():
    s = gpd.read_file(RAW / "sites.gpkg").to_crs(CRS)
    s = s.rename(columns={"Site No": "site_id"})[["site_id", "Location", "geometry"]]
    return s


def study_area(sites):
    minx, miny, maxx, maxy = sites.total_bounds
    return box(minx - RING_M, miny - RING_M, maxx + RING_M, maxy + RING_M)


def build_patches(force=False):
    out = INTERIM / "patches.parquet"
    if out.exists() and not force:
        return gpd.read_parquet(out)
    sites = load_sites()
    area = gpd.GeoSeries([study_area(sites)], crs=CRS).to_crs("EPSG:7844")
    g = gpd.read_file(RAW / "Native_Veg_Extent_DPIRD_005_WA_GDA2020_Public.gpkg",
                      bbox=tuple(area.total_bounds), engine="pyogrio")
    g = g.to_crs(CRS)[["geometry"]]
    g["geometry"] = g.geometry.make_valid()
    g = g.explode(index_parts=False).reset_index(drop=True)
    g = g[g.geom_type == "Polygon"]
    # Clip to the study area; a few source polygons are state-scale artefacts
    g = g[g.intersects(study_area(sites))].copy()
    g["geometry"] = g.geometry.intersection(study_area(sites))
    g = g[(~g.geometry.is_empty) & (g.geom_type.isin(["Polygon", "MultiPolygon"]))]
    g = g.explode(index_parts=False).reset_index(drop=True)
    g["area_ha"] = g.area / 1e4
    g["perim_m"] = g.length
    g.insert(0, "patch_id", np.arange(len(g)))
    INTERIM.mkdir(parents=True, exist_ok=True)
    g.to_parquet(out)
    return g
