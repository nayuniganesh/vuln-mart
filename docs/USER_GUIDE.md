# VulnMart User & Local Testing Guide

This guide explains how to navigate the **VulnMart** storefront, use e-commerce features, and explore the isolated security demonstration labs locally.

---

## 1. Homepage Navigation

Visit `http://127.0.0.1:5000/` to access:
- **Top Bar:** Express shipping notice and quick link to the Admin Portal (`/admin/login`).
- **Sticky Navigation Bar:** Brand home link, **All Products** (`/products`), **Categories** dropdown, global search bar (`?q=...`), **Shopping Cart** badge (`/cart`), and **Sign In / Create Account** controls.
- **Storefront Sections:** Hero spotlight, trust guarantees, category showcase, featured picks, and fresh arrivals.

---

## 2. Registration & Login

- **Create Account (`/register`):** Enter full name, unique username, email, optional phone/shipping address, and a password (minimum 8 characters). Passwords are hashed using Werkzeug salted hashing.
- **Customer Sign In (`/login`):** Sign in with username or email (e.g., `alex.rivera` / `UserDemo#2026`).
- **Sign Out:** Click your name in the navbar and choose **Sign Out** (CSRF-protected `POST /logout`).

---

## 3. Product Browsing & Search

- **Catalog (`/products`):** Filter by category sidebar, search by keyword (`?q=`), sort (`Featured`, `Top Rated`, `Price: Low to High`, `Price: High to Low`, `Newest Arrivals`), and paginate.
- **Product Details (`/product/<id>`):** View SKU, stock availability, discount badges, full description, related products, **Add to Cart** quantity selector, and **Customer Reviews** (submit 1–5 star ratings, edit or delete your own reviews).

---

## 4. Shopping Cart & Checkout Simulation

1. Click **Add to Cart** on a product card or product detail page while signed in.
2. Open `/cart` to adjust quantities, remove items, or clear your cart. Orders of `$75.00` or more automatically receive free shipping (`$7.99` otherwise).
3. Click **Proceed to Checkout** (`/checkout`), confirm your shipping details, and select:
   - **Cash on Delivery (`COD`):** Immediately confirms the order (`/order/confirmation/<id>`), deducts stock, and logs a `Pending` COD payment record.
   - **Online Payment (Simulated) (`DUMMY_ONLINE`):** Opens `/payment/<id>` where you can choose **Approve Payment** (`/payment/success/<id>`) or **Simulate Decline** (`/payment/failure/<id>`) with synthetic 4-digit card suffixes (`4242` / `0002`), or switch to COD.

---

## 5. User Dashboard, Profile, Orders & Uploads

- **Dashboard (`/dashboard`):** Displays profile completion progress, order count, uploaded file count, recent orders table, and recommended products.
- **Order History (`/orders`) & Order Detail (`/orders/<id>`):** Track order status (`Pending` → `Confirmed` → `Processing` → `Shipped` → `Delivered` or `Cancelled`), inspect simulated payment transactions, or cancel `Pending`/`Confirmed` orders (automatically restoring inventory).
- **Profile (`/profile`):** Update name, phone, shipping address, avatar, or password.
- **My Uploads (`/uploads`):** Upload profile pictures (`png`, `jpg`, `jpeg`, `webp`) and customer documents (`pdf`, `txt`, `png`, `jpg`, `jpeg`) up to 2 MB, preview/download your files, or delete them.

---

## 6. Vulnerability Demonstration Pages & Local Testing Workflow

1. Sign in as the store administrator at `/admin/login` (`storeadmin` / `AdminDemo#2026`).
2. Explore the **Admin Dashboard (`/admin/dashboard`)** and management tabs (**Categories**, **Orders & Payments**, **Users**, **Reviews**).
3. Use the **Cloud Lab (`/admin/cloud-lab`)** UI for interactive Phase 5 demonstrations (`DS-035`–`DS-040`), and call the admin-authenticated lab endpoints for Phase 4 (`/admin/sast-lab/...`) and Phase 6 (`/admin/api-lab/...`).
4. Review static secret fixtures (`DS-001`–`DS-013`) in `app/integrations/`, `app/payment_config.py`, and `app/fixtures/`, and static SCA manifests (`DS-047`–`DS-052`) in `sca_demo/`.
5. Run the automated test suite (`python -m pytest -v`) after any local experimentation to confirm all 35 checks pass.
