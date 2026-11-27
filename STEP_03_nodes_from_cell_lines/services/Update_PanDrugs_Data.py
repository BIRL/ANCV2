import time
import concurrent.futures
from requests.exceptions import ConnectionError as RequestsConnectionError
import requests 
import pandas as pd
from file_paths_enum import file_paths  
from utils import check_files_exist
from STEP_03_nodes_from_cell_lines.services.processing_drug_names import process_drug_names
from utilities.pandrugs_api import build_genedrug_url

def get_pandrug_targets(processed_drug_df: pd.DataFrame, json_output_dir: str = "pandrugs_json", max_workers: int = 10) -> tuple[pd.DataFrame, dict, dict]:
    """
    Fetch PanDrugs gene targets for each drug in 'Drug Name'.
    Returns a DataFrame with only 'Drug Name', 'Processed Drug Name', and 'Drug Targets PanDrugs'.
    """
    # Ensure we have both columns
    if 'Processed Drug Name' not in processed_drug_df.columns:
        # Generate processed drug names from 'Drug Name'
        processed_names_df = process_drug_names(processed_drug_df)
    else:
        processed_names_df = processed_drug_df[["Drug Name", "Processed Drug Name"]].drop_duplicates().reset_index(drop=True)

    # Merge with any extra columns if needed (but we only want the three columns in the end)
    df = processed_names_df.copy()
    df["Drug Targets PanDrugs"] = "not found"

    # Get unique processed drug names for API querying
    try:
        unique_drug_names = df[
            (df["Drug Name"].notna()) &
            (df["Drug Name"] != "not processed")
        ]["Drug Name"].unique()
    except Exception as e:
        print(f"Error extracting unique drug names: {e}")
        return None, {}, {}

    results_dict = {}
    raw_json_dict = {}

    # Parallel API calls (unchanged)
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max_workers) as executor:
            futures = {
                executor.submit(fetch_targets_and_save_json, drug, json_output_dir): drug
                for drug in unique_drug_names
            }
            for future in concurrent.futures.as_completed(futures):
                try:
                    drug_name, targets, raw_json = future.result()
                    results_dict[drug_name] = targets
                    raw_json_dict[drug_name] = raw_json
                except Exception as e:
                    print(f"Error in future for drug: {futures[future]}: {e}")
    except Exception as e:
        print(f"Error in parallel API calls: {e}")
        return None, {}, {}

    # Map back into the DataFrame
    try:
        df["Drug Targets PanDrugs"] = df["Drug Name"].map(
            lambda name: results_dict.get(name, "not found")
        )
    except Exception as e:
        print(f"Error mapping results to DataFrame: {e}")
        return None, results_dict, raw_json_dict

    # Only keep the three columns, deduplicated
    df = df[["Drug Name", "Processed Drug Name", "Drug Targets PanDrugs"]].drop_duplicates().reset_index(drop=True)
    return df, results_dict, raw_json_dict


def fetch_targets_and_save_json(drug_name: str, output_dir: str) -> tuple[str, str, dict]:
    """
    Fetch PanDrugs JSON for a single drug, extract gene targets, and save JSON.

    Args:
        drug_name (str): Drug to query
        output_dir (str): Folder path to save JSON (ignored, kept for compatibility)

    Returns:
        tuple: (drug_name, target_string or 'not found', raw JSON dict)
    """
    try:
        print(f"[PanDrugs] Querying: {drug_name}")
        json_data = fetch_pandrug_json(drug_name)

        if json_data:
            targets = extract_gene_targets(json_data)
            if targets:
                return drug_name, ", ".join(sorted(targets)), json_data

        return drug_name, "not found", json_data if json_data else {}
    except Exception as e:
        print(f"Error in fetch_targets_and_save_json for {drug_name}: {e}")
        return drug_name, "not found", {}


def fetch_pandrug_json(drug_name: str, retries: int = 3, delay: int = 5) -> dict | None:
    """
    Send GET request to PanDrugs API for one drug.

    Returns:
        dict or None
    """
    url = build_genedrug_url(drug_name)

    for attempt in range(1, retries + 1):
        try:
            response = requests.get(url, timeout=20)
            if response.status_code == 200:
                return response.json()
            else:
                print(f"[PanDrugs] Status {response.status_code} for {drug_name}")
                return None
        except RequestsConnectionError as e:
            print(f"[PanDrugs] Connection error for {drug_name}: {e}. Retrying {attempt}/{retries}")
            time.sleep(delay)
        except Exception as e:
            print(f"[PanDrugs] Error for {drug_name}: {e}. Retrying {attempt}/{retries}")
            time.sleep(delay)

    print(f"[PanDrugs] Failed after {retries} attempts: {drug_name}")
    return None


def extract_gene_targets(response_json: dict) -> list[str]:
    """
    Extract gene symbols from PanDrugs response JSON.

    Returns:
        list[str]: Gene symbols or empty list
    """
    try:
        targets = set()
        for group in response_json.get("geneDrugGroup", []):
            for gene in group.get("gene", []):
                symbol = gene.get("geneSymbol")
                if symbol:
                    targets.add(symbol)
        return list(targets)
    except Exception as e:
        print(f"Error extracting gene targets: {e}")
        return []