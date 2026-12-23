"""
Chatbot routing tests.  Run:  python -m unittest discover -s tests -v
Each user question must reach the intended answer (or the live tax estimate).
"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from tax_knowledge import INTENTS, get_response, match_intent, _tax_estimate, _normalize  # noqa: E402

ESTIMATE = 'ESTIMATE'

# The 30 question types the product must answer, word for word, + variants.
CASES = [
    ("Old vs. New Tax Regime: which is better?", "regime_comparison"),
    ("which regime should I choose", "regime_comparison"),
    ("Income tax slab rates for FY 2025-26 / FY 2026-27", "new_regime_slabs"),
    ("tax slabs 2026-27", "new_regime_slabs"),
    ("old regime slab rates", "old_regime_slabs"),
    ("Income tax calculator India", "using_saptax"),
    ("How much income is tax-free in India?", "tax_free_income"),
    ("Is 12 lakh income tax free?", "twelve_lakh"),
    ("Standard deduction limit for salaried employees", "standard_deduction"),
    ("How to calculate income tax on salary", "salary_tax"),
    ("How to save income tax in India?", "save_tax"),
    ("Section 80C deductions list and limit", "section_80c"),
    ("Best tax-saving investments under 80C", "best_80c"),
    ("HRA exemption calculation and rules", "hra"),
    ("Section 80D health insurance deduction limit", "section_80d"),
    ("NPS tax benefit under Section 80CCD(1B)", "nps"),
    ("Home loan tax benefits under Section 24(b) and 80C", "home_loan"),
    ("How to save tax under the New Tax Regime?", "save_new_regime"),
    ("what deductions are allowed in new regime", "save_new_regime"),
    ("Section 80G tax deduction on donations", "donations_80g"),
    ("Section 80TTA / 80TTB savings account interest deduction", "savings_interest"),
    ("Income tax e-filing portal login", "efiling_login"),
    ("forgot password income tax portal", "efiling_login"),
    ("How to file ITR online for salaried employees?", "file_itr_steps"),
    ("Last date to file ITR in India", "itr_deadline"),
    ("when is the belated return deadline", "itr_deadline"),
    ("Which ITR form should I file?", "itr_forms"),
    ("ITR-1 or ITR-2 for capital gains", "itr_forms"),
    ("Documents required for ITR filing", "itr_documents"),
    ("How to check income tax refund status?", "refund"),
    ("How to download Form 26AS and AIS (Annual Information Statement)?", "download_26as_ais"),
    ("AIS pdf password", "download_26as_ais"),
    ("How to download ITR-V acknowledgement?", "itr_v"),
    ("how to e-verify my return", "itr_v"),
    ("What is TDS in income tax and how to claim a TDS refund?", "tds"),
    ("What is Form 16 and how to read/download it?", "form16"),
    ("How to link PAN with Aadhaar / check PAN-Aadhaar link status?", "pan_aadhaar"),
    ("pan aadhaar link status", "pan_aadhaar"),
    ("Advance tax due dates and who needs to pay it", "advance_tax"),
    ("LTCG and STCG tax rates on stocks and mutual funds", "capital_gains"),
    ("Is FD interest, freelance income, or crypto taxable in India?", "income_taxability"),
    ("is crypto taxable", "income_taxability"),
    ("tax on bitcoin profit", "income_taxability"),
    # chips & older coverage
    ("What is 80C?", "section_80c"),
    ("What is TDS?", "tds"),
    ("What is 87A rebate?", "rebate_87a"),
    ("Zero tax on ₹12 lakh?", "twelve_lakh"),
    ("what is the new income tax act", "new_tax_act"),
    ("freelancer tax", "freelancer"),
    ("hi", "greeting"),
    ("is gst included", "fallback"),
    # live estimates
    ("Tax on 18 lakh salary", ESTIMATE),
    ("my ctc is 25 lpa, how much tax?", ESTIMATE),
    ("calculate tax for 1.2 crore salary", ESTIMATE),
    ("tax on 15,00,000 income", ESTIMATE),
]


def route(q):
    if _tax_estimate(_normalize(q)):
        return ESTIMATE
    return match_intent(q)["id"]


class Routing(unittest.TestCase):
    def test_all_cases(self):
        failures = [(q, exp, route(q)) for q, exp in CASES if route(q) != exp]
        self.assertEqual(failures, [], '\n' + '\n'.join(f'{q!r}: expected {e}, got {g}' for q, e, g in failures))


class Rendering(unittest.TestCase):
    def test_every_intent_renders(self):
        for intent in INTENTS:
            r = intent["response"]
            text = r() if callable(r) else r
            self.assertIsInstance(text, str)
            self.assertGreater(len(text), 40, intent["id"])

    def test_estimate_numbers_match_engine(self):
        from tax_engine import compute_tax_components
        reply = get_response("how much tax on 18 lakh salary")
        new = compute_tax_components(18_00_000, 'new', 30, {'standard': True}, '2026-27')
        self.assertIn('₹1,50,800', reply)   # hand-checked: TI 17.25L → 1,45,000 + 4%
        self.assertEqual(new['final_tax'], 1_50_800)


if __name__ == '__main__':
    unittest.main()
