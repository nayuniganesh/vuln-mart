"""Phase 4 tests: Group 2 SAST Static Code Flaws & strict runtime isolation."""

import io
from pathlib import Path

import pytest

from app.sast_fixtures import (
    code_injection_demo,
    command_injection_demo,
    dom_xss_demo,
    path_traversal_demo,
    sql_injection_demo,
    unrestricted_upload_demo,
)
from tests.conftest import login_admin

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_ds_015_sql_injection_fixture_isolated_from_production_db(client):
    # Static pattern present
    src = (PROJECT_ROOT / "app/sast_fixtures/sql_injection_demo.py").read_text(encoding="utf-8")
    assert "DS-015" in src
    assert "f\"" in src or "FROM demo_products WHERE name LIKE '%{search_term}%'" in src

    # Normal search vs SQLi tautology on isolated in-memory DB
    normal = sql_injection_demo.unsafe_demo_product_search("AeroPulse")
    assert len(normal["results"]) == 1

    injected = sql_injection_demo.unsafe_demo_product_search("%' OR '1'='1")
    assert len(injected["results"]) == 4
    assert injected["isolated_db"] == "in-memory-synthetic-catalog"

    # Admin-only demo route blocked for public users
    assert client.get("/admin/sast-lab/product-search", follow_redirects=False).status_code == 302
    login_admin(client)
    resp = client.get("/admin/sast-lab/product-search?q=AeroPulse")
    assert resp.status_code == 200
    assert resp.get_json()["ds_id"] == "DS-015"


def test_ds_017_command_injection_fixture_never_executes_on_host(client):
    src = (PROJECT_ROOT / "app/sast_fixtures/command_injection_demo.py").read_text(encoding="utf-8")
    assert "DS-017" in src
    assert "shell=True" in src

    res = command_injection_demo.unsafe_diagnostic_ping("127.0.0.1; whoami")
    assert res["ds_id"] == "DS-017"
    assert res["executed_on_host"] is False
    assert res["simulated"] is True
    assert res["injection_pattern_detected"] is True

    login_admin(client)
    resp = client.get("/admin/sast-lab/diagnostic-ping?host=localhost")
    assert resp.status_code == 200
    assert resp.get_json()["executed_on_host"] is False


def test_ds_018_code_injection_fixture_blocks_arbitrary_code(client):
    src = (PROJECT_ROOT / "app/sast_fixtures/code_injection_demo.py").read_text(encoding="utf-8")
    assert "DS-018" in src
    assert "eval(" in src

    valid = code_injection_demo.unsafe_discount_calculator("100 * 0.85")
    assert valid["executed_eval"] is False
    assert valid["result"] == 85.0

    malicious = code_injection_demo.unsafe_discount_calculator("__import__('os').system('echo pwned')")
    assert malicious["executed_eval"] is False
    assert malicious["blocked_code_injection"] is True
    assert malicious["result"] is None

    login_admin(client)
    resp = client.get("/admin/sast-lab/discount-calc?expr=50%2B25")
    assert resp.status_code == 200
    assert resp.get_json()["result"] == 75.0


def test_ds_021_dom_react_xss_fixture_not_exposed_to_public(client):
    js_src = (PROJECT_ROOT / "static/js/fixtures/review_xss_fixture.js").read_text(encoding="utf-8")
    assert "DS-021" in js_src
    assert ".innerHTML =" in js_src
    assert "dangerouslySetInnerHTML" in js_src

    # Public pages must never load the XSS fixture script
    for public_route in ("/", "/products", "/product/1"):
        html = client.get(public_route).get_data(as_text=True)
        assert "review_xss_fixture.js" not in html

    info = dom_xss_demo.inspect_review_xss_fixture("<img src=x onerror=alert(1)>")
    assert info["exposed_to_public_users"] is False
    assert info["executed_javascript"] is False
    assert info["contains_innerhtml_sink"] is True
    assert info["contains_react_dangerously_set_inner_html"] is True

    assert client.get("/admin/sast-lab/review-xss-fixture", follow_redirects=False).status_code == 302
    login_admin(client)
    assert client.get("/admin/sast-lab/review-xss-fixture").status_code == 200


def test_ds_022_path_traversal_stays_strictly_within_synthetic_sandbox(client):
    src = (PROJECT_ROOT / "app/sast_fixtures/path_traversal_demo.py").read_text(encoding="utf-8")
    assert "DS-022" in src
    assert "os.path.join" in src

    normal = path_traversal_demo.unsafe_demo_file_read("warranty_guide.txt")
    assert normal["traversed_out_of_public_docs"] is False

    # Demonstrates traversal inside synthetic sandbox_files/ only
    traversed = path_traversal_demo.unsafe_demo_file_read("../internal_fixture/synthetic_internal_note.txt")
    assert traversed["traversed_out_of_public_docs"] is True
    assert "DS-022 Synthetic Internal Fixture File" in traversed["content"]

    # Escaping outside SANDBOX_ROOT to real app files or host paths must be blocked
    with pytest.raises(PermissionError):
        path_traversal_demo.unsafe_demo_file_read("../../config.py")
    with pytest.raises(PermissionError):
        path_traversal_demo.unsafe_demo_file_read("../../../database/vulnmart.db")

    login_admin(client)
    blocked = client.get("/admin/sast-lab/download-fixture?file=../../config.py")
    assert blocked.status_code == 403


def test_ds_034_unrestricted_upload_isolated_and_cannot_overwrite_app(client, tmp_path, monkeypatch):
    src = (PROJECT_ROOT / "app/sast_fixtures/unrestricted_upload_demo.py").read_text(encoding="utf-8")
    assert "DS-034" in src

    isolated_dir = tmp_path / "sandbox_uploads"
    monkeypatch.setattr(unrestricted_upload_demo, "SANDBOX_UPLOAD_DIR", isolated_dir.resolve())

    csrf_a = login_admin(client)
    sample_html = (
        PROJECT_ROOT / "app/sast_fixtures/sample_upload_inputs/synthetic_untrusted_note.html"
    ).read_bytes()

    # Attempted traversal filename is stripped to basename inside isolated_dir
    resp = client.post(
        "/admin/sast-lab/upload-fixture",
        data={
            "csrf_token": csrf_a,
            "file": (io.BytesIO(sample_html), "../../app/config.py"),
        },
        content_type="multipart/form-data",
    )
    assert resp.status_code == 201
    payload = resp.get_json()
    assert payload["ds_id"] == "DS-034"
    assert payload["validated_file_type"] is False
    assert payload["executable"] is False
    assert payload["saved_filename"] == "config.py"
    assert (isolated_dir / "config.py").is_file()
    # Confirm real app/config.py was not touched
    assert "class Config" in (PROJECT_ROOT / "app/config.py").read_text(encoding="utf-8")


def test_phase4_documentation_complete():
    doc = (PROJECT_ROOT / "docs/PHASE_4_VULNERABILITIES.md").read_text(encoding="utf-8")
    for ds_id in ("DS-015", "DS-017", "DS-018", "DS-021", "DS-022", "DS-034"):
        assert ds_id in doc
