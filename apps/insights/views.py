import json
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from apps.accounts.models import Profile
from apps.banking.models import BankConnection
from .ml_engine import compute_insights


@login_required
def dashboard(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)

    bank = BankConnection.objects.filter(user=request.user).first()
    if not bank:
        # Check if sample statement is available to auto-initialize for smooth demo
        sample_path = settings.BASE_DIR / 'samples' / 'gig_worker_statement_sample.csv'
        if sample_path.exists():
            bank = BankConnection.objects.create(
                user=request.user,
                bank_name="Demo HDFC Bank (Auto-Initialized)",
                account_number="501009876543",
                ifsc_code="HDFC0000123",
                csv_url=str(sample_path),
                is_demo=True
            )
            messages.info(request, "Auto-connected sample gig statement for immediate preview.")
        else:
            messages.info(request, 'Link a bank account or upload a statement to view insights.')
            return redirect('bank:connect')

    source = bank.get_source()
    if not source:
        sample_path = settings.BASE_DIR / 'samples' / 'gig_worker_statement_sample.csv'
        source = str(sample_path) if sample_path.exists() else None

    if not source:
        messages.error(request, 'No statement data source available. Please upload a statement CSV.')
        return redirect('bank:connect')

    try:
        income_val = float(profile.monthly_income) if profile and profile.monthly_income else 0.0
        insights = compute_insights(source, monthly_income=income_val)
    except Exception as e:
        messages.error(request, f'Failed to compute insights: {e}')
        return render(request, 'insights/dashboard.html', {'insights': None, 'bank': bank})

    return render(request, 'insights/dashboard.html', {
        'insights': insights,
        'insights_json': json.dumps(insights),
        'bank': bank,
        'profile': profile,
    })
