"""Phase 1 & Phase 2 regression tests: storefront, auth, cart, orders, reviews, uploads, admin, APIs."""

import contextlib
import io
import sqlite3

from tests.conftest import extract_csrf, login_admin, login_customer


def test_homepage_catalog_search_and_product_detail(client):
    home = client.get("/")
    assert home.status_code == 200
    assert "VulnMart" in home.get_data(as_text=True)

    catalog = client.get("/products")
    assert catalog.status_code == 200
    assert "Showing 12 products" in catalog.get_data(as_text=True)

    search = client.get("/products?q=AeroPulse")
    assert search.status_code == 200
    assert "AeroPulse Wireless ANC Headphones" in search.get_data(as_text=True)

    detail = client.get("/product/1")
    assert detail.status_code == 200
    assert "VM-EL-1001" in detail.get_data(as_text=True)

    assert client.get("/product/99999").status_code == 404


def test_user_registration_login_profile_and_logout(client, app):
    reg_page = client.get("/register")
    csrf = extract_csrf(reg_page.get_data(as_text=True))
    reg = client.post(
        "/register",
        data={
            "csrf_token": csrf,
            "full_name": "Samira Patel",
            "username": "samira.patel",
            "email": "samira.patel@example.com",
            "phone": "+1 555 9876",
            "shipping_address": "100 Main St, Austin, TX",
            "password": "StrongPass#2026",
            "confirm_password": "StrongPass#2026",
        },
        follow_redirects=True,
    )
    assert reg.status_code == 200
    assert "Your VulnMart account has been created!" in reg.get_data(as_text=True)

    with contextlib.closing(sqlite3.connect(str(app.config["DATABASE_PATH"]))) as conn:
        pw_hash = conn.execute(
            "SELECT password_hash FROM users WHERE username = 'samira.patel'"
        ).fetchone()[0]
        assert pw_hash != "StrongPass#2026" and ":" in pw_hash

    csrf = login_customer(client, "samira.patel", "StrongPass#2026")
    prof = client.post(
        "/profile",
        data={
            "csrf_token": csrf,
            "action": "update_profile",
            "full_name": "Samira R. Patel",
            "phone": "+1 555 1111",
            "shipping_address": "200 Congress Ave, Austin, TX",
        },
        follow_redirects=True,
    )
    assert "Samira R. Patel" in prof.get_data(as_text=True)

    csrf = extract_csrf(prof.get_data(as_text=True))
    out = client.post("/logout", data={"csrf_token": csrf}, follow_redirects=True)
    assert "You have been signed out safely." in out.get_data(as_text=True)
    assert client.get("/dashboard", follow_redirects=False).status_code == 302


def test_cart_checkout_dummy_payment_and_order_management(client, app):
    csrf = login_customer(client)
    add_res = client.post(
        "/cart/add",
        data={"csrf_token": csrf, "product_id": "2", "quantity": "2"},
        follow_redirects=True,
    )
    assert add_res.status_code == 200
    assert "Lumina Smart Desk Lamp Pro" in add_res.get_data(as_text=True)

    csrf = extract_csrf(add_res.get_data(as_text=True))
    checkout = client.post(
        "/checkout",
        data={
            "csrf_token": csrf,
            "shipping_name": "Alex Rivera",
            "shipping_phone": "+1 555 234 5678",
            "shipping_address": "742 Evergreen Terrace, Portland, OR",
            "payment_method": "DUMMY_ONLINE",
        },
        follow_redirects=True,
    )
    assert "Complete Payment" in checkout.get_data(as_text=True)

    with contextlib.closing(sqlite3.connect(str(app.config["DATABASE_PATH"]))) as conn:
        order_id = conn.execute("SELECT MAX(id) FROM orders").fetchone()[0]

    csrf = extract_csrf(checkout.get_data(as_text=True))
    fail_res = client.post(
        f"/payment/{order_id}",
        data={
            "csrf_token": csrf,
            "payment_action": "dummy_online",
            "simulate_outcome": "fail",
            "card_last4": "0002",
        },
        follow_redirects=True,
    )
    assert "Simulated Payment Failed" in fail_res.get_data(as_text=True)

    pay_page = client.get(f"/payment/{order_id}")
    csrf = extract_csrf(pay_page.get_data(as_text=True))
    ok_res = client.post(
        f"/payment/{order_id}",
        data={
            "csrf_token": csrf,
            "payment_action": "dummy_online",
            "simulate_outcome": "success",
            "card_last4": "4242",
        },
        follow_redirects=True,
    )
    assert "Payment Successful!" in ok_res.get_data(as_text=True)

    history = client.get("/orders")
    assert history.status_code == 200

    detail = client.get(f"/orders/{order_id}")
    csrf = extract_csrf(detail.get_data(as_text=True))
    cancelled = client.post(
        f"/orders/{order_id}/cancel",
        data={"csrf_token": csrf},
        follow_redirects=True,
    )
    assert "Cancelled" in cancelled.get_data(as_text=True)


def test_reviews_escaped_and_secure_file_uploads(client, app):
    csrf = login_customer(client)
    prod = client.get("/product/4")
    csrf = extract_csrf(prod.get_data(as_text=True))

    # Live review rendering must escape any HTML/script tags safely
    rev = client.post(
        "/product/4/reviews",
        data={
            "csrf_token": csrf,
            "rating": "5",
            "title": "Great bag",
            "comment": "<script>alert('xss')</script> Solid zippers.",
        },
        follow_redirects=True,
    )
    html = rev.get_data(as_text=True)
    assert "<script>alert('xss')</script>" not in html
    assert "&lt;script&gt;alert(&#39;xss&#39;)&lt;/script&gt;" in html

    # Secure file upload rejects invalid magic bytes and bad extensions
    up_page = client.get("/uploads")
    csrf = extract_csrf(up_page.get_data(as_text=True))
    bad_ext = client.post(
        "/uploads/document",
        data={"csrf_token": csrf, "file": (io.BytesIO(b"test"), "payload.php")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert "is not allowed" in bad_ext.get_data(as_text=True)

    valid_pdf = b"%PDF-1.4\n%%EOF"
    good_pdf = client.post(
        "/uploads/document",
        data={"csrf_token": csrf, "description": "Invoice", "file": (io.BytesIO(valid_pdf), "invoice.pdf")},
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert "uploaded successfully" in good_pdf.get_data(as_text=True)

    with contextlib.closing(sqlite3.connect(str(app.config["DATABASE_PATH"]))) as conn:
        doc_id = conn.execute("SELECT MAX(id) FROM uploads").fetchone()[0]

    dl = client.get(f"/uploads/file/{doc_id}?download=1")
    assert dl.status_code == 200
    assert dl.data == valid_pdf


def test_admin_dashboard_and_rest_apis(client):
    csrf = login_customer(client)
    assert client.get("/api/products").status_code == 200
    assert client.get("/api/categories").status_code == 200
    assert client.get("/api/profile").status_code == 200
    assert client.get("/api/users/2").status_code == 403
    assert client.get("/api/admin/dashboard").status_code == 403

    cart_add = client.post(
        "/api/cart/add",
        json={"product_id": 1, "quantity": 1},
        headers={"X-CSRF-Token": csrf},
    )
    assert cart_add.status_code == 200
    item_id = cart_add.get_json()["cart"]["items"][0]["item_id"]

    cart_del = client.delete(f"/api/cart/remove/{item_id}", headers={"X-CSRF-Token": csrf})
    assert cart_del.status_code == 200

    csrf_a = login_admin(client)
    assert client.get("/admin/dashboard").status_code == 200
    assert client.get("/admin/categories").status_code == 200
    assert client.get("/admin/orders").status_code == 200
    assert client.get("/admin/users").status_code == 200
    assert client.get("/admin/reviews").status_code == 200
    assert client.get("/api/admin/dashboard").status_code == 200
    assert client.get("/api/users").status_code == 200

    prod_api = client.post(
        "/api/admin/products",
        json={
            "category_id": 1,
            "sku": "VM-TEST-888",
            "name": "Pytest API Speaker",
            "short_description": "Compact test speaker.",
            "description": "Created via Admin REST API test.",
            "price": 89.99,
            "stock_quantity": 10,
        },
        headers={"X-CSRF-Token": csrf_a},
    )
    assert prod_api.status_code == 201
