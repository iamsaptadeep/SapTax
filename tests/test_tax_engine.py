"""
Tests for tax_engine.py.  Run:  python -m unittest discover -s tests -v

Every expected value in HandComputedCases was worked out by hand from the
slab tables (see comments), not produced by running the engine.
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tax_engine import compute_tax_components, compare_regimes  # noqa: E402

FY = '2026-27'


def salary_tax(salary, regime, fy=FY, age=30, ded=None, **kw):
    d = {'standard': True}
    d.update(ded or {})
    return compute_tax_components(salary, regime, age, d, fy, salary_income=salary, **kw)


class HandComputedCases(unittest.TestCase):

    def check(self, result, final_tax):
        self.assertAlmostEqual(result['final_tax'], final_tax, places=2)

    # ── New regime, FY 2025-26 / 2026-27 ──────────────────────────────────
    def test_new_zero_tax_at_1275000_salary(self):
        # 12,75,000 − 75,000 = 12,00,000 → slab tax 60,000 → rebate 60,000 → 0
        self.check(salary_tax(12_75_000, 'new'), 0)

    def test_new_marginal_relief_87a(self):
        # TI 12,10,000 → slab 61,500 → capped at excess 10,000 → +4% = 10,400
        r = salary_tax(12_85_000, 'new')
        self.check(r, 10_400)
        self.assertTrue(r['marginal_relief_rebate'])

    def test_new_24_lakh(self):
        # TI 24L → 20k+40k+60k+80k+1L = 3,00,000 → 3,12,000
        self.check(salary_tax(24_75_000, 'new'), 3_12_000)

    def test_new_same_for_fy2025_26(self):
        self.check(salary_tax(24_75_000, 'new', fy='2025-26'), 3_12_000)

    def test_new_business_income_no_standard_deduction(self):
        # TI 12.5L → 67,500; excess over 12L 50,000 → 50,000 → 52,000
        r = compute_tax_components(12_50_000, 'new', 30, {'standard': True}, FY, salary_income=0)
        self.check(r, 52_000)

    # ── New regime, FY 2024-25 ────────────────────────────────────────────
    def test_fy2425_rebate_and_relief(self):
        self.check(salary_tax(7_75_000, 'new', fy='2024-25'), 0)        # TI 7L
        # TI 7.1L → slab 21,000 → excess 10,000 → 10,400
        self.check(salary_tax(7_85_000, 'new', fy='2024-25'), 10_400)

    # ── Old regime ────────────────────────────────────────────────────────
    def test_old_with_80c(self):
        # 10.5L − 50k − 1.5L = 8.5L → 12,500 + 70,000 = 82,500 → 85,800
        self.check(salary_tax(10_50_000, 'old', ded={'section_80C': 2_00_000}), 85_800)

    def test_old_rebate_5_lakh(self):
        # TI 5L → 12,500 → rebate → 0
        self.check(salary_tax(5_50_000, 'old'), 0)

    def test_old_senior_80ttb_capped_at_50k(self):
        # salary 5.5L − 50k + interest 60k = 5.6L; 80TTB 50k → 5.1L
        # senior slabs: 10,000 + 2,000 = 12,000 → 12,480
        r = compute_tax_components(6_10_000, 'old', 65, {'standard': True, 'savings_interest': 60_000},
                                   FY, salary_income=5_50_000)
        self.check(r, 12_480)

    def test_old_super_senior(self):
        # TI 5.5L, 80+ slabs → 50,000 × 20% = 10,000 → 10,400
        self.check(salary_tax(6_00_000, 'old', age=82), 10_400)

    def test_old_80d_parents(self):
        # senior parents: 25k + 50k = 75k → TI 8.75L → 87,500 → 91,000
        r = salary_tax(10_00_000, 'old', ded={'section_80D': 25_000, 'section_80D_parents': 60_000,
                                              'parents_senior': True})
        self.check(r, 91_000)
        # non-senior parents: 25k + 25k → TI 9L → 92,500 → 96,200
        r = salary_tax(10_00_000, 'old', ded={'section_80D': 25_000, 'section_80D_parents': 60_000})
        self.check(r, 96_200)

    # ── House property ────────────────────────────────────────────────────
    def test_house_property_loss(self):
        # New regime ignores the loss: TI 9.25L → rebate → 0
        self.check(salary_tax(10_00_000, 'new', house_property=-1_00_000), 0)
        # Old regime: loss capped at 2L → 9.5L − 2L = 7.5L → 62,500 → 65,000
        self.check(salary_tax(10_00_000, 'old', house_property=-3_00_000), 65_000)
        # 24(b) interest 2.5L → capped at 2L → same 65,000
        self.check(salary_tax(10_00_000, 'old', ded={'section_24b': 2_50_000}), 65_000)

    # ── Capital gains ─────────────────────────────────────────────────────
    def test_cg_rebate_not_on_special_tax(self):
        # Salary 8L (TI 7.25L) + STCG 2L = 9.25L ≤ 12L → slab tax 16,250 rebated;
        # STCG 2L × 20% = 40,000 stays → 41,600
        self.check(salary_tax(8_00_000, 'new', stcg=2_00_000), 41_600)

    def test_cg_marginal_relief_only_against_slab_tax(self):
        # Salary 10L (TI 9.25L) + STCG 1L + LTCG 2L → total 12.25L
        # slab 32,500 + STCG 20,000 + LTCG (2L−1.25L)×12.5% 9,375 = 61,875
        # relief = min(61,875 − 25,000, 32,500) = 32,500 → 29,375 → 30,550
        self.check(salary_tax(10_00_000, 'new', stcg=1_00_000, ltcg_eq=2_00_000), 30_550)

    def test_cg_basic_exemption_shortfall(self):
        # Only LTCG 6L. New: shortfall 4L → 2L − 1.25L = 75k × 12.5% = 9,375 → 9,750
        r = compute_tax_components(0, 'new', 30, {}, FY, ltcg_eq=6_00_000)
        self.check(r, 9_750)
        # Old: shortfall 2.5L → 3.5L − 1.25L = 2.25L × 12.5% = 28,125, no 87A on 112A → 29,250
        r = compute_tax_components(0, 'old', 30, {}, FY, ltcg_eq=6_00_000)
        self.check(r, 29_250)

    def test_deductions_do_not_reduce_capital_gains(self):
        # Old: salary 1L, 80C 1.5L, STCG 5L. Salary − 50k = 50k → 80C capped at 50k
        # normal TI 0; shortfall 2.5L → STCG 2.5L × 20% = 50,000; TI 5L → rebate 12,500
        # → 37,500 → 39,000
        r = salary_tax(1_00_000, 'old', ded={'section_80C': 1_50_000}, stcg=5_00_000)
        self.check(r, 39_000)

    # ── Surcharge ─────────────────────────────────────────────────────────
    def test_surcharge_10pct(self):
        # TI 59.25L → 3L + 35.25L×30% = 13,57,500; +10% = 14,93,250 → 15,52,980
        self.check(salary_tax(60_00_000, 'new'), 15_52_980)

    def test_surcharge_marginal_relief_50L(self):
        # TI 50.1L → 10,83,000; at 50L: 10,80,000 + 10,000 excess = 10,90,000
        # → surcharge 7,000 → 10,90,000 → +4% = 11,33,600
        self.check(salary_tax(50_85_000, 'new'), 11_33_600)

    def test_surcharge_top_rates(self):
        # Old 6Cr: TI 5,99,50,000 → 1,77,97,500 × 1.37 × 1.04
        self.check(salary_tax(6_00_00_000, 'old'), 2_53_57_878)
        # New 6Cr: TI 5,99,25,000 → 3L + 5,75,25,000×30% = 1,75,57,500 × 1.25 × 1.04
        self.check(salary_tax(6_00_00_000, 'new'), 2_28_24_750)

    def test_surcharge_capped_15pct_on_capital_gains(self):
        # New: salary 75k (TI 0) + STCG 3Cr. Shortfall 4L → 2.96Cr × 20% = 59,20,000
        # TI 3Cr > 2Cr → 25%, but capped at 15% on CG → 8,88,000 → 68,08,000 → 70,80,320
        r = compute_tax_components(75_000, 'new', 30, {'standard': True}, FY,
                                   salary_income=75_000, stcg=3_00_00_000)
        self.check(r, 70_80_320)


class OfficialFigures(unittest.TestCase):
    """Slab tax (before rebate/cess) on the new-regime slabs, as tabulated in the
    Budget 2025 speech annexure, and the FY 2024-25 slabs for the same incomes."""

    def test_budget_2025_table(self):
        from tax_engine import compute_tax_by_regime as slab
        for ti, new_tax, old_new_tax in [
            (8_00_000, 20_000, 30_000), (12_00_000, 60_000, 80_000),
            (16_00_000, 1_20_000, 1_70_000), (20_00_000, 2_00_000, 2_90_000),
            (24_00_000, 3_00_000, 4_10_000), (50_00_000, 10_80_000, 11_90_000),
        ]:
            self.assertEqual(slab('new', ti, 30, '2026-27'), new_tax, ti)
            self.assertEqual(slab('new', ti, 30, '2025-26'), new_tax, ti)
            self.assertEqual(slab('new', ti, 30, '2024-25'), old_new_tax, ti)


class RegimeComparison(unittest.TestCase):

    def test_exemptions_only_old_regime(self):
        # 18L salary, HRA 2L, 80C 1.5L → old 2,41,800 vs new 1,50,800
        r = compare_regimes(FY, 30, {'salary': 18_00_000}, {'hra': 2_00_000},
                            {'standard': True, 'section_80C': 1_50_000})
        self.assertAlmostEqual(r['old']['final_tax'], 2_41_800)
        self.assertAlmostEqual(r['new']['final_tax'], 1_50_800)
        self.assertEqual(r['recommended'], 'new')

    def test_tie_prefers_new(self):
        r = compare_regimes(FY, 30, {'salary': 4_00_000}, {}, {'standard': True})
        self.assertEqual(r['old']['final_tax'], 0)
        self.assertEqual(r['new']['final_tax'], 0)
        self.assertEqual(r['recommended'], 'new')

    def test_display_identity(self):
        """gross − deductions = taxable income, whatever the inputs."""
        cases = [
            ({'salary': 15_00_000, 'house_property': -3_00_000}, {'section_24b': 1_00_000}),
            ({'salary': 9_00_000, 'house_property': 2_00_000}, {'section_24b': 2_50_000}),
            ({'salary': 20_00_000, 'stcg_111a': 1_00_000, 'ltcg_112a': 3_00_000}, {'section_80C': 1_50_000}),
            ({'salary': 0, 'business': 9_00_000}, {'section_80C': 1_50_000, 'section_80D': 30_000}),
        ]
        for inc, ded in cases:
            ded = dict(ded, standard=True)
            r = compare_regimes(FY, 35, inc, {}, ded)
            for reg in ('old', 'new'):
                d = r[reg]
                self.assertAlmostEqual(d['gross_income'] - d['deductions_allowed'], d['taxable_income'],
                                       places=2, msg=f'{reg} {inc} {ded}')


class Invariants(unittest.TestCase):
    """
    For every year / regime / age band:
      * tax never falls when income rises;
      * a rise of Δ in income never raises tax by more than Δ × 1.04
        (marginal relief at the rebate and surcharge thresholds guarantees this).
    """

    def sweep(self, points, **kw):
        for fy in ('2024-25', '2025-26', '2026-27'):
            for regime in ('old', 'new'):
                for age in (30, 65, 85):
                    prev_x, prev_t, prev_ti = None, None, None
                    for x in points:
                        r = salary_tax(x, regime, fy=fy, age=age, **kw)
                        t, ti = r['final_tax'], r['taxable_income']
                        if prev_t is not None:
                            dx = x - prev_x
                            msg = f'{fy} {regime} {age} at {x}'
                            self.assertGreaterEqual(t + 0.01, prev_t, msg)
                            # The old regime has NO marginal relief at the ₹5L 87A limit:
                            # the statutory cliff there is expected, everywhere else not.
                            old_cliff = regime == 'old' and prev_ti <= 5_00_000 < ti
                            if not old_cliff:
                                self.assertLessEqual(t - prev_t, dx * 1.04 + 0.5, msg)
                        prev_x, prev_t, prev_ti = x, t, ti

    def test_salary_sweep(self):
        pts = list(range(0, 30_00_000, 2_500))
        for t in (50_00_000, 1_00_00_000, 2_00_00_000, 5_00_00_000):   # around surcharge thresholds
            pts += list(range(t - 1_00_000, t + 30_00_000, 5_000))
        self.sweep(sorted(set(pts)))

    def test_salary_sweep_with_capital_gains(self):
        pts = list(range(0, 20_00_000, 5_000))
        self.sweep(pts, stcg=1_50_000, ltcg_eq=2_00_000)


if __name__ == '__main__':
    unittest.main()
