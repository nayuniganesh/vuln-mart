"""DS-046: Mass Assignment demonstration fixture."""

ALLOWED_PROFILE_FIELDS = frozenset({"display_name", "bio", "preferred_currency"})


def _initial_synthetic_profile() -> dict:
    return {
        "user_id": 301,
        "display_name": "Jordan Synthetic",
        "bio": "Everyday shopper",
        "preferred_currency": "USD",
        "role": "customer",
        "is_verified": False,
        "discount_credits": 0,
    }


def update_profile_vulnerable(payload: dict) -> tuple[dict, int]:
    """
    DS-046: Vulnerable mass-assignment pattern.
    Binds every incoming JSON key onto the synthetic profile, allowing protected fields
    like `role`, `is_verified`, or `discount_credits` to be overwritten.
    """
    profile = _initial_synthetic_profile()
    if not isinstance(payload, dict):
        return {"error": "JSON object required."}, 400

    # DS-046: Unrestricted binding of untrusted payload keys
    profile.update(payload)
    return (
        {
            "ds_id": "DS-046",
            "mode": "vulnerable_mass_assignment",
            "profile": profile,
        },
        200,
    )


def update_profile_secure(payload: dict) -> tuple[dict, int]:
    """
    DS-046 Remediation: Explicit field allowlist prevents modifying protected fields.
    """
    profile = _initial_synthetic_profile()
    if not isinstance(payload, dict):
        return {"error": "JSON object required."}, 400

    rejected_fields = sorted(k for k in payload.keys() if k not in ALLOWED_PROFILE_FIELDS)
    if rejected_fields:
        return (
            {
                "ds_id": "DS-046",
                "mode": "secure_allowlist_enforced",
                "error": "Protected or unknown fields cannot be modified.",
                "rejected_fields": rejected_fields,
                "profile": profile,
            },
            400,
        )

    for key in ALLOWED_PROFILE_FIELDS:
        if key in payload:
            profile[key] = str(payload[key])[:120]

    return (
        {
            "ds_id": "DS-046",
            "mode": "secure_allowlist_enforced",
            "profile": profile,
        },
        200,
    )
