# VulnMart Security Testing Guide

This guide describes how an authorized tester should set up and safely assess **VulnMart** in an isolated local laboratory environment.

---

## 1. Lab Setup & Authorized Testing Scope

- **Environment:** Isolated local workstation (`127.0.0.1:5000`). Do **not** bind to `0.0.0.0` on untrusted networks or deploy publicly.
- **Authorized Scope:** Only the local VulnMart application directory, local SQLite database (`database/vulnmart.db`), isolated lab endpoints (`/admin/sast-lab/*`, `/admin/cloud-lab/*`, `/admin/api-lab/*`), and static manifest folder (`sca_demo/`).
- **Out of Scope:** External networks, real cloud accounts (AWS, OpenAI, Stripe, GitHub), public PyPI registries, and host OS files outside the project directory.

---

## 2. Recommended Security Testing Tools (Local Lab Use Only)

| Tool | Category | Safe Local Usage in VulnMart |
|---|---|---|
| **Semgrep** | SAST | Scan `app/` and `static/js/fixtures/` for Phase 3 secrets and Phase 4 static code patterns (`DS-015`–`DS-034`). |
| **Bandit** | Python SAST | Scan `app/` for hardcoded secrets, `shell=True` (`DS-017`), `eval()` (`DS-018`), and SQL f-strings (`DS-015`). |
| **pip-audit / Trivy / OSV-Scanner** | SCA | Scan `sca_demo/requirements-demo.txt` (`DS-047`) and `sca_demo/dependency_examples/transitive_tree_demo.json` (`DS-051`) statically—never install `sca_demo/` manifests. |
| **Burp Suite Community / OWASP ZAP** | DAST / Proxy | Proxy browser traffic strictly to `http://127.0.0.1:5000` to inspect HTTP security headers (`DS-036`), CORS responses (`DS-037`), BOLA/BFLA (`DS-041`/`DS-042`), token checks (`DS-043`), and mass assignment (`DS-046`). |
| **Nmap / Nikto** | Localhost Discovery | Optional localhost-only (`127.0.0.1`) header and port inspection during post-deploy verification (`DS-035`, `DS-036`). |
| **Pytest** | Automated Verification | Run `python -m pytest -v` to verify both vulnerable demo behaviors and secure counterpart enforcement. |

---

## 3. Vulnerability Demonstration Workflow

1. **Static Inspection (Secrets, SAST, SCA):**
   - Run SAST/secret scanners against `app/integrations/`, `app/payment_config.py`, `app/fixtures/`, `app/sast_fixtures/`, and `static/js/fixtures/`.
   - Run SCA scanners statically against `sca_demo/`.
2. **Dynamic Lab Inspection (Post-Deploy, Cloud, API Logic):**
   - Authenticate at `http://127.0.0.1:5000/admin/login` (`storeadmin` / `AdminDemo#2026`).
   - Open `http://127.0.0.1:5000/admin/cloud-lab` or proxy requests through Burp Suite / OWASP ZAP to test `/admin/sast-lab/*`, `/admin/cloud-lab/*`, and `/admin/api-lab/*` endpoints.
   - Compare every vulnerable endpoint against its secure counterpart (e.g., `/idor/vulnerable/5002` vs. `/idor/secure/5002`, `/bola/vulnerable/...` vs. `/bola/secure/...`).
3. **Normal Storefront Regression Check:**
   - Verify normal routes (`/`, `/products`, `/cart`, `/orders`, `/api/orders`) enforce security headers, CSRF, parameterization, and ownership isolation.

---

## 4. Collecting Evidence & Documenting Findings

Store collected local screenshots and exported reports inside `docs/evidence/` following `docs/evidence/SCREENSHOT_CHECKLIST.md`:
- Capture HTTP request/response pairs showing both the vulnerable demo output and the secure `401`/`403`/`410`/`429` response.
- Redact or exclude any unrelated local machine identifiers.
- Map every finding to its DeployShield ID (`DS-001`–`DS-052`) and CVSS/OWASP category when writing assessment reports.

---

## 5. Risk Assessment & Remediation Verification

- **Severity Categorization:** Assess likelihood and impact assuming a production context (e.g., RCE/SQLi/hardcoded cloud keys as High/Critical; missing informational headers as Low/Medium) while noting that VulnMart's demo fixtures are runtime-isolated.
- **Remediation Verification:** Confirm each secure counterpart implementation in `app/` passes its corresponding `pytest` assertion (e.g., `test_ds_038_idor_synthetic_records_isolated`, `test_ds_046_mass_assignment_protection`) and re-run static scanners after applying fixes.
