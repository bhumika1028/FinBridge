from __future__ import annotations
import secrets
import re
import json
from django.shortcuts import render
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_POST
from django.contrib import messages
from django.conf import settings
from apps.accounts.models import APIToken, Profile
from apps.banking.models import BankConnection
from apps.insights.ml_engine import compute_insights
from .services import (
    fetch_insights_via_api,
    ddg_health_insurance_results,
    health_agent_reply,
    recommend_health_plans,
    NBFC_LIST,
    loan_agent_reply,
    invest_agent_reply,
    sip_projection,
    get_invest_products,
)


def _ensure_token(user) -> str:
    token_obj = getattr(user, 'api_token', None)
    if token_obj is None:
        token_obj = APIToken.objects.create(user=user, token=secrets.token_urlsafe(48))
    return token_obj.token


def _get_user_insights(user) -> dict:
    profile = Profile.objects.filter(user=user).first()
    income = float(profile.monthly_income) if profile and profile.monthly_income else 35000.0
    bank = BankConnection.objects.filter(user=user).first()

    source = None
    if bank:
        source = bank.get_source()
    if not source:
        sample_path = settings.BASE_DIR / 'samples' / 'gig_worker_statement_sample.csv'
        source = str(sample_path) if sample_path.exists() else None

    if source:
        try:
            return compute_insights(source, monthly_income=income)
        except Exception:
            pass
    return {'income_per_month': income, 'risk_score': 45.0, 'loan_eligible': True}


@login_required
@require_POST
def chat_api(request):
    """Async AJAX chat endpoint for all 3 agents without page refresh."""
    try:
        data = json.loads(request.body)
    except Exception:
        data = request.POST

    agent_type = data.get('agent_type', 'health')
    prompt = (data.get('prompt') or '').strip()

    if not prompt:
        return JsonResponse({'error': 'Prompt cannot be empty'}, status=400)

    insights = _get_user_insights(request.user)
    reply = ""
    cards = None
    parsed_plan = None

    if agent_type == 'health':
        reply = health_agent_reply(insights, prompt)
        m = re.search(r"```json\s*(\{[\s\S]*?\})\s*```", reply)
        if m:
            try:
                blob = json.loads(m.group(1))
                cards = blob.get('cards')
            except Exception:
                pass
    elif agent_type == 'loan':
        reply = loan_agent_reply(insights, prompt)
    elif agent_type == 'invest':
        reply = invest_agent_reply(insights, prompt)
        m = re.search(r"```json\s*(\{[\s\S]*?\})\s*```", reply)
        if m:
            try:
                parsed_plan = json.loads(m.group(1))
            except Exception:
                pass

    return JsonResponse({
        'ok': True,
        'agent_type': agent_type,
        'reply': reply,
        'cards': cards,
        'parsed_plan': parsed_plan
    })


@login_required
def health_agent(request):
    insights = _get_user_insights(request.user)
    default_adults = 2
    default_kids = 1
    adults = int(request.POST.get('adults', default_adults) or default_adults)
    kids = int(request.POST.get('kids', default_kids) or default_kids)

    private_recs, govt_recs = recommend_health_plans(adults, kids)
    reply = None
    health_cards = None

    if request.method == 'POST' and request.POST.get('form_type') == 'chat':
        prompt = request.POST.get('prompt', '').strip()
        if prompt:
            reply = health_agent_reply(insights, prompt)
            m = re.search(r"```json\s*(\{[\s\S]*?\})\s*```", reply)
            if m:
                try:
                    blob = json.loads(m.group(1))
                    health_cards = blob.get('cards')
                except Exception:
                    pass

    return render(request, 'agents/health.html', {
        'insights': insights,
        'adults': adults,
        'kids': kids,
        'private_recs': private_recs,
        'govt_recs': govt_recs,
        'reply': reply,
        'health_cards': health_cards,
    })


@login_required
def loan_agent(request):
    insights = _get_user_insights(request.user)
    reply = None
    if request.method == 'POST':
        prompt = request.POST.get('prompt', '').strip()
        if prompt:
            reply = loan_agent_reply(insights, prompt)

    return render(request, 'agents/loan.html', {
        'insights': insights,
        'nbfcs': NBFC_LIST,
        'reply': reply,
    })


@login_required
def invest_agent(request):
    insights = _get_user_insights(request.user)
    daily_sip = insights.get('daily_micro_sip', 75)
    sip_monthly = float(request.POST.get('sip', insights.get('monthly_recommended_sip', 2500)) or 2500)
    sip_rate = float(request.POST.get('rate', '0.12') or 0.12)
    sip_years = int(request.POST.get('years', '5') or 5)

    years_x, values = sip_projection(sip_monthly, sip_rate, sip_years)
    products = get_invest_products()
    parsed_plan = None
    reply = None

    if request.method == 'POST' and request.POST.get('form_type') == 'chat':
        prompt = request.POST.get('prompt', '').strip()
        if prompt:
            reply = invest_agent_reply(insights, prompt)
            m = re.search(r"```json\s*(\{[\s\S]*?\})\s*```", reply)
            if m:
                try:
                    parsed_plan = json.loads(m.group(1))
                except Exception:
                    pass

    projected_corpus = values[-1] if values else 0

    return render(request, 'agents/invest.html', {
        'insights': insights,
        'sip_monthly': sip_monthly,
        'sip_rate': sip_rate,
        'sip_years': sip_years,
        'years_x': years_x,
        'values': values,
        'reply': reply,
        'parsed_plan': parsed_plan,
        'products': products,
        'projected_corpus': projected_corpus,
        'daily_sip': daily_sip,
    })
