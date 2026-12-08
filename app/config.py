"""Application configuration for VulnMart."""

import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


class Config:
    """Base Flask configuration with secure defaults for local development."""

    APP_NAME = "VulnMart"
    # Use environment variable in practice; generate ephemeral fallback for local runs
    SECRET_KEY = os.environ.get("VULNMART_SECRET_KEY") or secrets.token_hex(32)

    # SQLite database path
    DATABASE_DIR = BASE_DIR / "database"
    DATABASE_PATH = Path(
        os.environ.get("VULNMART_DATABASE_PATH", str(DATABASE_DIR / "vulnmart.db"))
    )
    SCHEMA_PATH = DATABASE_DIR / "schema.sql"

    # File uploads configuration (stored outside static root with access control)
    UPLOAD_FOLDER = Path(
        os.environ.get("VULNMART_UPLOAD_FOLDER", str(BASE_DIR / "uploads"))
    )
    MAX_UPLOAD_SIZE = 2 * 1024 * 1024  # 2 MB per uploaded file
    ALLOWED_PROFILE_EXTENSIONS = {"png", "jpg", "jpeg", "webp"}
    ALLOWED_DOCUMENT_EXTENSIONS = {"pdf", "txt", "png", "jpg", "jpeg"}

    # Storefront pricing & shipping defaults
    FREE_SHIPPING_THRESHOLD = 75.00
    STANDARD_SHIPPING_FEE = 7.99

    # Session & cookie security settings
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = False  # Local HTTP development only

    # Pagination & display defaults
    PRODUCTS_PER_PAGE = 12
    MAX_CONTENT_LENGTH = 4 * 1024 * 1024  # 4 MB request limit
