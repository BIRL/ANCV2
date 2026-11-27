import os
import time
import json
import concurrent.futures
import requests
import pandas as pd
from requests.exceptions import ConnectionError as RequestsConnectionError

from utilities.pandrugs_api import build_genedrug_url


def get_pandrug_targets(processed_drug_df: pd.DataFrame, json_output_dir: str = "pandrugs_json", max_workers: int = 10) -> tuple[pd.DataFrame, dict, dict]:
    """
    Fetch PanDrugs gene targets for each drug in 'Processed Drug Name'.
    This function is responsible for:
    1. Creating and populating the 'Drug Targets PanDrugs' column
    2. Querying the PanDrugs API for each unique processed drug name
    3. Saving JSON responses for future reference
    
    Required input columns:
    - Drug Name
    - Processed Drug Name

    Args:
        processed_drug_df (pd.DataFrame): Input DataFrame with required columns
        json_output_dir (str): Path to store JSON responses
        max_workers (int): Number of parallel threads for API calls

    Returns:
        tuple: (
            DataFrame with added 'Drug Targets PanDrugs' column,
            dict of drug_name -> gene targets,
            dict of drug_name -> raw JSON response
        )
    
    Raises:
        ValueError: If required columns are missing
    """
    # Validate required columns
    required_columns = {"Drug Name", "Processed Drug Name"}
    missing_columns = required_columns - set(processed_drug_df.columns)
    if missing_columns:
        raise ValueError(f"Missing required columns: {missing_columns}")
    
    # Create a copy to avoid modifying the input DataFrame
    df = processed_drug_df.copy()
    
    # Initialize the PanDrugs column (will be updated with actual targets)
    df["Drug Targets PanDrugs"] = "not found"
    try:
        os.makedirs(json_output_dir, exist_ok=True)
    except Exception as e:
        print(f"Error creating directory {json_output_dir}: {e}")
        return None, {}, {}

    # Get unique drug names for API querying, excluding "not processed" entries
    try:
        unique_drug_names = df[
            (df["Processed Drug Name"].notna()) & 
            (df["Processed Drug Name"] != "not processed")
        ]["Processed Drug Name"].unique()
    except Exception as e:
        print(f"Error extracting unique drug names: {e}")
        return None, {}, {}

    # Dictionary to collect results
    results_dict = {}
    raw_json_dict = {}

    # Parallel API calls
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

    # Map back into the original DataFrame (preserving row count)
    try:
        df["Drug Targets PanDrugs"] = df["Processed Drug Name"].map(
            lambda name: results_dict.get(name, "not found")
        )
    except Exception as e:
        print(f"Error mapping results to DataFrame: {e}")
        return None, results_dict, raw_json_dict
    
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
            # Do NOT save raw JSON to disk anymore
            # json_path = os.path.join(output_dir, f"{drug_name}.json")
            # with open(json_path, "w", encoding="utf-8") as f:
            #     json.dump(json_data, f, indent=2)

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
