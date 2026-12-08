# 1. VulnMart — Educational E-Commerce Security Lab

> **Project Completion Status:**
> - **Phase 1: Website Foundation** — Completed
> - **Phase 2: E-Commerce Functionality** — Completed
> - **Phase 3: Group 1 — Secrets & Hardcoded Keys** — Completed ([docs/PHASE_3_VULNERABILITIES.md](docs/PHASE_3_VULNERABILITIES.md))
> - **Phase 4: Group 2 — SAST Static Code Flaws** — Completed ([docs/PHASE_4_VULNERABILITIES.md](docs/PHASE_4_VULNERABILITIES.md))
> - **Phase 5: Group 3 — Live Post-Deploy & Cloud Flaws — Completed** ([docs/PHASE_5_VULNERABILITIES.md](docs/PHASE_5_VULNERABILITIES.md))
> - **Phase 6: Group 4 — API Logic & SCA Package Flaws — Completed** ([docs/PHASE_6_API_VULNERABILITIES.md](docs/PHASE_6_API_VULNERABILITIES.md), [docs/PHASE_6_SCA_VULNERABILITIES.md](docs/PHASE_6_SCA_VULNERABILITIES.md))
> - **Phase 7: Integration & Quality Testing — Completed** ([docs/PHASE_7_TEST_REPORT.md](docs/PHASE_7_TEST_REPORT.md))
> - **Phase 8: Documentation & Final Handover — Completed** ([docs/PHASE_8_HANDOVER_REPORT.md](docs/PHASE_8_HANDOVER_REPORT.md))

---

## 2. Project Overview

**VulnMart** is a modular Python 3 and Flask 3 e-commerce web application built for authorized cybersecurity education, security scanner evaluation, and AppSec training. It pairs a realistic commercial-style online shopping storefront with **30 controlled, non-destructive vulnerability demonstrations** (`DS-001` through `DS-052`) organized into isolated demonstration modules and static manifests.

---

## 3. Problem Statement

Security learners and AppSec practitioners often lack realistic multi-module web applications that mirror production Flask architectures while keeping intentional vulnerabilities strictly sandboxed. Uncontrolled vulnerable labs risk executing arbitrary commands, arbitrary `eval()` payloads, or external network requests during local classroom testing.

---

## 4. Project Objectives

- Provide a modern, responsive e-commerce storefront with authentic retail workflows.
- Maintain standard security controls across normal customer routes (parameterized SQL, salted password hashing, CSRF protection, magic-byte file validation, HTTP security headers, and object ownership checks).
- Deliver 30 isolated vulnerability demonstrations across Secrets, SAST, Post-Deploy/Cloud, API Logic, and SCA categories alongside documented remediations.
- Verify application stability and security isolation through an automated `pytest` suite and full handover documentation.

---

## 5. Key Features

- **Storefront & Catalog:** Responsive Bootstrap 5 homepage, category showcase, product search, filtering, sorting, pagination, and product detail views with local SVG product artwork.
- **Customer Accounts:** Registration, login/logout, profile editing, password change, order history, and account dashboard.
- **Shopping Cart & Simulated Checkout:** Persistent SQLite cart, automatic free-shipping threshold (`$75.00`), Cash on Delivery (`COD`) and simulated online payments (`DUMMY_ONLINE`), order status tracking, and eligible order cancellation.
- **Reviews & Secure Uploads:** Customer 1–5 star reviews with rating recalculation, plus validated profile picture and document uploads with owner/admin download access control.
- **Admin Console:** Store KPIs, dummy revenue tracking, catalog/stock CRUD, category management, order status updates, user activation controls, review moderation, and the **Cloud Lab** console (`/admin/cloud-lab`).
- **REST APIs:** Public catalog/category endpoints and authenticated customer/admin JSON endpoints (`/api/*`).
- **Isolated Security Labs:** Admin-gated demonstration routes (`/admin/sast-lab/*`, `/admin/cloud-lab/*`, `/admin/api-lab/*`), static secret fixtures, and static SCA manifests (`sca_demo/`).

---

## 6. Technology Stack

- **Backend:** Python 3, Flask 3, Werkzeug
- **Database:** SQLite (`sqlite3` with foreign keys and safe migrations)
- **Frontend:** HTML5, CSS3, JavaScript (ES6), Jinja2 Templates, Bootstrap 5.3, Bootstrap Icons
- **APIs & Testing:** JSON REST APIs, `pytest`

---

## 7. System Architecture

VulnMart uses the Flask application factory (`create_app()` in `app/__init__.py`) registering **12 modular blueprints** (`93` URL rules):
- **Global Request Lifecycle:** `before_request` loads authenticated user/admin sessions and validates CSRF tokens on state-changing requests (`POST`, `PUT`, `PATCH`, `DELETE`); `after_request` attaches 5 hardened HTTP security headers on all normal routes (omitting them solely on `/admin/cloud-lab/missing-headers` for `DS-036`).
- **Isolation Boundary:** Production storefront routes (`main`, `auth`, `user`, `cart`, `orders`, `reviews`, `uploads`, `admin`, `api`) never share state with isolated demo fixtures (`sast_demos`, `post_deploy_demos`, `api_demos`, `integrations`, `fixtures`, `sca_demo`).

---

## 8. Project Directory Structure

```text
vuln website/
├── app/
│   ├── __init__.py                  # App factory, security headers, CSRF hook, error handlers
│   ├── auth.py                      # Hashing, CSRF, web & API authorization guards
│   ├── config.py                    # Configuration, DB path, upload rules, shipping threshold
│   ├── db.py                        # SQLite connections, migrations, seeding, cart/rating helpers
│   ├── payment_config.py            # Simulated payment config + DS-004 fixture
│   ├── fixtures/                    # Phase 3 secret fixtures (DS-007, DS-013)
│   ├── integrations/                # Phase 3 offline integration configs (DS-001, DS-002, DS-005)
│   ├── sast_fixtures/               # Phase 4 SAST fixtures (DS-015, DS-017, DS-018, DS-021, DS-022, DS-034)
│   ├── post_deploy_fixtures/        # Phase 5 post-deploy & cloud fixtures (DS-035..DS-040)
│   ├── api_fixtures/                # Phase 6 API logic fixtures (DS-041..DS-046)
│   └── routes/                      # 12 Flask blueprints (storefront, API, admin, lab demos)
├── database/
│   └── schema.sql                   # 11-table SQLite schema + indexes
├── docs/
│   ├── MASTER_VULNERABILITY_CATALOG.md
│   ├── INSTALLATION_GUIDE.md
│   ├── USER_GUIDE.md
│   ├── SECURITY_TESTING_GUIDE.md
│   ├── FINAL_PROJECT_REPORT.md
│   ├── PRESENTATION_OUTLINE.md
│   ├── PHASE_3_VULNERABILITIES.md
│   ├── PHASE_4_VULNERABILITIES.md
│   ├── PHASE_5_VULNERABILITIES.md
│   ├── PHASE_6_API_VULNERABILITIES.md
│   ├── PHASE_6_SCA_VULNERABILITIES.md
│   ├── PHASE_7_TEST_REPORT.md
│   ├── PHASE_8_HANDOVER_REPORT.md
│   └── evidence/                    # Screenshot & report collection directories + checklist
├── sca_demo/                        # Isolated Phase 6 SCA manifests (DS-047..DS-052; never installed)
├── static/
│   ├── css/style.css
│   ├── js/main.js
│   ├── js/fixtures/review_xss_fixture.js
│   └── images/products/
├── templates/                       # Reusable Jinja2 + Bootstrap 5 templates
├── tests/                           # 35-test pytest suite (Phases 1–7)
├── .env.example                     # Safe local environment variable template
├── .gitignore
├── init_db.py                       # Idempotent DB creation & synthetic seeding
├── requirements.txt                 # Active application & test dependencies
├── run.py                           # Local Flask execution entry point
└── README.md
```

---

## 9. Vulnerability Categories

| Phase | Group | DeployShield IDs |
|---|---|---|
| Phase 3 | Group 1 — Secrets & Hardcoded Keys | `DS-001`, `DS-002`, `DS-004`, `DS-005`, `DS-007`, `DS-013` |
| Phase 4 | Group 2 — SAST Static Code Flaws | `DS-015`, `DS-017`, `DS-018`, `DS-021`, `DS-022`, `DS-034` |
| Phase 5 | Group 3 — Live Post-Deploy & Cloud Flaws | `DS-035`, `DS-036`, `DS-037`, `DS-038`, `DS-039`, `DS-040` |
| Phase 6 | Group 4 — API Logic & SCA Package Flaws | `DS-041`–`DS-046` (API Logic), `DS-047`–`DS-052` (SCA) |

See [docs/MASTER_VULNERABILITY_CATALOG.md](docs/MASTER_VULNERABILITY_CATALOG.md) for full technical details.

---

## 10. Installation Instructions

See [docs/INSTALLATION_GUIDE.md](docs/INSTALLATION_GUIDE.md) for complete setup and troubleshooting steps:

```powershell
cd "c:\Users\Ganesh\OneDrive\Desktop\vuln website"
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python init_db.py
```

---

## 11. Configuration Instructions

Application defaults are defined in `app/config.py`. Optional local overrides can be configured using environment variables (see `.env.example`): `VULNMART_HOST`, `VULNMART_PORT`, `VULNMART_DEBUG`, `VULNMART_SECRET_KEY`, `VULNMART_DATABASE_PATH`, `VULNMART_UPLOAD_FOLDER`.

---

## 12. How to Run the Application

```powershell
python run.py
```

---

## 13. How to Access the Local Application

- **Storefront Home:** `http://127.0.0.1:5000/`
- **Products Catalog:** `http://127.0.0.1:5000/products`
- **Customer Login:** `http://127.0.0.1:5000/login` (`alex.rivera` / `UserDemo#2026` or `maya.chen` / `UserDemo#2026`)
- **Admin Login:** `http://127.0.0.1:5000/admin/login` (`storeadmin` / `AdminDemo#2026`)
- **Cloud Security Lab:** `http://127.0.0.1:5000/admin/cloud-lab` (requires Admin login)

---

## 14. How to Run Automated Tests

```powershell
python -m pytest -v
```

All **35 tests** across Phases 1–7 pass using isolated temporary SQLite databases and temporary upload directories.

---

## 15. Vulnerability Demonstration Instructions

1. **Static & Secret Scanning:** Run Semgrep/Bandit against `app/integrations/`, `app/payment_config.py`, `app/fixtures/`, `app/sast_fixtures/`, and `static/js/fixtures/`.
2. **SCA Scanning:** Inspect or run SCA scanners statically against `sca_demo/` without installing those manifests.
3. **Interactive Lab Endpoints:** Sign in at `/admin/login` and test `/admin/cloud-lab`, `/admin/sast-lab/*`, and `/admin/api-lab/*` alongside their secure counterpart endpoints. See [docs/USER_GUIDE.md](docs/USER_GUIDE.md) and [docs/SECURITY_TESTING_GUIDE.md](docs/SECURITY_TESTING_GUIDE.md).

---

## 16. Security Isolation Details

- **No Real Credentials or Cloud Connections:** All keys, URIs, and cloud buckets are synthetic and offline.
- **No Arbitrary Execution:** `DS-017` and `DS-018` enforce `_SIMULATE_ONLY = True` guards; `DS-022`, `DS-034`, and `DS-040` enforce `Path.is_relative_to()` sandbox containment; `DS-039` uses mock responses with zero network libraries.
- **Production Route Protection:** Customer routes enforce parameterized SQL, CSRF validation, Werkzeug password hashing, security headers, and strict ownership checks.

---

## 17. Screenshots Section

Visual screenshot evidence directories are prepared under `docs/evidence/` (`application/`, `vulnerabilities/`, `testing/`, `reports/`). See [docs/evidence/SCREENSHOT_CHECKLIST.md](docs/evidence/SCREENSHOT_CHECKLIST.md) for the list of screenshots to capture during evaluation.

---

## 18. Limitations

- Designed strictly for local isolated testing (`127.0.0.1:5000`); not hardened for public internet exposure.
- Bootstrap 5, Bootstrap Icons, and Google Fonts load via CDN in `templates/base.html`.
- `sca_demo/requirements-hashed.txt` uses illustrative zero-padded SHA-256 placeholders for static demonstration.

---

## 19. Future Enhancements

- Docker Compose packaging bound strictly to `127.0.0.1` for portable lab distribution.
- Automated CI security workflow running `pytest`, Semgrep, Bandit, and `pip-audit` on `sca_demo/`.
- Dedicated interactive HTML consoles for `/admin/sast-lab` and `/admin/api-lab`.

---

## 20. Disclaimer

**VulnMart** is created exclusively for **authorized educational cybersecurity training and local security testing**. All credentials, tokens, payment flows, and user records are synthetic. Never deploy this application on a public network or use its demonstration techniques against systems without explicit written authorization.

---

# Royal Community


Welcome to **Royal Community** — building, sharing, and exploring practical AI, tech, and developer workflows together. Follow our latest updates, reels, and breakdowns on Instagram: [@royal_ai_tech](https://www.instagram.com/royal_ai_tech?knvt=dzJwODJtM3NqbnZq).

---
