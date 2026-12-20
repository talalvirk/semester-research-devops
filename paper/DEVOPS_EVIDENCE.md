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
| backend-ci.yml | #1, 2026-12-20 16:17 UTC (main, 9f660af) | success | PHPUnit step passed (24 tests locally), PHPStan level: 8 | composer validate, php -l, PHPStan, PHPUnit, artifact upload |
| frontend-ci.yml | #1, 2026-12-20 16:17 UTC (main, 9f660af) | success | Vitest step passed (16 tests locally), lint passed | npm ci, angular-eslint, tsc, Vitest, production build, artifact |
| ml-ci.yml (optional) | #1, 2026-12-20 16:17 UTC (main, 9f660af) | success | pytest | |
| integration-e2e.yml | #1, 2026-12-20 16:17 UTC (main, 9f660af) | job `e2e`: success; job `deploy`: failure | E2E: run_e2e.py step passed (23 checks locally) | deploy gated: yes (`needs: e2e`). Run #1 deploy failed at "Check deployment secrets" because EC2 secrets were not yet configured (expected). |
| integration-e2e.yml | #2, 2026-12-20 16:54 UTC (develop, d7e25ac, push) | success | e2e job passed | deploy job not run (only on push to main) |
| integration-e2e.yml | #3, 2026-12-20 16:54 UTC (feature/ansible, a4be84c, pull_request) | success | e2e job passed | deploy job not run (pull request) |
| integration-e2e.yml | **#4, 2026-12-20 16:55 UTC (main, 352c1c8 = merge of PR #2, push)** | **success** | job `e2e` success (16:55:09 to 16:56:24 UTC); job `deploy` success (16:56:31 to 16:56:44 UTC) | All deploy steps passed: Check deployment secrets, Configure SSH, Pull latest main and restart the stack on EC2, Verify public URL. Secrets used: EC2_HOST, EC2_USER, EC2_SSH_KEY. |

## B4. AWS EC2
- From the setup script output (2026-12-20): region **ap-south-1 (Mumbai)** (apt mirror `ap-south-1.ec2.archive.ubuntu.com`); Ubuntu release codename `resolute` (26.04); Docker Engine 5:29.10.2, docker-compose-plugin 5.8.1, buildx 0.39.1 from the official Docker apt repo; 4 GiB swap file added.
- First deployment with `docker compose up -d --build` on EC2: `[+] Building 56.1s (53/53) FINISHED`; ml-service Healthy 8.3s, backend Healthy 12.4s, frontend Started 12.5s.
- `docker compose ps` on EC2 right after start:
```
NAME                    IMAGE                        COMMAND                  SERVICE      CREATED          STATUS                                     PORTS
wildfire-backend-1      wildfire/backend:v1.0.0      "docker-php-entrypoi…"   backend      13 seconds ago   Up 5 seconds (healthy)                     127.0.0.1:8080->80/tcp
wildfire-frontend-1     wildfire/frontend:v1.0.0     "/docker-entrypoint.…"   frontend     13 seconds ago   Up Less than a second (health: starting)   0.0.0.0:80->80/tcp, [::]:80->80/tcp
wildfire-ml-service-1   wildfire/ml-service:v1.0.0   "uvicorn app.main:ap…"   ml-service   14 seconds ago   Up 12 seconds (healthy)                    8000/tcp
```
- Instance type / region / OS / vCPU / RAM:
- Security Group inbound rules:
- Public IP or URL: http://43.204.238.18 (Elastic IP not allocated; the public IPv4 changes if the instance is stopped)
- External checks from a client in Pakistan (2026-12-20 17:00 UTC, `curl -w "%{time_total}"`):
  - `GET /` HTTP 200 in 0.136 s, 0.132 s, 0.315 s
  - `GET /api/health` HTTP 200 in 0.173 s, 0.318 s, 0.311 s; body: `{"status":"ok","service":"backend-php","version":"v1.0.0","php":"8.3.38","checks":{"database":{"status":"ok"},"ml_service":{"status":"ok","model_version":"1.0.0"},"catalog":{"status":"ok","buildings":300}}}`
  - Ports 8080 (backend, loopback-bound) and 8000 (ML service, not published) are not reachable from the internet (connection failed).
  - Full E2E suite against the public URL: `python e2e/run_e2e.py --base-url http://43.204.238.18` gave `E2E summary: 22/22 checks passed` (the 23rd check, host port 8000 closed, only applies when run on the Docker host).
- Automated redeploy: integration-e2e run #4 deploy job (SSH from GitHub Actions) passed, see B3.
- Screenshots saved (file names):
- Optional measurements (`curl -w "%{time_total}"`, `docker stats`):

## B5. Ansible
- Local pre-test (2026-12-20, Windows Docker Desktop; control node = `docker:cli` container with ansible-core 2.22.1 + community.docker 5.4.1, Docker socket mounted). This is a rehearsal; the EC2 run below is the reported evidence.
```
RUN 1
wildfire-backend-1         : ok=5    changed=1    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0
wildfire-frontend-1        : ok=5    changed=1    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0
wildfire-ml-service-1      : ok=5    changed=1    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0
RUN 2
wildfire-backend-1         : ok=5    changed=0    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0
wildfire-frontend-1        : ok=5    changed=0    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0
wildfire-ml-service-1      : ok=5    changed=0    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0
```
  Verified versions in the Debian containers: curl 8.14.1, htop 3.4.1, net-tools 2.10.
- Control node: the EC2 instance itself (Docker host), Ubuntu 26.04 apt packages `ansible` 13.1.0 / `ansible-core` 2.20.1, collection `community.docker` 5.0.4 (2026-12-20).
- Inventory targets (`ansible/inventory.ini`, `ansible_connection=community.docker.docker`, `ansible_user=root`): `wildfire-frontend-1` (group frontend, apk), `wildfire-backend-1` (group backend, apt), `wildfire-ml-service-1` (group ml_service, apt); parent group `wildfire_containers`.
- Playbook tasks (`ansible/install_monitoring.yml`, `gather_facts: false`, raw module because nginx:alpine has no Python): detect package manager; assert it matches inventory; install missing packages with apt (check `dpkg-query` first) or apk (check `apk info -e` first) with `changed_when` on actual installation; verify tools run; print versions.
- First run recap (EC2, 2026-12-20):
```
PLAY RECAP *********************************************************************
wildfire-backend-1         : ok=5    changed=1    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0
wildfire-frontend-1        : ok=5    changed=1    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0
wildfire-ml-service-1      : ok=5    changed=1    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0
```
- Second run recap (EC2, immediately after; two further runs gave the same result):
```
PLAY RECAP *********************************************************************
wildfire-backend-1         : ok=5    changed=0    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0
wildfire-frontend-1        : ok=5    changed=0    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0
wildfire-ml-service-1      : ok=5    changed=0    unreachable=0    failed=0    skipped=1    rescued=0    ignored=0
```
- Verified tool versions on EC2: backend and ml-service: curl 8.14.1, htop 3.4.1, net-tools 2.10 (`/usr/bin/netstat`); frontend (Alpine): curl 8.17.0, htop 3.4.1, net-tools 2.10 (`/bin/netstat`).
- Note: packages are installed into the running containers (runtime configuration management); recreating a container from its image removes them, and re-running the playbook restores them.

## B6. Repository
- URL: https://github.com/talalvirk/semester-research-devops
- Default branch / branches: main (default), develop, feature/backend-php, feature/frontend-angular, feature/docker-compose, feature/ci-pipelines, feature/ec2-deploy; develop merged to main via pull request #1 (merge commit 9f660af)
