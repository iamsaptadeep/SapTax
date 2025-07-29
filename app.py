from flask import Flask, request, jsonify, render_template, redirect

app = Flask(__name__, static_folder='static', template_folder='templates')


def redirect_www_to_non_www():
    if request.host.startswith("www."):
        new_url = request.url.replace("://www.", "://", 1)
        return redirect(new_url, code=301)
app.before_request(redirect_www_to_non_www)


def compute_tax_components(income, regime, age, deductions, financial_year, tds_paid=0, advance_paid=0):
    ded_allowed = compute_deductions(regime, deductions, income, age, financial_year)
    taxable_income = max(income - ded_allowed, 0)
    tax_before, _ = compute_tax_by_regime(regime, taxable_income, financial_year)
    rebate = compute_rebate(regime, taxable_income, tax_before, financial_year)
    net_tax = max(tax_before - rebate, 0)
    surcharge = compute_surcharge(net_tax, taxable_income)
    base_tax = net_tax + surcharge
    cess = round(base_tax * 0.04, 2)
    final_tax = round(base_tax + cess, 2)
    net_payable = round(final_tax - tds_paid - advance_paid, 2)

    return {
        'gross_income': income,
        'deductions_allowed': ded_allowed,
        'taxable_income': taxable_income,
        'final_tax': final_tax,
        'rebate': rebate,
        'surcharge': surcharge,
        'cess': cess,
        'tds_paid': tds_paid,
        'advance_tax_paid': advance_paid,
        'net_payable': net_payable
    }


@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        age = int(request.form.get('age', 0))
        regime = request.form.get('regime', 'new')
        financial_year = request.form.get('year', '2024-25')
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
            income=base_income,
            regime=regime,
            age=age,
            deductions=deductions,
            financial_year=financial_year
        )

        return render_template('index.html',
                               forecast=False,
                               tax=tax_result['final_tax'],
                               surcharge=tax_result['surcharge'],
                               cess=tax_result['cess'],
                               age=age,
                               regime=regime,
                               deductions=deductions,
                               year=financial_year)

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

        tds_paid = float(data.get('tds_paid', 0) or 0)
        advance_paid = float(data.get('advance_tax_paid', 0) or 0)
        income = {k: float(v or 0) for k, v in data.get('income', {}).items()}
        deductions_raw = data.get('deductions', {})
        deductions = {
            'section_80C': float(deductions_raw.get('section_80C', 0) or 0),
            'section_80D': float(deductions_raw.get('section_80D', 0) or 0),
            'savings_interest': float(deductions_raw.get('savings_interest', 0) or 0),
            'standard': deductions_raw.get('standard', True),
            'section_80E': float(deductions_raw.get('section_80E', 0) or 0),
            'section_24b': float(deductions_raw.get('section_24b', 0) or 0),
            'section_80eea': float(deductions_raw.get('section_80eea', 0) or 0),
            'section_80G': float(deductions_raw.get('section_80G', 0) or 0),
            'section_80CCD_1B': float(deductions_raw.get('section_80CCD_1B', 0) or 0),
            'section_80CCD_2': float(deductions_raw.get('section_80CCD_2', 0) or 0)
        }

        financial_year = data.get('financial_year', '2024-25')
        gross_income = sum(income.values())

    except Exception as e:
        return jsonify({'error': f'Invalid input format: {str(e)}'}), 400

    old_data = compute_tax_components(gross_income, 'old', age, deductions, financial_year, tds_paid, advance_paid)
    new_data = compute_tax_components(gross_income, 'new', age, deductions, financial_year, tds_paid, advance_paid)

    recommended = 'old' if old_data['net_payable'] <= new_data['net_payable'] else 'new'

    return jsonify({
        'old': old_data,
        'new': new_data,
        'recommended': recommended
    })


@app.route('/forecast', methods=['POST'])
def forecast_tax():
    data = request.get_json()
    financial_year = data.get('financial_year', '2024-25')
    base_income = float(data.get('base_income', 0))
    expected_income = float(data.get('expected_income', base_income))
    years = int(data.get('years', 5))
    age = int(data.get('age', 0))
    deductions = data.get('deductions', {})
    inflation = float(data.get('inflation', 0.0))
    tds_paid = float(data.get('tds_paid', 0))
    advance_paid = float(data.get('advance_tax_paid', 0))

    growth = ((expected_income / base_income) - 1) if base_income > 0 else 0.0
    forecast = []

    for year in range(1, years + 1):
        proj_inc = round(base_income * ((1 + growth) ** year), 2)
        adj_ded = {k: (v if k == 'standard' else round(v * ((1 + inflation / 100) ** year), 2)) for k, v in deductions.items()}
        proj_tds = round(tds_paid * ((1 + inflation / 100) ** year), 2)
        proj_adv = round(advance_paid * ((1 + inflation / 100) ** year), 2)
        real_inc = round(proj_inc / ((1 + inflation / 100) ** year), 2)

        entry = {'year': year, 'age': age + year, 'income': proj_inc, 'real_income': real_inc}
        if age + year == 60:
            entry['age_alert'] = "🎂 Reaching age 60 - Senior citizen benefits apply"
        if age + year == 80:
            entry['age_alert'] = "🎉 Reaching age 80 - Super senior citizen benefits apply"

        for reg in ['old', 'new']:
            result = compute_tax_components(
                income=proj_inc,
                regime=reg,
                age=age + year,
                deductions=adj_ded,
                financial_year=financial_year,
                tds_paid=proj_tds,
                advance_paid=proj_adv
            )
            entry[reg] = {
                'tax': result['final_tax'],
                'taxable_income': result['taxable_income'],
                'net_payable': result['net_payable'],
                'slab_alert': check_slab_jump(reg, result['taxable_income'], financial_year)
            }

        forecast.append(entry)

    return jsonify(forecast)


def compute_deductions(regime, d, gross_income, age=0, financial_year='2024-25'):
    total = 0
    if d.get('standard', True):
        total += 75_000 if regime == 'new' else 50_000

    if regime == 'old':
        total += min(d.get('section_80C', 0), 150_000)
        total += min(d.get('section_80CCD_1B', 0), 50_000)
        cap_80d = 50_000 if age >= 60 else 25_000
        total += min(d.get('section_80D', 0), cap_80d)
        total += d.get('section_80E', 0)
        total += min(d.get('section_24b', 0), 200_000)
        total += min(d.get('section_80eea', 0), 150_000)
        total += d.get('section_80G', 0)
        total += min(d.get('section_80CCD_2', 0), gross_income * 0.14)
        cap_sav = 50_000 if age >= 60 else 10_000
        total += min(d.get('savings_interest', 0), cap_sav)
    else:
        total += min(d.get('section_80CCD_2', 0), gross_income * 0.14)

    return total


def compute_tax_by_regime(regime, ti, financial_year='2024-25'):
    tax = 0
    if regime == 'old':
        slabs = [(250_000, 0.00), (500_000, 0.05), (1_000_000, 0.20), (float('inf'), 0.30)]
    else:
        slabs = [
            (300_000, 0.00), (700_000, 0.05), (1_000_000, 0.10),
            (1_200_000, 0.15), (1_500_000, 0.20), (float('inf'), 0.30)
        ] if financial_year == '2024-25' else [
            (400_000, 0.00), (800_000, 0.05), (1_200_000, 0.10),
            (1_600_000, 0.15), (2_000_000, 0.20), (2_400_000, 0.25), (float('inf'), 0.30)
        ]

    prev = 0
    for limit, rate in slabs:
        if ti > prev:
            income_in_slab = min(ti, limit) - prev
            tax += income_in_slab * rate
        prev = limit
    return round(tax, 2), []


def compute_rebate(regime, ti, tax, financial_year='2024-25'):
    if regime == 'old' and ti <= 500_000:
        return min(tax, 12_500)
    if regime == 'new':
        if financial_year == '2024-25' and ti <= 700_000:
            return min(tax, 25_000)
        if financial_year != '2024-25' and ti <= 1_200_000:
            return tax
    return 0


def compute_surcharge(tax_after_rebate, ti):
    if ti > 50_000_000:
        rate = 0.37
    elif ti > 20_000_000:
        rate = 0.25
    elif ti > 10_000_000:
        rate = 0.15
    elif ti > 5_000_000:
        rate = 0.10
    else:
        rate = 0.0
    return round(tax_after_rebate * rate, 2)


def check_slab_jump(regime, taxable_income, financial_year='2024-25'):
    thresholds = {
        'old': [250_000, 500_000, 1_000_000],
        'new': [300_000, 700_000, 1_000_000, 1_200_000, 1_500_000] if financial_year == '2024-25'
        else [400_000, 800_000, 1_200_000, 1_600_000, 2_000_000, 2_400_000]
    }
    for threshold in thresholds[regime]:
        diff = taxable_income - threshold
        if 0 < abs(diff) <= 10_000:
            return f"⚠️ Close to {'higher' if diff > 0 else 'lower'} tax slab: ₹{threshold:,}"
    return ""

@app.route('/help')
def help():
    return render_template('help.html')

if __name__ == "__main__":
    app.run(debug=True)

