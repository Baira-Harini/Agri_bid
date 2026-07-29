document.addEventListener("DOMContentLoaded", function () {
  // Mobile sidebar toggle
  const toggleBtn = document.getElementById("sidebarToggle");
  const sidebar = document.getElementById("appSidebar");
  if (toggleBtn && sidebar) {
    toggleBtn.addEventListener("click", () => sidebar.classList.toggle("show"));
  }

  // Auto-dismiss alerts after 4s
  document.querySelectorAll(".alert-dismissible").forEach((el) => {
    setTimeout(() => {
      const alert = bootstrap.Alert.getOrCreateInstance(el);
      alert.close();
    }, 4000);
  });

  // Button loading state on form submit
  document.querySelectorAll("form[data-loading-text]").forEach((form) => {
    form.addEventListener("submit", function () {
      const btn = form.querySelector('button[type="submit"]');
      if (btn) {
        btn.disabled = true;
        btn.innerHTML =
          '<span class="spinner-border spinner-border-sm me-2"></span>' + form.dataset.loadingText;
      }
    });
  });

  // Fade-in animation for cards
  document.querySelectorAll(".fade-in-up").forEach((el, i) => {
    el.style.animationDelay = (i * 0.05) + "s";
  });
});
