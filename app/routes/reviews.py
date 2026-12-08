"""Product review and rating routes for authenticated customers."""

from flask import Blueprint, abort, flash, g, redirect, request, url_for

from app.auth import login_required
from app.db import get_db, recalculate_product_rating

reviews_bp = Blueprint("reviews", __name__)


@reviews_bp.route("/product/<int:product_id>/reviews", methods=["POST"])
@login_required
def submit_review(product_id: int):
    """Create a product review (1–5 stars) for an active product."""
    db = get_db()
    user_id = g.current_user["id"]

    product = db.execute(
        "SELECT id, name FROM products WHERE id = ? AND is_active = 1",
        (product_id,),
    ).fetchone()
    if product is None:
        abort(404)

    rating = request.form.get("rating", type=int)
    title = request.form.get("title", "").strip()
    comment = request.form.get("comment", "").strip()

    if rating is None or rating < 1 or rating > 5:
        flash("Please select a star rating between 1 and 5.", "danger")
        return redirect(url_for("main.product_detail", product_id=product_id))

    if len(title) < 2 or len(title) > 100:
        flash("Review headline must be between 2 and 100 characters.", "danger")
        return redirect(url_for("main.product_detail", product_id=product_id))

    if len(comment) < 5 or len(comment) > 1000:
        flash("Review comment must be between 5 and 1000 characters.", "danger")
        return redirect(url_for("main.product_detail", product_id=product_id))

    existing = db.execute(
        "SELECT id FROM reviews WHERE product_id = ? AND user_id = ?",
        (product_id, user_id),
    ).fetchone()

    if existing is not None:
        db.execute(
            """
            UPDATE reviews
            SET rating = ?, title = ?, comment = ?, updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
            """,
            (rating, title, comment, existing["id"]),
        )
        flash("Your review has been updated.", "success")
    else:
        db.execute(
            """
            INSERT INTO reviews (product_id, user_id, rating, title, comment)
            VALUES (?, ?, ?, ?, ?)
            """,
            (product_id, user_id, rating, title, comment),
        )
        flash("Thank you! Your review has been published.", "success")

    recalculate_product_rating(db, product_id)
    db.commit()
    return redirect(url_for("main.product_detail", product_id=product_id))


@reviews_bp.route("/reviews/<int:review_id>/edit", methods=["POST"])
@login_required
def edit_review(review_id: int):
    """Update a review authored by the currently authenticated customer."""
    db = get_db()
    review = db.execute("SELECT * FROM reviews WHERE id = ?", (review_id,)).fetchone()
    if review is None:
        abort(404)

    if int(review["user_id"]) != int(g.current_user["id"]):
        abort(403, description="You can only edit your own reviews.")

    rating = request.form.get("rating", type=int)
    title = request.form.get("title", "").strip()
    comment = request.form.get("comment", "").strip()

    if rating is None or rating < 1 or rating > 5 or len(title) < 2 or len(comment) < 5:
        flash("Please provide a valid rating (1–5), headline, and comment.", "danger")
        return redirect(url_for("main.product_detail", product_id=review["product_id"]))

    db.execute(
        """
        UPDATE reviews
        SET rating = ?, title = ?, comment = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (rating, title[:100], comment[:1000], review_id),
    )
    recalculate_product_rating(db, review["product_id"])
    db.commit()
    flash("Your review has been updated.", "success")
    return redirect(url_for("main.product_detail", product_id=review["product_id"]))


@reviews_bp.route("/reviews/<int:review_id>/delete", methods=["POST"])
@login_required
def delete_review(review_id: int):
    """Delete a review authored by the currently authenticated customer."""
    db = get_db()
    review = db.execute("SELECT * FROM reviews WHERE id = ?", (review_id,)).fetchone()
    if review is None:
        abort(404)

    if int(review["user_id"]) != int(g.current_user["id"]):
        abort(403, description="You can only delete your own reviews.")

    product_id = review["product_id"]
    db.execute("DELETE FROM reviews WHERE id = ?", (review_id,))
    recalculate_product_rating(db, product_id)
    db.commit()
    flash("Your review has been removed.", "info")
    return redirect(url_for("main.product_detail", product_id=product_id))
