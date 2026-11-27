import pandas as pd

def aggregate_targets(df, groupby_col, target_col):
    """
    Aggregates target information for each drug, concatenating all unique target values for duplicates.
    Removes extra 'not found' if real targets exist.
    """
    def agg_targets(series):
        items = [str(x).strip() for x in series if pd.notna(x) and str(x).strip() != ""]
        found = [x for x in items if x.lower() != "not found"]
        if found:
            return ", ".join(sorted(set(found)))
        return "not found"
    try:
        return df.groupby(groupby_col, as_index=False)[target_col].agg(agg_targets)
    except Exception as e:
        raise RuntimeError(f"Failed during aggregation of {target_col}: {e}")

def clean_final_targets_df(df: pd.DataFrame) -> pd.DataFrame:
    """
    Cleans the merged therapeutic targets DataFrame:
    - Strips leading/trailing spaces in all string columns.
    - For all target columns, removes double commas, trims whitespace, and collapses duplicates.
    """
    try:
        # Strip spaces from all string columns
        for col in df.select_dtypes(include='object').columns:
            df[col] = df[col].astype(str).str.strip()
        
        # Clean each of the targets columns
        target_cols = [c for c in df.columns if c.startswith("Drug Targets")]
        for col in target_cols:
            def tidy_cell(val):
                if pd.isna(val) or str(val).strip() == "":
                    return "not found"
                # Remove leading/trailing commas and spaces
                val = str(val).strip().strip(",")
                # Collapse multiple spaces and commas
                val = val.replace(",,", ",")
                # Remove duplicate entries while preserving order
                items = [item.strip() for item in val.split(",") if item.strip()]
                items = list(dict.fromkeys(items))
                # Remove 'not found' if other entries exist
                if len(items) > 1 and "not found" in [x.lower() for x in items]:
                    items = [x for x in items if x.lower() != "not found"]
                return ", ".join(items) if items else "not found"
            df[col] = df[col].apply(tidy_cell)
        return df
    except Exception as e:
        raise RuntimeError(f"Failed during cleaning of merged DataFrame: {e}")

def combine_therapeutic_targets_from_dfs(
    main_df: pd.DataFrame,
    drugbank_df: pd.DataFrame,
    ttd_df: pd.DataFrame,
    pandrug_df: pd.DataFrame
) -> pd.DataFrame:
    """
    Merges DrugBank, PanDrugs, and TTD targets onto the main therapeutics DataFrame.
    Each set of targets becomes its own column.
    Returns a clean, merged DataFrame.
    """
    try:
        agg_drugbank = aggregate_targets(drugbank_df, "Drug Name", "Drug Targets DrugBank")
        agg_ttd      = aggregate_targets(ttd_df, "Drug Name", "Drug Targets TTD")
        agg_pandrug  = aggregate_targets(pandrug_df, "Drug Name", "Drug Targets PanDrugs")

        merged = main_df.copy()
        merged = merged.merge(agg_drugbank, on="Drug Name", how="left")
        merged = merged.merge(agg_ttd,      on="Drug Name", how="left")
        merged = merged.merge(agg_pandrug,  on="Drug Name", how="left")

        merged = clean_final_targets_df(merged)
        return merged
    except Exception as e:
        raise RuntimeError(f"Failed to combine DataFrames: {e}")
