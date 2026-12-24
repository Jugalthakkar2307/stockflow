let dark = false;
try { dark = localStorage.getItem("theme") === "dark"; } catch (e) {}
document.documentElement.classList.toggle("dark", dark);

window.addEventListener("load", () => {
  const button = document.querySelector(".theme");
  button.innerHTML = `<i class="bi ${dark ? "bi-sun-fill" : "bi-moon-stars-fill"}"></i>`;
  button.onclick = () => {
    try { localStorage.setItem("theme", dark ? "light" : "dark"); } catch (e) {}
    location.reload();
  };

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

  // Notifications with read / unread
  const bell = document.querySelector(".bell");
  const badge = bell.querySelector("span");
  const menu = document.createElement("div");
  menu.className = "alerts";
  menu.hidden = true;
  bell.appendChild(menu);
  bell.onclick = () => menu.hidden = !menu.hidden;
  menu.onclick = e => e.stopPropagation();

  fetch("/api/alerts").then(r => r.json()).then(items => {
    const keys = items.map(([name, stock]) => `${name}|${stock}`);
    let saved = [];
    try { saved = JSON.parse(localStorage.getItem("readAlerts")) || []; } catch (e) {}
    const read = new Set(saved.filter(k => keys.includes(k)));
    const links = [];

    function refresh() {
      const unread = keys.filter(k => !read.has(k)).length;
      badge.textContent = unread;
      badge.hidden = unread === 0;
      links.forEach((link, i) => link.style.opacity = read.has(keys[i]) ? 0.45 : 1);
      try { localStorage.setItem("readAlerts", JSON.stringify([...read])); } catch (e) {}
    }

    menu.textContent = items.length ? "Low stock" : "No alerts";
    if (items.length) {
      const all = document.createElement("a");
      all.href = "#";
      all.textContent = "Mark all as read";
      all.onclick = e => { e.preventDefault(); keys.forEach(k => read.add(k)); refresh(); };
      menu.appendChild(all);
    }
    items.forEach(([name, stock], i) => {
      const link = document.createElement("a");
      link.href = "/products?q=" + encodeURIComponent(name);
      link.textContent = `${name}: ${stock} left`;
      link.onclick = () => { read.add(keys[i]); refresh(); };
      links.push(link);
      menu.appendChild(link);
    });
    refresh();
  });

  document.querySelectorAll(".insight button, .promo button")
    .forEach(b => b.onclick = () => location.href = "/analytics");
});

// Show as many Recent Activity rows as the screen has room for
window.addEventListener("load", () => {
  const panel = document.querySelector(".bottom .panel");
  if (!panel) return;
  const rows = [...panel.querySelectorAll("tr")].slice(1);

  function fillActivity() {
    rows.forEach((row, i) => row.hidden = i >= 3);
    for (const row of rows.slice(3)) {
      row.hidden = false;
      if (panel.querySelector("table").getBoundingClientRect().bottom + window.scrollY > window.innerHeight - 16) {
        row.hidden = true;
        break;
      }
    }
  }

  fillActivity();
  window.addEventListener("resize", fillActivity);
});
