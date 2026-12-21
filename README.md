# Wildfire Building-Damage Prediction: Research to Production

[![backend-ci](https://github.com/talalvirk/semester-research-devops/actions/workflows/backend-ci.yml/badge.svg)](https://github.com/talalvirk/semester-research-devops/actions/workflows/backend-ci.yml)
[![frontend-ci](https://github.com/talalvirk/semester-research-devops/actions/workflows/frontend-ci.yml/badge.svg)](https://github.com/talalvirk/semester-research-devops/actions/workflows/frontend-ci.yml)
[![integration-e2e](https://github.com/talalvirk/semester-research-devops/actions/workflows/integration-e2e.yml/badge.svg)](https://github.com/talalvirk/semester-research-devops/actions/workflows/integration-e2e.yml)
[![ml-ci](https://github.com/talalvirk/semester-research-devops/actions/workflows/ml-ci.yml/badge.svg)](https://github.com/talalvirk/semester-research-devops/actions/workflows/ml-ci.yml)

BSSE Semester VII DevOps capstone. A semester research model of wildfire building damage is served by an **Angular** frontend, a **PHP 8.3** backend and an internal **FastAPI** ML service. The stack runs with **Docker Compose**, is tested and deployed by **GitHub Actions**, runs on **AWS EC2**, and has its containers configured with **Ansible**.

**Live deployment:** http://43.204.238.18 (AWS EC2, ap-south-1)

> The predictions are research estimates from a model trained on historical inspections. They are **not** forecasts and **not** emergency guidance.

---

## 1. Research contribution and dataset

**Base paper.** S. Bar, S. Li, T. Banerjee, "Explaining building damage from wildfires in California", *Science Advances* 12, eaed4197 (2026). doi:[10.1126/sciadv.aed4197](https://doi.org/10.1126/sciadv.aed4197)

**Problem.** The base study models building damage with a Random Forest using raw wind direction (`WD`), wind speed (`WS10m`) and terrain `Aspect`. Angles such as 1° and 359° are numerically far apart but physically almost identical. Wind direction also matters most relative to the slope. Does encoding wind physically help?

**Contribution.** This is a controlled, leakage-safe evaluation of physics-motivated wind features against the raw variables:
- `Wind_U = −WS10m·sin(WD)` and `Wind_V = −WS10m·cos(WD)`: the wind's travel vector
- `Wind_Slope_Alignment = cos(((WD+180) mod 360) − Aspect)`: +1 downslope, −1 upslope; undefined on flat ground

The evaluation uses paired significance tests, ablation, spatial block cross-validation against a majority-class baseline, a run without CBFR, and source conventions checked against the provider documentation.

**Result (null).** The engineered features perform **on par** with the raw ones and do **not** beat them. The encoding itself is not claimed as novel.

**Dataset.** `dataset/CalDins_Original.csv` holds 100,228 CAL FIRE DINS records × 33 columns from 23 fires (2013–2024); see [`dataset/data_dictionary.md`](dataset/data_dictionary.md). The 436 *Inaccessible* rows are dropped because their outcome was never observed, leaving **99,792 rows** (58,897 damaged and 40,895 undamaged). There are 27 predictors. The pipeline is `SimpleImputer(median)` → `RandomForest(500 trees, class_weight=balanced_subsample, random_state=42)`, on one stratified 70/30 split (69,854 / 29,938).

| Experiment | Random split acc / AUC | Spatial 5-fold acc (mean ± SD) / AUC |
|---|---|---|
| E1 raw wind/aspect | 0.9308 / 0.9815 | 0.671 ± 0.112 / 0.684 |
| E2 engineered | 0.9318 / 0.9816 | 0.669 ± 0.108 / 0.653 |
| E3d no wind/aspect | 0.9312 / 0.9809 | 0.600 ± 0.141 / 0.641 |
| E1n raw, no CBFR | 0.8992 / 0.9606 | 0.637 ± 0.101 / 0.626 |
| E2n engineered, no CBFR | 0.8990 / 0.9603 | 0.642 ± 0.098 / 0.644 |

- **E1 vs E2:** McNemar 116 vs 147 discordant pairs, p = 0.064. Bootstrap CI for the accuracy difference [0.0000, 0.0021], and for the AUC difference [−0.0001, 0.0002]. E1n vs E2n: p = 0.69.
- **Ablation:** removing any single engineered feature changes accuracy by ≤ ±0.04 pp. Removing all three costs −0.06 pp accuracy and −0.0007 AUC.
- **Spatial validation:** the models beat the majority-class baseline in only 3 of 5 folds and 10 of 23 grid cells, mainly because the damage rate shifts between fires.
- **Permutation importance:** CBFR dominates (ΔAUC 0.088). The alignment index ranks 23rd of 27 (0.0003).
- **Reproducibility check (2026-12-21):** re-running the configuration in Colab (Python 3.13.18, scikit-learn 1.6.1) reproduced every random-split accuracy and AUC above and the McNemar counts (116/147). The split, spatial folds, per-record test predictions and configuration are in [`research/`](research/); `python research/check_export.py` verifies them.
- **Deployed model:** a smaller forest (200 trees, `min_samples_leaf=3`) on the same split. Held-out accuracy 0.9259, ROC-AUC 0.9803 (`ml-service/models/model_card.json`).

## 2. Multi-technology architecture

![Architecture](paper/figures/architecture.png)

*Generated from the real `compose.yaml` by `paper/figures/make_architecture.py`.*

| Tier | Technology | Role |
|---|---|---|
| `frontend` | Angular 22 → `nginx:alpine` | SPA: login/register, building catalog, building detail → *Predict* → result (probability, engineered wind features, top contributions, disclaimer) → *Verify*; manual prediction form grouped by feature group with median defaults; history; stats. nginx serves the bundle and **reverse-proxies `/api/*`** to the backend, so the browser talks to a single origin. |
| `backend` | PHP 8.3 + Apache, Composer (PSR-4), PDO SQLite | REST API: auth with bearer tokens (stored as SHA-256 hashes), catalog of 300 held-out buildings (true label hidden until verification), input validation against `config/feature_schema.json`, orchestration of ML calls, prediction history, verification and accuracy stats. CORS is configured from `CORS_ALLOWED_ORIGINS`. |
| `ml-service` | Python 3.13, FastAPI, scikit-learn | Internal inference: computes `Wind_U`, `Wind_V` and `Wind_Slope_Alignment` with the same `features.py` as the research code, returns the probability and local sensitivity explanations. It requires the `X-Internal-Token` header and is **not published on any host port**. |

**Request flow:** browser → `http://host/` (nginx) → `/api/predictions` → PHP validates and stores → `POST http://ml-service:8000/predict` over the `wildfire-net` bridge network → result is stored in SQLite (`wildfire-sqlite-data` volume) → JSON back to the UI.

**API (all under `/api`):** `GET /health`, `GET /model-info`, `GET /feature-schema`, `POST /auth/register`, `POST /auth/login`, `GET /auth/me`, `GET /buildings` (`page`, `per_page`, `search`, `cbfr_min`, `cbfr_max`, `flat`), `GET /buildings/{id}`, `POST /predictions` (`{building_id}` or `{inputs}`), `GET /predictions`, `GET /predictions/{id}`, `POST /predictions/{id}/verify`, `GET /stats`.

## 3. Local and Docker Compose guide

**Prerequisites:** Docker Engine with the Compose plugin (Docker Desktop on Windows/macOS) and Git.

```bash
git clone https://github.com/talalvirk/semester-research-devops.git
cd semester-research-devops
cp .env.example .env                      # then set ML_SERVICE_TOKEN to a long random value:
#   openssl rand -hex 32
docker compose up -d --build              # builds and starts all three services
docker compose ps                         # wait until all are (healthy)
```
Open http://localhost, register, pick a building and click **Predict damage**.

| Variable (`.env`) | Default | Purpose |
|---|---|---|
| `IMAGE_TAG` | `v1.0.0` | Version tag for all images (each is also tagged `latest`) |
| `ML_SERVICE_TOKEN` | *required* | Shared secret between the backend and the ML service |
| `CORS_ALLOWED_ORIGINS` | `http://localhost,http://localhost:4200` | Allowed browser origins |
| `FRONTEND_PORT` | `80` | Public web port |
| `BACKEND_BIND` / `BACKEND_PORT` | `127.0.0.1` / `8080` | Backend debug port, loopback only |
| `TOKEN_TTL_SECONDS` | `604800` | Login token lifetime |
| `DECISION_THRESHOLD` | `0.5` | Probability threshold for the "damage" label |

**End-to-end test** of the running stack (Python standard library only):
```bash
python e2e/run_e2e.py --base-url http://localhost --check-ml-private
```

**Run each part without Docker (development):**
```bash
# ML service
cd ml-service && pip install -r requirements-dev.txt && pytest && uvicorn app.main:app --port 8000
# Backend (PHP 8.3 + Composer)
cd backend-php && composer install && vendor/bin/phpstan analyse && vendor/bin/phpunit
ML_SERVICE_URL=http://localhost:8000 php -S localhost:8080 -t public
# Frontend (Node 24); ng serve proxies /api to localhost:8080 (proxy.conf.json)
cd frontend && npm ci && npm run lint && npm run test:ci && npm start
```

**Containers:** `frontend` is a multi-stage `node:24-alpine` → `nginx:1.29-alpine` build. `backend` is a multi-stage `composer:2` → `php:8.3-apache` build. `ml-service` is built on `python:3.13-slim` and runs as a non-root user. Each folder has a `.dockerignore` that excludes `vendor/`, `node_modules/`, caches, tests and `.env`. Compose provides healthchecks on every service, `depends_on: condition: service_healthy` (ml-service → backend → frontend), the custom bridge network `wildfire-net`, and the named volume `wildfire-sqlite-data`.

## 4. Decoupled and combined CI/CD

| Workflow | Trigger | Steps |
|---|---|---|
| [`backend-ci.yml`](.github/workflows/backend-ci.yml) | changes in `backend-php/**` only | setup-php 8.3 → `composer validate` → `composer install` → `php -l` on every file → PHPStan **level 8** → PHPUnit (24 tests) → production tarball + JUnit report uploaded as artifacts |
| [`frontend-ci.yml`](.github/workflows/frontend-ci.yml) | changes in `frontend/**` only | setup-node 24 → `npm ci` → angular-eslint → `tsc --noEmit` → Vitest unit tests (16) → `ng build --configuration production` → bundle uploaded as artifact |
| [`ml-ci.yml`](.github/workflows/ml-ci.yml) (optional) | changes in `ml-service/**` only | setup-python 3.13 → pytest |
| [`integration-e2e.yml`](.github/workflows/integration-e2e.yml) | push/PR to `main` or `develop` | job **e2e**: `docker compose up -d --build` → wait for healthy → `e2e/run_e2e.py` (register, login, catalog, detail, predict catalog + manual, validation, history, verify, stats, CORS, ML port closed) → curl smoke test. Job **deploy** has `needs: e2e` and runs only on push to `main`: SSH to EC2 → `git reset --hard origin/main` → `docker compose up -d --build` → public URL check. **If any E2E check fails, deploy does not run.** |

Failure isolation: the path filters mean a backend failure never triggers or marks the frontend pipeline, and the reverse is also true. Branches: `main` (deployed), `develop` (integration), `feature/*` (backend-php, frontend-angular, docker-compose, ci-pipelines, ec2-deploy, ansible, docs-and-fixes).

**Observed runs** (details in [`paper/DEVOPS_EVIDENCE.md`](paper/DEVOPS_EVIDENCE.md)):
- `backend-ci` #1, `frontend-ci` #1, `ml-ci` #1: success (2026-12-20)
- `integration-e2e` #1: e2e success; deploy **blocked** at the secrets check (EC2 not yet configured)
- `integration-e2e` #4 on `main`: **e2e success → deploy success** (2026-12-20 16:55 UTC)

Screenshots:

![backend-ci green](docs/screenshots/ci-backend-green.png)
![frontend-ci green](docs/screenshots/ci-frontend-green.png)
![integration-e2e: e2e then deploy](docs/screenshots/ci-integration-e2e-deploy.png)

## 5. AWS EC2 and Ansible proof

**EC2:** `c7i-flex.large` (2 vCPU, 3.7 GiB RAM, 19 GB disk), Ubuntu 26.04.1 LTS, region ap-south-1 (Mumbai), with Docker Engine 29.10.2 and Compose plugin 5.8.1 from Docker's apt repository, plus 4 GiB swap. It was set up once with [`deploy/ec2-setup.sh`](deploy/ec2-setup.sh); later deployments are automatic through `integration-e2e`.

**Security Group (inbound):** 22/tcp SSH, 80/tcp HTTP, 443/tcp HTTPS. The backend is bound to `127.0.0.1:8080`, and the ML service has no host port. An external check confirmed both are unreachable from the internet. SSH is open to `0.0.0.0/0` so that GitHub-hosted runners can deploy; authentication is by key pair only.

**Live checks** (2026-12-20): from outside, `GET /` and `GET /api/health` returned HTTP 200 in 0.13–0.32 s. `e2e/run_e2e.py --base-url http://43.204.238.18` gave **22/22 checks passed**. On the host, `/api/health` answered in 8–9 ms. `docker stats` memory use: frontend 11 MiB, backend 38 MiB, ml-service 357 MiB.

Screenshots:

![Security Group inbound rules](docs/screenshots/ec2-security-group.png)
![Live UI on the EC2 public IP](docs/screenshots/live-ui-ec2.png)
![Live prediction (PHP API + ML service) on EC2](docs/screenshots/live-prediction.png)

**Ansible** ([`ansible/inventory.ini`](ansible/inventory.ini), [`ansible/install_monitoring.yml`](ansible/install_monitoring.yml)): the control node is the EC2 host. Each running container is a target through `ansible_connection=community.docker.docker` (as root). Because `nginx:alpine` has no Python, the playbook uses `raw` tasks that check first and install only what is missing (`apt` for the Debian-based backend and ML images, `apk` for Alpine), with `changed_when` tied to an actual install. It then verifies that `curl`, `htop` and `netstat` run.

```bash
cd ansible && ansible-playbook install_monitoring.yml   # run twice
```
Observed on EC2 (ansible-core 2.20.1, community.docker 5.0.4):
```
# first run
wildfire-backend-1         : ok=5    changed=1    unreachable=0    failed=0    skipped=1
wildfire-frontend-1        : ok=5    changed=1    unreachable=0    failed=0    skipped=1
wildfire-ml-service-1      : ok=5    changed=1    unreachable=0    failed=0    skipped=1
# second run (idempotent)
wildfire-backend-1         : ok=5    changed=0    unreachable=0    failed=0    skipped=1
wildfire-frontend-1        : ok=5    changed=0    unreachable=0    failed=0    skipped=1
wildfire-ml-service-1      : ok=5    changed=0    unreachable=0    failed=0    skipped=1
```
Screenshots:

![Ansible first run](docs/screenshots/ansible-run1.png)
![Ansible second run (idempotent)](docs/screenshots/ansible-run2.png)

## 6. Research manuscript and citation

- Manuscript source: [`paper/manuscript.tex`](paper/manuscript.tex), [`paper/references.bib`](paper/references.bib), [`paper/figures/`](paper/figures/)
- Compiled PDF: [`paper/Journal_Manuscript.pdf`](paper/Journal_Manuscript.pdf)
- Target journal: *Science Advances* (AAAS), formatted with the official AAAS Science-family journals LaTeX template
- The manuscript includes the section *System Architecture, DevOps Pipeline & Reproducibility*.

Cite the base study as:
> Bar, S., Li, S., & Banerjee, T. (2026). Explaining building damage from wildfires in California. *Science Advances*, 12, eaed4197. https://doi.org/10.1126/sciadv.aed4197

## Repository layout
```
backend-php/     PHP 8.3 API (Composer, PHPUnit, PHPStan, Dockerfile, .dockerignore)
frontend/        Angular 22 UI (ESLint, Vitest, Dockerfile, nginx config)
ml-service/      FastAPI inference service, trained model, training script, pytest
dataset/         CalDins_Original.csv, data_dictionary.md, preprocessing/
research/        experiment config, split indices, per-record predictions, Colab export cells, checker
ansible/         inventory.ini, install_monitoring.yml, ansible.cfg
e2e/             run_e2e.py end-to-end suite (used locally, in CI and against EC2)
deploy/          ec2-setup.sh one-time server bootstrap
.github/workflows/  backend-ci, frontend-ci, ml-ci, integration-e2e
paper/           manuscript.tex, references.bib, figures/, DEVOPS_EVIDENCE.md
docs/screenshots/   evidence screenshots
compose.yaml     three services, wildfire-net bridge network, sqlite volume
.env.example     documented configuration (no secrets)
```
