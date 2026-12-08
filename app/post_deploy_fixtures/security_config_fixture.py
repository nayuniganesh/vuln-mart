"""DS-035 & DS-036: Isolated security misconfiguration and missing security headers fixtures."""

REQUIRED_SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; "
        "script-src 'self' https://cdn.jsdelivr.net; "
        "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
        "font-src 'self' https://cdn.jsdelivr.net https://fonts.gstatic.com; "
        "img-src 'self' data:; "
        "frame-ancestors 'self';"
    ),
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "SAMEORIGIN",
    "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
    "Referrer-Policy": "strict-origin-when-cross-origin",
}

# DS-035: Isolated insecure Flask configuration fixture (never applied to live app)
INSECURE_CONFIG_FIXTURE = {
    "ds_id": "DS-035",
    "DEBUG": True,
    "TESTING": False,
    "SECRET_KEY": "insecure-static-demo-secret-key",
    "SESSION_COOKIE_HTTPONLY": False,
    "SESSION_COOKIE_SECURE": False,
    "SESSION_COOKIE_SAMESITE": None,
    "PROPAGATE_EXCEPTIONS": True,
    "SECURITY_HEADERS_ENABLED": False,
}

# DS-035: Recommended hardened Flask configuration
SECURE_CONFIG_EXAMPLE = {
    "DEBUG": False,
    "TESTING": False,
    "SECRET_KEY": "<loaded-from-runtime-secret-manager>",
    "SESSION_COOKIE_HTTPONLY": True,
    "SESSION_COOKIE_SECURE": True,
    "SESSION_COOKIE_SAMESITE": "Lax",
    "PROPAGATE_EXCEPTIONS": False,
    "SECURITY_HEADERS_ENABLED": True,
}


def compare_security_configurations() -> dict:
    """Return side-by-side comparison of insecure vs. hardened deployment configs (DS-035)."""
    return {
        "ds_id": "DS-035",
        "insecure_fixture": INSECURE_CONFIG_FIXTURE,
        "secure_recommended": SECURE_CONFIG_EXAMPLE,
        "risk_summary": (
            "Enabling DEBUG mode, disabling HttpOnly/SameSite cookie flags, or using weak "
            "static SECRET_KEY values exposes stack traces, allows session hijacking, and weakens cookie integrity."
        ),
    }


def inspect_missing_headers_demo(observed_headers: dict[str, str] | None = None) -> dict:
    """Describe missing security headers for DS-036 demonstration and remediation."""
    observed = observed_headers or {}
    header_names = list(REQUIRED_SECURITY_HEADERS.keys())
    missing = [name for name in header_names if name not in observed]
    return {
        "ds_id": "DS-036",
        "checked_headers": header_names,
        "missing_headers": missing,
        "recommended_headers": REQUIRED_SECURITY_HEADERS,
    }
