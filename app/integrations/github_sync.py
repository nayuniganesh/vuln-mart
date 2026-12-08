"""Developer repository integration configuration module."""

# DS-005: Intentional educational vulnerability fixture - Hardcoded GitHub Personal Access Token.
# Synthetic, nonfunctional token matching GitHub PAT format for static inspection.
# No GitHub API requests or repository operations are performed.
GITHUB_ORG = "vulnmart-edu-local"
GITHUB_REPO = "vulnmart-storefront"
GITHUB_PERSONAL_ACCESS_TOKEN = "ghp_FakeVulnMartDevToken0000000000000000"


def get_github_integration_status() -> dict[str, str]:
    """Return offline developer integration metadata without connecting to GitHub."""
    return {
        "organization": GITHUB_ORG,
        "repository": GITHUB_REPO,
        "mode": "offline-educational-fixture",
    }
