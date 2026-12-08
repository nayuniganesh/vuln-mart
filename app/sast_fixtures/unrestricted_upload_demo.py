"""DS-034: Isolated Unrestricted File Upload demonstration fixture (Profile Image Upload)."""

import os
from pathlib import Path

SANDBOX_UPLOAD_DIR = (Path(__file__).resolve().parent / "sandbox_uploads").resolve()
SAMPLE_INPUTS_DIR = (Path(__file__).resolve().parent / "sample_upload_inputs").resolve()


def unsafe_demo_profile_upload(file_storage) -> dict:
    """
    DS-034: Intentional educational Unrestricted File Upload fixture.
    Demonstrates accepting any uploaded file extension/MIME type without validation,
    while enforcing strict storage isolation (basename only inside SANDBOX_UPLOAD_DIR)
    so uploaded files cannot overwrite application files or execute.
    """
    SANDBOX_UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

    raw_filename = getattr(file_storage, "filename", "") or ""
    if not raw_filename:
        raise ValueError("No filename provided.")

    # Strip directory traversal components so app code/config can never be overwritten
    leaf_name = os.path.basename(raw_filename.replace("\\", "/"))
    if not leaf_name or leaf_name in (".", ".."):
        raise ValueError("Invalid filename.")

    # DS-034: Missing extension allowlist and missing MIME/magic-byte validation
    destination = os.path.join(str(SANDBOX_UPLOAD_DIR), leaf_name)
    resolved_dest = Path(destination).resolve()
    if not resolved_dest.is_relative_to(SANDBOX_UPLOAD_DIR):
        raise PermissionError("Storage isolation violation blocked.")

    file_storage.save(destination)
    ext = Path(leaf_name).suffix.lower() or "(none)"

    return {
        "ds_id": "DS-034",
        "saved_filename": leaf_name,
        "extension": ext,
        "validated_file_type": False,
        "isolated_directory": str(SANDBOX_UPLOAD_DIR),
        "executable": False,
    }
