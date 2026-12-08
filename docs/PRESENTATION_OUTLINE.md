# VulnMart — Academic Project Presentation Outline

## Slide 1: Title
- **Title:** VulnMart — Modular E-Commerce Platform & Educational Security Testing Lab
- **Stack:** Python 3, Flask 3, SQLite, Werkzeug, Jinja2, Bootstrap 5, REST APIs, Pytest
- **Scope:** Full E-Commerce Storefront + 30 Isolated Vulnerability Demonstrations (`DS-001`–`DS-052`)

## Slide 2: Introduction
- Why realistic web applications matter in cybersecurity education.
- Overview of VulnMart: looks and operates like a modern retail storefront while providing isolated AppSec lab fixtures.

## Slide 3: Problem Statement
- Toy single-file vulnerable apps lack realistic blueprints, CSRF, database relationships, and REST APIs.
- Uncontrolled vulnerable apps risk executing host OS commands, `eval()` payloads, or external network requests during local testing.

## Slide 4: Project Objectives
- Build a clean, modular Flask + SQLite e-commerce application.
- Support complete shopping workflows (cart, checkout, simulated payments, reviews, uploads, admin).
- Implement 4 groups of controlled vulnerability demonstrations (Secrets, SAST, Post-Deploy/Cloud, API Logic & SCA) with side-by-side remediations.

## Slide 5: Existing vs. Proposed System
- **Existing Systems:** Flat scripts or unsafe live flaws mixed into primary routes.
- **VulnMart:** Hardened customer storefront (`@login_required`, parameterized SQL, CSRF, magic-byte upload checks, 5 HTTP security headers) + isolated admin-only/static demo fixtures.

## Slide 6: Technology Stack
- Backend: Python 3.14.3, Flask 3.1.3, Werkzeug 3.1.9
- Database: SQLite (`database/schema.sql`, 11 relational tables)
- Frontend: Jinja2 3.1.6, Bootstrap 5.3, Bootstrap Icons, custom CSS/JS
- Testing: `pytest 9.2.0`

## Slide 7: System Architecture
- Application factory (`create_app`) with 12 blueprints and 93 URL rules.
- Request lifecycle: `before_request` (session load + CSRF) -> Blueprint handler -> `after_request` (security headers).
- Separation between production `app/routes/` and isolated `*_fixtures/` + `sca_demo/`.

## Slide 8: Project Modules
- Storefront & Catalog (`main.py`), Customer Auth & Profile (`auth.py`, `user.py`)
- Cart, Checkout & Dummy Payments (`cart.py`, `orders.py`)
- Reviews & Secure Uploads (`reviews.py`, `uploads.py`)
- Admin Console & REST APIs (`admin.py`, `api.py`)
- Security Lab Blueprints (`sast_demos.py`, `post_deploy_demos.py`, `api_demos.py`)

## Slide 9: Vulnerability Categories (Phases 3–6)
- **Group 1 — Secrets & Hardcoded Keys (6):** AWS, OpenAI, Stripe, GitHub PAT, DB URI, Generic Password (`DS-001`–`DS-013`)
- **Group 2 — SAST Static Code Flaws (6):** SQLi, OS Command Injection, Code Injection, DOM/React XSS, Path Traversal, Unrestricted Upload (`DS-015`–`DS-034`)
- **Group 3 — Post-Deploy & Cloud (6):** Security Misconfig, Missing Headers, CORS, IDOR, SSRF, Cloud Storage (`DS-035`–`DS-040`)
- **Group 4 — API Logic & SCA (12):** BOLA, BFLA, Broken Auth, Resource Consumption, Inventory, Mass Assignment (`DS-041`–`DS-046`) + 6 SCA manifests (`DS-047`–`DS-052`)

## Slide 10: Demonstration Workflow
- Static scans (Semgrep, Bandit, SCA scanners) on fixture modules and `sca_demo/`.
- Dynamic browser/API testing via `/admin/cloud-lab`, `/admin/sast-lab/*`, and `/admin/api-lab/*` comparing vulnerable vs. secure endpoints.

## Slide 11: Security Testing & Isolation Controls
- Hard `_SIMULATE_ONLY = True` guards on command/code injection sinks.
- `Path.is_relative_to()` sandbox boundaries on path traversal, uploads, and simulated buckets.
- Zero external network libraries in SSRF/secret fixtures; zero vulnerable packages installed in `.venv`.

## Slide 12: Results
- **35/35** automated `pytest` tests passing across Phases 1–7.
- **54** Python files, **12** blueprints, **93** URL rules verified with 0 conflicts or syntax issues.
- Measured local startup + first response `1178.6 ms`; homepage `13.4 ms`; REST catalog API `7.5 ms`.

## Slide 13: Limitations
- Local-only deployment (`127.0.0.1:5000`).
- External CDNs used for Bootstrap/Icons/Fonts in browser rendering.
- Hash-lock demo (`sca_demo/requirements-hashed.txt`) uses illustrative placeholders.

## Slide 14: Future Enhancements
- Dockerized local lab setup, CI pipeline with Semgrep/Bandit/pip-audit, and expanded UI lab dashboards for SAST and API groups.

## Slide 15: Conclusion
- Complete, modular, well-documented educational e-commerce & AppSec testing platform ready for authorized academic evaluation and security demonstrations.
