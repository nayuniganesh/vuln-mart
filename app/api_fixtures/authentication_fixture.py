"""DS-043: Broken Authentication demonstration fixture using synthetic tokens only."""

import base64
import hashlib
import hmac
import json
import time

# Synthetic fixture signing secret used only for isolated DS-043 demo tokens
_DEMO_TOKEN_SECRET = b"vulnmart-phase6-synthetic-demo-signing-key"


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(segment: str) -> bytes:
    padding = "=" * ((4 - len(segment) % 4) % 4)
    return base64.urlsafe_b64decode(segment + padding)


def build_synthetic_token(subject: str, role: str, exp_offset_seconds: int = 3600, alg: str = "HS256") -> str:
    """Create a synthetic demo JWT-like token for DS-043 testing."""
    header = {"alg": alg, "typ": "JWT"}
    payload = {
        "sub": subject,
        "role": role,
        "exp": int(time.time()) + exp_offset_seconds,
        "synthetic": True,
    }
    h_seg = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    p_seg = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{h_seg}.{p_seg}".encode("ascii")

    if alg == "none":
        return f"{h_seg}.{p_seg}."

    sig = hmac.new(_DEMO_TOKEN_SECRET, signing_input, hashlib.sha256).digest()
    return f"{h_seg}.{p_seg}.{_b64url_encode(sig)}"


def generate_demo_token_bundle() -> dict[str, str]:
    """Return valid, expired, and unsigned synthetic tokens for DS-043 testing."""
    return {
        "valid_token": build_synthetic_token("demo_api_user", "customer", exp_offset_seconds=3600, alg="HS256"),
        "expired_token": build_synthetic_token("demo_api_user", "customer", exp_offset_seconds=-600, alg="HS256"),
        "unsigned_alg_none_token": build_synthetic_token("demo_api_admin", "admin", exp_offset_seconds=3600, alg="none"),
    }


def verify_token_vulnerable(token: str) -> tuple[dict, int]:
    """
    DS-043: Vulnerable token verification.
    Accepts `alg: none` unsigned tokens and skips expiration/signature checks.
    """
    parts = (token or "").split(".")
    if len(parts) != 3:
        return {"error": "Malformed token."}, 401

    try:
        header = json.loads(_b64url_decode(parts[0]).decode("utf-8"))
        payload = json.loads(_b64url_decode(parts[1]).decode("utf-8"))
    except Exception:
        return {"error": "Unable to decode token."}, 401

    # DS-043: Does not enforce HS256 signature verification or `exp` timestamp check
    return (
        {
            "ds_id": "DS-043",
            "mode": "vulnerable_broken_auth",
            "authenticated": True,
            "alg_accepted": header.get("alg"),
            "claims": payload,
        },
        200,
    )


def verify_token_secure(token: str) -> tuple[dict, int]:
    """
    DS-043 Remediation: Strict HS256 signature verification and expiration enforcement.
    """
    parts = (token or "").split(".")
    if len(parts) != 3 or not parts[2]:
        return {"ds_id": "DS-043", "authenticated": False, "error": "Invalid or unsigned token."}, 401

    try:
        header = json.loads(_b64url_decode(parts[0]).decode("utf-8"))
        payload = json.loads(_b64url_decode(parts[1]).decode("utf-8"))
    except Exception:
        return {"ds_id": "DS-043", "authenticated": False, "error": "Malformed token encoding."}, 401

    if header.get("alg") != "HS256":
        return {"ds_id": "DS-043", "authenticated": False, "error": "Unsupported token algorithm."}, 401

    signing_input = f"{parts[0]}.{parts[1]}".encode("ascii")
    expected_sig = _b64url_encode(
        hmac.new(_DEMO_TOKEN_SECRET, signing_input, hashlib.sha256).digest()
    )
    if not hmac.compare_digest(parts[2], expected_sig):
        return {"ds_id": "DS-043", "authenticated": False, "error": "Invalid token signature."}, 401

    exp = payload.get("exp")
    if not isinstance(exp, int) or exp <= int(time.time()):
        return {"ds_id": "DS-043", "authenticated": False, "error": "Token has expired."}, 401

    return (
        {
            "ds_id": "DS-043",
            "mode": "secure_token_validated",
            "authenticated": True,
            "claims": payload,
        },
        200,
    )
