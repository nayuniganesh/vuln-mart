"""Admin-only isolated SAST demonstration endpoints for Phase 4 verification."""

from flask import Blueprint, jsonify, request

from app.auth import admin_required
from app.sast_fixtures.code_injection_demo import unsafe_discount_calculator
from app.sast_fixtures.command_injection_demo import unsafe_diagnostic_ping
from app.sast_fixtures.dom_xss_demo import inspect_review_xss_fixture
from app.sast_fixtures.path_traversal_demo import unsafe_demo_file_read
from app.sast_fixtures.sql_injection_demo import unsafe_demo_product_search
from app.sast_fixtures.unrestricted_upload_demo import unsafe_demo_profile_upload

sast_demos_bp = Blueprint("sast_demos", __name__, url_prefix="/admin/sast-lab")


@sast_demos_bp.route("/product-search", methods=["GET"])
@admin_required
def demo_sql_injection():
    """DS-015: Isolated product search SQL injection demonstration endpoint."""
    query_text = request.args.get("q", "AeroPulse")
    return jsonify(unsafe_demo_product_search(query_text)), 200


@sast_demos_bp.route("/diagnostic-ping", methods=["GET"])
@admin_required
def demo_command_injection():
    """DS-017: Isolated simulated OS command injection demonstration endpoint."""
    host = request.args.get("host", "localhost")
    return jsonify(unsafe_diagnostic_ping(host)), 200


@sast_demos_bp.route("/discount-calc", methods=["GET"])
@admin_required
def demo_code_injection():
    """DS-018: Isolated dynamic calculation code injection demonstration endpoint."""
    expr = request.args.get("expr", "100 * 0.85")
    return jsonify(unsafe_discount_calculator(expr)), 200


@sast_demos_bp.route("/review-xss-fixture", methods=["GET"])
@admin_required
def demo_dom_xss():
    """DS-021: Isolated product review DOM/React XSS fixture inspection endpoint."""
    sample = request.args.get("comment", "Great product!")
    return jsonify(inspect_review_xss_fixture(sample)), 200


@sast_demos_bp.route("/download-fixture", methods=["GET"])
@admin_required
def demo_path_traversal():
    """DS-022: Isolated synthetic directory path traversal demonstration endpoint."""
    filename = request.args.get("file", "warranty_guide.txt")
    try:
        return jsonify(unsafe_demo_file_read(filename)), 200
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403
    except FileNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404


@sast_demos_bp.route("/upload-fixture", methods=["POST"])
@admin_required
def demo_unrestricted_upload():
    """DS-034: Isolated unrestricted profile image upload demonstration endpoint."""
    file_obj = request.files.get("file")
    try:
        return jsonify(unsafe_demo_profile_upload(file_obj)), 201
    except (ValueError, PermissionError) as exc:
        return jsonify({"error": str(exc)}), 400
