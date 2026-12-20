#!/usr/bin/env python3
"""End-to-end checks against the running Docker Compose stack.

Every request goes through the public entry point (nginx frontend), which proxies
/api to the PHP backend, which calls the internal ML service. Standard library only.

Usage:  python e2e/run_e2e.py [--base-url http://localhost] [--wait 180]
Exit code is non-zero if any check fails (this gates deployment in CI).
"""
from __future__ import annotations

import argparse
import json
import socket
import sys
import time
import urllib.error
import urllib.request
import uuid

RESULTS: list[tuple[str, bool, str]] = []


def http(method: str, url: str, body: dict | None = None, token: str | None = None,
         headers: dict | None = None) -> tuple[int, dict | str, dict]:
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Accept", "application/json")
    if body is not None:
        req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            status, raw, hdrs = resp.status, resp.read().decode(), dict(resp.headers)
    except urllib.error.HTTPError as e:
        status, raw, hdrs = e.code, e.read().decode(), dict(e.headers)
    try:
        parsed: dict | str = json.loads(raw) if raw else {}
    except json.JSONDecodeError:
        parsed = raw
    return status, parsed, hdrs


def check(name: str, condition: bool, info: str = "") -> bool:
    RESULTS.append((name, bool(condition), info))
    print(f"[{'PASS' if condition else 'FAIL'}] {name}" + (f"  ({info})" if info and not condition else ""))
    return bool(condition)


def wait_for_health(base: str, timeout: int) -> None:
    deadline = time.time() + timeout
    last = ""
    while time.time() < deadline:
        try:
            status, body, _ = http("GET", f"{base}/api/health")
            if status == 200 and isinstance(body, dict) and body.get("status") == "ok":
                return
            last = f"HTTP {status}: {body}"
        except Exception as exc:  # connection refused while containers start
            last = str(exc)
        time.sleep(3)
    raise SystemExit(f"Stack did not become healthy within {timeout}s: {last}")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", default="http://localhost")
    ap.add_argument("--wait", type=int, default=180)
    ap.add_argument("--check-ml-private", action="store_true",
                    help="also assert the ML service port 8000 is not reachable from the host")
    args = ap.parse_args()
    base = args.base_url.rstrip("/")

    wait_for_health(base, args.wait)

    # 1. Frontend and SPA routing through nginx
    s, body, h = http("GET", f"{base}/")
    check("frontend serves Angular index.html", s == 200 and "<app-root" in str(body), f"HTTP {s}")
    s, body, _ = http("GET", f"{base}/buildings/31")
    check("SPA deep link falls back to index.html", s == 200 and "<app-root" in str(body), f"HTTP {s}")

    # 2. Health and model info (backend -> ML service)
    s, health, _ = http("GET", f"{base}/api/health")
    check("GET /api/health is ok (database + ML service)",
          s == 200 and health["checks"]["database"]["status"] == "ok"
          and health["checks"]["ml_service"]["status"] == "ok", str(health))
    s, info, _ = http("GET", f"{base}/api/model-info")
    check("GET /api/model-info proxied from ML service",
          s == 200 and info.get("model_version") == "1.0.0" and len(info.get("features", [])) == 27, f"HTTP {s}")

    # 3. Registration and login
    email = f"e2e-{uuid.uuid4().hex[:10]}@example.com"
    password = "e2e-password-123"
    s, reg, _ = http("POST", f"{base}/api/auth/register", {"email": email, "password": password, "name": "E2E"})
    check("register a new user (201)", s == 201 and len(reg.get("token", "")) == 64, f"HTTP {s} {reg}")
    s, _, _ = http("POST", f"{base}/api/auth/register", {"email": email, "password": password})
    check("duplicate registration rejected (409)", s == 409, f"HTTP {s}")
    s, _, _ = http("POST", f"{base}/api/auth/login", {"email": email, "password": "wrong-password"})
    check("login with wrong password rejected (401)", s == 401, f"HTTP {s}")
    s, login, _ = http("POST", f"{base}/api/auth/login", {"email": email, "password": password})
    token = login.get("token") if isinstance(login, dict) else None
    check("login returns bearer token", s == 200 and bool(token), f"HTTP {s}")
    s, me, _ = http("GET", f"{base}/api/auth/me", token=token)
    check("GET /api/auth/me returns the user", s == 200 and me["user"]["email"] == email, f"HTTP {s}")
    s, _, _ = http("POST", f"{base}/api/predictions", {"building_id": "31"})
    check("prediction without token rejected (401)", s == 401, f"HTTP {s}")

    # 4. Catalog listing and detail
    s, page, _ = http("GET", f"{base}/api/buildings?per_page=5&page=1")
    check("list buildings (300 total, paginated)",
          s == 200 and page["total"] == 300 and len(page["items"]) == 5, f"HTTP {s}")
    building_id = page["items"][0]["id"]
    s, b, _ = http("GET", f"{base}/api/buildings/{building_id}")
    check("building detail has 27 features and no label",
          s == 200 and len(b["features"]) == 27 and "observed_damage" not in b, f"HTTP {s}")
    s, flat, _ = http("GET", f"{base}/api/buildings?flat=1&per_page=100")
    check("catalog filter (flat terrain) works",
          s == 200 and flat["total"] > 0 and all(x["features"]["Aspect"] == -1 for x in flat["items"]), f"HTTP {s}")

    # 5. Research inference: catalog building and manual inputs
    s, pred, _ = http("POST", f"{base}/api/predictions", {"building_id": building_id}, token)
    ok = (s == 201 and 0.0 <= pred["probability_damage"] <= 1.0 and pred["predicted_class"] in (0, 1)
          and set(pred["engineered_features"]) == {"Wind_U", "Wind_V", "Wind_Slope_Alignment"}
          and len(pred["top_contributions"]) == 8 and "not emergency guidance" in pred["disclaimer"])
    check("predict catalog building via ML service", ok, f"HTTP {s} {pred if s != 201 else ''}")
    s, schema, _ = http("GET", f"{base}/api/feature-schema")
    defaults = {f["name"]: f["default"] for f in schema["features"]}
    s, manual, _ = http("POST", f"{base}/api/predictions", {"inputs": defaults}, token)
    check("predict from manual inputs (schema medians)", s == 201 and manual["source"] == "manual", f"HTTP {s}")
    bad = dict(defaults, WD=999)
    s, err, _ = http("POST", f"{base}/api/predictions", {"inputs": bad}, token)
    check("out-of-range input rejected (422)", s == 422 and "WD" in err.get("details", {}), f"HTTP {s}")

    # 6. History and verification
    s, hist, _ = http("GET", f"{base}/api/predictions", token=token)
    check("prediction history lists both predictions", s == 200 and hist["total"] == 2, f"HTTP {s}")
    s, one, _ = http("GET", f"{base}/api/predictions/{pred['id']}", token=token)
    check("prediction detail retrievable", s == 200 and one["id"] == pred["id"], f"HTTP {s}")
    s, ver, _ = http("POST", f"{base}/api/predictions/{pred['id']}/verify", {}, token)
    check("verify catalog prediction against recorded outcome",
          s == 200 and ver["verification"]["verified"] and ver["verification"]["observed_damage"] in (0, 1)
          and ver["verification"]["is_correct"] == (ver["verification"]["observed_damage"] == pred["predicted_class"]),
          f"HTTP {s}")
    s, ver2, _ = http("POST", f"{base}/api/predictions/{manual['id']}/verify", {"observed_damage": 1}, token)
    check("verify manual prediction with observed label",
          s == 200 and ver2["verification"]["observed_damage"] == 1, f"HTTP {s}")
    s, stats, _ = http("GET", f"{base}/api/stats", token=token)
    check("stats report verified predictions and accuracy",
          s == 200 and stats["user"]["verified"] == 2 and stats["user"]["accuracy"] is not None, f"HTTP {s}")

    # 7. CORS and network isolation
    s, _, h = http("OPTIONS", f"{base}/api/predictions", headers={
        "Origin": "http://localhost", "Access-Control-Request-Method": "POST"})
    allow = {k.lower(): v for k, v in h.items()}.get("access-control-allow-origin")
    check("CORS preflight allowed for configured origin", s == 204 and allow == "http://localhost", f"HTTP {s} {allow}")
    if args.check_ml_private:
        try:
            with socket.create_connection(("127.0.0.1", 8000), timeout=2):
                reachable = True
        except OSError:
            reachable = False
        check("ML service is not published on the host (port 8000 closed)", not reachable)

    passed = sum(1 for _, ok, _ in RESULTS if ok)
    print(f"\nE2E summary: {passed}/{len(RESULTS)} checks passed")
    return 0 if passed == len(RESULTS) else 1


if __name__ == "__main__":
    sys.exit(main())
