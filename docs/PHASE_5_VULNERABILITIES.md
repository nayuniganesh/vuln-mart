# Phase 5 Vulnerabilities — Group 3: Live Post-Deploy & Cloud Flaws

This document details the six isolated post-deployment and cloud misconfiguration demonstrations added in **Phase 5** of **VulnMart** (`DS-035` through `DS-040`).

---

## Architecture & Isolation from Normal Functionality

- **Dedicated Fixture Package:** All Phase 5 logic is isolated under `app/post_deploy_fixtures/` and synthetic storage under `app/post_deploy_fixtures/simulated_buckets/`.
- **Admin-Only Lab Routes:** Interactive inspection endpoints live under `/admin/cloud-lab/...` (`app/routes/post_deploy_demos.py`) and require `@admin_required` authentication.
- **No Production Weakening:**
  - Live `Config` (`app/config.py`) retains `HttpOnly`, `SameSite=Lax`, and strong runtime `SECRET_KEY`.
  - `@app.after_request` in `app/__init__.py` enforces all 5 security headers (`Content-Security-Policy`, `X-Content-Type-Options`, `X-Frame-Options`, `Strict-Transport-Security`, `Referrer-Policy`) on every normal route, omitting them **only** on `/admin/cloud-lab/missing-headers`.
  - Real customer `/profile`, `/orders/<id>`, `/api/users/<id>`, and `/api/orders/<id>` enforce strict ownership checks.
  - Zero real network calls, zero real cloud provider SDKs/credentials, and zero access to host files.

---

## 1. DS-035 — Security Misconfiguration

1. **Vulnerability ID:** `DS-035`
2. **Vulnerability Name:** Security Misconfiguration
3. **Description:** Demonstrates an insecure Flask configuration dictionary (`DEBUG = True`, `SESSION_COOKIE_HTTPONLY = False`, `SESSION_COOKIE_SECURE = False`, `SESSION_COOKIE_SAMESITE = None`, `PROPAGATE_EXCEPTIONS = True`, static `SECRET_KEY`) compared side-by-side against a hardened production configuration.
4. **Affected Module:** Isolated Deployment Configuration Fixture (`app/post_deploy_fixtures/security_config_fixture.py`)
5. **Source-Code Location:** `app/post_deploy_fixtures/security_config_fixture.py` (`INSECURE_CONFIG_FIXTURE`, `compare_security_configurations`) and `GET /admin/cloud-lab/security-config`
6. **Static Detection Indicators:** `DEBUG = True`, `SESSION_COOKIE_HTTPONLY = False`, `SESSION_COOKIE_SAMESITE = None`, weak static `SECRET_KEY` literal.
7. **Demonstration Procedure:** Sign in as Admin and visit `GET /admin/cloud-lab/security-config` (or `/admin/cloud-lab`) to inspect `insecure_fixture` vs. `secure_recommended`.
8. **Expected Result:** JSON payload clearly contrasts insecure flags with hardened configuration settings while leaving live `app.config` untouched (`DEBUG == False`, `SESSION_COOKIE_HTTPONLY == True`).
9. **Security Impact:** Debug mode and weakened cookie flags expose interactive tracebacks/environment details and allow client-side scripts or cross-site requests to hijack session cookies.
10. **Remediation:** Disable `DEBUG` in production, load `SECRET_KEY` from a secrets manager, and set `SESSION_COOKIE_HTTPONLY = True`, `SESSION_COOKIE_SECURE = True`, and `SESSION_COOKIE_SAMESITE = "Lax"`.
11. **Verification Status:** Verified via `tests/test_phase5_post_deploy.py::test_ds_035_security_misconfiguration_isolated`.

---

## 2. DS-036 — Missing Security Headers

1. **Vulnerability ID:** `DS-036`
2. **Vulnerability Name:** Missing HTTP Security Headers
3. **Description:** Demonstrates the absence of five key HTTP response security headers (`Content-Security-Policy`, `X-Content-Type-Options`, `X-Frame-Options`, `Strict-Transport-Security`, `Referrer-Policy`) on one dedicated demo route while enforcing all five across normal application routes.
4. **Affected Module:** Response Header Middleware & Lab Route (`app/__init__.py`, `app/post_deploy_fixtures/security_config_fixture.py`, `app/routes/post_deploy_demos.py`)
5. **Source-Code Location:** `app/__init__.py` (`apply_security_headers`) and `GET /admin/cloud-lab/missing-headers`
6. **Static Detection Indicators:** Conditional header removal/omission on `/admin/cloud-lab/missing-headers` and absence of `REQUIRED_SECURITY_HEADERS` in that response.
7. **Demonstration Procedure:** Open browser DevTools Network tab (or inspect HTTP response headers in tests) for `GET /admin/cloud-lab/missing-headers` vs. `GET /` or `GET /admin/cloud-lab/secure-headers`.
8. **Expected Result:** All five headers are absent on `/admin/cloud-lab/missing-headers` and present on `/`, `/products`, and `/admin/cloud-lab/secure-headers`.
9. **Security Impact:** Missing browser security headers increases exposure to clickjacking (`X-Frame-Options` / `frame-ancestors`), MIME-sniffing (`X-Content-Type-Options`), protocol downgrade (`HSTS`), referrer leakage (`Referrer-Policy`), and XSS blast radius (`CSP`).
10. **Remediation:** Apply `REQUIRED_SECURITY_HEADERS` globally via Flask `@app.after_request` or reverse-proxy configuration.
11. **Verification Status:** Verified via `tests/test_phase5_post_deploy.py::test_ds_036_missing_security_headers_only_on_demo_route`.

---

## 3. DS-037 — CORS Misconfiguration

1. **Vulnerability ID:** `DS-037`
2. **Vulnerability Name:** CORS Misconfiguration
3. **Description:** Demonstrates an overly permissive Cross-Origin Resource Sharing policy (`Access-Control-Allow-Origin: *` or reflecting localhost test origins) with `Access-Control-Allow-Credentials: false` and synthetic non-sensitive catalog data only.
4. **Affected Module:** CORS Demonstration Fixture (`app/post_deploy_fixtures/cors_fixture.py`, `app/routes/post_deploy_demos.py`)
5. **Source-Code Location:** `app/post_deploy_fixtures/cors_fixture.py` (`build_permissive_cors_headers`) and `GET /admin/cloud-lab/cors-demo`
6. **Static Detection Indicators:** `Access-Control-Allow-Origin: *` or dynamic origin reflection without an approved production allowlist.
7. **Demonstration Procedure:** Send `GET /admin/cloud-lab/cors-demo` with `Origin: http://localhost:3000` and compare headers against `GET /admin/cloud-lab/cors-secure` using `Origin: http://untrusted-origin.example`.
8. **Expected Result:** `/cors-demo` returns permissive `Access-Control-Allow-Origin` with `Access-Control-Allow-Credentials: false`; `/cors-secure` omits CORS headers for unapproved origins.
9. **Security Impact:** Trusting unapproved origins in production (especially when combined with credentials) allows malicious websites to read cross-origin API responses on behalf of authenticated users.
10. **Remediation:** Validate `Origin` against a strict, exact-match allowlist (`APPROVED_CORS_ORIGINS`), return `Vary: Origin`, and never combine wildcard/reflected origins with `Access-Control-Allow-Credentials: true`.
11. **Verification Status:** Verified via `tests/test_phase5_post_deploy.py::test_ds_037_cors_misconfiguration_and_remediation`.

---

## 4. DS-038 — Insecure Direct Object Reference (IDOR)

1. **Vulnerability ID:** `DS-038`
2. **Vulnerability Name:** Insecure Direct Object Reference (IDOR)
3. **Description:** Demonstrates fetching a synthetic invoice record (`5002`, owned by synthetic user `102`) while acting as synthetic user `101` without verifying `owner_user_id == acting_demo_user_id`, paired with a secure owner-checked handler.
4. **Affected Module:** Synthetic Order/Invoice Lookup Fixture (`app/post_deploy_fixtures/idor_fixture.py`, `app/routes/post_deploy_demos.py`)
5. **Source-Code Location:** `app/post_deploy_fixtures/idor_fixture.py` (`get_synthetic_record_vulnerable`, `get_synthetic_record_secure`) and `/admin/cloud-lab/idor/vulnerable/<id>`
6. **Static Detection Indicators:** Direct dictionary/primary-key lookup (`SYNTHETIC_INVOICE_RECORDS.get(record_id)`) returning record data without an ownership comparison.
7. **Demonstration Procedure:** Call `GET /admin/cloud-lab/idor/vulnerable/5002?demo_user_id=101` and then `GET /admin/cloud-lab/idor/secure/5002?demo_user_id=101`.
8. **Expected Result:** The vulnerable endpoint returns `200 OK` with `authorized_owner: false` and synthetic record `5002`; the secure endpoint returns `403 Forbidden`. Real user `/orders/<id>` routes remain protected.
9. **Security Impact:** Missing object-level authorization lets attackers enumerate sequential IDs to read or modify other users' private orders, invoices, or profile records.
10. **Remediation:** Always enforce server-side object ownership (`WHERE id = ? AND user_id = ?` or explicit `record.owner_id == current_user.id` checks) on every resource endpoint.
11. **Verification Status:** Verified via `tests/test_phase5_post_deploy.py::test_ds_038_idor_synthetic_records_isolated`.

---

## 5. DS-039 — Server-Side Request Forgery (SSRF)

1. **Vulnerability ID:** `DS-039`
2. **Vulnerability Name:** Server-Side Request Forgery (SSRF)
3. **Description:** Demonstrates an unsafe URL-fetching pattern that accepts arbitrary schemes/internal hosts using a purely simulated mock response table (no real HTTP sockets, metadata endpoints, or local files are ever contacted), alongside a strict HTTPS/allowlist validator.
4. **Affected Module:** Simulated URL Fetcher (`app/post_deploy_fixtures/ssrf_fixture.py`, `app/routes/post_deploy_demos.py`)
5. **Source-Code Location:** `app/post_deploy_fixtures/ssrf_fixture.py` (`simulate_unsafe_url_fetch`, `validate_and_fetch_secure`) and `/admin/cloud-lab/ssrf-demo`
6. **Static Detection Indicators:** User-supplied `target_url` accepted without scheme (`https`), IP-range (`ipaddress`), or host allowlist validation.
7. **Demonstration Procedure:** Call `GET /admin/cloud-lab/ssrf-demo?url=http://169.254.169.254/latest/meta-data/` and compare with `GET /admin/cloud-lab/ssrf-secure?url=http://169.254.169.254/latest/meta-data/`.
8. **Expected Result:** `/ssrf-demo` returns a predefined mock response (`network_call_made: false`, `target_classification: simulated_cloud_metadata_target`); `/ssrf-secure` blocks non-HTTPS, private/link-local IPs, and unapproved hosts with `400`/`403`.
9. **Security Impact:** Real SSRF allows attackers to probe internal services, access cloud instance metadata credentials, or pivot inside private VPC networks.
10. **Remediation:** Require `https`, resolve hostnames and block private/loopback/link-local/reserved IP ranges, disable redirects to internal IPs, and enforce a strict domain allowlist.
11. **Verification Status:** Verified via `tests/test_phase5_post_deploy.py::test_ds_039_ssrf_simulated_without_network_calls`.

---

## 6. DS-040 — Cloud Storage Misconfiguration

1. **Vulnerability ID:** `DS-040`
2. **Vulnerability Name:** Cloud Storage Misconfiguration
3. **Description:** Uses a local simulated bucket directory (`simulated_buckets/`) to demonstrate how setting `acl: public-read` and `block_public_access: False` on a sensitive bucket (`misconfigured-invoices-bucket`) allows listing and reading synthetic files, paired with a private-ACL check.
4. **Affected Module:** Simulated Cloud Storage Fixture (`app/post_deploy_fixtures/cloud_storage_fixture.py`, `app/routes/post_deploy_demos.py`)
5. **Source-Code Location:** `app/post_deploy_fixtures/cloud_storage_fixture.py` and `/admin/cloud-lab/cloud-storage`
6. **Static Detection Indicators:** Bucket policy configuration containing `"acl": "public-read"` and `"block_public_access": False` on a non-public bucket.
7. **Demonstration Procedure:** Call `GET /admin/cloud-lab/cloud-storage?bucket=misconfigured-invoices-bucket` and `GET /admin/cloud-lab/cloud-storage/object?bucket=misconfigured-invoices-bucket&key=synthetic_invoice_export.txt`, then test `GET /admin/cloud-lab/cloud-storage/secure?bucket=misconfigured-invoices-bucket`.
8. **Expected Result:** Vulnerable endpoints list and read only synthetic files inside `simulated_buckets/` (and reject `../` traversal to project files with `403`); `/cloud-storage/secure` blocks unauthenticated public access with `403`.
9. **Security Impact:** Public-read cloud buckets expose customer exports, backups, invoices, and internal assets to anyone on the internet.
10. **Remediation:** Enable account- and bucket-level Block Public Access (`BlockPublicAcls`, `BlockPublicPolicy`, `RestrictPublicBuckets`), set `ACL = "private"`, enforce TLS-only access, and issue short-lived pre-signed URLs after authorization checks.
11. **Verification Status:** Verified via `tests/test_phase5_post_deploy.py::test_ds_040_cloud_storage_simulated_buckets_isolated`.
