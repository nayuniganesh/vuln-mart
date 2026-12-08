"""DS-037: Isolated CORS misconfiguration demonstration fixture."""

LOCALHOST_TEST_ORIGINS = (
    "http://localhost:3000",
    "http://127.0.0.1:8080",
    "http://localhost:5173",
)

APPROVED_CORS_ORIGINS = frozenset({"http://127.0.0.1:5000", "http://localhost:5000"})

SYNTHETIC_PUBLIC_CATALOG_SAMPLE = [
    {"sku": "DEMO-CORS-01", "name": "Synthetic Wireless Mouse", "price": 29.99},
    {"sku": "DEMO-CORS-02", "name": "Synthetic Desk Mat", "price": 19.50},
]


def build_permissive_cors_headers(request_origin: str | None = None) -> dict[str, str]:
    """
    DS-037: Demonstrate an overly permissive CORS policy using localhost-only test origins.
    Never allows credentials from arbitrary origins and never exposes real user data.
    """
    # DS-037: Unsafe wildcard / permissive origin policy (credentials strictly disabled)
    if request_origin and request_origin in LOCALHOST_TEST_ORIGINS:
        allow_origin = request_origin
    else:
        allow_origin = "*"

    return {
        "Access-Control-Allow-Origin": allow_origin,
        "Access-Control-Allow-Methods": "GET, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type",
        "Access-Control-Allow-Credentials": "false",
    }


def build_secure_cors_headers(request_origin: str | None) -> dict[str, str]:
    """
    DS-037 Remediation: Strict origin allowlist validation.
    Only returns CORS headers when the request origin exactly matches APPROVED_CORS_ORIGINS.
    """
    if request_origin and request_origin in APPROVED_CORS_ORIGINS:
        return {
            "Access-Control-Allow-Origin": request_origin,
            "Access-Control-Allow-Methods": "GET",
            "Access-Control-Allow-Credentials": "false",
            "Vary": "Origin",
        }
    return {}
