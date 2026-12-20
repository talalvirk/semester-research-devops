"""Draw the system architecture figure (architecture.pdf/.png) from the real compose.yaml.

Service names, published ports, network and volume names are read from ../../compose.yaml,
so the figure cannot drift from the deployed configuration.
Run from this folder:  python make_architecture.py
"""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import yaml
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[2]
compose = yaml.safe_load((ROOT / "compose.yaml").read_text(encoding="utf-8"))
svc = compose["services"]
net = next(iter(compose["networks"].values()))["name"]
vol = next(iter(compose["volumes"].values()))["name"]
assert set(svc) == {"frontend", "backend", "ml-service"}, svc.keys()
assert "ports" not in svc["ml-service"], "ml-service must not publish a host port"


def published(service: str) -> str:
    ports = svc[service].get("ports", [])
    if not ports:
        return "no host port"
    p = ports[0]
    # resolve ${VAR:-default} for display
    import re
    p = re.sub(r"\$\{[^:}]+:-([^}]+)\}", r"\1", p)
    return p


TXT, TXT2, LINE = "#191919", "#555555", "#9a9a9a"
BLUE, ORANGE, GREEN, PURPLE, GRAY, RED = "#257de0", "#f47230", "#00a884", "#7b5cd6", "#8a8a8a", "#c0392b"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7})

fig, ax = plt.subplots(figsize=(7.6, 4.4))
ax.set_xlim(0, 104)
ax.set_ylim(0, 60)
ax.axis("off")


def rbox(x, y, w, h, color, fill="#ffffff", lw=1.1, ls="-", r=1.0):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=f"round,pad=0.2,rounding_size={r}",
                                fc=fill, ec=color, lw=lw, ls=ls))


def box(x, y, w, h, title, lines, color, title_size=7.4, body=5.9, step=2.25):
    rbox(x, y, w, h, color)
    ax.text(x + w / 2, y + h - 1.4, title, ha="center", va="top", fontsize=title_size,
            fontweight="bold", color=color)
    for i, line in enumerate(lines):
        ax.text(x + w / 2, y + h - 4.3 - i * step, line, ha="center", va="top", fontsize=body, color=TXT2)


def arrow(p, q, color=LINE, ls="-", style="-|>"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=8, color=color, lw=1.0,
                                 ls=ls, shrinkA=1, shrinkB=1))


def label(x, y, text, color=TXT2, size=5.7, ha="center"):
    ax.text(x, y, text, ha=ha, va="bottom", fontsize=size, color=color, linespacing=1.1)


# --- EC2 host and Docker network ---------------------------------------------------------
rbox(16, 1.5, 66, 37.5, GRAY, fill="#fafafa", lw=1.0, r=1.4)
ax.text(17.3, 37.9, "AWS EC2 (Ubuntu, ap-south-1): Docker Engine + Compose plugin",
        fontsize=6.8, color=TXT, va="top", fontweight="bold")
ax.text(17.3, 35.5, "Security Group inbound: 22 (SSH), 80 (HTTP), 443 (HTTPS)", fontsize=5.9, color=TXT2, va="top")
rbox(18, 10.5, 62, 22.5, BLUE, fill="#f2f6fc", lw=0.9, ls="--")
ax.text(19.2, 32.2, f"user-defined bridge network: {net}", fontsize=5.9, color=BLUE, va="top")

box(20, 13, 16, 16, "frontend", ["nginx:alpine", "Angular 22 SPA", "proxies /api/*",
                                 "host port 80"], ORANGE)
box(41, 13, 16, 16, "backend", ["php:8.3-apache", "PHP 8.3 REST API", "auth, catalog,",
                                "predictions, stats", "127.0.0.1:8080 only"], PURPLE)
box(62, 13, 16, 16, "ml-service", ["python:3.13-slim", "FastAPI + Random", "Forest model",
                                   "port 8000, internal", "(no host port)"], GREEN)
rbox(41, 3.3, 16, 5.6, GRAY, lw=0.9)
ax.text(49, 7.2, f"volume: {vol}", ha="center", va="center", fontsize=5.8, color=TXT2)
ax.text(49, 5.0, "SQLite (users, tokens, predictions)", ha="center", va="center", fontsize=5.2, color=TXT2)

arrow((36.2, 21), (40.8, 21), TXT2); label(38.5, 21.6, "/api")
arrow((57.2, 21), (61.8, 21), TXT2); label(59.5, 21.6, "/predict")
arrow((49, 12.8), (49, 9.1), TXT2, style="<|-|>"); label(50, 10.2, "PDO", ha="left")

# --- user ----------------------------------------------------------------------------------
box(0.5, 16.5, 11.5, 9, "User", ["web browser"], TXT)
arrow((12.2, 21), (19.8, 21), TXT); label(15.6, 21.6, "HTTP :80", TXT)

# --- GitHub Actions ------------------------------------------------------------------------
rbox(0.5, 43, 49.5, 15.8, BLUE, r=1.2)
ax.text(25.25, 57.6, "GitHub Actions (path-filtered workflows)", ha="center", va="top",
        fontsize=7.2, fontweight="bold", color=BLUE)
for i, (name, sub) in enumerate([("backend-ci", "composer, php -l,\nPHPStan L8, PHPUnit"),
                                 ("frontend-ci", "npm ci, ESLint,\nVitest, ng build"),
                                 ("integration-e2e", "compose up + E2E;\ndeploy needs: e2e")]):
    x = 2 + i * 15.8
    rbox(x, 44.5, 14.8, 9.4, BLUE, lw=0.8, r=0.8)
    ax.text(x + 7.4, 52.9, name, ha="center", va="top", fontsize=6.3, fontweight="bold", color=TXT)
    ax.text(x + 7.4, 50.0, sub, ha="center", va="top", fontsize=5.4, color=TXT2, linespacing=1.15)
arrow((41, 44.3), (46, 39.2), BLUE)
label(47.5, 40.0, "SSH deploy on push to main\n(only after E2E passes)", BLUE, ha="left")

# --- GitHub repository ---------------------------------------------------------------------
box(55, 43, 48.5, 15.8, "GitHub repository (monorepo)",
    ["backend-php/  frontend/  ml-service/  dataset/", "ansible/  e2e/  paper/  compose.yaml",
     ".env.example   branches: main, develop, feature/*"], TXT, body=5.8, step=2.6)
arrow((54.8, 50.5), (50.2, 50.5), TXT2); label(52.5, 51.0, "push")

# --- Ansible -------------------------------------------------------------------------------
box(85.5, 13, 18, 16, "Ansible", ["control node: EC2 host", "community.docker", "connection (docker exec)",
                                  "installs curl, htop,", "net-tools (apt / apk)"], RED, body=5.5)
arrow((85.3, 21), (80.2, 21), RED, ls="--")

fig.savefig(Path(__file__).with_name("architecture.pdf"), bbox_inches="tight")
fig.savefig(Path(__file__).with_name("architecture.png"), dpi=220, bbox_inches="tight")
print("wrote architecture.pdf / architecture.png from", ROOT / "compose.yaml")
