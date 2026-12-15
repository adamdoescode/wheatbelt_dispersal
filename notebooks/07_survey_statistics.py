# %% [markdown]
# # 07 · Survey statistics: species, distributions and 2 ha vs 500 m
# Basic descriptive statistics for the Birdata export ingested in report 06, and how future analyses should use it.
# **Primary data:** 2 ha (20 min) and 500 m area-search surveys, 2024 onwards. Each method is analysed separately, `spp` aggregates are excluded, and counts are used only where recorded.
# **Metric:** *reporting rate* = number of surveys with the species ÷ number of surveys (Birdata's standard summary), with Wilson 95 % intervals. *Preliminary: 17 sites, unequal effort.*

# %% tags=["remove_input"]
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from scipy.stats import wilcoxon, spearmanr, mannwhitneyu
from IPython.display import display, Markdown
from wbconn import birdata as B
plt.rcParams.update({"figure.dpi": 110, "font.size": 8.5})
MCOL = {"2ha": "#1b9e77", "500m": "#d95f02"}
def md(s): display(Markdown(s))
rec_all, sv_all = B.load_interim()
sv = sv_all[sv_all.method.isin(B.STANDARD) & (sv_all.era == "2024+")].copy()
rec = rec_all[rec_all.survey_id.isin(sv.survey_id) & rec_all.common_name.notna() & ~rec_all.common_name.isin(B.AGGREGATE_TAXA)].copy()
n_m = sv.method.value_counts()
md(f"Analysis set: **{len(sv)} surveys** ({n_m['2ha']} × 2 ha, {n_m['500m']} × 500 m) at {sv.Site_ID.nunique()} sites, "
   f"{sv.start_date.min():%b %Y} – {sv.start_date.max():%b %Y}; {len(rec):,} detections of **{rec.common_name.nunique()} species**. "
   f"Excluded: {len(sv_all) - len(sv)} surveys (pre-2024 or other methods), {rec_all.common_name.isin(B.AGGREGATE_TAXA).sum()} 'spp' records.")

# %% [markdown]
# ## 1 · Survey effort
# Effort is uneven across sites (8–18 2 ha surveys) and seasons (autumn and spring campaigns). Rates from 8 surveys have wide intervals: one extra detection moves the rate by about 12 percentage points.

# %% tags=["remove_input"]
fig, ax = plt.subplots(1, 2, figsize=(10.5, 3.2), gridspec_kw=dict(width_ratios=[1.6, 1]))
e = sv.pivot_table(index="Site_ID", columns="method", values="survey_id", aggfunc="count", fill_value=0)
e.plot.bar(ax=ax[0], color=[MCOL[c] for c in e.columns], width=0.8, rot=0)
ax[0].set_xticklabels([s.replace("WAWB ", "") for s in e.index]); ax[0].set_xlabel("WAWB site"); ax[0].set_ylabel("Surveys"); ax[0].set_title("Surveys per site (2024+)")
mo = sv.pivot_table(index="month", columns="method", values="survey_id", aggfunc="count", fill_value=0).reindex(range(1, 13), fill_value=0)
mo.plot.bar(ax=ax[1], color=[MCOL[c] for c in mo.columns], width=0.8, rot=0, legend=False)
ax[1].set_xticklabels("JFMAMJJASOND"); ax[1].set_xlabel("Month"); ax[1].set_title("Surveys per month")
plt.tight_layout(); plt.show()

# %% [markdown]
# ## 2 · Top species
# Reporting rate pooled across all surveys of each method (bars, with Wilson 95 % CI), and the number of sites where the species was detected by either method.
# The same few species lead under both methods. The 500 m rates are higher almost across the board (§5).

# %% tags=["remove_input"]
N = sv.groupby("method").size()
pool = rec.groupby(["common_name", "method"]).survey_id.nunique().unstack(fill_value=0)
rate = pool / N
occ = rec.groupby("common_name").Site_ID.nunique()
top = rate.assign(mx=rate.max(axis=1)).sort_values("2ha", ascending=False).head(25).index
fig, ax = plt.subplots(figsize=(10.5, 5.6))
y = np.arange(len(top))
for k, m in enumerate(B.STANDARD):
    lo, hi = B.wilson(pool.loc[top, m], N[m])
    r = rate.loc[top, m].values
    ax.barh(y + (k - 0.5) * 0.4, r, 0.4, color=MCOL[m], label=f"{m} (n={N[m]} surveys)", xerr=[r - lo, hi - r], error_kw=dict(lw=0.6, capsize=1.5))
for i, s in enumerate(top):
    ax.text(1.02, i, f"{occ[s]}/17", va="center", fontsize=7)
ax.set_yticks(y); ax.set_yticklabels(top); ax.invert_yaxis(); ax.set_xlim(0, 1.12)
ax.set_xlabel("Reporting rate (share of surveys)"); ax.text(1.02, -1.2, "sites", fontsize=7)
ax.set_title("Top 25 species by 2 ha reporting rate (2024+)"); ax.legend(loc="lower right", fontsize=7.5)
plt.tight_layout(); plt.show()
t = pd.DataFrame({"2 ha rate": rate["2ha"], "500 m rate": rate["500m"], "sites": occ}).sort_values("2 ha rate", ascending=False)
md("**Top 10 by 2 ha rate:** " + "; ".join(f"{s} {r['2 ha rate']:.0%}" for s, r in t.head(10).iterrows()) + ".  \n"
   "**Top 10 by 500 m rate:** " + "; ".join(f"{s} {r['500 m rate']:.0%}" for s, r in t.sort_values('500 m rate', ascending=False).head(10).iterrows()) + ".")

# %% [markdown]
# ## 3 · Species distributions: commonness, rarity and occupancy
# Most species are rare, as is typical of survey data, while a small core is detected at nearly every site. Rate-based comparisons are only informative for species with enough detections. The rest can only be treated as present or absent at site level (numbers below the figure).

# %% tags=["remove_input"]
fig, ax = plt.subplots(1, 3, figsize=(11, 3.4))
for m in B.STANDARD:
    r = rate[m][rate[m] > 0].sort_values(ascending=False).values
    ax[0].plot(np.arange(1, len(r) + 1), r, "o-", ms=2.5, lw=1, c=MCOL[m], label=f"{m}: {len(r)} spp")
ax[0].set_yscale("log"); ax[0].set_xlabel("Species rank"); ax[0].set_ylabel("Reporting rate (log)"); ax[0].set_title("Rank–frequency"); ax[0].legend(fontsize=7)
occ_m = rec.groupby(["common_name", "method"]).Site_ID.nunique().unstack(fill_value=0)
bins = np.arange(0.5, 18.5, 1)
ax[1].hist([occ_m["2ha"][occ_m["2ha"] > 0], occ_m["500m"][occ_m["500m"] > 0]], bins=bins, color=[MCOL["2ha"], MCOL["500m"]], label=B.STANDARD)
ax[1].set_xlabel("Sites where detected (of 17)"); ax[1].set_ylabel("Species"); ax[1].set_title("Occupancy (U-shaped)"); ax[1].legend(fontsize=7)
inc = rec.groupby("common_name").survey_id.nunique()
cats = pd.cut(inc, [0, 1, 2, 5, 10, 25, 50, 1e9], labels=["1", "2", "3–5", "6–10", "11–25", "26–50", ">50"])
cats.value_counts().sort_index().plot.bar(ax=ax[2], color="#555555", rot=0)
ax[2].set_xlabel("Surveys with a detection"); ax[2].set_ylabel("Species"); ax[2].set_title("Detection-count classes")
plt.tight_layout(); plt.show()
q1, q2 = (inc == 1).sum(), (inc == 2).sum()
md(f"Species with reporting rate <5 % under both methods: **{(rate.max(axis=1) < 0.05).sum()}** of {len(rate)}. Singletons (1 survey): **{q1}** species; doubletons: **{q2}**. Species in ≥25 % of surveys of either method: **{(rate.max(axis=1) >= 0.25).sum()}**; "
   f"in ≥10 surveys overall: **{(inc >= 10).sum()}**. Species at all 17 sites: {(occ == 17).sum()}; at a single site: {(occ == 1).sum()}.")

# %% [markdown]
# ### Site × species matrix
# Detection rates for the 40 most widespread species by site (2 ha left, 500 m right; blank = not detected). This site-to-site variation within species is what a connectivity model would need to explain.

# %% tags=["remove_input"]
det = B.detection_table(rec, sv)
sp40 = occ.sort_values(ascending=False).head(40).index
sites = sorted(sv.Site_ID.unique())
fig, ax = plt.subplots(1, 2, figsize=(11, 7.2), sharey=True)
for k, m in enumerate(B.STANDARD):
    M = det[det.method == m].pivot(index="common_name", columns="Site_ID", values="rate").reindex(index=sp40, columns=sites)
    im = ax[k].imshow(M.values, aspect="auto", cmap="viridis", vmin=0, vmax=1)
    ax[k].set_xticks(range(len(sites))); ax[k].set_xticklabels([s.replace("WAWB ", "") for s in sites], fontsize=7)
    ax[k].set_title(f"{m} reporting rate"); ax[k].set_xlabel("WAWB site")
ax[0].set_yticks(range(len(sp40))); ax[0].set_yticklabels(sp40, fontsize=7)
fig.colorbar(im, ax=ax, shrink=0.5, label="rate"); plt.show()

# %% [markdown]
# ## 4 · Richness and sampling completeness
# Species per survey, and species accumulation curves (mean of 200 random survey orders). Chao2 (bias-corrected) estimates total richness from how many species were detected in only one or two surveys. The gap between observed richness and Chao2 shows how many species each method has probably not yet recorded. The estimate is unstable when doubletons are few.

# %% tags=["remove_input"]
def accum(m, n_perm=200, seed=0):
    rng = np.random.default_rng(seed)
    ids = sv[sv.method == m].survey_id.values
    sets = rec[rec.method == m].groupby("survey_id").common_name.apply(set).reindex(ids).apply(lambda s: s if isinstance(s, set) else set())
    curves = np.zeros((n_perm, len(ids)))
    for p in range(n_perm):
        seen = set()
        for i, j in enumerate(rng.permutation(len(ids))):
            seen |= sets.iloc[j]; curves[p, i] = len(seen)
    return curves
def chao2(m):
    d = rec[rec.method == m].groupby("common_name").survey_id.nunique(); n = N[m]
    Q1, Q2 = (d == 1).sum(), (d == 2).sum()
    return len(d) + ((n - 1) / n) * Q1 * (Q1 - 1) / (2 * (Q2 + 1)), len(d), Q1, Q2  # bias-corrected Chao2
fig, ax = plt.subplots(1, 2, figsize=(10.5, 3.4))
rich = sv.set_index("survey_id").n_species
ax[0].hist([sv[sv.method == m].n_species for m in B.STANDARD], bins=np.arange(-0.5, 30.5, 1), color=[MCOL[m] for m in B.STANDARD], label=B.STANDARD)
ax[0].set_xlabel("Species per survey"); ax[0].set_ylabel("Surveys"); ax[0].legend(fontsize=7); ax[0].set_title("Richness per survey")
ch = {}
for m in B.STANDARD:
    c = accum(m); mu, lo, hi = c.mean(0), np.percentile(c, 2.5, 0), np.percentile(c, 97.5, 0)
    x = np.arange(1, len(mu) + 1)
    ax[1].plot(x, mu, c=MCOL[m], label=m); ax[1].fill_between(x, lo, hi, color=MCOL[m], alpha=0.2)
    ch[m] = chao2(m); ax[1].axhline(ch[m][0], c=MCOL[m], ls=":", lw=1)
ax[1].set_xlabel("Surveys"); ax[1].set_ylabel("Cumulative species"); ax[1].set_title("Accumulation (dotted = Chao2)"); ax[1].legend(fontsize=7)
plt.tight_layout(); plt.show()
md("| Method | Surveys | Median spp / survey (IQR) | Observed spp | Singletons / doubletons | Chao2 | Completeness |\n|---|---|---|---|---|---|---|\n" +
   "\n".join(f"| {m} | {N[m]} | {sv[sv.method==m].n_species.median():.0f} ({sv[sv.method==m].n_species.quantile(.25):.0f}–{sv[sv.method==m].n_species.quantile(.75):.0f}) | {ch[m][1]} | {ch[m][2]} / {ch[m][3]} | {ch[m][0]:.0f} | {ch[m][1]/ch[m][0]:.0%} |" for m in B.STANDARD))

# %% [markdown]
# ## 5 · 2 ha vs 500 m
# The two methods measure different things. The 2 ha search samples a fixed 2 ha patch for 20 minutes, while the 500 m search covers about 78 ha for a variable time. Most 500 m surveys here are *embedded* (the 2 ha search sits inside them), so the cleanest comparison uses the paired site-days.

# %% tags=["remove_input"]
pairs = B.embedded_pairs(rec_all[rec_all.common_name.isna() | ~rec_all.common_name.isin(B.AGGREGATE_TAXA)], sv_all[sv_all.era == "2024+"])
w = wilcoxon(pairs.n_500m, pairs.n_2ha)
ratio = (pairs.n_500m / pairs.n_2ha.replace(0, np.nan))
fig, ax = plt.subplots(1, 3, figsize=(11, 3.6))
ax[0].scatter(pairs.n_2ha, pairs.n_500m, s=12, c="#555555", alpha=0.7)
mx = pairs[["n_2ha", "n_500m"]].values.max() + 1
ax[0].plot([0, mx], [0, mx], "k:", lw=1); ax[0].set_xlabel("Species, 2 ha"); ax[0].set_ylabel("Species, paired 500 m")
ax[0].set_title(f"Embedded pairs (n={len(pairs)})")
both = rate[(rate > 0).any(axis=1)]
ax[1].scatter(both["2ha"], both["500m"], s=10, c="#555555", alpha=0.7)
ax[1].plot([0, 1], [0, 1], "k:", lw=1)
diff = (both["500m"] - both["2ha"]).sort_values()
for i, s in enumerate(diff.tail(5)[::-1].index):
    ax[1].annotate(s, (both.loc[s, "2ha"], both.loc[s, "500m"]), fontsize=6, xytext=(0.55, 0.05 + 0.09 * i), textcoords="data",
                   arrowprops=dict(arrowstyle="-", lw=0.4, color="#888888"))
rho = spearmanr(both["2ha"], both["500m"])
ax[1].set_xlabel("2 ha reporting rate"); ax[1].set_ylabel("500 m reporting rate"); ax[1].set_title(f"Species rates (Spearman ρ={rho.statistic:.2f})")
cnt = rec[rec.individual_count.notna()].groupby(["common_name", "method"]).individual_count.median().unstack().dropna()
cntn = rec[rec.individual_count.notna()].groupby(["common_name", "method"]).size().unstack().reindex(cnt.index)
cnt = cnt[(cntn >= 5).all(axis=1)]
ax[2].scatter(cnt["2ha"], cnt["500m"], s=10, c="#555555"); m_ = max(cnt.values.max(), 1) + 1
ax[2].plot([0, m_], [0, m_], "k:", lw=1); ax[2].set_xscale("log"); ax[2].set_yscale("log")
from matplotlib.ticker import FixedLocator, ScalarFormatter, NullFormatter
for a in (ax[2].xaxis, ax[2].yaxis):
    a.set_major_locator(FixedLocator([1, 2, 5, 10, 20])); a.set_major_formatter(ScalarFormatter()); a.set_minor_formatter(NullFormatter())
ax[2].set_xlabel("Median count when seen, 2 ha"); ax[2].set_ylabel("… 500 m"); ax[2].set_title(f"Group size ({len(cnt)} spp, ≥5 counts each)")
plt.tight_layout(); plt.show()
only500 = rate[(rate["2ha"] == 0) & (rate["500m"] > 0)].sort_values("500m", ascending=False)
only2 = rate[(rate["500m"] == 0) & (rate["2ha"] > 0)].sort_values("2ha", ascending=False)
mw = mannwhitneyu(sv[sv.method == "500m"].n_species, sv[sv.method == "2ha"].n_species)
md(f"* **Richness:** 500 m surveys list a median **{ratio.median():.1f}×** as many species as the embedded 2 ha survey (paired Wilcoxon p = {w.pvalue:.1e}, n = {len(pairs)} pairs; "
   f"all surveys: medians {sv[sv.method=='500m'].n_species.median():.0f} vs {sv[sv.method=='2ha'].n_species.median():.0f}, Mann–Whitney p = {mw.pvalue:.1e}).\n"
   f"* **Same ranking, different level:** species rates correlate strongly between methods (ρ = {rho.statistic:.2f}). The 500 m rate is higher for {(both['500m'] > both['2ha']).mean():.0%} of species. "
   f"The largest absolute gains are for common species: {', '.join(f'{s} (+{d*100:.0f} pts)' for s, d in diff.tail(6)[::-1].items())}.\n"
   f"* **Only in 500 m (2024+):** {len(only500)} species, e.g. {', '.join(only500.head(10).index)}. **Only in 2 ha:** {len(only2)} ({', '.join(only2.index) if len(only2) else '–'}).\n"
   f"* **Counts:** for species with ≥5 counts under both methods, median group size is similar ({(cnt['500m'] > cnt['2ha']).sum()} of {len(cnt)} larger in 500 m). Blank 500 m counts (report 06) make abundance comparisons unreliable.")

# %% [markdown]
# ## 6 · Approach for later analyses
# 1. **Use 2 ha reporting rates as the site-level response** for patch-connectivity validation. The method is fixed in area and time, so rates compare across sites and describe the habitat patch itself. Use 500 m data as supporting evidence of presence in the surrounding landscape, which matters more for mobile species and raptors.
# 2. **Never pool methods.** If both are used, include method as a factor, or analyse embedded pairs as nested (500 m ⊇ 2 ha).
# 3. **Weight by effort.** Use binomial models (detections out of surveys) or Wilson intervals rather than raw rates. Sites with fewer than 10 surveys should get low weight.
# 4. **Restrict species-level analysis** to species with enough detections, about 10 or more surveys (see §3). Treat rare species as presence-only at site level.
# 5. **Season:** surveys come from autumn and spring campaigns, and migrants (cuckoos, Rainbow Bee-eater, Rufous Songlark, woodswallows) will have seasonal rates. Add season as a covariate, or compare within season.
# 6. **Detection vs occupancy:** a reporting rate mixes how often the species is present with how often it is detected when present. With 8–18 repeat visits per site, occupancy-detection models (e.g. single-season occupancy with season as a covariate) are possible for the common species.
# 7. **Legacy data** (pre-2024, mostly WAWB 09) are for sensitivity checks only. Including them would give WAWB 09 far more effort than the other sites.
