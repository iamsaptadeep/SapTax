// static/script.js

document.addEventListener('DOMContentLoaded', () => {
  // Year & Regime toggles helper
  function setupToggle(selector, activeClass = 'active') {
    document.querySelectorAll(selector).forEach(el =>
      el.addEventListener('click', () => {
        document.querySelectorAll(selector).forEach(i => i.classList.remove(activeClass));
        el.classList.add(activeClass);
      })
    );
  }
  setupToggle('.year-option');
  setupToggle('.regime-btn');

  // Improved scrolling function
  function scrollToResultsIfMobile() {
    if (window.innerWidth <= 768) {
      setTimeout(() => {
        const resultsPanel =
          document.getElementById('result') ||
          document.querySelector('.right');
        if (!resultsPanel) return;

        const headerOffset = 70; 
        const rect = resultsPanel.getBoundingClientRect();
        const scrollTop = window.pageYOffset || document.documentElement.scrollTop;
        const targetY = rect.top + scrollTop - headerOffset;

        window.scrollTo({ top: targetY, behavior: 'smooth' });
      }, 100);
    }
  }

  // Calculate Tax button
  document.getElementById('calculateBtn').addEventListener('click', () => {
    calculateTax(false);
    scrollToResultsIfMobile();
  });

  // Forecast-Tax modal open
  document.getElementById('forecastBtn').addEventListener('click', () => {
    document.getElementById('forecastModal').style.display = 'flex';
  });

  // Forecast modal cancel
  document.getElementById('cancelForecastBtn').addEventListener('click', () => {
    document.getElementById('forecastModal').style.display = 'none';
  });

  // Start Forecast button
  document.getElementById('startForecastBtn').addEventListener('click', () => {
    document.getElementById('forecastModal').style.display = 'none';
    calculateTax(true);
    scrollToResultsIfMobile();
  });

  // Close modal when clicking outside content
  window.addEventListener('click', e => {
    if (e.target.id === 'forecastModal') {
      document.getElementById('forecastModal').style.display = 'none';
    }
  });
});

// Security helper for innerHTML
function safeSetInnerHTML(element, content) {
  const sanitized = content.replace(/</g, "&lt;").replace(/>/g, "&gt;");
  element.innerHTML = sanitized;
}


let compareChart = null;
let forecastChart = null;

function getValue(id) {
  const element = document.getElementById(id);
  return element ? parseFloat(element.value) || 0 : 0;
}

function validateInputs() {
  const age = getValue('age');
  const salary = getValue('salary');
  
  if (age < 18 || age > 100) {
    alert('Please enter a valid age between 18 and 100.');
    return false;
  }
  
  if (salary <= 0) {
    alert('Salary must be greater than 0.');
    return false;
  }
  
  return true;
}

function calculateTax(isForecast = false) {
  if (!validateInputs()) return;

  const financial_year = document.querySelector('.year-option.active').dataset.year;
  const regimeToggle = document.querySelector('.regime-btn.active').dataset.regime;
  const age = parseInt(getValue('age'));

  const income = {
    salary: getValue('salary'),
    house_property: getValue('house_property'),
    capital_gains: getValue('capital_gains'),
    business: getValue('business'),
    other_sources: getValue('other_sources'),
  };

  const exemptions = {
    hra: getValue('hra'),
    lta: getValue('lta'),
    other: getValue('other_exemptions'),
  };

  const deductions = {
    standard: document.getElementById('standard_deduction').checked,
    section_80C: getValue('section_80C'),
    section_80D: getValue('section_80D'),
    section_80E: getValue('section_80E'),
    section_24b: getValue('section_24b'),
    section_80eea: getValue('section_80eea'),
    section_80CCD_1B: getValue('section_80CCD_1B'),
    section_80CCD_2: getValue('section_80CCD_2'),
    section_80G: getValue('section_80G'),
    savings_interest: getValue('savings_interest'),
  };

  const payload = { financial_year, age, income, exemptions, deductions };

  fetch('/calculate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload)
  })
    .then(res => res.json())
    .then(data => {
      if (data.error) {
        document.getElementById('result').innerHTML = `<div class="error">${data.error}</div>`;
        return;
      }
      
      renderResults(data, regimeToggle);
      updateCompareChart(data, regimeToggle);

      if (isForecast) {
        const params = {
          financial_year,
          base_income: Object.values(income).reduce((a, b) => a + b, 0),
          cagr: getValue('forecast_income_cagr') || 9.4,
          deduction_cagr: getValue('forecast_deduction_cagr') || 5,
          inflation: getValue('forecast_inflation') || 4,
          years: getValue('forecast_years') || 5,
          age,
          deductions,
          exemptions
        };
        runForecast(params);
      }
      
      // Scroll to results section
      document.getElementById('result').scrollIntoView({ 
        behavior: 'smooth', 
        block: 'start' 
      });
    })
    .catch(err => {
      console.error(err);
      alert('An error occurred. Please try again.');
    });
}

function renderResults(data, regimeToggle) {
  const container = document.getElementById('result');
  container.innerHTML = '';
  
  // Recommendation banner
  const rec = data.recommended;
  const recTax = data[rec].final_tax;
  const otherRegime = rec === 'old' ? 'new' : 'old';
  const otherTax = data[otherRegime].final_tax;
  const savings = Math.abs(recTax - otherTax);
  
  container.innerHTML += `
    <div class="recommendation-banner">
      <strong>RECOMMENDATION:</strong> <span class="highlight">${rec.toUpperCase()} REGIME</span>
      <div>Save ₹${savings.toLocaleString('en-IN')} compared to ${otherRegime} regime</div>
    </div>
  `;
  
  // Regime breakdowns
  ['old','new'].forEach(reg => {
    if (regimeToggle !== 'both' && regimeToggle !== reg) return;
    
    const r = data[reg];
    const div = document.createElement('div');
    div.className = `result-card ${data.recommended === reg ? 'recommended' : ''}`;
    div.innerHTML = `
      <h3>${reg.toUpperCase()} REGIME</h3>
      <div class="tax-row small">
        <span>Gross Income</span>
        <span>₹${r.gross_income.toLocaleString('en-IN')}</span>
      </div>
      <div class="tax-row small">
        <span>Total Deductions</span>
        <span>₹${r.deductions_allowed.toLocaleString('en-IN')}</span>
      </div>
      <div class="tax-row small">
        <span>Taxable Income</span>
        <span>₹${r.taxable_income.toLocaleString('en-IN')}</span>
      </div>
      <div class="tax-row small">
        <span>Tax Before Rebate</span>
        <span>₹${(r.final_tax + r.surcharge - (r.final_tax * 0.04)).toLocaleString('en-IN')}</span>
      </div>
      <div class="tax-row small">
        <span>Rebate (87A)</span>
        <span>₹${r.rebate.toLocaleString('en-IN')}</span>
      </div>
      <div class="tax-row small">
        <span>Surcharge</span>
        <span>₹${r.surcharge.toLocaleString('en-IN')}</span>
      </div>
      <div class="tax-row small">
        <span>Health & Education Cess (4%)</span>
        <span>₹${(r.final_tax * 0.04).toLocaleString('en-IN')}</span>
      </div>
      <div class="tax-row total-tax">
        <span>Total Tax Payable</span>
        <span>₹${r.final_tax.toLocaleString('en-IN')}</span>
      </div>
    `;
    container.appendChild(div);
  });
}

function updateCompareChart(data, regimeToggle) {
  const ctx = document.getElementById('compareChart').getContext('2d');
  if (compareChart) compareChart.destroy();
  
  const labels = [];
  const vals = [];
  const cols = [];
  
  if (regimeToggle !== 'new') {
    labels.push('Old Regime');
    vals.push(data.old.final_tax);
    cols.push('#007AFF');
  }
  
  if (regimeToggle !== 'old') {
    labels.push('New Regime');
    vals.push(data.new.final_tax);
    cols.push('#34C759');
  }
  
  compareChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: labels,
      datasets: [{
        label: 'Tax Liability (₹)',
        data: vals,
        backgroundColor: cols,
        borderRadius: 8,
        borderWidth: 0
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
        tooltip: {
          callbacks: {
            label: ctx => `₹${ctx.raw.toLocaleString('en-IN')}`
          }
        }
      },
      scales: {
        y: {
          beginAtZero: true,
          grid: { display: false },
          ticks: { callback: value => '₹' + value.toLocaleString('en-IN') }
        },
        x: { grid: { display: false } }
      }
    }
  });
}

function runForecast(params) {
  fetch('/forecast', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(params)
  })
    .then(r => r.json())
    .then(data => showForecastChart(data, params))
    .catch(err => {
      console.error(err);
      alert('Forecast failed. Please try again.');
    });
}

function showForecastChart(data, params) {
  const years = data.map(d => 'Year ' + d.year);
  const oldTax = data.map(d => d.old.tax);
  const newTax = data.map(d => d.new.tax);
  
  // Calculate real income (inflation-adjusted)
  const realIncome = [];
  for (let i = 0; i < data.length; i++) {
    // Apply inflation adjustment to income
    realIncome.push(data[i].income / Math.pow(1 + params.inflation/100, i));
  }
  
  const ctx = document.getElementById('forecastChart').getContext('2d');
  if (forecastChart) forecastChart.destroy();
  
  forecastChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: years,
      datasets: [
        {
          label: 'Old Regime Tax',
          data: oldTax,
          borderColor: '#007AFF',
          backgroundColor: 'rgba(0, 122, 255, 0.1)',
          tension: 0.3,
          fill: true
        },
        {
          label: 'New Regime Tax',
          data: newTax,
          borderColor: '#34C759',
          backgroundColor: 'rgba(52, 199, 89, 0.1)',
          tension: 0.3,
          fill: true
        },
        {
          label: 'Inflation Adj Inc',
          data: realIncome,
          borderColor: '#6255f5',
          borderDash: [5, 5],
          backgroundColor: 'transparent',
          tension: 0.3,
          yAxisID: 'y1'
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: { mode: 'index' },
      scales: {
        y: {
          type: 'linear',
          display: true,
          position: 'left',
          title: { text: 'Tax Amount (₹)', display: true },
          grid: { display: true },
          ticks: { callback: value => '₹' + value.toLocaleString('en-IN') }
        },
        y1: {
          type: 'linear',
          display: true,
          position: 'right',
          title: { text: 'Income (₹)', display: true },
          grid: { drawOnChartArea: false },
          ticks: { callback: value => '₹' + value.toLocaleString('en-IN') }
        },
        x: { grid: { display: false } }
      },
      plugins: {
        tooltip: {
          callbacks: {
            label: ctx => {
              let label = ctx.dataset.label || '';
              if (label) label += ': ';
              label += '₹' + ctx.raw.toLocaleString('en-IN');
              return label;
            }
          }
        }
      }
    }
  });
  
  // Generate forecast summary
  generateForecastSummary(data, params);
  
  // Scroll to results section
  document.getElementById('result').scrollIntoView({ 
    behavior: 'smooth', 
    block: 'start' 
  });
}

function generateForecastSummary(data, params) {
  const summary = document.getElementById('forecastSummary');
  let totalOldTax = 0;
  let totalNewTax = 0;
  
  data.forEach(year => {
    totalOldTax += year.old.tax;
    totalNewTax += year.new.tax;
  });
  
  const savings = Math.abs(totalOldTax - totalNewTax);
  const betterRegime = totalOldTax < totalNewTax ? 'OLD' : 'NEW';
  const worseRegime = totalOldTax < totalNewTax ? 'NEW' : 'OLD';
  
  const realCAGR = (1 + params.cagr/100) / (1 + params.inflation/100) - 1;
  
  summary.innerHTML = `
    <div class="forecast-summary-card">
      <h3>FORECAST ANALYSIS</h3>
      
      <div class="summary-row">
        <span>Project Duration:</span>
        <span>${params.years} years</span>
      </div>
      
      <div class="summary-row">
        <span>Income Growth (CAGR):</span>
        <span>${params.cagr}%</span>
      </div>
      
      <div class="summary-row">
        <span>Deduction Growth:</span>
        <span>${params.deduction_cagr}%</span>
      </div>
      
      <div class="summary-row">
        <span>Inflation Rate:</span>
        <span>${params.inflation}%</span>
      </div>
      
      <div class="summary-row">
        <span>Real Income Growth:</span>
        <span>${(realCAGR * 100).toFixed(1)}%</span>
      </div>
      
      <div class="summary-row highlight">
        <span>RECOMMENDED REGIME:</span>
        <span>${betterRegime}</span>
      </div>
      
      <div class="summary-row">
        <span>Cumulative Tax Savings:</span>
        <span>₹${savings.toLocaleString('en-IN')}</span>
      </div>
      
      <div class="summary-advice">
        Choosing the <strong>${betterRegime} regime</strong> over ${worseRegime} will save you
        <strong>₹${savings.toLocaleString('en-IN')}</strong> over ${params.years} years
      </div>
    </div>
  `;
}



