"""Customer authentication routes: Register, Login, and Logout."""

import re
import secrets
from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for

from app.auth import hash_password, is_safe_redirect_url, verify_password
from app.db import get_db

auth_bp = Blueprint("auth", __name__)

USERNAME_RE = re.compile(r"^[A-Za-z0-9._-]{3,30}$")
EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """Handle new customer account registration."""
    if g.get("current_user") is not None:
        return redirect(url_for("user.dashboard"))

    form_data = {
        "full_name": "",
        "username": "",
        "email": "",
        "phone": "",
        "shipping_address": "",
    }

    if request.method == "POST":
        full_name = request.form.get("full_name", "").strip()
        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip()
        shipping_address = request.form.get("shipping_address", "").strip()
        password = request.form.get("password", "")
        confirm_password = request.form.get("confirm_password", "")

        form_data = {
            "full_name": full_name,
            "username": username,
            "email": email,
            "phone": phone,
            "shipping_address": shipping_address,
        }

        errors: list[str] = []
        if len(full_name) < 2 or len(full_name) > 80:
            errors.append("Full name must be between 2 and 80 characters.")
        if not USERNAME_RE.match(username):
            errors.append(
                "Username must be 3–30 characters using letters, numbers, dots, underscores, or hyphens."
            )
        if not EMAIL_RE.match(email) or len(email) > 120:
            errors.append("Please provide a valid email address.")
        if len(password) < 8:
            errors.append("Password must be at least 8 characters long.")
        if password != confirm_password:
            errors.append("Password confirmation does not match.")

        db = get_db()
        if not errors:
            existing = db.execute(
                "SELECT id, username, email FROM users WHERE lower(username) = lower(?) OR lower(email) = lower(?)",
                (username, email),
            ).fetchone()
            if existing is not None:
                if existing["username"].lower() == username.lower():
                    errors.append("That username is already taken. Please choose another.")
                if existing["email"].lower() == email.lower():
                    errors.append("An account with that email address already exists.")

        if errors:
            for err in errors:
                flash(err, "danger")
            return render_template("auth/register.html", form_data=form_data), 400

        password_hash = hash_password(password)
        db.execute(
            """
            INSERT INTO users (full_name, username, email, password_hash, phone, shipping_address)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (full_name, username, email, password_hash, phone, shipping_address),
        )
        db.commit()

        flash("Your VulnMart account has been created! Please sign in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html", form_data=form_data)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate a customer via username or email and password."""
    if g.get("current_user") is not None:
        return redirect(url_for("user.dashboard"))

    next_url = request.args.get("next", "") or request.form.get("next", "")
    identifier = ""

    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")

        if not identifier or not password:
            flash("Please enter both your username/email and password.", "danger")
            return render_template("auth/login.html", identifier=identifier, next_url=next_url), 400

        db = get_db()
        user = db.execute(
            """
            SELECT id, full_name, username, email, password_hash, is_active
            FROM users
            WHERE lower(username) = lower(?) OR lower(email) = lower(?)
            """,
            (identifier, identifier),
        ).fetchone()

        if user is None or not user["is_active"] or not verify_password(user["password_hash"], password):
            flash("Invalid username/email or password.", "danger")
            return render_template("auth/login.html", identifier=identifier, next_url=next_url), 401

        # Establish user session and rotate CSRF token
        session["user_id"] = user["id"]
        session["_csrf_token"] = secrets.token_hex(32)

        flash(f"Welcome back, {user['full_name']}!", "success")
        if next_url and is_safe_redirect_url(next_url):
            return redirect(next_url)
        return redirect(url_for("user.dashboard"))

    return render_template("auth/login.html", identifier=identifier, next_url=next_url)


@auth_bp.route("/logout", methods=["POST"])
def logout():
    """Sign out the currently authenticated customer."""
    session.pop("user_id", None)
    session["_csrf_token"] = secrets.token_hex(32)
    flash("You have been signed out safely.", "info")
    return redirect(url_for("main.index"))
