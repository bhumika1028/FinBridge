import os
from django.core.management.base import BaseCommand
from django.contrib.auth.models import User
from django.conf import settings
from apps.accounts.models import Profile, APIToken
from apps.banking.models import BankConnection


class Command(BaseCommand):
    help = "Seeds a complete, presentation-ready demo gig worker profile with linked 6-month statement."

    def handle(self, *args, **options):
        username = "demo_worker"
        password = "password123"
        email = "rahul.gigpartner@example.com"

        user, created = User.objects.get_or_create(username=username, defaults={
            'email': email,
            'first_name': 'Rahul',
            'last_name': 'Sharma'
        })
        user.set_password(password)
        user.save()

        # Create Profile
        profile, _ = Profile.objects.get_or_create(user=user, defaults={
            'phone': '9876543210',
            'monthly_income': 38000.0,
            'gig_platforms': 3,
            'family_members': 3
        })
        profile.monthly_income = 38000.0
        profile.gig_platforms = 3
        profile.family_members = 3
        profile.save()

        # Create APIToken
        token_obj, _ = APIToken.objects.get_or_create(user=user, defaults={
            'token': 'demo_bearer_token_finbridge_2025'
        })

        # Connect sample statement
        sample_path = settings.BASE_DIR / 'samples' / 'gig_worker_statement_sample.csv'
        BankConnection.objects.filter(user=user).delete()
        BankConnection.objects.create(
            user=user,
            bank_name="HDFC Bank (Zomato Payout Account)",
            account_number="501009876543",
            ifsc_code="HDFC0000123",
            csv_url=str(sample_path),
            is_demo=True
        )

        self.stdout.write(self.style.SUCCESS(
            f"Successfully seeded demo account!\n"
            f"  Username: {username}\n"
            f"  Password: {password}\n"
            f"  API Token: {token_obj.token}\n"
            f"  Statement: {sample_path.name}"
        ))
