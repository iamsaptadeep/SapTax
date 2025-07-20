from flask import Flask, request, jsonify, render_template, redirect

app = Flask(__name__, static_folder='static', template_folder='templates')

# Redirect www to non-www
@app.before_request
def redirect_www_to_non_www():
    if request.host.startswith("www."):
        new_url = request.url.replace("://www.", "://", 1)
        return redirect(new_url, code=301)

@app.route('/')
def home():
    return render_template('index.html')

@app.route('/calculate', methods=['POST'])
def calculate_tax():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid input'}), 400

    financial_year = data.get('financial_year', '2024-25')  # '2024-25' or '2025-26'
    income = data.get('income', {})
    ded = data.get('deductions', {})
    age = int(data.get('age', 0))
    exem = data.get('exemptions', {})  # e.g. HRA, LTA

    # 1) Compute gross income from all heads
    salary = income.get('salary', 0)
    gross_income = sum([
        salary,
        income.get('house_property', 0),
        income.get('capital_gains', 0),
        income.get('business', 0),
        income.get('other_sources', 0)
    ])

    results = {}
    for regime in ['old', 'new']:
        adjusted_gross = gross_income
        if regime == 'old':
            # Subtract exemptions (HRA, LTA, etc.) only in old regime
            total_exemptions = sum(exem.get(k, 0) for k in exem)
            adjusted_gross = max(gross_income - total_exemptions, 0)

        # Compute allowable deductions and taxable income
        ded_allowed = compute_deductions(regime, ded, adjusted_gross, age, financial_year)
        taxable_income = max(adjusted_gross - ded_allowed, 0)

        # Compute tax and apply rebate/surcharge/cess
        tax, breakdown = compute_tax_by_regime(regime, taxable_income, financial_year)
        rebate = compute_rebate(regime, taxable_income, tax, financial_year)
        tax_after_rebate = max(tax - rebate, 0)
        surcharge = compute_surcharge(tax_after_rebate, taxable_income)
        total_pre_cess = tax_after_rebate + surcharge
        final_tax = round(total_pre_cess * 1.04, 2)  # 4% Health & Education Cess

        results[regime] = {
            "regime": regime,
            "gross_income": adjusted_gross,
            "deductions_allowed": ded_allowed,
            "taxable_income": taxable_income,
            "tax_breakdown": breakdown,
            "rebate": rebate,
            "surcharge": surcharge,
            "final_tax": final_tax
        }

    # Recommend the regime with the lower tax
    results['recommended'] = min(results, key=lambda r: results[r]['final_tax'])
    return jsonify(results)

def compute_deductions(regime, d, gross_income, age=0, financial_year='2024-25'):
    total = 0

    if regime == 'old':
        # Old regime deductions
        if d.get('standard', True):
            total += 50_000  # Standard deduction (unchanged for old regime)
        total += min(d.get('section_80C', 0), 150_000)
        total += min(d.get('section_80CCD_1B', 0), 50_000)

        # Section 80D (Health Insurance) with updated cap for seniors
        if financial_year == '2024-25':
            cap_80d = 50_000 if age >= 60 else 25_000
        else:  # FY 2025-26 and beyond
            cap_80d = 75_000 if age >= 60 else 25_000
        total += min(d.get('section_80D', 0), cap_80d)

        total += d.get('section_80E', 0)
        total += min(d.get('section_24b', 0), 200_000)   # Home loan interest (max ₹2L)
        total += min(d.get('section_80eea', 0), 150_000)
        total += d.get('section_80G', 0)
        total += d.get('section_80CCD_2', 0)
        # Savings interest deduction (80TTA/80TTB) for old regime
        savings_interest = d.get('savings_interest', 0)
        cap_savings = 50_000 if age >= 60 else 10_000
        total += min(savings_interest, cap_savings)

    else:
        # New regime deductions
        if d.get('standard', True):
            total += 75_000  # Standard deduction (new regime increased to ₹75K):contentReference[oaicite:9]{index=9}
        total += d.get('section_80CCD_2', 0)  # Employer NPS only

    return total

def compute_tax_by_regime(regime, ti, financial_year='2024-25'):
    tax = 0
    breakdown = []

    if regime == 'old':
        # Old regime slabs (unchanged for FY24-25 & FY25-26):contentReference[oaicite:10]{index=10}.
        slabs = [
            (250_000, 0.00),
            (500_000, 0.05),
            (1_000_000, 0.20),
            (float('inf'), 0.30)
        ]
    else:
        # New regime slabs depend on financial year (per Union Budget changes)
        if financial_year == '2024-25':
            # FY 2024-25 new regime slabs:contentReference[oaicite:11]{index=11}
            slabs = [
                (300_000, 0.00),
                (700_000, 0.05),
                (1_000_000, 0.10),
                (1_200_000, 0.15),
                (1_500_000, 0.20),
                (float('inf'), 0.30)
            ]
        else:
            # FY 2025-26 new regime slabs (updated in Budget 2025):contentReference[oaicite:12]{index=12}
            slabs = [
                (400_000, 0.00),
                (800_000, 0.05),
                (1_200_000, 0.10),
                (1_600_000, 0.15),
                (2_000_000, 0.20),
                (2_400_000, 0.25),
                (float('inf'), 0.30)
            ]

    prev = 0
    for limit, rate in slabs:
        if ti > prev:
            income_in_slab = min(ti, limit) - prev
            slab_tax = income_in_slab * rate
            tax += slab_tax
            breakdown.append({
                "range": f"{int(prev)+1} - {'∞' if limit==float('inf') else int(limit)}",
                "rate": f"{int(rate*100)}%",
                "amount": round(slab_tax, 2)
            })
        prev = limit

    return tax, breakdown

def compute_rebate(regime, ti, tax, financial_year='2024-25'):
    # Rebate under Section 87A
    if regime == 'old':
        # Old regime: rebate up to ₹12,500 for income ≤ ₹5L:contentReference[oaicite:13]{index=13}.
        if ti <= 500_000:
            return min(tax, 12_500)
    else:
        if financial_year == '2024-25':
            # FY24-25 new regime: 100% rebate up to ₹25,000 for income ≤ ₹7L.
            if ti <= 700_000:
                return min(tax, 25_000)
        else:
            # FY25-26 new regime: full rebate for income ≤ ₹12L:contentReference[oaicite:14]{index=14}:contentReference[oaicite:15]{index=15}.
            if ti <= 1_200_000:
                return tax  # net tax becomes 0

    return 0

def compute_surcharge(tax_after_rebate, ti):
    if 5_000_000 < ti <= 10_000_000:
        return tax_after_rebate * 0.10
    if 10_000_000 < ti <= 20_000_000:
        return tax_after_rebate * 0.15
    if ti > 20_000_000:
        return tax_after_rebate * 0.25
    return 0

def check_slab_jump(regime, taxable_income, financial_year='2024-25'):
    # Warn if income is close to a slab threshold (user info)
    thresholds = {
        'old': [250_000, 500_000, 1_000_000],
        'new': [300_000, 700_000, 1_000_000, 1_200_000, 1_500_000, 1_600_000, 2_000_000, 2_400_000]
    }
    for threshold in thresholds.get(regime, []):
        if abs(taxable_income - threshold) < 10_000:
            return f"⚠️ Close to crossing slab: ₹{threshold:,}"
    return ""

@app.route('/forecast', methods=['POST'])
def forecast_tax():
    data = request.get_json()
    financial_year = data.get('financial_year', '2024-25')
    base_income = data.get('base_income', 0)
    cagr = data.get('cagr', 0.0)
    years = data.get('years', 5)
    age = int(data.get('age', 0))
    deductions = data.get('deductions', {})
    ded_cagr = data.get('deduction_cagr', 0.0)
    inflation = data.get('inflation', 0.0)

    forecast = []
    for year in range(1, years + 1):
        proj_inc = round(base_income * ((1 + cagr/100) ** year), 2)
        real_inc = (round(proj_inc / ((1 + inflation/100) ** year), 2)
                    if inflation else None)
        current_age = age + year

        # Projected deductions (applying CAGR if any)
        adj = {
            k: round(v * ((1 + ded_cagr/100) ** year), 2)
            if isinstance(v, (int, float)) else v
            for k, v in deductions.items()
        }

        entry = {
            'year': year,
            'age': current_age,
            'income': proj_inc,
            'real_income': real_inc
        }

        if current_age == 60:
            entry['age_alert'] = "🎂 Reaching age 60 in this year. Senior citizen benefits may apply."
        elif current_age == 80:
            entry['age_alert'] = "🎉 Reaching age 80 in this year. Super senior citizen slab applies."

        for regime in ['old', 'new']:
            da = compute_deductions(regime, adj, proj_inc, current_age, financial_year)
            ti = max(proj_inc - da, 0)
            t, _ = compute_tax_by_regime(regime, ti, financial_year)
            rb = compute_rebate(regime, ti, t, financial_year)
            net = max(t - rb, 0)
            sc = compute_surcharge(net, ti)
            final = round((net + sc) * 1.04, 2)

            entry[regime] = {
                'tax': final,
                'taxable_income': ti,
                'slab_alert': check_slab_jump(regime, ti, financial_year)
            }

        forecast.append(entry)

    return jsonify(forecast)

if __name__ == "__main__":
    app.run(debug=True)




