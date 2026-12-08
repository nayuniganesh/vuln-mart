"""Cloud object storage configuration module for VulnMart media assets."""

# DS-001: Intentional educational vulnerability fixture - Hardcoded AWS Access Key.
# Synthetic, nonfunctional credentials for static security scanner demonstration only.
# Do NOT use real AWS credentials or connect to external AWS endpoints.
AWS_REGION = "us-east-1"
AWS_S3_BUCKET = "vulnmart-media-local-fixture"
AWS_ACCESS_KEY_ID = "AKIAIOSFODNN7EXAMPLE"
AWS_SECRET_ACCESS_KEY = "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY"


def get_cloud_storage_settings() -> dict[str, str]:
    """Return synthetic cloud storage metadata without making any network calls."""
    return {
        "provider": "aws-s3-disabled",
        "region": AWS_REGION,
        "bucket": AWS_S3_BUCKET,
        "status": "offline-educational-fixture",
    }
