# VulnMart Screenshot & Testing Evidence Checklist

> **Status:** Directory structure prepared. Manual browser and tool screenshots below have **not** been captured yet and are listed as pending collection for final academic handover.

## 1. Application Screenshots (`docs/evidence/application/`)
- [ ] `01_homepage.png` — Storefront homepage (`/`)
- [ ] `02_products_catalog.png` — Product listing, search, and category filter (`/products`)
- [ ] `03_product_detail_reviews.png` — Product detail page and customer reviews (`/product/1`)
- [ ] `04_shopping_cart.png` — Shopping cart with subtotal and free shipping check (`/cart`)
- [ ] `05_checkout_and_dummy_payment.png` — Checkout (`/checkout`) and simulated payment page (`/payment/<id>`)
- [ ] `06_user_dashboard_and_orders.png` — Customer dashboard (`/dashboard`) and order tracking (`/orders/<id>`)
- [ ] `07_admin_dashboard.png` — Admin console KPIs, catalog, and management tabs (`/admin/dashboard`)

## 2. Vulnerability Demonstration Screenshots (`docs/evidence/vulnerabilities/`)
- [ ] `08_phase3_secret_scanner_output.png` — Static scanner detection on `app/integrations/` & `app/fixtures/` (`DS-001`–`DS-013`)
- [ ] `09_phase4_sast_lab_endpoints.png` — SAST scan + `/admin/sast-lab/*` responses (`DS-015`–`DS-034`)
- [ ] `10_phase5_cloud_lab_and_devtools_headers.png` — `/admin/cloud-lab` and DevTools header comparison (`DS-035`–`DS-040`)
- [ ] `11_phase6_api_lab_bola_bfla_mass_assignment.png` — Burp/browser JSON responses for `/admin/api-lab/*` (`DS-041`–`DS-046`)
- [ ] `12_phase6_sca_demo_scan.png` — SCA scanner output on `sca_demo/requirements-demo.txt` (`DS-047`–`DS-052`)

## 3. Automated Testing Screenshots (`docs/evidence/testing/`)
- [ ] `13_pytest_35_passed.png` — Terminal screenshot of `pytest -v` (35 passed, 0 failed)
- [ ] `14_static_audit_clean.png` — Terminal screenshot of static route/AST audit

## 4. Exported Reports (`docs/evidence/reports/`)
- [ ] Exported PDF/HTML scanner reports from Semgrep, Bandit, OWASP ZAP, or `pip-audit` (local lab only; do not include any real credentials or sensitive host data).
