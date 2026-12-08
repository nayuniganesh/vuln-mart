"""Administrator routes: Admin login, logout, dashboard, and basic product management."""

import re
import secrets
from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for

from app.auth import admin_required, is_safe_redirect_url, verify_password
from app.db import get_db, recalculate_product_rating

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

AVAILABLE_PRODUCT_IMAGES = [
    ("Wireless Headphones", "images/products/headphones.svg"),
    ("Smart Desk Lamp", "images/products/desk-lamp.svg"),
    ("Ceramic Pour-Over Set", "images/products/coffee-set.svg"),
    ("Commuter Backpack", "images/products/backpack.svg"),
    ("Mechanical Keyboard", "images/products/keyboard.svg"),
    ("Insulated Bottle", "images/products/bottle.svg"),
    ("Bluetooth Speaker", "images/products/speaker.svg"),
    ("Cotton Hoodie", "images/products/hoodie.svg"),
    ("Cork Yoga Mat", "images/products/yogamat.svg"),
    ("Aluminum Laptop Stand", "images/products/laptop-stand.svg"),
    ("Linen Throw Blanket", "images/products/blanket.svg"),
    ("AMOLED Smartwatch", "images/products/smartwatch.svg"),
    ("Generic Placeholder", "images/products/placeholder.svg"),
]


def _slugify(text: str) -> str:
    """Convert a product title into a clean URL-safe slug."""
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "product"


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate a store administrator."""
    if g.get("current_admin") is not None:
        return redirect(url_for("admin.dashboard"))

    next_url = request.args.get("next", "") or request.form.get("next", "")
    identifier = ""

    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")

        if not identifier or not password:
            flash("Please provide both administrator username/email and password.", "danger")
            return render_template("admin/login.html", identifier=identifier, next_url=next_url), 400

        db = get_db()
        admin = db.execute(
            """
            SELECT id, full_name, username, email, password_hash, role, is_active
            FROM admins
            WHERE lower(username) = lower(?) OR lower(email) = lower(?)
            """,
            (identifier, identifier),
        ).fetchone()

        if admin is None or not admin["is_active"] or not verify_password(admin["password_hash"], password):
            flash("Invalid administrator credentials.", "danger")
            return render_template("admin/login.html", identifier=identifier, next_url=next_url), 401

        db.execute(
            "UPDATE admins SET last_login_at = CURRENT_TIMESTAMP WHERE id = ?",
            (admin["id"],),
        )
        db.commit()

        session["admin_id"] = admin["id"]
        session["_csrf_token"] = secrets.token_hex(32)

        flash(f"Signed in as {admin['full_name']} ({admin['role']}).", "success")
        if next_url and is_safe_redirect_url(next_url):
            return redirect(next_url)
        return redirect(url_for("admin.dashboard"))

    return render_template("admin/login.html", identifier=identifier, next_url=next_url)


@admin_bp.route("/logout", methods=["POST"])
@admin_required
def logout():
    """Sign out of the administrator console."""
    session.pop("admin_id", None)
    session["_csrf_token"] = secrets.token_hex(32)
    flash("Administrator session ended.", "info")
    return redirect(url_for("admin.login"))


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    """Render the admin dashboard with store KPIs and product management table."""
    db = get_db()
    admin = g.current_admin

    search_query = request.args.get("q", "").strip()
    category_filter = request.args.get("category_id", type=int)

    where_clauses = ["1 = 1"]
    params: list = []

    if search_query:
        like_term = f"%{search_query}%"
        where_clauses.append("(p.name LIKE ? OR p.sku LIKE ? OR c.name LIKE ?)")
        params.extend([like_term, like_term, like_term])

    if category_filter:
        where_clauses.append("p.category_id = ?")
        params.append(category_filter)

    products = db.execute(
        f"""
        SELECT p.*, c.name AS category_name
        FROM products p
        JOIN categories c ON p.category_id = c.id
        WHERE {' AND '.join(where_clauses)}
        ORDER BY p.id DESC
        """,
        params,
    ).fetchall()

    categories = db.execute("SELECT * FROM categories ORDER BY name ASC").fetchall()

    stats = db.execute(
        """
        SELECT
            COUNT(*) AS total_products,
            SUM(CASE WHEN is_active = 1 THEN 1 ELSE 0 END) AS active_products,
            SUM(CASE WHEN stock_quantity <= 20 THEN 1 ELSE 0 END) AS low_stock_products,
            COALESCE(SUM(stock_quantity), 0) AS total_units
        FROM products
        """
    ).fetchone()

    user_count = db.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    order_count = db.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
    total_revenue = db.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM payments WHERE payment_status = 'Success'"
    ).fetchone()[0]

    recent_orders = db.execute(
        """
        SELECT o.id, o.order_number, o.status, o.total_amount, o.created_at,
               u.full_name AS customer_name, u.username AS customer_username
        FROM orders o
        JOIN users u ON o.user_id = u.id
        ORDER BY o.created_at DESC, o.id DESC
        LIMIT 5
        """
    ).fetchall()

    recent_users = db.execute(
        """
        SELECT id, full_name, username, email, is_active, created_at
        FROM users
        ORDER BY created_at DESC, id DESC
        LIMIT 5
        """
    ).fetchall()

    return render_template(
        "admin/dashboard.html",
        admin=admin,
        products=products,
        categories=categories,
        stats=stats,
        user_count=user_count,
        order_count=order_count,
        total_revenue=round(float(total_revenue), 2),
        recent_orders=recent_orders,
        recent_users=recent_users,
        search_query=search_query,
        category_filter=category_filter,
        image_choices=AVAILABLE_PRODUCT_IMAGES,
    )


@admin_bp.route("/products/add", methods=["POST"])
@admin_required
def add_product():
    """Create a new product from the admin dashboard."""
    db = get_db()

    name = request.form.get("name", "").strip()
    sku = request.form.get("sku", "").strip().upper()
    category_id = request.form.get("category_id", type=int)
    short_description = request.form.get("short_description", "").strip()
    description = request.form.get("description", "").strip()
    price_raw = request.form.get("price", "").strip()
    compare_raw = request.form.get("compare_at_price", "").strip()
    stock_raw = request.form.get("stock_quantity", "0").strip()
    image_path = request.form.get("image_path", "images/products/placeholder.svg").strip()
    is_featured = 1 if request.form.get("is_featured") == "1" else 0
    is_active = 1 if request.form.get("is_active", "1") == "1" else 0

    valid_images = {path for _, path in AVAILABLE_PRODUCT_IMAGES}
    if image_path not in valid_images:
        image_path = "images/products/placeholder.svg"

    try:
        price = round(float(price_raw), 2)
        compare_at_price = round(float(compare_raw), 2) if compare_raw else None
        stock_quantity = int(stock_raw)
    except ValueError:
        flash("Please enter valid numeric values for price and stock quantity.", "danger")
        return redirect(url_for("admin.dashboard"))

    if not name or not sku or not category_id or not short_description or not description:
        flash("All required product fields must be filled out.", "danger")
        return redirect(url_for("admin.dashboard"))

    if price < 0 or stock_quantity < 0 or (compare_at_price is not None and compare_at_price < 0):
        flash("Prices and stock quantity cannot be negative.", "danger")
        return redirect(url_for("admin.dashboard"))

    category_exists = db.execute(
        "SELECT id FROM categories WHERE id = ?",
        (category_id,),
    ).fetchone()
    if category_exists is None:
        flash("Selected category does not exist.", "danger")
        return redirect(url_for("admin.dashboard"))

    sku_exists = db.execute("SELECT id FROM products WHERE upper(sku) = upper(?)", (sku,)).fetchone()
    if sku_exists is not None:
        flash(f"SKU '{sku}' already exists. Please use a unique SKU.", "danger")
        return redirect(url_for("admin.dashboard"))

    base_slug = _slugify(name)
    slug = base_slug
    suffix = 1
    while db.execute("SELECT id FROM products WHERE slug = ?", (slug,)).fetchone() is not None:
        suffix += 1
        slug = f"{base_slug}-{suffix}"

    db.execute(
        """
        INSERT INTO products (
            category_id, sku, name, slug, short_description, description,
            price, compare_at_price, stock_quantity, image_path,
            is_featured, is_active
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
    flash(f"Product '{name}' has been added to the catalog.", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/products/<int:product_id>/edit", methods=["GET", "POST"])
@admin_required
def edit_product(product_id: int):
    """Edit an existing product's metadata, pricing, and inventory."""
    db = get_db()
    product = db.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()
    if product is None:
        abort(404)

    categories = db.execute("SELECT * FROM categories ORDER BY name ASC").fetchall()

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        sku = request.form.get("sku", "").strip().upper()
        category_id = request.form.get("category_id", type=int)
        short_description = request.form.get("short_description", "").strip()
        description = request.form.get("description", "").strip()
        price_raw = request.form.get("price", "").strip()
        compare_raw = request.form.get("compare_at_price", "").strip()
        stock_raw = request.form.get("stock_quantity", "0").strip()
        image_path = request.form.get("image_path", product["image_path"]).strip()
        is_featured = 1 if request.form.get("is_featured") == "1" else 0
        is_active = 1 if request.form.get("is_active") == "1" else 0

        valid_images = {path for _, path in AVAILABLE_PRODUCT_IMAGES}
        if image_path not in valid_images:
            image_path = product["image_path"]

        try:
            price = round(float(price_raw), 2)
            compare_at_price = round(float(compare_raw), 2) if compare_raw else None
            stock_quantity = int(stock_raw)
        except ValueError:
            flash("Invalid numeric values for price or stock quantity.", "danger")
            return redirect(url_for("admin.edit_product", product_id=product_id))

        if not name or not sku or not category_id or not short_description or not description:
            flash("All required product fields must be provided.", "danger")
            return redirect(url_for("admin.edit_product", product_id=product_id))

        if price < 0 or stock_quantity < 0 or (compare_at_price is not None and compare_at_price < 0):
            flash("Prices and stock quantity cannot be negative.", "danger")
            return redirect(url_for("admin.edit_product", product_id=product_id))

        dup_sku = db.execute(
            "SELECT id FROM products WHERE upper(sku) = upper(?) AND id != ?",
            (sku, product_id),
        ).fetchone()
        if dup_sku is not None:
            flash(f"SKU '{sku}' is already assigned to another product.", "danger")
            return redirect(url_for("admin.edit_product", product_id=product_id))

        db.execute(
            """
            UPDATE products
            SET category_id = ?, sku = ?, name = ?, short_description = ?, description = ?,
                price = ?, compare_at_price = ?, stock_quantity = ?, image_path = ?,
                is_featured = ?, is_active = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (
                category_id,
                sku,
                name,
                short_description,
                description,
                price,
                compare_at_price,
                stock_quantity,
                image_path,
                is_featured,
                is_active,
                product_id,
            ),
        )
        db.commit()
        flash(f"Product '{name}' updated successfully.", "success")
        return redirect(url_for("admin.dashboard"))

    return render_template(
        "admin/edit_product.html",
        product=product,
        categories=categories,
        image_choices=AVAILABLE_PRODUCT_IMAGES,
    )


@admin_bp.route("/products/<int:product_id>/delete", methods=["POST"])
@admin_required
def delete_product(product_id: int):
    """Remove a product from the catalog."""
    db = get_db()
    product = db.execute("SELECT id, name FROM products WHERE id = ?", (product_id,)).fetchone()
    if product is None:
        flash("Product not found.", "warning")
        return redirect(url_for("admin.dashboard"))

    db.execute("DELETE FROM products WHERE id = ?", (product_id,))
    db.commit()
    flash(f"Product '{product['name']}' has been deleted.", "info")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/products/<int:product_id>/stock", methods=["POST"])
@admin_required
def update_product_stock(product_id: int):
    """Quickly update product stock quantity from the admin inventory table."""
    db = get_db()
    product = db.execute("SELECT id, name FROM products WHERE id = ?", (product_id,)).fetchone()
    if product is None:
        flash("Product not found.", "warning")
        return redirect(url_for("admin.dashboard"))

    stock_quantity = request.form.get("stock_quantity", type=int)
    if stock_quantity is None or stock_quantity < 0:
        flash("Stock quantity must be a non-negative integer.", "danger")
        return redirect(url_for("admin.dashboard"))

    db.execute(
        "UPDATE products SET stock_quantity = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (stock_quantity, product_id),
    )
    db.commit()
    flash(f"Updated stock for '{product['name']}' to {stock_quantity}.", "success")
    return redirect(url_for("admin.dashboard"))


# ---------------------------------------------------------------------------
# Category Management
# ---------------------------------------------------------------------------


@admin_bp.route("/categories")
@admin_required
def manage_categories():
    """Display and manage storefront product categories."""
    db = get_db()
    categories = db.execute(
        """
        SELECT c.*, COUNT(p.id) AS product_count
        FROM categories c
        LEFT JOIN products p ON p.category_id = c.id
        GROUP BY c.id
        ORDER BY c.name ASC
        """
    ).fetchall()
    return render_template("admin/categories.html", categories=categories)


@admin_bp.route("/categories/add", methods=["POST"])
@admin_required
def add_category():
    """Create a new product category."""
    name = request.form.get("name", "").strip()
    description = request.form.get("description", "").strip()
    icon_class = request.form.get("icon_class", "bi-tag").strip() or "bi-tag"

    if len(name) < 2 or len(name) > 60:
        flash("Category name must be between 2 and 60 characters.", "danger")
        return redirect(url_for("admin.manage_categories"))

    if not re.match(r"^bi-[a-z0-9-]+$", icon_class):
        icon_class = "bi-tag"

    slug = _slugify(name)
    db = get_db()
    existing = db.execute(
        "SELECT id FROM categories WHERE lower(name) = lower(?) OR slug = ?",
        (name, slug),
    ).fetchone()
    if existing is not None:
        flash("A category with that name or slug already exists.", "danger")
        return redirect(url_for("admin.manage_categories"))

    db.execute(
        "INSERT INTO categories (name, slug, description, icon_class) VALUES (?, ?, ?, ?)",
        (name, slug, description[:200], icon_class),
    )
    db.commit()
    flash(f"Category '{name}' created.", "success")
    return redirect(url_for("admin.manage_categories"))


@admin_bp.route("/categories/<int:category_id>/delete", methods=["POST"])
@admin_required
def delete_category(category_id: int):
    """Delete an empty category."""
    db = get_db()
    cat = db.execute("SELECT id, name FROM categories WHERE id = ?", (category_id,)).fetchone()
    if cat is None:
        flash("Category not found.", "warning")
        return redirect(url_for("admin.manage_categories"))

    product_count = db.execute(
        "SELECT COUNT(*) FROM products WHERE category_id = ?",
        (category_id,),
    ).fetchone()[0]
    if product_count > 0:
        flash(
            f"Cannot delete '{cat['name']}' because {product_count} products are assigned to it.",
            "danger",
        )
        return redirect(url_for("admin.manage_categories"))

    db.execute("DELETE FROM categories WHERE id = ?", (category_id,))
    db.commit()
    flash(f"Category '{cat['name']}' deleted.", "info")
    return redirect(url_for("admin.manage_categories"))


# ---------------------------------------------------------------------------
# Orders & Payments Management
# ---------------------------------------------------------------------------


@admin_bp.route("/orders")
@admin_required
def manage_orders():
    """View and manage all customer orders and simulated payment transactions."""
    db = get_db()
    status_filter = request.args.get("status", "").strip()

    where_sql = "1 = 1"
    params: list = []
    valid_statuses = ("Pending", "Confirmed", "Processing", "Shipped", "Delivered", "Cancelled")
    if status_filter in valid_statuses:
        where_sql = "o.status = ?"
        params.append(status_filter)

    orders = db.execute(
        f"""
        SELECT o.*, u.full_name AS customer_name, u.username AS customer_username,
               (SELECT COUNT(*) FROM order_items oi WHERE oi.order_id = o.id) AS item_count,
               (SELECT payment_method FROM payments p WHERE p.order_id = o.id ORDER BY p.id DESC LIMIT 1) AS payment_method,
               (SELECT payment_status FROM payments p WHERE p.order_id = o.id ORDER BY p.id DESC LIMIT 1) AS payment_status
        FROM orders o
        JOIN users u ON o.user_id = u.id
        WHERE {where_sql}
        ORDER BY o.created_at DESC, o.id DESC
        """,
        params,
    ).fetchall()

    payments = db.execute(
        """
        SELECT p.*, o.order_number, u.username AS customer_username
        FROM payments p
        JOIN orders o ON p.order_id = o.id
        JOIN users u ON p.user_id = u.id
        ORDER BY p.created_at DESC, p.id DESC
        LIMIT 30
        """
    ).fetchall()

    return render_template(
        "admin/orders.html",
        orders=orders,
        payments=payments,
        status_filter=status_filter,
        valid_statuses=valid_statuses,
    )


@admin_bp.route("/orders/<int:order_id>/status", methods=["POST"])
@admin_required
def update_order_status(order_id: int):
    """Update an order's fulfillment status."""
    new_status = request.form.get("status", "").strip()
    valid_statuses = ("Pending", "Confirmed", "Processing", "Shipped", "Delivered", "Cancelled")
    if new_status not in valid_statuses:
        flash("Invalid order status.", "danger")
        return redirect(url_for("admin.manage_orders"))

    db = get_db()
    order = db.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        flash("Order not found.", "warning")
        return redirect(url_for("admin.manage_orders"))

    db.execute(
        "UPDATE orders SET status = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (new_status, order_id),
    )
    if new_status == "Delivered":
        db.execute(
            """
            UPDATE payments
            SET payment_status = 'Success',
                simulated_note = 'COD collected upon delivery.'
            WHERE order_id = ? AND payment_method = 'COD' AND payment_status = 'Pending'
            """,
            (order_id,),
        )
    db.commit()
    flash(f"Order {order['order_number']} updated to '{new_status}'.", "success")
    return redirect(url_for("admin.manage_orders"))


# ---------------------------------------------------------------------------
# Users & Reviews Management
# ---------------------------------------------------------------------------


@admin_bp.route("/users")
@admin_required
def manage_users():
    """Display registered customers (without exposing password hashes)."""
    db = get_db()
    users = db.execute(
        """
        SELECT u.id, u.full_name, u.username, u.email, u.phone, u.is_active, u.created_at,
               (SELECT COUNT(*) FROM orders o WHERE o.user_id = u.id) AS order_count,
               (SELECT COUNT(*) FROM reviews r WHERE r.user_id = u.id) AS review_count
        FROM users u
        ORDER BY u.created_at DESC, u.id DESC
        """
    ).fetchall()
    return render_template("admin/users.html", users=users)


@admin_bp.route("/users/<int:user_id>/toggle", methods=["POST"])
@admin_required
def toggle_user_status(user_id: int):
    """Activate or deactivate a customer account."""
    db = get_db()
    user = db.execute("SELECT id, username, is_active FROM users WHERE id = ?", (user_id,)).fetchone()
    if user is None:
        flash("User not found.", "warning")
        return redirect(url_for("admin.manage_users"))

    next_state = 0 if user["is_active"] else 1
    db.execute(
        "UPDATE users SET is_active = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (next_state, user_id),
    )
    db.commit()
    state_label = "activated" if next_state else "deactivated"
    flash(f"Customer @{user['username']} has been {state_label}.", "info")
    return redirect(url_for("admin.manage_users"))


@admin_bp.route("/reviews")
@admin_required
def manage_reviews():
    """Display and moderate customer product reviews."""
    db = get_db()
    reviews = db.execute(
        """
        SELECT r.*, p.name AS product_name, u.username AS customer_username, u.full_name AS customer_name
        FROM reviews r
        JOIN products p ON r.product_id = p.id
        JOIN users u ON r.user_id = u.id
        ORDER BY r.created_at DESC, r.id DESC
        """
    ).fetchall()
    return render_template("admin/reviews.html", reviews=reviews)


@admin_bp.route("/reviews/<int:review_id>/delete", methods=["POST"])
@admin_required
def admin_delete_review(review_id: int):
    """Remove a customer review and recalculate product rating."""
    db = get_db()
    review = db.execute("SELECT id, product_id FROM reviews WHERE id = ?", (review_id,)).fetchone()
    if review is None:
        flash("Review not found.", "warning")
        return redirect(url_for("admin.manage_reviews"))

    db.execute("DELETE FROM reviews WHERE id = ?", (review_id,))
    recalculate_product_rating(db, review["product_id"])
    db.commit()
    flash("Review deleted and product rating recalculated.", "info")
    return redirect(url_for("admin.manage_reviews"))
