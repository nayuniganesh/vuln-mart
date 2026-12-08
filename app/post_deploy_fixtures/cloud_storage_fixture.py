"""DS-040: Isolated Cloud Storage Misconfiguration demonstration fixture."""

from pathlib import Path

SIMULATED_BUCKETS_ROOT = (Path(__file__).resolve().parent / "simulated_buckets").resolve()

BUCKET_POLICIES = {
    "public-assets-bucket": {
        "acl": "public-read",
        "block_public_access": False,
        "listable": True,
        "description": "Publicly readable product banner assets (intended public).",
    },
    "misconfigured-invoices-bucket": {
        "acl": "public-read",  # DS-040: Sensitive bucket misconfigured with public-read ACL
        "block_public_access": False,
        "listable": True,
        "description": "DS-040 fixture: synthetic internal exports mistakenly marked public-read.",
    },
}

SECURE_BUCKET_POLICY_EXAMPLE = {
    "Version": "2012-10-17",
    "ACL": "private",
    "PublicAccessBlockConfiguration": {
        "BlockPublicAcls": True,
        "IgnorePublicAcls": True,
        "BlockPublicPolicy": True,
        "RestrictPublicBuckets": True,
    },
    "Statement": [
        {
            "Effect": "Deny",
            "Principal": "*",
            "Action": "s3:*",
            "Condition": {"Bool": {"aws:SecureTransport": "false"}},
        }
    ],
}


def _resolve_bucket_dir(bucket_name: str) -> Path:
    if bucket_name not in BUCKET_POLICIES:
        raise FileNotFoundError("Unknown simulated bucket.")
    bucket_dir = (SIMULATED_BUCKETS_ROOT / bucket_name).resolve()
    if not bucket_dir.is_relative_to(SIMULATED_BUCKETS_ROOT) or not bucket_dir.is_dir():
        raise PermissionError("Invalid simulated bucket path.")
    return bucket_dir


def list_simulated_bucket_vulnerable(bucket_name: str) -> dict:
    """
    DS-040: Demonstrate listing objects in a misconfigured public-read local bucket
    without connecting to any real cloud provider.
    """
    bucket_dir = _resolve_bucket_dir(bucket_name)
    policy = BUCKET_POLICIES[bucket_name]
    objects = sorted(p.name for p in bucket_dir.iterdir() if p.is_file())
    return {
        "ds_id": "DS-040",
        "cloud_connection": "none-local-simulation",
        "bucket": bucket_name,
        "acl": policy["acl"],
        "block_public_access": policy["block_public_access"],
        "objects": objects,
    }


def read_simulated_bucket_object_vulnerable(bucket_name: str, object_key: str) -> dict:
    """
    DS-040: Read a synthetic object from a misconfigured public-read local bucket.
    Strictly prevents escaping SIMULATED_BUCKETS_ROOT to real project files.
    """
    bucket_dir = _resolve_bucket_dir(bucket_name)
    target = (bucket_dir / object_key).resolve()
    if not target.is_relative_to(bucket_dir) or not target.is_file():
        raise PermissionError("Access denied: object must stay inside the simulated bucket directory.")

    return {
        "ds_id": "DS-040",
        "cloud_connection": "none-local-simulation",
        "bucket": bucket_name,
        "object_key": object_key,
        "acl": BUCKET_POLICIES[bucket_name]["acl"],
        "content": target.read_text(encoding="utf-8"),
    }


def check_bucket_access_secure(bucket_name: str, is_authenticated_owner: bool) -> tuple[dict, int]:
    """
    DS-040 Remediation: Enforce private ACL & block public access for sensitive buckets.
    """
    if bucket_name not in BUCKET_POLICIES:
        return {"error": "Unknown simulated bucket."}, 404

    if bucket_name == "misconfigured-invoices-bucket" and not is_authenticated_owner:
        return (
            {
                "ds_id": "DS-040",
                "mode": "secure_private_acl_enforced",
                "error": "AccessDenied: Public access is blocked on private storage buckets.",
            },
            403,
        )
    return (
        {
            "ds_id": "DS-040",
            "mode": "secure_private_acl_enforced",
            "allowed": True,
            "secure_policy_example": SECURE_BUCKET_POLICY_EXAMPLE,
        },
        200,
    )
