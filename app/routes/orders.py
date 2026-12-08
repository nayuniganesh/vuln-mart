"""Order management, checkout, and dummy payment simulation routes."""

from datetime import datetime
import secrets
from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from app.auth import login_required
from app.db import get_cart_summary, get_db
from app.payment_config import get_payment_gateway_config

orders_bp = Blueprint("orders", __name__)


def _generate_order_number() -> str:
    """Create a unique, human-readable order number."""
    date_part = datetime.now().strftime("%Y%m%d")
    rand_part = secrets.token_hex(3).upper()
    return f"VM-{date_part}-{rand_part}"


def _generate_txn_ref(prefix: str = "TXN") -> str:
    """Create a unique synthetic payment transaction reference."""
    return f"{prefix}-{datetime.now().strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}"


def create_order_from_cart(
    db,
    user,
    shipping_name: str,
    shipping_phone: str,
    shipping_address: str,
    notes: str,
    payment_method: str,
) -> tuple[int | None, str | None]:
    """
    Validate cart stock and create an order + order_items + initial payment.
    Returns (order_id, error_message).
    """
    summary = get_cart_summary(db, user["id"])
    items = summary["items"]
    if not items:
        return None, "Your shopping cart is empty."

    for item in items:
        if not item["is_active"]:
            return None, f"'{item['name']}' is no longer available for purchase."
        if int(item["quantity"]) > int(item["stock_quantity"]):
            return None, (
                f"Insufficient stock for '{item['name']}' "
                f"(requested {item['quantity']}, available {item['stock_quantity']})."
            )

    if payment_method not in ("COD", "DUMMY_ONLINE"):
        return None, "Please select a valid payment method."

    order_number = _generate_order_number()
    while db.execute("SELECT id FROM orders WHERE order_number = ?", (order_number,)).fetchone():
        order_number = _generate_order_number()

    initial_status = "Confirmed" if payment_method == "COD" else "Pending"
    cur = db.execute(
        """
        INSERT INTO orders (
            order_number, user_id, status, subtotal, shipping_fee, total_amount,
            shipping_name, shipping_phone, shipping_address, notes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            order_number,
            user["id"],
            initial_status,
            summary["subtotal"],
            summary["shipping_fee"],
            summary["total"],
            shipping_name,
            shipping_phone,
            shipping_address,
            notes,
        ),
    )
    order_id = int(cur.lastrowid)

    for item in items:
        line_total = round(float(item["price"]) * int(item["quantity"]), 2)
        db.execute(
            """
            INSERT INTO order_items (
                order_id, product_id, product_name, product_sku, unit_price, quantity, line_total
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                order_id,
                item["product_id"],
                item["name"],
                item["sku"],
                float(item["price"]),
                int(item["quantity"]),
                line_total,
            ),
        )
        if payment_method == "COD":
            db.execute(
                """
                UPDATE products
                SET stock_quantity = stock_quantity - ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (int(item["quantity"]), item["product_id"]),
            )

    if payment_method == "COD":
        db.execute(
            """
            INSERT INTO payments (
                order_id, user_id, transaction_ref, payment_method, payment_status,
                amount, card_last4, simulated_note
            )
            VALUES (?, ?, ?, 'COD', 'Pending', ?, '', ?)
            """,
            (
                order_id,
                user["id"],
                _generate_txn_ref("COD"),
                summary["total"],
                "Cash on Delivery confirmed — collect payment upon delivery.",
            ),
        )

    # Clear user's cart after creating the order
    if summary["cart_id"] is not None:
        db.execute("DELETE FROM cart_items WHERE cart_id = ?", (summary["cart_id"],))
        db.execute("UPDATE cart SET updated_at = CURRENT_TIMESTAMP WHERE id = ?", (summary["cart_id"],))

    db.commit()
    return order_id, None


def process_dummy_online_payment(
    db,
    order,
    user_id: int,
    outcome: str,
    card_last4: str = "4242",
) -> tuple[bool, str]:
    """
    Simulate an online payment transaction for a Pending order.
    Returns (succeeded, message).
    """
    if order["status"] != "Pending":
        return False, f"Order {order['order_number']} is already in '{order['status']}' status."

    clean_last4 = "".join(ch for ch in (card_last4 or "") if ch.isdigit())[-4:] or "4242"
    _gateway_mode = get_payment_gateway_config()["mode"]  # Local simulated mode only

    if outcome == "success":
        items = db.execute(
            """
            SELECT oi.product_id, oi.product_name, oi.quantity, p.stock_quantity, p.is_active
            FROM order_items oi
            JOIN products p ON oi.product_id = p.id
            WHERE oi.order_id = ?
            """,
            (order["id"],),
        ).fetchall()

        for item in items:
            if not item["is_active"] or int(item["quantity"]) > int(item["stock_quantity"]):
                db.execute(
                    """
                    INSERT INTO payments (
                        order_id, user_id, transaction_ref, payment_method, payment_status,
                        amount, card_last4, simulated_note
                    )
                    VALUES (?, ?, ?, 'DUMMY_ONLINE', 'Failed', ?, ?, ?)
                    """,
                    (
                        order["id"],
                        user_id,
                        _generate_txn_ref("SIM"),
                        order["total_amount"],
                        clean_last4,
                        f"Insufficient inventory for {item['product_name']}.",
                    ),
                )
                db.commit()
                return False, f"Insufficient stock remaining for '{item['product_name']}'."

        for item in items:
            db.execute(
                """
                UPDATE products
                SET stock_quantity = stock_quantity - ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (int(item["quantity"]), item["product_id"]),
            )

        db.execute(
            "UPDATE orders SET status = 'Confirmed', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (order["id"],),
        )
        db.execute(
            """
            INSERT INTO payments (
                order_id, user_id, transaction_ref, payment_method, payment_status,
                amount, card_last4, simulated_note
            )
            VALUES (?, ?, ?, 'DUMMY_ONLINE', 'Success', ?, ?, ?)
            """,
            (
                order["id"],
                user_id,
                _generate_txn_ref("SIM"),
                order["total_amount"],
                clean_last4,
                "Simulated online payment approved (synthetic test transaction).",
            ),
        )
        db.commit()
        return True, "Simulated payment succeeded and your order is confirmed!"

    # Simulated failure
    db.execute(
        """
        INSERT INTO payments (
            order_id, user_id, transaction_ref, payment_method, payment_status,
            amount, card_last4, simulated_note
        )
        VALUES (?, ?, ?, 'DUMMY_ONLINE', 'Failed', ?, ?, ?)
        """,
        (
            order["id"],
            user_id,
            _generate_txn_ref("SIM"),
            order["total_amount"],
            clean_last4,
            "Simulated online payment declined for test verification.",
        ),
    )
    db.commit()
    return False, "Simulated payment was declined. You may retry or switch to Cash on Delivery."


@orders_bp.route("/checkout", methods=["GET", "POST"])
@login_required
def checkout():
    """Render checkout summary and create an order from the user's cart."""
    db = get_db()
    user = g.current_user
    cart = get_cart_summary(db, user["id"])

    if not cart["items"]:
        flash("Your cart is empty. Add products before checking out.", "warning")
        return redirect(url_for("cart.view_cart"))

    form_data = {
        "shipping_name": user["full_name"] or "",
        "shipping_phone": user["phone"] or "",
        "shipping_address": user["shipping_address"] or "",
        "notes": "",
        "payment_method": "DUMMY_ONLINE",
    }

    if request.method == "POST":
        shipping_name = request.form.get("shipping_name", "").strip()
        shipping_phone = request.form.get("shipping_phone", "").strip()
        shipping_address = request.form.get("shipping_address", "").strip()
        notes = request.form.get("notes", "").strip()
        payment_method = request.form.get("payment_method", "DUMMY_ONLINE").strip()

        form_data = {
            "shipping_name": shipping_name,
            "shipping_phone": shipping_phone,
            "shipping_address": shipping_address,
            "notes": notes,
            "payment_method": payment_method,
        }

        if len(shipping_name) < 2 or len(shipping_address) < 5:
            flash("Please provide a valid recipient name and shipping address.", "danger")
            return render_template("orders/checkout.html", cart=cart, form_data=form_data), 400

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
            flash(err, "danger")
            return render_template("orders/checkout.html", cart=cart, form_data=form_data), 400

        if payment_method == "COD":
            flash("Order placed with Cash on Delivery!", "success")
            return redirect(url_for("orders.order_confirmation", order_id=order_id))

        return redirect(url_for("orders.payment_page", order_id=order_id))

    return render_template("orders/checkout.html", cart=cart, form_data=form_data)


@orders_bp.route("/payment/<int:order_id>", methods=["GET", "POST"])
@login_required
def payment_page(order_id: int):
    """Simulated payment gateway selection and execution page."""
    db = get_db()
    user = g.current_user
    order = db.execute(
        "SELECT * FROM orders WHERE id = ? AND user_id = ?",
        (order_id, user["id"]),
    ).fetchone()
    if order is None:
        abort(404)

    if order["status"] != "Pending":
        return redirect(url_for("orders.order_detail", order_id=order_id))

    items = db.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,)).fetchall()

    if request.method == "POST":
        action = request.form.get("payment_action", "dummy_online")
        if action == "switch_cod":
            # Verify stock and convert order to COD
            for item in items:
                prod = db.execute(
                    "SELECT stock_quantity, is_active FROM products WHERE id = ?",
                    (item["product_id"],),
                ).fetchone()
                if not prod or not prod["is_active"] or int(item["quantity"]) > int(prod["stock_quantity"]):
                    flash(f"Insufficient stock for '{item['product_name']}'.", "danger")
                    return redirect(url_for("orders.payment_page", order_id=order_id))

            for item in items:
                db.execute(
                    "UPDATE products SET stock_quantity = stock_quantity - ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                    (int(item["quantity"]), item["product_id"]),
                )
            db.execute(
                "UPDATE orders SET status = 'Confirmed', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (order_id,),
            )
            db.execute(
                """
                INSERT INTO payments (
                    order_id, user_id, transaction_ref, payment_method, payment_status,
                    amount, card_last4, simulated_note
                )
                VALUES (?, ?, ?, 'COD', 'Pending', ?, '', ?)
                """,
                (
                    order_id,
                    user["id"],
                    _generate_txn_ref("COD"),
                    order["total_amount"],
                    "Switched to Cash on Delivery.",
                ),
            )
            db.commit()
            flash("Order confirmed with Cash on Delivery.", "success")
            return redirect(url_for("orders.order_confirmation", order_id=order_id))

        outcome = request.form.get("simulate_outcome", "success")
        card_last4 = request.form.get("card_last4", "4242").strip()
        succeeded, msg = process_dummy_online_payment(db, order, user["id"], outcome, card_last4)
        if succeeded:
            flash(msg, "success")
            return redirect(url_for("orders.payment_success", order_id=order_id))

        flash(msg, "danger")
        return redirect(url_for("orders.payment_failure", order_id=order_id))

    return render_template("orders/payment.html", order=order, items=items)


@orders_bp.route("/payment/success/<int:order_id>")
@login_required
def payment_success(order_id: int):
    """Display simulated payment success page."""
    db = get_db()
    order = db.execute(
        "SELECT * FROM orders WHERE id = ? AND user_id = ?",
        (order_id, g.current_user["id"]),
    ).fetchone()
    if order is None:
        abort(404)

    payment = db.execute(
        """
        SELECT * FROM payments
        WHERE order_id = ? AND payment_status = 'Success'
        ORDER BY id DESC LIMIT 1
        """,
        (order_id,),
    ).fetchone()
    items = db.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,)).fetchall()
    return render_template(
        "orders/payment_result.html",
        success=True,
        order=order,
        payment=payment,
        items=items,
    )


@orders_bp.route("/payment/failure/<int:order_id>")
@login_required
def payment_failure(order_id: int):
    """Display simulated payment failure page with retry options."""
    db = get_db()
    order = db.execute(
        "SELECT * FROM orders WHERE id = ? AND user_id = ?",
        (order_id, g.current_user["id"]),
    ).fetchone()
    if order is None:
        abort(404)

    payment = db.execute(
        """
        SELECT * FROM payments
        WHERE order_id = ? AND payment_status = 'Failed'
        ORDER BY id DESC LIMIT 1
        """,
        (order_id,),
    ).fetchone()
    items = db.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,)).fetchall()
    return render_template(
        "orders/payment_result.html",
        success=False,
        order=order,
        payment=payment,
        items=items,
    )


@orders_bp.route("/order/confirmation/<int:order_id>")
@login_required
def order_confirmation(order_id: int):
    """Display order confirmation summary."""
    db = get_db()
    order = db.execute(
        "SELECT * FROM orders WHERE id = ? AND user_id = ?",
        (order_id, g.current_user["id"]),
    ).fetchone()
    if order is None:
        abort(404)

    items = db.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,)).fetchall()
    payment = db.execute(
        "SELECT * FROM payments WHERE order_id = ? ORDER BY id DESC LIMIT 1",
        (order_id,),
    ).fetchone()
    return render_template(
        "orders/payment_result.html",
        success=True,
        is_confirmation=True,
        order=order,
        payment=payment,
        items=items,
    )


@orders_bp.route("/orders")
@login_required
def order_history():
    """Display all orders placed by the authenticated customer."""
    db = get_db()
    orders = db.execute(
        """
        SELECT o.*,
               (SELECT COUNT(*) FROM order_items oi WHERE oi.order_id = o.id) AS item_count,
               (SELECT payment_method FROM payments p WHERE p.order_id = o.id ORDER BY p.id DESC LIMIT 1) AS payment_method,
               (SELECT payment_status FROM payments p WHERE p.order_id = o.id ORDER BY p.id DESC LIMIT 1) AS payment_status
        FROM orders o
        WHERE o.user_id = ?
        ORDER BY o.created_at DESC, o.id DESC
        """,
        (g.current_user["id"],),
    ).fetchall()
    return render_template("orders/history.html", orders=orders)


@orders_bp.route("/orders/<int:order_id>")
@login_required
def order_detail(order_id: int):
    """Display full details and status tracking for a customer's own order."""
    db = get_db()
    order = db.execute(
        "SELECT * FROM orders WHERE id = ? AND user_id = ?",
        (order_id, g.current_user["id"]),
    ).fetchone()
    if order is None:
        abort(404)

    items = db.execute("SELECT * FROM order_items WHERE order_id = ?", (order_id,)).fetchall()
    payments = db.execute(
        "SELECT * FROM payments WHERE order_id = ? ORDER BY created_at DESC, id DESC",
        (order_id,),
    ).fetchall()
    return render_template(
        "orders/detail.html",
        order=order,
        items=items,
        payments=payments,
    )


@orders_bp.route("/orders/<int:order_id>/cancel", methods=["POST"])
@login_required
def cancel_order(order_id: int):
    """Cancel an eligible Pending or Confirmed order belonging to the current user."""
    db = get_db()
    order = db.execute(
        "SELECT * FROM orders WHERE id = ? AND user_id = ?",
        (order_id, g.current_user["id"]),
    ).fetchone()
    if order is None:
        abort(404)

    if order["status"] not in ("Pending", "Confirmed"):
        flash(
            f"Orders in '{order['status']}' status can no longer be cancelled.",
            "warning",
        )
        return redirect(url_for("orders.order_detail", order_id=order_id))

    if order["status"] == "Confirmed":
        items = db.execute(
            "SELECT product_id, quantity FROM order_items WHERE order_id = ?",
            (order_id,),
        ).fetchall()
        for item in items:
            db.execute(
                """
                UPDATE products
                SET stock_quantity = stock_quantity + ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (int(item["quantity"]), item["product_id"]),
            )

    db.execute(
        "UPDATE orders SET status = 'Cancelled', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
        (order_id,),
    )
    db.execute(
        """
        UPDATE payments
        SET payment_status = 'Refunded',
            simulated_note = 'Order cancelled by customer — simulated refund issued.'
        WHERE order_id = ? AND payment_status = 'Success'
        """,
        (order_id,),
    )
    db.commit()
    flash(f"Order {order['order_number']} has been cancelled.", "info")
    return redirect(url_for("orders.order_detail", order_id=order_id))
