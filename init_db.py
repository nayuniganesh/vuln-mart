"""Standalone script to initialize and seed the VulnMart SQLite database."""

from app.config import Config
from app.db import init_db_schema, seed_sample_data


def main() -> None:
    """Create database tables and insert synthetic sample records."""
    init_db_schema(Config.DATABASE_PATH, Config.SCHEMA_PATH)
    counts = seed_sample_data(Config.DATABASE_PATH)
    print(f"Database initialized at: {Config.DATABASE_PATH}")
    print(
        "Seeded records -> "
        f"categories: {counts['categories']}, "
        f"products: {counts['products']}, "
        f"users: {counts['users']}, "
        f"admins: {counts['admins']}"
    )


if __name__ == "__main__":
    main()
