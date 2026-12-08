# Phase 6 Vulnerabilities — Part B: SCA Package Flaws (`DS-047` – `DS-052`)

This document describes the six isolated Software Composition Analysis (SCA) and dependency-management demonstrations located in `sca_demo/`.

> **Active Environment Isolation:** None of the vulnerable or unpinned demonstration manifests in `sca_demo/` are installed in `.venv` or included in `requirements.txt`.

---

## 1. DS-047 — Vulnerable Dependency Version

- **Demonstration Type:** Static code / manifest demonstration
1. **Vulnerability ID:** `DS-047`
2. **Vulnerability Name:** Vulnerable Dependency Version
3. **Description:** Static manifest listing intentionally outdated Python package versions (`Flask==2.0.1`, `Werkzeug==2.0.1`, `Jinja2==3.0.1`, `PyYAML==5.3.1`, `Pillow==9.0.0`) alongside documented patched versions.
4. **Affected Module:** Isolated SCA manifest (`sca_demo/requirements-demo.txt`)
5. **Source-Code Location:** `sca_demo/requirements-demo.txt` (remediation in `sca_demo/requirements-pinned.txt`)
6. **Static Detection Indicators:** Exact outdated package version pins flagged by SCA advisory databases (OSV, GHSA, NVD) when scanning `requirements-demo.txt`.
7. **Demonstration Procedure:** Run an SCA scanner (or static manifest check) against `sca_demo/requirements-demo.txt` without installing it.
8. **Expected Result:** Scanner identifies outdated versions (e.g., `Jinja2==3.0.1` vs patched `>=3.1.4`, `Werkzeug==2.0.1` vs `>=3.0.6`, `PyYAML==5.3.1` vs `>=6.0.1`).
9. **Security Impact:** Using dependencies with known CVEs exposes applications to upstream RCE, XSS, header injection, or parser vulnerabilities.
10. **Remediation:** Upgrade to patched releases (matching `requirements.txt` and `sca_demo/requirements-pinned.txt`) and automate dependency updates/audits in CI.
11. **Verification Status:** Verified via `tests/test_phase6_api_and_sca.py::test_phase6_sca_demonstration_files_isolated`.

---

## 2. DS-048 — Dependency Confusion Risk

- **Demonstration Type:** Documentation-only demonstration
1. **Vulnerability ID:** `DS-048`
2. **Vulnerability Name:** Dependency Confusion Risk
3. **Description:** Demonstrates how referencing an unscoped private package name (`vulnmart-internal-pricing>=1.0.0`) alongside `--extra-index-url` allows a higher-versioned public package with the same name to hijack installation.
4. **Affected Module:** Documentation fixture (`sca_demo/dependency_examples/dependency_confusion_demo.md`)
5. **Source-Code Location:** `sca_demo/dependency_examples/dependency_confusion_demo.md`
6. **Static Detection Indicators:** Combination of internal package names with `--extra-index-url` pointing to public PyPI without private index isolation.
7. **Demonstration Procedure:** Inspect `sca_demo/dependency_examples/dependency_confusion_demo.md` and verify no external package publication or download occurs.
8. **Expected Result:** Clear documentation of namespace collision risk and private index scoping remediation.
9. **Security Impact:** Malicious public packages claiming private names can execute arbitrary `setup.py` / wheel install code during CI/CD builds.
10. **Remediation:** Avoid mixing `--extra-index-url` with flat private namespaces, reserve/scope private names, and enforce `--require-hashes`.
11. **Verification Status:** Verified via `tests/test_phase6_api_and_sca.py::test_phase6_sca_demonstration_files_isolated`.

---

## 3. DS-049 — Unpinned Dependencies

- **Demonstration Type:** Static code / manifest demonstration
1. **Vulnerability ID:** `DS-049`
2. **Vulnerability Name:** Unpinned Dependencies
3. **Description:** Manifest listing bare package names (`Flask`, `Werkzeug`, `Jinja2`, `requests`, `PyYAML`) with zero version constraints (`==`), compared against `sca_demo/requirements-pinned.txt`.
4. **Affected Module:** Isolated SCA manifest (`sca_demo/requirements-unpinned.txt`)
5. **Source-Code Location:** `sca_demo/requirements-unpinned.txt` (remediation in `sca_demo/requirements-pinned.txt`)
6. **Static Detection Indicators:** Lines in requirements files lacking `==` version pins.
7. **Demonstration Procedure:** Compare `sca_demo/requirements-unpinned.txt` against `sca_demo/requirements-pinned.txt`.
8. **Expected Result:** Every requirement in `requirements-unpinned.txt` lacks version constraints, whereas `requirements-pinned.txt` pins exact versions.
9. **Security Impact:** Builds become non-reproducible and can silently pull incompatible major releases or newly compromised upstream releases.
10. **Remediation:** Pin exact tested versions (`==`) in lockfiles and regenerate deterministically via `pip-compile` or `uv pip compile`.
11. **Verification Status:** Verified via `tests/test_phase6_api_and_sca.py::test_phase6_sca_demonstration_files_isolated`.

---

## 4. DS-050 — Insecure Dependency Source

- **Demonstration Type:** Static code / manifest demonstration
1. **Vulnerability ID:** `DS-050`
2. **Vulnerability Name:** Insecure Dependency Source
3. **Description:** Static `pip` configuration demonstrating plaintext `http://` package index URLs, `--extra-index-url`, and `trusted-host` overrides that bypass TLS verification.
4. **Affected Module:** Isolated pip configuration fixture (`sca_demo/dependency_examples/pip_insecure_source.conf`)
5. **Source-Code Location:** `sca_demo/dependency_examples/pip_insecure_source.conf` (remediation in `sca_demo/dependency_examples/pip_secure_source.conf`)
6. **Static Detection Indicators:** `http://` index URLs, `extra-index-url`, and `trusted-host` directives in package manager configuration files.
7. **Demonstration Procedure:** Inspect `pip_insecure_source.conf` vs. `pip_secure_source.conf`.
8. **Expected Result:** Insecure config exposes plaintext HTTP and `trusted-host`; secure config enforces `https://pypi.org/simple` and `require-hashes = true`.
9. **Security Impact:** Man-in-the-middle attackers can intercept or tamper with downloaded wheels/tarballs when TLS is absent or disabled.
10. **Remediation:** Always use HTTPS package indexes, remove `trusted-host` overrides, and require cryptographic hash verification.
11. **Verification Status:** Verified via `tests/test_phase6_api_and_sca.py::test_phase6_sca_demonstration_files_isolated`.

---

## 5. DS-051 — Known Vulnerable Transitive Dependency

- **Demonstration Type:** Static code / manifest demonstration
1. **Vulnerability ID:** `DS-051`
2. **Vulnerability Name:** Known Vulnerable Transitive Dependency
3. **Description:** Synthetic dependency graph JSON showing how a direct dependency (`demo-report-exporter==1.4.0`) transitively pulls an outdated vulnerable library (`PyYAML==5.3.1`), paired with a patched dependency graph (`PyYAML==6.0.2`).
4. **Affected Module:** Synthetic dependency graph fixture (`sca_demo/dependency_examples/transitive_tree_demo.json`)
5. **Source-Code Location:** `sca_demo/dependency_examples/transitive_tree_demo.json`
6. **Static Detection Indicators:** SCA SBOM/lockfile tree traversal matching transitive dependency `PyYAML==5.3.1` against vulnerability advisories.
7. **Demonstration Procedure:** Parse `sca_demo/dependency_examples/transitive_tree_demo.json` and inspect `vulnerable_tree` vs. `remediated_tree`.
8. **Expected Result:** `vulnerable_tree` highlights `PyYAML==5.3.1` as vulnerable under `demo-report-exporter==1.4.0`; `remediated_tree` upgrades to `demo-report-exporter==2.1.0` with `PyYAML==6.0.2`.
9. **Security Impact:** Auditing only direct dependencies misses vulnerable indirect libraries bundled deep in the dependency tree.
10. **Remediation:** Generate full SBOMs/lockfiles covering transitive dependencies and upgrade parent packages or constrain transitive versions.
11. **Verification Status:** Verified via `tests/test_phase6_api_and_sca.py::test_phase6_sca_demonstration_files_isolated`.

---

## 6. DS-052 — Missing Dependency Integrity Verification

- **Demonstration Type:** Static code / manifest demonstration
1. **Vulnerability ID:** `DS-052`
2. **Vulnerability Name:** Missing Dependency Integrity Verification
3. **Description:** Demonstrates a requirements file lacking `--hash=sha256:...` digests alongside a hash-locked manifest demonstrating `pip install --require-hashes`.
4. **Affected Module:** Isolated SCA manifest (`sca_demo/requirements-no-hashes.txt`)
5. **Source-Code Location:** `sca_demo/requirements-no-hashes.txt` (remediation in `sca_demo/requirements-hashed.txt`)
6. **Static Detection Indicators:** Absence of `--hash=sha256:` entries in locked deployment requirement files.
7. **Demonstration Procedure:** Compare `sca_demo/requirements-no-hashes.txt` with `sca_demo/requirements-hashed.txt`.
8. **Expected Result:** `requirements-no-hashes.txt` contains no `--hash=` entries, whereas `requirements-hashed.txt` locks packages with SHA-256 hash placeholders and `--require-hashes` usage instructions.
9. **Security Impact:** Without archive hash verification, compromised mirrors or re-uploaded package artifacts cannot be detected at install time.
10. **Remediation:** Compile lockfiles with `--generate-hashes` and install in CI/CD using `pip install --require-hashes`.
11. **Verification Status:** Verified via `tests/test_phase6_api_and_sca.py::test_phase6_sca_demonstration_files_isolated`.
