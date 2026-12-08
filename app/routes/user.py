"""Authenticated customer routes: Dashboard and Profile management."""

from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from app.auth import hash_password, login_required, verify_password
from app.db import get_db

user_bp = Blueprint("user", __name__)


@user_bp.route("/dashboard")
@login_required
def dashboard():
    """Render the customer account dashboard with account overview and curated picks."""
    db = get_db()
    user = g.current_user

    recommended_products = db.execute(
        """
        SELECT p.*, c.name AS category_name, c.slug AS category_slug
        FROM products p
        JOIN categories c ON p.category_id = c.id
        WHERE p.is_active = 1
        ORDER BY p.is_featured DESC, p.rating DESC
        LIMIT 4
        """
    ).fetchall()

    total_catalog_count = db.execute(
        "SELECT COUNT(*) FROM products WHERE is_active = 1"
    ).fetchone()[0]
    category_count = db.execute("SELECT COUNT(*) FROM categories").fetchone()[0]

    profile_fields_filled = sum(
        1
        for val in (user["full_name"], user["email"], user["phone"], user["shipping_address"])
        if val and str(val).strip()
    )
    profile_completion = int((profile_fields_filled / 4) * 100)

    recent_orders = db.execute(
        """
        SELECT o.*,
               (SELECT payment_status FROM payments p WHERE p.order_id = o.id ORDER BY p.id DESC LIMIT 1) AS payment_status
        FROM orders o
        WHERE o.user_id = ?
        ORDER BY o.created_at DESC, o.id DESC
        LIMIT 5
        """,
        (user["id"],),
    ).fetchall()

    order_count = db.execute(
        "SELECT COUNT(*) FROM orders WHERE user_id = ?",
        (user["id"],),
    ).fetchone()[0]

    upload_count = db.execute(
        "SELECT COUNT(*) FROM uploads WHERE user_id = ?",
        (user["id"],),
    ).fetchone()[0]

    return render_template(
        "user/dashboard.html",
        user=user,
        recommended_products=recommended_products,
        total_catalog_count=total_catalog_count,
        category_count=category_count,
        profile_completion=profile_completion,
        recent_orders=recent_orders,
        order_count=order_count,
        upload_count=upload_count,
    )


@user_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    """Display and update the authenticated customer's profile and password."""
    db = get_db()
    user = g.current_user

    if request.method == "POST":
        action = request.form.get("action", "update_profile")

        if action == "update_profile":
            full_name = request.form.get("full_name", "").strip()
            phone = request.form.get("phone", "").strip()
            shipping_address = request.form.get("shipping_address", "").strip()

            if len(full_name) < 2 or len(full_name) > 80:
                flash("Full name must be between 2 and 80 characters.", "danger")
                return redirect(url_for("user.profile"))

            if len(phone) > 30 or len(shipping_address) > 250:
                flash("Phone or shipping address exceeds maximum allowed length.", "danger")
                return redirect(url_for("user.profile"))

            db.execute(
                """
                UPDATE users
                SET full_name = ?, phone = ?, shipping_address = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (full_name, phone, shipping_address, user["id"]),
            )
            db.commit()
            flash("Your profile details have been updated.", "success")
            return redirect(url_for("user.profile"))

        if action == "change_password":
            current_password = request.form.get("current_password", "")
            new_password = request.form.get("new_password", "")
            confirm_password = request.form.get("confirm_password", "")

            stored = db.execute(
                "SELECT password_hash FROM users WHERE id = ?",
                (user["id"],),
            ).fetchone()

            if stored is None or not verify_password(stored["password_hash"], current_password):
                flash("Your current password is incorrect.", "danger")
                return redirect(url_for("user.profile"))

            if len(new_password) < 8:
                flash("New password must be at least 8 characters long.", "danger")
                return redirect(url_for("user.profile"))

            if new_password != confirm_password:
                flash("New password and confirmation do not match.", "danger")
                return redirect(url_for("user.profile"))

            db.execute(
                """
                UPDATE users
                SET password_hash = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
                """,
                (hash_password(new_password), user["id"]),
            )
            db.commit()
            flash("Your password has been updated successfully.", "success")
            return redirect(url_for("user.profile"))

    return render_template("user/profile.html", user=user)
