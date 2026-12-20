# Data dictionary: `CalDins_Original.csv`

**Source.** CAL FIRE Damage Inspection (DINS) records (2013–2024) joined to terrain, vegetation, human-footprint and weather layers. Compiled by Bar, Li & Banerjee, "Explaining building damage from wildfires in California", *Science Advances* 12, eaed4197 (2026), doi:10.1126/sciadv.aed4197. The file in this folder is kept **byte-for-byte unchanged** (`.gitattributes` stores it with `-text`).

**Shape.** 100,228 rows × 33 columns, one row per inspected building, 23 named fires.

**Profile.** Missing counts, ranges and distinct counts below were computed directly from the CSV with pandas on 2026-12-20. Units come from the source layers (gridMET, PRISM, LANDFIRE) as described in the base paper. "–" means the unit is a dimensionless index, a class code, or not stated by the source.

## Identifiers and location (never used as model inputs)
| Column | Type | Missing | Range / values | Description |
|---|---|---|---|---|
| `IDs` | float | 0 | 1 – 100230 (100,228 unique) | Record identifier |
| `Firename` | text | 0 | 23 fires | Fire event name |
| `Longitude` | float | 0 | −123.7746 – −116.4182 | WGS84 longitude |
| `Latitude` | float | 0 | 32.5925 – 41.9912 | WGS84 latitude |

## Target
| Column | Type | Missing | Values | Description |
|---|---|---|---|---|
| `Damage` | text | 0 | No Damage 40,895; Affected (1–9%) 3,437; Minor (10–25%) 1,018; Major (26–50%) 564; Destroyed (>50%) 53,878; Inaccessible 436 | DINS damage class |
| `Damage01` | int | 0 | 0 / 1 | Binary target: 1 = any damage (Affected to Destroyed), 0 = No Damage. The 436 *Inaccessible* rows are coded 1 in the source but their outcome was never observed, so the research protocol **drops them**, leaving 99,792 rows (58,897 damaged and 40,895 undamaged). |

## Predictors (27 raw model inputs)
| Column | Group | Unit | Missing | Min | Max | Description |
|---|---|---|---|---|---|---|
| `Elevation` | Terrain | m | 0 | 3 | 2772 | Elevation (LANDFIRE) |
| `Slope` | Terrain | deg | 0 | 0 | 39 | Slope |
| `Aspect` | Terrain | deg | 0 | −1 | 359 | **Downslope** azimuth, clockwise from north (LANDFIRE). `−1` = flat (slope ≤ 2°). Verified: all rows with Aspect −1 have slope 0–2°, and no row has 360. |
| `TRI` | Terrain | – | 0 | 0 | 68.04 | Terrain ruggedness index |
| `EVC` | Vegetation | code | 0 | 11 | 375 | Existing vegetation cover class (LANDFIRE) |
| `EVH` | Vegetation | code | 0 | 11 | 308 | Existing vegetation height class (LANDFIRE) |
| `EVT` | Vegetation | code | 0 | 7008 | 9829 | Existing vegetation type class (LANDFIRE) |
| `Frs_Area` | Vegetation | as source | 0 | 0 | 0.0729 | Forest area in the 100 m cell |
| `GrsShr_Area` | Vegetation | as source | 0 | 0 | 0.0729 | Grass/shrub area in the 100 m cell |
| `PFTk9` | Vegetation | – | **2,482** | 0 | 100 | Fine-to-woody fuel pixel ratio in a 9×9 kernel (base paper Eq. 1). Missing values are imputed with the training median. |
| `WUI_Area` | Human footprint | km² (base paper) | 0 | 0 | 0.0943 | Wildland–urban interface area in the 100 m cell |
| `BuildingDensity` | Human footprint | as source | 0 | 0 | 0.0121 | Building density |
| `BTF` | Human footprint | ratio | 0 | 0 | 16.73 | Building-to-forest area ratio |
| `BTGS` | Human footprint | ratio | 0 | 0 | 13.99 | Building-to-grass/shrub area ratio |
| `RoadLength` | Human footprint | as source | 0 | 0 | 0.0024 | Road length in the 100 m cell (TIGER/Line) |
| `CBFR` | Building | 0–10 | 0 | 0 | 10 | Composite Building Flammability Rating (base paper Eq. 2) |
| `BuildYear` | Building | year | 0 | 0 | 2022 | Construction year (0 = unknown in source) |
| `prcp` | Weather | mm | 0 | 0 | 17.2 | Daily precipitation on the damage date |
| `MaxRH` | Weather | % | 0 | 10.1 | 100 | Maximum relative humidity |
| `MinRH` | Weather | % | 0 | 1.0 | 60.6 | Minimum relative humidity |
| `Srad` | Weather | W/m² | 0 | 107.6 | 375.5 | Downward shortwave radiation |
| `tdmean` | Weather | °C | 0 | −19.95 | 17.88 | Mean dew point temperature (PRISM) |
| `Tmin` | Weather | K | 0 | 268.9 | 303.7 | Minimum temperature (gridMET, kelvin) |
| `Tmax` | Weather | K | 0 | 278.9 | 318.5 | Maximum temperature (gridMET, kelvin) |
| `VPD` | Weather | kPa | 0 | 0.21 | 5.68 | Vapour pressure deficit |
| `WD` | Wind | deg | 0 | 1 | 360 | gridMET `th`: direction the wind blows **from**, clockwise from north |
| `WS10m` | Wind | m/s | 0 | 1.1 | 14.0 | Wind speed at 10 m |

## Engineered features (computed, not stored in the CSV)
Single source of truth: `ml-service/app/features.py` (used by the research pipeline, `dataset/preprocessing/engineer_features.py` and the deployed ML service).

| Feature | Formula | Meaning |
|---|---|---|
| `Wind_U` | −WS10m · sin(WD) | Eastward component of the wind's travel vector (m/s) |
| `Wind_V` | −WS10m · cos(WD) | Northward component of the wind's travel vector (m/s) |
| `Wind_Slope_Alignment` | cos(((WD + 180) mod 360) − Aspect), NaN when Aspect = −1 | +1 = wind blows downslope, −1 = upslope, 0 = cross-slope |

The engineered model (E2) replaces `WD`, `WS10m` and `Aspect` with these three features, so it also has 27 predictors.

## Files derived from this dataset
| File | Content |
|---|---|
| `ml-service/models/wildfire_rf_e2.joblib` | Deployed Random Forest (200 trees, `min_samples_leaf=3`), trained by `ml-service/training/train_model.py` on the stratified 70/30 split with `random_state=42` |
| `ml-service/models/model_card.json` | Held-out metrics, training medians, library versions |
| `backend-php/config/feature_schema.json` | The 27 raw inputs with label, unit, group, observed min/max and median default |
| `backend-php/data/catalog.csv` | 300 held-out test buildings (150 per class) used by the web app catalog |
