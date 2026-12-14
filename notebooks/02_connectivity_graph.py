# %% [markdown]
# # 02 · Patch graph and analytic connectivity
# Patches are nodes; every pair within a guild's maximum gap is linked with crossing probability
# p = exp(−gap / mean_gap). The best haven→site route is the max-product path (Dijkstra on −ln p).
# **Guild parameters are placeholders**, chosen to illustrate the machinery, not literature values.

# %% tags=["remove_input"]
import numpy as np, pandas as pd, matplotlib.pyplot as plt, time
from collections import Counter
from wbconn.model import load_model, HAVEN_HA
from wbconn.graph import GUILDS, gap_edges, prob_matrix, best_path_prob
plt.rcParams.update({"figure.dpi": 110, "font.size": 9})
p, sites, havens = load_model()
n = len(p)
edges = gap_edges(p, 8000)
in_haven = sites.node.astype(int).isin(havens)
print("Sites inside a haven (trivially connected, excluded here):", ", ".join(sites.site_id[in_haven]))
sites = sites[~in_haven].reset_index(drop=True)
site_nodes = sites.node.astype(int).values
COL = {"sedentary": "#d95f02", "intermediate": "#7570b3", "mobile": "#1b9e77"}

# %% [markdown]
# ## Graph size and cost

# %% tags=["remove_input"]
rows = []
res, preds = {}, {}
for gname, g in GUILDS.items():
    t = time.time()
    A = prob_matrix(n, edges, gname)
    P, pred = best_path_prob(A, site_nodes)
    res[gname] = P; preds[gname] = pred
    rows.append({"guild": gname, "mean gap (m)": g["mean_gap"], "max gap (m)": g["max_gap"],
                 "links": f"{A.nnz//2:,}", "mean links/patch": f"{A.nnz/n:.0f}",
                 "solve 17 sources (s)": f"{time.time()-t:.1f}"})
pd.DataFrame(rows).set_index("guild")

# %% [markdown]
# ## Best haven → survey-site probability
# For each site, the highest-probability route from any haven (≥5,000 ha). Multi-guild contrast shows which sites are cut off for poor dispersers.

# %% tags=["remove_input"]
out = pd.DataFrame({"site": sites.site_id.values, "area_ha": sites.area_ha.values})
for gname in GUILDS:
    out[gname] = res[gname][:, havens].max(axis=1)
out = out.groupby("site").first().sort_values("sedentary")
fig, ax = plt.subplots(1, 2, figsize=(10, 4.2), gridspec_kw={"width_ratios": [1.3, 1]})
y = np.arange(len(out))
for k, (gname, c) in enumerate(COL.items()):
    ax[0].barh(y + (k - 1) * 0.27, np.maximum(out[gname], 1e-6), 0.27, color=c, label=gname)
ax[0].set_xscale("log"); ax[0].set_yticks(y); ax[0].set_yticklabels(out.index)
ax[0].set_xlabel("Best haven→site route probability (log)"); ax[0].legend(loc="lower right")
ax[0].set_title("Site connectivity to havens")
for gname, c in COL.items():
    x = np.sort(res[gname][np.ix_(range(len(site_nodes)), havens)].max(axis=1))
ax[1].scatter(out.area_ha, out.sedentary, c=COL["sedentary"], label="sedentary")
ax[1].scatter(out.area_ha, out.intermediate, c=COL["intermediate"], label="intermediate")
ax[1].set_xscale("log"); ax[1].set_yscale("symlog", linthresh=1e-6)
ax[1].set_xlabel("Site patch area (ha)"); ax[1].set_ylabel("Connectivity"); ax[1].legend()
ax[1].set_title("Connectivity vs own patch area")
plt.tight_layout(); plt.show()
out.assign(**{c: out[c].map(lambda v: f"{v:.2g}") for c in GUILDS}).to_csv("/dev/null")

# %% [markdown]
# ## Critical stepping stones
# Trace the best route from every haven to every site (intermediate guild) and count how often each patch is used. Small patches that carry many routes are candidates for protection or revegetation priority.

# %% tags=["remove_input"]
def trace(pred_row, src_node, dst):
    path, cur = [], dst
    while cur != src_node and cur >= 0:
        path.append(cur); cur = pred_row[cur]
    return path[1:] if cur == src_node else []  # exclude haven endpoint; site patch is src

pred = preds["intermediate"]; P = res["intermediate"]
use = Counter()
seen = set()
for si, sn in enumerate(site_nodes):
    if sn in seen: continue
    seen.add(sn)
    for h in havens:
        if P[si, h] > 1e-4:
            for q in trace(pred[si], sn, h):
                if q != sn and q not in set(havens):
                    use[q] += 1
st = pd.DataFrame(use.items(), columns=["node", "routes"]).sort_values("routes", ascending=False)
st = st.join(p[["area_ha", "cx", "cy"]], on="node")
fig, ax = plt.subplots(1, 2, figsize=(10, 4.6), gridspec_kw={"width_ratios": [1.4, 1]})
p.plot(ax=ax[0], color="#e2eee2", linewidth=0)
top = st.head(40)
sc = ax[0].scatter(top.cx, top.cy, s=8 + top.area_ha ** 0.5 * 2, c=top.routes, cmap="magma_r", edgecolor="k", linewidth=.3, zorder=4)
ax[0].scatter(sites.geometry.x, sites.geometry.y, marker="^", c="#d62728", s=18, zorder=5)
plt.colorbar(sc, ax=ax[0], label="routes using patch", shrink=.7); ax[0].set_aspect("equal")
ax[0].set_title("Top 40 stepping-stone patches (intermediate guild)")
ax[1].scatter(st.area_ha, st.routes, s=6, alpha=.5); ax[1].set_xscale("log"); ax[1].set_yscale("log")
ax[1].set_xlabel("Patch area (ha)"); ax[1].set_ylabel("Best routes through patch"); ax[1].set_title("Importance vs size")
plt.tight_layout(); plt.show()
small = st[st.routes >= st.routes.quantile(.99)]
print(f"{len(seen)} distinct site patches. {len(st):,} patches used by ≥1 best route; top 1% ({len(small)}) have median area {small.area_ha.median():.0f} ha vs {p.area_ha.median():.1f} ha for all patches.")

# %% [markdown]
# ## Sensitivity to the assumed mean gap
# Scaling every guild's mean gap by ×0.5, ×1, ×2 shows how strongly the answer depends on the unknown parameter — the key point of the brief ("consequences of uncertainty").

# %% tags=["remove_input"]
import wbconn.graph as G
base = dict(G.GUILDS)
fig, axs = plt.subplots(1, 3, figsize=(10, 3.2), sharey=True)
for ax, gname in zip(axs, GUILDS):
    for f, ls in [(0.5, ":"), (1, "-"), (2, "--")]:
        G.GUILDS = {k: dict(v) for k, v in base.items()}
        G.GUILDS[gname]["mean_gap"] = base[gname]["mean_gap"] * f
        A = G.prob_matrix(n, edges, gname)
        Pf, _ = G.best_path_prob(A, site_nodes)
        v = np.sort(Pf[:, havens].max(axis=1))
        ax.plot(v, np.arange(1, len(v) + 1) / len(v), ls, color=COL[gname], label=f"×{f}")
    ax.set_xscale("symlog", linthresh=1e-8); ax.set_title(gname); ax.legend(); ax.set_xlabel("Best haven→site probability")
axs[0].set_ylabel("Fraction of sites ≤ value")
G.GUILDS = base
plt.tight_layout(); plt.show()
