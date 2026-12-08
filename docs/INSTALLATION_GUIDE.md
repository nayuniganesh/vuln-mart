# VulnMart Installation Guide

This guide covers installing, configuring, initializing, and testing **VulnMart** in an isolated local environment.

---

## 1. Prerequisites

- **Operating System:** Windows 10/11, macOS, or Linux
- **Python:** Python 3.10 or newer (verified on Python 3.14.3)
- **Package Manager:** `pip`
- **Browser:** Any modern desktop or mobile browser (for local UI access)
- **Network Note:** External internet access is used only during `pip install` and when loading Bootstrap 5 / Bootstrap Icons / Google Fonts CDNs in the browser. All application APIs, databases, and vulnerability fixtures run locally.

---

## 2. Python Verification

Verify Python 3 and `pip` are available in your terminal:

```powershell
python --version
pip --version
```

*(On macOS/Linux, replace `python` with `python3` if needed.)*

---

## 3. Virtual Environment Setup

1. Navigate to the project root:

   ```powershell
   cd "c:\Users\Ganesh\OneDrive\Desktop\vuln website"
   ```

2. Create a virtual environment:

   ```powershell
   python -m venv .venv
   ```

3. Activate the virtual environment:

   - **Windows PowerShell:**
     ```powershell
     .\.venv\Scripts\Activate.ps1
     ```
   - **macOS / Linux:**
     ```bash
     source .venv/bin/activate
     ```

---

## 4. Dependency Installation

Install only the active application and testing dependencies from `requirements.txt`:

```powershell
pip install -r requirements.txt
```

Active packages in `requirements.txt`:
- `Flask>=3.0.0,<4.0.0`
- `Werkzeug>=3.0.0,<4.0.0`
- `Jinja2>=3.1.0,<4.0.0`
- `pytest>=8.0.0,<10.0.0`

> **Important:** Do **not** install manifests inside `sca_demo/` (`requirements-demo.txt`, `requirements-unpinned.txt`, etc.) into `.venv`. Those files exist solely as isolated static SCA demonstration fixtures.

---

## 5. Optional Environment Configuration

Copy `.env.example` if you wish to customize local runtime environment variables (never commit `.env` files with real secrets):

- `VULNMART_HOST` (default: `127.0.0.1`)
- `VULNMART_PORT` (default: `5000`)
- `VULNMART_DEBUG` (default: `false`)
- `VULNMART_SECRET_KEY` (optional local session signing key; a secure ephemeral key is generated automatically if unset)
- `VULNMART_DATABASE_PATH` (default: `database/vulnmart.db`)
- `VULNMART_UPLOAD_FOLDER` (default: `uploads`)

---

## 6. Database Initialization

Initialize the SQLite schema (`database/schema.sql`) and populate synthetic sample categories, products, customers, administrator, reviews, and a sample order:

```powershell
python init_db.py
```

The script is idempotent and applies non-destructive schema migrations automatically if an earlier database exists.

---

## 7. Application Startup & Local URL

Start the local Flask server:

```powershell
python run.py
```

Access the application locally at:

- **Storefront Home:** `http://127.0.0.1:5000/`
- **Products Catalog:** `http://127.0.0.1:5000/products`
- **Customer Login:** `http://127.0.0.1:5000/login`
- **Admin Login:** `http://127.0.0.1:5000/admin/login`

### Synthetic Demo Credentials

- **Customer 1:** `alex.rivera` (or `alex.rivera@example.com`) / `UserDemo#2026`
- **Customer 2:** `maya.chen` (or `maya.chen@example.com`) / `UserDemo#2026`
- **Store Admin:** `storeadmin` (or `admin@vulnmart.local`) / `AdminDemo#2026`

---

## 8. Running Automated Tests

Execute the full `pytest` suite across all phases:

```powershell
python -m pytest -v
```

*(To run without leaving `.pytest_cache` or `__pycache__` directories: `python -B -m pytest -p no:cacheprovider -v`.)*

---

## 9. Troubleshooting

- **`ModuleNotFoundError: No module named 'flask'`:** Ensure the virtual environment is activated (`.\.venv\Scripts\Activate.ps1`) before running `python run.py` or `python -m pytest`.
- **Port `5000` already in use:** Set `VULNMART_PORT=5050` in your shell before running `python run.py`.
- **`403 Action Blocked (Invalid or missing security token)`:** Refresh the page to obtain a fresh CSRF token, or pass `X-CSRF-Token` on `POST`/`DELETE` API calls.
- **Database schema mismatch after pulling updates:** Re-run `python init_db.py` to apply non-destructive migrations safely.
