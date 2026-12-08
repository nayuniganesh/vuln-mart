"""Entry point for running the VulnMart Flask application locally."""

import os
from app import create_app

app = create_app()

if __name__ == "__main__":
    host = os.environ.get("VULNMART_HOST", "127.0.0.1")
    port = int(os.environ.get("VULNMART_PORT", "5000"))
    debug_mode = os.environ.get("VULNMART_DEBUG", "false").lower() == "true"
    app.run(host=host, port=port, debug=debug_mode)
