// static/script.js
document.addEventListener('DOMContentLoaded', () => {
  // i18n setup for future localization
  const i18n = {
    en: {
      recommendation: "RECOMMENDATION:",
      saveText: "Save ₹{{amount}} compared to {{regime}} regime",
      netPayable: "Net Tax Payable",
      refundDue: "Refund Due",
      errorAge: "Please enter a valid age between 18 and 100.",
      errorIncome: "Total annual income must be greater than 0.",
      errorNegative: "{{field}} cannot be negative.",
      forecastDuration: "Project Duration:",
      deductionGrowth: "Deduction Growth:",
      inflationRate: "Inflation Rate:",
      realIncome: "Real Income Growth:",
      recommendedRegime: "RECOMMENDED REGIME:",
      forecastAdvice: "Choosing the <strong>{{better}}</strong> regime over {{worse}} will save you <strong>₹{{savings}}</strong> over {{years}} years"
    }
  };

  function formatINR(amount) {
    return '₹' + amount.toLocaleString('en-IN');
  }

  function translate(key, params = {}) {
    let text = i18n.en[key];
    for (const [k, v] of Object.entries(params)) {
      text = text.replace(`{{${k}}}`, v);
    }
    return text;
  }

  function setupToggle(selector, activeClass = 'active') {
    document.querySelectorAll(selector).forEach(el => {
      el.setAttribute('role', 'button');
      el.setAttribute('aria-pressed', 'false');
      const handler = () => {
        document.querySelectorAll(selector).forEach(i => {
          i.classList.remove(activeClass);
          i.setAttribute('aria-pressed', 'false');
        });
        el.classList.add(activeClass);
        el.setAttribute('aria-pressed', 'true');
      };
      el.addEventListener('click', handler);
      el.addEventListener('keydown', e => {
        if (e.key === 'Enter' || e.key === ' ') handler();
      });
    });
  }

  setupToggle('.year-option');
  setupToggle('.regime-btn');

  function scrollToResultsIfMobile() {
    if (window.innerWidth <= 768) {
      setTimeout(() => {
        const resultsPanel = document.getElementById('result') || document.querySelector('.right');
        if (!resultsPanel) return;
        const header = document.querySelector('header');
        const offset = header ? header.offsetHeight + 10 : 70;
        const rect = resultsPanel.getBoundingClientRect();
        const scrollTop = window.pageYOffset || document.documentElement.scrollTop;
        window.scrollTo({ top: rect.top + scrollTop - offset, behavior: 'smooth' });
      }, 100);
    }
  }

  document.getElementById('calculateBtn').addEventListener('click', () => {
    calculateTax(false);
    scrollToResultsIfMobile();
  });

  document.getElementById('forecastBtn').addEventListener('click', () => {
    const modal = document.getElementById('forecastModal');
    modal.style.display = 'flex';
    modal.setAttribute('aria-hidden', 'false');
    const income = {
      salary: getValue('salary'),
      house_property: getValue('house_property'),
      capital_gains: getValue('capital_gains'),
      business: getValue('business'),
      other_sources: getValue('other_sources'),
    };
    const baseIncome = Object.values(income).reduce((a, b) => a + b, 0);
    document.getElementById('expected_income').value = baseIncome;
    document.getElementById('expected_income').focus();
  });

  // Add event listener for Start Forecast button
  document.getElementById('startForecastBtn').addEventListener('click', () => {
    closeForecastModal();
    calculateTax(true);
  });

  document.getElementById('cancelForecastBtn').addEventListener('click', closeForecastModal);
  
  function closeForecastModal() {
    const modal = document.getElementById('forecastModal');
    modal.style.display = 'none';
    modal.setAttribute('aria-hidden', 'true');
  }
  
  window.addEventListener('click', e => { 
    if (e.target.id === 'forecastModal') closeForecastModal(); 
  });
  
  window.addEventListener('keydown', e => {
    if (e.key === 'Escape' && document.getElementById('forecastModal').style.display === 'flex') {
      closeForecastModal();
    }
  });

  function getValue(id) {
    const el = document.getElementById(id);
    return el ? parseFloat(el.value) || 0 : 0;
  }

  function validateInputs() {
    const age = getValue('age');
    const income = [
      getValue('salary'),
      getValue('house_property'),
      getValue('capital_gains'),
      getValue('business'),
      getValue('other_sources')
    ].reduce((a, b) => a + b, 0);
    
    if (age < 18 || age > 100) { 
      alert(translate('errorAge')); 
      return false; 
    }
    
    if (income <= 0) { 
      alert(translate('errorIncome')); 
      return false; 
    }
    
    const checks = [
      { id:'tds_paid', name:'TDS Paid' },
      { id:'advance_tax_paid', name:'Advance Tax Paid' },
      { id:'section_80C', name:'Section 80C' },
      { id:'section_80D', name:'Section 80D' }
    ];
    
    for (const c of checks) {
      if (getValue(c.id) < 0) {
        alert(translate('errorNegative', { field: c.name }));
        return false;
      }
    }
    return true;
  }

  let compareChart = null, forecastChart = null;

  function calculateTax(isForecast = false) {
    if (!validateInputs()) return;
    
    const btn = document.getElementById('calculateBtn');
    const orig = btn.textContent;
    btn.disabled = true; 
    btn.textContent = 'Calculating...';

    const financial_year = document.querySelector('.year-option.active').dataset.year;
    const regimeToggle  = document.querySelector('.regime-btn.active').dataset.regime;
    const age           = parseInt(getValue('age'), 10);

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

    const tdsPaid     = getValue('tds_paid');
    const advancePaid = getValue('advance_tax_paid');

    const payload = {
      financial_year,
      age,
      income,
      exemptions,
      deductions,
      tds_paid: tdsPaid,
      advance_tax_paid: advancePaid
    };

    fetch('/calculate', {
      method: 'POST',
      headers: { 'Content-Type':'application/json' },
      body: JSON.stringify(payload)
    })
    .then(r => { 
      if (!r.ok) throw new Error(r.status); 
      return r.json(); 
    })
    .then(data => {
      if (data.error) {
        showError(data.error);
        return;
      }
      renderResults(data, regimeToggle);
      updateCompareChart(data, regimeToggle);
      if (isForecast) {
        const baseIncome = Object.values(income).reduce((a, b) => a + b, 0);
        
        // Handle expected income
        let expectedIncome = getValue('expected_income');
        if (expectedIncome <= 0) expectedIncome = baseIncome;
        
        // Handle forecast years
        let years = getValue('forecast_years');
        if (years <= 0) years = 5;
        
        const params = {
          financial_year,
          base_income:     baseIncome,
          expected_income: expectedIncome,
          years,
          deduction_cagr:  getValue('forecast_deduction_cagr') || 0,
          inflation:       getValue('forecast_inflation') || 0,
          age,
          deductions,
          exemptions,
          tds_paid:        tdsPaid,
          advance_tax_paid: advancePaid
        };
        runForecast(params);
      }
    })
    .catch(err => {
      console.error(err);
      showError('An error occurred. Please try again.');
    })
    .finally(() => {
      btn.disabled = false;
      btn.textContent = orig;
    });
  }

  function showError(message) {
    const c = document.getElementById('result');
    if (window.DOMPurify) {
      c.innerHTML = DOMPurify.sanitize(`<div class="error">${message}</div>`);
    } else {
      c.textContent = message;
    }
  }

  function renderResults(data, regimeToggle) {
    const c = document.getElementById('result');
    c.innerHTML = '';
    
    if (data.recommended) {
      const rec = data.recommended;
      const recTax = data[rec].final_tax;
      const other = rec === 'old' ? 'new' : 'old';
      const savings = Math.abs(recTax - data[other].final_tax);
      
      c.innerHTML += `
        <div class="recommendation-banner">
          <strong>${translate('recommendation')}</strong>
          <span class="highlight">${rec.toUpperCase()} REGIME</span>
          <div>${translate('saveText',{
            amount: savings.toLocaleString('en-IN'),
            regime: other
          })}</div>
        </div>`;
    }
    
    ['old','new'].forEach(r => {
      if (regimeToggle !== 'both' && regimeToggle !== r) return;
      c.appendChild(renderRegimeCard(r, data[r], data.recommended === r));
    });
  }

  function renderRegimeCard(reg, d, rec) {
    const div = document.createElement('div');
    div.className = `result-card${rec ? ' recommended' : ''}`;
    const label = d.net_payable >= 0 ? translate('netPayable') : translate('refundDue');
    const cls = d.net_payable >= 0 ? 'net-payable' : 'refund-due';
    
    div.innerHTML = `
      <h3>${reg.toUpperCase()} REGIME</h3>
      <div class="compact-breakdown">
        <div class="breakdown-column">
          <div class="breakdown-row"><span>Gross Income</span><span>${formatINR(d.gross_income)}</span></div>
          <div class="breakdown-row"><span>Total Deductions</span><span>${formatINR(d.deductions_allowed)}</span></div>
          <div class="breakdown-row"><span>Taxable Income</span><span>${formatINR(d.taxable_income)}</span></div>
        </div>
        <div class="breakdown-column">
          <div class="breakdown-row"><span>Tax Liability</span><span>${formatINR(d.final_tax)}</span></div>
          <div class="breakdown-row"><span>Rebate (87A)</span><span>${formatINR(d.rebate)}</span></div>
          <div class="breakdown-row"><span>Tax Payments</span><span>${formatINR(d.tds_paid + d.advance_tax_paid)}</span></div>
        </div>
      </div>
      <div class="net-payable-row ${cls}">
        <span>${label}</span>
        <span>${formatINR(Math.abs(d.net_payable))}</span>
      </div>`;
      
    return div;
  }

  function updateCompareChart(data, regimeToggle) {
    const ctx = document.getElementById('compareChart').getContext('2d');
    if (compareChart) compareChart.destroy();
    
    const labels = [], vals = [], cols = [];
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
        labels,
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
              label: ctx => formatINR(ctx.raw)
            }
          }
        },
        scales: {
          y: {
            beginAtZero: true,
            grid: { display: false },
            ticks: { callback: v => formatINR(v) }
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
      .then(r => { 
        if (!r.ok) throw new Error(r.status); 
        return r.json(); 
      })
      .then(data => showForecastChart(data, params))
      .catch(_ => showError('Forecast failed. Please try again.'));
  }

  function showForecastChart(data, params) {
    const years = data.map(d => 'Year ' + d.year);
    const oldTax = data.map(d => d.old.tax);
    const newTax = data.map(d => d.new.tax);
    const realInc = data.map((d, i) => d.income / Math.pow(1 + params.inflation/100, i));
    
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
            backgroundColor: 'rgba(0,122,255,0.1)',
            tension: 0.3,
            fill: true
          },
          {
            label: 'New Regime Tax',
            data: newTax,
            borderColor: '#34C759',
            backgroundColor: 'rgba(52,199,89,0.1)',
            tension: 0.3,
            fill: true
          },
          {
            label: 'Real Income',
            data: realInc,
            borderColor: '#6622AA',
            borderDash: [5,5],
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
            ticks: { callback: formatINR }
          },
          y1: {
            type: 'linear',
            display: true,
            position: 'right',
            title: { text: 'Income (₹)', display: true },
            grid: { drawOnChartArea: false },
            ticks: { callback: formatINR }
          },
          x: { grid: { display: false } }
        },
        plugins: {
          tooltip: {
            callbacks: {
              label: ctx => `${ctx.dataset.label}: ${formatINR(ctx.raw)}`
            }
          }
        }
      }
    });
    
    generateForecastSummary(data, params);
  }

  function generateForecastSummary(data, params) {
    const summary = document.getElementById('forecastSummary');
    let sumOld = 0, sumNew = 0;
    
    data.forEach(y => {
      sumOld += y.old.tax;
      sumNew += y.new.tax;
    });
    
    const savings = Math.abs(sumOld - sumNew);
    const better = sumOld < sumNew ? 'OLD' : 'NEW';
    const worse  = sumOld < sumNew ? 'NEW' : 'OLD';
    
    const nominal = params.base_income > 0 && params.years > 0
      ? Math.pow(params.expected_income / params.base_income, 1 / params.years) - 1
      : 0;
      
    const realG = (1 + nominal) / (1 + params.inflation/100) - 1;
    
    summary.innerHTML = `
      <div class="forecast-summary-card">
        <h3>FORECAST ANALYSIS</h3>
        <div class="summary-row"><span>${translate('forecastDuration')}</span><span>${params.years} years</span></div>
        <div class="summary-row"><span>Starting Income:</span><span>${formatINR(params.base_income)}</span></div>
        <div class="summary-row"><span>Target Income:</span><span>${formatINR(params.expected_income)}</span></div>
        <div class="summary-row"><span>${translate('deductionGrowth')}</span><span>${params.deduction_cagr}%</span></div>
        <div class="summary-row"><span>${translate('inflationRate')}</span><span>${params.inflation}%</span></div>
        <div class="summary-row"><span>${translate('realIncome')}</span><span>${(realG*100).toFixed(1)}%</span></div>
        <div class="summary-row highlight"><span>${translate('recommendedRegime')}</span><span>${better}</span></div>
        <div class="summary-advice">${translate('forecastAdvice',{
          better, 
          worse,
          savings: savings.toLocaleString('en-IN'),
          years: params.years
        })}</div>
      </div>`;
  }
});



