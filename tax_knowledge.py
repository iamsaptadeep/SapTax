"""
tax_knowledge.py
================
Comprehensive Indian Income Tax knowledge base for SapTax AI chatbot.
Built from the SapTax app.py logic + official IT Act provisions.
No external API required — all answers are self-contained.

Structure:
  INTENTS: list of {patterns, response} dicts.
  get_response(user_message) -> str
"""

import re

# Default year for live estimates. FY 2026-27 is the first "tax year" under
# the Income-tax Act, 2025 (in force from 1 Apr 2026). Content last reviewed: Dec 2026.
CURRENT_FY = "2026-27"

# ---------------------------------------------------------------------------
# Knowledge Base — INTENTS
# Each intent has:
#   "keys"      : list of keyword tokens (any match triggers the intent)
#   "phrases"   : list of multi-word phrases (substring match)
#   "response"  : the reply string (supports \n for newlines)
# ---------------------------------------------------------------------------

INTENTS = [

    # ─── GREETINGS ──────────────────────────────────────────────────────────
    {
        "id": "greeting",
        "keys": ["hi", "hello", "hey", "namaste", "hii", "helo", "howdy"],
        "phrases": ["good morning", "good evening", "good afternoon"],
        "response": (
            "👋 Namaste! I'm **SapTax AI**, your Indian income tax assistant.\n\n"
            "I can help you with:\n"
            "• 💰 Tax slabs (old & new regime)\n"
            "• 📉 Deductions — 80C, 80D, HRA, NPS and more\n"
            "• 🧾 TDS, ITR filing, advance tax\n"
            "• 🏆 Which regime saves you more\n"
            "• 💡 How to save tax legally\n\n"
            "Just ask me anything! 😊"
        ),
    },

    # ─── HOW TO SAVE TAX ────────────────────────────────────────────────────
    {
        "id": "save_tax",
        "keys": ["save", "saving", "reduce", "minimise", "minimize"],
        "phrases": ["save tax", "reduce tax", "lower tax", "cut tax", "tax saving", "tax savings",
                    "how to save", "save more tax", "legally reduce", "tax planning", "tax tips",
                    "ways to save", "methods to save"],
        "response": (
            "💡 **Tax-Saving Tips for FY 2026-27** (updated Dec 2026)\n\n"
            "⏰ **Act now**\n"
            "• Haven't filed for FY 2025-26? The **belated return deadline is 31 Dec 2026**. File it to claim your TDS refund and missed deductions\n"
            "• **Send investment proofs to your employer** in Jan–Feb so TDS isn't over-deducted\n"
            "• **Advance tax**: last instalment due **15 Mar 2027** if you'll owe over ₹10,000 after TDS\n\n"
            "⚖️ **Step 1: pick the right regime**\n"
            "The old regime wins only if your deductions are above about **₹5.44L at a ₹15L salary**, ₹7.08L at ₹20L, or ₹8L above ₹24L. "
            "Otherwise the new regime is cheaper. Ask *\"old vs new regime\"* for the full table.\n\n"
            "🆕 **New regime (the default)**\n"
            "1️⃣ **Employer NPS, 80CCD(2)**: up to **14% of Basic + DA** tax-free. Ask HR to restructure your CTC\n"
            "2️⃣ **Stay at or below ₹12.75L of salary** → zero tax (87A rebate ₹60,000 + ₹75,000 standard deduction)\n"
            "3️⃣ Official reimbursements (travel, daily allowance, conveyance for work) aren't taxable\n\n"
            "📜 **Old regime**\n"
            "1️⃣ **80C, ₹1.5L**: EPF, PPF, ELSS (3-year lock-in), life-insurance premium, tuition fees, home-loan principal. Invest by **31 Mar 2027**\n"
            "2️⃣ **80CCD(1B), ₹50,000 extra in NPS**: saves up to ₹15,600\n"
            "3️⃣ **80D health insurance**: ₹25k for yourself + ₹25k for parents (₹50k if they're 60+)\n"
            "4️⃣ **HRA**: keep rent receipts; give your landlord's PAN if rent is over ₹1L/yr. 8 metro cities now get the 50% rate\n"
            "5️⃣ **Home loan**: ₹2L interest under 24(b) + principal under 80C\n"
            "6️⃣ **80E** education-loan interest (no limit), **80G** donations, **80TTA/80TTB** savings interest\n\n"
            "📈 **Investors (both regimes)**\n"
            "• **Harvest gains before 31 Mar 2027**: book up to ₹1.25L of equity long-term gains tax-free each year\n"
            "• Book losses to offset gains. They carry forward 8 years only if you file your ITR on time\n"
            "• Seniors: submit **Form 15H** to stop TDS on FD interest\n\n"
            "🏆 Enter your numbers in the **SapTax Calculator** to see exactly how much each regime costs you."
        ),
    },

    # ─── NEW REGIME SLABS ───────────────────────────────────────────────────
    {
        "id": "new_regime_slabs",
        "keys": ["slab", "slabs", "bracket", "brackets"],
        "phrases": ["new regime", "new tax regime", "tax rate", "tax rates", "default regime",
                    "slab rate", "slab rates", "tax slab", "tax slabs", "income tax rates"],
        "response": (
            "📊 **Income Tax Slab Rates: New Regime**\n\n"
            "**FY 2025-26 & FY 2026-27** (Budget 2025; Budget 2026 made no change):\n\n"
            "| Income Slab         | Tax Rate |\n"
            "|---------------------|----------|\n"
            "| ₹0 – ₹4,00,000      | 0%       |\n"
            "| ₹4L – ₹8L           | 5%       |\n"
            "| ₹8L – ₹12L          | 10%      |\n"
            "| ₹12L – ₹16L         | 15%      |\n"
            "| ₹16L – ₹20L         | 20%      |\n"
            "| ₹20L – ₹24L         | 25%      |\n"
            "| Above ₹24L          | 30%      |\n\n"
            "**FY 2024-25** (older slabs):\n\n"
            "| Income Slab         | Tax Rate |\n"
            "|---------------------|----------|\n"
            "| ₹0 – ₹3,00,000      | 0%       |\n"
            "| ₹3L – ₹7L           | 5%       |\n"
            "| ₹7L – ₹10L          | 10%      |\n"
            "| ₹10L – ₹12L         | 15%      |\n"
            "| ₹12L – ₹15L         | 20%      |\n"
            "| Above ₹15L          | 30%      |\n\n"
            "✅ **Standard Deduction:** ₹75,000 (auto-applied)\n"
            "✅ **87A Rebate (FY 2025-26 & 2026-27):** ZERO tax if taxable income ≤ ₹12 lakh!\n"
            "✅ **New regime is the default** from FY 2023-24 onwards.\n"
            "ℹ️ No age-based variation in new regime — same slabs for all ages.\n\n"
            "**Old regime** (below 60): 0–2.5L 0% · 2.5–5L 5% · 5–10L 20% · above 10L 30%. Ask *\"old regime slabs\"* for senior-citizen rates.\n"
            "➕ 4% cess on all tax; surcharge above ₹50L."
        ),
    },

    # ─── OLD REGIME SLABS ───────────────────────────────────────────────────
    {
        "id": "old_regime_slabs",
        "keys": [],
        "combos": [[["old", "traditional"], ["slab", "slabs", "rate", "rates", "bracket", "brackets"]]],
        "phrases": ["old regime", "old tax regime", "traditional regime"],
        "response": (
            "📊 **Old Regime Tax Slabs** (same across all financial years)\n\n"
            "**Below 60 years (General taxpayer):**\n"
            "| Income Slab         | Tax Rate |\n"
            "|---------------------|----------|\n"
            "| ₹0 – ₹2,50,000      | 0%       |\n"
            "| ₹2.5L – ₹5L         | 5%       |\n"
            "| ₹5L – ₹10L          | 20%      |\n"
            "| Above ₹10L          | 30%      |\n\n"
            "**Senior Citizen (60–79 years):**\n"
            "| Income Slab         | Tax Rate |\n"
            "|---------------------|----------|\n"
            "| ₹0 – ₹3,00,000      | 0%       |\n"
            "| ₹3L – ₹5L           | 5%       |\n"
            "| ₹5L – ₹10L          | 20%      |\n"
            "| Above ₹10L          | 30%      |\n\n"
            "**Super Senior Citizen (80+ years):**\n"
            "| Income Slab         | Tax Rate |\n"
            "|---------------------|----------|\n"
            "| ₹0 – ₹5,00,000      | 0%       |\n"
            "| ₹5L – ₹10L          | 20%      |\n"
            "| Above ₹10L          | 30%      |\n\n"
            "✅ **Standard Deduction:** ₹50,000\n"
            "✅ **87A Rebate:** ZERO tax if taxable income ≤ ₹5 lakh (max rebate ₹12,500)\n"
            "✅ All Chapter VI-A deductions (80C, 80D, etc.) are available.\n"
            "⚠️ HRA, LTA and other exemptions also apply — reducing taxable income further."
        ),
    },

    # ─── REBATE 87A ─────────────────────────────────────────────────────────
    {
        "id": "rebate_87a",
        "keys": ["rebate", "87a"],
        "phrases": ["tax rebate", "zero tax", "nil tax", "no tax", "7 lakh", "7l"],
        "response": (
            "🎯 **Section 87A — Tax Rebate Explained**\n\n"
            "Section 87A gives you a **rebate (discount) on your final tax** if your income falls below a threshold.\n\n"
            "**New Regime (FY 2025-26 & 2026-27):**\n"
            "• Taxable income ≤ ₹12,00,000 → Full rebate (max ₹60,000) → **ZERO tax!**\n"
            "• Income just above ₹12L → Marginal relief applies (so you don't pay more tax than the extra income earned above ₹12L)\n\n"
            "**New Regime (FY 2024-25):**\n"
            "• Taxable income ≤ ₹7,00,000 → Full rebate (max ₹25,000) → **ZERO tax!**\n\n"
            "**Old Regime (all years):**\n"
            "• Taxable income ≤ ₹5,00,000 → Rebate up to ₹12,500 → **ZERO tax!**\n\n"
            "**Important Note:** The rebate is available to every **resident individual** (salaried, pensioner, freelancer, business). "
            "It is NOT available to NRIs, and it cannot be used against special-rate income such as STCG (111A) or LTCG (112A) on shares.\n\n"
            "💡 With the standard deduction of ₹75,000 in the new regime, a salaried person earning **₹12.75 lakh gross salary** effectively pays ZERO tax!"
        ),
    },

    # ─── SURCHARGE ──────────────────────────────────────────────────────────
    {
        "id": "surcharge",
        "keys": ["surcharge"],
        "phrases": ["high income", "50 lakh", "1 crore", "5 crore"],
        "response": (
            "📈 **Surcharge on Income Tax**\n\n"
            "Surcharge is an **additional tax on your income tax** for high-income earners:\n\n"
            "| Taxable Income      | Surcharge Rate        |\n"
            "|---------------------|-----------------------|\n"
            "| Up to ₹50 lakh      | Nil                   |\n"
            "| ₹50L – ₹1 crore     | 10%                   |\n"
            "| ₹1Cr – ₹2 crore     | 15%                   |\n"
            "| ₹2Cr – ₹5 crore     | 25%                   |\n"
            "| Above ₹5 crore      | 37% (old) / 25% (new) |\n\n"
            "✅ **New Regime cap:** Surcharge is capped at **25%** even above ₹5 crore (no 37% in new regime).\n\n"
            "**Marginal Relief on Surcharge:**\n"
            "To prevent paying MORE tax just because income crossed a threshold, marginal relief ensures "
            "the extra tax+surcharge never exceeds the extra income earned above the threshold.\n\n"
            "🧾 Surcharge is calculated **before** Health & Education Cess (4%)."
        ),
    },

    # ─── CESS ───────────────────────────────────────────────────────────────
    {
        "id": "cess",
        "keys": ["cess"],
        "phrases": ["health and education cess", "4 percent"],
        "response": (
            "🏥 **Health & Education Cess — 4%**\n\n"
            "A cess is a **surcharge-like levy** added to your final income tax + surcharge.\n\n"
            "• Rate: **4%** on (Income Tax + Surcharge)\n"
            "• Applicable: Both old and new regimes, all years\n"
            "• Purpose: Funds health schemes (Ayushman Bharat) and education initiatives\n\n"
            "**Example:**\n"
            "Tax = ₹1,00,000 → Cess = 4% × ₹1,00,000 = **₹4,000**\n"
            "Total payable = ₹1,04,000\n\n"
            "The cess is always the **last step** in the tax calculation:\n"
            "`Total Tax = (Tax after rebate + Surcharge) × 1.04`"
        ),
    },

    # ─── SECTION 80C ────────────────────────────────────────────────────────
    {
        "id": "section_80c",
        "keys": ["80c", "ppf", "elss", "lic", "epf", "nsc", "tuition", "sukanya", "123"],
        "phrases": ["tax saving fd", "life insurance", "deductions list", "80c list", "80c limit"],
        "response": (
            "💰 **Section 80C — Maximum Deduction: ₹1,50,000**\n\n"
            "The most popular tax-saving section! Invest in any of these:\n\n"
            "| Investment / Payment       | Details                              |\n"
            "|----------------------------|--------------------------------------|\n"
            "| **PPF** (Public Provident Fund) | 15-yr lock-in, tax-free returns  |\n"
            "| **ELSS Mutual Funds**      | 3-yr lock-in, market-linked returns  |\n"
            "| **LIC Premium**            | Life insurance premium paid          |\n"
            "| **EPF Contribution**       | Employee share of provident fund      |\n"
            "| **NSC**                    | National Savings Certificate          |\n"
            "| **5-Year Bank/PO FD**      | Tax-saving fixed deposit              |\n"
            "| **Sukanya Samriddhi**      | For girl child (21-yr scheme)        |\n"
            "| **Home Loan Principal**    | Principal repayment of home loan     |\n"
            "| **Children's Tuition Fees**| School/college tuition fees (2 kids) |\n\n"
            "⚠️ **Only in Old Regime** (80C is NOT available in the new regime)\n"
            "ℹ️ Under the new Income-tax Act, 2025 (from FY 2026-27) this deduction is renumbered as **Section 123** — same ₹1.5L limit.\n"
            "💡 **Tip:** ELSS has the shortest lock-in (3 years) among 80C options and also gives market-linked returns!"
        ),
    },

    # ─── SECTION 80D ────────────────────────────────────────────────────────
    {
        "id": "section_80d",
        "keys": ["80d", "mediclaim"],
        "phrases": ["health insurance", "medical insurance", "health policy", "family floater",
                    "health check up", "health checkup", "preventive health"],
        "response": (
            "🏥 **Section 80D — Health Insurance Premium Deduction**\n\n"
            "**For Self & Family (spouse + children):**\n"
            "• Up to **₹25,000** per year\n"
            "• If YOU are a senior citizen (60+): up to **₹50,000**\n\n"
            "**For Parents (additional):**\n"
            "• Up to **₹25,000** extra if parents' premiums are paid\n"
            "• If parents are senior citizens (60+): up to **₹50,000** extra\n\n"
            "**Maximum possible deduction:**\n"
            "• ₹25k (self) + ₹50k (senior parents) = **₹75,000**\n"
            "• ₹50k (if you are senior) + ₹50k (senior parents) = **₹1,00,000**\n\n"
            "✅ Preventive health check-up: Up to **₹5,000** included within the above limits\n"
            "⚠️ **Only in Old Regime** — 80D is not available under the new regime.\n\n"
            "💡 **Tip:** Even if you don't have a policy, paying ₹5,000 for preventive health check-up is deductible!"
        ),
    },

    # ─── HRA ────────────────────────────────────────────────────────────────
    {
        "id": "hra",
        "keys": ["hra", "rent", "rented", "metro"],
        "phrases": ["house rent allowance", "rent allowance", "rent paid", "rent receipts"],
        "response": (
            "🏠 **HRA — House Rent Allowance Exemption**\n\n"
            "HRA exemption is the **lowest of these 3 amounts**:\n\n"
            "1️⃣ Actual HRA received from employer\n"
            "2️⃣ Rent paid − 10% of Basic Salary\n"
            "3️⃣ 50% of Basic Salary in metro cities, OR 40% in other cities\n\n"
            "**Metro cities (50%):**\n"
            "• FY 2025-26 and earlier: Delhi, Mumbai, Chennai, Kolkata\n"
            "• From FY 2026-27 (Income-tax Rules 2026): also **Bengaluru, Hyderabad, Pune, Ahmedabad**\n\n"
            "**Example:**\n"
            "Basic Salary = ₹6L/year, HRA received = ₹2.4L, Rent paid = ₹18,000/month = ₹2.16L/year\n"
            "• Condition 1: ₹2,40,000\n"
            "• Condition 2: ₹2,16,000 − ₹60,000 = ₹1,56,000\n"
            "• Condition 3: 50% × ₹6,00,000 = ₹3,00,000\n"
            "• **Exempt HRA = ₹1,56,000** (the lowest)\n\n"
            "⚠️ **Only in Old Regime** — HRA exemption is NOT available in the new regime.\n"
            "⚠️ You must actually pay rent and have receipts. You cannot claim HRA if you own the house.\n\n"
            "💡 **Tip:** If your annual rent > ₹1 lakh, your landlord's PAN is mandatory."
        ),
    },

    # ─── NPS / 80CCD ────────────────────────────────────────────────────────
    {
        "id": "nps",
        "keys": ["nps", "80ccd", "80ccd1b", "80ccd2", "apy"],
        "phrases": ["national pension", "employer contribution", "atal pension"],
        "response": (
            "🧓 **NPS — National Pension System Tax Benefits**\n\n"
            "NPS offers tax benefits across **three sections**:\n\n"
            "**1. Section 80C (within ₹1.5L limit)**\n"
            "   Your own NPS Tier-I contribution is part of 80C bucket.\n\n"
            "**2. Section 80CCD(1B) — Extra ₹50,000** *(Old Regime only)*\n"
            "   Additional NPS contribution OVER AND ABOVE the 80C limit.\n"
            "   This is an exclusive ₹50,000 extra deduction — very popular for tax saving!\n\n"
            "**3. Section 80CCD(2) — Employer NPS** *(BOTH Regimes ✅)*\n"
            "   Employer's contribution to your NPS is deductible up to:\n"
            "   • **New regime:** 14% of Basic + DA for ALL employees (private sector raised from 10% by Budget 2024)\n"
            "   • **Old regime:** 14% for Government employees, 10% for private sector\n"
            "   It is one of the very few deductions allowed in the new regime!\n\n"
            "**Total maximum NPS tax benefit:**\n"
            "80C (₹1.5L) + 80CCD(1B) (₹50k) = ₹2,00,000 (old regime)\n\n"
            "💡 **Tip:** If your company offers employer NPS matching, opt for it in new regime — it's free tax savings!"
        ),
    },

    # ─── HOME LOAN ──────────────────────────────────────────────────────────
    {
        "id": "home_loan",
        "keys": ["24b", "mortgage", "80eea"],
        "phrases": ["home loan", "housing loan", "self occupied", "affordable housing",
                    "first home", "let out"],
        "response": (
            "🏡 **Home Loan Tax Benefits**\n\n"
            "**Section 24(b) — Interest on Self-Occupied Property**\n"
            "• Deduction on interest paid: up to **₹2,00,000** per year\n"
            "• Only for self-occupied property (where you live)\n"
            "• For let-out property: no limit (but set-off rules apply)\n"
            "• ⚠️ Old Regime only\n\n"
            "**Section 80C — Principal Repayment**\n"
            "• Home loan principal (EMI principal portion) within the ₹1.5L 80C limit\n"
            "• ⚠️ Old Regime only\n\n"
            "**Section 80EEA — Affordable Housing (Extra ₹1,50,000)**\n"
            "• ADDITIONAL interest deduction over Section 24(b)\n"
            "• Conditions: Loan sanctioned between 1 Apr 2019 – 31 Mar 2022\n"
            "• Property stamp duty value ≤ ₹45 lakh\n"
            "• First-time home buyer only\n"
            "• ⚠️ Old Regime only\n\n"
            "**Maximum total deduction on home loan:**\n"
            "24(b): ₹2L + 80EEA: ₹1.5L + 80C principal: part of ₹1.5L = up to **₹5L/year** in deductions!\n\n"
            "💡 **Tip:** For under-construction property, 24(b) interest can be claimed in 5 equal instalments after possession."
        ),
    },

    # ─── TDS ────────────────────────────────────────────────────────────────
    {
        "id": "tds",
        "keys": ["tds", "194a", "194j", "15g", "15h"],
        "phrases": ["tax deducted at source", "deducted at source", "tds refund", "claim tds"],
        "response": (
            "📋 **TDS: Tax Deducted at Source**\n\n"
            "The payer (employer, bank, client, tenant) **cuts tax before paying you** and deposits it with the government in your PAN. "
            "It's an **advance payment** of your tax, not an extra tax.\n\n"
            "| Payment | TDS |\n"
            "|---|---|\n"
            "| Salary | As per your slab (Sec 192) |\n"
            "| Bank FD interest | 10% above ₹50k/yr (₹1L for seniors) |\n"
            "| Professional/freelance fees | 10% (194J) |\n"
            "| Contractor payments | 1% / 2% |\n"
            "| Rent > ₹50k/month (by individuals) | 2% |\n"
            "| Dividends > ₹10,000 | 10% |\n"
            "| No PAN / PAN inoperative | 20% (usually) |\n\n"
            "**How to claim a TDS refund:**\n"
            "1. Check your TDS credit in **Form 26AS / AIS**\n"
            "2. **File your ITR**: the TDS appears pre-filled\n"
            "3. If TDS > your actual tax, the excess is shown as **refund due**\n"
            "4. **E-verify** the return; the refund goes to your pre-validated bank account\n\n"
            "`Net payable = Total tax − TDS − Advance tax` (negative = refund 🎉)\n\n"
            "**Avoid unnecessary TDS:**\n"
            "• Submit **Form 15G** (15H if 60+) to your bank if your total tax is nil\n"
            "• Declare investments to your employer early so salary TDS is right\n"
            "• Apply for a lower-TDS certificate (Sec 197) if your tax is much lower than the TDS"
        ),
    },

    # ─── ADVANCE TAX ────────────────────────────────────────────────────────
    {
        "id": "advance_tax",
        "keys": ["installment", "instalment", "234b", "234c"],
        "phrases": ["advance tax", "quarterly tax", "self assessment tax"],
        "response": (
            "🗓️ **Advance Tax — Pay Tax in Installments**\n\n"
            "If your total tax liability (after TDS) exceeds **₹10,000** in a year, you must pay advance tax in installments:\n\n"
            "| Due Date          | Cumulative % to Pay |\n"
            "|-------------------|---------------------|\n"
            "| 15 June           | 15%                 |\n"
            "| 15 September      | 45%                 |\n"
            "| 15 December       | 75%                 |\n"
            "| 15 March          | 100%                |\n\n"
            "**Who must pay advance tax?**\n"
            "• Salaried employees where employer's TDS falls short\n"
            "• Freelancers, self-employed, business owners\n"
            "• Those with capital gains, rental income, interest income\n\n"
            "**Exception:**\n"
            "• Resident senior citizens (60+) with NO business/profession income are exempt from advance tax\n"
            "• Presumptive income (44AD/44ADA): pay 100% in one instalment by 15 March\n\n"
            "**Penalty for non-payment:**\n"
            "• Section 234B: 1% per month if < 90% advance tax paid by March 31\n"
            "• Section 234C: 1% per month for shortfall at each installment\n\n"
            "💡 **Tip:** Salaried employees typically don't need to worry — employer's TDS covers it!"
        ),
    },

    # ─── ITR DEADLINES ──────────────────────────────────────────────────────
    {
        "id": "itr_deadline",
        "keys": ["deadline", "deadlines", "belated", "revised", "234f", "late", "missed"],
        "phrases": ["due date", "last date", "last day", "date to file", "itr deadline", "filing deadline"],
        "response": (
            "📅 **Last Date to File ITR**\n\n"
            "**FY 2025-26 (AY 2026-27)**, dates as revised by Budget 2026:\n"
            "| Return | Due date |\n"
            "|---|---|\n"
            "| ITR-1 / ITR-2 (salaried, capital gains) | 31 Jul 2026 (passed) |\n"
            "| ITR-3 / ITR-4, no audit (business, freelancers) | 31 Aug 2026 (passed) |\n"
            "| Tax-audit cases | 31 Oct 2026 (passed) |\n"
            "| **Belated return** | **31 Dec 2026** ⏰ |\n"
            "| **Revised return** | **31 Mar 2027** |\n"
            "| Updated return (ITR-U) | up to 4 years after the AY ends |\n\n"
            "**FY 2026-27 (Tax Year 2026-27):** ITR-1/2 by **31 Jul 2027**; ITR-3/4 (no audit) by **31 Aug 2027**.\n\n"
            "**Missed the due date?** File a belated return by **31 Dec 2026**:\n"
            "• Late fee (Sec 234F): ₹1,000 if income ≤ ₹5L, otherwise ₹5,000\n"
            "• Interest (Sec 234A): 1% per month on unpaid tax\n"
            "• ⚠️ A belated return can only use the **new regime**: the old regime must be chosen in a return filed by the due date\n"
            "• Losses (except house property) can't be carried forward\n\n"
            "💡 After filing, **e-verify within 30 days**, or the return is treated as not filed."
        ),
    },

    # ─── WHICH ITR FORM ─────────────────────────────────────────────────────
    {
        "id": "itr_forms",
        "keys": ["sahaj", "sugam", "itr1", "itr2", "itr3", "itr4"],
        "phrases": ["which itr", "which form", "itr form", "itr forms", "itr 1", "itr 2", "itr 3",
                    "itr 4", "form should i file", "form to file"],
        "response": (
            "📝 **Which ITR Form Should I File?**\n\n"
            "| Form | Use it if you have… |\n"
            "|---|---|\n"
            "| **ITR-1 (Sahaj)** | Resident, total income ≤ ₹50L from salary/pension, ONE house property, interest/dividends, LTCG on shares ≤ ₹1.25L |\n"
            "| **ITR-2** | No business income, but capital gains, 2+ houses, income > ₹50L, foreign income/assets, crypto, unlisted shares, director, or NRI |\n"
            "| **ITR-3** | Business/profession income on regular books, F&O or intraday trading, partner in a firm |\n"
            "| **ITR-4 (Sugam)** | Resident with presumptive income (44AD / 44ADA / 44AE), total income ≤ ₹50L |\n\n"
            "**Quick guide:**\n"
            "• Only salary + bank interest → **ITR-1**\n"
            "• Salary + sold shares/mutual funds/property → **ITR-2**\n"
            "• Freelancer/doctor/consultant using 44ADA → **ITR-4**\n"
            "• Trader (F&O/intraday) or business with books → **ITR-3**\n\n"
            "ℹ️ ITR-5/6/7 are for firms, LLPs, companies and trusts, not individuals.\n"
            "💡 The e-filing portal can suggest the form: choose *\"Help me decide which ITR form to file\"*."
        ),
    },

    # ─── HOW TO FILE ITR ONLINE ─────────────────────────────────────────────
    {
        "id": "file_itr_steps",
        "keys": [],
        "phrases": ["file itr", "file my itr", "file income tax return", "file return", "file my return",
                    "how to file", "itr online", "file online", "filing process", "e file"],
        "combos": [[["file", "filing", "submit"], ["how", "steps", "process", "procedure", "online", "guide"]]],
        "response": (
            "🧾 **How to File ITR Online (Salaried Employees)**\n\n"
            "**Before you start:** keep Form 16, Form 26AS, AIS, bank interest certificates and investment proofs ready (ask me *\"documents required for ITR\"*).\n\n"
            "**Steps on incometax.gov.in:**\n"
            "1️⃣ **Log in** with your PAN (user ID) and password\n"
            "2️⃣ Go to **e-File → Income Tax Returns → File Income Tax Return**\n"
            "3️⃣ Select the **Assessment Year** (AY 2026-27 for income of FY 2025-26), mode **Online**, status **Individual**\n"
            "4️⃣ Pick the **ITR form** (ITR-1 for salary + interest; ITR-2 if you have capital gains)\n"
            "5️⃣ Choose your **tax regime**: new is the default; opt for old only if it saves more\n"
            "6️⃣ **Check the pre-filled data**: salary (match with Form 16), interest and dividends (match with AIS), TDS (match with 26AS). Add anything missing\n"
            "7️⃣ Enter **exemptions & deductions** (old regime): HRA, 80C, 80D, home-loan interest…\n"
            "8️⃣ Review the **tax computation**. If tax is due, pay it via **e-Pay Tax** (self-assessment tax) and add the challan\n"
            "9️⃣ **Submit** and **e-verify** (Aadhaar OTP is fastest) within 30 days\n"
            "🔟 Download the **ITR-V acknowledgement** for your records\n\n"
            "💡 Use the SapTax calculator first to see which regime saves more, then pick that regime in step 5."
        ),
    },

    # ─── DOCUMENTS REQUIRED ─────────────────────────────────────────────────
    {
        "id": "itr_documents",
        "keys": ["documents", "document", "checklist", "papers", "proofs"],
        "phrases": ["documents required", "documents needed", "what documents", "documents for itr",
                    "required documents", "documents to file"],
        "response": (
            "📂 **Documents Required for ITR Filing**\n\n"
            "**Basics**\n"
            "• PAN and Aadhaar (they must be linked)\n"
            "• Bank account, **pre-validated** on the portal so refunds can be paid\n\n"
            "**Income & TDS**\n"
            "• **Form 16** from your employer (salary + TDS)\n"
            "• **Form 26AS** and **AIS/TIS** (all TDS, interest, dividends, share trades)\n"
            "• Salary slips (if you changed jobs or have no Form 16)\n"
            "• Interest certificates from banks/post office (savings, FD, RD)\n"
            "• Capital-gains statements from your broker and mutual fund CAS\n"
            "• Rent received + municipal tax paid (if you let out a property)\n"
            "• Form 16A for other TDS (FD interest, professional fees)\n\n"
            "**Deductions (old regime)**\n"
            "• 80C proofs: PPF, ELSS, LIC, tuition fees, home-loan principal\n"
            "• 80D health-insurance premium receipts\n"
            "• Home-loan interest certificate (Section 24b)\n"
            "• Rent receipts + landlord's PAN if rent > ₹1L a year (HRA)\n"
            "• Donation receipts with the trust's 80G details\n\n"
            "**Others, if applicable**\n"
            "• Foreign assets/income details, crypto trade statements, last year's ITR (for carried-forward losses)\n\n"
            "ℹ️ You don't upload these with the return. Keep them safe; the department may ask for them later."
        ),
    },

    # ─── STANDARD DEDUCTION ─────────────────────────────────────────────────
    {
        "id": "standard_deduction",
        "keys": [],
        "phrases": ["standard deduction", "flat deduction", "75000 deduction", "75k deduction"],
        "response": (
            "📌 **Standard Deduction**\n\n"
            "A flat deduction from your salary/pension income — **no bills or proof required!**\n\n"
            "| Regime      | Standard Deduction |\n"
            "|-------------|-------------------|\n"
            "| New Regime  | **₹75,000**       |\n"
            "| Old Regime  | **₹50,000**       |\n\n"
            "• Applicable to salaried employees AND pensioners.\n"
            "• Introduced in Budget 2018 (old regime), extended to new regime in Budget 2023.\n"
            "• Raised to ₹75,000 for new regime from FY 2024-25 onwards (Budget 2024).\n\n"
            "**Effective in practice:**\n"
            "A salaried person earning ₹12.75L under new regime:\n"
            "₹12,75,000 − ₹75,000 = **₹12,00,000 taxable income** → 87A rebate → **ZERO tax!** 🎉"
        ),
    },

    # ─── REGIME COMPARISON / WHICH IS BETTER ────────────────────────────────
    {
        "id": "regime_comparison",
        "keys": ["better", "beneficial", "choose", "compare", "comparison", "switch", "vs", "versus"],
        "phrases": ["which regime", "old vs new", "new vs old", "old or new", "new or old",
                    "which is better", "break even", "opt out"],
        "response": lambda: _regime_comparison_response(),
    },

    # ─── CAPITAL GAINS ──────────────────────────────────────────────────────
    {
        "id": "capital_gains",
        "keys": ["stcg", "ltcg", "stocks", "shares", "equity", "112a", "111a"],
        "phrases": ["capital gain", "capital gains", "mutual fund", "mutual funds",
                    "property sale", "sell property", "sell shares", "selling property", "indexation"],
        "response": (
            "📈 **Capital Gains Tax in India**\n\n"
            "**Equity & Equity Mutual Funds:**\n"
            "| Type                          | Holding Period | Tax Rate |\n"
            "|-------------------------------|----------------|----------|\n"
            "| STCG (Short Term Capital Gain) | ≤ 1 year      | **20%**  |\n"
            "| LTCG (Long Term Capital Gain)  | > 1 year      | **12.5%** (above ₹1.25L exemption)|\n\n"
            "**Mutual funds:**\n"
            "• Equity funds (≥65% equity): same as shares above\n"
            "• Debt funds bought on/after 1 Apr 2023: **slab rate always**, whatever the holding period\n"
            "• Gold / international funds: 12.5% after 24 months (listed ETFs: 12 months), else slab rate\n\n"
            "**Real Estate / Property:**\n"
            "| Type | Holding Period | Tax Rate |\n"
            "|------|----------------|----------|\n"
            "| STCG | ≤ 2 years      | As per slab |\n"
            "| LTCG | > 2 years      | **12.5% without indexation** |\n\n"
            "ℹ️ For land/building bought **before 23 July 2024**, resident individuals may instead pay 20% with indexation, whichever is lower.\n\n"
            "**LTCG Exemption on Equity:**\n"
            "• First ₹1,25,000 of LTCG from equity is **tax-free** every year!\n\n"
            "**Note:** The 87A rebate cannot be used against STCG (111A) or LTCG (112A) on shares, so this tax is payable even if your total income is under ₹12L.\n\n"
            "💡 **Tip:** Book up to ₹1.25L of long-term equity gains every year and reinvest; this is called **tax-gain harvesting**."
        ),
    },

    # ─── SENIOR CITIZEN ─────────────────────────────────────────────────────
    {
        "id": "senior_citizen",
        "keys": ["senior", "seniors", "retired", "retirement", "pensioner", "pension", "194p", "12bba"],
        "phrases": ["senior citizen", "super senior", "age 60", "above 60", "above 75", "above 80"],
        "response": (
            "👴👵 **Senior Citizen Tax Benefits**\n\n"
            "**Senior Citizens (Age 60–79) — Old Regime:**\n"
            "• Basic exemption limit: **₹3,00,000** (vs ₹2.5L for others)\n"
            "• 87A rebate up to ₹12,500 if income ≤ ₹5L\n"
            "• 80D: Health insurance up to ₹50,000 (self/family)\n"
            "• 80TTB: **₹50,000** deduction on interest (FD/savings/RD)\n"
            "• TDS on bank interest only above **₹1,00,000**/year per bank (from FY 2025-26)\n\n"
            "**Super Senior Citizens (Age 80+) — Old Regime:**\n"
            "• Basic exemption limit: **₹5,00,000** (no tax up to ₹5L)\n"
            "• Old regime 87A rebate up to ₹12,500 also applies if income ≤ ₹5L\n\n"
            "**New Regime — Same for ALL ages:**\n"
            "• No age-based variation in slabs or exemption limits\n"
            "• Same 87A rebate: ZERO tax up to ₹12L taxable income\n\n"
            "**Special for Senior Citizens:**\n"
            "✅ No advance tax for resident seniors (60+) without business/professional income\n"
            "✅ Section 194P: Seniors **aged 75+** with only pension + interest from the same bank can give Form 12BBA; "
            "the bank computes and deducts the full tax and **no ITR is needed**\n\n"
            "💡 **Tip:** Compare both regimes: with ₹12L tax-free in the new regime, many seniors now pay less there even after losing 80TTB/80D."
        ),
    },

    # ─── LTA ────────────────────────────────────────────────────────────────
    {
        "id": "lta",
        "keys": ["lta", "ltc"],
        "phrases": ["leave travel", "travel allowance", "travel reimbursement"],
        "response": (
            "✈️ **LTA — Leave Travel Allowance**\n\n"
            "LTA is an allowance given by employers for travel expenses within India.\n\n"
            "**Exemption Rules:**\n"
            "• Covers actual **travel cost** (air/rail/bus) of you and family\n"
            "• Claimable **twice in a block of 4 calendar years** (current block: 2026–2029)\n"
            "• Only for travel within India — international travel NOT covered\n"
            "• Economy class airfare or AC First class rail fare is the maximum\n\n"
            "**What is NOT covered:**\n"
            "• Hotel stays, food, sightseeing\n"
            "• Travel outside India\n\n"
            "⚠️ **Old Regime only** — LTA is NOT exempt under the new regime.\n\n"
            "💡 **Tip:** Carry all boarding passes, tickets, and bills as proof for LTA claims."
        ),
    },

    # ─── 80TTA / 80TTB ──────────────────────────────────────────────────────
    {
        "id": "savings_interest",
        "keys": ["80tta", "80ttb"],
        "phrases": ["savings interest", "savings account", "fd interest", "bank interest",
                    "interest income", "interest on savings", "post office interest", "fixed deposit"],
        "response": (
            "🏦 **Section 80TTA & 80TTB — Interest Deductions**\n\n"
            "**Section 80TTA** (for non-senior citizens):\n"
            "• Deduction on **savings account interest only**\n"
            "• Maximum: **₹10,000** per year\n"
            "• Not applicable for FD interest\n\n"
            "**Section 80TTB** (for senior citizens — 60+):\n"
            "• Deduction on ALL interest income (savings + FD + RD + post office)\n"
            "• Maximum: **₹50,000** per year\n"
            "• (Budget 2025 raised the senior **TDS threshold** on interest to ₹1L, not this deduction)\n\n"
            "⚠️ **Old Regime only** — not available in new regime.\n\n"
            "💡 **Tip:** Run both regimes in the SapTax calculator; the ₹50k 80TTB benefit is often smaller than the new regime's lower rates."
        ),
    },

    # ─── 80G DONATIONS ──────────────────────────────────────────────────────
    {
        "id": "donations_80g",
        "keys": ["80g", "donation", "donations", "donate", "charity", "charitable"],
        "phrases": ["pm cares", "pm relief"],
        "response": (
            "🤝 **Section 80G — Donations Tax Deduction**\n\n"
            "Donations to approved charitable organizations are deductible.\n\n"
            "**100% Deduction (No Limit):**\n"
            "• PM National Relief Fund (PMNRF)\n"
            "• PM CARES Fund\n"
            "• National Defence Fund\n"
            "• National Foundation for Communal Harmony\n\n"
            "**50% Deduction (subject to 10% of Gross Adjusted Income cap):**\n"
            "• Most charitable trusts, temples, religious institutions\n\n"
            "**How to claim:**\n"
            "1. Donate to an 80G-approved organization (get the 80G certificate)\n"
            "2. Enter total amount in the SapTax '80G donations' field\n"
            "3. The tool applies the deduction at face value — you are responsible for eligibility\n\n"
            "⚠️ **Old Regime only** — 80G is NOT available under the new regime.\n"
            "⚠️ Cash donations above ₹2,000 are NOT deductible — use online/cheque payment!"
        ),
    },

    # ─── TAX ON SALARY INCOME ───────────────────────────────────────────────
    {
        "id": "salary_tax",
        "keys": ["salaried"],
        "phrases": ["tax on salary", "salary tax", "income tax calculation", "how is tax calculated",
                    "how tax is calculated", "calculation steps", "calculate income tax", "how to calculate"],
        "response": lambda: _salary_tax_response(),
    },

    # ─── FORM 16 ────────────────────────────────────────────────────────────
    {
        "id": "form16",
        "keys": ["form16"],
        "phrases": ["form 16", "tds certificate"],
        "response": (
            "📄 **Form 16: How to Get It and Read It**\n\n"
            "Form 16 is the **TDS certificate on your salary**, issued by your employer by **15 June** after the year ends.\n\n"
            "**How to download:** get it from your employer (HR/payroll portal or email). Only the employer can generate it "
            "on TRACES, not you. No Form 16? Use your salary slips + **Form 26AS/AIS** instead.\n\n"
            "**Part A**: employer's TAN, your PAN, and **TDS deducted & deposited each quarter**. "
            "👉 It must match the TDS in your Form 26AS.\n\n"
            "**Part B**: how your tax was worked out:\n"
            "• Gross salary: 17(1) salary, 17(2) perquisites, 17(3) profits in lieu of salary\n"
            "• Exemptions u/s 10 (HRA, LTA…), old regime only\n"
            "• Standard deduction 16(ia) and professional tax 16(iii)\n"
            "• Income under 'Salaries' + other income you declared to the employer\n"
            "• Chapter VI-A deductions (80C, 80D, 80CCD…)\n"
            "• Taxable income → tax → 87A rebate → cess → relief u/s 89 → **net tax / TDS**\n"
            "• Whether you opted out of the new regime (Sec 115BAC)\n\n"
            "**Changed jobs?** You'll get one Form 16 from each employer; add the salaries in your ITR, because each employer "
            "gave you the standard deduction and basic slab separately, so tax may be due.\n\n"
            "💡 Form 16 shows only what you declared at work. Bank interest, capital gains and rent must still be added in your ITR."
        ),
    },

    # ─── MARGINAL RELIEF ────────────────────────────────────────────────────
    {
        "id": "marginal_relief",
        "keys": ["marginal"],
        "phrases": ["just above", "slightly above"],
        "response": (
            "⚖️ **Marginal Relief — Explained Simply**\n\n"
            "Marginal relief ensures that you don't end up paying **MORE tax than the extra income** you earn above a threshold.\n\n"
            "**Example (New Regime FY 2025-26):**\n"
            "• At ₹12,00,000: Tax = 87A rebate applies → ZERO tax\n"
            "• At ₹12,10,000: Without marginal relief → Tax could be ₹10,000+\n"
            "• WITH marginal relief: Tax = ₹12,10,000 − ₹12,00,000 = **₹10,000** (+4% cess = ₹10,400)\n\n"
            "This applies at **two places** in tax calculation:\n\n"
            "1. **87A Rebate Marginal Relief:** For income just above ₹12L (new regime only; the old regime has no such relief at ₹5L)\n\n"
            "2. **Surcharge Marginal Relief:** For income just above ₹50L, ₹1Cr, ₹2Cr, ₹5Cr thresholds\n\n"
            "💡 SapTax calculator automatically applies marginal relief — no manual calculation needed!"
        ),
    },

    # ─── TAX REFUND ─────────────────────────────────────────────────────────
    {
        "id": "refund",
        "keys": ["refund", "refunds"],
        "phrases": ["get back", "money back", "refund status", "check refund"],
        "response": (
            "💸 **How to Check Your Income Tax Refund Status**\n\n"
            "**On the e-filing portal:**\n"
            "1. Log in at incometax.gov.in\n"
            "2. **e-File → Income Tax Returns → View Filed Returns**\n"
            "3. The timeline for each year shows: Filed → Verified → **Processed** → **Refund issued** (with date, amount and mode)\n\n"
            "Refunds usually arrive within **2–6 weeks after e-verification**, credited straight to your pre-validated bank account.\n\n"
            "**Refund delayed? Common reasons:**\n"
            "• Return not **e-verified** yet\n"
            "• Bank account not **pre-validated** (Profile → My Bank Account), or the name doesn't match PAN\n"
            "• **PAN not linked to Aadhaar** (refunds are blocked)\n"
            "• Income in your return doesn't match **AIS/26AS** → check Pending Actions for a notice\n"
            "• An old tax demand was **adjusted** against the refund (Sec 245 intimation)\n\n"
            "**Refund failed?** Fix the bank details, then use **Services → Refund Reissue**.\n"
            "💰 Delayed refunds earn **interest of 0.5% per month** (Sec 244A).\n"
            "📞 Helpdesk: 1800 103 0025"
        ),
    },

    # ─── USING SAPTAX CALCULATOR ─────────────────────────────────────────────
    {
        "id": "using_saptax",
        "keys": ["saptax", "calculator", "forecast"],
        "phrases": ["how to use", "how does this work", "calculate my tax", "income tax calculator",
                    "tax calculator", "use this app"],
        "response": (
            "🧮 **How to Use the SapTax Calculator**\n\n"
            "Tap **🧮 Calculator** in the bottom bar, then:\n\n"
            "**Step 1:** Choose your **Financial Year** (FY 2026-27, 2025-26, or 2024-25)\n\n"
            "**Step 2:** Select regime — **Both** to compare, **Old** or **New** for one\n\n"
            "**Step 3:** Enter your **Age** (affects senior citizen benefits in old regime)\n\n"
            "**Step 4:** Enter your **Annual Gross Salary** (before any deductions)\n\n"
            "**Step 5 (Optional):** Add other income: rent, business, interest, and **capital gains** (equity STCG/LTCG are taxed at their special 20% / 12.5% rates)\n\n"
            "**Step 6:** Enter **Exemptions** (old regime only) — HRA, LTA\n\n"
            "**Step 7:** Enter **Deductions** — 80C, 80D, home loan interest, NPS\n\n"
            "**Step 8:** Enter **TDS Paid** (from Form 16 / Form 26AS)\n\n"
            "**Step 9:** Click **Calculate Tax** → See instant results!\n\n"
            "📊 The results show:\n"
            "• Slab-wise tax breakdown\n"
            "• Surcharge and cess\n"
            "• 87A rebate applied\n"
            "• Net payable OR refund amount\n"
            "• Regime recommendation 🏆\n\n"
            "✨ Click **Forecast Tax** to see your tax trajectory for up to 15 years!\n\n"
            "💬 Or just ask me: *\"How much tax on 18 lakh salary?\"* for a quick estimate."
        ),
    },

    # ─── FINANCIAL YEAR vs ASSESSMENT YEAR ──────────────────────────────────
    {
        "id": "fy_ay",
        "keys": ["fy", "ay"],
        "phrases": ["assessment year", "financial year", "previous year", "which year"],
        "response": (
            "📅 **Financial Year (FY) vs Assessment Year (AY)**\n\n"
            "**Financial Year (FY)** = the year you EARN the income\n"
            "(April 1 of Year X → March 31 of Year X+1)\n\n"
            "**Assessment Year (AY)** = the year you FILE the tax return for the previous FY\n"
            "(always FY + 1 year)\n\n"
            "| Financial Year | Assessment Year | File ITR By |\n"
            "|----------------|-----------------|-------------|\n"
            "| FY 2024-25     | AY 2025-26      | Sep 2025 (extended) |\n"
            "| FY 2025-26     | AY 2026-27      | Jul 31, 2026 (Aug 31 for ITR-3/4) |\n"
            "| FY 2026-27     | Tax Year 2026-27 | Jul 31, 2027 (Aug 31 for ITR-3/4) |\n\n"
            "🆕 **From 1 April 2026** the Income-tax Act, 2025 replaces the 1961 Act and drops the FY/AY split: "
            "income earned Apr 2026–Mar 2027 is simply **\"Tax Year 2026-27\"**.\n\n"
            "💡 **Simple rule:** If you earned money between Apr 2025 – Mar 2026, that's FY 2025-26, and you file taxes for it (AY 2026-27) by July 2026."
        ),
    },

    # ─── 12 LAKH ZERO TAX ───────────────────────────────────────────────────
    {
        "id": "twelve_lakh",
        "keys": ["zero", "free", "12l", "1200000", "1275000"],
        "phrases": ["12 lakh", "12 lakhs", "12 lac", "12.75 lakh", "twelve lakh", "no tax up to 12"],
        "response": (
            "🎉 **Zero Tax on ₹12 Lakh Income — How?**\n\n"
            "Under the **New Regime in FY 2025-26 / 2026-27:**\n\n"
            "If your **taxable income ≤ ₹12,00,000** → Section 87A rebate (₹60,000) makes your tax = **ZERO!**\n\n"
            "**For salaried employees:**\n"
            "Gross Salary = ₹12,75,000\n"
            "Less: Standard Deduction = ₹75,000\n"
            "**Taxable Income = ₹12,00,000** → 87A rebate → **ZERO TAX!** 🎉\n\n"
            "So a salaried person earning up to **₹12.75 lakh** pays absolutely ZERO income tax!\n\n"
            "**But wait — does it apply to everyone?**\n"
            "• ✅ Salaried income → Yes!\n"
            "• ✅ Freelancers/business owners → Yes, if taxable income ≤ ₹12L (but NO ₹75k standard deduction, so the limit is ₹12L, not ₹12.75L)\n"
            "• ⚠️ STCG/LTCG on shares → taxed separately; the rebate does not cover them\n\n"
            "**What if taxable income is ₹12.01 lakh?**\n"
            "Marginal relief kicks in — you pay only ₹1,000 (the excess above ₹12L) + 4% cess = ₹1,040, not ₹60,150!"
        ),
    },

    # ─── FREELANCER / BUSINESS INCOME ───────────────────────────────────────
    {
        "id": "freelancer",
        "keys": ["freelancer", "freelancers", "freelance", "freelancing", "consultant", "44ada", "44ad", "presumptive"],
        "phrases": ["self employed", "business income", "professional income", "small business"],
        "response": (
            "💻 **Tax for Freelancers & Self-Employed Professionals**\n\n"
            "**Section 44ADA — Presumptive Taxation for Professionals**\n"
            "If your gross receipts are ≤ ₹75 lakh/year (extended from ₹50L in Budget 2023):\n"
            "• You can declare **50% of receipts as profit** (without maintaining detailed books)\n"
            "• Only applicable for specified professions: doctors, lawyers, CAs, architects, engineers, consultants\n\n"
            "**Section 44AD — Presumptive for Small Businesses**\n"
            "• Gross turnover ≤ ₹3 crore (cash transactions < 5% of total)\n"
            "• Declare 8% of turnover as profit (6% if digital receipts)\n\n"
            "**Advance Tax for Freelancers:**\n"
            "• 44AD/44ADA: pay 100% in one instalment by 15 March\n"
            "• Others: 15 Jun / 15 Sep / 15 Dec / 15 Mar instalments\n\n"
            "**ITR due date:** ITR-3/ITR-4 non-audit cases now **31 August** (Budget 2026)\n\n"
            "**TDS for Freelancers:**\n"
            "• Clients deduct TDS @10% on professional fees (Section 194J)\n"
            "• Check Form 26AS to ensure TDS is credited\n\n"
            "**Deductions available:** Business expenses, depreciation, 80C, 80D, etc. (old regime)\n\n"
            "💡 **Tip:** Freelancers can opt for the new regime to enjoy lower rates without maintaining detailed expense records."
        ),
    },

    # ─── NEW INCOME-TAX ACT, 2025 ───────────────────────────────────────────
    {
        "id": "new_tax_act",
        "keys": [],
        "phrases": ["new income tax act", "income tax act 2025", "new tax law", "new act",
                    "tax year", "1961 act", "new law", "section numbers", "renumbered"],
        "response": (
            "🆕 **Income-tax Act, 2025: in force from 1 April 2026**\n\n"
            "The 1961 Act has been replaced by a shorter, simpler law. What it means for you:\n\n"
            "• **Tax rates & slabs: unchanged.** Budget 2026 kept FY 2025-26 slabs for 2026-27\n"
            "• **₹12 lakh zero-tax (87A rebate) & ₹75k standard deduction: unchanged**\n"
            "• **\"Tax Year\"** replaces the FY/AY split: income from Apr 2026 to Mar 2027 = Tax Year 2026-27\n"
            "• **Section numbers changed**, e.g. old **80C → new Section 123** (same ₹1.5L limit)\n"
            "• **HRA:** 50% metro limit now also for Bengaluru, Hyderabad, Pune & Ahmedabad\n\n"
            "**Which law applies?**\n"
            "• Income up to 31 Mar 2026 (FY 2025-26, filed in 2026) → **old 1961 Act**\n"
            "• Income from 1 Apr 2026 (Tax Year 2026-27, filed in 2027) → **new 2025 Act**\n\n"
            "💡 SapTax already uses the correct slabs for both years."
        ),
    },

    # ─── TAX-FREE INCOME ────────────────────────────────────────────────────
    {
        "id": "tax_free_income",
        "keys": ["exempt", "nontaxable"],
        "phrases": ["tax free", "how much income", "income is tax free", "exempt income", "non taxable",
                    "basic exemption", "no tax up to", "not taxable", "tax exempt"],
        "response": (
            "🆓 **How Much Income Is Tax-Free in India?**\n\n"
            "| Regime / year | No tax if taxable income ≤ | Salaried (with std. deduction) |\n"
            "|---|---|---|\n"
            "| New, FY 2025-26 & 2026-27 | **₹12,00,000** | **₹12,75,000** |\n"
            "| New, FY 2024-25 | ₹7,00,000 | ₹7,75,000 |\n"
            "| Old (all years) | ₹5,00,000 | ₹5,50,000 + deductions |\n\n"
            "The zero tax comes from the **Section 87A rebate**. Above the limit, tax is due from the first rupee "
            "(the new regime gives marginal relief just above ₹12L). The rebate does **not** cover tax on share/MF "
            "capital gains (20% / 12.5%) or crypto (30%).\n\n"
            "**Basic exemption limit** (income below which you needn't file):\n"
            "• New regime: ₹4L (₹3L in FY 2024-25)\n"
            "• Old regime: ₹2.5L · ₹3L at 60+ · ₹5L at 80+\n\n"
            "**Always tax-free, in both regimes:**\n"
            "• PPF and Sukanya Samriddhi interest & maturity\n"
            "• EPF withdrawal after 5 years (interest on own contribution above ₹2.5L/yr is taxable)\n"
            "• Long-term gains on shares/equity MFs up to **₹1.25L** a year\n"
            "• Gratuity up to ₹20L; leave encashment at retirement up to ₹25L; VRS up to ₹5L\n"
            "• Gifts from relatives (from others: up to ₹50,000 a year in total)\n"
            "• Life-insurance maturity meeting Sec 10(10D) conditions\n"
            "• Agricultural income\n\n"
            "⚠️ Even when your tax is zero, you must **file an ITR** if income exceeds the basic exemption limit."
        ),
    },

    # ─── BEST 80C INVESTMENTS ───────────────────────────────────────────────
    {
        "id": "best_80c",
        "keys": [],
        "phrases": ["best tax saving", "best investment", "best investments", "which investment",
                    "tax saving investments", "tax saving options", "best 80c", "where to invest",
                    "good investment", "tax saving scheme", "tax saving schemes"],
        "response": (
            "🏆 **Popular Tax-Saving Investments under 80C** (limit ₹1.5L, old regime)\n\n"
            "| Option | Lock-in | Returns* | Risk | Returns taxed? |\n"
            "|---|---|---|---|---|\n"
            "| **ELSS mutual funds** | 3 yrs (shortest) | Market-linked | High | LTCG 12.5% above ₹1.25L |\n"
            "| **PPF** | 15 yrs | ~7.1% (govt-set) | None | Tax-free |\n"
            "| **Sukanya Samriddhi** | Till daughter is 21 | ~8.2% | None | Tax-free |\n"
            "| **NPS** (+₹50k extra u/s 80CCD(1B)) | Till 60 | Market-linked | Medium | 60% lump sum tax-free |\n"
            "| **EPF / VPF** | Till retirement | ~8.25% | None | Tax-free (limits apply) |\n"
            "| **SCSS** (60+) | 5 yrs | ~8.2% | None | Interest taxable |\n"
            "| **NSC** | 5 yrs | ~7.7% | None | Interest taxable |\n"
            "| **Tax-saver FD** | 5 yrs | ~6–7% | Low | Interest taxable |\n"
            "| **Life insurance premium** | Policy term | Low | Low | Maturity exempt if 10(10D) met |\n\n"
            "*Small-savings rates are reset every quarter; check the latest before investing.\n\n"
            "**Matching options to goals:**\n"
            "• Wealth growth, can handle volatility → ELSS\n"
            "• Guaranteed, tax-free, long term → PPF (or Sukanya for a daughter)\n"
            "• Retirement → NPS, which also gives the extra ₹50,000 deduction\n"
            "• Already covered: EPF, tuition fees and home-loan principal count towards the ₹1.5L too\n\n"
            "⚠️ 80C saves tax **only in the old regime**. Check the SapTax calculator first: if the new regime wins for you, "
            "invest for your goals, not for 80C.\n"
            "ℹ️ General information, not personal investment advice."
        ),
    },

    # ─── SAVE TAX IN NEW REGIME ─────────────────────────────────────────────
    {
        "id": "save_new_regime",
        "keys": [],
        "phrases": ["deductions in new regime", "new regime deductions", "deductions allowed in new regime",
                    "save tax in new regime", "save tax under new regime", "new regime", "new tax regime"],
        "combos": [[["save", "saving", "reduce", "lower", "deduction", "deductions", "exemption",
                     "exemptions", "allowed", "benefit", "benefits", "claim"], ["new"]]],
        "response": (
            "💡 **How to Save Tax under the New Regime**\n\n"
            "Most deductions (80C, 80D, HRA, LTA, home-loan interest on your own home) are **not** allowed here. What still works:\n\n"
            "1️⃣ **Standard deduction ₹75,000**: automatic for salary and pension\n"
            "2️⃣ **Employer NPS, Sec 80CCD(2)**: up to **14% of Basic + DA**. Ask HR to move part of your CTC into employer NPS; "
            "e.g. Basic ₹8L → up to ₹1.12L tax-free\n"
            "3️⃣ **Stay at or below ₹12L taxable income**: the 87A rebate makes your tax **zero** (₹12.75L for salaried). "
            "Employer NPS is the easiest way to get below the line\n"
            "4️⃣ **Family pension**: deduction of ⅓ or ₹25,000, whichever is lower\n"
            "5️⃣ **Agniveer Corpus Fund (80CCH)**: fully deductible\n"
            "6️⃣ **Let-out property**: home-loan interest is deductible against the rent (a loss can't be set off)\n"
            "7️⃣ **Exempt income stays exempt**: PPF/SSY interest, EPF, gratuity, leave encashment, VRS, life-insurance maturity\n"
            "8️⃣ **Harvest equity gains**: book up to ₹1.25L of long-term gains every year tax-free\n"
            "9️⃣ **Official reimbursements**: travel on tour/transfer, daily allowance and conveyance for official work are not taxable\n\n"
            "⚖️ Have big HRA + 80C + home-loan claims? Compare both regimes in the **SapTax Calculator**: the old regime may still win."
        ),
    },

    # ─── E-FILING PORTAL LOGIN ──────────────────────────────────────────────
    {
        "id": "efiling_login",
        "keys": ["login", "portal", "password", "register", "registration", "signup", "website"],
        "phrases": ["e filing portal", "efiling portal", "income tax portal", "log in", "sign in",
                    "forgot password", "incometax gov in", "income tax website"],
        "response": (
            "🔐 **Income Tax e-Filing Portal Login**\n\n"
            "**Official site:** [incometax.gov.in](https://eportal.incometax.gov.in/iec/foservices/#/login). "
            "Use only this domain, and never share OTPs.\n\n"
            "**To log in:**\n"
            "1. Click **Login** and enter your **PAN** as the User ID (Aadhaar also works if linked)\n"
            "2. Confirm your **secure access message**, then enter your password\n"
            "3. Or log in without a password using **Aadhaar OTP** or your bank's **net banking**\n\n"
            "**First time? Register:**\n"
            "1. Click **Register → Taxpayer** and enter your PAN\n"
            "2. Fill in your details and verify the OTPs sent to your mobile and email\n"
            "3. Set a password and secure access message\n\n"
            "**Forgot password?** Click **Forgot Password** and reset it with Aadhaar OTP, an OTP to your registered mobile, net banking or DSC.\n\n"
            "📞 **e-Filing helpdesk:** 1800 103 0025 / 1800 419 0025"
        ),
    },

    # ─── DOWNLOAD 26AS / AIS ────────────────────────────────────────────────
    {
        "id": "download_26as_ais",
        "keys": ["tis"],
        "phrases": ["download 26as", "download ais", "form 26as", "annual information statement",
                    "taxpayer information summary", "view 26as", "check ais"],
        "combos": [[["download", "get", "view", "see", "check", "access", "open", "password"],
                    ["26as", "ais", "tis"]]],
        "response": (
            "📥 **How to Download Form 26AS and AIS**\n\n"
            "**Form 26AS** (TDS/TCS and tax paid):\n"
            "1. Log in at incometax.gov.in\n"
            "2. **e-File → Income Tax Returns → View Form 26AS**, then **Confirm** (you're taken to TRACES)\n"
            "3. Tick the box, click **Proceed**, then **View Tax Credit (Form 26AS)**\n"
            "4. Choose the **Assessment Year**, view as HTML, and **Export as PDF**\n"
            "🔑 PDF password: your **date of birth** as DDMMYYYY (e.g. 01011990)\n\n"
            "**AIS** (Annual Information Statement: salary, interest, dividends, share/MF trades, rent and more):\n"
            "1. Log in and click **AIS** in the top menu, then **Proceed**\n"
            "2. Open the **AIS** tab and pick the **financial year**\n"
            "3. Click **Download** (PDF or JSON). **TIS** is the one-page summary next to it\n"
            "🔑 PDF password: **PAN in lowercase + DOB** (e.g. abcde1234f01011990)\n\n"
            "💡 Spotted a wrong or duplicate entry in AIS? Use **Optional → Submit feedback** in AIS before you file. "
            "You can also use the **AIS for Taxpayer** mobile app."
        ),
    },

    # ─── ITR-V / E-VERIFY ───────────────────────────────────────────────────
    {
        "id": "itr_v",
        "keys": ["itrv", "acknowledgement", "acknowledgment", "everify"],
        "phrases": ["itr v", "download itr", "itr receipt", "itr acknowledgement", "e verify", "verify itr",
                    "verify return", "verify my return"],
        "response": (
            "🧾 **Download ITR-V (Acknowledgement) & e-Verify**\n\n"
            "**Download ITR-V:**\n"
            "1. Log in at incometax.gov.in\n"
            "2. **e-File → Income Tax Returns → View Filed Returns**\n"
            "3. Find the Assessment Year and click **Download Receipt** (ITR-V / acknowledgement)\n"
            "🔑 PDF password: **PAN in lowercase + date of birth** (DDMMYYYY), e.g. abcde1234f01011990\n"
            "📧 It is also emailed to your registered email after filing.\n\n"
            "**e-Verify within 30 days of filing** (otherwise the return is invalid):\n"
            "• **e-File → Income Tax Returns → e-Verify ITR**\n"
            "• Options: **Aadhaar OTP** (fastest), net banking, or EVC through a pre-validated bank or demat account\n\n"
            "**Can't e-verify?** Sign the ITR-V and send it by speed post within 30 days to: "
            "*Centralized Processing Centre, Income Tax Department, Bengaluru – 560500*."
        ),
    },

    # ─── PAN–AADHAAR LINK ───────────────────────────────────────────────────
    {
        "id": "pan_aadhaar",
        "keys": ["inoperative", "aadhaar", "aadhar", "uidpan"],
        "phrases": ["link pan", "pan aadhaar", "pan aadhar", "link aadhaar", "link aadhar", "link status",
                    "pan inoperative", "pan link"],
        "combos": [[["pan"], ["aadhaar", "aadhar", "link", "linking", "linked"]]],
        "response": (
            "🔗 **PAN–Aadhaar Linking**\n\n"
            "**Check status (no login needed):**\n"
            "incometax.gov.in → **Quick Links → Link Aadhaar Status** → enter PAN and Aadhaar → **View Link Aadhaar Status**\n\n"
            "**Link now:**\n"
            "1. Pay the **₹1,000 fee** first: Quick Links → **e-Pay Tax** (AY as shown, Minor head 500 'Other Receipts')\n"
            "2. Then **Quick Links → Link Aadhaar** → enter PAN + Aadhaar → validate\n"
            "3. Enter your name as on Aadhaar, verify the **OTP**, and submit\n"
            "4. Linking usually shows up within a few working days\n"
            "📱 SMS option: send `UIDPAN <12-digit Aadhaar> <10-digit PAN>` to 567678 or 56161\n\n"
            "**If your PAN is inoperative (not linked):**\n"
            "• No income-tax refunds (and no interest on them)\n"
            "• TDS/TCS deducted at higher rates (usually 20%)\n"
            "• Trouble with banks, mutual funds and other KYC\n\n"
            "**Not required for:** NRIs, non-citizens, people aged 80+, and residents of Assam, Meghalaya and Jammu & Kashmir.\n\n"
            "💡 Name/DOB mismatch? Correct it in Aadhaar or PAN first, then link."
        ),
    },

    # ─── IS IT TAXABLE? FD / FREELANCE / CRYPTO … ───────────────────────────
    {
        "id": "income_taxability",
        "keys": ["taxable", "crypto", "cryptocurrency", "bitcoin", "vda", "nft", "lottery", "winnings",
                 "dividend", "dividends", "gift", "gifts", "gaming"],
        "phrases": ["fd interest", "fixed deposit", "freelance income", "virtual digital asset",
                    "is it taxable", "online gaming"],
        "response": (
            "🔍 **Is This Income Taxable in India?**\n\n"
            "| Income | Taxable? | How it's taxed |\n"
            "|---|---|---|\n"
            "| **FD / RD / savings interest** | ✅ Yes | At your slab rate (\"other sources\"). Bank deducts 10% TDS above ₹50,000 a year (₹1L for seniors) |\n"
            "| **Freelance income** | ✅ Yes | As business/profession income at slab rates; expenses deductible or 44ADA (50% of receipts as profit) |\n"
            "| **Crypto / NFTs (VDA)** | ✅ Yes | **Flat 30%** + cess on gains; only cost is deductible; losses can't be set off; 1% TDS on sales |\n"
            "| **Dividends** | ✅ Yes | At slab rate; 10% TDS above ₹10,000 a year |\n"
            "| **Lottery / online gaming wins** | ✅ Yes | Flat 30% + cess, TDS deducted at source |\n"
            "| **Gifts** | ⚠️ Depends | Relatives/marriage: exempt; others: taxable if total > ₹50,000 a year |\n"
            "| **PPF / EPF / Sukanya interest** | ❌ No | Exempt (EPF limits apply) |\n"
            "| **Agricultural income** | ❌ No | Exempt (used only to decide the rate) |\n\n"
            "**FD interest:** submit **Form 15G** (15H for 60+) if your total tax is nil to avoid TDS. Old regime: 80TTA ₹10k / 80TTB ₹50k (seniors).\n\n"
            "**Freelancers:** pay **advance tax** (by 15 March if using 44ADA), check 10% TDS (194J) in Form 26AS, and file ITR-3 or ITR-4.\n\n"
            "**Crypto:** the 30% tax applies whatever your slab, and the new regime's ₹12L zero-tax rebate does not cover it. Report it in Schedule VDA of ITR-2/ITR-3."
        ),
    },

    # ─── DEFAULT / FALLBACK ──────────────────────────────────────────────────
    {
        "id": "fallback",
        "keys": [],
        "phrases": [],
        "response": (
            "🤔 I'm not sure I fully understood that. I'm specialized in **Indian income tax** topics!\n\n"
            "Here are some things I can help with — just ask:\n\n"
            "💬 **Try asking:**\n"
            "• \"What are the new regime tax slabs?\"\n"
            "• \"How can I save tax?\"\n"
            "• \"What is Section 80C?\"\n"
            "• \"Is ₹12 lakh income tax free?\"\n"
            "• \"Old regime vs new regime — which is better?\"\n"
            "• \"What is TDS and how to claim refund?\"\n"
            "• \"When is the ITR filing deadline?\"\n"
            "• \"How much tax on 18 lakh salary?\"\n\n"
            "You can also use the **SapTax Calculator** above to calculate your exact tax! 😊"
        ),
    },
]


# ---------------------------------------------------------------------------
# Matching Engine
# ---------------------------------------------------------------------------

_SECTION_JOIN = re.compile(r"\b(24|80|87|194|234)\s+(a|b|c|d|e|g|j|p|tta|ttb|ccd|eea|ia)\b")


def _normalize(text: str) -> str:
    """
    Lowercase, drop punctuation, and glue split section numbers so that
    "80 C", "80-c", "Sec. 80C?" and "24(b)" all become "80c" / "24b".
    Digit-grouping commas are removed so "15,00,000" stays one number.
    """
    text = text.lower().replace("₹", " ").replace("rs.", " ")
    text = re.sub(r"(?<=\d),(?=\d)", "", text)          # 15,00,000 -> 1500000
    text = re.sub(r"[^a-z0-9.\s]", " ", text)           # punctuation -> space
    text = re.sub(r"(?<!\d)\.|\.(?!\d)", " ", text)     # keep only decimal points
    text = re.sub(r"\s+", " ", text).strip()
    text = _SECTION_JOIN.sub(r"\1\2", text)
    return text


def _has_phrase(norm_msg: str, phrase: str) -> bool:
    """Whole-word phrase match on normalized text."""
    return f" {_normalize(phrase)} " in f" {norm_msg} "


# Scores: a phrase (or multi-word key) is a strong signal, a single word is weak.
_PHRASE_SCORE = 3
_KEY_SCORE = 1
_COMBO_SCORE = 5


def _score_intent(intent, norm_msg, tokens):
    score = 0
    for phrase in intent.get("phrases", []):
        if _has_phrase(norm_msg, phrase):
            score += _PHRASE_SCORE
    for kw in intent.get("keys", []):
        kw_norm = _normalize(kw)
        if " " in kw_norm:
            if _has_phrase(norm_msg, kw_norm):
                score += _PHRASE_SCORE
        elif kw_norm in tokens:
            score += _KEY_SCORE
    # combos: every group must match (a word or phrase from each) → strong signal
    for combo in intent.get("combos", []):
        if all(any(_has_phrase(norm_msg, w) for w in group) for group in combo):
            score += _COMBO_SCORE
    return score


# ---------------------------------------------------------------------------
# Live tax estimate: "how much tax on 15 lakh salary?"
# ---------------------------------------------------------------------------

_AMOUNT_RE = re.compile(
    r"\b(\d+(?:\.\d+)?)\s*(lakhs?|lacs?|lpa|l|crores?|cr|k|thousand)?\b"
)
_UNIT_MULT = {
    "lakh": 1e5, "lakhs": 1e5, "lac": 1e5, "lacs": 1e5, "lpa": 1e5, "l": 1e5,
    "crore": 1e7, "crores": 1e7, "cr": 1e7, "k": 1e3, "thousand": 1e3,
}
_CALC_TRIGGERS = ("tax on", "tax for", "how much tax", "calculate", "compute",
                  "salary", "ctc", "earn", "earning", "income of", "my income",
                  "package", "lpa", "payable", "tax liability", "estimate")
# These questions are about the rule itself; let the knowledge base answer.
_CALC_BLOCKERS = {"zero", "free", "nil", "rebate", "87a", "exempt", "surcharge"}


def _extract_amount(norm_msg):
    """Return the income amount in rupees mentioned in the message, or None."""
    best = None
    for num, unit in _AMOUNT_RE.findall(norm_msg):
        try:
            value = float(num)
        except ValueError:
            continue
        if unit:
            value *= _UNIT_MULT[unit]
        elif value < 10_000:          # bare small numbers: years, ages, sections
            continue
        if 10_000 <= value <= 1e10:
            best = value if best is None else max(best, value)
    return best


def _detect_fy(norm_msg):
    for fy in ("2024-25", "2025-26", "2026-27"):
        a, b = fy.split("-")
        if f"{a} {b}" in norm_msg or f"{a}{b}" in norm_msg or f"fy{a[2:]}" in norm_msg:
            return fy
    return CURRENT_FY


def _detect_age(norm_msg):
    m = re.search(r"\b(?:age|aged)\s*(\d{2})\b|\b(\d{2})\s*(?:years? old|yrs? old|yo)\b", norm_msg)
    if m:
        return int(m.group(1) or m.group(2))
    if "super senior" in norm_msg:
        return 80
    if "senior" in norm_msg:
        return 60
    return 30


def _inr(x):
    """Indian digit grouping: 1234567 -> 12,34,567."""
    x = int(round(x))
    s = str(abs(x))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        head = re.sub(r"(\d)(?=(\d{2})+$)", r"\1,", head)
        s = head + "," + tail
    return ("-" if x < 0 else "") + "₹" + s


def _tax_estimate(norm_msg):
    """Build a both-regime estimate if the message asks for tax on an amount."""
    if not any(_has_phrase(norm_msg, t) for t in _CALC_TRIGGERS):
        return None
    if _CALC_BLOCKERS & set(norm_msg.split()):
        return None
    income = _extract_amount(norm_msg)
    if income is None:
        return None

    try:
        from tax_engine import compute_tax_components
    except Exception:
        return None

    fy = _detect_fy(norm_msg)
    age = _detect_age(norm_msg)
    is_salary = not any(w in norm_msg.split() for w in ("business", "freelance", "freelancer", "professional"))
    salary = income if is_salary else 0
    ded = {"standard": True}

    old = compute_tax_components(income, "old", age, ded, fy, salary_income=salary)
    new = compute_tax_components(income, "new", age, ded, fy, salary_income=salary)

    if old["final_tax"] < new["final_tax"]:
        better, saving = "Old", new["final_tax"] - old["final_tax"]
    else:
        better, saving = "New", old["final_tax"] - new["final_tax"]

    def row(label, key):
        return f"| {label} | {_inr(old[key])} | {_inr(new[key])} |\n"

    lines = (
        f"🧮 **Quick estimate: {_inr(income)} {'salary' if is_salary else 'income'} · FY {fy}**"
        f"{' · age ' + str(age) if age >= 60 else ''}\n\n"
        "| | Old Regime | New Regime |\n"
        "|---|---|---|\n"
        + row("Deductions", "deductions_allowed")
        + row("Taxable income", "taxable_income")
        + row("Slab tax", "tax_before_rebate")
        + row("87A rebate", "rebate")
        + (row("Surcharge", "surcharge") if (old["surcharge"] or new["surcharge"]) else "")
        + row("Cess (4%)", "cess")
        + row("**Total tax**", "final_tax")
    )
    lines += "\n"
    if saving > 0:
        basis = "with only the standard deduction" if is_salary else "with no deductions claimed"
        lines += f"🏆 **{better} regime saves {_inr(saving)}** {basis}.\n\n"
    else:
        lines += "Both regimes give the same tax here.\n\n"
    if new["marginal_relief_rebate"]:
        lines += "ℹ️ Marginal relief under 87A applied in the new regime.\n"
    lines += (
        "⚠️ Assumes no 80C/80D/HRA/home-loan claims. Those only help the **old regime**, "
        "so enter them in the **SapTax Calculator** for an exact comparison."
    )
    return lines


def get_response(user_message: str) -> str:
    """
    Answer a user message.
      1. "Tax on ₹X" style questions → live estimate using app.py's tax engine.
      2. Otherwise score every intent (phrases > keywords) and return the best.
      3. Greeting only wins when nothing else matched; else fallback.
    """
    norm_msg = _normalize(user_message)
    tokens = set(norm_msg.split())

    estimate = _tax_estimate(norm_msg)
    if estimate:
        return estimate
    return _render(match_intent(user_message))


def match_intent(user_message: str) -> dict:
    """Best-scoring intent (greeting only if nothing else matched; else fallback)."""
    norm_msg = _normalize(user_message)
    tokens = set(norm_msg.split())
    best_score, best = 0, None
    greeting_score = 0
    for intent in INTENTS:
        if intent["id"] == "fallback":
            continue
        score = _score_intent(intent, norm_msg, tokens)
        if intent["id"] == "greeting":
            greeting_score = score
            continue
        if score > best_score:
            best_score, best = score, intent
    if best:
        return best
    return INTENTS_BY_ID["greeting" if greeting_score else "fallback"]


def _render(intent) -> str:
    r = intent["response"]
    return r() if callable(r) else r


# ---------------------------------------------------------------------------
# Live (engine-computed) answers
# ---------------------------------------------------------------------------

def _regime_comparison_response():
    from tax_engine import breakeven_deductions, compute_tax_components
    rows = ""
    for gross in (8_00_000, 10_00_000, 12_75_000, 15_00_000, 20_00_000, 25_00_000, 30_00_000, 50_00_000):
        new_tax = compute_tax_components(gross, "new", 30, {"standard": True}, CURRENT_FY)["final_tax"]
        be = breakeven_deductions(gross, CURRENT_FY)
        need = "Never (new is ₹0)" if be is None else f"> {_inr(be)}"
        rows += f"| {_inr(gross)} | {_inr(new_tax)} | {need} |\n"
    return (
        f"⚖️ **Old vs New Tax Regime: Which Is Better?** (FY {CURRENT_FY}, salaried, age < 60)\n\n"
        "The old regime only wins if your **old-regime-only claims** (HRA, 80C, 80D, home-loan interest, NPS 80CCD(1B), LTA…) "
        "are large enough. The break-even, calculated live:\n\n"
        "| Gross salary | New regime tax | Old wins if claims exceed* |\n"
        "|---|---|---|\n" + rows +
        "\n*Claims beyond the ₹50,000 standard deduction. Both regimes include 4% cess.\n\n"
        "**Choose the new regime if:** your claims are below the break-even, you want no paperwork, or your income is ≤ ₹12.75L (zero tax).\n"
        "**Choose the old regime if:** you pay big rent (HRA), have a home loan, max out 80C + 80D + NPS.\n\n"
        "🔁 **Switching:** salaried people can pick either regime **every year** when filing the ITR (by the due date). "
        "With business income you can switch back to the new regime only once.\n\n"
        "💡 Enter your exact numbers in the **SapTax Calculator** to see both side by side, or ask me *\"tax on 18 lakh salary\"*."
    )


def _salary_tax_response():
    from tax_engine import compute_tax_components
    gross, hra, c80, d80 = 15_00_000, 1_20_000, 1_50_000, 25_000
    new = compute_tax_components(gross, "new", 30, {"standard": True}, CURRENT_FY)
    old_income = gross - hra
    old = compute_tax_components(old_income, "old", 30,
                                 {"standard": True, "section_80C": c80, "section_80D": d80},
                                 CURRENT_FY, salary_income=old_income)
    return (
        "💼 **How to Calculate Income Tax on Salary**\n\n"
        "1️⃣ **Gross salary** (CTC minus employer PF/gratuity) + other income: interest, rent, capital gains\n"
        "2️⃣ **Minus exemptions** (old regime only): HRA, LTA\n"
        "3️⃣ **Minus standard deduction**: ₹75,000 (new) / ₹50,000 (old)\n"
        "4️⃣ **Minus deductions** (old regime): 80C, 80D, 80CCD(1B), home-loan interest… (new: only employer NPS)\n"
        "5️⃣ = **Taxable income** → apply the **slab rates**\n"
        "6️⃣ **Minus 87A rebate** (zero tax up to ₹12L new / ₹5L old)\n"
        "7️⃣ **Plus surcharge** if income > ₹50L, then **plus 4% cess**\n"
        "8️⃣ **Minus TDS & advance tax** = tax payable or refund\n\n"
        f"**Worked example: {_inr(gross)} salary, FY {CURRENT_FY}**\n"
        "| Step | New regime | Old regime |\n"
        "|---|---|---|\n"
        f"| Gross salary | {_inr(gross)} | {_inr(gross)} |\n"
        f"| HRA exemption | — | −{_inr(hra)} |\n"
        f"| Standard deduction | −{_inr(new['standard_deduction'])} | −{_inr(old['standard_deduction'])} |\n"
        f"| 80C + 80D | — | −{_inr(old['chapter_via'])} |\n"
        f"| **Taxable income** | {_inr(new['taxable_income'])} | {_inr(old['taxable_income'])} |\n"
        f"| Slab tax | {_inr(new['tax_before_rebate'])} | {_inr(old['tax_before_rebate'])} |\n"
        f"| Cess 4% | {_inr(new['cess'])} | {_inr(old['cess'])} |\n"
        f"| **Total tax** | **{_inr(new['final_tax'])}** | **{_inr(old['final_tax'])}** |\n\n"
        "💡 Ask me *\"tax on 22 lakh salary\"* for your own figure, or use the **SapTax Calculator** with all your details."
    )


INTENTS_BY_ID = {i["id"]: i for i in INTENTS}
