"""DS-021: Isolated DOM / React XSS fixture metadata & local test helper (Product Reviews)."""

from pathlib import Path

JS_FIXTURE_PATH = (
    Path(__file__).resolve().parent.parent.parent / "static" / "js" / "fixtures" / "review_xss_fixture.js"
).resolve()


def inspect_review_xss_fixture(sample_review_text: str) -> dict:
    """
    DS-021: Inspect the isolated DOM/React XSS product-review fixture without
    rendering unescaped HTML or executing arbitrary JavaScript.
    """
    source_code = JS_FIXTURE_PATH.read_text(encoding="utf-8") if JS_FIXTURE_PATH.is_file() else ""
    return {
        "ds_id": "DS-021",
        "application_area": "Product Reviews",
        "exposed_to_public_users": False,
        "executed_javascript": False,
        "fixture_file": "static/js/fixtures/review_xss_fixture.js",
        "contains_innerhtml_sink": ".innerHTML =" in source_code,
        "contains_react_dangerously_set_inner_html": "dangerouslySetInnerHTML" in source_code,
        "escaped_sample_input": sample_review_text,
    }
