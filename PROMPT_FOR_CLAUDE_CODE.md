# Prompt to paste into Claude Code (attach DevOps_Lab_SemesterVII_Project_Final.pdf)

Read `HANDOVER_CLAUDE_CODE.md` in this repo completely, then the attached assignment PDF `DevOps_Lab_SemesterVII_Project_Final.pdf`, which is the authority for the deliverables. The research is finished: do not redo it or change its numbers, and never invent results, test passes or deployment evidence. `ml-service/` is already built and tested. Deadline: 21 Dec 2026, 1:00 PM PKT.

Build the rest in the order in Section 3 of the handover: PHP backend (Composer, PHPUnit, PHPStan, SQLite) → Angular frontend → Dockerfiles + compose.yaml → three GitHub Actions workflows (backend-ci, frontend-ci, integration-e2e with a deploy gate) → AWS EC2 deployment → Ansible inventory and idempotent playbook → README.md.

While doing this, log every real output (docker compose ps, green workflow runs, EC2 specs, Security Group rules, Ansible first and second run recaps, screenshot names) in `paper/DEVOPS_EVIDENCE.md`, and create `paper/figures/architecture.pdf` from the real compose.yaml. The paper is done LAST: once the evidence log is complete, fill only the `[TO BE COMPLETED ...]` blocks in the "System Architecture, DevOps Pipeline & Reproducibility" section of `paper/manuscript.tex` from that log, then guide me with `paper/OVERLEAF_GUIDE.md` and `paper/PAPER_COMPLETION_CHECKLIST.md`.

Run and test each part before moving on. Explain what you did in simple language. When a step needs me (GitHub push, AWS console, Overleaf), give me the exact commands and wait for my output.
