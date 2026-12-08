"""Shopping cart routes for authenticated VulnMart customers."""

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from app.auth import is_safe_redirect_url, login_required
from app.db import get_cart_summary, get_db, get_or_create_cart_id

cart_bp = Blueprint("cart", __name__, url_prefix="/cart")


@cart_bp.route("")
@login_required
def view_cart():
    """Display the authenticated user's shopping cart."""
    db = get_db()
    summary = get_cart_summary(db, g.current_user["id"])
    return render_template("cart/cart.html", cart=summary)


@cart_bp.route("/add", methods=["POST"])
@login_required
def add_to_cart():
    """Add a product to the authenticated user's cart."""
    db = get_db()
    user_id = g.current_user["id"]
    product_id = request.form.get("product_id", type=int)
    quantity = request.form.get("quantity", 1, type=int) or 1
    next_url = request.form.get("next", "").strip()

    if not product_id or quantity < 1:
        flash("Please choose a valid product and quantity.", "danger")
        return redirect(url_for("main.products"))

    product = db.execute(
        "SELECT id, name, stock_quantity, is_active FROM products WHERE id = ?",
        (product_id,),
    ).fetchone()

    if product is None or not product["is_active"]:
        flash("That product is currently unavailable.", "warning")
        return redirect(url_for("main.products"))

    if product["stock_quantity"] <= 0:
        flash(f"'{product['name']}' is currently out of stock.", "warning")
        return redirect(url_for("main.product_detail", product_id=product_id))

    cart_id = get_or_create_cart_id(db, user_id)
    existing = db.execute(
        "SELECT id, quantity FROM cart_items WHERE cart_id = ? AND product_id = ?",
        (cart_id, product_id),
    ).fetchone()

    new_qty = quantity + (int(existing["quantity"]) if existing else 0)
    if new_qty > int(product["stock_quantity"]):
        new_qty = int(product["stock_quantity"])
        flash(
            f"Adjusted '{product['name']}' quantity to maximum available stock ({new_qty}).",
            "info",
        )
    else:
        flash(f"Added '{product['name']}' to your cart.", "success")

    if existing:
        db.execute(
            "UPDATE cart_items SET quantity = ? WHERE id = ?",
            (new_qty, existing["id"]),
        )
    else:
        db.execute(
            "INSERT INTO cart_items (cart_id, product_id, quantity) VALUES (?, ?, ?)",
            (cart_id, product_id, new_qty),
        )

    db.execute("UPDATE cart SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (cart_id,))
    db.commit()

    if next_url and is_safe_redirect_url(next_url):
        return redirect(next_url)
    return redirect(url_for("cart.view_cart"))


@cart_bp.route("/update/<int:item_id>", methods=["POST"])
@login_required
def update_item(item_id: int):
    """Update the quantity of a cart item owned by the current user."""
    db = get_db()
    user_id = g.current_user["id"]
    quantity = request.form.get("quantity", type=int)

    item = db.execute(
        """
        SELECT ci.id, ci.cart_id, p.name, p.stock_quantity, p.is_active
        FROM cart_items ci
        JOIN cart c ON ci.cart_id = c.id
        JOIN products p ON ci.product_id = p.id
        WHERE ci.id = ? AND c.user_id = ?
        """,
        (item_id, user_id),
    ).fetchone()

    if item is None:
        flash("Cart item not found.", "warning")
        return redirect(url_for("cart.view_cart"))

    if quantity is None or quantity <= 0:
        db.execute("DELETE FROM cart_items WHERE id = ?", (item_id,))
        db.execute("UPDATE cart SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (item["cart_id"],))
        db.commit()
        flash(f"Removed '{item['name']}' from your cart.", "info")
        return redirect(url_for("cart.view_cart"))

    if not item["is_active"] or item["stock_quantity"] <= 0:
        db.execute("DELETE FROM cart_items WHERE id = ?", (item_id,))
        db.commit()
        flash(f"'{item['name']}' is out of stock and was removed from your cart.", "warning")
        return redirect(url_for("cart.view_cart"))

    if quantity > int(item["stock_quantity"]):
        quantity = int(item["stock_quantity"])
        flash(f"Only {quantity} units of '{item['name']}' are currently available.", "info")
    else:
        flash("Cart quantity updated.", "success")

    db.execute("UPDATE cart_items SET quantity = ? WHERE id = ?", (quantity, item_id))
    db.execute("UPDATE cart SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (item["cart_id"],))
    db.commit()
    return redirect(url_for("cart.view_cart"))


@cart_bp.route("/remove/<int:item_id>", methods=["POST"])
@login_required
def remove_item(item_id: int):
    """Remove an item from the authenticated user's cart."""
    db = get_db()
    user_id = g.current_user["id"]

    row = db.execute(
        """
        SELECT ci.id, ci.cart_id, p.name
        FROM cart_items ci
        JOIN cart c ON ci.cart_id = c.id
        JOIN products p ON ci.product_id = p.id
        WHERE ci.id = ? AND c.user_id = ?
        """,
        (item_id, user_id),
    ).fetchone()

    if row is None:
        flash("Cart item not found.", "warning")
        return redirect(url_for("cart.view_cart"))

    db.execute("DELETE FROM cart_items WHERE id = ?", (item_id,))
    db.execute("UPDATE cart SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (row["cart_id"],))
    db.commit()
    flash(f"Removed '{row['name']}' from your cart.", "info")
    return redirect(url_for("cart.view_cart"))


@cart_bp.route("/clear", methods=["POST"])
@login_required
def clear_cart():
    """Clear all items from the current user's cart."""
    db = get_db()
    cart_row = db.execute("SELECT id FROM cart WHERE user_id = ?", (g.current_user["id"],)).fetchone()
    if cart_row is not None:
        db.execute("DELETE FROM cart_items WHERE cart_id = ?", (cart_row["id"],))
        db.execute("UPDATE cart SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (cart_row["id"],))
        db.commit()
    flash("Your shopping cart has been cleared.", "info")
    return redirect(url_for("cart.view_cart"))
