"""Phase 6 tests: Group 4 API Logic & SCA Package Flaw demonstrations."""

import importlib.metadata
import json
from pathlib import Path

from app.api_fixtures.resource_consumption_fixture import reset_rate_limit_buckets
from tests.conftest import login_admin, login_customer

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_api_lab_requires_admin_privileges(client):
    assert client.get("/admin/api-lab/bola/vulnerable/accounts/8002").status_code == 403
    login_customer(client)
    assert client.get("/admin/api-lab/bola/vulnerable/accounts/8002").status_code == 403


def test_ds_041_bola_synthetic_wallets(client):
    login_admin(client)
    vuln = client.get("/admin/api-lab/bola/vulnerable/accounts/8002?acting_user_id=201")
    assert vuln.status_code == 200
    v_data = vuln.get_json()
    assert v_data["ds_id"] == "DS-041"
    assert v_data["authorized_owner"] is False
    assert v_data["account"]["owner_user_id"] == 202

    sec_denied = client.get("/admin/api-lab/bola/secure/accounts/8002?acting_user_id=201")
    assert sec_denied.status_code == 403

    sec_owner = client.get("/admin/api-lab/bola/secure/accounts/8001?acting_user_id=201")
    assert sec_owner.status_code == 200
    assert sec_owner.get_json()["authorized_owner"] is True


def test_ds_042_bfla_role_enforcement(client):
    csrf_a = login_admin(client)
    vuln = client.post(
        "/admin/api-lab/bfla/vulnerable/promo-override",
        json={"acting_role": "customer", "discount_percent": 35},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert vuln.status_code == 200
    assert vuln.get_json()["promo_settings"]["discount_percent"] == 35

    sec_denied = client.post(
        "/admin/api-lab/bfla/secure/promo-override",
        json={"acting_role": "customer", "discount_percent": 35},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert sec_denied.status_code == 403

    sec_admin = client.post(
        "/admin/api-lab/bfla/secure/promo-override",
        json={"acting_role": "admin", "discount_percent": 15},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert sec_admin.status_code == 200
    assert sec_admin.get_json()["promo_settings"]["discount_percent"] == 15


def test_ds_043_broken_authentication_synthetic_tokens(client):
    csrf_a = login_admin(client)
    tokens_resp = client.get("/admin/api-lab/auth/demo-tokens")
    assert tokens_resp.status_code == 200
    tokens = tokens_resp.get_json()["tokens"]

    # Vulnerable endpoint accepts unsigned alg=none and expired synthetic tokens
    v_none = client.post(
        "/admin/api-lab/auth/vulnerable-verify",
        json={"token": tokens["unsigned_alg_none_token"]},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert v_none.status_code == 200
    assert v_none.get_json()["authenticated"] is True

    v_exp = client.post(
        "/admin/api-lab/auth/vulnerable-verify",
        json={"token": tokens["expired_token"]},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert v_exp.status_code == 200

    # Secure endpoint rejects unsigned and expired tokens, accepts only valid HS256
    s_none = client.post(
        "/admin/api-lab/auth/secure-verify",
        json={"token": tokens["unsigned_alg_none_token"]},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert s_none.status_code == 401

    s_exp = client.post(
        "/admin/api-lab/auth/secure-verify",
        json={"token": tokens["expired_token"]},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert s_exp.status_code == 401

    s_valid = client.post(
        "/admin/api-lab/auth/secure-verify",
        json={"token": tokens["valid_token"]},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert s_valid.status_code == 200
    assert s_valid.get_json()["authenticated"] is True


def test_ds_044_resource_consumption_limits(client):
    reset_rate_limit_buckets()
    login_admin(client)

    vuln = client.get("/admin/api-lab/resources/vulnerable/items?limit=100")
    assert vuln.status_code == 200
    assert vuln.get_json()["rate_limit_enforced"] is False

    # Bounded 6-request check: 5 allowed, 6th hits 429 rate limit
    for idx in range(5):
        ok = client.get("/admin/api-lab/resources/secure/items?limit=5&client_key=pytest-client")
        assert ok.status_code == 200, f"Request {idx + 1} unexpectedly failed"

    limited = client.get("/admin/api-lab/resources/secure/items?limit=5&client_key=pytest-client")
    assert limited.status_code == 429
    assert "Retry-After" in limited.headers

    # Page size cap enforcement using a fresh client key
    oversized = client.get("/admin/api-lab/resources/secure/items?limit=50&client_key=pytest-size")
    assert oversized.status_code == 400


def test_ds_045_improper_inventory_management(client):
    login_admin(client)

    v2 = client.get("/admin/api-lab/inventory/v2/products")
    assert v2.status_code == 200
    assert v2.headers.get("API-Version") == "v2"

    v1_beta = client.get("/admin/api-lab/inventory/v1-beta/debug-catalog")
    assert v1_beta.status_code == 200
    assert "internal_cost_estimate" in v1_beta.get_json()["products"][0]

    v1_retired = client.get("/admin/api-lab/inventory/v1/products")
    assert v1_retired.status_code == 410
    assert v1_retired.headers.get("Deprecation") == "true"
    assert "Sunset" in v1_retired.headers


def test_ds_046_mass_assignment_protection(client):
    csrf_a = login_admin(client)

    vuln = client.post(
        "/admin/api-lab/mass-assignment/vulnerable/profile",
        json={"display_name": "Alex", "role": "admin", "is_verified": True},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert vuln.status_code == 200
    assert vuln.get_json()["profile"]["role"] == "admin"

    # Secure endpoint rejects attempts to overwrite protected fields
    sec_blocked = client.post(
        "/admin/api-lab/mass-assignment/secure/profile",
        json={"display_name": "Alex", "role": "admin", "is_verified": True},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert sec_blocked.status_code == 400
    assert sec_blocked.get_json()["profile"]["role"] == "customer"
    assert "role" in sec_blocked.get_json()["rejected_fields"]

    # Allowlisted fields update cleanly
    sec_ok = client.post(
        "/admin/api-lab/mass-assignment/secure/profile",
        json={"display_name": "Alex Updated", "bio": "Verified buyer"},
        headers={"X-CSRF-Token": csrf_a},
    )
    assert sec_ok.status_code == 200
    assert sec_ok.get_json()["profile"]["display_name"] == "Alex Updated"
    assert sec_ok.get_json()["profile"]["role"] == "customer"


def test_phase6_sca_demonstration_files_isolated_and_active_deps_unchanged():
    sca_dir = PROJECT_ROOT / "sca_demo"
    expected_files = [
        sca_dir / "README.md",
        sca_dir / "requirements-demo.txt",
        sca_dir / "requirements-unpinned.txt",
        sca_dir / "requirements-pinned.txt",
        sca_dir / "requirements-no-hashes.txt",
        sca_dir / "requirements-hashed.txt",
        sca_dir / "dependency_examples/pip_insecure_source.conf",
        sca_dir / "dependency_examples/pip_secure_source.conf",
        sca_dir / "dependency_examples/dependency_confusion_demo.md",
        sca_dir / "dependency_examples/transitive_tree_demo.json",
    ]
    for fpath in expected_files:
        assert fpath.is_file(), f"Missing SCA demonstration file: {fpath}"

    # Verify transitive tree fixture JSON is valid and describes DS-051
    tree = json.loads((sca_dir / "dependency_examples/transitive_tree_demo.json").read_text(encoding="utf-8"))
    assert tree["ds_id"] == "DS-051"

    # Verify active runtime dependencies were NOT downgraded to vulnerable versions
    flask_ver = importlib.metadata.version("Flask")
    assert flask_ver.startswith("3."), f"Unexpected active Flask version: {flask_ver}"

    active_reqs = (PROJECT_ROOT / "requirements.txt").read_text(encoding="utf-8")
    assert "Flask>=3.0.0" in active_reqs

    # Verify docs and README
    api_doc = (PROJECT_ROOT / "docs/PHASE_6_API_VULNERABILITIES.md").read_text(encoding="utf-8")
    for ds_id in ("DS-041", "DS-042", "DS-043", "DS-044", "DS-045", "DS-046"):
        assert ds_id in api_doc

    sca_doc = (PROJECT_ROOT / "docs/PHASE_6_SCA_VULNERABILITIES.md").read_text(encoding="utf-8")
    for ds_id in ("DS-047", "DS-048", "DS-049", "DS-050", "DS-051", "DS-052"):
        assert ds_id in sca_doc

    readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    assert "Phase 6: Group 4 — API Logic & SCA Package Flaws — Completed" in readme
