# VulnMart — Final Academic Project Report

## 1. Abstract

**VulnMart** is a modular, deliberately vulnerable educational e-commerce web application developed with Python 3, Flask 3, SQLite, Werkzeug, Jinja2, Bootstrap 5, and REST APIs. Built across eight structured engineering phases, the project combines a realistic, functional online retail platform (catalog browsing, search, customer accounts, shopping cart, simulated checkout/payments, reviews, file uploads, and an administration console) with **30 isolated security demonstration entries** spanning secrets management, SAST static code flaws, post-deployment/cloud misconfigurations, API business-logic flaws, and Software Composition Analysis (SCA) dependency issues. Strict runtime isolation guarantees that normal storefront workflows remain secure while every vulnerability fixture is inspectable, reproducible, and testable locally via an automated 35-test `pytest` suite.

---

## 2. Introduction

Modern web applications integrate relational databases, file storage, third-party APIs, client-side rendering, and automated package pipelines. Security engineers and students learning Application Security (AppSec) need realistic multi-module codebases—not trivial one-file scripts—to practice static analysis (SAST), secret scanning, dependency auditing (SCA), API authorization testing, and post-deployment hardening. VulnMart addresses this need by delivering a realistic commercial-style shopping storefront paired with clearly cataloged, non-destructive vulnerability fixtures mapped to DeployShield identifiers (`DS-001` through `DS-052`).

---

## 3. Problem Statement

Existing vulnerable training applications often suffer from two limitations:
1. Uncontrolled execution paths (real `eval()`, real OS shell execution, or live network SSRF) that make local testing risky even in classroom labs.
2. Minimal, unrealistic single-file architectures that fail to mirror how real modular Flask applications structure blueprints, templates, databases, and REST APIs.

---

## 4. Objectives

- Build a clean, responsive, modular e-commerce platform using Python/Flask, Bootstrap 5, Jinja2, and SQLite.
- Implement complete shopping workflows: authentication, catalog search/filtering, cart, order lifecycle, dummy payment simulation, product reviews, file uploads, REST APIs, and admin management.
- Introduce controlled, isolated vulnerability demonstrations across four security groups: Secrets (`DS-001`–`DS-013`), SAST Flaws (`DS-015`–`DS-034`), Post-Deploy & Cloud (`DS-035`–`DS-040`), and API Logic & SCA (`DS-041`–`DS-052`).
- Provide side-by-side secure remediations, comprehensive documentation, and an automated `pytest` verification suite without executing arbitrary commands, code, or external network requests.

---

## 5. Existing System

Conventional training benchmarks either rely on legacy PHP/Java stacks or expose unrestricted vulnerabilities directly inside primary customer routes without guardrails, risking host contamination or mixing insecure packages into the active Python environment.

---

## 6. Proposed System

VulnMart separates **production-grade storefront routes** from **isolated educational security labs**:
- Customer-facing routes (`/`, `/products`, `/cart`, `/checkout`, `/orders`, `/profile`, `/uploads`, `/api/*`) enforce parameterized SQLite queries, Werkzeug password hashing, per-session CSRF tokens, file magic-byte validation, HTTP security headers, and strict ownership checks.
- Vulnerability fixtures reside in dedicated packages (`app/integrations/`, `app/fixtures/`, `app/sast_fixtures/`, `app/post_deploy_fixtures/`, `app/api_fixtures/`, and `sca_demo/`) exposed only through admin-authenticated lab routes (`/admin/sast-lab/*`, `/admin/cloud-lab/*`, `/admin/api-lab/*`) or static inspection manifests.

---

## 7. System Requirements

- **Hardware (Minimum Local Lab):** Dual-core CPU, 4 GB RAM, 200 MB free disk space.
- **Software:** Windows 10/11, macOS, or Linux; Python 3.10+ (verified on Python 3.14.3); `pip` and `venv`; modern web browser.

---

## 8. Technology Stack

- **Backend:** Python 3.14.3, Flask 3.1.3, Werkzeug 3.1.9
- **Templating & Frontend:** Jinja2 3.1.6, HTML5, CSS3, JavaScript (ES6), Bootstrap 5.3, Bootstrap Icons
- **Database:** SQLite (`sqlite3` with foreign keys and safe migrations)
- **Testing:** `pytest 9.2.0`

---

## 9. System Architecture

VulnMart uses the Flask application factory pattern (`create_app` in `app/__init__.py`) registering **12 modular blueprints** (`93` URL rules):
- **Presentation Layer:** Reusable Jinja2 templates (`templates/base.html`, partials, storefront, user, cart, orders, admin, error templates) styled with Bootstrap 5 and `static/css/style.css`.
- **Application & Security Layer:** `app/auth.py` (salted hashing, CSRF validation, role/ownership decorators) and `@app.after_request` HTTP security headers.
- **Business & API Layer:** Modular route blueprints (`main`, `auth`, `user`, `cart`, `orders`, `reviews`, `uploads`, `admin`, `api`) plus isolated lab blueprints (`sast_demos`, `post_deploy_demos`, `api_demos`).
- **Data Layer:** 11 relational SQLite tables (`users`, `admins`, `categories`, `products`, `cart`, `cart_items`, `orders`, `order_items`, `payments`, `reviews`, `uploads`) defined in `database/schema.sql`.

---

## 10. Module Description

- `app/config.py`: Application configuration, upload constraints, shipping threshold, cookie flags.
- `app/db.py` & `init_db.py`: Per-request SQLite connections, non-destructive migrations, synthetic data seeding, cart and product rating helpers.
- `app/routes/main.py`, `cart.py`, `orders.py`, `reviews.py`, `uploads.py`, `user.py`, `auth.py`, `admin.py`, `api.py`: Complete e-commerce storefront, simulated payment, admin console, and JSON REST APIs.
- `app/integrations/`, `app/payment_config.py`, `app/fixtures/`: Phase 3 secret fixtures (`DS-001`–`DS-013`).
- `app/sast_fixtures/` & `static/js/fixtures/`: Phase 4 SAST fixtures (`DS-015`–`DS-034`).
- `app/post_deploy_fixtures/`: Phase 5 post-deploy & cloud fixtures (`DS-035`–`DS-040`).
- `app/api_fixtures/` & `sca_demo/`: Phase 6 API logic (`DS-041`–`DS-046`) and static SCA manifests (`DS-047`–`DS-052`).

---

## 11. Vulnerability Categories

1. **Group 1 — Secrets & Hardcoded Keys (6):** `DS-001`, `DS-002`, `DS-004`, `DS-005`, `DS-007`, `DS-013`
2. **Group 2 — SAST Static Code Flaws (6):** `DS-015`, `DS-017`, `DS-018`, `DS-021`, `DS-022`, `DS-034`
3. **Group 3 — Live Post-Deploy & Cloud Flaws (6):** `DS-035`, `DS-036`, `DS-037`, `DS-038`, `DS-039`, `DS-040`
4. **Group 4 — API Logic & SCA Package Flaws (12):** `DS-041`–`DS-046` (API Logic) and `DS-047`–`DS-052` (SCA)

---

## 12. Implementation Details

- **Dummy Payment Simulation:** Supports Cash on Delivery (`COD`) and simulated online payments (`DUMMY_ONLINE`) with approved (`4242`) and declined (`0002`) test outcomes, retry, switch-to-COD, and cancellation stock restoration.
- **Runtime Isolation Controls:** Hard `_SIMULATE_ONLY = True` guards prevent `subprocess.run(..., shell=True)` and `eval()` execution in `DS-017`/`DS-018`; `Path.is_relative_to()` sandboxes `DS-022`, `DS-034`, and `DS-040`; `DS-039` uses predefined mock dictionaries with zero network libraries.

---

## 13. Testing Methodology

1. **Automated Unit & Integration Testing (`pytest`):** Covers storefront flows, database migration, auth boundaries, CSRF, file upload validation, REST APIs, and all 30 vulnerability demonstrations plus their secure counterparts.
2. **Static AST, Route, & Template Audit:** Programmatically parses all Python files for syntax/unused imports/duplicates, checks `app.url_map` for route conflicts, validates every Jinja2 `url_for()` and static file reference, and checks documentation links.
3. **Bounded Local HTTP Probe:** Starts `run.py` on localhost (`127.0.0.1:5057`) and measures real startup and endpoint response latency.

---

## 14. Test Results

- **Pytest Suite:** **35 passed, 0 failed** in **30.08s** (Phase 7 verification run; re-verified in Phase 8).
- **Static Quality Audit:** **54 Python files**, **12 blueprints**, **93 URL rules** — 0 syntax errors, 0 unused imports, 0 route conflicts, 0 broken template or doc links.
- **Measured Local HTTP Probe (`127.0.0.1:5057`):**
  - Startup + first `GET /`: `1178.6 ms`
  - `GET /`: `13.4 ms` | `GET /products`: `52.0 ms` | `GET /product/1`: `43.4 ms` | `GET /api/products`: `7.5 ms` | `GET /api/categories`: `12.0 ms`

---

## 15. Results and Discussion

All e-commerce modules and all 30 educational vulnerability entries co-exist cleanly without regressions. During Phase 7 integration testing, an unauthenticated `POST /cart/add` redirect bug (redirecting `?next=/cart/add` to a `GET` after login) was identified and resolved in `app/auth.py` (`_safe_next_target()`), alongside cleaning four unused test imports and updating the `405` JSON error-handler test case.

---

## 16. Limitations

- Intended strictly for isolated local testing (`127.0.0.1:5000`); never deploy publicly.
- Bootstrap 5, Bootstrap Icons, and Google Fonts rely on external CDNs in `templates/base.html`.
- `sca_demo/requirements-hashed.txt` uses illustrative zero-padded SHA-256 placeholders for static scanning rather than live registry resolution.
- Visual evidence screenshots in `docs/evidence/` are pending manual capture (tracked in `docs/evidence/SCREENSHOT_CHECKLIST.md`).

---

## 17. Future Scope

- Optional containerized local lab packaging (`Dockerfile` / `docker-compose.yml` bound to `127.0.0.1`).
- Automated CI workflow integrating `pytest`, Semgrep, Bandit, and `pip-audit` against `sca_demo/`.
- Dedicated interactive UI panels for `/admin/sast-lab` and `/admin/api-lab` matching `/admin/cloud-lab`.

---

## 18. Conclusion

VulnMart successfully fulfills its goal as a realistic, modular Python/Flask e-commerce platform and controlled cybersecurity laboratory. All 8 project phases are implemented, tested, documented, and verified with 35/35 passing automated tests.

---

## 19. References

- Flask 3 Documentation: https://flask.palletsprojects.com/
- Werkzeug Security Utilities: https://werkzeug.palletsprojects.com/
- OWASP Top 10 & OWASP API Security Top 10: https://owasp.org/
- SQLite Documentation: https://www.sqlite.org/docs.html
- Bootstrap 5 Documentation: https://getbootstrap.com/docs/5.3/
