# DevOps evidence log (fill while building; real outputs only)

Paste the actual command output, run links and values here as each stage is completed. This file is the only source for the manuscript section "System Architecture, DevOps Pipeline & Reproducibility". If something wasn't observed, leave it empty. Don't estimate.

## B1. Architecture
- Diagram file: `paper/figures/architecture.pdf` — [ ]
- Request path: browser → nginx (frontend container, port 80) → `/api/*` reverse-proxied to PHP backend (`backend:80`) → PHP calls internal FastAPI ML service (`http://ml-service:8000`, header `X-Internal-Token`) → SQLite (named volume) stores users, hashed tokens and predictions.
- Final API endpoints (PHP backend, all under `/api`; implemented in `backend-php/src/App.php`):
  - `GET /health`: checks DB + ML service, 200 or 503
  - `GET /model-info`: proxied from ML service
  - `GET /feature-schema`: the 27 raw inputs (label, unit, group, min, max, median default)
  - `POST /auth/register`, `POST /auth/login`, `GET /auth/me`: bearer token, stored as SHA-256 hash
  - `GET /buildings` (pagination `page`, `per_page`; filters `search`, `cbfr_min`, `cbfr_max`, `flat`), `GET /buildings/{id}`: 300 held-out test buildings; true label hidden
  - `POST /predictions` (`{building_id}` or `{inputs}`, auth), `GET /predictions`, `GET /predictions/{id}`
  - `POST /predictions/{id}/verify`: catalog buildings are compared with the recorded label automatically; manual inputs take `{observed_damage: 0|1}`
  - `GET /stats`: verification accuracy and confusion counts (per user and global)
- ML service endpoints (internal only): `GET /health`, `GET /model-info`, `POST /predict`.

## B2. Containerisation
- Base images (frontend / backend / ml-service):
  - frontend: `node:24-alpine` (build stage) → `nginx:1.29-alpine` (runtime)
  - backend: `composer:2` (vendor stage) → `php:8.3-apache` (runtime, PHP 8.3.38)
  - ml-service: `python:3.13-slim`, runs as non-root user `mlsvc`
- `.dockerignore`: all three exclude secrets (`.env`); backend excludes `vendor/`, `tests/`, `*.sqlite`; frontend excludes `node_modules/`, `dist/`, `.angular/`; ml-service excludes `venv/`, `__pycache__/`, `tests/`, `training/`.
- Image tags (observed with `docker images`, 2026-12-20):
```
REPOSITORY              TAG       IMAGE ID       SIZE
wildfire/frontend       latest    692a38907772   93.2MB
wildfire/frontend       v1.0.0    692a38907772   93.2MB
wildfire/backend        latest    3bffc71d0958   713MB
wildfire/backend        v1.0.0    3bffc71d0958   713MB
wildfire/ml-service     latest    eef9f5044629   800MB
wildfire/ml-service     v1.0.0    eef9f5044629   800MB
```
- Network name / volume name: `wildfire-net` (driver bridge) / `wildfire-sqlite-data` (driver local, mounted at `/var/www/data` in backend)
- Ports: frontend `0.0.0.0:80→80`; backend `127.0.0.1:8080→80` (loopback only); ml-service no host port (`8000/tcp` internal only, confirmed by E2E check "port 8000 closed").
- Healthchecks on all three services; `depends_on: condition: service_healthy` (ml-service → backend → frontend).
- Local environment: Windows 11, Docker Engine 29.6.2, Docker Compose v5.3.1.
- `docker compose ps` output (2026-12-20 15:30 PKT, local machine, after `docker compose up -d --build`):
```
NAME                    IMAGE                        COMMAND                  SERVICE      CREATED          STATUS                    PORTS
wildfire-backend-1      wildfire/backend:v1.0.0      "docker-php-entrypoi…"   backend      55 seconds ago   Up 45 seconds (healthy)   127.0.0.1:8080->80/tcp
wildfire-frontend-1     wildfire/frontend:v1.0.0     "/docker-entrypoint.…"   frontend     55 seconds ago   Up 40 seconds (healthy)   0.0.0.0:80->80/tcp, [::]:80->80/tcp
wildfire-ml-service-1   wildfire/ml-service:v1.0.0   "uvicorn app.main:ap…"   ml-service   55 seconds ago   Up 54 seconds (healthy)   8000/tcp
```
- Local test results before CI (2026-12-20):
  - Backend: `php -l` 26 files with no syntax errors; PHPStan level 8 `[OK] No errors`; PHPUnit `OK (24 tests, 370 assertions)` (PHP 8.3.38, PHPUnit 11.5.58)
  - Frontend: `ng lint` "All files pass linting."; Vitest 5 test files, 16 tests passed; `ng build` production initial bundle 306.30 kB raw / 83.13 kB estimated transfer
  - E2E (`python e2e/run_e2e.py --check-ml-private` against the local Compose stack): `E2E summary: 23/23 checks passed`

## B3. Continuous integration
| Workflow | Run # / date | Status | Tests (count) | Notes |
|---|---|---|---|---|
| backend-ci.yml | | | PHPUnit: , PHPStan level: | |
| frontend-ci.yml | | | unit: , lint: | |
| integration-e2e.yml | | | E2E checks: | deploy gated: yes/no |

## B4. AWS EC2
- Instance type / region / OS / vCPU / RAM:
- Security Group inbound rules:
- Public IP or URL:
- Screenshots saved (file names):
- Optional measurements (`curl -w "%{time_total}"`, `docker stats`):

## B5. Ansible
- Control node:
- Inventory targets:
- First run recap (ok/changed/failed):
- Second run recap (ok/changed/failed):

## B6. Repository
- URL:
- Default branch / branches:
