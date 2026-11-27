import asyncio
import time
import aiohttp
import requests

from Gene_Naming_UniProt.service_config import BASE_URL, MAX_RETRIES, WAIT_TIME


def send_request(ensembl_id, gene_name, retries=0):
    try:
        response = requests.get(BASE_URL, params={"query": ensembl_id})
        response.raise_for_status()  # Raise an HTTPError for bad responses (4xx and 5xx)
        json_res = response.json()
        if json_res:
            return response.json()
        else:
            raise Exception("None jsonn res")

    except Exception as e:
        if retries < MAX_RETRIES:
            time.sleep(WAIT_TIME)
            send_request(ensembl_id, gene_name, retries + 1)  # Retry
        else:
            raise Exception(f"Error fetching Gene_Id:{ensembl_id} Error:{e}")
