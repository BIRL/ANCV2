import os
from urllib.parse import quote

from dotenv import load_dotenv

load_dotenv()

_DEFAULT_BASE_URL = "https://www.pandrugs.org/pandrugs-backend"

_GENEDRUG_QUERY = (
    "cancerDrugStatus=APPROVED&cancerDrugStatus=CLINICAL_TRIALS"
    "&nonCancerDrugStatus=CLINICAL_TRIALS&nonCancerDrugStatus=EXPERIMENTAL"
    "&nonCancerDrugStatus=APPROVED&biomarker=true&pathwayMember=true"
    "&directTarget=true&geneDependency=true"
)


def get_pandrugs_api_base_url() -> str:
    """PanDrugs backend base URL (no trailing slash), from PANDRUGS_API_BASE_URL."""
    return (os.getenv("PANDRUGS_API_BASE_URL") or _DEFAULT_BASE_URL).rstrip("/")


def build_genedrug_url(drug_name: str) -> str:
    """Build the PanDrugs genedrug API URL for a drug name."""
    base = get_pandrugs_api_base_url()
    return f"{base}/api/genedrug?drug={quote(drug_name)}&{_GENEDRUG_QUERY}"
