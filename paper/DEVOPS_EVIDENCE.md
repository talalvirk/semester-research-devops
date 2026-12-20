# DevOps evidence log (fill while building; real outputs only)

Paste the actual command output, run links and values here as each stage is completed. This file is the only source for the manuscript section "System Architecture, DevOps Pipeline & Reproducibility". If something wasn't observed, leave it empty. Don't estimate.

## B1. Architecture
- Diagram file: `paper/figures/architecture.pdf` — [ ]
- Final API endpoints:

## B2. Containerisation
- Base images (frontend / backend / ml-service):
- Image tags:
- Network name / volume name:
- `docker compose ps` output (date):
```
```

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
