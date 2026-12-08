"""Admin-only isolated Phase 5 post-deploy and cloud flaw demonstration routes."""

from flask import Blueprint, jsonify, make_response, render_template, request

from app.auth import admin_required
from app.post_deploy_fixtures.cloud_storage_fixture import (
    BUCKET_POLICIES,
    check_bucket_access_secure,
    list_simulated_bucket_vulnerable,
    read_simulated_bucket_object_vulnerable,
)
from app.post_deploy_fixtures.cors_fixture import (
    SYNTHETIC_PUBLIC_CATALOG_SAMPLE,
    build_permissive_cors_headers,
    build_secure_cors_headers,
)
from app.post_deploy_fixtures.idor_fixture import (
    SYNTHETIC_DEMO_USERS,
    get_synthetic_record_secure,
    get_synthetic_record_vulnerable,
)
from app.post_deploy_fixtures.security_config_fixture import (
    compare_security_configurations,
    inspect_missing_headers_demo,
)
from app.post_deploy_fixtures.ssrf_fixture import (
    simulate_unsafe_url_fetch,
    validate_and_fetch_secure,
)

post_deploy_demos_bp = Blueprint(
    "post_deploy_demos",
    __name__,
    url_prefix="/admin/cloud-lab",
)


@post_deploy_demos_bp.route("", methods=["GET"])
@admin_required
def cloud_lab_overview():
    """Render an interactive admin overview for Phase 5 post-deploy & cloud demonstrations."""
    return render_template(
        "admin/cloud_lab.html",
        config_comparison=compare_security_configurations(),
        header_info=inspect_missing_headers_demo({}),
        demo_users=SYNTHETIC_DEMO_USERS,
        buckets=BUCKET_POLICIES,
    )


@post_deploy_demos_bp.route("/security-config", methods=["GET"])
@admin_required
def demo_security_config():
    """DS-035: Compare insecure vs. hardened application configuration fixtures."""
    return jsonify(compare_security_configurations()), 200


@post_deploy_demos_bp.route("/missing-headers", methods=["GET"])
@admin_required
def demo_missing_headers():
    """
    DS-036: Dedicated route where after_request intentionally omits the 5 security headers
    so learners can inspect the difference in browser DevTools or HTTP tests.
    """
    return (
        jsonify(
            {
                "ds_id": "DS-036",
                "route": "/admin/cloud-lab/missing-headers",
                "note": (
                    "This isolated demonstration route intentionally omits Content-Security-Policy, "
                    "X-Content-Type-Options, X-Frame-Options, Strict-Transport-Security, and "
                    "Referrer-Policy headers. Normal VulnMart routes include all five."
                ),
                **inspect_missing_headers_demo({}),
            }
        ),
        200,
    )


@post_deploy_demos_bp.route("/secure-headers", methods=["GET"])
@admin_required
def demo_secure_headers():
    """DS-036 Remediation: Normal hardened endpoint returning all 5 security headers."""
    return (
        jsonify(
            {
                "ds_id": "DS-036",
                "mode": "secure_headers_present",
                "note": "Inspect this response's HTTP headers to verify all 5 security headers are set.",
            }
        ),
        200,
    )


@post_deploy_demos_bp.route("/cors-demo", methods=["GET", "OPTIONS"])
@admin_required
def demo_cors_permissive():
    """DS-037: Permissive CORS demonstration using synthetic catalog data only."""
    resp = make_response(
        jsonify(
            {
                "ds_id": "DS-037",
                "mode": "overly_permissive_cors",
                "credentials_allowed": False,
                "catalog_sample": SYNTHETIC_PUBLIC_CATALOG_SAMPLE,
            }
        ),
        200,
    )
    for k, v in build_permissive_cors_headers(request.headers.get("Origin")).items():
        resp.headers[k] = v
    return resp


@post_deploy_demos_bp.route("/cors-secure", methods=["GET"])
@admin_required
def demo_cors_secure():
    """DS-037 Remediation: Strict origin allowlist CORS endpoint."""
    resp = make_response(
        jsonify(
            {
                "ds_id": "DS-037",
                "mode": "strict_origin_allowlist",
                "catalog_sample": SYNTHETIC_PUBLIC_CATALOG_SAMPLE,
            }
        ),
        200,
    )
    for k, v in build_secure_cors_headers(request.headers.get("Origin")).items():
        resp.headers[k] = v
    return resp


@post_deploy_demos_bp.route("/idor/vulnerable/<int:record_id>", methods=["GET"])
@admin_required
def demo_idor_vulnerable(record_id: int):
    """DS-038: Vulnerable synthetic object lookup lacking ownership check."""
    acting_user_id = request.args.get("demo_user_id", 101, type=int) or 101
    result = get_synthetic_record_vulnerable(record_id, acting_user_id)
    status = 200 if result.get("found") else 404
    return jsonify(result), status


@post_deploy_demos_bp.route("/idor/secure/<int:record_id>", methods=["GET"])
@admin_required
def demo_idor_secure(record_id: int):
    """DS-038 Remediation: Secure synthetic object lookup enforcing ownership."""
    acting_user_id = request.args.get("demo_user_id", 101, type=int) or 101
    result, status = get_synthetic_record_secure(record_id, acting_user_id)
    return jsonify(result), status


@post_deploy_demos_bp.route("/ssrf-demo", methods=["GET"])
@admin_required
def demo_ssrf_vulnerable():
    """DS-039: Simulated unsafe URL fetcher returning mock responses only."""
    target_url = request.args.get("url", "https://cdn.vulnmart.local/catalog-feed.json")
    return jsonify(simulate_unsafe_url_fetch(target_url)), 200


@post_deploy_demos_bp.route("/ssrf-secure", methods=["GET"])
@admin_required
def demo_ssrf_secure():
    """DS-039 Remediation: Simulated URL fetcher enforcing HTTPS & host allowlist."""
    target_url = request.args.get("url", "https://cdn.vulnmart.local/catalog-feed.json")
    result, status = validate_and_fetch_secure(target_url)
    return jsonify(result), status


@post_deploy_demos_bp.route("/cloud-storage", methods=["GET"])
@admin_required
def demo_cloud_storage_list():
    """DS-040: List synthetic objects in a simulated public-read storage bucket."""
    bucket = request.args.get("bucket", "misconfigured-invoices-bucket")
    try:
        return jsonify(list_simulated_bucket_vulnerable(bucket)), 200
    except FileNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403


@post_deploy_demos_bp.route("/cloud-storage/object", methods=["GET"])
@admin_required
def demo_cloud_storage_object():
    """DS-040: Read a synthetic object from a simulated storage bucket."""
    bucket = request.args.get("bucket", "misconfigured-invoices-bucket")
    key = request.args.get("key", "synthetic_invoice_export.txt")
    try:
        return jsonify(read_simulated_bucket_object_vulnerable(bucket, key)), 200
    except FileNotFoundError as exc:
        return jsonify({"error": str(exc)}), 404
    except PermissionError as exc:
        return jsonify({"error": str(exc)}), 403


@post_deploy_demos_bp.route("/cloud-storage/secure", methods=["GET"])
@admin_required
def demo_cloud_storage_secure():
    """DS-040 Remediation: Enforce private ACL & block public access on sensitive bucket."""
    bucket = request.args.get("bucket", "misconfigured-invoices-bucket")
    owner = request.args.get("owner", "false").lower() == "true"
    result, status = check_bucket_access_secure(bucket, owner)
    return jsonify(result), status
