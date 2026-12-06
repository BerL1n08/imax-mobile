(function () {
  const root = document.documentElement;
  const app = document.getElementById("app");

  // Kunduzgi / tungi rejim
  const themeBtn = document.getElementById("themeBtn");
  if (themeBtn) {
    themeBtn.addEventListener("click", () => {
      const cur = root.getAttribute("data-theme") ||
        (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
      const next = cur === "dark" ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("crm-theme", next); } catch (e) {}
    });
  }

  // Telefondagi yon menyu
  const menuBtn = document.getElementById("menuBtn");
  const scrim = document.getElementById("scrim");
  if (menuBtn && app) {
    menuBtn.addEventListener("click", () => app.classList.add("menu-open"));
    scrim.addEventListener("click", () => app.classList.remove("menu-open"));
  }

  // Filtrlardagi select o'zgarsa formani darhol yuborish
  document.querySelectorAll("[data-autosubmit]").forEach((el) => {
    el.addEventListener("change", () => el.form.submit());
  });
})();
