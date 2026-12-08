"""DS-038: Isolated Insecure Direct Object Reference (IDOR) demonstration fixture."""

SYNTHETIC_DEMO_USERS = {
    101: {"user_id": 101, "username": "demo_shopper_a", "display_name": "Taylor Morgan"},
    102: {"user_id": 102, "username": "demo_shopper_b", "display_name": "Casey Lin"},
}

SYNTHETIC_INVOICE_RECORDS = {
    5001: {
        "record_id": 5001,
        "owner_user_id": 101,
        "invoice_number": "SIM-INV-5001",
        "item_summary": "Synthetic Desk Lamp x1",
        "total_amount": 64.50,
        "shipping_city": "Portland, OR (Synthetic)",
        "internal_note": "Demo record belonging to Taylor Morgan (101).",
    },
    5002: {
        "record_id": 5002,
        "owner_user_id": 102,
        "invoice_number": "SIM-INV-5002",
        "item_summary": "Synthetic ANC Headphones x1",
        "total_amount": 149.99,
        "shipping_city": "Seattle, WA (Synthetic)",
        "internal_note": "Confidential synthetic demo record belonging to Casey Lin (102).",
    },
}


def get_synthetic_record_vulnerable(record_id: int, acting_demo_user_id: int = 101) -> dict:
    """
    DS-038: Vulnerable object lookup missing ownership/authorization verification.
    Allows synthetic user 101 to retrieve synthetic user 102's record by guessing record_id.
    """
    record = SYNTHETIC_INVOICE_RECORDS.get(record_id)
    if record is None:
        return {"found": False, "error": "Synthetic record not found."}

    # DS-038: Missing check `record['owner_user_id'] == acting_demo_user_id`
    return {
        "ds_id": "DS-038",
        "mode": "vulnerable_no_ownership_check",
        "acting_demo_user_id": acting_demo_user_id,
        "authorized_owner": record["owner_user_id"] == acting_demo_user_id,
        "found": True,
        "record": record,
    }


def get_synthetic_record_secure(record_id: int, acting_demo_user_id: int = 101) -> tuple[dict, int]:
    """
    DS-038 Remediation: Enforces strict object-level ownership validation.
    """
    record = SYNTHETIC_INVOICE_RECORDS.get(record_id)
    if record is None:
        return {"found": False, "error": "Synthetic record not found."}, 404

    if int(record["owner_user_id"]) != int(acting_demo_user_id):
        return (
            {
                "ds_id": "DS-038",
                "mode": "secure_ownership_enforced",
                "acting_demo_user_id": acting_demo_user_id,
                "authorized_owner": False,
                "error": "Forbidden: you do not have permission to access this synthetic record.",
            },
            403,
        )

    return (
        {
            "ds_id": "DS-038",
            "mode": "secure_ownership_enforced",
            "acting_demo_user_id": acting_demo_user_id,
            "authorized_owner": True,
            "found": True,
            "record": record,
        },
        200,
    )
