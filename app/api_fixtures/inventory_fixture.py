"""DS-045: Improper Inventory Management demonstration fixture."""

SYNTHETIC_V2_CATALOG = [
    {"id": 1, "sku": "VM-DEMO-1", "name": "Synthetic Headphones", "price": 149.99},
    {"id": 2, "sku": "VM-DEMO-2", "name": "Synthetic Desk Lamp", "price": 64.50},
]

# Synthetic undocumented legacy debug payload exposed by deprecated v1-beta endpoint
SYNTHETIC_V1_BETA_DEBUG_CATALOG = [
    {
        "id": 1,
        "sku": "VM-DEMO-1",
        "name": "Synthetic Headphones",
        "price": 149.99,
        "internal_cost_estimate": 62.00,
        "legacy_staging_note": "Undocumented v1-beta test fixture left active.",
    }
]


def get_v2_catalog_active() -> tuple[dict, int]:
    """Current supported and documented API v2 endpoint."""
    return (
        {
            "ds_id": "DS-045",
            "api_version": "v2",
            "status": "supported",
            "products": SYNTHETIC_V2_CATALOG,
        },
        200,
    )


def get_v1_beta_debug_vulnerable() -> tuple[dict, int]:
    """
    DS-045: Undocumented/deprecated API version left enabled without sunset controls.
    """
    return (
        {
            "ds_id": "DS-045",
            "api_version": "v1-beta",
            "status": "undocumented_deprecated_active",
            "warning": "Deprecated debug endpoint still reachable.",
            "products": SYNTHETIC_V1_BETA_DEBUG_CATALOG,
        },
        200,
    )


def get_v1_decommissioned_secure() -> tuple[dict, int]:
    """
    DS-045 Remediation: Decommissioned API version returns 410 Gone with Sunset metadata.
    """
    return (
        {
            "ds_id": "DS-045",
            "api_version": "v1",
            "status": "decommissioned",
            "error": "API v1 has been retired. Please migrate to /admin/api-lab/inventory/v2/products.",
        },
        410,
    )
