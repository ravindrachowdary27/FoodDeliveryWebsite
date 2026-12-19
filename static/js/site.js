document.addEventListener("DOMContentLoaded", () => {
  const money = (value) =>
    new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 }).format(Number(value));

  const showMessage = (message, isError = false) => {
    let container = document.querySelector(".messages");
    if (!container) {
      container = document.createElement("div");
      container.className = "messages";
      container.setAttribute("role", "status");
      document.body.append(container);
    }
    const notice = document.createElement("div");
    notice.className = `message${isError ? " error" : ""}`;
    notice.textContent = message;
    container.append(notice);
    window.setTimeout(() => notice.remove(), 3200);
  };

  const updateCartCount = (count) => {
    document.querySelectorAll(".cart-link b, [data-cart-count]").forEach((element) => {
      element.textContent = count;
    });
    const mobileCart = document.querySelector('.mobile-nav a[href^="/cart/"] span');
    if (mobileCart) mobileCart.textContent = `Bag (${count})`;
  };

  document.querySelectorAll(".js-add-to-cart").forEach((form) => {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const button = form.querySelector("button");
      try {
        const response = await fetch(form.getAttribute("action"), {
          method: "POST",
          body: new FormData(form),
          headers: { "X-Requested-With": "XMLHttpRequest", Accept: "application/json" },
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Couldn't add that dish.");
        updateCartCount(result.item_count);
        showMessage(`${result.food} added to your bag.`);
        button.querySelector("span").textContent = "Added";
        window.setTimeout(() => {
          if (button.isConnected) button.querySelector("span").textContent = "Add";
        }, 1400);
      } catch (error) {
        showMessage(error.message || "Something went wrong. Please try again.", true);
      }
    });
  });

  document.querySelectorAll(".js-cart-update").forEach((form) => {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      const data = new FormData(form);
      if (event.submitter && event.submitter.name) {
        data.set(event.submitter.name, event.submitter.value);
      }
      try {
        const response = await fetch(form.getAttribute("action"), {
          method: "POST",
          body: data,
          headers: { "X-Requested-With": "XMLHttpRequest", Accept: "application/json" },
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.error || "Couldn't update your bag.");
        updateCartCount(result.item_count);
        const row = form.closest("[data-cart-item]");
        if (result.deleted) {
          row.remove();
          if (!document.querySelector("[data-cart-item]")) {
            window.location.reload();
            return;
          }
        } else {
          row.querySelector("[data-item-quantity]").textContent = result.quantity;
          row.querySelector("[data-line-total]").textContent = `₹${money(result.line_total)}`;
        }
        document.querySelectorAll("[data-cart-subtotal]").forEach((element) => {
          element.textContent = money(result.subtotal);
        });
      } catch (error) {
        showMessage(error.message || "Something went wrong. Please try again.", true);
      }
    });
  });

  const tabs = document.querySelectorAll("[data-tab]");
  const panels = document.querySelectorAll(".auth-form-wrap");
  tabs.forEach((tab) => {
    tab.addEventListener("click", () => {
      const target = tab.dataset.tab;
      panels.forEach((panel) => panel.classList.toggle("hidden", panel.id !== target));
      document.querySelectorAll(".auth-tab").forEach((item) => {
        item.classList.toggle("active", item.dataset.tab === target);
      });
    });
  });

  const filterForm = document.querySelector("#filters");
  if (filterForm) {
    filterForm.querySelectorAll('input[type="radio"]').forEach((input) => {
      input.addEventListener("change", () => filterForm.requestSubmit());
    });
  }
});
