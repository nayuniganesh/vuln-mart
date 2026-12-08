"""Admin-only isolated Phase 6 API logic demonstration endpoints."""

from flask import Blueprint, jsonify, make_response, request

from app.api_fixtures.authentication_fixture import (
    generate_demo_token_bundle,
    verify_token_secure,
    verify_token_vulnerable,
)
from app.api_fixtures.bfla_fixture import (
    execute_promo_override_secure,
    execute_promo_override_vulnerable,
)
from app.api_fixtures.bola_fixture import get_wallet_secure, get_wallet_vulnerable
from app.api_fixtures.inventory_fixture import (
    get_v1_beta_debug_vulnerable,
    get_v1_decommissioned_secure,
    get_v2_catalog_active,
)
from app.api_fixtures.mass_assignment_fixture import (
    update_profile_secure,
    update_profile_vulnerable,
)
from app.api_fixtures.resource_consumption_fixture import (
    fetch_items_secure,
    fetch_items_vulnerable,
)
from app.auth import api_admin_required

api_demos_bp = Blueprint("api_demos", __name__, url_prefix="/admin/api-lab")


# DS-041: Broken Object Level Authorization (BOLA)
@api_demos_bp.route("/bola/vulnerable/accounts/<int:account_id>", methods=["GET"])
@api_admin_required
def demo_bola_vulnerable(account_id: int):
    acting_user_id = request.args.get("acting_user_id", 201, type=int) or 201
    data, status = get_wallet_vulnerable(account_id, acting_user_id)
    return jsonify(data), status


@api_demos_bp.route("/bola/secure/accounts/<int:account_id>", methods=["GET"])
@api_admin_required
def demo_bola_secure(account_id: int):
    acting_user_id = request.args.get("acting_user_id", 201, type=int) or 201
    data, status = get_wallet_secure(account_id, acting_user_id)
    return jsonify(data), status


# DS-042: Broken Function Level Authorization (BFLA)
@api_demos_bp.route("/bfla/vulnerable/promo-override", methods=["POST"])
@api_admin_required
def demo_bfla_vulnerable():
    payload = request.get_json(silent=True) or {}
    acting_role = str(payload.get("acting_role", "customer"))
    try:
        discount_percent = int(payload.get("discount_percent", 20))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid discount_percent."}), 400
    data, status = execute_promo_override_vulnerable(acting_role, discount_percent)
    return jsonify(data), status


@api_demos_bp.route("/bfla/secure/promo-override", methods=["POST"])
@api_admin_required
def demo_bfla_secure():
    payload = request.get_json(silent=True) or {}
    acting_role = str(payload.get("acting_role", "customer"))
    try:
        discount_percent = int(payload.get("discount_percent", 20))
    except (TypeError, ValueError):
        return jsonify({"error": "Invalid discount_percent."}), 400
    data, status = execute_promo_override_secure(acting_role, discount_percent)
    return jsonify(data), status


# DS-043: Broken Authentication (Synthetic Tokens)
@api_demos_bp.route("/auth/demo-tokens", methods=["GET"])
@api_admin_required
def demo_auth_tokens():
    return jsonify({"ds_id": "DS-043", "tokens": generate_demo_token_bundle()}), 200


@api_demos_bp.route("/auth/vulnerable-verify", methods=["POST"])
@api_admin_required
def demo_auth_vulnerable():
    payload = request.get_json(silent=True) or {}
    token = str(payload.get("token", ""))
    data, status = verify_token_vulnerable(token)
    return jsonify(data), status


@api_demos_bp.route("/auth/secure-verify", methods=["POST"])
@api_admin_required
def demo_auth_secure():
    payload = request.get_json(silent=True) or {}
    token = str(payload.get("token", ""))
    data, status = verify_token_secure(token)
    return jsonify(data), status


# DS-044: Unrestricted Resource Consumption
@api_demos_bp.route("/resources/vulnerable/items", methods=["GET"])
@api_admin_required
def demo_resources_vulnerable():
    requested_limit = request.args.get("limit", 25, type=int) or 25
    data, status = fetch_items_vulnerable(requested_limit)
    return jsonify(data), status


@api_demos_bp.route("/resources/secure/items", methods=["GET"])
@api_admin_required
def demo_resources_secure():
    client_key = request.args.get("client_key", "demo-client")
    page = request.args.get("page", 1, type=int) or 1
    limit = request.args.get("limit", 5, type=int) or 5
    data, status = fetch_items_secure(client_key, page=page, limit=limit)
    resp = make_response(jsonify(data), status)
    if status == 429:
        resp.headers["Retry-After"] = "60"
    return resp


# DS-045: Improper Inventory Management
@api_demos_bp.route("/inventory/v2/products", methods=["GET"])
@api_admin_required
def demo_inventory_v2():
    data, status = get_v2_catalog_active()
    resp = make_response(jsonify(data), status)
    resp.headers["API-Version"] = "v2"
    return resp


@api_demos_bp.route("/inventory/v1-beta/debug-catalog", methods=["GET"])
@api_admin_required
def demo_inventory_v1_beta_vulnerable():
    data, status = get_v1_beta_debug_vulnerable()
    resp = make_response(jsonify(data), status)
    resp.headers["API-Version"] = "v1-beta"
    return resp


@api_demos_bp.route("/inventory/v1/products", methods=["GET"])
@api_admin_required
def demo_inventory_v1_retired():
    data, status = get_v1_decommissioned_secure()
    resp = make_response(jsonify(data), status)
    resp.headers["Deprecation"] = "true"
    resp.headers["Sunset"] = "Wed, 01 Jul 2026 00:00:00 GMT"
    return resp


# DS-046: Mass Assignment
@api_demos_bp.route("/mass-assignment/vulnerable/profile", methods=["POST"])
@api_admin_required
def demo_mass_assignment_vulnerable():
    payload = request.get_json(silent=True)
    data, status = update_profile_vulnerable(payload)
    return jsonify(data), status


@api_demos_bp.route("/mass-assignment/secure/profile", methods=["POST"])
@api_admin_required
def demo_mass_assignment_secure():
    payload = request.get_json(silent=True)
    data, status = update_profile_secure(payload)
    return jsonify(data), status
