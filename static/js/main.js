/**
 * VulnMart Storefront Client-Side Interactions
 */

document.addEventListener("DOMContentLoaded", () => {
  // 1. Auto-dismiss transient info/success alerts after 5 seconds
  const alerts = document.querySelectorAll(".alert[data-auto-dismiss='true']");
  alerts.forEach((alertEl) => {
    setTimeout(() => {
      if (window.bootstrap && window.bootstrap.Alert) {
        const bsAlert = window.bootstrap.Alert.getOrCreateInstance(alertEl);
        bsAlert.close();
      }
    }, 5000);
  });

  // 2. Toggle password visibility for password fields
  document.querySelectorAll("[data-toggle-password]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const targetId = btn.getAttribute("data-toggle-password");
      const input = document.getElementById(targetId);
      if (!input) return;

      const icon = btn.querySelector("i");
      if (input.type === "password") {
        input.type = "text";
        if (icon) {
          icon.classList.remove("bi-eye");
          icon.classList.add("bi-eye-slash");
        }
      } else {
        input.type = "password";
        if (icon) {
          icon.classList.remove("bi-eye-slash");
          icon.classList.add("bi-eye");
        }
      }
    });
  });

  // 3. Bootstrap client-side form validation feedback
  document.querySelectorAll(".needs-validation").forEach((form) => {
    form.addEventListener(
      "submit",
      (event) => {
        if (!form.checkValidity()) {
          event.preventDefault();
          event.stopPropagation();
        }
        form.classList.add("was-validated");
      },
      false
    );
  });

  // 4. Trim whitespace in search forms before submission
  document.querySelectorAll("form[data-search-form]").forEach((form) => {
    form.addEventListener("submit", () => {
      const qInput = form.querySelector("input[name='q']");
      if (qInput) {
        qInput.value = qInput.value.trim();
      }
    });
  });

  // 5. Product detail quantity stepper & wishlist toggle UX
  const qtyInput = document.getElementById("vm-qty-input");
  const qtyDec = document.getElementById("vm-qty-dec");
  const qtyInc = document.getElementById("vm-qty-inc");
  if (qtyInput && qtyDec && qtyInc) {
    const maxStock = parseInt(qtyInput.getAttribute("max") || "99", 10);
    qtyDec.addEventListener("click", () => {
      const current = parseInt(qtyInput.value || "1", 10);
      if (current > 1) qtyInput.value = String(current - 1);
    });
    qtyInc.addEventListener("click", () => {
      const current = parseInt(qtyInput.value || "1", 10);
      if (current < maxStock) qtyInput.value = String(current + 1);
    });
  }

  const wishlistBtn = document.getElementById("vm-wishlist-btn");
  if (wishlistBtn) {
    wishlistBtn.addEventListener("click", () => {
      const icon = wishlistBtn.querySelector("i");
      const label = wishlistBtn.querySelector("span");
      const saved = wishlistBtn.classList.toggle("active");
      if (icon) {
        icon.className = saved ? "bi bi-heart-fill text-danger me-1" : "bi bi-heart me-1";
      }
      if (label) {
        label.textContent = saved ? "Saved to Wishlist" : "Save for Later";
      }
    });
  }

  // 6. Auto-submit sort/filter select controls cleanly without inline handlers
  document.querySelectorAll("select[data-auto-submit='true']").forEach((selectEl) => {
    selectEl.addEventListener("change", () => {
      if (selectEl.form) selectEl.form.submit();
    });
  });

  // 7. Admin delete confirmation modal binding
  const deleteModalEl = document.getElementById("deleteProductModal");
  if (deleteModalEl) {
    deleteModalEl.addEventListener("show.bs.modal", (event) => {
      const triggerBtn = event.relatedTarget;
      if (!triggerBtn) return;
      const productName = triggerBtn.getAttribute("data-product-name") || "this product";
      const deleteUrl = triggerBtn.getAttribute("data-delete-url");

      const nameTarget = deleteModalEl.querySelector("#deleteProductName");
      const formTarget = deleteModalEl.querySelector("#deleteProductForm");
      if (nameTarget) nameTarget.textContent = productName;
      if (formTarget && deleteUrl) formTarget.setAttribute("action", deleteUrl);
    });
  }
});
