import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'finapps.settings')
django.setup()

from django.core.management import call_command

print("--- Running makemigrations ---")
call_command('makemigrations')

print("--- Running migrate ---")
call_command('migrate')

print("--- Running seed_demo_data ---")
call_command('seed_demo_data')

print("--- All migrations and seed finished successfully! ---")
