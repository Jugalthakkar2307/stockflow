let dark = false;
try { dark = localStorage.getItem("theme") === "dark"; } catch (e) {}
document.documentElement.classList.toggle("dark", dark);

window.addEventListener("load", () => {
  // Theme button
  const button = document.querySelector(".theme");
  button.innerHTML = `<i class="bi ${dark ? "bi-sun-fill" : "bi-moon-stars-fill"}"></i>`;
  button.onclick = () => {
    try { localStorage.setItem("theme", dark ? "light" : "dark"); } catch (e) {}
    location.reload();
  };

  // Make chart colors readable in dark mode
  if (dark && window.Chart) {
    const lighter = c => ["#273a46", "#2b3a44", "#2e2e2e"].includes(c) ? "#b7cbd6" : c;
    Object.values(Chart.instances).forEach(chart => {
      chart.data.datasets.forEach(set => {
        set.backgroundColor = Array.isArray(set.backgroundColor)
          ? set.backgroundColor.map(lighter) : lighter(set.backgroundColor);
        if (set.borderColor) set.borderColor = lighter(set.borderColor);
      });
      Object.values(chart.options.scales || {}).forEach(s => {
        s.ticks.color = "#c9d1d6";
        s.grid.color = "#34434d";
      });
      const legend = chart.options.plugins.legend;
      if (legend.labels) legend.labels.color = "#c9d1d6";
      chart.update();
    });
  }

  // Notifications
  const bell = document.querySelector(".bell");
  const menu = document.createElement("div");
  menu.className = "alerts";
  menu.hidden = true;
  bell.appendChild(menu);
  bell.onclick = () => menu.hidden = !menu.hidden;

  fetch("/api/alerts").then(r => r.json()).then(items => {
    const badge = bell.querySelector("span");
    badge.textContent = items.length;
    badge.hidden = items.length === 0;
    menu.textContent = items.length ? "Low stock" : "No alerts";
    items.forEach(([name, stock]) => {
      const link = document.createElement("a");
      link.href = "/products?q=" + encodeURIComponent(name);
      link.textContent = `${name}: ${stock} left`;
      menu.appendChild(link);
    });
  });

  document.querySelectorAll(".insight button, .promo button")
    .forEach(b => b.onclick = () => location.href = "/analytics");
});