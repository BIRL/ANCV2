import os
import json
from dataclasses import dataclass
from typing import List, Literal
from dotenv import load_dotenv
from urllib.parse import urlparse

EnvironmentKind = Literal["production", "debug", "development"]


@dataclass(frozen=True)
class DeploymentEnvironment:
    kind: EnvironmentKind
    label: str
    subject_tag: str

# Load environment variables if not already loaded
load_dotenv()


def _is_local_client_url(url: str) -> bool:
    host = (urlparse(url).hostname or "").lower()
    return host in ("localhost", "127.0.0.1", "::1")


def get_public_client_url() -> str:
    """
    Base URL for user-facing links (emails, deep links).

    CLIENT_URL is a CORS allowlist and often lists localhost first in dev.
    Use PUBLIC_CLIENT_URL in production, or include the public origin in CLIENT_URL.
    """
    explicit = (os.getenv("PUBLIC_CLIENT_URL") or "").strip()
    if explicit:
        return explicit.rstrip("/")

    raw = os.getenv("CLIENT_URL", "")
    if not raw:
        return ""

    try:
        urls = json.loads(raw)
    except json.JSONDecodeError:
        return raw.strip().rstrip("/")

    if not isinstance(urls, list):
        return str(urls).strip().rstrip("/")

    for url in urls:
        if isinstance(url, str) and url.strip() and not _is_local_client_url(url):
            return url.strip().rstrip("/")

    if urls and isinstance(urls[0], str):
        return urls[0].strip().rstrip("/")
    return ""


def _parse_app_env(raw: str) -> EnvironmentKind | None:
    value = raw.strip().lower()
    if value in ("production", "prod", "live"):
        return "production"
    if value in ("debug",):
        return "debug"
    if value in ("development", "dev", "local"):
        return "development"
    return None


def _deployment_environment_from_kind(kind: EnvironmentKind) -> DeploymentEnvironment:
    labels = {
        "production": ("Live production", "PROD"),
        "debug": ("Debug / local testing", "DEBUG"),
        "development": ("Development", "DEV"),
    }
    label, subject_tag = labels[kind]
    return DeploymentEnvironment(kind=kind, label=label, subject_tag=subject_tag)


def get_deployment_environment() -> DeploymentEnvironment:
    """
    Resolve the deployment environment for admin email banners and subject tags.

    Set APP_ENV explicitly (recommended): production | debug | development
    Aliases: APP_ENVIRONMENT, ENVIRONMENT

    When unset, infers from RAY_LOCAL_MODE and PUBLIC_CLIENT_URL / CLIENT_URL.
    """
    for var_name in ("APP_ENV", "APP_ENVIRONMENT", "ENVIRONMENT"):
        raw = (os.getenv(var_name) or "").strip()
        if raw:
            kind = _parse_app_env(raw)
            if kind:
                return _deployment_environment_from_kind(kind)

    ray_local = (os.getenv("RAY_LOCAL_MODE") or "").strip().lower() in ("true", "1", "yes")
    if ray_local:
        return _deployment_environment_from_kind("development")

    client_url = get_public_client_url()
    if not client_url or _is_local_client_url(client_url):
        return _deployment_environment_from_kind("debug")

    return _deployment_environment_from_kind("production")


def get_admin_emails() -> List[str]:
    """
    Get the list of admin emails from environment variables.
    
    Returns:
        List[str]: A list of admin email addresses
    """
    # Try to get admin emails as a JSON array string
    admin_emails_str = os.getenv('ADMIN_EMAILS')
    
    # If not found, try the single admin email format
    if not admin_emails_str:
        single_admin_email = os.getenv('ADMIN_EMAIL')
        if single_admin_email:
            return [single_admin_email]
        
        # Default fallback email if no configuration is found
        return ["sultanfarooka@gmail.com"]
    
    try:
        # Parse JSON array string into Python list
        admin_emails = json.loads(admin_emails_str)
        
        # Validate that we have a list of strings
        if isinstance(admin_emails, list) and all(isinstance(email, str) for email in admin_emails):
            return admin_emails
        else:
            # If format is invalid, return default
            return ["sultanfarooka@gmail.com"]
    except json.JSONDecodeError:
        # If JSON parsing fails, treat as comma-separated list
        return [email.strip() for email in admin_emails_str.split(',')] 