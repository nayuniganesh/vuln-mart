"""Shared pytest fixtures for VulnMart automated test suites."""

import re
import sys
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app import create_app


def extract_csrf(html: str) -> str:
    """Extract the hidden CSRF token from an HTML response."""
    match = re.search(r'name="csrf_token"\s+value="([^"]+)"', html)
    assert match, "CSRF token not found in HTML response"
    return match.group(1)


@pytest.fixture()
def app(tmp_path):
    """Create an isolated Flask app instance backed by a temporary SQLite DB."""
    db_path = tmp_path / "test_vulnmart.db"
    upload_dir = tmp_path / "uploads"
    application = create_app(
        {
            "TESTING": True,
            "DATABASE_PATH": db_path,
            "UPLOAD_FOLDER": upload_dir,
        }
    )
    yield application


@pytest.fixture()
def client(app):
    """Return a Flask test client bound to the isolated test application."""
    return app.test_client()


def login_customer(client, identifier: str = "alex.rivera", password: str = "UserDemo#2026") -> str:
    """Sign in as a customer and return the active CSRF token."""
    page = client.get("/login")
    csrf = extract_csrf(page.get_data(as_text=True))
    resp = client.post(
        "/login",
        data={"csrf_token": csrf, "identifier": identifier, "password": password},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    return extract_csrf(resp.get_data(as_text=True))


def login_admin(client, identifier: str = "storeadmin", password: str = "AdminDemo#2026") -> str:
    """Sign in as an administrator and return the active CSRF token."""
    page = client.get("/admin/login")
    csrf = extract_csrf(page.get_data(as_text=True))
    resp = client.post(
        "/admin/login",
        data={"csrf_token": csrf, "identifier": identifier, "password": password},
        follow_redirects=True,
    )
    assert resp.status_code == 200
    return extract_csrf(resp.get_data(as_text=True))
