import os
from typing import Optional

try:
    from supabase import create_client, Client
except ImportError:
    create_client = None
    Client = None

SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')

_client: Optional[Client] = None

def get_client():
    global _client
    if create_client is None:
        raise RuntimeError('supabase Python package is not installed')
    if _client is None:
        if not SUPABASE_URL or not SUPABASE_KEY:
            raise RuntimeError('Supabase credentials are not configured in .env')
        _client = create_client(SUPABASE_URL, SUPABASE_KEY)
    return _client


def get_csv_link(bank_name: str, account_number: str, ifsc_code: str) -> Optional[str]:
    if create_client is None:
        return None
    try:
        client = get_client()
        res = client.table('bank_accounts').select('csv_data_links') \
            .eq('bank_name', bank_name) \
            .eq('account_number', account_number) \
            .eq('ifsc_code', ifsc_code) \
            .maybe_single() \
            .execute()
        data = getattr(res, 'data', None)
        if data and isinstance(data, dict):
            return data.get('csv_data_links')
    except Exception:
        return None
    return None
