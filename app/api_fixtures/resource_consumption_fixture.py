"""DS-044: Unrestricted Resource Consumption demonstration fixture."""

import time

SYNTHETIC_ITEMS = [
    {"id": idx, "sku": f"SIM-RES-{idx:03d}", "name": f"Synthetic Item {idx}"}
    for idx in range(1, 26)
]

# Bounded per-client sliding window tracker for secure rate-limit demonstration
_RATE_LIMIT_BUCKETS: dict[str, list[float]] = {}
RATE_LIMIT_MAX_REQUESTS = 5
RATE_LIMIT_WINDOW_SECONDS = 60
MAX_SECURE_PAGE_SIZE = 10


def reset_rate_limit_buckets() -> None:
    """Reset in-memory rate-limit counters for deterministic testing."""
    _RATE_LIMIT_BUCKETS.clear()


def fetch_items_vulnerable(requested_limit: int = 25) -> tuple[dict, int]:
    """
    DS-044: Vulnerable resource-consumption pattern.
    Lacks rate limiting and pagination caps (bounded safely to 25 synthetic items in demo).
    """
    # Bounded in-memory list prevents any real DoS while demonstrating missing cap checks
    safe_demo_cap = min(max(1, requested_limit), len(SYNTHETIC_ITEMS))
    return (
        {
            "ds_id": "DS-044",
            "mode": "vulnerable_no_rate_or_size_limit",
            "requested_limit": requested_limit,
            "rate_limit_enforced": False,
            "pagination_cap_enforced": False,
            "returned_count": safe_demo_cap,
            "items": SYNTHETIC_ITEMS[:safe_demo_cap],
        },
        200,
    )


def fetch_items_secure(
    client_key: str,
    page: int = 1,
    limit: int = 5,
) -> tuple[dict, int]:
    """
    DS-044 Remediation: Enforces sliding-window rate limiting and bounded pagination.
    """
    now = time.time()
    recent = [
        ts for ts in _RATE_LIMIT_BUCKETS.get(client_key, [])
        if now - ts < RATE_LIMIT_WINDOW_SECONDS
    ]
    if len(recent) >= RATE_LIMIT_MAX_REQUESTS:
        _RATE_LIMIT_BUCKETS[client_key] = recent
        return (
            {
                "ds_id": "DS-044",
                "mode": "secure_limits_enforced",
                "rate_limit_enforced": True,
                "error": "Too Many Requests: synthetic rate limit exceeded (max 5 requests per 60s).",
            },
            429,
        )

    recent.append(now)
    _RATE_LIMIT_BUCKETS[client_key] = recent

    if limit < 1 or limit > MAX_SECURE_PAGE_SIZE:
        return (
            {
                "ds_id": "DS-044",
                "mode": "secure_limits_enforced",
                "error": f"Bad Request: limit must be between 1 and {MAX_SECURE_PAGE_SIZE}.",
            },
            400,
        )

    page = max(1, page)
    start = (page - 1) * limit
    end = start + limit
    return (
        {
            "ds_id": "DS-044",
            "mode": "secure_limits_enforced",
            "rate_limit_enforced": True,
            "remaining_quota": RATE_LIMIT_MAX_REQUESTS - len(recent),
            "page": page,
            "limit": limit,
            "total_items": len(SYNTHETIC_ITEMS),
            "items": SYNTHETIC_ITEMS[start:end],
        },
        200,
    )
