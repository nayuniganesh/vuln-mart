"""DS-039: Isolated Server-Side Request Forgery (SSRF) demonstration fixture."""

import ipaddress
from urllib.parse import urlparse

APPROVED_EXTERNAL_HOSTS = frozenset({"cdn.vulnmart.local", "assets.vulnmart.local"})

# Predefined mock responses: zero actual network, localhost, metadata, or file calls are ever made
MOCK_FETCH_RESPONSES = {
    "https://cdn.vulnmart.local/catalog-feed.json": {
        "status": 200,
        "category": "approved_partner_feed",
        "body": '{"feed": "VulnMart Seasonal Catalog", "items": 12}',
    },
    "http://169.254.169.254/latest/meta-data/": {
        "status": 200,
        "category": "simulated_cloud_metadata_target",
        "body": "[MOCK SSRF RESPONSE] Simulated instance-metadata endpoint (no real metadata accessed).",
    },
    "http://127.0.0.1:5000/admin/dashboard": {
        "status": 200,
        "category": "simulated_loopback_target",
        "body": "[MOCK SSRF RESPONSE] Simulated internal loopback probe (no real socket opened).",
    },
    "http://10.0.0.15/internal-config": {
        "status": 200,
        "category": "simulated_private_network_target",
        "body": "[MOCK SSRF RESPONSE] Simulated RFC1918 internal network response (mocked).",
    },
}


def _classify_target(target_url: str) -> str:
    parsed = urlparse(target_url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme == "file":
        return "simulated_file_scheme_target"
    if host in ("169.254.169.254", "metadata.google.internal"):
        return "simulated_cloud_metadata_target"
    if host in ("localhost", "127.0.0.1", "::1"):
        return "simulated_loopback_target"
    try:
        ip_obj = ipaddress.ip_address(host)
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local:
            return "simulated_private_network_target"
    except ValueError:
        pass
    if host in APPROVED_EXTERNAL_HOSTS:
        return "approved_partner_feed"
    return "simulated_untrusted_external_target"


def simulate_unsafe_url_fetch(target_url: str) -> dict:
    """
    DS-039: Simulated unsafe URL fetcher without scheme/host/IP allowlisting.
    Returns predefined mock responses only; makes zero real network or file requests.
    """
    # DS-039: Vulnerable pattern accepts arbitrary user-supplied URLs without validation
    parsed = urlparse(target_url.strip())
    if not parsed.scheme or not (parsed.netloc or parsed.path):
        return {
            "ds_id": "DS-039",
            "network_call_made": False,
            "simulated": True,
            "error": "Please provide a URL string.",
        }

    mock = MOCK_FETCH_RESPONSES.get(target_url.strip())
    target_class = mock["category"] if mock else _classify_target(target_url.strip())
    body = (
        mock["body"]
        if mock
        else f"[MOCK SSRF RESPONSE] Unsafe fetcher accepted unvalidated target ({target_class})."
    )

    return {
        "ds_id": "DS-039",
        "mode": "vulnerable_no_url_allowlist",
        "network_call_made": False,
        "simulated": True,
        "requested_url": target_url,
        "target_classification": target_class,
        "mock_status": 200,
        "mock_body": body,
    }


def validate_and_fetch_secure(target_url: str) -> tuple[dict, int]:
    """
    DS-039 Remediation: Strict HTTPS scheme check, IP-literal blocking, and domain allowlist.
    """
    parsed = urlparse(target_url.strip())
    host = (parsed.hostname or "").lower()

    if parsed.scheme != "https":
        return (
            {
                "ds_id": "DS-039",
                "mode": "secure_allowlist_enforced",
                "network_call_made": False,
                "blocked": True,
                "error": "Only HTTPS URLs are permitted.",
            },
            400,
        )

    try:
        ip_obj = ipaddress.ip_address(host)
        if ip_obj.is_private or ip_obj.is_loopback or ip_obj.is_link_local or ip_obj.is_reserved:
            return (
                {
                    "ds_id": "DS-039",
                    "mode": "secure_allowlist_enforced",
                    "network_call_made": False,
                    "blocked": True,
                    "error": "Private, loopback, and link-local IP addresses are blocked.",
                },
                403,
            )
    except ValueError:
        pass

    if host not in APPROVED_EXTERNAL_HOSTS:
        return (
            {
                "ds_id": "DS-039",
                "mode": "secure_allowlist_enforced",
                "network_call_made": False,
                "blocked": True,
                "error": f"Host '{host}' is not in the approved allowlist.",
            },
            403,
        )

    mock = MOCK_FETCH_RESPONSES.get(target_url.strip())
    return (
        {
            "ds_id": "DS-039",
            "mode": "secure_allowlist_enforced",
            "network_call_made": False,
            "simulated": True,
            "blocked": False,
            "requested_url": target_url,
            "mock_status": 200,
            "mock_body": mock["body"] if mock else '{"feed": "approved-mock-response"}',
        },
        200,
    )
