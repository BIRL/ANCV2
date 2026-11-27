import pandas as pd
import re

def clean_name_for_drugbank(name: str) -> str:
    """
    Normalize and clean a drug name for matching.

    Args:
        name (str): The drug name (from common name or synonyms).

    Returns:
        str: Cleaned, lower-case drug name.
    """
    name = name.lower().strip().strip('-')
    # Remove multiple spaces and unwanted chars
    name = re.sub(r'\s+', ' ', name)
    return name

def build_drugbank_mapping(
    carrier_polypeptide_df: pd.DataFrame,
    enzyme_polypeptide_df: pd.DataFrame,
    target_polypeptide_df: pd.DataFrame,
    transporter_polypeptide_df: pd.DataFrame
) -> pd.DataFrame:
    """
    Merge DrugBank polypeptide files, filter for human drugs, and explode Drug IDs.

    Args:
        carrier_polypeptide_df (pd.DataFrame)
        enzyme_polypeptide_df (pd.DataFrame)
        target_polypeptide_df (pd.DataFrame)
        transporter_polypeptide_df (pd.DataFrame)

    Returns:
        pd.DataFrame: DataFrame with columns ['Drug IDs', 'Gene Name'] (exploded by Drug IDs).
    """
    try:
        all_db_df = pd.concat([
            carrier_polypeptide_df,
            enzyme_polypeptide_df,
            target_polypeptide_df,
            transporter_polypeptide_df
        ], ignore_index=True)

        all_db_df = all_db_df[all_db_df["Species"] == "Humans"]
        all_db_df = all_db_df[['ID', 'Gene Name', 'Drug IDs']].dropna(subset=['Drug IDs'])
        all_db_df['Drug IDs'] = all_db_df['Drug IDs'].astype(str).str.split('; ')
        exploded_db_df = all_db_df.explode('Drug IDs')
        return exploded_db_df
    except Exception as e:
        print(f"Error in build_drugbank_mapping: {e}")
        return None

def build_name_to_dbid_mapping(vocab_df: pd.DataFrame) -> dict:
    """
    Create a mapping from all possible drug names (common + synonyms) to DrugBank ID.

    Args:
        vocab_df (pd.DataFrame): DataFrame with 'Common name', 'DrugBank ID', and 'Synonyms'.

    Returns:
        dict: {processed_name: DrugBank ID}
    """
    name_to_dbid = {}
    try:
        for _, row in vocab_df.iterrows():
            dbid = row["DrugBank ID"]
            # Start with common name
            names = [str(row["Common name"])]
            # Add variants from synonyms (split on '|')
            if pd.notna(row.get("Synonyms", "")):
                for item in str(row["Synonyms"]).split("|"):
                    item = item.strip()
                    if item:
                        # Also split by comma/semicolon within synonyms for more granularity
                        subitems = [s.strip() for s in re.split(r'[;,]', item) if s.strip()]
                        names.extend(subitems)
            # Map each cleaned name to this DrugBank ID
            for name in names:
                cleaned = clean_name_for_drugbank(name)
                if cleaned:
                    name_to_dbid[cleaned] = dbid
        return name_to_dbid
    except Exception as e:
        print(f"Error in build_name_to_dbid_mapping: {e}")
        return {}

def build_dbid_to_genes_mapping(exploded_db_df: pd.DataFrame) -> dict:
    """
    Map DrugBank ID to a comma-separated string of gene names.

    Args:
        exploded_db_df (pd.DataFrame): DataFrame with 'Drug IDs' and 'Gene Name'.

    Returns:
        dict: {DrugBank ID: 'GENE1, GENE2, ...'}
    """
    try:
        return (
            exploded_db_df.groupby('Drug IDs')['Gene Name']
            .apply(lambda x: ", ".join(sorted(set(g for g in x if pd.notna(g)))))
            .to_dict()
        )
    except Exception as e:
        print(f"Error in build_dbid_to_genes_mapping: {e}")
        return {}

def clean_drugbank_targets_column(
    df: pd.DataFrame,
    col: str = "Drug Targets DrugBank"
) -> pd.DataFrame:
    """
    Clean the DrugBank targets column: fix delimiters, remove empties/dupes.

    Args:
        df (pd.DataFrame): DataFrame to clean.
        col (str): Column name to clean.

    Returns:
        pd.DataFrame: Cleaned DataFrame.
    """
    try:
        def clean_cell(val):
            if pd.isna(val) or str(val).strip() == "":
                return "not found"
            s = str(val).replace(";", ",")
            while ",," in s:
                s = s.replace(",,", ",")
            s = s.strip().strip(",").strip()
            if s.lower().replace(" ", "") == "notfoundnotfound":
                return "not found"
            while s.startswith(","):
                s = s[1:].strip()
            while s.endswith(","):
                s = s[:-1].strip()
            if s == "":
                return "not found"
            if s.lower() != "not found":
                genes = [g.strip() for g in s.split(",") if g.strip() and g.lower() != "not found"]
                genes = list(dict.fromkeys(genes))
                s = ", ".join(genes)
                if not genes:
                    return "not found"
                return s
            return s
        df[col] = df[col].apply(clean_cell)
        return df
    except Exception as e:
        print(f"Error in clean_drugbank_targets_column: {e}")
        return df

def map_drugbank_targets_to_drugs(
    processed_drug_df: pd.DataFrame,
    carrier_polypeptide_df: pd.DataFrame,
    enzyme_polypeptide_df: pd.DataFrame,
    target_polypeptide_df: pd.DataFrame,
    transporter_polypeptide_df: pd.DataFrame,
    vocab_df: pd.DataFrame
) -> pd.DataFrame:
    """
    Main function: Map DrugBank gene targets to processed drug DataFrame.

    Args:
        processed_drug_df (pd.DataFrame): Must have 'Processed Drug Name'.
        carrier_polypeptide_df (pd.DataFrame)
        enzyme_polypeptide_df (pd.DataFrame)
        target_polypeptide_df (pd.DataFrame)
        transporter_polypeptide_df (pd.DataFrame)
        vocab_df (pd.DataFrame): Must have 'Common name', 'DrugBank ID', 'Synonyms'

    Returns:
        pd.DataFrame: Updated processed_drug_df with new col 'Drug Targets DrugBank'
    """
    try:
        # Step 1: Lowercase all drug names to normalize
        processed_drug_df = processed_drug_df.copy()
        processed_drug_df['Processed Drug Name'] = processed_drug_df['Processed Drug Name'].str.lower()

        # Step 2: Prepare DrugBank name mappings
        exploded_db_df = build_drugbank_mapping(
            carrier_polypeptide_df,
            enzyme_polypeptide_df,
            target_polypeptide_df,
            transporter_polypeptide_df
        )
        name_to_dbid = build_name_to_dbid_mapping(vocab_df)
        dbid_to_genes = build_dbid_to_genes_mapping(exploded_db_df)

        # Step 3: Map targets by processed name, using both main and synonym variants
        def get_targets(drug_name):
            cleaned = clean_name_for_drugbank(drug_name)
            dbid = name_to_dbid.get(cleaned)
            if not dbid or pd.isna(dbid):
                return "not found"
            genes = dbid_to_genes.get(dbid)
            return genes if genes and genes.strip() else "not found"

        processed_drug_df["Drug Targets DrugBank"] = processed_drug_df["Processed Drug Name"].map(get_targets)
        processed_drug_df = clean_drugbank_targets_column(processed_drug_df, col="Drug Targets DrugBank")
        return processed_drug_df
    except Exception as e:
        print(f"Error in map_drugbank_targets_to_drugs: {e}")
        return processed_drug_df

# Example usage (commented):
# result_df = map_drugbank_targets_to_drugs(
#     processed_drug_df, carrier_df, enzyme_df, target_df, transporter_df, vocab_df
# )
