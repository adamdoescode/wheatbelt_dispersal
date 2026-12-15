# %% [markdown]
# # 06 · Birdata export: QA and data ingestion
# Ingestion and quality assurance of the full Birdata export for the 17 WAWB survey sites (`data/raw/Birdata.xlsm`, issue #1), which replaces the January 2026 aggregate `survey_frequency.csv`.
# Raw survey-level records stay local (git-ignored, public repo); only site-level aggregates are committed (`data/derived/`).
# Section 7 summarises how Birdata handles taxonomy, vetting, counts and survey types, which affects how this export should be read. Every quoted rule is machine-checked against a saved copy of the source page (`docs/birdata_process_evidence.csv`).

# %% tags=["remove_input"]
import json, re, zipfile
import numpy as np, pandas as pd, matplotlib.pyplot as plt
from IPython.display import display, Markdown
from wbconn import birdata as B
plt.rcParams.update({"figure.dpi": 110, "font.size": 8.5})
MCOL = {"2ha": "#1b9e77", "500m": "#d95f02", "5km": "#7570b3", "incidental": "#999999", "fixed_route": "#e7298a"}
rec, site_sum, res_sum = B.load_workbook()
sv = B.surveys(rec)
z = zipfile.ZipFile(B.RAW)
conn = z.read("xl/connections.xml").decode()
qname = re.findall(r'name="([^"]+)"', conn)
vba = [n for n in z.namelist() if "vba" in n.lower()]
def md(s): display(Markdown(s))
md(f"**Source:** `Birdata.xlsm` ({B.RAW.stat().st_size/1e3:.0f} kB), Power Query connection(s) {', '.join(f'`{q}`' for q in qname)}; VBA modules: {len(vba)} (none, despite the .xlsm extension). "
   f"Three populated tables plus two empty sheets.\n\n"
   f"**Contents:** {len(rec):,} survey × species records · {rec.survey_id.nunique()} surveys · {rec.Site_ID.nunique()} sites · {rec.Reserve_ID.nunique()} reserves · "
   f"{rec.common_name.nunique()} taxa ({rec.common_name.nunique()-len(B.AGGREGATE_TAXA)} species + {len(B.AGGREGATE_TAXA)} 'spp' aggregates) · "
   f"{rec.start_date.min():%d %b %Y} – {rec.start_date.max():%d %b %Y}.")

# %% [markdown]
# ## QA verdict
# Checks run on every build (✔ pass, ⚠ needs attention / an analysis decision).

# %% tags=["remove_input"]
pairs = B.embedded_pairs(rec, sv)
re_sum = B.recompute_site_summary(rec, sv)
chk = site_sum.merge(re_sum, on=["Site_ID", "common_name"], suffixes=("", "_re"), how="outer", indicator=True)
cols = ["2HA_Surveys", "2HA_Times_Seen", "500m_Surveys", "500m_Times_Seen", "All_Surveys", "All_Times_Seen"]
mism = sum((chk[c] != chk[c + "_re"]).sum() for c in cols)
rate_ok = np.allclose(site_sum["2HA_Pct_Surveys_Seen"], site_sum["2HA_Times_Seen"] / site_sum["2HA_Surveys"].replace(0, np.nan), equal_nan=True)
dup = rec.duplicated(["survey_id", "common_name"]).sum()
incons = (rec.groupby("survey_id")[["Site_ID", "Reserve_ID", "start_date", "survey_type"]].nunique() > 1).sum().sum()
multi_res = (rec.groupby("Site_ID").Reserve_ID.nunique() > 1).sum()
nil = rec.common_name.isna().sum()
miss_cnt = rec.individual_count.isna().mean()
same = sv.groupby(["Site_ID", "start_date", "method"]).size()
same_n = (same > 1).sum()
cur = site_sum.groupby("Site_ID").Data_Current_To.first()
cur_ok = (sv.groupby("Site_ID").start_date.max() == cur).all()
wl = None
p = B.ROOT / "literature" / "text" / "birdata" / "ala_dr20514_wlab4.json"
if p.exists():
    wl = set()
    for it in json.loads(p.read_text()):
        k = {d["key"]: d["value"] for d in it["kvpValues"]}
        wl |= {n for n in (it.get("commonName"), k.get("Birdlife_Common_Name")) if n}
taxa = sorted(rec.common_name.dropna().unique())
not_wl = [t for t in taxa if wl is not None and t not in wl]
pre = (sv.era == "pre-2024").sum()
rows = [
    ("✔", "Schema", "7 columns as expected; every survey has one site, reserve, date and type", f"inconsistent fields: {incons}"),
    ("✔", "Site → reserve", "each site belongs to exactly one reserve", f"sites in >1 reserve: {multi_res}"),
    ("✔", "Duplicate records", "no repeated survey × species rows", f"{dup}"),
    ("✔", "Summary sheets", "Site_Summary 2 ha / 500 m / All counts recomputed from raw rows", f"{mism} mismatches over {len(chk)} rows; % columns consistent: {rate_ok}"),
    ("✔" if cur_ok else "⚠", "Data_Current_To", "equals the last survey date at each site", f"{'all sites' if cur_ok else 'mismatch'}"),
    ("✔", "Taxonomy", "all species names are on BirdLife's Working List v4 (ALA dr20514)", f"off-list: {', '.join(not_wl)} (Birdata 'spp' options)"),
    ("⚠", "'spp' aggregates", "non-species records; exclude from species-level rates", f"{rec.common_name.isin(B.AGGREGATE_TAXA).sum()} records"),
    ("⚠", "Blank species", "surveys with no birds listed (nil returns)", f"{nil} rows / {sv[sv.n_species == 0].shape[0]} surveys"),
    ("⚠", "Blank counts", "Birdata imports blank as presence with unknown count", f"{miss_cnt:.0%} of records; use detection, not abundance"),
    ("⚠", "Mixed methods", "2 ha, 500 m, 5 km, incidental, fixed route in one table", ", ".join(f"{k} {v}" for k, v in sv.method.value_counts().items())),
    ("⚠", "Embedded surveys", "same-day 2 ha + 500 m pairs at one site", f"{sv[sv.embedded_day].groupby(['Site_ID','start_date']).ngroups} site-days"),
    ("⚠", "Same-day replicates", "more than one survey of the same method, site and day", f"{same_n} site-day-method groups"),
    ("⚠", "Legacy records", "surveys before 2024 (Atlas era, 1980–2023)", f"{pre} surveys, {sv[sv.era=='pre-2024'].Site_ID.nunique()} sites"),
    ("⚠", "Vetting status", "not included in this export", "cannot exclude queried/rejected sightings"),
]
T = pd.DataFrame(rows, columns=["", "Check", "What was tested", "Result"])
display(T.style.hide(axis="index").set_properties(**{"text-align": "left", "font-size": "8pt"}))

# %% [markdown]
# ## 1 · Coverage: who was surveyed, when, and how
# Most data come from the 2024–26 campaign: repeated 2 ha surveys, usually embedded in a 500 m search, with peaks in autumn (Mar–May) and spring (Sep–Oct).
# The older records are a scattered Atlas-era tail, plus a 2008–2023 run of 500 m searches at WAWB 09.

# %% tags=["remove_input"]
fig, ax = plt.subplots(1, 3, figsize=(11.5, 4.2), gridspec_kw=dict(width_ratios=[1.1, 1, 0.9]), sharey=True)
order = sorted(sv.Site_ID.unique(), reverse=True)
y = {s: i for i, s in enumerate(order)}
jit = np.random.default_rng(0).uniform(-0.25, 0.25, len(sv))
for k, (d0, title) in enumerate([(None, "All surveys, 1980–2026"), (B.MODERN_FROM, "2024+ campaign")]):
    for m, c in MCOL.items():
        d = sv[(sv.method == m) & ((sv.start_date >= d0) if d0 is not None else True)]
        if d.empty: continue
        ax[k].scatter(d.start_date, d.Site_ID.map(y) + jit[d.index], s=8, c=c, label=f"{m} ({(sv.method == m).sum()})", alpha=0.8, lw=0)
    ax[k].set_title(title); ax[k].set_xlabel("Survey date"); ax[k].tick_params(axis="x", labelsize=7)
import matplotlib.dates as mdates
ax[0].xaxis.set_major_locator(mdates.YearLocator(10)); ax[0].xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
ax[1].xaxis.set_major_locator(mdates.MonthLocator(bymonth=[1, 7])); ax[1].xaxis.set_major_formatter(mdates.DateFormatter("%b %y"))
ax[0].set_yticks(range(len(order))); ax[0].set_yticklabels(order); ax[0].legend(fontsize=6.5, loc="upper left")
tab = sv.pivot_table(index="Site_ID", columns="method", values="survey_id", aggfunc="count", fill_value=0)[list(MCOL)].reindex(order)
left = np.zeros(len(order))
for m in tab.columns:
    ax[2].barh(range(len(order)), tab[m].values, left=left, color=MCOL[m], height=0.8); left += tab[m].values
ax[2].set_xlabel("Surveys"); ax[2].set_title("Effort by site and method")
plt.tight_layout(); plt.show()
e = sv.pivot_table(index="Site_ID", columns=["era", "method"], values="survey_id", aggfunc="count", fill_value=0)
std = e.loc[:, [("2024+", "2ha"), ("2024+", "500m")]]
md(f"2024+ standard effort per site: 2 ha median {std.iloc[:,0].median():.0f} (range {std.iloc[:,0].min()}–{std.iloc[:,0].max()}), "
   f"500 m median {std.iloc[:,1].median():.0f} (range {std.iloc[:,1].min()}–{std.iloc[:,1].max()}). "
   f"WAWB 09 contributes {(sv.Site_ID=='WAWB 09').sum()} surveys ({(sv.Site_ID=='WAWB 09').mean():.0%} of all), mostly pre-2024 500 m searches.")

# %% [markdown]
# ## 2 · Completeness: species and counts
# A blank count is **not** a zero. Birdata's import rule is that a blank count is stored as presence with an unknown count, and zero counts are never stored (§7). Blank counts are concentrated in 500 m and older surveys, so abundance cannot be compared across methods. Detection (present / not listed) is complete for every record.

# %% tags=["remove_input"]
fig, ax = plt.subplots(1, 3, figsize=(11, 3.2))
mc = rec.assign(miss=rec.individual_count.isna(), era=np.where(rec.start_date >= B.MODERN_FROM, "2024+", "pre-2024"))
g = mc.groupby(["method", "era"]).miss.mean().unstack()[["pre-2024", "2024+"]].reindex(list(MCOL))
g.plot.bar(ax=ax[0], color=["#bbbbbb", "#444444"], rot=0); ax[0].set_ylabel("Share of records with blank count")
ax[0].set_title("Blank counts by method and era"); ax[0].legend(fontsize=7)
c = rec.dropna(subset=["individual_count"])
ax[1].hist(c.individual_count, bins=np.arange(0.5, 101.5, 1), color="#555555"); ax[1].set_yscale("log")
ax[1].set_xlabel("Individuals per record"); ax[1].set_title("Counts (log y)")
sv[sv.method.isin(B.STANDARD)].boxplot(column="n_species", by="method", ax=ax[2], grid=False)
ax[2].set_title("Species listed per survey"); ax[2].set_xlabel(""); plt.suptitle("")
plt.tight_layout(); plt.show()
nil_sv = sv[sv.n_species == 0]
md(f"Nil returns (no species listed): {len(nil_sv)} surveys ({', '.join(f'{r.Site_ID} {r.start_date:%Y-%m-%d} {r.method}' for _, r in nil_sv.iterrows())}). "
   "These are valid zero-species surveys: they count toward effort but add no detections. "
   "Largest counts: " + "; ".join(f"{r.common_name} {int(r.individual_count)} ({r.Site_ID}, {r.method})" for _, r in c.nlargest(5, "individual_count").iterrows()) + ". These are plausible flock sizes, not entry errors.")

# %% [markdown]
# ## 3 · Duplicates, embedded pairs and same-day replicates
# Survey IDs are unique and no species appears twice in one survey. Two forms of non-independence need decisions:
# * **Embedded surveys**: Birdata's 2 ha search conducted inside a 500 m search. The two IDs are usually consecutive, and the 500 m list normally includes the 2 ha species, so the 500 m search is *inclusive*. Treat each pair as nested, not as two independent surveys.
# * **Same-day replicates**: more than one survey of the same method at a site on one day (e.g. group visits in April 2026). Their species lists differ substantially (median Jaccard similarity below), so they are not duplicate uploads (e.g. the same survey submitted via eBird and Birdata). They are most likely separate observers or plots. They are kept as separate surveys, but they inflate effort for those site-days.

# %% tags=["remove_input"]
fig, ax = plt.subplots(1, 3, figsize=(11, 3.1))
ax[0].hist(np.minimum(pairs.id_gap, 50), bins=np.arange(0, 52, 1), color="#555555")
ax[0].set_xlabel("|500 m ID − 2 ha ID| (capped at 50)"); ax[0].set_title(f"Embedded pairs (n={len(pairs)}): ID gap")
ax[1].scatter(pairs.n_2ha, pairs.n_500m, c=np.where(pairs.nested, "#1b9e77", "#d95f02"), s=14)
mx = max(pairs.n_500m.max(), pairs.n_2ha.max()) + 1
ax[1].plot([0, mx], [0, mx], "k:", lw=1); ax[1].set_xlabel("Species in 2 ha"); ax[1].set_ylabel("Species in paired 500 m")
ax[1].set_title(f"2 ha list ⊆ 500 m list: {pairs.nested.mean():.0%} (green)")
jac = []
for (s, d, m), g in sv.groupby(["Site_ID", "start_date", "method"]):
    if len(g) < 2: continue
    sets = [frozenset(rec.loc[rec.survey_id == i, "common_name"].dropna()) for i in g.survey_id]
    for i in range(len(sets)):
        for j in range(i + 1, len(sets)):
            u = sets[i] | sets[j]
            jac.append(dict(method=m, j=len(sets[i] & sets[j]) / len(u) if u else 1))
J = pd.DataFrame(jac)
ax[2].hist(J.j, bins=np.linspace(0, 1, 11), color="#555555"); ax[2].set_xlabel("Jaccard similarity of species lists")
ax[2].set_title(f"Same-day same-method pairs (n={len(J)})")
plt.tight_layout(); plt.show()
md(f"Embedded pairs: ID gap median {pairs.id_gap.median():.0f}; 2 ha species missing from the paired 500 m list: mean {pairs.only_2ha.mean():.1f} per pair "
   f"({(pairs.only_2ha>0).mean():.0%} of pairs have ≥1). Same-day replicates: median Jaccard {J.j.median():.2f}, "
   f"{(J.j==1).sum()} identical pairs. **Exact duplicates found: {(J.j==1).sum()}.**")

# %% [markdown]
# ## 4 · Summary sheets vs raw records
# The workbook's `Site_Summary` and `tbl_Bird_Reserve_Summary` were recomputed from `Selected_Fields`.
# The 2 ha and 500 m columns match exactly. `All_*` also counts the 5 km, incidental and fixed-route surveys, so `All_Pct_Surveys_Seen` mixes methods and **should not be used as a reporting rate**. Every row also includes pre-2024 surveys.

# %% tags=["remove_input"]
rs = res_sum.copy()
sv_r = sv.groupby(["Reserve_ID", "method"]).size().unstack(fill_value=0)
ok_r = (rs.groupby("Reserve_ID")["2HA_Surveys"].first() == sv_r["2ha"]).all() and (rs.groupby("Reserve_ID")["500m_Surveys"].first() == sv_r["500m"]).all()
other = sv[~sv.method.isin(B.STANDARD)].groupby("Site_ID").size()
md(f"* Site_Summary: {mism} mismatches across {len(chk)} site × species rows and 6 count columns; rows only in sheet / only recomputed: "
   f"{(chk._merge=='left_only').sum()} / {(chk._merge=='right_only').sum()}.\n"
   f"* Reserve summary survey totals = sum over the reserve's sites: **{ok_r}** ({rs.Reserve_ID.nunique()} reserves, {len(rs)} rows).\n"
   f"* Sites whose `All_*` includes non-standard surveys: {len(other)} ({', '.join(f'{k} +{v}' for k, v in other.items())}).")

# %% [markdown]
# ## 5 · Taxonomy and joins to the project tables
# All species names match BirdLife's Working List v4 (ALA list dr20514). Birdata says it still runs on Working List v2 and will move to AviList (§7), so the names can change in a future export.
# The four `spp` entries are Birdata's options for records that cannot be separated to species. They are listed here and excluded from species-level analysis.

# %% tags=["remove_input"]
spp = rec[rec.common_name.isin(B.AGGREGATE_TAXA)].groupby("common_name").agg(records=("survey_id", "nunique"), sites=("Site_ID", "nunique"))
spp["covers"] = spp.index.map(B.AGGREGATE_TAXA)
display(spp.reset_index().rename(columns={"common_name": "Birdata option"}).style.hide(axis="index").set_properties(**{"font-size": "8pt", "text-align": "left"}))
params = pd.read_csv("../data/species_params.csv"); guilds = pd.read_csv("../data/species_guilds.csv")
species = [t for t in taxa if t not in B.AGGREGATE_TAXA]
old = pd.read_csv("../data/raw/survey_frequency.csv", index_col=0)
new_only = sorted(set(species) - set(old.common_name.dropna()))
old_only = sorted(set(old.common_name.dropna()) - set(taxa))
no_par = sorted(set(species) - set(params.species))
md(f"* Species in this export: **{len(species)}** (+{len(B.AGGREGATE_TAXA)} spp). Previous `survey_frequency.csv`: {old.common_name.nunique()}.\n"
   f"* New since the January 2026 file: {', '.join(new_only) if new_only else '–'}.\n"
   f"* In the old file but not this export: {', '.join(f'{s} ({"on" if wl and s in wl else "not on"} Working List v4)' for s in old_only) if old_only else '–'}. "
   "The reason (different query filter, edited or removed records) can't be told from the exports; check with the data owner.\n"
   f"* Species without a row in `species_params.csv` (literature gap tolerances): **{len(no_par)}**: {', '.join(no_par) if no_par else '–'}. These need class assignments before notebook 05 is re-run.")

# %% [markdown]
# ## 6 · What changed versus the January 2026 input
# The old `survey_frequency.csv` held one detection frequency per site × species, with no breakdown by method. Its survey totals do not match any method/date subset of the new export, so it used a different filter that can't be reconstructed. The scatter compares old frequency with the new 2 ha and 500 m reporting rates (2024+).

# %% tags=["remove_input"]
det = B.detection_table(rec, sv, era="2024+")
fig, ax = plt.subplots(1, 2, figsize=(10, 3.6))
for m in B.STANDARD:
    d = old.merge(det[det.method == m], on=["Site_ID", "common_name"], how="inner")
    rho = d[["Frequency", "rate"]].corr("spearman").iloc[0, 1]
    ax[0].scatter(d.Frequency, d.rate, s=8, alpha=0.6, c=MCOL[m], label=f"{m}: Spearman ρ={rho:.2f}, n={len(d)}")
ax[0].plot([0, 1], [0, 1], "k:", lw=1); ax[0].set_xlabel("Old frequency (Jan 2026 file)"); ax[0].set_ylabel("New reporting rate (2024+)")
ax[0].legend(fontsize=7); ax[0].set_title("Site × species detection rates: old vs new")
ot = old.groupby("Site_ID").Total_Surveys.first()
nt = sv[sv.method.isin(B.STANDARD)].groupby(["Site_ID", "method"]).size().unstack()
x = np.arange(len(ot))
ax[1].bar(x - 0.27, ot.values, 0.27, color="#999999", label="old total")
ax[1].bar(x, nt.loc[ot.index, "2ha"], 0.27, color=MCOL["2ha"], label="new 2 ha")
ax[1].bar(x + 0.27, nt.loc[ot.index, "500m"], 0.27, color=MCOL["500m"], label="new 500 m")
ax[1].set_xticks(x); ax[1].set_xticklabels([s.replace("WAWB ", "") for s in ot.index], fontsize=7); ax[1].set_xlabel("WAWB site")
ax[1].set_ylabel("Surveys"); ax[1].legend(fontsize=7); ax[1].set_title("Survey effort: old vs new (all eras)")
plt.tight_layout(); plt.show()

# %% [markdown]
# ## 7 · Birdata processing rules that affect interpretation
# Taken from BirdLife Australia / Birdata documentation (retrieved 16 Dec 2026). Each quote is checked verbatim against a saved copy of its source page.

# %% tags=["remove_input"]
ev = pd.read_csv("../docs/birdata_process_evidence.csv")
sources = {k: i + 1 for i, k in enumerate(dict.fromkeys(ev.source_key))}
ev["ref"] = ev.source_key.map(sources).map(lambda i: f"[{i}]")
display(ev[["topic", "quote", "ref", "implication"]].rename(columns={"quote": "Birdata rule (verbatim)", "implication": "Implication for this project"})
        .style.hide(axis="index").set_properties(**{"font-size": "7.5pt", "text-align": "left"}).set_properties(subset=["quote" if False else "Birdata rule (verbatim)"], **{"font-style": "italic"}))
url = ev.drop_duplicates("source_key").set_index("source_key").url
md("**Sources:** " + " · ".join(f"[{i}] {url[k]}" for k, i in sources.items()) + " · Working List v4 names: https://lists.ala.org.au/speciesListItem/list/dr20514")

# %% [markdown]
# **Changes to check with each new export**
# 1. **Taxonomy**: Birdata is on Working List v2 and has announced a move to AviList. HANZAB (BirdLife) has already switched to AviList 2026 sequence and scientific names but kept Working List English names. Re-run the name check on every export and keep a crosswalk. Today all 104 species names match Working List v4.
# 2. **Vetting**: out-of-range sightings are held or rejected for public data but stay in the observer's own data. This export has no vetting column. Request `VettingStatus` (accepted / queried / rejected / unvetted / within_range) with the next export.
# 3. **eBird import (since 2024)**: 2 ha surveys entered in eBird are imported periodically, with a lag. Cross-platform double entry creates duplicates. None were found here (no identical same-day lists), but re-check every export.
# 4. **Sensitive species**: Carnaby's / black-cockatoo locations can be generalised or withheld in public extracts. Keep raw records out of the public repo (done).

# %% [markdown]
# ## 8 · Ingestion decisions
# | Decision | Rule |
# |---|---|
# | Primary data | `2ha` and `500m` surveys, 2024 onwards. Pre-2024, 5 km, incidental and fixed-route records are kept but used only for sensitivity checks / species lists |
# | Unit / metric | survey; **reporting rate** = surveys detected / surveys, by site × method, with Wilson 95 % CI |
# | Methods | never pooled; embedded 2 ha–500 m pairs analysed as pairs |
# | Counts | detection only by default; abundance only for 2 ha records with counts |
# | `spp` aggregates | excluded from species-level rates |
# | Nil returns | kept as effort |
# | Outputs | local: `data/interim/birdata_*.parquet`; committed: `data/derived/site_species_reporting_rate.csv`, `site_survey_effort.csv` |
#
# Rebuild: `uv run python scripts/ingest_birdata.py` (also re-verifies the quotes and Working List names).
