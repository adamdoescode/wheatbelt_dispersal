# %% [markdown]
# # 05 · Re-running connectivity with literature-based gap tolerances
# Notebooks 02–03 used placeholder kernels with 1–8 km maximum gaps. Here each species class gets a **hard open-ground gap tolerance** from the literature (as in the Brooker et al. SEDS model): two patches are linked only if the edge-to-edge gap is ≤ the class tolerance. Havens are patches ≥ 5,000 ha.
# Quantity of interest: which survey sites are connected to a haven by a chain of patches, and how much bush is "accessible", as a function of gap tolerance. *Preliminary.*

# %% tags=["remove_input"]
import warnings; warnings.filterwarnings('ignore')
from IPython.display import Markdown, display
import numpy as np, pandas as pd, matplotlib.pyplot as plt, matplotlib.colors as mc
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components, dijkstra
from scipy.stats import spearmanr
from wbconn.model import load_model, HAVEN_HA
from wbconn.graph import gap_edges
plt.rcParams.update({"figure.dpi": 110, "font.size": 8.5})
p, sites, havens = load_model()
n = len(p); area = p.area_ha.values
E = gap_edges(p, 8000)
cls = pd.read_csv("../data/class_params.csv").set_index("lit_class")
sp = pd.read_csv("../data/species_params.csv")
order = ["shrub_sedentary", "woodland_sedentary", "intermediate", "mobile", "nomadic_aerial"]
COL = dict(zip(order, ["#b2182b", "#ef8a62", "#999999", "#67a9cf", "#2166ac"]))
site_nodes = sites.node.astype(int).values
in_haven = np.isin(site_nodes, havens)
is_haven = np.zeros(n, bool); is_haven[havens] = True

def comps(G):
    e = E[E.d <= G]
    A = coo_matrix((np.ones(len(e)), (e.i, e.j)), shape=(n, n))
    return connected_components(A, directed=False)[1]

grid = np.unique(np.round(np.geomspace(20, 8000, 45)))
rows = []
for G in grid:
    lab = comps(G)
    hv = np.zeros(lab.max() + 1, bool); hv[lab[havens]] = True
    acc_area = area[hv[lab]].sum() / area.sum()
    sc = [hv[lab[s]] for s, ih in zip(site_nodes, in_haven) if not ih]
    rows.append(dict(G=G, acc=acc_area, sites=np.mean(sc), n_sites=len(sc), n_hv_comp=hv.sum()))
R = pd.DataFrame(rows)
print(f"{len(sites)} sites; {in_haven.sum()} lie inside havens (excluded below); {len(set(site_nodes[~in_haven]))} distinct site patches tested.")

# %% [markdown]
# ## Connectivity vs gap tolerance
# Left: share of survey sites (outside havens) linked to a haven. Right: share of all native vegetation (by area) in a haven's connected component, i.e. "accessible bush". Bands are the low–high range of each class; lines are the central literature value.

# %% tags=["remove_input"]
fig, ax = plt.subplots(1, 2, figsize=(9.4, 3.9))
for a, col, ttl in [(ax[0], "sites", "Survey sites connected to a haven"), (ax[1], "acc", "Native vegetation area connected to a haven")]:
    a.plot(R.G, R[col] * 100, "k-", lw=1.8)
    for c in order:
        lo, ce, hi = cls.loc[c, ["gap_low_m", "gap_central_m", "gap_high_m"]]
        a.axvspan(lo, hi, color=COL[c], alpha=.13); a.axvline(ce, color=COL[c], lw=1.1)
    a.set_xscale("log"); a.set_xlabel("Gap tolerance (m)"); a.set_ylabel("%"); a.set_ylim(0, 102); a.set_title(ttl); a.grid(alpha=.25)
handles = [plt.Line2D([], [], color=COL[c], label=c) for c in order]
ax[1].legend(handles=handles, fontsize=6.5, loc="lower right")
plt.tight_layout(); plt.show()
at = lambda G, col: float(np.interp(np.log(G), np.log(R.G), R[col]) * 100)
lines = ["| class | central gap | sites connected | bush connected | range over low–high gap (sites / bush) |", "|---|---|---|---|---|"]
for c in order:
    lo, ce, hi = cls.loc[c, ["gap_low_m", "gap_central_m", "gap_high_m"]]
    lines.append(f"| {c} | {ce:,.0f} m | {at(ce,'sites'):.0f}% | {at(ce,'acc'):.0f}% | {at(lo,'sites'):.0f}–{at(hi,'sites'):.0f}% / {at(lo,'acc'):.0f}–{at(hi,'acc'):.0f}% |")
display(Markdown("\n".join(lines)))

# %% [markdown]
# ## Where the connected network is, per class
# Patch centroids coloured by whether they sit in a component containing a haven (central tolerance of three classes).

# %% tags=["remove_input"]
fig, ax = plt.subplots(1, 3, figsize=(9.6, 3.6), sharex=True, sharey=True)
for a, c in zip(ax, ["shrub_sedentary", "woodland_sedentary", "intermediate"]):
    G = cls.loc[c, "gap_central_m"]
    lab = comps(G); hv = np.zeros(lab.max() + 1, bool); hv[lab[havens]] = True
    ok = hv[lab]
    a.scatter(p["cx"][~ok], p["cy"][~ok], s=.25, c="#bbbbbb", lw=0, rasterized=True)
    a.scatter(p["cx"][ok], p["cy"][ok], s=.6, c="#1b7837", lw=0, rasterized=True)
    a.scatter(sites.geometry.x, sites.geometry.y, marker="^", s=16, c="#d62728", zorder=5)
    a.set_title(f"{c}\n{G:.0f} m: {100*area[ok].sum()/area.sum():.0f}% of bush connected", fontsize=8)
    a.set_aspect("equal"); a.set_xticks([]); a.set_yticks([])
plt.tight_layout(); plt.show()

# %% [markdown]
# ## Site-by-class view
# Minimum number of patch hops from each site to a haven at the central tolerance (grey = no route). Sites sharing a patch share a row value.

# %% tags=["remove_input"]
H = pd.DataFrame(index=sites.site_id, columns=order, dtype=float)
for c in order:
    G = cls.loc[c, "gap_central_m"]; e = E[E.d <= G]
    A = coo_matrix((np.ones(len(e)), (e.i, e.j)), shape=(n, n)).tocsr()
    D = dijkstra(A, directed=False, indices=site_nodes, unweighted=True)
    H[c] = D[:, havens].min(axis=1)
H[in_haven] = 0
H = H.assign(area=sites.area_ha.values).sort_values("area")
areas = H.pop("area")
M = np.ma.masked_invalid(np.where(np.isinf(H.values), np.nan, H.values))
fig, ax = plt.subplots(figsize=(6.6, 4.9))
cm = plt.cm.viridis_r.copy(); cm.set_bad("#dddddd")
im = ax.imshow(np.log10(M + 1), cmap=cm, aspect="auto", vmin=0, vmax=np.log10(60))
ax.set_xticks(range(len(order))); ax.set_xticklabels([f"{c.replace('_sedentary','-sed.').replace('nomadic_aerial','nomadic')}\n({cls.loc[c,'gap_central_m']:.0f} m)" for c in order], fontsize=7)
ax.set_yticks(range(len(H))); ax.set_yticklabels([f"{s}  ({a:,.0f} ha)" for s, a in zip(H.index, areas)], fontsize=7)
for i in range(H.shape[0]):
    for j in range(H.shape[1]):
        v = H.values[i, j]
        ax.text(j, i, "—" if np.isinf(v) else f"{v:.0f}", ha="center", va="center", fontsize=7, color="w" if (not np.isinf(v) and v < 15) else "k")
ax.set_title("Patch hops to nearest haven (— = unreachable)")
plt.colorbar(im, ax=ax, label="log10(hops+1)", shrink=.7)
plt.tight_layout(); plt.show()

# %% [markdown]
# ## Weak consistency check against survey frequencies
# For each class, the summed detection frequency of that class's species at each site vs the area of bush connected to the site's patch at the class's central gap tolerance (log ha), with own-patch area as the comparison predictor. n = 17 sites on 14 patches; no multiple-testing correction. Species classes remain provisional.

# %% tags=["remove_input"]
fq = pd.read_csv("../data/raw/survey_frequency.csv"); fq["site"] = fq.Site_ID.str.strip()
fq = fq.merge(sp[["species", "lit_class"]], left_on="common_name", right_on="species")
S = fq.groupby(["site", "lit_class"]).Frequency.sum().unstack(fill_value=0)
out = []
for c in order:
    G = cls.loc[c, "gap_central_m"]; lab = comps(G); size = np.bincount(lab, weights=area)
    comp_area = pd.Series(size[lab[site_nodes]], index=sites.site_id.values)
    j = pd.DataFrame({"y": S[c], "acc": np.log10(comp_area.reindex(S.index)), "own": np.log10(pd.Series(sites.area_ha.values, index=sites.site_id.values).reindex(S.index))}).dropna()
    r1 = spearmanr(j.acc, j.y) if j.acc.nunique() > 1 else (np.nan, np.nan)
    r2 = spearmanr(j.own, j.y)
    fmt = lambda r: "n/a (all sites connected)" if np.isnan(r[0]) else f"{r[0]:+.2f} (p={r[1]:.2f})"
    out.append(dict(**{"class": c, "n sp. detected": int((fq[fq.lit_class == c].groupby("species").size() > 0).sum()),
                       "ρ vs connected-bush area": fmt(r1), "ρ vs own-patch area": fmt(r2)}))
pd.DataFrame(out).set_index("class")

# %% [markdown]
# ## Sensitivity: dropping patches under 1 ha
# The model ignores remnants < 1 ha (a third of all polygons). Re-linking with *all* mapped patches shows how much those small fragments act as stepping stones.

# %% tags=["remove_input"]
import geopandas as gpd
from wbconn.patches import build_patches, load_sites
allp = build_patches().reset_index(drop=True)
allp["node"] = np.arange(len(allp))
ss = load_sites(); ss["site_id"] = ss.site_id.str.strip()
sj = gpd.sjoin_nearest(ss, allp[["node", "area_ha", "geometry"]], max_distance=500, how="left").drop_duplicates("site_id")
import shapely
geoms = allp.geometry.values
tree = shapely.STRtree(geoms)
ii, jj = tree.query(geoms, predicate="dwithin", distance=300)
k = ii < jj; ii, jj = ii[k], jj[k]
dd = shapely.distance(geoms[ii], geoms[jj])
na = len(allp); aa = allp.area_ha.values; hv_all = np.where(aa >= HAVEN_HA)[0]
sn_all = sj.node.astype(int).values; ih_all = np.isin(sn_all, hv_all)
out = []
for G in (60, 120, 270):
    m = dd <= G
    lab = connected_components(coo_matrix((np.ones(m.sum()), (ii[m], jj[m])), shape=(na, na)), directed=False)[1]
    hv = np.zeros(lab.max() + 1, bool); hv[lab[hv_all]] = True
    sc = np.mean([hv[lab[x]] for x, h in zip(sn_all, ih_all) if not h])
    out.append({"gap (m)": G, "sites connected, ≥1 ha only": f"{at(G, 'sites'):.0f}%", "sites connected, all patches": f"{100*sc:.0f}%",
                "bush connected, ≥1 ha only": f"{at(G, 'acc'):.0f}%", "bush connected, all patches": f"{100*aa[hv[lab]].sum()/aa.sum():.0f}%"})
pd.DataFrame(out).set_index("gap (m)")

# %% [markdown]
# ## Reading the results
# %% tags=["remove_input"]
s60, s120, s270 = at(60, "sites"), at(120, "sites"), at(270, "sites")
a60, a120, a270 = at(60, "acc"), at(120, "acc"), at(270, "acc")
display(Markdown(f"""
1. **Connectivity depends heavily on class.** At the literature gap tolerances of 60 / 120 / 270 m, {s60:.0f}% / {s120:.0f}% / {s270:.0f}% of survey sites (outside havens) are linked to a haven, and {a60:.0f}% / {a120:.0f}% / {a270:.0f}% of mapped bush is in a haven's network. Mobile and nomadic classes (≥ 2 km) connect everything, so they cannot discriminate between sites with this metric.
2. **The answer is threshold-like in the gap tolerance**, with steps at a few hundred metres. The gap-tolerance values (not the GIS or the simulator) are the dominant uncertainty, and only two of them (60 m, ≥ 270 m) rest on Wheatbelt data.
3. **Survey frequencies show no positive relation with connected-bush area**; correlations are weak to moderately negative (table above; n = 17 sites on 13–14 patches, uncorrected for multiple tests). This neither supports nor refutes the model; site effort, habitat type and the provisional species classes are all confounders.
4. **The minimum patch size is a major modelling choice:** including sub-hectare fragments raises the share of sites connected at 60 m from {out[0]['sites connected, ≥1 ha only']} to {out[0]['sites connected, all patches']} (sensitivity table; n is small). The DPIRD layer may also miss linear roadside vegetation, which Wheatbelt birds use as corridors (Fortin & Arnold 1997), so connectivity could be underestimated.
"""))
