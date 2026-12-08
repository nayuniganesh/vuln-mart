"""DS-042: Broken Function Level Authorization (BFLA) demonstration fixture."""

SYNTHETIC_ROLES = {"customer", "admin"}

# Isolated in-memory synthetic promotion state (does not affect live store tables)
_SYNTHETIC_PROMO_SETTINGS = {
    "promo_code": "SPRING10",
    "discount_percent": 10,
    "updated_by_role": "admin",
}


def execute_promo_override_vulnerable(acting_role: str, discount_percent: int) -> tuple[dict, int]:
    """
    DS-042: Vulnerable BFLA API handler.
    Allows any caller (including synthetic 'customer' role) to invoke an administrative operation.
    """
    if acting_role not in SYNTHETIC_ROLES:
        return {"error": "Unknown synthetic role."}, 400
    if not (0 <= discount_percent <= 50):
        return {"error": "Synthetic discount_percent must be between 0 and 50."}, 400

    # DS-042: Missing function-level role authorization (`acting_role == 'admin'`)
    _SYNTHETIC_PROMO_SETTINGS["discount_percent"] = discount_percent
    _SYNTHETIC_PROMO_SETTINGS["updated_by_role"] = acting_role
    return (
        {
            "ds_id": "DS-042",
            "mode": "vulnerable_bfla_no_role_check",
            "acting_role": acting_role,
            "promo_settings": dict(_SYNTHETIC_PROMO_SETTINGS),
        },
        200,
    )


def execute_promo_override_secure(acting_role: str, discount_percent: int) -> tuple[dict, int]:
    """
    DS-042 Remediation: Strictly verifies administrative role before executing privileged action.
    """
    if acting_role not in SYNTHETIC_ROLES:
        return {"error": "Unknown synthetic role."}, 400

    if acting_role != "admin":
        return (
            {
                "ds_id": "DS-042",
                "mode": "secure_bfla_enforced",
                "acting_role": acting_role,
                "error": "Forbidden: administrator role is required for this API function.",
            },
            403,
        )

    if not (0 <= discount_percent <= 50):
        return {"error": "Synthetic discount_percent must be between 0 and 50."}, 400

    _SYNTHETIC_PROMO_SETTINGS["discount_percent"] = discount_percent
    _SYNTHETIC_PROMO_SETTINGS["updated_by_role"] = acting_role
    return (
        {
            "ds_id": "DS-042",
            "mode": "secure_bfla_enforced",
            "acting_role": acting_role,
            "promo_settings": dict(_SYNTHETIC_PROMO_SETTINGS),
        },
        200,
    )
