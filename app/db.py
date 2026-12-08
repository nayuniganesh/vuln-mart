"""Database connection helpers, schema initialization, and sample seeding."""

import sqlite3
from pathlib import Path
from flask import current_app, g
from werkzeug.security import generate_password_hash


def get_db() -> sqlite3.Connection:
    """Return a per-request SQLite connection with Row factory and FK constraints."""
    if "db" not in g:
        db_path = Path(current_app.config["DATABASE_PATH"])
        db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")
        g.db = conn
    return g.db


def close_db(exception=None) -> None:
    """Close the per-request SQLite connection on teardown."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def _apply_safe_migrations(conn: sqlite3.Connection) -> None:
    """Apply non-destructive schema migrations to preserve existing Phase 1 data."""
    user_cols = {
        row[1] for row in conn.execute("PRAGMA table_info(users)").fetchall()
    }
    if user_cols and "profile_picture" not in user_cols:
        conn.execute("ALTER TABLE users ADD COLUMN profile_picture TEXT DEFAULT ''")


def init_db_schema(db_path: Path, schema_path: Path) -> None:
    """Create database directory and execute schema.sql idempotently."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        _apply_safe_migrations(conn)
        schema_sql = schema_path.read_text(encoding="utf-8")
        conn.executescript(schema_sql)
        _apply_safe_migrations(conn)
        conn.commit()
    finally:
        conn.close()


def seed_sample_data(db_path: Path) -> dict[str, int]:
    """Populate initial synthetic categories, products, users, admins, reviews, and sample orders if empty."""
    counts = {
        "categories": 0,
        "products": 0,
        "users": 0,
        "admins": 0,
        "reviews": 0,
        "orders": 0,
    }

    conn = sqlite3.connect(str(db_path))
    try:
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON;")

        # 1. Seed categories
        existing_cats = conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0]
        if existing_cats == 0:
            categories = [
                (
                    "Electronics & Audio",
                    "electronics-audio",
                    "Wireless headphones, smartwatches, portable speakers, and everyday tech.",
                    "bi-headphones",
                ),
                (
                    "Workspace & Gear",
                    "workspace-gear",
                    "Ergonomic stands, mechanical keyboards, and modern desk lighting.",
                    "bi-laptop",
                ),
                (
                    "Home & Living",
                    "home-living",
                    "Thoughtfully crafted ceramics, textiles, and daily home essentials.",
                    "bi-house-heart",
                ),
                (
                    "Apparel & Accessories",
                    "apparel-accessories",
                    "Minimalist backpacks, organic basics, and travel-ready carry.",
                    "bi-bag",
                ),
                (
                    "Fitness & Outdoors",
                    "fitness-outdoors",
                    "Hydration gear, studio mats, and active lifestyle equipment.",
                    "bi-bicycle",
                ),
            ]
            conn.executemany(
                """
                INSERT INTO categories (name, slug, description, icon_class)
                VALUES (?, ?, ?, ?)
                """,
                categories,
            )
            counts["categories"] = len(categories)

        # Build slug -> id lookup
        cat_rows = conn.execute("SELECT id, slug FROM categories").fetchall()
        cat_map = {row["slug"]: row["id"] for row in cat_rows}

        # 2. Seed products
        existing_products = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if existing_products == 0:
            products = [
                (
                    cat_map["electronics-audio"],
                    "VM-EL-1001",
                    "AeroPulse Wireless ANC Headphones",
                    "aeropulse-wireless-anc-headphones",
                    "Hybrid active noise cancelling over-ear headphones with 40-hour battery life.",
                    (
                        "Engineered for crisp studio-grade acoustics and all-day comfort, the "
                        "AeroPulse Wireless ANC Headphones feature 40mm custom dynamic drivers, "
                        "adaptive noise cancellation, multipoint Bluetooth 5.3 pairing, and "
                        "memory-foam ear cushions wrapped in breathable vegan leather."
                    ),
                    149.99,
                    189.99,
                    34,
                    "images/products/headphones.svg",
                    4.8,
                    142,
                    1,
                    1,
                ),
                (
                    cat_map["workspace-gear"],
                    "VM-WS-2001",
                    "Lumina Smart Desk Lamp Pro",
                    "lumina-smart-desk-lamp-pro",
                    "Stepless color temperature LED task lamp with aluminum cantilever arm.",
                    (
                        "Illuminate your desk with flicker-free, high-CRI illumination. "
                        "Lumina Pro offers touch dimming from 2700K warm ambient light to "
                        "6500K daylight focus mode, a weighted anodized aluminum base, and a "
                        "built-in USB-C charging port."
                    ),
                    64.50,
                    79.00,
                    28,
                    "images/products/desk-lamp.svg",
                    4.7,
                    89,
                    1,
                    1,
                ),
                (
                    cat_map["home-living"],
                    "VM-HL-3001",
                    "NordicBrew Ceramic Pour-Over Set",
                    "nordicbrew-ceramic-pour-over-set",
                    "Hand-glazed stoneware dripper and thermal carafe for clean morning coffee.",
                    (
                        "Crafted from heat-retaining stoneware, the NordicBrew Pour-Over Set "
                        "delivers balanced extraction and effortless cleanup. Includes a ribbed "
                        "cone dripper, matching 600ml server, and reusable stainless filter."
                    ),
                    42.00,
                    None,
                    45,
                    "images/products/coffee-set.svg",
                    4.9,
                    214,
                    1,
                    1,
                ),
                (
                    cat_map["apparel-accessories"],
                    "VM-AP-4001",
                    "MetroPack Water-Resistant Backpack",
                    "metropack-water-resistant-backpack",
                    "22L everyday commuter pack with padded 16-inch laptop sleeve.",
                    (
                        "Built with recycled ballistic nylon and weather-sealed zippers, the "
                        "MetroPack keeps your tech and travel gear dry and organized. Features "
                        "hidden passport pocket, luggage pass-through strap, and breathable mesh back panel."
                    ),
                    89.00,
                    110.00,
                    19,
                    "images/products/backpack.svg",
                    4.6,
                    97,
                    1,
                    1,
                ),
                (
                    cat_map["workspace-gear"],
                    "VM-WS-2002",
                    "KeyCraft Tactile Mechanical Keyboard",
                    "keycraft-tactile-mechanical-keyboard",
                    "75% hot-swappable wireless mechanical keyboard with PBT keycaps.",
                    (
                        "Designed for writers and engineers, KeyCraft combines a gasket-mounted "
                        "aluminum frame with factory-lubed tactile switches, tri-mode wireless "
                        "connectivity, and durable dye-sublimated PBT keycaps."
                    ),
                    119.00,
                    None,
                    22,
                    "images/products/keyboard.svg",
                    4.8,
                    163,
                    1,
                    1,
                ),
                (
                    cat_map["fitness-outdoors"],
                    "VM-FO-5001",
                    "TerraFit Insulated Stainless Bottle",
                    "terrafit-insulated-stainless-bottle",
                    "32oz double-wall vacuum flask that keeps drinks icy for 24 hours.",
                    (
                        "Made from food-grade 18/8 stainless steel with a sweat-free matte powder "
                        "coat, TerraFit handles trail runs, gym sessions, and daily commutes. "
                        "Includes both a leak-proof chug cap and wide-mouth loop lid."
                    ),
                    34.99,
                    None,
                    75,
                    "images/products/bottle.svg",
                    4.7,
                    118,
                    0,
                    1,
                ),
                (
                    cat_map["electronics-audio"],
                    "VM-EL-1002",
                    "AuraMini Portable Bluetooth Speaker",
                    "auramini-portable-bluetooth-speaker",
                    "IP67 waterproof 360-degree speaker with deep passive bass radiator.",
                    (
                        "Compact enough for any carry-on yet powerful enough to fill a living "
                        "room, AuraMini delivers 16 hours of continuous playback, stereo pairing "
                        "support, and rugged dust-and-water protection."
                    ),
                    54.99,
                    69.99,
                    41,
                    "images/products/speaker.svg",
                    4.5,
                    76,
                    0,
                    1,
                ),
                (
                    cat_map["apparel-accessories"],
                    "VM-AP-4002",
                    "CloudWeave Organic Cotton Hoodie",
                    "cloudweave-organic-cotton-hoodie",
                    "Heavyweight 420gsm French terry pullover in relaxed everyday fit.",
                    (
                        "Woven from 100% GOTS-certified organic cotton and pre-washed for zero "
                        "shrinkage, the CloudWeave Hoodie offers structured warmth, double-lined "
                        "hood comfort, and reinforced ribbed cuffs."
                    ),
                    68.00,
                    None,
                    52,
                    "images/products/hoodie.svg",
                    4.6,
                    64,
                    0,
                    1,
                ),
                (
                    cat_map["fitness-outdoors"],
                    "VM-FO-5002",
                    "ZenMat Non-Slip Cork Yoga Mat",
                    "zenmat-non-slip-cork-yoga-mat",
                    "5mm sustainably harvested cork and natural tree rubber studio mat.",
                    (
                        "Gain natural grip that improves with warmth and moisture. ZenMat pairs "
                        "an antimicrobial cork top surface with high-density natural rubber "
                        "cushioning to protect joints during daily flow and mobility sessions."
                    ),
                    59.00,
                    None,
                    31,
                    "images/products/yogamat.svg",
                    4.8,
                    53,
                    0,
                    1,
                ),
                (
                    cat_map["workspace-gear"],
                    "VM-WS-2003",
                    "VeloDock Aluminum Laptop Stand",
                    "velodock-aluminum-laptop-stand",
                    "Foldable CNC-machined stand elevating screens to ergonomic eye level.",
                    (
                        "Crafted from solid aerospace-grade aluminum with silicone protective pads, "
                        "VeloDock improves posture and airflow for laptops up to 17 inches while "
                        "folding flat for effortless portability."
                    ),
                    46.00,
                    None,
                    60,
                    "images/products/laptop-stand.svg",
                    4.7,
                    108,
                    0,
                    1,
                ),
                (
                    cat_map["home-living"],
                    "VM-HL-3002",
                    "Solstice Linen Throw Blanket",
                    "solstice-linen-throw-blanket",
                    "Breathable Belgian flax linen throw with subtle herringbone weave.",
                    (
                        "Softened naturally over time, the Solstice Throw adds effortless texture "
                        "to sofas and bedrooms across every season. Generously sized at 50x70 inches "
                        "and machine washable."
                    ),
                    74.00,
                    92.00,
                    24,
                    "images/products/blanket.svg",
                    4.8,
                    41,
                    0,
                    1,
                ),
                (
                    cat_map["electronics-audio"],
                    "VM-EL-1003",
                    "ChronoFit AMOLED Smartwatch",
                    "chronofit-amoled-smartwatch",
                    "Always-on AMOLED fitness tracker with GPS and 10-day battery life.",
                    (
                        "Track workouts, heart rate variability, sleep stages, and notifications "
                        "on a crisp sapphire-glass display. Water-resistant to 5ATM with quick-release "
                        "fluoroelastomer strap."
                    ),
                    129.00,
                    159.00,
                    17,
                    "images/products/smartwatch.svg",
                    4.6,
                    129,
                    1,
                    1,
                ),
            ]
            conn.executemany(
                """
                INSERT INTO products (
                    category_id, sku, name, slug, short_description, description,
                    price, compare_at_price, stock_quantity, image_path,
                    rating, review_count, is_featured, is_active
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                products,
            )
            counts["products"] = len(products)

        # 3. Seed synthetic demo users
        existing_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        if existing_users == 0:
            demo_users = [
                (
                    "Alex Rivera",
                    "alex.rivera",
                    "alex.rivera@example.com",
                    generate_password_hash("UserDemo#2026"),
                    "+1 (555) 234-5678",
                    "742 Evergreen Terrace, Suite 4B, Portland, OR 97205",
                ),
                (
                    "Maya Chen",
                    "maya.chen",
                    "maya.chen@example.com",
                    generate_password_hash("UserDemo#2026"),
                    "+1 (555) 876-5432",
                    "120 Market Street, Apt 9A, San Francisco, CA 94105",
                ),
            ]
            conn.executemany(
                """
                INSERT INTO users (
                    full_name, username, email, password_hash, phone, shipping_address
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                demo_users,
            )
            counts["users"] = len(demo_users)

        # 4. Seed synthetic demo admin
        existing_admins = conn.execute("SELECT COUNT(*) FROM admins").fetchone()[0]
        if existing_admins == 0:
            conn.execute(
                """
                INSERT INTO admins (full_name, username, email, password_hash, role)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    "VulnMart Store Manager",
                    "storeadmin",
                    "admin@vulnmart.local",
                    generate_password_hash("AdminDemo#2026"),
                    "Super Admin",
                ),
            )
            counts["admins"] = 1

        # 5. Seed synthetic product reviews if empty
        existing_reviews = conn.execute("SELECT COUNT(*) FROM reviews").fetchone()[0]
        if existing_reviews == 0:
            alex = conn.execute(
                "SELECT id FROM users WHERE username = 'alex.rivera'"
            ).fetchone()
            maya = conn.execute(
                "SELECT id FROM users WHERE username = 'maya.chen'"
            ).fetchone()
            p1 = conn.execute(
                "SELECT id FROM products WHERE sku = 'VM-EL-1001'"
            ).fetchone()
            p2 = conn.execute(
                "SELECT id FROM products WHERE sku = 'VM-WS-2001'"
            ).fetchone()
            p3 = conn.execute(
                "SELECT id FROM products WHERE sku = 'VM-HL-3001'"
            ).fetchone()
            sample_reviews = []
            if alex and p1:
                sample_reviews.append(
                    (
                        p1["id"],
                        alex["id"],
                        5,
                        "Outstanding noise cancellation for daily commutes",
                        "Battery easily lasts all week and the ear cushions stay comfortable during long flights.",
                    )
                )
            if maya and p1:
                sample_reviews.append(
                    (
                        p1["id"],
                        maya["id"],
                        4,
                        "Crisp audio and reliable multipoint pairing",
                        "Switching between my laptop and phone works seamlessly. Great build quality overall.",
                    )
                )
            if alex and p2:
                sample_reviews.append(
                    (
                        p2["id"],
                        alex["id"],
                        5,
                        "Cleanest desk lamp I have owned",
                        "Stepless warm-to-cool dimming is super smooth and the aluminum arm stays rock solid.",
                    )
                )
            if maya and p3:
                sample_reviews.append(
                    (
                        p3["id"],
                        maya["id"],
                        5,
                        "Brew temperature stays spot on",
                        "Thick ceramic walls hold heat nicely and the pour-over spout pours cleanly without drips.",
                    )
                )
            if sample_reviews:
                conn.executemany(
                    """
                    INSERT INTO reviews (product_id, user_id, rating, title, comment)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    sample_reviews,
                )
                counts["reviews"] = len(sample_reviews)

        # 6. Seed one synthetic historical order for demo customer if empty
        existing_orders = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        if existing_orders == 0:
            alex = conn.execute(
                "SELECT id, full_name, phone, shipping_address FROM users WHERE username = 'alex.rivera'"
            ).fetchone()
            lamp = conn.execute(
                "SELECT id, name, sku, price FROM products WHERE sku = 'VM-WS-2001'"
            ).fetchone()
            coffee = conn.execute(
                "SELECT id, name, sku, price FROM products WHERE sku = 'VM-HL-3001'"
            ).fetchone()
            if alex and lamp and coffee:
                subtotal = round(lamp["price"] + coffee["price"], 2)
                shipping_fee = 0.0  # Over $75 free shipping
                total_amount = round(subtotal + shipping_fee, 2)
                cur = conn.execute(
                    """
                    INSERT INTO orders (
                        order_number, user_id, status, subtotal, shipping_fee, total_amount,
                        shipping_name, shipping_phone, shipping_address, notes
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        "VM-20261201-1001",
                        alex["id"],
                        "Delivered",
                        subtotal,
                        shipping_fee,
                        total_amount,
                        alex["full_name"],
                        alex["phone"],
                        alex["shipping_address"] or "742 Evergreen Terrace, Portland, OR 97205",
                        "Leave package at front porch.",
                    ),
                )
                order_id = cur.lastrowid
                conn.executemany(
                    """
                    INSERT INTO order_items (
                        order_id, product_id, product_name, product_sku, unit_price, quantity, line_total
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    [
                        (order_id, lamp["id"], lamp["name"], lamp["sku"], lamp["price"], 1, lamp["price"]),
                        (order_id, coffee["id"], coffee["name"], coffee["sku"], coffee["price"], 1, coffee["price"]),
                    ],
                )
                conn.execute(
                    """
                    INSERT INTO payments (
                        order_id, user_id, transaction_ref, payment_method, payment_status,
                        amount, card_last4, simulated_note
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        order_id,
                        alex["id"],
                        "TXN-DEMO-1001",
                        "DUMMY_ONLINE",
                        "Success",
                        total_amount,
                        "4242",
                        "Simulated demo card payment approved.",
                    ),
                )
                counts["orders"] = 1

        conn.commit()
    finally:
        conn.close()
    return counts


def recalculate_product_rating(db: sqlite3.Connection, product_id: int) -> None:
    """Recalculate and persist a product's average rating and review count."""
    row = db.execute(
        """
        SELECT COUNT(*) AS cnt, COALESCE(AVG(rating), 0) AS avg_rating
        FROM reviews
        WHERE product_id = ?
        """,
        (product_id,),
    ).fetchone()
    count = row["cnt"]
    avg_rating = round(float(row["avg_rating"]), 2) if count > 0 else 4.5
    db.execute(
        """
        UPDATE products
        SET rating = ?, review_count = ?, updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
        """,
        (avg_rating, count, product_id),
    )


def get_or_create_cart_id(db: sqlite3.Connection, user_id: int) -> int:
    """Return existing cart id for user or create a new cart row."""
    row = db.execute("SELECT id FROM cart WHERE user_id = ?", (user_id,)).fetchone()
    if row is not None:
        return int(row["id"])
    cur = db.execute("INSERT INTO cart (user_id) VALUES (?)", (user_id,))
    return int(cur.lastrowid)


def get_cart_summary(db: sqlite3.Connection, user_id: int) -> dict:
    """Return active cart items, item count, subtotal, shipping, and total for a user."""
    cart_row = db.execute("SELECT id FROM cart WHERE user_id = ?", (user_id,)).fetchone()
    if cart_row is None:
        return {
            "cart_id": None,
            "items": [],
            "item_count": 0,
            "subtotal": 0.0,
            "shipping_fee": 0.0,
            "total": 0.0,
        }

    items = db.execute(
        """
        SELECT ci.id AS item_id, ci.quantity, ci.added_at,
               p.id AS product_id, p.name, p.sku, p.price, p.stock_quantity,
               p.image_path, p.is_active, c.name AS category_name, c.slug AS category_slug
        FROM cart_items ci
        JOIN products p ON ci.product_id = p.id
        JOIN categories c ON p.category_id = c.id
        WHERE ci.cart_id = ?
        ORDER BY ci.added_at DESC, ci.id DESC
        """,
        (cart_row["id"],),
    ).fetchall()

    subtotal = round(sum(float(item["price"]) * int(item["quantity"]) for item in items), 2)
    item_count = sum(int(item["quantity"]) for item in items)
    if subtotal == 0:
        shipping_fee = 0.0
    elif subtotal >= float(current_app.config.get("FREE_SHIPPING_THRESHOLD", 75.00)):
        shipping_fee = 0.0
    else:
        shipping_fee = float(current_app.config.get("STANDARD_SHIPPING_FEE", 7.99))

    total = round(subtotal + shipping_fee, 2)
    return {
        "cart_id": int(cart_row["id"]),
        "items": items,
        "item_count": item_count,
        "subtotal": subtotal,
        "shipping_fee": round(shipping_fee, 2),
        "total": total,
    }


def ensure_database_initialized(db_path: Path, schema_path: Path) -> None:
    """Initialize schema and seed sample data on first startup."""
    init_db_schema(db_path, schema_path)
    seed_sample_data(db_path)
