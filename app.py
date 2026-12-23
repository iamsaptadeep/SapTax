from flask import Flask, request, jsonify, render_template, redirect

# The tax engine lives in tax_engine.py (pure Python, unit-tested). These names
# are re-exported here so older imports such as `from app import ...` still work.
from tax_engine import (                                    # noqa: F401
    compute_tax_components, compute_tax_by_regime, compute_deductions,
    compare_regimes, annual_growth_rate, check_slab_jump, normalize_year,
)

app = Flask(__name__, static_folder='static', template_folder='templates')

# SapTax AI endpoint (POST /chatbot). Registered here so it works whichever
# entry point Render uses: `gunicorn app:app` or `gunicorn wsgi:app`.
from chatbot_routes import chatbot_bp  # noqa: E402
app.register_blueprint(chatbot_bp)


def redirect_www_to_non_www():
    if request.host.startswith("www."):
        new_url = request.url.replace("://www.", "://", 1)
        return redirect(new_url, code=301)
app.before_request(redirect_www_to_non_www)


def _f(value, default=0.0):
    """Lenient float parser for user input ('' / None / junk → default)."""
    try:
        return float(value) if value not in (None, '') else default
    except (TypeError, ValueError):
        return default


DEDUCTION_KEYS = (
    'section_80C', 'section_80D', 'section_80D_parents', 'savings_interest',
    'section_80E', 'section_24b', 'section_80eea', 'section_80G',
    'section_80CCD_1B', 'section_80CCD_2',
)
INCOME_KEYS = (
    'salary', 'house_property', 'business', 'other_sources',
    'capital_gains', 'stcg_111a', 'ltcg_112a', 'ltcg_other',
)


def _parse_deductions(raw):
    raw = raw or {}
    d = {k: max(_f(raw.get(k)), 0.0) for k in DEDUCTION_KEYS}
    d['standard'] = bool(raw.get('standard', True))
    d['parents_senior'] = bool(raw.get('parents_senior', False))
    d['employer_govt'] = bool(raw.get('employer_govt', False))
    return d


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':          # legacy form posts → the JS app
        return redirect('/', code=303)
    return render_template('index.html', initial_view='calc')


@app.route('/help')
def help_page():
    return render_template('index.html', initial_view='help')


@app.route('/ai')
def ai_page():
    return render_template('index.html', initial_view='ai')


# ---------------------------------------------------------------------------
# API
# ---------------------------------------------------------------------------

@app.route('/calculate', methods=['POST'])
def calculate_tax():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'Invalid input'}), 400

    try:
        age = int(_f(data.get('age'), 0))
        if age < 18 or age > 100:
            raise ValueError('Age must be between 18 and 100')
        income_raw = data.get('income') or {}
        income = {k: _f(income_raw.get(k)) for k in INCOME_KEYS}
        # Only house property may be negative (loss); other heads are floored at 0.
        for k in INCOME_KEYS:
            if k != 'house_property':
                income[k] = max(income[k], 0.0)
        deductions = _parse_deductions(data.get('deductions'))
        exemptions = {k: max(_f((data.get('exemptions') or {}).get(k)), 0.0)
                      for k in ('hra', 'lta', 'other')}
        tds_paid = max(_f(data.get('tds_paid')), 0.0)
        advance_paid = max(_f(data.get('advance_tax_paid')), 0.0)
        financial_year = normalize_year(data.get('financial_year'))
    except Exception as e:
        return jsonify({'error': f'Invalid input format: {e}'}), 400

    result = compare_regimes(financial_year, age, income, exemptions, deductions,
                             tds_paid, advance_paid)
    result['financial_year'] = financial_year
    return jsonify(result)


@app.route('/forecast', methods=['POST'])
def forecast_tax():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({'error': 'Invalid input'}), 400

    financial_year = normalize_year(data.get('financial_year'))
    base_income = max(_f(data.get('base_income')), 0.0)
    expected_income = max(_f(data.get('expected_income'), base_income), 0.0)
    years = max(1, min(int(_f(data.get('years'), 5)), 15))
    age = int(_f(data.get('age'), 30))
    deductions = _parse_deductions(data.get('deductions'))
    inflation = _f(data.get('inflation'))
    ded_growth = _f(data.get('deduction_cagr'))
    tds_paid = max(_f(data.get('tds_paid')), 0.0)
    advance_paid = max(_f(data.get('advance_tax_paid')), 0.0)
    exemptions = data.get('exemptions') or {}
    total_exemptions = sum(max(_f(exemptions.get(k)), 0.0) for k in ('hra', 'lta', 'other'))

    # expected_income is the income at the END of the period → annual growth (CAGR)
    growth = annual_growth_rate(base_income, expected_income, years)
    forecast = []

    for year in range(1, years + 1):
        income_factor = (1 + growth) ** year
        proj_inc = round(base_income * income_factor, 2)
        ded_factor = (1 + ded_growth / 100) ** year
        adj_ded = {k: (round(v * ded_factor, 2) if isinstance(v, float) else v)
                   for k, v in deductions.items()}
        proj_exempt = round(total_exemptions * income_factor, 2)   # HRA/LTA scale with salary
        proj_tds = round(tds_paid * income_factor, 2)              # TDS tracks income
        proj_adv = round(advance_paid * income_factor, 2)
        real_inc = round(proj_inc / ((1 + inflation / 100) ** year), 2)

        entry = {'year': year, 'age': age + year, 'income': proj_inc, 'real_income': real_inc}
        if age + year == 60:
            entry['age_alert'] = "🎂 Reaching age 60 — Senior citizen benefits apply"
        if age + year == 80:
            entry['age_alert'] = "🎉 Reaching age 80 — Super senior citizen benefits apply"

        for reg in ('old', 'new'):
            reg_income = max(proj_inc - proj_exempt, 0) if reg == 'old' else proj_inc
            result = compute_tax_components(
                income=reg_income, regime=reg, age=age + year,
                deductions=adj_ded, financial_year=financial_year,
                tds_paid=proj_tds, advance_paid=proj_adv,
            )
            entry[reg] = {
                'tax': result['final_tax'],
                'taxable_income': result['taxable_income'],
                'net_payable': result['net_payable'],
                'slab_alert': check_slab_jump(reg, result['taxable_income'], financial_year),
            }
        forecast.append(entry)

    return jsonify(forecast)


if __name__ == "__main__":
    app.run(debug=True)
