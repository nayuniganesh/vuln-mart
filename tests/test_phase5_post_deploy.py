"""Phase 5 tests: Group 3 Live Post-Deploy & Cloud Flaws and strict isolation checks."""

from pathlib import Path

from app.post_deploy_fixtures import security_config_fixture
from tests.conftest import login_admin, login_customer

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_cloud_lab_requires_admin_authentication(client):
    for route in (
        "/admin/cloud-lab",
        "/admin/cloud-lab/security-config",
        "/admin/cloud-lab/missing-headers",
        "/admin/cloud-lab/cors-demo",
        "/admin/cloud-lab/idor/vulnerable/5002",
        "/admin/cloud-lab/ssrf-demo",
        "/admin/cloud-lab/cloud-storage",
    ):
        resp = client.get(route, follow_redirects=False)
        assert resp.status_code == 302
        assert "/admin/login" in resp.headers["Location"]


def test_ds_035_security_misconfiguration_isolated(app, client):
    # Live application config remains hardened
    assert app.config["SESSION_COOKIE_HTTPONLY"] is True
    assert app.config["SESSION_COOKIE_SAMESITE"] == "Lax"
    assert app.debug is False

    login_admin(client)
    resp = client.get("/admin/cloud-lab/security-config")
    assert resp.status_code == 200
    data = resp.get_json()
    assert data["ds_id"] == "DS-035"
    assert data["insecure_fixture"]["DEBUG"] is True
    assert data["insecure_fixture"]["SESSION_COOKIE_HTTPONLY"] is False
    assert data["secure_recommended"]["DEBUG"] is False
    assert data["secure_recommended"]["SESSION_COOKIE_HTTPONLY"] is True


def test_ds_036_missing_security_headers_only_on_demo_route(client):
    required = list(security_config_fixture.REQUIRED_SECURITY_HEADERS.keys())

    # Normal public storefront routes include all 5 security headers
    for public_route in ("/", "/products", "/login"):
        resp = client.get(public_route)
        assert resp.status_code == 200
        for h in required:
            assert h in resp.headers, f"Expected header {h} on normal route {public_route}"

    login_admin(client)
    hardened = client.get("/admin/cloud-lab/secure-headers")
    assert hardened.status_code == 200
    for h in required:
        assert h in hardened.headers

    # Only the dedicated DS-036 route omits the 5 headers
    vulnerable = client.get("/admin/cloud-lab/missing-headers")
    assert vulnerable.status_code == 200
    for h in required:
        assert h not in vulnerable.headers, f"Header {h} should be omitted on DS-036 demo route"


def test_ds_037_cors_misconfiguration_and_remediation(client):
    login_admin(client)

    perm = client.get(
        "/admin/cloud-lab/cors-demo",
        headers={"Origin": "http://localhost:3000"},
    )
    assert perm.status_code == 200
    assert perm.headers.get("Access-Control-Allow-Origin") == "http://localhost:3000"
    assert perm.headers.get("Access-Control-Allow-Credentials") == "false"
    body = perm.get_json()
    assert body["ds_id"] == "DS-037"
    assert "catalog_sample" in body

    # Unapproved origin must not receive permissive CORS headers on secure endpoint
    sec_unapproved = client.get(
        "/admin/cloud-lab/cors-secure",
        headers={"Origin": "https://untrusted.example"},
    )
    assert sec_unapproved.status_code == 200
    assert "Access-Control-Allow-Origin" not in sec_unapproved.headers

    sec_approved = client.get(
        "/admin/cloud-lab/cors-secure",
        headers={"Origin": "http://127.0.0.1:5000"},
    )
    assert sec_approved.headers.get("Access-Control-Allow-Origin") == "http://127.0.0.1:5000"


def test_ds_038_idor_synthetic_records_isolated(client):
    # Verify real customer orders remain strictly isolated (Maya Chen id=2 cannot view Alex's order 1)
    login_customer(client, "maya.chen", "UserDemo#2026")
    assert client.get("/orders/1").status_code == 404
    assert client.get("/api/orders/1").status_code == 403

    # Verify DS-038 synthetic IDOR demo under admin lab
    login_admin(client)
    vuln = client.get("/admin/cloud-lab/idor/vulnerable/5002?demo_user_id=101")
    assert vuln.status_code == 200
    v_data = vuln.get_json()
    assert v_data["ds_id"] == "DS-038"
    assert v_data["authorized_owner"] is False
    assert v_data["record"]["invoice_number"] == "SIM-INV-5002"

    sec_blocked = client.get("/admin/cloud-lab/idor/secure/5002?demo_user_id=101")
    assert sec_blocked.status_code == 403

    sec_owner = client.get("/admin/cloud-lab/idor/secure/5002?demo_user_id=102")
    assert sec_owner.status_code == 200
    assert sec_owner.get_json()["authorized_owner"] is True


def test_ds_039_ssrf_simulated_without_network_calls(client):
    src = (PROJECT_ROOT / "app/post_deploy_fixtures/ssrf_fixture.py").read_text(encoding="utf-8")
    for net_mod in ("import requests", "import urllib", "import httpx", "import socket"):
        assert net_mod not in src

    login_admin(client)
    meta_demo = client.get("/admin/cloud-lab/ssrf-demo?url=http://169.254.169.254/latest/meta-data/")
    assert meta_demo.status_code == 200
    m_data = meta_demo.get_json()
    assert m_data["ds_id"] == "DS-039"
    assert m_data["network_call_made"] is False
    assert m_data["simulated"] is True
    assert m_data["target_classification"] == "simulated_cloud_metadata_target"

    # Secure validator blocks metadata, localhost, private IP, and non-HTTPS URLs
    assert client.get("/admin/cloud-lab/ssrf-secure?url=http://169.254.169.254/latest/meta-data/").status_code == 400
    assert client.get("/admin/cloud-lab/ssrf-secure?url=https://169.254.169.254/latest/meta-data/").status_code == 403
    assert client.get("/admin/cloud-lab/ssrf-secure?url=https://127.0.0.1:5000/admin").status_code == 403
    assert client.get("/admin/cloud-lab/ssrf-secure?url=https://untrusted.example/feed").status_code == 403

    ok = client.get("/admin/cloud-lab/ssrf-secure?url=https://cdn.vulnmart.local/catalog-feed.json")
    assert ok.status_code == 200
    assert ok.get_json()["blocked"] is False


def test_ds_040_cloud_storage_simulated_buckets_isolated(client):
    src = (PROJECT_ROOT / "app/post_deploy_fixtures/cloud_storage_fixture.py").read_text(encoding="utf-8")
    for cloud_sdk in ("import boto3", "import botocore", "azure.storage", "google.cloud.storage"):
        assert cloud_sdk not in src

    login_admin(client)
    listed = client.get("/admin/cloud-lab/cloud-storage?bucket=misconfigured-invoices-bucket")
    assert listed.status_code == 200
    l_data = listed.get_json()
    assert l_data["ds_id"] == "DS-040"
    assert l_data["acl"] == "public-read"
    assert "synthetic_invoice_export.txt" in l_data["objects"]

    obj = client.get(
        "/admin/cloud-lab/cloud-storage/object"
        "?bucket=misconfigured-invoices-bucket&key=synthetic_invoice_export.txt"
    )
    assert obj.status_code == 200
    assert "SIM-EXPORT-9001" in obj.get_json()["content"]

    # Traversal to real project files must be blocked
    escape = client.get(
        "/admin/cloud-lab/cloud-storage/object"
        "?bucket=misconfigured-invoices-bucket&key=../../config.py"
    )
    assert escape.status_code == 403

    # Secure private-ACL enforcement blocks unauthenticated access
    sec = client.get("/admin/cloud-lab/cloud-storage/secure?bucket=misconfigured-invoices-bucket")
    assert sec.status_code == 403


def test_phase5_documentation_and_cloud_lab_ui(client):
    login_admin(client)
    lab_page = client.get("/admin/cloud-lab")
    assert lab_page.status_code == 200
    html = lab_page.get_data(as_text=True)
    for ds_id in ("DS-035", "DS-036", "DS-037", "DS-038", "DS-039", "DS-040"):
        assert ds_id in html

    doc = (PROJECT_ROOT / "docs/PHASE_5_VULNERABILITIES.md").read_text(encoding="utf-8")
    for ds_id in ("DS-035", "DS-036", "DS-037", "DS-038", "DS-039", "DS-040"):
        assert ds_id in doc

    readme = (PROJECT_ROOT / "README.md").read_text(encoding="utf-8")
    assert "Phase 5: Group 3 — Live Post-Deploy & Cloud Flaws — Completed" in readme
