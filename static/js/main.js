const bar = document.getElementById("barChart");
const donut = document.getElementById("donutChart");

if (bar && donut) {  // charts exist only on the dashboard
  Chart.defaults.font.family = "Figtree, sans-serif";
  Chart.defaults.color = "#25282b";

  const overview = JSON.parse(bar.dataset.chart);
  new Chart(bar, {
    type: "bar",
    data: {
      labels: overview.labels,
      datasets: [{
        label: "Stock",
        data: overview.values,
        backgroundColor: ["#8ba5b3", "#8ba5b3", "#273a46", "#dd8243", "#7895a5", "#2e2e2e"],
        barPercentage: 0.5
      }]
    },
    options: {
      maintainAspectRatio: false,
      interaction: { mode: "index", intersect: false },  // show value near a bar
      plugins: { legend: { display: false } },
      scales: {
        x: { grid: { display: false } },
        y: { min: 0, ticks: { callback: v => v >= 1000 ? v / 1000 + "K" : v } }
      }
    }
  });

  const categories = JSON.parse(donut.dataset.chart);
  new Chart(donut, {
    type: "doughnut",
    data: {
      labels: categories.map(c => c[0]),
      datasets: [{
        label: "Share (%)",
        data: categories.map(c => c[1]),
        backgroundColor: categories.map(c => c[2])
      }]
    },
    options: {
      maintainAspectRatio: false,
      cutout: "62%",
      interaction: { mode: "nearest", intersect: false },  // show value near a slice
      plugins: { legend: { display: false } }
    }
  });
}