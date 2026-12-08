"""Secure file upload, preview/download, and deletion routes."""

import io
from pathlib import Path
import secrets
from flask import (
    Blueprint,
    abort,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    send_file,
    url_for,
)
from werkzeug.utils import secure_filename

from app.auth import login_required
from app.db import get_db

uploads_bp = Blueprint("uploads", __name__, url_prefix="/uploads")

MIME_BY_EXT = {
    "png": "image/png",
    "jpg": "image/jpeg",
    "jpeg": "image/jpeg",
    "webp": "image/webp",
    "pdf": "application/pdf",
    "txt": "text/plain",
}


def _validate_file_signature(ext: str, content: bytes) -> bool:
    """Validate basic file header/magic bytes to match the allowed extension."""
    if not content:
        return False
    if ext == "png":
        return content.startswith(b"\x89PNG\r\n\x1a\n")
    if ext in ("jpg", "jpeg"):
        return content.startswith(b"\xff\xd8\xff")
    if ext == "webp":
        return len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP"
    if ext == "pdf":
        return content.startswith(b"%PDF-")
    if ext == "txt":
        if b"\x00" in content:
            return False
        try:
            content.decode("utf-8")
            return True
        except UnicodeDecodeError:
            return False
    return False


def _save_validated_upload(file_storage, upload_type: str, description: str) -> tuple[bool, str]:
    """Validate size, extension, magic bytes, and persist an uploaded file safely."""
    if file_storage is None or not file_storage.filename:
        return False, "Please select a file to upload."

    original_name = Path(file_storage.filename).name
    safe_base = secure_filename(original_name)
    if "." not in original_name:
        return False, "Uploaded file must have a valid file extension."

    ext = original_name.rsplit(".", 1)[1].lower()
    allowed_exts = (
        current_app.config["ALLOWED_PROFILE_EXTENSIONS"]
        if upload_type == "profile_picture"
        else current_app.config["ALLOWED_DOCUMENT_EXTENSIONS"]
    )
    if ext not in allowed_exts:
        allowed_str = ", ".join(sorted(allowed_exts))
        return False, f"File type '.{ext}' is not allowed. Permitted types: {allowed_str}."

    content = file_storage.read()
    max_size = int(current_app.config.get("MAX_UPLOAD_SIZE", 2 * 1024 * 1024))
    if len(content) == 0:
        return False, "Uploaded file is empty."
    if len(content) > max_size:
        return False, f"File exceeds the maximum allowed size of {max_size // (1024 * 1024)} MB."

    if not _validate_file_signature(ext, content):
        return False, "File contents do not match the declared file type."

    if not safe_base or "." not in safe_base:
        safe_base = f"upload.{ext}"

    stored_name = f"{secrets.token_hex(12)}_{safe_base}"
    subdir_name = "profile_pictures" if upload_type == "profile_picture" else "documents"
    upload_root = Path(current_app.config["UPLOAD_FOLDER"]).resolve()
    target_dir = (upload_root / subdir_name).resolve()
    target_dir.mkdir(parents=True, exist_ok=True)
    target_path = (target_dir / stored_name).resolve()

    if not target_path.is_relative_to(target_dir):
        return False, "Invalid upload path."

    target_path.write_bytes(content)

    db = get_db()
    user_id = g.current_user["id"]
    mime_type = MIME_BY_EXT.get(ext, "application/octet-stream")
    cur = db.execute(
        """
        INSERT INTO uploads (
            user_id, upload_type, original_filename, stored_filename,
            mime_type, file_size, description
        )
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            user_id,
            upload_type,
            original_name[:120],
            stored_name,
            mime_type,
            len(content),
            description[:200],
        ),
    )
    upload_id = int(cur.lastrowid)

    if upload_type == "profile_picture":
        db.execute(
            "UPDATE users SET profile_picture = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (str(upload_id), user_id),
        )

    db.commit()
    return True, f"'{original_name}' uploaded successfully."


@uploads_bp.route("")
@login_required
def manage_uploads():
    """Display the customer's uploaded profile pictures and documents."""
    db = get_db()
    files = db.execute(
        """
        SELECT * FROM uploads
        WHERE user_id = ?
        ORDER BY created_at DESC, id DESC
        """,
        (g.current_user["id"],),
    ).fetchall()
    return render_template("user/uploads.html", uploads=files, user=g.current_user)


@uploads_bp.route("/profile-picture", methods=["POST"])
@login_required
def upload_profile_picture():
    """Upload and assign a validated profile picture for the current user."""
    file_obj = request.files.get("file")
    ok, msg = _save_validated_upload(file_obj, "profile_picture", "Profile avatar")
    flash(msg, "success" if ok else "danger")

    next_target = request.form.get("next", "")
    if next_target == "profile":
        return redirect(url_for("user.profile"))
    return redirect(url_for("uploads.manage_uploads"))


@uploads_bp.route("/document", methods=["POST"])
@login_required
def upload_document():
    """Upload a validated customer document (PDF, TXT, PNG, JPG)."""
    file_obj = request.files.get("file")
    description = request.form.get("description", "").strip()
    ok, msg = _save_validated_upload(file_obj, "document", description)
    flash(msg, "success" if ok else "danger")
    return redirect(url_for("uploads.manage_uploads"))


@uploads_bp.route("/file/<int:upload_id>")
def serve_file(upload_id: int):
    """Serve or download an uploaded file only to its owner or an administrator."""
    current_user = g.get("current_user")
    current_admin = g.get("current_admin")
    if current_user is None and current_admin is None:
        abort(401)

    db = get_db()
    record = db.execute("SELECT * FROM uploads WHERE id = ?", (upload_id,)).fetchone()
    if record is None:
        abort(404)

    if current_admin is None and int(record["user_id"]) != int(current_user["id"]):
        abort(403, description="You do not have permission to access this file.")

    subdir_name = "profile_pictures" if record["upload_type"] == "profile_picture" else "documents"
    target_dir = (Path(current_app.config["UPLOAD_FOLDER"]).resolve() / subdir_name).resolve()
    target_file = (target_dir / record["stored_filename"]).resolve()
    if not target_file.is_relative_to(target_dir) or not target_file.is_file():
        abort(404)

    as_attachment = request.args.get("download") == "1"
    file_bytes = target_file.read_bytes()
    return send_file(
        io.BytesIO(file_bytes),
        mimetype=record["mime_type"],
        as_attachment=as_attachment,
        download_name=record["original_filename"],
    )


@uploads_bp.route("/<int:upload_id>/delete", methods=["POST"])
@login_required
def delete_upload(upload_id: int):
    """Delete an uploaded file owned by the current customer."""
    db = get_db()
    user_id = g.current_user["id"]
    record = db.execute("SELECT * FROM uploads WHERE id = ?", (upload_id,)).fetchone()
    if record is None:
        abort(404)

    if int(record["user_id"]) != int(user_id):
        abort(403, description="You can only delete your own uploaded files.")

    subdir_name = "profile_pictures" if record["upload_type"] == "profile_picture" else "documents"
    target_dir = (Path(current_app.config["UPLOAD_FOLDER"]).resolve() / subdir_name).resolve()
    target_file = (target_dir / record["stored_filename"]).resolve()
    if target_file.is_relative_to(target_dir) and target_file.is_file():
        target_file.unlink()

    db.execute("DELETE FROM uploads WHERE id = ?", (upload_id,))
    if g.current_user["profile_picture"] == str(upload_id):
        db.execute(
            "UPDATE users SET profile_picture = '', updated_at = CURRENT_TIMESTAMP WHERE id = ?",
            (user_id,),
        )
    db.commit()
    flash(f"Deleted '{record['original_filename']}'.", "info")
    return redirect(url_for("uploads.manage_uploads"))
