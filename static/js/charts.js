/**
 * SportIQ-OS Chart.js Visualization Controllers
 * Manages Demand Forecasting, Power Comparison, and Lorenz Equity Curves.
 */

let demandChartInstance = null;
let energyChartInstance = null;
let lorenzChartInstance = null;

function initCharts() {
  // 1. Demand Forecast Mini Chart
  const ctxDemand = document.getElementById('demandForecastMiniChart');
  if (ctxDemand) {
    const hours = ['06:00', '08:00', '10:00', '12:00', '14:00', '16:00', '18:00', '20:00', '22:00'];
    const demandValues = [45, 82, 30, 22, 18, 38, 92, 85, 40];

    demandChartInstance = new Chart(ctxDemand, {
      type: 'line',
      data: {
        labels: hours,
        datasets: [{
          label: 'Demand Load %',
          data: demandValues,
          borderColor: '#10b981',
          backgroundColor: 'rgba(16, 185, 129, 0.12)',
          borderWidth: 2,
          fill: true,
          tension: 0.4,
          pointRadius: 3,
          pointBackgroundColor: '#10b981'
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: { legend: { display: false } },
        scales: {
          x: { grid: { color: 'rgba(255, 255, 255, 0.05)' }, ticks: { color: '#64748b', font: { size: 10 } } },
          y: { min: 0, max: 100, grid: { color: 'rgba(255, 255, 255, 0.05)' }, ticks: { color: '#64748b', font: { size: 10 } } }
        }
      }
    });
  }

  // 2. Power Comparison Chart (Baseline vs JouleSaver)
  const ctxEnergy = document.getElementById('energyComparisonChart');
  if (ctxEnergy) {
    const timeline = ['16:00', '17:00', '18:00', '19:00', '20:00', '21:00', '22:00'];
    const baselinePower = [14.2, 14.8, 15.5, 15.8, 15.2, 14.5, 13.8];
    const joulesaverPower = [8.4, 9.1, 10.2, 10.6, 9.8, 8.9, 7.5];

    energyChartInstance = new Chart(ctxEnergy, {
      type: 'line',
      data: {
        labels: timeline,
        datasets: [
          {
            label: 'Unoptimized Baseline (Dumb Relays)',
            data: baselinePower,
            borderColor: '#ef4444',
            backgroundColor: 'rgba(239, 68, 68, 0.05)',
            borderWidth: 2,
            borderDash: [5, 5],
            fill: false,
            tension: 0.3
          },
          {
            label: 'JouleSaver AI (Adaptive Dimmers & Relays)',
            data: joulesaverPower,
            borderColor: '#10b981',
            backgroundColor: 'rgba(16, 185, 129, 0.15)',
            borderWidth: 3,
            fill: true,
            tension: 0.3,
            pointBackgroundColor: '#10b981'
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            labels: { color: '#94a3b8', font: { family: 'Inter', size: 11 } }
          }
        },
        scales: {
          x: { grid: { color: 'rgba(255, 255, 255, 0.05)' }, ticks: { color: '#94a3b8' } },
          y: {
            title: { display: true, text: 'Power (kW)', color: '#64748b' },
            min: 0,
            max: 20,
            grid: { color: 'rgba(255, 255, 255, 0.05)' },
            ticks: { color: '#94a3b8' }
          }
        }
      }
    });
  }

  // 3. Lorenz Gini Equity Curve
  const ctxLorenz = document.getElementById('lorenzCurveChart');
  if (ctxLorenz) {
    lorenzChartInstance = new Chart(ctxLorenz, {
      type: 'line',
      data: {
        labels: ['0%', '20%', '40%', '60%', '80%', '100%'],
        datasets: [
          {
            label: 'Perfect Equality Line (Gini = 0.0)',
            data: [0, 20, 40, 60, 80, 100],
            borderColor: '#64748b',
            borderWidth: 1,
            borderDash: [4, 4],
            fill: false,
            pointRadius: 0
          },
          {
            label: 'SportIQ-OS Allocation Curve (Gini = 0.11)',
            data: [0, 18, 38, 59, 79, 100],
            borderColor: '#8b5cf6',
            backgroundColor: 'rgba(139, 92, 246, 0.12)',
            borderWidth: 3,
            fill: true,
            tension: 0.2,
            pointBackgroundColor: '#8b5cf6'
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: {
            labels: { color: '#94a3b8', font: { family: 'Inter', size: 11 } }
          }
        },
        scales: {
          x: { title: { display: true, text: 'Cumulative Population %', color: '#64748b' }, grid: { color: 'rgba(255, 255, 255, 0.05)' }, ticks: { color: '#94a3b8' } },
          y: { title: { display: true, text: 'Cumulative Slots Allocated %', color: '#64748b' }, min: 0, max: 100, grid: { color: 'rgba(255, 255, 255, 0.05)' }, ticks: { color: '#94a3b8' } }
        }
      }
    });
  }
}

function updateEnergyChart(currentKw, baselineKw) {
  if (!energyChartInstance) return;
  const labels = energyChartInstance.data.labels;
  const optData = energyChartInstance.data.datasets[1].data;
  optData[optData.length - 1] = currentKw;
  energyChartInstance.data.datasets[0].data[optData.length - 1] = baselineKw;
  energyChartInstance.update();
}
