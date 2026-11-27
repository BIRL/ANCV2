import pandas as pd
import re

#used for processing FDA approved drug names
def extract_processed_names(cell: str) -> list:
    """
    Extracts and cleans drug names from a string using parentheses, commas, and hyphens,
    with special handling for suffixes and combos as described in the requirements.
    - If a name ends with a hyphen and 4 lowercase letters, only the base name is processed (suffix is ignored).
    - Splits on ' and ' for both outer and inner names.
    """
    if not isinstance(cell, str) or cell.strip() in ["-", ""]:
        return []

    processed_names = set()

    # Split the full string into parts (comma-separated values)
    parts = re.split(r',\s*', cell)

    for part in parts:
        part = part.strip()

        # Extract inner and outer names
        inner = re.findall(r'\(([^)]+)\)', part)
        outer = re.sub(r'\([^)]*\)', '', part).strip()

        # Clean and add outer name, also split on ' and '
        if outer:
            for n in outer.split(" and "):
                n = n.strip()
                if n:
                    processed_names.add(clean_name(n))

        # Handle inner names: also split on 'and'
        for name in inner:
            inner_names = [n.strip() for n in name.split(" and ")]
            for n in inner_names:
                processed_names.add(clean_name(n))

    # Now process each name for suffixes and hyphenated combos
    final_names = set()
    for name in processed_names:
        # If name ends with -xxxx (4 lowercase letters), only use the base name
        m = re.match(r"(.+)-([a-z]{4})$", name)
        if m:
            name_to_use = clean_name(m.group(1))
            # Only add the base name, skip the original
            final_names.add(name_to_use)
            continue  # Skip further processing for this name

        # 2. Hyphenated combos
        if "-" in name:
            # For combos like ABVE-PC, AC-T, CARBOPLATIN-TAXOL, Cabozantinib-S-Malate
            parts = name.split("-")
            # Keep the full name
            final_names.add(clean_name(name))
            # For ABVE-PC, also add both parts if >1 char and not just a number
            for p in parts:
                if len(p) > 1 and re.search(r'[a-zA-Z]', p) and not p.isdigit():
                    final_names.add(clean_name(p))
            if len(parts) == 2 and len(parts[0]) > 1:
                final_names.add(clean_name(parts[0]))
            if len(parts) == 3:
                if len(parts[0]) > 1:
                    final_names.add(clean_name(parts[0]))
                if len(parts[2]) > 1:
                    final_names.add(clean_name(parts[2]))
        else:
            final_names.add(clean_name(name))

    # Filter invalid names (single chars, numeric, empty, special characters)
    cleaned = [
        name for name in final_names
        if name and len(name) > 1 and re.search(r'[a-zA-Z]', name) and not name.isdigit()
    ]

    return list(set(cleaned))


def clean_name(name: str) -> str:
    """
    Cleans a name string by removing extra dashes, trimming, and normalizing spaces.
    """
    # Remove leading/trailing whitespace and dashes
    name = name.strip().strip("-").strip()
    name = re.sub(r'[-]+', '-', name)  # keep hyphens for combos
    name = re.sub(r'\s+', ' ', name)
    return name


def process_FDA_approved_drug_names(df: pd.DataFrame) -> pd.DataFrame:
    """
    Processes a DataFrame containing 'Drug Name' and 'Brand Name' columns.
    Produces a normalized drug list for querying external drug databases.

    Output columns:
        - Drug Name
        - Drug Name and Brand Name
        - Processed Drug Name
    """
    rows = []

    for _, row in df.iterrows():
        drug_name_col = row.get("Drug Name", None)
        brand_name_col = row.get("Brand Name", None)

        for source_value in [drug_name_col, brand_name_col]:
            if pd.notna(source_value):
                processed_names = extract_processed_names(source_value)
                for name in processed_names:
                    rows.append({
                        "Drug Name": drug_name_col,
                        "Drug Name and Brand Name": source_value,
                        "Processed Drug Name": name
                    })

    return pd.DataFrame(rows).drop_duplicates().reset_index(drop=True)


CLINICAL_TRIAL_EXCLUDE_WORDS = {
    'dose', 'multi-dose', 'single-dose', 'injection', 'infusion', 'oral', 'orally',
    'mg', 'mg/kg', 'ug', 'μg', 'mcg', 'ml', 'iv', 'subcutaneously', 'tablet', 'capsule',
    'intravenous', 'placebo', 'solution', 'study', 'collecting', 'pk', 'data', 'children',
    'once', 'a', 'day', 'every', 'plus', 'with', 'for', 'to', 'treatment', 'therapy',
    'versus', 'vs', 'arm', 'group', 'cohort', 'phase', 'trial', 'Association', 'RT'
}

def extract_trial_drug_names(cell: str) -> list:
    """
    Extracts and cleans drug names from clinical trial entries.
    Handles various formats and combinations found in clinical trial data.
    Returns at least one entry (either processed names or "not processed").
    """
    if not isinstance(cell, str) or cell.strip() in ["-", ""]:
        return ["not processed"]

    # Check for weird special characters that might indicate encoding issues
    if any(ord(c) > 127 for c in cell) or 'â' in cell:
        return ["not processed"]

    processed_names = set()

    # Remove phase information in parentheses
    cell = re.sub(r'\s*\(phase\s+\d+\)', '', cell, flags=re.IGNORECASE)

    # Remove part numbers and study-specific prefixes
    cell = re.sub(r'Part\s+\d+\s+', '', cell, flags=re.IGNORECASE)
    cell = re.sub(r'(low|middle|high)\s+dose\s+range', '', cell, flags=re.IGNORECASE)
    cell = re.sub(r'at\s+recommended\s+phase\s+\d+\s+dose\s*\([^)]*\)', '', cell, flags=re.IGNORECASE)

    # Remove dosage/form info (e.g., '300 mg Tablet', '100 mg Capsule', etc.)
    cell = re.sub(r'\b\d+(\.\d+)?\s*(mg|g|ml|μg|mcg|kg|mg/kg|mg/m2)\b.*?(;|$)', ';', cell, flags=re.IGNORECASE)

    # Handle parentheticals: extract both outer and inner names
    parenthetical_matches = re.finditer(r'([A-Za-z0-9\-]+)\s*\(([^)]+)\)', cell)
    for match in parenthetical_matches:
        code, name = match.groups()
        if re.match(r'^[A-Z0-9-]+$', code):  # If it's a drug code
            processed_names.add(code.strip())
        processed_names.add(name.strip())
    # Remove dosage info and units
    cell = re.sub(r'\b\d+(\.\d+)?\s*(mg|g|ml|μg|mcg|kg|mg/kg|mg/m2)\b', '', cell, flags=re.IGNORECASE)
    # Remove unwanted clinical trial or form terms
    cell = re.sub(r'\s+for\s+injection', '', cell, flags=re.IGNORECASE)
    cell = re.sub(r'\s+tablet', '', cell, flags=re.IGNORECASE)
    cell = re.sub(r'\s+capsule', '', cell, flags=re.IGNORECASE)
    # Remove everything in parentheses (parentheticals)
    cell = re.sub(r'\([^)]*\)', '', cell)


    # Remove excluded words but keep certain exceptions
    words = cell.split()
    filtered_words = []
    for i, word in enumerate(words):
        word_lower = word.lower()
        # Skip common clinical trial terms
        if word_lower in CLINICAL_TRIAL_EXCLUDE_WORDS:
            # But keep certain drug-related terms even if they contain excluded words
            if any(drug_indicator in word_lower for drug_indicator in ['-dox', '-car', '-h3']):
                filtered_words.append(word)
        else:
            filtered_words.append(word)
    
    cell = ' '.join(filtered_words)

    # Split on multiple delimiters, now including '/' and ';'
    parts = re.split(r',|/|;|\s+and\s+|\s+with\s+|\s+plus\s+|\+|\s*\+\s*|\s*versus\s*|\s*vs\.?\s*', cell, flags=re.IGNORECASE)

    for part in parts:
        part = part.strip()
        
        # Remove parenthetical content but process it separately
        parenthetical = re.findall(r'\((.*?)\)', part)
        part = re.sub(r'\([^)]*\)', '', part)
        
        # Remove trailing numbers (e.g., 'dolastatin 10' -> 'dolastatin')
        part = re.sub(r'\s*\d+$', '', part).strip()
        
        # If part contains multiple uppercase alphanumeric codes, split them
        if re.match(r'^([A-Z0-9-]+\s+){1,}[A-Z0-9-]+$', part):
            for code in part.split():
                cleaned = clean_trial_name(code)
                if cleaned:
                    processed_names.add(cleaned)
        else:
            # Process main part
            if part:
                cleaned = clean_trial_name(part)
                if cleaned:
                    processed_names.add(cleaned)
        
        # Process parenthetical content
        for p in parenthetical:
            p = p.strip()
            # Remove trailing numbers from parenthetical content
            p = re.sub(r'\s*\d+$', '', p).strip()
            if p:
                cleaned = clean_trial_name(p)
                if cleaned:
                    processed_names.add(cleaned)
    
    # Process hyphenated names
    final_names = set()
    for name in processed_names:
        name = name.strip()
        # Remove trailing numbers (e.g., 'dolastatin 10' -> 'dolastatin')
        name = re.sub(r'\s*\d+$', '', name)
        # Remove dosage/form info if still present
        name = re.sub(r'\b(mg|g|ml|μg|mcg|kg|mg/kg|mg/m2|tablet|capsule|injection|infusion|oral|solution|study|ongoing|complete)\b', '', name, flags=re.IGNORECASE).strip()
        # Only keep names that are at least 3 chars, contain a letter, and are not just numbers
        if name and len(name) > 2 and re.search(r'[a-zA-Z]', name) and not name.isdigit():
            final_names.add(name)

    if not final_names:
        return ["not processed"]
    return list(final_names)




def clean_trial_name(name: str) -> str:
    """
    Cleans a clinical trial drug name.
    More aggressive cleaning than the FDA/DrugBank version.
    Handles special cases like system names, releasing mechanisms, etc.
    """
    name = name.strip()
    
    # Remove study-specific identifiers and common prefixes/suffixes
    name = re.sub(r'^study\s+drug\s*', '', name, flags=re.IGNORECASE)
    name = re.sub(r'\b(arm|group|cohort|treatment)\s+[a-z0-9]+\b', '', name, flags=re.IGNORECASE)
    
    # Remove specific patterns found in clinical trial names
    name = re.sub(r'\b(versus|vs\.?|placebo|study|trial|phase|[ivx]+)\b', '', name, flags=re.IGNORECASE)
    
    # Remove delivery system descriptions
    name = re.sub(r'-releasing\s+intravesical\s+system', '', name, flags=re.IGNORECASE)
    name = re.sub(r'\s+releasing\s+system', '', name, flags=re.IGNORECASE)
    name = re.sub(r'\s+infusion\s*$', '', name, flags=re.IGNORECASE)
    
    # Clean up spaces and dashes
    name = re.sub(r'\s+', ' ', name)
    name = re.sub(r'[-]+', '-', name)
    
    # Handle special case of Bacillus Calmette-Guérin (BCG)
    if re.search(r'bacillus\s+calmette', name, flags=re.IGNORECASE):
        return "Bacillus Calmette-Guérin"
    
    return name.strip('- ')


def is_valid_drug_name(name: str) -> bool:
    """
    Checks if a name is a valid drug name.
    Rules:
    - Must be longer than 1 character (except for special cases like S-1)
    - Must contain letters
    - Must not be just numbers
    - Must not be just an abbreviation (all caps with possible numbers)
    - Special case: Allow S-1 and similar patterns
    """
    if not name or not isinstance(name, str):
        return False
    
    # Special case for patterns like S-1
    if re.match(r'^[A-Z]-\d+$', name):
        return True
    
    # General validation
    return (len(name) > 1 and 
            re.search(r'[a-zA-Z]', name) and 
            not name.isdigit() and 
            not (name.isupper() and len(name) <= 2))

def process_clinical_trial_drug_names(df: pd.DataFrame) -> pd.DataFrame:
    """
    Processes drug names from clinical trial data.
    - Never skips original entries
    - Handles special cases and combinations
    - Marks unprocessable drugs as "not processed"
    - Handles drug codes and their generic names (e.g., MK-3475/Pembrolizumab)
    - Processes hyphenated names and combinations
    
    Returns:
        DataFrame with columns:
        - Drug Name (drug name)
        - Processed Drug Name (cleaned name for target lookup)
    
    Examples:
        "EG-70 (phase 1), EG-70 (phase 2)" -> ["EG-70"]
        "Pembrolizumab (MK-3475)" -> ["Pembrolizumab", "MK-3475"]
        "â¸â¹Zr-Df-IAB22M2C" -> ["not processed"]
        "Gemcitabine-Releasing Intravesical System (GemRIS)/TAR-200" -> ["Gemcitabine", "GemRIS", "TAR-200"]
        "APR-246 (eprenetapopt)" -> ["APR-246", "eprenetapopt"]
    """
    # Normalize columns for case and whitespace
    df.columns = df.columns.str.strip()
    col_map = {col.lower(): col for col in df.columns}
    if "drug name" not in col_map:
        raise ValueError("DataFrame must contain a 'Drug Name' column (case-insensitive, whitespace-insensitive)")
    drug_name_col = col_map["drug name"]
    
    rows = []
    for _, row in df.iterrows():
        drug_name = row[drug_name_col]
        if pd.isna(drug_name):
            # Keep empty/NA entries with "not processed"
            rows.append({
                "Drug Name": drug_name,
                "Processed Drug Name": "not processed"
            })
            continue
            
        drug_name = str(drug_name)
        processed_names = extract_trial_drug_names(drug_name)
        
        # Filter and clean the processed names
        valid_names = []
        for name in processed_names:
            name = name.strip()
            # Skip if it's already marked as "not processed"
            if name == "not processed":
                valid_names.append(name)
                continue
                
            # Remove trailing numbers (e.g., "dolastatin 10" -> "dolastatin")
            name = re.sub(r'\s+\d+$', '', name)
            
            if is_valid_drug_name(name):
                valid_names.append(name)
        
        # If no valid names found, mark as "not processed"
        if not valid_names:
            valid_names = ["not processed"]
        
        # Create rows for each valid processed name
        for name in valid_names:
            rows.append({
                "Drug Name": drug_name,
                "Processed Drug Name": name
            })
    
    result_df = pd.DataFrame(rows).reset_index(drop=True)
    # Ensure case-insensitive matching by lowercasing processed drug names
    result_df["Processed Drug Name"] = result_df["Processed Drug Name"].str.lower()
    return result_df