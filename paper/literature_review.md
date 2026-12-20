# Literature review matrix (verified 20 Dec 2026)

Every entry below was checked against the publisher or an indexing page (DOI/volume/pages), or taken from the base paper's own reference list. BibTeX keys refer to `references.bib`.

| # | Area | Reference (key) | What it contributes | How we use / differ |
|---|------|-----------------|---------------------|---------------------|
| 1 | Building damage (base) | Bar, Li & Banerjee 2026, *Sci. Adv.* 12:eaed4197 (`bar2026explaining`) | RF on >100k CalDINS records; CBFR; comprehensive model 88% (200 m dead-zone CV), 1° LOGO CV 68 ± 17%; wind direction among top MDA predictors | Same data and model family; we test whether the *representation* of wind/aspect matters, with paired tests, ablation and spatial block CV |
| 2 | Building damage | Knapp et al. 2021, *Fire Ecology* 17:25 (`knapp2021camp`) | Camp Fire: distance to nearest destroyed structure, structures destroyed within 100 m and canopy cover were strongest survival predictors | Supports our interpretation that within-fire processes (structure-to-structure spread) are missing from static covariates |
| 3 | Building damage | Troy et al. 2022, *IJWF* 31(6):586–598 (`troy2022camp`) | DINS + defensible-space logistic models; newer construction and structure features matter; defensible space weaker | Context for CBFR dominance; DINS-based like ours |
| 4 | Building damage (ML) | Zamanialaei et al. 2025, *Nat. Commun.* 16:8041 (`zamanialaei2025fire`) | ML structure-loss prediction for five large fires; relied on reconstructed exposure and omitted fire weather (per base paper) | Motivates including weather; our result shows daily gridded wind adds little *beyond* other weather |
| 5 | Wind–slope physics | Rothermel 1972, USDA FS INT-115 (`rothermel1972`) | Rate of spread scaled by (1 + Φw + Φs): wind and slope effects enter jointly | Physical motivation for a wind–slope interaction feature |
| 6 | Wind–slope physics | Viegas 2004, *IJWF* 13(2):143–156 (`viegas2004slope`) | Vectoring of wind and slope effects on the fire front | Justifies a directional (cosine) alignment term rather than magnitudes alone |
| 7 | Wind representation | Huot et al. 2022, *IEEE TGRS* 60:1–13 (`huot2022nextday`) | Next Day Wildfire Spread ML dataset (topography, weather incl. wind, vegetation) for spread prediction | Candidate data source/benchmark for Model 2 (future work); u/v and sin/cos wind encodings are standard in this line of work, so **the encoding itself is not novel** |
| 8 | Spatial validation | Roberts et al. 2017, *Ecography* 40(8):913–929 (`roberts2017cv`) | Random CV underestimates error under spatial/hierarchical dependence; recommends block CV | Basis for our 1° grid block CV |
| 9 | Spatial validation | Ploton et al. 2020, *Nat. Commun.* 11:4540 (`ploton2020spatial`) | Non-spatial validation suggested high skill; spatial validation revealed quasi-null skill | Mirrors our 93% → 67% drop |
| 10 | Model comparison | Dietterich 1998, *Neural Comput.* 10(7):1895–1923 (`dietterich1998tests`) | McNemar's test has acceptable type-I error when algorithms are run once | Justifies exact McNemar test for E1 vs E2 |
| 11 | Explainability | Strobl et al. 2007, *BMC Bioinf.* 8:25 (`strobl2007bias`) | Impurity importance is biased toward variables with many categories/scales | Why we report held-out permutation importance |
| 12 | Explainability | Lundberg et al. 2020, *Nat. Mach. Intell.* 2:56–67 (`lundberg2020trees`) | TreeSHAP | Used by base paper; SHAP left as optional extension |
| 13 | Data conventions | Abatzoglou 2013, *Int. J. Climatol.* 33:121–131 (`abatzoglou2013gridmet`); LANDFIRE 2020 Aspect metadata (`landfire2020aspect`) | gridMET `th` = wind_from_direction, degrees clockwise from north; LANDFIRE aspect = downslope azimuth, −1 for slope ≤ 2° | Verified conventions behind Wind_U/V and Wind_Slope_Alignment |

## Novelty position (what we can and cannot claim)

- **Cannot claim:** that u/v wind decomposition or a wind–aspect cosine term is new. Both are standard (wind components appear routinely in ML wind/fire work; wind–slope vectoring goes back to Rothermel and Viegas).
- **Can claim:** a controlled, leakage-safe evaluation of these physically motivated representations *for building-damage classification on the CalDINS dataset*, with (i) identical splits and paired significance testing, (ii) per-feature ablation, (iii) spatial block cross-validation compared against a majority-class baseline, (iv) verified source conventions, and (v) a reported null result: the engineered representation performs on par with raw variables, and the wind–slope alignment term adds no measurable value at daily ~4 km wind resolution.
