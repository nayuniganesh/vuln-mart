"""Route blueprint registration for VulnMart."""

from flask import Flask

from app.routes.admin import admin_bp
from app.routes.api import api_bp
from app.routes.api_demos import api_demos_bp
from app.routes.auth import auth_bp
from app.routes.cart import cart_bp
from app.routes.main import main_bp
from app.routes.orders import orders_bp
from app.routes.post_deploy_demos import post_deploy_demos_bp
from app.routes.reviews import reviews_bp
from app.routes.sast_demos import sast_demos_bp
from app.routes.uploads import uploads_bp
from app.routes.user import user_bp


def register_blueprints(app: Flask) -> None:
    """Attach all modular blueprints to the Flask application."""
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(user_bp)
    app.register_blueprint(cart_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(reviews_bp)
    app.register_blueprint(uploads_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_bp)
    app.register_blueprint(sast_demos_bp)
    app.register_blueprint(post_deploy_demos_bp)
    app.register_blueprint(api_demos_bp)
