#!/usr/bin/env bash
# Re-download the open-access full texts (git-ignored; not redistributed). Paywalled items are abstract-only and not covered.
cd ~/workspace/wheatbelt-connectivity
mkdir -p literature/{pdf,html,text}
f(){ python3 scripts/fetch_lit.py "$@" 2>&1 | tail -1; }
f huggett2004_buntine_marchagee "https://library.dbca.wa.gov.au/FullTextFiles/925541.pdf"
f davis_ecological_linkages_criteria "https://library.dbca.wa.gov.au/static/FullTextFiles/069203.pdf"
f robertson_radford2009_gapcrossing "http://connectingcountry.org.au/resources/Robertson_Radford_AEC_2009_Gap-crossing.pdf"
f rowley2023_magpie_demography "https://absa.asn.au/wp-content/uploads/2023/05/5_V47_Pg16-32_WesternMagpie_ALill_V4.pdf"
f pascoe2019_site_fidelity "https://absa.asn.au/wp-content/uploads/2019/05/2_FINAL_V43_Pg_8-18_SiteFidility_Pascoe_V2.pdf"
f amos2012_plos "https://journals.plos.org/plosone/article/file?id=10.1371%2Fjournal.pone.0030888&type=printable"
f insight2012_moore_catchment_birds "https://www.moorecatchment.org.au/projects/Improving%20habitat%20and%20connectivity%20for%20birds%20in%20Moore%20River%20catchment_InSight%20Ecology_201212.pdf"
f lambeck_focal_review "https://www.insidecotton.com/sites/default/files/article-files/pr071247.pdf"
f dcceew2014_south_coast_threatened_birds "https://www.dcceew.gov.au/sites/default/files/documents/south-coast-threatened-birds-2014.pdf"
f birdlife_tnc_gww_birds "https://www.natureaustralia.org.au/content/dam/tnc/nature/en/documents/australia/Great-Western-Woodlands-Bird-Survey-Report.pdf"
f sutherland2000_scaling "https://ecologyandsociety.org/vol4/iss1/art16/main.html"
f brooker1999_dispersal_simulation "https://ecologyandsociety.org/vol3/iss1/art4/"
f woinarski1989_leafgleaners "https://absa.asn.au/wp-content/uploads/2021/09/Cor-Vol-13-Pg73-80_SmallLeaf-GleaningBirdSpecies.pdf"
f coop_breeding_corella1995 "https://absa.asn.au/wp-content/uploads/2021/08/Cor-Vol-19-Pg73-90_CooperativeBreeding_AustralasianBirds.pdf"
f bassstrait_landbirds_corella "https://absa.asn.au/wp-content/uploads/2021/08/Cor-Vol-15-Pg1-7_LandBirdMovements_BassStrait.pdf"
f nature_magpie_genetics "https://nature.com/articles/6887330.pdf"
f rufouswhistler_farrell2025 "https://absa.asn.au/wp-content/uploads/2025/08/13_V49_Pg64-68_RufousWhistlers_Farrell_7Aug25_V02.pdf"
f rowley2022_magpie_breeding "https://absa.asn.au/wp-content/uploads/2022/09/FINAL_10_V46_Pg46-61_WesternMagpie_IRowley_V5.pdf"
f chapman_kealley2001_kurrawang "https://library.dbca.wa.gov.au/Journals/080273/080273-03.022.pdf"
f davis2009_gnangara_avifauna "https://library.dbca.wa.gov.au/FullTextFiles/922979.pdf"
