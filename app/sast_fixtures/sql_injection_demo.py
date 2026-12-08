"""DS-015: Isolated SQL Injection demonstration fixture (Product Search)."""

import sqlite3


def _create_isolated_demo_db() -> sqlite3.Connection:
    """Create a fresh in-memory SQLite database containing only synthetic catalog rows."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE demo_products (
            id INTEGER PRIMARY KEY,
            sku TEXT NOT NULL,
            name TEXT NOT NULL,
            category TEXT NOT NULL,
            price REAL NOT NULL
        )
        """
    )
    conn.executemany(
        "INSERT INTO demo_products (id, sku, name, category, price) VALUES (?, ?, ?, ?, ?)",
        [
            (1, "DEMO-101", "AeroPulse Wireless ANC Headphones", "Electronics", 149.99),
            (2, "DEMO-102", "Lumina Smart Desk Lamp Pro", "Workspace", 64.50),
            (3, "DEMO-103", "NordicBrew Ceramic Pour-Over Set", "Home", 42.00),
            (4, "DEMO-104", "KeyCraft Tactile Mechanical Keyboard", "Workspace", 119.00),
        ],
    )
    conn.commit()
    return conn


def unsafe_demo_product_search(search_term: str) -> dict:
    """
    DS-015: Intentional educational SQL Injection fixture (Product Search).
    Uses string formatting directly inside an isolated in-memory SQLite database
    containing only synthetic product rows (no customer or production data).
    """
    conn = _create_isolated_demo_db()
    try:
        # DS-015: Vulnerable dynamic SQL query construction via f-string
        sql_query = (
            "SELECT id, sku, name, category, price "
            f"FROM demo_products WHERE name LIKE '%{search_term}%'"
        )
        try:
            rows = conn.execute(sql_query).fetchall()
            return {
                "ds_id": "DS-015",
                "isolated_db": "in-memory-synthetic-catalog",
                "query_executed": sql_query,
                "results": [dict(row) for row in rows],
                "error": None,
            }
        except sqlite3.Error as exc:
            return {
                "ds_id": "DS-015",
                "isolated_db": "in-memory-synthetic-catalog",
                "query_executed": sql_query,
                "results": [],
                "error": str(exc),
            }
    finally:
        conn.close()
