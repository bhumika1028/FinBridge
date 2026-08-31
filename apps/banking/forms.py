from django import forms
from .models import BankConnection


class BankConnectForm(forms.Form):
    bank_name = forms.CharField(max_length=100, required=False, initial="HDFC Bank", widget=forms.TextInput(attrs={
        'placeholder': 'e.g., HDFC Bank, State Bank of India'
    }))
    account_number = forms.CharField(max_length=50, required=False, initial="501004928172", widget=forms.TextInput(attrs={
        'placeholder': 'e.g., 501004928172'
    }))
    ifsc_code = forms.CharField(max_length=20, required=False, initial="HDFC0001234", widget=forms.TextInput(attrs={
        'placeholder': 'e.g., HDFC0001234'
    }))
    statement_file = forms.FileField(required=False, label="Upload Bank Statement CSV", help_text="Upload your 3-6 month transaction statement CSV")
