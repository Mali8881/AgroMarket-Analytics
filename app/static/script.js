// Подключаем Chart.js через head:
// <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>

document.addEventListener("DOMContentLoaded", () => {
  const btn = document.getElementById("showForecast");
  if (!btn) return; // если на странице нет кнопки, выходим (например, на /dashboard)

  btn.addEventListener("click", async () => {
    const product = document.getElementById("productSelect").value;
    const region = document.getElementById("regionSelect").value;

    if (!product || !region) {
      alert("⚠️ Please select both product and region!");
      return;
    }

    try {
      const res = await fetch(`/api/forecast?product=${encodeURIComponent(product)}&region=${encodeURIComponent(region)}`);
      const data = await res.json();

      if (!data.forecast || data.forecast.length === 0) {
        alert("❌ No forecast data available for this selection.");
        return;
      }

      // Обновляем KPI
      document.getElementById("priceVal").textContent = data.summary.predicted_price + " KGS";
      document.getElementById("changeVal").textContent = data.summary.change;
      document.getElementById("confVal").textContent = data.summary.confidence;

      // Подготовка данных для графика
      const prices = data.forecast.map(f => f.forecast_price);
      const labels = data.forecast.map((_, i) => "Month " + (i + 1));

      // Удаляем старый чарт, если есть
      const canvas = document.getElementById("forecastChart");
      const ctx = canvas.getContext("2d");
      if (window.forecastChart) window.forecastChart.destroy();

      // Новый чарт
      window.forecastChart = new Chart(ctx, {
        type: "line",
        data: {
          labels,
          datasets: [{
            label: "Predicted Price (KGS)",
            data: prices,
            borderColor: "#4CAF50",
            backgroundColor: "rgba(76, 175, 80, 0.2)",
            borderWidth: 3,
            pointRadius: 4,
            tension: 0.3,
            fill: true
          }]
        },
        options: {
          responsive: true,
          plugins: {
            title: {
              display: true,
              text: "📈 Forecasted Price Trend",
              color: "#2d4a22",
              font: { size: 18, weight: "bold" }
            },
            legend: {
              display: true,
              labels: { color: "#333" }
            }
          },
          scales: {
            x: {
              title: { display: true, text: "Forecast Period", color: "#333" },
              grid: { color: "rgba(0,0,0,0.05)" }
            },
            y: {
              title: { display: true, text: "Price (KGS)", color: "#333" },
              grid: { color: "rgba(0,0,0,0.05)" }
            }
          },
          animation: {
            duration: 1200,
            easing: "easeInOutQuart"
          }
        }
      });

    } catch (err) {
      console.error("Forecast error:", err);
      alert("⚠️ Error fetching forecast data. Check console for details.");
    }
  });
});
