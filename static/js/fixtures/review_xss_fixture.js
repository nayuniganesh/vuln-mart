/**
 * DS-021: Isolated DOM / React XSS Fixture (Product Reviews)
 *
 * IMPORTANT:
 * - This fixture is NOT loaded by any public storefront template.
 * - Intended solely for local SAST static analysis and isolated browser/unit testing.
 * - Actual customer reviews in templates/main/product_detail.html remain Jinja2 auto-escaped.
 */

// Classic DOM XSS sink pattern identifiable by SAST scanners (DS-021)
export function renderUnsafeReviewDomFixture(reviewComment, targetElement = null, dryRun = true) {
  const htmlMarkup = "<div class='vm-review-preview'>" + reviewComment + "</div>";

  // Dry-run mode prevents executing arbitrary HTML/JS in the live browser DOM
  if (dryRun || !targetElement) {
    return {
      dsId: "DS-021",
      dryRun: true,
      unsafeSinkPattern: "element.innerHTML = htmlMarkup",
      wouldRenderMarkup: htmlMarkup,
    };
  }

  // DS-021: Unsanitized HTML assigned directly to innerHTML (isolated local fixture only)
  targetElement.innerHTML = htmlMarkup;
  return { dsId: "DS-021", dryRun: false, rendered: true };
}

// React dangerouslySetInnerHTML sink pattern identifiable by SAST scanners (DS-021)
export function buildUnsafeReactReviewProps(rawReviewComment) {
  return {
    className: "vm-review-comment",
    // DS-021: React dangerouslySetInnerHTML with unescaped review text
    dangerouslySetInnerHTML: { __html: rawReviewComment },
  };
}
