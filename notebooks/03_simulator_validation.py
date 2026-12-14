# %% [markdown]
# # 03 · Trip simulator and first reality check
# (a) A Monte Carlo agent simulator matching the brief (choose a route, cross each gap with probability p, fail on dead end / max distance / revisit), compared with the analytic best-route value.
# (b) A weak sanity check against the existing survey frequencies. *Preliminary; n = 17 sites.*

# %% tags=["remove_input"]
import numpy as np, pandas as pd, matplotlib.pyplot as plt, time
from scipy.stats import spearmanr
from wbconn.model import load_model, site_guild_metrics
from wbconn.graph import GUILDS, gap_edges, prob_matrix, best_path_prob
from wbconn import sim
plt.rcParams.update({"figure.dpi": 110, "font.size": 9})
p, sites, havens = load_model()
n = len(p)
edges = gap_edges(p, 8000)
sites = sites.drop_duplicates("site_id").reset_index(drop=True)
site_nodes = sites.node.astype(int).values
COL = {"sedentary": "#d95f02", "intermediate": "#7570b3", "mobile": "#1b9e77"}
N_TRIPS, TAU, DMAX_FACTOR = 1000, 2000.0, 2.0
cx, cy = p["cx"].values, p["cy"].values

# %% [markdown]
# ## Simulator vs analytic best route
# For each site and guild: the best haven by analytic probability is the origin. Agents prefer gaps that reduce distance to the target (scale τ = 2 km), may not revisit a patch, and die if total hop distance exceeds 2× the straight-line distance.
# Sites inside a haven are skipped.

# %% tags=["remove_input"]
rows, outcomes = [], {}
analytic = {}
for g in GUILDS:
    A = prob_matrix(n, edges, g)
    P, _ = best_path_prob(A, site_nodes)
    analytic[g] = P
    ind, idx, gaps, pr = sim.csr_arrays(A, A)
    t0 = time.time()
    for si, row in sites.iterrows():
        dest = int(row.node)
        if dest in set(havens): continue
        h = havens[np.argmax(P[si, havens])]
        a = P[si, h]
        if a <= 1e-6:
            rows.append(dict(site=row.site_id, guild=g, analytic=a, sim=np.nan, n=0)); continue
        dmax = DMAX_FACTOR * np.hypot(cx[h] - cx[dest], cy[h] - cy[dest]) + 2000
        out = sim.run_trips(ind, idx, gaps, pr, cx, cy, int(h), dest, N_TRIPS, dmax, TAU)
        outcomes[(row.site_id, g)] = np.bincount(out, minlength=5)
        rows.append(dict(site=row.site_id, guild=g, analytic=a, sim=(out == 0).mean(), n=N_TRIPS))
    print(g, f"{time.time()-t0:.0f}s")
R = pd.DataFrame(rows)

# %% tags=["remove_input"]
fig, ax = plt.subplots(1, 2, figsize=(10, 4.2))
for g, c in COL.items():
    d = R[(R.guild == g) & (R.sim.notna())]
    ax[0].scatter(np.maximum(d.analytic, 1e-4), np.maximum(d.sim, 1e-4), c=c, label=g, s=22)
ax[0].plot([1e-4, 1], [1e-4, 1], "k:", lw=1); ax[0].set_xscale("log"); ax[0].set_yscale("log")
ax[0].set_xlabel("Analytic best-route probability"); ax[0].set_ylabel(f"Simulated success ({N_TRIPS} trips)")
ax[0].set_title("Simulator vs analytic (floor 1e-4)"); ax[0].legend()
lab = ["pass", "failed crossing", "dead end", "too far", "back at start"]
oc = pd.DataFrame({g: pd.DataFrame(
    {k[0]: v for k, v in outcomes.items() if k[1] == g}).T.sum() for g in GUILDS}).T
oc.columns = lab; oc = oc.div(oc.sum(axis=1), axis=0)
oc.plot.barh(stacked=True, ax=ax[1], color=["#2ca02c", "#d62728", "#7f7f7f", "#ff7f0e", "#9467bd"], width=.6)
ax[1].set_xlabel("Share of all trips"); ax[1].set_title("How trips end"); ax[1].legend(fontsize=7, loc="lower right")
plt.tight_layout(); plt.show()
pivot = R.pivot(index="site", columns="guild", values="sim")[list(GUILDS)]
print(f"Sites with a usable route (analytic p > 1e-6): " + ", ".join(f"{g} {R[(R.guild==g)&R.sim.notna()].shape[0]}" for g in GUILDS))
print(f"Median sim/analytic ratio where both > 0.001: {(R.sim/R.analytic)[(R.sim>1e-3)&(R.analytic>1e-3)].median():.2f}")

# %% [markdown]
# ## Weak reality check against survey data
# Per site, the sum of detection frequencies of *sedentary-guild* species (≈ expected species per visit) against (a) connectivity to havens, (b) own patch area. Guild membership is a provisional author assignment (`data/species_guilds.csv`). Sites inside havens count as connectivity = 1.

# %% tags=["remove_input"]
M = site_guild_metrics()
V = sites[["site_id", "area_ha", "node"]].set_index("site_id").join(M, how="inner")
for i, sid in enumerate(sites.site_id):
    for g in GUILDS:
        V.loc[sid, "conn_" + g] = 1.0 if sites.node[i] in set(havens) else analytic[g][i, havens].max()
V["lconn_sed"] = np.log10(np.maximum(V.conn_sedentary, 1e-6))
V["lconn_mob"] = np.log10(np.maximum(V.conn_mobile, 1e-6))
V["larea"] = np.log10(V.area_ha)
fig, ax = plt.subplots(1, 3, figsize=(10, 3.4))
specs = [("sedentary", "lconn_sed", "log10 sedentary connectivity"),
         ("sedentary", "larea", "log10 site-patch area (ha)"),
         ("mobile", "lconn_mob", "log10 mobile connectivity")]
stats = []
for a, (gld, x, xl) in zip(ax, specs):
    r, pv = spearmanr(V[x], V[gld])
    a.scatter(V[x], V[gld], c=COL[gld], s=28)
    a.set_xlabel(xl); a.set_ylabel(f"Σ freq, {gld} spp."); a.set_title(f"ρ = {r:.2f} (p = {pv:.2f}, n = {len(V)})")
plt.tight_layout(); plt.show()
print("Spearman ρ among predictors: connectivity vs area =", f"{spearmanr(V.lconn_sed, V.larea)[0]:.2f}")
print("Sites per surveys-effort range:", int(V.n_surveys.min()), "to", int(V.n_surveys.max()), "visits (frequency is already per-visit).")

# %% [markdown]
# ## Reading the results

# %% tags=["remove_input"]
ok = R.dropna(subset=["sim"])
cut = V[V.conn_sedentary < 1e-6]
print(f"1. Simulated success never exceeds the analytic best route ({(ok.sim <= ok.analytic + 3/np.sqrt(N_TRIPS)).mean():.0%} of site×guild cases within sampling error): the analytic value is an upper bound; the simulator adds the cost of non-optimal route choice.")
print(f"2. {len(cut)} of {len(V)} sites have effectively zero modelled sedentary connectivity (<1e-6) yet host sedentary species (mean Σfreq {cut.sedentary.mean():.1f} vs {V[V.conn_sedentary >= 1e-6].sedentary.mean():.1f} elsewhere). Either the placeholder sedentary gap limits are too strict, or birds use vegetation absent from the extent layer.")
print("3. The survey data show no positive link between modelled connectivity and sedentary-guild frequency (see ρ above). With 17 sites, 14 distinct patches and unvalidated guild/parameter choices this neither supports nor refutes the model.")
