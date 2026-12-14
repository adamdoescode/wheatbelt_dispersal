#!/usr/bin/env python3
"""Merge provisional guilds + literature evidence -> data/species_params.csv
Classes and gap tolerances (m): central value is a published number where one exists; low/high are judgement bounds."""
import pandas as pd
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]

CLASSES = {  # class: (low, central, high) single-gap tolerance in m, plus rationale
    "shrub_sedentary":   (40, 60, 120,   "Blue-breasted Fairy-wren 60 m (Brooker 1999); heath/shrub/mallee birds 60 m (Huggett 2004)"),
    "woodland_sedentary":(85, 120, 270,  "woodland birds 120 m (Huggett 2004); Grey Shrike-thrush 85 m (Robertson & Radford 2009)"),
    "intermediate":      (270, 500, 1500,"White-browed Babbler >=270 m (Brooker 1999); upper bound = isolation thresholds 1.2-2.4 km (Huggett 2004)"),
    "mobile":            (1000, 2000, 5000,"No direct gap data; Galah/Ringneck in all patches (Arnold 1998); Galah juveniles 80% <20 km (Rowley 1983)"),
    "nomadic_aerial":    (3000, 8000, 20000,"Resident/nomad/migrant status (Chapman & Kealley 2001); no gap data"),
}
SHRUB = {"Blue-breasted Fairy-wren","Splendid Fairy-wren","White-winged Fairy-wren","Southern Scrub-robin","Redthroat",
         "Crested Bellbird","Shy Heathwren","Chestnut-rumped Thornbill","Inland Thornbill","Painted Button-quail",
         "White-browed Scrubwren","Western Thornbill"}
INTERMEDIATE_OVERRIDE = {"White-browed Babbler","Yellow-rumped Thornbill","Striated Pardalote","Spotted Pardalote",
                         "Western Gerygone"}   # Woinarski 1989: pardalotes/gerygones disperse seasonally; Pascoe 2019: low YRT fidelity
MOBILE_OVERRIDE = {"Galah","Australian Ringneck","Western Corella","Little Corella","Corella spp","Carnaby's Black-Cockatoo",
                   "White-tailed Black-Cockatoo spp","Red-tailed Black-Cockatoo","Australian Raven","Little Crow","Mulga Parrot",
                   "Elegant Parrot","Red-capped Parrot","Regent Parrot","Western Rosella","Crested Pigeon","Common Bronzewing"}
NOMADIC = {"Brown Honeyeater","White-fronted Honeyeater","Pied Honeyeater","Emu","Magpie-lark","Mistletoebird","White-fronted Chat",
           "Pallid Cuckoo","Horsfield's Bronze-Cuckoo","Bronze Cuckoo","Shining Bronze-Cuckoo","Black-eared Cuckoo","Rainbow Bee-eater",
           "Tree Martin","Fairy Martin","Welcome Swallow","Black-faced Woodswallow","Dusky Woodswallow","White-winged Triller",
           "Rufous Songlark","Silvereye","Wedge-tailed Eagle","Little Eagle","Whistling Kite","Spotted Harrier","Nankeen Kestrel",
           "Brown Falcon","Australian Hobby","Brown Goshawk","Grey Teal","Australian Shelduck","Australian Wood Duck","White-necked Heron",
           "Rock Dove","Black-faced Cuckoo-shrike","Sacred Kingfisher","Red-backed Kingfisher","Spotted Nightjar"}

g = pd.read_csv(ROOT / "data/species_guilds.csv")[["species", "guild"]]
ev = pd.read_csv(ROOT / "literature/dispersal_evidence.csv")
freq = pd.read_csv(ROOT / "data/raw/survey_frequency.csv")
freq["site"] = freq.Site_ID.str.strip()
occ = freq.groupby("common_name").agg(n_sites=("site", "nunique"), mean_freq=("Frequency", "mean"))

def tier(row):
    t = "E"
    order = "ABCDE"
    for _, r in ev.iterrows():
        if row.species not in str(r.dataset_species).split("|"):
            continue
        wa = any(k in str(r.region) for k in ("WA", "Wheatbelt", "Goldfields", "Perth"))
        et = r.evidence_type
        if wa and et in ("gap_tolerance", "dispersal_distance", "movement") and "SEDS gap tolerance used" not in str(r.quantity):
            c = "A"
        elif wa and et == "occupancy_isolation":
            c = "B"
        elif not wa and et in ("gap_tolerance", "dispersal_distance", "site_fidelity", "qualitative_mobility"):
            c = "C"
        else:
            c = "D"
        if order.index(c) < order.index(t):
            t = c
    return t

rows = []
for _, r in g.iterrows():
    s = r.species
    if s in NOMADIC: cl = "nomadic_aerial"
    elif s in MOBILE_OVERRIDE: cl = "mobile"
    elif s in INTERMEDIATE_OVERRIDE: cl = "intermediate"
    elif s in SHRUB: cl = "shrub_sedentary"
    elif r.guild == "sedentary": cl = "woodland_sedentary"
    elif r.guild == "mobile": cl = "mobile"
    else: cl = "intermediate"
    lo, c, hi, why = CLASSES[cl]
    keys = sorted(set(ev[ev.dataset_species.fillna("").apply(lambda x: s in str(x).split("|"))].source_key))
    res = ev[(ev.evidence_type == "residency") & (ev.dataset_species == s)].value
    rows.append(dict(species=s, guild_placeholder=r.guild, lit_class=cl, gap_low_m=lo, gap_central_m=c, gap_high_m=hi,
                     evidence_tier=tier(type("R", (), {"species": s})()),
                     goldfields_status=res.iloc[0] if len(res) else "", sources="; ".join(keys)))
out = pd.DataFrame(rows).merge(occ, left_on="species", right_index=True, how="left").sort_values(["n_sites", "mean_freq"], ascending=False)
out.to_csv(ROOT / "data/species_params.csv", index=False)
pd.DataFrame([(k, *v) for k, v in CLASSES.items()], columns=["lit_class", "gap_low_m", "gap_central_m", "gap_high_m", "basis"]).to_csv(ROOT / "data/class_params.csv", index=False)
print(out.evidence_tier.value_counts().sort_index().to_string()); print(out.lit_class.value_counts().to_string())
print(out.head(25)[["species","lit_class","evidence_tier","goldfields_status","n_sites"]].to_string())
