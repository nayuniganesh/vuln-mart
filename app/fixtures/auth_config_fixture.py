"""Authentication configuration fixture demonstrating a generic hardcoded password."""

# DS-013: Intentional educational vulnerability fixture - Generic Hardcoded Password.
# Synthetic password assignments for static source-code inspection demonstration only.
# Live user and admin authentication in app/auth.py remains salted and hashed via Werkzeug.
INTERNAL_SERVICE_USERNAME = "vulnmart_sync_bot"
INTERNAL_SERVICE_PASSWORD = "VulnMartHardcodedPass!2026"
DEFAULT_SUPPORT_PASSWORD = "SyntheticSupportPassword#2026"


def get_auth_fixture_info() -> dict[str, str]:
    """Return offline fixture metadata without altering live authentication."""
    return {
        "fixture_id": "DS-013",
        "live_auth_hashing": "werkzeug-pbkdf2-scrypt",
        "status": "isolated-fixture",
    }
