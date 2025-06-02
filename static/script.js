document.addEventListener('DOMContentLoaded', () => {

  function scrollToRightIfMobile() {
    if (window.innerWidth <= 768) {
      document.querySelector('.right').scrollIntoView({ behavior: 'smooth' });
    }
  }

  document.getElementById('calculateBtn').addEventListener('click', () => {
    calculateTax();

    // Scroll only on mobile
    scrollToRightIfMobile();

    // Google Analytics event
    gtag('event', 'calculate_click', {
      'event_category': 'Tax Calculator',
      'event_label': 'Calculate Button'
    });
  });

  document.getElementById('forecastBtn').addEventListener('click', () => {
    document.getElementById('forecastModal').style.display = 'flex';

    // Scroll only on mobile
    scrollToRightIfMobile();
  });

  document.getElementById('startForecastBtn').addEventListener('click', startForecast);
  document.getElementById('cancelForecastBtn').addEventListener('click', closeModal);

});

let compareChart = null;
let forecastChart = null;

function closeModal() {
  document.getElementById('forecastModal').style.display = 'none';
}


function getValue(id) {
  return parseFloat(document.getElementById(id).value) || 0;
}
function validateInputs() {
  const age = parseInt(document.getElementById('age').value);
  const salary = getValue('salary');

  if (isNaN(age) || age <= 0 || age > 120) {
    alert("Please enter a valid age.");
    return false;
  }

  if (salary <= 0) {
    alert("Salary income must be greater than 0.");
    return false;
  }

  return true;
}

function calculateTax() {
  if (!validateInputs()) return;
  const age = parseInt(document.getElementById('age').value) || 0;

  const income = {
    salary: getValue('salary'),
    house_property: getValue('house_property'),
    capital_gains: getValue('capital_gains'),
    business: getValue('business'),
    other_sources: getValue('other_sources')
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
    donation_type: document.getElementById('donation_type').value,
    savings_interest: getValue('savings_interest')
  };


  const exemptions = {
    hra: getValue('hra'),
    lta: getValue('lta'),
    other: getValue('other_exemptions')
  };

  // Cap limits client-side
  // 80C: ₹1.5 L
  deductions.section_80C = Math.min(deductions.section_80C, 150000);

  // 80CCD(1B): ₹50 000
  deductions.section_80CCD_1B = Math.min(deductions.section_80CCD_1B, 50000);

  // 80D (Health Insurance): ₹25 000 (< 60 yrs) or ₹50 000 (≥ 60 yrs)
  const max80D = age >= 60 ? 50000 : 25000;
  deductions.section_80D = Math.min(deductions.section_80D, max80D);

  // 24(b) (Home Loan Interest): ₹2 L
  deductions.section_24b = Math.min(deductions.section_24b, 200000);

  // 80EEA (Affordable Housing Interest): ₹1.5 L
  deductions.section_80eea = Math.min(deductions.section_80eea, 150000);

  // Savings Interest (80TTA/80TTB): ₹10 000 (< 60 yrs) or ₹50 000 (≥ 60 yrs)
  const maxSavings = age >= 60 ? 50000 : 10000;
  deductions.savings_interest = Math.min(deductions.savings_interest, maxSavings);

  // (Optional) You could also pre-cap 80G donation if you like,
  // e.g. deductions.section_80G = Math.min(deductions.section_80G, gross_income * 0.10);


  document.getElementById('calculateBtn').disabled = true;

  fetch('/calculate', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ income, deductions, exemptions, age })
  })
    .then(res => res.json())
    .then(data => {
      document.getElementById('calculateBtn').disabled = false;

      if (data.error) {
        document.getElementById('result').innerHTML = `<p style="color:red;">${data.error}</p>`;
        return;
      }

      const resultContainer = document.getElementById('result');
      resultContainer.innerHTML = '';

      ['old', 'new'].forEach(reg => {
        const section = document.createElement('div');
        section.className = 'regime-block';
        const r = data[reg];
        section.innerHTML = `
          <h3>${reg.toUpperCase()} Regime ${data.recommended === reg ? '<span style="color:green">(Recommended)</span>' : ''}</h3>
          <p><strong>Final Tax Payable:</strong> ₹${r.final_tax.toLocaleString('en-IN')}</p>
          <p><strong>Taxable Income:</strong> ₹${r.taxable_income.toLocaleString('en-IN')}</p>
          <p><strong>Gross Income:</strong> ₹${r.gross_income.toLocaleString('en-IN')}</p>
          <p><strong>Total Deductions:</strong> ₹${r.deductions_allowed.toLocaleString('en-IN')}</p>
          <p><strong>Rebate:</strong> ₹${r.rebate.toLocaleString('en-IN')}</p>
          <p><strong>Surcharge:</strong> ₹${r.surcharge.toLocaleString('en-IN')}</p>
          <h4>Tax Slab Breakdown</h4>
          <table>
            <thead><tr><th>Slab Range (₹)</th><th>Rate</th><th>Tax</th></tr></thead>
            <tbody>
              ${r.tax_breakdown.map(row => `
                <tr>
                  <td>${row.range}</td>
                  <td>${row.rate}</td>
                  <td>₹${row.amount.toLocaleString('en-IN')}</td>
                </tr>
              `).join('')}
            </tbody>
          </table>
        `;
        resultContainer.appendChild(section);
      });

      updateCompareChart(
        data.new.gross_income,
        data.new.taxable_income,
        data.new.final_tax,
        data.old.final_tax
      );

      document.getElementById('result').scrollIntoView({ behavior: 'smooth' });
    })
    .catch(err => {
      console.error(err);
      alert("An error occurred. Please try again.");
      document.getElementById('calculateBtn').disabled = false;
    });
}

function updateCompareChart(gross, taxable, newTax, oldTax) {
  const ctx = document.getElementById('compareChart').getContext('2d');
  if (compareChart) compareChart.destroy();

  compareChart = new Chart(ctx, {
    type: 'bar',
    data: {
      labels: ['Gross Income', 'Taxable Income', 'Tax (New Regime)', 'Tax (Old Regime)'],
      datasets: [{
        label: 'Amount (₹)',
        data: [gross, taxable, newTax, oldTax],
        backgroundColor: ['#4CAF50', '#FFC107', '#2196F3', '#9C27B0'],
        borderColor: ['#388E3C', '#FFA000', '#1976D2', '#7B1FA2'],
        borderWidth: 1
      }]
    },
    options: {
      responsive: true,
      plugins: {
        tooltip: { mode: 'index', intersect: false },
        legend: { labels: { font: { size: 13 } } }
      },
      scales: {
        x: {
          title: { display: true, text: 'Income Type' },
          grid: { color: '#e0e0e0' }
        },
        y: {
          beginAtZero: true,
          title: { display: true, text: 'Tax Amount (₹)' },
          grid: { color: '#f0f0f0' },
          ticks: {
            callback: value => '₹' + value.toLocaleString('en-IN')
          }
        }
      }
    }
  });
}

function runForecast(cagr, years) {
  const base_income = getValue('salary') +
                      getValue('house_property') +
                      getValue('capital_gains') +
                      getValue('business') +
                      getValue('other_sources');

  const age = parseInt(document.getElementById('age').value) || 0;
  const deduction_cagr = parseFloat(document.getElementById('deduction_cagr').value) || 0;
  const inflation = parseFloat(document.getElementById('inflation_rate').value) || 0;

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
    donation_type: document.getElementById('donation_type').value,
    savings_interest: getValue('savings_interest')
  };

  const exemptions = {
    hra: getValue('hra'),
    lta: getValue('lta'),
    other: getValue('other_exemptions')
  };

  fetch('/forecast', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      base_income,
      cagr,
      years,
      age,
      deductions,
      exemptions,
      deduction_cagr,
      inflation
    })
  })
  .then(async res => {
    let data;
    try {
      data = await res.json();
    } catch (e) {
      throw new Error("Invalid JSON response from server.");
    }

    if (!res.ok || data.error) {
     
      throw new Error(data.error || "Server responded with an error.");
    }

    showForecastChart(data, cagr, inflation);
  })
  .catch(err => {
    console.error("Forecasting error:", err.message);
    alert("Forecasting failed: " + err.message);
  });


}

function showForecastChart(data, cagr, inflation) {
  const labels       = data.map(d => `Year ${d.year}`);
  const oldTaxes     = data.map(d => d.old.tax);
  const newTaxes     = data.map(d => d.new.tax);
  const realIncomes  = data.map(d => d.real_income || null);
  const alerts       = data.map(d => d.old.slab_alert || d.new.slab_alert || '');
  const ageAlerts    = data.map(d => d.age_alert || '');

  const savings = data.map(d => ({
    year: d.year,
    amount: Math.abs(d.old.tax - d.new.tax),
    better: d.old.tax < d.new.tax ? 'Old' : 'New'
  }));

  const ctx = document.getElementById('forecastChart').getContext('2d');
  if (forecastChart) forecastChart.destroy();

  forecastChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels,
      datasets: [
        {
          label: 'Old Regime Tax',
          data: oldTaxes,
          borderColor: '#ff5722',
          backgroundColor: 'rgba(255, 87, 34, 0.1)',
          tension: 0.3,
          fill: false
        },
        {
          label: 'New Regime Tax',
          data: newTaxes,
          borderColor: '#4caf50',
          backgroundColor: 'rgba(76, 175, 80, 0.1)',
          tension: 0.3,
          fill: false
        },
        ...(realIncomes.some(v => v !== null) ? [{
          label: "Real Income (Today’s ₹)",
          data: realIncomes,
          borderColor: '#3f51b5',
          backgroundColor: 'rgba(63, 81, 181, 0.05)',
          tension: 0.3,
          fill: false
        }] : [])
      ]
    },
    options: {
      responsive: true,
      plugins: {
        tooltip: {
          callbacks: {
            afterBody: function(context) {
              const idx = context[0].dataIndex;
              const messages = [];
              if (alerts[idx])    messages.push(alerts[idx]);
              if (ageAlerts[idx]) messages.push(ageAlerts[idx]);
              return messages;
            }
          }
        }
      },
      scales: {
        x: {
          title: { display: true, text: 'Year' },
          grid: { color: '#e0e0e0' }
        },
        y: {
          beginAtZero: true,
          title: { display: true, text: 'Tax Amount (₹)' },
          grid: { color: '#f0f0f0' },
          ticks: {
            callback: value => '₹' + value.toLocaleString('en-IN')
          }
        }
      }
    }
  });

  // Final year summary
  const finalOld = oldTaxes[oldTaxes.length - 1];
  const finalNew = newTaxes[newTaxes.length - 1];
  let betterRegime = "New";
  let savedAgainst = "Old";
  let savingAmount = finalOld - finalNew;

  if (finalOld < finalNew) {
    betterRegime = "Old";
    savedAgainst = "New";
    savingAmount = finalNew - finalOld;
  }

  // Cumulative summary
  const totalSavings = savings.reduce((sum, s) => sum + s.amount, 0);
  const oldWins = savings.filter(s => s.better === 'Old').length;
  const newWins = savings.filter(s => s.better === 'New').length;

  document.getElementById('forecastSummary').innerHTML = `
    <div class="summary-box">
      <h4>Forecast Analysis</h4>
      <p><strong>CAGR Applied:</strong> ${cagr}% annual income growth</p>
      <p><strong>Inflation Rate:</strong> ${inflation}%</p>
      <p><strong>Real CAGR:</strong> ${(100 * ((1 + cagr / 100) / (1 + inflation / 100) - 1)).toFixed(2)}%</p>
      <p><strong>Tax Slab Movement:</strong> Watch for alerts when nearing new slabs or age thresholds.</p>
      <ul>
        ${savings.map(s => `<li>Year ${s.year}: Save ₹${s.amount.toLocaleString('en-IN')} using <strong>${s.better}</strong> regime</li>`).join('')}
      </ul>
      <p><strong>Total Cumulative Savings over ${savings.length} years:</strong> ₹${totalSavings.toLocaleString('en-IN')}</p>
      <p style="font-size: 1.05em;">
        Final Year Advice: Save <strong>₹${savingAmount.toLocaleString('en-IN')}</strong> by choosing <strong>${betterRegime}</strong> over <strong>${savedAgainst}</strong>.
      </p></div>`;
   

}

function startForecast() {
  const cagr = parseFloat(document.getElementById('forecastCAGR').value);
  const years = parseInt(document.getElementById('forecastYears').value);

  if (isNaN(cagr) || cagr < 0 || cagr > 30) {
    alert("Please enter a valid CAGR between 0% and 30%");
    return;
  }
  if (isNaN(years) || years < 1 || years > 15) {
    alert("Forecast duration must be between 1 and 15 years.");
    return;
  }

  closeModal();
  runForecast(cagr, years);
}

// Close modal when clicking outside the modal content
window.addEventListener('click', function(e) {
  const modal = document.getElementById('forecastModal');
  const content = document.querySelector('.modal-content');
  if (e.target === modal) {
    modal.style.display = 'none';
  }
});


