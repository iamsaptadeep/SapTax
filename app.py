from flask import Flask, request, jsonify, render_template, redirect

app = Flask(__name__, static_folder='static', template_folder='templates')


def redirect_www_to_non_www():
    if request.host.startswith("www."):
        new_url = request.url.replace("://www.", "://", 1)
        return redirect(new_url, code=301)
app.before_request(redirect_www_to_non_www)


# ---------------------------------------------------------------------------
# Tax slab helpers
# ---------------------------------------------------------------------------

def compute_deductions(regime, d, gross_income, age=0, financial_year='2025-26'):
    """
    Compute total allowable deductions.

    Old regime: all Chapter VI-A deductions allowed; standard ₹50,000.
    New regime: only standard deduction (₹75,000) + 80CCD(2) employer NPS.

    Notes:
    - 80TTB limit for senior citizens (age≥60) was DOUBLED to ₹1,00,000
      from FY 2025-26 onwards (Budget 2025). For FY 2024-25 it was ₹50,000.
    - HRA, LTA, other salary exemptions are old-regime-only exemptions applied
      before this function (they reduce gross_income passed in).
    """
    total = 0

    # Standard deduction
    if d.get('standard', True):
        total += 75_000 if regime == 'new' else 50_000

    if regime == 'old':
        # 80C: PPF, ELSS, LIC, EPF, etc. — max ₹1,50,000
        total += min(d.get('section_80C', 0), 1_50_000)

        # 80CCD(1B): additional NPS contribution — max ₹50,000
        total += min(d.get('section_80CCD_1B', 0), 50_000)

        # 80D: health insurance premium
        # FY 2025-26+: self/family ₹25k (₹50k if senior); parents add ₹25k (₹50k if senior parent)
        # We use a single 80D field — cap based on age of taxpayer
        cap_80d = 50_000 if age >= 60 else 25_000
        total += min(d.get('section_80D', 0), cap_80d)

        # 80E: education loan interest — no upper cap
        total += d.get('section_80E', 0)

        # 24(b): home loan interest for self-occupied property — max ₹2,00,000
        total += min(d.get('section_24b', 0), 2_00_000)

        # 80EEA: affordable housing additional interest — max ₹1,50,000
        total += min(d.get('section_80eea', 0), 1_50_000)

        # 80G: donations (100% / 50% eligible; we take face value; user responsible)
        total += d.get('section_80G', 0)

        # 80TTA / 80TTB: savings account interest
        # Budget 2025: 80TTB limit for senior citizens DOUBLED from ₹50k → ₹1L from FY 2025-26
        if age >= 60:
            cap_sav = 1_00_000 if financial_year in ('2025-26', '2026-27') else 50_000
        else:
            cap_sav = 10_000  # 80TTA for non-seniors: ₹10,000 (unchanged)
        total += min(d.get('savings_interest', 0), cap_sav)

    # 80CCD(2): employer NPS contribution — allowed in BOTH regimes
    # Cap: 14% of salary (raised from 10% to 14% by Finance Act 2019 for central govt;
    # private sector: 10%. We allow user to enter and cap at 14% of gross income.)
    total += min(d.get('section_80CCD_2', 0), gross_income * 0.14)

    return total


def compute_tax_by_regime(regime, ti, age=0, financial_year='2025-26'):
    """
    Compute income tax based on slabs.

    Old regime: age-based basic exemption limits (unchanged across all years).
      - Below 60 : basic exemption ₹2.5L
      - 60–79    : basic exemption ₹3L  (Senior citizen)
      - 80+      : basic exemption ₹5L  (Super senior citizen)

    New regime: NO age-based variation; same slabs for all ages.
      FY 2024-25: 0-3L=0%, 3-7L=5%, 7-10L=10%, 10-12L=15%, 12-15L=20%, >15L=30%
      FY 2025-26 & FY 2026-27 (Budget 2025; Budget 2026 confirmed no change):
        0-4L=0%, 4-8L=5%, 8-12L=10%, 12-16L=15%, 16-20L=20%, 20-24L=25%, >24L=30%
    """
    if regime == 'old':
        if age >= 80:
            slabs = [(5_00_000, 0.00), (10_00_000, 0.20), (float('inf'), 0.30)]
        elif age >= 60:
            slabs = [(3_00_000, 0.00), (5_00_000, 0.05), (10_00_000, 0.20), (float('inf'), 0.30)]
        else:
            slabs = [(2_50_000, 0.00), (5_00_000, 0.05), (10_00_000, 0.20), (float('inf'), 0.30)]
    else:
        if financial_year == '2024-25':
            slabs = [
                (3_00_000, 0.00), (7_00_000, 0.05), (10_00_000, 0.10),
                (12_00_000, 0.15), (15_00_000, 0.20), (float('inf'), 0.30)
            ]
        else:
            # FY 2025-26 and FY 2026-27 — same structure
            slabs = [
                (4_00_000, 0.00),  (8_00_000, 0.05), (12_00_000, 0.10),
                (16_00_000, 0.15), (20_00_000, 0.20), (24_00_000, 0.25),
                (float('inf'), 0.30)
            ]

    tax = 0
    prev = 0
    for limit, rate in slabs:
        if ti > prev:
            tax += (min(ti, limit) - prev) * rate
        prev = limit
    return round(tax, 2)


def compute_rebate_87a(regime, ti, tax, financial_year='2025-26'):
    """
    Section 87A rebate + marginal relief for rebate threshold.

    Old regime (all years): rebate = min(tax, ₹12,500) if ti ≤ ₹5L
    New regime:
      FY 2024-25 : rebate = min(tax, ₹25,000) if ti ≤ ₹7L
                   + marginal relief if ₹7L < ti and tax > (ti - ₹7L)
      FY 2025-26 & 2026-27: rebate = min(tax, ₹60,000) if ti ≤ ₹12L
                   + marginal relief if ₹12L < ti and tax > (ti - ₹12L)

    Marginal relief for rebate: effective tax = max(0, ti - threshold)

    Returns: (rebate_amount, marginal_relief_applied: bool)
    """
    if regime == 'old':
        return (min(tax, 12_500), False) if ti <= 5_00_000 else (0, False)

    # New regime
    if financial_year == '2024-25':
        threshold, max_rebate = 7_00_000, 25_000
    else:
        threshold, max_rebate = 12_00_000, 60_000

    if ti <= threshold:
        return min(tax, max_rebate), False

    # Marginal relief zone
    extra_income = ti - threshold
    if tax > extra_income:
        return tax - extra_income, True  # effective tax = extra_income

    return 0, False


def compute_surcharge_with_marginal_relief(tax_before_surcharge, ti, regime):
    """
    Compute surcharge and apply surcharge marginal relief at each threshold.

    Surcharge rates (individual taxpayers):
      Old regime: >50L=10%, >1Cr=15%, >2Cr=25%, >5Cr=37%
      New regime: >50L=10%, >1Cr=15%, >2Cr=25%, >5Cr=25% (capped at 25%, not 37%)

    Marginal relief on surcharge: at each threshold T, the total tax+surcharge
    on income just above T cannot exceed tax+surcharge at T plus the income above T.

    Returns: surcharge amount (after marginal relief)
    """
    # Determine surcharge rate by regime
    if ti > 5_00_00_000:   # > ₹5 crore
        rate = 0.25 if regime == 'new' else 0.37
    elif ti > 2_00_00_000:  # > ₹2 crore
        rate = 0.25
    elif ti > 1_00_00_000:  # > ₹1 crore
        rate = 0.15
    elif ti > 50_00_000:    # > ₹50 lakh
        rate = 0.10
    else:
        return 0.0

    raw_surcharge = round(tax_before_surcharge * rate, 2)

    # Apply marginal relief at each threshold
    # For each threshold, compute tax at exactly that threshold and compare
    thresholds = [50_00_000, 1_00_00_000, 2_00_00_000, 5_00_00_000]
    # Find the threshold just below current income
    applicable_threshold = None
    for t in reversed(thresholds):
        if ti > t:
            applicable_threshold = t
            break

    if applicable_threshold is None:
        return 0.0

    # Compute tax at the threshold (no surcharge at/below threshold where lower rate starts)
    # We need to find what rate applied AT the threshold
    if applicable_threshold == 50_00_000:
        # At 50L threshold, no surcharge applies (surcharge starts ABOVE 50L)
        tax_at_threshold = compute_tax_by_regime(
            'new' if regime == 'new' else 'old',
            applicable_threshold,
            age=0,           # age doesn't affect surcharge calc — use neutral
            financial_year='2025-26'
        )
        surcharge_at_threshold = 0
    elif applicable_threshold == 1_00_00_000:
        tax_at_threshold = compute_tax_by_regime(
            'new' if regime == 'new' else 'old',
            applicable_threshold,
            financial_year='2025-26'
        )
        surcharge_at_threshold = round(tax_at_threshold * 0.10, 2)
    elif applicable_threshold == 2_00_00_000:
        tax_at_threshold = compute_tax_by_regime(
            'new' if regime == 'new' else 'old',
            applicable_threshold,
            financial_year='2025-26'
        )
        surcharge_at_threshold = round(tax_at_threshold * 0.15, 2)
    elif applicable_threshold == 5_00_00_000:
        tax_at_threshold = compute_tax_by_regime(
            'new' if regime == 'new' else 'old',
            applicable_threshold,
            financial_year='2025-26'
        )
        surcharge_at_threshold = round(tax_at_threshold * 0.25, 2)

    # Total at threshold (without cess)
    total_at_threshold = tax_at_threshold + surcharge_at_threshold
    # Total proposed at current income (without cess)
    total_proposed = tax_before_surcharge + raw_surcharge
    # Max allowed = total at threshold + excess income
    excess_income = ti - applicable_threshold
    max_allowed = total_at_threshold + excess_income

    if total_proposed > max_allowed:
        # Apply marginal relief: cap total at max_allowed
        relieved_surcharge = max(0, max_allowed - tax_before_surcharge)
        return round(relieved_surcharge, 2)

    return raw_surcharge


def compute_tax_components(income, regime, age, deductions, financial_year, tds_paid=0, advance_paid=0):
    """
    Full tax computation pipeline:
    1. Deductions → taxable income
    2. Slab tax
    3. 87A rebate (with marginal relief for rebate)
    4. Surcharge (with marginal relief for surcharge)
    5. 4% cess
    6. Net payable after TDS / advance tax
    """
    ded_allowed = compute_deductions(regime, deductions, income, age, financial_year)
    taxable_income = max(income - ded_allowed, 0)

    tax_before_rebate = compute_tax_by_regime(regime, taxable_income, age, financial_year)

    rebate, marginal_relief_rebate = compute_rebate_87a(regime, taxable_income, tax_before_rebate, financial_year)
    tax_after_rebate = max(tax_before_rebate - rebate, 0)

    surcharge = compute_surcharge_with_marginal_relief(tax_after_rebate, taxable_income, regime)

    base_tax = tax_after_rebate + surcharge
    cess = round(base_tax * 0.04, 2)
    final_tax = round(base_tax + cess, 2)
    net_payable = round(final_tax - tds_paid - advance_paid, 2)

    return {
        'gross_income': income,
        'deductions_allowed': ded_allowed,
        'taxable_income': taxable_income,
        'tax_before_rebate': tax_before_rebate,
        'rebate': rebate,
        'marginal_relief_rebate': marginal_relief_rebate,
        'tax_after_rebate': tax_after_rebate,
        'surcharge': surcharge,
        'cess': cess,
        'final_tax': final_tax,
        'tds_paid': tds_paid,
        'advance_tax_paid': advance_paid,
        'net_payable': net_payable
    }


def check_slab_jump(regime, taxable_income, financial_year='2025-26'):
    """Warn when taxable income is within ₹10,000 of a slab or rebate boundary."""
    if regime == 'old':
        thresholds = [2_50_000, 5_00_000, 10_00_000]
    else:
        if financial_year == '2024-25':
            thresholds = [3_00_000, 7_00_000, 10_00_000, 12_00_000, 15_00_000]
        else:
            thresholds = [4_00_000, 8_00_000, 12_00_000, 16_00_000, 20_00_000, 24_00_000]

    for threshold in thresholds:
        diff = taxable_income - threshold
        if 0 < abs(diff) <= 10_000:
            return f"⚠️ Close to {'higher' if diff > 0 else 'lower'} tax slab: ₹{threshold:,}"
    return ""


# ---------------------------------------------------------------------------
# Flask Routes
# ---------------------------------------------------------------------------

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        age = int(request.form.get('age', 0))
        regime = request.form.get('regime', 'new')
        financial_year = request.form.get('year', '2025-26')
        deductions = {
            'section_80C': float(request.form.get('ded_80C', 0)),
            'section_80D': float(request.form.get('ded_80D', 0)),
            'savings_interest': float(request.form.get('ded_80TTA', 0)),
            'standard': True
        }
        base_income = float(request.form.get('income', 0))

        forecast_flag = request.form.get('forecast', 'false') == 'true'
        if forecast_flag:
            base_income = float(request.form.get('forecast_base_income', base_income))
            expected_income = float(request.form.get('forecast_expected_income', base_income))
            years = int(request.form.get('forecast_years_hidden', 5))
            growth_rate = ((expected_income / base_income) - 1) if base_income > 0 else 0.0
            projected = [base_income * ((1 + growth_rate) ** i) for i in range(1, years + 1)]
            forecast_data = []
            for idx, inc in enumerate(projected, start=1):
                result = compute_tax_components(inc, regime, age, deductions, financial_year)
                forecast_data.append({
                    'year_index': idx,
                    'income': round(inc, 2),
                    'tax': result['final_tax'],
                    'surcharge': result['surcharge'],
                    'cess': result['cess']
                })
            return render_template('index.html', forecast=True, forecast_data=forecast_data,
                                   age=age, regime=regime, deductions=deductions, year=financial_year)

        tax_result = compute_tax_components(
            income=base_income, regime=regime, age=age,
            deductions=deductions, financial_year=financial_year
        )
        return render_template('index.html',
                               forecast=False,
                               tax=tax_result['final_tax'],
                               surcharge=tax_result['surcharge'],
                               cess=tax_result['cess'],
                               age=age, regime=regime,
                               deductions=deductions, year=financial_year)

    return render_template('index.html', forecast=False)


@app.route('/calculate', methods=['POST'])
def calculate_tax():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Invalid input'}), 400

    try:
        age = int(data.get('age', 0))
        if age < 18 or age > 100:
            raise ValueError('Age must be between 18 and 100')

        tds_paid    = float(data.get('tds_paid', 0) or 0)
        advance_paid = float(data.get('advance_tax_paid', 0) or 0)

        income_raw  = data.get('income', {})
        # HRA, LTA, other_exemptions reduce income before tax (old regime only)
        # The JS passes gross income already reduced by exemptions for old regime
        income = {k: float(v or 0) for k, v in income_raw.items()}

        deductions_raw = data.get('deductions', {})
        deductions = {
            'section_80C'      : float(deductions_raw.get('section_80C', 0) or 0),
            'section_80D'      : float(deductions_raw.get('section_80D', 0) or 0),
            'savings_interest' : float(deductions_raw.get('savings_interest', 0) or 0),
            'standard'         : deductions_raw.get('standard', True),
            'section_80E'      : float(deductions_raw.get('section_80E', 0) or 0),
            'section_24b'      : float(deductions_raw.get('section_24b', 0) or 0),
            'section_80eea'    : float(deductions_raw.get('section_80eea', 0) or 0),
            'section_80G'      : float(deductions_raw.get('section_80G', 0) or 0),
            'section_80CCD_1B' : float(deductions_raw.get('section_80CCD_1B', 0) or 0),
            'section_80CCD_2'  : float(deductions_raw.get('section_80CCD_2', 0) or 0)
        }

        financial_year = data.get('financial_year', '2025-26')

        # For old regime, apply HRA / LTA / other exemptions to reduce income
        exemptions = data.get('exemptions', {})
        hra         = float(exemptions.get('hra', 0) or 0)
        lta         = float(exemptions.get('lta', 0) or 0)
        other_exemp = float(exemptions.get('other', 0) or 0)
        total_exemptions = hra + lta + other_exemp

        gross_income = sum(income.values())

    except Exception as e:
        return jsonify({'error': f'Invalid input format: {str(e)}'}), 400

    # For new regime, exemptions like HRA/LTA are NOT allowed
    old_gross = max(gross_income - total_exemptions, 0)
    new_gross = gross_income  # No exemptions in new regime

    old_data = compute_tax_components(old_gross, 'old', age, deductions, financial_year, tds_paid, advance_paid)
    new_data = compute_tax_components(new_gross, 'new', age, deductions, financial_year, tds_paid, advance_paid)

    recommended = 'old' if old_data['net_payable'] <= new_data['net_payable'] else 'new'

    return jsonify({'old': old_data, 'new': new_data, 'recommended': recommended})


@app.route('/forecast', methods=['POST'])
def forecast_tax():
    data = request.get_json()
    financial_year = data.get('financial_year', '2025-26')
    base_income    = float(data.get('base_income', 0))
    expected_income = float(data.get('expected_income', base_income))
    years          = int(data.get('years', 5))
    age            = int(data.get('age', 0))
    deductions     = data.get('deductions', {})
    inflation      = float(data.get('inflation', 0.0))
    tds_paid       = float(data.get('tds_paid', 0))
    advance_paid   = float(data.get('advance_tax_paid', 0))

    growth = ((expected_income / base_income) - 1) if base_income > 0 else 0.0
    forecast = []

    for year in range(1, years + 1):
        proj_inc = round(base_income * ((1 + growth) ** year), 2)
        adj_ded  = {k: (v if k == 'standard' else round(v * ((1 + inflation / 100) ** year), 2))
                    for k, v in deductions.items()}
        proj_tds = round(tds_paid  * ((1 + inflation / 100) ** year), 2)
        proj_adv = round(advance_paid * ((1 + inflation / 100) ** year), 2)
        real_inc = round(proj_inc / ((1 + inflation / 100) ** year), 2)

        entry = {'year': year, 'age': age + year, 'income': proj_inc, 'real_income': real_inc}
        if age + year == 60:
            entry['age_alert'] = "🎂 Reaching age 60 — Senior citizen benefits apply"
        if age + year == 80:
            entry['age_alert'] = "🎉 Reaching age 80 — Super senior citizen benefits apply"

        for reg in ['old', 'new']:
            result = compute_tax_components(
                income=proj_inc, regime=reg, age=age + year,
                deductions=adj_ded, financial_year=financial_year,
                tds_paid=proj_tds, advance_paid=proj_adv
            )
            entry[reg] = {
                'tax'           : result['final_tax'],
                'taxable_income': result['taxable_income'],
                'net_payable'   : result['net_payable'],
                'slab_alert'    : check_slab_jump(reg, result['taxable_income'], financial_year)
            }

        forecast.append(entry)

    return jsonify(forecast)


@app.route('/help')
def help_page():
    return render_template('help.html')


if __name__ == "__main__":
    app.run(debug=True)



    