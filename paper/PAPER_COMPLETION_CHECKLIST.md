# Paper completion checklist

The research content of `manuscript.tex` is **final**: abstract, introduction, results, discussion, methods, figures 1–6, tables 1–2, Table S1 and references. Don't change any numbers.

The paper is written **last**, after the DevOps project is finished and deployed. This list is everything still missing. During the DevOps work, Claude Code records the evidence for items B1–B6 in `paper/DEVOPS_EVIDENCE.md`. At the end, that evidence is turned into LaTeX.

## A. Personal details (you)
| # | Placeholder in manuscript.tex | What to put |
|---|---|---|
| A1 | `[Author Name]` (3 places: author block, Author contributions, Supplementary title) | Your full name |
| A2 | `[Department, Institution, City, Country]` | Your department and university |
| A3 | `[email]` | Your email |
| A4 | `[None / funding source.]` | Usually "None" for a course project |
| A5 | `[REPOSITORY URL]` (2 places) | Your public GitHub repository URL |

## B. DevOps evidence (gathered while building; real outputs only)
| # | Manuscript subsection | Evidence needed | Where it comes from |
|---|---|---|---|
| B1 | Application architecture | Architecture diagram (frontend → PHP API → ML service, Docker network) saved as `figures/architecture.pdf`; final list of API endpoints | Claude Code creates the diagram from the real `compose.yaml` |
| B2 | Containerisation | The 3 Dockerfiles (base images), `.dockerignore` contents, image tags (v1.0.0, latest), `compose.yaml` services, network and volume, plus real `docker compose ps` output | Local run of `docker compose up -d --build` |
| B3 | Continuous integration | For `backend-ci.yml`, `frontend-ci.yml` and `integration-e2e.yml`: the steps, a green run (run number/date), test counts (PHPUnit, frontend unit tests, E2E checks), PHPStan level | GitHub → Actions tab, plus screenshots |
| B4 | Cloud deployment | EC2 instance type, region, OS, vCPU/RAM, Security Group inbound rules, public IP/URL, browser screenshots of UI, API and prediction; optionally measured response time (e.g. `curl -w "%{time_total}"`) and `docker stats` memory | AWS console and the EC2 terminal |
| B5 | Configuration management | `inventory.ini` targets, `install_monitoring.yml` tasks, output of the **first** run (changed > 0) and **second** run (changed = 0) | `ansible-playbook` on the control node |
| B6 | Reproducibility | Final repo URL and folder layout | GitHub |

## C. Finalising (you, in Overleaf, at the end)
1. Create the project from the official AAAS "Science-family journals" template (it provides `scicite.sty` and `sciencemag.bst`).
2. Upload `manuscript.tex`, `references.bib` and `figures/` (including `architecture.pdf`), and set `manuscript.tex` as the main document.
3. Replace A1–A5, and replace every `[TO BE COMPLETED ...]` block with the LaTeX text Claude Code drafts from `DEVOPS_EVIDENCE.md`.
4. Add the architecture figure (see the snippet in `OVERLEAF_GUIDE.md`) and cite it as "Fig.~7".
5. Recompile twice. Search the document for `[` to make sure no placeholder is left.
6. Download the PDF as `Journal_Manuscript.pdf` and the source zip, put both in `paper/`, and commit.
