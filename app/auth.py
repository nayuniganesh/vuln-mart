"""Authentication, authorization, and CSRF protection utilities."""

import hmac
import secrets
from functools import wraps
from urllib.parse import urljoin, urlparse

from flask import abort, flash, g, jsonify, redirect, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from app.db import get_db


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using Werkzeug's salted PBKDF2/scrypt hashing."""
    return generate_password_hash(plain_password)


def verify_password(password_hash: str, plain_password: str) -> bool:
    """Verify a plaintext password against a stored password hash."""
    if not password_hash or not plain_password:
        return False
    return check_password_hash(password_hash, plain_password)


def get_csrf_token() -> str:
    """Retrieve or generate a per-session CSRF token."""
    token = session.get("_csrf_token")
    if not token:
        token = secrets.token_hex(32)
        session["_csrf_token"] = token
    return token


def validate_csrf() -> None:
    """Validate the submitted CSRF token for state-changing requests."""
    session_token = session.get("_csrf_token", "")
    form_token = request.form.get("csrf_token", "")
    header_token = request.headers.get("X-CSRF-Token", "")
    json_token = ""
    if not form_token and not header_token and request.is_json:
        json_data = request.get_json(silent=True) or {}
        if isinstance(json_data, dict):
            json_token = str(json_data.get("csrf_token", ""))

    submitted = form_token or header_token or json_token
    if not session_token or not submitted or not hmac.compare_digest(session_token, submitted):
        abort(403, description="Invalid or missing security token. Please refresh and try again.")


def is_safe_redirect_url(target: str) -> bool:
    """Ensure redirect targets stay within the same host and HTTP/HTTPS scheme."""
    if not target:
        return False
    ref_url = urlparse(request.host_url)
    test_url = urlparse(urljoin(request.host_url, target))
    return test_url.scheme in ("http", "https") and ref_url.netloc == test_url.netloc


def load_logged_in_accounts() -> None:
    """Load current customer and admin records onto Flask's `g` object."""
    db = get_db()

    user_id = session.get("user_id")
    if user_id is not None:
        user = db.execute(
            """
            SELECT id, full_name, username, email, phone, shipping_address,
                   profile_picture, is_active, created_at
            FROM users
            WHERE id = ? AND is_active = 1
            """,
            (user_id,),
        ).fetchone()
        if user is None:
            session.pop("user_id", None)
        g.current_user = user
    else:
        g.current_user = None

    admin_id = session.get("admin_id")
    if admin_id is not None:
        admin = db.execute(
            """
            SELECT id, full_name, username, email, role, is_active, created_at, last_login_at
            FROM admins
            WHERE id = ? AND is_active = 1
            """,
            (admin_id,),
        ).fetchone()
        if admin is None:
            session.pop("admin_id", None)
        g.current_admin = admin
    else:
        g.current_admin = None


def _safe_next_target() -> str | None:
    """Return a safe post-login redirect target without redirecting back to POST-only endpoints."""
    if request.method == "GET":
        return request.path
    candidate = request.form.get("next", "").strip()
    if candidate and is_safe_redirect_url(candidate):
        return candidate
    return None


def login_required(view):
    """Require an authenticated customer account to access the route."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.get("current_user") is None:
            flash("Please sign in to access your account.", "warning")
            next_target = _safe_next_target()
            if next_target:
                return redirect(url_for("auth.login", next=next_target))
            return redirect(url_for("auth.login"))
        return view(*args, **kwargs)

    return wrapped_view


def admin_required(view):
    """Require an authenticated administrator account to access the route."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.get("current_admin") is None:
            flash("Administrator sign-in is required to access that area.", "warning")
            next_target = _safe_next_target()
            if next_target:
                return redirect(url_for("admin.login", next=next_target))
            return redirect(url_for("admin.login"))
        return view(*args, **kwargs)

    return wrapped_view


def api_login_required(view):
    """Require an authenticated customer (or admin) session for REST API endpoints."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.get("current_user") is None and g.get("current_admin") is None:
            return jsonify({"error": "Authentication required."}), 401
        return view(*args, **kwargs)

    return wrapped_view


def api_customer_required(view):
    """Require an authenticated customer session for customer-specific REST API endpoints."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.get("current_user") is None:
            return jsonify({"error": "Customer authentication required."}), 401
        return view(*args, **kwargs)

    return wrapped_view


def api_admin_required(view):
    """Require an authenticated administrator session for admin REST API endpoints."""

    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if g.get("current_admin") is None:
            return jsonify({"error": "Administrator privileges required."}), 403
        return view(*args, **kwargs)

    return wrapped_view
