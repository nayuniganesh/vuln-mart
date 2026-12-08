"""DS-022: Isolated Path Traversal demonstration fixture (File Download)."""

import os
from pathlib import Path

SANDBOX_ROOT = (Path(__file__).resolve().parent / "sandbox_files").resolve()
PUBLIC_DOCS_DIR = (SANDBOX_ROOT / "public_docs").resolve()


def unsafe_demo_file_read(requested_filename: str) -> dict:
    """
    DS-022: Intentional educational Path Traversal fixture (File Download).
    Demonstrates joining user input directly onto PUBLIC_DOCS_DIR without validating
    against traversal sequences (`../`), allowing traversal into the sibling
    `internal_fixture/` folder while strictly blocking any escape outside SANDBOX_ROOT.
    """
    # DS-022: Unsafe path join without canonical containment check against PUBLIC_DOCS_DIR
    candidate_path = os.path.join(str(PUBLIC_DOCS_DIR), requested_filename)
    resolved_path = Path(candidate_path).resolve()

    # Hard runtime sandbox isolation: never permit reading host files or real app files
    if not resolved_path.is_relative_to(SANDBOX_ROOT):
        raise PermissionError("Access denied: path escapes the synthetic sandbox directory.")

    if not resolved_path.is_file():
        raise FileNotFoundError("Requested synthetic fixture file was not found.")

    traversed_out_of_public = not resolved_path.is_relative_to(PUBLIC_DOCS_DIR)
    return {
        "ds_id": "DS-022",
        "requested_filename": requested_filename,
        "resolved_relative_to_sandbox": str(resolved_path.relative_to(SANDBOX_ROOT)),
        "traversed_out_of_public_docs": traversed_out_of_public,
        "content": resolved_path.read_text(encoding="utf-8"),
    }
