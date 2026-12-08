# Phase 3 Vulnerabilities — Group 1: Secrets & Hardcoded Keys

This document catalogs the six intentional, synthetic secret-management vulnerability fixtures introduced in **Phase 3** of **VulnMart** for educational static security testing.

> **Safety Notice:** All credentials below are strictly synthetic, nonfunctional patterns. No real API keys, live credentials, or external network connections exist in this repository.

---

## Summary Table

| DS ID | Vulnerability Name | Source File Location |
|---|---|---|
| **DS-001** | AWS Access Key | `app/integrations/cloud_storage.py` |
| **DS-002** | OpenAI API Key | `app/integrations/ai_assistant.py` |
| **DS-004** | Stripe Secret Key | `app/payment_config.py` |
| **DS-005** | GitHub Personal Access Token | `app/integrations/github_sync.py` |
| **DS-007** | Database URI with Credentials | `app/fixtures/db_config_fixture.py` |
| **DS-013** | Generic Hardcoded Password | `app/fixtures/auth_config_fixture.py` |

---

## 1. DS-001 — AWS Access Key

- **DS ID:** `DS-001`
- **Vulnerability Name:** Hardcoded AWS Access Key
- **Description:** An AWS IAM Access Key ID (`AKIA...`) and Secret Access Key pair are committed directly as plaintext string literals inside Python source code.
- **Source-Code File Location:** `app/integrations/cloud_storage.py` (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`)
- **Why the Vulnerability Is Dangerous:** Anyone with read access to the source repository, build artifacts, container images, or version-control history can extract the IAM credentials and impersonate the cloud workload—potentially reading, modifying, or deleting S3 buckets, databases, and cloud infrastructure, or incurring unauthorized compute/storage charges.
- **How a Security Scanner Can Identify It:**
  - Regular expression matching for AWS Access Key IDs (`\bAKIA[0-9A-Z]{16}\b` / `(ASIA|AKIA)[A-Z0-9]{16}`).
  - Variable-name heuristics (`AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`) paired with high-entropy 40-character base64-like secret values.
- **Recommended Remediation:**
  - Remove hardcoded keys from source code and purge them from Git history; rotate any exposed keys immediately.
  - Use IAM Roles (EC2 instance profiles, ECS task roles, EKS IRSA, or OIDC federation) or inject secrets at runtime via environment variables / AWS Secrets Manager.

---

## 2. DS-002 — OpenAI API Key

- **DS ID:** `DS-002`
- **Vulnerability Name:** Hardcoded OpenAI API Key
- **Description:** A synthetic OpenAI API secret key (`sk-...`) is stored directly in the AI service configuration module.
- **Source-Code File Location:** `app/integrations/ai_assistant.py` (`OPENAI_API_KEY`)
- **Why the Vulnerability Is Dangerous:** Exposed LLM API keys allow unauthorized third parties to consume paid API quota, access fine-tuned models or organization-scoped files/assistants, and cause unexpected billing spikes or rate-limit exhaustion for the application.
- **How a Security Scanner Can Identify It:**
  - Prefix and pattern matching for OpenAI tokens (`\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b`).
  - Context matching near identifier names like `OPENAI_API_KEY` or `OPENAI_API_BASE`.
- **Recommended Remediation:**
  - Store API keys in a secrets manager or server-side environment variable (`os.environ["OPENAI_API_KEY"]`) rather than source control.
  - Enforce organization spending limits, scoped project keys, and pre-commit secret-scanning hooks.

---

## 3. DS-004 — Stripe Secret Key

- **DS ID:** `DS-004`
- **Vulnerability Name:** Hardcoded Stripe Secret Key
- **Description:** Synthetic Stripe secret (`sk_live_...`) and webhook signing secret (`whsec_...`) literals are embedded in the dummy payment configuration module.
- **Source-Code File Location:** `app/payment_config.py` (`STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET`)
- **Why the Vulnerability Is Dangerous:** A leaked Stripe secret key grants API privileges to view customer payment metadata, issue refunds, create charges, alter payouts, or forge webhook verification signatures if `whsec_` is also exposed.
- **How a Security Scanner Can Identify It:**
  - Token-prefix regex matching for Stripe keys (`\bsk_(?:live|test)_[0-9A-Za-z]{24,}\b` and `\bwhsec_[0-9A-Za-z]{24,}\b`).
  - Assignment inspection on payment configuration variables (`STRIPE_SECRET_KEY`).
- **Recommended Remediation:**
  - Load payment provider keys exclusively from encrypted secret vaults or runtime environment configuration.
  - Rotate compromised keys immediately in the Stripe Dashboard and restrict key permissions using restricted API keys where possible.

---

## 4. DS-005 — GitHub Personal Access Token

- **DS ID:** `DS-005`
- **Vulnerability Name:** Hardcoded GitHub Personal Access Token (PAT)
- **Description:** A synthetic GitHub classic Personal Access Token (`ghp_...`) is hardcoded in the developer integration configuration module.
- **Source-Code File Location:** `app/integrations/github_sync.py` (`GITHUB_PERSONAL_ACCESS_TOKEN`)
- **Why the Vulnerability Is Dangerous:** Compromised GitHub PATs can expose private repositories, enable unauthorized code pushes or supply-chain tampering, leak CI/CD secrets, and compromise organizational intellectual property.
- **How a Security Scanner Can Identify It:**
  - Exact prefix and length matching for GitHub token formats (`\bghp_[A-Za-z0-9]{36}\b`, as well as `gho_`, `ghu_`, `ghs_`, `github_pat_`).
  - Variable-name inspection (`GITHUB_PERSONAL_ACCESS_TOKEN`, `GITHUB_TOKEN`).
- **Recommended Remediation:**
  - Revoke exposed tokens immediately and replace PATs with short-lived GitHub App installation tokens or OIDC-based CI authentication.
  - Inject required tokens at runtime from secure secret stores and enable GitHub Push Protection.

---

## 5. DS-007 — Database URI with Credentials

- **DS ID:** `DS-007`
- **Vulnerability Name:** Database Connection URI with Embedded Credentials
- **Description:** Database connection strings containing plaintext usernames and passwords (`postgresql://user:password@host:port/db` and `mysql://user:password@host:port/db`) are hardcoded inside a configuration fixture.
- **Source-Code File Location:** `app/fixtures/db_config_fixture.py` (`PRIMARY_ANALYTICS_DATABASE_URI`, `READ_REPLICA_MYSQL_URI`)
- **Why the Vulnerability Is Dangerous:** Hardcoded connection URIs reveal database hosts, ports, usernames, and plaintext passwords in a single string. Attackers with access to source code or logs can directly connect to databases, exfiltrate customer data, or tamper with records.
- **How a Security Scanner Can Identify It:**
  - URI regex matching for schemes followed by `username:password@host` (`(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis)://[^:\s]+:[^@\s]+@[^\s]+`).
  - Static inspection of configuration constants containing `_URI` or `DATABASE_URL`.
- **Recommended Remediation:**
  - Supply database connection URIs via environment variables or secret-management services at deployment time.
  - Prefer IAM database authentication or managed rotating credentials, and never log full connection strings.

---

## 6. DS-013 — Generic Hardcoded Password

- **DS ID:** `DS-013`
- **Vulnerability Name:** Generic Hardcoded Password
- **Description:** Plaintext service and support account passwords are assigned directly to Python constants inside an authentication configuration fixture.
- **Source-Code File Location:** `app/fixtures/auth_config_fixture.py` (`INTERNAL_SERVICE_PASSWORD`, `DEFAULT_SUPPORT_PASSWORD`)
- **Why the Vulnerability Is Dangerous:** Hardcoded passwords are shared across deployments, cannot be rotated without a code change and redeployment, persist indefinitely in source-control history, and allow trivial unauthorized account access once discovered.
- **How a Security Scanner Can Identify It:**
  - AST and regex rules flagging string literal assignments to credential-named variables (`(?i)(password|passwd|pwd|secret)\s*=\s*["'][^"']+["']`).
  - Entropy and keyword checks distinguishing real string literals from environment lookups (`os.environ.get`).
- **Recommended Remediation:**
  - Eliminate default or hardcoded passwords in source code; require runtime provisioning via environment variables, secrets managers, or per-environment installation prompts.
  - Enforce password rotation, salted hashing (`Werkzeug` / `Argon2` / `bcrypt`), and least-privilege service accounts.
