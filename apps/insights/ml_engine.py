from __future__ import annotations
import io
import re
import math
from typing import Dict, Any, Union
import pandas as pd
import numpy as np


# Keyword mappings for gig platform payouts
GIG_PLATFORM_KEYWORDS = {
    'Zomato': [r'zomato', r'zomato payout', r'zomato cr', r'zomato media'],
    'Swiggy': [r'swiggy', r'swiggy delivery', r'bundl technologies'],
    'Blinkit': [r'blinkit', r'grofers'],
    'Zepto': [r'zepto', r'kiranakart'],
    'Uber': [r'uber', r'uber bv', r'uber trip'],
    'Ola': [r'ola', r'ani technologies'],
    'Urban Company': [r'urban company', r'urbanclap'],
    'Amazon Flex': [r'amazon flex', r'amazon transportation', r'atspl'],
    'Porter': [r'porter', r'resurgent business'],
    'Freelance / Other': [r'freelance', r'upwork', r'fiverr', r'razorpay', r'cashfree', r'client payment'],
}

# Essential spend keywords for auto-categorization
NEEDS_KEYWORDS = [
    'grocery', 'grocer', 'rent', 'utility', 'electric', 'water', 'gas',
    'education', 'medical', 'medicine', 'hospital', 'pharmacy', 'insurance',
    'fuel', 'petrol', 'diesel', 'cng', 'transport', 'bescom', 'jio', 'airtel',
    'kirana', 'dmart', 'maintenance', 'bike repair', 'service'
]

MERCHANT_PATTERNS = {
    'Fuel': [r'hpcl', r'bpcl', r'iocl', r'petrol', r'fuel', r'cng', r'shell'],
    'Groceries': [r'dmart', r'kirana', r'grocery', r'zepto', r'blinkit', r'instamart', r'nature basket', r'reliance fresh'],
    'Food & Dining': [r'restaurant', r'hotel', r'cafe', r'chai', r'dhaba', r'breakfast', r'lunch', r'dinner'],
    'Rent': [r'house rent', r'rent payment', r'landlord', r'flat rent'],
    'Utilities': [r'bescom', r'electricity', r'water bill', r'gas bill', r'jio', r'airtel', r'vi recharge', r'broadband'],
    'Healthcare': [r'pharmacy', r'medical', r'hospital', r'clinic', r'medplus', r'apollo', r'dr\.'],
    'Maintenance': [r'bike service', r'puncture', r'oil change', r'servicing', r'brake shoe', r'helmet', r'garage'],
    'Discretionary': [r'amazon', r'flipkart', r'myntra', r'pvr', r'cinema', r'movie', r'zara', r'shopping', r'bar'],
}


def _detect_platform(desc: str) -> str:
    desc_clean = str(desc).lower()
    for platform, patterns in GIG_PLATFORM_KEYWORDS.items():
        for pat in patterns:
            if re.search(pat, desc_clean):
                return platform
    return 'Other Inflow'


def _detect_category(desc: str, current_cat: str = '') -> str:
    if current_cat and str(current_cat).strip().lower() not in ('nan', 'none', '', 'general', 'other'):
        return str(current_cat).strip().title()
    desc_clean = str(desc).lower()
    for category, patterns in MERCHANT_PATTERNS.items():
        for pat in patterns:
            if re.search(pat, desc_clean):
                return category
    return 'General Debit'


def compute_insights(source: Union[str, io.BytesIO, io.StringIO, pd.DataFrame], monthly_income: float = 0.0) -> Dict[str, Any]:
    """
    Computes comprehensive, gig-worker-specific financial insights from a bank statement source.
    Accepts CSV URLs, local file paths, file streams, or DataFrames.
    """
    if isinstance(source, pd.DataFrame):
        df = source.copy()
    else:
        df = pd.read_csv(source)

    if df.empty:
        raise ValueError("Provided bank statement contains no transaction records.")

    # Normalize column names
    norm = {c: str(c).strip().lower().replace(" ", "_").replace("-", "_") for c in df.columns}
    rev = {v: k for k, v in norm.items()}

    def pick(syns):
        for s in syns:
            if s in rev:
                return rev[s]
        return None

    date_col = pick(['date', 'transaction_date', 'txn_date', 'value_date', 'posting_date', 'timestamp', 'transaction_dt'])
    if not date_col:
        raise ValueError('Statement is missing a required date column (e.g. date, transaction_date).')

    amount_col = pick(['amount', 'transaction_amount', 'amt', 'value', 'amount_inr', 'inr_amount', 'transaction_amt'])
    debit_col = pick(['debit', 'debit_amount', 'withdrawn', 'withdrawal_amount', 'dr_amount'])
    credit_col = pick(['credit', 'credit_amount', 'deposit', 'deposited_amount', 'cr_amount'])
    type_col = pick(['type', 'transaction_type', 'cr_dr', 'crdr', 'dr_cr', 'debit_credit'])
    desc_col = pick(['description', 'narration', 'particulars', 'remarks', 'details', 'txn_desc', 'payee'])
    category_col = pick(['category', 'sub_category', 'spending_category', 'tag'])
    upi_col = pick(['upi_app', 'upi', 'app', 'app_name', 'upi_app_name', 'upi_platform', 'payment_mode', 'channel'])

    tx = df.copy()
    tx['date'] = pd.to_datetime(tx[date_col], errors='coerce')
    tx = tx.dropna(subset=['date'])
    if tx.empty:
        raise ValueError('No valid transaction dates could be parsed from the CSV.')

    tx['month'] = tx['date'].dt.to_period('M').astype(str)

    def to_num(series):
        if series is None:
            return pd.Series(0.0, index=tx.index)
        return pd.to_numeric(series.astype(str).str.replace(',', ''), errors='coerce').fillna(0.0)

    # Resolve Type
    if type_col:
        t = tx[type_col].astype(str).str.lower().str.strip()
        t = t.replace({
            'dr': 'debit', 'd': 'debit', 'debits': 'debit', 'withdrawal': 'debit', 'payment': 'debit', 'paid': 'debit', 'outflow': 'debit',
            'cr': 'credit', 'c': 'credit', 'credits': 'credit', 'deposit': 'credit', 'received': 'credit', 'inflow': 'credit', 'refund': 'credit', 'salary': 'credit'
        })
        tx['type'] = t
    else:
        tx['type'] = ''

    if debit_col or credit_col:
        d_series = to_num(tx[debit_col]) if debit_col else pd.Series(0.0, index=tx.index)
        c_series = to_num(tx[credit_col]) if credit_col else pd.Series(0.0, index=tx.index)
        tx['_debit_v'] = d_series
        tx['_credit_v'] = c_series

        def infer_type(row):
            if row['_debit_v'] > 0 and row['_credit_v'] == 0:
                return 'debit'
            if row['_credit_v'] > 0 and row['_debit_v'] == 0:
                return 'credit'
            if row['_debit_v'] >= row['_credit_v'] and row['_debit_v'] > 0:
                return 'debit'
            return 'credit'

        tx['amount'] = np.where(d_series > 0, d_series, c_series)
        tx.loc[tx['type'] == '', 'type'] = tx.loc[tx['type'] == ''].apply(infer_type, axis=1)
    elif amount_col:
        a = to_num(tx[amount_col])
        if (tx['type'] == '').any():
            tx.loc[a < 0, 'type'] = 'debit'
            tx.loc[a >= 0, 'type'] = 'credit'
        tx['amount'] = a.abs()
    else:
        raise ValueError('Statement is missing amount/debit/credit columns.')

    # Ensure descriptions and auto-categorization
    descriptions = tx[desc_col].astype(str) if desc_col else pd.Series('', index=tx.index)
    tx['desc'] = descriptions

    raw_cat = tx[category_col].astype(str) if category_col else pd.Series('', index=tx.index)
    tx['category'] = [
        _detect_category(d, c) for d, c in zip(descriptions, raw_cat)
    ]

    if upi_col:
        tx['upi_app'] = tx[upi_col].astype(str).replace({'nan': 'Direct Bank/UPI', '': 'Direct Bank/UPI'})
    else:
        # Infer UPI app from narration if possible
        def infer_upi(d):
            dl = str(d).lower()
            if 'phonepe' in dl or 'ybl' in dl: return 'PhonePe'
            if 'gpay' in dl or 'google' in dl or 'okaxis' in dl or 'okhdfc' in dl: return 'Google Pay'
            if 'paytm' in dl or 'ptm' in dl: return 'Paytm'
            if 'amazon' in dl or 'apl' in dl: return 'Amazon Pay'
            if 'cred' in dl: return 'CRED'
            return 'Direct Bank/UPI'
        tx['upi_app'] = descriptions.apply(infer_upi)

    # 1. Income Analysis & Gig Platform Payouts
    credit_df = tx[tx['type'] == 'credit'].copy()
    detected_payouts: Dict[str, float] = {}
    if not credit_df.empty:
        credit_df['platform'] = credit_df['desc'].apply(_detect_platform)
        detected_payouts = credit_df.groupby('platform')['amount'].sum().sort_values(ascending=False).to_dict()

    total_actual_income = float(credit_df['amount'].sum()) if not credit_df.empty else 0.0
    monthly_inflow = credit_df.groupby('month')['amount'].sum() if not credit_df.empty else pd.Series(dtype=float)

    # Calibrate monthly income: use user profile if given, else derive from statement credits
    computed_monthly_income = float(monthly_inflow.mean()) if len(monthly_inflow) > 0 else monthly_income
    effective_income = monthly_income if monthly_income > 0 else (computed_monthly_income or 35000.0)

    # 2. Spend & Savings Breakdown
    spend_df = tx[tx['type'] == 'debit'].copy()
    monthly_spend = spend_df.groupby('month')['amount'].sum().sort_index() if not spend_df.empty else pd.Series(dtype=float)
    monthly_savings = monthly_spend.apply(lambda s: float(max(effective_income - s, 0.0)))

    categories = {}
    if not spend_df.empty:
        categories = spend_df.groupby('category')['amount'].sum().sort_values(ascending=False).head(12).to_dict()

    upi_distribution = {}
    if not spend_df.empty:
        upi_distribution = spend_df.groupby('upi_app')['amount'].sum().sort_values(ascending=False).head(10).to_dict()

    avg_spend = float(monthly_spend.mean()) if len(monthly_spend) else 0.0
    total_savings = float(monthly_savings.sum()) if len(monthly_savings) else 0.0
    total_spend_period = float(spend_df['amount'].sum()) if not spend_df.empty else 0.0

    # 3. Essential vs Discretionary Spend Ratio
    def is_need(cat: str) -> bool:
        c = str(cat).lower()
        return any(k in c for k in NEEDS_KEYWORDS)

    if not spend_df.empty:
        essential_spend = float(spend_df[spend_df['category'].apply(is_need)]['amount'].sum())
        discretionary_spend = float(total_spend_period - essential_spend)
        discretionary_ratio = float(discretionary_spend / total_spend_period) if total_spend_period > 0 else 0.0
    else:
        essential_spend = 0.0
        discretionary_spend = 0.0
        discretionary_ratio = 0.3

    # 4. Income Volatility Index (IVI) & Volatility Metric
    # Measures month-on-month variance in spending and cash surplus
    spend_std = float(monthly_spend.std()) if len(monthly_spend) > 1 else 0.0
    vol_norm = (min(spend_std / (avg_spend + 1e-6), 1.5) / 1.5) if avg_spend > 0 else 0.0

    savings_rate = (effective_income - avg_spend) / effective_income if effective_income > 0 else 0.0
    savings_rate_clamped = max(0.0, min(savings_rate, 1.0))

    # Volatility Index (0 to 100, where higher means more erratic cash flow)
    volatility_index = round(float(vol_norm * 65.0 + discretionary_ratio * 35.0), 1)

    # Comprehensive Risk Score (0 = safest, 100 = critical risk)
    risk = 100.0 * (0.55 * (1 - savings_rate_clamped) + 0.30 * vol_norm + 0.15 * max(0.0, min(discretionary_ratio, 1.0)))
    risk = float(max(0.0, min(risk, 100.0)))

    # 5. Emergency Fund Runway
    # How many months & days can the worker survive on accumulated savings
    runway_months = round(float(total_savings / (avg_spend + 1e-6)), 1) if avg_spend > 0 else 0.0
    runway_days = int(runway_months * 30.4)

    # 6. Micro-Savings Capacity (Dynamic Auto-SIP suggestions for gig workers)
    # Gig workers need flexible micro-investments instead of heavy fixed monthly deductions
    monthly_surplus = max(0.0, effective_income - avg_spend)
    daily_micro_sip = round(max(30.0, min((monthly_surplus / 30.0) * 0.45, 300.0)), 0)
    weekly_micro_sip = round(daily_micro_sip * 7, 0)
    monthly_recommended_sip = round(daily_micro_sip * 30, 0)

    # 7. Credit Health Grade & Loan Eligibility
    loan_eligible = bool(savings_rate >= 0.18 and risk <= 55.0)
    if risk <= 30 and savings_rate >= 0.35:
        credit_grade = 'A (Prime Gig Earner)'
        credit_badge_color = 'emerald'
    elif risk <= 50 and savings_rate >= 0.20:
        credit_grade = 'B (Stable Earner)'
        credit_badge_color = 'blue'
    elif risk <= 70:
        credit_grade = 'C (Moderate Volatility)'
        credit_badge_color = 'amber'
    else:
        credit_grade = 'D (High Volatility / Lean Reserves)'
        credit_badge_color = 'rose'

    # Max safe EMI (capped at 35% of net monthly income)
    max_safe_emi = round(float(effective_income * 0.35), 0)
    # Estimated borrowing power for 2-year tenure at 14% interest
    monthly_r = 0.14 / 12
    n_months = 24
    if monthly_r > 0:
        estimated_max_loan = round(max_safe_emi * ((1 - (1 + monthly_r)**(-n_months)) / monthly_r), 0)
    else:
        estimated_max_loan = max_safe_emi * n_months

    # 8. Welfare & Social Security Recommendations
    welfare_schemes = [
        {
            'name': 'PM Suraksha Bima Yojana (PMSBY)',
            'type': 'Accidental Cover',
            'cost': '₹20 / year',
            'benefit': '₹2,00,000 accidental death & permanent disability cover',
            'portal': 'https://www.jansuraksha.gov.in',
            'recommended_for': 'High-mobility gig delivery & transit workers'
        },
        {
            'name': 'PM Jeevan Jyoti Bima Yojana (PMJJBY)',
            'type': 'Life Cover',
            'cost': '₹436 / year',
            'benefit': '₹2,00,000 renewable term life insurance',
            'portal': 'https://www.jansuraksha.gov.in',
            'recommended_for': 'Family financial protection'
        },
        {
            'name': 'e-Shram National Card',
            'type': 'Social Security Identity',
            'cost': 'Free',
            'benefit': 'Universal Social Security benefits & State Gig Worker Board coverage',
            'portal': 'https://eshram.gov.in',
            'recommended_for': 'Mandatory registration for Indian gig workers'
        },
        {
            'name': 'Atal Pension Yojana (APY)',
            'type': 'Pension & Retirement',
            'cost': '₹42 - ₹210 / month',
            'benefit': 'Guaranteed ₹1,000 to ₹5,000 monthly pension post 60 years',
            'portal': 'https://www.npscra.nsdl.co.in/scheme-details.php',
            'recommended_for': 'Old age retirement security'
        }
    ]

    return {
        # Core Metrics
        'risk_score': round(risk, 1),
        'volatility_index': volatility_index,
        'loan_eligible': loan_eligible,
        'credit_grade': credit_grade,
        'credit_badge_color': credit_badge_color,
        'savings_rate_pct': round(savings_rate_clamped * 100.0, 1),

        # Income & Cashflow
        'income_per_month': float(effective_income),
        'total_actual_income': total_actual_income,
        'total_savings': total_savings,
        'total_spend_period': total_spend_period,
        'total_spend_180': total_spend_period,
        'avg_monthly_spend': round(avg_spend, 2),
        'monthly_spendings': {str(k): float(v) for k, v in monthly_spend.to_dict().items()},
        'monthly_savings': {str(k): float(v) for k, v in monthly_savings.to_dict().items()},
        'months_covered': sorted(list(set(monthly_spend.index))),

        # Gig Worker Specifics
        'platform_earnings': {str(k): float(v) for k, v in detected_payouts.items()},
        'runway_months': runway_months,
        'runway_days': runway_days,
        'daily_micro_sip': daily_micro_sip,
        'weekly_micro_sip': weekly_micro_sip,
        'monthly_recommended_sip': monthly_recommended_sip,
        'essential_spend': round(essential_spend, 2),
        'discretionary_spend': round(discretionary_spend, 2),
        'discretionary_ratio_pct': round(discretionary_ratio * 100.0, 1),

        # Loan & Credit Diagnostics
        'max_safe_emi': max_safe_emi,
        'estimated_max_loan': estimated_max_loan,

        # Distributions & Welfare
        'categories': {str(k): float(v) for k, v in categories.items()},
        'upi_distribution': {str(k): float(v) for k, v in upi_distribution.items()},
        'welfare_schemes': welfare_schemes,
    }


def compute_insights_from_url(csv_url: str, monthly_income: float) -> Dict[str, Any]:
    """Backward-compatible helper function."""
    return compute_insights(csv_url, monthly_income)
