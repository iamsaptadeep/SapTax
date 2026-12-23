"""
tax_engine.py
=============
Pure-Python Indian income-tax engine for resident individuals (no Flask).
Used by the calculator API (app.py) and the SapTax AI chatbot so both always
give identical numbers.

Supported years: FY 2024-25, FY 2025-26, FY 2026-27 (Tax Year 2026-27 under
the Income-tax Act, 2025 — Budget 2026 kept every rate below unchanged).

Pipeline (per regime)
---------------------
 1. Salary − exemptions (old regime only) − standard deduction (capped at salary)
 2. House property: new regime → a loss is ignored and 24(b) self-occupied interest
    is not allowed; old regime → 24(b) interest ≤ ₹2L and the total loss set off
    against other income ≤ ₹2L
 3. Gross total income (normal-rate) = salary + house property + business + other
    + slab-rate capital gains
 4. Chapter VI-A deductions (80C, 80D, …) — capped at normal-rate income
    (they can never reduce STCG 111A / LTCG 112A / LTCG 112)
 5. Slab tax on normal income + special-rate tax on capital gains
      STCG 111A (listed equity / equity MF ≤ 12 m)          20%
      LTCG 112A (listed equity / equity MF > 12 m)          12.5% above ₹1.25L
      LTCG 112  (property, gold, unlisted, etc.)            12.5%
    Unused basic exemption is set off against special-rate gains (residents).
 6. Section 87A rebate — eligibility on TOTAL income; rebate only against
    slab-rate tax in the new regime (old regime: also against 111A/112 tax, never
    112A). New-regime marginal relief just above ₹12L (₹7L in FY 2024-25).
 7. Surcharge 10/15/25/37% (new regime max 25%); capped at 15% on capital-gains
    tax; marginal relief at ₹50L / ₹1Cr / ₹2Cr / ₹5Cr.
 8. Health & Education Cess 4%.
"""

SUPPORTED_YEARS = ('2024-25', '2025-26', '2026-27')
DEFAULT_YEAR = '2026-27'

STCG_111A_RATE = 0.20
LTCG_RATE = 0.125
LTCG_112A_EXEMPTION = 1_25_000
CG_SURCHARGE_CAP = 0.15
CESS_RATE = 0.04
HP_LOSS_CAP = 2_00_000

SURCHARGE_BANDS = (  # (threshold, rate for income ABOVE threshold)
    (50_00_000, 0.10),
    (1_00_00_000, 0.15),
    (2_00_00_000, 0.25),
    (5_00_00_000, 0.37),
)


def normalize_year(fy):
    return fy if fy in SUPPORTED_YEARS else DEFAULT_YEAR


# ---------------------------------------------------------------------------
# Slabs
# ---------------------------------------------------------------------------

def slabs_for(regime, age=0, financial_year=DEFAULT_YEAR):
    """List of (upper_limit, rate) bands."""
    inf = float('inf')
    if regime == 'old':
        if age >= 80:
            return [(5_00_000, 0.00), (10_00_000, 0.20), (inf, 0.30)]
        if age >= 60:
            return [(3_00_000, 0.00), (5_00_000, 0.05), (10_00_000, 0.20), (inf, 0.30)]
        return [(2_50_000, 0.00), (5_00_000, 0.05), (10_00_000, 0.20), (inf, 0.30)]
    if financial_year == '2024-25':
        return [(3_00_000, 0.00), (7_00_000, 0.05), (10_00_000, 0.10),
                (12_00_000, 0.15), (15_00_000, 0.20), (inf, 0.30)]
    # FY 2025-26 and FY 2026-27 (Budget 2025; unchanged by Budget 2026)
    return [(4_00_000, 0.00), (8_00_000, 0.05), (12_00_000, 0.10),
            (16_00_000, 0.15), (20_00_000, 0.20), (24_00_000, 0.25), (inf, 0.30)]


def basic_exemption(regime, age=0, financial_year=DEFAULT_YEAR):
    return slabs_for(regime, age, financial_year)[0][0]


def compute_tax_by_regime(regime, ti, age=0, financial_year=DEFAULT_YEAR):
    """Slab tax on normal-rate income."""
    tax, prev = 0.0, 0.0
    for limit, rate in slabs_for(regime, age, financial_year):
        if ti > prev:
            tax += (min(ti, limit) - prev) * rate
        prev = limit
    return round(tax, 2)


def rebate_rule(regime, financial_year=DEFAULT_YEAR):
    """(income threshold, max rebate) for Section 87A."""
    if regime == 'old':
        return 5_00_000, 12_500
    if financial_year == '2024-25':
        return 7_00_000, 25_000
    return 12_00_000, 60_000


# ---------------------------------------------------------------------------
# Deductions
# ---------------------------------------------------------------------------

def _num(d, key):
    try:
        return max(float(d.get(key, 0) or 0), 0.0)
    except (TypeError, ValueError):
        return 0.0


def chapter_via_deductions(regime, d, age=0, salary_income=0.0):
    """
    Chapter VI-A deductions (before the cap at gross total income).
    New regime: only 80CCD(2) employer NPS.
    """
    total = 0.0
    if regime == 'old':
        total += min(_num(d, 'section_80C'), 1_50_000)            # 80C/80CCC/80CCD(1)
        total += min(_num(d, 'section_80CCD_1B'), 50_000)         # extra NPS
        # 80D: self/family ₹25k (₹50k if senior); parents ₹25k (₹50k if senior parents)
        total += min(_num(d, 'section_80D'), 50_000 if age >= 60 else 25_000)
        total += min(_num(d, 'section_80D_parents'),
                     50_000 if d.get('parents_senior') else 25_000)
        total += _num(d, 'section_80E')                           # no cap
        total += min(_num(d, 'section_80eea'), 1_50_000)
        total += _num(d, 'section_80G')                           # eligible amount
        # 80TTB (seniors, all deposit interest) ₹50k; 80TTA (others, savings a/c) ₹10k
        total += min(_num(d, 'savings_interest'), 50_000 if age >= 60 else 10_000)

    # 80CCD(2) employer NPS: 14% of salary in new regime; old regime 10%
    # (14% for Government employees).
    if regime == 'new' or d.get('employer_govt'):
        pct = 0.14
    else:
        pct = 0.10
    total += min(_num(d, 'section_80CCD_2'), pct * max(salary_income, 0))
    return round(total, 2)


# Kept for backward compatibility with older callers.
def compute_deductions(regime, d, gross_income, age=0, financial_year=DEFAULT_YEAR, salary_income=None):
    sal = gross_income if salary_income is None else salary_income
    std = 0.0
    if d.get('standard', True):
        std = min(75_000 if regime == 'new' else 50_000, max(sal, 0))
    hp_int = min(_num(d, 'section_24b'), HP_LOSS_CAP) if regime == 'old' else 0.0
    return std + hp_int + chapter_via_deductions(regime, d, age, sal)


# ---------------------------------------------------------------------------
# Core tax (before surcharge)
# ---------------------------------------------------------------------------

def _special_rate_taxes(normal_ti, stcg, ltcg_eq, ltcg_oth, regime, age, fy):
    """
    Tax on capital gains at special rates, after adjusting the unused basic
    exemption limit (resident individuals). Shortfall is used first against
    the highest-taxed gains: STCG 111A, then LTCG 112, then LTCG 112A.
    """
    shortfall = max(basic_exemption(regime, age, fy) - normal_ti, 0.0)

    stcg_tx = max(stcg - shortfall, 0.0)
    shortfall = max(shortfall - stcg, 0.0)

    oth_tx = max(ltcg_oth - shortfall, 0.0)
    shortfall = max(shortfall - ltcg_oth, 0.0)

    eq_after = max(ltcg_eq - shortfall, 0.0)
    eq_tx = max(eq_after - LTCG_112A_EXEMPTION, 0.0)

    return (round(stcg_tx * STCG_111A_RATE, 2),
            round(oth_tx * LTCG_RATE, 2),
            round(eq_tx * LTCG_RATE, 2))


def _core_tax(normal_ti, stcg, ltcg_eq, ltcg_oth, regime, age, fy):
    """Slab + special-rate tax and 87A rebate. No surcharge, no cess."""
    total_income = normal_ti + stcg + ltcg_eq + ltcg_oth
    normal_tax = compute_tax_by_regime(regime, normal_ti, age, fy)
    stcg_tax, oth_tax, eq_tax = _special_rate_taxes(normal_ti, stcg, ltcg_eq, ltcg_oth, regime, age, fy)
    special_tax = stcg_tax + oth_tax + eq_tax
    gross_tax = normal_tax + special_tax

    threshold, max_rebate = rebate_rule(regime, fy)
    rebate, marginal = 0.0, False
    if regime == 'old':
        if total_income <= threshold:
            rebate = min(normal_tax + stcg_tax + oth_tax, max_rebate)   # never on 112A
    else:
        if total_income <= threshold:
            rebate = min(normal_tax, max_rebate)                         # slab tax only
        else:
            excess = total_income - threshold
            if gross_tax > excess:
                rebate = min(gross_tax - excess, normal_tax)
                marginal = rebate > 0

    rebate = round(rebate, 2)
    normal_after = round(normal_tax - min(rebate, normal_tax), 2)
    special_after = round(special_tax - max(rebate - normal_tax, 0.0), 2)
    return {
        'total_income': round(total_income, 2),
        'normal_tax': normal_tax,
        'stcg_tax': stcg_tax,
        'ltcg_tax': round(oth_tax + eq_tax, 2),
        'special_tax': round(special_tax, 2),
        'gross_tax': round(gross_tax, 2),
        'rebate': rebate,
        'marginal_relief_rebate': marginal,
        'normal_after_rebate': normal_after,
        'special_after_rebate': special_after,
        'tax_after_rebate': round(normal_after + special_after, 2),
    }


def _surcharge_rate(total_income, regime):
    rate = 0.0
    for threshold, r in SURCHARGE_BANDS:
        if total_income > threshold:
            rate = r
    if regime == 'new':
        rate = min(rate, 0.25)
    return rate


def _raw_surcharge(core, rate):
    return (core['normal_after_rebate'] * rate
            + core['special_after_rebate'] * min(rate, CG_SURCHARGE_CAP))


def _reduce_to(normal_ti, stcg, ltcg_eq, ltcg_oth, target):
    """Income composition reduced to exactly `target` (normal income first)."""
    excess = normal_ti + stcg + ltcg_eq + ltcg_oth - target
    parts = [normal_ti, stcg, ltcg_oth, ltcg_eq]
    for i in range(len(parts)):
        cut = min(parts[i], excess)
        parts[i] -= cut
        excess -= cut
    n, s, o, e = parts
    return n, s, e, o


def compute_surcharge(core, normal_ti, stcg, ltcg_eq, ltcg_oth, regime, age, fy):
    """Surcharge with marginal relief at ₹50L / ₹1Cr / ₹2Cr / ₹5Cr."""
    ti = core['total_income']
    rate = _surcharge_rate(ti, regime)
    if rate == 0:
        return 0.0
    surcharge = _raw_surcharge(core, rate)

    threshold = max(t for t, _ in SURCHARGE_BANDS if ti > t)
    n, s, e, o = _reduce_to(normal_ti, stcg, ltcg_eq, ltcg_oth, threshold)
    core_t = _core_tax(n, s, e, o, regime, age, fy)
    rate_t = _surcharge_rate(threshold, regime)
    total_at_t = core_t['tax_after_rebate'] + _raw_surcharge(core_t, rate_t)
    max_allowed = total_at_t + (ti - threshold)
    if core['tax_after_rebate'] + surcharge > max_allowed:
        surcharge = max(max_allowed - core['tax_after_rebate'], 0.0)
    return round(surcharge, 2)


# ---------------------------------------------------------------------------
# Full computation
# ---------------------------------------------------------------------------

def compute_tax_components(income, regime, age, deductions, financial_year,
                           tds_paid=0, advance_paid=0, salary_income=None,
                           house_property=0.0, stcg=0.0, ltcg_eq=0.0, ltcg_oth=0.0):
    """
    income         : normal-rate income EXCLUDING house property and special-rate
                     capital gains (salary after old-regime exemptions + business
                     + other sources + slab-rate capital gains)
    salary_income  : the salary part of `income` (standard deduction / 80CCD(2)
                     are limited to it). None → treat all of `income` as salary.
    house_property : net income from house property (negative = loss), before
                     the 24(b) self-occupied interest in deductions['section_24b']
    stcg / ltcg_eq / ltcg_oth : special-rate capital gains (111A / 112A / 112)
    """
    fy = normalize_year(financial_year)
    d = deductions or {}
    income = max(float(income or 0), 0.0)
    salary = income if salary_income is None else max(min(float(salary_income), income), 0.0)
    hp = float(house_property or 0)
    stcg, ltcg_eq, ltcg_oth = (max(float(x or 0), 0.0) for x in (stcg, ltcg_eq, ltcg_oth))

    # 1. Standard deduction — salary / pension only
    std = 0.0
    if d.get('standard', True):
        std = min(75_000 if regime == 'new' else 50_000, salary)

    # 2. House property
    if regime == 'old':
        hp_interest = min(_num(d, 'section_24b'), HP_LOSS_CAP)
        hp_net = max(hp - hp_interest, -HP_LOSS_CAP)
    else:
        hp_interest = 0.0
        hp_net = max(hp, 0.0)

    # 3. Gross total income at normal rates
    gti_normal = max(income - std + hp_net, 0.0)

    # 4. Chapter VI-A deductions, capped at normal-rate GTI
    via = min(chapter_via_deductions(regime, d, age, salary), gti_normal)
    normal_ti = round(gti_normal - via, 2)

    # 5–6. Tax and rebate
    core = _core_tax(normal_ti, stcg, ltcg_eq, ltcg_oth, regime, age, fy)

    # 7. Surcharge
    surcharge = compute_surcharge(core, normal_ti, stcg, ltcg_eq, ltcg_oth, regime, age, fy)

    # 8. Cess
    base_tax = core['tax_after_rebate'] + surcharge
    cess = round(base_tax * CESS_RATE, 2)
    final_tax = round(base_tax + cess, 2)
    tds_paid = float(tds_paid or 0)
    advance_paid = float(advance_paid or 0)

    # Display figures chosen so that  gross_income − deductions_allowed = taxable_income
    if regime == 'old':
        hp_shown = hp if hp >= 0 else max(hp, -HP_LOSS_CAP)
        hp_deduction = hp_shown - hp_net          # 24(b) interest actually used
    else:
        hp_shown = max(hp, 0.0)                   # loss not allowed in new regime
        hp_deduction = 0.0
    return {
        'gross_income': round(income + hp_shown + stcg + ltcg_eq + ltcg_oth, 2),
        'standard_deduction': round(std, 2),
        'house_property_net': round(hp_net, 2),
        'home_loan_interest': round(hp_deduction, 2),
        'chapter_via': round(via, 2),
        'deductions_allowed': round(std + via + hp_deduction, 2),
        'normal_income': normal_ti,
        'capital_gains_special': round(stcg + ltcg_eq + ltcg_oth, 2),
        'taxable_income': core['total_income'],
        'tax_on_normal_income': core['normal_tax'],
        'tax_on_capital_gains': core['special_tax'],
        'tax_before_rebate': core['gross_tax'],
        'rebate': core['rebate'],
        'marginal_relief_rebate': core['marginal_relief_rebate'],
        'tax_after_rebate': core['tax_after_rebate'],
        'surcharge': surcharge,
        'cess': cess,
        'final_tax': final_tax,
        'tds_paid': tds_paid,
        'advance_tax_paid': advance_paid,
        'net_payable': round(final_tax - tds_paid - advance_paid, 2),
    }


def compare_regimes(financial_year, age, income, exemptions=None, deductions=None,
                    tds_paid=0, advance_paid=0):
    """
    Old vs new regime for a full set of income heads.

    income keys: salary, house_property, business, other_sources,
                 capital_gains (slab-rate gains), stcg_111a, ltcg_112a, ltcg_other
    exemptions : hra, lta, other (old regime only)
    """
    inc = {k: float(v or 0) for k, v in (income or {}).items()}
    ex = exemptions or {}
    total_ex = sum(max(float(ex.get(k, 0) or 0), 0.0) for k in ('hra', 'lta', 'other'))

    salary = max(inc.get('salary', 0.0), 0.0)
    others = sum(max(inc.get(k, 0.0), 0.0) for k in ('business', 'other_sources', 'capital_gains'))
    kw = dict(house_property=inc.get('house_property', 0.0),
              stcg=inc.get('stcg_111a', 0.0), ltcg_eq=inc.get('ltcg_112a', 0.0),
              ltcg_oth=inc.get('ltcg_other', 0.0))

    old_salary = max(salary - total_ex, 0.0)
    old = compute_tax_components(old_salary + others, 'old', age, deductions, financial_year,
                                 tds_paid, advance_paid, salary_income=old_salary, **kw)
    new = compute_tax_components(salary + others, 'new', age, deductions, financial_year,
                                 tds_paid, advance_paid, salary_income=salary, **kw)
    # Tie → new regime (the default, and needs no proofs)
    recommended = 'old' if old['net_payable'] < new['net_payable'] else 'new'
    return {'old': old, 'new': new, 'recommended': recommended}


def annual_growth_rate(base_income, expected_income, years):
    """CAGR that takes base_income to expected_income over `years` years."""
    if base_income <= 0 or expected_income <= 0 or years <= 0:
        return 0.0
    return (expected_income / base_income) ** (1 / years) - 1


def check_slab_jump(regime, taxable_income, financial_year=DEFAULT_YEAR):
    """Warn when taxable income is within ₹10,000 of a slab boundary."""
    limits = [lim for lim, _ in slabs_for(regime, 0, financial_year)[:-1]]
    for threshold in limits:
        diff = taxable_income - threshold
        if 0 < abs(diff) <= 10_000:
            return f"⚠️ Close to {'higher' if diff > 0 else 'lower'} tax slab: ₹{threshold:,}"
    return ""


def breakeven_deductions(gross_salary, financial_year=DEFAULT_YEAR, age=30):
    """
    Smallest amount of old-regime-only deductions/exemptions (beyond the
    standard deduction) at which the old regime becomes cheaper or equal.
    Returns None if the old regime can never win (e.g. new regime tax is 0).
    """
    new_tax = compute_tax_components(gross_salary, 'new', age, {}, financial_year)['final_tax']
    if new_tax <= 0:
        return None

    def old_tax(x):
        return compute_tax_components(max(gross_salary - x, 0), 'old', age, {}, financial_year,
                                      salary_income=max(gross_salary - x, 0))['final_tax']
    lo, hi = 0.0, float(gross_salary)
    if old_tax(hi) > new_tax:
        return None
    for _ in range(60):
        mid = (lo + hi) / 2
        if old_tax(mid) <= new_tax:
            hi = mid
        else:
            lo = mid
    return round(hi / 1000) * 1000
