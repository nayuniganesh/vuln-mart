# Phase 4 Vulnerabilities — Group 2: SAST Static Code Flaws

This document details the six isolated SAST static code flaw fixtures added in **Phase 4** of **VulnMart** for educational security analysis.

> **Isolation & Execution Guardrails:** Every Phase 4 fixture resides in a dedicated module (`app/sast_fixtures/` or `static/js/fixtures/`), exposed only via admin-authenticated lab endpoints (`/admin/sast-lab/...`) when applicable. No real OS commands, arbitrary Python code, host file escapes, or customer data exposures can occur at runtime.

---

## Summary Table

| DS ID | Vulnerability Name | Affected Application Area | Source Location |
|---|---|---|---|
| **DS-015** | SQL Injection | Product Search | `app/sast_fixtures/sql_injection_demo.py` |
| **DS-017** | OS Command Injection | Diagnostic Utility | `app/sast_fixtures/command_injection_demo.py` |
| **DS-018** | Code Injection | Dynamic Calculation Module | `app/sast_fixtures/code_injection_demo.py` |
| **DS-021** | DOM / React XSS | Product Reviews | `static/js/fixtures/review_xss_fixture.js` |
| **DS-022** | Path Traversal | File Download | `app/sast_fixtures/path_traversal_demo.py` |
| **DS-034** | Unrestricted File Upload | Profile Image Upload | `app/sast_fixtures/unrestricted_upload_demo.py` |

---

## 1. DS-015 — SQL Injection

1. **DS ID:** `DS-015`
2. **Vulnerability Name:** SQL Injection
3. **Description:** User-controlled search text is interpolated directly into an SQL `SELECT ... WHERE name LIKE` query via a Python f-string rather than a parameterized placeholder (`?`).
4. **Affected Application Module:** Product Search (`unsafe_demo_product_search`, isolated lab endpoint `GET /admin/sast-lab/product-search`; production product search in `app/routes/main.py` remains parameterized).
5. **Source-Code Location:** `app/sast_fixtures/sql_injection_demo.py` (and `app/routes/sast_demos.py`)
6. **Static-Analysis Indicators:**
   - f-string or string concatenation building an SQL statement passed directly into `conn.execute(sql_query)`.
   - Tainted `search_term` parameter flowing into `WHERE name LIKE '%{search_term}%'`.
7. **Testing Approach:**
   - Static inspection for `f"SELECT ... {search_term}"` into `sqlite3.Connection.execute`.
   - Controlled functional test against the isolated in-memory `demo_products` database comparing a normal query (`AeroPulse`) with a tautology payload (`%' OR '1'='1`) returning all synthetic demo rows without touching `database/vulnmart.db`.
8. **Security Impact:** In a live database, SQL injection allows attackers to bypass filters, dump arbitrary tables (credentials, PII, orders), tamper with data, or cause denial of service.
9. **Recommended Remediation:** Always use parameterized queries with bound placeholders (`conn.execute("... WHERE name LIKE ?", (f"%{search_term}%",))`), as implemented in `app/routes/main.py`.

---

## 2. DS-017 — OS Command Injection

1. **DS ID:** `DS-017`
2. **Vulnerability Name:** OS Command Injection
3. **Description:** Unsanitized hostname input is interpolated directly into a shell command string (`f"ping -c 1 {target_host}"`) alongside a `subprocess.run(..., shell=True)` sink.
4. **Affected Application Module:** Diagnostic Utility (`unsafe_diagnostic_ping`, isolated lab endpoint `GET /admin/sast-lab/diagnostic-ping`).
5. **Source-Code Location:** `app/sast_fixtures/command_injection_demo.py`
6. **Static-Analysis Indicators:**
   - `subprocess.run(command, shell=True, ...)` where `command` is constructed with f-string interpolation (`f"ping -c 1 {target_host}"`).
   - Presence of `shell=True` with dynamic command string formatting.
7. **Testing Approach:**
   - SAST AST inspection flags `subprocess.run(..., shell=True)` fed by `target_host`.
   - Unit test passes `127.0.0.1; id` and verifies the simulator detects the shell metacharacter (`injection_pattern_detected == True`) while confirming `executed_on_host == False` (hard `_SIMULATE_ONLY = True` guard prevents host execution).
8. **Security Impact:** If executed without isolation, attackers can append shell operators (`;`, `&&`, `|`, `$()`) to run arbitrary system commands with the web server's OS privileges.
9. **Recommended Remediation:** Avoid `shell=True`, pass command arguments as a strict list (`["ping", "-c", "1", validated_host]`), and validate hostnames/IPs against a strict allowlist regex or `ipaddress` parser.

---

## 3. DS-018 — Code Injection

1. **DS ID:** `DS-018`
2. **Vulnerability Name:** Code Injection
3. **Description:** Dynamic calculation input is formatted into an expression string (`dynamic_code = f"({expression})"`) alongside an `eval(dynamic_code)` sink.
4. **Affected Application Module:** Dynamic Calculation Module (`unsafe_discount_calculator`, isolated lab endpoint `GET /admin/sast-lab/discount-calc`; production cart/order math remains pure Python arithmetic).
5. **Source-Code Location:** `app/sast_fixtures/code_injection_demo.py`
6. **Static-Analysis Indicators:**
   - Built-in `eval(...)` call receiving a dynamically constructed string (`dynamic_code`).
   - User-controlled `expression` parameter flowing toward `eval()`.
7. **Testing Approach:**
   - SAST inspection detects `eval(dynamic_code)`.
   - Unit tests pass both valid arithmetic (`100 * 0.85` -> `85.0`) and malicious Python payloads (`__import__('os').system('echo pwned')`), verifying `executed_eval == False` and `blocked_code_injection == True` via the safe numeric-only AST evaluator.
8. **Security Impact:** Unsandboxed `eval()` or `exec()` on untrusted input enables full Remote Code Execution (RCE) inside the Python application process.
9. **Recommended Remediation:** Never pass user input to `eval()` or `exec()`; use explicit arithmetic functions or an AST allowlist restricted strictly to numeric literals and basic math operators.

---

## 4. DS-021 — DOM / React XSS

1. **DS ID:** `DS-021`
2. **Vulnerability Name:** DOM / React Cross-Site Scripting (XSS)
3. **Description:** Unsanitized review text is concatenated into an HTML string and assigned to `element.innerHTML` and React's `dangerouslySetInnerHTML` prop inside an isolated JavaScript test fixture.
4. **Affected Application Module:** Product Reviews (`static/js/fixtures/review_xss_fixture.js`, admin-only inspection endpoint `GET /admin/sast-lab/review-xss-fixture`; live customer reviews in `templates/main/product_detail.html` remain Jinja2 auto-escaped).
5. **Source-Code Location:** `static/js/fixtures/review_xss_fixture.js` and `app/sast_fixtures/dom_xss_demo.py`
6. **Static-Analysis Indicators:**
   - Direct assignment to `.innerHTML = "<div ...>" + reviewComment + "</div>"`.
   - Object literal using `dangerouslySetInnerHTML: { __html: rawReviewComment }`.
7. **Testing Approach:**
   - Static JS/SAST analysis detects both `.innerHTML =` and `dangerouslySetInnerHTML`.
   - Isolated inspection verifies the fixture is not included in `templates/base.html` or `templates/main/product_detail.html`, and verifies live review rendering escapes `<script>` payloads as HTML entities (`&lt;script&gt;`).
8. **Security Impact:** Unescaped DOM sinks allow attackers to inject scripts into victim browsers, stealing session tokens, altering page content, or performing unauthorized actions as the signed-in user.
9. **Recommended Remediation:** Use `textContent` / `innerText` for DOM text insertion, rely on React's default JSX escaping or Jinja2 auto-escaping, and sanitize rich text with a vetted sanitizer such as DOMPurify only when HTML formatting is explicitly required.

---

## 5. DS-022 — Path Traversal

1. **DS ID:** `DS-022`
2. **Vulnerability Name:** Path Traversal
3. **Description:** A requested filename is joined onto `PUBLIC_DOCS_DIR` (`os.path.join(str(PUBLIC_DOCS_DIR), requested_filename)`) without checking that the resolved canonical path remains inside `PUBLIC_DOCS_DIR`, allowing relative `../` sequences to access the sibling synthetic `internal_fixture/` directory.
4. **Affected Application Module:** File Download (`unsafe_demo_file_read`, isolated lab endpoint `GET /admin/sast-lab/download-fixture`; production downloads in `app/routes/uploads.py` enforce DB lookup, ownership checks, and `is_relative_to()` containment).
5. **Source-Code Location:** `app/sast_fixtures/path_traversal_demo.py` (with synthetic files in `app/sast_fixtures/sandbox_files/`)
6. **Static-Analysis Indicators:**
   - `os.path.join(base_dir, requested_filename)` followed by file reading without validating `resolved_path.is_relative_to(PUBLIC_DOCS_DIR)` or stripping `..` via `secure_filename`.
7. **Testing Approach:**
   - SAST inspection detects unvalidated `os.path.join` on `requested_filename`.
   - Controlled test confirms `warranty_guide.txt` loads normally, `../internal_fixture/synthetic_internal_note.txt` demonstrates traversal within the synthetic sandbox, and `../../config.py` or host paths raise `PermissionError` (`403`) at the `SANDBOX_ROOT` boundary.
8. **Security Impact:** Unchecked path traversal in production can expose source code, configuration secrets, database files, or sensitive OS files.
9. **Recommended Remediation:** Store files by opaque database IDs or `werkzeug.utils.secure_filename`, resolve canonical paths with `Path.resolve()`, and strictly enforce `resolved_path.is_relative_to(intended_dir)`.

---

## 6. DS-034 — Unrestricted File Upload

1. **DS ID:** `DS-034`
2. **Vulnerability Name:** Unrestricted File Upload
3. **Description:** The demonstration handler saves uploaded files to `SANDBOX_UPLOAD_DIR` using the client-provided leaf filename without verifying allowed extensions, MIME types, or file magic bytes.
4. **Affected Application Module:** Profile Image Upload (`unsafe_demo_profile_upload`, isolated lab endpoint `POST /admin/sast-lab/upload-fixture`; production uploads in `app/routes/uploads.py` enforce extension allowlists, magic-byte validation, size limits, and randomized filenames).
5. **Source-Code Location:** `app/sast_fixtures/unrestricted_upload_demo.py` (using `app/sast_fixtures/sandbox_uploads/` and `app/sast_fixtures/sample_upload_inputs/`)
6. **Static-Analysis Indicators:**
   - `file_storage.save(os.path.join(SANDBOX_UPLOAD_DIR, leaf_name))` with no extension allowlist, `content_type` check, or magic-byte verification.
7. **Testing Approach:**
   - SAST inspection identifies missing file-type validation before `save()`.
   - Unit tests upload a synthetic `.html` fixture (`synthetic_untrusted_note.html`) to demonstrate missing validation (`validated_file_type == False`), while verifying path-traversal filenames (`../../app/config.py`) are stripped to leaf names inside `sandbox_uploads/` and never overwrite app files or execute.
8. **Security Impact:** Unrestricted uploads in a live web server can allow attackers to upload malicious scripts, HTML/SVG XSS payloads, or polyglot files, potentially leading to stored XSS or remote code execution.
9. **Recommended Remediation:** Enforce a strict extension allowlist, verify file signatures (magic bytes), cap file sizes, rename uploads using `secure_filename` + random UUIDs, and store files outside executable web roots.
