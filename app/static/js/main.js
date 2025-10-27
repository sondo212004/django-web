// Minimal JS: handle mobile menu toggle (demo only)
const toggle = document.querySelector(".menu-toggle");
if (toggle)
  toggle.addEventListener("click", () => {
    const nav = document.querySelector(".nav-links");
    if (!nav) return;
    const opened = getComputedStyle(nav).display !== "none";
    nav.style.display = opened ? "none" : "flex";
  });