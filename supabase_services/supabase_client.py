import os
from typing import Optional

from supabase import ClientOptions, create_client, Client
from dotenv import load_dotenv

# Load environment variables from .env file (driver / local processes)
load_dotenv()

_client: Optional[Client] = None


def _supabase_url() -> Optional[str]:
    return os.getenv("SUPABASE_URL")


def _supabase_key() -> Optional[str]:
    return os.getenv("SUPABASE_KEY")


def get_supabase_client() -> Client:
    """
    Initialize and return a Supabase client with optimized settings for large file uploads.
    Lazily created so Ray workers do not fail at import time before runtime env is applied.
    """
    global _client
    if _client is not None:
        return _client

    url = _supabase_url()
    key = _supabase_key()


    if not url or not key:
        raise ValueError(
            "Supabase credentials are not set in the environment variables."
        )

    options = ClientOptions(
        postgrest_client_timeout=3600,
        storage_client_timeout=3600,
        function_client_timeout=3600,
    )
    _client = create_client(url, key, options=options)
    return _client


class _SupabaseClientProxy:
    """Defer client creation until first use (safe for Ray worker imports)."""

    def __getattr__(self, name: str):
        return getattr(get_supabase_client(), name)


supabase_client = _SupabaseClientProxy()
