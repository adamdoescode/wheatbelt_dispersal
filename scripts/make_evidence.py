#!/usr/bin/env python3
"""Build literature/dispersal_evidence.csv. Every quote is verified verbatim against the stored text.
Run: uv run python scripts/make_evidence.py   (exits non-zero if any quote fails)"""
import re, sys, csv
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
LIT = ROOT / "literature"

def norm(s):
    s = s.replace("\u00ad", "").replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"[|]", " ", s)
    return re.sub(r"\s+", " ", s).strip().lower()

def find_file(key):
    for sub in ("text", "abstracts"):
        p = LIT / sub / f"{key}.txt"
        if p.exists():
            return p
    raise FileNotFoundError(key)

# (species_or_group | dataset names pipe-separated, region, evidence_type, quantity, value, unit, source_key, quote, note)
E = []
def add(names, region, etype, quantity, value, unit, key, quote, note=""):
    E.append(dict(dataset_species=names, region=region, evidence_type=etype, quantity=quantity,
                  value=value, unit=unit, source_key=key, quote=quote, note=note))

# --- Wheatbelt: direct gap / dispersal data (Kellerberrin, Wyalkatchem) ---
add("Blue-breasted Fairy-wren", "WA wheatbelt (Kellerberrin)", "gap_tolerance", "gap tolerance (simulation fit)", 60, "m",
    "brooker1999_dispersal_simulation",
    "Blue-breasted Fairy-wrens were inhibited by gaps greater than about 60 m, whereas White-browed Babblers crossed gaps of at least 270 m wide.",
    "Fitted by matching a spatially explicit dispersal simulation to colour-banded dispersal frequencies")
add("White-browed Babbler", "WA wheatbelt (Kellerberrin)", "gap_tolerance", "gap tolerance (simulation fit, lower bound)", 270, "m",
    "brooker1999_dispersal_simulation",
    "Blue-breasted Fairy-wrens were inhibited by gaps greater than about 60 m, whereas White-browed Babblers crossed gaps of at least 270 m wide.",
    "'At least' 270 m; the largest gap tested")
add("Blue-breasted Fairy-wren", "WA wheatbelt (Wyalkatchem)", "dispersal_distance", "median female dispersal, small remnants", 3, "km",
    "brooker2002_bbfw_wr",
    "Dispersing females in the largest remnant moved a median straight-line distance of 400 m compared with 3 km for females in the smaller remnants.",
    "Colour-banded 1993-98; median in large remnant 0.4 km")
add("Blue-breasted Fairy-wren", "WA wheatbelt (Wyalkatchem)", "dispersal_distance", "median female dispersal, largest remnant", 400, "m",
    "brooker2002_bbfw_wr",
    "Dispersing females in the largest remnant moved a median straight-line distance of 400 m compared with 3 km for females in the smaller remnants.")
add("Blue-breasted Fairy-wren", "WA wheatbelt (Wyalkatchem)", "dispersal_distance", "maximum recorded movement (straight line)", 9, "km",
    "brooker2002_bbfw_wr",
    "The furthest recorded movement was 9 km (straight-line distance) or about 14 km by the nearest corridor route.",
    "~14 km by corridor route")
add("Blue-breasted Fairy-wren", "WA wheatbelt", "dispersal_distance", "dispersal through non-breeding habitat", 10, "km (>)",
    "brooker1997_bbfw_pcb",
    "the wrens were still capable of dispersing through non-breeding habitat for distances in excess of 10 km.")
add("Southern Scrub-robin|Redthroat|Crested Bellbird|Brown-headed Honeyeater", "WA wheatbelt (Buntine-Marchagee)", "gap_tolerance",
    "SEDS gap tolerance used (heath/shrub/mallee 60 m; woodland 120 m)", "60 / 120", "m",
    "huggett2004_buntine_marchagee",
    "The maximum distance that a dispersing bird would travel over cleared land (its ‘gap tolerance’) was set at 60 m for heath/shrub/mallee birds and 120 m for woodland birds.",
    "Design assumption in a WA wheatbelt landscape design, not a measured species value")
add("Southern Scrub-robin", "WA wheatbelt (Buntine-Marchagee)", "occupancy_isolation", "isolation distance at 10% occurrence", 1150, "m",
    "huggett2004_buntine_marchagee",
    "The Southern Scrub-robin was the least isolation-tolerant species, requiring an occupied remnant within 1,150 m for a predicted probability of occurrence of 10%",
    "Occupancy threshold, not dispersal distance")
add("Redthroat|Crested Bellbird", "WA wheatbelt (Buntine-Marchagee)", "occupancy_isolation", "isolation distance at 10% occurrence (Redthroat 1500, Crested Bellbird 2400)", "1500 / 2400", "m",
    "huggett2004_buntine_marchagee",
    "The Redthroat was the next most sensitive species to heath/shrub/mallee patch isolation (1,500 m), followed by Crested Bellbird (2,400 m).",
    "Occupancy threshold, not dispersal distance")
add("Brown-headed Honeyeater", "WA wheatbelt (Buntine-Marchagee)", "occupancy_isolation", "isolation distance at 10% occurrence", 1900, "m",
    "huggett2004_buntine_marchagee",
    "It required an occupied remnant within 1,900 m for a predicted probability of occurrence of 10%",
    "Only woodland species with a significant isolation response among those tested")
add("Grey Butcherbird", "WA wheatbelt (Buntine-Marchagee)", "occupancy_isolation", "no significant isolation effect (p = 0.328)", "", "",
    "huggett2004_buntine_marchagee", "Grey Butcherbird 30 0.96 0.328", "Table 6 row; n = 30 records")
add("Red Wattlebird", "WA wheatbelt (Buntine-Marchagee)", "occupancy_isolation", "weak isolation effect (p = 0.017)", "", "",
    "huggett2004_buntine_marchagee", "Red Wattlebird 23 5.64 0.017", "Table 6 row; n = 23 records")
add("Galah", "WA wheatbelt", "dispersal_distance", "juveniles found dead: 80% had travelled <20 km", 20, "km",
    "rowley1983_galah",
    "Of galahs marked as juveniles and later found dead, 80% had travelled less than 20 km, whilst one third had remained within 5 km of where they were hatched or netted.",
    "Band/tag recoveries, biased to shot/killed birds")
add("Galah", "WA wheatbelt", "dispersal_distance", "juveniles found dead: one third remained within 5 km of natal area", 5, "km",
    "rowley1983_galah",
    "Of galahs marked as juveniles and later found dead, 80% had travelled less than 20 km, whilst one third had remained within 5 km of where they were hatched or netted.",
    "Band/tag recoveries, biased to shot/killed birds")
add("Western Corella|Little Corella|Corella spp", "WA wheatbelt (Burakin)", "movement", "annual movement to common feeding area", 55, "km",
    "smith1992_corella",
    "immatures returned to Dalwallinu each summer and spent the rest of the year in a breeding district as part of a locally nomadic flock that moved over an area of about 250 km2",
    "Western Long-billed Corella (= Western Corella); Dalwallinu is 55 km from breeding area")
add("Galah|Australian Ringneck", "WA wheatbelt (Gimlet woodland)", "occupancy_isolation", "present in all patches regardless of remnant size/isolation", "", "",
    "arnold1998_gimlet",
    "The Galah Cacatua roseicapilla and Port Lincoln Ringnecked Parrot Platycercus zonarius were found in all patches",
    "Patches in 29 woodland patches, Gimlet Eucalyptus salubris, central wheatbelt")
add("Australian Raven|Pied Butcherbird|Crested Pigeon|Yellow-throated Miner", "WA wheatbelt (Gimlet woodland)", "occupancy_isolation",
    "large species concentrated in small remnants (not area-limited)", "", "", "arnold1998_gimlet",
    "the remaining large species of birds (Australian Raven Corvus coronoides,Pied Butcherbird Cracticus nigroregularis, Crested Pigeon Ocyphaps lophotes, and Yellow-throated Miner Manorina flavigula) were found more frequently in patches in small remnants",
    "")
add("Carnaby's Black-Cockatoo", "WA wheatbelt", "dispersal_distance", "longest patagial-tag recovery (nestling to recovery)", 177, "km",
    "rycken2024_carnaby_movements",
    "The last patagial tag was recovered along the Hill River on 24 April 2008, 34 years after, and 177 km north-west of where it was placed on a nestling at Manmanning",
    "Single record; point-to-point movements defined as >10 km")
add("Carnaby's Black-Cockatoo", "WA agricultural regions", "movement", "movement linked to spatial separation of native vegetation patches", "", "",
    "rycken2023_carnaby",
    "we concluded that movement may have been influenced by the spatial separation of patches of native vegetation",
    "Satellite-tagged n = 11")
add("small passerines (10 species) in wheatbelt shrubland remnants", "WA wheatbelt (Kellerberrin)", "matrix_use", "remnant use declines with distance (70-600 m) from road verge", "70-600", "m",
    "fortin1997_roadverges",
    "The diversity of all bird species and the richness of species dependent on native vegetation decreased significantly with the distance of remnants from road verges.",
    "Verges act as source habitat/corridor; relevant to whether the DPIRD layer captures them")
add("White-browed Babbler", "WA wheatbelt", "movement", "group movement (non-breeding), majority never seen again", "", "",
    "cale2002_babbler",
    "Some groups that moved returned prior to the next breeding season, but the majority were never seen again.",
    "Group dispersal rather than individual natal dispersal")
# --- Other Australia ---
add("Grey Shrike-thrush", "Victoria (forest/farmland)", "gap_tolerance", "gap-tolerance threshold (playback)", 85, "m",
    "robertson_radford2009_gapcrossing",
    "we identified a gap-tolerance threshold of 85 m for the shrike-thrush and 65 m for the treecreeper beyond which individuals were most unlikely to cross.",
    "Increased to up to 260 m with scattered paddock trees")
add("Grey Shrike-thrush", "Victoria (forest/farmland)", "gap_tolerance", "max crossing with scattered paddock trees", 260, "m",
    "robertson_radford2009_gapcrossing",
    "The presence of scattered paddock trees increased functional connectivity for the shrike-thrush, with individuals crossing up to 260 m when scattered trees were present.")
add("Red-capped Robin", "Victoria (Terrick Terrick NP)", "dispersal_distance", "furthest recorded juvenile dispersal", 36, "km",
    "dowling2003_redcappedrobin",
    "A ninth bird was resighted in Gunbower State Forest, 36 km from where it was banded. This is the furthest recorded dispersal movement of a Red-capped Robin.",
    "8 of 67 juveniles recruited locally in 2000-01")
add("Australian Magpie", "south-eastern Australia", "dispersal_distance", "most dispersing juveniles settle within", 7, "km",
    "baker2000_magpie",
    "Observational studies in south-eastern Australia suggest that most dispersing juveniles settle within 7 km of their natal territory.",
    "Genetic gene flow up to 1599 km")
add("Australian Magpie", "Canberra (cited in WA Corella paper)", "dispersal_distance", "most dispersing juveniles settled within", 1.6, "km",
    "rowley2023_magpie_demography", "Most dispersing juveniles settled on territory ≤ 1.6 km from natal site.",
    "Table-row attribution to Veltman & Carrick (1990), Canberra, in Rowley et al. 2023; confirm in PDF")
add("Australian Magpie", "Perth (Guildford)", "dispersal_distance", "dispersal rare in Perth population", "", "",
    "rowley2023_magpie_demography",
    "The limited extent of intra- and inter-population dispersal contrasted markedly with that in many other magpie populations",
    "Urban Perth population, 'relative lack of successful settlement options'")
add("Striated Pardalote|Spotted Pardalote|Western Gerygone", "south-eastern Australia", "qualitative_mobility", "seasonal dispersal extensive vs sedentary thornbills", "", "",
    "woinarski1989_leafgleaners",
    "Both pardalotes and two gerygones show seasonal dispersal which is extensive relative to the marked sedentary nature typical of thornbills.",
    "Thornbills (incl. Inland Thornbill) graded sedentary")
add("Chestnut-rumped Thornbill", "arid central Australia", "site_fidelity", "individuals recaptured at same site (10 yr banding)", "27.2", "%",
    "pascoe2019_site_fidelity", "Chestnut-rumped Thornbill Acanthiza uropygialis 33 (10) 9 27.2 30.3",
    "High site fidelity in arid NT")
add("Red-capped Robin", "arid central Australia", "site_fidelity", "individuals recaptured at same site", "8.9", "%",
    "pascoe2019_site_fidelity", "Red-capped Robin Petroica goodenovii 78 (9) 7 8.9 11.5", "")
add("Yellow-rumped Thornbill", "arid central Australia", "site_fidelity", "individuals recaptured at same site", "2.5", "%",
    "pascoe2019_site_fidelity", "Yellow-rumped Thornbill Acanthiza chrysorrhoa 40 (1) 1 2.5 2.5", "Low fidelity: more mobile than the other thornbills")
add("Weebill|Grey Shrike-thrush|Striated Pardalote", "Victoria (Box-Ironbark)", "qualitative_mobility",
    "classed 'moderate or higher mobility (inconclusive)' by literature + expert opinion", "moderate", "category",
    "amos2012_plos",
    "Moderate inconclusive1 Yellow-tufted Honeyeater (Lichenostomus melanops; YTH) Striated Pardalote (Pardalotus striatus; STP) Spotted Pardalote (Pardalotus punctatus; SPP) Grey Shrike-thrush (Colluricincla harmonica: GST) Weebill (Smicornis brevirostris; WB)",
    "Experts: high resistance only at >=5 km of tree-cover for Grey Shrike-thrush and Weebill (>=2 km for fairy-wrens/yellow robin)")
# --- Perth / South-West ---
add("Golden Whistler|Western Thornbill", "Perth (Kings Park)", "matrix_use", "occasional vagrants through suburban matrix", "", "",
    "davis2009_gnangara_avifauna",
    "Golden Whistler and Western Thornbill have occasionally been recorded since 1986 as vagrants in Kings Park (Recher 1997), indicating some ability to disperse through the suburban matrix.")
add("Red-capped Robin|Scarlet Robin|Western Yellow Robin|Jacky Winter", "Perth (Kings Park)", "matrix_use", "no robin resighted in Kings Park for >50 yr", "", "",
    "davis2009_gnangara_avifauna",
    "Conversely, no species of Robin has been resighted for over 50 years in Kings Park, indicating that this group is unable to disperse through the urban matrix.")
add("Brown Honeyeater|White-eared Honeyeater|Singing Honeyeater|Red Wattlebird", "Perth / SW WA", "qualitative_mobility", "nectar-dependent honeyeaters highly dispersive", "", "",
    "davis2009_gnangara_avifauna",
    "Many species in the GSS area are highly dispersive, especially nectar-dependent honeyeaters which follow flowering resources throughout the state.")
# --- Goldfields: residency status table (Chapman & Kealley 2001) parsed below ---
# --- General / modelling ---
add("(all passerines; generic kernel)", "global (birds)", "kernel", "natal dispersal tail, P(dist > D) = exp(-D/1.64) in median-distance units (uncorrected); exp(-D/2.6) corrected", "1.64 / 2.6", "median units",
    "sutherland2000_scaling", "Pr(distance dispersed > D) = e^(-(D/1.64)), r² = 0.99 for birds", "Negative-exponential justification for the kernel; maxima ~4.9x median")
add("(all birds)", "global (birds)", "kernel", "max natal dispersal ≈ 4.9 × median", 4.9, "ratio",
    "sutherland2000_scaling", "The estimated maximum distance that dispersing individuals of a species with a given body mass were expected to move was 4.9 and 5.8 times the median dispersal distance in birds and mammals, respectively",
    "")
add("(woodland birds generally)", "Victoria / NSW", "qualitative_mobility", "movement strategies similar across sedentary & semi-nomadic woodland species", "", "",
    "doerr2011_treecreeper", "we found the movement strategies of these species at the local landscape scale were similar.",
    "Weakens species-specific parameterisation when direct data lacking")
add("(all birds)", "UK ringing data", "qualitative_mobility", "migrants disperse further than residents", "", "",
    "paradis1998_natal", "Migrant species disperse further than resident ones, this relation was independent of body size but not of phylogeny.")

# Kurrawang residency table (Goldfields, Kalgoorlie)
t = re.sub(r"\s+", " ", (LIT / "text" / "chapman_kealley2001_kurrawang.txt").read_text())
tab = t[t.find("TABLE 1 The past"):]
import pandas as pd
sp = sorted(set(pd.read_csv(ROOT / "data/raw/survey_frequency.csv").common_name))
for s in sp:
    m = re.search(re.escape(s) + r" [A-Z][a-z]+ [A-Za-z/\.\- ]{3,28}? (YES|NO) (YES|NO) (very common|common|uncommon|uncommom|rare) (resident|nomad|migrant)", tab)
    if m:
        add(s, "WA Goldfields (Kurrawang NR, Kalgoorlie)", "residency", "residency status 1988-96", m.group(4), "category",
            "chapman_kealley2001_kurrawang", m.group(0), "Qualitative: resident / nomad / migrant")

# verify
bad = 0
for r in E:
    q = norm(r["quote"]); body = norm(find_file(r["source_key"]).read_text())
    if q not in body:
        bad += 1; print("QUOTE NOT FOUND:", r["source_key"], "|", r["quote"][:90])
out = LIT / "dispersal_evidence.csv"
with out.open("w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(E[0].keys())); w.writeheader(); w.writerows(E)
print(f"{len(E)} rows written, {bad} failed verification")
sys.exit(1 if bad else 0)
