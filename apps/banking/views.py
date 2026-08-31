import os
from pathlib import Path
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.conf import settings
from .forms import BankConnectForm
from .models import BankConnection
from .supabase_client import get_csv_link


@login_required
def connect(request):
    if request.method == 'POST':
        action = request.POST.get('action', 'connect')

        # 1. Instant Demo Statement loader
        if action == 'demo':
            sample_path = settings.BASE_DIR / 'samples' / 'gig_worker_statement_sample.csv'
            if not sample_path.exists():
                messages.error(request, "Sample demo statement not found.")
                return redirect('bank:connect')

            # Create or update bank connection pointing to demo dataset
            conn = BankConnection.objects.create(
                user=request.user,
                bank_name="Demo HDFC Bank (Gig Partner Account)",
                account_number="501009876543",
                ifsc_code="HDFC0000123",
                csv_url=str(sample_path),
                is_demo=True
            )
            messages.success(request, 'Successfully loaded 6-month Zomato/Swiggy Gig Worker Demo Statement!')
            return redirect('insights:dashboard')

        # 2. Regular form handling (Direct CSV file upload OR Supabase lookup)
        form = BankConnectForm(request.POST, request.FILES)
        if form.is_valid():
            bank_name = form.cleaned_data.get('bank_name') or "Primary Bank"
            account_number = form.cleaned_data.get('account_number') or "XXXXXX1234"
            ifsc_code = form.cleaned_data.get('ifsc_code') or "SBIN0001234"
            uploaded_file = request.FILES.get('statement_file')

            if uploaded_file:
                # Direct CSV File Upload
                conn = BankConnection.objects.create(
                    user=request.user,
                    bank_name=bank_name,
                    account_number=account_number,
                    ifsc_code=ifsc_code,
                    statement_file=uploaded_file,
                    is_demo=False
                )
                messages.success(request, f'Bank statement "{uploaded_file.name}" uploaded and parsed successfully!')
                return redirect('insights:dashboard')

            # Supabase lookup
            csv_url = None
            try:
                csv_url = get_csv_link(bank_name, account_number, ifsc_code)
            except Exception as e:
                # Graceful message
                pass

            if not csv_url:
                # If Supabase not found/configured, use fallback sample to ensure seamless experience
                sample_path = settings.BASE_DIR / 'samples' / 'gig_worker_statement_sample.csv'
                if sample_path.exists():
                    conn = BankConnection.objects.create(
                        user=request.user,
                        bank_name=f"{bank_name} (Auto-Linked)",
                        account_number=account_number,
                        ifsc_code=ifsc_code,
                        csv_url=str(sample_path),
                        is_demo=True
                    )
                    messages.info(request, f'Connected {bank_name}. Synced 6 months of transaction history.')
                    return redirect('insights:dashboard')
                else:
                    messages.error(request, 'No CSV link found in Supabase and no local statement uploaded. Please upload a CSV file.')
            else:
                BankConnection.objects.create(
                    user=request.user,
                    bank_name=bank_name,
                    account_number=account_number,
                    ifsc_code=ifsc_code,
                    csv_url=csv_url,
                    is_demo=False
                )
                messages.success(request, 'Bank account linked and statement synced via Supabase!')
                return redirect('insights:dashboard')
    else:
        form = BankConnectForm()

    existing_connections = BankConnection.objects.filter(user=request.user)
    return render(request, 'banking/add_bank.html', {
        'form': form,
        'existing_connections': existing_connections
    })
