"""Flask application factory for VulnMart."""

from datetime import datetime
from pathlib import Path
from flask import Flask, g, jsonify, render_template, request

from app.auth import get_csrf_token, load_logged_in_accounts, validate_csrf
from app.config import Config
from app.db import close_db, ensure_database_initialized, get_db
from app.post_deploy_fixtures.security_config_fixture import REQUIRED_SECURITY_HEADERS
from app.routes import register_blueprints


def create_app(test_config: dict | None = None) -> Flask:
    """Create, configure, and initialize the VulnMart Flask application."""
    app = Flask(
        __name__,
        template_folder="../templates",
        static_folder="../static",
    )
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    # Ensure upload directories exist
    upload_root = Path(app.config["UPLOAD_FOLDER"])
    (upload_root / "profile_pictures").mkdir(parents=True, exist_ok=True)
    (upload_root / "documents").mkdir(parents=True, exist_ok=True)

    # Ensure database schema, migrations, and initial synthetic seed data exist
    ensure_database_initialized(
        app.config["DATABASE_PATH"],
        app.config["SCHEMA_PATH"],
    )

    # Register teardown and per-request hooks
    app.teardown_appcontext(close_db)

    @app.before_request
    def before_request_hook():
        load_logged_in_accounts()
        # Enforce CSRF validation on every state-changing request
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            validate_csrf()

    @app.context_processor
    def inject_global_template_vars():
        """Expose navigation categories, cart badge count, CSRF helper, and active accounts."""
        db = get_db()
        nav_categories = db.execute(
            "SELECT id, name, slug, icon_class FROM categories ORDER BY name ASC"
        ).fetchall()

        cart_count = 0
        current_user = g.get("current_user")
        if current_user is not None:
            row = db.execute(
                """
                SELECT COALESCE(SUM(ci.quantity), 0) AS total_qty
                FROM cart c
                JOIN cart_items ci ON ci.cart_id = c.id
                WHERE c.user_id = ?
                """,
                (current_user["id"],),
            ).fetchone()
            if row is not None:
                cart_count = int(row["total_qty"])

        return {
            "app_name": app.config.get("APP_NAME", "VulnMart"),
            "current_user": current_user,
            "current_admin": g.get("current_admin"),
            "nav_categories": nav_categories,
            "cart_count": cart_count,
            "csrf_token": get_csrf_token,
            "current_year": datetime.now().year,
        }

    # Register modular route blueprints
    register_blueprints(app)

    @app.after_request
    def apply_security_headers(response):
        """
        Apply hardened HTTP security headers to all normal VulnMart routes.
        DS-036 intentionally omits these headers only on /admin/cloud-lab/missing-headers.
        """
        if request.path == "/admin/cloud-lab/missing-headers":
            for header_name in REQUIRED_SECURITY_HEADERS:
                response.headers.pop(header_name, None)
            return response

        for header_name, header_value in REQUIRED_SECURITY_HEADERS.items():
            response.headers.setdefault(header_name, header_value)
        return response

    def _error_response(code: int, title: str, message: str):
        if request.path.startswith("/api/") or request.path.startswith("/admin/api-lab/"):
            return jsonify({"error": message, "status": code}), code
        return render_template("errors/error.html", code=code, title=title, message=message), code

    @app.errorhandler(400)
    def bad_request(error):
        return _error_response(
            400,
            "Bad Request",
            getattr(error, "description", "The request could not be understood."),
        )

    @app.errorhandler(403)
    def forbidden(error):
        return _error_response(
            403,
            "Action Blocked",
            getattr(error, "description", "You do not have permission to perform this action."),
        )

    @app.errorhandler(404)
    def not_found(error):
        return _error_response(
            404,
            "Page Not Found",
            "The page or resource you requested could not be found.",
        )

    @app.errorhandler(405)
    def method_not_allowed(error):
        return _error_response(
            405,
            "Method Not Allowed",
            "The HTTP method is not supported for this endpoint.",
        )

    @app.errorhandler(413)
    def payload_too_large(error):
        return _error_response(
            413,
            "File Too Large",
            "The uploaded file exceeds the maximum allowed request size.",
        )

    @app.errorhandler(500)
    def internal_error(error):
        return _error_response(
            500,
            "Something Went Wrong",
            "An unexpected error occurred while processing your request.",
        )

    return app
