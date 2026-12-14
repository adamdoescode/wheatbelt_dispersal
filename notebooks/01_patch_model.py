# %% [markdown]
# # 01 · Accessible Bush model: data and feasibility
# Can the WA Government native-vegetation layer be turned into a patch network at study-area scale with scripted tooling (no GUI steps)?
# *Preliminary — assumptions flagged; not for citation.*

# %% tags=["remove_input"]
import numpy as np, pandas as pd, matplotlib.pyplot as plt, geopandas as gpd, time
from wbconn.patches import build_patches, load_sites, study_area, CRS
from wbconn.model import load_model, MIN_AREA_HA, HAVEN_HA
plt.rcParams.update({"figure.dpi": 110, "font.size": 9})
raw = build_patches()
p, sites, havens = load_model()
area = study_area(load_sites())

# %% [markdown]
# ## Inputs
# DPIRD-005 Native Vegetation Extent (367k polygons statewide), clipped to the survey-site bounding box + 20 km ring, and the 17 WAWB survey sites.

# %% tags=["remove_input"]
tot = area.area / 1e4
tbl = pd.DataFrame({"value": {
    "Study box (Mha)": f"{tot/1e6:.2f}",
    "Remnant polygons": f"{len(raw):,}",
    "Native veg (Mha)": f"{raw.area_ha.sum()/1e6:.2f}",
    "Cover (%)": f"{100*raw.area_ha.sum()/tot:.0f}",
    f"Patches ≥{MIN_AREA_HA:g} ha": f"{len(p):,}",
    "Area retained (%)": f"{100*p.area_ha.sum()/raw.area_ha.sum():.1f}",
    f"Havens ≥{HAVEN_HA:g} ha": f"{len(havens)}",
}})
tbl

# %% tags=["remove_input"]
fig, ax = plt.subplots(1, 2, figsize=(10, 4.6), gridspec_kw={"width_ratios": [1.5, 1]})
p.plot(ax=ax[0], color="#9bc59d", linewidth=0)
p.loc[havens].plot(ax=ax[0], color="#1b6b3a", linewidth=0)
sites.plot(ax=ax[0], color="#d62728", markersize=14, zorder=5)
ax[0].set_title("Remnant patches (light), havens (dark), survey sites (red)")
ax[0].set_aspect("equal"); ax[0].set_xlabel("Easting (m, MGA50)"); ax[0].set_ylabel("Northing (m)")
a = p.area_ha.values
bins = np.logspace(0, 6, 40)
ax[1].hist(a, bins=bins, color="#4c7"); ax[1].set_xscale("log"); ax[1].set_yscale("log")
ax[1].axvline(HAVEN_HA, color="k", ls="--"); ax[1].text(HAVEN_HA * 1.2, ax[1].get_ylim()[1] / 3, "haven\nthreshold", fontsize=8)
ax[1].set_xlabel("Patch area (ha)"); ax[1].set_ylabel("Patches"); ax[1].set_title("Patch size distribution")
plt.tight_layout(); plt.show()

# %% [markdown]
# ## Site snapping
# Each survey site is matched to the nearest remnant patch within 500 m (the 500 m buffer already used in the existing QGIS project).

# %% tags=["remove_input"]
s = sites[["site_id", "Location", "node", "area_ha", "snap_m"]].copy()
s["area_ha"] = s.area_ha.round(1); s["snap_m"] = s.snap_m.round(0); s["node"] = s.node.astype(int)
s = s.sort_values("area_ha")
print(f"{s.node.notna().sum()}/{len(s)} sites snapped to {s.node.nunique()} distinct patches (some sites share a patch, so are not independent for connectivity).")
s.set_index("site_id")

# %% [markdown]
# ## Feasibility notes
# - **Scale:** the full study box processes in seconds with `geopandas` / `pyogrio`; no performance obstacle for the ~4 Mha area in the brief.
# - **Data quality:** the layer contains fragments down to ~0 ha and at least one state-scale polygon artefact (removed by clipping + `make_valid`). A minimum patch area has to be chosen explicitly (here 1 ha, dropping a third of polygons but ~nil area).
# - **Land cover/matrix:** the layer only says "native vegetation", not what lies between. Matrix classes (cropland, roads, water) need further layers (e.g. DPIRD land use / roads from the existing QGIS project).
# - **Patch quality:** no condition or structure attributes; habitat suitability per guild is not yet modellable.

# %% tags=["remove_input"]
print("Study box area: %.1f Mha (brief quotes ~4 Mha, presumably a non-rectangular outline)" % (tot / 1e6))
