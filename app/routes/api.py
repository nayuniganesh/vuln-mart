"""Authenticated and public REST API endpoints for VulnMart."""

import math
import re
from flask import Blueprint, g, jsonify, request

from app.auth import api_admin_required, api_customer_required, api_login_required
from app.db import get_cart_summary, get_db, get_or_create_cart_id
from app.routes.orders import create_order_from_cart, process_dummy_online_payment

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _row_to_dict(row) -> dict:
    """Convert sqlite3.Row to a plain dictionary."""
    return dict(row) if row is not None else {}


def _slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "product"


# ---------------------------------------------------------------------------
# User APIs
# ---------------------------------------------------------------------------


@api_bp.route("/users", methods=["GET"])
@api_admin_required
def list_users():
    """Return sanitized list of registered users (admin only)."""
    db = get_db()
    rows = db.execute(
        """
        SELECT id, full_name, username, email, is_active, created_at
        FROM users
        ORDER BY id DESC
        """
    ).fetchall()
    return jsonify({"users": [_row_to_dict(r) for r in rows]}), 200


@api_bp.route("/users/<int:user_id>", methods=["GET"])
@api_login_required
def get_user(user_id: int):
    """Return user details if requested by the account owner or an administrator."""
    current_user = g.get("current_user")
    current_admin = g.get("current_admin")
    if current_admin is None and (current_user is None or int(current_user["id"]) != user_id):
        return jsonify({"error": "Access denied."}), 403

    db = get_db()
    user = db.execute(
        """
        SELECT id, full_name, username, email, phone, shipping_address,
               is_active, created_at, updated_at
        FROM users
        WHERE id = ?
        """,
        (user_id,),
    ).fetchone()
    if user is None:
        return jsonify({"error": "User not found."}), 404

    return jsonify({"user": _row_to_dict(user)}), 200


@api_bp.route("/profile", methods=["GET"])
@api_customer_required
def get_my_profile():
    """Return the authenticated customer's profile and summary counts."""
    db = get_db()
    user = g.current_user
    order_count = db.execute(
        "SELECT COUNT(*) FROM orders WHERE user_id = ?",
        (user["id"],),
    ).fetchone()[0]
    return (
        jsonify(
            {
                "profile": {
                    "id": user["id"],
                    "full_name": user["full_name"],
                    "username": user["username"],
                    "email": user["email"],
                    "phone": user["phone"],
                    "shipping_address": user["shipping_address"],
                    "created_at": user["created_at"],
                },
                "order_count": order_count,
            }
        ),
        200,
    )


# ---------------------------------------------------------------------------
# Product & Category APIs
# ---------------------------------------------------------------------------


@api_bp.route("/categories", methods=["GET"])
def list_categories():
    """Return all categories with active product counts."""
    db = get_db()
    rows = db.execute(
        """
        SELECT c.id, c.name, c.slug, c.description, c.icon_class,
               COUNT(p.id) AS product_count
        FROM categories c
        LEFT JOIN products p ON p.category_id = c.id AND p.is_active = 1
        GROUP BY c.id
        ORDER BY c.name ASC
        """
    ).fetchall()
    return jsonify({"categories": [_row_to_dict(r) for r in rows]}), 200


@api_bp.route("/products", methods=["GET"])
def list_products():
    """Return active products with optional search, category filter, sort, and pagination."""
    db = get_db()
    q = request.args.get("q", "").strip()
    category_slug = request.args.get("category", "").strip()
    sort_by = request.args.get("sort", "featured").strip()
    page = max(1, request.args.get("page", 1, type=int) or 1)
    per_page = min(50, max(1, request.args.get("per_page", 12, type=int) or 12))

    where_clauses = ["p.is_active = 1"]
    params: list = []

    if q:
        like_term = f"%{q}%"
        where_clauses.append(
            "(p.name LIKE ? OR p.short_description LIKE ? OR p.description LIKE ? OR c.name LIKE ?)"
        )
        params.extend([like_term, like_term, like_term, like_term])

    if category_slug:
        where_clauses.append("c.slug = ?")
        params.append(category_slug)

    order_map = {
        "featured": "p.is_featured DESC, p.rating DESC, p.id ASC",
        "price_asc": "p.price ASC, p.id ASC",
        "price_desc": "p.price DESC, p.id ASC",
        "rating": "p.rating DESC, p.review_count DESC",
        "newest": "p.created_at DESC, p.id DESC",
    }
    order_sql = order_map.get(sort_by, order_map["featured"])
    where_sql = " AND ".join(where_clauses)

    total_count = db.execute(
        f"""
        SELECT COUNT(*)
        FROM products p
        JOIN categories c ON p.category_id = c.id
        WHERE {where_sql}
        """,
        params,
    ).fetchone()[0]

    total_pages = max(1, math.ceil(total_count / per_page))
    offset = (page - 1) * per_page

    rows = db.execute(
        f"""
        SELECT p.id, p.sku, p.name, p.slug, p.short_description, p.description,
               p.price, p.compare_at_price, p.stock_quantity, p.image_path,
               p.rating, p.review_count, p.is_featured,
               c.id AS category_id, c.name AS category_name, c.slug AS category_slug
        FROM products p
        JOIN categories c ON p.category_id = c.id
        WHERE {where_sql}
        ORDER BY {order_sql}
        LIMIT ? OFFSET ?
        """,
        [*params, per_page, offset],
    ).fetchall()

    return (
        jsonify(
            {
                "products": [_row_to_dict(r) for r in rows],
                "pagination": {
                    "page": page,
                    "per_page": per_page,
                    "total_count": total_count,
                    "total_pages": total_pages,
                },
            }
        ),
        200,
    )


@api_bp.route("/products/<int:product_id>", methods=["GET"])
def get_product(product_id: int):
    """Return details and customer reviews for a single active product."""
    db = get_db()
    product = db.execute(
        """
        SELECT p.id, p.sku, p.name, p.slug, p.short_description, p.description,
               p.price, p.compare_at_price, p.stock_quantity, p.image_path,
               p.rating, p.review_count, p.is_featured,
               c.id AS category_id, c.name AS category_name, c.slug AS category_slug
        FROM products p
        JOIN categories c ON p.category_id = c.id
        WHERE p.id = ? AND p.is_active = 1
        """,
        (product_id,),
    ).fetchone()
    if product is None:
        return jsonify({"error": "Product not found."}), 404

    reviews = db.execute(
        """
        SELECT r.id, r.rating, r.title, r.comment, r.created_at,
               u.full_name AS reviewer_name, u.username AS reviewer_username
        FROM reviews r
        JOIN users u ON r.user_id = u.id
        WHERE r.product_id = ?
        ORDER BY r.created_at DESC, r.id DESC
        """,
        (product_id,),
    ).fetchall()

    return (
        jsonify(
            {
                "product": _row_to_dict(product),
                "reviews": [_row_to_dict(r) for r in reviews],
            }
        ),
        200,
    )


# ---------------------------------------------------------------------------
# Cart APIs
# ---------------------------------------------------------------------------


def _serialize_cart(summary: dict) -> dict:
    return {
        "cart_id": summary["cart_id"],
        "item_count": summary["item_count"],
        "subtotal": summary["subtotal"],
        "shipping_fee": summary["shipping_fee"],
        "total": summary["total"],
        "items": [_row_to_dict(item) for item in summary["items"]],
    }


@api_bp.route("/cart", methods=["GET"])
@api_customer_required
def get_cart():
    """Return the authenticated customer's shopping cart."""
    db = get_db()
    summary = get_cart_summary(db, g.current_user["id"])
    return jsonify(_serialize_cart(summary)), 200


@api_bp.route("/cart/add", methods=["POST"])
@api_customer_required
def api_add_to_cart():
    """Add a product to the authenticated customer's cart."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        payload = request.form

    try:
        product_id = int(payload.get("product_id", 0))
        quantity = int(payload.get("quantity", 1))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid product_id or quantity."}), 400

    if product_id <= 0 or quantity <= 0:
        return jsonify({"error": "product_id and quantity must be positive integers."}), 400

    db = get_db()
    product = db.execute(
        "SELECT id, name, stock_quantity, is_active FROM products WHERE id = ?",
        (product_id,),
    ).fetchone()
    if product is None or not product["is_active"]:
        return jsonify({"error": "Product not found or unavailable."}), 404

    if int(product["stock_quantity"]) <= 0:
        return jsonify({"error": "Product is out of stock."}), 400

    user_id = g.current_user["id"]
    cart_id = get_or_create_cart_id(db, user_id)
    existing = db.execute(
        "SELECT id, quantity FROM cart_items WHERE cart_id = ? AND product_id = ?",
        (cart_id, product_id),
    ).fetchone()

    new_qty = quantity + (int(existing["quantity"]) if existing else 0)
    if new_qty > int(product["stock_quantity"]):
        return (
            jsonify(
                {
                    "error": f"Requested quantity exceeds available stock ({product['stock_quantity']})."
                }
            ),
            400,
        )

    if existing:
        db.execute("UPDATE cart_items SET quantity = ? WHERE id = ?", (new_qty, existing["id"]))
    else:
        db.execute(
            "INSERT INTO cart_items (cart_id, product_id, quantity) VALUES (?, ?, ?)",
            (cart_id, product_id, new_qty),
        )
    db.execute("UPDATE cart SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (cart_id,))
    db.commit()

    summary = get_cart_summary(db, user_id)
    return jsonify({"message": "Item added to cart.", "cart": _serialize_cart(summary)}), 200


@api_bp.route("/cart/remove/<int:item_id>", methods=["DELETE"])
@api_customer_required
def api_remove_from_cart(item_id: int):
    """Remove an item from the authenticated customer's cart by cart_item id."""
    db = get_db()
    user_id = g.current_user["id"]
    row = db.execute(
        """
        SELECT ci.id, ci.cart_id
        FROM cart_items ci
        JOIN cart c ON ci.cart_id = c.id
        WHERE ci.id = ? AND c.user_id = ?
        """,
        (item_id, user_id),
    ).fetchone()

    if row is None:
        return jsonify({"error": "Cart item not found."}), 404

    db.execute("DELETE FROM cart_items WHERE id = ?", (item_id,))
    db.execute("UPDATE cart SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (row["cart_id"],))
    db.commit()

    summary = get_cart_summary(db, user_id)
    return jsonify({"message": "Item removed from cart.", "cart": _serialize_cart(summary)}), 200


# ---------------------------------------------------------------------------
# Order APIs
# ---------------------------------------------------------------------------


@api_bp.route("/orders", methods=["GET"])
@api_login_required
def api_list_orders():
    """Return orders for the current customer, or all orders for an administrator."""
    db = get_db()
    if g.get("current_admin") is not None:
        rows = db.execute(
            """
            SELECT o.*, u.username AS customer_username
            FROM orders o
            JOIN users u ON o.user_id = u.id
            ORDER BY o.created_at DESC, o.id DESC
            """
        ).fetchall()
    else:
        rows = db.execute(
            """
            SELECT * FROM orders
            WHERE user_id = ?
            ORDER BY created_at DESC, id DESC
            """,
            (g.current_user["id"],),
        ).fetchall()
    return jsonify({"orders": [_row_to_dict(r) for r in rows]}), 200


@api_bp.route("/orders/<int:order_id>", methods=["GET"])
@api_login_required
def api_get_order(order_id: int):
    """Return a specific order with its items and payments (owner or admin only)."""
    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        return jsonify({"error": "Order not found."}), 404

    current_admin = g.get("current_admin")
    current_user = g.get("current_user")
    if current_admin is None and (
        current_user is None or int(order["user_id"]) != int(current_user["id"])
    ):
        return jsonify({"error": "Access denied."}), 403

    items = db.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,)).fetchall()
    payments = db.execute(
        "SELECT * FROM payments WHERE order_id = ? ORDER BY id DESC",
        (order_id,),
    ).fetchall()

    return (
        jsonify(
            {
                "order": _row_to_dict(order),
                "items": [_row_to_dict(i) for i in items],
                "payments": [_row_to_dict(p) for p in payments],
            }
        ),
        200,
    )


@api_bp.route("/orders/create", methods=["POST"])
@api_customer_required
def api_create_order():
    """Create a new order from the authenticated customer's cart."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "JSON request body is required."}), 400

    user = g.current_user
    shipping_name = str(payload.get("shipping_name", user["full_name"] or "")).strip()
    shipping_phone = str(payload.get("shipping_phone", user["phone"] or "")).strip()
    shipping_address = str(payload.get("shipping_address", user["shipping_address"] or "")).strip()
    notes = str(payload.get("notes", "")).strip()
    payment_method = str(payload.get("payment_method", "COD")).strip().upper()
    simulate_outcome = str(payload.get("simulate_outcome", "success")).strip().lower()
    card_last4 = str(payload.get("card_last4", "4242")).strip()

    if len(shipping_name) < 2 or len(shipping_address) < 5:
        return jsonify({"error": "Valid shipping_name and shipping_address are required."}), 400

    db = get_db()
    order_id, err = create_order_from_cart(
        db,
        user,
        shipping_name,
        shipping_phone,
        shipping_address,
        notes,
        payment_method,
    )
    if err:
        return jsonify({"error": err}), 400

    payment_message = "Order confirmed with Cash on Delivery."
    if payment_method == "DUMMY_ONLINE":
        order_row = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
        _, payment_message = process_dummy_online_payment(
            db, order_row, user["id"], simulate_outcome, card_last4
        )

    order = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    items = db.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,)).fetchall()
    payments = db.execute(
        "SELECT * FROM payments WHERE order_id = ? ORDER BY id DESC",
        (order_id,),
    ).fetchall()

    return (
        jsonify(
            {
                "message": payment_message,
                "order": _row_to_dict(order),
                "items": [_row_to_dict(i) for i in items],
                "payments": [_row_to_dict(p) for p in payments],
            }
        ),
        201,
    )


# ---------------------------------------------------------------------------
# Admin APIs
# ---------------------------------------------------------------------------


@api_bp.route("/admin/dashboard", methods=["GET"])
@api_admin_required
def api_admin_dashboard():
    """Return store metrics and recent activity for administrators."""
    db = get_db()
    total_users = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    total_products = db.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    total_orders = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    total_revenue = db.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM payments WHERE payment_status = 'Success'"
    ).fetchone()[0]

    recent_orders = db.execute(
        """
        SELECT o.id, o.order_number, o.status, o.total_amount, o.created_at,
               u.username AS customer_username
        FROM orders o
        JOIN users u ON o.user_id = u.id
        ORDER BY o.created_at DESC, o.id DESC
        LIMIT 5
        """
    ).fetchall()

    recent_users = db.execute(
        """
        SELECT id, full_name, username, email, created_at
        FROM users
        ORDER BY created_at DESC, id DESC
        LIMIT 5
        """
    ).fetchall()

    return (
        jsonify(
            {
                "metrics": {
                    "total_users": total_users,
                    "total_products": total_products,
                    "total_orders": total_orders,
                    "total_revenue": round(float(total_revenue), 2),
                },
                "recent_orders": [_row_to_dict(r) for r in recent_orders],
                "recent_users": [_row_to_dict(r) for r in recent_users],
            }
        ),
        200,
    )


@api_bp.route("/admin/products", methods=["POST"])
@api_admin_required
def api_admin_create_product():
    """Create a new product via JSON payload (admin only)."""
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        return jsonify({"error": "JSON request body is required."}), 400

    name = str(payload.get("name", "")).strip()
    sku = str(payload.get("sku", "")).strip().upper()
    short_description = str(payload.get("short_description", "")).strip()
    description = str(payload.get("description", "")).strip()
    image_path = str(payload.get("image_path", "images/products/placeholder.svg")).strip()
    is_featured = 1 if payload.get("is_featured") else 0
    is_active = 1 if payload.get("is_active", True) else 0

    try:
        category_id = int(payload.get("category_id"))
        price = round(float(payload.get("price")), 2)
        compare_raw = payload.get("compare_at_price")
        compare_at_price = round(float(compare_raw), 2) if compare_raw not in (None, "") else None
        stock_quantity = int(payload.get("stock_quantity", 0))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid numeric values for category_id, price, or stock_quantity."}), 400

    if not name or not sku or not short_description or not description:
        return jsonify({"error": "name, sku, short_description, and description are required."}), 400
    if price < 0 or stock_quantity < 0 or (compare_at_price is not None and compare_at_price < 0):
        return jsonify({"error": "Price and stock quantity cannot be negative."}), 400

    db = get_db()
    if db.execute("SELECT id FROM categories WHERE id = ?", (category_id,)).fetchone() is None:
        return jsonify({"error": "Category not found."}), 404
    if db.execute("SELECT id FROM products WHERE upper(sku) = upper(?)", (sku,)).fetchone() is not None:
        return jsonify({"error": f"SKU '{sku}' already exists."}), 409

    base_slug = _slugify(name)
    slug = base_slug
    suffix = 1
    while db.execute("SELECT id FROM products WHERE slug = ?", (slug,)).fetchone() is not None:
        suffix += 1
        slug = f"{base_slug}-{suffix}"

    cur = db.execute(
        """
        INSERT INTO products (
            category_id, sku, name, slug, short_description, description,
            price, compare_at_price, stock_quantity, image_path, is_featured, is_active
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            category_id,
            sku,
            name,
            slug,
            short_description,
            description,
            price,
            compare_at_price,
            stock_quantity,
            image_path,
            is_featured,
            is_active,
        ),
    )
    db.commit()
    created = db.execute("SELECT * FROM products WHERE id = ?", (cur.lastrowid,)).fetchone()
    return jsonify({"message": "Product created.", "product": _row_to_dict(created)}), 201
