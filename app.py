from flask import Flask, request, jsonify, render_template, redirect

app = Flask(__name__, static_folder='static', template_folder='templates')

# Redirect www to non-www
@app.before_request
def redirect_www_to_non_www():
    if request.host.startswith("www."):
        new_url = request.url.replace("://www.", "://", 1)
        return redirect(new_url, code=301)

# Your main route
@app.route('/')
def home():
    return render_template('index.html')



@app.route('/calculate', methods=['POST'])
def calculate_tax():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid input'}), 400

    income = data.get('income', {})
    ded    = data.get('deductions', {})
    age    = int(data.get('age', 0))
    exem   = data.get('exemptions', {})  # salary exemptions like HRA, LTA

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
            total_exemptions = sum(exem.get(k, 0) for k in exem)
            adjusted_gross = max(gross_income - total_exemptions, 0)

        ded_allowed    = compute_deductions(regime, ded, adjusted_gross, age)
        taxable_income = max(adjusted_gross - ded_allowed, 0)

        tax, breakdown = compute_tax_by_regime(regime, taxable_income)
        rebate          = compute_rebate(regime, taxable_income, tax)
        tax_after_rebate = max(tax - rebate, 0)
        surcharge       = compute_surcharge(tax_after_rebate, taxable_income)
        total_pre_cess  = tax_after_rebate + surcharge
        final_tax       = round(total_pre_cess * 1.04, 2)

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

    results['recommended'] = min(results, key=lambda r: results[r]['final_tax'])
    return jsonify(results)

def compute_deductions(regime, d, gross_income, age=0):
    total = 0

    if regime == 'old':
        # Standard deduction
        if d.get('standard', True):
            total += 50_000

        # Section 80C & 80CCD(1B)
        total += min(d.get('section_80C', 0), 150_000)
        total += min(d.get('section_80CCD_1B', 0), 50_000)

        # Section 80D (Health Insurance)
        cap_80d = 50_000 if age >= 60 else 25_000
        total += min(d.get('section_80D', 0), cap_80d)

        # Section 80E (Education Loan Interest)
        total += d.get('section_80E', 0)

        # Section 24(b) (Home Loan Interest)
        hl_interest = min(d.get('section_24b', 0), 200_000)
        total += hl_interest

        # Section 80EEA (Affordable Housing Interest)
        # Allow up to 150k if claimed, without requiring section_24b full 200k
        extra_80eea = d.get('section_80eea', 0)
        total += min(extra_80eea, 150_000)

        # Section 80G (Donations) - default 100% no limit
        donated = d.get('section_80G', 0)
        if donated > 0:
            total += donated

        # Section 80CCD(2) (Employer NPS)
        total += d.get('section_80CCD_2', 0)

    else:
        # New Regime
        if d.get('standard', True):
            total += 75_000
        # Only employer NPS is allowed
        total += d.get('section_80CCD_2', 0)

    # Section 80TTA / 80TTB (Savings Interest)
    savings_interest = d.get('savings_interest', 0)
    cap_savings = 50_000 if age >= 60 else 10_000
    total += min(savings_interest, cap_savings)

    return total


def compute_tax_by_regime(regime, ti):
    tax = 0
    breakdown = []
    slabs = [
        (250_000, 0.00),
        (500_000, 0.05),
        (1_000_000, 0.20),
        (float('inf'), 0.30)
    ] if regime == 'old' else [
        (400_000,   0.00),
        (800_000,   0.05),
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
            slab_tax       = income_in_slab * rate
            tax           += slab_tax
            breakdown.append({
                "range": f"{int(prev)+1} - {'∞' if limit==float('inf') else int(limit)}",
                "rate": f"{int(rate*100)}%",
                "amount": round(slab_tax, 2)
            })
        prev = limit
    return tax, breakdown


def compute_rebate(regime, ti, tax):
    if regime == 'old' and ti <= 500_000:
        return min(tax, 12_500)
    if regime == 'new' and ti <= 1_200_000:
        return min(tax, 60_000)
    return 0


def compute_surcharge(tax_after_rebate, ti):
    if 5_000_000 < ti <= 10_000_000:
        return tax_after_rebate * 0.10
    if 10_000_000 < ti <= 20_000_000:
        return tax_after_rebate * 0.15
    if ti > 20_000_000:
        return tax_after_rebate * 0.25
    return 0


def check_slab_jump(regime, taxable_income):
    thresholds = {
        'old': [250_000, 500_000, 1_000_000],
        'new': [400_000, 800_000, 1_200_000, 1_600_000, 2_000_000, 2_400_000]
    }
    for threshold in thresholds.get(regime, []):
        if abs(taxable_income - threshold) < 10_000:
            return f"⚠️ Close to crossing slab: ₹{threshold:,}"
    return ""

@app.route('/forecast', methods=['POST'])
def forecast_tax():
    data        = request.get_json()
    base_income = data.get('base_income', 0)
    cagr        = data.get('cagr', 0.0)
    years       = data.get('years', 5)
    age         = int(data.get('age', 0))
    deductions  = data.get('deductions', {})
    ded_cagr    = data.get('deduction_cagr', 0.0)
    inflation   = data.get('inflation', 0.0)

    forecast = []
    for year in range(1, years + 1):
        proj_inc = round(base_income * ((1 + cagr/100) ** year), 2)
        real_inc = (round(proj_inc / ((1 + inflation/100) ** year), 2)
                    if inflation else None)

        current_age = age + year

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

        if age + year == 60:
            entry['age_alert'] = "🎂 Reaching age 60 in this year. Senior citizen tax benefits may apply."
        elif age + year == 80:
            entry['age_alert'] = "🎉 Reaching age 80 in this year. Super senior citizen slab applies."

        for regime in ['old', 'new']:
            da = compute_deductions(regime, adj, proj_inc, current_age)
            ti = max(proj_inc - da, 0)
            t, _ = compute_tax_by_regime(regime, ti)
            rb    = compute_rebate(regime, ti, t)
            net   = max(t - rb, 0)
            sc    = compute_surcharge(net, ti)
            final = round((net + sc) * 1.04, 2)

            entry[regime] = {
                'tax': final,
                'taxable_income': ti,
                'slab_alert': check_slab_jump(regime, ti)
            }

        forecast.append(entry)

    return jsonify(forecast)


if __name__ == "__main__":
    app.run(debug=True)


