from __future__ import annotations
import os
import re
import json
import math
from typing import Any, Dict, List, Tuple, Optional
import httpx
from django.conf import settings

try:
    from duckduckgo_search import DDGS
except Exception:  # pragma: no cover
    DDGS = None  # type: ignore

try:
    from langchain_google_genai import ChatGoogleGenerativeAI
except Exception:
    ChatGoogleGenerativeAI = None

try:
    from langchain_openai import ChatOpenAI
except Exception:
    ChatOpenAI = None

try:
    from bs4 import BeautifulSoup
except Exception:  # pragma: no cover
    BeautifulSoup = None  # type: ignore

try:
    import google.generativeai as genai
except Exception:  # pragma: no cover
    genai = None  # type: ignore


FASTAPI_BASE = os.getenv("FINAPPS_API_BASE", "http://127.0.0.1:8000")
DISABLE_HEALTH_SCRAPE = os.getenv("DISABLE_HEALTH_SCRAPE", "0") == "1"


def fetch_insights_via_api(token: str) -> Dict[str, Any]:
    url = f"{FASTAPI_BASE}/api/insights"
    headers = {"Authorization": f"Bearer {token}"}
    try:
        with httpx.Client(timeout=4.0) as client:
            r = client.get(url, headers=headers)
            r.raise_for_status()
            payload = r.json()
            return payload.get("data", {})
    except Exception:
        return {}


def ddg_health_insurance_results(limit: int = 5) -> List[Dict[str, str]]:
    q = "best health insurance plans India 2025 site:*.in"
    results: List[Dict[str, str]] = []
    try:
        if DDGS is None or DISABLE_HEALTH_SCRAPE:
            return []
        with DDGS() as ddgs:
            for r in ddgs.text(q, max_results=min(limit, 3)):
                results.append({
                    "title": r.get("title", ""),
                    "href": r.get("href", ""),
                    "body": r.get("body", ""),
                })
    except Exception:
        return []
    return results


def _gemini_direct_infer(prompt: str, key: str) -> str:
    if genai is None or not key:
        raise RuntimeError("google-generativeai package or API key not available")
    genai.configure(api_key=key)
    for model in ("gemini-1.5-flash", "models/gemini-1.5-flash", "gemini-2.0-flash", "gemini-1.5-pro"):
        try:
            gm = genai.GenerativeModel(model)
            r = gm.generate_content(prompt)
            if hasattr(r, 'text') and r.text:
                return r.text
            if hasattr(r, 'candidates') and r.candidates:
                return str(r.candidates[0])
        except Exception:
            continue
    raise RuntimeError("Gemini direct inference failed on all candidate model names.")


def openrouter_invoke(prompt: str) -> str:
    key = getattr(settings, 'OPENROUTER_API_KEY', None) or os.getenv('OPENROUTER_API_KEY')
    if not key or ChatOpenAI is None:
        raise RuntimeError("OpenRouter key not configured or langchain_openai unavailable")

    fallback_models = [
        getattr(settings, 'OPENROUTER_MODEL', "deepseek/deepseek-chat-v3.1:free"),
        "meta-llama/llama-3.1-8b-instruct:free",
        "google/gemma-2-9b-it:free",
        "qwen/qwen-2.5-7b-instruct:free",
    ]

    for m in fallback_models:
        try:
            llm = ChatOpenAI(
                api_key=key,
                base_url=getattr(settings, 'OPENROUTER_BASE_URL', "https://openrouter.ai/api/v1"),
                model=m,
                temperature=0.2,
                timeout=12.0
            )
            resp = llm.invoke(prompt)
            return resp.content if hasattr(resp, "content") else str(resp)
        except Exception:
            continue
    raise RuntimeError("All OpenRouter models timed out or hit rate limits.")


# --- OFFLINE INTELLIGENCE / DOMAIN KNOWLEDGE BASES (Ensures 100% Demo Reliability) ---

def _offline_health_reply(insights: Dict[str, Any], prompt: str) -> str:
    p_lower = prompt.lower()
    monthly_inc = insights.get('income_per_month', 35000)

    if 'family' in p_lower or 'floater' in p_lower:
        ans = (
            "### 🏥 Family Floater vs Individual Recommendation for Gig Earners\n\n"
            "• **Best Choice for You**: A **Family Floater Plan (₹5 Lakh to ₹10 Lakh)** covers you, your spouse, and children under a shared sum insured at nearly **40% lower cost** than separate individual policies.\n"
            "• **Key Gig Worker Benefit**: Covers daycare procedures and hospitalizations without depleting emergency cash reserves.\n"
            "• **Top Plan Matches**: **ACKO Platinum Health** (Zero copay) or **Niva Bupa ReAssure 2.0** (Unlimited reinstate).\n"
            "• **Estimated Premium**: ₹700–₹1,100/month (tax deductible under Sec 80D).\n\n"
            "```json\n"
            "{\n"
            '  "cards": [\n'
            '    {\n'
            '      "title": "ACKO Platinum Health Floater",\n'
            '      "subtitle": "100% Bill Payment · Zero Copay",\n'
            '      "highlights": ["₹10 Lakh Sum Insured", "Zero waiting period for accidental hospitalisation", "Cashless at 14,000+ hospitals"],\n'
            '      "cta_label": "Explore Plan",\n'
            '      "cta_url": "https://www.acko.com/health-insurance/"\n'
            '    },\n'
            '    {\n'
            '      "title": "PM-JAY (Ayushman Bharat)",\n'
            '      "subtitle": "Government Scheme · 100% Free",\n'
            '      "highlights": ["₹5 Lakh secondary & tertiary cover", "Accepted in public and empanelled private hospitals", "Free for eligible informal workers"],\n'
            '      "cta_label": "Check Eligibility",\n'
            '      "cta_url": "https://pmjay.gov.in/"\n'
            '    }\n'
            '  ]\n'
            "}\n"
            "```"
        )
    elif 'pmsby' in p_lower or 'eshram' in p_lower or 'accident' in p_lower or 'govt' in p_lower:
        ans = (
            "### 🛡️ Essential Government Social Security for Transit & Delivery Workers\n\n"
            "• **Pradhan Mantri Suraksha Bima Yojana (PMSBY)**: For just **₹20/year**, get **₹2,00,000 accidental death & disability cover**. Auto-debits from your bank account.\n"
            "• **e-Shram Registration**: Register for free on `eshram.gov.in` to get your Universal Account Number (UAN), granting access to state gig-worker welfare funds.\n"
            "• **Ayushman Bharat (PM-JAY)**: Up to ₹5 Lakhs free hospitalization per family per year.\n\n"
            "```json\n"
            "{\n"
            '  "cards": [\n'
            '    {\n'
            '      "title": "PMSBY Accidental Insurance",\n'
            '      "subtitle": "₹20 / year auto-debit",\n'
            '      "highlights": ["₹2,00,000 accidental cover", "Direct bank debit", "Essential for bike delivery partners"],\n'
            '      "cta_label": "Jan Suraksha Portal",\n'
            '      "cta_url": "https://www.jansuraksha.gov.in"\n'
            '    }\n'
            '  ]\n'
            "}\n"
            "```"
        )
    else:
        ans = (
            f"### 🛡️ Tailored Health Advisory (Income: ₹{int(monthly_inc):,}/month)\n\n"
            "• **Coverage Sizing**: Aim for a **₹5 Lakh base policy** paired with a **₹10 Lakh Super Top-Up** (e.g. ACKO Super Top-Up for ₹250/mo) to get total ₹15L protection at minimum cost.\n"
            "• **Check Network Hospitals**: Pick insurers with 10,000+ cashless network hospitals near your delivery routes.\n"
            "• **Tax Benefit**: Claim full deduction under Section 80D (up to ₹25,000 for self/family, ₹50,000 for senior parents).\n\n"
            "```json\n"
            "{\n"
            '  "cards": [\n'
            '    {\n'
            '      "title": "Care Supreme Health Shield",\n'
            '      "subtitle": "Comprehensive Hospitalization",\n'
            '      "highlights": ["No room rent cap", "Unlimited automatic recharge", "Instant cashless claim approval"],\n'
            '      "cta_label": "View Details",\n'
            '      "cta_url": "https://www.careinsurance.com/health-insurance/"\n'
            '    }\n'
            '  ]\n'
            "}\n"
            "```"
        )
    return ans


def _offline_loan_reply(insights: Dict[str, Any], prompt: str) -> str:
    inc = insights.get('income_per_month', 35000)
    risk = insights.get('risk_score', 40)
    eligible = insights.get('loan_eligible', True)
    max_loan = insights.get('estimated_max_loan', 120000)
    safe_emi = insights.get('max_safe_emi', 12000)

    status_str = "Eligible & Pre-Qualified" if eligible else "Conditional Approval"
    return (
        f"### 💳 Loan & Credit Assessment for Gig Partners\n\n"
        f"• **Approval Status**: **{status_str}** (Risk Score: {int(risk)}/100).\n"
        f"• **Maximum Safe Borrowing Limit**: **₹{int(max_loan):,}** (24 months tenure).\n"
        f"• **Recommended Max EMI**: **₹{int(safe_emi):,}/month** (strictly capped at 35% of income to prevent default during lean weeks).\n\n"
        "#### Top NBFC Matches for Delivery & Gig Workers:\n"
        "1. **Tata Capital**: Personal & Two-Wheeler Loans with digital bank statement verification.\n"
        "2. **Bajaj Finance**: Instant digital personal loans (13.5%–18% APR, 12 to 36 months).\n"
        "3. **Mahindra Finance & L&T Finance**: Specialized credit lines for self-employed and transport partners.\n"
        "4. **Shriram Finance**: Fast sanction for used vehicle / bike upgrades.\n\n"
        "💡 **Key Tip**: Submit 6 months of UPI statement history (showing Zomato/Swiggy payouts) along with PAN and Aadhaar to secure instant digital sanction without formal salary slips."
    )


def _offline_invest_reply(insights: Dict[str, Any], prompt: str) -> str:
    inc = insights.get('income_per_month', 35000)
    daily_sip = insights.get('daily_micro_sip', 75)
    monthly_sip = insights.get('monthly_recommended_sip', 2250)

    return (
        f"### 📈 Volatility-Adaptive Investment Plan (Daily Micro-SIP)\n\n"
        f"• **Recommended Strategy**: For gig earners with fluctuating payouts, **Daily Auto-SIP (₹{int(daily_sip)}/day)** or **Weekly SIP (₹{int(daily_sip*7)})** prevents cash-flow strain compared to heavy monthly deductions.\n"
        "• **Asset Allocation Breakdown**:\n"
        "  1. **50% Core Equity**: *HDFC Index Fund - Nifty 50* (Target return: 11–13% p.a., low expense ratio).\n"
        "  2. **30% Inflation & Safety Hedge**: *Nippon India Gold ETF* or *SBI Gold ETF* (Target return: 8–10% p.a.).\n"
        "  3. **20% Emergency Buffer**: *ICICI Prudential Liquid Fund* (Instant T+0 withdrawal for bike repairs or emergency expenses).\n\n"
        "```json\n"
        "{\n"
        '  "company": "HDFC Mutual Fund",\n'
        '  "product": "HDFC Index Fund - Nifty 50 Plan",\n'
        '  "investment_type": "Daily / Monthly Micro-SIP",\n'
        f'  "amount_inr": {int(monthly_sip)},\n'
        '  "frequency": "Monthly",\n'
        '  "risk_score": 35,\n'
        '  "why_this": "Low expense ratio, tracks India’s top 50 bluechip companies, perfect long-term wealth compounder for gig earners.",\n'
        '  "expected_return_pct": "11-13",\n'
        '  "lock_in_years": 0,\n'
        '  "duration_years": 5\n'
        "}\n"
        "```"
    )


# --- AGENT INVOCATION PIPELINES ---

def health_agent_reply(insights: Dict[str, Any], user_prompt: str) -> str:
    system_text = (
        "You are an expert Health Insurance and Social Security advisor for gig workers and informal earners in India. "
        "Recommend suitable health insurance plans, family floaters, super top-ups, waiting periods, 80D tax deductions, "
        "and Indian welfare schemes (Ayushman Bharat PM-JAY, PMSBY ₹20/yr, e-Shram). "
        "Personalize using the user financial insights. Output clear markdown with bullets, and end with a fenced JSON ```json { \"cards\": [...] } ``` block."
    )
    msg = f"User Financial Context: {insights}\nUser Query: {user_prompt}"

    # Try Gemini First
    key = settings.GEMINI_API_KEY or os.getenv("GOOGLE_API_KEY")
    if key:
        try:
            return _gemini_direct_infer(f"System: {system_text}\n\n{msg}", key)
        except Exception:
            pass

    # Try OpenRouter
    try:
        return openrouter_invoke(f"System: {system_text}\n\n{msg}")
    except Exception:
        pass

    # Fallback to intelligent offline expert system
    return _offline_health_reply(insights, user_prompt)


def loan_agent_reply(insights: Dict[str, Any], user_prompt: str) -> str:
    system_text = (
        "You are an NBFC Loan and Credit Advisory Assistant for Indian gig workers. "
        "Explain loan eligibility, safe EMI thresholds (max 35% income), DTI ratios, interest rates (12-18%), "
        "and top NBFCs (Bajaj Finance, Tata Capital, Mahindra Finance, Shriram, L&T Finance). "
        "Return concise, actionable markdown."
    )
    msg = f"User Financial Context: {insights}\nUser Query: {user_prompt}"

    key = settings.GEMINI_API_KEY or os.getenv("GOOGLE_API_KEY")
    if key:
        try:
            return _gemini_direct_infer(f"System: {system_text}\n\n{msg}", key)
        except Exception:
            pass

    try:
        return openrouter_invoke(f"System: {system_text}\n\n{msg}")
    except Exception:
        pass

    return _offline_loan_reply(insights, user_prompt)


def invest_agent_reply(insights: Dict[str, Any], user_prompt: str) -> str:
    system_text = (
        "You are a friendly, bilingual investment advisor for Indian gig economy workers. "
        "Encourage daily micro-SIPs, Nifty 50 index funds, Gold ETFs, liquid funds for emergency buffers, and PPF/NPS. "
        "Always end with a fenced JSON block ```json { ... } ``` with keys: company, product, investment_type, amount_inr, frequency, risk_score, why_this, expected_return_pct, lock_in_years, duration_years."
    )
    msg = f"User Financial Context: {insights}\nUser Query: {user_prompt}"

    key = settings.GEMINI_API_KEY or os.getenv("GOOGLE_API_KEY")
    if key:
        try:
            return _gemini_direct_infer(f"System: {system_text}\n\n{msg}", key)
        except Exception:
            pass

    try:
        return openrouter_invoke(f"System: {system_text}\n\n{msg}")
    except Exception:
        pass

    return _offline_invest_reply(insights, user_prompt)


# Product Catalogs & Math Helpers
def sip_projection(monthly_sip: float, annual_rate: float, years: int) -> Tuple[List[int], List[float]]:
    r = annual_rate / 12.0
    values = []
    years_x = list(range(1, years + 1))
    for y in years_x:
        m = y * 12
        if r > 0:
            fv = monthly_sip * (((1 + r) ** m - 1) / r) * (1 + r)
        else:
            fv = monthly_sip * m
        values.append(round(fv, 2))
    return years_x, values


NBFC_LIST = [
    "Tata Capital (Digital Gig Credit)",
    "Bajaj Finance (Instant Personal Loan)",
    "Mahindra Finance (Vehicle & Transport)",
    "Shriram Finance (Two-Wheeler Loan)",
    "L&T Finance (Micro & Personal Loans)",
    "HDB Financial Services",
    "Aditya Birla Finance",
    "Muthoot Finance (Gold Credit)",
    "Cholamandalam Investment"
]

INVEST_PRODUCTS: List[Dict[str, Any]] = [
    {"company": "HDFC Mutual Fund", "product": "HDFC Index Fund - Nifty 50 Plan", "category": "Index Fund", "min_sip": 100, "expected_return_pct": "11-13", "lock_in_years": 0, "durations": [1,3,5], "apply_link": "https://www.hdfcfund.com/", "logo": "https://logo.clearbit.com/hdfcfund.com", "top": True},
    {"company": "SBI Mutual Fund", "product": "SBI Nifty 50 ETF", "category": "Index Fund", "min_sip": 500, "expected_return_pct": "11-13", "lock_in_years": 0, "durations": [1,3,5], "apply_link": "https://www.sbimf.com/", "logo": "https://logo.clearbit.com/sbimf.com", "top": True},
    {"company": "Nippon India", "product": "Nippon India Gold ETF", "category": "Gold ETF", "min_sip": 100, "expected_return_pct": "8-10", "lock_in_years": 0, "durations": [1,3,5], "apply_link": "https://mf.nipponindiamf.com/", "logo": "https://logo.clearbit.com/nipponindiamf.com", "top": True},
    {"company": "ICICI Prudential", "product": "ICICI Prudential Liquid Fund", "category": "Liquid Fund", "min_sip": 100, "expected_return_pct": "6-7", "lock_in_years": 0, "durations": [1,2,3], "apply_link": "https://www.iciciprumf.com/", "logo": "https://logo.clearbit.com/iciciprumf.com", "top": True},
    {"company": "Axis Mutual Fund", "product": "Axis Long Term Equity Fund (ELSS)", "category": "ELSS", "min_sip": 500, "expected_return_pct": "12-15", "lock_in_years": 3, "durations": [3,5], "apply_link": "https://www.axismf.com/", "logo": "https://logo.clearbit.com/axismf.com", "top": True},
    {"company": "Government of India", "product": "Public Provident Fund (PPF)", "category": "PPF", "min_sip": 500, "expected_return_pct": "7.1", "lock_in_years": 15, "durations": [5,15], "apply_link": "https://www.indiapost.gov.in/", "logo": "https://logo.clearbit.com/indiapost.gov.in", "top": True},
    {"company": "PFRDA", "product": "National Pension System (NPS)", "category": "NPS", "min_sip": 500, "expected_return_pct": "9-12", "lock_in_years": 10, "durations": [10,20], "apply_link": "https://www.npscra.nsdl.co.in/", "logo": "https://logo.clearbit.com/nsdl.co.in", "top": True}
]

def get_invest_products() -> List[Dict[str, Any]]:
    return INVEST_PRODUCTS


HEALTH_PRIVATE_PLANS: List[Dict[str, Any]] = [
    {"brand":"ACKO", "plan":"ACKO Platinum Health Plan (Zero Copay)", "type":"Family Floater", "cover_amount_inr": 1000000, "premium_inr": 8500, "waiting_period_months": 0, "apply_link":"https://www.acko.com/health-insurance/", "logo":"https://logo.clearbit.com/acko.com"},
    {"brand":"Niva Bupa", "plan":"ReAssure 2.0 Lock the Clock", "type":"Family Floater", "cover_amount_inr": 1000000, "premium_inr": 12500, "waiting_period_months": 24, "apply_link":"https://www.nivabupa.com/health-insurance.html", "logo":"https://logo.clearbit.com/nivabupa.com"},
    {"brand":"Care Health", "plan":"Care Supreme Micro Shield", "type":"Individual", "cover_amount_inr": 500000, "premium_inr": 7200, "waiting_period_months": 24, "apply_link":"https://www.careinsurance.com/health-insurance/", "logo":"https://logo.clearbit.com/careinsurance.com"},
    {"brand":"HDFC ERGO", "plan":"Optima Secure 4X Coverage", "type":"Family Floater", "cover_amount_inr": 1000000, "premium_inr": 14000, "waiting_period_months": 36, "apply_link":"https://www.hdfcergo.com/health-insurance", "logo":"https://logo.clearbit.com/hdfcergo.com"},
    {"brand":"Star Health", "plan":"Star Health Assure Plan", "type":"Family Floater", "cover_amount_inr": 500000, "premium_inr": 9800, "waiting_period_months": 24, "apply_link":"https://www.starhealth.in/", "logo":"https://logo.clearbit.com/starhealth.in"},
]

HEALTH_GOVT_SCHEMES: List[Dict[str, Any]] = [
    {"brand":"Ayushman Bharat (PM-JAY)", "plan":"PM-JAY ₹5 Lakh Free Cashless Hospitalisation", "type":"Government", "cover_amount_inr": 500000, "premium_inr": 0, "waiting_period_months": 0, "apply_link":"https://pmjay.gov.in/", "logo":"https://logo.clearbit.com/pmjay.gov.in"},
    {"brand":"PM Suraksha Bima Yojana", "plan":"PMSBY ₹2 Lakh Accidental Death & Disability", "type":"Government Micro-Insurance", "cover_amount_inr": 200000, "premium_inr": 20, "waiting_period_months": 0, "apply_link":"https://www.jansuraksha.gov.in", "logo":"https://logo.clearbit.com/jansuraksha.gov.in"},
    {"brand":"e-Shram Universal Card", "plan":"National Database of Unorganised Workers", "type":"Social Security", "cover_amount_inr": 200000, "premium_inr": 0, "waiting_period_months": 0, "apply_link":"https://eshram.gov.in/", "logo":"https://logo.clearbit.com/eshram.gov.in"}
]

def get_health_catalog() -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    return HEALTH_PRIVATE_PLANS, HEALTH_GOVT_SCHEMES


def recommend_health_plans(adults: int, kids: int) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    priv, govt = get_health_catalog()
    if adults >= 2 or kids > 0:
        rec = [p for p in priv if p.get('type') == 'Family Floater'] or priv
    else:
        rec = [p for p in priv if p.get('type') in ('Individual', 'Family Floater')] or priv
    return rec[:6], govt

