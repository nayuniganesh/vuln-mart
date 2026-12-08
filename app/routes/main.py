"""Public storefront routes: Home, Products catalog, and Product Details."""

import math
from flask import Blueprint, abort, current_app, g, render_template, request

from app.db import get_db

main_bp = Blueprint("main", __name__)


@main_bp.route("/")
def index():
    """Render the VulnMart storefront homepage."""
    db = get_db()

    categories = db.execute(
        """
        SELECT c.id, c.name, c.slug, c.description, c.icon_class,
               COUNT(p.id) AS product_count
        FROM categories c
        LEFT JOIN products p ON p.category_id = c.id AND p.is_active = 1
        GROUP BY c.id
        ORDER BY c.name ASC
        """
    ).fetchall()

    featured_products = db.execute(
        """
        SELECT p.*, c.name AS category_name, c.slug AS category_slug
        FROM products p
        JOIN categories c ON p.category_id = c.id
        WHERE p.is_active = 1 AND p.is_featured = 1
        ORDER BY p.rating DESC, p.created_at DESC
        LIMIT 8
        """
    ).fetchall()

    latest_products = db.execute(
        """
        SELECT p.*, c.name AS category_name, c.slug AS category_slug
        FROM products p
        JOIN categories c ON p.category_id = c.id
        WHERE p.is_active = 1
        ORDER BY p.created_at DESC, p.id DESC
        LIMIT 4
        """
    ).fetchall()

    return render_template(
        "main/index.html",
        categories=categories,
        featured_products=featured_products,
        latest_products=latest_products,
    )


@main_bp.route("/products")
def products():
    """Render the searchable, filterable, and sortable product catalog."""
    db = get_db()

    search_query = request.args.get("q", "").strip()
    category_slug = request.args.get("category", "").strip()
    sort_by = request.args.get("sort", "featured").strip()
    page = request.args.get("page", 1, type=int) or 1
    if page < 1:
        page = 1

    per_page = current_app.config.get("PRODUCTS_PER_PAGE", 12)

    where_clauses = ["p.is_active = 1"]
    params: list = []

    if search_query:
        like_term = f"%{search_query}%"
        where_clauses.append(
            "(p.name LIKE ? OR p.short_description LIKE ? OR p.description LIKE ? OR c.name LIKE ?)"
        )
        params.extend([like_term, like_term, like_term, like_term])

    selected_category = None
    if category_slug:
        selected_category = db.execute(
            "SELECT * FROM categories WHERE slug = ?",
            (category_slug,),
        ).fetchone()
        if selected_category:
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
    if sort_by not in order_map:
        sort_by = "featured"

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
    if page > total_pages:
        page = total_pages
    offset = (page - 1) * per_page

    product_rows = db.execute(
        f"""
        SELECT p.*, c.name AS category_name, c.slug AS category_slug
        FROM products p
        JOIN categories c ON p.category_id = c.id
        WHERE {where_sql}
        ORDER BY {order_sql}
        LIMIT ? OFFSET ?
        """,
        [*params, per_page, offset],
    ).fetchall()

    categories = db.execute(
        """
        SELECT c.id, c.name, c.slug, c.icon_class,
               COUNT(p.id) AS product_count
        FROM categories c
        LEFT JOIN products p ON p.category_id = c.id AND p.is_active = 1
        GROUP BY c.id
        ORDER BY c.name ASC
        """
    ).fetchall()

    return render_template(
        "main/products.html",
        products=product_rows,
        categories=categories,
        selected_category=selected_category,
        category_slug=category_slug,
        search_query=search_query,
        sort_by=sort_by,
        page=page,
        total_pages=total_pages,
        total_count=total_count,
    )


@main_bp.route("/product/<int:product_id>")
def product_detail(product_id: int):
    """Render the detailed view for a single active product."""
    db = get_db()

    product = db.execute(
        """
        SELECT p.*, c.name AS category_name, c.slug AS category_slug
        FROM products p
        JOIN categories c ON p.category_id = c.id
        WHERE p.id = ? AND p.is_active = 1
        """,
        (product_id,),
    ).fetchone()

    if product is None:
        abort(404)

    related_products = db.execute(
        """
        SELECT p.*, c.name AS category_name, c.slug AS category_slug
        FROM products p
        JOIN categories c ON p.category_id = c.id
        WHERE p.category_id = ? AND p.id != ? AND p.is_active = 1
        ORDER BY p.is_featured DESC, p.rating DESC
        LIMIT 4
        """,
        (product["category_id"], product["id"]),
    ).fetchall()

    reviews = db.execute(
        """
        SELECT r.*, u.full_name AS reviewer_name, u.username AS reviewer_username
        FROM reviews r
        JOIN users u ON r.user_id = u.id
        WHERE r.product_id = ?
        ORDER BY r.created_at DESC, r.id DESC
        """,
        (product_id,),
    ).fetchall()

    user_review = None
    if g.get("current_user") is not None:
        user_review = db.execute(
            "SELECT * FROM reviews WHERE product_id = ? AND user_id = ?",
            (product_id, g.current_user["id"]),
        ).fetchone()

    return render_template(
        "main/product_detail.html",
        product=product,
        related_products=related_products,
        reviews=reviews,
        user_review=user_review,
    )
