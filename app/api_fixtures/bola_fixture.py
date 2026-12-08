"""DS-041: Broken Object Level Authorization (BOLA) demonstration fixture."""

SYNTHETIC_API_USERS = {
    201: {"user_id": 201, "username": "api_user_alpha", "display_name": "Alpha Shopper"},
    202: {"user_id": 202, "username": "api_user_beta", "display_name": "Beta Shopper"},
}

SYNTHETIC_WALLET_ACCOUNTS = {
    8001: {
        "account_id": 8001,
        "owner_user_id": 201,
        "account_label": "Alpha Rewards Wallet",
        "reward_points": 450,
        "masked_payout_ref": "DEMO-BANK-1101",
    },
    8002: {
        "account_id": 8002,
        "owner_user_id": 202,
        "account_label": "Beta Rewards Wallet",
        "reward_points": 1920,
        "masked_payout_ref": "DEMO-BANK-2202",
    },
}


def get_wallet_vulnerable(account_id: int, acting_user_id: int = 201) -> tuple[dict, int]:
    """
    DS-041: Vulnerable BOLA API handler.
    Looks up synthetic account_id without verifying ownership against acting_user_id.
    """
    record = SYNTHETIC_WALLET_ACCOUNTS.get(account_id)
    if record is None:
        return {"error": "Synthetic wallet account not found."}, 404

    # DS-041: Missing check `record['owner_user_id'] == acting_user_id`
    return (
        {
            "ds_id": "DS-041",
            "mode": "vulnerable_bola",
            "acting_user_id": acting_user_id,
            "authorized_owner": int(record["owner_user_id"]) == int(acting_user_id),
            "account": record,
        },
        200,
    )


def get_wallet_secure(account_id: int, acting_user_id: int = 201) -> tuple[dict, int]:
    """
    DS-041 Remediation: Enforces object-level authorization before returning record.
    """
    record = SYNTHETIC_WALLET_ACCOUNTS.get(account_id)
    if record is None:
        return {"error": "Synthetic wallet account not found."}, 404

    if int(record["owner_user_id"]) != int(acting_user_id):
        return (
            {
                "ds_id": "DS-041",
                "mode": "secure_bola_enforced",
                "acting_user_id": acting_user_id,
                "authorized_owner": False,
                "error": "Forbidden: object-level authorization denied access to another user's record.",
            },
            403,
        )

    return (
        {
            "ds_id": "DS-041",
            "mode": "secure_bola_enforced",
            "acting_user_id": acting_user_id,
            "authorized_owner": True,
            "account": record,
        },
        200,
    )
