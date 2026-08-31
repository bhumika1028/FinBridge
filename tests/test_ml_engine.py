import os
import io
import pytest
import pandas as pd
from pathlib import Path
from apps.insights.ml_engine import compute_insights


def test_compute_insights_from_sample_csv():
    base_dir = Path(__file__).resolve().parent.parent
    sample_csv = base_dir / 'samples' / 'gig_worker_statement_sample.csv'
    assert sample_csv.exists(), "Sample CSV dataset must exist."

    insights = compute_insights(str(sample_csv), monthly_income=38000.0)

    # Assert essential keys exist
    assert 'risk_score' in insights
    assert 'volatility_index' in insights
    assert 'runway_months' in insights
    assert 'runway_days' in insights
    assert 'daily_micro_sip' in insights
    assert 'platform_earnings' in insights
    assert 'welfare_schemes' in insights

    # Assert mathematical bounds
    assert 0.0 <= insights['risk_score'] <= 100.0
    assert 0.0 <= insights['volatility_index'] <= 100.0
    assert insights['runway_months'] >= 0.0
    assert insights['daily_micro_sip'] >= 30.0

    # Assert gig platform detection works
    platforms = insights['platform_earnings']
    assert 'Zomato' in platforms or 'Swiggy' in platforms, "Must detect Zomato/Swiggy payouts from sample CSV"


def test_compute_insights_from_raw_dataframe():
    df = pd.DataFrame({
        'txn_date': ['2024-01-01', '2024-01-05', '2024-01-10', '2024-02-01', '2024-02-15'],
        'description': ['SWIGGY PAYOUT', 'HPCL PETROL', 'HOUSE RENT', 'ZOMATO CR', 'DMART GROCERY'],
        'type': ['credit', 'debit', 'debit', 'credit', 'debit'],
        'amount': [10000, 400, 5000, 12000, 2000]
    })

    insights = compute_insights(df, monthly_income=25000.0)
    assert insights['income_per_month'] == 25000.0
    assert len(insights['months_covered']) == 2
    assert insights['total_spend_period'] == 7400.0


def test_compute_insights_error_on_empty():
    empty_df = pd.DataFrame()
    with pytest.raises(ValueError):
        compute_insights(empty_df, monthly_income=20000.0)
