"""Database configuration fixture demonstrating embedded credentials in a URI."""

# DS-007: Intentional educational vulnerability fixture - Database URI with Credentials.
# Synthetic connection string for static security scanning demonstration only.
# The live VulnMart application continues using its local SQLite database in app/db.py.
PRIMARY_ANALYTICS_DATABASE_URI = (
    "postgresql://vulnmart_svc:SyntheticDbPass2026!@db.internal.vulnmart.local:5432/vulnmart_analytics"
)
READ_REPLICA_MYSQL_URI = (
    "mysql://report_reader:FakeReplicaPass#99@mysql.internal.vulnmart.local:3306/vulnmart_reports"
)


def get_database_fixture_info() -> dict[str, str]:
    """Return offline fixture metadata without opening any external database connection."""
    return {
        "active_engine": "sqlite",
        "fixture_id": "DS-007",
        "external_connections": "disabled",
    }
