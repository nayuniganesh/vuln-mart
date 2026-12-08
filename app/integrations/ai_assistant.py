"""AI product description and recommendation service configuration module."""

# DS-002: Intentional educational vulnerability fixture - Hardcoded OpenAI API Key.
# Synthetic, obviously fake, nonfunctional token for static analysis demonstration.
# No external HTTP or OpenAI API calls are performed by this module.
OPENAI_MODEL = "gpt-4o-mini"
OPENAI_API_BASE = "https://api.openai.invalid/v1"
OPENAI_API_KEY = "sk-FakeVulnMartOpenAIKey00000000000000000000000000"


def get_ai_service_status() -> dict[str, str]:
    """Return offline AI assistant metadata without making external API requests."""
    return {
        "model": OPENAI_MODEL,
        "endpoint": OPENAI_API_BASE,
        "mode": "offline-educational-fixture",
    }
