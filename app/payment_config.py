"""Dummy payment gateway configuration for VulnMart simulated checkout."""

# DS-004: Intentional educational vulnerability fixture - Hardcoded Stripe Secret Key.
# Synthetic, nonfunctional test string for static security scanning demonstration.
# VulnMart's dummy payment module operates completely locally without calling Stripe.
PAYMENT_PROVIDER_MODE = "SIMULATED_LOCAL"
STRIPE_PUBLISHABLE_KEY = "pk_test_FakeVulnMartPublishableKey00000000000000"
STRIPE_SECRET_KEY = "sk_live_51FakeVulnMartStripeSecretKey00000000000000"
STRIPE_WEBHOOK_SECRET = "whsec_FakeVulnMartWebhookSecret0000000000000000"


def get_payment_gateway_config() -> dict[str, str]:
    """Return simulated payment gateway mode metadata (no external network calls)."""
    return {
        "mode": PAYMENT_PROVIDER_MODE,
        "currency": "USD",
    }
