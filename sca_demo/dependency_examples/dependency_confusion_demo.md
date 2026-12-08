# DS-048 — Dependency Confusion Risk (Documentation-Only Demonstration)

## Scenario

An internal VulnMart pricing helper is referenced in a private build manifest as an unreserved, unscoped package name:

```text
# Vulnerable internal reference example (do not publish or install):
vulnmart-internal-pricing>=1.0.0
```

If `pip` is configured with both an internal registry and `--extra-index-url https://pypi.org/simple`, `pip` queries **all** configured indexes and installs whichever registry advertises the higher version number.

## Security Risk

An external actor who notices the private package name (`vulnmart-internal-pricing`) in leaked build logs or manifests could register that unclaimed name on a public index with version `99.0.0`, causing build pipelines to pull the untrusted public package instead of the private internal one.

## Safe Local Remediation

1. **Reserve internal package names or use explicit private-only registry configuration** (avoid mixing `--extra-index-url` across public and private namespaces).
2. **Scope private artifacts in a single private index/proxy** (e.g., AWS CodeArtifact, Artifactory, or DevPI configured with upstream priority controls) rather than allowing `pip` to race two flat namespaces.
3. **Lock exact versions and SHA-256 hashes** (`--require-hashes`) in CI/CD builds so an unexpected upstream package cannot pass integrity verification.
