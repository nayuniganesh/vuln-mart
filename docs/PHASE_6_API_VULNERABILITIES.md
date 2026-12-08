# Phase 6 Vulnerabilities — Part A: API Logic Flaws (`DS-041` – `DS-046`)

This document describes the six controlled API authorization, authentication, resource, inventory, and mass-assignment demonstrations implemented in **Phase 6** of **VulnMart**.

> **Isolation Note:** Every API demonstration runs inside `app/api_fixtures/` and `/admin/api-lab/...` (admin-authenticated only), operating strictly on synthetic in-memory data. Live customer APIs (`/api/*`) remain hardened and untouched.

---

## 1. DS-041 — Broken Object Level Authorization (BOLA)

- **Demonstration Type:** Runtime demonstration
1. **Vulnerability ID:** `DS-041`
2. **Vulnerability Name:** Broken Object Level Authorization (BOLA)
3. **Description:** A synthetic wallet-account API endpoint retrieves objects directly by `account_id` without checking whether the acting synthetic user (`acting_user_id`) owns that object.
4. **Affected Module:** `app/api_fixtures/bola_fixture.py` / `app/routes/api_demos.py`
5. **Source-Code Location:** `app/api_fixtures/bola_fixture.py` (`get_wallet_vulnerable`, `get_wallet_secure`), `/admin/api-lab/bola/vulnerable/accounts/<id>`, `/admin/api-lab/bola/secure/accounts/<id>`
6. **Static Detection Indicators:** Direct key lookup (`SYNTHETIC_WALLET_ACCOUNTS.get(account_id)`) without validating `record["owner_user_id"] == acting_user_id`.
7. **Demonstration Procedure:** Sign in as Admin and request `GET /admin/api-lab/bola/vulnerable/accounts/8002?acting_user_id=201`, then request `GET /admin/api-lab/bola/secure/accounts/8002?acting_user_id=201`.
8. **Expected Result:** Vulnerable endpoint returns `200 OK` with synthetic user `202`'s wallet (`authorized_owner: false`); secure endpoint returns `403 Forbidden`.
9. **Security Impact:** Attackers can enumerate object IDs across API endpoints to read or tamper with other users' financial, wallet, or account records.
10. **Remediation:** Enforce object-level ownership checks (`owner_user_id == authenticated_user.id`) on every API resource handler.
11. **Verification Status:** Verified in `tests/test_phase6_api_and_sca.py::test_ds_041_bola_synthetic_wallets`.

---

## 2. DS-042 — Broken Function Level Authorization (BFLA)

- **Demonstration Type:** Runtime demonstration
1. **Vulnerability ID:** `DS-042`
2. **Vulnerability Name:** Broken Function Level Authorization (BFLA)
3. **Description:** An administrative promotion-override API endpoint accepts an acting role (`customer` or `admin`) without verifying that the caller holds `admin` privileges.
4. **Affected Module:** `app/api_fixtures/bfla_fixture.py` / `app/routes/api_demos.py`
5. **Source-Code Location:** `app/api_fixtures/bfla_fixture.py` (`execute_promo_override_vulnerable`, `execute_promo_override_secure`), `/admin/api-lab/bfla/vulnerable/promo-override`, `/admin/api-lab/bfla/secure/promo-override`
6. **Static Detection Indicators:** Privileged state mutation executed without checking `acting_role == "admin"` or an admin-role decorator.
7. **Demonstration Procedure:** Send `POST /admin/api-lab/bfla/vulnerable/promo-override` with `{"acting_role": "customer", "discount_percent": 35}` and repeat against `/admin/api-lab/bfla/secure/promo-override`.
8. **Expected Result:** Vulnerable endpoint applies the promo override (`200 OK`) for a customer role; secure endpoint returns `403 Forbidden`.
9. **Security Impact:** Regular authenticated users can invoke administrative functions (pricing changes, account suspension, configuration updates).
10. **Remediation:** Enforce explicit role/permission guards (`@api_admin_required` / RBAC checks) on every administrative API function.
11. **Verification Status:** Verified in `tests/test_phase6_api_and_sca.py::test_ds_042_bfla_role_enforcement`.

---

## 3. DS-043 — Broken Authentication

- **Demonstration Type:** Runtime demonstration
1. **Vulnerability ID:** `DS-043`
2. **Vulnerability Name:** Broken Authentication
3. **Description:** An isolated synthetic token verifier decodes JWT-like header/payload segments while skipping HMAC signature validation and expiration (`exp`) verification, accepting unsigned `alg: none` and expired synthetic tokens.
4. **Affected Module:** `app/api_fixtures/authentication_fixture.py` / `app/routes/api_demos.py`
5. **Source-Code Location:** `app/api_fixtures/authentication_fixture.py` (`verify_token_vulnerable`, `verify_token_secure`), `/admin/api-lab/auth/demo-tokens`, `/admin/api-lab/auth/vulnerable-verify`, `/admin/api-lab/auth/secure-verify`
6. **Static Detection Indicators:** Base64 decoding of token claims without calling `hmac.compare_digest`, allowing `alg == "none"`, and omitting `exp` timestamp checks.
7. **Demonstration Procedure:** Retrieve synthetic tokens from `GET /admin/api-lab/auth/demo-tokens` and submit the `unsigned_alg_none_token` and `expired_token` to `POST /admin/api-lab/auth/vulnerable-verify` vs. `POST /admin/api-lab/auth/secure-verify`.
8. **Expected Result:** Vulnerable verifier returns `200 OK` (`authenticated: true`) for both unsigned and expired synthetic tokens; secure verifier rejects both with `401 Unauthorized` while accepting only the valid HS256 token.
9. **Security Impact:** Attackers can forge arbitrary identity claims (`role: admin`) or reuse expired tokens indefinitely.
10. **Remediation:** Pin allowed signing algorithms (`HS256`/`RS256`), reject `alg: none`, verify signatures with constant-time comparison, and validate `exp`/`nbf` claims on every request.
11. **Verification Status:** Verified in `tests/test_phase6_api_and_sca.py::test_ds_043_broken_authentication_synthetic_tokens`.

---

## 4. DS-044 — Unrestricted Resource Consumption

- **Demonstration Type:** Runtime demonstration
1. **Vulnerability ID:** `DS-044`
2. **Vulnerability Name:** Unrestricted Resource Consumption
3. **Description:** Demonstrates an API listing endpoint lacking rate limiting and page-size caps (safely bounded in memory to 25 synthetic items so no DoS can occur) alongside a secure endpoint enforcing a 5-request sliding window and max page size of 10.
4. **Affected Module:** `app/api_fixtures/resource_consumption_fixture.py` / `app/routes/api_demos.py`
5. **Source-Code Location:** `app/api_fixtures/resource_consumption_fixture.py` (`fetch_items_vulnerable`, `fetch_items_secure`), `/admin/api-lab/resources/vulnerable/items`, `/admin/api-lab/resources/secure/items`
6. **Static Detection Indicators:** Missing per-client request-rate counter and missing upper-bound validation on `limit` query parameter.
7. **Demonstration Procedure:** Request `GET /admin/api-lab/resources/vulnerable/items?limit=100`, then make 6 sequential requests to `GET /admin/api-lab/resources/secure/items?limit=5&client_key=test` and test `limit=50`.
8. **Expected Result:** Vulnerable endpoint reports `rate_limit_enforced: false`; secure endpoint rejects `limit=50` with `400 Bad Request` and returns `429 Too Many Requests` with `Retry-After` on the 6th call within 60 seconds.
9. **Security Impact:** Uncapped pagination, payload sizes, and missing rate limits expose APIs to automated scraping, credential stuffing, and resource exhaustion.
10. **Remediation:** Enforce per-user/IP rate limits (`429`), strict maximum pagination limits, and `MAX_CONTENT_LENGTH` request size caps.
11. **Verification Status:** Verified in `tests/test_phase6_api_and_sca.py::test_ds_044_resource_consumption_limits`.

---

## 5. DS-045 — Improper Inventory Management

- **Demonstration Type:** Runtime demonstration
1. **Vulnerability ID:** `DS-045`
2. **Vulnerability Name:** Improper Inventory Management
3. **Description:** Exposes an undocumented legacy `v1-beta` debug catalog endpoint containing synthetic internal fields alongside the current `v2` API and a properly retired `v1` endpoint returning `410 Gone` with `Deprecation` and `Sunset` headers.
4. **Affected Module:** `app/api_fixtures/inventory_fixture.py` / `app/routes/api_demos.py`
5. **Source-Code Location:** `app/api_fixtures/inventory_fixture.py`, `/admin/api-lab/inventory/v2/products`, `/admin/api-lab/inventory/v1-beta/debug-catalog`, `/admin/api-lab/inventory/v1/products`
6. **Static Detection Indicators:** Legacy/beta debug routes (`/v1-beta/debug-catalog`) remaining registered without deprecation headers or sunset enforcement.
7. **Demonstration Procedure:** Call `GET /admin/api-lab/inventory/v1-beta/debug-catalog`, `GET /admin/api-lab/inventory/v2/products`, and `GET /admin/api-lab/inventory/v1/products`.
8. **Expected Result:** `v1-beta` remains reachable (`200 OK`) with synthetic `internal_cost_estimate` metadata; `v2` serves clean public fields (`API-Version: v2`); retired `v1` returns `410 Gone` with `Deprecation: true` and `Sunset` headers.
9. **Security Impact:** Forgotten beta/legacy API versions often bypass modern security controls, leak extra fields, or lack patches present in current versions.
10. **Remediation:** Maintain an authoritative API inventory, disable unapproved beta/debug routes, publish `Deprecation`/`Sunset` headers, and decommission retired versions with `410 Gone`.
11. **Verification Status:** Verified in `tests/test_phase6_api_and_sca.py::test_ds_045_improper_inventory_management`.

---

## 6. DS-046 — Mass Assignment

- **Demonstration Type:** Runtime demonstration
1. **Vulnerability ID:** `DS-046`
2. **Vulnerability Name:** Mass Assignment
3. **Description:** Demonstrates binding an entire JSON payload directly into a synthetic user profile dictionary (`profile.update(payload)`), allowing protected fields (`role`, `is_verified`, `discount_credits`) to be overwritten, paired with an allowlisted secure handler.
4. **Affected Module:** `app/api_fixtures/mass_assignment_fixture.py` / `app/routes/api_demos.py`
5. **Source-Code Location:** `app/api_fixtures/mass_assignment_fixture.py` (`update_profile_vulnerable`, `update_profile_secure`), `/admin/api-lab/mass-assignment/vulnerable/profile`, `/admin/api-lab/mass-assignment/secure/profile`
6. **Static Detection Indicators:** Unrestricted dictionary `.update(payload)` or ORM/model unpacking (`**request.json`) without an explicit field allowlist.
7. **Demonstration Procedure:** `POST` `{"display_name": "Alex", "role": "admin", "is_verified": true}` to `/admin/api-lab/mass-assignment/vulnerable/profile` and `/admin/api-lab/mass-assignment/secure/profile`.
8. **Expected Result:** Vulnerable endpoint mutates synthetic `role` to `"admin"` (`200 OK`); secure endpoint rejects protected fields (`400 Bad Request`) and keeps `role == "customer"`.
9. **Security Impact:** Attackers can escalate privileges, bypass verification flags, or manipulate account balances/tiers by guessing internal model property names.
10. **Remediation:** Explicitly bind only allowlisted fields (`ALLOWED_PROFILE_FIELDS`) when reading request bodies.
11. **Verification Status:** Verified in `tests/test_phase6_api_and_sca.py::test_ds_046_mass_assignment_protection`.
