"""Phase 3 tests: Group 1 Secrets & Hardcoded Keys fixtures and isolation."""

import re
from pathlib import Path

from app import payment_config
from app.fixtures import auth_config_fixture, db_config_fixture
from app.integrations import ai_assistant, cloud_storage, github_sync

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def test_phase3_six_secret_fixtures_present_and_isolated():
    checks = [
        ("DS-001", PROJECT_ROOT / "app/integrations/cloud_storage.py", r"\bAKIA[0-9A-Z]{16}\b"),
        ("DS-002", PROJECT_ROOT / "app/integrations/ai_assistant.py", r"\bsk-[A-Za-z0-9_-]{20,}\b"),
        ("DS-004", PROJECT_ROOT / "app/payment_config.py", r"\bsk_live_[0-9A-Za-z]{24,}\b"),
        ("DS-005", PROJECT_ROOT / "app/integrations/github_sync.py", r"\bghp_[A-Za-z0-9]{36}\b"),
        ("DS-007", PROJECT_ROOT / "app/fixtures/db_config_fixture.py", r"(?:postgresql|mysql)://[^:\s]+:[^@\s]+@"),
        ("DS-013", PROJECT_ROOT / "app/fixtures/auth_config_fixture.py", r'(?m)^[A-Z0-9_]*PASSWORD\s*=\s*"[^"]+"'),
    ]
    for ds_id, path, pattern in checks:
        content = path.read_text(encoding="utf-8")
        assert ds_id in content
        assert re.search(pattern, content)

    assert cloud_storage.get_cloud_storage_settings()["status"] == "offline-educational-fixture"
    assert ai_assistant.get_ai_service_status()["mode"] == "offline-educational-fixture"
    assert github_sync.get_github_integration_status()["mode"] == "offline-educational-fixture"
    assert payment_config.get_payment_gateway_config()["mode"] == "SIMULATED_LOCAL"
    assert db_config_fixture.get_database_fixture_info()["active_engine"] == "sqlite"
    assert auth_config_fixture.get_auth_fixture_info()["fixture_id"] == "DS-013"
    assert (PROJECT_ROOT / "docs/PHASE_3_VULNERABILITIES.md").is_file()
