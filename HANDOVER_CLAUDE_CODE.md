# Handover: Wildfire Research → DevOps Capstone (for Claude Code)

**Prepared:** 20 Dec 2026, ~13:00 PKT (UTC+5)
**Hard deadline:** 21 Dec 2026, 13:00 PKT. The research is **finished**. Everything left is the application, DevOps work, and filling in the evidence sections of the paper.

Read this file fully before acting. It replaces the earlier `handover.md` for everything that happened after 19 Dec.

---

## 1. Research status (FINISHED: do not redo)

Base paper: Bar, Li & Banerjee, "Explaining building damage from wildfires in California", *Science Advances* 12, eaed4197 (2026). DOI 10.1126/sciadv.aed4197.

**Contribution (final, honest framing):** a controlled, leakage-safe evaluation of physics-motivated wind features (Wind_U, Wind_V, Wind_Slope_Alignment) against the raw WD/WS10m/Aspect variables, for building-damage classification with a Random Forest. The evaluation uses paired significance tests, ablation, spatial block cross-validation against a majority-class baseline, a run without CBFR, and source conventions checked against the provider documentation. **The result is null:** the engineered features perform on par with the raw ones and don't beat them. Never describe the engineered features as an improvement. Never claim the encoding itself is novel.

### Verified conventions
- `WD` = gridMET `th` (wind_from_direction): the direction the wind blows **from**, in degrees clockwise from north.
- `Aspect` = LANDFIRE downslope azimuth. `-1` means flat (slope ≤ 2°). This is confirmed in the data: all 20,693 rows with Aspect −1 have slope 0–2°, every other row has slope ≥ 3°, and no row has 360.
- Formulas: `Wind_U = -WS10m·sin(WD)`, `Wind_V = -WS10m·cos(WD)`, `Alignment = cos(((WD+180) mod 360) − Aspect)`, set to NaN when Aspect = −1. The single source of truth is `ml-service/app/features.py`.

### Protocol
- 436 "Inaccessible" rows dropped (they are coded Damage01 = 1, but their outcome was never observed). That leaves **99,792 rows**: 58,897 damaged and 40,895 undamaged.
- Predictors: the 24 shared columns plus either the raw or the engineered wind set (27 in total). Excluded from predictors: Damage, Damage01, IDs, Firename, Longitude, Latitude.
- Pipeline: SimpleImputer(median) → RandomForest(500 trees, class_weight=balanced_subsample, rs=42). One stratified 70/30 split (69,854 / 29,938), reused for every experiment. No SMOTE, no tuning on the test set.
- Colab versions: Python 3.13.18, sklearn 1.6.1, pandas 2.2.3, numpy 2.4.6.

### Results (all observed in Colab)
| Experiment | Random split acc / AUC | Spatial 5-fold acc (mean±SD) / AUC |
|---|---|---|
| E1 raw | 0.9308 / 0.9815 | 0.671±0.112 / 0.684 |
| E2 engineered | 0.9318 / 0.9816 | 0.669±0.108 / 0.653 |
| E3d no wind/aspect | 0.9312 / 0.9809 | 0.600±0.141 / 0.641 |
| E1n no CBFR | 0.8992 / 0.9606 | 0.637±0.101 / 0.626 |
| E2n no CBFR | 0.8990 / 0.9603 | 0.642±0.098 / 0.644 |

- E1 vs E2 McNemar: 116 vs 147 discordant, p = 0.064. Bootstrap accuracy difference CI [0.0000, 0.0021]; AUC difference CI [−0.0001, 0.0002]. E1n vs E2n: p = 0.69.
- Ablation: removing any single engineered feature changes accuracy by ≤ ±0.04 pp. Removing all three costs −0.06 pp accuracy and −0.0007 AUC.
- Spatial: the models beat the majority-class baseline in only 3 of 5 folds and 10 of 23 grid cells. The main failure is that the damage rate shifts between fires.
- Permutation importance: CBFR dominates (ΔAUC 0.088). The alignment feature ranks 23rd of 27 (0.0003).
- **Model 2 (fire-spread regression) was NOT done.** The paper lists it as future work. Do not build it or fake it.

---

## 2. What is already in this repository

```
semester-research-devops/            (this folder)
├── HANDOVER_CLAUDE_CODE.md          this file
├── dataset/
│   ├── CalDins_Original.csv         original 33-column CSV (100,228 rows; 37 MB)
│   └── preprocessing/engineer_features.py   creates the engineered CSV (uses ml-service/app/features.py)
├── ml-service/                      DONE and tested (14 pytest tests pass)
│   ├── app/features.py              shared feature engineering
│   ├── app/main.py                  FastAPI: GET /health, GET /model-info, POST /predict
│   ├── models/wildfire_rf_e2.joblib deployment model (200 trees, min_samples_leaf=3; 34 MB)
│   ├── models/model_card.json       metrics (held-out acc 0.9259, AUC 0.9803), medians, versions
│   ├── training/train_model.py      regenerates model + model card + backend schema + catalog
│   ├── tests/                       pytest tests (features + API)
│   ├── requirements.txt / requirements-dev.txt (sklearn==1.9.1 pinned; model was trained with it)
│   ├── Dockerfile, .dockerignore, pytest.ini
├── backend-php/
│   ├── config/feature_schema.json   27 raw inputs: label, unit, group, min, max, default (median), nullable
│   └── data/catalog.csv             300 held-out test buildings (150 per class) with true labels
├── frontend/                        EMPTY: build Angular here
├── ansible/                         EMPTY
├── paper/
│   ├── manuscript.tex               full paper (AAAS Science-family template structure)
│   ├── references.bib               verified references
│   ├── literature_review.md         13-paper matrix + novelty position
│   ├── figures/                     6 figures (.pdf/.png) + make_figures.py (real values)
│   ├── Journal_Manuscript_draft.pdf draft compiled locally with stand-in style files
│   ├── PAPER_COMPLETION_CHECKLIST.md exactly what is still missing (A: personal, B: DevOps evidence, C: Overleaf)
│   ├── DEVOPS_EVIDENCE.md           evidence log, filled in DURING the DevOps work (real outputs only)
│   └── OVERLEAF_GUIDE.md            step-by-step for the user's final Overleaf compile
```

### ML service API contract (already implemented)
- `POST /predict` with body `{"inputs": {<27 raw features>}, "explain": true}`.
  - Raw features: the 24 shared columns plus `WD`, `WS10m`, `Aspect` (see `RAW_INPUT_FEATURES` in features.py).
  - `PFTk9` may be `null`. `Aspect` may be `-1` or `null` (flat).
  - Response fields: `probability_damage`, `predicted_class`, `predicted_label`, `threshold`, `engineered_features{Wind_U, Wind_V, Wind_Slope_Alignment}`, `model_version`, `top_contributions[8]` (each `{feature, delta_vs_median}`), `explanation_method`.
- Optional internal auth: if env `ML_SERVICE_TOKEN` is set, requests must send the header `X-Internal-Token`.
- Returns 422 for missing or unknown keys, and for out-of-range WD, WS10m or Aspect.
- Run locally: `cd ml-service && pip install -r requirements-dev.txt && pytest && uvicorn app.main:app --port 8000`.
- The ML service must **not** be published on a host port in Compose. Only the PHP backend calls it.

---

## 3. What remains (do it in this order)

The assignment PDF `DevOps_Lab_SemesterVII_Project_Final.pdf` is the authority for deliverables. There are five modules, each worth 20%.

1. **PHP backend** (`backend-php/`, mandatory; it must do real work).
   - Composer, PSR-4, PHP 8.3, PDO SQLite (simplest; one volume).
   - Endpoints, all under `/api`: `POST /auth/register`, `POST /auth/login` (bearer token, stored as a hash), `GET /auth/me`, `GET /health` (checks the DB and the ML service), `GET /model-info` (proxied), `GET /buildings` (paginated catalog from `data/catalog.csv`, with a filter), `GET /buildings/{id}`, `POST /predictions` (auth required; body is `{building_id}` or `{inputs}`; validate against `config/feature_schema.json`; call the ML service; store the result), `GET /predictions`, `GET /predictions/{id}`, `POST /predictions/{id}/verify` (`{observed_damage: 0|1}`; for catalog buildings, compare automatically with the true label), `GET /stats` (verification accuracy).
   - CORS configured from env `CORS_ALLOWED_ORIGINS`.
   - Put the ML client behind an interface so PHPUnit can use a fake.
   - Dev dependencies: phpunit, phpstan (level ≥ 5). Commit `composer.lock`.
2. **Angular frontend** (`frontend/`, the user's choice). Screens: login/register, catalog list → building detail → "Predict" → result (probability, the engineered wind features, top contributions, and a disclaimer that this is a research estimate and not emergency guidance) → verify; a manual prediction form grouped by the `group` field in the schema, with defaults set to the medians; prediction history; and stats. ESLint (angular-eslint) and unit tests. Use `/api` as the base URL and have nginx proxy `/api` to the backend.
3. **Dockerfiles and `.dockerignore`** for the backend (php:8.3-apache) and frontend (a multi-stage node build → nginx:alpine). The ML service ones already exist.
4. **`compose.yaml`** at the repo root: services `frontend` (published 80), `backend` (internal, or 8080 if needed), `ml-service` (internal only), a custom bridge network `wildfire-net`, a named volume for SQLite, healthchecks, `depends_on: condition: service_healthy`, and image tags `v1.0.0` plus `latest`. Add `.env.example`. Never commit secrets.
5. **GitHub Actions** with three independent workflows using `paths:` filters:
   - `backend-ci.yml`: setup-php, `composer install`, `php -l`, PHPStan, PHPUnit, upload artifact.
   - `frontend-ci.yml`: setup-node, `npm ci`, lint, tests, production build, upload artifact.
   - `integration-e2e.yml`: `docker compose up -d --build`, wait for health, run curl/pytest E2E (register → login → list buildings → predict → history → verify), then a `deploy` job with `needs: e2e` (SSH to EC2 using secrets). Deployment must be blocked if E2E fails.
   - Optional fourth workflow `ml-ci.yml` for pytest.
   - Branches: `main`, `develop`, `feature/*`.
6. **AWS EC2**: Ubuntu, Docker Engine plus the Compose plugin, a Security Group allowing only 22 (your IP), 80 and 443, deploy with `docker compose up -d`, and collect screenshots and evidence. The user must do the AWS console steps; give exact commands.
7. **Ansible**: `ansible/inventory.ini` using `ansible_connection=community.docker.docker` for each container, and an idempotent `install_monitoring.yml` installing `curl`/`htop`/`net-tools` across all containers. Note that nginx:alpine uses apk while the Debian images use apt. Use the `raw` module with checks plus `changed_when`, because the Alpine container has no Python. Run it twice to show idempotency.
8. **Evidence logging (continuous, not a final step)**: after each stage above (Compose running, each workflow going green, EC2 live, Ansible first and second runs), append the real outputs, run numbers, specs and screenshot file names to `paper/DEVOPS_EVIDENCE.md` (sections B1–B6). Never write anything that wasn't observed. Also create `paper/figures/architecture.pdf`, a diagram drawn from the real `compose.yaml`.
9. **Paper (LAST, after deployment)**: the user writes and compiles the paper at the very end. Do not touch the research parts of `paper/manuscript.tex`. When all of B1–B6 in `DEVOPS_EVIDENCE.md` are filled, draft replacement LaTeX for each `[TO BE COMPLETED ...]` block in the section "System Architecture, DevOps Pipeline & Reproducibility", using only that evidence, and apply it to `manuscript.tex`. Then point the user to `paper/OVERLEAF_GUIDE.md` and `PAPER_COMPLETION_CHECKLIST.md`. The user fills A1–A5 (name, affiliation, email, funding, repo URL), compiles on Overleaf with the official AAAS Science-family template, and commits `paper/Journal_Manuscript.pdf` and the sources.
10. **Root README.md** with the six required sections from the assignment: research contribution and dataset with metrics (use the tables above); architecture; local and Compose guide; CI/CD evidence; EC2 and Ansible proof; manuscript link and journal details.

### Rules carried over
- Never invent results, test passes, deployment metrics or screenshots.
- Keep the original CSV unchanged. Don't train on all 41 columns blindly. If the user adds `CalDins_41_features_DevOps_Project.csv` to `dataset/`, document it in `dataset/data_dictionary.md` (to be written), but the deployed model uses the 27 inputs above.
- The GitHub file limit is 100 MB. The model is 34 MB and the CSV 37 MB, so both are fine. Don't commit `.env`, keys or `vendor/`/`node_modules/`.
- The user prefers clear, simple explanations and exact commands. Time is short, so do the work directly and test it.
