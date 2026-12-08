"""Phase 7 integration, security boundary, migration, quality, and bounded stability tests."""

import ast
import contextlib
import re
import sqlite3
import time
from pathlib import Path

from app import create_app
from tests.conftest import extract_csrf, login_customer

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_blueprints_routes_no_conflicts_and_templates_valid(app):
    expected_blueprints = {
        "main",
        "auth",
        "user",
        "cart",
        "orders",
        "reviews",
        "uploads",
        "admin",
        "api",
        "sast_demos",
        "post_deploy_demos",
        "api_demos",
    }
    assert expected_blueprints.issubset(set(app.blueprints.keys()))

    rules = list(app.url_map.iter_rules())
    seen: dict[tuple[str, str], str] = {}
    for rule in rules:
        for method in rule.methods or set():
            if method in ("HEAD", "OPTIONS"):
                continue
            key = (rule.rule, method)
            if key in seen:
                assert seen[key] == rule.endpoint, f"Conflicting route {key}"
            seen[key] = rule.endpoint

    endpoints = {rule.endpoint for rule in rules}
    for html_file in (PROJECT_ROOT / "templates").rglob("*.html"):
        text = html_file.read_text(encoding="utf-8")
        for ep in re.findall(r"url_for\(\s*'([^']+)'", text):
            assert ep in endpoints, f"Broken url_for('{ep}') in {html_file}"
        for st in re.findall(r"url_for\(\s*'static'\s*,\s*filename\s*=\s*'([^']+)'", text):
            assert (PROJECT_ROOT / "static" / st).is_file(), f"Missing static file {st}"


def test_phase1_to_phase2_non_destructive_db_migration(tmp_path):
    legacy_db = tmp_path / "legacy_phase1.db"
    with contextlib.closing(sqlite3.connect(str(legacy_db))) as conn:
        conn.executescript(
            """
            CREATE TABLE users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                phone TEXT DEFAULT '',
                shipping_address TEXT DEFAULT '',
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            INSERT INTO users (full_name, username, email, password_hash)
            VALUES ('Legacy User', 'legacy.user', 'legacy@example.com', 'scrypt:fakehash');
            """
        )
        conn.commit()

    create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": legacy_db,
            "UPLOAD_FOLDER": tmp_path / "uploads",
        }
    )

    with contextlib.closing(sqlite3.connect(str(legacy_db))) as conn:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()}
        assert "profile_picture" in cols
        preserved = conn.execute(
            "SELECT full_name FROM users WHERE username = 'legacy.user'"
        ).fetchone()
        assert preserved is not None and preserved[0] == "Legacy User"
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
        }
        assert {"cart", "cart_items", "orders", "order_items", "payments", "reviews", "uploads"}.issubset(
            tables
        )


def test_unauthenticated_add_to_cart_post_redirect_does_not_405(client):
    home = client.get("/")
    csrf = extract_csrf(home.get_data(as_text=True))

    # Clicking Add to Cart while signed out redirects to /login?next=/products (never /login?next=/cart/add)
    add_res = client.post(
        "/cart/add",
        data={"csrf_token": csrf, "product_id": "1", "quantity": "1", "next": "/products"},
        follow_redirects=False,
    )
    assert add_res.status_code == 302
    assert "/login" in add_res.headers["Location"]
    assert "/cart/add" not in add_res.headers["Location"]

    # Following the redirect chain through login must succeed with 200 OK
    login_page = client.get(add_res.headers["Location"])
    csrf_login = extract_csrf(login_page.get_data(as_text=True))
    logged_in = client.post(
        add_res.headers["Location"],
        data={"csrf_token": csrf_login, "identifier": "alex.rivera", "password": "UserDemo#2026"},
        follow_redirects=True,
    )
    assert logged_in.status_code == 200


def test_security_boundaries_csrf_auth_and_error_responses(client):
    # CSRF enforcement on POST forms and JSON APIs
    assert client.post("/login", data={"identifier": "alex.rivera", "password": "UserDemo#2026"}).status_code == 403
    assert client.post("/api/cart/add", json={"product_id": 1, "quantity": 1}).status_code == 403

    # Regular customer cannot access admin, SAST lab, cloud lab, or API lab endpoints
    csrf = login_customer(client)
    assert client.get("/admin/dashboard", follow_redirects=False).status_code == 302
    assert client.get("/admin/sast-lab/product-search", follow_redirects=False).status_code == 302
    assert client.get("/admin/cloud-lab/security-config", follow_redirects=False).status_code == 302
    assert client.get("/admin/api-lab/bola/vulnerable/accounts/8002").status_code == 403

    # Consistent HTML and JSON error responses
    assert client.get("/nonexistent-page-xyz").status_code == 404
    api_404 = client.get("/api/products/999999")
    assert api_404.status_code == 404
    assert "error" in api_404.get_json()

    api_405 = client.put("/api/products", headers={"X-CSRF-Token": csrf})
    assert api_405.status_code == 405
    assert "error" in api_405.get_json()


def test_static_python_syntax_and_no_unused_imports():
    py_files = [
        p
        for p in sorted(PROJECT_ROOT.rglob("*.py"))
        if ".venv" not in p.parts and "__pycache__" not in p.parts
    ]
    for py_file in py_files:
        src = py_file.read_text(encoding="utf-8")
        tree = ast.parse(src, filename=str(py_file))
        used_names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
        if py_file.name != "__init__.py":
            for node in tree.body:
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        bound = alias.asname or alias.name.split(".")[0]
                        assert bound in used_names, f"Unused import {bound} in {py_file}"
                elif isinstance(node, ast.ImportFrom):
                    for alias in node.names:
                        if alias.name != "*":
                            bound = alias.asname or alias.name
                            assert bound in used_names, f"Unused import {bound} in {py_file}"


def test_bounded_startup_and_endpoint_response_stability(tmp_path):
    t0 = time.perf_counter()
    test_app = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": tmp_path / "perf.db",
            "UPLOAD_FOLDER": tmp_path / "uploads",
        }
    )
    startup_elapsed = time.perf_counter() - t0
    assert startup_elapsed < 3.0, f"App startup took too long: {startup_elapsed:.2f}s"

    c = test_app.test_client()
    for _ in range(5):
        t_req = time.perf_counter()
        for path in ("/", "/products", "/api/products", "/api/categories"):
            r = c.get(path)
            assert r.status_code == 200
        assert (time.perf_counter() - t_req) < 2.0
