# %% [markdown]
# # 04 · What the literature says about dispersal for these species
# Evidence gathered for the 102 species in the WAWB survey dataset, with emphasis on the Wheatbelt, Goldfields (Kalgoorlie), Perth and South-West.
# Every number below is traceable to a verbatim, machine-checked quote (`literature/dispersal_evidence.csv`). *Preliminary; not a systematic review.*

# %% tags=["remove_input"]
import re, numpy as np, pandas as pd, matplotlib.pyplot as plt
from matplotlib.lines import Line2D
plt.rcParams.update({"figure.dpi": 110, "font.size": 8.5})
ev = pd.read_csv("../literature/dispersal_evidence.csv")
sp = pd.read_csv("../data/species_params.csv")
cl = pd.read_csv("../data/class_params.csv")
src = ev.source_key.nunique()
wa = ev.region.str.contains("WA|wheatbelt|Goldfields|Perth", case=False)
print(f"{len(ev)} findings from {src} sources; {wa.sum()} from WA (Wheatbelt, Goldfields, Perth/SW).")
tc = sp.evidence_tier.value_counts().reindex(list("ABCDE"), fill_value=0)
print("Species by best evidence tier (of 102):", ", ".join(f"{k}={v}" for k, v in tc.items()))

# %% [markdown]
# ## 1 · Reported distances (log scale)
# Open-ground **gap tolerances** (a single crossing) are one to two orders of magnitude smaller than **dispersal distances** (a whole trip made via stepping stones/corridors) and **isolation thresholds** (occupancy). They answer different questions and should not be used interchangeably.

# %% tags=["remove_input"]
rows = []
def nums(v):
    return [float(x) for x in re.findall(r"\d+\.?\d*", str(v))]
for _, r in ev.iterrows():
    if r.unit in ("m", "km", "km (>)") and r.evidence_type in ("gap_tolerance", "dispersal_distance", "occupancy_isolation", "movement"):
        f = 1000 if r.unit.startswith("km") else 1
        vals = nums(r.value)
        if "median-units" in str(r.unit): continue
        for k, v in enumerate(vals):
            name = r.dataset_species.split("|")[min(k, len(r.dataset_species.split("|")) - 1)] if len(vals) > 1 and "Redthroat" in r.dataset_species else r.dataset_species.split("|")[0]
            rows.append(dict(species=name, type=r.evidence_type, d=v * f, region=r.region, q=r.quantity, key=r.source_key))
D = pd.DataFrame(rows)
D = D[~D.q.str.contains("SEDS gap tolerance used")].copy()
D["wa"] = D.region.str.contains("WA|wheatbelt|Wheatbelt|Goldfields|Perth")
D["lab"] = D.species + " – " + D.q.str.replace(r"\(.*?\)", "", regex=True).str.slice(0, 44)
D = D.sort_values(["type", "d"])
col = {"gap_tolerance": "#d95f02", "dispersal_distance": "#1b9e77", "occupancy_isolation": "#7570b3", "movement": "#1b9e77"}
fig, ax = plt.subplots(figsize=(9.2, 6.2))
y = np.arange(len(D))
for yi, (_, r) in zip(y, D.iterrows()):
    ax.scatter(r.d, yi, c=col[r.type], marker="o" if r.wa else "s", s=38, zorder=3, edgecolor="k", linewidth=.4)
ax.set_yticks(y); ax.set_yticklabels(D.lab, fontsize=6.6); ax.set_xscale("log")
ax.set_xlabel("Distance (m, log scale)"); ax.grid(axis="x", alpha=.3)
for v, t in [(60, "60 m"), (270, "270 m"), (2000, "2 km"), (20000, "20 km")]:
    ax.axvline(v, color="grey", lw=.6, ls=":"); ax.text(v, len(D) - .2, t, rotation=90, va="top", ha="right", fontsize=7, color="grey")
ax.legend(handles=[Line2D([], [], marker="o", ls="", color=col["gap_tolerance"], label="gap tolerance"),
                   Line2D([], [], marker="o", ls="", color=col["dispersal_distance"], label="dispersal / movement"),
                   Line2D([], [], marker="o", ls="", color=col["occupancy_isolation"], label="occupancy isolation threshold"),
                   Line2D([], [], marker="o", ls="", color="w", markeredgecolor="k", label="● WA   ■ elsewhere")], loc="lower right", fontsize=7)
ax.set_title("Reported distances: gap tolerance vs dispersal vs isolation thresholds")
plt.tight_layout(); plt.show()

# %% [markdown]
# ## 2 · Parameter classes derived from the evidence
# Classes are my grouping of the 102 species; **central values are published numbers where one exists**, low/high are judgement bounds that are carried into the sensitivity analysis (notebook 05).

# %% tags=["remove_input"]
t = cl.copy(); t["n species"] = t.lit_class.map(sp.lit_class.value_counts())
t["gap tolerance, m (low / central / high)"] = t.apply(lambda r: f"{r.gap_low_m:,.0f} / {r.gap_central_m:,.0f} / {r.gap_high_m:,.0f}", axis=1)
t = t[["lit_class", "n species", "gap tolerance, m (low / central / high)", "basis"]].set_index("lit_class")
t["basis"] = t.basis.str.slice(0, 120)
t

# %% [markdown]
# ## 3 · How well is each species covered?
# Tier A: species-level dispersal/gap data from WA · B: WA occupancy–isolation response · C: species data from elsewhere in Australia · D: only residency/qualitative information · E: nothing (class assigned from taxon/ecology).

# %% tags=["remove_input"]
top = sp.sort_values(["n_sites", "mean_freq"], ascending=False).head(30).iloc[::-1]
tc_col = {"A": "#1a9850", "B": "#91cf60", "C": "#fee08b", "D": "#fdae61", "E": "#d73027"}
cls_short = {"shrub_sedentary": "shrub-sed", "woodland_sedentary": "wood-sed", "intermediate": "interm", "mobile": "mobile", "nomadic_aerial": "nomad/aerial"}
fig, ax = plt.subplots(1, 2, figsize=(9.2, 5.2), gridspec_kw={"width_ratios": [1.6, 1]})
ax[0].barh(top.species, top.n_sites, color=[tc_col[x] for x in top.evidence_tier], edgecolor="k", linewidth=.3)
for i, (_, r) in enumerate(top.iterrows()):
    ax[0].text(r.n_sites + .2, i, f"{r.evidence_tier} · {cls_short[r.lit_class]}", va="center", fontsize=6.5)
ax[0].set_xlim(0, 22); ax[0].set_xlabel("Sites detected (of 17)"); ax[0].set_title("30 most widespread species: evidence tier · class")
ax[0].tick_params(axis="y", labelsize=7)
w = sp.assign(w=sp.mean_freq).groupby("evidence_tier").w.sum().reindex(list("ABCDE"), fill_value=0)
ax[1].bar(list("ABCDE"), tc.values, color=[tc_col[k] for k in "ABCDE"], edgecolor="k")
ax[1].set_ylabel("Species"); ax[1].set_title("All 102 species by best evidence tier")
for i, v in enumerate(tc.values): ax[1].text(i, v + .5, str(v), ha="center")
plt.tight_layout(); plt.show()
common = sp[sp.n_sites >= 8]
print(f"Of the {len(common)} species detected at ≥8 sites: " + ", ".join(f"{k}={v}" for k, v in common.evidence_tier.value_counts().reindex(list('ABCDE'), fill_value=0).items()))

# %% [markdown]
# ## Take-aways
# 1. **The brief's simulator has a direct precedent.** Brooker, Brooker and Cale (1999) built a spatially explicit dispersal simulation for Wheatbelt (Kellerberrin) remnants and calibrated its gap tolerance to banded birds: ~60 m (Blue-breasted Fairy-wren) and ≥270 m (White-browed Babbler). Huggett et al. (2004) used it with 60 m (heath/shrub/mallee) and 120 m (woodland) in Buntine–Marchagee. Worth Maris reading before building further.
# 2. **Single-gap tolerances for small sedentary birds are tens to low hundreds of metres**, roughly 10–100× smaller than the 1–8 km "max gap" placeholders in notebooks 02–03.
# 3. **Long dispersal still happens through connected vegetation:** Blue-breasted Fairy-wren females up to 9 km straight-line (~14 km via corridors); Galah juveniles (dead recoveries) 80% < 20 km; Red-capped Robin up to 36 km (Victoria).
# 4. **Direct WA data exist for few widespread species**; for most, the honest position is a class-level assumption with a stated range (tiers D–E above).
# 5. **No dispersal study was found for the Goldfields**; Kalgoorlie-area evidence is residency status only (Kurrawang NR). Perth evidence is qualitative (Kings Park robins not dispersing through suburbia; Guildford magpies rarely dispersing).
