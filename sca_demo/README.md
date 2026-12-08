# VulnMart SCA Demonstration Manifests (Isolated)

> **DO NOT INSTALL THESE FILES INTO THE ACTIVE ENVIRONMENT.**
> These manifests and configuration snippets exist solely for static Software Composition Analysis (SCA) scanning and educational review (`DS-047` through `DS-052`).

## Files Included

- `requirements-demo.txt` — **DS-047**: Intentionally outdated/vulnerable package versions (static manifest only).
- `dependency_examples/dependency_confusion_demo.md` — **DS-048**: Dependency confusion risk & private-registry scoping guide.
- `requirements-unpinned.txt` vs `requirements-pinned.txt` — **DS-049**: Unpinned vs reproducible pinned dependency manifests.
- `dependency_examples/pip_insecure_source.conf` vs `pip_secure_source.conf` — **DS-050**: Insecure HTTP / `--trusted-host` / `--extra-index-url` vs hardened HTTPS source configuration.
- `dependency_examples/transitive_tree_demo.json` — **DS-051**: Synthetic transitive dependency tree exposing an outdated indirect dependency.
- `requirements-no-hashes.txt` vs `requirements-hashed.txt` — **DS-052**: Missing integrity hashes vs SHA-256 hash-locked requirements.
